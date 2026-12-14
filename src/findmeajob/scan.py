"""Runs every source in parallel and keeps only new jobs that pass the filters."""
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from findmeajob import filters, profile, tracker
from findmeajob.sources import all_sources

MAX_DESCRIPTION = 6000


def _seen(data_dir: Path) -> set:
    path = data_dir / "seen.json"
    if not path.exists():
        return set()
    try:
        return set(json.loads(path.read_text()))
    except (ValueError, TypeError):
        path.rename(path.with_name("seen.json.bak"))  # keep it for the curious, start fresh
        return set()


def mark_seen(data_dir, urls) -> None:
    data_dir = Path(data_dir)
    (data_dir / "seen.json").write_text(json.dumps(sorted(_seen(data_dir) | set(urls)), indent=0))


def run(data_dir, today: date) -> dict:
    data_dir = Path(data_dir)
    data = profile.load(data_dir)
    prof, config = data["profile"], data["config"]
    sources = all_sources(prof)

    def call(pair):
        name, fn = pair
        try:
            found = fn()
        except Exception:
            found = None
        return name, list(found or []), found is None

    jobs, failed = [], []
    with ThreadPoolExecutor(32) as pool:
        for name, found, broke in pool.map(call, sources):
            jobs += found
            if broke:
                failed.append(name)

    skip = _seen(data_dir) | tracker.urls(data_dir / "tracker.csv")
    new, keys = [], set()
    for job in jobs:
        key = ((job.get("company") or "").lower(), (job.get("title") or "").lower())
        if not job.get("url") or job["url"] in skip or key in keys or not filters.keep(job, prof, today):
            continue
        keys.add(key)
        new.append({**job, "description": (job.get("description") or "")[:MAX_DESCRIPTION]})

    new.sort(key=lambda j: j.get("posted") or "", reverse=True)
    new = new[: config["max_jobs_to_agent"]]
    run_dir = data_dir / "runs" / today.isoformat()
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "new_jobs.json").write_text(json.dumps(new, indent=1, ensure_ascii=False), encoding="utf-8")
    return {"jobs": new, "scanned": len(jobs), "failed_sources": sorted(failed)}
