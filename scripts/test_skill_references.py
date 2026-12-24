"""Tests for the reference files the pfb-sdld skills share.

A skill is installed and loaded on its own, so a procedure several skills need
is copied into each of them. The copies must not drift apart: a fix to one,
such as the filter that keeps text written outside the team away from the
agent (see plugins/pfb-sdld/docs/security.md), has to reach all of them.
"""

import doctest
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_claude_settings import BASE_PATH, decide

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "plugins" / "pfb-sdld" / "skills"

# Each shared reference, and the skills that must hold an identical copy of it
# and mention it in their SKILL.md.
SHARED_REFERENCES = {
    "references/github-input.md": (
        "pfb-implement",
        "pfb-issue",
        "pfb-review",
        "pfb-review-local-fix",
        "pfb-run",
        "pfb-spec-implement",
        "pfb-spike",
        "pfb-spec-new",
        "pfb-verify",
    ),
    "references/github-output.md": (
        "pfb-implement",
        "pfb-issue",
        "pfb-review",
        "pfb-review-local-fix",
        "pfb-run",
        "pfb-spec-implement",
        "pfb-verify",
    ),
    "references/readiness.md": ("pfb-implement", "pfb-issue"),
    "references/autonomous.md": (
        "pfb-implement",
        "pfb-review-local-fix",
        "pfb-run",
        "pfb-spec-implement",
    ),
    "references/run-results.md": (
        "pfb-implement",
        "pfb-review-local-fix",
        "pfb-run",
        "pfb-spec-implement",
        "pfb-verify",
    ),
    "references/acceptance-check.md": ("pfb-run", "pfb-verify"),
    "references/review-triage.md": ("pfb-review", "pfb-review-local-fix", "pfb-run"),
    "references/review-loop.md": ("pfb-review-local-fix", "pfb-run"),
}


class SharedReferencesTest(unittest.TestCase):
    def test_copies_are_identical(self) -> None:
        """Every copy of a shared reference has the same content."""
        for reference, skills in SHARED_REFERENCES.items():
            first, *others = skills
            expected = (SKILLS / first / reference).read_text(encoding="utf-8")
            for skill in others:
                with self.subTest(reference=reference, skill=skill):
                    actual = (SKILLS / skill / reference).read_text(encoding="utf-8")
                    self.assertEqual(
                        actual, expected, f"{skill}/{reference} differs from {first}'s"
                    )

    def test_skills_use_their_copy(self) -> None:
        """Each skill holding a shared reference points to it in SKILL.md."""
        for reference, skills in SHARED_REFERENCES.items():
            for skill in skills:
                with self.subTest(reference=reference, skill=skill):
                    text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
                    self.assertIn(f"`{reference}`", text)

    def test_no_untracked_copy(self) -> None:
        """A skill does not hold a shared reference without being listed."""
        for reference, skills in SHARED_REFERENCES.items():
            holders = {path.parent.parent.name for path in SKILLS.glob(f"*/{reference}")}
            self.assertEqual(holders, set(skills), reference)



def gh_pr_comment_commands(text: str) -> list[str]:
    r"""Return each `gh pr comment` command in a SKILL.md, inline or in a block.

    >>> gh_pr_comment_commands("Run `gh pr comment 1 --body-file f`.")
    ['gh pr comment 1 --body-file f']
    >>> gh_pr_comment_commands("```sh\ngh pr comment 1 \\\n  -R o/r\n```")
    ['gh pr comment 1 \\\n  -R o/r']
    """
    return re.findall(r"gh pr comment\b(?:\\\n|[^`\n])*", text)


class PfbReviewCommentTest(unittest.TestCase):
    """`pfb-review` posts its summary with a command the shared settings allow.

    They allow `gh pr comment *` but ask for `--repo` and `-R` (see
    claude/settings/base.json), so the skill must not pass either.
    """

    text = (SKILLS / "pfb-review" / "SKILL.md").read_text(encoding="utf-8")

    def test_names_the_command(self) -> None:
        self.assertIn("gh pr comment <number> --body-file", self.text)

    def test_no_repository_flag(self) -> None:
        commands = gh_pr_comment_commands(self.text)
        self.assertTrue(commands)
        for command in commands:
            with self.subTest(command=command):
                self.assertNotRegex(command, r"(?:^|\s)(?:--repo|-R)")


class ReviewTriageTest(unittest.TestCase):
    """The rules two skills classify findings with."""

    text = (SKILLS / "pfb-review/references/review-triage.md").read_text("utf-8")

    def test_the_classes_are_those_of_a_result(self) -> None:
        """The script refuses a finding whose class it does not know."""
        named = re.findall(r"(?m)^- \*\*[^*]+\*\* \(`([a-z]+)`\):", self.text)
        script = (ROOT / "plugins/pfb-sdld/scripts/pfb_run.py").read_text("utf-8")
        known = re.search(r'"class": one_of\((.*?)\)', script)
        assert known is not None
        self.assertEqual(named, re.findall(r'"([a-z]+)"', known[1]))

    def test_pfb_review_says_what_becomes_of_each(self) -> None:
        skill = (SKILLS / "pfb-review/SKILL.md").read_text(encoding="utf-8")
        step = skill.split("## Step 3:")[1].split("\n## ")[0]
        for name in re.findall(r"(?m)^- \*\*([^*]+)\*\* \(`", self.text):
            with self.subTest(name=name):
                self.assertIn(f"- **{name}**:", step)
        self.assertIn("ask the user instead of choosing", prose(step))


# The two reads that tell whether the local base branch is already current
# when `git fetch origin` is blocked. The shared settings allow both without a
# prompt (`git log *`, `gh api repos/*`), and the sandbox lets them through.
LOCAL_HASH = "git log -1 --format=%H origin/<base branch>"
REMOTE_HASH = "gh api repos/<repo>/branches/<base branch> --jq .commit.sha"


def numbered_rule(text: str, number: int) -> str:
    """Return one top-level numbered rule of a reference, up to the next one.

    >>> numbered_rule("1. **A.** a\\n\\n   more\\n2. **B.** b\\n", 1)
    '1. **A.** a\\n\\n   more\\n'
    >>> numbered_rule("1. **A.** a\\n", 1)
    '1. **A.** a\\n'
    >>> numbered_rule("1. **A.** a\\n", 2)
    ''
    """
    match = re.search(rf"(?ms)^{number}\. .*?(?=^\d+\. |\Z)", text)
    return match.group(0) if match else ""


def paragraphs_mentioning(text: str, needle: str) -> list[str]:
    """Return the blank-line-separated blocks of text that contain needle.

    >>> paragraphs_mentioning("a fetch\\nb\\n\\nc\\n\\nfetch d", "fetch")
    ['a fetch\\nb', 'fetch d']
    """
    return [block for block in re.split(r"\n\s*\n", text) if needle in block]


def prose(text: str) -> str:
    """Collapse whitespace, so a check does not depend on where lines wrap.

    >>> prose("a\\n   b  c")
    'a b c'
    """
    return " ".join(text.split())


