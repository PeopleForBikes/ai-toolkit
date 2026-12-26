+++
title = "Typical workflow"
description = "How the skills fit together, from an idea to a merged pull request."
weight = 3
+++

From an idea to a merged pull request.
[The skills in detail](@/pfb-sdld/skills.md) says what each step does, and the
[tutorial](@/pfb-sdld/tutorial.md) follows one feature through them.

<!-- prettier-ignore-start -->

{% <devlab.diagram id="flow" label="From an idea to a merged pull request"> %}
flowchart TD
    idea(["Feature idea"])
    issue["/pfb-issue<br/>issue with acceptance criteria"]
    small{"Small and clear?"}
    quick["/pfb-implement<br/>brief → code → tests"]
    localfix["/pfb-review-local-fix<br/>review → fix → review"]
    prreview["/pfb-review<br/>/code-review high → issues"]
    run["/pfb-run<br/>implement → review and fix → check"]
    sure{"Clear what to build<br/>and that it is worth it?"}
    spike["/pfb-spike<br/>experiments → spike.md"]
    verdict{"Reviewer feedback<br/>on the verdict"}
    new["/pfb-spec-new<br/>requirements.md → design.md → tasks.md"]
    senior{"Senior engineer<br/>reviews the specs"}
    implement["/pfb-spec-implement<br/>execute tasks.md, record findings.md"]
    review{"/pfb-spec-review<br/>report against the spec"}
    update["/pfb-spec-update<br/>sync design.md and tasks.md"]
    yank["/pfb-spec-update yank<br/>NNNN-name-yanked/ + yanked.md"]
    learning["/pfb-learning specs/NNNN-name<br/>review findings.md → specs/learnings/"]
    specprreview["/pfb-review<br/>/code-review high → issues"]
    final{"Reviewer feedback<br/>on code and findings.md"}
    done(["Merge"])

    idea -. optional .-> issue
    issue --> small
    idea --> small
    small -- yes --> quick
    small -- no --> sure
    quick -- needs a spec --> new
    quick -- needs a spike --> spike
    quick -- draft PR --> prreview
    quick -. optional, before the push .-> localfix
    localfix -- draft PR --> prreview
    small -. ready, left alone .-> run
    run -- draft PR --> prreview
    prreview -- problems --> issue
    prreview -- approved by a human --> done
    sure -- yes --> new
    sure -- no --> spike
    spike --> verdict
    verdict -- Go / Conditional Go --> new
    verdict -- No-Go --> yank
    new --> senior
    senior -- changes requested --> new
    senior -- approved --> implement
    senior -. merged, left alone .-> run
    senior -- feature cancelled --> yank
    implement --> review
    review -- needs revision --> implement
    review -- spec diverged --> update
    update --> review
    review -- pass, draft PR --> specprreview
    specprreview -- problems --> issue
    specprreview --> final
    final -- changes requested --> implement
    final -- approved --> learning
    learning --> done
{% </devlab.diagram> %}

<!-- prettier-ignore-end -->

## Before merging

The last step before merging is `/pfb-learning` on the feature's spec folder. It
goes through `findings.md`, proposes which entries matter beyond this feature,
and writes the ones you select, so the learnings ship in the same pull request.
Selecting none is a normal outcome. This step is not automated: Claude Code has
no hook event for a feature being accepted, so the feature's author runs it.

`/pfb-learning` also works at any other time, without a spec folder, to capture
one lesson from the current session.
