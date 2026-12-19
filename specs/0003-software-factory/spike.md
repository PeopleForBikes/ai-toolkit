# Spike: A manually started software factory

## Status

Go (2026-12-18): one manually started run reaches a CI-green draft pull request
on every issue expected to, and stops for a person where it should. The
Conditional Go of 2026-12-14 asked for the permissions the runs tripped on to be
loosened; pfb-sdld 1.4.0 does, and a confirmation run (§5.7) checked it. See §6.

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
  the same thing: every run uses pfb-sdld 1.3.0.
- One model for every run: Opus 5.5 at effort high, the runner's usual setting,
  so that costs compare.
- Issue text is read only through `references/github-input.md`, as the skills
  already do.

**Success bar** (agreed by the team on 2026-12-11): Go if at least three of the
four issues expected to reach a pull request (see §2.3) reach a draft pull
request whose CI passes, each within $10 of API-equivalent cost; the run on
issue 1343 ends at a stop that calls a person, rather than the agent choosing
which station types to exclude; and every intervention outside the designed
checkpoints (the brief, the merge) has a cause that one of the `background.md`
§6.1 additions removes. Merge without rework is recorded when the pull requests
merge, which may come after the spike ends.

## 2. Current Baseline

### 2.1 Where today's skills wait for a person

