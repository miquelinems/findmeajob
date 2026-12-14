"""Cheap filters that run before any AI: title, level, location, age."""
import re
from datetime import date, timedelta


def _any(patterns, text) -> bool:
    return any(re.search(p if p.startswith(("^", "\\")) else re.escape(p), text, re.I) for p in patterns)


def keep(job: dict, profile: dict, today: date) -> bool:
    title, location = job.get("title") or "", (job.get("location") or "").strip()
    if not _any(profile.get("target_roles") or [], title):
        return False
    if not _any(profile.get("seniority") or [], title):
        return False
    if _any([rf"\b{re.escape(b)}\b" for b in profile.get("bad_titles") or []], title):
        return False
    if not location or not _any(profile.get("location_ok") or [], location):
        return False
    posted = job.get("posted") or ""
    cutoff = (today - timedelta(days=profile.get("max_age_days") or 45)).isoformat()
    return not (posted and posted < cutoff)
