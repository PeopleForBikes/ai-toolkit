+++
title = "Typical workflow"
description = "How the skills fit together, from an idea to a merged pull request."
weight = 3
+++

A small, clear change goes straight to code. Anything else gets a specification
first, and sometimes a spike before it. Either way, a person reviews the pull
request before it is merged.

[The skills in detail](@/pfb-sdld/skills.md) says what each step does, and the
[tutorial](@/pfb-sdld/tutorial.md) follows one feature through them.

## Choose where to start

<!-- prettier-ignore-start -->

{% <devlab.diagram id="start" label="Which skill to start with"> %}
flowchart TD
    idea(["An idea or an issue"])
    small{"Small and clear?"}
    sure{"Know what to build,<br/>and that it is worth it?"}
    quick["/pfb-implement"]
    new["/pfb-spec-new"]
    spike["/pfb-spike"]

    idea --> small
    small -- yes --> quick
    small -- no --> sure
    sure -- yes --> new
    sure -- no --> spike
{% </devlab.diagram> %}

<!-- prettier-ignore-end -->

To write the idea down first, use `/pfb-issue`: it turns it into an issue with
acceptance criteria, which the other skills can start from.

## Make a small change

<!-- prettier-ignore-start -->

{% <devlab.diagram id="small" label="From a small change to a merge"> %}
flowchart TD
    quick["/pfb-implement<br/>brief → code → tests"]
    localfix["/pfb-review-local-fix<br/>review → fix → review"]
    review["/pfb-review<br/>on the draft PR"]
    done(["Merge"])

    quick -. optional .-> localfix
    quick -- draft PR --> review
    localfix -- draft PR --> review
    review -- approved by a human --> done
{% </devlab.diagram> %}

<!-- prettier-ignore-end -->

- If the change turns out to be larger, `/pfb-implement` stops and sends you to
  `/pfb-spec-new` or `/pfb-spike`.
- `/pfb-review-local-fix` runs before the push, on the local branch.
- `/pfb-review` runs `/code-review high`. Problems only loosely connected to the
  change become issues.

## Write a specification

<!-- prettier-ignore-start -->

{% <devlab.diagram id="spec" label="From a spike to an approved spec"> %}
flowchart TD
    spike["/pfb-spike<br/>experiments → spike.md"]
    verdict{"Go or No-Go?"}
    new["/pfb-spec-new<br/>requirements, design, tasks"]
    senior{"Senior engineer<br/>approves?"}
    yank["/pfb-spec-update<br/>yank"]
    implement["/pfb-spec-implement"]

    spike --> verdict
    verdict -- Go --> new
    verdict -- No-Go --> yank
    new --> senior
    senior -- yes --> implement
    senior -- cancelled --> yank
{% </devlab.diagram> %}

<!-- prettier-ignore-end -->

- Skip the spike when you already know what to build: start at `/pfb-spec-new`.
- A reviewer gives feedback on the spike's verdict. A Conditional Go continues
  like a Go.
- When the senior engineer requests changes, go back to `/pfb-spec-new`.
- Yanking keeps a record: the folder becomes `NNNN-name-yanked/`, and its
  `yanked.md` says why.

## Build the feature

<!-- prettier-ignore-start -->

{% <devlab.diagram id="build" label="From an approved spec to a draft PR"> %}
flowchart TD
    implement["/pfb-spec-implement<br/>code, tests, findings.md"]
    review{"/pfb-spec-review<br/>matches the spec?"}
    update["/pfb-spec-update<br/>sync the spec"]
    pr(["Draft pull request"])

    implement --> review
    review -- fix the code --> implement
    review -- fix the spec --> update
    update --> review
    review -- pass --> pr
{% </devlab.diagram> %}

<!-- prettier-ignore-end -->

Fix the specification, rather than the code, when the design changed on the way:
`/pfb-spec-update` brings `design.md` and `tasks.md` up to date.

## Before merging

<!-- prettier-ignore-start -->

{% <devlab.diagram id="merge" label="From a draft pull request to a merge"> %}
flowchart TD
    pr["/pfb-review<br/>on the draft PR"]
    final{"Reviewer<br/>approves?"}
    implement["/pfb-spec-implement"]
    learning["/pfb-learning<br/>findings.md → specs/learnings/"]
    done(["Merge"])

    pr --> final
    final -- changes --> implement
    final -- yes --> learning
    learning --> done
{% </devlab.diagram> %}

<!-- prettier-ignore-end -->

The reviewer reads both the code and `findings.md`. As with a small change,
`/pfb-review` turns loosely connected problems into issues.

The last step before merging is `/pfb-learning` on the feature's spec folder. It
goes through `findings.md`, proposes which entries matter beyond this feature,
and writes the ones you select, so the learnings ship in the same pull request.
Selecting none is a normal outcome. This step is not automated: Claude Code has
no hook event for a feature being accepted, so the feature's author runs it.

`/pfb-learning` also works at any other time, without a spec folder, to capture
one lesson from the current session.

## Leave the work to agents

`/pfb-run` replaces the steps between an approved starting point and a draft
pull request:

<!-- prettier-ignore-start -->

{% <devlab.diagram id="alone" label="The same path, left alone"> %}
flowchart TD
    ready(["Issue labeled ai/ready"])
    spec(["Merged specification"])
    run["/pfb-run<br/>implement → review and fix → check"]
    review["/pfb-review<br/>on the draft PR"]

    ready --> run
    spec --> run
    run -- draft PR --> review
{% </devlab.diagram> %}

<!-- prettier-ignore-end -->

From there, a person reviews and merges as above.
[Autonomous runs](@/pfb-sdld/autonomous-runs.md) covers what a run needs, what
it costs and when it stops.