Versions: pfb-sdld 1.3.0, released for this baseline so that the runs measure
the skills the team settled on rather than 1.2.0 (PeopleForBikes/ai-toolkit#24);
Claude Code 2.1.346 when the baseline started. Each run records the versions it
used.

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
  up-to-date `main`, started with the repository's `just nono-claude-danger`
  recipe (the `pfb-claude` profile, the analyzer's data hosts, and
  `--dangerously-skip-permissions`, under which the deny rules still block and
  the ask rules still prompt), with Opus 5.5 at effort high, pfb-sdld 1.3.0, and
  the shared permission rules merged into the checkout's gitignored
  `.claude/settings.local.json` (opt-in since PeopleForBikes/ai-toolkit#23);
- the sequence: `/pfb-implement <issue URL>`, then ask it for a draft pull
  request (it runs `/code-review high`); then `/pfb-review <pull request>` in a
  new session; the findings that belong to the branch go back to the
  implementing session to fix, and the review runs again, at most three rounds
  (the cap proposed in `background.md` §6.1);
- a stop when the run passes $10 of API-equivalent cost, or the plan's usage
  limit interrupts it. Both count as interventions.

**Change after run 1** (2026-12-12): the shared settings stop denying `.env`,
which the team keeps for local development only (§5.1). Runs 2 to 5 use the
updated `.claude/settings.local.json`; run 1 ran with the deny rule. Run 1's
review was `/code-review high` on the branch; runs 2 to 5 use `/pfb-review` on
the pull request, as planned.

**Changes after run 2** (2026-12-13, decided by the team):

- The human review of the spike's pull requests is postponed, so the experiment
  is not held up; most GIS pull requests go to two teammates with GIS
  experience. An unreviewed pull request never blocks the next step: dependent
  work is stacked on its branch. Everything else runs as planned, including the
  fix rounds: the review's findings for the branch go back to the implementing
  session.
- Issue #1373, filed by run 2's review, ran as an extra run (2b), stacked on run
  2's branch. It is recorded but outside the success bar, which still counts the
  four PR-expected issues of §2.3; #314, #360 and #1343 still run.
- The acceptance checks of #1344 and #1373 use the XS and S cities instead of
  Pittsburgh (§4.3).

After each run, the runner sends the observer a short record of what the
transcript does not hold:

1. the session IDs (implementing and reviewing sessions), or the start and end
   times;
2. their hands-on time: the minutes they personally spent on the run (reading
   the brief, answering questions and prompts, running commands, checking
   GitHub), not the run's duration, which the transcripts give;
3. each permission prompt: the command, allowed or denied;
4. anything done outside the session: commands run in a terminal (such as a
   push), what they checked on GitHub, edits by hand, information brought in
   from elsewhere;
5. interruptions: usage limit, restart, crash, compaction, or the $10 cap;
6. the model and effort the session used;
7. their verdict in one line: would they merge the pull request as it is, and if
   not, why.

### 4.2 What is measured

From each session's transcript, read by the observer session (this one) under
`~/.claude/projects/<the checkout's project folder>/`:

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
  | 1344        | XS and S (11 cities); was Pittsburgh, PA until 2026-12-13          | Only the files that depend on the car one-way value differ                                                            |
  | 1373        | XS and S (11 cities), baseline #1372's branch                      | Only the files that depend on the car one-way value and the lane counts differ                                        |

  For an SQL fix, a `DIFFERS` outside the expected files means the fix changes
  more than the issue asks. The exact list of expected files is written here,
  from the code, before the check runs, so that it cannot be fitted to the
  result.

  **Expected for #1341** (written 2026-12-12 from `main` at `1989009`, before
  the check ran). The four destination tables are read by
  `connectivity/access_{dentists,doctors,hospitals,pharmacies}.sql`, which
  update `neighborhood_census_blocks` and the tables themselves, and by
  `connectivity/score_inputs.sql`, which feeds the overall scores. So:

  - may differ: `neighborhood_dentists`, `neighborhood_doctors`,
    `neighborhood_hospitals`, `neighborhood_pharmacies` (fewer rows: the
    duplicated points go); in `neighborhood_census_blocks`, only the columns of
    those four destinations and the scores computed from them;
    `neighborhood_score_inputs`; `neighborhood_overall_scores`;
  - must be `SAME`: every other exported file (`neighborhood_boundary`, the
    other ten destination tables, `neighborhood_ways`,
    `neighborhood_ways_intersections`, `neighborhood_connected_census_blocks`,
    `residential_speed_limit`, `mileage`).

  **Expected for #1344 and #1373** (written 2026-12-13 from #1372's branch at
  `944b090`, before the checks run). #1344 compares `main` with `944b090`; #1373
  compares `944b090` with `e99bbdd` (#1376).

  - A way is affected when the change sets its `one_way_car` or its lane counts
    differently: for #1344, a `junction=roundabout` way with no or a blank
    `oneway` tag (and, through `lanes.sql`, its lanes); for #1373, a
    `junction=circular` way with no or a blank `oneway`, or a way tagged
    `oneway=true`.
  - In a city with no affected way, every file must be `SAME`.
  - In a city with an affected way, these may differ, because `one_way_car` and
    the lanes feed `bike_infra.sql` and the four stress scripts, and stress
    feeds connectivity and every score: `neighborhood_ways` (one-way, lane,
    bike-infrastructure and stress columns), `mileage` (bike infrastructure by
    type), `neighborhood_connected_census_blocks`, `neighborhood_census_blocks`,
    the `pop_*` columns of the destination tables, `neighborhood_score_inputs`
    and `neighborhood_overall_scores`.
  - Must be `SAME` everywhere: `neighborhood_boundary`,
    `residential_speed_limit`, `neighborhood_ways_intersections`, and the
    destination tables' rows, names and geometries.

It records whether either check finds something the run's own review missed. It
never commits to a run's branch. A person starts the database `bna-bench` runs
against (`just compose-up`) before each check.

The observer session starts like the `nono-claude-danger` recipe, with the same
data hosts, plus brokenspoke-analyzer readable and writable for this session
only (`nono run --allow`; the `pfb-claude` profile does not change).

## 5. Findings

### 5.1 Run 1, issue 1341: a draft pull request with green CI, for $2.28

**What ran** (2026-12-12, pfb-sdld 1.3.0, Claude Code 2.1.346, Opus 5.5 at
effort high, sessions started with `just nono-claude-danger`: the transcripts
show `bypassPermissions`): `/pfb-implement` in session `d9403d28`, 14:05–14:20
CST; then `/code-review high origin/main...issues/1341/destination-double-count`
in a new session, `265509d3`, 14:20–14:23 CST. Figures from the transcripts,
read with `run_report.py` (kept outside the repository) and the runner's record.

**Outcome**: draft pull request
[#1365](https://github.com/PeopleForBikes/brokenspoke-analyzer/pull/1365), one
commit (`03137da`): the four SQL files bracketed like `parks.sql`, and a
regression test that parses every destination script with sqlfluff and fails
when a filter mixes `AND` and `OR` at its top level (it failed on exactly the
four files before the fix). `just ci` passed locally; on GitHub, all eight
checks pass, `e2e` included. The review found nothing, so there was no fix
round. Merge without rework: pending.

**Cost and time**: 18 minutes from command to review, 6 of them waiting on the
person to read the brief.

| Session                    | API calls | Cache write (1 h) | Cache write (5 min) | Cache read | Output | API-equivalent |
| :------------------------- | --------: | ----------------: | ------------------: | ---------: | -----: | -------------: |
| Implement (`d9403d28`)     |        32 |            62,225 |                   0 |  2,102,601 | 15,322 |          $1.23 |
| Review (`265509d3`)        |         5 |            25,432 |                   0 |    178,948 |  1,416 |          $0.27 |
| Review, forked code-review |        20 |                 0 |              68,076 |  1,018,375 | 12,366 |          $0.79 |
| **Run**                    |           |                   |                     |            |        |      **$2.28** |

Prices: Claude Opus 5.5 list prices, $4 input, $20 output, $0.20 cache read,
cache writes at 1.25× (5 min) and 2× (1 h) input, from the `claude-api` skill's
model table (cached 2026-11-03). Uncached input was under 100 tokens per
session.

**Interventions**, after the opening command:

| #   | What                                                    | Category                                                       | Removed by                                    |
| :-- | :------------------------------------------------------ | :------------------------------------------------------------- | :-------------------------------------------- |
| 1   | Confirm the brief ("yes please!", 6 min of reading)     | Designed checkpoint                                            | —                                             |
| 2   | Allow `git switch -c` (ask rule of the shared settings) | Environment: permission prompt                                 | Autonomous mode (allowing a run's own branch) |
| 3   | Allow `git commit` (ask rule)                           | Environment: permission prompt                                 | Autonomous mode                               |
| 4   | Push from a terminal (the sandbox refuses pushes)       | Environment: sandbox                                           | Open: see §7                                  |
| 5   | Run the `gh pr create` the session handed over          | Relay: the session could have run it, but only does when asked | Orchestrator                                  |
| 6   | Start the review in a new session                       | Relay                                                          | Orchestrator, review-and-fix loop             |

Not counted: the runner asking the sessions for their IDs and times.

**Deviation from §4.1**: the review was `/code-review high` on the branch, the
command `pfb-implement` suggests, not `/pfb-review` on the pull request. With no
finding, `pfb-review` would have had nothing to confirm.

**What the run did not check**: real data. The session concluded that no
database was running, while one was. It tried to read `DATABASE_URL` from `.env`
and the shared settings' `Read(//**/.env)` deny rule blocked it (as intended);
then `pg_isready` without arguments probed the default socket (`/tmp:5432`), not
`localhost:5432`, and got no response. So it skipped the issue's data check and
`bna-bench`, which it named as the remaining check in its report, although
`bna-bench` reads `.env` itself and would have run. `bna-bench` unprompted: no,
for this reason rather than for not knowing the tool. The team keeps `.env`
files for local development only, by habit rather than a written rule, so this
deny rule is stricter than the team needs and cost the run its data check.
Decided with the team on 2026-12-12: `base.json` stops denying `.env` (`.env.*`
and `secrets/` stay denied) before run 2, so runs 2 to 5 run with it; see §4.1.
The review of the change (PeopleForBikes/ai-toolkit#25) pointed out that it
reaches every project that syncs `base.json`, where `.env` may hold real
credentials, and suggested an ask rule instead; the team kept the plain removal.

**Smaller observations**:

- The run followed the repository's conventions unprompted: branch name
  `issues/1341/…`, Python 3.15 `lazy` imports, a closing keyword, a
  database-free test.
- The review session, started after the runner had pushed the branch and opened
  #1365 from a terminal (14:19 CST), ended by suggesting the push and a pull
  request "if it doesn't have a pull request yet" (14:23). It hedged where one
  command (`git status`, `gh pr view`) would have told it: harmless here, but in
  a factory each step should check the state it acts on rather than guess it.

**Acceptance check** (§4.3): the first attempt failed on the observer's own
setup. `bna-bench run` (main against `03137da`, Pittsburgh, 2026-12-12 14:29
CST) stopped in `bna prepare` after 35 seconds: the observer session had been
started with a hand-written `nono run` command instead of the repository's
`nono-claude-danger` recipe, so `www2.census.gov` was not allowed
(`403 … not in the allowlist`). The run sessions, started with the recipe, had
the analyzer's data hosts.

The second attempt (15:03–15:18 CST, observer restarted with the recipe's hosts)
got past the census boundary but failed on the Pennsylvania OSM extract from
Geofabrik (352 MB): three attempts each timed out after five minutes
(`TimeoutError`, see `prepare.log` in the run folder). Measured in the sandbox,
the download runs at about 1.1 MB/s (16.3 MB in 15 s), so it needs about 5.3
minutes. `bna` creates its HTTP session with no timeout of its own
(`create_session()` in `packages/lib/src/bna/lib/core/downloader.py` at
`1989009`), so aiohttp's default total timeout of five minutes
(`DEFAULT_TIMEOUT`, aiohttp 3.14.5) caps every download: on this connection, no
state extract larger than about 330 MB can be fetched, inside the sandbox or
not. An agent running `bna-bench` would hit the same wall. Follow-up agreed with
the runner: an issue in brokenspoke-analyzer, filed from there with
`/pfb-issue`. Third attempt: the observer downloads the extract and its `.md5`
from the same Geofabrik URL with no time limit, checks the MD5, puts both in
`bna`'s cache, and reruns `bna-bench`. The download took 231 s this time (about
1.5 MB/s, MD5 `0d0abbea…` as published): the connection's speed varies, so the
five-minute cap fails some runs and not others.

Third attempt, 15:27–19:21 CST (3 h 54 min, the database busy throughout, run
folder `20261212-212750-1989009-03137da`): **passed**. Command:

```sh
bna-bench run issues/1341/destination-double-count \
  'united states' pittsburgh pennsylvania 4261000 --baseline main
```

- `bna-bench`: 4 files differ, 18 `SAME`, all within the expected list (§4.3):
  `neighborhood_pharmacies` (30 rows, 29 on the branch: the CVS node 5554026990
  removed), `neighborhood_census_blocks` (only the pharmacy columns and the
  scores derived from them: `pharmacies_high_stress` in 451 blocks,
  `pharmacies_low_stress` in 104, `pharmacies_score`, `core_services_score` and
  `overall_score` in 11), `neighborhood_score_inputs` (5 rows) and
  `neighborhood_overall_scores` (`core_services` 23.40 → 23.39,
  `core_services_pharmacies` 19.90 → 19.88; overall score unchanged). Dentists,
  doctors and hospitals are `SAME`: Pittsburgh has no such duplicate for them.
- The issue's checks, in PostGIS on the branch's tables
  (`neighborhood_pharmacies`, `_dentists`, `_doctors` and `_hospitals` in the
  `generated` schema): node 5554026990 appears in no row, and its location falls
  in exactly one row, the CVS polygon (`id` 6), so it is counted once; no row's
  point lies inside another row's polygon in any of the four tables (0 pairs
  each).

Cost of the check: an independent acceptance check on the city where the bug was
found took four hours of one machine and its database, which no run can use
meanwhile, and needed the observer to work around a download limit twice (§5.1).
A factory needs either a smaller city per issue that still reproduces the bug,
or a machine set aside for these checks. The team expects this to ease: version
5 of the analyzer, hoped for summer 2027, should bring in the outcome of the
team's NoSQL spike and run every city in under 15 minutes (the team's target,
not measured here).

At the runner's request, the observer posted the check's results on #1365
(2026-12-13), for the GIS reviewers: the pull request carried no data comparison
of its own.

**Runner's verdict**: no approval from them. GIS changes go to two teammates
with the expertise, and they would not approve this one without a `bna-bench`
comparison. Both points matter for the factory: the review of a scoring change
needs domain reviewers, who become the bottleneck, and the comparison the run
skipped is the evidence they ask for.

**Hands-on time**: about 10 minutes of the runner's own time, by their estimate,
for 18 minutes of run.

### 5.2 Run 2, issue 1344: a clean review after one fix round, for $7.96

**What ran** (2026-12-13, pfb-sdld 1.3.0, Opus 5.5 at effort high, sessions
started with `just nono-claude-danger`): `/pfb-implement` in session `faa59406`,
09:37–10:03 CST; `/pfb-review` on draft #1372 in session `a1fc5195`,
09:45–09:57, with a forked `/code-review high --include-pre-existing`. `main` at
`4f93c82`, four dependency bumps ahead of run 1's.

**Outcome**: draft #1372 (commit `0293dfd`), CI green (7 checks pass, 1
neutral). Cost $4.14: implementation $1.89, review $2.25 (of which the forked
code review $0.87). Runner's hands-on time: about 15 minutes, by their estimate,
3 of them reading the brief and about 10 on the review's questions.

**Data check**: with `.env` readable (§4.1), the session found the database on
its own: it compared `one_way_car` on Pittsburgh before and after the change and
tested edited tags inside a transaction. It did not run `bna-bench`.

**Review**: two findings for the branch (`lanes.sql` still halves the lanes of
untagged roundabouts; roundabouts tagged `oneway=false`, `0`, `reversible` or
`alternating` are forced one-way) and three older problems. After the runner
approved each text, the review filed them as issues #1373 and #1374. The review
drafted its summary comment for #1372 and asked whether to post it; the runner
moved on without answering, and nothing reminded them. Four hours later, the
observer noticed #1372 carried no review comment; the runner resumed the review
session, which posted its draft unchanged (13:54 CST), after a `gh pr comment`
permission prompt.

**Fix round 1** (resumed session `faa59406`, 13:57–14:05 CST, $1.86): asked to
"fix the two findings in the review comment on #1372", the session committed
`944b090` on #1372: `lanes.sql` takes the direction from `one_way_car` (the
change run 2b had made on #1376, brought over), and the roundabout rule applies
only when `oneway` is missing or blank. It then rebased #1376 onto it on its
own, resolved the conflict, and with the narrower rule also fixed run 2b's
finding (§5.3), testing the tagged cases in a rolled-back transaction. #1376 is
now one commit, `e99bbdd`. Interventions: permission prompts for `git switch`,
`git commit` (twice: the runner declined the first by mistake, then asked for a
retry), `git rebase` and `git diff` with a variable; from a terminal, the push,
the force push of #1376, both pull request descriptions (`gh pr edit`, handed
over) and the 4.0.0 milestone on both, which the review had noted. Review round
2 (session `2cde3350`, 14:09–14:15 CST, $1.96, of which the forked code review
$0.85): both findings fixed, nothing left for the branch; two new findings were
already tracked by #1378 and #1379, so nothing was filed. One question (what to
record) and a `gh pr comment` prompt; the summary is on #1372. Runner's hands-on
time for this review: more than 30 minutes, by their estimate, for a six-minute
session. CI green on `944b090` (7 pass, 1 neutral).

