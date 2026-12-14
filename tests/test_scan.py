import json
from datetime import date

from findmeajob import scan, tracker

TODAY = date(2026, 12, 14)


def fake_job(n, title="Senior Growth Manager", company="Acme", posted="2026-12-10"):
    return {"company": company, "title": title, "location": "Remote: Portugal", "salary": "", "posted": posted,
            "url": f"https://jobs.example.com/{n}", "workplace": "remote", "description": "d", "source": "fake"}


def run(alex_home, monkeypatch, sources):
    monkeypatch.setattr(scan, "all_sources", lambda prof: sources)
    return scan.run(alex_home, TODAY)


def test_dedupe_seen_tracked_and_same_role(alex_home, monkeypatch):
    (alex_home / "seen.json").write_text(json.dumps(["https://jobs.example.com/1"]))
    tracker.add(alex_home / "tracker.csv", Company="Acme", **{"Job URL": "https://jobs.example.com/2"})
    jobs = [fake_job(1), fake_job(2), fake_job(3, company="Beta"), fake_job(4, company="beta")]
    result = run(alex_home, monkeypatch, [("fake", lambda: jobs)])
    assert [j["url"] for j in result["jobs"]] == ["https://jobs.example.com/3"]
    saved = json.loads((alex_home / "runs" / "2026-12-14" / "new_jobs.json").read_text())
    assert saved == result["jobs"]


def test_failed_source_reported(alex_home, monkeypatch):
    def broken():
        raise RuntimeError("down")
    result = run(alex_home, monkeypatch, [("ashby:broken", broken), ("ok", lambda: [fake_job(9)])])
    assert result["failed_sources"] == ["ashby:broken"]
    assert len(result["jobs"]) == 1
    assert result["scanned"] == 1


def test_cap_keeps_newest(alex_home, monkeypatch):
    (alex_home / "config.yaml").write_text("max_jobs_to_agent: 2\n")
    jobs = [fake_job(i, company=f"C{i}", posted=f"2026-12-{10 + i:02d}") for i in range(4)]
    result = run(alex_home, monkeypatch, [("fake", lambda: jobs)])
    assert [j["company"] for j in result["jobs"]] == ["C3", "C2"]


def test_mark_seen(alex_home):
    scan.mark_seen(alex_home, ["https://a", "https://b"])
    scan.mark_seen(alex_home, ["https://a"])
    assert json.loads((alex_home / "seen.json").read_text()) == ["https://a", "https://b"]