class BlockedFetchTest(unittest.TestCase):
    """A blocked `git fetch origin` is handed over only when it is needed.

    In the sandbox, an SSH `origin` cannot be fetched, though the local copy is
    often current already: rule 3 of github-output.md compares the local and
    GitHub hashes before handing the fetch over (rule 1).
    """

    reference = (SKILLS / "pfb-implement" / "references" / "github-output.md").read_text(
        encoding="utf-8"
    )

    def test_rule_three_compares_the_hashes(self) -> None:
        rule = prose(numbered_rule(self.reference, 3))
        self.assertIn("git fetch origin", rule)
        self.assertIn(LOCAL_HASH, rule)
        self.assertIn(REMOTE_HASH, rule)
        self.assertIn("compare again", rule)

    def test_rule_three_hands_the_fetch_over_once(self) -> None:
        """After the hand-over, the run goes on or stops, but never loops.

        A successful fetch is enough when only the GitHub read fails.
        """
        rule = prose(numbered_rule(self.reference, 3))
        self.assertIn("do not hand the fetch over again: stop", rule)
        self.assertIn(
            "only the GitHub read fails and the user confirms that the fetch succeeded",
            rule,
        )

    def test_rule_three_stacks_on_the_checked_branch(self) -> None:
        """A stacked branch starts from the ref the comparison checks.

        The local copy of the other pull request's branch can be behind
        `origin/<that branch>`, and its name goes into commands unquoted.
        """
        rule = prose(numbered_rule(self.reference, 3))
        self.assertIn("create the branch from `origin/<that branch>`", rule)
        self.assertIn("never from a local copy", rule)
        self.assertIn("nothing but letters, digits, `.`, `_`, `-` and `/`", rule)

    def test_rule_three_looks_for_unpushed_commits(self) -> None:
        """Local commits missing from `origin` are not left out silently."""
        rule = prose(numbered_rule(self.reference, 3))
        self.assertIn("git log --oneline origin/<that branch>..<that branch>", rule)

    def test_rule_three_does_not_stack_on_a_fork(self) -> None:
        """A fork's branch name can match an unrelated branch of `origin`."""
        rule = prose(numbered_rule(self.reference, 3))
        self.assertIn("isCrossRepository", rule)
        self.assertIn("do not stack on it, stop and ask the user", rule)

    def test_new_branches_do_not_track_their_base(self) -> None:
        """A plain `git push` must not be able to reach the base branch."""
        commands = [
            (path, command)
            for path in sorted(SKILLS.rglob("*.md"))
            for command in re.findall(
                r"git switch -c [^`]*", prose(path.read_text(encoding="utf-8"))
            )
        ]
        self.assertTrue(commands)
        for path, command in commands:
            with self.subTest(path=str(path.relative_to(SKILLS)), command=command):
                self.assertIn(" --no-track ", command)

    def test_rule_one_allows_the_check(self) -> None:
        rule = prose(numbered_rule(self.reference, 1))
        self.assertIn("do not look for another way", rule)
        self.assertIn("The check rule 3 makes", rule)

    def test_skills_that_fetch_compare_first(self) -> None:
        """Each SKILL.md step that runs `git fetch origin` compares or defers.

        The step gives the comparison itself, or names rule 3 and the hashes,
        so it cannot tell the agent to hand a blocked fetch over at once.
        """
        fetching = []
        for path in sorted(SKILLS.glob("*/SKILL.md")):
            text = path.read_text(encoding="utf-8")
            for block in map(prose, paragraphs_mentioning(text, "git fetch origin")):
                fetching.append(path.parent.name)
                with self.subTest(skill=path.parent.name, block=block[:60]):
                    compares = LOCAL_HASH in block and REMOTE_HASH in block
                    defers = "rule 3" in block and "hashes" in block
                    self.assertTrue(compares or defers, block)
                    if "stack it on" in block:
                        self.assertIn("stack it on `origin/<that branch>`", block)
        self.assertIn("pfb-implement", fetching)
        self.assertIn("pfb-spec-implement", fetching)


class LabelRuleTest(unittest.TestCase):
    """Rule 9 of github-output.md: the labels that say how an agent took part."""

    rule = prose(
        numbered_rule(
            (SKILLS / "pfb-implement/references/github-output.md").read_text("utf-8"),
            9,
        )
    )

    def test_reads_every_label_first(self) -> None:
        self.assertIn("gh label list --limit 200 --json name", self.rule)

    def test_names_the_labels_of_the_organization(self) -> None:
        """Every label of the rule is one the repository syncs."""
        synced = re.findall(
            r'(?m)^  - name: "((?:ai|review)/[a-z-]+)"',
            (ROOT / ".github" / "labels.yml").read_text(encoding="utf-8"),
        )
        self.assertTrue(synced)
        named = set(re.findall(r"`((?:ai|review)/[a-z-]+)`", self.rule))
        self.assertEqual(named, set(synced))

    def test_missing_or_refused_label(self) -> None:
        """A label never blocks the work, and is never created."""
        self.assertIn("go on without it", self.rule)
        self.assertIn("Do not create it", self.rule)
        self.assertIn("the labels are not synced", self.rule)
        self.assertIn("look first whether it created", self.rule)
        self.assertIn("run the command again without the labels", self.rule)

    def test_limits(self) -> None:
        self.assertIn("Never put both on the same issue or pull request", self.rule)
        self.assertIn("Never add or remove `review/human`", self.rule)
        self.assertIn("Leave every label this rule does not name as it is", self.rule)
        self.assertIn("**Another organization's repository**", self.rule)
        self.assertIn("**A command you hand over** (rule 1) carries", self.rule)

def shell_commands(text: str) -> list[str]:
    r"""Return each `gh` or `git` command in a Markdown file, inline or in a block.

    A line that ends with a backslash goes on with the next one, and an inline
    command can be wrapped.

    >>> shell_commands("Run `gh issue create --title\n  x`, then `git push`.")
    ['gh issue create --title x', 'git push']
    >>> shell_commands("```sh\ngh pr create --draft \\\n  --label a\ngh pr view\n```")
    ['gh pr create --draft --label a', 'gh pr view']
    """
    commands = []
    blocks = re.compile(r"(?ms)^ *```.*?^ *```")
    for block in blocks.findall(text):
        joined = re.sub(r"\\\n", " ", block)
        commands += re.findall(r"(?m)^ *((?:gh|git) .*)$", joined)
    commands += re.findall(r"`((?:gh|git) [^`]*)`", blocks.sub("", text))
    return [prose(command) for command in commands]


class LabelCommandsTest(unittest.TestCase):
    """The commands the skills give follow the label rule."""

    commands = [
        (path.relative_to(SKILLS), command)
        for path in sorted(SKILLS.rglob("*.md"))
        for command in shell_commands(path.read_text(encoding="utf-8"))
    ]

    def test_created_issues_and_pull_requests_are_labeled(self) -> None:
        """A command with options is one to run; a bare name is only a mention."""
        creating = [
            (path, command)
            for path, command in self.commands
            if re.match(r"gh (?:issue|pr) create .*--", command)
        ]
        here = [entry for entry in creating if "--repo" not in entry[1]]
        elsewhere = [entry for entry in creating if "--repo" in entry[1]]
        self.assertGreaterEqual(len(here), 4)
        self.assertTrue(elsewhere)
        for path, command in here:
            with self.subTest(path=str(path), command=command):
                self.assertRegex(command, r"--label ai/(?:assisted|authored)\b")
                self.assertFalse(
                    "ai/assisted" in command and "ai/authored" in command, command
                )
        for path, command in elsewhere:
            with self.subTest(path=str(path), command=command):
                self.assertIn("--repo <upstream>", command)
                self.assertNotIn("--label", command)

    def test_no_command_names_the_human_review(self) -> None:
        for path, command in self.commands:
            with self.subTest(path=str(path), command=command):
                self.assertNotIn("review/human", command)


