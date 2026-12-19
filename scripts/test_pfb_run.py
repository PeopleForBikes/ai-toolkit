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
        return done.stdout.strip()

    def run_folder(self, run: str) -> Path:
        """Return the folder that holds a run."""
        return self.data / "runs" / "PeopleForBikes-demo" / run

    def read_run(self, run: str) -> dict[str, Any]:
        """Return the content of a run's run.json."""
        return json.loads((self.run_folder(run) / "run.json").read_text("utf-8"))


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
                "sessions": ["2f139a26-0000-4000-8000-000000000000"],
                "limit_usd": None,
            },
        )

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
        self.assert_exit(self.run_script("branch", run, "issues/12/city-case"), 0)
        self.assertEqual(
            self.read_run(run), {**before, "branch": "issues/12/city-case"}
        )

    def test_unknown_branch(self) -> None:
        run = self.start()
        self.assert_exit(self.run_script("branch", run, "missing"), 2)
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
