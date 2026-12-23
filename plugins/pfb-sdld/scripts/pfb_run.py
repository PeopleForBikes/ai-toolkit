#!/usr/bin/env python3
"""Keep the record of an autonomous run of the pfb-sdld skills.

The skills hold the judgment; this script does what must be exact. It reads the
repository of the current folder and the transcripts of the run's sessions, which
Claude Code keeps under its configuration folder. It reaches no network.

Everything is stored under the folder given by ``--data``, outside any
repository, in ``runs/<owner>-<name>/<run ID>/``: ``run.json``, then one
``NN-<step>.json`` per saved result.

``start`` and ``branch`` also print what the user must see, the start message and
the brief: agents skip a message that no later step needs.

Usage::

    python3 -I pfb_run.py start --data DIR --skill S --source ISSUE_OR_SPEC --base REF
            [--limit USD|none]
    python3 -I pfb_run.py branch RUN BRANCH --brief BRIEF.md --data DIR
    python3 -I pfb_run.py save RUN --file RESULT.json --data DIR
    python3 -I pfb_run.py load RUN STEP [--commit REF] --data DIR
    python3 -I pfb_run.py load STEP --branch BRANCH [--commit REF] --data DIR
    python3 -I pfb_run.py can-review RUN --data DIR
    python3 -I pfb_run.py sensitive --base REF --data DIR
    python3 -I pfb_run.py cost RUN --data DIR
    python3 -I pfb_run.py report RUN --data DIR

Exit codes: 0 fine; 2 wrong use, or the script cannot run; 3 the run cost more
than its limit; 4 too many decisions or reviews in the run, or no review left; 5
the result is missing, or is not for the commit asked for; 6 the branch changes
security-sensitive files.
"""

from __future__ import annotations

import argparse
import json
import os
import posixpath
import re
import secrets
import subprocess
import sys
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Iterator, NamedTuple, Optional, Sequence

SCHEMA = 1
MIN_PYTHON = (3, 10)
MAX_DECISIONS = 3
MAX_REVIEWS = 3
DEFAULT_LIMIT = 10

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_LIMIT = 3
EXIT_DECISIONS = 4
EXIT_RESULT = 5
EXIT_SENSITIVE = 6

