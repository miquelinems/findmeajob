import pathlib, shutil, sys
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
ALEX = ROOT / "examples" / "alex"


@pytest.fixture
def alex_home(tmp_path, monkeypatch):
    """A data folder with Alex's example files, set as FINDMEAJOB_HOME."""
    home = tmp_path / "data"
    shutil.copytree(ALEX, home)
    monkeypatch.setenv("FINDMEAJOB_HOME", str(home))
    return home
