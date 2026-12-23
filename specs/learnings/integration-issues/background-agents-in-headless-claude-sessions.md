---
title: Headless Claude Code sessions leave background agents after ten minutes
date: 2026-12-23
updated: 2026-12-23
category: integration-issues
status: active
tags: [claude-code, headless, subagents, background, timeout, tmpdir]
modules:
  - plugins/pfb-sdld/agents/
  - plugins/pfb-sdld/skills/pfb-verify/
  - plugins/pfb-sdld/skills/pfb-run/
spec: specs/0003-software-factory
related:
  - specs/0003-software-factory/findings.md
  - specs/learnings/workflow/try-an-autonomous-skill-in-a-scratch-clone.md
superseded_by:
---

# Headless Claude Code sessions leave background agents after ten minutes

## Context

Trying a skill that starts an agent, such as `/pfb-verify`, with `claude -p`.
Seen on 2026-12-22 and 2026-12-23.

## Symptom

- The session ended with "the verifier is running in the background" as its only
  result, after ten minutes and $0.85.
- The benchmark the agent had started went on, and held the database the next
  check needed.
- In another run, the agent could not write in a folder made with `mktemp`.

## What Did Not Work

Making the agent's folder with `mktemp` in the nono sandbox: `TMPDIR` is under
`~/.claude/tmp/` there, Claude Code calls such a file sensitive, and a headless
session cannot answer the prompt. The session's own scratch directory, also
under `~/.claude`, worked in another run.

## Root Cause

- `claude -p` waits ten minutes for background agents after its last turn, then
  ends. A session with a person is called back when the agent reports, however
  long it takes.
- Ending the session does not stop the commands its agents left in the
  background.

## Solution

- For a headless test with a long agent, turn the limit off:

  ```sh
  CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 claude -p "/pfb-sdld:pfb-verify <branch>"
  ```

- Give each agent a folder in the session's scratch directory, or else a
  temporary one outside `~/.claude`
  (`plugins/pfb-sdld/skills/pfb-verify/references/acceptance-check.md:39`).
- Have the agent name its folder in every long command (`:111`, same file), so
  that the coordinator can find and stop what is left (`:57`).

## Prevention

What also holds when a skill coordinates agents, checked in an interactive
session:

- A finished agent can be continued with `SendMessage`. It keeps what it wrote,
  not what it only thought: what a later round needs must be in its report.
- Its commands see the `CLAUDE_CODE_SESSION_ID` of the main session.
- After an agent that did not finish, look for its commands and its worktrees
  before starting another.
