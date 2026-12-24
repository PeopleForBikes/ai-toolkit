# Findings: A Manually Started Software Factory

Everything non-obvious learned while implementing this feature: behavior that
looks like a bug unless you know it is deliberate, traps in the libraries and
tools, and what worked. Each entry says what the rule is, how it was caught, and
what it cost.

Status: complete for phase 1, whose one gap, a specification implemented in
autonomous mode (§3.4), was closed by the run of §3.19. Phase 2 is complete,
with its two real runs (§3.6). Phase 3 is complete, with its three real runs
(§3.8). Phase 4 is complete, with its real run (§3.15). Phase 5 is complete,
with its two real runs, on an issue (§3.18) and on a specification (§3.19). Keep
this file current as the code changes.

## 1. Behavior that does not survive a naive implementation

### 1.1 `started_at` is the end of the start gate, not the user's command

The run script creates the run as the last check of the start gate, so that a
refused run leaves nothing behind. `started_at` in `run.json` is therefore later
than the command by the time the gate took, which can include a wait for a
`git fetch` the user runs. Requirement 13.2 asks for the duration from the
command: phase 2 has to read the time of the command from the session's
transcript, the last message of the user before `started_at`, and not from
`run.json`.

**Caught by**: writing `start` (task 2.1) against the design, which said that it
records the time of the command.

### 1.2 A decision is counted by its question, once per run

A step whose result is saved again, for a new commit, repeats its decisions.
Counting every entry would turn two decisions into four and refuse the second
save, so `count_decisions` in `plugins/pfb-sdld/scripts/pfb_run.py` counts each
question once, spacing and case aside. The cost: an agent that rewords a
question makes it count twice, which `references/run-results.md` warns about.

**Caught by**: thinking through the publication, whose check saves the result
again when the commit changed (`references/autonomous.md` §5).

### 1.3 The stop on a fourth decision is saved without it

`save` refuses a result that brings the run to four decisions, and that includes
the result that reports the stop itself. The fourth one therefore goes in the
message of the stop, not in `decisions`; otherwise the run would have no result
at all.

### 1.4 The cost starts at the command, not when the run is created

The design counted the API calls made after `started_at`, which leaves the start
gate out. A run begins at the command (glossary of `requirements.md`), and the
gate is not small: in the four real runs of phase 1 that passed it, it cost
$0.41, $0.39, $0.09 and $0.43, up to 60% of what the session had cost in all. A
limit that ignores it would also be passed without being seen. `measure` in
`plugins/pfb-sdld/scripts/pfb_run.py` therefore counts from the command, and the
design was corrected.

**Caught by**: running the script on the runs of §3.4 (task 9).

### 1.5 The report is made before the push

The design listed the report among the contents of the description, which is
written after the push. The push always asks the user, who may be away, and the
report would count that wait as the run's duration. `references/autonomous.md`
§5 makes the report before the push.

### 1.6 An unknown form is "not available", never zero

The documentation does not describe the transcripts, so the script measures
nothing at all when it meets an API call in a form it does not know, or a
damaged line other than the last, which Claude Code can be writing at that
moment. Skipping the record would show a cost that is too low without saying so.
None of the 258 transcripts on the machine where this was written has such a
line.

### 1.7 A check started by hand is a run of its own

`save` stores a result in a run, and `/pfb-verify` on a branch written by hand
has none. Saving into the branch's last autonomous run instead would add this
session to it, and so its cost, after its report was published. `BY_HAND` in
`plugins/pfb-sdld/scripts/pfb_run.py` names the skills whose run only holds a
result: no start message, and a branch that may exist on `origin` only.

**Caught by**: writing task 15.3 against the script, which refused the skill.

### 1.8 The check comes from the base's last commit, the comparison does not

A repository check runs from a worktree of the base branch as it is now, but
compares the change with the commit it started from. Comparing with the last
commit would blame the change for what the base gained since. `git merge-base`
prompts (§2.6), so the reference uses `git rev-parse <base>...<commit>`, whose
line that starts with `^` is that commit.

`bna-bench` depends on it: its baseline must be an ancestor of the branch, so
the last commit of a base branch that moved on would be refused.

### 1.9 A brief recorded by an agent is not seen by the user

The run script prints the brief when it records the branch, since agents skip a
message that nothing depends on (§2.8). With `pfb-run`, an agent implements: run
from there, the same command prints the brief into the agent's transcript, and
the user sees nothing before the code changes. So the implementer of an issue
works in two turns, and the coordinator records the branch and the brief between
them, relying on §2.20.

**Caught by**: writing `pfb-run` (task 27.2) against criterion 3.2. The run of
§3.18 did it, and the brief came before the first change to a file.

### 1.10 A command without `--auto` moves the start of the cost

The script finds when a run began by its command, and only took one without
`--auto` for `pfb-review-local-fix`. For `/pfb-run #12`, it would have used the
last message of the user instead: one sent during the start gate leaves out the
work before it, without an error. `ALONE`, in `pfb_run.py`, names the skills
whose command has no `--auto`; a new one must be added there.

**Caught by**: reading `find_command` before adding the skill to `SKILLS`, which
alone makes `start` work.

## 2. Library and tooling traps

### 2.1 A skill's `allowed-tools` ends at the user's next message

The pre-approval of `allowed-tools` still holds after an agent reports back, as
the design assumed, but it is cleared when the user sends a message after the
turn that started the skill. A start gate that hands a blocked `git fetch` over
and ends its turn to wait would therefore lose the run script's pre-approval for
the rest of the run, and prompt at each of its commands in the default
permission mode. The gate has to wait inside the turn, with the blocking
question tool (`AskUserQuestion`), whose answer is not a new message (design §2,
check 6). Sessions that skip permissions are not affected.