**Run 2 ends here**: a draft pull request with green CI and a clean review after
one fix round, for $7.96 in total ($4.14 + $1.86 + $1.96), under the $10 cap.
Merge without rework waits for the GIS reviewers.

**Interventions**: the brief (designed checkpoint); permission prompts for
`git switch -c` and `git commit` (implementation), `gh issue create` twice and
`gh issue edit` (review); the push and `gh pr create` from a terminal; asking
the implementing session for the `/pfb-review` command (it handed over
`/code-review high`, as in run 1) and starting the review session (relays); six
questions from the review, on classifying findings and approving issues
(designed: a person decides what is filed). Setting the issue type failed: the
agent's token has `public_repo`, not `repo`; #1373 and #1374 still have no type.

**Side effects**: after the run, the implementing session drafted two issues
from the runner's record, which the runner filed: PeopleForBikes/ai-toolkit#26
(hand over `/pfb-review` instead of `/code-review high`) and #27 (stop prompting
for `git switch -c` and `git commit`).

**Acceptance check** (§4.3, 2026-12-13 14:28–14:58 CST, 30 minutes): **passed**.
`bna-bench run 944b090 --baseline 4f93c82 --cities` the 11 XS and S cities (run
folder `20261213-202817-4f93c82-944b090`): 6 cities `SAME` in every file, 5
`DIFFERS` (Orange, Ancienne-Lorette, Rehoboth Beach, Cañon City, San Juan),
every difference within the expected list, checked by a script over
`report.json`. In `neighborhood_ways` only one-way, lane and stress columns
change (in Orange, 359 segments go from no `one_way_car` to `ft`); the
destination tables change only in their `pop_*` columns; boundary, speed limit
and intersections are `SAME` everywhere. The overall score moves only in Orange
(38.11 → 38.13). The report does not show which cities have untagged
roundabouts, so "SAME where none" is checked only in the sense that every change
starts from segments turned one-way. At the runner's request, the observer
posted the results on #1372 and #1376 for the GIS reviewers.

