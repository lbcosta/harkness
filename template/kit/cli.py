"""Command line of the kit: `python3 -m kit <command>`."""

import argparse
import sys
from pathlib import Path

from kit import config
from kit.change import ChangeError, git, new_change
from kit.loop import Runner


def main(argv=None):
    parser = argparse.ArgumentParser(prog="kit")
    parser.add_argument("--root", default=".", help="project root (default: current folder)")
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("new", help="create changes/NNN/ and the branch change/NNN")
    new.add_argument("intent")
    new.add_argument("--fixes", help="number of the merged change this one fixes or reverts (M4)")
    advance = commands.add_parser("advance", help="run the next steps of a change")
    advance.add_argument("change")
    approve = commands.add_parser("approve", help="record a human approval of a change")
    approve.add_argument("change")
    approve.add_argument("--by", help="who approves (default: git user.name)")
    approve.add_argument("--false-block", action="append", default=[], metavar="FINDING",
                         help="mark a verifier finding (such as V2-F1) as wrong")
    args = parser.parse_args(argv)

    root = Path(args.root)
    try:
        # The configuration is checked before anything else runs (CA3), and
        # it is the base branch's, never a change branch's.
        base = config.load(root).project["merge"]["base_branch"]
        current = git(root, "branch", "--show-current")
        if current != base:
            raise ChangeError(f"run the kit from {base}; the current branch is {current or 'detached'}")
        settings = config.load(root, ref=base)
        if args.command == "new":
            change_id = new_change(root, settings, args.intent, fixes=args.fixes)
            print(f"change {change_id} created on branch change/{change_id}")
        elif args.command == "advance":
            state = Runner(root, settings).advance(args.change)
            print(f"change {int(args.change):03d}: {state}")
        elif args.command == "approve":
            approver = args.by or git(root, "config", "user.name")
            state = Runner(root, settings).approve(args.change, approver, args.false_block)
            print(f"change {int(args.change):03d}: {state}")
    except (config.ConfigError, ChangeError) as error:
        print(f"kit: {error}", file=sys.stderr)
        return 1
    return 0