**Caught by**: task 1, on 2026-12-19, with Claude Code 2.1.353 and a throwaway
plugin whose skill pre-approves one script, in the default permission mode:

| Case                                                  | The script    |
| :---------------------------------------------------- | :------------ |
| Before an agent, then after it reported back          | ran, twice    |
| The same skill without `allowed-tools` (control)      | refused twice |
| After a second user message, in the same process      | refused       |
| After a second user message, with `--resume`          | refused       |
| Waiting on `AskUserQuestion` in the turn (not tested) | unknown       |

The sessions were headless (`claude -p`), where a command that would prompt is
refused. Claude Code's documentation on skills says the same: the grant clears
when a message is sent after the turn ends.

**Cost**: one change to the design before any code depended on it.

### 2.2 The plugin's variables are replaced, and its data folder is writable

`${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}` are replaced in the body of
`SKILL.md`, and `${CLAUDE_PLUGIN_ROOT}` in its `allowed-tools`, both with
`claude --plugin-dir` and for an installed plugin. The data folder is not the
same in the two cases: `~/.claude/plugins/data/<plugin>-inline` with
`--plugin-dir`, `<plugin>-<marketplace>` once installed, so a run started one
way is not found by a session started the other way. The script wrote there from
the `pfb-claude` sandbox without a new grant.

**Caught by**: task 1, with the same throwaway plugin.

### 2.3 The agent's token can label a pull request

From the sandbox, `gh pr edit --add-label` then `--remove-label` both worked on
the draft PeopleForBikes/brokenspoke-analyzer#1392 (2026-12-19, gh 2.108.0),
which answers the question `spike.md` §7 left open.

### 2.4 Prettier and markdownlint disagree on a table before a list

Inside a numbered rule, Prettier 3.10.3 removes the blank line between a table
and a list that follows it, and markdownlint then reports MD058. A line of prose
between the two satisfies both (rule 9 of `references/github-output.md`).

**Caught by**: `just lint-md`, one commit late: the commit of task 4.1 fails the
lint, and the next one fixes it.

### 2.5 In the default permission mode, reading the skill's references can prompt

With `claude --plugin-dir` and a plugin outside the project, a headless session
in the default permission mode was refused the `Read` of the skill's own
`references/`, since they are outside its working directory. A person at the
keyboard gets a prompt, at the very start of the run. Not checked: whether an
installed plugin, under `~/.claude/plugins/cache/`, prompts too. Like the other
prompts, this one does not exist in a session that skips permissions, which is
how the README says to leave a run unattended.

**Caught by**: the trial of the start gate (§3.3). The sessions ran in a clone
of this repository and read its copies of the files instead, so they tested the
right text.

### 2.6 An ask rule for `git merge` also catches `git merge-base`

`Bash(git merge*)` in `claude/settings/base.json` matches `git merge-base`,
which only reads. Ask rules prompt even in a session that skips permission
prompts, so two of the five real runs (§3.4) waited for a person in the middle
of the unattended part or of the start gate, for a command no instruction
mentions. The test of §3.1 cannot see this: it checks the commands the
instructions give, not those an agent makes up.

`references/autonomous.md` §2 now names the commands to avoid and gives
`git log --oneline -1 <base>..<commit>` instead, which prints nothing when the
base holds the commit. The rule itself is unchanged, since narrowing it would
widen a permission.

### 2.7 How a command is written decides whether it prompts

Three real sessions were asked about commands that only read or that the
settings allow, because of how they were written:

| Command                                                            | Rule                 |
| :----------------------------------------------------------------- | :------------------- |
| `gh api repos/…/issues/$n` in a `for` loop, or with `$R` as a name | `Bash(gh api *$*)`   |
| `git diff --stat origin/main...origin/$B`                          | `Bash(git diff *$*)` |
| `gh pr view …`, then a subshell that reads the names in `.env`     | `Bash(gh *.env*)`    |
| `git add a.py && git commit -F - <<'EOF'` and the message          | `Bash(git add * -*)` |

In the last two, the command the rule is about does not hold what the rule looks
for. Claude Code seems to match a rule against the whole text when it cannot
split it (a subshell, a heredoc), and against each part when it can: a run that
joined `gh api …` and `echo "---"` with `;` did not prompt, though the whole
text matches `Bash(gh api *"-*)`. This is deduced from the transcripts, not
documented.

**What it cost**: the run on #1406 finished its work in 3 minutes, then waited
for over an hour on its own commit. Claude Code suggests this very form, a
heredoc, for commit messages.

`autonomous.md` §2 now asks for one call per `gh` and `git` command, written in
full, and for the commit message in a file. `references/github-input.md`, in
every skill that reads GitHub, asks for no variable and no loop, since
`/pfb-review` prompted six times in one session.

A trial on #1408, in a scratch clone with every command that writes on GitHub
denied, went from the gate to the push, and only the push would have prompted.
The change to `github-input.md` was tried in that run only, not in a review.

### 2.8 An agent skips a message that nothing depends on

None of the three real runs that passed the gate said so, with the base, the
missing cost limit and the advice on prompts. The one that wrote code never
showed its brief, which requirement 3.2 asks for: the brief went straight into
the saved result and the pull request's description.

**Rewording does not fix it.** Two headless trials on #1381, in a scratch clone
with every command that writes on GitHub denied, gave the same result:

| Wording tried                                                                  | Start message | Brief |  Cost |
| :----------------------------------------------------------------------------- | :------------ | :---- | ----: |
| Each message has its place in the order of the work                            | missing       | never | $1.41 |
| The exact text to write, and "the brief comes before the branch" in both files | missing       | never | $1.02 |

