"""Tests for the reference files the pfb-sdld skills share.

A skill is installed and loaded on its own, so a procedure several skills need
is copied into each of them. The copies must not drift apart: a fix to one,
such as the filter that keeps text written outside the team away from the
agent (see SECURITY.md), has to reach all of them.
"""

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


if __name__ == "__main__":
    unittest.main()
