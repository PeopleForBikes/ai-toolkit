# Design Document: A Manually Started Software Factory

## Overview

The factory is a set of instructions, three agent definitions and one small
Python script, all inside the `pfb-sdld` plugin. Paths and behavior below refer
to `main` at `170ae15` (pfb-sdld 1.4.0 plus later fixes).

A person types one command in a Claude Code session. That session becomes the
**coordinator**: it checks the start gate, starts one agent per step, saves each
result, and publishes at the end. The agents that implement, review and verify
each have a context of their own, so none judges its own work. What must be
exact (the form of the results, the cost, the list of sensitive files, the
report) is done by the script; what needs judgment stays in the instructions.

Each phase ships a skill a person can start alone. The procedures live in shared
reference files, so the orchestrator follows the same text as the skills it
chains, and stays a thin layer.

## Architecture

### The coordinator and its agents

```mermaid
flowchart TD
    person(["Person types /pfb-run"]) --> gate{"Start gate"}
    gate -- "fails" --> refuse(["Refuse, write nothing"])
    gate -- "passes" --> impl["implementer agent"]
    impl --> review["/code-review (its own context)<br/>then reviewer agent"]
    review -- "findings for the branch" --> impl
    review -- "nothing left" --> verify["verifier agent"]
    verify -- "a criterion fails" --> impl
    verify -- "passed or not run" --> publish["Publish: push, issues, draft PR"]
    impl & review & verify -- "hard stop" --> stop["Issues, stop comment, labels"]
    script[("pfb_run.py<br/>results, cost, report")]
    impl & review & verify --- script
    publish & stop --- script
```

### Why it is built this way

Checked on 2026-12-18 in Claude Code's documentation and in the spike's
transcripts (Claude Code 2.1.346 to 2.1.352):

| Fact                                                                                                                                  | Consequence                                                                                                              |
| :------------------------------------------------------------------------------------------------------------------------------------ | :----------------------------------------------------------------------------------------------------------------------- |
| A skill with `disable-model-invocation: true` cannot be invoked by Claude, nor preloaded into an agent                                | Skills stay startable by a person only. The orchestrator follows shared references, and the implementer reads `SKILL.md` |
| Subagents cannot use `AskUserQuestion`                                                                                                | Fits an autonomous step: an agent returns a hard stop instead of asking                                                  |
| A prompt in a background agent appears in the main session                                                                            | An unattended run waits there, so its commands must not prompt                                                           |
| Agents can start agents, down to a depth limit, but the 102 subagents recorded on the spike's machine are all one level deep          | The coordinator starts every agent, and `/code-review` itself: nothing is nested                                         |
| A plugin can ship agents, named `pfb-sdld:<agent>`; `disallowedTools` can remove Edit and Write, but Bash can still change files      | The coordinator compares the branch and working tree before and after a review or a check                                |
| `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}` are replaced in a skill's or an agent's body, and are not set in Bash             | `SKILL.md` gives the full script command; references call it "the run script"                                            |
| Every API call is in the session's transcript, or in `<session>/subagents/` for an agent; the session's own total is not written live | The script computes the cost from the transcripts                                                                        |

### Files

```text
plugins/pfb-sdld/
├── agents/                       # new
│   ├── implementer.md            # phase 4
│   ├── reviewer.md               # phase 4
│   └── verifier.md               # phase 3
├── scripts/pfb_run.py            # new, phase 1; cost and report in phase 2
└── skills/
    ├── pfb-implement/            # --auto
    ├── pfb-spec-implement/       # --auto
    ├── pfb-issue/                # labels
    ├── pfb-review/               # labels; triage rules move to a reference
    ├── pfb-verify/               # new, phase 3: acceptance check
    ├── pfb-review-local-fix/     # new, phase 4: review loop
    └── pfb-run/                  # new, phase 5: orchestrator
```

| Shared reference                 | Holds                                                     | Copied into                                                              | Phase |
| :------------------------------- | :-------------------------------------------------------- | :----------------------------------------------------------------------- | :---- |
| `references/autonomous.md`       | Start gate, decisions, hard stops, publication            | `pfb-implement`, `pfb-spec-implement`, `pfb-review-local-fix`, `pfb-run` | 1     |
| `references/run-results.md`      | The form of the results and the run script's commands     | the four above and `pfb-verify`                                          | 1     |
| `references/github-output.md`    | Existing; gains rule 9, labels                            | today's four skills, `pfb-verify`, `pfb-review-local-fix` and `pfb-run`  | 1     |
| `references/acceptance-check.md` | How to check criteria and run repository checks           | `pfb-verify`, `pfb-run`                                                  | 3     |
| `references/review-triage.md`    | How to classify a finding (Step 3 of `pfb-review`, moved) | `pfb-review`, `pfb-review-local-fix`, `pfb-run`                          | 4     |
| `references/review-loop.md`      | The rounds, the fixes, older problems                     | `pfb-review-local-fix`, `pfb-run`                                        | 4     |

