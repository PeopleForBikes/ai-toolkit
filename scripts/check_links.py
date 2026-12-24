#!/usr/bin/env python3
"""Check the relative links between the Markdown files of the repository.

Every relative link must lead to a file or a folder of the repository, and its
``#anchor`` to a heading of that file. Links to other sites are not checked.

Specifications (``specs/NNNN-…``) are frozen once implemented, so the links they
hold are not checked, since nobody may fix them. Neither are those of the skills'
templates (``assets/``), which are filled in and read in other projects.

Usage::

    python3 scripts/check_links.py
"""

import doctest
import posixpath
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent

# Frozen specifications, and the templates of the skills.
SKIPPED = re.compile(r"(^|/)specs/\d{4}-|^plugins/[^/]+/skills/[^/]+/assets/")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.DOTALL)
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.*?)(?:\s+#+)?\s*$", re.MULTILINE)
INLINE_LINK = re.compile(r"\]\(\s*(?:<([^>\n]*)>|([^)\s]+))(?:\s+[^)]*)?\)")
DEFINITION = re.compile(r"^ {0,3}\[[^\]\n]+\]:\s*(?:<([^>\n]*)>|(\S+))", re.MULTILINE)
SCHEME = re.compile(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)")


def without_fences(text: str) -> str:
    """
    Remove the fenced code blocks of a Markdown text.

    Parameters
    ----------
    text : str
        The Markdown text.

    Returns
    -------
    str
        The text, with an empty line in place of each line of a block.

    Examples
    --------
    >>> without_fences("a\\n```md\\n# not a heading\\n```\\nb")
    'a\\n\\n\\n\\nb'
    """
    lines = []
    fence = ""
    for line in text.split("\n"):
        match = FENCE.match(line)
        if fence:
            if match and match[1].startswith(fence) and not match[2].strip():
                fence = ""
            lines.append("")
        elif match and not (match[1][0] == "`" and "`" in match[2]):
            fence = match[1]
            lines.append("")
        else:
            lines.append(line)
    return "\n".join(lines)


def links(text: str) -> list[str]:
    """
    Return the targets of the relative links of a Markdown text.

    Parameters
    ----------
    text : str
        The Markdown text.

    Returns
    -------
    list[str]
        The target of each link outside code, as written.

    Examples
    --------
    >>> links("[a](b.md#c) `[d](e.md)` [f](https://nono.sh) [g](#h)")
    ['b.md#c', '#h']
    >>> links("[a]: <b c.md>")
    ['b c.md']
    """
    prose = CODE_SPAN.sub("`code`", COMMENT.sub("", without_fences(text)))
    found = INLINE_LINK.findall(prose) + DEFINITION.findall(prose)
    targets = [bracketed or plain for bracketed, plain in found]
    return [target for target in targets if target and not SCHEME.match(target)]


def anchors(text: str) -> set[str]:
    """
    Return the anchors GitHub gives to the headings of a Markdown text.

    Parameters
    ----------
    text : str
        The Markdown text.

    Returns
    -------
    set[str]
        One anchor per heading; repeated headings are numbered.

    Examples
    --------
    >>> sorted(anchors("# The `pfb-run` skill\\n## It's [new](a.md)\\n## It's new"))
    ['its-new', 'its-new-1', 'the-pfb-run-skill']
    """
    found: set[str] = set()
    for heading in HEADING.findall(COMMENT.sub("", without_fences(text))):
        title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)
        base = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        anchor, number = base, 0
        while anchor in found:
            number += 1
            anchor = f"{base}-{number}"
        found.add(anchor)
    return found


def repository_files(root: Path) -> list[str]:
    """
    Return the files of a repository, new ones included, ignored ones left out.

    Parameters
    ----------
    root : Path
        The root of the repository.

    Returns
    -------
    list[str]
        The path of each file that exists, from the root.
    """
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split("\0")
    return sorted({path for path in listed if path and (root / path).exists()})


