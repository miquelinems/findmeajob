"""Fails if the repo contains personal data: private strings, real emails or em dashes.

Usage: FINDMEAJOB_PRIVATE="name,city,email" python scripts/privacy_check.py [path]
Keep the private list out of the repo (a shell profile or a CI secret).
"""
import os
import re
import subprocess
import sys
from pathlib import Path

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
ALLOWED_EMAIL_DOMAINS = ("example.com", "anthropic.com")
SKIP_DIRS = {".git", ".venv", ".superpowers", "__pycache__", ".pytest_cache", "node_modules"}
EXEMPT = ("tests/fixtures/",)  # recorded public job postings: their emails and dashes are not ours


def files(root: Path):
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True, check=True).stdout
        listed = [root / f for f in out.splitlines()]
        if listed:
            return listed
    except Exception:
        pass
    return [p for p in root.rglob("*") if p.is_file() and not SKIP_DIRS & set(p.parts)]


def main(root: Path) -> int:
    private = [s.strip().lower() for s in os.environ.get("FINDMEAJOB_PRIVATE", "").split(",") if s.strip()]
    problems = []
    for path in files(root):
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        rel = path.relative_to(root).as_posix()
        low = text.lower()
        problems += [f"{rel}: private string '{s}'" for s in private if s in low]
        if not rel.startswith(EXEMPT):
            problems += [f"{rel}: email {e}" for e in set(EMAIL.findall(text))
                         if not e.lower().rstrip(".").endswith(ALLOWED_EMAIL_DOMAINS)]
        if "\u2014" in text and not rel.startswith(EXEMPT):
            problems.append(f"{rel}: em dash")
    for p in problems:
        print(p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()))
