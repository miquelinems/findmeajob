"""The findmeajob command."""
import argparse
import sys

from findmeajob import __version__, paths, profile


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="findmeajob", description="A raccoon that digs through job boards for you.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command")
    for name, help_text in [("setup", "create your data folder and install the skills"),
                            ("scan", "find new matching jobs"),
                            ("daily", "scan, rank with your AI, tailor resumes, update the tracker"),
                            ("resume", "build a resume from a spec"),
                            ("track", "show or update your tracker"),
                            ("schedule", "run the daily job every morning")]:
        sub.add_parser(name, help=help_text)
    return p


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    if not args.command:
        _parser().print_help()
        return 0
    try:
        profile.load(paths.data_dir())
    except profile.NotSetUp:
        print('Run "findmeajob setup" first.', file=sys.stderr)
        return 2
    return 0
