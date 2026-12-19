#!/usr/bin/env python3
"""Keep the record of an autonomous run of the pfb-sdld skills.

The skills hold the judgment; this script does what must be exact. It reads the
repository of the current folder and reaches no network.

Everything is stored under the folder given by ``--data``, outside any
repository, in ``runs/<owner>-<name>/<run ID>/``: ``run.json``, then one
``NN-<step>.json`` per saved result.

``start`` and ``branch`` also print what the user must see, the start message and
the brief: agents skip a message that no later step needs.

Usage::

    python3 -I pfb_run.py start --data DIR --skill S --source ISSUE_OR_SPEC --base REF
    python3 -I pfb_run.py branch RUN BRANCH --brief BRIEF.md --data DIR
    python3 -I pfb_run.py save RUN --file RESULT.json --data DIR
    python3 -I pfb_run.py load RUN STEP --data DIR
    python3 -I pfb_run.py load STEP --branch BRANCH --data DIR
    python3 -I pfb_run.py sensitive --base REF --data DIR

Exit codes: 0 fine; 2 wrong use, or the script cannot run; 4 too many decisions
in the run; 5 the result is missing, or is not for the current commit; 6 the
branch changes security-sensitive files.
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
from typing import Any, Callable, Iterator, Optional, Sequence

SCHEMA = 1
MIN_PYTHON = (3, 10)
MAX_DECISIONS = 3

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_DECISIONS = 4
EXIT_RESULT = 5
EXIT_SENSITIVE = 6

SKILLS = ("pfb-implement", "pfb-spec-implement")
STEPS = ("implement", "review", "fix", "verify")
STOP_REASONS = (
    "size",
    "decision",
    "sensitive",
    "scope",
    "requirement",
    "covered",
    "dependency",
    "quality",
    "cost",
    "findings",
    "no-result",
)
LEVELS = ("low", "medium", "high")

# The files that hold or control credentials, permissions, agent instructions, CI
# or Git hooks in most repositories. A path is sensitive when one of these names
# is a folder in it or its last part, at any depth and whatever the case: macOS
# and Windows open claude.md as CLAUDE.md.
SENSITIVE_NAMES = (
    ".claude",
    "CLAUDE.md",
    "AGENTS.md",
    "SKILL.md",
    "skills",
    "agents",
    "claude/settings",
    "nono",
    ".github/workflows",
    ".github/actions",
    ".husky",
    ".githooks",
    "lefthook.yml",
    ".pre-commit-config.yaml",
    ".env",
    "secrets",
)

RUN_ID = re.compile(r"\d{8}-\d{6}-[0-9a-f]{4}")
ISSUE = re.compile(r"#?([1-9][0-9]*)")
SPEC = re.compile(r"(?:[\w.-]+/)*specs/[0-9]{4}-[\w.-]+")
COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
RESULT_FILE = re.compile(r"([0-9]{2,})-([a-z]+)\.json")
REMOTE = re.compile(r"(?:.*[/:])?([\w.-]+)/([\w.-]+?)(?:\.git)?/?")


START_MESSAGE = """
**The run has started.** {run}, on {source}, based on {base} at {commit:.7}.

- Nothing more is asked until the push. Write at any time to correct the run or
  to end it.
