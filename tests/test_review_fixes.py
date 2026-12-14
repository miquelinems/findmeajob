"""Tests for the final review findings. Each one failed before its fix."""
import json
import subprocess
import sys
import urllib.request
from datetime import date
from pathlib import Path

import pytest

from conftest import ALEX
from findmeajob import cli, daily, profile, scan, schedule, setup_cmd, tracker
from findmeajob.resume import pdf, validate
from findmeajob.sources import ats, base

TODAY = date(2026, 12, 14)
FAKE = [sys.executable, str(Path(__file__).parent / "fake_agent.py")]


# 1. Down sources are reported
def test_real_adapter_network_down_is_reported(alex_home, monkeypatch):
    def down(*a, **k):
        raise OSError("network down")
    monkeypatch.setattr(urllib.request, "urlopen", down)
    result = scan.run(alex_home, TODAY)
    assert "ashby:supabase" in result["failed_sources"]
    assert "remoteok" in result["failed_sources"]


def test_company_with_no_openings_is_not_a_failure(monkeypatch):
    monkeypatch.setattr(base, "get_json", lambda url, timeout=30: {"jobs": []})
    assert ats.ashby("quietco") == []


# 2. Excel-saved trackers
def test_tracker_reads_excel_utf8_bom(tmp_path):
    path = tmp_path / "tracker.csv"
    path.write_bytes("﻿Company,Role\nAcme,Growth Lead\n".encode("utf-8"))
    assert tracker.read(path)[0]["Company"] == "Acme"


def test_tracker_reads_mac_excel_csv(tmp_path):
    path = tmp_path / "tracker.csv"
    path.write_bytes("Company,Location\nAcme,São Paulo\n".encode("mac_roman"))
    assert tracker.read(path)[0]["Location"] == "São Paulo"


def test_tracker_writes_bom_for_excel(tmp_path):
    path = tmp_path / "tracker.csv"
    tracker.add(path, Company="Acme")
    assert path.read_bytes().startswith(b"\xef\xbb\xbf")


# 10. Extra columns survive
def test_tracker_keeps_user_columns(tmp_path):
    path = tmp_path / "tracker.csv"
    path.write_text("Company,Role,Recruiter\nAcme,Growth,Jo\n", encoding="utf-8")
    tracker.add(path, Company="Beta")
    assert tracker.read(path)[0]["Recruiter"] == "Jo"


# 14. Tracker matching
def test_track_prefers_exact_company_and_skips_rejected(tmp_path):
    path = tmp_path / "tracker.csv"
    tracker.add(path, Company="Acme", Status="To apply")
    tracker.add(path, Company="Acme Labs", Status="To apply")
    tracker.add(path, Company="Acme", Role="Old", Status="Rejected")
    assert tracker.mark(path, "applied", "acme") == 1
    assert [r["Status"] for r in tracker.read(path)] == ["Applied", "To apply", "Rejected"]


# 3. Daily run twice a day
def _scanned(monkeypatch, found):
    def fake_run(data_dir, today):
        run_dir = Path(data_dir) / "runs" / today.isoformat()
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "new_jobs.json").write_text(json.dumps(found))
        return {"jobs": found, "scanned": 1, "failed_sources": []}
    monkeypatch.setattr(scan, "run", fake_run)
    monkeypatch.setattr(daily, "notify", lambda m: None)


def _jobs(*ids):
    return [{"company": f"Co{i}", "title": "Senior Growth Manager", "location": "Remote: Portugal", "salary": "",
             "posted": "2026-12-12", "url": f"https://jobs.example.com/{i}", "workplace": "remote",
             "description": "d", "source": "ashby:co"} for i in ids]


def test_second_run_same_day_keeps_morning_digest(alex_home, monkeypatch):
    _scanned(monkeypatch, _jobs(0))
    daily.run(alex_home, TODAY, agent=FAKE)
    morning = (alex_home / "latest.md").read_text()
    _scanned(monkeypatch, [])
    daily.run(alex_home, TODAY, agent=FAKE)
    assert (alex_home / "latest.md").read_text() == morning


