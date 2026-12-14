"""Runs `findmeajob daily` every morning: launchd on macOS, cron on Linux."""
import platform
import plistlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

from findmeajob import paths

LABEL = "com.findmeajob.daily"
PLIST = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
TAG = "# findmeajob"


def parse_time(text: str):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", str(text or ""))
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        raise ValueError(f"Time must look like 08:47, got {text!r}")
    return int(m.group(1)), int(m.group(2))


BASE_PATH = ["/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"]


def _path(extra_path) -> str:
    """Scheduled jobs start with a bare PATH, so add where the AI CLI and pip scripts live."""
    dirs = list(extra_path) + [str(Path.home() / ".local" / "bin")] + BASE_PATH
    return ":".join(dict.fromkeys(dirs))


def agent_dirs(agent) -> list:
    found = shutil.which(agent[0]) if agent else None
    return [str(Path(found).parent)] if found else []


def plist_text(time: str, python: str, data_dir: Path, extra_path=()) -> str:
    hour, minute = parse_time(time)
    log = str(Path(data_dir) / "daily.log")
    return plistlib.dumps({
        "Label": LABEL,
        "ProgramArguments": [python, "-m", "findmeajob", "daily"],
        "EnvironmentVariables": {"PATH": _path(extra_path), "FINDMEAJOB_HOME": str(data_dir)},
        "StartCalendarInterval": {"Hour": hour, "Minute": minute},
        "StandardOutPath": log, "StandardErrorPath": log,
    }).decode()


def cron_line(time: str, python: str, data_dir: Path, extra_path=()) -> str:
    hour, minute = parse_time(time)
    return f"{minute} {hour} * * * PATH={_path(extra_path)} FINDMEAJOB_HOME={data_dir} {python} -m findmeajob daily {TAG}"


def edit_crontab(current: str, line) -> str:
    kept = [l for l in current.splitlines() if not l.rstrip().endswith(TAG)]
    return "\n".join(kept + ([line] if line else [])) + "\n"


def _crontab(line) -> None:
    current = subprocess.run(["crontab", "-l"], capture_output=True, text=True).stdout
    subprocess.run(["crontab", "-"], input=edit_crontab(current, line), text=True, check=True)


def install(time: str, agent=None) -> str:
    data_dir = paths.data_dir()
    extra = agent_dirs(agent)
    warning = "" if extra or not agent else f"\nHeads up: `{agent[0]}` isn't on your PATH, so mornings will be unranked until it is."
    if platform.system() == "Darwin":
        PLIST.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["launchctl", "unload", str(PLIST)], capture_output=True)
        PLIST.write_text(plist_text(time, sys.executable, data_dir, extra))
        subprocess.run(["launchctl", "load", str(PLIST)], check=True)
        return f"Scheduled every day at {time}. If your Mac is asleep then, it runs when it wakes." + warning
    _crontab(cron_line(time, sys.executable, data_dir, extra))
    return f"Scheduled every day at {time} (cron). Your computer needs to be on at that time." + warning


def remove() -> str:
    if platform.system() == "Darwin":
        subprocess.run(["launchctl", "unload", str(PLIST)], capture_output=True)
        PLIST.unlink(missing_ok=True)
        return "Daily run turned off."
    _crontab(None)
    return "Daily run turned off."