- No cost limit applies.
- If this session does not skip permission prompts, a command that the settings
  do not allow makes the run wait. `just nono-claude-danger`, from the ai-toolkit
  repository, starts a session that does not wait."""

# A check reads a value of a result and yields each problem it finds, naming the
# field: an agent corrects the form of its result from this list.
Check = Callable[[Any, str], Iterator[str]]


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


def text(value: Any, where: str) -> Iterator[str]:
    """Check for a text that is not empty."""
    if not isinstance(value, str) or not value.strip():
        yield f"{where}: a text is needed"


def flag(value: Any, where: str) -> Iterator[str]:
    """Check for true or false."""
    if not isinstance(value, bool):
        yield f"{where}: true or false is needed"


def commit(value: Any, where: str) -> Iterator[str]:
    """Check for the full hash of a commit."""
    if not isinstance(value, str) or COMMIT.fullmatch(value) is None:
        yield f"{where}: the full hash of a commit is needed"


def one_of(*choices: str) -> Check:
    """Make a check for one of a few words."""

    def check(value: Any, where: str) -> Iterator[str]:
        if not isinstance(value, str) or value not in choices:
            yield f"{where}: one of {', '.join(choices)} is needed"

    return check


def list_of(item: Check) -> Check:
    """Make a check for a list, which can be empty, of values of one form."""

    def check(value: Any, where: str) -> Iterator[str]:
        if not isinstance(value, list):
            yield f"{where}: a list is needed"
            return
        for index, entry in enumerate(value):
            yield from item(entry, f"{where}[{index}]")

    return check


def fields(value: Any, where: str, needed: dict[str, Check]) -> Iterator[str]:
    """Check an object that has exactly the needed fields."""
    if not isinstance(value, dict):
        yield f"{where or 'result'}: an object is needed"
        return
    prefix = f"{where}." if where else ""
    for name in value.keys() - needed.keys():
        yield f"{prefix}{name}: not expected here"
    for name, check in needed.items():
        if name in value:
            yield from check(value[name], prefix + name)
        else:
            yield f"{prefix}{name}: missing"


def get(value: Any, name: str) -> Any:
    """Read a field of something that may not be an object."""
    return value.get(name) if isinstance(value, dict) else None


def decision(value: Any, where: str) -> Iterator[str]:
    """Check a decision the run made alone."""
    needed: dict[str, Check] = {
        "question": text,
        "why": text,
        "options": list_of(text),
        "chosen": text,
        "reason": text,
        "confidence": one_of(*LEVELS),
        "reversal_cost": one_of(*LEVELS),
        "would_change_if": text,
        "where": text,
    }
    yield from fields(value, where, needed)
    options = get(value, "options")
    if isinstance(options, list) and len(options) < 2:
        yield f"{where}.options: at least two options are needed"


def finding(value: Any, where: str) -> Iterator[str]:
    """Check a finding of a review; a disputed one gives its reason."""
    needed: dict[str, Check] = {
        "title": text,
        "class": one_of("branch", "older", "dependency", "none", "unclear"),
        "where": text,
        "scenario": text,
        "expected": text,
        "vulnerability": flag,
        "status": one_of("open", "fixed", "disputed"),
    }
    if get(value, "status") == "disputed":
        needed["reason"] = text
    yield from fields(value, where, needed)


def anything(value: Any, where: str) -> Iterator[str]:
    """Check for any text, even an empty one."""
    if not isinstance(value, str):
        yield f"{where}: a text is needed"


def criterion(value: Any, where: str) -> Iterator[str]:
    """Check an acceptance criterion; one that was not run gives its reason."""
    not_run = get(value, "result") == "not-run"
    needed: dict[str, Check] = {
        "id": text,
        "text": text,
        "method": text,
        "expected": text,
        "observed": anything if not_run else text,
        "result": one_of("passed", "failed", "not-run"),
    }
    if not_run:
        needed["reason"] = text
    yield from fields(value, where, needed)


def stop(value: Any, where: str) -> Iterator[str]:
    """Check the reason of a hard stop."""
    yield from fields(value, where, {"reason": one_of(*STOP_REASONS), "message": text})


def quality(value: Any, where: str) -> Iterator[str]:
    """Check the quality command and its last result."""
    needed = {"command": text, "result": one_of("passed", "failed")}
    yield from fields(value, where, needed)


def or_null(check: Check) -> Check:
    """Make a check that also accepts null."""
    return lambda value, where: iter(()) if value is None else check(value, where)


def result_problems(result: Any) -> list[str]:
    """
    List what is wrong in the form of a step's result.

    Parameters
    ----------
    result : Any
        The result, as read from JSON.

    Returns
    -------
    list[str]
        One line per problem, which names the field; empty for a valid result.

    Examples
    --------
    >>> result_problems({"schema": 2})[0]
    'schema: 2 is not known, 1 is'
    >>> result_problems([])
    ['result: an object is needed']
    """
    schema = get(result, "schema")
    if isinstance(result, dict) and (schema != SCHEMA or isinstance(schema, bool)):
        return [f"schema: {schema!r} is not known, {SCHEMA} is"]
    # The step and the outcome say which other fields are needed.
    kind: dict[str, Check] = {
        "step": one_of(*STEPS),
        "outcome": one_of("done", "stopped"),
    }
    if isinstance(result, dict):
        known = {name: result[name] for name in kind if name in result}
        problems = list(fields(known, "", kind))
        if problems:
            return problems
    stopped = get(result, "outcome") == "stopped"
    needed: dict[str, Check] = {
        **kind,
        "schema": lambda value, where: iter(()),
        "commit": commit,
        "decisions": list_of(decision),
        "findings": list_of(finding),
        "criteria": list_of(criterion),
        "open": list_of(text),
        "learnings": list_of(text),
    }
    if stopped:
        needed["stop"] = stop
    if get(result, "step") == "implement":
        # A run can stop before it wrote the brief or ran the quality command.
        needed["brief"] = or_null(text) if stopped else text
        needed["quality"] = or_null(quality) if stopped else quality
    problems = list(fields(result, "", needed))
    failed = get(get(result, "quality"), "result") == "failed"
    if failed and not stopped and "quality" in needed:
        problems.append("quality.result: a step that is done passed this command")
    return problems


def count_decisions(results: Sequence[dict[str, Any]]) -> int:
    """
    Count the decisions of a run's results, each question once.

    A step saved again, for a new commit, repeats its decisions: they are not
    new ones.

    Parameters
    ----------
    results : Sequence[dict[str, Any]]
        Valid results.

    Returns
    -------
    int
        The number of different questions, spacing and case aside.

    Examples
    --------
    >>> first = {"decisions": [{"question": "Which case?"}]}
    >>> again = {"decisions": [{"question": "which  case?"}, {"question": "Where?"}]}
    >>> count_decisions([first, again])
    2
    """
    questions = {
        " ".join(entry["question"].split()).casefold()
        for result in results
        for entry in result["decisions"]
    }
    return len(questions)


def is_sensitive(path: str) -> bool:
    """
    Tell whether a path is one of the common security-sensitive files.

    Parameters
    ----------
    path : str
        A path from the repository's root, as git prints it.

    Returns
    -------
    bool
        True for a path that only a person may change.

    Examples
    --------
    >>> is_sensitive("packages/lib/CLAUDE.md")
    True
    >>> is_sensitive("config/.env.production")
    True
    >>> is_sensitive("src/agents.py")
    False
    """
    # Slashes on both sides, so that a name only matches whole parts of a path.
    folded = f"/{path}/".casefold()
    if any(f"/{name}/".casefold() in folded for name in SENSITIVE_NAMES):
        return True
    return any(part.startswith(".env.") for part in folded.split("/"))


def read_text(path: str, name: str) -> str:
    """Read a file the agent wrote, which must hold some text."""
    try:
        content = Path(path).read_text(encoding="utf-8").strip()
    except (OSError, ValueError) as error:
        raise RunError(f"{name} cannot be read: {error}") from error
    if not content:
        raise RunError(f"{name} is empty")
    return content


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

    def result_files(self, run: str) -> list[tuple[int, str, Path]]:
        """List the saved results of a run: number, step and file, in order."""
        found = []
        for path in self.run_folder(run).iterdir():
            match = RESULT_FILE.fullmatch(path.name)
            if match is not None:
                found.append((int(match[1]), match[2], path))
        return sorted(found)

    def runs_of_branch(self, name: str) -> list[str]:
        """List the runs recorded for a branch, the latest first."""
        found = []
        for path in self.folder.glob("*/run.json"):
            try:
                record = read_record(path)
            except RunError:
                continue  # Written by another version: it has no result to give.
            if record.get("branch") == name and record.get("id") == path.parent.name:
                found.append(path.parent.name)
        return sorted(found, reverse=True)


def start(store: Store, options: argparse.Namespace) -> int:
    """Create a run, then print its ID and the start message."""
    session = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not session:
        raise RunError("CLAUDE_CODE_SESSION_ID is not set: run this from Claude Code")
    base = resolve_commit(options.base)
    source = parse_source(options.source)
    now = datetime.now(timezone.utc)
    run = f"{now:%Y%m%d-%H%M%S}-{secrets.token_hex(2)}"
    store.create_run(
        {
            "schema": SCHEMA,
            "id": run,
            "skill": options.skill,
            "source": source,
            "repository": store.repository,
            "base": options.base,
            "branch": None,
            "brief": None,
            "sessions": [session],
            "started_at": f"{now:%Y-%m-%dT%H:%M:%SZ}",
            "limit_usd": None,
        }
    )
    name = f"#{source['ref']}" if source["kind"] == "issue" else source["ref"]
    print(run)
    print(START_MESSAGE.format(run=run, source=name, base=options.base, commit=base))
    return EXIT_OK


def branch(store: Store, options: argparse.Namespace) -> int:
    """Record the branch of a run, with the brief of an issue, and print the brief."""
    record = store.read_run(options.run)
    resolve_commit(f"refs/heads/{options.branch}")
    brief = None
    if record["source"]["kind"] == "issue":
        if options.brief is None:
            raise RunError(
                "--brief is needed: write the brief of the issue to a file, before "
                "any code"
            )
        brief = read_text(options.brief, "the brief")
    elif options.brief is not None:
        raise RunError("--brief is for an issue: a specification is its own brief")
    record["branch"] = options.branch
    record["brief"] = brief
    write_record(store.run_folder(options.run) / "run.json", record)
    if brief is not None:
        print(brief)
    return EXIT_OK


def save(store: Store, options: argparse.Namespace) -> int:
    """Check a step's result, store it and print the name of its file."""
    record = store.read_run(options.run)
    try:
        result = json.loads(read_text(options.file, "the result"))
    except ValueError as error:
        raise RunError(f"the result cannot be read: {error}") from error
    problems = result_problems(result)
    if problems:
        raise RunError("the result is not valid:\n- " + "\n- ".join(problems))
    if result["outcome"] == "done" and record["branch"] is None:
        raise RunError(
            "the run has no branch: record it with the branch command, which also "
            "shows the user the brief of an issue"
        )
    files = store.result_files(options.run)
    earlier = [read_record(path) for _, _, path in files]
    decisions = count_decisions([*earlier, result])
    if decisions > MAX_DECISIONS:
        raise RunError(
            f"this makes {decisions} decisions in the run, and {MAX_DECISIONS} is the "
            "most: the result is not saved, and the run must stop",
            EXIT_DECISIONS,
        )
    number = files[-1][0] + 1 if files else 1
    name = f"{number:02}-{result['step']}.json"
    saved_at = f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}"
    write_record(
        store.run_folder(options.run) / name, {**result, "saved_at": saved_at}
    )
    print(name)
    return EXIT_OK


