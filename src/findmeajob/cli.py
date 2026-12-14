"""The findmeajob command."""
import argparse
import json
import sys
from pathlib import Path

from findmeajob import __version__, paths, profile
from findmeajob.resume import pdf, validate


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="findmeajob", description="A raccoon that digs through job boards for you.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command")
    for name, help_text in [("setup", "create your data folder and install the skills"),
                            ("scan", "find new matching jobs"),
                            ("daily", "scan, rank with your AI, tailor resumes, update the tracker"),
                            ("track", "show or update your tracker"),
                            ("schedule", "run the daily job every morning")]:
        sub.add_parser(name, help=help_text)
    r = sub.add_parser("resume", help="build a resume from a spec (JSON)")
    r.add_argument("spec")
    r.add_argument("--out", default=".")
    return p


def cmd_resume(args, data) -> int:
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    resume = validate.merge(spec, data)
    errors = validate.check(resume, data)
    if errors:
        print("REJECTED:\n" + "\n".join(f"- {e}" for e in errors))
        return 1
    try:
        out = pdf.build(spec.get("name", spec["base"]), resume, data, args.out)
    except pdf.NoChrome:
        print("Can't make a PDF: Install Google Chrome or Chromium, then try again.", file=sys.stderr)
        return 2
    except pdf.TooLong as e:
        print(f"REJECTED:\n- {e.args[0]} pages, cut facts to fit {pdf.MAX_PAGES}")
        return 1
    print(f"OK {out} ({pdf.page_count(out)} pages)")
    return 0


COMMANDS = {"resume": cmd_resume}


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    if not args.command:
        _parser().print_help()
        return 0
    try:
        data = profile.load(paths.data_dir())
    except profile.NotSetUp:
        print('Run "findmeajob setup" first.', file=sys.stderr)
        return 2
    handler = COMMANDS.get(args.command)
    return handler(args, data) if handler else 0
