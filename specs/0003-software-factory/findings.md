# Findings: A Manually Started Software Factory

Everything non-obvious learned while implementing this feature: behavior that
looks like a bug unless you know it is deliberate, traps in the libraries and
tools, and what worked. Each entry says what the rule is, how it was caught, and
what it cost.

Status: complete for tasks 1 to 7 (`just ci` passes, 123 tests). Task 8, the
real runs of phase 1 with a person, is left; keep this file current as the code
changes.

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