def load(store: Store, options: argparse.Namespace) -> int:
    """Print the last result of a step, if it covers the current commit."""
    if (options.run is None) == (options.branch is None):
        raise RunError("give either the ID of a run or --branch")
    if options.run is not None:
        store.read_run(options.run)
        runs = [options.run]
    else:
        runs = store.runs_of_branch(options.branch)
    for run in runs:
        files = store.result_files(run)
        paths = [path for _, step, path in files if step == options.step]
        if paths:
            break
    else:
        raise RunError(f"there is no {options.step} result", EXIT_RESULT)
    result = read_record(paths[-1])
    head = resolve_commit("HEAD")
    if result.get("commit") != head:
        raise RunError(
            f"the last {options.step} result covers {result.get('commit')}, "
            f"and the current commit is {head}",
            EXIT_RESULT,
        )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return EXIT_OK


def sensitive(store: Store, options: argparse.Namespace) -> int:
    """List the security-sensitive files the branch changes since its base."""
    base = resolve_commit(options.base)
    # A rename is a deletion and an addition, so that both paths are checked,
    # and the user's own git configuration must not shorten the list.
    changed = git(
        *("diff", "--name-only", "-z", "--no-renames", "--no-relative"),
        *("--ignore-submodules=none", f"{base}...HEAD"),
    )
    found = [path for path in changed.split("\0") if path and is_sensitive(path)]
    for path in found:
        print(path)
    return EXIT_SENSITIVE if found else EXIT_OK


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
    command.add_argument("--brief", help="the brief of the issue, in Markdown")
    command.set_defaults(action=branch)

    command = commands.add_parser("save", parents=[common], help="store a result")
    command.add_argument("run")
    command.add_argument("--file", required=True, help="the result, in JSON")
    command.set_defaults(action=save)

    command = commands.add_parser("load", parents=[common], help="print a result")
    command.add_argument("run", nargs="?")
    command.add_argument("step", choices=STEPS)
    command.add_argument("--branch", help="look in the runs of this branch instead")
    command.set_defaults(action=load)

    command = commands.add_parser(
        "sensitive", parents=[common], help="list the security-sensitive files changed"
    )
    command.add_argument("--base", required=True, help="the ref the branch starts from")
    command.set_defaults(action=sensitive)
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
