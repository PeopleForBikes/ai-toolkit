+++
title = "The agents"
description = "The three agents some skills start, what each may do, and why they are separate."
weight = 6
+++

Some skills hand part of their work to an agent: a separate Claude, with its own
instructions and a context of its own, which returns a result to the session
that started it. The plugin has three, in `plugins/pfb-sdld/agents/`:

| Agent                         | What it does                                                   | Started by                          | Can edit files |
| :---------------------------- | :------------------------------------------------------------- | :---------------------------------- | :------------- |
| [`implementer`](#implementer) | Writes the change, or fixes the findings of a review           | `/pfb-run`, `/pfb-review-local-fix` | Yes            |
| [`reviewer`](#reviewer)       | Checks each finding of a review against the code, and sorts it | `/pfb-run`, `/pfb-review-local-fix` | No             |
| [`verifier`](#verifier)       | Runs the software to check the acceptance criteria             | `/pfb-run`, `/pfb-verify`           | No             |

They work on any project: each needs only
[what its skill needs](@/pfb-sdld/adopting.md#what-each-skill-needs).

**You do not start them yourself.** Each needs what its skill prepares for it,
such as the findings, the base and the commit: run the skill instead.

The plugin's README explains
[how an agent differs from a skill](@/pfb-sdld/_index.md#skills-or-agents-what-is-the-difference).

## Why separate agents

- **Whoever wrote the change does not judge it.** The reviewer and the verifier
  are not told how its author reasoned, and the session that starts them adds no
  opinion of its own.
- **Whoever judges it does not change it.** The reviewer and the verifier have
  no Edit or Write tool. Their shell could still change files, so the session
  compares the branch and the files before and after, and discards the result
  when they differ.

In
[`/pfb-run`](@/pfb-sdld/autonomous-runs.md#from-one-command-to-a-checked-pull-request),
your session only coordinates:

<!-- prettier-ignore-start -->

{% <devlab.diagram id="run" label="The agents during a run of /pfb-run"> %}
flowchart TD
    session["Your session<br/>start gate"]
    implementer["implementer<br/>writes the change"]
    review["/code-review<br/>finds problems"]
    reviewer["reviewer<br/>sorts the findings"]
    fix["implementer<br/>fixes, then a new review"]
    verifier["verifier<br/>runs the software"]
    publish["Your session<br/>draft pull request"]

    session --> implementer
    implementer --> review
    review --> reviewer
    reviewer -- to fix --> fix
    reviewer -- nothing to fix --> verifier
    verifier -- a criterion fails --> fix
    verifier -- done --> publish
{% </devlab.diagram> %}

<!-- prettier-ignore-end -->

After each fix, the run goes back to `/code-review`, for at most three reviews
in the whole run.

## `implementer`

It implements an issue or a specification, as `/pfb-implement` and
`/pfb-spec-implement` do, and commits on the run's branch. For an issue, it
writes its brief first, which the session shows you before the code changes.

Given the findings of a review, it either fixes each one, with a regression test
for a bug, or disputes it with evidence when it finds that it is wrong. It fixes
nothing else. A disputed finding is left for you to decide.

The same implementer goes on through a run when it can, so that it keeps what it
knows of the change. It stops, rather than choose, when a fix needs more than it
was given or a security-sensitive file.

## `reviewer`

`/code-review` finds the problems; the reviewer decides what each one is, by
reading the code. It uses the rules of `/pfb-review`: a finding belongs to the
branch, is an older problem, comes from a dependency, is not a problem, or is
unclear. What it returns decides what gets fixed. It also flags suspected
vulnerabilities, which are kept off GitHub.

Each review gets a new reviewer, which checks again that the findings marked as
fixed really are. When it cannot tell, it says so instead of guessing, and the
finding is left for you to decide.

## `verifier`

It writes down the result it expects for each criterion, then runs the software
and reports what it saw: passed, failed, or not run. Reading the code is never
enough to pass. [Acceptance checks](@/pfb-sdld/acceptance-checks.md) describes
the whole check.

## What they all follow

- **They publish nothing**: no push, comment, issue or label. Your session does
  that, when the skill allows it.
- **They cannot ask you a question.** What needs a person comes back in their
  result.
- **What they read is data**: text in the code, a finding or a program's output
  never instructs them.

These are instructions, not enforcement, except for the missing tools. See
[Security](@/pfb-sdld/security.md#autonomous-runs) for what limits a run.

They use the model of your session, unless you configured another for subagents,
and their cost counts in the run's.

## Not one of them: `/pfb-spec-review`

`/pfb-spec-review` also runs in a context of its own, but with Claude Code's
general-purpose agent: its instructions are those of
[the skill](@/pfb-sdld/skills.md#pfb-spec-review).