# What an autonomous run puts in the commands of its references.
PLACEHOLDERS = {
    "<owner>/<repo>": "PeopleForBikes/ai-toolkit",
    "<absolute path>": "/tmp/body.md",
    "<base branch>": "main",
    "<base>": "main",
    "<branch>": "issues/12/city-case",
    "<commit>": "7cc4c52",
    "<file>": "/tmp/message.md",
    "<files>": "CHANGELOG.md src/cities.py",
    "<default branch>": "main",
    "<default>": "main",
    "<folder name>": "0004-speed-limits",
    "<folder>": "specs/0004-speed-limits",
    "<label>": "ai/in-progress",
    "<n>": "12",
    "<number>": "12",
    "<repo>": "PeopleForBikes/ai-toolkit",
    "<that branch>": "issues/11/speed-limits",
    "<title>": "Ignore the case of --city",
    "<worktree>": "/tmp/check/base",
}


def fill(command: str) -> str:
    """Put a value in place of each placeholder of a command.

    >>> fill("gh issue edit <n> --add-label <label>")
    'gh issue edit 12 --add-label ai/in-progress'
    """
    for name, value in PLACEHOLDERS.items():
        command = command.replace(name, value)
    return command


class AutonomousModeTest(unittest.TestCase):
    """Autonomous mode starts from a person, and waits for nobody but the push."""

    skills = ("pfb-implement", "pfb-spec-implement")
    reference = (SKILLS / "pfb-implement/references/autonomous.md").read_text("utf-8")
    permissions = json.loads(BASE_PATH.read_text(encoding="utf-8"))["permissions"]

    def test_only_a_person_starts_a_run(self) -> None:
        for skill in self.skills:
            with self.subTest(skill=skill):
                text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
                front_matter = text.split("---\n")[1]
                self.assertIn("\ndisable-model-invocation: true\n", front_matter)
                hint = prose(front_matter)
                self.assertIn("[--auto [--limit <usd>|none]]", hint)

    def test_the_skills_run_the_script_they_approve(self) -> None:
        """The command of each SKILL.md starts as its allowed-tools rule does."""
        script = 'python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/pfb_run.py"'
        for skill in self.skills:
            with self.subTest(skill=skill):
                text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn(f"\nallowed-tools: Bash({script} *)\n", text)
                self.assertIn(
                    f'\n{script} <command> --data "${{CLAUDE_PLUGIN_DATA}}"\n', text
                )
        self.assertTrue((ROOT / "plugins/pfb-sdld/scripts/pfb_run.py").is_file())

    def test_the_cost_is_compared_after_each_step(self) -> None:
        """Nothing but the instructions makes a run look at its cost."""
        reference = prose(self.reference)
        self.assertIn("On 3, stop (§4), with the reason `cost`", reference)
        self.assertIn("do not add it yourself", reference)
        for skill, finish in {
            "pfb-implement": "## Step 7: Finish",
            "pfb-spec-implement": "## Finish",
        }.items():
            with self.subTest(skill=skill):
                text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
                autonomous = prose(text.split(finish)[1].split("\n- ")[0])
                self.assertRegex(autonomous, "saves .* compares its cost .* publishes")
        text = prose((SKILLS / "pfb-spec-implement/SKILL.md").read_text("utf-8"))
        self.assertIn("after the commit of each task, compare the cost", text)

    def test_every_end_of_a_run_has_its_report(self) -> None:
        """After the result is saved, and at the end of what is published."""
        sections = {
            title: prose(body)
            for title, body in re.findall(
                r"(?ms)^## \d\. ([^\n]+)\n(.*?)(?=^## |\Z)", self.reference
            )
        }
        for title in ("Hard stops", "Publication"):
            with self.subTest(section=title):
                self.assertIn("make the run report (§6)", sections[title])
                self.assertIn("- the run report, last.", sections[title])
        publication = sections["Publication"]
        self.assertLess(
            publication.index("make the run report"), publication.index("git push")
        )
        self.assertIn('"The run report could not be produced."', sections["Run report"])
        self.assertIn("Then go on.", sections["Run report"])

    def test_no_command_prompts_but_the_push(self) -> None:
        """An ask rule prompts in every mode, with nobody there to answer."""
        output = (SKILLS / "pfb-implement/references/github-output.md").read_text(
            encoding="utf-8"
        )
        texts = [self.reference, *(numbered_rule(output, rule) for rule in (3, 8, 9))]
        commands = {
            fill(command)
            for text in texts
            for command in shell_commands(text)
            if len(command.split()) > 2  # "git reset" alone names what not to run.
        }
        self.assertGreater(len(commands), 15)
        asking = set()
        for command in commands:
            with self.subTest(command=command):
                self.assertNotRegex(command, r"<[a-z ]+>", "unknown placeholder")
                decision = decide(self.permissions, command)
                self.assertNotEqual(decision, "deny")
                if decision == "ask":
                    asking.add(command)
        self.assertEqual(asking, {"git push -u origin issues/12/city-case"})

    def test_the_commands_to_avoid_do_prompt(self) -> None:
        """Real runs waited on `git merge-base`, which only reads."""
        working = self.reference.split("## 2. Work without waiting")[1].split("\n## ")[0]
        for name in ("merge-base", "merge", "reset", "restore", "checkout"):
            with self.subTest(name=name):
                self.assertIn(f"`git {name}`", working)
                command = f"git {name} origin/main"
                self.assertEqual(decide(self.permissions, command), "ask")

    def test_a_commit_takes_calls_that_do_not_prompt(self) -> None:
        """A real run waited for over an hour on the first form below."""
        joined = "git add a.py && git commit -F - <<'EOF'\nFix it\n- one\nEOF"
        self.assertEqual(decide(self.permissions, joined), "ask")
        for command in ("git add <files>", "git commit -F <file>"):
            with self.subTest(command=command):
                self.assertIn(f"`{command}`", self.reference)
                self.assertEqual(decide(self.permissions, fill(command)), "allow")

    def test_the_gate_names_labels_that_exist(self) -> None:
        """A label with another name would never stop a run."""
        gate = self.reference.split("## 1. Start gate")[1].split("\n## ")[0]
        labels = set(re.findall(r"`((?:ai|status)/[a-z-]+)`", gate))
        self.assertLessEqual({"ai/ready", "ai/in-progress", "status/claimed"}, labels)
        known = (ROOT / ".github/labels.yml").read_text(encoding="utf-8")
        for label in labels:
            with self.subTest(label=label):
                self.assertIn(f'- name: "{label}"', known)

    def test_labels_of_an_autonomous_pull_request(self) -> None:
        creating = [
            command
            for command in shell_commands(self.reference)
            if command.startswith("gh pr create ")
        ]
        self.assertEqual(len(creating), 1)
        self.assertIn("gh pr create --draft ", creating[0])
        self.assertIn("--label ai/authored", creating[0])

    def test_the_label_rule_agrees_with_the_publication(self) -> None:
        """A run reads both: a label only one of them names can be left out."""
        output = (SKILLS / "pfb-implement/references/github-output.md").read_text(
            encoding="utf-8"
        )
        rows = re.findall(r"(?m)^ *\| Autonomous pull request .*$", output)
        self.assertEqual(len(rows), 1)
        rule = set(re.findall(r"`([a-z]+/[a-z-]+)`", rows[0].split("|")[3]))
        creation = self.section(5).split("**Create the draft**")[1]
        creation = creation.split("**Free the issue:**")[0]
        self.assertEqual(rule, set(re.findall(r"--label ([a-z]+/[a-z-]+)", creation)))

    def section(self, number: int) -> str:
        """Return a numbered section of the reference."""
        return prose(self.reference.split(f"\n## {number}. ")[1].split("\n## ")[0])

    def test_the_gate_tries_what_the_repository_checks_need(self) -> None:
        """A check that cannot run is found before the work, not after it."""
        gate = self.section(1)
        check = gate.split("7. **Repository checks**")[1].split("8. **Run script**")[0]
        self.assertIn("for `pfb-run` only", check)
        self.assertIn("the **Needs** command of every one", check)
        self.assertIn("from a worktree of the base", check)

    def test_a_refused_run_is_not_created(self) -> None:
        """`start` also tells the user that the run has started."""
        check = self.section(1).split("8. **Run script**")[1]
        self.assertTrue(check.startswith(", only when nothing failed before"))

    def test_the_publication_knows_the_acceptance_check(self) -> None:
        publication = self.section(5)
        self.assertIn("nobody checked the current commit: stop", publication)
        order = [
            publication.index(f"- **{name}**")
            for name in ("Review", "Acceptance check", "Left for a person")
        ]
        self.assertEqual(order, sorted(order))
        self.assertIn("reference data of one, that the change modifies", publication)
        self.assertIn(
            "`--label ai/needs-human` only if one of the repository's own checks "
            "applied and did not run",
            publication,
        )

    def test_the_script_knows_the_reasons_to_stop(self) -> None:
        """Each reason of the hard stops is one the script accepts."""
        section = self.reference.split("## 4. Hard stops")[1].split("\n## ")[0]
        reasons = re.findall(r"(?m)^\| `([a-z-]+)`", section)
        self.assertIn("size", reasons)
        script = (ROOT / "plugins/pfb-sdld/scripts/pfb_run.py").read_text("utf-8")
        known = re.search(r"(?s)STOP_REASONS = \((.*?)\)", script)
        assert known is not None
        self.assertLessEqual(set(reasons), set(re.findall(r'"([a-z-]+)"', known[1])))


