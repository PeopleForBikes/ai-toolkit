# Findings: A Manually Started Software Factory

Everything non-obvious learned while implementing this feature: behavior that
looks like a bug unless you know it is deliberate, traps in the libraries and
tools, and what worked. Each entry says what the rule is, how it was caught, and
what it cost.

Status: phase 1 in progress; keep it current as the code changes.

## 1. Behavior that does not survive a naive implementation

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

## 3. Method — what actually worked