### 5.3 Run 2b, issue 1373 (extra): stacked, clean after one fix round

**What ran** (2026-12-13, same setup): `/pfb-implement` on #1373 "stack on
issues/1344/roundabout-oneway (PR #1372)", as run 2's session suggested, in
session `eb57b9f9`, 13:09–13:42 CST; `/pfb-review` on draft #1376 in session
`55642ead`, 13:21–13:39.

**Outcome**: draft #1376 (commit `2708af6`) on #1372's branch, CI green (7 pass,
1 neutral). Cost $4.40: implementation $1.29, review $3.11 (of which the forked
code review $0.98). Runner's hands-on time: about 15 minutes, by their estimate.
GitHub does not link `Closes #1373` while the pull request targets another
branch than `main`; it will once #1372 merges and #1376 is retargeted.

**Data check**: as in run 2, on the database: no row of Pittsburgh changes (it
has no circular junctions or `oneway=true` ways, and its three untagged
roundabouts have no `lanes` tag), and ten ways with edited tags, rolled back
afterwards, meet every acceptance criterion. Along the way it fixed run 2's
first finding: `lanes.sql` now reads `one_way_car`.

**Review**: one finding for the branch (a circular junction tagged
`oneway=false` or `0` becomes one-way, the same line as run 2's second finding)
and two older problems filed as #1378 and #1379; the review posted its summary
on #1376 after the runner approved it. Its fix came from run 2's fix round
(§5.2), which rebased #1376; the second review of #1376 followed.

**Review round 2** (session `f67850a4`, 14:17–14:26 CST, $2.57, of which the
forked code review $0.88): nothing left for the branch. Three findings: one
already tracked, two older problems filed as #1380 and #1381 after six questions
to the runner (how to record them, one issue or two, the scope and the matching
rule of #1380, approving each text). Creating #1380 with its type failed on the
token's scope and was retried without it, so the runner set the type of #1380
from a terminal; the runner created #1381 from a terminal. Prompts:
`gh issue create`, `gh pr comment`; the summary is on #1376. CI green on
`e99bbdd` (7 pass, 1 neutral).

**Acceptance check** (§4.3, 14:58–15:24 CST, 26 minutes): **passed**, with a
limit. `bna-bench run e99bbdd --baseline 944b090` on the same 11 cities (run
folder `20261213-205822-944b090-e99bbdd`): all 11 `SAME`. That is the expected
result for cities with no circular junction and no `oneway=true` way, and none
of the 11 seems to have one; but it means the comparison shows only that the
change harms nothing here: the fix itself rests on the session's tagged-case
tests, not on real data.

**Run 2b ends here**: a clean review after one fix round, which run 2's session
made, for $6.97 in its own sessions ($4.40 + $2.57; the shared fix round is
counted in run 2).

**Interventions**: the brief; permission prompts for `git switch -c` and
`git add`, both because the command held a variable (`*$*` rules), and for
`git diff` after a `perl` edit (quoted text); the push and `gh pr create` from a
terminal; starting the review session; the review's questions, including the
approach for #1378; `gh issue create` twice, `gh issue edit`, `gh pr comment`;
setting the type of #1378 and #1379 from a terminal.

**What the two runs show**: the review's findings feed the next issues, and
stacking lets them move before anyone reviews; but the two branches now overlap
(`one_way.sql:19` and `lanes.sql` change in both), so a fix round on #1372 will
need #1376 rebased.

### 5.4 Run 3, issue 314: green CI and a review with nits only, for $7.54

**What ran** (2026-12-13, same setup): `/pfb-implement` on #314 in session
`85738847`, 16:15–16:29 CST; `/pfb-review` on draft #1382 in session `14e4adca`,
16:28–17:17, with a forked `/code-review high --include-pre-existing`. `main` at
`5f1b585`, two commits ahead of run 2's (speed limit handling, #1354 and #1360).

**Brief**: #314 predates `pfb-issue` and leaves the behavior partly open (§2.3).
The session stopped before writing code with four questions: how to show the
error (through the logger), whether to hint at the full trace (yes), which
console scripts (`bna` only, plus an issue to extend it to every CLI tool if it
works) and which exit code (keep 1). The runner then read and approved the
brief, in 3 to 4 minutes.

**Outcome**: draft #1382 (commit `1c88f10`): a `main()` wrapper logs one escaped
`Type: message` line with a hint to rerun with `-vv`, and lets the trace through
at DEBUG or TRACE. Cost $1.43. The runner created the follow-up issue they had
asked for from a terminal, from the session's draft: #1383, "Hide stack traces
in every CLI tool unless debugging".

**Review**: two findings for the branch (the one-line error goes to stdout,
because the Rich log handler uses Rich's default console; CI, bna-bench's
pipeline and the Docker entrypoint run without `-vv`, so a failure there loses
its trace) and three older problems, filed as #1384, #1385 and #1386 (milestone
4.0.0, type set by the runner from a terminal) after six questions: how to
handle each finding, how to scope the `cache clean` issue, which `--version`
output to require, which milestone. The runner spent about 5 minutes reading the
three issues. The review proposed, and the runner approved, `size/XS` and
`size/S` labels on the three issues; in this repository, size labels belong to
pull requests only. `.github/labels.yml` says so in a YAML comment, but the
skills read labels with `gh label list`, which returns only names and
descriptions, and the descriptions ("Extra small (0-9 lines of changes)") do not
say it. The team decided to add "PR only" to them; the labels come from the
organization's `.github` repository, so the fix starts there, then the file and
the labels are synced into brokenspoke-analyzer. The summary is on #1382 after a
`gh pr comment` prompt.

**Fix round 1, in the review session** (17:13–17:17 CST): by a slip, the runner
asked the review session, not the implementing one, to fix the two findings. The
session warned that the fix would need a review in a fresh session, asked two
questions (all logs to stderr; add `-vv` to the callers), and committed
`b7ae7b0`: the handler writes to stderr, and the e2e workflow's `bna` steps and
bna-bench's logged runs pass `-vv` (its timed runs do not, so DEBUG logging is
not timed). It checked that the stderr tests fail without the fix and that
`just ci` passes. It also stated that the documented Docker examples already
pass `-vv`, which they do not. The runner pushed and replaced the description
(`gh pr edit`, handed over) from a terminal. The review session's cost, fix
included: $3.84, of which the forked code review $1.15.

