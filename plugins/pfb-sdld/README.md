# The `pfb-sdld` plugin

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
project of your own, read [Adopting the skills](docs/adopting.md).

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

## Documentation

- [Typical workflow](docs/workflow.md): how the skills fit together, from an
  idea to a merged pull request.
- [The skills in detail](docs/skills.md): examples, and what each skill does and
  asks.
- [Autonomous runs](docs/autonomous-runs.md): `--auto` and `/pfb-run`, their
  start gate, cost limit and report.
- [The agents](docs/agents.md): the three agents some skills start, what each
  may do, and why they are separate.
- [Acceptance checks](docs/acceptance-checks.md): how `/pfb-verify` checks a
  change by running it, and how a repository declares checks of its own.
- [Conventions](docs/conventions.md): the `specs/` folders and the labels the
  skills rely on.
- [Adopting the skills in a project](docs/adopting.md): what to add to a
  repository and its `CLAUDE.md`.

What the skills may do on your machine and on GitHub is described in
[SECURITY.md](../../SECURITY.md).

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
