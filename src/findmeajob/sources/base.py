"""Shared helpers for job sources. Every source returns a list of Job dicts and never raises."""
import functools
import html
import json
import re
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (findmeajob)"}


def get_text(url, timeout=30):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
            return r.read().decode("utf-8", errors="replace")
    except Exception:
        return None


def get_json(url, timeout=30):
    text = get_text(url, timeout)
    try:
        return json.loads(text) if text else None
    except ValueError:
        return None


def html_text(s) -> str:
    s = re.sub(r"<[^>]+>", " ", html.unescape(s or ""))
    return re.sub(r"\s+", " ", s).strip()


def job(**fields) -> dict:
    j = {k: "" for k in ("company", "title", "location", "salary", "posted", "url", "workplace", "description", "source")}
    j.update({k: ("" if v is None else str(v)) for k, v in fields.items()})
    return j


def safe(fn):
    """A down or changed API returns None (reported as failed) instead of crashing the scan.

    An empty list means the source worked and simply has no openings.
    """
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return list(fn(*args, **kwargs))
        except Exception:
            return None
    return wrapper