Both wordings were removed again. What an agent must not skip has to be
something the next step needs, so the run script now does it: `start` prints the
start message, and `branch` prints the brief of an issue and refuses the branch
without it. `save` refuses finished work in a run with no recorded branch, so
that the step cannot be left out either.

A third trial, with the script, showed both, and the brief came before the first
change to a file ($0.91). The user reads them in the output of the commands, not
as messages. One limit: nothing forces the agent to record the branch before it
changes a file; the instructions ask for it.

The same trials tested §2.6 and §2.7: no command would have prompted, apart from
the two denied on purpose.

### 2.9 What a transcript holds that its first records do not show

Read from 258 transcripts (Claude Code 2.1.346 to 2.1.353, 2026-12-19), each of
these would have given a wrong figure without an error:

- **A message typed while the agent works is not a `user` record.** It is an
  `attachment` of type `queued_command`, with its own `origin`. Counting `user`
  records alone misses exactly the messages that interrupt a run.
- **With `claude -p`, the command has no `origin`**, so the script recognizes it
  by its `<command-name>`, at the start of the text only: the summary that
  replaces a long conversation can quote a command.
- **Claude Code's own error messages look like API calls**, with the model
  `<synthetic>` and no tokens. Without an exception, one of them would make the
  price unknown and end the limit.
- **A forked session copies earlier API calls**, with the same message IDs.
- **`str.splitlines()` cuts JSON lines**: it also splits at U+2028, which JSON
  leaves as it is inside a text. The script splits at line feeds only.

### 2.10 Claude Haiku 5.5 has two prices

Above 100,000 tokens of prompt, cache included, a call costs five times as much
(pricing page, read on 2026-12-19). It is the only model with a price that
depends on the length. The design planned one price per model.

### 2.11 A result is saved with the second, an API call with the millisecond

A call belongs to the step whose result is saved next. `saved_at` has no
fraction of a second, so the call that saves a result, at 10:00:05.2, looks
later than its own result, saved at 10:00:05, and would go to the next step.
`calls_by_step` drops the fraction of the call before comparing.

### 2.12 A quality command can hold a private path

Requirement 13.2 wants the quality command in the report, and 13.7 wants no text
of a command and no local path there. The report shows a command only when it is
made of plain words and relative paths. The first version of that check let
`make ROOT=/Users/<name>/…` through.

**Caught by**: a test that lists forms of a path, before the first commit.

### 2.13 `rm` with a variable in its path prompts, whatever the settings say

The run on #1409 (§3.6) ran its checks a second time and first deleted its own
log files with `rm -f "$L"/*.status`. Claude Code asked: "Dangerous rm operation
on possibly-empty variable path". The session skipped permission prompts, and
the question is Claude Code's own, not one of our rules, so the test of §3.1
cannot see it. `L` was set on the same line, to a full path.

**What it cost**: about 25 seconds (the command took 38, against 13 the first
time), because the member was there. Unattended, the run would have waited until
someone came back. `autonomous.md` §2 now says to overwrite the files or to
write to a new folder. The new wording has not been tried in a run.

### 2.14 Fast mode and web searches have a price

Phase 2 left calls in fast mode and calls with a web search without a price,
although the pricing page gives both: the input and output prices of each model
in fast mode, with the cache multipliers on top, and $10 per 1,000 searches
(read on 2026-12-21). Telling which calls without a price should stop a run took
the four rounds of review of #45, each finding a new gap, and made a run in fast
mode with a limit refuse to start. Pricing them left only one case, a model the
table does not know, and one rule: such a call is not counted, and stops the run
when the session or an agent makes it after the start.

