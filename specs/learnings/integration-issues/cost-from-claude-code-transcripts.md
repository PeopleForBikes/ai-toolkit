---
title: Traps when measuring a session's cost from Claude Code transcripts
date: 2026-12-23
updated: 2026-12-23
category: integration-issues
status: active
tags: [claude-code, transcripts, cost, tokens, pricing, jsonl]
modules:
  - plugins/pfb-sdld/scripts/pfb_run.py
  - scripts/test_pfb_run.py
spec: specs/0003-software-factory
related:
  - specs/0003-software-factory/findings.md
superseded_by:
---

# Traps when measuring a session's cost from Claude Code transcripts

## Context

`pfb_run.py` computes what a run cost from the transcripts Claude Code keeps
under `~/.claude/projects/`, and applies a limit to it. Their format is not
documented. What follows was read in transcripts of Claude Code 2.1.346 to
2.1.353, and can change.

## Symptom

Most of these give a wrong figure without an error.

## What Did Not Work

- Adding up the `usage` of every assistant record.
- Counting `user` records as the user's messages.
- One price per model, and treating calls in fast mode or with a web search as
  special cases without a price: four rounds of review kept finding gaps. Giving
  them their price removed the cases.

## Root Cause

Line numbers are those of `plugins/pfb-sdld/scripts/pfb_run.py`.

| Trap                                                                                                        | What the script does                            |
| :---------------------------------------------------------------------------------------------------------- | :---------------------------------------------- |
| An API call has one record per part of its answer, each with the full usage; a forked session copies others | Counts each message ID once (`:1115`)           |
| Agents have transcripts of their own, under `<session>/subagents/`                                          | Reads them too (`:927`)                         |
| A message typed while the agent works is an `attachment`, not a `user` record                               | Looks at `origin` in both (`:938`)              |
| With `claude -p`, the command has no `origin`                                                               | Finds it by its `<command-name>` (`:960`)       |
| Claude Code's own error messages have the model `<synthetic>`                                               | Leaves them out (`:1001`)                       |
| The WebSearch tool searches in a call that is not recorded                                                  | Reads `toolUseResult.searchCount` (`:1046`)     |
| `str.splitlines()` also cuts at U+2028, which JSON keeps as it is                                           | Splits at line feeds (`:904`)                   |
| Claude Haiku 5.5 costs five times as much above 100,000 tokens of prompt                                    | Has a second price table (`:217`)               |
| Times saved to the second compare wrongly with times to the millisecond                                     | Drops the fraction before it compares (`:1214`) |

## Solution

- **Unknown means "not available", never zero.** On a record in a form it does
  not know, or a damaged line other than the last, the script raises
  `Unmeasured` instead of skipping it (`:896`, `:995`).
- **Count from the user's command**, not from the moment the tool creates its
  own record: the work before it was up to 60% of a session's cost.
- **Say that the figure can be slightly low.** The tokens of WebSearch's own
  call are not in the transcripts, nor is a little background use of Claude
  Haiku.

## Prevention

- Compare with figures computed another way. The script gave the cost of five
  sessions measured by another script, and of two real sessions in `/usage`, to
  the cent.
- The tests hold a made-up transcript for these forms
  (`scripts/test_pfb_run.py`). Add one when a new form shows up.
- Prices are updated by hand: see `CONTRIBUTING.md`.
