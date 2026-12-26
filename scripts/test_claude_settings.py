"""Tests for the permission rules of the shared Claude Code settings.

Each test runs commands an agent writes against claude/settings/base.json and
checks which rule decides them: the commands the pfb-sdld skills run on every
change must not prompt, and the risky forms of the same commands must still
ask. Loosening a rule must change this file too, so the change is reviewed as
security-sensitive (see docs/content/claude-settings/security.md).

The matcher models Claude Code's wildcard rules, as its permissions
documentation states them, on one simple command as the agent writes it: ``*``
matches any text, including spaces; a trailing ``:*`` means the same as a
trailing `` *``; a trailing `` *`` also matches the bare command when it is the
rule's only wildcard; everything else matches literally; and a deny rule wins
over an ask rule, which wins over an allow rule. It does not model how Claude
Code splits compound commands or skips leading variable assignments.
"""

import doctest
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_PATH = ROOT / "claude" / "settings" / "base.json"

# The commands the skills run, with the placeholders filled in: none prompts.
ALLOWED = [
    "git fetch origin",
    "git remote get-url origin",
    "git switch -c fix-city-case origin/main",
    "git switch -c fix-city-case --no-track origin/main",
    "git switch fix-city-case",
    "git add src/city.py tests/test_city.py",
    'git add "$file"',
    "git add $FILES",
    "git commit -q -F -",
    'git commit -m "Fix the city case"',
    "git rebase origin/main",
    "git rebase --onto fix-city-case origin/main speed-limits",
    "git mv specs/0004-speed-limits specs/0004-speed-limits-yanked",
    "gh pr create --draft --base main --head fix-city-case"
    ' --title "Fix the city case" --body-file /tmp/pr.md',
    "gh pr create --draft --base main --head fix-city-case"
    ' --title "docs: fix the city case" --body-file /tmp/pr.md',
    "gh pr edit 12 --body-file /tmp/pr.md",
    "gh pr edit 12 --base main",
    "gh pr comment 12 --body-file /tmp/review.md",
    'gh issue create --title "Speed limits in km/h" --body-file /tmp/issue.md',
    "gh issue edit 12 --add-label kind/bug",
    "gh issue comment 12 --body-file /tmp/comment.md",
    "gh label list --limit 200 --json name --jq '.[].name'",
    "gh issue edit 12 --add-label ai/in-progress",
    "gh issue edit 12 --add-label ai/in-progress --remove-label ai/needs-spec",
    "gh issue edit 12 --add-label ai/in-progress"
    " --remove-label ai/needs-spec,ai/needs-human",
    "gh issue edit 12 --add-label ai/needs-spec --remove-label ai/ready,ai/needs-human",
    "gh issue edit 12 --remove-label ai/in-progress",
    "gh issue edit 12 --remove-label ai/in-progress,ai/needs-human",
    "gh issue edit 12 --add-label ai/ready --remove-label ai/needs-spec,ai/needs-human",
    "gh api repos/PeopleForBikes/ai-toolkit/issues/12 --jq '[.labels[].name]'",
    "gh issue view 12 --repo PeopleForBikes/ai-toolkit"
    " --json labels,closedByPullRequestsReferences"
    " --jq '{labels: [.labels[].name],"
    " linked_prs: [.closedByPullRequestsReferences[] | {number, url}]}'",
    "gh issue edit 12 --add-label ai/needs-human"
    " --remove-label ai/ready,ai/in-progress",
    "gh issue edit 12 --add-label ai/needs-spec --remove-label ai/ready",
    "gh pr edit 12 --add-label review/agent",
    "gh pr edit 12 --remove-label review/agent",
    'gh issue create --title "Speed limits" --body-file /tmp/issue.md'
    " --label ai/assisted --label ai/ready",
    "gh pr create --draft --base main --head fix-city-case"
    ' --title "Fix the city case" --body-file /tmp/pr.md'
    " --label ai/authored --label ai/assumptions",
    "gh api repos/PeopleForBikes/ai-toolkit/issues/27 --jq '{author: .user.login}'",
    "gh api --paginate repos/PeopleForBikes/ai-toolkit/pulls/12/comments --jq '.'",
    "gh api repos/PeopleForBikes/ai-toolkit/milestones --jq '[.[] | {title}]'",
    'gh api "repos/PeopleForBikes/ai-toolkit/contents/README.md?ref=abc123"'
    " --jq .content",
    "gh api 'search/issues?per_page=20&q=repo:PeopleForBikes/ai-toolkit+speed+limit'"
    " --jq '[.items[] | {number, state, url: .html_url}]'",
]