def test_stale_picks_are_not_reused(alex_home, monkeypatch, tmp_path):
    _scanned(monkeypatch, _jobs(0))
    daily.run(alex_home, TODAY, agent=FAKE)
    quiet_agent = tmp_path / "quiet.py"
    quiet_agent.write_text("import sys; sys.exit(0)\n")
    _scanned(monkeypatch, _jobs(5))
    result = daily.run(alex_home, TODAY, agent=[sys.executable, str(quiet_agent)])
    assert result["status"] == "agent_failed"
    assert len(tracker.read(alex_home / "tracker.csv")) == 1


# 4. Bad agent results
@pytest.mark.parametrize("picks", ["not json", json.dumps([{"company": "X", "url": "u", "score": 7}])])
def test_bad_picks_become_agent_failed(alex_home, monkeypatch, tmp_path, picks):
    agent = tmp_path / "bad.py"
    agent.write_text("import re, sys, pathlib\np = next(a for a in sys.argv[1:] if 'RUN_DIR=' in a)\n"
                     "d = pathlib.Path(re.search(r'RUN_DIR=(\\S+)', p).group(1))\n"
                     f"(d / 'picks.json').write_text({picks!r})\n")
    _scanned(monkeypatch, _jobs(0))
    result = daily.run(alex_home, TODAY, agent=[sys.executable, str(agent)])
    assert result["status"] == "agent_failed"
    assert tracker.read(alex_home / "tracker.csv") == []
    assert "Co0" in (alex_home / "latest.md").read_text()


@pytest.mark.parametrize("error", [PermissionError("not executable"), subprocess.TimeoutExpired("claude", 3600)])
def test_agent_crash_becomes_unranked_digest(alex_home, monkeypatch, error):
    def boom(*a, **k):
        raise error
    monkeypatch.setattr(daily, "_call_agent", boom)
    _scanned(monkeypatch, _jobs(0))
    result = daily.run(alex_home, TODAY, agent=FAKE)
    assert result["status"] in ("unranked", "agent_failed")
    assert "Co0" in (alex_home / "latest.md").read_text()


# 5. Scheduled runs can find the agent
def test_schedule_path_includes_agent_and_local_bin():
    text = schedule.plist_text("08:47", "/venv/bin/python", Path("/d"), extra_path=["/Users/a/.nvm/bin"])
    assert "/Users/a/.nvm/bin" in text
    assert str(Path.home() / ".local" / "bin") in text
    line = schedule.cron_line("08:47", "/venv/bin/python", Path("/d"), extra_path=["/opt/x/bin"])
    assert "PATH=/opt/x/bin:" in line


# 17. Unquoted YAML time
def test_parse_time_with_yaml_int_is_a_clean_error():
    with pytest.raises(ValueError):
        schedule.parse_time(570)