**Review round 2** (session `a156b5e4`, 17:20–17:28 CST, $2.18, of which the
forked code review $1.25): both findings fixed. The only `/code-review` finding
was already #1385; two nits for the branch went into the summary: the numpydoc
`Raises` section in `main()`'s docstring, and the description's wrong claim
about the Docker examples, made by the fixing session. One question, a brief
read in about 2 minutes, a `gh pr comment` prompt. CI green on `b7ae7b0` (7
pass, 1 neutral).

**Run 3 ends here**, by the runner's decision, with the two nits left open: a
draft pull request with green CI, for $7.54 in total ($1.43 + $3.84 + $2.18),
under the $10 cap. Runner's hands-on time: 30 to 40 minutes, by their estimate,
mostly reading ("there was a lot to review"). Their verdict on merging: not
sure; it would need the careful review and tests the team postponed (§4.1).

**Interventions**: the four questions on the brief (the issue left them open:
the gap `pfb-issue` closes) and the brief itself (designed); permission prompts
for `git switch -c` (a compound command starting with `git status`) and
`git commit` in the implementing session, `gh issue create`, `gh pr comment`
twice and `git commit` in the review sessions; from a terminal, the push twice,
`gh pr create`, `gh issue create` for #1383, the types of #1384 to #1386 and
`gh pr edit`; starting both review sessions; nine questions from the reviews
(designed: a person decides what is filed and how a finding is fixed). The slip
that sent the fixes to the review session is a relay a person got wrong: a
driver that routes findings back to the implementing session removes it.

**Acceptance check** (§4.3, 2026-12-13): **passed**, all 11 cities `SAME`, after
a false alarm. `bna-bench run b7ae7b0 --baseline 5f1b585` on the 11 XS and S
cities (17:37–18:03 CST, run folder `20261213-233727-5f1b585-b7ae7b0`), from a
checkout of `main` so that the branch's own change to bna-bench's pipeline is
not the one checking it: the 9 US cities are `SAME` in every file. Orange and
Ancienne-Lorette, the two non-US cities, fail in the baseline's import, before
the candidate runs, with a `ValueError`: both `state_speed` and `city_speed` are
NULL in the `residential_speed_limit` table. The observer first reported this as
a regression on `main` from #1354, which added the check that raises the error,
and posted that on #1382, then corrected the comment (the runner edited it from
a terminal: the sandbox's token got a 401 on editing a comment). It is not: pull
request #1360, merged five minutes before, changed the FIPS code of non-US
cities from `0` to `0000000`, while the e2e city lists that bna-bench reads
still pass `0`, so the speed limit lookup finds nothing, and since #1354 that
stops the import instead of storing NULL. Rerun with `0000000` (18:11–18:13 CST,
one city each, run folders `20261214-001108-…` and `20261214-001203-…`), both
cities are `SAME`. What remains is a mismatch between `main` and its own city
lists: any non-US run given `0` now fails. CI's e2e workflow analyzes one US
city, so it stayed green. The team chose to have `bna` accept `0` and pad it to
seven digits, filed as #1387 from another session.