def broken_links(root: Path, files: list[str]) -> list[str]:
    """
    Return the relative links that lead nowhere.

    Parameters
    ----------
    root : Path
        The root of the repository.
    files : list[str]
        The paths of its files, from the root.

    Returns
    -------
    list[str]
        One message per broken link: the file, the link and the reason.
    """
    # Compared as text, so that a wrong case fails on macOS too.
    known = set(files) | {"."}
    for path in files:
        while path := posixpath.dirname(path):
            known.add(path)
    headings: dict[str, set[str]] = {}
    problems = []
    for source in files:
        if not source.endswith(".md") or SKIPPED.search(source):
            continue
        if (root / source).is_symlink():
            continue
        for link in links((root / source).read_text(encoding="utf-8")):
            path, _, anchor = link.partition("#")
            path = unquote(path)
            target = source
            if path:
                target = posixpath.normpath(
                    posixpath.join(posixpath.dirname(source), path)
                )
            if target not in known:
                problems.append(f"{source}: {link}: no such file")
                continue
            if not anchor or not target.endswith(".md"):
                continue
            if target not in headings:
                text = (root / target).read_text(encoding="utf-8")
                headings[target] = anchors(text)
            if unquote(anchor) not in headings[target]:
                problems.append(f"{source}: {link}: no such heading")
    return problems


def main() -> int:
    """
    Check the links of this repository.

    Returns
    -------
    int
        The exit status: 1 when a link is broken.
    """
    problems = broken_links(ROOT, repository_files(ROOT))
    for problem in problems:
        print(problem, file=sys.stderr)
    if not problems:
        print("All the relative links lead somewhere.")
    return 1 if problems else 0


class BrokenLinksTest(unittest.TestCase):
    """Links between the files of a small repository."""

    def check(self, files: dict[str, str]) -> list[str]:
        """Write the files in a new folder and return their broken links."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name, text in files.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(text, encoding="utf-8")
            return broken_links(root, sorted(files))

    def test_good_links(self) -> None:
        """Files, folders and headings, from another folder too."""
        text = "# Top\n[a](../b.md#one-two) [b](..) [c](#top) [d](../b.md)\n"
        self.assertEqual(self.check({"docs/a.md": text, "b.md": "## One two\n"}), [])

    def test_missing_file(self) -> None:
        """A link to a file that does not exist, or with another case."""
        found = self.check({"a.md": "[a](c.md) [b](B.md)\n", "b.md": ""})
        self.assertEqual(
            found, ["a.md: c.md: no such file", "a.md: B.md: no such file"]
        )

    def test_missing_heading(self) -> None:
        """An anchor that no heading has, a heading in a code block included."""
        found = self.check({"a.md": "[a](b.md#x)\n", "b.md": "```md\n# x\n```\n"})
        self.assertEqual(found, ["a.md: b.md#x: no such heading"])

    def test_outside_the_repository(self) -> None:
        """A link that leaves the repository is broken on GitHub."""
        found = self.check({"a.md": "[a](../b.md)\n"})
        self.assertEqual(found, ["a.md: ../b.md: no such file"])

    def test_reference_definition(self) -> None:
        """The target of a reference link is checked too."""
        found = self.check({"a.md": "[a][b]\n\n[b]: c.md\n"})
        self.assertEqual(found, ["a.md: c.md: no such file"])

    def test_templates(self) -> None:
        """The placeholders of a skill's templates are not links."""
        name = "plugins/a/skills/b/assets/c.md"
        self.assertEqual(self.check({name: "[a]([sentence])\n"}), [])

    def test_frozen_specifications(self) -> None:
        """Specifications are left out; learnings are not."""
        found = self.check(
            {"specs/0001-a/design.md": "[a](b.md)", "specs/learnings/c.md": "[a](b.md)"}
        )
        self.assertEqual(found, ["specs/learnings/c.md: b.md: no such file"])


def load_tests(
    loader: unittest.TestLoader, tests: unittest.TestSuite, pattern: str | None
) -> unittest.TestSuite:
    """Add this module's doctests to unittest discovery."""
    tests.addTests(doctest.DocTestSuite())
    return tests


if __name__ == "__main__":
    sys.exit(main())