# The forms that can lose work, run a program, skip checks or write to another
# repository: each still prompts, even with --dangerously-skip-permissions.
# Git accepts any unambiguous prefix of a long option (--amen for --amend), and
# gh bundles boolean short flags with the next one (-if for -i -f).
ASKED = [
    "git fetch --upl=evil origin",
    "git fetch --upload-pack=evil origin",
    "git switch --disc main",
    "git switch --forc main",
    "git commit --amen --no-edit",
    'git commit --no-verif -m "Fix"',
    "git rebase --exe 'make test' origin/main",
    "git rebase --strat=ours origin/main",
    "git rebase --inter origin/main",
    "git mv --f README.md CONTRIBUTING.md",
    "git switch --discard-changes main",
    "git switch -f main",
    "git switch --force main",
    "git switch -C fix-city-case origin/main",
    "git switch -c fix-city-case -f",
    "git switch --force-create fix-city-case",
    "git switch -m main",
    "git switch --merge main",
    "git switch --orphan gh-pages",
    "git restore .",
    "git restore --staged src/city.py",
    "git restore --source HEAD~3 src/",
    "git checkout main",
    "git checkout -- src/city.py",
    "git add -f .env",
    "git add . -f",
    'git commit -a -m "Fix"',
    'git commit -am "Fix"',
    'git commit --all -m "Fix"',
    "git commit --amend --no-edit",
    'git commit --no-verify -m "Fix"',
    'git commit -n -m "Fix"',
    "git rebase -i HEAD~3",
    "git rebase --interactive origin/main",
    'git rebase -x "make test" origin/main',
    "git rebase --exec=true origin/main",
    "git rebase -s ours origin/main",
    "git rebase --strategy=ours origin/main",
    'git rebase "-x" "make test" origin/main',
    "git rebase '-x' 'make test' origin/main",
    "git rebase ${X:--x} make origin/main",
    "git rebase $OPTS origin/main",
    "git rebase `printf -- -x` make origin/main",
    "git mv -f README.md CONTRIBUTING.md",
    "git mv README.md CONTRIBUTING.md --force",
    "git push",
    "git push origin fix-city-case",
    "git push -u origin fix-city-case",
    "git push --force origin fix-city-case",
    "git reset --hard origin/main",
    "gh pr create --draft=false --title Fix --body-file /tmp/pr.md",
    "gh pr create --draft --draft=0 --title Fix --body-file /tmp/pr.md",
    "gh pr create --draft --draft=F --title Fix --body-file /tmp/pr.md",
    "gh pr create --draft -fR other/repo",
    "gh pr create --draft -dH someone:main --title Fix --body-file /tmp/pr.md",
    "gh pr create --draft -w",
    "gh pr create -d --title Fix --body-file /tmp/pr.md",
    "gh pr create --title Fix --body-file /tmp/pr.md",
    'gh pr create --title "Drop --draft" --body-file /tmp/pr.md',
    "gh pr create --base main --draft --title Fix --body-file /tmp/pr.md",
    "gh pr create -t Fix -F /tmp/pr.md",
    "gh pr create -B main --draft --title Fix --body-file /tmp/pr.md",
    "gh pr create --fill",
    "gh pr create --draft --repo other/repo --title Fix --body-file /tmp/pr.md",
    "gh pr create -R other/repo --draft --title Fix --body-file /tmp/pr.md",
    "gh pr edit 12 --repo other/repo --body-file /tmp/pr.md",
    "gh pr edit https://github.com/other/repo/pull/12 --body-file /tmp/pr.md",
    "gh pr comment 12 -R other/repo --body-file /tmp/review.md",
    "gh pr comment https://github.com/other/repo/pull/12 --body x",
    "gh pr comment https://github.com:443/other/repo/pull/12 --body x",
    "gh pr comment 12 -wR other/repo",
    "gh pr comment 12 --body-file /tmp/review.md -eR other/repo",
    "gh pr edit HTTPS://GITHUB.COM/other/repo/pull/12 --body x",
    "gh issue edit https://GITHUB.COM/other/repo/issues/12 --add-label kind/bug",
    "gh issue create --title Bug --body-file /tmp/issue.md -eR other/repo",
    "gh issue create -wR other/repo",
    "gh pr comment 12 --delete-last --yes",
    "gh pr comment 12 --edit-last --body-file /tmp/review.md",
    "gh pr comment 12 --body-file .env.production",
    "gh pr comment 12 --body-file .env",
    "gh issue create --title Bug --body-file config/secrets/key.pem",
    "gh issue edit 12 --attach ../.env.local",
    "gh issue create --repo other/repo --title Bug --body-file /tmp/issue.md",
    "gh issue create -R other/repo --title Bug --body-file /tmp/issue.md",
    "gh issue edit 12 --repo other/repo --add-label kind/bug",
    "gh issue edit https://github.com/other/repo/issues/12 --add-label kind/bug",
    "gh issue comment 12 --repo other/repo --body-file /tmp/comment.md",
    "gh issue comment 12 --repo=other/repo --body-file /tmp/comment.md",
    "gh issue comment --repo other/repo 12 --body-file /tmp/comment.md",
    "gh issue comment 12 -R other/repo --body-file /tmp/comment.md",
    "gh issue comment -R other/repo 12 --body-file /tmp/comment.md",
    "gh issue comment 12 -eR other/repo",
    "gh issue comment -wR other/repo 12",
    "gh issue comment https://github.com/other/repo/issues/12 --body x",
    "gh issue comment https://github.com:443/other/repo/issues/12 --body x",
    "gh issue comment HTTPS://GITHUB.COM/other/repo/issues/12 --body x",
    "gh issue comment 12 -e",
    "gh issue comment 12 --editor",
    "gh issue comment 12 -w",
    "gh issue comment 12 --web",
    "gh issue comment 12 --delete-last --yes",
    "gh issue comment 12 --edit-last --body-file /tmp/comment.md",
    "gh issue comment 12 --body-file .env",
    "gh issue comment 12 --body-file .env.production",
    "gh issue comment 12 --body-file config/secrets/key.pem",
    "gh pr merge 12",
    "gh pr ready 12",
    "gh pr review 12 --approve",
    "gh api -X DELETE repos/other/repo/issues/comments/1",
    "gh api repos/other/repo/issues/12 --method PATCH -f state=closed",
    "gh api repos/other/repo/issues -f title=Leak",
    "gh api repos/other/repo/issues -if title=Leak",
    "gh api repos/other/repo/issues '-f' title=Leak",
    'gh api repos/other/repo/issues "-f" title=Leak',
    "gh api repos/other/repo ${U:--XDELETE}",
    "gh api repos/other/repo/issues `printf -- -f` title=Leak",
    "gh api repos/other/repo/issues/12 -iX DELETE",
    "gh api repos/other/repo/issues -F body=@/tmp/file",
    "gh api repos/other/repo/issues --raw-field title=Leak",
    "gh api repos/other/repo/issues --input /tmp/issue.json",
    "gh api graphql -f query='mutation { x }'",
    "gh api -X GET search/issues -f q='repo:org/repo speed'",
]

