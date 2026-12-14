"""Loads the user's profile.yaml, facts.yaml and config.yaml."""
from pathlib import Path

import yaml

CONFIG_DEFAULTS = {
    "agent": ["claude", "-p"],
    "agent_tools": ["Read", "Write", "Bash(findmeajob resume:*)"],
    "time": "08:47",
    "max_picks": 5,
    "min_score": 6,
    "max_jobs_to_agent": 200,
}


class NotSetUp(Exception):
    """The data folder or its profile is missing."""


def _yaml(path: Path) -> dict:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def load(data_dir: Path) -> dict:
    data_dir = Path(data_dir)
    if not (data_dir / "profile.yaml").exists():
        raise NotSetUp(str(data_dir))
    return {
        "dir": data_dir,
        "profile": _yaml(data_dir / "profile.yaml"),
        "facts": _yaml(data_dir / "facts.yaml"),
        "config": {**CONFIG_DEFAULTS, **_yaml(data_dir / "config.yaml")},
    }