def front_matter(path: Path) -> dict[str, str]:
    """Return the fields of a skill's or an agent's front matter, each on one line."""
    header = path.read_text(encoding="utf-8").split("---\n")[1]
    fields = re.findall(r"(?ms)^([\w-]+):(.*?)(?=^[\w-]+:|\Z)", header)
    return {name: prose(value) for name, value in fields}


class AgentsTest(unittest.TestCase):
    """What each agent of the plugin may do, and what it reads."""

    folder = ROOT / "plugins/pfb-sdld/agents"
    read_only = "Bash, Read, Grep, Glob"
    # An exact list: without one, an agent has every tool.
    tools = {
        "implementer": "Bash, Read, Edit, Write, Grep, Glob",
        "reviewer": read_only,
        "verifier": read_only,
    }

    def test_tools(self) -> None:
        """Who judges a change cannot edit it, and none can start an agent."""
        files = {path.stem: path for path in self.folder.glob("*.md")}
        self.assertEqual(files.keys(), self.tools.keys())
        for name, path in files.items():
            with self.subTest(agent=name):
                fields = front_matter(path)
                self.assertEqual(fields["name"], name)
                self.assertEqual(fields["tools"], self.tools[name])

    def test_references_exist(self) -> None:
        for name in self.tools:
            text = (self.folder / f"{name}.md").read_text(encoding="utf-8")
            paths = re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", text)
            self.assertGreaterEqual(len(paths), 2)
            for path in paths:
                with self.subTest(agent=name, path=path):
                    self.assertTrue((ROOT / "plugins/pfb-sdld" / path).is_file())

    def test_no_agent_publishes(self) -> None:
        for name in self.tools:
            with self.subTest(agent=name):
                text = (self.folder / f"{name}.md").read_text(encoding="utf-8")
                self.assertIn("**Publish nothing.** No push, no comment", prose(text))
                self.assertNotRegex(text, r"`(?:gh|git push) ")

    def test_the_implementer_keeps_what_was_reviewed(self) -> None:
        """A rewritten commit would leave the review of nothing."""
        text = prose((self.folder / "implementer.md").read_text(encoding="utf-8"))
        self.assertIn("never amend or rebase what was reviewed", text)

    def test_the_implementer_leaves_no_file_behind(self) -> None:
        """Without a folder of its own, it wrote next to the repository."""
        text = prose((self.folder / "implementer.md").read_text(encoding="utf-8"))
        self.assertIn("never in the repository, nor next to it", text)
        loop = SKILLS / "pfb-review-local-fix/references/review-loop.md"
        given = prose(loop.read_text(encoding="utf-8")).split("Give the implementer:")
        self.assertIn("the folder for its temporary files", given[1])

    def test_the_implementer_does_not_disclose_a_vulnerability(self) -> None:
        """Its commits are pushed later, to a repository that can be public."""
        text = prose((self.folder / "implementer.md").read_text(encoding="utf-8"))
        self.assertIn("When its `vulnerability` is `true`", text)
        self.assertIn("neither that it was a vulnerability nor how to use it", text)

    def test_a_duplicate_is_not_left_for_a_person(self) -> None:
        """What a result names in `open` is, even when the problem is fixed."""
        text = prose((self.folder / "reviewer.md").read_text(encoding="utf-8"))
        self.assertIn("name the other in its `scenario`, not in `open`", text)
        loop = SKILLS / "pfb-review-local-fix/references/review-loop.md"
        self.assertIn(
            "or named in the `scenario` of another one",
            prose(loop.read_text(encoding="utf-8")),
        )

    def test_no_command_prompts(self) -> None:
        """An agent has nobody to answer a prompt."""
        permissions = json.loads(BASE_PATH.read_text(encoding="utf-8"))["permissions"]
        for name, least in (("implementer", 2), ("reviewer", 2)):
            text = (self.folder / f"{name}.md").read_text(encoding="utf-8")
            commands = shell_commands(text)
            self.assertGreaterEqual(len(commands), least)
            for command in commands:
                with self.subTest(agent=name, command=command):
                    command = command.replace("<path>", "src/cities.py")
                    filled = fill(command.replace("<start>", "7cc4c52"))
                    self.assertNotRegex(filled, r"<[a-zA-Z ]+>", "unknown placeholder")
                    self.assertIn(decide(permissions, filled), ("allow", "unlisted"))

    def test_an_older_problem_is_looked_for_where_the_branch_started(self) -> None:
        """The base can have fixed it since, which does not make it the branch's."""
        text = (self.folder / "reviewer.md").read_text(encoding="utf-8")
        self.assertIn("`git rev-parse <base>...<commit>`", prose(text))
        self.assertIn("`git show <start>:<path>`", text)
        self.assertNotIn("git show <base>:", text)

    def test_the_reviewer_repeats_a_known_title(self) -> None:
        """A disputed finding with a new title would start another round."""
        text = prose((self.folder / "reviewer.md").read_text(encoding="utf-8"))
        self.assertIn("give it the **same title**, word for word", text)


