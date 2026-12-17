"""Command line of the kit: `python3 -m kit <command>`."""

import argparse
import sys
from pathlib import Path

from kit import config
from kit.change import ChangeError, new_change


def main(argv=None):
    parser = argparse.ArgumentParser(prog="kit")
    parser.add_argument("--root", default=".", help="project root (default: current folder)")
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("new", help="create changes/NNN/ and the branch change/NNN")
    new.add_argument("intent")
    args = parser.parse_args(argv)

    root = Path(args.root)
    try:
        # The configuration is checked before anything else runs (CA3).
        settings = config.load(root)
        if args.command == "new":
            change_id = new_change(root, settings, args.intent)
            print(f"change {change_id} created on branch change/{change_id}")
    except (config.ConfigError, ChangeError) as error:
        print(f"kit: {error}", file=sys.stderr)
        return 1
    return 0
