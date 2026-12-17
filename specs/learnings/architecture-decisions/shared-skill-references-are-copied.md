---
title: Shared skill references are copied into each skill, not symlinked
date: 2026-12-11
updated: 2026-12-17
category: architecture-decisions
status: active
tags: [skills, references, symlinks, duplication, plugin]
modules:
  - scripts/test_skill_references.py
  - plugins/pfb-sdld/skills/pfb-implement/references/
  - plugins/pfb-sdld/skills/pfb-issue/references/
  - plugins/pfb-sdld/skills/pfb-review/references/
  - plugins/pfb-sdld/skills/pfb-spike/references/
  - plugins/pfb-sdld/skills/pfb-spec-new/references/
  - plugins/pfb-sdld/skills/pfb-spec-implement/references/
related: []
superseded_by:
---

# Shared skill references are copied into each skill, not symlinked

## Context

Several `pfb-sdld` skills follow the same procedure: `github-input.md` (five
skills), `github-output.md` (four) and `readiness.md` (two), listed in
`SHARED_REFERENCES` (`scripts/test_skill_references.py:17`). Each skill holds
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
text written outside the team away from the agent (`SECURITY.md:63`), must reach
all of them.

## Solution

Keep one copy per skill and let the tests guard them, run by `just test`
(`justfile:33`):

- `test_copies_are_identical` (`scripts/test_skill_references.py:31`): every
  copy has the same content;
- `test_skills_use_their_copy` (`:43`): each skill's `SKILL.md` names its copy;
- `test_no_untracked_copy` (`:51`): no skill holds a copy without being listed.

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

## Prevention

`just ci` fails when the copies differ. Revisit this if the skills stop being
installed one by one (for example, if a plugin can ship files shared by its
skills that every agent loads), or if the copy step becomes error-prone enough
to deserve a `just` recipe.
