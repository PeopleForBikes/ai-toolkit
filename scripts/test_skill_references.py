"""Tests for the reference files the pfb-sdld skills share.

A skill is installed and loaded on its own, so a procedure several skills need
is copied into each of them. The copies must not drift apart: a fix to one,
such as the filter that keeps text written outside the team away from the
agent (see SECURITY.md), has to reach all of them.
"""

import doctest
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "plugins" / "pfb-sdld" / "skills"

# Each shared reference, and the skills that must hold an identical copy of it
# and mention it in their SKILL.md.
SHARED_REFERENCES = {
    "references/github-input.md": (
        "pfb-implement",
        "pfb-issue",
        "pfb-review",
        "pfb-spike",
        "pfb-spec-new",
    ),
    "references/github-output.md": (
        "pfb-implement",
        "pfb-issue",
        "pfb-review",
        "pfb-spec-implement",
    ),
    "references/readiness.md": ("pfb-implement", "pfb-issue"),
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



def load_tests(
    loader: unittest.TestLoader, tests: unittest.TestSuite, pattern: str | None
) -> unittest.TestSuite:
    """Add this module's doctests to unittest discovery."""
    tests.addTests(doctest.DocTestSuite())
    return tests


if __name__ == "__main__":
    unittest.main()
