from datetime import date, timedelta

from findmeajob import cli, tracker


def test_missing_file_created_with_header(tmp_path):
    path = tmp_path / "tracker.csv"
    tracker.add(path, Company="Acme", Role="Growth Lead")
    assert path.read_text(encoding="utf-8-sig").splitlines()[0] == ",".join(tracker.COLUMNS)


def test_round_trip_tricky_cells(tmp_path):
    path = tmp_path / "tracker.csv"
    answers = 'WHY: line one,\n"quoted" line two'
    tracker.add(path, Company="Lumen Homes", Location="São Paulo, Brazil", **{"Answers given": answers})
    tracker.write(path, tracker.read(path))
    tracker.write(path, tracker.read(path))
    row = tracker.read(path)[0]
    assert row["Location"] == "São Paulo, Brazil"
    assert row["Answers given"] == answers


def test_update_matches_case_insensitive_substring(tmp_path):
    path = tmp_path / "tracker.csv"
    tracker.add(path, Company="Orbit Exchange", Role="Head of Lifecycle Marketing")
    tracker.add(path, Company="Orbit Exchange", Role="Sr PM Activation")
    assert tracker.update(path, {"Company": "orbit", "Role": "lifecycle"}, Status="Applied") == 1
    assert [r["Status"] for r in tracker.read(path)] == ["Applied", ""]


def test_applied_sets_dates(alex_home):
    path = alex_home / "tracker.csv"
    tracker.add(path, Company="Acme", Role="Growth Lead", Status="To apply")
    assert cli.main(["track", "applied", "Acme"]) == 0
    row = tracker.read(path)[0]
    assert row["Status"] == "Applied"
    assert row["Date applied"] == date.today().isoformat()
    assert row["Follow up on"] == (date.today() + timedelta(days=7)).isoformat()


def test_rejected_clears_follow_up(alex_home):
    path = alex_home / "tracker.csv"
    tracker.add(path, Company="Acme", Role="Growth Lead", Status="Applied", **{"Follow up on": "2030-01-01"})
    assert cli.main(["track", "rejected", "acme", "--role", "growth"]) == 0
    row = tracker.read(path)[0]
    assert (row["Status"], row["Follow up on"]) == ("Rejected", "")


def test_urls(tmp_path):
    path = tmp_path / "tracker.csv"
    tracker.add(path, Company="A", **{"Job URL": "https://x/1"})
    assert tracker.urls(path) == {"https://x/1"}