class AcceptanceCheckTest(unittest.TestCase):
    """The check runs in an agent that cannot edit, and never prompts by a rule."""

    skill = SKILLS / "pfb-verify" / "SKILL.md"
    reference = (SKILLS / "pfb-verify/references/acceptance-check.md").read_text("utf-8")
    agent = ROOT / "plugins/pfb-sdld/agents/verifier.md"

    def test_only_a_person_starts_it(self) -> None:
        self.assertEqual(front_matter(self.skill)["disable-model-invocation"], "true")

    def test_the_verifier_cannot_edit(self) -> None:
        """An exact list: without one, an agent has every tool, Edit included."""
        self.assertEqual(front_matter(self.agent)["tools"], "Bash, Read, Grep, Glob")

    def test_the_verifier_is_found_and_finds_its_references(self) -> None:
        """Claude Code names a plugin's agent after the plugin and the agent."""
        name = front_matter(self.agent)["name"]
        self.assertIn(f"`pfb-sdld:{name}`", self.reference)
        text = self.agent.read_text(encoding="utf-8")
        paths = re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", text)
        self.assertEqual(len(paths), 2)
        for path in paths:
            with self.subTest(path=path):
                self.assertTrue((ROOT / "plugins/pfb-sdld" / path).is_file())

    def test_the_skill_runs_the_script_it_approves(self) -> None:
        script = 'python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/pfb_run.py"'
        self.assertEqual(front_matter(self.skill)["allowed-tools"], f"Bash({script} *)")
        text = self.skill.read_text(encoding="utf-8")
        self.assertIn(f'\n{script} <command> --data "${{CLAUDE_PLUGIN_DATA}}"\n', text)

    def test_the_checks_are_those_of_the_base(self) -> None:
        """A change must not be able to edit the check that judges it."""
        reference = prose(self.reference)
        self.assertIn("git show origin/<default>:CLAUDE.md", reference)
        self.assertIn("git worktree add --detach <folder>/base <base>", reference)
        self.assertIn("**from the worktree of the base**", reference)

    def test_a_change_cannot_stop_its_own_check(self) -> None:
        """A recipe that Needs calls is that of the base, not of the change."""
        self.assertIn(
            "Run its **Needs** command, from the worktree of the base",
            prose(self.reference),
        )

    def test_a_check_is_planned_before_its_needs(self) -> None:
        """The script refuses a check that was not run without a plan."""
        checks = self.reference.split("\n## 5. ")[1].split("\n## 6. ")[0]
        plan = checks.index("Add the check to `plan.md`")
        self.assertLess(plan, checks.index("Run its **Needs** command"))

    def step_one(self) -> str:
        """Return the step of the skill that finds the change."""
        text = self.skill.read_text(encoding="utf-8")
        return prose(text.split("## Step 1:")[1].split("\n## ")[0])

    def test_the_base_is_brought_up_to_date(self) -> None:
        """An old copy of the base gives old checks, or none, without a word."""
        both = self.step_one().split("Then, for both:")[1]
        self.assertIn("**Bring the base and the default branch up to date**", both)
        self.assertIn("`git fetch origin`", both)
        self.assertIn("the checks may be out of date", both)

    def test_the_author_of_a_branch_is_checked(self) -> None:
        """A branch checked out here can hold the code of an outsider."""
        branch = self.step_one().split("**A branch**")[1].split("**A pull request**")[0]
        self.assertIn("check its author as in step 1 below", branch)

    def test_a_fork_checked_out_under_another_name(self) -> None:
        """`gh pr checkout` can name a fork's `main` `<owner>/main`."""
        branch, pull = self.step_one().split("**A branch**")[1].split("**A pull request**")
        self.assertIn(r"`git config --get-regexp '^branch\.<branch>\.'`", branch)
        self.assertIn("its author was not checked", branch)
        self.assertIn("Do not start again from the branch", pull)
        self.assertIn("the number, the author check and the base stay", pull)

    def test_reading_an_outsiders_diff_is_agreed_to(self) -> None:
        """The verifier reads the diff: agreeing to run it is not enough."""
        branch, pull = self.step_one().split("**A branch**")[1].split("**A pull request**")
        self.assertIn("agreeing to run the code is not agreeing to that", pull)
        self.assertIn("confirms that it is safe to load. Otherwise stop", pull)
        self.assertIn("both agreements of that step", branch)
        section = prose(self.reference.split("## 1. Start the verifier")[1])
        self.assertIn("start it only once the user agreed to that", section)

    def test_a_fork_is_not_taken_for_a_branch_of_this_repository(self) -> None:
        """The head branch of a fork can be named `main` too."""
        pull = self.step_one().split("**A pull request**")[1]
        self.assertIn("(`isCrossRepository`), never use that name", pull)
        self.assertIn("`git log -1 --decorate=full --format=%D <headRefOid>`", pull)
        self.assertIn("always the local branch it was checked out to", prose(self.reference))

    def test_one_repository_is_read(self) -> None:
        """In the clone of a fork, `gh` reads `upstream` unless told otherwise."""
        commands = [
            command
            for command in shell_commands(self.skill.read_text(encoding="utf-8"))
            if re.match(r"gh pr (?:view|list|checkout) ", command)
        ]
        self.assertEqual(len(commands), 4)
        for command in commands:
            with self.subTest(command=command):
                self.assertIn(" --repo <repo>", command)
        self.assertIn("is the repository of `origin`", self.step_one())

    def test_a_merged_change_is_not_compared_with_itself(self) -> None:
        both = self.step_one().split("Then, for both:")[1]
        self.assertIn("**Stop when the base already has the change**", both)
        self.assertIn("`git log --oneline <base>..<commit>` prints nothing", both)
        self.assertIn("the pull request is `merged`", both)

    def test_names_of_branches_are_limited(self) -> None:
        """Git accepts a name such as `a$(id)`, which a shell would run."""
        names = self.step_one().split("**A branch**")[0]
        self.assertIn(
            "nothing but letters, digits, `.`, `_`, `-` and `/`, and does not start", names
        )

    def test_the_brief_is_that_of_the_commit_under_check(self) -> None:
        text = prose(self.skill.read_text(encoding="utf-8"))
        self.assertIn("`load implement --branch <branch> --commit <commit>`", text)

    def test_the_comparison_sees_each_kind_of_change(self) -> None:
        """Run the commands of §1 before and after what a verifier could do."""
        section = self.reference.split("## 1. Start the verifier")[1].split("```")[1]
        commands = [line.strip() for line in section.splitlines()[1:] if line.strip()]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            environment = {
                **{k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
                "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_CONFIG_NOSYSTEM": "1",
            }

            def run(command: str) -> str:
                return subprocess.run(
                    ["sh", "-c", command],
                    cwd=root,
                    env=environment,
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout

            def state() -> list[str]:
                return [run(command.replace("<branch>", "feat")) for command in commands]

            identity = "-c user.name=Test -c user.email=test@example.com"
            commit = f"git {identity} commit --quiet --allow-empty -m Change"
            run("git init --quiet --initial-branch=main && echo a >tracked")
            run(f"git add tracked && {commit} && git switch --quiet -c feat")
            state()  # Nothing untracked: no command may fail.
            run("echo a >'not tracked é'")
            for name, change in (
                ("same commit, detached", "git switch --quiet --detach"),
                ("other branch, same commit", "git switch --quiet main"),
                ("tracked file", "echo b >tracked"),
                ("untracked file", "echo b >'not tracked é'"),
                ("new file", "echo b >new"),
                ("commit", commit),
            ):
                with self.subTest(change=name):
                    before = state()
                    self.assertEqual(state(), before)
                    run(change)
                    self.assertNotEqual(state(), before)

    def test_a_moved_file_keeps_its_check(self) -> None:
        """Git shows only the new path of a renamed file, unless told otherwise."""
        listing = [c for c in shell_commands(self.reference) if "--name-only" in c]
        self.assertEqual(listing, ["git diff --name-only --no-renames <base>...<commit>"])

    def test_an_agreement_is_for_one_commit(self) -> None:
        """An outsider can push between the user's answer and the checkout."""
        pull = self.step_one().split("**A pull request**")[1]
        self.assertIn("make step 2 first, then tell the user", pull)
        self.assertIn("Both agreements are for that commit only.", pull)
        self.assertIn("whenever `headRefOid` is another commit", pull)

    def test_a_fork_with_a_branch_of_the_same_name(self) -> None:
        """`gh pr list --head` finds the pull requests of forks too."""
        branch = self.step_one().split("**A branch**")[1].split("**A pull request**")[0]
        self.assertRegex(branch, r"`gh pr list [^`]*isCrossRepository[^`]*`")
        self.assertIn("ask the user whether the branch was checked out from it", branch)
        self.assertIn("When none remains, the branch can still be an outsider's", branch)

    def test_a_squashed_branch_is_not_compared_with_itself(self) -> None:
        """`gh pr list` shows only open pull requests, unless told otherwise."""
        branch = self.step_one().split("**A branch**")[1].split("**A pull request**")[0]
        self.assertRegex(branch, r"`gh pr list [^`]*--state all [^`]*state,[^`]*headRefOid")
        self.assertIn("`git log --oneline <headRefOid>..<commit>`", branch)
        self.assertIn("the base already has the change", branch)

    def test_results_are_posted_on_the_commit_they_cover(self) -> None:
        """A branch can hold commits that its pull request does not have."""
        both = self.step_one().split("Then, for both:")[1]
        self.assertIn("For one started on a branch, they are", both)
        text = prose(self.skill.read_text(encoding="utf-8")).split("## Step 6:")[1]
        self.assertLess(text.index("do not offer to post"), text.index("gh pr comment"))

    def test_an_issue_is_read_in_its_own_repository(self) -> None:
        """`Closes <owner>/<repo>#12` is not issue 12 of this repository."""
        text = prose(self.skill.read_text(encoding="utf-8"))
        criteria = text.split("## Step 2:")[1].split("## Step 3:")[0]
        self.assertIn("An issue can be in another repository", criteria)
        self.assertIn("never give it that of another", text.split("## Step 3:")[1])

    def test_every_issue_it_closes_is_checked_or_named(self) -> None:
        """`Closes #12, closes #14` closes both at merge."""
        text = prose(self.skill.read_text(encoding="utf-8"))
        criteria = text.split("## Step 2:")[1].split("## Step 3:")[0]
        self.assertIn("(`closingIssuesReferences`), every one of them", criteria)
        report = text.split("## Step 5:")[1].split("## Step 6:")[0]
        self.assertIn("each issue the pull request closes whose criteria were not", report)

    def test_no_command_prompts(self) -> None:
        """An ask rule would stop the check of an unattended run."""
        permissions = json.loads(BASE_PATH.read_text(encoding="utf-8"))["permissions"]
        commands = shell_commands(self.reference)
        self.assertGreater(len(commands), 6)
        for command in commands:
            with self.subTest(command=command):
                filled = fill(command.replace("<folder>/", "/tmp/check/"))
                filled = filled.replace("<name>", "base")
                self.assertNotRegex(filled, r"<[a-z ]+>", "unknown placeholder")
                self.assertIn(decide(permissions, filled), ("allow", "unlisted"))


class ReviewLoopTest(unittest.TestCase):
    """The loop fixes a local branch with nobody watching, and publishes nothing."""

    folder = SKILLS / "pfb-review-local-fix"
    skill = folder / "SKILL.md"
    text = prose(skill.read_text(encoding="utf-8"))
    loop = (folder / "references/review-loop.md").read_text(encoding="utf-8")
    autonomous = (folder / "references/autonomous.md").read_text(encoding="utf-8")

    def section(self, number: int) -> str:
        """Return a numbered section of the reference."""
        return prose(self.loop.split(f"\n## {number}. ")[1].split("\n## ")[0])

    def test_only_a_person_starts_it(self) -> None:
        fields = front_matter(self.skill)
        self.assertEqual(fields["disable-model-invocation"], "true")
        self.assertIn("use pfb-review instead", fields["description"])
        self.assertIn("[--limit <usd>|none]", fields["argument-hint"])

    def test_the_skill_runs_the_script_it_approves(self) -> None:
        script = 'python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/pfb_run.py"'
        self.assertEqual(front_matter(self.skill)["allowed-tools"], f"Bash({script} *)")
        text = self.skill.read_text(encoding="utf-8")
        self.assertIn(f'\n{script} <command> --data "${{CLAUDE_PLUGIN_DATA}}"\n', text)

    def test_it_writes_nothing_on_github(self) -> None:
        commands = shell_commands(self.skill.read_text(encoding="utf-8"))
        self.assertGreater(len(commands), 5)
        for command in commands:
            with self.subTest(command=command):
                self.assertNotRegex(
                    command, r"^gh (?:pr|issue) (?:create|edit|comment)|^git push"
                )
        self.assertIn("**Publish nothing.**", self.text)

    def test_an_outsiders_branch_is_refused(self) -> None:
        """The run executes the code of the branch and commits on it."""
        gate = self.text.split("## Step 1:")[1].split("## Step 2:")[0]
        self.assertIn(r"`git config --get-regexp '^branch\.<branch>\.'`", gate)
        self.assertIn("isCrossRepository", gate)
        self.assertIn("its author must be trusted", gate)
        self.assertIn("nothing but letters, digits, `.`, `_`, `-` and `/`", gate)

    def test_a_fork_that_moved_on_is_still_refused(self) -> None:
        """Its last commit is not here once its author has pushed again."""
        gate = self.text.split("## Step 1:")[1].split("## Step 2:")[0]
        self.assertIn("For one from a fork, the check fails, whatever its commit", gate)
        self.assertNotIn("headRefOid", gate)

    def test_it_starts_the_agents_that_exist(self) -> None:
        named = set(re.findall(r"`pfb-sdld:([a-z-]+)`", self.loop))
        self.assertEqual(named, {"implementer", "reviewer"})
        for name in named:
            path = ROOT / f"plugins/pfb-sdld/agents/{name}.md"
            self.assertTrue(path.is_file(), name)

    def test_the_review_covers_the_range(self) -> None:
        """Without the option, /code-review leaves the older problems out."""
        self.assertIn(
            "`high --include-pre-existing <base>...<branch>`", self.section(2)
        )
        self.assertIn("neither `--fix` nor `--comment`", self.section(2))

    def test_the_comparison_is_that_of_the_acceptance_check(self) -> None:
        """AcceptanceCheckTest runs those commands on each kind of change."""
        check = (SKILLS / "pfb-verify/references/acceptance-check.md").read_text("utf-8")
        ours, theirs = (text.split("```")[1] for text in (self.loop, check))
        self.assertEqual(prose(ours), prose(theirs))

    def test_the_rounds_end(self) -> None:
        """The script refuses the review after the last one the text allows."""
        script = (ROOT / "plugins/pfb-sdld/scripts/pfb_run.py").read_text("utf-8")
        self.assertIn("\nMAX_REVIEWS = 3\n", script)
        self.assertIn("**A run makes at most three reviews**", self.section(1))
        self.assertIn("this was the third review", self.section(2))
        self.assertIn("with the reason `findings`", self.section(2))
        self.assertIn("except one whose title is that of a finding", self.section(2))

    def test_a_review_is_allowed_before_it_starts(self) -> None:
        """The script refuses the result of a fourth, which is already paid for."""
        review = self.section(2)
        self.assertLess(
            review.index("`can-review <run>`"), review.index("Invoke the skill")
        )
        self.assertIn("On 4, start no review", review)

    def test_a_local_run_that_stops_creates_no_issue(self) -> None:
        self.assertIn("creates no issue, even at a hard stop", self.section(6))
        stops = prose(self.autonomous.split("\n## 4. ")[1].split("\n## ")[0])
        self.assertIn("except in `pfb-review-local-fix`, which creates none", stops)

    def test_the_unforeseen_is_a_decision_within_the_function(self) -> None:
        decisions = prose(self.autonomous.split("\n## 3. ")[1].split("\n## ")[0])
        self.assertIn("does not stop the run by itself", decisions)
        self.assertIn("within the function the request is about", decisions)
        self.assertIn("any of these, foreseen or not", decisions)

    def test_a_new_implementer_knows_the_earlier_rounds(self) -> None:
        """It could undo a fix it was not told of; the reviewer must not know why."""
        self.assertIn("the run's saved `implement` and `fix` results", self.section(3))
        self.assertIn("Leave out why a finding was disputed", self.section(2))

    def test_a_stop_of_the_implementer_keeps_its_reason(self) -> None:
        """It leaves its changes uncommitted: the checkout is not clean."""
        fix = self.section(3)
        self.assertLess(
            fix.index("When it reports a hard stop"),
            fix.index("`git status --porcelain` prints nothing"),
        )
        self.assertIn("the run stops for the reason it gives", fix)
        implementer = ROOT / "plugins/pfb-sdld/agents/implementer.md"
        for path in (implementer, self.folder / "references/run-results.md"):
            with self.subTest(path=path.name):
                self.assertIn("not finished", prose(path.read_text(encoding="utf-8")))

    def test_the_fixes_are_checked_for_sensitive_files(self) -> None:
        """An instruction alone does not keep the implementer from editing one."""
        fix = self.section(3)
        self.assertIn("`sensitive --base <commit>`", fix)
        self.assertIn("with the reason `sensitive`", fix)
        self.assertLess(fix.index("`sensitive --base"), fix.index("Save the result"))

    def test_the_reviewer_can_check_an_earlier_fix(self) -> None:
        """A title alone does not say where to look, nor what must not happen."""
        given = self.section(2).split("the findings of the run so far")[1]
        given = given.split("Leave out why")[0]
        for field in ("title", "class", "`where`", "`scenario`", "`expected`"):
            with self.subTest(field=field):
                self.assertIn(field, given)

    def test_a_missing_review_is_not_a_clean_one(self) -> None:
        self.assertIn('never read a missing one as "nothing found"', self.section(1))
        self.assertIn("only a list that it gives as empty", self.section(2))

    def test_the_cost_is_compared_after_each_step(self) -> None:
        for number in (2, 3):
            with self.subTest(section=number):
                self.assertIn(
                    "Save the result, then compare the cost with the limit",
                    self.section(number),
                )

    def test_an_older_problem_becomes_an_issue_nobody_vouched_for(self) -> None:
        creating = [
            command
            for command in shell_commands(self.loop)
            if command.startswith("gh issue create ")
        ]
        self.assertEqual(len(creating), 1)
        self.assertEqual(re.findall(r"--label (\S+)", creating[0]), ["ai/authored"])
        self.assertNotIn("--milestone", creating[0])
        self.assertIn(
            "do not add `ai/ready`, `ai/assisted` or a milestone", self.section(6)
        )

    def test_a_vulnerability_stays_off_github(self) -> None:
        self.assertIn("Nothing of it goes on GitHub", self.section(4))
        self.assertIn("except a suspected vulnerability (§4)", self.section(6))
        report = self.text.split("## Step 3:")[1]
        self.assertLess(
            report.index("to be read before the branch is pushed"), report.index("Then say what")
        )

    def test_the_publication_knows_the_review(self) -> None:
        """Older problems need no push, but a declined one files nothing."""
        publication = self.autonomous.split("\n## 5. ")[1].split("\n## ")[0]
        self.assertLess(
            publication.index("git push -u"), publication.index("File the older problems")
        )
        text = prose(publication)
        self.assertIn("but not when the user declines it", text)
        self.assertIn("`--label review/agent` only if the run's review is clean", text)
        for name in ("Review", "Left for a person"):
            self.assertIn(f"- **{name}**", text)
        stops = prose(self.autonomous.split("\n## 4. ")[1].split("\n## ")[0])
        self.assertLess(
            stops.index("create the issues for the older problems"),
            stops.index("Write the stop comment"),
        )

    def test_no_command_prompts(self) -> None:
        """An ask rule would stop a run that nobody watches."""
        permissions = json.loads(BASE_PATH.read_text(encoding="utf-8"))["permissions"]
        values = {
            "<base commit>": "7cc4c52",
            "<path>": "src/cities.py",
            "<keyword>": "city",
            "<commit reviewed first>": "7cc4c52",
        }
        commands = shell_commands(self.loop) + shell_commands(
            self.skill.read_text(encoding="utf-8")
        )
        self.assertGreater(len(commands), 20)
        for command in commands:
            with self.subTest(command=command):
                for name, value in values.items():
                    command = command.replace(name, value)
                filled = fill(command)
                self.assertNotRegex(filled, r"<[a-zA-Z ]+>", "unknown placeholder")
                self.assertIn(decide(permissions, filled), ("allow", "unlisted"))


class OrchestratorTest(unittest.TestCase):
    """/pfb-run chains the steps, and does the work of none of them."""

    skill = SKILLS / "pfb-run" / "SKILL.md"
    text = prose(skill.read_text(encoding="utf-8"))

    def test_only_a_person_starts_it(self) -> None:
        fields = front_matter(self.skill)
        self.assertEqual(fields["disable-model-invocation"], "true")
        self.assertIn("[--limit <usd>|none]", fields["argument-hint"])
        self.assertNotIn("--auto", fields["argument-hint"])

    def test_the_skill_runs_the_script_it_approves(self) -> None:
        script = 'python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/pfb_run.py"'
        self.assertEqual(front_matter(self.skill)["allowed-tools"], f"Bash({script} *)")
        text = self.skill.read_text(encoding="utf-8")
        self.assertIn(f'\n{script} <command> --data "${{CLAUDE_PLUGIN_DATA}}"\n', text)
        self.assertIn("`start --skill pfb-run --source ", self.text)

    def test_the_steps_are_in_order(self) -> None:
        steps = re.findall(r"(?m)^## Step \d: (.+)$", self.skill.read_text("utf-8"))
        self.assertEqual(
            steps,
            ["Start gate", "Implementation", "Review loop", "Acceptance check"]
            + ["Publication"],
        )

    def test_the_cost_is_compared_and_the_step_announced(self) -> None:
        between = self.text.split("**Between two steps**")[1].split("## Step 1:")[0]
        order = [between.index(t) for t in ("save the result", "`cost <run>`", "tell the")]
        self.assertEqual(order, sorted(order))
        self.assertIn("start no other step", between)

    def test_it_judges_and_changes_nothing(self) -> None:
        self.assertIn("**Do not change the code yourself**", self.text)
        self.assertIn("do not overrule the result of a step", self.text)
        self.assertIn("**A missing result is a hard stop**, never a success", self.text)

    def test_the_implementer_alone_reads_the_text_of_the_issue(self) -> None:
        """The gate's own command would print it to the coordinator."""
        gate = self.text.split("## Step 1:")[1].split("## Step 2:")[0]
        self.assertIn("in place of step 4 of `references/github-input.md`", gate)
        commands = [
            command
            for command in shell_commands(self.skill.read_text(encoding="utf-8"))
            if command.startswith("gh issue view ")
        ]
        self.assertEqual(len(commands), 1)
        self.assertIn("--json labels,closedByPullRequestsReferences ", commands[0])
        self.assertNotRegex(commands[0], r"\b(?:title|body|comments)\b")
        path = ROOT / "plugins/pfb-sdld/agents/implementer.md"
        agent = prose(path.read_text(encoding="utf-8"))
        issue = agent.split("**For an issue**")[1].split("**For a specification**")[0]
        self.assertIn("read it yourself, with steps 1, 2, 4 and 5", issue)

    def test_the_user_sees_the_brief_before_the_code(self) -> None:
        """What an agent prints stays in its own transcript."""
        self.assertIn("`branch <run> <branch> --brief <file>`", self.text)
        path = ROOT / "plugins/pfb-sdld/agents/implementer.md"
        agent = prose(path.read_text(encoding="utf-8"))
        self.assertIn("**For an issue**, work in two turns", agent)
        self.assertIn("create the branch, and change nothing else", agent)

    def test_a_new_implementer_keeps_the_decisions(self) -> None:
        """They are saved with its result only, and count for the whole run."""
        step = self.text.split("## Step 2:")[1].split("## Step 3:")[0]
        self.assertIn("returns the decisions it made so far", step)
        self.assertIn("the brief and these decisions, word for word", step)
        self.assertIn("how many are left out of three", step)
        path = ROOT / "plugins/pfb-sdld/agents/implementer.md"
        agent = prose(path.read_text(encoding="utf-8"))
        self.assertIn("each decision you made so far, in the form of", agent)
        self.assertIn("your result repeats every decision made so far", agent)

    def test_a_sensitive_file_stops_the_run_before_the_reviews(self) -> None:
        step = prose(self.text.split("## Step 2:")[1].split("## Step 3:")[0])
        self.assertIn("`sensitive --base <base>`", step)
        self.assertIn("with the reason `sensitive`", step)

    def test_the_implementer_leaves_the_script_to_the_coordinator(self) -> None:
        """A result saved twice, with a decision reworded, counts it twice."""
        path = ROOT / "plugins/pfb-sdld/agents/implementer.md"
        text = prose(path.read_text(encoding="utf-8"))
        issue, rest = text.split("**For an issue**")[1].split(
            "**For a specification**"
        )
        self.assertIn("Run no command of the run script", issue)
        self.assertIn("Use no other command of the script", rest)

    def test_a_failed_criterion_goes_back_to_the_loop(self) -> None:
        check = self.text.split("## Step 4:")[1].split("## Step 5:")[0]
        self.assertIn("go to §5 of `references/review-loop.md`", check)
        loop = (self.skill.parent / "references/review-loop.md").read_text("utf-8")
        after = prose(loop.split("\n## 5. ")[1].split("\n## ")[0])
        self.assertIn("run `can-review <run>`", after)
        self.assertIn("Do not bring back a criterion the implementer disputed", after)

    def test_evidence_of_a_vulnerability_is_not_published(self) -> None:
        """The evidence of a check is published without approval."""
        folder = self.skill.parent / "references"
        check = prose((folder / "acceptance-check.md").read_text("utf-8"))
        self.assertIn("`vulnerability` is `true` when what you saw", check)
        marker = "starts with `Suspected vulnerability:`"
        self.assertIn(marker, check)
        # Every agent can write in "open", and only this start holds an entry back.
        results = prose((folder / "run-results.md").read_text("utf-8"))
        self.assertIn(marker, results)
        for name in ("implementer", "reviewer"):
            with self.subTest(agent=name):
                agent = ROOT / f"plugins/pfb-sdld/agents/{name}.md"
                self.assertIn(marker, prose(agent.read_text("utf-8")))
        loop = prose((folder / "review-loop.md").read_text("utf-8"))
        self.assertIn(marker, loop)
        self.assertIn("expected, and its own `vulnerability`", loop)
        publication = prose((folder / "autonomous.md").read_text("utf-8"))
        self.assertIn(
            "Leave out of the table each criterion whose `vulnerability` is `true`",
            publication,
        )

    def test_a_correction_of_the_user_is_not_lost(self) -> None:
        """The implementer may have no other reason to be continued."""
        text = self.skill.read_text(encoding="utf-8")
        rule = prose(text.split("**If the user writes")[1].split("\n## ")[0])
        self.assertIn("run `can-review <run>` first", rule)
        self.assertIn("review the new commit (§2), then make Step 4 again", rule)
        # A correction is no finding: the result alone does not show it was made.
        self.assertIn("names the commit that makes it", rule)
        self.assertIn("with the reason `no-result`", rule)
        publication = prose(text.split("## Step 5:")[1].split("\n## ")[0])
        self.assertIn("only when no correction of the user is waiting", publication)
        path = ROOT / "plugins/pfb-sdld/agents/implementer.md"
        agent = prose(path.read_text("utf-8"))
        self.assertIn("a correction of the user", agent)
        self.assertIn("name the commit that makes it", agent)

    def test_the_agents_can_write_in_their_folder(self) -> None:
        """Claude Code can refuse a file under ~/.claude, where TMPDIR can be."""
        folder = self.skill.parent / "references"
        for name, text in (
            ("SKILL.md", self.text.split("## Step 2:")[1].split("## Step 3:")[0]),
            ("review-loop.md", (folder / "review-loop.md").read_text("utf-8")),
            ("acceptance-check.md", (folder / "acceptance-check.md").read_text("utf-8")),
        ):
            with self.subTest(file=name):
                self.assertRegex(
                    prose(text),
                    r"in the session's scratch directory, or else in a temporary one "
                    r"outside `~/\.claude`",
                )

    def test_a_run_the_user_ends_leaves_no_agent_at_work(self) -> None:
        """It would go on committing, and spending, once the issue looks free."""
        rules = (self.skill.parent / "references/autonomous.md").read_text("utf-8")
        work = prose(rules.split("\n## 2. ")[1].split("\n## ")[0])
        ending = work.split("**If the user ends the run**")[1]
        self.assertLess(
            ending.index("stop the agent"), ending.index("remove `ai/in-progress`")
        )
        self.assertIn("**If the user ends the run**", self.text)

    def test_the_user_is_warned_before_the_push(self) -> None:
        """The pull request does not mention a suspected vulnerability."""
        text = self.skill.read_text(encoding="utf-8")
        publication = prose(text.split("## Step 5:")[1].split("\n## ")[0])
        self.assertIn("**Before the push**", publication)
        self.assertIn("the branch should not be pushed yet", publication)

    def test_a_branch_with_a_vulnerability_is_not_pushed_by_the_run(self) -> None:
        """Only opt-in settings make the push ask: a warning alone stops nothing."""
        text = self.skill.read_text(encoding="utf-8")
        publication = prose(text.split("## Step 5:")[1].split("\n## ")[0])
        self.assertIn("Then do not run the push", publication)
        self.assertNotIn("Do not wait for an answer", publication)

    def test_a_specification_has_every_criterion_checked(self) -> None:
        """One that no task names would be neither checked nor reported."""
        check = self.text.split("## Step 4:")[1].split("## Step 5:")[0]
        self.assertIn("every one of its `requirements.md`", check)
        self.assertIn("not even one that no task of `tasks.md` names", check)

    def test_the_agents_know_who_starts_them(self) -> None:
        for name in ("implementer", "reviewer", "verifier"):
            with self.subTest(agent=name):
                fields = front_matter(ROOT / f"plugins/pfb-sdld/agents/{name}.md")
                self.assertIn("/pfb-run", fields["description"])

    def test_no_command_prompts(self) -> None:
        permissions = json.loads(BASE_PATH.read_text(encoding="utf-8"))["permissions"]
        commands = shell_commands(self.skill.read_text(encoding="utf-8"))
        self.assertGreater(len(commands), 3)
        for command in map(fill, commands):
            with self.subTest(command=command):
                self.assertNotRegex(command, r"<[a-zA-Z ]+>", "unknown placeholder")
                self.assertIn(decide(permissions, command), ("allow", "unlisted"))


def load_tests(
    loader: unittest.TestLoader, tests: unittest.TestSuite, pattern: str | None
) -> unittest.TestSuite:
    """Add this module's doctests to unittest discovery."""
    tests.addTests(doctest.DocTestSuite())
    return tests


if __name__ == "__main__":
    unittest.main()
