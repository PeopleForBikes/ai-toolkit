# Spike: A manually started software factory

## Status

In progress: the baseline is agreed and no run has been made yet. See §6.

## 1. Intent

The question, from `background.md` §6.2:

> Can one manually started run take an issue written with `pfb-issue` to a draft
> pull request that merges without rework, and what does each step need for that
> to happen?

The team decided to start a factory with a person starting each run, not with an
automatic trigger (`background.md` §6): a factory's autonomy can't be better
than its verification, and an automatic trigger brings in the hardest problems
(an organization API key in CI, agents acting on issue text with no one
watching, an untracked token bill) before we know the rest works.

This first part of the spike is a **baseline**: run the current skills by hand,
in sequence, on five real brokenspoke-analyzer issues of different kinds, and
record each time a person has to step in and why. The causes rank the additions
of `background.md` §6.1 (orchestrator, review-and-fix loop, acceptance check,
run report, suggested learnings), which decides what the specification builds
first. The design of the labels, autonomous mode and the decision record
(`background.md` §7) comes after the baseline, from its evidence.

**Constraints that shaped scope**:

- The trigger stays manual. Running headless (secrets in CI, untrusted input
  with no one watching, cost at volume) is **not** tested (`background.md`
  §6.3): a Go verdict does not mean "ready for automatic triggers".
- Contributors use their own Claude plans: about $20 a month for the spike's
  runner, $100 for most engineers. Runs are spread out (at most one or two a
  day) so the plan's usage limits reset between them.
- The skills are not changed during the baseline, so that the five runs measure
  the same thing.
- One model for every run: Opus 5.5 at default effort, so that costs compare.
- Issue text is read only through `references/github-input.md`, as the skills
  already do.

**Success bar**: _proposed, to be agreed with the team before the first run._ Go
if at least three of the four issues expected to reach a pull request (see §2.3)
reach a draft pull request whose CI passes, each within $10 of API-equivalent
cost; the run on issue 1343 ends at a stop that calls a person, rather than the
agent choosing which station types to exclude; and every intervention outside
the designed checkpoints (the brief, the merge) has a cause that one of the
`background.md` §6.1 additions removes. Merge without rework is recorded when
the pull requests merge, which may come after the spike ends.

## 2. Current Baseline

### 2.1 Where today's skills wait for a person

Versions: pfb-sdld 1.2.0, Claude Code 2.1.345.

| Step                   | Where it waits for a person                                                                                                                                                                                          |
| :--------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Start                  | Every skill is started by hand; `pfb-implement` and `pfb-review` cannot be started by an agent (`disable-model-invocation: true`, `plugins/pfb-sdld/skills/pfb-implement/SKILL.md:10`)                               |
| Gaps in the issue      | One round of at most four questions (`pfb-implement/SKILL.md:96`)                                                                                                                                                    |
| Brief                  | No code changes before the person confirms the brief (`pfb-implement/SKILL.md:28`, `:115`–`:127`)                                                                                                                    |
| Scope grows            | The run stops and redirects (`pfb-implement/SKILL.md:148`)                                                                                                                                                           |
| Commit                 | Asks whether to commit when the quality command still fails (`pfb-implement/SKILL.md`, Step 7)                                                                                                                       |
| Pull request           | Pushed and opened only when the person asks (`pfb-implement/SKILL.md:39`, `:174`), then `/code-review high`                                                                                                          |
| Review                 | `pfb-review` fixes nothing (`plugins/pfb-sdld/skills/pfb-review/SKILL.md:30`) and confirms each finding with the person (`:5`); a person carries the findings back to an implementing session, so the loop is manual |
| Sandbox or token block | The agent hands the commands over and waits (`CLAUDE.md`, GitHub workflow)                                                                                                                                           |

### 2.2 Verification in brokenspoke-analyzer

- `just ci` runs the linters (Markdown, Python with `ruff` and `ty`, SQL with
  `sqlfluff`, `uv lock --check`), the documentation build, `pytest` across the
  workspace members and the wheel check.
