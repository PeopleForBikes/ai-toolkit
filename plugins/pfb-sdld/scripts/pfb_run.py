#!/usr/bin/env python3
"""Keep the record of an autonomous run of the pfb-sdld skills.

The skills hold the judgment; this script does what must be exact. It reads the
repository of the current folder and reaches no network.

Everything is stored under the folder given by ``--data``, outside any
repository, in ``runs/<owner>-<name>/<run ID>/``: ``run.json``, then one
``NN-<step>.json`` per saved result.

Usage::

    python3 -I pfb_run.py start --data DIR --skill S --source ISSUE_OR_SPEC --base REF
    python3 -I pfb_run.py branch RUN BRANCH --data DIR

Exit codes: 0 fine; 2 wrong use, or the script cannot run.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Sequence

SCHEMA = 1
MIN_PYTHON = (3, 10)

EXIT_OK = 0
EXIT_USAGE = 2

SKILLS = ("pfb-implement", "pfb-spec-implement")

RUN_ID = re.compile(r"\d{8}-\d{6}-[0-9a-f]{4}")
ISSUE = re.compile(r"#?([1-9][0-9]*)")
SPEC = re.compile(r"(?:[\w.-]+/)*specs/[0-9]{4}-[\w.-]+")
REMOTE = re.compile(r"(?:.*[/:])?([\w.-]+)/([\w.-]+?)(?:\.git)?/?")


class RunError(Exception):
    """A problem that ends the command, with the exit code that says which."""

    def __init__(self, message: str, code: int = EXIT_USAGE) -> None:
        super().__init__(message)
        self.code = code


def python_problem(version: Sequence[int]) -> Optional[str]:
    """
    Say why a Python version cannot run this script, if it cannot.

    Parameters
    ----------
    version : Sequence[int]
        The version, as in ``sys.version_info``.

    Returns
    -------
    Optional[str]
        The reason, or ``None`` when the version is recent enough.

    Examples
    --------
    >>> python_problem((3, 9, 6))
    'Python 3.10 or later is needed, and this is Python 3.9'
    >>> python_problem((3, 10, 0)) is None
    True
    """
    if tuple(version[:2]) >= MIN_PYTHON:
        return None
    return (
        f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or later is needed, "
        f"and this is Python {version[0]}.{version[1]}"
    )


def git(*arguments: str) -> str:
    """Return what a git command prints in the current folder."""
    try:
        done = subprocess.run(
            ["git", *arguments], capture_output=True, text=True, check=False
        )
    except OSError as error:
        raise RunError(f"git cannot run: {error}") from error
    if done.returncode != 0:
        reason = done.stderr.strip() or f"exit code {done.returncode}"
        raise RunError(f"git {arguments[0]} failed: {reason}")
    return done.stdout


def resolve_commit(ref: str) -> str:
    """Return the hash of the commit a ref names."""
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip()


def parse_remote(url: str) -> str:
    """
    Return the ``owner/name`` a remote's URL ends with.

    Parameters
    ----------
    url : str
        The URL, in the HTTPS or the SSH form.

    Returns
    -------
    str
        The repository.

    Examples
    --------
    >>> parse_remote("git@github.com:PeopleForBikes/ai-toolkit.git")
    'PeopleForBikes/ai-toolkit'
    >>> parse_remote("https://github.com/PeopleForBikes/.github")
    'PeopleForBikes/.github'
    >>> parse_remote("ssh://git@github.com/PeopleForBikes/ai-toolkit.git/")
    'PeopleForBikes/ai-toolkit'
    """
    match = REMOTE.fullmatch(url.strip())
    if match is None or {match[1], match[2]} & {".", ".."}:
        raise RunError("the URL of the remote origin does not name a repository")
    return f"{match[1]}/{match[2]}"


def parse_source(text: str) -> dict[str, str]:
    """
    Tell whether a run starts from an issue or from a specification.

    Parameters
    ----------
    text : str
        An issue number, or the path of a specification folder from the
        repository's root.

    Returns
    -------
    dict[str, str]
        The ``source`` of ``run.json``.

    Examples
    --------
    >>> parse_source("#1385")
    {'kind': 'issue', 'ref': '1385'}
    >>> parse_source("packages/lib/specs/0006-direct-osm-download/")
    {'kind': 'spec', 'ref': 'packages/lib/specs/0006-direct-osm-download'}
    """
    issue = ISSUE.fullmatch(text)
    if issue is not None:
        return {"kind": "issue", "ref": issue[1]}
    folder = text.rstrip("/")
    if SPEC.fullmatch(folder) and ".." not in folder.split("/"):
        return {"kind": "spec", "ref": folder}
    raise RunError(f"{text!r} is neither an issue number nor a specs/NNNN-name folder")


def read_record(path: Path) -> dict[str, Any]:
    """Read a JSON file this script wrote, and refuse a schema it does not know."""
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise RunError(f"{path.name} cannot be read: {error}") from error
    schema = record.get("schema") if isinstance(record, dict) else None
    if schema != SCHEMA or isinstance(schema, bool):
        raise RunError(f"{path.name} has the schema {schema!r}, not {SCHEMA}")
    return record


def write_record(path: Path, record: dict[str, Any]) -> None:
    """Write a JSON file whole or not at all, readable by its owner only."""
    draft = path.with_name(f".{path.name}.{os.getpid()}")
    try:
        with open(
            os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600),
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(record, file, indent=2, ensure_ascii=False)
            file.write("\n")
        os.replace(draft, path)
    except OSError as error:
        raise RunError(f"{path.name} cannot be written: {error}") from error


class Store:
    """The runs of the current repository, under the data folder."""

    def __init__(self, data: str) -> None:
        folder = Path(data)
        if not folder.is_absolute():
            raise RunError(f"--data must be an absolute path, not {data!r}")
        root = Path(git("rev-parse", "--show-toplevel").rstrip("\n")).resolve()
        if folder.resolve().is_relative_to(root):
            raise RunError("--data must be outside the repository")
        self.repository = parse_remote(git("remote", "get-url", "origin"))
        self.folder = folder / "runs" / self.repository.replace("/", "-")

    def run_folder(self, run: str) -> Path:
        """Return the folder of a run, which may not exist."""
        if RUN_ID.fullmatch(run) is None:
            raise RunError(f"{run!r} is not the ID of a run")
        return self.folder / run

    def read_run(self, run: str) -> dict[str, Any]:
        """Return the ``run.json`` of a run of this repository."""
        path = self.run_folder(run) / "run.json"
        if not path.is_file():
            raise RunError(f"there is no run {run} for {self.repository}")
        return read_record(path)

    def create_run(self, record: dict[str, Any]) -> None:
        """Create the folder of a new run and its ``run.json``."""
        folder = self.run_folder(record["id"])
        try:
            folder.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            folder.mkdir(mode=0o700)
        except OSError as error:
            raise RunError(f"the run cannot be stored: {error}") from error
        write_record(folder / "run.json", record)


def start(store: Store, options: argparse.Namespace) -> int:
    """Create a run and print its ID."""
    session = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not session:
        raise RunError("CLAUDE_CODE_SESSION_ID is not set: run this from Claude Code")
    resolve_commit(options.base)
    now = datetime.now(timezone.utc)
    run = f"{now:%Y%m%d-%H%M%S}-{secrets.token_hex(2)}"
    store.create_run(
        {
            "schema": SCHEMA,
            "id": run,
            "skill": options.skill,
            "source": parse_source(options.source),
            "repository": store.repository,
            "base": options.base,
            "branch": None,
            "sessions": [session],
            "started_at": f"{now:%Y-%m-%dT%H:%M:%SZ}",
            "limit_usd": None,
        }
    )
    print(run)
    return EXIT_OK


def branch(store: Store, options: argparse.Namespace) -> int:
    """Record the branch of a run."""
    record = store.read_run(options.run)
    resolve_commit(f"refs/heads/{options.branch}")
    record["branch"] = options.branch
    write_record(store.run_folder(options.run) / "run.json", record)
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    """Describe the commands and their arguments."""
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--data", required=True, help="the plugin's data folder")
    parser = argparse.ArgumentParser(
        prog="pfb_run.py", description="Keep the record of an autonomous run."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    command = commands.add_parser("start", parents=[common], help="create a run")
    command.add_argument("--skill", required=True, choices=SKILLS)
    command.add_argument("--source", required=True, help="issue number or spec folder")
    command.add_argument("--base", required=True, help="the ref the run starts from")
    command.set_defaults(action=start)

    command = commands.add_parser("branch", parents=[common], help="record the branch")
    command.add_argument("run")
    command.add_argument("branch")
    command.set_defaults(action=branch)
    return parser


def main(arguments: Optional[Sequence[str]] = None) -> int:
    """Run one command and return its exit code."""
    problem = python_problem(sys.version_info)
    if problem is not None:
        print(f"pfb_run: {problem}", file=sys.stderr)
        return EXIT_USAGE
    options = build_parser().parse_args(arguments)
    try:
        return options.action(Store(options.data), options)
    except RunError as error:
        print(f"pfb_run: {error}", file=sys.stderr)
        return error.code


if __name__ == "__main__":
    sys.exit(main())
