"""Where the user's data lives. Never inside the repo."""
import os
from pathlib import Path


def data_dir() -> Path:
    env = os.environ.get("FINDMEAJOB_HOME")
    return Path(env) if env else Path.home() / "findmeajob-data"
