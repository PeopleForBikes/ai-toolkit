---
title: Shared skill references are copied into each skill, not symlinked
date: 2026-12-11
updated: 2026-12-23
category: architecture-decisions
status: active
tags: [skills, references, symlinks, duplication, plugin, agents]
modules:
  - scripts/test_skill_references.py
  - plugins/pfb-sdld/skills/
  - plugins/pfb-sdld/agents/
  - plugins/pfb-sdld/scripts/pfb_run.py
related:
  - specs/0003-software-factory/findings.md
superseded_by:
---

# Shared skill references are copied into each skill, not symlinked

## Context

Several `pfb-sdld` skills follow the same procedures, such as `github-input.md`
and `github-output.md`, listed with the skills that hold them in
`SHARED_REFERENCES` (`scripts/test_skill_references.py:25`). Each skill holds
its own copy under `references/`. The copies came with #11, and the pull
requests #12 and #13 added more.

## Symptom

Editing a shared rule means editing one copy and copying it to the others, as
when the closing-keyword rule was added to `github-output.md`. The question came
up: since the files are identical, why not keep one and symlink the others?

## What Did Not Work

Nothing was tried; symlinks were considered and rejected for the reasons below.

## Root Cause

A decision. A skill is installed and loaded on its own, so it must carry
everything it reads (`scripts/test_skill_references.py:3`). A symlink from one
skill to a sibling's file breaks that:

- **A skill used alone**: copying a single skill folder, for example into
  another agent's skills directory, leaves a symlink pointing at nothing, and
  the skill loses its rules without an error.
- **Windows**: with Git's `core.symlinks` off, its default there, a symlink is
  checked out as a small text file holding the target path, which the agent
  would read in place of the rules. This is Git's documented behavior; it was
  not tested in this repository.

Not verified: how Claude Code's plugin cache treats symlinks inside a plugin.

The cost of copies is drift: a fix to one copy, such as the filter that keeps
text written outside the team away from the agent
(`plugins/pfb-sdld/docs/security.md`), must reach all of them.

## Solution

Keep one copy per skill and let the tests guard them, run by `just test`
(`justfile:36`):

- `test_copies_are_identical` (`scripts/test_skill_references.py:67`): every
  copy has the same content;
- `test_skills_use_their_copy` (`:79`): each skill's `SKILL.md` names its copy;
- `test_no_untracked_copy` (`:87`): no skill holds a copy without being listed.

To change a shared reference, edit one copy, then copy it over the others, for
example:

```sh
for s in pfb-issue pfb-review; do
  cp plugins/pfb-sdld/skills/pfb-implement/references/github-output.md \
    "plugins/pfb-sdld/skills/$s/references/github-output.md"
done
```

A new shared reference, or a new skill using one, gets an entry in
`SHARED_REFERENCES`.

### Exception: the run script and the agents exist once

Since the software factory (`specs/0003-software-factory`), the plugin also
holds `scripts/pfb_run.py` and `agents/`, each in one copy. Skills and agents
reach them, and the agents reach the references of a skill, through
`${CLAUDE_PLUGIN_ROOT}` (`plugins/pfb-sdld/agents/reviewer.md:19`).

- The reason for copies, that a skill must work when installed alone, does not
  hold for the autonomous mode, which needs Claude Code and the plugin
  (`specs/0003-software-factory/design.md`, before "Components and Interfaces").
- A skill that cannot find the script refuses `--auto`, and still works
  interactively.

A procedure that a skill must read is still copied. `test_references_exist`
(`scripts/test_skill_references.py:618`) checks the paths the agents use.

## Prevention

`just ci` fails when the copies differ. Revisit this if the skills stop being
installed one by one (for example, if a plugin can ship files shared by its
skills that every agent loads), or if the copy step becomes error-prone enough
to deserve a `just` recipe.
