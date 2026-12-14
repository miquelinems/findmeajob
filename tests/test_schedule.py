import plistlib
from pathlib import Path

import pytest

from findmeajob import schedule


def test_plist_text():
    text = schedule.plist_text("08:47", "/venv/bin/python", Path("/home/a/data"))
    plist = plistlib.loads(text.encode())
    assert plist["StartCalendarInterval"] == {"Hour": 8, "Minute": 47}
    assert plist["ProgramArguments"] == ["/venv/bin/python", "-m", "findmeajob", "daily"]
    assert "/opt/homebrew/bin" in plist["EnvironmentVariables"]["PATH"]
    assert "/usr/local/bin" in plist["EnvironmentVariables"]["PATH"]
    assert plist["EnvironmentVariables"]["FINDMEAJOB_HOME"] == "/home/a/data"


def test_cron_line():
    line = schedule.cron_line("08:47", "/venv/bin/python", Path("/home/a/data"))
    assert line.startswith("47 8 * * * PATH=")
    assert line.endswith(" FINDMEAJOB_HOME=/home/a/data /venv/bin/python -m findmeajob daily # findmeajob")


@pytest.mark.parametrize("bad", ["25:00", "8:60", "noon", ""])
def test_invalid_time(bad):
    with pytest.raises(ValueError):
        schedule.parse_time(bad)


def test_crontab_edit_replaces_old_line():
    old = "0 1 * * * backup.sh\n5 7 * * * FINDMEAJOB_HOME=/x python -m findmeajob daily # findmeajob\n"
    new = schedule.edit_crontab(old, "47 8 * * * new # findmeajob")
    assert new == "0 1 * * * backup.sh\n47 8 * * * new # findmeajob\n"
    assert schedule.edit_crontab(new, None) == "0 1 * * * backup.sh\n"
