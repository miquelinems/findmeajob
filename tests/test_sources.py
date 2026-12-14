import json
from pathlib import Path

import pytest

from findmeajob.sources import ats, base, boards

FIX = Path(__file__).parent / "fixtures"


def load(name):
    text = (FIX / name).read_text(encoding="utf-8")
    return text if name.endswith(".rss") else json.loads(text)


@pytest.fixture
def serve(monkeypatch):
    """Make get_json/get_text return a fixture for any URL."""
    def _serve(name):
        monkeypatch.setattr(base, "get_json", lambda url, timeout=30: load(name))
        monkeypatch.setattr(base, "get_text", lambda url, timeout=30: load(name))
    return _serve


def assert_job(job, source):
    assert job["source"] == source
    assert job["title"] and job["url"].startswith("http")
    assert isinstance(job["location"], str)
    assert job["description"]
    assert set(job) >= {"company", "title", "location", "salary", "posted", "url", "workplace", "description", "source"}


@pytest.mark.parametrize("fn,fixture,source", [
    (lambda: ats.ashby("supabase"), "ashby.json", "ashby:supabase"),
    (lambda: ats.greenhouse("gitlab"), "greenhouse.json", "greenhouse:gitlab"),
    (lambda: ats.lever("toptal"), "lever.json", "lever:toptal"),
    (lambda: boards.himalayas("growth", "Portugal"), "himalayas.json", "himalayas"),
    (lambda: boards.remotive(), "remotive.json", "remotive"),
    (lambda: boards.weworkremotely(), "wwr.rss", "weworkremotely"),
])
def test_adapter_maps_fields(serve, fn, fixture, source):
    serve(fixture)
    jobs = fn()
    assert jobs
    for job in jobs:
        assert_job(job, source)


def test_ashby_posted_is_iso_date(serve):
    serve("ashby.json")
    assert len(ats.ashby("supabase")[0]["posted"]) == 10


def test_himalayas_keeps_searched_country(serve):
    serve("himalayas.json")
    long_list = [j for j in boards.himalayas("growth", "Portugal") if "+" in j["location"]]
    assert long_list and long_list[0]["location"].startswith("Remote: Portugal (+")


def test_workable_keeps_remote_only(serve):
    serve("workable.json")
    jobs = boards.workable("growth", "Portugal")
    assert jobs and all(j["workplace"] == "remote" for j in jobs)
    assert "TELECOMMUTE" not in jobs[0]["location"]


def test_remoteok_skips_notice_row(serve):
    serve("remoteok.json")
    jobs = boards.remoteok()
    assert len(jobs) == 1
    assert_job(jobs[0], "remoteok")


@pytest.mark.parametrize("bad", [None, {}, {"jobs": "nope"}, [1, 2], "garbage"])
def test_adapter_never_raises_on_junk(monkeypatch, bad):
    monkeypatch.setattr(base, "get_json", lambda url, timeout=30: bad)
    monkeypatch.setattr(base, "get_text", lambda url, timeout=30: bad if isinstance(bad, str) else None)
    for fn in (lambda: ats.ashby("x"), lambda: ats.greenhouse("x"), lambda: ats.lever("x"),
               lambda: boards.himalayas("growth", "Portugal"), lambda: boards.workable("growth", "Portugal"),
               lambda: boards.remoteok(), lambda: boards.remotive(), lambda: boards.weworkremotely()):
        assert not fn()


def test_adapter_never_raises_on_network_error(monkeypatch):
    def boom(url, timeout=30):
        raise OSError("down")
    monkeypatch.setattr(base, "get_json", boom)
    assert ats.ashby("x") is None


def test_all_builds_one_source_per_company_and_query():
    prof = {"companies": {"ashby": ["a"], "greenhouse": ["g1", "g2"], "lever": []},
            "target_roles": ["growth", "crm"], "search_country": "Portugal"}
    from findmeajob import sources
    names = [n for n, _ in sources.all_sources(prof)]
    assert "ashby:a" in names and "greenhouse:g2" in names
    assert "himalayas:growth" in names and "workable:crm" in names
    assert {"weworkremotely", "remoteok", "remotive"} <= set(names)
