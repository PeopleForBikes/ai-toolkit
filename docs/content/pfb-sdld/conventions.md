+++
title = "Conventions the skills rely on"
description = "The specs/ folders and the labels the skills rely on."
weight = 8
+++

- In a workspace, a feature that belongs to one member lives in
  `<member>/specs/`. Work spanning several members, and repositories that are
  not workspaces, use the root `specs/`. Existing folders stay where they are.
  Searches cover the current member and the root, and other members only when
  the work touches them.
- Feature specs live in `specs/NNNN-feature-name/` (four digits, sequential
  within that `specs/` folder, so always use the full path), each with
  `requirements.md`, `design.md` and `tasks.md`. A folder may also hold:
  - `spike.md`: the research done before specifying the feature (`pfb-spike`),
    ending in a Go, Conditional Go or No-Go verdict;
  - `findings.md`: everything non-obvious learned while implementing it
    (`pfb-spec-implement`), reviewed by a teammate at the end.
- Every spike is numbered like a feature. A Go spike's folder becomes the
  feature's folder; `pfb-spec-new` adds the three documents next to `spike.md`.
- Requirements use user stories with EARS acceptance criteria.
- Cancelled features are renamed to `specs/NNNN-feature-name-yanked/` and gain a
  `yanked.md` explaining why. Their number stays reserved. A No-Go spike is
  yanked the same way and keeps only `spike.md` and `yanked.md`, so teammates
  know why the team stopped and do not repeat the investigation.
- Learnings live in `specs/learnings/<category>/<slug>.md`: in the member when
  they concern only that member, at the root otherwise.
- `specs/README.md` is never modified by the skills, at any level.
- `docs/` is reserved for the published documentation website. No skill writes
  planning material there.
- Each repository's `CLAUDE.md` / `AGENTS.md` documents its stack and its
  quality command (e.g. `just ci`), which the skills read instead of assuming.
- Repo templates in the root `specs/xxxx-feature-templates/` override the ones
  bundled with `pfb-spec-new`.

## Labels

The skills label the issues and pull requests they work on, when the repository
has these labels. They never create one, and never touch `review/human`, which
says that a person read every line.

| Label            | Set when                                                                                                                                  |
| :--------------- | :---------------------------------------------------------------------------------------------------------------------------------------- |
| `ai/ready`       | `pfb-issue` finds the issue ready, and you approve                                                                                        |
| `ai/needs-spec`  | The issue needs a spike or a specification first                                                                                          |
| `ai/in-progress` | Work starts on the issue; removed when its pull request opens or the run ends                                                             |
| `ai/needs-human` | An autonomous run stopped, reason in a comment; removed once a person answers. On a pull request, a check of the repository could not run |
| `ai/assisted`    | A person approved the text, the brief or the specification                                                                                |
| `ai/authored`    | An autonomous run opened the pull request, or filed an older problem it found                                                             |
| `ai/assumptions` | The pull request lists decisions the run made alone, for you to check                                                                     |
| `review/agent`   | `pfb-review` left nothing to fix, and you approve; or a run's own review did                                                              |
