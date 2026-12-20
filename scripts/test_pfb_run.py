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
from pathlib import Path
from types import ModuleType
from typing import Any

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
            "CLAUDE_CODE_SESSION_ID": "2f139a26-0000-4000-8000-000000000000",
        }
        self.git("init", "--quiet", "--initial-branch=main")
        self.git("remote", "add", "origin", "git@github.com:PeopleForBikes/demo.git")
        self.commit({"README.md": "demo\n"})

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

    def start(self, source: str = "12") -> str:
        """Start a run and return its ID."""
        done = self.run_script(
            "start", "--skill", "pfb-implement", "--source", source, "--base", "main"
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
                "sessions": ["2f139a26-0000-4000-8000-000000000000"],
                "limit_usd": None,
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
                self.assertIn("No cost limit applies", message)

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
        self.assert_problem(
            a_result(findings=[a_finding(reason="x")]), "findings[0].reason"
        )

    def test_done_means_the_quality_command_passed(self) -> None:
        quality = {"command": "just ci", "result": "failed"}
        self.assert_problem(a_result(quality=quality), "quality.result")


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
        listed = re.findall(r"(?m)^\| `<run script> ([a-z]+) ", self.text)
        for name in ("start", "branch", "save", "load", "sensitive"):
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

    def test_unknown_base(self) -> None:
        done = self.run_script("sensitive", "--base", "origin/missing")
        self.assert_exit(done, 2)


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