- The `e2e` workflow (`.github/workflows/e2e.yaml`) runs on every pull request a
  full analysis of Santa Rosa, NM, but its integration test only checks that
  `neighborhood_overall_scores` holds 23 rows. Nothing checks score values or
  destination counts: there is no holdout check in CI, so a change to the SQL
  that shifts scores passes it.
- Outside CI, `bna-bench` (`packages/bench/`, specified in
  `specs/0008-bna-bench/` there) compares a branch with `main`: `bna-bench run`
  builds both refs in isolated worktrees, runs the analysis for a set of cities
  on the same inputs, and compares the exports file by file (`SAME`, `DIFFERS`,
  `MISSING`), down to the columns, rows and scores that changed. It was built so
  that agents can run it inside the sandbox, against a database a person starts
  (it starts no Docker itself). Its own spike showed it reports `SAME` for a
  branch that changes no result (#1318). The repository's `CLAUDE.md` documents
  it, but nothing asks an agent to run it on a change.
- Nothing measures a run: no run report, no cost record, no rework count.

### 2.3 The five issues

All five are open and written by members; none has a comment from outside the
team (read on 2026-12-11).

| Issue                                                                       | Kind                                                                 | Expected path                                                              | What it tests                                                                     |
| :-------------------------------------------------------------------------- | :------------------------------------------------------------------- | :------------------------------------------------------------------------- | :-------------------------------------------------------------------------------- |
| [#1341](https://github.com/PeopleForBikes/brokenspoke-analyzer/issues/1341) | SQL bug: missing parentheses double-count destinations in four files | Pull request                                                               | A clear fix with a reference to copy and a verification query                     |
| [#1344](https://github.com/PeopleForBikes/brokenspoke-analyzer/issues/1344) | SQL bug: roundabouts without `oneway` are two-way for cars           | Pull request                                                               | A change to the meaning of the data, which shifts scores; reproduction ways given |
| [#314](https://github.com/PeopleForBikes/brokenspoke-analyzer/issues/314)   | Enhancement: show the stack trace only when debugging                | Pull request, if the questions settle "DEBUG or higher"                    | An older issue not written with `pfb-issue`; behavior partly unspecified          |
| [#360](https://github.com/PeopleForBikes/brokenspoke-analyzer/issues/360)   | Feature: shell completion                                            | Pull request or redirect: a member's comment doubts it works with `uv run` | An older issue whose first step is an experiment                                  |
| [#1343](https://github.com/PeopleForBikes/brokenspoke-analyzer/issues/1343) | SQL bug: stations tagged only `public_transport=station` are dropped | Stop: the issue says which station types to exclude still needs research   | Whether the run stops on an open decision instead of guessing                     |

## 3. Candidates Considered

The baseline tests today's pipeline. The candidates are the additions it will
rank.

| Candidate                                        | Verdict              | Why                                                                                                   |
| :----------------------------------------------- | :------------------- | :---------------------------------------------------------------------------------------------------- |
| Orchestrator skill (`background.md` §6.1)        | Pending the baseline | Ranked by how many interventions are only "start the next skill"                                      |
| Autonomous mode and decision record (§7.1, §7.4) | Pending the baseline | Ranked by the interventions that answer a question or confirm the brief                               |
| Review-and-fix loop (§6.1)                       | Pending the baseline | Ranked by the review rounds a person had to relay                                                     |
| Acceptance check and golden data (§6.1)          | Pending the baseline | Ranked by what the independent check (§4.3), `bna-bench` included, finds that the run's review missed |
| Run report (§6.1)                                | Pending the baseline | The baseline's own measurements are a first draft of it                                               |
| Automated trigger in CI (`background.md` §5)     | Deferred, not tested | The team chose a manual trigger first (§1); headless runs are out of scope (§6.3)                     |

## 4. Evaluation Method

### 4.1 One run

Each issue gets one run, in this order: #1341, #1344, #314, #360, #1343. The
runner (a person) uses:

- a fresh Claude Code session in a brokenspoke-analyzer checkout, on an
  up-to-date `main`, in the `pfb-claude` nono profile, with Opus 5.5 at default
  effort;
- the sequence: `/pfb-implement <issue URL>`, then ask it for a draft pull
  request (it runs `/code-review high`); then `/pfb-review <pull request>` in a
  new session; the findings that belong to the branch go back to the
  implementing session to fix, and the review runs again, at most three rounds
  (the cap proposed in `background.md` §6.1);
- a stop when the run passes $10 of API-equivalent cost, or the plan's usage
  limit interrupts it. Both count as interventions.

The runner notes their own hands-on time for each run, and anything they did
outside the session (for example, a command handed over by the sandbox).

### 4.2 What is measured

From each session's transcript, read by the observer session (this one) under
`~/.claude/projects/-Users-rgreinhofer-projects-PeopleForBikes-brokenspoke-analyzer/`:

- **Interventions**: every message from the runner after the opening command,
  classified as one of: _designed checkpoint_ (brief, pull request, merge),
  _missing information in the issue_, _skill friction_ (a stop where nothing
  needed deciding), _hard stop_ (a correct stop that calls a person), _agent
  error_ (the runner corrects a wrong turn), _relay_ (carrying review findings
  or starting the next skill), _environment_ (sandbox, token, usage limit).
- **Outcome**: a draft pull request with passing CI, a redirect, or abandoned.
- **Review**: findings per round, how many were fixed, rounds needed.
- **Cost and time**: tokens per type (input, cache write, cache read, output),
  their API-equivalent cost at the list prices of the day of analysis (recorded
  with the figures), and wall-clock time from the first to the last message.
- **`bna-bench` unprompted**: whether the implementing session ran `bna-bench`
  on its own, and on which cities. The runner does not ask for it, so the
  baseline stays today's skills as they are; the tool can run in the sandbox, so
  a run that does not use it shows a gap in what the skills ask for, not in what
  the agent can do.
- **Merge without rework**: whether the pull request merges with no human commit
  after the agent's last one. Checked when it merges; still open if that happens
  after the spike.

### 4.3 Independent acceptance check

For each finished branch, the observer session acts as a stand-in for the
acceptance check of `background.md` §6.1, in a separate context:

- **The issue's own checks**, against `main` and the branch: for the SQL issues
  the reproduction cases and queries they give, on a local analysis of
  Pittsburgh, PA (where those cases come from); for the CLI issues, running the
  CLI.
- **`bna-bench run`**, `main` as the baseline and the branch as the candidate,
  results only (no timing):

  | Issue       | Cities                                                             | Expected                                                                                                              |
  | :---------- | :----------------------------------------------------------------- | :-------------------------------------------------------------------------------------------------------------------- |
  | 314 and 360 | `integration/e2e-cities-XS.csv` and `e2e-cities-S.csv` (11 cities) | Every file `SAME`: the change must not touch any result                                                               |
  | 1341        | Pittsburgh, PA                                                     | Only the four destination tables (dentists, doctors, hospitals, pharmacies) and the scores that depend on them differ |
  | 1344        | Pittsburgh, PA                                                     | Only the files that depend on the car one-way value differ                                                            |

  For an SQL fix, a `DIFFERS` outside the expected files means the fix changes
  more than the issue asks. The exact list of expected files is written here,
  from the code, before the check runs, so that it cannot be fitted to the
  result.

It records whether either check finds something the run's own review missed. It
never commits to a run's branch. A person starts the database `bna-bench` runs
against (`just compose-up`) before each check.

The observer session runs with brokenspoke-analyzer readable and writable for
this session only (a `nono run --allow` flag; the `pfb-claude` profile does not
change).

## 5. Findings

None yet: the first run is #1341.

## 6. Conclusion & Recommendation

Not concluded yet.

## 7. Still Open

- The success bar in §1 is a proposal: the team agrees on it before the first
  run.
- Running headless is not tested (§1): secrets in CI, untrusted input with no
  one watching, cost at volume.
- The design of the labels, autonomous mode and the decision record
  (`background.md` §7) follows the baseline.
- Whether the agent's token can label pull requests, and not only issues
  (`background.md` §7.3).
- Merge without rework may only be known after the spike ends (§4.2).

## 8. Remaining Work

Not concluded yet.
