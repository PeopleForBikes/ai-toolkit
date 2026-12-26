+++
title = "Acceptance checks"
description = "How /pfb-verify checks a change by running it, and how a repository declares checks of its own."
weight = 7
+++

A review reads a change; `/pfb-verify` runs it. It works on any repository, with
nothing to declare first. Give it a branch or a pull request, or nothing for the
current branch. It takes the acceptance criteria from the brief of the
autonomous run that wrote the change, else from its specification, else from the
issues it closes, and gives them to a verifier, an agent with a context of its
own that did not write the change and is not told how its author reasoned. The
verifier writes down the result it expects for each criterion, runs the
software, and reports what it saw:

- **passed**: it ran the software and saw what it expected. Reading the code, or
  the tests written with the change, is never enough;
- **failed**: it saw something else;
- **not run**, and why: for example, the database is not running.

It fixes nothing, and posts the results on the pull request only if you agree.
The check runs the change's code on your machine: use the
[sandbox](@/nono/_index.md), above all for a change from outside the team.

## Checks of your own

This part is optional: without it, `/pfb-verify` checks the acceptance criteria
alone. A repository can declare checks of its own, such as a comparison of its
results with those of the base branch. Add a section with this exact heading to
its `CLAUDE.md`, on the default branch. This example is adapted from
`brokenspoke-analyzer`, whose `bna-bench` check needs a database:

```markdown
## Acceptance checks

### bna-bench

- **Applies to:** `packages/lib/**`, `packages/cli/**`
- **Needs:** a command that succeeds when the database answers
- **Run:** the command, with `<base>` and `<branch>` as placeholders
- **Read:** how to tell "same" from "differs" in its output
- **Takes:** about 30 minutes
```

The verifier runs the checks that apply to the files the change touches. It
reads this section on the default branch and runs each check, its "Needs"
command included, from a copy of the base branch, so that a change cannot edit
the check that judges it, and names the change's own edits to a check for you to
look at. A difference it did not expect is a failure.