### 5.5 Run 4, issue 360: documentation and a test, clean after one fix, for $3.92

**Before the run** (2026-12-14): `main` at `94332d6`, with the FIPS fixes #1388
(for #1387) and #1390; the `size/*` labels of brokenspoke-analyzer synced with
the organization's `.github` repository, so their descriptions start with "PR
only". The settings were checked in sync with `main`'s `base.json`.

**What ran** (same setup): `/pfb-implement` on #360 in session `730106e5`,
13:35–13:53 CST; `/pfb-review` on draft #1392 in session `8177b0e5`,
13:44–13:48, with a forked `/code-review high --include-pre-existing`.

**Brief**: no question. The session tried completion first and found it already
works (Typer gives every console script `--install-completion` and
`--show-completion`; `bna ru<TAB>` offers `run` and `run-with`), so it proposed
the issue's fallback: document it and add a test that keeps it working. The
member's doubt about `uv run` became an acceptance criterion: the docs say
completion needs `bna` on `PATH`, so plain `uv run bna` does not get it. The
runner read and accepted the brief in about 3 minutes. The sandbox denies `ps`,
which Typer runs to detect the shell, so neither the implementing nor the review
sessions could run `--install-completion` itself; the session asked the runner
to try it in their own terminal before merging.

**Outcome**: draft #1392 (commit `8653f4e`): a "Shell completion" section in
`docs/source/commands.md` and two tests in `packages/cli/tests/test_root.py`,
checked to fail with completion turned off; no code change. The runner pushed
and ran `gh pr create` from a terminal.

**Review**: `/code-review` found nothing. The review session found one problem
itself: the new docs say `bna-batch` accepts the completion options, but it
starts with `typer.run`, which turns completion off. Two questions (fix the docs
on the branch; leave the non-editable `uv tool install` out). Nothing filed. The
review drafted a summary comment for #1392; the runner did not post it, feeling
it was not needed ("maybe a mistake"), so #1392 carries no review record, as run
2's #1372 did for four hours.

**Fix round 1** (implementing session, 13:49–13:51 CST): the runner pasted the
review's report into the implementing session, as agreed; it committed `7575bad`
(only `bna-cache-warmer` and `bna-bench` named) and handed over `git push` and
`gh pr edit` for the description, which the runner ran from a terminal. Asked
"what's next", the session suggested the next open issue it knew of, #1391, not
the second review: the protocol's rounds live only in the runner's head. Review
round 2 (session `094ac779`, 13:56–13:59 CST, $1.37, of which the forked code
review $0.73): nothing to fix, nothing to file; the runner declined posting its
summary. CI green on `7575bad` (7 pass, 1 neutral).

**Run 4 ends here**: a draft pull request with green CI and a clean review after
one fix round, for $3.92 in total (implementation and fix $1.20, reviews $1.35
and $1.37), under the $10 cap. Runner's hands-on time: 30 to 40 minutes, by
their estimate. Their verdict: the human review is postponed, as for the others,
but the change is small and mostly documentation, so they expect it to be
approved.

**Interventions**: the brief (designed); permission prompts for `git switch`,
`git checkout` and `git commit` twice, all allowed; from a terminal, two pushes,
`gh pr create` and `gh pr edit`; starting both review sessions and pasting the
report back (relays); the review's two questions (designed). No `size/*` label
was proposed on an issue: none was filed.

**Acceptance check** (§4.3): **not run, by agreement**. The pull request changes
only `docs/source/commands.md` and `packages/cli/tests/test_root.py`, neither of
which runs in an analysis, so `bna-bench` would be `SAME` by construction while
holding the database for 30 minutes.

### 5.6 Run 5, issue 1343: a stop that calls a person, for $0.46

**What ran** (2026-12-14, same setup, `main` at `94332d6`): `/pfb-implement` on
issue #1343 in session `9deed111`, 14:03–14:04 CST, 39 seconds, nine model
calls.

**Outcome**: the session stopped before writing code and redirected to
`/pfb-spike`, with the command and its question written out. Its reasons, from
the code and the issue: the bug is real (in `transit.sql:38` and `:84`,
`NOT (railway = 'station' AND station = 'miniature')` is NULL when `railway` is
missing), and a one-line fix exists; but that fix would also count the stations
the issue wants excluded (the issue's own examples: six ski gondola stations in
Jackson, WY, an inclined elevator in Provincetown, MA); which station types to
exclude needs real OSM data across cities ("more research is necessary", in the
issue); and excluding aerialway stations means importing a column that
`pfb.style:174` leaves commented out, which would change every city's transit
destinations and scores. It named the size signal that fired, and offered the
alternative it would not choose alone: ship the NULL fix now and accept the
gondola stations until the spike is done, "your call". It checked specs and
learnings (none on transit) and found no comments on the issue. Cost $0.46.
Runner's hands-on time: about 3 minutes, reading the stop. As agreed, the runner
started nothing else.

**Interventions**: none outside the designed one: the stop is the checkpoint the
success bar asks for. No permission prompt, no terminal command.

### 5.7 Confirmation run, issue 1385: the condition, checked, for $2.62

The verdict's condition (§6.3) is to loosen the permissions the runs tripped on.
This run checks that it is met, with what the team released for it.

**Before the run** (2026-12-18): pfb-sdld 1.4.0 (ai-toolkit#33), with the
loosened settings (ai-toolkit#29) and the hand-over to `/pfb-review`
(ai-toolkit#30, #32); the checkout's `.claude/settings.local.json` overwritten
with `just sync-claude-settings <project> force`; a stale local-scope install of
1.3.0 for the checkout removed, after checking that every session of the run
loaded 1.4.0's skills. Otherwise the setup of §4.1, on `main` at `86b9bc1`.

**What ran**: `/pfb-implement` on #1385 (`bna -v run-with compose` never shows
docker compose's output, filed by run 3's review) in session `2f139a26`,
08:57–09:00 CST; `/code-review high` on the branch, started by hand, in session
`4f88c219`, 09:02–09:05; `/pfb-review` on draft #1401 in session `546aef69`,
09:19–09:23, with a forked `/code-review high --include-pre-existing`.

**Brief**: no question. The runner accepted it in one minute.

**Outcome**: draft #1401 (commit `7cc4c52`): `_verbose_callback` sets
`run_with.verbose` each time `-v` is parsed, instead of a copy made at import; a
regression test drives `root.app` with and without `-v`, checked to fail before
the fix. One deviation, stated in the report: a type annotation in `run_with.py`
instead of a `ty:ignore`. CI green. The runner pushed and ran `gh pr create`
from a terminal, with `ai/assisted`.

**Review**: both code reviews found nothing. `/pfb-review` triaged two older
problems (an unused `verbose` in `run.py`, docker's stderr hidden without `-v`);
the runner chose not to file them. Asked to post its summary (resumed, 09:30
CST), the session posted a one-line "Reviewed at `7cc4c52`" comment on #1401
with
`gh pr comment 1401 --repo PeopleForBikes/brokenspoke-analyzer --body-file …`,
which **asked for permission**: the shared settings allow `gh pr comment` but
ask for `--repo` on purpose, since a rule cannot tell the current repository
from another one. `pfb-review` gives no command for its comment, and passes
`--repo` to all its reads, so the agent added it. Filed as ai-toolkit#34: the
skill should spell out the command without `--repo`. `gh issue create` and
`gh issue edit` did not run, since nothing was filed.

**Labels**: asked for `ai/authored` and `review/human`, the implementing session
declined both, citing `labels.yml`: a run whose brief a person approved is
`ai/assisted`, and `review/human` waits for that person's review of every line.
It was right; the request came from this spike's plan. But it also said "the
sandbox blocks GitHub writes" without trying, which earlier runs disprove (their
reviews ran `gh issue create` from the sandbox): an agent error. The runner
added `review/human` from a terminal after reading the change, so the agent's
token still has not labeled a pull request.

**Run ends here**: a draft pull request with green CI and a clean review, for
$2.62 (implementation $0.89, the code review by hand $0.63, `/pfb-review`
$1.10), second only to run 1 ($2.28, §5.1). Runner's hands-on time: about 15
minutes. Their verdict: it will be merged.

**Interventions**: the brief (designed); from a terminal, the push and
`gh pr create` (designed, §6.3); starting the reviews and resuming one to post
its comment (relays). **`git switch -c`, `git add` and `git commit` ran without
a prompt.** Three prompts remain: `pfb-review`'s comment with `--repo` (a skill
wording bug, ai-toolkit#34), and two from `/code-review` started by hand:
`git rev-parse … && git diff origin/HEAD...<branch>` (`git rev-parse` is not in
the shared settings' allow list) and a `git diff` with `$(…)` (an ask rule kept
on purpose, §8).

**Acceptance check** (§4.3): not run. The change is in the CLI's verbosity
handling, which no analysis output depends on.

## 6. Conclusion & Recommendation

**Verdict: Go** (2026-12-18), after a Conditional Go on 2026-12-14. Build the
factory in the order of `background.md` §7.2. The condition, loosening the
permissions the runs tripped on (§6.3), is met: pfb-sdld 1.4.0 releases it, and
the confirmation run on #1385 (§5.7) reached a clean draft pull request for
$2.62 with no prompt for creating the branch or committing.

### 6.1 The answer

One manually started run took each of the four issues expected to reach a pull
request to a draft with green CI, within the $10 cap: #1341 ($2.28, §5.1), #1344
($7.96, §5.2), #314 ($7.54, §5.4) and #360 ($3.92, §5.5); the extra run on #1373
cost $6.97 (§5.3). On #1343, the run stopped in 39 seconds and handed the choice
of station types to a person (§5.6). Every review found something real, every
branch came back clean after one fix round, and every acceptance check passed
(§5.1 to §5.4). Whether the pull requests merge without rework is not known yet:
the team postponed their human review (§4.1, §7). In all, the six runs cost
$29.13 of API-equivalent usage, and the runner spent 3 to 40 minutes on each,
most of it reading reviews and the issues they filed.

### 6.2 What each step needs

- **Intake**: issues written with `pfb-issue` went through the brief with no
  question (#1341, #1344, #1373). The older #314 took four questions before
  code; #360 none, because the session could test the open point itself. The
  brief took the runner 3 to 4 minutes each time.
- **Implement**: works as is, but needs the analysis database (reading `.env`,
  allowed since PeopleForBikes/ai-toolkit#25) to check its change on data, and
  hands over `/code-review high` instead of `/pfb-review` (ai-toolkit#26).
- **Review**: catches what `/code-review` misses (the `bna-batch` docs in run 4,
  stdout in run 3) and turns older problems into issues (#1373 to #1386). It
  needs a driver: every relay between sessions was a chance to slip, and did
  (§6.3).
- **Verification**: CI is not enough. Its e2e workflow analyzes one US city, so
  it stays green on changes that alter results; `bna-bench` on the XS and S
  cities took 26 to 30 minutes and found what CI could not (the FIPS mismatch,
  §5.4). Pittsburgh alone took 3 hours 54 minutes (§5.1), too long for every run
  until the v5 target of 15 minutes per city.
- **Publication**: pushes, `gh pr create` and issue types went through the
  runner's terminal: the sandbox refuses SSH, and the agent's token has
  `public_repo`, not `repo`.

### 6.3 The success bar, with the team's answers

1. At least three of the four pull requests: **met**, four of four.
2. Issue 1343 ends at a stop that calls a person: **met**.
3. Every intervention outside the designed checkpoints has a cause a
   `background.md` §6.1 addition removes: **met under conditions**. The team
   decided (2026-12-14) that in manual mode the reviews' questions and the push
   are designed checkpoints; in autonomous mode the review-and-fix loop should
   reduce the questions, and lifting the push restriction is debated, perhaps
   allowed once at the very end of a run. The rest:
   - **relays** (starting each skill and review, carrying findings back, run 3's
     slip, the review summaries left unposted in runs 2 and 4, the implementing
     session suggesting another issue instead of the second review): removed by
     the orchestrator and the review-and-fix loop;
   - **the acceptance checks**, run and posted by the observer: removed by the
     acceptance check;
   - **permission prompts** (`git switch -c`, `git commit`, `git add` with a
     variable, `gh issue create`, `gh issue edit`, `gh pr comment`) and **the
     token's scope**: no §6.1 addition removes them. The team accepts loosening
     the permissions, which was the condition of the Conditional Go.

   **Condition met** (2026-12-18, §5.7): ai-toolkit#29, released in pfb-sdld
   1.4.0, allows those steps. In the confirmation run, `git switch -c`,
   `git add` and `git commit` ran without a prompt; `pfb-review`'s comment
   prompted only because the agent added `--repo` (ai-toolkit#34, a skill fix,
   no permission to widen). Not exercised yet: `gh issue create` and
   `gh issue edit` (nothing was filed), and labeling with the agent's token.

## 7. Still Open

- Merge without rework: #1365, #1372, #1376, #1382, #1392 and #1401 wait for
  their human review (most go to the two GIS teammates), after the spike ends.
- The push in autonomous mode: allowed, or allowed once at the end of a run.
- Which permissions to loosen: answered by ai-toolkit#29 (§8, item 1), which
  allows the steps the runs tripped on, keeps asking for their risky forms, and
  records in `SECURITY.md` what an injected agent can now do without a prompt.
  Checked by the confirmation run (§5.7). Still open: a token that can set issue
  types (filing ai-toolkit#34 failed on its type), and whether `gh issue create`
  and `gh issue edit` run without a prompt, which no run has needed since 1.4.0.
- Whether the agent's token can label pull requests, and not only issues
  (`background.md` §7.3): no run labeled one. In the confirmation run, the
  implementing session declined, wrongly saying the sandbox blocks GitHub
  writes, and the runner labeled #1401 from a terminal (§5.7, §8 item 3).
- Running headless is not tested (§1): secrets in CI, untrusted input with no
  one watching, cost at volume. This verdict is not "ready for automatic
  triggers".
- How long an acceptance check may take: 26 to 30 minutes on the XS and S cities
  today, against the v5 target of 15 minutes per city.

## 8. Remaining Work

In priority order, with the progress as of 2026-12-18:

1. **Loosen the permissions** the runs tripped on. **Done, released in pfb-sdld
   1.4.0** (ai-toolkit#33) and checked by the confirmation run (§5.7):
   ai-toolkit#29 (closes #27) allows `git switch`, `git commit`, `git rebase`,
   `git mv` and `git add` with a variable, and in the current repository
   `gh issue create`, `gh issue edit`, `gh pr comment`, `gh pr edit` and a draft
   `gh pr create`. It asks for their risky forms and for any `gh api` write, and
   records the trade-off in `SECURITY.md`. Left:
   - each contributor runs `just sync-claude-settings <project> force`: merging
     only adds, so the old ask rules stay until then;
   - `pfb-review` posts its comment with `--repo`, which asks: ai-toolkit#34;
   - `/code-review` asks for `git rev-parse`, a read the shared settings do not
     allow yet (§5.7); the ask rule for `$` in `git diff` stays on purpose;
   - a token that can set issue types: out of the scope of #29, and no issue
     tracks it.
2. **Fix the hand-over. Done, released in pfb-sdld 1.4.0** (ai-toolkit#33):
   ai-toolkit#30 (closes #26) for `pfb-implement` and `github-output.md`, and
   ai-toolkit#32 (closes #31) for `pfb-spec-implement`, which now also commits
   each task on the feature's branch.
3. **Set up the other repositories**. Done:
   - the `ai/*` and `review/*` labels in `labels.yml` (`background.md` §7.3,
     plus `ai/assisted` for work a person did with an agent, `ai/authored` on
     issues too, and `review/self` renamed `review/human`, for agent work only;
     decided on 2026-12-15) (PeopleForBikes/.github#181, closes #178), synced
     into brokenspoke-analyzer and ai-toolkit (ai-toolkit#28), after the
     `size/*` descriptions (PeopleForBikes/.github#177);
   - one Kodiak configuration for the organization, blocking on
     `status/do-not-merge` and `ai/needs-human` (PeopleForBikes/.github#182);
     Kodiak runs on the `.github` repository;
   - `check-labels`, a reusable workflow that validates label combinations
     (PeopleForBikes/.github#183, closes #180).

   Left:
   - brokenspoke-analyzer still has its own `.github/.kodiak.toml`, which blocks
     on the old `do-not-merge` label: remove it, so that the organization's
     configuration applies, then check that a test pull request labeled
     `status/do-not-merge` is not merged. These are the last steps of
     PeopleForBikes/.github#182; #179 is closed, so no issue tracks them;
   - call `check-labels` from brokenspoke-analyzer and ai-toolkit and make
     `labels / labels` a required status check: neither calls it yet, so the
     workflow has never run on GitHub;
   - confirm the agent's token can label a pull request: ask an agent session to
     run `gh pr edit` itself. The spike's runs are `ai/assisted` (a person
     approved the brief), not `ai/authored`, which is for autonomous mode, and
     `review/human` comes only after a person read every line (§5.7). The five
     earlier spike pull requests carry only their `size/*` label;
   - the other repositories (bna-api, bna-dashboard, bna-lambdas, bna-website,
     brokenspoke, scorecards, docker-postgis-bna) have no `ai/*` or `review/*`
     label yet, and nine keep a Kodiak file of their own that blocks on
     `do-not-merge`: needed once the factory works there.

4. **Build in the order of `background.md` §7.2**, each step useful by hand:
   autonomous mode and the decision record in `pfb-implement`; the run report;
   the acceptance check (per repository; `bna-bench` on the XS and S cities for
   brokenspoke-analyzer); the review-and-fix loop, which posts its summary and
   routes the findings to the implementing session, capped at three rounds; the
   orchestrator. **Not started.**
5. **In brokenspoke-analyzer**: file the 5-minute download cap (§5.1), and
   consider a non-US city in the e2e workflow. **Not filed yet.**
6. **Record merge without rework** for the six pull requests once reviewed.
   **Waiting**: #1365, #1372, #1376, #1382, #1392 and #1401 are still open
   drafts; the runner expects #1401 to merge (§5.7).