`github-input.md` and `readiness.md` keep their content; `github-input.md` is
also copied into `pfb-spec-implement`, `pfb-verify`, `pfb-review-local-fix` and
`pfb-run`, which start reading issues or pull requests.

The references are copied, as the team decided
(`specs/learnings/architecture-decisions/shared-skill-references-are-copied.md`).
The script and the agents are not: they exist once, at the plugin's root. The
reason for copies, that a skill must work when installed alone, does not hold
for autonomous mode, which needs Claude Code and the plugin. A skill that cannot
find the script refuses `--auto` and still works interactively.

## Components and Interfaces

### 1. Commands

| Command                                                      | Phase | Does                                                             |
| :----------------------------------------------------------- | :---- | :--------------------------------------------------------------- |
| `/pfb-implement --auto [--limit <usd>\|none] <issue> [text]` | 1     | Gate, implementation, publication                                |
| `/pfb-spec-implement --auto [--limit …] <spec> [text]`       | 1     | The same for a specification                                     |
| `/pfb-verify [branch or PR]`                                 | 3     | Acceptance check; reports, fixes nothing                         |
| `/pfb-review-local-fix [--limit …] [branch]`                 | 4     | Reviews a local branch and fixes what it finds; does not publish |
| `/pfb-run [--limit …] <issue or spec> [text]`                | 5     | Gate, implementation, review loop, acceptance check, publication |

`--limit` exists from phase 2. `--auto` on `pfb-implement` keeps meaning
"implement and publish" in every phase: the whole chain is `pfb-run`. All three
new skills set `disable-model-invocation: true`.

### 2. Start gate (`references/autonomous.md`)

The coordinator runs the checks in this order and collects every failure before
it refuses (1.4):

1. **Arguments**: an issue, or a folder under a `specs/`.
2. **Repository**: rule 8 of `github-output.md`, and the issue's repository is
   the one of `origin`.
3. **Issue**: steps 1 and 2 of `github-input.md` give the author, the
   association and the state before any text is read. An untrusted author fails
   the gate: the "user agreed" path does not exist in autonomous mode. Step 4
   then gives the labels and `linked_prs`; in `pfb-run`, a command that prints
   nothing else does, since only the implementer reads the text.
   `status/claimed`, a label of the organization, fails it too: an unattended
   run cannot ask the person who claimed the issue.
4. **Specification**: `git diff origin/<default> -- <folder>` and `git status`
   show no difference, `tasks.md` has an unchecked box, no document holds an
   open question, and neither `git log -1 <folder name> --` (a local branch, all
   that a run cut short leaves), `gh api repos/<repo>/branches/<folder name>`
   nor `gh pr list --head <folder name>` finds existing work. If it names its
   issue, only the state and the labels of that issue are read, never its text.
5. **Checkout**: `git status --porcelain` is empty.
6. **Base**: rule 3 of `github-output.md`. This is the one check that may hand a
   command to the user and wait, since the person is still there. It waits with
   the blocking question tool, inside the turn: a new user message would end the
   script's pre-approval (`findings.md` §2.1).
7. **Repository checks** (`pfb-run` only, phase 5): each declared `Needs`
   command succeeds.
8. **Run script**: when nothing failed before, `pfb_run.py start` succeeds,
   which from phase 2 also proves that the cost can be measured.

`pfb-review-local-fix` runs only checks 2, 5 and 8, on the branch it is given,
and two of its own, since it runs and changes that branch's code with nobody
watching: the branch exists, is not the default one and adds commits to its
base, and it is the team's own work. A branch that git's configuration or an
open pull request ties to a fork, or to an author who is not trusted, is refused
unless the user's command says that it is the team's.

The script's `start` command then prints the start message: what the run is
based on, which limit applies, that nothing more will be asked, and that an
unlisted command makes a session that can prompt wait, with the sandboxed recipe
(`just nono-claude-danger`). The brief is shown the same way, by the `branch`
command, which refuses the branch of an issue without it. Both come from the
script because agents skipped them as messages, whatever the instructions said
(`findings.md` §2.8).

Comments and edits made after `ai/ready` are read. `background.md` §7.3 proposed
to ignore them; since the gate only accepts a trusted author and the filter only
keeps trusted comments, no outside text can enter that way, and a member's later
comment often settles a question.

### 3. Decisions and hard stops (`references/autonomous.md`)

For each open choice, the agent first looks for the answer in the request, the
user's text and the code. If several answers remain, it checks the list of
criterion 4.4: on the list, it is a hard stop; otherwise it records a decision.
The fourth is a hard stop, which the script enforces for the whole run.

