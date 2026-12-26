+++
title = "Autonomous runs"
description = "The --auto mode and /pfb-run: their start gate, cost limit and report."
weight = 5
+++

`pfb-implement` and `pfb-spec-implement` ask and wait by default. Started with
`--auto`, they go from one command to a draft pull request on their own, or stop
and call a person:

```console
/pfb-implement --auto https://github.com/PeopleForBikes/brokenspoke-analyzer/issues/1346
/pfb-spec-implement --auto specs/0006-version-flag
```

New to them? Start with the [tutorial](@/pfb-sdld/tutorial-autonomous.md), which
follows a first run of `/pfb-run`.

Text after the issue or the folder is your own instruction to the run: it can
settle a gap, or name a pull request to stack on.

## The start gate

Before anything else, a start gate checks that the run may start, and refuses
with every reason when it may not.

An **issue** must be:

- open, in the checkout's repository;
- opened by an owner, a member or a collaborator;
- labeled `ai/ready`, without another `ai/*` state (`ai/authored`,
  `ai/in-progress`, `ai/needs-human`, `ai/needs-spec`);
- without a linked pull request;
- not labeled `status/claimed`: before removing that label to give the issue to
  an agent, a maintainer checks that whoever claimed it no longer works on it.

A **specification** must be on the default branch, unchanged in the checkout,
with an unchecked task, no open question, and no branch or pull request yet. If
it names the issue it comes from, in the same repository, that issue must be
open and carry none of `ai/in-progress`, `ai/needs-human` and `status/claimed`;
it does not need `ai/ready`.

The **checkout** must have no uncommitted change, and its base must be up to
date.

## During the run

The run shows its base, then its brief, in the output of its commands (`Ctrl+O`
expands it), and does not wait: write to it at any time to correct it.

The skill does the same work as in an interactive run, with the same tests and
the same quality command. It makes at most three decisions alone, which the pull
request lists, and never one about security, a public interface, the meaning of
data or scores, or anything irreversible. When it meets one of these, a request
that turns out too large, a security-sensitive file or a quality command it
cannot get to pass, it stops: it comments on the issue with the reason and the
question to answer, changes its labels, pushes nothing and leaves its work in
your checkout.

## At the end

The run tries to push once and opens a draft labeled `ai/authored`. The sandbox
refuses every push, so there the run ends with one block of commands for you to
run in a terminal outside it: the push, the pull request and the label to
remove. Then review it with `/pfb-review`, as any other.

## The cost limit

A run stops once it has cost more than $10, or the limit you set:

```console
/pfb-implement --auto --limit 5 https://github.com/PeopleForBikes/brokenspoke-analyzer/issues/1346
/pfb-spec-implement --auto --limit none specs/0006-version-flag
```

The cost is what the run's API calls would cost at Anthropic's list prices, the
start gate included, whatever your plan. It is compared with the limit after
each step, and after each task of a specification, so a run can pass the limit
by the cost of the work between two comparisons: for an issue, the whole
implementation. Fast mode and web searches are priced too, the searches of
Claude Code's WebSearch tool included. When the cost of its work cannot be
measured, for example because the script does not know the price of your model
yet, the run does not start, or stops, unless you turn the limit off.

## The report

Each run ends with a report, in the pull request's description or in the comment
that says why it stopped: its duration, its tokens and cost by step, the
messages you sent, the decisions it made and the versions it ran with. The
figures come from Claude Code's own records of the sessions, and one that cannot
be measured is shown as not available. The report covers the run up to its
publication. Its cost can be slightly low, by up to 6% in the sessions compared,
since Claude Code makes small background calls that its records leave out. The
WebSearch tool searches in another call they leave out, which none of those
sessions made: each search is counted, but not the tokens of its call, so the
cost of a run that searches often can be lower still.

## Leaving a run unattended

1. [Update your clone](https://github.com/PeopleForBikes/ai-toolkit/blob/main/CONTRIBUTING.md#updating-your-clone)
   of the AI toolkit, then synchronize the
   [shared settings](@/claude-settings/update.md#drop-the-retired-rules) again
   from it with `just sync-claude-settings <project> force`, which also drops
   your own entries. Settings synchronized before keep asking for
   `gh issue comment`, which a run that stops needs.
2. Start Claude Code in the sandbox without permission prompts, from the
   project. Otherwise the run waits at each command no rule allows, such as the
   project's quality command:

   ```console
   nono run --allow-cwd --profile pfb-claude -- claude --dangerously-skip-permissions
   ```

   In this repository, that is `just nono-claude-danger`.

Autonomous mode needs Claude Code, the plugin and Python 3.10 or later. Read
[what a run does without a person](@/pfb-sdld/security.md#autonomous-runs)
first.

## From one command to a checked pull request

`/pfb-run` chains the steps above, so that you no longer start each skill and
carry its results to the next one:

```console
/pfb-run https://github.com/PeopleForBikes/brokenspoke-analyzer/issues/1346
/pfb-run --limit 20 specs/0006-version-flag
```

1. **Start gate**: [that of every autonomous run](#the-start-gate). It also
   tries what each of the repository's own
   [checks](@/pfb-sdld/acceptance-checks.md#checks-of-your-own) needs, such as a
   database, and refuses to start without it.
2. **Implementation**, by an agent that works as `/pfb-implement` or
   `/pfb-spec-implement` does.
3. **Review and fixes**, as `/pfb-review-local-fix` does, in at most three
   reviews for the whole run.
4. **Acceptance check**, as `/pfb-verify` does. A criterion that fails goes back
   to step 3, then the check runs again.
5. **Publication**: one push, then a draft pull request with the brief, the
   decisions, the results of the reviews and of the check, what is left for you
   to decide, and the run report.

Your session only coordinates: [the agents](@/pfb-sdld/agents.md) that write,
review and check the change each have a context of their own. It names each step
as it starts.

It is always autonomous, without `--auto`, and stops for the same reasons: the
three decisions and the cost limit count for the whole chain. A review and a
check cost more than an implementation alone, so the default limit of $10 can be
too low for a specification.

The run files one issue, labeled `ai/authored`, for each older problem its
reviews found. The pull request gets `review/agent` when the last review left
nothing to fix and no finding is disputed or unclear, even if it leaves you a
question, and `ai/needs-human` when one of the repository's own checks could not
run. A person still reviews and merges it.

To implement alone and review yourself, use `/pfb-implement --auto` or
`/pfb-spec-implement --auto`, whose pull request says that no agent reviewed it.