# Commands no rule lists: they prompt in the default mode and run without
# asking with --dangerously-skip-permissions.
UNLISTED = [
    "gh pr create --dry-run --title Fix --body-file /tmp/pr.md",
    "gh api user",
]

# Risky forms the rules cannot catch, documented in security.md: a bundled
# option whose risky letter is not first, a path after git commit (which commits
# that path's unstaged changes too), an option built by a shell expansion, a
# file read into the commit message, and a draft pull request from another
# fork's branch (asking for "owner:branch" would also catch every title with a
# colon).
KNOWN_GAPS = [
    'git commit -qa -m "Fix"',
    "git rebase -kx make origin/main",
    "git commit -m wip .",
    "git add ${UNSET:--f} .env.local",
    "git commit -F /path/to/any/file",
    "gh pr create --draft --title Fix --body-file /tmp/pr.md --head someone:main",
    "gh pr create --draft --head someone:main --title Fix --body-file /tmp/pr.md",
]


def rule_matches(rule: str, command: str) -> bool:
    """
    Tell whether a ``Bash(...)`` permission rule matches a command.

    Parameters
    ----------
    rule : str
        A permission rule, e.g. ``Bash(git add *)``.
    command : str
        The command as the agent writes it.

    Returns
    -------
    bool
        True when the rule matches the whole command.

    Examples
    --------
    >>> rule_matches("Bash(git add *)", "git add src/a.py")
    True
    >>> rule_matches("Bash(git add * -*)", "git add src/a.py")
    False
    >>> rule_matches("Bash(curl:*)", "curl https://example.com")
    True
    >>> rule_matches("Bash(curl:*)", "curl")
    True
    >>> rule_matches("Bash(git log *)", "git log")
    True
    >>> rule_matches("Bash(git add * -*)", "git add -f")
    False
    >>> rule_matches("Read(//**/.env.*)", "cat .env.local")
    False
    """
    match = re.fullmatch(r"Bash\((.*)\)", rule)
    if match is None:
        return False
    pattern = match.group(1)
    if pattern.endswith(":*"):
        pattern = pattern[:-2] + " *"
    if pattern.endswith(" *") and pattern.count("*") == 1 and command == pattern[:-2]:
        return True
    regex = ".*".join(re.escape(part) for part in pattern.split("*"))
    return re.fullmatch(regex, command, flags=re.DOTALL) is not None