Something the issue did not foresee is not a hard stop by itself: while the
change stays within the function the issue is about, and the choice is not on
the list of criterion 4.4, the run records a decision and goes on. Beyond that
function, the work has grown beyond the brief (5.1).

Security-sensitive files are checked twice: by the agent before it edits one,
and by the script (`sensitive`) on the branch's full diff before publication. In
the review loop, the script also checks what each round of fixes changed, since
`pfb-review-local-fix` publishes nothing and works on branches a person wrote.
`pfb-run` also runs it right after the implementation, so that a run which must
stop does not pay for its reviews and its acceptance check first. The script
knows the common ones:

- `.claude/`, `CLAUDE.md`, `AGENTS.md`, `SKILL.md`, and anything under a
  `skills/` or `agents/` folder;
- `claude/settings/`, `nono/`, `.github/workflows/`, `.github/actions/`;
- `.husky/`, `.githooks/`, `lefthook.yml`, `.pre-commit-config.yaml`;
- `.env`, `.env.*`, `secrets/`.

Files that only a project's instructions name are left to the agent's judgment.
This makes most ai-toolkit changes unsuitable for an autonomous run, this
feature included; that is accepted for now.

### 4. Publication and stops (`references/autonomous.md`)

**Publication**, once every step is done:

1. `sensitive` finds nothing, `git status` is clean, and the saved results cover
   `HEAD`. The run report is made here, so that the wait for an answer to the
   push does not count in its duration.
2. `git push -u origin <branch>`, once. The shared settings always ask here.
3. Phase 4: create the issues for older problems.
4. Write the description and create the draft: `gh pr create --draft` with
   `--base`, `--head`, `--title`, `--body-file` and `--label ai/authored`, plus
   `--label ai/assumptions`, `review/agent` or `ai/needs-human` as they apply.
5. `gh issue edit <n> --remove-label ai/in-progress`.

When the push is **blocked**, step 3 still runs, and the user gets steps 2, 4
and 5 as one block. Inside the nono sandbox this is the normal end of a run,
since it refuses every push. When the user **declines** the push, only step 5
runs, and the older problems are listed in the session.

The description has, in order: the intent paragraph with the closing keyword;
the brief, or a link to the specification; Decisions; Review; Acceptance check;
Left for a person; Suggested learnings; Run report.

A run without a review or an acceptance check still says so, which is enough for
criterion 6.2: "no agent has reviewed the change yet" in Review, and
"Acceptance: not run" in the run report.

**A hard stop** creates the issues for older problems first, since the comment
lists them, then posts the comment with
`gh issue comment <n> --body-file <path>`, then sets the labels in one
`gh issue edit`. Nothing is pushed or discarded.

### 5. Labels (`references/github-output.md`, rule 9)

The skill reads the repository's labels once
(`gh label list --limit 200 --json name --jq '.[].name'`; the default limit of
30 would hide some) and keeps only those that exist.

| Moment                                   | Issue                                                     | Pull request                                                                    |
| :--------------------------------------- | :-------------------------------------------------------- | :------------------------------------------------------------------------------ |
| `pfb-issue` creates, Ready               | `ai/assisted`, `ai/ready`                                 |                                                                                 |
| `pfb-issue` creates, needs spike or spec | `ai/assisted`, `ai/needs-spec`                            |                                                                                 |
| Autonomous start, or brief confirmed     | + `ai/in-progress`, − `ai/needs-spec` for a specification |                                                                                 |
| Interactive pull request                 | − `ai/in-progress`                                        | `ai/assisted`                                                                   |
| Autonomous pull request                  | − `ai/in-progress`                                        | `ai/authored`; `ai/assumptions`, `review/agent`, `ai/needs-human` if they apply |
| Hard stop, size signal                   | + `ai/needs-spec`, − `ai/ready`, − `ai/in-progress`       |                                                                                 |
| Other hard stop                          | + `ai/needs-human`, − `ai/ready`, − `ai/in-progress`      |                                                                                 |
| Older problem filed by a run             | `ai/authored`                                             |                                                                                 |
| `pfb-review` ends clean, or not          |                                                           | + or − `review/agent`                                                           |

When a create command with labels fails, the skill first checks whether the
issue or the pull request exists: `gh` can create it and then fail on the label.
Only if it does not exist does it create it without labels.

### 6. Run script (`plugins/pfb-sdld/scripts/pfb_run.py`)

Python 3.10+, standard library only, no network. Each skill gives the full
command, pre-approved by its `allowed-tools`, so no shared permission is added:

```yaml
allowed-tools: Bash(python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/pfb_run.py" *)
```

