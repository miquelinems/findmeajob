import pytest
import yaml

from findmeajob import profile, setup_cmd, tracker

ANSWERS = {"name": "Sam Lee", "email": "sam@example.com", "linkedin": "linkedin.com/in/sam-example",
           "city": "Bogotá", "country": "Colombia", "work_from": "Latin America, worldwide",
           "roles": "growth, product marketing", "time": "07:30"}


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("FINDMEAJOB_HOME", raising=False)
    return tmp_path


def test_creates_a_loadable_data_folder(home):
    data_dir = setup_cmd.run(ANSWERS)
    assert data_dir == home / "findmeajob-data"
    data = profile.load(data_dir)
    prof = data["profile"]
    assert prof["contact"] == ["sam@example.com", "linkedin.com/in/sam-example", "Bogotá, Colombia (remote)"]
    assert prof["search_country"] == "Colombia"
    assert {"colombia", "latin america", "worldwide"} <= set(prof["location_ok"])
    assert prof["target_roles"] == ["growth", "product marketing"]
    assert data["config"]["time"] == "07:30"
    assert (data_dir / "samples").is_dir()
    assert tracker.read(data_dir / "tracker.csv") == []
    assert (data_dir / "tracker.csv").read_text(encoding="utf-8-sig").startswith("Company,Role")


def test_installs_skills(home):
    setup_cmd.run(ANSWERS)
    for name in ("findmeajob-setup", "findmeajob-apply"):
        text = (home / ".claude" / "skills" / name / "SKILL.md").read_text()
        assert text.startswith("---\nname: " + name)
        assert "\u2014" not in text
        assert "Miqueline" not in text


def test_rerun_keeps_existing_facts_and_tracker(home):
    data_dir = setup_cmd.run(ANSWERS)
    (data_dir / "facts.yaml").write_text("jobs: {a: {title: T, company: C, dates: D}}\n")
    tracker.add(data_dir / "tracker.csv", Company="Keep me")
    setup_cmd.run(ANSWERS)
    assert yaml.safe_load((data_dir / "facts.yaml").read_text())["jobs"]["a"]["company"] == "C"
    assert tracker.read(data_dir / "tracker.csv")[0]["Company"] == "Keep me"


def test_setup_runs_before_data_exists(home, monkeypatch, capsys):
    from findmeajob import cli
    monkeypatch.setattr(setup_cmd, "ask", lambda: ANSWERS)
    assert cli.main(["setup"]) == 0
    assert "set me up" in capsys.readouterr().out