def decide(permissions: dict[str, list[str]], command: str) -> str:
    """
    Decide a command the way Claude Code orders its rules.

    Parameters
    ----------
    permissions : dict[str, list[str]]
        The ``permissions`` object of a settings file.
    command : str
        The command as the agent writes it.

    Returns
    -------
    str
        ``deny``, ``ask`` or ``allow`` for the first level with a matching
        rule, or ``unlisted`` when no rule matches.

    Examples
    --------
    >>> rules = {"allow": ["Bash(git add *)"], "ask": ["Bash(git add -*)"]}
    >>> decide(rules, "git add -f .env")
    'ask'
    >>> decide(rules, "git add a.py")
    'allow'
    >>> decide(rules, "git tag v1")
    'unlisted'
    """
    for level in ("deny", "ask", "allow"):
        if any(rule_matches(rule, command) for rule in permissions.get(level, [])):
            return level
    return "unlisted"


class BaseSettingsTest(unittest.TestCase):
    """Check the shared permission rules against real commands."""

    def setUp(self) -> None:
        """Load the shared permission rules."""
        settings = json.loads(BASE_PATH.read_text(encoding="utf-8"))
        self.permissions = settings["permissions"]

    def assert_decided(self, commands: list[str], expected: str) -> None:
        """Check that every command is decided at the expected level."""
        for command in commands:
            with self.subTest(command=command):
                self.assertEqual(decide(self.permissions, command), expected)

    def test_skill_commands_are_allowed(self) -> None:
        """The commands the skills run on every change do not prompt."""
        self.assert_decided(ALLOWED, "allow")

    def test_risky_forms_ask(self) -> None:
        """The forms that lose work, run programs or leave the repository ask."""
        self.assert_decided(ASKED, "ask")

    def test_unlisted_forms(self) -> None:
        """A pull request dry run and other gh api reads match no rule."""
        self.assert_decided(UNLISTED, "unlisted")

    def test_known_gaps(self) -> None:
        """The gaps security.md documents still run without a prompt."""
        self.assert_decided(KNOWN_GAPS, "allow")

    def test_no_misread_colon_suffix(self) -> None:
        """No rule with another wildcard ends with ":*", the legacy suffix."""
        for level, rules in self.permissions.items():
            for rule in rules:
                with self.subTest(level=level, rule=rule):
                    self.assertFalse(rule.endswith(":*)") and rule.count("*") > 1)

    def test_no_rule_in_two_levels(self) -> None:
        """No rule appears in more than one of allow, ask and deny."""
        levels = ("allow", "ask", "deny")
        for index, lower in enumerate(levels):
            for higher in levels[index + 1 :]:
                both = set(self.permissions[lower]) & set(self.permissions[higher])
                self.assertEqual(both, set(), f"in both {lower} and {higher}")


def load_tests(
    loader: unittest.TestLoader, tests: unittest.TestSuite, pattern: str | None
) -> unittest.TestSuite:
    """Add this module's doctests to unittest discovery."""
    tests.addTests(doctest.DocTestSuite())
    return tests


if __name__ == "__main__":
    unittest.main()
