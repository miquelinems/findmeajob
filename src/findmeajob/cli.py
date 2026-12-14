"""The findmeajob command."""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

from findmeajob import __version__, paths, profile, tracker
from findmeajob.resume import pdf, validate


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="findmeajob", description="A raccoon that digs through job boards for you.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command")
    for name, help_text in [("setup", "create your data folder and install the skills"),
                            ("scan", "find new matching jobs"),
                            ("daily", "scan, rank with your AI, tailor resumes, update the tracker"),
                            ("rules", "print where the voice and no-invention rules live")]:
        sub.add_parser(name, help=help_text)
    sc = sub.add_parser("schedule", help="run the daily job every morning")
    sc.add_argument("--time", help="HH:MM, default from config.yaml")
    sc.add_argument("--off", action="store_true", help="stop the daily run")
    t = sub.add_parser("track", help="show or update your tracker")
    t.add_argument("status", nargs="?", choices=["applied", "rejected"])
    t.add_argument("company", nargs="?")
    t.add_argument("--role", default="")
    r = sub.add_parser("resume", help="build a resume from a spec (JSON)")
    r.add_argument("spec")
    r.add_argument("--out", default=".")
    return p


def cmd_resume(args, data) -> int:
    try:
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    except OSError:
        print(f"Can't read {args.spec}.")
        return 1
    except ValueError as e:
        print(f"{args.spec} isn't valid JSON: {e}")
        return 1
    versions = (data["facts"].get("versions") or {})
    if spec.get("base") not in versions:
        print(f"REJECTED:\n- unknown base version: {spec.get('base')} (have: {', '.join(versions) or 'none yet, run the setup skill'})")
        return 1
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
    except pdf.ChromeFailed as e:
        print(f"Chrome couldn't make the PDF ({e}). Close any stuck Chrome windows and try again.", file=sys.stderr)
        return 2
    except pdf.TooLong as e:
        print(f"REJECTED:\n- {e.args[0]} pages, cut facts to fit {pdf.MAX_PAGES}")
        return 1
    print(f"OK {out} ({pdf.page_count(out)} pages)")
    return 0


def cmd_track(args, data) -> int:
    path = data["dir"] / "tracker.csv"
    if args.status:
        if not args.company:
            print("Which company? Example: findmeajob track applied Acme --role growth", file=sys.stderr)
            return 2
        n = tracker.mark(path, args.status, args.company, args.role)
        print(f"Updated {n} row(s).")
        return 0 if n else 1
    for r in tracker.read(path):
        if r["Status"] != "Rejected":
            print(f"{r['Status'] or '-':9} {r['Company']} | {r['Role']} | follow up {r['Follow up on'] or '-'}")
    return 0


def cmd_scan(args, data) -> int:
    from findmeajob import scan
    result = scan.run(data["dir"], date.today())
    print(f"scanned {result['scanned']} jobs, {len(result['jobs'])} new matches")
    if result["failed_sources"]:
        print("sources that failed: " + ", ".join(result["failed_sources"]))
    return 0


def cmd_daily(args, data) -> int:
    from findmeajob import daily
    result = daily.run(data["dir"], date.today())
    messages = {"no_jobs": "No new matching jobs today.",
                "ranked": f"{len(result['picks'])} new jobs to apply to. Open {data['dir'] / 'latest.md'}",
                "unranked": "New jobs found, but your AI didn't rank them. See latest.md",
                "agent_failed": "The AI step failed. These jobs will be retried tomorrow. See latest.md"}
    print(messages[result["status"]])
    return 0


def cmd_schedule(args, data) -> int:
    from findmeajob import schedule
    try:
        print(schedule.remove() if args.off else schedule.install(args.time or data["config"]["time"], data["config"]["agent"]))
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    return 0


COMMANDS = {"schedule": cmd_schedule, "resume": cmd_resume, "track": cmd_track, "scan": cmd_scan, "daily": cmd_daily}


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    if not args.command:
        _parser().print_help()
        return 0
    if args.command == "rules":
        print(Path(__file__).parent / "rules")
        return 0
    if args.command == "setup":
        from findmeajob import setup_cmd
        if setup_cmd.is_set_up():
            setup_cmd.install_skills()
            print(f"You're already set up in {paths.data_dir()}. Skills updated.\n"
                  "To change answers, edit profile.yaml there. To start over, move that folder away and run setup again.")
            return 0
        try:
            answers = setup_cmd.ask()
        except (KeyboardInterrupt, EOFError):
            print("\nSetup stopped. Run findmeajob setup again whenever you're ready.", file=sys.stderr)
            return 1
        data_dir = setup_cmd.run(answers)
        print(f"\nDone! Your files are in {data_dir}\n\nNext: open Claude Code and say: set me up\n"
              "It will ask for your resume, your LinkedIn PDF and a few things you wrote.\n"
              "Then run: findmeajob schedule   (fresh jobs every morning)")
        return 0
    try:
        data = profile.load(paths.data_dir())
    except profile.NotSetUp:
        print('Run "findmeajob setup" first.', file=sys.stderr)
        return 2
    handler = COMMANDS.get(args.command)
    return handler(args, data) if handler else 0