# 6. Re-running setup keeps the profile
def test_setup_rerun_keeps_profile(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("FINDMEAJOB_HOME", raising=False)
    answers = {"name": "Sam", "email": "s@example.com", "linkedin": "l", "city": "C", "country": "Peru",
               "work_from": "", "roles": "growth", "time": ""}
    data_dir = setup_cmd.run(answers)
    (data_dir / "profile.yaml").write_text((data_dir / "profile.yaml").read_text() + "deal_breakers: [onsite]\n")
    setup_cmd.run({**answers, "name": "Someone Else"})
    assert "deal_breakers: [onsite]" in (data_dir / "profile.yaml").read_text()
    assert "Sam" in (data_dir / "profile.yaml").read_text()


def test_setup_cli_skips_questions_when_set_up(alex_home, monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("HOME", str(tmp_path))
    def no_questions():
        raise AssertionError("should not ask")
    monkeypatch.setattr(setup_cmd, "ask", no_questions)
    assert cli.main(["setup"]) == 0
    assert "already set up" in capsys.readouterr().out.lower()


def test_setup_ctrl_c_is_clean(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("FINDMEAJOB_HOME", raising=False)
    def interrupted():
        raise KeyboardInterrupt
    monkeypatch.setattr(setup_cmd, "ask", interrupted)
    assert cli.main(["setup"]) == 1
    assert "Traceback" not in capsys.readouterr().err


# 7 and 8. Validator holes
def _errors(**spec):
    data = profile.load(ALEX)
    return " | ".join(validate.check(validate.merge({"name": "t", "base": "growth", **spec}, data), data))


def test_skill_label_must_be_approved():
    assert "skill label not approved" in _errors(skills=[["Led growth at Meta and Stripe", "SQL"]])


def test_number_needs_matching_unit():
    assert "number not in facts: $40m" in _errors(summary="Drove $40M ARR.")
    assert "number not in facts: 18x" in _errors(summary="Drove 18x growth.")


def test_number_words_rejected():
    assert "write numbers as digits" in _errors(summary="Grew it tenfold with a team of twelve.")


def test_real_numbers_with_units_pass():
    assert _errors(summary="Took the newsletter to 40k in 18 months and lifted activation 12%.") == ""


# 9. Skills can find the rules
def test_rules_command_prints_folder(capsys, alex_home):
    assert cli.main(["rules"]) == 0
    folder = Path(capsys.readouterr().out.strip())
    assert (folder / "voice-and-facts.md").exists()


# 12 and 13. Friendly resume errors
def test_resume_unknown_base_is_friendly(alex_home, tmp_path, capsys):
    spec = tmp_path / "s.json"
    spec.write_text(json.dumps({"name": "x", "base": "nope"}))
    assert cli.main(["resume", str(spec)]) == 1
    out = capsys.readouterr()
    assert "unknown base version: nope" in out.out and "Traceback" not in out.err


def test_resume_bad_json_is_friendly(alex_home, tmp_path, capsys):
    spec = tmp_path / "s.json"
    spec.write_text("{not json")
    assert cli.main(["resume", str(spec)]) == 1
    assert "isn't valid JSON" in capsys.readouterr().out


def test_chrome_failure_is_friendly(alex_home, tmp_path, monkeypatch, capsys):
    def broken(*a, **k):
        raise subprocess.CalledProcessError(1, "chrome")
    monkeypatch.setattr(pdf.subprocess, "run", broken)
    monkeypatch.setattr(pdf, "find_chrome", lambda: "/bin/chrome")
    spec = tmp_path / "s.json"
    spec.write_text(json.dumps({"name": "x", "base": "growth"}))
    assert cli.main(["resume", str(spec), "--out", str(tmp_path)]) == 2
    assert "Chrome couldn't make the PDF" in capsys.readouterr().err


# 15 and 16. Junk data
def test_non_string_fields_are_coerced():
    job = base.job(title=123, location=None, company=["x"])
    assert job["title"] == "123" and job["location"] == ""


def test_corrupt_seen_json_is_treated_as_empty(alex_home, monkeypatch):
    (alex_home / "seen.json").write_text("{broken")
    monkeypatch.setattr(scan, "all_sources", lambda prof: [])
    scan.run(alex_home, TODAY)
    assert (alex_home / "seen.json.bak").exists()


# 20 and 21. Public copy matches what ships
def test_source_count_claims_match():
    root = Path(__file__).resolve().parent.parent
    for f in ("README.md", "site/findmeajob/index.html"):
        text = (root / f).read_text()
        assert "9 sources" not in text and "9 job boards" not in text and "<b>9</b>" not in text


def test_demo_does_not_claim_backed_without_numbers():
    root = Path(__file__).resolve().parent.parent
    assert "Backed by the fact bank" not in (root / "site/findmeajob/index.html").read_text()
