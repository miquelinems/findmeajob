"""The daily run: scan, let the person's AI rank and tailor, queue picks in the tracker, notify."""
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

from findmeajob import profile, scan, tracker

RULES = Path(__file__).parent / "rules"
REMOTE_OK_CREDIT = "Some jobs via [Remote OK](https://remoteok.com)."


def notify(msg: str) -> None:
    try:
        if platform.system() == "Darwin":
            subprocess.run(["osascript", "-e", f'display notification "{msg}" with title "findmeajob"'], timeout=10)
        elif shutil.which("notify-send"):
            subprocess.run(["notify-send", "findmeajob", msg], timeout=10)
    except Exception:
        pass


def build_prompt(data_dir: Path, run_dir: Path, config: dict = None) -> str:
    config = config or profile.CONFIG_DEFAULTS
    text = (RULES / "daily-rank.md").read_text(encoding="utf-8")
    return text.format(DATA_DIR=data_dir, RUN_DIR=run_dir, MAX_PICKS=config["max_picks"], MIN_SCORE=config["min_score"],
                       RULES=(RULES / "voice-and-facts.md").read_text(encoding="utf-8"))


def _unranked(jobs, reason: str, failed) -> str:
    lines = [f"# findmeajob digest (not ranked)", "", f"Your AI didn't rank today's jobs: {reason}", "",
             "New jobs that passed your filters:", ""]
    lines += [f"- {j['company']} · {j['title']} · {j['url']}" for j in jobs]
    return "\n".join(lines + _footer(jobs, failed)) + "\n"


def _footer(jobs, failed) -> list:
    out = []
    if failed:
        out += ["", "Sources that failed today: " + ", ".join(failed)]
    if any(j.get("source") == "remoteok" for j in jobs):
        out += ["", REMOTE_OK_CREDIT]
    return out


def _call_agent(agent, prompt, config, data_dir):
    cmd = list(agent) + [prompt]
    if Path(agent[0]).name == "claude":
        cmd += ["--allowedTools", *config["agent_tools"], "--permission-mode", "acceptEdits"]
    env = {**os.environ, "PATH": str(Path(sys.executable).parent) + os.pathsep + os.environ.get("PATH", "")}
    return subprocess.run(cmd, cwd=data_dir, env=env, capture_output=True, text=True, timeout=3600)


def run(data_dir, today: date, agent=None) -> dict:
    data_dir = Path(data_dir)
    config = profile.load(data_dir)["config"]
    agent = agent or config["agent"]
    run_dir = data_dir / "runs" / today.isoformat()
    result = scan.run(data_dir, today)
    jobs, failed = result["jobs"], result["failed_sources"]

    def finish(status, digest, picks=(), message=""):
        (run_dir / "digest.md").write_text(digest, encoding="utf-8")
        (data_dir / "latest.md").write_text(digest, encoding="utf-8")
        notify(message or status)
        return {"status": status, "picks": list(picks), "digest_path": run_dir / "digest.md"}

    if not jobs:
        if (run_dir / "digest.md").exists():  # a second run today: keep this morning's digest
            notify("No new matching jobs since this morning.")
            return {"status": "no_jobs", "picks": [], "digest_path": run_dir / "digest.md"}
        return finish("no_jobs", "No new matching postings today.\n" + "\n".join(_footer(jobs, failed)),
                      message="No new matching jobs today.")

    picks_path = run_dir / "picks.json"
    for stale in (picks_path, run_dir / "digest.md"):  # never reuse an earlier run's output
        if stale.exists():
            stale.unlink()

    failed_digest = lambda why: finish("agent_failed", _unranked(jobs, why + " Tomorrow's run will retry these.", failed),
                                       message="The AI step failed. Jobs will be retried tomorrow.")
    prompt = build_prompt(data_dir, run_dir, config)
    try:
        proc = _call_agent(agent, prompt, config, data_dir)
        (run_dir / "agent.log").write_text((proc.stdout or "") + (proc.stderr or ""), encoding="utf-8")
    except FileNotFoundError:
        return finish("unranked", _unranked(jobs, f"the AI command `{agent[0]}` was not found.", failed),
                      message=f"{len(jobs)} new jobs, not ranked. See latest.md")
    except subprocess.TimeoutExpired:
        return failed_digest("it took longer than an hour and was stopped.")
    except OSError as e:
        return failed_digest(f"it couldn't start ({e}).")

    if proc.returncode != 0 or not picks_path.exists():
        return failed_digest(f"it stopped with an error (see runs/{today}/agent.log).")
    try:
        picks = json.loads(picks_path.read_text(encoding="utf-8"))
        if not isinstance(picks, list) or not all(isinstance(p, dict) and {"company", "role", "url", "score"} <= set(p) for p in picks):
            raise ValueError("each pick needs company, role, url and score")
    except ValueError as e:
        return failed_digest(f"its picks.json was not usable ({e}).")

    for p in picks:
        tracker.add(data_dir / "tracker.csv", Company=p["company"], Role=p["role"], **{
            "Job URL": p["url"], "Location": p.get("location", ""), "Salary": p.get("salary") or "Not stated",
            "Resume used": p.get("resume", ""), "Status": "To apply",
            "Notes": f"Daily scan {today}, score {p['score']}/10. {p.get('why', '')}" + (f" Gap: {p['gaps']}" if p.get("gaps") else "")})
    scan.mark_seen(data_dir, [j["url"] for j in jobs])
    digest_path = run_dir / "digest.md"
    digest = digest_path.read_text(encoding="utf-8") if digest_path.exists() else ""
    if failed and "Sources that failed" not in digest:
        digest += "\n".join(_footer([], failed)) + "\n"
    return finish("ranked", digest, picks, message=f"{len(picks)} new jobs to apply to. Open latest.md")
