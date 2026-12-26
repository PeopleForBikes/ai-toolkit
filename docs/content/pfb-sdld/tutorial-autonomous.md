+++
title = "Tutorial: your first autonomous run"
description = "Your first autonomous run, from one command to a draft pull request."
weight = 2
+++

In the [first tutorial](@/pfb-sdld/tutorial.md), you started each step and
answered the agent's questions. Here, you type one command, `/pfb-run`, and come
back to a change that agents implemented, reviewed, fixed and checked, ready for
a draft pull request, or to a clear question.

The project is the same made-up tool that scores cities. You start with a small
bug, then hand over a whole specification. The excerpts only show what to
expect: yours will differ.

## 1. Prepare your project, once

You need what the first tutorial asks for, and:

- Python 3.10 or later, as `python3`;
- the [labels](@/pfb-sdld/conventions.md#labels) in the GitHub repository,
  `ai/ready` above all: a run refuses an issue without it, and the skills never
  create a label;
- the [sandbox](@/nono/_index.md#install) and the
  [shared settings](@/claude-settings/_index.md#install), to leave the run
  alone. Without them, stay nearby: Claude Code asks you before each command
  your settings do not allow.

## 2. Write an issue an agent can act on

Nobody answers questions during the run, so answer them now. In a normal
session:

```console
/pfb-issue the export fails when a city name contains an apostrophe
```

The skill reads the code, asks what is missing, and shows you a draft. Read its
acceptance criteria most closely: they are what the run will check.

```md
- [ ] Exporting a city named `Coeur d'Alene` succeeds.
- [ ] The name in the exported file keeps its apostrophe.
```

Approve the text and the label `ai/ready`, which says that you vouch for the
issue. If the skill proposes `ai/needs-spec` instead, the work is too large or
too unclear for this path: go to [step 6](#6-hand-over-a-specification).

## 3. Start the run

From your project, with no uncommitted change, open Claude Code in the sandbox,
without permission prompts:

```console
nono run --allow-cwd --profile pfb-claude -- claude --dangerously-skip-permissions
```

Never use `--dangerously-skip-permissions` outside the sandbox. Then, with the
number of your issue:

```console
/pfb-run #51
```

The start gate checks the issue and your checkout first. If it refuses, it lists
every reason and how to fix each one, and has changed nothing.

## 4. Let it work

The run shows its brief, what it understood and plans to do, and goes on without
waiting. Take a minute to read it (`Ctrl+O` expands the output): this is the
cheapest moment to correct a misunderstanding. Write to the run as you would to
a colleague, now or later, and it passes your correction on.

Then you can leave. The run names each step as it starts:

| Step             | What happens                                                           |
| :--------------- | :--------------------------------------------------------------------- |
| Implementation   | An agent writes the change and its tests, and commits them on a branch |
| Review and fixes | Another agent sorts the findings of a review; the first one fixes them |
| Acceptance check | A third agent runs the software to check each criterion                |

Our first two real runs took about 40 minutes each, 30 of them for the
acceptance check, which included a benchmark. They cost $4.20 and $6.85 at API
prices. A run stops once it has cost more than $10; to choose another limit,
write `/pfb-run --limit 5 #51`.

## 5. Take over

### It finished

The sandbox refuses every push, so the run ends with a block of commands. Read
it, then run it in a terminal outside the sandbox: it pushes the branch, opens
the draft pull request and updates the issue's label. Outside the sandbox, the
run asks you before it pushes, then does the rest itself.

[This pull request](https://github.com/PeopleForBikes/brokenspoke-analyzer/pull/1429)
came from a real run. In yours, read in this order:

1. **Decisions**: what the run chose alone, three choices at most. Do you agree?
2. **Left for a person**: what it could not settle.
3. **Acceptance check**: the evidence for each criterion. "Not run" does not
   mean "passed".

The run may also have filed issues, labeled `ai/authored`, for older problems it
came across. Read them before anyone works on them.

The label `review/agent` means that the agents left nothing to fix, not that the
change is approved. Review it as in
[the first tutorial](@/pfb-sdld/tutorial.md#5-open-and-review-the-pull-request):
start `/pfb-review` in a new session, and ask a teammate to read the code.
Merging is always a person's decision.

### It stopped

A run stops rather than guess. It pushes nothing, keeps its work in your
checkout, and comments on the issue with the reason and what to do next. The
usual cases:

| Why it stopped                                       | What to do                                               |
| :--------------------------------------------------- | :------------------------------------------------------- |
| The work is too large for an issue                   | `/pfb-spec-new <issue URL>`                              |
| It needs a decision that is yours to make            | Answer with `/pfb-issue <issue URL>`, then run it again  |
| The cost limit, failing tests, or problems left over | `/pfb-implement <issue URL>`, which continues its branch |

## 6. Hand over a specification

Once a small run has gone well, try a feature. Write the specification as in
[the first tutorial](@/pfb-sdld/tutorial.md#2-write-the-specification), with the
same review by a senior engineer: it is the last time a person steers the work.

Then, instead of implementing it, merge it into the default branch in a pull
request of its own. Do not name that branch after the folder: the run needs the
name `0007-geojson-export`, and refuses to start when it is taken. Update your
default branch, then:

```console
/pfb-run --limit 20 specs/0007-geojson-export
```

The run works through `tasks.md`, then checks every criterion of
`requirements.md`. The higher limit leaves room for that. Steps 4 and 5 are the
same, with two differences:

- if it stops, continue with `/pfb-spec-implement specs/0007-geojson-export`,
  after `/pfb-spec-update` when the specification itself is wrong. If the
  specification names no issue, the reason is in the session, not in a comment;
- before merging,
  [keep what was learnt](@/pfb-sdld/tutorial.md#6-keep-what-you-learnt-then-merge)
  with `/pfb-learning`.

## Next steps

- [Autonomous runs](@/pfb-sdld/autonomous-runs.md): every rule of the start
  gate, the limits and the report, and `--auto`, which only implements.
- [Acceptance checks](@/pfb-sdld/acceptance-checks.md#checks-of-your-own): add
  your project's own checks to each run.
- [Security](@/pfb-sdld/security.md#autonomous-runs): what a run can do without
  a person, and what stops it.
