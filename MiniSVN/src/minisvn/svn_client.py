from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .errors import MiniSVNError


@dataclass(frozen=True)
class CommandResult:
    stdout: str
    stderr: str
    returncode: int


@dataclass(frozen=True)
class StatusEntry:
    code: str
    path: str


class SVNClient:
    def __init__(self, working_dir: Path, svn_binary: str = "svn"):
        self.working_dir = working_dir.resolve()
        self.svn_binary = svn_binary

    def status(self, paths: list[str] | None = None) -> CommandResult:
        return self._run(["status", *(paths or [])])

    def status_entries(self, paths: list[str] | None = None) -> list[StatusEntry]:
        result = self.status(paths)
        return parse_status(result.stdout)

    def update(self, paths: list[str] | None = None, revision: str | None = None) -> CommandResult:
        command = ["update"]
        if revision:
            command.extend(["-r", revision])
        command.extend(paths or [])
        return self._run(command)

    def commit(self, message: str, paths: list[str] | None = None) -> CommandResult:
        return self._run(["commit", "-m", message, *(paths or [])])

    def revert(self, paths: list[str], recursive: bool = False) -> CommandResult:
        command = ["revert"]
        if recursive:
            command.append("--recursive")
        command.extend(paths)
        return self._run(command)

    def log(self, paths: list[str] | None = None, limit: int | None = None) -> CommandResult:
        command = ["log"]
        if limit is not None:
            command.extend(["--limit", str(limit)])
        command.extend(paths or [])
        return self._run(command)

    def diff(self, paths: list[str] | None = None) -> CommandResult:
        return self._run(["diff", *(paths or [])])

    def add(self, paths: list[str], parents: bool = False) -> CommandResult:
        command = ["add"]
        if parents:
            command.append("--parents")
        command.extend(paths)
        return self._run(command)

    def remove(self, paths: list[str], force: bool = False) -> CommandResult:
        command = ["delete"]
        if force:
            command.append("--force")
        command.extend(paths)
        return self._run(command)

    def resolve(self, paths: list[str], accept_type: str = "working") -> CommandResult:
        return self._run(["resolve", "--accept", accept_type, *paths])

    def ignore(self, paths: list[str]) -> CommandResult:
        import os as _os
        from collections import defaultdict

        by_parent: dict[str, list[str]] = defaultdict(list)
        for path_str in paths:
            p = (self.working_dir / path_str).resolve()
            try:
                rel_parent = str(p.parent.relative_to(self.working_dir))
            except ValueError:
                rel_parent = str(p.parent)
            if rel_parent == "." or rel_parent == "":
                rel_parent = "."
            by_parent[rel_parent].append(p.name)

        results: list[str] = []
        for parent, patterns in by_parent.items():
            existing = self._try_run(["propget", "svn:ignore", parent])
            existing_patterns = existing.stdout.strip()
            new_lines = existing_patterns.splitlines() if existing_patterns else []
            for pat in patterns:
                if pat not in new_lines:
                    new_lines.append(pat)
            if not new_lines:
                continue
            new_value = "\n".join(new_lines)
            self._run(["propset", "svn:ignore", new_value, parent])
            results.append(f"Ignored {len(patterns)} pattern(s) in {parent}")

        return CommandResult("\n".join(results) + "\n" if results else "Nothing to ignore\n", "", 0)

    def cleanup(self) -> CommandResult:
        return self._run(["cleanup"])

    def delete_local(self, paths: list[str]) -> CommandResult:
        import os as _os
        import shutil as _shutil

        removed: list[str] = []
        failed: list[str] = []
        for path_str in paths:
            p = (self.working_dir / path_str).resolve()
            try:
                if p.is_dir():
                    _shutil.rmtree(p)
                elif p.is_file() or p.is_symlink():
                    p.unlink()
                else:
                    failed.append(f"{path_str}: not found")
                    continue
                removed.append(path_str)
            except OSError as exc:
                failed.append(f"{path_str}: {exc}")

        out = ""
        if removed:
            out += "Deleted:\n" + "\n".join(f"  {r}" for r in removed) + "\n"
        if failed:
            out += "Failed:\n" + "\n".join(f"  {f}" for f in failed) + "\n"
        return CommandResult(out, "", 0 if not failed else 1)

    def _run(self, args: list[str]) -> CommandResult:
        if shutil.which(self.svn_binary) is None:
            raise MiniSVNError("svn command not found. Install Subversion first, for example: brew install subversion")

        completed = subprocess.run(
            [self.svn_binary, *args],
            cwd=self.working_dir,
            text=True,
            capture_output=True,
            check=False,
        )
        if completed.returncode != 0:
            message = completed.stderr.strip() or completed.stdout.strip() or f"svn exited with code {completed.returncode}"
            raise MiniSVNError(message)
        return CommandResult(completed.stdout, completed.stderr, completed.returncode)

    def _try_run(self, args: list[str]) -> CommandResult:
        if shutil.which(self.svn_binary) is None:
            raise MiniSVNError("svn command not found. Install Subversion first, for example: brew install subversion")
        completed = subprocess.run(
            [self.svn_binary, *args],
            cwd=self.working_dir,
            text=True,
            capture_output=True,
            check=False,
        )
        return CommandResult(completed.stdout, completed.stderr, completed.returncode)


def parse_status(output: str) -> list[StatusEntry]:
    entries: list[StatusEntry] = []
    for line in output.splitlines():
        if not line:
            continue
        code = line[:7].rstrip() or line[:1]
        path = line[8:].strip() if len(line) > 8 else line[1:].strip()
        entries.append(StatusEntry(code=code, path=path))
    return entries