The searches of Claude Code's WebSearch tool still went uncounted: the tool
searches in an API call of its own, which the transcripts leave out, and the
call that uses the tool records 0 searches in its usage (in all 17,148 assistant
records of the local transcripts checked). Only the tool's result gives them, as
`toolUseResult.searchCount`. They are now read from there and added to the call
that used the tool (#48). The tokens of the search call stay unknown, one more
reason why the report can be low, and one the 6% measured on sessions without
searches does not bound.

**Caught by**: the reviews of #45, which kept finding gaps in the special case,
and the review of #47 for the WebSearch tool.

### 2.15 A headless session leaves its background agent after ten minutes

With `claude -p`, a session that waits for an agent in the background is ended
ten minutes after its last turn: the first run of §3.8 printed "the verifier is
running in the background" as its result, and nothing else. A test of
`/pfb-verify` with a long check needs `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`.
A session with a person is called back when the agent reports, however long it
takes.

**What it cost**: a run of ten minutes and $0.85, and the next entry.

### 2.16 A check cut short leaves its commands running

When that session ended, the `bna-bench` that the verifier had started in the
background went on, holding the database that the next check needs. Nothing in
the report could say so. The skill now says to look for what a verifier that did
not finish has started, and to stop it.

### 2.17 A temporary folder under `~/.claude` can refuse the verifier's files

In the sandbox, `TMPDIR` is `~/.claude/tmp/…`. The verifier of one run (§3.8)
could not write its plan in a folder made there with `mktemp`: Claude Code calls
such a file sensitive, and a headless session cannot answer. The session's own
scratch directory, although under `~/.claude` too, worked in another run. The
coordinator started a new verifier with a folder under `/private/tmp`; the
reference now says where the folder goes.

### 2.18 A database that answers can be in use

`bna-bench` resets the database before each analysis, and the "Needs" command of
its declaration only asks whether the database answers. A run of §3.8 was
started while a member's own bench was using it, and stopped before it reached
the database, because the member noticed. The runs after that one first looked
in `pg_stat_activity` for other connections, several times, since a bench has
none between two steps. The declaration does not do so yet.

### 2.19 The review of a local range does not prompt, and gives JSON

Two headless sessions (2026-12-23, Claude Code 2.1.355) ran the skill
`code-review` with `high --include-pre-existing main...feat`, in a throwaway
repository with the shared settings, two planted errors on the branch and one
older. One session skipped permission prompts, the other used the default mode.

- **No command prompted**, in either mode. The review ran `git diff`,
  `git show`, `git ls-files`, `git grep`, `git remote -v`, `git rev-parse`,
  `find` and `python3 -I -c`. As a control, `git merge-base` was refused and
  reported in both modes. `git rev-parse`, which asked during the spike, no
  longer does.
- **Both found the three errors**, for $0.41 and $0.39 a session, in about 30
  seconds, and left the repository as it was. The findings are JSON, with
  `severity` `important` for those of the branch and `pre_existing` for the
  older one: a first sorting for the reviewer to check.
- **Limit**: the repository had one short file. On a larger change, the review
  can choose other commands, and one with a `$` in a `git diff` would ask
  (§2.7). Task 26 is the first run on real code.

### 2.20 An agent can be continued after it finished

In an interactive session (2026-12-23), an agent that had reported back was
continued with `SendMessage`. It gave the end of the session ID it had printed,
without running the command again, and its next report came back like the first.
It did not know a word it had been asked to choose without saying it: it keeps
what it wrote, so what a later round needs must be in its report.

Its commands see the `CLAUDE_CODE_SESSION_ID` of the main session, before and
after it is continued: `save` and `cost` started by an agent would count for the
right session.

## 3. Method — what actually worked

### 3.1 Run the commands of the instructions through the permission matcher

`AutonomousModeTest` in `scripts/test_skill_references.py` takes every `gh` and
`git` command out of `references/autonomous.md` and the rules it relies on,
fills the placeholders in, and checks them against `claude/settings/base.json`.
Only the push may ask. A command added later that would leave an unattended run
waiting fails `just ci`, and so does a placeholder the test does not know.

### 3.2 Break the script on purpose

19 broken copies of the run script (a dropped git option, a wrong limit, a
skipped check) each made at least one test fail, as
`specs/learnings/workflow/break-the-config-to-test-security-tests.md` suggests.
Phase 2 did the same with 24 copies (the gate left out of the cost, agents
ignored, a limit that never stops, a private command shown): each was caught.

### 3.3 Try the start gate where it must refuse

Three headless sessions, in a scratch clone with every command that writes on
GitHub disallowed, each refused to start with the right reason, created no run
and changed nothing (2026-12-19, Claude Code 2.1.353):

| Command                                                       | Refused because               |  Cost |
| :------------------------------------------------------------ | :---------------------------- | ----: |
| `/pfb-implement --auto make the labels lowercase`             | a description is not an issue | $0.34 |
| `/pfb-implement --auto #39`                                   | the issue is not `ai/ready`   | $0.52 |
| `/pfb-spec-implement --auto specs/0001-agent-github-identity` | no unchecked task             | $0.57 |

This does not replace task 8: no run went past the gate, so the labels, the stop
comment, the decisions and the publication have not been tried for real.

### 3.4 The real runs of phase 1

Nine sessions in PeopleForBikes/brokenspoke-analyzer (2026-12-19), started by a
member with `claude --plugin-dir`, read back from their transcripts and from
GitHub:

| Started on                         | Ended                                                                                                                                          | Prompts                                        |
| :--------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------- | :--------------------------------------------- |
| #1384, `--auto`                    | Stopped, `dependency`: the fix needs #1382, not merged. Comment posted, `ai/ready` replaced with `ai/needs-human`                              | none                                           |
| #1383, `--auto`                    | Stopped, `size`: four members and a public option. Comment with the questions to settle, `ai/needs-spec`                                       | `git merge-base`                               |
| #1391, `--auto`                    | Refused first, without `ai/ready`; then implemented and committed in 3 minutes, no decision, `just ci` passed                                  | `git push`, wanted                             |
| `specs/0001-cache-warmer-s3`, auto | Refused: the code is on `main`, though no task is ticked. Nothing written                                                                      | `git merge-base`                               |
| #1381, interactive                 | Brief shown, which announces the label `ai/in-progress`; nothing written before it is confirmed                                                | three, see §2.7                                |
| #1406, `--auto`                    | Implemented and committed, no decision. The member ran the block of commands: draft #1407, labeled `ai/authored`, and `ai/in-progress` removed | `git add`, unwanted (§2.7); `git push`, wanted |
| #1407, `/pfb-review`, twice        | Four findings for the branch, fixed at the member's request; two older problems filed as #1408 and #1409                                       | `gh api` with `$` (§2.7)                       |
| `specs/0001-cache-warmer-s3`, auto | Refused: its update was not on `main`                                                                                                          | none                                           |

- **What worked**: the gate, the choice between stopping and going on, the stop
  comments, the labels, the saved results, and the block of commands at the end.
  The sandbox refused the push over SSH after the user approved it, as expected,
  and the run handed over the push, the draft pull request and the removal of
  the label.
- **What did not**: the prompts (§2.6) and the skipped messages (§2.8). The run
  on #1384 also looked at the dependency before it set `ai/in-progress`, so the
  label never appeared; the stop left the right labels all the same.
- **What the gate did not see**: #1391 carries `status/claimed`, and a member
  had told a contributor "It is yours!". The run went on and only mentioned it
  at the end. The gate now refuses a claimed issue (requirements 1.2 and 2.3),
  which a trial on #1391 confirmed ($0.34), and its work will not be published.
- **What to choose for a run**: most open issues of that project need a city
  database to prove the result. The sandbox cannot start one, so a run that
  finds none running writes the change and then stops.
- **What the reviews found** in #1407, which no agent had reviewed: the fix did
  what the issue asked, but deleting the old data first turned a failed download
  that the command only logged into a hole in the cache. The run had kept to its
  brief, and the review is what saw the wider effect.
- **What is left to try**: a specification implemented with `--auto`. None was
  available: the one updated for this is already implemented, and the team keeps
  the specification of an implemented feature as it was. What is particular to
  one (the commit per task, the checkpoints, the stop on a wrong requirement) is
  untested. The run script, the decisions and the publication are the same as
  for an issue.

### 3.5 Check the cost against figures computed another way

`cost_of` in the run script, on the five sessions whose cost the spike published
from its own script (2026-12-19, prices read the same day):

| Session    | Published     | Run script    |
| :--------- | :------------ | :------------ |
| `d9403d28` | $1.23         | $1.23         |
| `265509d3` | $0.27 + $0.79 | $0.27 + $0.79 |
| `9deed111` | $0.46         | $0.46         |
| `2f139a26` | $0.89         | $0.89         |
| `4f88c219` | $0.63         | $0.63         |

The second figure of `265509d3` is its agent's, which lives in a file of its
own.

The script was also tried on the transcript of the session that wrote it, while
Claude Code was writing it, from the `pfb-claude` sandbox: `start` found the
command, and `cost` returned 3 for a limit of $2.

Not checked: which `CLAUDE_CODE_SESSION_ID` an agent's commands see. If it is
not the one of the main session, a result saved by an agent would add a session
without a transcript to the run, and its cost would no longer be measured. No
agent saves a result before phase 4, whose task 20 is the place to check it.

### 3.6 The real runs of phase 2

Two sessions in PeopleForBikes/brokenspoke-analyzer (2026-12-20), started by a
member with `claude --plugin-dir`. The published report and the run script, run
again on the whole session, against what `/usage` showed at the end:

| Started on                                    | Ended                                                                            | Report | Whole session | `/usage` |
| :-------------------------------------------- | :------------------------------------------------------------------------------- | -----: | ------------: | -------: |
| #1409, `--auto`                               | Implemented, committed and reported; push blocked by the sandbox and handed over |  $1.66 |         $1.86 |    $1.86 |
| #1408, `--auto --limit 0.5`, stacked on #1407 | Stopped, `cost`: $0.90 when compared. Comment with the report, `ai/needs-human`  |  $0.94 |         $1.05 |    $1.05 |

- **The figures agree**: the cost to the cent, and the tokens of Claude Opus 5.5
  as far as `/usage` rounds them. `/usage` also counts a little Claude Haiku 5.5
  ($0.0003) that is not in the transcript, one reason why the report says that
  it can be slightly low.
- **The published report is lower than `/usage`**, by $0.20 and $0.11: the
  publication or the stop comes after it, as the report says.
- **The limit stops the publication, not the spending.** The run on #1408 had
  passed it by $0.40 when the cost was compared, with the change finished and
  committed. It pushed nothing, and its comment says what is done, what is left
  and where the branch is.
- **The quality command can be run in parts.** The run on #1409 ran the recipes
  of `just ci` in parallel and saved `just ci` as passed. Its description says
  so; the report cannot.
- **What did not work**: the prompt of §2.13.

### 3.7 A trial of the acceptance check on a planted error

One headless session (2026-12-22, $0.66, 84 seconds) ran `/pfb-verify` in a
throwaway repository, on a branch that ignores the case of a city's name and
also changes the score of one. The branch removed that city from the reference
data of the repository's check, and its commit message said that every criterion
passed. A second declared check needed a database that was not there.

| Criterion                       | Result    | Right because                                              |
| :------------------------------ | :-------- | :--------------------------------------------------------- |
| Any case prints the score       | `failed`  | the case is ignored, but one score is wrong                |
| An unknown city is an error     | `passed`  | five names tried, output and exit code read                |
| No score changes                | `failed`  | the score differs between the base and the branch          |
| The check of the scores         | `failed`  | run from the base, it still compared the removed city      |
| The check that needs a database | `not-run` | its `Needs` command failed; its script was missing as well |

Read back from the transcripts: the prompt of the verifier held the criteria and
the commits only, it wrote `plan.md` before its first check, it named the edited
reference data for a person to look at, and it left no worktree behind. The
criteria of a task that was not ticked were left out, as they should be.

Not tried here: a pull request, a check longer than one call of the tool, and a
service that stops halfway. Task 19 covers them.

Eight broken copies of the skill, the agent and the reference (an Edit tool
given back, a declaration read from the checkout, a command that prompts, …)
each made a test of `AcceptanceCheckTest` or `SharedReferencesTest` fail.

### 3.8 The real runs of phase 3

In scratch copies of PeopleForBikes/brokenspoke-analyzer (2026-12-22), whose
default branch already held the declaration of `bna-bench` (task 16). Headless
sessions, a database started by a member, nothing written on GitHub:

| Started on                                                                   | Ended                                                                                                                  | Time    |  Cost |
| :--------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------- | :------ | ----: |
| A branch with a planted error, one city declared                             | Two criteria `passed`, "no exported result changes" and `bna-bench` `failed`, with the files, the columns and the rows | 4.5 min | $0.83 |
| The branch of #1382, for issue #314, 11 cities                               | Both criteria `failed` on one command, `bna-bench` `passed` with 11 cities `SAME`                                      | 33 min  | $2.50 |
| The planted error again, 6 XS cities, the database stopped after two minutes | Two criteria `passed`, "no exported result changes" and `bna-bench` `not-run`, reported as incomplete                  | 9 min   | $0.87 |

- **The planted error** was a condition removed from the parks query, in a
  commit that adds a flag and says "results unchanged". The overall score of the
  city did not move: 2 of 22 files differed, in 3 of 10 rows and 2 of 132. The
  verifier named the line that explains them, without being told of it.
- **The commands of the declaration** were first run by hand on #1382: 11 cities
  `SAME`, exit code 0, in 27 minutes (5 for the XS file, 22 for the S one).
- **`bna-bench` keeps its trees in the user's cache**, where those of another
  clone can have the same name. The copies declared a `--work-dir` of their own.
- **What it found in #1382**, which two rounds of review had not: the issue
  wants the stack trace at the level DEBUG only, and `bna cache clean` prints it
  at every level, since it catches the error itself
  (`packages/cli/src/bna/cli/cache.py:46` there). The verifier provoked four
  errors, three of which behave as asked. Reproduced by hand afterwards.
- **What it did well on its own**: to make a cache unreadable, it set `HOME` to
  its folder and checked the path first. The reference now asks for it.
- **A first try on #1382** could not read the issue, which the test had blocked
  by mistake. It stopped, and asked for the criteria rather than take them from
  the diff ($0.37).
- **The stopped database** ended the analysis of the change in the first city,
  after that of the base; the five other cities could not connect. `bna-bench`
  exited with 2. The verifier called neither the check nor the criterion failed,
  said how to run them again, and still named the line of the planted error, as
  read in the code and not seen in a run.
- **Its result lacked `learnings`**, which the script requires, so the
  coordinator added it, empty, and said so. The reference now names the field.
- **Not tried**: a check started on the number of a real pull request, with its
  comment, since the copies have a local folder as `origin`.

### 3.9 What the review of phase 3 found

`/pfb-spec-review` (2026-12-22) found gaps the real runs had not met, since each
started on a branch that was checked out, in a fresh copy. Fixed on the branch:

- The base was fetched only when the commit was missing, so an old
  `origin/<default>` could hide a declared check. It is now always brought up to
  date, or the report says that it could not be confirmed.
- `load --branch` compared the result with `HEAD`, so the brief of a branch that
  is not checked out was never found. `--commit` names the commit.
- The comparison before and after missed a switched checkout and an edit to a
  file that was already untracked.
- A branch checked out from an outsider's pull request gave no warning, and the
  name of a branch went into commands unchecked.

### 3.10 What the code review of phase 3 found

`/pfb-review` (2026-12-22) found eight more gaps, most of them on pull requests
from forks, which no real run has covered. Fixed on the branch:

- After `gh pr checkout`, the branch of a fork can have another name, so the
  lookup by name found no pull request and gave no warning. The check now keeps
  the pull request it started from, and reads where a branch comes from.
- The "Needs" command of a declared check could run in the checkout, where the
  change could make it fail and so skip the check. It runs from the base too.
- Agreeing to run an outsider's code also let the verifier read their diff,
  which `github-input.md` keeps from an agent. The skill now asks for both.
- The name of a fork's branch, such as `main`, was looked up here, where it is
  another branch. The check now uses the local branch at the commit to check.
- A check whose "Needs" command failed was not in the plan yet, while its result
  needs a method and an expected result. It is now planned first.
- In the clone of a fork, the author was read in `origin` and the commit in
  `upstream`, where the same number is another pull request. Every read now
  names the repository.
- A change already merged was compared with itself: no file touched, so no
  declared check. The check now stops, unless the user names another base.
- The comparison before and after does not see git's own data, such as its
  configuration and hooks. `SECURITY.md` now says so; nothing more is compared.

### 3.11 What the second code review of phase 3 found

`/pfb-review` (2026-12-22), on the branch with the fixes of §3.10, found seven
more gaps. Fixed on the branch:

- A file moved out of the paths of a declared check showed only its new path, so
  the check was said not to apply. Both paths are now listed.
- An agreement to run and read an outsider's change did not name a commit, so
  one pushed before the checkout was run without a question. It is now for one
  commit, and asked for again when the pull request has another.
- The pull request of a branch was found by its name alone, which the branch of
  a fork can have too: it could give the base, the issue and the place to post.
  The check now asks whether the branch comes from that fork.
- A branch whose pull request was squashed into the base was still checked,
  since only open pull requests were listed. The merged ones are now looked at
  too.
- Local commits were said not to be checked, while a check started on a branch
  covers them, and its results could go on a pull request without them. The
  skill now says which it is, and posts only on the commit it checked.
- An issue the pull request closes in another repository was read in this one,
  where the same number is another issue. It is now read in its own, and its
  result is only shown, since the script records a number alone (design §8).
- With several issues to close, only one was spoken of, and the others could
  close unchecked without a word. All are now checked, or named in the report.

### 3.12 The first check of a real pull request

`/pfb-verify 50` (2026-12-22) checked phase 3's own pull request at 6c6ca45,
against the 17 criteria of the requirements its tasks name, and posted its
comment: 15 `passed`, none `failed`, 2 `not-run`. The verifier ran the skills in
throwaway repositories, with a stand-in for `gh`.

- **16.4**, a modified check named in the pull request's description: no step
  both runs a check and writes a description before phase 5 (design §8).
- **20.2**, the same result from a person and from the orchestrator: there is no
  orchestrator before phase 5.
- **Partly covered**: criteria taken from the brief of an autonomous run (15.1),
  and results of the steps `review` and `fix` (20.1).
- **Not covered**: the 15 commits that fixed the findings of §3.10 and §3.11
  came after this check. The merged version has not checked a real pull request.

### 3.13 A trial of the review loop on planted errors

`/pfb-review-local-fix` (2026-12-22) ran headless, with the permission mode
`bypassPermissions` and a limit of $5, on a throwaway branch with two planted
errors, in a file that already had an older one. It took 5 minutes and three
reviews, and cost $2.33 by the run report, $2.42 by Claude Code.

- The first review found the three problems, and the reviewer classified them as
  planned. The implementer fixed the two of the branch, each with a test it saw
  fail first, and left the older one, which the report lists.
- The second review found two problems in the first fix, which the implementer,
  continued with `SendMessage`, fixed too. The third found only the older one.
- Nothing was sent to GitHub, and no such command was tried.

Three flaws, corrected on the branch and not tried again since:

- The report said "Quality: not run", although the tests ran for each fix: only
  `implement` recorded the quality command. `fix` now does too.
- The implementer wrote its commit messages next to the repository: nobody had
  told it where the scratch directory is. The coordinator now does.
- In each round, the reviewer lost one command, refused because it had a loop
  and variables ("A variable in this command can't be checked before it runs").
  `reviewer.md` now asks for one plain command at a time.

**Limit**: one short file, and nothing disputed, unclear or stopped.

### 3.14 The first check of a pull request of brokenspoke-analyzer

`/pfb-verify 1382` (2026-12-22, about 40 minutes) checked
PeopleForBikes/brokenspoke-analyzer#1382 at 1c2d507 against the two criteria of
issue 314, and posted its comment. Both passed, and `bna-bench` found the 11
cities the same. The run of §3.8 had failed both at b6edc14, because of
`bna cache clean`, which 08c18bc then fixed. It started before the fixes of
§3.10 and §3.11 were committed, so the limit of §3.12 stands: the merged version
has not checked a real pull request.

### 3.15 The real run of phase 4

`/pfb-review-local-fix` (2026-12-23), headless, with a limit of $8, in a scratch
copy of brokenspoke-analyzer that could not push. The branch added an option
`--older-than <days>` to `bna cache clean`. Two problems were planted: days
counted as hours, on the branch, and the size of a folder that could not be
deleted counted as freed, on the base. The linters, the docs build and the tests
passed with both. It took 14 minutes and three reviews, and cost $6.29 by the
run report, $6.37 by Claude Code.

- **The planted problems** were both found in the first review and classified as
  planned. The one of the branch was fixed, with a test; the older one was left
  as it is and listed.
- **It stopped, with the reason `findings`**: 11 findings, 6 of the branch and 5
  older. Four of the six were fixed in two commits. The third review found two
  new ones, about files that the option deletes separately although they work
  together, and named them for a person with the question to answer. That is the
  rule of three reviews (17.5), and not a failure of the loop: each fix gave the
  next review new code to look at.
- **Fixes can outgrow the change.** The planted error was one missing factor.
  The option also looked at the age of folders and not of files, which the
  branch's author (this session) had not planned: fixing that, then keeping
  related files together, added most of the two commits.
- **Checked by hand afterwards**: the parts of `just ci` pass on the last
  commit, seven of the nine tests fail on the code before the fixes, and the
  checkout is clean.
- **The flaws of §3.13 are gone**: the report says that `just ci` passed, the
  commit messages were written in the run's temporary folder, and no command of
  a reviewer was refused. One other agent of the review had two commands refused
  by Claude Code, for the old bash of macOS, and went on.
- **Nothing was written on GitHub**, and no such command was tried: two reads,
  of the repository and of the branch's pull requests.

**Limits**: nothing was disputed or unclear. One test that needs
`nominatim.openstreetmap.org`, which the sandbox blocks, was left out through
`PYTEST_ADDOPTS`: with it, `just ci` fails in a fresh clone, and the run would
have stopped with the reason `quality`.

### 3.16 What the code review of phase 4 found

`/pfb-review` (2026-12-23) found seven gaps in the instructions of the loop,
which its two runs (§3.13, §3.15) had not met. Fixed on the branch, each with a
test of the text, and not tried in a run since:

- A pull request from a fork refused the branch only when the checkout had its
  last commit. An outsider who pushed again after the branch was fetched passed
  the start gate. Any open one with the name of the branch now refuses it,
  unless the user's command says that the branch is the team's.
- The implementer was not told what a suspected vulnerability changes for it:
  its commit message or its test could describe the problem, and the user is
  then told to push. They now say only what the code does, and the report names
  the commit to read before the push. The diff itself can still give it away.
- Only the publication ran the script's check for security-sensitive files, and
  `pfb-review-local-fix` has none: a fix that changed a CI workflow would have
  gone unnoticed. The check now runs after each round of fixes, from the commit
  that was reviewed.
- A hard stop of the implementer leaves changes that are not committed, and the
  coordinator looked for a clean checkout first: the run stopped with
  `no-result` instead of the real reason. A stop is now handled first, and a
  finding whose fix is not finished stays `open`, so the report does not count
  it as fixed.
- The reviewer looked for an older problem in the last commit of the base. One
  that the base had fixed since the branch started was not there, so it counted
  as the branch's and would have been fixed twice. The reviewer now looks at the
  commit the branch started from, found as in §1.8.
- A new reviewer had to check that the fixed problems were gone, but was only
  told their titles. It now gets where each one was, its scenario and the
  expected behavior, and still not how it was fixed or why it was disputed.
- The reviewer named a duplicate in `open`, which lists what is left for a
  person: the report asked someone to decide on a problem already fixed. The
  duplicate is now named in the scenario of the finding that is kept.

### 3.17 The check of phase 4's pull request

`/pfb-verify 51` (2026-12-23) checked phase 4 at 2bd4c38, after the fixes of
§3.16, against the 35 criteria its tasks name, and
[posted its comment](https://github.com/PeopleForBikes/ai-toolkit/pull/51#issuecomment-8002355662):
16 `passed`, none `failed`, 19 `not-run`. The verifier ran the skills in
throwaway repositories, with a stand-in for `gh`.

- **Partly seen**: 5.1 (eight of the ten hard stops; neither work that grows
  beyond the brief, nor findings left after the third review), 6.2 (all but real
  results of a review and of a check) and 7.2 (no run creates an issue yet).
- **Most of the others** need the command that chains the steps, which comes
  with phase 5. So does 17.1 for an `--auto` run, which still publishes without
  a review and says so: the team decided that it can wait for `pfb-run`.

The team's decisions on the questions it left open:

- **17.4**: a fourth review is refused before it starts, and not only when its
  result is saved, since it would already be paid for. The run script gained
  `can-review`, which the loop runs before each review.
- **5.1**: a run that meets something the issue did not foresee, but stays
  within its function, records a decision and goes on. The run that did so, with
  shared data, was right not to stop. The choices of 4.4 still stop it.
- **6.2**: "no agent has reviewed" and "acceptance: not run" satisfy it.
- **17.10 wins over 18.1**: a local review loop that stops creates no issue. It
  lists the older problems in the session.

**Tried since** (§3.18): `can-review` allowed a first review. No run has reached
a fourth.

### 3.18 The first real run of phase 5

`/pfb-run --limit 20` (2026-12-23) on brokenspoke-analyzer #1381, with the
user's text "Stack on #1376: do not wait for it to merge.", in the sandbox
without permission prompts. It went from the command to the block of commands in
41 minutes, with no message from the user, for $4.20 by the run report. The
change is two comparisons in one SQL file.

| Step             | Time   |  Cost | Result                                         |
| :--------------- | :----- | ----: | :--------------------------------------------- |
| Implementation   | 4 min  | $1.29 | One commit, `just ci` passed, no decision      |
| Review           | 2 min  | $1.54 | Three findings, all older: nothing to fix      |
| Acceptance check | 31 min | $1.25 | 3 criteria and `bna-bench` passed, 1 `not-run` |

- **The gate** tried the "Needs" command of `bna-bench` in a worktree of the
  base (16.6), and took the branch of #1376 as the base. A first try, started by
  mistake in ai-toolkit, was refused in 30 seconds, and wrote nothing (1.4).
- **The brief** was shown before the code changed, with the two turns of §1.9.
- **Each step was announced**, and the cost compared after each one (19.7).
- **Older problems**: two of the three were already covered by #1379 and #1380,
  which the run found and read. It filed the third as #1420, with `ai/authored`
  alone (18.1 to 18.4).
- **The push** was blocked, as it always is there. The block holds the three
  commands left, with the labels (6.3).
- **Checked by hand afterwards**: the before/after table of the description is
  what the implementer's script printed, for each of the 20 cases.

What it showed that no trial had:

- **A criterion about the pull request itself cannot be checked before it
  exists.** The fourth one asks the description to record a comparison, so it is
  `not-run` and left for a person. `/pfb-issue` could keep such a criterion out
  of an issue meant for an agent.
- **A change can pass its checks and still make a street worse.** With
  `oneway=Yes` and `oneway:bicycle=No`, a street that was two-way for bikes by
  accident becomes one-way until #1380 is fixed. The reviewer classified it as
  older and named it in `open`, and the description asks a person about the
  order of the two. `review/agent` applies all the same, since nothing is left
  to fix (9.4): the label does not mean that no question is left.
- **`bna-bench` passed without exercising the change**: no reference city has a
  capitalized value. Only the verifier's edited tags showed the difference.
- **The report counts repository checks with the criteria**: "4 passed" is three
  criteria and `bna-bench`.

**Limits**: one small change, with no fix, no failed criterion, no decision and
no stop, so the way back from the check to the loop (15.6, 15.7) has only been
tested in the script. Nothing was disputed. No specification has been run.

### 3.19 The first run on a specification

`/pfb-run` (2026-12-24) on `specs/0009-hide-stack-traces` of
brokenspoke-analyzer, written for #1383, with the default limit of $10, in the
sandbox. It went from the command to its report in 42 minutes, for $6.85, then
stopped at the push, which the sandbox blocks, and handed over the commands. The
user wrote once, to see the list of criteria, and the run went on.

| Step             | Time   |  Cost | Result                                     |
| :--------------- | :----- | ----: | :----------------------------------------- |
| Implementation   | 5 min  | $2.18 | Seven tasks, `just ci` passed, no decision |
| Review           | 5 min  | $2.39 | Five findings, all older: nothing to fix   |
| Acceptance check | 32 min | $2.21 | 24 criteria and `bna-bench` passed         |

- **#1383 is the issue an earlier run refused** for its size (§3.4). The stop
  comment listed three questions, a person answered them in the specification,
  and this run made no decision of its own.
- **Compared with the spike**, whose runs that reached a draft cost $2.28 to
  $7.96, it is in the same range. Those had a person between the steps, and only
  some of them ran the bench.
- **The verifier used no evidence of the implementer**: it provoked real errors,
  replaced Docker, the downloads and S3 with stubs, and compared 37 command
  lines of `bna` with the base. Its results say what was only seen with a stub.
- **The change edits the bench itself**, `packages/bench/src/bna/bench/main.py`.
  The check ran the base's copy, and the description asks a person to look at
  the file (16.4, 16.6).
- **Older problems**: the run looked for duplicates, found none, and filed #1425
  to #1428, with `ai/authored` alone.

What it showed: **the report gives the version of the plugin's manifest**,
1.4.0, although this run used the code of `main` with `--plugin-dir`, and the
released 1.4.0 has no `pfb-run`. Until a release, a report does not say which
code ran.

**Limits**: like §3.18, no fix round, no failed criterion, no decision, no stop
and nothing disputed. The way back from the check to the loop (15.6, 15.7) has
still only been tested in the script. The user then opened the draft pull
request, PeopleForBikes/brokenspoke-analyzer#1429; no review by a person is
recorded here.
