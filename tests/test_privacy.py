import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "privacy_check.py"
# Built by joining so the private words never appear in this file.
PRIVATE = ",".join(["Pel" + "otas", "miqueline" + "silveira", "Ether" + "Hub", "Home " + "Depot"])


def run(target, private=PRIVATE):
    env = {"FINDMEAJOB_PRIVATE": private, "PATH": "/usr/bin:/bin"}
    return subprocess.run([sys.executable, str(SCRIPT), str(target)], env=env, capture_output=True, text=True)


def test_repo_is_clean():
    result = run(ROOT)
    assert result.returncode == 0, result.stdout


def test_flags_real_email(tmp_path):
    email = "someone@" + "gmail.com"
    (tmp_path / "a.md").write_text("contact " + email)
    result = run(tmp_path)
    assert result.returncode == 1 and email in result.stdout


def test_flags_private_string(tmp_path):
    (tmp_path / "a.py").write_text("# worked at " + PRIVATE.split(",")[3])
    assert run(tmp_path).returncode == 1


def test_flags_em_dash(tmp_path):
    (tmp_path / "a.md").write_text("one \u2014 two")
    assert run(tmp_path).returncode == 1
