---
title: A skill's allowed-tools ends at the user's next message
date: 2026-12-23
updated: 2026-12-23
category: integration-issues
status: active
tags: [claude-code, skills, allowed-tools, plugin, permissions, plugin-data]
modules:
  - plugins/pfb-sdld/skills/
  - plugins/pfb-sdld/scripts/pfb_run.py
spec: specs/0003-software-factory
related:
  - specs/0003-software-factory/findings.md
  - specs/learnings/integration-issues/commands-that-prompt-in-unattended-claude-code.md
superseded_by:
---

# A skill's allowed-tools ends at the user's next message

## Context

Five `pfb-sdld` skills run one script of the plugin and pre-approve it in their
front matter (`plugins/pfb-sdld/skills/pfb-implement/SKILL.md:15`):

```yaml
allowed-tools: Bash(python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/pfb_run.py" *)
```

## Symptom

In the default permission mode, the script runs without a prompt, then prompts
again later in the same session.

## What Did Not Work

Ending the turn to wait for the user, for example while they run a blocked
`git fetch`: their answer is a new message, which ends the pre-approval.

## Root Cause

The grant lasts for the turn that started the skill. Tested on 2026-12-19 with
Claude Code 2.1.353, in headless sessions, where a command that would prompt is
refused:

| Case                                             | The script |
| :----------------------------------------------- | :--------- |
| Before an agent, and after it reported back      | ran        |
| After a second user message, in the same process | refused    |
| After a second user message, with `--resume`     | refused    |

Claude Code's documentation on skills says the same. Sessions that skip
permission prompts are not affected.

## Solution

When a skill has to wait for the user, wait inside the turn, with the blocking
question tool (`AskUserQuestion`), as check 6 of the start gate does
(`plugins/pfb-sdld/skills/pfb-implement/references/autonomous.md:91`). That the
grant survives such a question was not tested.

## Prevention

- Put what needs the user at the start of a skill, before the script matters.
- The command in the body must start exactly as the rule does.
  `test_the_skills_run_the_script_they_approve`
  (`scripts/test_skill_references.py:426`) checks it.
- Claude Code replaces `${CLAUDE_PLUGIN_ROOT}` in the body and in
  `allowed-tools`, and `${CLAUDE_PLUGIN_DATA}` in the body. **The data folder
  depends on how the plugin was loaded**:
  `~/.claude/plugins/data/<plugin>-inline` with `--plugin-dir`,
  `<plugin>-<marketplace>` once installed. What a session stores one way is not
  found by a session started the other way.
