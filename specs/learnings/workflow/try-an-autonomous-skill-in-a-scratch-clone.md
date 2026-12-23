---
title: Try an autonomous skill in a scratch clone, on planted errors
date: 2026-12-23
updated: 2026-12-23
category: workflow
status: active
tags: [skills, testing, headless, planted-errors, mutation, claude-code]
modules:
  - plugins/pfb-sdld/skills/
  - plugins/pfb-sdld/agents/
  - scripts/test_skill_references.py
  - scripts/test_pfb_run.py
spec: specs/0003-software-factory
related:
  - specs/0003-software-factory/findings.md
  - specs/learnings/workflow/break-the-config-to-test-security-tests.md
  - specs/learnings/integration-issues/background-agents-in-headless-claude-sessions.md
  - specs/learnings/integration-issues/commands-that-prompt-in-unattended-claude-code.md
superseded_by:
---

# Try an autonomous skill in a scratch clone, on planted errors

## Context

`just ci` checks the text of the skills and the run script. It cannot tell
whether an agent follows the text, and a real run writes on GitHub.

## Symptom

Instructions that passed every test and read well still failed in a session:
messages skipped, commands that prompted, a result without a required field.

## What Did Not Work

- Trials alone: `/pfb-review` and `/pfb-spec-review` found cases no trial had
  met, most of them about pull requests from forks. Review the text too.

## Root Cause

A skill is a program whose interpreter is an agent. Its text can be checked
without running it, its behavior cannot.

## Solution

From the cheapest to the most expensive:

1. **Break the script and the instructions on purpose**, as
   `break-the-config-to-test-security-tests.md` says. Each broken copy must fail
   a test: 43 copies of the run script did, and 8 of the acceptance check.
2. **Try the refusals first**, headless, in a scratch clone, with every command
   that writes on GitHub denied: a refused run costs $0.34 to $0.57 and shows
   that nothing is left behind.
3. **Plant errors whose answer you know**, in a throwaway repository, then in a
   copy of a real one that cannot push. Useful kinds:
   - an error in a commit whose message says "results unchanged";
   - reference data edited to hide the error;
   - an older error, next to the one of the branch;
   - a service that is missing, or that stops halfway.
4. **Read the transcripts**, not only the result: what the agents were given,
   the order of the messages, the commands refused.
5. **Run it for real, with a person**, and write in `findings.md` what was not
   covered.

Load the plugin of the checkout with `claude --plugin-dir plugins/pfb-sdld`.

## Prevention

- Give a trial a cost limit (`--limit`), and a clone that cannot push.
- Turn each flaw found into a test of the text or, better, a check in the
  script.
- A trial covers one version: say which fixes came after it.
