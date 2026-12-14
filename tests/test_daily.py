import json
import sys
from datetime import date
from pathlib import Path

import pytest

from findmeajob import daily, scan, tracker

TODAY = date(2026, 12, 14)
FAKE = [sys.executable, str(Path(__file__).parent / "fake_agent.py")]


def jobs(n=2):
    return [{"company": f"Co{i}", "title": "Senior Growth Manager", "location": "Remote: Portugal", "salary": "",
             "posted": "2026-12-12", "url": f"https://jobs.example.com/{i}", "workplace": "remote",
             "description": "d", "source": "remoteok" if i == 1 else "ashby:co"} for i in range(n)]


@pytest.fixture
def scanned(alex_home, monkeypatch):
    def _scanned(found):
        def fake_run(data_dir, today):
            run_dir = Path(data_dir) / "runs" / today.isoformat()
            run_dir.mkdir(parents=True, exist_ok=True)
            (run_dir / "new_jobs.json").write_text(json.dumps(found))
            return {"jobs": found, "scanned": 100, "failed_sources": ["lever:gone"]}
        monkeypatch.setattr(scan, "run", fake_run)
        monkeypatch.setattr(daily, "notify", lambda msg: None)
        return alex_home
    return _scanned


def seen(home):
    path = home / "seen.json"
    return set(json.loads(path.read_text())) if path.exists() else set()


def test_ranked_run(scanned):
    home = scanned(jobs())
    result = daily.run(home, TODAY, agent=FAKE)
    assert result["status"] == "ranked"
    row = tracker.read(home / "tracker.csv")[0]
    assert row["Status"] == "To apply"
    assert row["Notes"].startswith("Daily scan 2026-12-14, score 8/10. Great fit.")
    assert seen(home) == {"https://jobs.example.com/0", "https://jobs.example.com/1"}
    assert (home / "latest.md").read_text() == (home / "runs" / "2026-12-14" / "digest.md").read_text()


def test_agent_missing_writes_unranked_digest(scanned):
    home = scanned(jobs())
    result = daily.run(home, TODAY, agent=["definitely-not-a-real-agent-cli"])
    assert result["status"] == "unranked"
    digest = (home / "latest.md").read_text()
    assert "Co0 · Senior Growth Manager · https://jobs.example.com/0" in digest
    assert "not found" in digest
    assert "Remote OK" in digest          # credit for the remoteok job
    assert "lever:gone" in digest          # failed sources are reported
    assert seen(home) == set()


def test_agent_failed_marks_nothing_seen(scanned):
    home = scanned(jobs())
    result = daily.run(home, TODAY, agent=FAKE + ["--fail"])
    assert result["status"] == "agent_failed"
    assert seen(home) == set()
    assert tracker.read(home / "tracker.csv") == []


def test_no_jobs(scanned):
    home = scanned([])
    result = daily.run(home, TODAY, agent=["should-not-run"])
    assert result["status"] == "no_jobs"
    assert "No new matching postings today." in (home / "latest.md").read_text()


def test_prompt_has_paths_and_rules(alex_home):
    prompt = daily.build_prompt(alex_home, alex_home / "runs" / "x")
    assert f"RUN_DIR={alex_home / 'runs' / 'x'}" in prompt
    assert "Work From Anywhere" in prompt
    assert "{RUN_DIR}" not in prompt and "\u2014" not in prompt


def test_cli_daily_prints_status(scanned, capsys):
    from findmeajob import cli
    scanned([])
    assert cli.main(["daily"]) == 0
    assert "No new matching jobs today." in capsys.readouterr().out
