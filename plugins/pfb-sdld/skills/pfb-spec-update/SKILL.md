---
name: pfb-spec-update
description:
  Bring the specification of a feature still being implemented, in
  specs/NNNN-feature-name/, back in line with reality after design changes, or
  mark a feature or spike as cancelled (yanked). Use when the implementation in
  progress diverged from the spec, scope changed, a feature was dropped, or a
  spike concluded No-Go. Not for a feature already implemented, whose spec is
  frozen.
argument-hint: "<spec folder> [what changed | yank <reason>]"
---

# pfb-spec-update

A spec follows its feature while it is being implemented: if the design changes,
`design.md` and `tasks.md` must reflect what was actually built. Once the
feature is implemented, its spec is frozen, as the record of what was decided
then. Old specs are never deleted.

## Hard rules

- Write only inside the given `specs/NNNN-*/` folder, at the root or in a
  workspace member (and rename it when yanking). Never touch `docs/`.
- Never modify a `specs/README.md`.
- Never delete a spec folder or its files.
- **Never update the spec of a feature that is already implemented**, not even
  to tick a task or fix a path. Mode A starts with this check. Cancelling a
  feature (Mode B) stays possible: it leaves the documents as they are.
- Do not change `requirements.md` without the user's explicit agreement:
  requirements changes are scope changes. Show the proposed wording first.
- Keep the documents' existing structure and section headings.

## Mode A: sync the spec with the implementation

1. **Check that the feature is still being implemented**, before comparing
   anything in detail. It is implemented once its work is on the default branch
   and nobody is carrying on with the rest of `tasks.md`. Look at what the
   default branch holds, not only at the checkboxes, which may never have been
   ticked:
   - the code the tasks describe, possibly under a newer path;
   - `git log --oneline origin/<default branch> -- <spec folder>` and the
     commits or pull requests that implemented it;
   - a branch or an open pull request that still implements it, or a later phase
     of `tasks.md`: then it is in progress.

   If it is implemented, **change nothing** and go to "When the spec is frozen".
   If you cannot tell, ask the user whether someone still works on it.

2. Read the three documents and the implementation (the files named in
   `tasks.md`, plus the branch diff).
3. List every divergence, grouped by document: what the spec says, what the code
   does, and the file/line evidence.
4. Ask the user, for each divergence, whether the spec or the code is right. Do
   not decide this on your own.
5. Update `design.md` and `tasks.md` for the divergences where the code is right
   (tick tasks that are done, add tasks that were needed, remove or strike tasks
   that were dropped with a one-line reason). Update `requirements.md` only
   where the user agreed.
6. Re-check traceability: every acceptance criterion still maps to a task.
7. Report what changed. Divergences where the code is wrong are fixes for the
   code, not the spec: list them for the user.

### When the spec is frozen

Say that the feature is implemented, with the evidence, and that its spec stays
as it is. Then ask what the user wants to change, if they did not say, and give
one command to run, filled in. Do not invoke the other skill yourself:

- **A small change** (one member, no public interface, no design choice left
  open): implement it directly, without a spec.

  ```console
  /pfb-implement <the change, or its issue's URL>
  ```

- **Anything larger**: write a new spec, which names the old folder as earlier
  work.

  ```console
  /pfb-spec-new <the change>, follows specs/NNNN-feature-name
  ```

- **No change to the code**, only a spec that no longer matches it: nothing to
  do. If the difference would mislead someone, `/pfb-learning` records it.

## Mode B: cancel ("yank") a feature

When the user says the feature is cancelled, superseded or abandoned, or a spike
concluded No-Go:

1. Ask for the reason and any link (PR, issue, replacing spec) if not given. For
   a spike, take the reason from its conclusion.
2. Rename the folder in place by appending the `-yanked` suffix, keeping its
   number: `specs/NNNN-feature-name/` becomes `specs/NNNN-feature-name-yanked/`.
   Use `git mv` when the folder is tracked so history follows the rename. If the
   name already ends with `-yanked`, do not rename it again.
3. Create `yanked.md` in the renamed folder:

   ```md
   # Yanked

   This feature was yanked because <reason> [<link text>](url).
   ```

   For a spike, state the question it investigated, the verdict and the main
   reasons, and link to the sections of `spike.md` that hold the evidence, so
   teammates know why the team stopped and do not repeat the same investigation.

4. Leave the existing documents (`spike.md`, `requirements.md`, `design.md`,
   `tasks.md`, `findings.md`) untouched.
5. Search the repository for links to the old folder's full path (other specs,
   `specs/learnings/` at any level, code comments) and list them for the user;
   update them only inside `specs/` folders, never in a `specs/README.md`.

## Finish

Format changed Markdown with the repo's formatter/linter if it has one, and
summarize the edits.
