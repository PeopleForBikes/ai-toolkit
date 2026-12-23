---
title: Commands that make an unattended Claude Code session wait for a person
date: 2026-12-23
updated: 2026-12-23
category: integration-issues
status: active
tags: [claude-code, permissions, prompts, unattended, git, gh]
modules:
  - claude/settings/base.json
  - plugins/pfb-sdld/skills/pfb-implement/references/autonomous.md
  - scripts/test_skill_references.py
spec: specs/0003-software-factory
related:
  - specs/0003-software-factory/findings.md
  - specs/learnings/integration-issues/skill-allowed-tools-ends-at-next-message.md
  - specs/learnings/workflow/try-an-autonomous-skill-in-a-scratch-clone.md
superseded_by:
---

# Commands that make an unattended Claude Code session wait for a person

## Context

The autonomous skills of `pfb-sdld` work without a person until the push. They
run with the shared rules of `claude/settings/base.json`, usually in a session
that skips permission prompts.

## Symptom

Sessions stopped to ask about commands that only read, or that the settings
allow. One run finished its work in 3 minutes, then waited for over an hour on
its own commit.

| Command                                                   | What asks                      |
| :-------------------------------------------------------- | :----------------------------- |
| `git merge-base …`                                        | `Bash(git merge*)`             |
| `gh api repos/…/issues/$n`, in a loop                     | `Bash(gh api *$*)`             |
| `git diff --stat origin/main...origin/$B`                 | `Bash(git diff *$*)`           |
| `gh pr view …`, then a subshell that reads `.env`         | `Bash(gh *.env*)`              |
| `git add a.py && git commit -F - <<'EOF'` and the message | `Bash(git add * -*)`           |
| `rm -f "$L"/*.status`                                     | Claude Code itself, not a rule |

## What Did Not Work

- Skipping permission prompts: ask rules prompt in that mode too, and so does
  Claude Code's own check of `rm` with a variable in the path.
- Checking only the commands the instructions give: agents also make up their
  own, such as `git merge-base`.

## Root Cause

- A rule that ends with `*` right after a word catches every command that starts
  with it: `git merge*` also matches `git merge-base`.
- When Claude Code cannot split a command (a subshell, a heredoc), it seems to
  match a rule against the whole text, so a rule about `git add` options sees
  the `-F` of the `git commit` that follows. This is deduced from transcripts,
  not documented.

## Solution

Tell the agent how to write its commands (`autonomous.md` §2, "Write commands
that do not prompt"):

- one call per `git` or `gh` command, written in full: no `&&`, variable, loop,
  subshell or heredoc;
- commit in three calls: write the message to a file, `git add <files>`,
  `git commit -F <file>`;
- `git log --oneline -1 <base>..<commit>` instead of `git merge-base`: it prints
  nothing when the base holds the commit;
- no `rm` with a shell variable in the path: overwrite, or use a new folder.

The rules stay as they are: narrowing `git merge*` would widen a permission.

In the default permission mode, reading a plugin's own files outside the project
can prompt as well. It was seen with `--plugin-dir`, and not checked for an
installed plugin.

## Prevention

- `test_no_command_prompts_but_the_push`
  (`scripts/test_skill_references.py:473`) takes the commands out of the
  instructions and passes them to `decide`
  (`scripts/test_claude_settings.py:283`), which orders the rules as Claude Code
  does. Do the same for a new skill that works alone.
- It cannot see a command an agent makes up, nor Claude Code's own checks. Read
  the transcript of a first real run for prompts.
