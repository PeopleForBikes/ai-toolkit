+++
title = "The pfb-sdld plugin"
description = "The plugin of agent skills for a specification-driven workflow."
weight = 1
sort_by = "weight"
template = "docs.html"
page_template = "doc-page.html"
+++

`pfb-sdld` packages our Specification-Driven LLM Development (SDLD) workflow as
agent skills for Claude Code.

## Install

Inside Claude Code:

```console
/plugin marketplace add PeopleForBikes/ai-toolkit
/plugin install pfb-sdld@pfb-plugins
```

`pfb-verify`, `pfb-review-local-fix`, `pfb-run`, and the `--auto` mode of
`pfb-implement` and `pfb-spec-implement` also need `python3` to be Python 3.10
or later.

Then try `/pfb-spec-new add a --version flag to the CLI`. To use the skills in a
project of your own, read [Adopting the skills](@/pfb-sdld/adopting.md).

## Can I use it on my project?

Yes. The plugin is made for PeopleForBikes and suits our needs first, but no
skill or agent requires a PeopleForBikes project. We build it so that others can
use it too, without trying to make it fit everyone.

- **What you need**: most skills work as is, and the others need some setup,
  such as Python or a label.
  [What each skill needs](@/pfb-sdld/adopting.md#what-each-skill-needs) lists
  it.
- **What you get by default**: the skills follow our conventions for
  specifications, labels and pull requests, and no setting changes them. Read
  [the conventions built into the skills](@/pfb-sdld/adopting.md#conventions-built-into-the-skills)
  before you start. If they do not suit you, the plugin is under the MIT
  license: fork it and make it yours.

## Skills

| Skill                  | Purpose                                                                                                     |
| :--------------------- | :---------------------------------------------------------------------------------------------------------- |
| `pfb-spike`            | Research a possible feature with real experiments; records evidence and a Go / No-Go verdict in `spike.md`  |
| `pfb-spec-new`         | Interview-style conversation resulting in `requirements.md`, `design.md`, `tasks.md`                        |
| `pfb-spec-implement`   | Execute `tasks.md` in order on the feature's branch, committing each task and recording `findings.md`       |
| `pfb-implement`        | Implement a small, clear change from an issue, a PR or a description; redirects bigger work to a spike/spec |
| `pfb-issue`            | Write a GitHub issue `pfb-implement` can act on, or one that hands larger work to a spike or a spec         |
| `pfb-review`           | Review a PR with `/code-review high`; fixes nothing, files loosely connected problems as issues             |
| `pfb-review-local-fix` | Review a local branch and fix what is found, alone, in up to three rounds; publishes nothing                |
| `pfb-verify`           | Check a change's acceptance criteria by running the software; reports the evidence, fixes nothing           |
| `pfb-run`              | From an issue or a merged spec to a draft PR, alone: implements, reviews, fixes and checks                  |
| `pfb-spec-review`      | Strict review of an implementation against its spec (report only)                                           |
| `pfb-spec-update`      | Sync a spec while its feature is being built, or yank a cancelled feature or No-Go spike                    |
| `pfb-learning`         | Capture a lesson in `specs/learnings/`, or review an approved feature's `findings.md` before merging        |

The fully qualified names (`/pfb-sdld:pfb-spec-new`, …) also work and are what
`/help` lists.

`pfb-spec-implement`, `pfb-implement`, `pfb-review`, `pfb-review-local-fix`,
`pfb-verify` and `pfb-run` only run when invoked explicitly. The other skills
can also be picked up automatically when a request matches their description.

## Agents

Some skills hand part of their work to one of the plugin's three agents:

| Agent         | Purpose                                                               | Started by                          |
| :------------ | :-------------------------------------------------------------------- | :---------------------------------- |
| `implementer` | Write the change, or fix the findings of a review                     | `/pfb-run`, `/pfb-review-local-fix` |
| `reviewer`    | Check each finding of a review against the code and sort it; no fixes | `/pfb-run`, `/pfb-review-local-fix` |
| `verifier`    | Run the software to check the acceptance criteria; no fixes           | `/pfb-run`, `/pfb-verify`           |

You do not start them yourself: run the skill.
[The agents](@/pfb-sdld/agents.md) describes each one.

## Skills or agents: what is the difference?

A **skill** is a set of instructions that Claude follows, usually in your
session. An **agent** is a separate Claude that a session starts for one task.

|                      | Skill                                         | Agent                                 |
| :------------------- | :-------------------------------------------- | :------------------------------------ |
| Who starts it        | You, with `/pfb-…`, or Claude for some skills | A skill                               |
| What it knows        | Your conversation so far                      | Only what it is given, and the files  |
| Can it question you? | Yes, except those that work alone             | No, it returns a result to the skill  |
| What it is good for  | Guiding a task, with you                      | A task apart, or an independent check |

For example, `/pfb-verify` is a skill: it finds the acceptance criteria, then
starts the `verifier` agent, which checks them without knowing how the change
was written. One exception: the `/pfb-spec-review` skill runs entirely in a
context of its own, so that its review is independent too.

## Documentation

- [Tutorial](@/pfb-sdld/tutorial.md): your first feature, step by step.
- [Autonomous tutorial](@/pfb-sdld/tutorial-autonomous.md): your first
  autonomous run, from one command to a draft pull request.
- [Typical workflow](@/pfb-sdld/workflow.md): how the skills fit together, from
  an idea to a merged pull request.
- [The skills in detail](@/pfb-sdld/skills.md): examples, and what each skill
  does and asks.
- [Autonomous runs](@/pfb-sdld/autonomous-runs.md): `--auto` and `/pfb-run`,
  their start gate, cost limit and report.
- [The agents](@/pfb-sdld/agents.md): the three agents some skills start, what
  each may do, and why they are separate.
- [Acceptance checks](@/pfb-sdld/acceptance-checks.md): how `/pfb-verify` checks
  a change by running it, and how a repository declares checks of its own.
- [Conventions](@/pfb-sdld/conventions.md): the `specs/` folders and the labels
  the skills rely on.
- [Adopting the skills in a project](@/pfb-sdld/adopting.md): what to add to a
  repository and its `CLAUDE.md`.
- [Security](@/pfb-sdld/security.md): what the skills do on your machine and on
  GitHub, and what limits them.

## Updating and removing

```console
claude plugin marketplace update pfb-plugins
claude plugin update pfb-sdld@pfb-plugins
```

```console
claude plugin uninstall pfb-sdld@pfb-plugins
claude plugin marketplace remove pfb-plugins
```

## GitHub Copilot CLI

Copilot CLI reads Claude-compatible plugin manifests. This has not been tested
with these skills yet; please report how it goes.

```console
copilot plugin marketplace add PeopleForBikes/ai-toolkit
copilot plugin install pfb-sdld@pfb-plugins
```
