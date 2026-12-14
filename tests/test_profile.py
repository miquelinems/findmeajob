from pathlib import Path

from conftest import ALEX
from findmeajob import paths, profile


def test_data_dir_env_override(monkeypatch):
    monkeypatch.setenv("FINDMEAJOB_HOME", "/tmp/x")
    assert paths.data_dir() == Path("/tmp/x")
    monkeypatch.delenv("FINDMEAJOB_HOME")
    assert paths.data_dir() == Path.home() / "findmeajob-data"


def test_load_example_alex():
    data = profile.load(ALEX)
    assert "acme" in data["facts"]["jobs"]
    assert data["profile"]["name"] == "Alex Rivera"
    assert data["config"]["max_picks"] == 5  # default filled in


def test_load_missing_folder_raises(tmp_path):
    import pytest
    with pytest.raises(profile.NotSetUp):
        profile.load(tmp_path / "nope")
