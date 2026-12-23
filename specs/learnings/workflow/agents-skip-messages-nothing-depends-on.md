---
title: Agents skip a message that no later step depends on
date: 2026-12-23
updated: 2026-12-23
category: workflow
status: active
tags: [agents, skills, instructions, prompts, brief, script]
modules:
  - plugins/pfb-sdld/skills/
  - plugins/pfb-sdld/scripts/pfb_run.py
spec: specs/0003-software-factory
related:
  - specs/0003-software-factory/findings.md
superseded_by:
---

# Agents skip a message that no later step depends on

## Context

An autonomous run must tell the user what it is based on and what it may cost,
then show its brief before it changes any code. At first, the instructions only
asked the agent to write these messages.

## Symptom

None of the three real runs that passed the start gate showed the start message.
The one that wrote code never showed its brief: the text went straight into the
saved result and the pull request. The work itself was right, so nothing else
gave it away.

## What Did Not Work

Rewording. Two headless trials on the same issue, each with a new wording, still
showed neither message:

- giving each message its place in the order of the work;
- giving the exact text, and "the brief comes before the branch" in both files.

## Root Cause

Nothing used the message, so leaving it out had no consequence. This is what the
trials suggest, not a documented behavior.

## Solution

Make the message the output of a command the next step needs:

- `start` creates the run, whose ID every later command takes, and prints the
  start message (`plugins/pfb-sdld/scripts/pfb_run.py:1475`);
- `branch` refuses an issue without its brief, and prints it (`:1554`);
- `save` refuses finished work in a run without a recorded branch (`:1596`), so
  `branch` cannot be skipped either.

A third trial showed both messages, the brief before the first change to a file.

Two limits:

- The user reads the messages in the output of commands. **When a subagent runs
  the command, the user does not see it**, so with `pfb-run` the coordinator
  records the brief (`plugins/pfb-sdld/skills/pfb-run/SKILL.md:123`).
- Nothing forces the agent to record the branch before it edits a file: only the
  instructions ask for it.

## Prevention

- For each thing a skill must not skip, name the later step that fails without
  it. If there is none, move it into a script or a check.
- Read the transcript of a trial for the messages, not only for the result.
