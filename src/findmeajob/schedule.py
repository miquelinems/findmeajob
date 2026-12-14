"""Runs `findmeajob daily` every morning: launchd on macOS, cron on Linux."""
import platform
import plistlib
import re
import subprocess
import sys
from pathlib import Path

from findmeajob import paths

LABEL = "com.findmeajob.daily"
PLIST = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
TAG = "# findmeajob"


def parse_time(text: str):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", text or "")
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        raise ValueError(f"Time must look like 08:47, got {text!r}")
    return int(m.group(1)), int(m.group(2))


def plist_text(time: str, python: str, data_dir: Path) -> str:
    hour, minute = parse_time(time)
    log = str(Path(data_dir) / "daily.log")
    return plistlib.dumps({
        "Label": LABEL,
        "ProgramArguments": [python, "-m", "findmeajob", "daily"],
        "EnvironmentVariables": {"PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin", "FINDMEAJOB_HOME": str(data_dir)},
        "StartCalendarInterval": {"Hour": hour, "Minute": minute},
        "StandardOutPath": log, "StandardErrorPath": log,
    }).decode()


def cron_line(time: str, python: str, data_dir: Path) -> str:
    hour, minute = parse_time(time)
    return f"{minute} {hour} * * * FINDMEAJOB_HOME={data_dir} {python} -m findmeajob daily {TAG}"


def edit_crontab(current: str, line) -> str:
    kept = [l for l in current.splitlines() if not l.rstrip().endswith(TAG)]
    return "\n".join(kept + ([line] if line else [])) + "\n"


def _crontab(line) -> None:
    current = subprocess.run(["crontab", "-l"], capture_output=True, text=True).stdout
    subprocess.run(["crontab", "-"], input=edit_crontab(current, line), text=True, check=True)


def install(time: str) -> str:
    data_dir = paths.data_dir()
    if platform.system() == "Darwin":
        PLIST.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["launchctl", "unload", str(PLIST)], capture_output=True)
        PLIST.write_text(plist_text(time, sys.executable, data_dir))
        subprocess.run(["launchctl", "load", str(PLIST)], check=True)
        return f"Scheduled every day at {time}. If your Mac is asleep then, it runs when it wakes."
    _crontab(cron_line(time, sys.executable, data_dir))
    return f"Scheduled every day at {time} (cron). Your computer needs to be on at that time."


def remove() -> str:
    if platform.system() == "Darwin":
        subprocess.run(["launchctl", "unload", str(PLIST)], capture_output=True)
        PLIST.unlink(missing_ok=True)
        return "Daily run turned off."
    _crontab(None)
    return "Daily run turned off."
