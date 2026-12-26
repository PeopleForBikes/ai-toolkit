+++
title = "The skills in detail"
description = "Examples, and what each skill does and asks."
weight = 4
+++

One section per skill, in the order you are likely to meet them.
[Typical workflow](@/pfb-sdld/workflow.md) shows how they follow each other.

| To…                      | Use                                                                                                                                              |
| :----------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------- |
| Decide and plan          | [`pfb-issue`](#pfb-issue), [`pfb-spike`](#pfb-spike), [`pfb-spec-new`](#pfb-spec-new), [`pfb-spec-update`](#pfb-spec-update)                     |
| Write the code           | [`pfb-implement`](#pfb-implement), [`pfb-spec-implement`](#pfb-spec-implement)                                                                   |
| Check it                 | [`pfb-review-local-fix`](#pfb-review-local-fix), [`pfb-review`](#pfb-review), [`pfb-spec-review`](#pfb-spec-review), [`pfb-verify`](#pfb-verify) |
| Do all of it in one go   | [`pfb-run`](#pfb-run)                                                                                                                            |
| Remember what you learnt | [`pfb-learning`](#pfb-learning)                                                                                                                  |

## `pfb-issue`

```console
/pfb-issue the export fails when a city name contains an apostrophe
/pfb-issue https://github.com/PeopleForBikes/brokenspoke-analyzer/issues/1346
```

`pfb-issue` writes the issues [`pfb-implement`](#pfb-implement) works from. It
reads the code, looks for duplicates and related specs, applies the same four
criteria, and follows the repository's issue forms.

- A small, clear request becomes an issue with acceptance criteria, code
  pointers, settled decisions and what is out of scope.
- A larger or uncertain one becomes an issue that lists the open questions and
  names `/pfb-spike` or `/pfb-spec-new` as the next step.
- Given an existing issue, it writes a restatement to post as a comment.

It posts only after you approve the text.

## `pfb-spike`

```console
/pfb-spike is downloading OSM data per city faster than clipping the region?
```

Researches a possible feature with real experiments, and records the evidence
and a Go, Conditional Go or No-Go verdict in `spike.md`. It also accepts an
issue or pull request URL.

## `pfb-spec-new`

```console
/pfb-spec-new add a --version flag to the CLI
```

Holds an interview-style conversation that results in `requirements.md`,
`design.md` and `tasks.md`. It also accepts an issue or pull request URL.

## `pfb-spec-update`

```console
/pfb-spec-update specs/0006-version-flag
/pfb-spec-update specs/0006-version-flag yank superseded by #1234
```

Syncs a spec while its feature is being built, or yanks a cancelled feature or a
No-Go spike.

## `pfb-implement`

```console
/pfb-implement https://github.com/PeopleForBikes/brokenspoke-analyzer/issues/1346
/pfb-implement make the --city option case-insensitive
/pfb-implement --auto https://github.com/PeopleForBikes/brokenspoke-analyzer/issues/1346
```

`pfb-implement` is for changes that do not need a specification.

1. Before writing code it reads the issue or pull request with `gh`, looks for
   related specs, spikes and learnings, and rates the request on four criteria:
   a stated outcome, testable acceptance criteria, a small location in the code,
   and no open decision.
2. It asks one round of questions about the gaps, then shows a short brief
   (goal, acceptance criteria, files, out of scope) and waits for your
   confirmation.
3. It then works on a new branch, from the default branch unless the change
   depends on an unmerged pull request, and commits the change there, never on
   the default branch.

It stops and hands you a ready-to-run command instead when the work needs an
experiment (`/pfb-spike`), is larger than a small change or still has gaps
(`/pfb-spec-new`), or is already specified (`/pfb-spec-implement`).

With `--auto`, it works alone: see
[Autonomous runs](@/pfb-sdld/autonomous-runs.md).

## `pfb-spec-implement`

```console
/pfb-spec-implement specs/0006-version-flag
```

`pfb-spec-implement` executes `tasks.md` in order: it creates the feature's
branch, commits each task there as it ticks it off, records `findings.md`, and
pushes only when you ask. At the end it checks that the branch holds the work
and hands you `/code-review high <base>...<branch>` to run in a new session,
then `/pfb-review` once the pull request exists.

With `--auto`, it works alone: see
[Autonomous runs](@/pfb-sdld/autonomous-runs.md).

## `pfb-review-local-fix`

`/pfb-review-local-fix` takes a branch that is written and committed, but not
pushed yet, and works alone until a review finds nothing left to fix:

```console
/pfb-review-local-fix
/pfb-review-local-fix --limit 5 issues/1346/city-case the search must ignore case
```

|          | `/pfb-review`                           | `/pfb-review-local-fix`                  |
| :------- | :-------------------------------------- | :--------------------------------------- |
| Works on | a pull request                          | a branch of your checkout                |
| Findings | go back to the author, or become issues | are fixed and committed on the branch    |
| Asks you | about each ambiguous finding            | nothing; it lists what you must decide   |
| Writes   | issues and a comment, once you approve  | commits on the branch, nothing on GitHub |

Each round runs `/code-review high` on what the branch adds to its base. An
agent that did not write the change then checks each finding against the code
and classifies it, with the rules of `/pfb-review`, and another agent fixes
those that belong to the branch, runs the quality command and commits. A run
makes at most three reviews, and stops above a cost limit as other
[autonomous runs](@/pfb-sdld/autonomous-runs.md) do.

At the end, it reports what it fixed and what it leaves to you: findings the
agent that fixes disagreed with, those nobody could classify, problems in a
dependency, and older problems, which you can record with `/pfb-issue`. It stops
early when a fix needs a decision only a person can make, or a
security-sensitive file.

It runs the branch's code and commits with nobody watching, so it refuses a
branch that comes from outside the team. Commit your changes before you start
it, look at its commits before you push, and still run `/pfb-review` on the pull
request.

## `pfb-review`

```console
/pfb-review https://github.com/PeopleForBikes/brokenspoke-analyzer/pull/1359
```

`pfb-review` is how we review a pull request with an agent. It runs
`/code-review high` on the pull request, checks each finding against the code,
and asks you whenever a finding or the intended behavior is ambiguous. It fixes
nothing:

- Problems that belong to the branch go back to its author in the review
  summary, which it can post as one comment on the pull request once you approve
  it.
- Problems only loosely connected to the branch become issues through
  `/pfb-issue`, with the pull request, permalinks and failure scenario as
  context.
- For a problem in an open-source dependency, you choose whether to submit an
  issue, an issue and a pull request, or nothing upstream.

It never approves the pull request or requests changes; the verdict stays with
you.

Run `/pfb-review` in a session that did not write the change: start a new one,
or `/clear`, and the skill stops and asks you to if the conversation produced
the change. It stays in the main session, unlike `pfb-spec-review`, because it
needs your answers at every step (ambiguous findings, which ones to record, what
to submit upstream). The findings themselves come from `/code-review`, which
already runs in a fresh context of its own.

## `pfb-spec-review`

```console
/pfb-spec-review specs/0006-version-flag
```

Reviews an implementation strictly against its spec, and only reports.

`pfb-spec-review` always runs in a fresh context (`context: fork` with
`agent: general-purpose` in its frontmatter): Claude Code starts a separate
subagent that sees none of the current conversation, only the repository, the
spec and the arguments. This keeps the reviewer from inheriting the reasoning of
the session that wrote the code.

Because the subagent cannot ask questions mid-review, pass the spec folder
explicitly (`/pfb-spec-review specs/NNNN-feature-name`); if it is missing and
cannot be inferred from the branch, the review stops and lists the candidates.
The report comes back to the main session when the subagent finishes.

Other agents, such as Copilot, may ignore these frontmatter fields and run the
review inline; start a new session before reviewing there.

## `pfb-verify`

```console
/pfb-verify issues/1346/city-case
/pfb-verify https://github.com/PeopleForBikes/brokenspoke-analyzer/pull/1359
```

Checks a change's acceptance criteria by running the software; reports the
evidence, fixes nothing. It works on any repository.

A repository can also declare checks of its own, which is optional. For example,
`brokenspoke-analyzer` declares `bna-bench`, which compares its results with
those of the base branch. See
[Acceptance checks](@/pfb-sdld/acceptance-checks.md).

## `pfb-run`

```console
/pfb-run https://github.com/PeopleForBikes/brokenspoke-analyzer/issues/1346
```

From an issue or a merged spec to a draft pull request, alone: implements,
reviews, fixes and checks. See
[From one command to a checked pull request](@/pfb-sdld/autonomous-runs.md#from-one-command-to-a-checked-pull-request).

## `pfb-learning`

```console
/pfb-learning specs/0006-version-flag
/pfb-learning the SRID mismatch we just fixed in the stress SQL
```

Captures a lesson in `specs/learnings/`, or reviews an approved feature's
`findings.md` before merging. See
[the last step before merging](@/pfb-sdld/workflow.md#before-merging).

## How the skills use GitHub

**Publishing.** `pfb-implement`, `pfb-spec-implement`, `pfb-issue`, `pfb-review`
and `pfb-run` publish to GitHub the same way, following the organization's rules
in `references/github-output.md`:

- try the command, and hand you the exact commands when the sandbox or GitHub
  blocks it;
- one branch per pull request from the default branch, or stacked;
- draft pull requests whose body, read from a Markdown file, opens with a short
  paragraph stating the intent and that close the issues they resolve with a
  closing keyword (`Closes #N`), followed by `/pfb-review <number>`, which they
  hand you to run in a new session;
- a milestone on each issue when one fits;
- prose in each body wrapped at 80 columns;
- the [labels](@/pfb-sdld/conventions.md#labels) that say how an agent took
  part.

`pfb-run` works alone: it pushes, opens the draft pull request and files issues
without asking you first. See [Autonomous runs](@/pfb-sdld/autonomous-runs.md).

`pfb-verify` opens no pull request: when it checks one, it offers to post the
results there as a comment, and posts it only once you approve the text.

**Reading.** `pfb-implement`, `pfb-issue`, `pfb-review`, `pfb-spike` and
`pfb-spec-new` accept an issue or pull request URL, `pfb-run` an issue, and
`pfb-verify` a pull request. All of them read GitHub the same way: they check
who wrote the issue or pull request before reading it, and skip text from anyone
who is not an owner, member or collaborator of the repository unless you agree.
`pfb-run`, and `--auto`, do not ask: they refuse an issue opened by anyone else.
See
[Security](@/pfb-sdld/security.md#issues-and-pull-requests-read-by-the-skills)
for why and for what this does not cover.
