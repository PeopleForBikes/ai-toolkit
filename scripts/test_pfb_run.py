"""Tests for the script that keeps the record of the pfb-sdld autonomous runs.

The script ships with the plugin (plugins/pfb-sdld/scripts/pfb_run.py), so it is
loaded here by its path. The commands run as the skills run them, with
`python3 -I` from a git repository, against a data folder outside it.
"""

import ast
import doctest
import importlib.util
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import ModuleType
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "plugins" / "pfb-sdld" / "scripts" / "pfb_run.py"


def load_script() -> ModuleType:
    """Load the run script as a module, without its folder on the path."""
    spec = importlib.util.spec_from_file_location("pfb_run", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["pfb_run"] = module
    spec.loader.exec_module(module)
    return module


pfb_run = load_script()

SESSION = "2f139a26-0000-4000-8000-000000000000"
OTHER_SESSION = "4f88c219-0000-4000-8000-000000000000"
MODEL = "claude-opus-5-5"


def stamp(at: datetime) -> str:
    """Write a time as a transcript does, with its milliseconds."""
    return f"{at:%Y-%m-%dT%H:%M:%S}.{at.microsecond // 1000:03}Z"


def a_command(at: datetime, skill: str = "pfb-implement") -> dict[str, Any]:
    """Return the record of a command the user typed."""
    content = (
        f"<command-message>pfb-sdld:{skill}</command-message>\n"
        f"<command-name>/pfb-sdld:{skill}</command-name>\n"
        "<command-args>--auto #12</command-args>"
    )
    return {**a_message(at), "message": {"role": "user", "content": content}}


def a_message(at: datetime, content: str = "Use the other file.") -> dict[str, Any]:
    """Return the record of a message the user typed."""
    return {
        "type": "user",
        "timestamp": stamp(at),
        "origin": {"kind": "human"},
        "message": {"role": "user", "content": content},
    }


def a_call(
    at: datetime, identifier: str, model: str = MODEL, **usage: Any
) -> dict[str, Any]:
    """Return the record of an API call; the default one costs a cent."""
    tokens = {"input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 500}
    written = {"ephemeral_5m_input_tokens": 0, "ephemeral_1h_input_tokens": 0}
    written = {name: usage.pop(name, count) for name, count in written.items()}
    return {
        "type": "assistant",
        "timestamp": stamp(at),
        "effort": "high",
        "version": "2.1.353",
        "message": {
            "id": identifier,
            "model": model,
            "role": "assistant",
            "content": [{"type": "text", "text": "Done."}],
            "usage": {
                **tokens,
                "cache_creation": written,
                "cache_creation_input_tokens": sum(written.values()),
                "server_tool_use": {"web_search_requests": 0},
                "service_tier": "standard",
                "inference_geo": "global",
                "speed": "standard",
                **usage,
            },
        },
    }


def a_search(
    at: datetime, identifier: str, *uses: str, **usage: Any
) -> dict[str, Any]:
    """Return the record of an API call that uses Claude Code's WebSearch tool."""
    call = a_call(at, identifier, **usage)
    call["message"]["content"] = [
        {"type": "tool_use", "id": use, "name": "WebSearch", "input": {"query": "q"}}
        for use in uses or ("toolu_search",)
    ]
    return call


def a_search_result(
    at: datetime, use: str = "toolu_search", searches: Any = 1
) -> dict[str, Any]:
    """Return the record of a result of the WebSearch tool, with its searches."""
    answer = {"type": "tool_result", "tool_use_id": use, "content": "Links."}
    return {
        "type": "user",
        "timestamp": stamp(at),
        "message": {"role": "user", "content": [answer]},
        "toolUseResult": {
            "query": "q",
            "results": [],
            "durationSeconds": 1.5,
            "searchCount": searches,
        },
    }


# A way of working that has no price: inference kept in the United States.
UNPRICED = {"inference_geo": "us"}


class RunScriptTestCase(unittest.TestCase):
    """A repository with one commit on main, and a data folder beside it."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.temporary = Path(temporary.name).resolve()
        self.repository = self.temporary / "repository"
        self.data = self.temporary / "data"
        self.repository.mkdir()
        # The developer's own git configuration (signing, hooks) stays out.
        self.environment = {
            **{k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.com",
            "CLAUDE_CODE_SESSION_ID": SESSION,
            # Nor are the developer's own transcripts read.
            "CLAUDE_CONFIG_DIR": str(self.temporary / "claude"),
        }
        # The user typed the command a minute ago, and the start gate made a call.
        self.now = datetime.now(timezone.utc)
        self.records = [
            a_command(self.ago(60)),
            a_call(self.ago(50), "msg_gate", output_tokens=5_000),
        ]
        self.write_transcript(self.records)
        self.git("init", "--quiet", "--initial-branch=main")
        self.git("remote", "add", "origin", "git@github.com:PeopleForBikes/demo.git")
        self.commit({"README.md": "demo\n"})

    def ago(self, seconds: float) -> datetime:
        """Return a time before the test started."""
        return self.now - timedelta(seconds=seconds)

    def write_transcript(
        self, records: list[Any], session: str = SESSION, agent: str | None = None
    ) -> Path:
        """Write the transcript of a session, or of one of its agents."""
        folder = self.temporary / "claude" / "projects" / "-demo"
        path = folder / f"{session}.jsonl"
        if agent is not None:
            path = folder / session / "subagents" / f"agent-{agent}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = [json.dumps(record, ensure_ascii=False) for record in records]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path

    def git(self, *arguments: str) -> str:
        """Run git in the repository and return what it prints."""
        return subprocess.run(
            ["git", *arguments],
            cwd=self.repository,
            env=self.environment,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def commit(self, files: dict[str, str]) -> str:
        """Commit files with their content, and return the commit."""
        for name, content in files.items():
            path = self.repository / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        self.git("add", "--all", "--force")
        self.git("commit", "--quiet", "-m", "Change")
        return self.git("rev-parse", "HEAD")

    def run_script(
        self, *arguments: str, data: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        """Run the script in the repository, as a skill does."""
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), *arguments]
            + ["--data", str(self.data) if data is None else data],
            cwd=self.repository,
            env=self.environment,
            check=False,
            capture_output=True,
            text=True,
        )

    def assert_exit(
        self, done: subprocess.CompletedProcess[str], code: int, message: str = ""
    ) -> None:
        """Check the exit code, and that the error output holds a message."""
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        self.assertIn(message, done.stderr)
        self.assertNotIn("Traceback", done.stderr)

    def start(self, source: str = "12", *options: str) -> str:
        """Start a run and return its ID."""
        done = self.run_script(
            *("start", "--skill", "pfb-implement"),
            *("--source", source, "--base", "main", *options),
        )
        self.assert_exit(done, 0)
        return done.stdout.splitlines()[0]

    def record_branch(
        self, run: str, name: str = "main", brief: str | None = "**Goal**: an é."
    ) -> subprocess.CompletedProcess[str]:
        """Record the branch of a run, with its brief if there is one."""
        options = []
        if brief is not None:
            path = self.temporary / "brief.md"
            path.write_text(brief, encoding="utf-8")
            options = ["--brief", str(path)]
        return self.run_script("branch", run, name, *options)

    def start_on_branch(self, name: str = "main") -> str:
        """Start a run whose branch and brief are recorded, and return its ID."""
        run = self.start()
        self.assert_exit(self.record_branch(run, name), 0)
        return run

    def run_folder(self, run: str) -> Path:
        """Return the folder that holds a run."""
        return self.data / "runs" / "PeopleForBikes-demo" / run

    def read_run(self, run: str) -> dict[str, Any]:
        """Return the content of a run's run.json."""
        return json.loads((self.run_folder(run) / "run.json").read_text("utf-8"))

    def save(self, run: str, result: Any) -> subprocess.CompletedProcess[str]:
        """Write a result to a file and save it."""
        path = self.temporary / "result.json"
        path.write_text(json.dumps(result), encoding="utf-8")
        return self.run_script("save", run, "--file", str(path))

    def names(self, run: str) -> list[str]:
        """List the files of a run."""
        return sorted(path.name for path in self.run_folder(run).iterdir())


class StartTest(RunScriptTestCase):
    def test_creates_the_run(self) -> None:
        run = self.start("#12")
        record = self.read_run(run)
        self.assertRegex(record.pop("started_at"), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(
            record,
            {
                "schema": 1,
                "id": run,
                "skill": "pfb-implement",
                "source": {"kind": "issue", "ref": "12"},
                "repository": "PeopleForBikes/demo",
                "base": "main",
                "branch": None,
                "brief": None,
                "sessions": [SESSION],
                "limit_usd": 10,
            },
        )

    def test_prints_the_start_message(self) -> None:
        """Agents do not write it themselves, whatever the instructions say."""
        head = self.git("rev-parse", "HEAD")
        for source, name in {"12": "#12", "specs/0004-a": "specs/0004-a"}.items():
            with self.subTest(source=source):
                done = self.run_script(
                    *("start", "--skill", "pfb-implement"),
                    *("--source", source, "--base", "main"),
                )
                run, blank, message = done.stdout.split("\n", 2)
                self.assertRegex(run, r"^\d{8}-\d{6}-[0-9a-f]{4}$")
                self.assertEqual(blank, "")
                self.assertIn(f"{run}, on {name}, based on main at {head[:7]}.", message)
                self.assertIn("once it has cost more than $10,", message)
                self.assertIn("can pass the limit by the cost of the work", message)

    def test_a_check_started_by_hand(self) -> None:
        """A person is there: nothing of an unattended run is announced."""
        done = self.run_script(
            *("start", "--skill", "pfb-verify", "--source", "12"),
            *("--base", "main", "--limit", "none"),
        )
        self.assert_exit(done, 0)
        run = done.stdout.splitlines()[0]
        self.assertIn(f"{run} holds the result of pfb-verify, on #12", done.stdout)
        self.assertNotIn("Nothing more is asked", done.stdout)
        self.assertNotIn("limit", done.stdout)
        self.assertIsNone(self.read_run(run)["limit_usd"])

    def test_a_local_branch(self) -> None:
        """Its branch is known from the start, and nothing will be pushed."""
        done = self.run_script(
            *("start", "--skill", "pfb-review-local-fix"),
            *("--source", "branch:main", "--base", "main"),
        )
        self.assert_exit(done, 0)
        run = done.stdout.splitlines()[0]
        record = self.read_run(run)
        self.assertEqual(record["source"], {"kind": "branch", "ref": "main"})
        self.assertEqual(record["branch"], "main")
        self.assertEqual(record["limit_usd"], 10)
        self.assertIn("nothing is published", done.stdout)
        self.assertNotIn("push", done.stdout)
        self.assert_exit(self.record_branch(run), 2, "recorded when it started")
        self.assert_exit(self.save(run, a_result("review")), 0)

    def test_a_branch_is_the_source_of_one_skill(self) -> None:
        for skill, source, message in (
            ("pfb-implement", "branch:main", "only with it"),
            ("pfb-review-local-fix", "12", "only with it"),
            ("pfb-review-local-fix", "branch:missing", "rev-parse"),
            ("pfb-review-local-fix", "branch:a$(id)", "neither"),
            ("pfb-review-local-fix", "branch:-f", "neither"),
        ):
            with self.subTest(skill=skill, source=source):
                done = self.run_script(
                    *("start", "--skill", skill, "--source", source),
                    *("--base", "main"),
                )
                self.assert_exit(done, 2, message)
        self.assertFalse((self.data / "runs").exists())

    def test_only_the_owner_can_read_it(self) -> None:
        """A result can hold a suspected vulnerability."""
        folder = self.run_folder(self.start())
        self.assertEqual(stat.S_IMODE(folder.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((folder / "run.json").stat().st_mode), 0o600)

    def test_specification(self) -> None:
        run = self.start("member/specs/0004-speed-limits/")
        self.assertEqual(
            self.read_run(run)["source"],
            {"kind": "spec", "ref": "member/specs/0004-speed-limits"},
        )

    def test_two_runs_do_not_meet(self) -> None:
        self.assertNotEqual(self.start(), self.start())

    def test_wrong_arguments(self) -> None:
        good = {"--skill": "pfb-implement", "--source": "12", "--base": "main"}
        wrong = [
            {"--skill": "pfb-issue"},
            {"--source": "fix the city case"},
            {"--source": "0"},
            {"--source": "docs/0004-speed-limits"},
            {"--source": "../specs/0004-speed-limits"},
            {"--base": "origin/missing"},
            {"--base": "--all"},
            *({"--limit": limit} for limit in ("0", "-5", "$5", "nan", "1e3", "all")),
            {"--limit": "0.00"},
            {"--limit": ""},
        ]
        for change in wrong:
            with self.subTest(change=change):
                # The "=" form, so that argparse does not read "--all" as a flag.
                options = [f"{k}={v}" for k, v in {**good, **change}.items()]
                self.assert_exit(self.run_script("start", *options), 2)
        self.assertFalse(self.data.exists())

    def test_missing_arguments(self) -> None:
        self.assert_exit(self.run_script("start", "--source", "12"), 2, "--skill")
        self.assert_exit(self.run_script(), 2)
        self.assert_exit(self.run_script("stop"), 2, "invalid choice")

    def test_no_session(self) -> None:
        del self.environment["CLAUDE_CODE_SESSION_ID"]
        done = self.run_script(
            "start", "--skill", "pfb-implement", "--source", "12", "--base", "main"
        )
        self.assert_exit(done, 2, "CLAUDE_CODE_SESSION_ID")

    def test_data_folder(self) -> None:
        """Results never land in a working tree, where they could be committed."""
        link = self.temporary / "link"
        link.symlink_to(self.repository)
        wrong = {
            "${CLAUDE_PLUGIN_DATA}": "absolute",
            "": "absolute",
            str(self.repository): "outside the repository",
            str(self.repository / "data"): "outside the repository",
            str(link / "data"): "outside the repository",
        }
        for data, message in wrong.items():
            with self.subTest(data=data):
                done = self.run_script(
                    *("start", "--skill", "pfb-implement", "--source", "12"),
                    *("--base", "main"),
                    data=data,
                )
                self.assert_exit(done, 2, message)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_outside_a_repository(self) -> None:
        self.repository = self.temporary
        done = self.run_script(
            "start", "--skill", "pfb-implement", "--source", "12", "--base", "main"
        )
        self.assert_exit(done, 2, "git")

    def test_remote_without_a_repository(self) -> None:
        for url in ("demo", "git@github.com:../demo"):
            with self.subTest(url=url):
                self.git("remote", "set-url", "origin", url)
                done = self.run_script(
                    *("start", "--skill", "pfb-implement", "--source", "12"),
                    *("--base", "main"),
                )
                self.assert_exit(done, 2, "remote origin")


class LimitTest(RunScriptTestCase):
    """The run stops at a cost that the user knows when it starts."""

    def spend(self, output_tokens: int) -> None:
        """Add a call to the transcript: 50,000 tokens cost a dollar."""
        work = a_call(self.ago(-5), "msg_work", output_tokens=output_tokens)
        self.write_transcript([*self.records, work])

    def test_the_limit_is_stored_and_announced(self) -> None:
        for option, stored, message in (
            ("3", 3, "more than $3,"),
            ("7.5", 7.5, "more than $7.50,"),
            ("none", None, "No cost limit applies."),
        ):
            with self.subTest(option=option):
                done = self.run_script(
                    *("start", "--skill", "pfb-implement", "--source", "12"),
                    *("--base", "main", "--limit", option),
                )
                self.assert_exit(done, 0)
                self.assertIn(message, done.stdout)
                run = done.stdout.splitlines()[0]
                self.assertEqual(self.read_run(run)["limit_usd"], stored)

    def test_no_start_without_a_cost(self) -> None:
        """A limit that cannot be enforced refuses the run, unless it is off."""
        unpriced = a_call(self.ago(50), "msg_gate", **UNPRICED)
        for records, reason in (
            (self.records[:1], "no API call"),
            # Without a price, the limit would never stop the run.
            (
                [self.records[0], unpriced],
                "the price of the latest call of the session, to claude-opus-5-5, "
                "is not known, and the limit would not count its work",
            ),
            ([], "command"),
            (None, "not found"),
        ):
            with self.subTest(reason=reason):
                if records is None:
                    self.environment["CLAUDE_CONFIG_DIR"] = str(self.temporary)
                else:
                    self.write_transcript(records)
                done = self.run_script(
                    *("start", "--skill", "pfb-implement", "--source", "12"),
                    *("--base", "main"),
                )
                self.assert_exit(done, 2, reason)
                self.assertIn("--limit none", done.stderr)
                self.assertFalse(self.data.exists())
        self.start("12", "--limit", "none")

    def test_no_start_without_a_price_for_the_latest_call(self) -> None:
        """The session's latest call shows how the run works, whatever came before."""
        unpriced = a_call(self.ago(40), "msg_unpriced", **UNPRICED)
        start = ("start", "--skill", "pfb-implement", "--source", "12")
        # An agent that works with a price does not change it.
        self.write_transcript([a_call(self.ago(45), "msg_agent")], agent="a1")
        for records in (
            [self.records[0], a_call(self.ago(50), "msg_gate", **UNPRICED)],
            # A way of working without a price, chosen during the start gate.
            [*self.records, unpriced],
        ):
            with self.subTest(records=len(records)):
                self.write_transcript(records)
                done = self.run_script(*start, "--base", "main")
                self.assert_exit(done, 2, "the latest call of the session")
                self.assertIn("--limit none", done.stderr)
                self.assertFalse(self.data.exists())
        # Given up during the start gate.
        end = a_call(self.ago(30), "msg_end")
        self.write_transcript([self.records[0], unpriced, end])
        self.start("12", "--limit", "1")

    def test_fast_mode_and_web_searches_have_a_price(self) -> None:
        """A run in fast mode that searches the web keeps its limit."""
        fast = {"speed": "fast", "server_tool_use": {"web_search_requests": 2}}
        gate = a_call(self.ago(45), "msg_fast_gate", **fast)
        self.write_transcript([*self.records, gate])
        run = self.start("12", "--limit", "1")
        work = a_call(self.ago(-5), "msg_work", **fast)
        self.write_transcript([*self.records, gate, work])
        done = self.run_script("cost", run)
        self.assert_exit(done, 0)
        # The gate's 10 cents, then 4 for each fast call: 2 of output, 2 of searches.
        self.assertIn("Cost so far: $0.18,", done.stdout)
        self.assertIn("The limit is $1.", done.stdout)

    def test_below_and_above(self) -> None:
        """The start gate already cost 10 cents."""
        run = self.start("12", "--limit", "1")
        self.spend(45_000)
        done = self.run_script("cost", run)
        self.assert_exit(done, 0)
        self.assertIn("Cost so far: $1.00,", done.stdout)
        self.assertIn("The limit is $1.", done.stdout)
        self.spend(45_001)
        done = self.run_script("cost", run)
        self.assert_exit(done, 3)
        self.assertIn("more than the limit of $1: the run must stop", done.stdout)

    def test_the_calls_with_a_price_are_enough_to_stop(self) -> None:
        """A call whose price is not known does not turn the limit off."""
        run = self.start("12", "--limit", "1")
        self.write_transcript([a_call(self.ago(-6), "m", **UNPRICED)], agent="a1")
        self.spend(45_001)
        done = self.run_script("cost", run)
        self.assert_exit(done, 3)
        self.assertIn("Cost so far: at least $1.00,", done.stdout)
        self.assertIn("more than the limit of $1: the run must stop", done.stdout)

    def test_below_the_limit_with_an_unknown_price(self) -> None:
        """An agent of the start gate, before the start, leaves the limit on."""
        run = self.start("12", "--limit", "1")
        self.write_transcript([a_call(self.ago(45), "m", "claude-opus-9")], agent="a1")
        done = self.run_script("cost", run)
        self.assert_exit(done, 0)
        self.assertIn("Cost so far: at least $0.10,", done.stdout)
        self.assertIn("the price of a call to claude-opus-9 is not known", done.stdout)
        self.assertIn("only compared with the calls whose price is known", done.stdout)

    def test_work_without_a_price_stops_the_run(self) -> None:
        """Chosen after the start, it would leave the limit counting nothing."""
        for option, code in (("1", 3), ("none", 0)):
            with self.subTest(limit=option):
                self.write_transcript(self.records)
                run = self.start("12", "--limit", option)
                unpriced = a_call(self.ago(-5), "msg_unpriced", **UNPRICED)
                self.write_transcript([*self.records, unpriced])
                done = self.run_script("cost", run)
                self.assert_exit(done, code)
                if code:
                    self.assertIn("Cost so far: at least $0.10,", done.stdout)
                    self.assertIn(
                        "The price of a call of the session since the start, to "
                        "claude-opus-5-5, is not known, and the limit would not "
                        "count its work: the run must stop.",
                        done.stdout,
                    )
                    self.assertIn("--limit none", done.stdout)

    def test_work_without_a_price_between_two_comparisons(self) -> None:
        """A call with a price hides none of the calls without one before it."""
        self.write_transcript(self.records)
        run = self.start("12", "--limit", "1")
        unpriced = a_call(self.ago(-5), "msg_unpriced", **UNPRICED)
        later = a_call(self.ago(-6), "msg_later")
        self.write_transcript([*self.records, unpriced, later])
        done = self.run_script("cost", run)
        self.assert_exit(done, 3)
        self.assertIn("a call of the session since the start", done.stdout)
        # Work without a price in the start gate alone, given up before the start,
        # does not stop the run.
        gate = a_call(self.ago(45), "msg_gate_unpriced", **UNPRICED)
        end = a_call(self.ago(30), "msg_end")
        self.write_transcript([*self.records, gate, end])
        run = self.start("12", "--limit", "1")
        self.write_transcript([*self.records, gate, end, later])
        self.assert_exit(self.run_script("cost", run), 0)

    def test_an_agent_without_a_price_stops_the_run(self) -> None:
        """The limit would not count its work, as it would not count a session's."""
        for change in (UNPRICED, {"model": "claude-opus-9"}):
            with self.subTest(change=change):
                run = self.start("12", "--limit", "1")
                work = a_call(self.ago(-5), "msg_agent", **change)
                self.write_transcript([work], agent="a1")
                done = self.run_script("cost", run)
                self.assert_exit(done, 3)
                self.assertIn("a call of an agent since the start", done.stdout)
                self.assertIn("--limit none", done.stdout)

    def test_no_start_above_the_limit(self) -> None:
        """The start gate alone can cost more: the work must not begin."""
        start = ("start", "--skill", "pfb-implement", "--source", "12")
        done = self.run_script(*start, "--base", "main", "--limit", "0.09")
        self.assert_exit(done, 3, "the start gate alone cost $0.10")
        self.assertIn("the limit of $0.09", done.stderr)
        self.assertEqual(done.stdout, "")
        self.assertFalse(self.data.exists())
        self.start("12", "--limit", "0.10")

    def test_a_start_gate_with_an_unknown_price(self) -> None:
        """The limit applies to the calls that have a price, as in cost."""
        unknown = a_call(self.ago(45), "msg_unknown", "claude-opus-9")
        self.write_transcript([unknown], agent="a1")
        start = ("start", "--skill", "pfb-implement", "--source", "12")
        done = self.run_script(*start, "--base", "main", "--limit", "0.09")
        self.assert_exit(done, 3, "the start gate alone cost at least $0.10")
        self.assertFalse(self.data.exists())
        done = self.run_script(*start, "--base", "main", "--limit", "1")
        self.assert_exit(done, 0)
        self.assertIn("The price of a call to claude-opus-9 is not known:", done.stdout)
        self.assertIn("compared with\n  the other calls alone.", done.stdout)

    def test_default_limit(self) -> None:
        run = self.start()
        self.spend(500_000)
        self.assert_exit(self.run_script("cost", run), 3)

    def test_agents_count(self) -> None:
        run = self.start("12", "--limit", "1")
        work = a_call(self.ago(-5), "msg_agent", output_tokens=60_000)
        self.write_transcript([work], agent="a1")
        self.assert_exit(self.run_script("cost", run), 3)

    def test_without_a_limit(self) -> None:
        run = self.start("12", "--limit", "none")
        self.spend(5_000_000)
        done = self.run_script("cost", run)
        self.assert_exit(done, 0)
        self.assertIn("Cost so far: $100.10,", done.stdout)
        self.write_transcript([])
        self.assert_exit(self.run_script("cost", run), 0)
        self.assertNotIn("limit_enforced", self.read_run(run))

    def test_a_cost_that_becomes_unreadable(self) -> None:
        """The run goes on, and the record keeps that the limit was not enforced."""
        run = self.start("12", "--limit", "1")
        self.write_transcript([])
        done = self.run_script("cost", run)
        self.assert_exit(done, 0)
        self.assertIn("The limit is not enforced: go on.", done.stdout)
        self.spend(1)
        self.assert_exit(self.run_script("cost", run), 0)
        self.assertIs(self.read_run(run)["limit_enforced"], False)


class BranchTest(RunScriptTestCase):
    def test_records_the_branch(self) -> None:
        run = self.start()
        before = self.read_run(run)
        self.git("switch", "--quiet", "-c", "issues/12/city-case")
        done = self.record_branch(run, "issues/12/city-case", "\n## Brief\n\nAn é.\n")
        self.assert_exit(done, 0)
        self.assertEqual(done.stdout, "## Brief\n\nAn é.\n")
        recorded = {"branch": "issues/12/city-case", "brief": "## Brief\n\nAn é."}
        self.assertEqual(self.read_run(run), {**before, **recorded})

    def test_an_issue_needs_its_brief(self) -> None:
        run = self.start()
        self.assert_exit(self.record_branch(run, brief=None), 2, "--brief is needed")
        self.assert_exit(self.record_branch(run, brief=" \n"), 2, "empty")
        missing = str(self.temporary / "missing.md")
        done = self.run_script("branch", run, "main", "--brief", missing)
        self.assert_exit(done, 2, "the brief cannot be read")
        self.assertIsNone(self.read_run(run)["branch"])

    def test_a_specification_is_its_own_brief(self) -> None:
        run = self.start("specs/0004-speed-limits")
        self.assert_exit(self.record_branch(run), 2, "--brief is for an issue")
        self.assertIsNone(self.read_run(run)["branch"])
        done = self.record_branch(run, brief=None)
        self.assert_exit(done, 0)
        self.assertEqual(done.stdout, "")
        self.assertEqual(self.read_run(run)["branch"], "main")

    def test_a_branch_that_is_only_on_origin(self) -> None:
        """A pull request can be checked without its branch, but not written."""
        self.git("update-ref", "refs/remotes/origin/feature", "HEAD")
        writing = self.start()
        self.assert_exit(self.record_branch(writing, "feature"), 2)
        done = self.run_script(
            *("start", "--skill", "pfb-verify", "--source", "12"),
            *("--base", "main", "--limit", "none"),
        )
        checking = done.stdout.splitlines()[0]
        self.assert_exit(self.record_branch(checking, "feature"), 0)
        self.assertEqual(self.read_run(checking)["branch"], "feature")
        self.assert_exit(self.record_branch(checking, "missing"), 2)

    def test_unknown_branch(self) -> None:
        run = self.start()
        self.assert_exit(self.record_branch(run, "missing"), 2, "rev-parse")
        self.assertIsNone(self.read_run(run)["branch"])

    def test_unknown_run(self) -> None:
        self.start()
        wrong = {
            "20261218-201500-a1b2": "there is no run",
            "../PeopleForBikes-demo": "not the ID",
            "latest": "not the ID",
        }
        for run, message in wrong.items():
            with self.subTest(run=run):
                self.assert_exit(self.run_script("branch", run, "main"), 2, message)

    def test_unknown_schema(self) -> None:
        run = self.start()
        path = self.run_folder(run) / "run.json"
        for schema in (2, "1", True, None):
            with self.subTest(schema=schema):
                path.write_text(json.dumps({"schema": schema, "id": run}), "utf-8")
                done = self.run_script("branch", run, "main")
                self.assert_exit(done, 2, "schema")

    def test_damaged_record(self) -> None:
        run = self.start()
        path = self.run_folder(run) / "run.json"
        for content in ('{"schema": 1', "[]"):
            with self.subTest(content=content):
                path.write_text(content, "utf-8")
                self.assert_exit(self.run_script("branch", run, "main"), 2, "run.json")


COMMIT = "7cc4c52" + "0" * 33


def a_decision(question: str = "Where is the case ignored?") -> dict[str, Any]:
    """Return a valid decision."""
    return {
        "question": question,
        "why": "The issue does not say where.",
        "options": ["at lookup", "on input"],
        "chosen": "at lookup",
        "reason": "It keeps the names as given.",
        "confidence": "high",
        "reversal_cost": "low",
        "would_change_if": "Names are compared elsewhere too.",
        "where": "src/cities.py:42",
    }


def a_finding(**changes: Any) -> dict[str, Any]:
    """Return a valid finding."""
    return {
        "title": "The empty name matches every city",
        "class": "branch",
        "where": "src/cities.py:42",
        "scenario": "An empty --city.",
        "expected": "An error.",
        "vulnerability": False,
        "status": "open",
        **changes,
    }


def a_criterion(**changes: Any) -> dict[str, Any]:
    """Return a valid criterion."""
    return {
        "id": "1",
        "text": "--city ignores case.",
        "method": "Run the command with AUSTIN.",
        "expected": "The same output as with austin.",
        "observed": "The same output.",
        "vulnerability": False,
        "result": "passed",
        **changes,
    }


def a_result(step: str = "implement", **changes: Any) -> dict[str, Any]:
    """Return a valid result of a step that is done."""
    result: dict[str, Any] = {
        "schema": 1,
        "step": step,
        "outcome": "done",
        "commit": COMMIT,
        "decisions": [],
        "findings": [],
        "criteria": [],
        "open": [],
        "learnings": [],
    }
    if step == "implement":
        result["brief"] = "**Goal**: ignore the case of --city."
    if step in ("implement", "fix"):
        result["quality"] = {"command": "just ci", "result": "passed"}
    return {**result, **changes}


def a_stop(step: str = "implement", **changes: Any) -> dict[str, Any]:
    """Return a valid result of a step that reached a hard stop."""
    stop = {"reason": "scope", "message": "Another module needs the change."}
    return a_result(step, **{"outcome": "stopped", "stop": stop, **changes})


def without(value: dict[str, Any], name: str) -> dict[str, Any]:
    """Return a copy without one field."""
    return {key: item for key, item in value.items() if key != name}


class ResultFormTest(unittest.TestCase):
    """The form of the results, which later phases read without changing it."""

    def assert_problem(self, result: Any, field: str) -> None:
        """Check that a result is refused for one field, and only that one."""
        problems = pfb_run.result_problems(result)
        self.assertEqual([line.split(":")[0] for line in problems], [field], problems)

    def test_valid_forms(self) -> None:
        valid = {
            "implement": a_result(decisions=[a_decision()], learnings=["A trap."]),
            "review": a_result("review", findings=[a_finding()], open=["A question."]),
            "fix": a_result(
                "fix",
                findings=[
                    a_finding(status="fixed"),
                    a_finding(status="disputed", reason="It is deliberate."),
                ],
            ),
            "verify": a_result(
                "verify",
                criteria=[
                    a_criterion(),
                    a_criterion(result="failed"),
                    a_criterion(result="not-run", observed="", reason="No database."),
                ],
            ),
            "stopped": a_stop(),
            "stopped before the brief": a_stop(brief=None, quality=None),
            "stopped on quality": a_stop(
                quality={"command": "just ci", "result": "failed"}
            ),
            "stopped review": a_stop("review"),
            "stopped fix": a_stop("fix", quality=None),
            "stopped fix, not finished": a_stop(
                "fix", findings=[a_finding(status="fixed"), a_finding(status="open")]
            ),
        }
        for name, result in valid.items():
            with self.subTest(name=name):
                self.assertEqual(pfb_run.result_problems(result), [])
        for reason in pfb_run.STOP_REASONS:
            with self.subTest(reason=reason):
                result = a_stop(stop={"reason": reason, "message": "Why."})
                self.assertEqual(pfb_run.result_problems(result), [])

    def test_every_field_is_needed(self) -> None:
        for name in a_stop():
            with self.subTest(field=name):
                self.assert_problem(without(a_stop(), name), name)

    def test_every_nested_field_is_needed(self) -> None:
        nested = {
            "decisions": a_decision(),
            "findings": a_finding(status="disputed", reason="It is deliberate."),
            "criteria": a_criterion(result="not-run", reason="No database."),
        }
        for place, value in nested.items():
            for name in value:
                if name in ("status", "result"):
                    continue  # Below: without it, "reason" is not expected either.
                with self.subTest(place=place, field=name):
                    result = a_result(**{place: [without(value, name)]})
                    self.assert_problem(result, f"{place}[0].{name}")
        for place, value in (
            ("findings", without(a_finding(), "status")),
            ("criteria", without(a_criterion(), "result")),
        ):
            with self.subTest(place=place):
                problems = pfb_run.result_problems(a_result(**{place: [value]}))
                self.assertEqual(len(problems), 1, problems)
        for name in ("reason", "message"):
            with self.subTest(place="stop", field=name):
                result = a_stop()
                result["stop"] = without(result["stop"], name)
                self.assert_problem(result, f"stop.{name}")
        for name in ("command", "result"):
            with self.subTest(place="quality", field=name):
                result = a_result()
                result["quality"] = without(result["quality"], name)
                self.assert_problem(result, f"quality.{name}")

    def test_wrong_values(self) -> None:
        wrong = {
            "schema": a_result(schema=2),
            "step": {**a_result("review"), "step": "publish"},
            "outcome": a_result(outcome="passed"),
            "commit": a_result(commit="7cc4c52"),
            "decisions": a_result(decisions={}),
            "open": a_result(open="nothing"),
            "open[0]": a_result(open=[" "]),
            "learnings[1]": a_result(learnings=["A trap.", 3]),
            "brief": a_result(brief=None),
            "quality": a_result(quality=None),
            "stop.reason": a_stop(stop={"reason": "tired", "message": "Why."}),
            "decisions[0]": a_result(decisions=["at lookup"]),
            "decisions[0].options": a_result(
                decisions=[{**a_decision(), "options": ["at lookup"]}]
            ),
            "decisions[0].confidence": a_result(
                decisions=[{**a_decision(), "confidence": "certain"}]
            ),
            "decisions[0].reversal_cost": a_result(
                decisions=[{**a_decision(), "reversal_cost": 1}]
            ),
            "findings[0].class": a_result(findings=[a_finding(**{"class": "mine"})]),
            "findings[0].vulnerability": a_result(
                findings=[a_finding(vulnerability="no")]
            ),
            "findings[0].status": a_result(findings=[a_finding(status="closed")]),
            "criteria[0].result": a_result(criteria=[a_criterion(result="ok")]),
            "criteria[0].observed": a_result(criteria=[a_criterion(observed="")]),
            "criteria[0].vulnerability": a_result(
                criteria=[a_criterion(vulnerability="no")]
            ),
        }
        for field, result in wrong.items():
            with self.subTest(field=field):
                self.assert_problem(result, field)
        for schema in (True, None, "1"):
            with self.subTest(schema=schema):
                self.assert_problem(a_result(schema=schema), "schema")

    def test_unexpected_fields(self) -> None:
        """A field in the wrong place is refused rather than ignored."""
        self.assert_problem(a_result(notes="x"), "notes")
        self.assert_problem(a_result(saved_at="2026-12-19T10:00:00Z"), "saved_at")
        self.assert_problem(a_result(stop=a_stop()["stop"]), "stop")
        self.assert_problem(a_result("review", brief="x"), "brief")
        self.assert_problem(a_result("fix", brief="x"), "brief")
        self.assert_problem(
            a_result("review", quality=a_result()["quality"]), "quality"
        )
        self.assert_problem(
            a_result(findings=[a_finding(reason="x")]), "findings[0].reason"
        )

    def test_done_means_the_quality_command_passed(self) -> None:
        quality = {"command": "just ci", "result": "failed"}
        for step in ("implement", "fix"):
            with self.subTest(step=step):
                result = a_result(step, quality=quality)
                self.assert_problem(result, "quality.result")

    def test_a_fix_says_whether_the_quality_command_passed(self) -> None:
        """Without it, the report would show the result from before the fix."""
        self.assert_problem(without(a_result("fix"), "quality"), "quality")
        before = a_result(quality={"command": "just ci", "result": "passed"})
        after = a_stop("fix", quality={"command": "just ci", "result": "failed"})
        self.assertEqual(pfb_run.write_quality([before, after]), "`just ci` failed")


class DocumentedFormTest(unittest.TestCase):
    """The agents write their results from references/run-results.md."""

    text = (
        ROOT / "plugins/pfb-sdld/skills/pfb-implement/references/run-results.md"
    ).read_text(encoding="utf-8")

    def test_the_example_is_valid(self) -> None:
        example = re.search(r"(?s)```json\n(\{\n.*?\n\})\n```", self.text)
        assert example is not None
        result = json.loads(example[1])
        self.assertEqual(pfb_run.result_problems(result), [])
        stop = re.search(r'(?m)^"stop": (\{.*\})$', self.text)
        assert stop is not None
        result = {**result, "outcome": "stopped", "stop": json.loads(stop[1])}
        self.assertEqual(pfb_run.result_problems(result), [])

    def test_every_word_the_script_accepts_is_named(self) -> None:
        for word in (*pfb_run.STEPS, *pfb_run.STOP_REASONS, *pfb_run.LEVELS):
            with self.subTest(word=word):
                self.assertIn(f"`{word}`", self.text)

    def test_every_command_is_listed(self) -> None:
        listed = re.findall(r"(?m)^\| `<run script> ([a-z-]+) ", self.text)
        for name in (
            *("start", "branch", "save", "load"),
            *("can-review", "sensitive", "cost", "report"),
        ):
            with self.subTest(command=name):
                self.assertIn(name, listed)


class SaveTest(RunScriptTestCase):
    def test_numbers_the_results(self) -> None:
        run = self.start_on_branch()
        for step in ("implement", "review", "fix", "review"):
            self.assert_exit(self.save(run, a_result(step)), 0)
        self.assertEqual(
            self.names(run),
            ["01-implement.json", "02-review.json", "03-fix.json", "04-review.json"]
            + ["run.json"],
        )
        saved = json.loads((self.run_folder(run) / "03-fix.json").read_text("utf-8"))
        self.assertRegex(saved.pop("saved_at"), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(saved, a_result("fix"))

    def test_invalid_result(self) -> None:
        run = self.start_on_branch()
        done = self.save(run, a_result(commit="HEAD", brief=""))
        self.assert_exit(done, 2, "commit: ")
        self.assertIn("brief: ", done.stderr)
        self.assert_exit(self.save(run, "done"), 2)
        path = self.temporary / "result.json"
        path.write_text("{", encoding="utf-8")
        self.assert_exit(self.run_script("save", run, "--file", str(path)), 2, "read")
        missing = str(self.temporary / "missing.json")
        self.assert_exit(self.run_script("save", run, "--file", missing), 2, "read")
        self.assertEqual(self.names(run), ["run.json"])

    def test_unknown_run(self) -> None:
        self.assert_exit(self.save("20261218-201500-a1b2", a_result()), 2, "no run")

    def test_work_is_not_done_without_a_branch(self) -> None:
        """Otherwise a run can skip the brief, which the branch command shows."""
        run = self.start()
        self.assert_exit(self.save(run, a_result()), 2, "the run has no branch")
        self.assertEqual(self.names(run), ["run.json"])
        # A run can stop before it has one.
        self.assert_exit(self.save(run, a_stop()), 0)

    def test_three_decisions_in_the_whole_run(self) -> None:
        run = self.start_on_branch()
        first = a_result(decisions=[a_decision("A?"), a_decision("B?")])
        self.assert_exit(self.save(run, first), 0)
        third = a_result("fix", decisions=[a_decision("C?")])
        self.assert_exit(self.save(run, third), 0)
        fourth = a_result("fix", decisions=[a_decision("D?")])
        self.assert_exit(self.save(run, fourth), 4, "4 decisions")
        self.assertEqual(
            self.names(run), ["01-implement.json", "02-fix.json", "run.json"]
        )
        # The stop itself can still be saved, without the fourth decision.
        stop = {"reason": "decision", "message": "D?"}
        self.assert_exit(self.save(run, a_stop("fix", stop=stop)), 0)

    def test_four_decisions_in_one_step(self) -> None:
        run = self.start_on_branch()
        result = a_result(decisions=[a_decision(f"{name}?") for name in "ABCD"])
        self.assert_exit(self.save(run, result), 4)
        self.assertEqual(self.names(run), ["run.json"])

    def test_a_step_saved_again_repeats_its_decisions(self) -> None:
        run = self.start_on_branch()
        result = a_result(decisions=[a_decision(f"{name}?") for name in "ABC"])
        self.assert_exit(self.save(run, result), 0)
        self.assert_exit(self.save(run, result), 0)

    def test_decisions_of_another_run_do_not_count(self) -> None:
        result = a_result(decisions=[a_decision(f"{name}?") for name in "ABC"])
        self.assert_exit(self.save(self.start_on_branch(), result), 0)
        other = a_result(decisions=[a_decision("D?")])
        self.assert_exit(self.save(self.start_on_branch(), other), 0)


class ReviewLimitTest(RunScriptTestCase):
    """A run makes at most three reviews, those after a failed check included."""

    def test_a_fourth_review_is_refused(self) -> None:
        run = self.start_on_branch()
        for step in ("implement", "review", "fix", "review", "verify", "fix"):
            self.assert_exit(self.save(run, a_result(step)), 0)
        self.assert_exit(self.save(run, a_stop("review")), 0)
        before = self.names(run)
        self.assert_exit(self.save(run, a_result("review")), 4, "3 reviews")
        self.assertEqual(self.names(run), before)
        self.assert_exit(self.save(run, a_result("verify")), 0)

    def test_a_fourth_review_does_not_start(self) -> None:
        """Refused only when it is saved, it would already be paid for."""
        run = self.start_on_branch()
        for number in (1, 2, 3):
            done = self.run_script("can-review", run)
            self.assert_exit(done, 0)
            self.assertEqual(done.stdout, f"Review {number} of 3 can start.\n")
            self.assert_exit(self.save(run, a_result("review")), 0)
            self.assert_exit(self.save(run, a_result("fix")), 0)
        before = self.names(run)
        done = self.run_script("can-review", run)
        self.assert_exit(done, 4, "do not start another one")
        self.assertEqual(done.stdout, "")
        self.assertEqual(self.names(run), before)

    def test_only_a_known_run_can_review(self) -> None:
        done = self.run_script("can-review", "20261218-201500-a1b2")
        self.assert_exit(done, 2, "no run")

    def test_a_cost_stop_is_not_another_review(self) -> None:
        """The cost is compared once the review is saved: its stop comes after."""
        cost = {"reason": "cost", "message": "Above the limit."}
        steps = ("review", "fix", "review", "fix", "review")
        for made, count in ((1, "1 round"), (3, "3 rounds")):
            with self.subTest(reviews=made):
                run = self.start_on_branch()
                for step in steps[: 2 * made - 1]:
                    self.assert_exit(self.save(run, a_result(step)), 0)
                self.assert_exit(self.save(run, a_stop("review", stop=cost)), 0)
                done = self.run_script("report", run)
                self.assert_exit(done, 0)
                self.assertIn("**Outcome:** stopped (`cost`)\n", done.stdout)
                self.assertIn(f"**Review:** {count},", done.stdout)

    def test_only_a_stop_of_the_same_review_is_free(self) -> None:
        run = self.start_on_branch()
        for step in ("review", "fix", "review", "fix", "review"):
            self.assert_exit(self.save(run, a_result(step)), 0)
        other = a_stop("review", commit="1" * 40)
        for result in (a_result("review"), other):
            self.assert_exit(self.save(run, result), 4, "3 reviews")


class LoadTest(RunScriptTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.git("switch", "--quiet", "-c", "city-case")
        self.head = self.commit({"src/cities.py": "x = 1\n"})

    def test_prints_the_result(self) -> None:
        run = self.start_on_branch()
        self.save(run, a_result(commit=self.head, brief="First, with an é."))
        self.save(run, a_result(commit=self.head, brief="Second."))
        self.save(run, a_result("review", commit=self.head))
        done = self.run_script("load", run, "implement")
        self.assert_exit(done, 0)
        self.assertEqual(json.loads(done.stdout)["brief"], "Second.")

    def test_missing_result(self) -> None:
        run = self.start_on_branch()
        self.save(run, a_result(commit=self.head))
        self.assert_exit(self.run_script("load", run, "review"), 5, "no review result")

    def test_outdated_result(self) -> None:
        run = self.start_on_branch()
        self.save(run, a_result(commit=self.head))
        self.commit({"src/cities.py": "x = 2\n"})
        done = self.run_script("load", run, "implement")
        self.assert_exit(done, 5, self.head)
        self.assertEqual(done.stdout, "")

    def test_by_branch(self) -> None:
        run = self.start_on_branch()
        self.assert_exit(self.record_branch(run, "city-case"), 0)
        self.save(run, a_result(commit=self.head))
        other = self.start()
        self.assert_exit(self.record_branch(other, "city-case"), 0)
        self.save(other, a_result("review", commit=self.head))
        done = self.run_script("load", "implement", "--branch", "city-case")
        self.assert_exit(done, 0)
        self.assertEqual(json.loads(done.stdout)["step"], "implement")
        done = self.run_script("load", "implement", "--branch", "main")
        self.assert_exit(done, 5)
        done = self.run_script("load", "verify", "--branch", "city-case")
        self.assert_exit(done, 5)

    def test_by_branch_that_is_not_checked_out(self) -> None:
        """A check finds the brief of a branch while another is checked out."""
        run = self.start_on_branch("city-case")
        self.save(run, a_result(commit=self.head))
        self.git("switch", "--quiet", "main")
        load = ("load", "implement", "--branch", "city-case")
        self.assert_exit(self.run_script(*load), 5, self.git("rev-parse", "main"))
        for commit in (self.head, "city-case"):
            with self.subTest(commit=commit):
                done = self.run_script(*load, "--commit", commit)
                self.assert_exit(done, 0)
                self.assertEqual(json.loads(done.stdout)["commit"], self.head)
        done = self.run_script("load", run, "implement", "--commit", self.head)
        self.assert_exit(done, 0)

    def test_commit_asked_for_is_not_covered(self) -> None:
        """What is checked out does not matter once a commit is asked for."""
        run = self.start_on_branch()
        old = self.head
        new = self.commit({"src/cities.py": "x = 2\n"})
        self.save(run, a_result(commit=new))
        done = self.run_script("load", run, "implement", "--commit", old)
        self.assert_exit(done, 5, old)
        self.assertEqual(done.stdout, "")
        done = self.run_script("load", run, "implement", "--commit", "missing")
        self.assert_exit(done, 2)

    def test_run_or_branch(self) -> None:
        run = self.start_on_branch()
        self.assert_exit(self.run_script("load", "implement"), 2, "either")
        done = self.run_script("load", run, "implement", "--branch", "main")
        self.assert_exit(done, 2, "either")

    def test_unknown_result_schema(self) -> None:
        run = self.start_on_branch()
        self.save(run, a_result(commit=self.head))
        path = self.run_folder(run) / "01-implement.json"
        path.write_text(json.dumps(a_result(schema=2, commit=self.head)), "utf-8")
        self.assert_exit(self.run_script("load", run, "implement"), 2, "schema")


class SensitiveTest(RunScriptTestCase):
    """The branch's whole diff is checked, not what the agent says it changed."""

    def setUp(self) -> None:
        super().setUp()
        self.commit({"skills/a/notes.md": "a\n", "src/cities.py": "x = 1\n"})
        self.git("switch", "--quiet", "-c", "city-case")

    def assert_sensitive(self, *paths: str) -> None:
        """Check which files the script lists for the branch."""
        done = self.run_script("sensitive", "--base", "main")
        self.assert_exit(done, 6 if paths else 0)
        self.assertEqual(sorted(done.stdout.splitlines()), sorted(paths))

    def test_the_fixes_of_a_reviewed_commit(self) -> None:
        """What the branch changed before its review is not the fix's doing."""
        reviewed = self.commit({"AGENTS.md": "rules\n"})
        self.commit({"src/cities.py": "x = 2\n"})
        done = self.run_script("sensitive", "--base", reviewed)
        self.assert_exit(done, 0)
        self.commit({".github/workflows/ci.yaml": "on: push\n"})
        done = self.run_script("sensitive", "--base", reviewed)
        self.assert_exit(done, 6)
        self.assertEqual(done.stdout, ".github/workflows/ci.yaml\n")

    def test_every_pattern(self) -> None:
        paths = [
            ".claude/settings.json",
            "CLAUDE.md",
            "AGENTS.md",
            "SKILL.md",
            "plugins/demo/skills/one/references/rules.md",
            "plugins/demo/agents/reviewer.md",
            "claude/settings/base.json",
            "nono/profiles/demo.json",
            ".github/workflows/ci.yaml",
            ".github/actions/setup/action.yml",
            ".husky/pre-commit",
            ".githooks/pre-push",
            "lefthook.yml",
            ".pre-commit-config.yaml",
            ".env",
            ".env.example",
            "secrets/key.pem",
            ".mcp.json",
            "CLAUDE.local.md",
            "GEMINI.md",
            ".github/copilot-instructions.md",
            ".github/instructions/python.instructions.md",
            ".cursor/rules/style.mdc",
            ".cursorrules",
            ".claude-plugin/marketplace.json",
            "plugins/demo/hooks/hooks.json",
        ]
        for path in paths:
            for place in (path, f"packages/lib/{path}"):
                with self.subTest(path=place):
                    self.assertTrue(pfb_run.is_sensitive(place))
        for path in (
            "src/cities.py",
            "src/agents.py",
            "docs/skills.md",
            "src/secrets_test.py",
            ".github/labels.yml",
            "environment.yml",
            "claude/README.md",
            "docs/CLAUDE.md.txt",
            ".envrc",
            "src/hooks/useCity.ts",
            "src/plugins/cities.py",
        ):
            with self.subTest(path=path):
                self.assertFalse(pfb_run.is_sensitive(path))

    def test_another_case(self) -> None:
        self.assertTrue(pfb_run.is_sensitive("docs/claude.md"))
        self.assertTrue(pfb_run.is_sensitive(".GitHub/Workflows/ci.yaml"))

    def test_branch_that_touches_none(self) -> None:
        self.assert_sensitive()
        self.commit({"src/cities.py": "x = 2\n", "tests/test_cities.py": "\n"})
        self.assert_sensitive()

    def test_nested_instructions(self) -> None:
        self.commit({"packages/lib/CLAUDE.md": "a\n", "src/cities.py": "x = 2\n"})
        self.assert_sensitive("packages/lib/CLAUDE.md")

    def test_every_commit_of_the_branch(self) -> None:
        self.commit({".github/workflows/ci.yaml": "on: push\n"})
        self.commit({"src/cities.py": "x = 2\n"})
        self.assert_sensitive(".github/workflows/ci.yaml")

    def test_renamed_file(self) -> None:
        """Moving a file out of a sensitive folder changes that folder."""
        (self.repository / "docs").mkdir()
        self.git("mv", "skills/a/notes.md", "docs/notes.md")
        self.git("commit", "--quiet", "-m", "Move")
        self.git("config", "diff.renames", "true")
        self.assert_sensitive("skills/a/notes.md")

    def test_deleted_file(self) -> None:
        self.git("rm", "--quiet", "skills/a/notes.md")
        self.git("commit", "--quiet", "-m", "Delete")
        self.assert_sensitive("skills/a/notes.md")

    def test_unusual_name(self) -> None:
        self.commit({"skills/é t.md": "a\n"})
        self.assert_sensitive("skills/é t.md")

    def test_from_a_subfolder(self) -> None:
        """The whole branch counts, even with diff.relative set."""
        self.commit({"CLAUDE.md": "a\n"})
        self.git("config", "diff.relative", "true")
        self.repository = self.repository / "src"
        self.assert_sensitive("CLAUDE.md")

    def test_what_the_base_gained_since(self) -> None:
        self.git("switch", "--quiet", "main")
        self.commit({"CLAUDE.md": "a\n"})
        self.git("switch", "--quiet", "city-case")
        self.commit({"src/cities.py": "x = 2\n"})
        self.assert_sensitive()

    def test_every_file_of_a_plugin(self) -> None:
        """Its hooks and scripts run on the machine of whoever installs it."""
        self.git("switch", "--quiet", "main")
        manifest = "plugins/é a/.claude-plugin/plugin.json"
        script = "plugins/é a/scripts/run.py"
        self.commit({manifest: "{}\n", script: "\n", "plugins/notes.md": "\n"})
        self.git("switch", "--quiet", "-C", "city-case")
        self.commit({script: "x = 1\n", "plugins/notes.md": "a\n"})
        self.assert_sensitive(script)
        # Removing the manifest does not hide the rest, whatever the folder.
        self.git("rm", "--quiet", manifest)
        self.git("commit", "--quiet", "-m", "Delete")
        self.repository = self.repository / "src"
        self.assert_sensitive(script, manifest)

    def test_a_plugin_the_branch_adds(self) -> None:
        manifest = "tools/.claude-plugin/plugin.json"
        self.commit({manifest: "{}\n", "tools/hooks/check.sh": "\n"})
        self.assert_sensitive(manifest, "tools/hooks/check.sh")

    def test_a_plugin_without_a_manifest(self) -> None:
        """The marketplace's entry is its manifest: bin/ is on the Bash PATH."""
        self.git("switch", "--quiet", "main")
        listed = {
            "metadata": {"pluginRoot": "./plugins"},
            "plugins": [
                {"name": "lint", "source": "./tools/lint"},
                {"name": "fmt", "source": "fmt"},
                {"name": "far", "source": {"source": "github", "repo": "a/b"}},
            ],
        }
        work = ["tools/lint/bin/check", "plugins/fmt/scripts/run.py", "src/cities.py"]
        marketplace = {".claude-plugin/marketplace.json": json.dumps(listed)}
        self.commit({**marketplace, **{path: "\n" for path in work}})
        self.git("switch", "--quiet", "-C", "city-case")
        self.commit({path: "x = 1\n" for path in work})
        self.assert_sensitive(*work[:2])

    def test_a_marketplace_that_cannot_be_read(self) -> None:
        """All its folder is a plugin, then: what it lists is not known."""
        marketplace = "market/.claude-plugin/marketplace.json"
        self.commit({marketplace: "{", "market/run.sh": "\n", "src/a.py": "\n"})
        self.assert_sensitive(marketplace, "market/run.sh")

    def test_unknown_base(self) -> None:
        done = self.run_script("sensitive", "--base", "origin/missing")
        self.assert_exit(done, 2)


class MeasureTest(RunScriptTestCase):
    """What the transcripts say of a run: nothing here is the agent's estimate."""

    def measure(
        self, sessions: tuple[str, ...] = (SESSION,), skill: str = "pfb-implement"
    ) -> Any:
        """Measure a run whose start gate ended 40 seconds ago."""
        run = {
            "skill": skill,
            "sessions": list(sessions),
            "started_at": f"{self.ago(40):%Y-%m-%dT%H:%M:%SZ}",
        }
        with mock.patch.dict(os.environ, self.environment, clear=True):
            return pfb_run.measure(run)

    def outputs(self, **options: Any) -> list[int]:
        """Return the output tokens of each call that is counted, in order."""
        return [call.tokens.output for call in self.measure(**options).calls]

    def test_from_the_command_on(self) -> None:
        """The start gate is part of the run, and what came before is not."""
        self.write_transcript(
            [
                a_message(self.ago(90)),
                a_call(self.ago(80), "msg_before", output_tokens=1),
                *self.records,
                a_call(self.ago(30), "msg_work", output_tokens=2),
            ]
        )
        measured = self.measure()
        self.assertEqual(self.outputs(), [5_000, 2])
        self.assertEqual(stamp(measured.began), stamp(self.ago(60)))
        self.assertEqual(measured.messages, 0)
        call = measured.calls[0]
        self.assertEqual(
            (call.model, call.effort, call.version), (MODEL, "high", "2.1.353")
        )

    def test_repeated_calls_count_once(self) -> None:
        """A transcript has one record per part of an answer."""
        work = a_call(self.ago(30), "msg_work", output_tokens=2)
        self.write_transcript([*self.records, work, work, work])
        self.assertEqual(self.outputs(), [5_000, 2])

    def test_agents(self) -> None:
        for agent, output in {"a1": 3, "a2": 4}.items():
            self.write_transcript(
                [
                    a_call(self.ago(80), f"msg_old_{agent}", output_tokens=1),
                    a_message(self.ago(31), "The task of the agent."),
                    a_call(self.ago(30 - output), f"msg_{agent}", output_tokens=output),
                ],
                agent=agent,
            )
        self.assertEqual(self.outputs(), [5_000, 3, 4])
        self.assertEqual(self.measure().messages, 0)

    def test_every_session(self) -> None:
        self.write_transcript(
            [
                a_call(self.ago(80), "msg_old", output_tokens=1),
                self.records[1],  # A forked session copies what it starts from.
                a_message(self.ago(21)),
                a_call(self.ago(20), "msg_other", output_tokens=3),
            ],
            session=OTHER_SESSION,
        )
        self.assertEqual(self.outputs(), [5_000])
        both = (SESSION, OTHER_SESSION)
        self.assertEqual(self.outputs(sessions=both), [5_000, 3])
        self.assertEqual(self.measure(sessions=both).messages, 1)

    def test_messages_of_the_user(self) -> None:
        """Those sent while the agent works are recorded as attachments."""
        queued = {
            "type": "attachment",
            "timestamp": stamp(self.ago(20)),
            "attachment": {"type": "queued_command", "origin": {"kind": "human"}},
        }
        notified = {**a_message(self.ago(15)), "origin": {"kind": "task-notification"}}
        result = {**a_message(self.ago(14)), "origin": None}
        self.write_transcript(
            [*self.records, a_message(self.ago(30)), queued, notified, result]
        )
        self.assertEqual(self.measure().messages, 2)

    def test_which_command(self) -> None:
        """The last one for the skill, before the start gate ended."""
        headless = {**a_command(self.ago(55)), "origin": None}
        later = a_command(self.ago(10))
        other = a_command(self.ago(45), "pfb-spec-implement")
        self.write_transcript([*self.records, headless, other, later])
        self.assertEqual(stamp(self.measure().began), stamp(self.ago(55)))
        self.assertEqual(self.measure().messages, 2)

    def test_a_command_that_is_always_autonomous(self) -> None:
        """These take no --auto, and /pfb-review and /pfb-runs are other names."""
        for skill, wanted in (
            ("pfb-review-local-fix", "city-case"),
            ("pfb-run", "#12"),
        ):
            command = a_command(self.ago(70), skill)
            content = command["message"]["content"].replace("--auto #12", wanted)
            headless = {**command, "origin": None}
            headless["message"] = {"role": "user", "content": content}
            typed = a_message(self.ago(70), f"Now /pfb-sdld:{skill} {wanted}")
            for record in (headless, typed):
                with self.subTest(record=record["message"]["content"][:40]):
                    self.write_transcript(
                        [
                            a_message(self.ago(90)),
                            a_call(self.ago(80), "msg_before", output_tokens=1),
                            record,
                            a_message(self.ago(65), "Then /pfb-review 12, /pfb-runs."),
                            a_call(self.ago(30), "msg_work", output_tokens=2),
                        ]
                    )
                    self.assertEqual(self.outputs(skill=skill), [2])
                    began = self.measure(skill=skill).began
                    self.assertEqual(stamp(began), stamp(self.ago(70)))

    def test_a_text_after_an_older_command(self) -> None:
        """The work done before it in the session is not part of the run."""
        older = a_command(self.ago(90))
        for name in ("/pfb-implement", "/pfb-sdld:pfb-implement"):
            typed = a_message(self.ago(60), f"Please run {name} --auto #13")
            queued = {
                "type": "attachment",
                "timestamp": stamp(self.ago(60)),
                "attachment": {
                    "type": "queued_command",
                    "origin": {"kind": "human"},
                    "prompt": typed["message"]["content"],
                },
            }
            for record in (typed, queued):
                with self.subTest(name=name, type=record["type"]):
                    # A correction sent during the start gate is not its command.
                    note = a_message(self.ago(55), "See /pfb-implement too.")
                    self.write_transcript([older, record, note, self.records[1]])
                    self.assertEqual(stamp(self.measure().began), stamp(self.ago(60)))

    def test_an_interactive_command_starts_no_run(self) -> None:
        older = a_command(self.ago(90))
        content = older["message"]["content"].replace("--auto ", "")
        older["message"]["content"] = content
        typed = a_message(self.ago(60), "Now do #13 alone, with the same skill.")
        # Neither the path of a skill nor a flag on another line is a command.
        path = a_message(self.ago(70), "Read skills/pfb-implement --auto")
        other_line = a_message(self.ago(65), "Run /pfb-implement #13\nThen --auto.")
        self.write_transcript([older, path, other_line, self.records[1]])
        self.assertEqual(stamp(self.measure().began), stamp(self.ago(65)))
        self.write_transcript([older, typed, self.records[1]])
        self.assertEqual(stamp(self.measure().began), stamp(self.ago(60)))

    def test_a_command_that_is_only_quoted(self) -> None:
        command = a_command(self.ago(45))["message"]["content"]
        summary = a_message(self.ago(45), f"The user typed {command}")
        summary["origin"] = None
        self.write_transcript([*self.records, summary])
        self.assertEqual(stamp(self.measure().began), stamp(self.ago(60)))

    def test_a_command_within_a_text(self) -> None:
        self.write_transcript(
            [
                a_message(self.ago(70), "Hello."),
                a_message(self.ago(60), "Please run /pfb-implement --auto #12"),
                self.records[1],
            ]
        )
        self.assertEqual(stamp(self.measure().began), stamp(self.ago(60)))

    def test_truncated_last_line(self) -> None:
        """Claude Code can be writing the line at that moment."""
        path = self.write_transcript(self.records)
        whole = path.read_text(encoding="utf-8")
        work = json.dumps(a_call(self.ago(30), "msg_work"))
        path.write_text(whole + work[: len(work) // 2], encoding="utf-8")
        self.assertEqual(self.outputs(), [5_000])
        path.write_text(whole + work, encoding="utf-8")
        self.assertEqual(self.outputs(), [5_000, 500])

    def test_line_separators_within_a_text(self) -> None:
        self.write_transcript([*self.records, a_message(self.ago(30), "a\u2028b")])
        self.assertEqual(self.measure().messages, 1)

    def test_messages_that_are_not_calls(self) -> None:
        """Claude Code records its own error messages as answers."""
        error = a_call(self.ago(30), "an-error", "<synthetic>")
        self.write_transcript([*self.records, error])
        self.assertEqual(self.outputs(), [5_000])

    def assert_unmeasured(self, message: str, **options: Any) -> None:
        """Check that a run cannot be measured, and that the reason is given."""
        with self.assertRaisesRegex(pfb_run.Unmeasured, message):
            self.measure(**options)

    def test_surprises(self) -> None:
        """A transcript in another form is not measured, rather than half read."""
        good = a_call(self.ago(30), "msg_work")
        usage = good["message"]["usage"]
        wrong: dict[str, list[Any]] = {
            "form": [
                {**good, "message": {"id": "msg_work", "model": MODEL}},
                a_call(self.ago(30), "msg_work", output_tokens=None),
                a_call(self.ago(30), "msg_work", cache_creation={}),
                {**good, "message": {**good["message"], "model": None}},
            ],
            "cache": [a_call(self.ago(30), "m", cache_creation_input_tokens=9)],
            "ID": [{**good, "message": {"model": MODEL, "usage": usage}}],
            "time": [
                {**good, "timestamp": None},
                {**good, "timestamp": "yesterday"},
                {**good, "timestamp": "2026-12-19T10:00:00"},
            ],
        }
        for message, records in wrong.items():
            for record in records:
                with self.subTest(record=record):
                    self.write_transcript([*self.records, record])
                    self.assert_unmeasured(message)

    def searches(self, records: list[Any], **options: Any) -> list[int]:
        """Return the web searches of each call that is counted, in order."""
        self.write_transcript([*self.records, *records])
        return [call.searches for call in self.measure(**options).calls]

    def test_searches_of_the_web_search_tool(self) -> None:
        """Claude Code makes them in a call of its own, which is not recorded."""
        search = a_search(self.ago(30), "msg_search")
        failed = {**a_search_result(self.ago(29)), "toolUseResult": "Error: offline"}
        other = a_search(self.ago(30), "msg_other", "toolu_other")
        other["message"]["content"][0]["name"] = "Read"
        cases: dict[str, tuple[list[Any], int]] = {
            "one": ([search, a_search_result(self.ago(29))], 1),
            "none": ([search, a_search_result(self.ago(29), searches=0)], 0),
            "failed": ([search, failed], 0),
            "cut short, without a result": ([search], 0),
            "another tool": ([other, a_search_result(self.ago(29), "toolu_other")], 0),
            "another tool, in a form not known": (
                [other, a_search_result(self.ago(29), "toolu_other", "many")],
                0,
            ),
            "two in a call": (
                [
                    a_search(self.ago(30), "msg_search", "toolu_1", "toolu_2"),
                    a_search_result(self.ago(29), "toolu_1"),
                    a_search_result(self.ago(28), "toolu_2"),
                ],
                2,
            ),
            "with those of the call itself": (
                [
                    a_search(
                        self.ago(30),
                        "msg_search",
                        server_tool_use={"web_search_requests": 2},
                    ),
                    a_search_result(self.ago(29)),
                ],
                3,
            ),
        }
        for case, (records, searches) in cases.items():
            with self.subTest(case=case):
                self.assertEqual(self.searches(records), [0, searches])

    def test_repeated_searches_count_once(self) -> None:
        """As a resumed or a forked session repeats them, with their calls."""
        search = a_search(self.ago(30), "msg_search")
        result = a_search_result(self.ago(29))
        self.assertEqual(self.searches([search, result, search, result]), [0, 1])
        self.write_transcript([self.records[1], search, result], OTHER_SESSION)
        both = (SESSION, OTHER_SESSION)
        self.assertEqual(self.searches([search, result], sessions=both), [0, 1])

    def test_searches_of_agents(self) -> None:
        records = [a_search(self.ago(30), "msg_agent"), a_search_result(self.ago(29))]
        self.write_transcript(records, agent="a1")
        found = [(call.searches, call.agent) for call in self.measure().calls]
        self.assertEqual(found, [(0, False), (1, True)])

    def test_searches_before_the_command(self) -> None:
        """They belong to a call that is not part of the run."""
        search = a_search(self.ago(80), "msg_before")
        self.write_transcript([search, a_search_result(self.ago(59)), *self.records])
        self.assertEqual([call.searches for call in self.measure().calls], [0])

    def test_searches_in_a_form_not_known(self) -> None:
        search = a_search(self.ago(30), "msg_search")
        shared = a_search_result(self.ago(29))
        other = {"type": "tool_result", "tool_use_id": "toolu_read", "content": "x"}
        shared["message"]["content"].append(other)
        # A result that names its searches otherwise, or no longer gives them.
        unnamed = a_search_result(self.ago(29))
        del unnamed["toolUseResult"]["searchCount"]
        # A record without the details of its result, as most of an agent's are.
        bare = a_search_result(self.ago(29))
        del bare["toolUseResult"]
        for result in (
            a_search_result(self.ago(29), searches="1"),
            a_search_result(self.ago(29), searches=1.0),
            a_search_result(self.ago(29), searches=None),
            unnamed,
            bare,
            {**a_search_result(self.ago(29)), "toolUseResult": None},
            {**a_search_result(self.ago(29)), "toolUseResult": [{"searchCount": 1}]},
            # The record would hold the details of only one of its results.
            shared,
        ):
            with self.subTest(result=result):
                self.write_transcript([*self.records, search, result])
                self.assert_unmeasured("web search tool records its searches")

    def test_damaged_line(self) -> None:
        path = self.write_transcript(self.records)
        content = path.read_text(encoding="utf-8")
        path.write_text('{"type": "assis\n' + content, encoding="utf-8")
        self.assert_unmeasured("damaged")

    def test_missing_transcript(self) -> None:
        self.assert_unmeasured("not found", sessions=(SESSION, OTHER_SESSION))
        self.assert_unmeasured("not found", sessions=("*",))

    def test_no_command_and_no_call(self) -> None:
        self.write_transcript(self.records[1:])
        self.assert_unmeasured("command")
        self.write_transcript(self.records[:1])
        self.assert_unmeasured("no API call")


class PriceTest(unittest.TestCase):
    """The price of a call, at the prices of the script's table."""

    at = datetime(2026, 12, 19, 10, tzinfo=timezone.utc)

    def cost(self, model: str = MODEL, **usage: Any) -> float:
        """Return the cost of one call that only has these tokens."""
        record = a_call(self.at, "msg", model, **{"output_tokens": 0, **usage})
        return pfb_run.cost_of([pfb_run.read_call(record, self.at)])

    def test_each_type(self) -> None:
        prices = {
            "input_tokens": 4,
            "ephemeral_5m_input_tokens": 5,
            "ephemeral_1h_input_tokens": 8,
            "cache_read_input_tokens": 0.2,
            "output_tokens": 20,
        }
        for name, price in prices.items():
            with self.subTest(type=name):
                self.assertAlmostEqual(self.cost(**{name: 1_000_000}), price)
        everything = dict.fromkeys(prices, 1_000_000)
        self.assertAlmostEqual(self.cost(**everything), 37.2)

    def test_the_table_follows_the_published_ratios(self) -> None:
        """Writing to the cache costs 1.25 or 2 times the input, for every model."""
        long = [(name, two[1]) for name, two in pfb_run.LONG_PROMPT_PRICES.items()]
        for model, price in [*pfb_run.PRICES.items(), *long]:
            with self.subTest(model=model):
                self.assertAlmostEqual(price.write_5m, price.input * 1.25)
                self.assertAlmostEqual(price.write_1h, price.input * 2)
                self.assertAlmostEqual(price.output, price.input * 5)
                self.assertLess(price.read, price.input)
        for model, (fast_input, fast_output) in pfb_run.FAST_PRICES.items():
            with self.subTest(model=model, speed="fast"):
                self.assertIn(model, pfb_run.PRICES)
                self.assertAlmostEqual(fast_output, fast_input * 5)
                self.assertGreater(fast_input, pfb_run.PRICES[model].input)
        self.assertRegex(pfb_run.PRICES_DATE, r"^\d{4}-\d\d-\d\d$")

    def test_fast_mode(self) -> None:
        """Twice the price of Claude Opus 5.5, the cache by the same multipliers."""
        prices = {
            "input_tokens": 8,
            "ephemeral_5m_input_tokens": 10,
            "ephemeral_1h_input_tokens": 16,
            "cache_read_input_tokens": 0.4,
            "output_tokens": 40,
        }
        for name, price in prices.items():
            with self.subTest(type=name):
                cost = self.cost(speed="fast", **{name: 1_000_000})
                self.assertAlmostEqual(cost, price)
        # Claude Haiku 5.5 has no fast mode, nor its long prompt price.
        with self.assertRaises(pfb_run.Unmeasured):
            self.cost("claude-haiku-5-5", speed="fast", output_tokens=1)
        long = {"input_tokens": 1, "cache_read_input_tokens": 200_000}
        self.assertAlmostEqual(self.cost(speed="fast", **long), 0.080008, places=6)

    def test_web_searches(self) -> None:
        """A cent each, on top of the tokens."""
        searches = {"server_tool_use": {"web_search_requests": 3}}
        self.assertAlmostEqual(self.cost(**searches), 0.03)
        self.assertAlmostEqual(self.cost(output_tokens=1_000, **searches), 0.05)
        for count in ("3", 1.5, True):
            with self.subTest(count=count):
                with self.assertRaises(pfb_run.Unmeasured):
                    self.cost(server_tool_use={"web_search_requests": count})
        self.assertEqual(self.cost(server_tool_use={}), 0)

    def test_long_prompt(self) -> None:
        """Claude Haiku 5.5 costs more above 100,000 tokens, cache included."""
        model = "claude-haiku-5-5"
        short = {"input_tokens": 1, "cache_read_input_tokens": 99_999}
        self.assertAlmostEqual(self.cost(model, **short), 0.0010000, places=6)
        long = {"input_tokens": 1, "cache_read_input_tokens": 100_000}
        self.assertAlmostEqual(self.cost(model, **long), 0.0050005, places=6)

    def test_model_with_a_date(self) -> None:
        name = "claude-haiku-4-5-20251001"
        self.assertAlmostEqual(self.cost(name, output_tokens=1_000_000), 5)

    def test_no_price(self) -> None:
        for model in ("claude-opus-9", "anthropic.claude-opus-5-5", "gpt"):
            with self.subTest(model=model):
                with self.assertRaisesRegex(pfb_run.Unmeasured, model):
                    self.cost(model, output_tokens=1)
        for usage in (
            {"speed": "fast", "inference_geo": "us"},
            {"speed": "turbo"},
            {"speed": None},
            {"service_tier": "priority"},
            {"inference_geo": "us"},
        ):
            with self.subTest(usage=usage):
                with self.assertRaises(pfb_run.Unmeasured):
                    self.cost(**usage)
        for geography in (None, "not_available"):
            self.assertEqual(self.cost(inference_geo=geography), 0)


class CostTest(RunScriptTestCase):
    def test_prints_the_cost(self) -> None:
        run = self.start()
        work = a_call(self.ago(-5), "msg_work", output_tokens=2_000)
        self.write_transcript([*self.records, work])
        done = self.run_script("cost", run)
        self.assert_exit(done, 0)
        self.assertIn("Cost so far: $0.14,", done.stdout)
        self.assertIn(pfb_run.PRICES_DATE, done.stdout)

    def test_searches_of_the_web_search_tool(self) -> None:
        """The call that uses the tool records none of them in its usage."""
        run = self.start()
        work = a_search(self.ago(-5), "msg_work", output_tokens=2_000)
        self.write_transcript([*self.records, work, a_search_result(self.ago(-6))])
        done = self.run_script("cost", run)
        self.assert_exit(done, 0)
        # The 14 cents of the tokens, and one search.
        self.assertIn("Cost so far: $0.15,", done.stdout)

    def test_not_measured(self) -> None:
        run = self.start()
        self.write_transcript([])
        done = self.run_script("cost", run)
        self.assert_exit(done, 0)
        self.assertIn("cannot be measured", done.stdout)

    def test_unknown_run(self) -> None:
        self.assert_exit(self.run_script("cost", "20261218-201500-a1b2"), 2, "no run")

    def test_a_session_that_takes_over_is_counted(self) -> None:
        run = self.start_on_branch()
        self.environment["CLAUDE_CODE_SESSION_ID"] = OTHER_SESSION
        work = a_call(self.ago(-5), "msg_work", output_tokens=2_000)
        self.write_transcript([work], session=OTHER_SESSION)
        # From its first comparison on: a specification saves only at its end.
        for _ in range(2):
            self.assertIn("$0.14,", self.run_script("cost", run).stdout)
            self.assertEqual(self.read_run(run)["sessions"], [SESSION, OTHER_SESSION])
        # A third session that saves counts too, and what the second did stays.
        third = OTHER_SESSION.replace("4f88c219", "5a99d320")
        self.environment["CLAUDE_CODE_SESSION_ID"] = third
        self.write_transcript([a_call(self.ago(-6), "msg_end")], session=third)
        self.assert_exit(self.save(run, a_result()), 0)
        self.assertIn("$0.15,", self.run_script("cost", run).stdout)

    def test_a_session_that_takes_over_without_a_price(self) -> None:
        run = self.start_on_branch()
        self.environment["CLAUDE_CODE_SESSION_ID"] = OTHER_SESSION
        work = a_call(self.ago(-5), "msg_work", **UNPRICED)
        self.write_transcript([work], session=OTHER_SESSION)
        done = self.run_script("cost", run)
        self.assert_exit(done, 3)
        self.assertIn("the run must stop", done.stdout)

    def test_the_limit_stops_a_session_that_takes_over(self) -> None:
        run = self.start_on_branch()
        self.environment["CLAUDE_CODE_SESSION_ID"] = OTHER_SESSION
        work = a_call(self.ago(-5), "msg_work", output_tokens=1_250_000)
        self.write_transcript([work], session=OTHER_SESSION)
        self.assert_exit(self.run_script("cost", run), 3)


class ReportTest(RunScriptTestCase):
    """The report is public, and each of its figures is measured or not given."""

    def save_at(self, run: str, seconds: float, result: dict[str, Any]) -> None:
        """Save a result as if it had been done some seconds before the test."""
        done = self.save(run, result)
        self.assert_exit(done, 0)
        path = self.run_folder(run) / done.stdout.strip()
        saved = json.loads(path.read_text("utf-8"))
        saved["saved_at"] = f"{self.ago(seconds):%Y-%m-%dT%H:%M:%SZ}"
        path.write_text(json.dumps(saved), encoding="utf-8")

    def report(self, run: str) -> str:
        """Return the report of a run."""
        done = self.run_script("report", run)
        self.assert_exit(done, 0)
        return done.stdout

    def start_earlier(self, *options: str) -> str:
        """Start a run whose command was typed 18 minutes before the test."""
        self.records = [
            a_command(self.ago(1080)),
            a_call(self.ago(1070), "msg_gate", input_tokens=1_000),
        ]
        self.write_transcript(self.records)
        run = self.start("12", *options)
        self.assert_exit(self.record_branch(run), 0)
        path = self.run_folder(run) / "run.json"
        record = json.loads(path.read_text("utf-8"))
        record["started_at"] = f"{self.ago(1060):%Y-%m-%dT%H:%M:%SZ}"
        path.write_text(json.dumps(record), encoding="utf-8")
        return run

    def test_full_run(self) -> None:
        """Implementation, two reviews, a fix and a check, with an agent's calls."""
        run = self.start_earlier()
        work = a_call(
            self.ago(950),
            "msg_work",
            ephemeral_1h_input_tokens=50_000,
            ephemeral_5m_input_tokens=12_000,
            cache_read_input_tokens=2_100_000,
            output_tokens=15_000,
        )
        self.write_transcript(
            [
                *self.records,
                work,
                a_message(self.ago(940)),
                # Saving takes the same second as the call that asks for it.
                a_call(self.ago(900), "msg_save", output_tokens=1),
                a_call(self.ago(500), "msg_fix", output_tokens=2_000),
                a_call(self.ago(100), "msg_push", output_tokens=1_000),
            ]
        )
        self.write_transcript(
            [a_call(self.ago(800), "msg_review", output_tokens=3_000)], agent="a1"
        )
        open_one, open_two = a_finding(), a_finding(title="No test")
        older = a_finding(title="An older one", **{"class": "older"})
        nothing = a_finding(title="Not a problem", **{"class": "none"})
        fixed = [{**entry, "status": "fixed"} for entry in (open_one, open_two)]
        check = [a_criterion(), a_criterion(result="not-run", reason="No database.")]
        self.save_at(run, 900, a_result(decisions=[a_decision()]))
        found = [open_one, open_two, older, nothing]
        self.save_at(run, 700, a_result("review", findings=found))
        self.save_at(run, 400, a_result("fix", findings=fixed))
        self.save_at(run, 300, a_result("review"))
        self.save_at(run, 200, a_result("verify", criteria=check))
        report = self.report(run)
        versions = json.loads(
            (ROOT / "plugins/pfb-sdld/.claude-plugin/plugin.json").read_text("utf-8")
        )
        self.assertEqual(
            report.splitlines(),
            [
                "## Run report",
                "",
                "Covers the run up to its publication. Cost: estimate at API prices of",
                f"{pfb_run.PRICES_DATE}, which can be slightly low.",
                "",
                "| Step | Input | Cache write | Cache read | Output | Cost |",
                "| :--- | ----: | ----------: | ---------: | -----: | ---: |",
                "| Implement | 1,000 | 62,000 | 2,100,000 | 15,501 | $1.19 |",
                "| Review | 0 | 0 | 0 | 3,000 | $0.06 |",
                "| Fix | 0 | 0 | 0 | 2,000 | $0.04 |",
                "| Acceptance check | 0 | 0 | 0 | 0 | $0.00 |",
                "| Coordination | 0 | 0 | 0 | 1,000 | $0.02 |",
                "| **Total** | 1,000 | 62,000 | 2,100,000 | 21,501 | **$1.31** |",
                "",
                "- **Outcome:** pull request",
                "- **Duration:** 18 min · **Limit:** $10 · **User messages:** 1",
                "- **Review:** 2 rounds, 3 findings, 2 fixed · **Decisions:** 1",
                "- **Acceptance:** 1 passed, 0 failed, 1 not run · "
                "**Quality:** `just ci` passed",
                f"- **Versions:** pfb-sdld {versions['version']}, Claude Code 2.1.353, "
                f"{MODEL} (high)",
            ],
        )

    def test_the_whole_chain(self) -> None:
        """/pfb-run: two reviews, a fix, then a check that fails and passes."""
        command = a_command(self.ago(1080), "pfb-run")
        content = command["message"]["content"].replace("--auto ", "")
        command["message"]["content"] = content
        gate = a_call(self.ago(1070), "msg_gate", output_tokens=1_000)
        before = a_call(self.ago(1090), "msg_before", output_tokens=9_000)
        self.write_transcript([before, command, gate])
        done = self.run_script(
            *("start", "--skill", "pfb-run", "--source", "12", "--base", "main")
        )
        self.assert_exit(done, 0)
        self.assertIn("Nothing more is asked until the push.", done.stdout)
        run = done.stdout.splitlines()[0]
        self.assert_exit(self.record_branch(run), 0)
        for number, agent in enumerate(("implementer", "reviewer", "verifier")):
            call = a_call(self.ago(1000 - 100 * number), f"msg_{agent}")
            self.write_transcript([call], agent=agent)

        found = a_finding()
        failed = a_criterion(result="failed", observed="Nothing found.")
        criterion = a_finding(title=failed["text"])
        steps = (
            ("implement", {"decisions": [a_decision()]}),
            ("review", {"findings": [found]}),
            ("fix", {"findings": [{**found, "status": "fixed"}]}),
            ("review", {}),
            ("verify", {"criteria": [failed]}),
            ("fix", {"findings": [{**criterion, "status": "fixed"}]}),
            ("review", {}),
            ("verify", {"criteria": [a_criterion()]}),
        )
        head = self.git("rev-parse", "HEAD")
        for number, (step, fields) in enumerate(steps):
            if step == "review":
                self.assert_exit(self.run_script("can-review", run), 0)
            if step == "fix":
                head = self.commit({"src/cities.py": f"x = {number}\n"})
            result = a_result(step, commit=head, **fields)
            self.save_at(run, 950 - 100 * number, result)
            # The next step reads it, and only for the commit it covers.
            self.assert_exit(self.run_script("load", run, step), 0)
        self.assert_exit(self.run_script("load", run, "implement"), 5)
        self.assert_exit(self.run_script("can-review", run), 4)

        report = self.report(run)
        self.assertIn("- **Outcome:** pull request\n", report)
        # The fix of a failed criterion counts as a finding, as in the loop.
        self.assertIn(
            "- **Review:** 3 rounds, 2 findings, 2 fixed · **Decisions:** 1\n", report
        )
        self.assertIn("- **Acceptance:** 1 passed, 0 failed, 0 not run ·", report)
        for row in ("Implement", "Review", "Fix", "Acceptance check"):
            self.assertEqual(report.count(f"| {row} |"), 1, row)
        # The gate and each agent, without what came before the command.
        self.assertIn("| **Total** | 0 | 0 | 0 | 2,500 | **$0.05** |", report)

    def test_stopped_run(self) -> None:
        run = self.start_earlier("--limit", "7.5")
        self.save_at(run, 900, a_stop(brief=None, quality=None))
        report = self.report(run)
        self.assertIn("**Outcome:** stopped (`scope`)\n", report)
        self.assertIn("**Limit:** $7.50 ·", report)
        self.assertIn("**Review:** not run · **Decisions:** 0\n", report)
        self.assertIn("**Acceptance:** not run · **Quality:** not run\n", report)

    def test_a_stop_after_finished_work(self) -> None:
        """Such as the cost limit, which is compared once the step is saved."""
        run = self.start_earlier("--limit", "none")
        self.save_at(run, 900, a_result())
        stop = {"reason": "cost", "message": "It cost too much."}
        self.save_at(run, 890, a_stop(stop=stop))
        report = self.report(run)
        self.assertIn("**Outcome:** stopped (`cost`)\n", report)
        self.assertIn("**Limit:** none ·", report)
        self.assertEqual(report.count("| Implement |"), 1)

    def test_no_transcript(self) -> None:
        run = self.start_earlier()
        self.save_at(run, 900, a_result())
        self.write_transcript([])
        done = self.run_script("report", run)
        self.assert_exit(done, 0, "cannot be measured")
        unknown = " | ".join(["not available"] * 4)
        self.assertIn(f"| Implement | {unknown} | not available |\n", done.stdout)
        self.assertIn(f"| **Total** | {unknown} | **not available** |\n", done.stdout)
        self.assertIn("**Duration:** not available ·", done.stdout)
        self.assertIn("**User messages:** not available\n", done.stdout)
        self.assertIn("$10 (not enforced: the cost could not be measured)", done.stdout)
        self.assertIn("Claude Code not available, model not available\n", done.stdout)
        self.assertIn("**Quality:** `just ci` passed", done.stdout)

    def test_unknown_price(self) -> None:
        """The tokens, the duration and the other steps are still given."""
        run = self.start_earlier()
        self.save_at(run, 900, a_result())
        unknown = a_call(self.ago(800), "msg_new", "claude-opus-9", effort=None)
        unknown["effort"] = None
        self.write_transcript([*self.records, unknown])
        report = self.report(run)
        self.assertIn("| Implement | 1,000 | 0 | 0 | 500 | $0.01 |\n", report)
        self.assertIn("| Coordination | 0 | 0 | 0 | 500 | not available |\n", report)
        total = "| **Total** | 1,000 | 0 | 0 | 1,000 | **not available** |\n"
        self.assertIn(total, report)
        self.assertIn("**Duration:** 18 min", report)
        self.assertIn("$10 (compared with the calls whose price is known)", report)
        self.assertIn("claude-opus-9 (effort not available)", report)

    def test_a_limit_that_was_not_enforced_once(self) -> None:
        run = self.start_earlier()
        self.save_at(run, 900, a_result())
        self.write_transcript([])
        self.assert_exit(self.run_script("cost", run), 0)
        self.write_transcript(self.records)
        report = self.report(run)
        self.assertIn("**$0.01** |", report)
        self.assertIn("$10 (not enforced: the cost could not be measured)", report)

    def test_searches_of_the_web_search_tool(self) -> None:
        """They count in the step of the call that used the tool."""
        run = self.start_earlier()
        search = a_search(self.ago(950), "msg_search")
        self.write_transcript([*self.records, search, a_search_result(self.ago(949))])
        self.save_at(run, 900, a_result())
        # 1.4 cents for the gate, 1 for the search call's tokens, 1 for the search.
        self.assertIn("| Implement | 1,000 | 0 | 0 | 1,000 | $0.03 |\n", self.report(run))

    def test_no_result(self) -> None:
        done = self.run_script("report", self.start_earlier())
        self.assert_exit(done, 5, "no result")
        self.assertEqual(done.stdout, "")

    def test_nothing_private(self) -> None:
        """Every text of the records is planted with what must not be public."""
        planted = "Jo Doe <jo.doe@example.com> /Users/jodoe/projects secret-plan"
        run = self.start_earlier()
        self.assert_exit(self.record_branch(run, brief=planted), 0)
        private: dict[str, Any] = {
            "effort": planted,
            "version": planted,
            "cwd": planted,
            "gitBranch": planted,
        }
        call = {**a_call(self.ago(950), "msg_work", planted), **private}
        call["message"]["content"] = [{"type": "text", "text": planted}]
        self.write_transcript(
            [*self.records, a_message(self.ago(960), planted), call],
        )
        texts = ("question", "why", "chosen", "reason", "would_change_if", "where")
        result = a_result(
            brief=planted,
            quality={"command": f"cd {planted}", "result": "passed"},
            decisions=[{**a_decision(), **dict.fromkeys(texts, planted)}],
            findings=[a_finding(title=planted, where=planted, scenario=planted)],
            criteria=[a_criterion(text=planted, observed=planted)],
            open=[planted],
            learnings=[planted],
        )
        self.save_at(run, 900, result)
        stop = {"reason": "scope", "message": planted}
        self.save_at(run, 890, a_stop(**{**result, "outcome": "stopped", "stop": stop}))
        done = self.run_script("report", run)
        self.assert_exit(done, 0)
        for word in ("Jo", "Doe", "jo.doe", "@", "/Users", "jodoe", "secret-plan"):
            with self.subTest(word=word):
                self.assertNotIn(word, done.stdout)
                self.assertNotIn(word, done.stderr)
        self.assertIn("**Quality:** passed\n", done.stdout)
        self.assertIn("Claude Code not available, ", done.stdout)

    def test_which_quality_commands_are_shown(self) -> None:
        def shown(command: str) -> str:
            return pfb_run.write_quality(
                [a_result(quality={"command": command, "result": "passed"})]
            )

        for command in (
            "just ci",
            "npm run test:unit",
            "uv run pytest packages/lib/tests",
            "pytest tests",
        ):
            with self.subTest(command=command):
                self.assertEqual(shown(command), f"`{command}` passed")
        for command in (
            "cd /Users/jodoe/demo && just ci",
            "make ROOT=/Users/jodoe/demo",
            "/Users/jodoe/bin/check",
            "~/bin/check",
            "~jodoe/check",
            "check jo.doe@example.com",
            "C:\\Users\\jodoe\\check",
            "C:/Users/jodoe/check",
            "check `whoami`",
            "just ci\njodoe",
            "check " + "a" * 100,
            "DB_PASSWORD=hunter2 just ci",
            "API_TOKEN=abc123 DB_HOST=db.internal.example.org pytest tests",
            "check --token=abc123",
        ):
            with self.subTest(command=command):
                self.assertEqual(shown(command), "passed")


class OldPythonTest(unittest.TestCase):
    """An older Python, such as macOS's 3.9, gets a message and not a traceback."""

    def test_the_script_still_parses(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")
        tree = ast.parse(source, feature_version=(3, 7))
        self.assertIn("from __future__ import annotations", source)
        # The version is the first thing main() checks.
        main = next(
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "main"
        )
        self.assertIn("python_problem", ast.dump(main.body[1]))


def load_tests(
    loader: unittest.TestLoader, tests: unittest.TestSuite, pattern: str | None
) -> unittest.TestSuite:
    """Add the script's doctests to unittest discovery."""
    tests.addTests(doctest.DocTestSuite(pfb_run))
    return tests


if __name__ == "__main__":
    unittest.main()
