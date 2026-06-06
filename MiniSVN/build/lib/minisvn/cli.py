from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .errors import MiniSVNError
from .svn_client import CommandResult, SVNClient


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="minisvn",
        description="A small SVN command wrapper for building a MiniSVN desktop client.",
    )
    parser.add_argument(
        "-C",
        "--working-copy",
        default=".",
        help="working copy directory to run svn in, defaults to current directory",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    status_parser = subparsers.add_parser("status", help="run svn status")
    status_parser.add_argument("paths", nargs="*")

    update_parser = subparsers.add_parser("update", help="run svn update")
    update_parser.add_argument("paths", nargs="*")
    update_parser.add_argument("-r", "--revision")

    commit_parser = subparsers.add_parser("commit", help="run svn commit")
    commit_parser.add_argument("paths", nargs="*")
    commit_parser.add_argument("-m", "--message", required=True)

    revert_parser = subparsers.add_parser("revert", help="run svn revert")
    revert_parser.add_argument("paths", nargs="+")
    revert_parser.add_argument("-R", "--recursive", action="store_true")

    log_parser = subparsers.add_parser("log", help="run svn log")
    log_parser.add_argument("paths", nargs="*")
    log_parser.add_argument("-l", "--limit", type=int)

    diff_parser = subparsers.add_parser("diff", help="run svn diff")
    diff_parser.add_argument("paths", nargs="*")

    add_parser = subparsers.add_parser("add", help="run svn add")
    add_parser.add_argument("paths", nargs="+")
    add_parser.add_argument("--parents", action="store_true", help="add intermediate parents")

    remove_parser = subparsers.add_parser("remove", help="run svn delete")
    remove_parser.add_argument("paths", nargs="+")
    remove_parser.add_argument("--force", action="store_true")

    resolve_parser = subparsers.add_parser("resolve", help="run svn resolve")
    resolve_parser.add_argument("paths", nargs="+")
    resolve_parser.add_argument(
        "--accept",
        default="working",
        choices=["base", "working", "mine-conflict", "theirs-conflict", "mine-full", "theirs-full"],
    )

    ignore_parser = subparsers.add_parser("ignore", help="add path patterns to svn:ignore")
    ignore_parser.add_argument("paths", nargs="+")

    subparsers.add_parser("cleanup", help="run svn cleanup")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    client = SVNClient(Path(args.working_copy))

    try:
        result = _dispatch(client, args)
        _write_result(result)
        return 0
    except MiniSVNError as exc:
        print(f"minisvn: {exc}", file=sys.stderr)
        return 1


def _dispatch(client: SVNClient, args: argparse.Namespace) -> CommandResult:
    if args.command == "status":
        return client.status(args.paths)
    if args.command == "update":
        return client.update(args.paths, args.revision)
    if args.command == "commit":
        return client.commit(args.message, args.paths)
    if args.command == "revert":
        return client.revert(args.paths, args.recursive)
    if args.command == "log":
        return client.log(args.paths, args.limit)
    if args.command == "diff":
        return client.diff(args.paths)
    if args.command == "add":
        return client.add(args.paths, args.parents)
    if args.command == "remove":
        return client.remove(args.paths, args.force)
    if args.command == "resolve":
        return client.resolve(args.paths, args.accept)
    if args.command == "ignore":
        return client.ignore(args.paths)
    if args.command == "cleanup":
        return client.cleanup()
    raise MiniSVNError(f"unknown command: {args.command}")


def _write_result(result: CommandResult) -> None:
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
