"""Stands in for `claude -p` in tests: reads RUN_DIR from the prompt and writes canned output."""
import json
import re
import sys
from pathlib import Path

prompt = next(a for a in sys.argv[1:] if "RUN_DIR=" in a)
run_dir = Path(re.search(r"RUN_DIR=(\S+)", prompt).group(1))
if "--fail" in sys.argv:
    sys.exit(1)
jobs = json.loads((run_dir / "new_jobs.json").read_text())
pick = jobs[0]
(run_dir / "picks.json").write_text(json.dumps([{
    "company": pick["company"], "role": pick["title"], "url": pick["url"], "location": pick["location"],
    "salary": "", "score": 8, "resume": str(run_dir / "resumes" / "x.pdf"), "why": "Great fit.",
    "gaps": "Wants Braze.", "work_location": "Fully remote in Europe"}]))
(run_dir / "digest.md").write_text("# Picks\n\n1. " + pick["title"] + "\n")