Every command also takes `--data "${CLAUDE_PLUGIN_DATA}"`.

| Command                                            | Phase | Does                                                                                                    |
| :------------------------------------------------- | :---- | :------------------------------------------------------------------------------------------------------ |
| `start --skill <s> --source <source> --base <ref>` | 1     | Creates the run, records the session and the time it started, prints the run's ID and the start message |
| `branch <run> <branch> [--brief <file>]`           | 1     | Records the run's branch and the brief of an issue, which it requires, and prints the brief             |
| `save <run> --file <result.json>`                  | 1     | Validates a step's result and stores it; refuses finished work in a run with no branch                  |
| `can-review <run>`                                 | 5     | Says whether the run may start another review: refuses a fourth before it is made                       |
| `load <run> <step>`, or `load <step> --branch <b>` | 1     | Prints the last result of a step if it covers `HEAD`, or `--commit <hash>`                              |
| `sensitive --base <ref>`                           | 1     | Lists the security-sensitive files the branch changes                                                   |
| `start … --limit <usd>\|none`                      | 2     | Also checks that the session's transcript and the prices of its model are found                         |
| `cost <run>`                                       | 2     | Prints the cost so far and the limit                                                                    |
| `report <run>`                                     | 2     | Prints the run report in Markdown                                                                       |

`<source>` is an issue, the folder of a specification or, for
`pfb-review-local-fix` only, `branch:<name>`, whose branch `start` records.

Exit codes: 0 fine; 2 wrong use or cannot run; 3 limit passed; 4 too many
decisions or reviews, or no review left; 5 result missing or not for the commit;
6 sensitive files found.

**Measuring.** The script reads `<config>/projects/*/<session>.jsonl` and every
`*.jsonl` under that session's `subagents/`, keeps the records from the user's
command on, the start gate included (`findings.md` §1.4), and counts each API
call once, by message ID. The command is the last one for the run's skill before
`started_at`, with `--auto` for the skills that take it. It takes the model,
effort and Claude Code version from the same records, and counts as user
messages those whose `origin.kind` is `human`, the ones sent while the agent
works included, and never those of an agent's transcript. A session that records
a branch or saves a result joins the run's `sessions`. The script gives the
spike's published cost, to the cent, for the five sessions compared (`d9403d28`,
`265509d3`, `9deed111`, `2f139a26`, `4f88c219`).

Claude Code's own total was up to 6% higher in those sessions, because it
includes small background calls the transcripts leave out. The report therefore
calls its figure an estimate that can be slightly low.

