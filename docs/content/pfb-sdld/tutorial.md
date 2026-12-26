+++
title = "Tutorial: your first feature"
description = "Your first feature, step by step."
weight = 1
+++

This tutorial takes one feature from an idea to a merged pull request. The
project is a made-up command-line tool that scores cities, and the feature is an
option to export its results as GeoJSON. Follow along with a feature of your
own: the excerpts below only show what to expect, and yours will differ.

You need Claude Code with the [plugin installed](@/pfb-sdld/_index.md#install),
and a Git repository whose `CLAUDE.md` names its quality command, such as
`just ci`. [Adopting the skills](@/pfb-sdld/adopting.md) lists what else helps.

## 1. Choose the path

- **Small and clear**, such as a wrong message or a missing default: run
  `/pfb-implement` with a description or an issue. It shows a brief, waits for
  your confirmation, and writes the change without a specification. If the work
  turns out larger, it says so and hands you the next command.
- **Not sure it is feasible, or worth it**: start with `/pfb-spike`, which tries
  things out and records a verdict.
- **Clear, but with decisions to make**: write a specification. Our export is in
  this case: which fields, which coordinates, what happens when the file exists?

## 2. Write the specification

```console
/pfb-spec-new export the results as GeoJSON
```

The skill reads the project first, then asks three to five questions at a time
until nothing is left to guess. Answer them as you would a colleague's; "not in
this version" is a good answer, and ends up in the scope.

It then writes three documents in a new folder, such as
`specs/0007-geojson-export/`, and stops after each one for your corrections:

| Document          | Answers           | Look for                                               |
| :---------------- | :---------------- | :----------------------------------------------------- |
| `requirements.md` | What must it do?  | A behavior you did not ask for, or one that is missing |
| `design.md`       | How will it work? | New code where the project already has some to reuse   |
| `tasks.md`        | In which order?   | Tasks with no test, or that no requirement explains    |

Requirements are sentences that can be tested. For example:

```md
1. WHEN the user passes `--format geojson`, the system SHALL write one feature
   per city.
2. IF the output file exists, THEN the system SHALL stop without changing it.
```

Ask a senior engineer to review the three documents now: a wrong requirement
costs a sentence to fix today, and a rewrite next week.

From here, you can also let agents do the work alone, up to a draft pull
request: [Your first autonomous run](@/pfb-sdld/tutorial-autonomous.md) shows
how. Do it by hand the first time, as below, to know what to expect from them.

## 3. Implement it

Start a new session, then:

```console
/pfb-spec-implement specs/0007-geojson-export
```

The skill creates a branch named after the folder. If the specification is not
committed yet, it offers to commit it there first. It then works through
`tasks.md`: for each task it writes the code and its tests, ticks the box and
makes a commit. It asks you before it changes a requirement, and pushes nothing
unless you ask.

What it learns on the way, such as a library that behaves in an unexpected way,
goes into `findings.md` in the same folder.

## 4. Check it against the specification

```console
/pfb-spec-review specs/0007-geojson-export
```

A separate agent, which has not seen your conversation, compares the code with
the specification. Its report starts with _Pass_, _Needs Revision_ or _Fail_,
and ends with a table that shows where each criterion is implemented.

- The code is wrong: fix it, or run `/pfb-spec-implement` again.
- The specification is out of date, because the design changed on the way: run
  `/pfb-spec-update specs/0007-geojson-export`.

You can also run `/pfb-verify`, which runs the software to check each criterion
instead of reading the code.

## 5. Open and review the pull request

Ask the agent for a pull request. It shows you the description, then pushes the
branch and opens a draft; in the sandbox, which refuses pushes, it gives you the
commands to run yourself.

Then start a **new session**, so that the agent that wrote the code does not
judge it, and run:

```console
/pfb-review 42
```

It goes through the findings with you, and fixes nothing: what belongs to the
branch goes back to its author, and the rest can become issues. The verdict is
still a person's: ask a teammate to review the code and `findings.md`.

## 6. Keep what you learnt, then merge

Once the pull request is approved, and before merging:

```console
/pfb-learning specs/0007-geojson-export
```

It proposes which findings would help beyond this feature, and writes those you
choose in `specs/learnings/`. Choosing none is fine. Commit them on the branch,
and merge.

The specification is now frozen: a later change gets a new one, or
`/pfb-implement` when it is small.

## Next steps

- [Typical workflow](@/pfb-sdld/workflow.md): the same path as a diagram, with
  every branch.
- [The skills in detail](@/pfb-sdld/skills.md): what each one does and asks.
- [Your first autonomous run](@/pfb-sdld/tutorial-autonomous.md): the next
  tutorial, where one command goes from an issue or a specification to a draft
  pull request.