SKILLS = (
    "pfb-implement",
    "pfb-spec-implement",
    "pfb-verify",
    "pfb-review-local-fix",
    "pfb-run",
)
# The skills a person starts for one step, and stays with: they publish nothing by
# themselves, and their run only holds the result for the steps that read it.
BY_HAND = ("pfb-verify",)
# The skill that works alone on a local branch, without --auto, and stops short of
# the publication. Its run starts from the branch.
LOCAL = "pfb-review-local-fix"
# The skills that always work alone: their command has no --auto.
ALONE = (LOCAL, "pfb-run")
STEPS = ("implement", "review", "fix", "verify")
# The rows of the run report. The calls made after the last result have their own.
STEP_NAMES = {
    "implement": "Implement",
    "review": "Review",
    "fix": "Fix",
    "verify": "Acceptance check",
}
COORDINATION = "Coordination"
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
# and Windows open claude.md as CLAUDE.md. Every file of a plugin is sensitive too
# (PLUGIN_MANIFEST, MARKETPLACE_MANIFEST).
SENSITIVE_NAMES = (
    ".claude",
    ".claude-plugin",
    ".mcp.json",
    "CLAUDE.md",
    "CLAUDE.local.md",
    "AGENTS.md",
    "GEMINI.md",
    "SKILL.md",
    "skills",
    "agents",
    "hooks/hooks.json",
    ".github/copilot-instructions.md",
    ".github/instructions",
    ".cursor",
    ".cursorrules",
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

# The file that makes its folder a Claude Code plugin, whose hooks, scripts and
# servers run on the machine of whoever installs it, wherever its manifest puts
# them.
PLUGIN_MANIFEST = ".claude-plugin/plugin.json"
# The file that lists a marketplace's plugins. Each one it lists by a path is a
# plugin, with or without a manifest of its own.
MARKETPLACE_MANIFEST = ".claude-plugin/marketplace.json"

RUN_ID = re.compile(r"\d{8}-\d{6}-[0-9a-f]{4}")
ISSUE = re.compile(r"#?([1-9][0-9]*)")
SPEC = re.compile(r"(?:[\w.-]+/)*specs/[0-9]{4}-[\w.-]+")
COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
RESULT_FILE = re.compile(r"([0-9]{2,})-([a-z]+)\.json")
LIMIT = re.compile(r"[0-9]{1,6}(?:\.[0-9]{1,2})?")
SESSION = re.compile(r"[\w-]+")
# What a skill can put in a command as it is: git accepts names a shell would run.
BRANCH = re.compile(r"branch:([A-Za-z0-9._/][A-Za-z0-9._/-]*)")
REMOTE = re.compile(r"(?:.*[/:])?([\w.-]+)/([\w.-]+?)(?:\.git)?/?")


class Tokens(NamedTuple):
    """The tokens of an API call, by type. A price has the same fields, in order."""

    input: int
    write_5m: int
    write_1h: int
    read: int
    output: int


class Price(NamedTuple):
    """The price of a model, in US dollars per million tokens, by type."""

    input: float
    write_5m: float
    write_1h: float
    read: float
    output: float


# To update together, from https://platform.claude.com/docs/en/about-claude/pricing
# (see CONTRIBUTING.md). A model that is not here has no price, and a run that uses
# it needs --limit none.
PRICES_DATE = "2026-12-21"
PRICES = {
    "claude-fable-5-2": Price(8, 10, 16, 0.20, 40),
    "claude-fable-5-1": Price(10, 12.50, 20, 0.25, 50),
    "claude-fable-5": Price(10, 12.50, 20, 1, 50),
    "claude-mythos-5-2": Price(8, 10, 16, 0.20, 40),
    "claude-mythos-5-1": Price(10, 12.50, 20, 0.25, 50),
    "claude-mythos-5": Price(10, 12.50, 20, 1, 50),
    "claude-opus-5-6": Price(4, 5, 8, 0.20, 20),
    "claude-opus-5-5": Price(4, 5, 8, 0.20, 20),
    "claude-opus-5": Price(5, 6.25, 10, 0.50, 25),
    "claude-opus-4-8": Price(5, 6.25, 10, 0.50, 25),
    "claude-opus-4-7": Price(5, 6.25, 10, 0.50, 25),
    "claude-opus-4-6": Price(5, 6.25, 10, 0.50, 25),
    "claude-opus-4-5": Price(5, 6.25, 10, 0.50, 25),
    "claude-opus-4-1": Price(15, 18.75, 30, 1.50, 75),
    "claude-opus-4": Price(15, 18.75, 30, 1.50, 75),
    "claude-sonnet-5-6": Price(2, 2.50, 4, 0.10, 10),
    "claude-sonnet-5-5": Price(2, 2.50, 4, 0.10, 10),
    "claude-sonnet-5": Price(2, 2.50, 4, 0.20, 10),
    "claude-sonnet-4-6": Price(3, 3.75, 6, 0.30, 15),
    "claude-sonnet-4-5": Price(3, 3.75, 6, 0.30, 15),
    "claude-sonnet-4": Price(3, 3.75, 6, 0.30, 15),
    "claude-haiku-5-5": Price(0.10, 0.125, 0.20, 0.01, 0.50),
    "claude-haiku-4-5": Price(1, 1.25, 2, 0.10, 5),
}
# The input and output prices of the models in fast mode. The prices of the cache
# follow from the input, by the same multipliers as at the standard speed. A model
# that is not here has no price in fast mode.
FAST_PRICES = {
    "claude-fable-5-2": (16, 80),
    "claude-mythos-5-2": (16, 80),
    "claude-opus-5-6": (8, 40),
    "claude-opus-5-5": (8, 40),
    "claude-opus-5": (10, 50),
}
# Each web search, in US dollars, on top of the tokens.
WEB_SEARCH_PRICE = 10 / 1000
# The models that cost more for a call whose prompt, cache included, is longer than
# a number of tokens.
LONG_PROMPT_PRICES = {
    "claude-haiku-5-5": (100_000, Price(0.50, 0.625, 1, 0.05, 2.50)),
}
# The models before the 4.6 generation have a date in their ID.
MODEL_DATE = re.compile(r"-[0-9]{8}$")

START_MESSAGE = """
**The run has started.** {run}, on {source}, based on {base} at {commit:.7}.

- {end} Write at any time to correct the run or
  to end it.
- {limit}
- If this session does not skip permission prompts, a command that the settings
  do not allow makes the run wait. `just nono-claude-danger`, from the ai-toolkit
  repository, starts a session that does not wait."""
PUSH_END = "Nothing more is asked until the push."
LOCAL_END = "Nothing more is asked, and nothing is published."
BY_HAND_MESSAGE = """
{run} holds the result of {skill}, on {source}, based on {base} at {commit:.7}."""
LIMIT_MESSAGE = """\
The run stops once it has cost more than {limit}, start gate included. This is an
  estimate at API prices, compared after each step and after each task of a
  specification: the run can pass the limit by the cost of the work between two
  comparisons."""

# What the report cannot give, and what did not happen.
UNKNOWN = "not available"
NOT_RUN = "not run"
REPORT = """\
## Run report

Covers the run up to its publication. Cost: estimate at API prices of
{date}, which can be slightly low.

{table}

- **Outcome:** {outcome}
- **Duration:** {duration} · **Limit:** {limit} · **User messages:** {messages}
- **Review:** {review} · **Decisions:** {decisions}
- **Acceptance:** {acceptance} · **Quality:** {quality}
- **Versions:** {versions}"""
# The report is public. Nothing else than these forms goes from a record into it.
VERSION = re.compile(r"[0-9][\w.+-]{0,40}")
MODEL = re.compile(r"claude-[\w.-]{1,60}")
EFFORT = re.compile(r"[a-z]{1,20}")
# Words, or relative paths: not X=/a/path, nor C:/a/path. No value given with "=",
# such as TOKEN=… or --password=…, which is often a secret or a host.
COMMAND_WORD = r"(?:[\w.+:-]+|[\w.+-]+(?:/[\w.+-]+)+)"
COMMAND = re.compile(rf"{COMMAND_WORD}(?: {COMMAND_WORD}){{0,9}}")

# A check reads a value of a result and yields each problem it finds, naming the
# field: an agent corrects the form of its result from this list.
Check = Callable[[Any, str], Iterator[str]]


class RunError(Exception):
    """A problem that ends the command, with the exit code that says which."""

    def __init__(self, message: str, code: int = EXIT_USAGE) -> None:
        super().__init__(message)
        self.code = code


class Unmeasured(Exception):
    """A figure of the run cannot be read from the records of its sessions."""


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
    Tell whether a run starts from an issue, a specification or a local branch.

    Parameters
    ----------
    text : str
        An issue number, the path of a specification folder from the
        repository's root, or ``branch:`` and the name of a branch.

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
    >>> parse_source("branch:issues/1346/city-case")
    {'kind': 'branch', 'ref': 'issues/1346/city-case'}
    """
    branch = BRANCH.fullmatch(text)
    if branch is not None:
        return {"kind": "branch", "ref": branch[1]}
    issue = ISSUE.fullmatch(text)
    if issue is not None:
        return {"kind": "issue", "ref": issue[1]}
    folder = text.rstrip("/")
    if SPEC.fullmatch(folder) and ".." not in folder.split("/"):
        return {"kind": "spec", "ref": folder}
    raise RunError(
        f"{text!r} is neither an issue number, nor a specs/NNNN-name folder, nor "
        "branch: with a name of letters, digits and . _ - /"
    )


def parse_limit(text: str) -> Optional[float]:
    """
    Read a cost limit, or ``none`` to turn it off.

    Parameters
    ----------
    text : str
        An amount in US dollars, without the sign, or ``none``.

    Returns
    -------
    Optional[float]
        The ``limit_usd`` of ``run.json``.

    Examples
    --------
    >>> parse_limit("7.50")
    7.5
    >>> parse_limit("none") is None
    True
    """
    if text == "none":
        return None
    if LIMIT.fullmatch(text) is None or float(text) == 0:
        raise argparse.ArgumentTypeError(
            f"{text!r} is neither an amount in US dollars, such as 7.50, nor none"
        )
    return float(text)


def dollars(amount: float) -> str:
    """
    Write an amount, without its cents when it has none.

    Parameters
    ----------
    amount : float
        The amount in US dollars.

    Returns
    -------
    str
        The amount with its sign.

    Examples
    --------
    >>> dollars(10), dollars(7.5)
    ('$10', '$7.50')
    """
    return re.sub(r"\.00$", "", f"${amount:.2f}")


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
        "vulnerability": flag,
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
    if get(result, "step") in ("implement", "fix"):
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


def count_reviews(results: Sequence[dict[str, Any]]) -> int:
    """
    Count the reviews of a run, each one once.

    A hard stop reached after a review was saved, such as the cost limit, saves
    it again as stopped, right after and for the same commit: that is not
    another review.

    Parameters
    ----------
    results : Sequence[dict[str, Any]]
        Valid results, in the order they were saved.

    Returns
    -------
    int
        The number of reviews made.

    Examples
    --------
    >>> done = {"step": "review", "outcome": "done", "commit": "7cc4c52"}
    >>> count_reviews([done, {**done, "outcome": "stopped"}])
    1
    >>> count_reviews([done, {**done, "step": "fix"}, done])
    2
    """
    reviews = 0
    previous: dict[str, Any] | None = None
    for result in results:
        if result["step"] == "review":
            again = (
                previous is not None
                and previous["step"] == "review"
                and previous["commit"] == result["commit"]
                and result["outcome"] == "stopped"
            )
            reviews += not again
        previous = result
    return reviews


def plugin_folders(paths: Iterable[str]) -> set[str]:
    """
    Return the folders that hold a plugin, with their last slash.

    Parameters
    ----------
    paths : Iterable[str]
        Paths from the repository's root, as git prints them.

    Returns
    -------
    set[str]
        The folder of each plugin manifest, folded; ``""`` for the root.

    Examples
    --------
    >>> sorted(plugin_folders(["plugins/a/.claude-plugin/plugin.json", "README.md"]))
    ['plugins/a/']
    >>> plugin_folders([".Claude-Plugin/plugin.json"])
    {''}
    """
    manifest = PLUGIN_MANIFEST.casefold()
    found = set()
    for path in paths:
        folded = path.casefold()
        if folded == manifest or folded.endswith(f"/{manifest}"):
            found.add(folded[: -len(manifest)])
    return found


def marketplace_folders(manifest: str, text: str) -> set[str]:
    """
    Return the folders of the plugins that a marketplace lists by a path.

    Parameters
    ----------
    manifest : str
        The path of the marketplace's ``marketplace.json``, from the repository's
        root.
    text : str
        Its content.

    Returns
    -------
    set[str]
        The folder of each plugin, with its last slash and folded; ``""`` for the
        root. A list that cannot be read gives the marketplace's whole folder.

    Examples
    --------
    >>> listed = {"metadata": {"pluginRoot": "./plugins"}, "plugins": [
    ...     {"source": "./tools/Lint"}, {"source": "fmt"},
    ...     {"source": {"source": "github", "repo": "a/b"}}]}
    >>> path = "a/.claude-plugin/marketplace.json"
    >>> sorted(marketplace_folders(path, json.dumps(listed)))
    ['a/plugins/fmt/', 'a/tools/lint/']
    >>> marketplace_folders(path, '{"plugins": [{"source": "."}]}')
    {'a/'}
    >>> marketplace_folders(".claude-plugin/marketplace.json", "{")
    {''}
    """
    root = manifest[: len(manifest) - len(MARKETPLACE_MANIFEST)]
    try:
        listed = json.loads(text)
    except ValueError:
        listed = None
    plugins = get(listed, "plugins")
    if not isinstance(plugins, list):
        return {root.casefold()}
    plugin_root = get(get(listed, "metadata"), "pluginRoot")
    if not isinstance(plugin_root, str):
        plugin_root = "."
    found = set()
    for plugin in plugins:
        source = get(plugin, "source")
        if not isinstance(source, str):
            # Another repository, a package or an archive.
            continue
        # A bare name is under pluginRoot. Claude Code refuses "..", but a path
        # that stays in the repository is checked all the same.
        parent = plugin_root if "/" not in source and source.strip(".") else "."
        folder = posixpath.normpath(posixpath.join(root, parent, source))
        if folder == ".":
            found.add("")
        elif folder != ".." and not folder.startswith(("../", "/")):
            found.add(f"{folder.casefold()}/")
    return found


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


@dataclass(frozen=True)
class Call:
    """One call to the API, as a transcript records it."""

    at: datetime
    model: str
    effort: Optional[str]
    version: Optional[str]
    tokens: Tokens
    # "standard" or "fast", as the transcript gives it, or None.
    speed: Optional[str]
    # False when something else than the tokens, the model and the speed changes
    # its price: the service tier or the region.
    standard: bool
    # The web searches billed on top of the tokens: those the API made in the call,
    # and those of Claude Code's WebSearch tool when the call used it.
    searches: int
    # Whether one of the sessions' agents made the call, not a session itself.
    agent: bool


@dataclass(frozen=True)
class Measurement:
    """What the transcripts say of a run, from the user's command on."""

    began: datetime
    calls: list[Call]
    messages: int


def moment(value: Any) -> datetime:
    """
    Read a time in the form that the transcripts and the run's records use.

    Parameters
    ----------
    value : Any
        The time, in ISO 8601 with its zone.

    Returns
    -------
    datetime
        The time.

    Examples
    --------
    >>> moment("2026-12-18T20:15:00.250Z").isoformat()
    '2026-12-18T20:15:00.250000+00:00'
    """
    try:
        found = datetime.fromisoformat(re.sub("Z$", "+00:00", value))
    except (TypeError, ValueError) as error:
        raise Unmeasured("a record has no valid time") from error
    if found.tzinfo is None:
        raise Unmeasured("a record has a time without its zone")
    return found


def read_transcript(path: Path) -> Iterator[dict[str, Any]]:
    """
    Read the records of a transcript, which Claude Code may still be writing.

    The last line can therefore be cut short, and is then left out. Any other
    damaged line could hide an API call: the transcript cannot be measured.
    """
    try:
        # Not splitlines(), which also cuts at characters JSON leaves as they are.
        lines = [line for line in path.read_bytes().split(b"\n") if line.strip()]
    except OSError as error:
        raise Unmeasured(f"a transcript cannot be read: {error.strerror}") from error
    for number, line in enumerate(lines, start=1):
        try:
            record = json.loads(line)
        except ValueError as error:
            if number == len(lines):
                return
            raise Unmeasured("a transcript has a damaged line") from error
        if isinstance(record, dict):
            yield record


def read_session(session: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return the records of a session's own transcripts, and of its agents'."""
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    paths: list[Path] = []
    if SESSION.fullmatch(session) is not None:
        paths = sorted(config.glob(f"projects/*/{session}.jsonl"))
    if not paths:
        raise Unmeasured("the transcript of a session is not found")
    agents = [
        agent
        for path in paths
        for agent in sorted(path.with_suffix("").glob("subagents/**/*.jsonl"))
    ]
    return (
        [record for path in paths for record in read_transcript(path)],
        [record for path in agents for record in read_transcript(path)],
    )


def is_human(record: dict[str, Any]) -> bool:
    """Tell whether a record is a message the user typed, a command included."""
    if record.get("type") == "user":
        origin = record.get("origin")
    elif record.get("type") == "attachment":
        # A message typed while the agent works is not a record of its own.
        origin = get(record.get("attachment"), "origin")
    else:
        return False
    return get(origin, "kind") == "human"


def find_command(
    records: Iterable[dict[str, Any]], skill: str, started: datetime
) -> datetime:
    """
    Return the time of the command that started a run.

    It is the last command of the run's skill, with ``--auto`` unless the skill
    always works alone, before the start gate ended, whether the user typed it as a
    command or within a text; without one, the last message of the user.
    """
    # A session without a terminal records the command without an origin, and only
    # the start of the text counts: a summary of the session can quote a command.
    name = rf"/(?:[\w-]+:)?{re.escape(skill)}"
    command = re.compile(
        r"\s*(?:<command-message>[^<]*</command-message>\s*)?"
        rf"<command-name>{name}</command-name>"
        + ("" if skill in ALONE else r"\s*<command-args>[^<]*(?<![\w-])--auto(?![\w-])")
    )
    # Not a path that ends with the skill's name, such as skills/pfb-implement,
    # and --auto on the same line.
    typed = re.compile(
        rf"(?<![\w./-]){name}"
        + ("(?![\\w-])" if skill in ALONE else r"[ \t]+(?:\S+[ \t]+)*?--auto(?![\w-])")
    )
    commands, messages = [], []
    for record in records:
        content = get(record.get("message"), "content")
        named = isinstance(content, str) and command.match(content) is not None
        named = named and record.get("type") == "user"
        human = is_human(record)
        if not named and not human:
            continue
        at = moment(record.get("timestamp"))
        if at.replace(microsecond=0) > started:
            continue
        if human and not named:
            # A message typed while the agent works holds its text as a prompt.
            text = get(record.get("attachment"), "prompt") or content
            named = isinstance(text, str) and typed.search(text) is not None
        (commands if named else messages).append(at)
    if not commands and not messages:
        raise Unmeasured("the command that started the run is not in the transcript")
    return max(commands or messages)


def read_call(
    record: dict[str, Any], at: datetime, agent: bool = False
) -> Optional[Call]:
    """Read an API call, or return ``None`` for a text Claude Code wrote itself."""
    message = record.get("message")
    model = get(message, "model")
    if model == "<synthetic>":
        return None
    usage = get(message, "usage")
    written = get(usage, "cache_creation")
    tokens = Tokens(
        input=get(usage, "input_tokens"),
        write_5m=get(written, "ephemeral_5m_input_tokens"),
        write_1h=get(written, "ephemeral_1h_input_tokens"),
        read=get(usage, "cache_read_input_tokens"),
        output=get(usage, "output_tokens"),
    )
    if not isinstance(model, str) or not all(type(n) is int for n in tokens):
        raise Unmeasured("an API call is recorded in a form that is not known")
    if tokens.write_5m + tokens.write_1h != get(usage, "cache_creation_input_tokens"):
        raise Unmeasured("an API call writes to a cache that is not known")
    searches = get(get(usage, "server_tool_use"), "web_search_requests") or 0
    if type(searches) is not int:
        raise Unmeasured("an API call records its web searches in a form not known")
    speed = get(usage, "speed")
    effort, version = record.get("effort"), record.get("version")
    return Call(
        at=at,
        model=model,
        effort=effort if isinstance(effort, str) else None,
        version=version if isinstance(version, str) else None,
        tokens=tokens,
        speed=speed if isinstance(speed, str) else None,
        standard=(
            get(usage, "service_tier") == "standard"
            # The models that cannot be kept in a region say "not_available".
            and get(usage, "inference_geo") in (None, "global", "not_available")
        ),
        searches=searches,
        agent=agent,
    )


def blocks(record: dict[str, Any], kind: str) -> list[dict[str, Any]]:
    """Return the blocks of a kind, such as ``tool_use``, in a record's message."""
    content = get(record.get("message"), "content")
    if not isinstance(content, list):
        return []
    return [block for block in content if get(block, "type") == kind]


def tool_searches(result: Any, alone: bool) -> int:
    """
    Return the web searches that a result of Claude Code's WebSearch tool made.

    ``alone`` tells whether the result is the only one of its record, which holds
    the details of one result only.
    """
    unknown = Unmeasured("a web search tool records its searches in a form not known")
    if not alone:
        raise unknown
    # A failed search has a text as its result, and made no search. A result with
    # no details at all, as most of an agent's tools have, says nothing of them.
    if isinstance(result, str):
        return 0
    if not isinstance(result, dict):
        raise unknown
    searches = result.get("searchCount")
    if type(searches) is not int:
        raise unknown
    return searches


def measure(run: dict[str, Any]) -> Measurement:
    """
    Read what a run used from the transcripts of its sessions and their agents.

    Parameters
    ----------
    run : dict[str, Any]
        The ``skill``, the ``sessions`` and the ``started_at`` of ``run.json``.

    Returns
    -------
    Measurement
        The time of the user's command, then, from that time on, the API calls in
        order, and the number of messages the user sent.
    """
    sessions = [read_session(session) for session in run["sessions"]]
    own, _ = sessions[0]
    began = find_command(own, run["skill"], moment(run["started_at"]))
    calls: dict[str, Call] = {}
    # Claude Code's WebSearch tool searches in an API call of its own, which the
    # transcripts leave out. Its searches are in the tool's result, and count with
    # the call that used the tool: the call of each use, and each use's result.
    searched_by: dict[str, str] = {}
    results: dict[str, tuple[Any, bool]] = {}
    messages = set()
    for own, agents in sessions:
        for record in own:
            if is_human(record) and moment(record.get("timestamp")) > began:
                messages.add(record["timestamp"])
        # Whether a record belongs to one of the session's agents, or to itself.
        sources = [(False, record) for record in own]
        sources += [(True, record) for record in agents]
        for agent, record in sources:
            if record.get("type") == "user":
                answers = blocks(record, "tool_result")
                for block in answers:
                    use = block.get("tool_use_id")
                    if isinstance(use, str):
                        results[use] = (record.get("toolUseResult"), len(answers) == 1)
            if record.get("type") != "assistant":
                continue
            at = moment(record.get("timestamp"))
            if at < began:
                continue
            found = read_call(record, at, agent)
            if found is None:
                continue
            # A call has one record per part of its answer, each with the usage of
            # the whole call, and a forked session copies those it starts from.
            identifier = get(record.get("message"), "id")
            if not isinstance(identifier, str):
                raise Unmeasured("an API call has no ID")
            calls[identifier] = found
            for block in blocks(record, "tool_use"):
                if block.get("name") == "WebSearch" and isinstance(block.get("id"), str):
                    searched_by[block["id"]] = identifier
    for use, identifier in searched_by.items():
        # A search without a result was cut short, and is not known to be billed.
        if use in results:
            call = calls[identifier]
            searches = call.searches + tool_searches(*results[use])
            calls[identifier] = replace(call, searches=searches)
    if not calls:
        raise Unmeasured("the transcript holds no API call of the run")
    ordered = sorted(calls.values(), key=lambda found: found.at)
    return Measurement(began=began, calls=ordered, messages=len(messages))


def price_of(call: Call) -> Optional[Price]:
    """Return the price that applies to a call, or ``None`` if it is not known."""
    if not call.standard:
        return None
    model = MODEL_DATE.sub("", call.model)
    if call.speed == "fast":
        if model not in FAST_PRICES or model not in PRICES:
            return None
        # The same prices across the whole context window, a long prompt included.
        (fast_input, fast_output), standard = FAST_PRICES[model], PRICES[model]
        scale = fast_input / standard.input
        return Price(
            fast_input,
            standard.write_5m * scale,
            standard.write_1h * scale,
            standard.read * scale,
            fast_output,
        )
    if call.speed != "standard":
        return None
    if model in LONG_PROMPT_PRICES:
        most, price = LONG_PROMPT_PRICES[model]
        tokens = call.tokens
        if tokens.input + tokens.write_5m + tokens.write_1h + tokens.read > most:
            return price
    return PRICES.get(model)


def known_cost(calls: Iterable[Call]) -> tuple[float, Optional[str]]:
    """
    Return the cost of the calls whose price is known, in US dollars, at API
    prices, and why the others have none, if there are others.
    """
    total, unknown = 0.0, None
    for call in calls:
        price = price_of(call)
        if price is None:
            unknown = unknown or f"the price of a call to {call.model} is not known"
            continue
        total += sum(one * many for one, many in zip(price, call.tokens)) / 1_000_000
        total += call.searches * WEB_SEARCH_PRICE
    return total, unknown


def unpriced_work(calls: Iterable[Call], which: str) -> Optional[str]:
    """
    Say why the limit cannot count some work, if it cannot: one of its calls,
    described by ``which``, has no price, as on a model without a price.
    """
    for call in calls:
        if price_of(call) is None:
            return (
                f"the price of {which}, to {call.model}, is not known, and the "
                "limit would not count its work"
            )
    return None


def cost_of(calls: Iterable[Call]) -> float:
    """Return the cost of some calls in US dollars, at API prices."""
    total, unknown = known_cost(calls)
    if unknown is not None:
        raise Unmeasured(unknown)
    return total


def calls_by_step(
    calls: Iterable[Call], results: Sequence[dict[str, Any]]
) -> dict[str, list[Call]]:
    """
    Split the calls of a run between its steps, in the order of their results.

    A call belongs to the step whose result is saved next: the start gate is part
    of the first step, and the publication comes after the last one.
    """
    ends = [(moment(result.get("saved_at")), result["step"]) for result in results]
    steps: dict[str, list[Call]] = {STEP_NAMES[step]: [] for _, step in ends}
    for call in calls:
        # A result is saved with the second it was saved in, and no more.
        at = call.at.replace(microsecond=0)
        step = next((STEP_NAMES[step] for end, step in ends if at <= end), COORDINATION)
        steps.setdefault(step, []).append(call)
    return steps


def table_row(name: str, calls: Optional[Sequence[Call]], bold: bool = False) -> str:
    """Write a row of the report's table; without calls, its figures are unknown."""
    cells = [UNKNOWN] * 5
    if calls is not None:
        sums = Tokens(*(sum(call.tokens[i] for call in calls) for i in range(5)))
        counts = (sums.input, sums.write_5m + sums.write_1h, sums.read, sums.output)
        cells[:4] = [f"{count:,}" for count in counts]
        try:
            cells[4] = f"${cost_of(calls):,.2f}"
        except Unmeasured:
            pass  # The tokens are known, and the price of one of the calls is not.
    if bold:
        name, cells[4] = f"**{name}**", f"**{cells[4]}**"
    return f"| {name} | " + " | ".join(cells) + " |"


def write_table(steps: dict[str, Optional[list[Call]]]) -> str:
    """Write the report's table of tokens and costs, with its total."""
    known = [calls for calls in steps.values() if calls is not None]
    total = [call for calls in known for call in calls]
    return "\n".join(
        [
            "| Step | Input | Cache write | Cache read | Output | Cost |",
            "| :--- | ----: | ----------: | ---------: | -----: | ---: |",
            *(table_row(name, calls) for name, calls in steps.items()),
            table_row("Total", total if len(known) == len(steps) else None, bold=True),
        ]
    )


def write_duration(seconds: float) -> str:
    """
    Write a duration in hours and minutes.

    Parameters
    ----------
    seconds : float
        The duration.

    Returns
    -------
    str
        The duration, rounded to the minute, and at least one.

    Examples
    --------
    >>> write_duration(1085), write_duration(7500), write_duration(3)
    ('18 min', '2 h 05 min', '1 min')
    """
    minutes = max(1, round(seconds / 60))
    if minutes < 60:
        return f"{minutes} min"
    return f"{minutes // 60} h {minutes % 60:02} min"


def count(number: int, name: str) -> str:
    """
    Write a number of things.

    Parameters
    ----------
    number : int
        How many there are.
    name : str
        The name of one of them.

    Returns
    -------
    str
        The number, with the name in the plural when it needs it.

    Examples
    --------
    >>> count(1, "round"), count(0, "finding")
    ('1 round', '0 findings')
    """
    return f"{number} {name}" + ("" if number == 1 else "s")


def write_review(results: Sequence[dict[str, Any]]) -> str:
    """Sum the reviews up: how many, what they found and what was fixed."""
    rounds = count_reviews(results)
    if not rounds:
        return NOT_RUN
    # A finding comes back in the fix and in later reviews: its last status counts.
    status = {
        " ".join(entry["title"].split()).casefold(): entry["status"]
        for result in results
        for entry in result["findings"]
        if entry["class"] != "none"
    }
    fixed = sum(value == "fixed" for value in status.values())
    return f"{count(rounds, 'round')}, {count(len(status), 'finding')}, {fixed} fixed"


def write_acceptance(results: Sequence[dict[str, Any]]) -> str:
    """Sum the last acceptance check up."""
    checks = [result["criteria"] for result in results if result["step"] == "verify"]
    if not checks:
        return NOT_RUN
    given = [entry["result"] for entry in checks[-1]]
    passed, failed, skipped = map(given.count, ("passed", "failed", "not-run"))
    return f"{passed} passed, {failed} failed, {skipped} {NOT_RUN}"


def write_quality(results: Sequence[dict[str, Any]]) -> str:
    """
    Give the quality command and its last result.

    The command is a text the agent wrote: anything that is not a plain command
    with relative paths is left out, since the report is public.
    """
    known = [result["quality"] for result in results if result.get("quality")]
    if not known:
        return NOT_RUN
    command, result = known[-1]["command"], known[-1]["result"]
    plain = COMMAND.fullmatch(command) is not None and len(command) <= 80
    return f"`{command}` {result}" if plain else result


def write_versions(calls: Iterable[Call]) -> str:
    """List the versions of the plugin and of Claude Code, and the models."""
    manifest = Path(__file__).resolve().parent.parent / ".claude-plugin/plugin.json"
    try:
        plugin = json.loads(manifest.read_text(encoding="utf-8")).get("version")
    except (OSError, ValueError, AttributeError):
        plugin = None

    def shown(value: Any, form: "re.Pattern[str]") -> str:
        known = isinstance(value, str) and form.fullmatch(value) is not None
        return value if known else UNKNOWN

    # Dictionaries, to keep each version once and in order.
    agents, models = {}, {}
    for call in calls:
        agents[f"Claude Code {shown(call.version, VERSION)}"] = None
        effort = shown(call.effort, EFFORT)
        effort = f"effort {UNKNOWN}" if effort == UNKNOWN else effort
        models[f"{shown(call.model, MODEL)} ({effort})"] = None
    return ", ".join(
        [
            f"pfb-sdld {shown(plugin, VERSION)}",
            *(agents or [f"Claude Code {UNKNOWN}"]),
            *(models or [f"model {UNKNOWN}"]),
        ]
    )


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


def join(record: dict[str, Any]) -> bool:
    """Add the current session to a run it works on, if it is another one."""
    session = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not session or session in record["sessions"]:
        return False
    record["sessions"].append(session)
    return True


def start(store: Store, options: argparse.Namespace) -> int:
    """Create a run, then print its ID and the start message."""
    session = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not session:
        raise RunError("CLAUDE_CODE_SESSION_ID is not set: run this from Claude Code")
    base = resolve_commit(options.base)
    source = parse_source(options.source)
    recorded = None
    if (source["kind"] == "branch") != (options.skill == LOCAL):
        raise RunError(f"a run starts from a branch with {LOCAL}, and only with it")
    if source["kind"] == "branch":
        recorded = source["ref"]
        resolve_commit(f"refs/heads/{recorded}")
    now = datetime.now(timezone.utc)
    run = f"{now:%Y%m%d-%H%M%S}-{secrets.token_hex(2)}"
    record = {
        "schema": SCHEMA,
        "id": run,
        "skill": options.skill,
        "source": source,
        "repository": store.repository,
        "base": options.base,
        "branch": recorded,
        "brief": None,
        "sessions": [session],
        "started_at": f"{now:%Y-%m-%dT%H:%M:%SZ}",
        "limit_usd": options.limit,
    }
    limit = "No cost limit applies."
    if options.limit is not None:
        # A limit that could not be applied must not be promised. A call whose
        # price is not known leaves it compared with the others, as in cost, but
        # not the session's latest one: the run works as it does, on a model
        # without a price for example, and the limit would not count its work.
        try:
            measured = measure(record)
            gate, unknown = known_cost(measured.calls)
            own = [call for call in measured.calls if not call.agent]
            if not own:
                raise Unmeasured("the session made no API call of its own")
            unpriced = unpriced_work(own[-1:], "the latest call of the session")
            if unpriced is not None:
                raise Unmeasured(unpriced)
        except Unmeasured as problem:
            raise RunError(
                f"the cost of the run cannot be measured: {problem}. Only a run "
                "without a cost limit can start: --limit none"
            ) from problem
        least = "at least " if unknown else ""
        if gate > options.limit:
            raise RunError(
                f"the start gate alone cost {least}${gate:.2f}, more than the limit "
                f"of {dollars(options.limit)}: the run cannot start with this limit",
                EXIT_LIMIT,
            )
        limit = LIMIT_MESSAGE.format(limit=dollars(options.limit))
        if unknown:
            limit += (
                f"\n  {unknown[:1].upper()}{unknown[1:]}: the limit is compared with"
                "\n  the other calls alone."
            )
    store.create_run(record)
    name = f"#{source['ref']}" if source["kind"] == "issue" else source["ref"]
    message = BY_HAND_MESSAGE if options.skill in BY_HAND else START_MESSAGE
    print(run)
    print(
        message.format(
            run=run,
            skill=options.skill,
            source=name,
            base=options.base,
            commit=base,
            limit=limit,
            end=LOCAL_END if options.skill == LOCAL else PUSH_END,
        )
    )
    return EXIT_OK


def branch(store: Store, options: argparse.Namespace) -> int:
    """Record the branch of a run, with the brief of an issue, and print the brief."""
    record = store.read_run(options.run)
    if record["source"]["kind"] == "branch":
        raise RunError("the branch of this run was recorded when it started")
    try:
        resolve_commit(f"refs/heads/{options.branch}")
    except RunError:
        # A check can be made on a pull request whose branch is only on origin. A
        # run that writes code has its branch here.
        if record["skill"] not in BY_HAND:
            raise
        resolve_commit(f"refs/remotes/origin/{options.branch}")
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
    join(record)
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
    if count_reviews([*earlier, result]) > MAX_REVIEWS:
        raise RunError(
            f"the run already has {MAX_REVIEWS} reviews, the most it can make: the "
            "result is not saved, and the run must stop",
            EXIT_DECISIONS,
        )
    number = files[-1][0] + 1 if files else 1
    name = f"{number:02}-{result['step']}.json"
    saved_at = f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}"
    write_record(
        store.run_folder(options.run) / name, {**result, "saved_at": saved_at}
    )
    join(record)
    write_record(store.run_folder(options.run) / "run.json", record)
    print(name)
    return EXIT_OK


def can_review(store: Store, options: argparse.Namespace) -> int:
    """Say whether a run may start another review, before it is paid for."""
    store.read_run(options.run)
    results = [read_record(path) for _, _, path in store.result_files(options.run)]
    made = count_reviews(results)
    if made >= MAX_REVIEWS:
        raise RunError(
            f"the run already has {MAX_REVIEWS} reviews, the most it can make: do "
            "not start another one, the run must stop",
            EXIT_DECISIONS,
        )
    print(f"Review {made + 1} of {MAX_REVIEWS} can start.")
    return EXIT_OK


def load(store: Store, options: argparse.Namespace) -> int:
    """Print the last result of a step, if it covers the commit asked for."""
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
    # The branch asked about is not always the one checked out.
    wanted = resolve_commit(options.commit)
    if result.get("commit") != wanted:
        raise RunError(
            f"the last {options.step} result covers {result.get('commit')}, "
            f"and the commit asked for is {wanted}",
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
    paths = [path for path in changed.split("\0") if path]
    # A plugin's manifest, or the marketplace that lists it, can be in the base,
    # on the branch, or in both.
    marketplace = MARKETPLACE_MANIFEST.casefold()
    plugins = set()
    for commit in (base, "HEAD"):
        tree = git("ls-tree", "-r", "-z", "--name-only", "--full-tree", commit)
        files = [path for path in tree.split("\0") if path]
        plugins |= plugin_folders(files)
        for path in files:
            folded = path.casefold()
            if folded == marketplace or folded.endswith(f"/{marketplace}"):
                listed = git("cat-file", "blob", f"{commit}:{path}")
                plugins |= marketplace_folders(path, listed)
    found = [
        path
        for path in paths
        if is_sensitive(path) or any(path.casefold().startswith(p) for p in plugins)
    ]
    for path in found:
        print(path)
    return EXIT_SENSITIVE if found else EXIT_OK


def cost(store: Store, options: argparse.Namespace) -> int:
    """Print what a run has cost so far, and say whether it passed its limit."""
    record = store.read_run(options.run)
    # The session that compares works on the run, which may have started in
    # another one: it joins the run at its first comparison, and all its work
    # since the user's command counts.
    joined = join(record)
    limit = record["limit_usd"]
    try:
        measured = measure(record)
    except Unmeasured as problem:
        print(f"The cost so far cannot be measured: {problem}.")
        if limit is not None:
            # The report says so, even if a later comparison succeeds.
            record["limit_enforced"] = False
            joined = True
            print("The limit is not enforced: go on.")
        if joined:
            write_record(store.run_folder(options.run) / "run.json", record)
        return EXIT_OK
    if joined:
        write_record(store.run_folder(options.run) / "run.json", record)
    total, unknown = known_cost(measured.calls)
    least = "at least " if unknown else ""
    print(
        f"Cost so far: {least}${total:.2f}, estimated at the API prices of "
        f"{PRICES_DATE}."
    )
    if unknown:
        print(f"Some calls are left out: {unknown}.")
    if limit is None:
        print("No cost limit applies.")
        return EXIT_OK
    if total > limit:
        print(f"This is more than the limit of {dollars(limit)}: the run must stop.")
        return EXIT_LIMIT
    # A session or an agent on a model without a price, or in a region or a
    # service tier without one, would go on past the limit: only the user can
    # turn it off, with --limit none. Each of their calls since the start counts,
    # not only the latest one.
    started = moment(record["started_at"])
    since = [
        call for call in measured.calls if call.at.replace(microsecond=0) > started
    ]
    unpriced = unpriced_work(
        (call for call in since if not call.agent),
        "a call of the session since the start",
    ) or unpriced_work(
        (call for call in since if call.agent), "a call of an agent since the start"
    )
    if unpriced is not None:
        print(
            f"{unpriced[:1].upper()}{unpriced[1:]}: the run must stop. Only a run "
            "started with --limit none goes on without a limit."
        )
        return EXIT_LIMIT
    if unknown:
        print(
            f"The limit of {dollars(limit)} is only compared with the calls whose "
            "price is known: go on."
        )
        return EXIT_OK
    print(f"The limit is {dollars(limit)}.")
    return EXIT_OK


def report(store: Store, options: argparse.Namespace) -> int:
    """Print the report of a run, in Markdown, for the pull request or the issue."""
    record = store.read_run(options.run)
    results = [read_record(path) for _, _, path in store.result_files(options.run)]
    if not results:
        raise RunError("the run has no result to report on", EXIT_RESULT)
    try:
        measured = measure(record)
        steps = calls_by_step(measured.calls, results)
    except Unmeasured as problem:
        print(f"pfb_run: the run cannot be measured: {problem}", file=sys.stderr)
        measured, duration = None, UNKNOWN
        steps = dict.fromkeys(STEP_NAMES[result["step"]] for result in results)
    else:
        passed = datetime.now(timezone.utc) - measured.began
        duration = write_duration(passed.total_seconds())
    calls = measured.calls if measured else []
    limit = "none"
    if record["limit_usd"] is not None:
        limit = dollars(record["limit_usd"])
        enforced = record.get("limit_enforced", True) and measured is not None
        if not enforced:
            limit += " (not enforced: the cost could not be measured)"
        elif any(price_of(call) is None for call in calls):
            limit += " (compared with the calls whose price is known)"
    outcome = "branch reviewed" if record["skill"] == LOCAL else "pull request"
    if results[-1]["outcome"] == "stopped":
        outcome = f"stopped (`{results[-1]['stop']['reason']}`)"
    print(
        REPORT.format(
            date=PRICES_DATE,
            table=write_table(steps),
            outcome=outcome,
            duration=duration,
            limit=limit,
            messages=measured.messages if measured else UNKNOWN,
            review=write_review(results),
            decisions=count_decisions(results),
            acceptance=write_acceptance(results),
            quality=write_quality(results),
            versions=write_versions(calls),
        )
    )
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
    command.add_argument(
        "--source", required=True, help="issue number, spec folder or branch:NAME"
    )
    command.add_argument("--base", required=True, help="the ref the run starts from")
    command.add_argument(
        "--limit",
        type=parse_limit,
        default=DEFAULT_LIMIT,
        help=f"the most the run may cost, in US dollars ({DEFAULT_LIMIT}), or none",
    )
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

    command = commands.add_parser(
        "can-review", parents=[common], help="say whether a review can start"
    )
    command.add_argument("run")
    command.set_defaults(action=can_review)

    command = commands.add_parser("load", parents=[common], help="print a result")
    command.add_argument("run", nargs="?")
    command.add_argument("step", choices=STEPS)
    command.add_argument("--branch", help="look in the runs of this branch instead")
    command.add_argument(
        "--commit",
        default="HEAD",
        help="the commit the result must cover (default: the one checked out)",
    )
    command.set_defaults(action=load)

    command = commands.add_parser(
        "sensitive", parents=[common], help="list the security-sensitive files changed"
    )
    command.add_argument("--base", required=True, help="the ref the branch starts from")
    command.set_defaults(action=sensitive)

    command = commands.add_parser("cost", parents=[common], help="print the cost")
    command.add_argument("run")
    command.set_defaults(action=cost)

    command = commands.add_parser("report", parents=[common], help="print the report")
    command.add_argument("run")
    command.set_defaults(action=report)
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