**Prices** are a table in the script: per model, the price of input, output,
cache reads, and 5-minute and 1-hour cache writes, with the date they were read
from Anthropic's
[pricing page](https://platform.claude.com/docs/en/about-claude/pricing). Claude
Haiku 5.5 has a second price, for prompts above 100,000 tokens. A call in fast
mode has the fast price of its model, and each web search adds its own price. A
model that is missing, a model without a fast price in fast mode, or a call made
in another tier or region has no price.

Claude Code's WebSearch tool searches in an API call of its own, which the
transcripts leave out: `web_search_requests` stays at 0 in the call that uses
the tool. The script reads the searches from the tool's result
(`toolUseResult.searchCount`, matched by `tool_use_id`) and adds them to the
call that used the tool, so they count in its step, for its session or agent,
and once however often a transcript repeats them. A failed search, whose result
is a text, adds nothing. A result without a `searchCount`, a record without the
`toolUseResult` that holds it (as most results of an agent's tools are recorded,
though an agent's WebSearch result kept it when checked, with Claude Code
2.1.353), one in a form that is not known, or a result that shares its record
with another, cannot be measured. The tokens of the search call are not
estimated, and the 6% above does not cover them, since none of the five sessions
compared used the tool: a run that searches often can be low by more than that.

### 7. Implementer (`agents/implementer.md`)

Used by `pfb-review-local-fix` for fixes and by `pfb-run` for the whole
implementation. Its prompt names the run, the source, the plugin's root and the
decisions left. It reads `skills/pfb-implement/SKILL.md` or
`skills/pfb-spec-implement/SKILL.md` under that root and follows the autonomous
path, without the gate and the publication, which belong to the coordinator. It
commits, then returns its result as JSON.

For an issue, it works in two turns. It first creates the branch and writes the
brief, then the coordinator runs `branch`, which shows the brief to the user
(3.2), and continues it: what an agent's own commands print stays in its
transcript (`findings.md` §1.9). For a specification, it runs `branch` itself.

For a fix, the coordinator continues the same agent with `SendMessage`, so it
keeps its context. If that fails, or no implementer ran in this session, it
starts a new one with the saved results and the findings. For a specification,
the agent runs `cost` after each task and returns a hard stop on exit code 3.

With `pfb-implement --auto` and `pfb-spec-implement --auto`, the main session is
the implementer and no agent is needed.

### 8. Acceptance check (`references/acceptance-check.md`, `agents/verifier.md`)

The verifier has only Bash, Read, Grep and Glob. It gets the criteria, the base
and the branch, but not the implementer's reasoning or tests. For each criterion
it writes down how it will check it and what it expects, then runs the software
and records what it saw. `pfb-verify` takes the criteria from the saved brief,
else from the specification, else from the issues the pull request closes. For a
specification, `pfb-verify` keeps the criteria of the tasks the change ticked,
since a branch can hold one phase; `pfb-run`, which implements all that is left,
gives every criterion of `requirements.md`.

A repository declares its checks in its `CLAUDE.md`, under a fixed heading that
the verifier reads with `git show origin/<default>:CLAUDE.md`:

```markdown
## Acceptance checks

### bna-bench

- **Applies to:** `packages/lib/**`, `packages/cli/**`
- **Needs:** a command that succeeds when the database answers
- **Run:** the command, with `<base>` and `<branch>` as placeholders
- **Read:** how to tell "same" from "differs" in its output
- **Takes:** about 30 minutes
```

The verifier runs the command from a detached worktree of the base, in the
scratch directory, so a change to the check on the branch has no effect on its
own verification (the spike did the same, §5.4). Before it runs one, it writes
the files and columns it expects to differ, from the issue and the code. An
unexpected difference is a failure; an expected one goes in the report as
evidence.

The `<base>` placeholder is the commit the change started from, so that what the
base branch gained since does not show as a difference, while the check and its
reference data are those of the base branch's last commit.

The verifier writes the expected results to a file before it runs anything, and
the coordinator compares them with those of the result: an instruction that
nothing depends on is skipped (`findings.md` §2.8).

Started by hand, `pfb-verify` has no run to save its result in. It creates one
of its own, with `start --skill pfb-verify --limit none`: the script then
announces nothing of an unattended run, and `branch` accepts a branch that only
`origin` has, since a pull request can be checked without its local branch. The
brief of this run is the criteria. The result is found like any other, by its
branch and its commit, which `--commit` names when the branch is not checked
out.

One exception to requirement 20.1: when the user gives the criteria directly,
with neither an issue nor a specification, a run has no source to record. Nor
has it one for an issue of another repository, since the script records a number
alone. The result is then only shown, and the report says that it was not saved.

Requirement 16.4, which names a modified check in the pull request's
description, is for a run that writes one, in phase 5. A check started by hand
names it in its report, and in the comment if the user posts one: it does not
edit the description.

The section for brokenspoke-analyzer is written in that repository, in its own
pull request.

### 9. Review loop (`references/review-loop.md`, `agents/reviewer.md`)

One round, at most three in a run:

1. The coordinator runs `can-review`, which refuses a fourth review before it
   starts, notes `HEAD` and runs
   `/code-review high --include-pre-existing <base>...<branch>`, which works in
   a context of its own.
2. The reviewer agent, without Edit or Write, receives the findings, checks each
   one against the code, and classifies it with `review-triage.md`. It returns
   JSON.
3. The coordinator checks that the branch and the working tree did not change,
   saves the result and runs `cost`.
4. Findings for the branch go to the implementer, which fixes each one or
   disputes it with a reason, runs the quality command and commits. Back to 1.

The comparison uses the commands of the acceptance check. A new reviewer starts
for each round, and is told the title, the class, the place, the scenario, the
expected behavior and the status of the earlier findings, but not why one was
disputed or how one was fixed: it repeats the title of a problem it finds again,
which is how the run recognizes a disputed one. The script also refuses to save
a fourth review, as it does a fourth decision. A review saved again as stopped,
for the same commit and right after, is not another one: the cost is compared
once the review is saved.

The loop ends when nothing is left to fix. A disputed finding or one the
reviewer could not classify does not start another round; it goes to "Left for a
person" and keeps `review/agent` off. A failed acceptance check enters at step 4
and uses the same three rounds.

**Older problems** are filed at publication or at a hard stop, with the
duplicate search of `pfb-issue` and a permalink at the base commit, which exists
on GitHub before the branch does. The issue names its source issue, or the
specification's folder. A suspected vulnerability is only reported in the
session.

**`pfb-review-local-fix`** runs this loop on a local branch, where `pfb-review`
reads a pull request and fixes nothing. It always fixes, which its name and its
description say. Started by hand, it writes nothing on GitHub, even at a hard
stop, where criterion 17.10 wins over 18.1: it creates no issue, and lists the
older problems, what is left for a person and any stop reason in the session.
Its run starts from the branch (`--source branch:<branch>`), since it may have
neither an issue nor a specification.

### 10. Orchestrator (`skills/pfb-run/SKILL.md`)

It holds the order of the steps and nothing else: gate, implementer, review
loop, verifier, publication, each from its reference. It announces each step,
saves each result and runs `cost` between them. An agent that returns no valid
result is a hard stop. For an issue, the implementer returns its decisions along
with the brief, before the code changes: if it cannot be continued, the one that
replaces it receives them, and the limit of three still counts them.

A criterion that fails goes back to the review loop after `can-review` allowed
the review its fix will need, and one the implementer disputed does not go back
twice: it is left for a person, and keeps `review/agent` off. Before the
publication, the last `implement` or `fix` result and the last `verify` one must
cover `HEAD`; otherwise the run stops, since only its agents commit.

A correction the user sends during the run waits while an agent reviews or
checks, since a change to the branch would void that step. It then goes through
the review loop as a finding does, and no run is published while one waits: the
start message says that the user can write at any time.

Before the push, the session names each suspected vulnerability the branch still
has, since the pull request cannot say it. The run then does not push: only
opt-in settings make a push ask, so it hands the commands over, and a person has
the last word before the code is public.

### 11. Changes to the existing skills

- **`pfb-implement`**: `--auto` at Step 1 leads to `autonomous.md`. The hard
  rule "No code changes before the user confirms the brief" gains "in an
  interactive run". In an interactive run, Step 5 says that confirming labels
  the issue, and Step 7 adds `--label ai/assisted`.
- **`pfb-spec-implement`**: `--auto` the same way, and the labels.
- **`pfb-issue`**: the draft lists the `ai/*` labels. A restatement in the
  current repository posts without `--repo`, which would prompt.
- **`pfb-review`**: Step 3's classes move to `review-triage.md`; Step 7 proposes
  `review/agent` along with the summary, after checking that `headRefOid` is
  still the reviewed commit.

### 12. Shared settings (`claude/settings/base.json`)

`Bash(gh issue comment*)` leaves the ask list. `Bash(gh issue comment *)` joins
the allow list, with ask rules for `--repo`, `-R`, `-e`, `-w`, `--editor`,
`--web`, `github.com/`, `://`, `--delete-last` and `--edit-last`, in the same
forms as for `gh pr comment`. The existing rules for `.env` and `secrets/`
already cover it.

## Data Models

Everything is under `${CLAUDE_PLUGIN_DATA}/runs/<owner>-<name>/<run ID>/`,
outside any repository. It can hold details that must not be public, such as a
suspected vulnerability, and it is never posted as it is.

**`run.json`**

```json
{
  "schema": 1,
  "id": "20261218-201500-a1b2",
  "skill": "pfb-run",
  "source": { "kind": "issue", "ref": "1385" },
  "repository": "PeopleForBikes/brokenspoke-analyzer",
  "base": "origin/main",
  "branch": "issues/1385/run-with-verbose",
  "brief": "**Goal**: …",
  "sessions": ["2f139a26-…"],
  "started_at": "2026-12-18T20:15:00Z",
  "limit_usd": 10
}
```

`limit_enforced` is added, with the value `false`, once the cost could not be
compared with the limit. `branch` and `brief` are `null` until the branch is
recorded, `brief` stays `null` for a specification, and `limit_usd` is `null`
when there is no limit, as in phase 1.

**`NN-<step>.json`**, one per saved result, numbered in order; `step` is
`implement`, `review`, `fix` or `verify`:

```json
{
  "schema": 1,
  "step": "review",
  "outcome": "done",
  "commit": "7cc4c52…",
  "decisions": [],
  "findings": [],
  "criteria": [],
  "open": [],
  "learnings": []
}
```

- `outcome`: `done` or `stopped`; `stopped` also has `stop` with a `reason` (one
  of `size`, `decision`, `sensitive`, `scope`, `requirement`, `covered`,
  `dependency`, `quality`, `cost`, `findings`, `no-result`) and a `message`.
- `implement` also has `brief`, the text of the brief or the path of the
  specification. `implement` and `fix` have `quality` (the command and its
  result): without that of the fix, the report would show the result from before
  it. Both can be `null` when the step stopped before it had them. A step that
  is `done` passed its quality command.
- The script adds `saved_at` when it stores a result. Phase 2 needs it to tell
  which API calls belong to which step.
- The script refuses a field that is missing, wrong or not expected, and names
  each one, so that the agent can correct the form.
- A **decision** has `question`, `why`, `options`, `chosen`, `reason`,
  `confidence`, `reversal_cost`, `would_change_if` and `where`. `confidence` and
  `reversal_cost` are `low`, `medium` or `high`. A step saved again for a new
  commit repeats its decisions, so the limit counts each `question` once per
  run.
- A **finding** has `title`, `class` (`branch`, `older`, `dependency`, `none` or
  `unclear`), `where`, `scenario`, `expected`, `vulnerability`, and `status`
  (`open`, `fixed`, `disputed` with its `reason`).
- A **criterion** has `id`, `text`, `method`, `expected`, `observed`,
  `vulnerability`, and `result` (`passed`, `failed` or `not-run` with its
  `reason`). `vulnerability` keeps its evidence off GitHub, as for a finding.

A decision appears in the pull request in the form of `background.md` §7.4. The
run report looks like this:

```markdown
## Run report

Covers the run up to its publication. Cost: estimate at API prices of
2026-12-18.

| Step      | Input | Cache write | Cache read | Output |      Cost |
| :-------- | ----: | ----------: | ---------: | -----: | --------: |
| Implement |    30 |      62,000 |  2,100,000 | 15,300 |     $1.23 |
| **Total** |    30 |      62,000 |  2,100,000 | 15,300 | **$1.23** |

- **Outcome:** pull request
- **Duration:** 18 min · **Limit:** $10 · **User messages:** 0
- **Review:** 2 rounds, 3 findings, 3 fixed · **Decisions:** 1
- **Acceptance:** 4 passed, 0 failed, 0 not run · **Quality:** `just ci` passed
- **Versions:** pfb-sdld 1.6.0, Claude Code 2.1.352, claude-opus-5-5 (high)
```

API calls belong to the step whose result is saved next, the start gate to the
first one; calls made after the last result count as "Coordination". Findings
count once each, by title, with their last status. The report is public, so it
takes no text from the records but the models, the versions, the effort and the
quality command, each only in a plain form: a command with an absolute path, for
example, is left out and only its result is given. When the result of a hard
stop could not be saved, there is no report, since it would not know that the
run stopped.

## Correctness Properties

1. **Nothing before the gate**: no file, branch or GitHub write precedes a
   passed gate (R1, R2).
2. **No self-review**: the context that writes a change never reviews,
   classifies or verifies it (R15.1, R17.1).
3. **Results match the code**: a result is used only if its `commit` is `HEAD`
   (R20.3), and `review/agent` is set only if the last review covers the commit
   that is pushed (R9.4).
4. **At most one push**, after the last step, and none after a hard stop (R5.2,
   R6.1).
5. **At most three decisions and three reviews** per run (R4.3, R17.4).
6. **Bounded cost**: no new step, round or task starts once the measured cost
   has passed the limit (R14).
7. **No silent success**: a missing, invalid or outdated result is never read as
   a pass; a check that did not run is shown as not run (R16.7, R19.6).
8. **Exclusive labels**: `ai/assisted` and `ai/authored` never meet, and
   `ai/in-progress` never outlives a run that ended by itself (R7.3, R8.9).
9. **Nothing private is published**: no vulnerability, secret, local path, name
   or email address reaches GitHub (R5.7, R13.7, R18.5).
10. **Work is never lost**: no path discards a change or a commit (R5.6).

## Error Handling

| Situation                                                | Response                                                                                                                                                      |
| :------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| The gate fails                                           | Refuse with every reason and the way on; write nothing                                                                                                        |
| Python, the script, the transcript or a price is missing | `start` exits 2 and the gate refuses. For a missing price, `--limit none` is the way on                                                                       |
| The cost becomes unreadable during the run               | Go on; the report says the limit was not enforced                                                                                                             |
| An agent dies or returns invalid JSON                    | Ask it once to correct the form; then a hard stop, `no-result`                                                                                                |
| The reviewer or the verifier changed a file              | Hard stop, `no-result`; show the difference, revert nothing                                                                                                   |
| A repository check cannot run any more                   | Publish the draft with `ai/needs-human`, and the check as not run                                                                                             |
| The stop comment is blocked                              | Set the labels, show the text and the command                                                                                                                 |
| A label is missing or refused                            | Go on without it and say so (§5)                                                                                                                              |
| The session ends in the middle (usage limit, crash)      | The commits stay on the branch and `ai/in-progress` on the issue. The next gate refuses, names the label, and says to remove it once the branch was looked at |
| Two people start the same issue at the same moment       | Not prevented: GitHub has no atomic label change. The second pull request shows it                                                                            |

## Integration

- **Permissions**: no nono grant, and one change to the shared settings (§12).
  Contributors run `just sync-claude-settings <project> force`, since merging
  keeps their old ask rule. Until then, a hard stop prompts before its comment.
- **Permission mode**: some commands match no rule, such as a project's quality
  command or `git worktree`. They prompt in the default mode, so a run is only
  unattended with `--dangerously-skip-permissions`, inside the sandbox.
- **`SECURITY.md`**: an "Autonomous runs" section (what a run does and publishes
  alone; that the brief is no longer confirmed, so `ai/ready` and the trusted
  author stand in for it; that an agent steered by injected text could comment
  on issues and file some; what still stops it: the push, the draft, the human
  review and merge), and updates to the two passages that say nothing is done
  before the brief and nothing is posted before approval.
- **`check-labels`** in `PeopleForBikes/.github` already blocks a pull request
  that carries `ai/needs-human`, or `ai/authored` without `review/human`. A
  repository that does not call it relies on its Kodiak configuration.
- **brokenspoke-analyzer**: gains an "Acceptance checks" section (phase 3).
- **Documentation**: `README.md` (skills, flow, layout), `CLAUDE.md` (the list
  of skills, the agents, the script), `CONTRIBUTING.md` (updating the price
  table), `CHANGELOG.md`.
- **#39**: phase 1 covers all of it except `review/agent` in autonomous runs,
  which comes with phase 4.

## Testing Strategy

### Automated, in `just ci`

- `scripts/test_pfb_run.py`: every command of the script, on made-up transcripts
  (one session, agents, repeated message IDs, an unknown model, a call not at
  standard speed, a truncated last line, a message before the run started);
  validation of each result form; every exit code; the sensitive paths; and a
  report that never contains planted text, paths or an email address.
- `scripts/test_skill_references.py`: the new copies are identical and named by
  their skills; the new skills cannot be invoked by the model; every
  `gh pr create` and `gh issue create` of the skills passes a label, except
  upstream ones; the reviewer and verifier have no Edit or Write; the commands
  of `autonomous.md` match no ask rule except `git push`.
- `scripts/test_claude_settings.py`: `gh issue comment` is allowed, and each
  risky form still asks.
- `claude plugin validate`, which `just validate` already runs on the plugin.

### By hand, at the end of each phase

Instructions cannot be unit-tested, so each phase ends with real runs, recorded
in `findings.md` as the spike recorded its own:

| Phase | Runs                                                                                                                         |
| :---- | :--------------------------------------------------------------------------------------------------------------------------- |
| 1     | One issue to a pull request; one issue that must stop; one that fails the gate; one small merged specification               |
| 2     | The same report compared with `/usage`; a run with a limit low enough to stop                                                |
| 3     | `pfb-verify` on a spike pull request with a known result, and on a branch with a planted error; the database stopped halfway |
| 4     | `pfb-review-local-fix` on a branch with planted problems: one to fix, one older                                              |
| 5     | `pfb-run` on one issue and on one specification                                                                              |

### Assumptions to check first

| Assumption                                                                                   | Phase | If it does not hold                                                      |
| :------------------------------------------------------------------------------------------- | :---- | :----------------------------------------------------------------------- |
| `allowed-tools` still applies after an agent reports back                                    | 1     | The script prompts in the default mode only; say so in the documentation |
| The agent's token can label a pull request (open in `spike.md` §7)                           | 1     | The label command joins the block handed to the user                     |
| `/code-review` on a local range runs no command that prompts (it did when run by hand, §5.7) | 4     | Document the prompt; do not widen the `git diff` rules                   |
| An agent can be continued with `SendMessage` after it finished                               | 4     | Start a new implementer for each fix                                     |

Phase 1's two assumptions were checked on 2026-12-19 (`findings.md` §2.1 to
§2.3). The token can label a pull request. `allowed-tools` applies after an
agent reports back, but not after the user's next message, hence the way check 6
of the start gate waits.

Phase 4's two assumptions were checked on 2026-12-23 and hold, so neither
fallback is needed (`findings.md` §2.19 and §2.20).

## Deployment Considerations

- Each phase is one or more pull requests and can be released alone, with a
  minor version of `pfb-sdld`. The release stays a separate pull request, as
  today.
- Phase 1 changes the shared settings, so its release note asks contributors to
  synchronize them again.
- The result files carry `"schema": 1`. The script refuses one it does not know.
- The price table needs an update when Anthropic changes its prices or releases
  a model. Until then the gate refuses the new model unless the limit is off.
- `main` must be merged into the `software-factory` branch before the work
  starts: it holds the skills as of 1.2.0.

## Dependencies

- Claude Code, with plugin agents, `SendMessage`, and the transcripts under its
  configuration folder. The documentation does not describe the transcripts'
  format, so the script treats any surprise as "not available".
- Python 3.10+, already required by the repository's scripts, now also on the
  machine of whoever uses `--auto`. The one in `/usr/bin` on macOS can be older
  (3.9.6 here); the script says so and stops.
- `gh` and `git`, as today. No new package.
- The labels of `.github/labels.yml`, synced into each repository.
