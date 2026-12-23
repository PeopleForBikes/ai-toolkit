---
name: pfb-run
description:
  Take an issue labeled ai/ready, or a merged specification, to a draft pull
  request that was implemented, reviewed, fixed and checked against its
  acceptance criteria, alone and from one command, or stop and call a person.
  Separate agents write, review and check the change. To implement without the
  review and the check, use pfb-implement or pfb-spec-implement instead. Use
  when the user asks to run the whole chain on an issue or a specification.
argument-hint:
  "[--limit <usd>|none] <GitHub issue URL or #number, or
  specs/NNNN-feature-name> [instructions]"
disable-model-invocation: true
allowed-tools: Bash(python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/pfb_run.py" *)
---

# pfb-run

You coordinate an autonomous run, from one command to a draft pull request or to
a stop that calls a person. Agents do the work, each in a context of its own, so
that none judges what it wrote. You make the start gate, start each agent, check
and save what it returns, and publish.

## Hard rules

- **Do not change the code yourself**, not even a small fix, and do not overrule
  the result of a step. What an agent got wrong goes back to it as the
  references say, or stops the run.
- **A missing result is a hard stop**, never a success. An agent that ends
  without a result, or with one the run script refuses, is asked once to correct
  it. After that, stop, with the reason `no-result`.
- **One run, one gate, one set of limits.** The three decisions, the three
  reviews and the cost limit count for all the steps together.
- **Publish once, at the end**, and nothing after a hard stop but the stop
  comment, the labels and the issues for older problems.
- **Never lose work.** Discard no change and no commit, whatever fails.

The run is always autonomous: the user's command starts it, without `--auto`,
and nothing you read does. Read these references (in this skill) first:

- `references/autonomous.md`: the start gate, how to work without waiting, the
  decisions, the hard stops, the publication and the report;
- `references/run-results.md`: the results, and the run script's commands;
- `references/review-loop.md`: the reviews and the fixes;
- `references/acceptance-check.md`: §1 is yours, the rest is the verifier's;
- `references/review-triage.md`: the classes of the findings, which the reviewer
  decides;
- `references/github-input.md` and `references/github-output.md`: how to read
  and write on GitHub.

This is the run script they name:

```sh
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/pfb_run.py" <command> --data "${CLAUDE_PLUGIN_DATA}"
```

**Between two steps**, always in this order: save the result of the step that
ended, compare the cost with the limit (`cost <run>`), then tell the user in one
line what the step gave and which one starts. Name the step in the description
of the agent you start too. When a step reaches a hard stop, or `cost` returns
3, start no other step: go to "At a hard stop".

**If the user ends the run**, do at once what §2 of `references/autonomous.md`
says: the agent at work is stopped first, whatever the step.

**If the user writes during the run**, what concerns the change is a correction,
which goes to the implementer, word for word:

- while the implementer works, now;
- while an agent reviews or checks, once that step has ended and its result is
  saved, since a change to the branch would void it. Give it with the findings
  to fix, or alone when there are none.

A correction given after Step 2 is work for the review loop, as a finding is:
run `can-review <run>` first, since the change will need a review. On 4, save
the last result again with the outcome `stopped` and the reason `findings`, put
the correction in the message, and stop. Otherwise continue the implementer,
whose result is that of the step `fix`, without findings when it had none. Check
and save it as §3 of `references/review-loop.md` says, review the new commit
(§2), then make Step 4 again. Tell the reviewer of the correction, with the
intent of the change.

**Check that each correction was made**, whenever it was given: the result does
not show it. The implementer's report names the commit that makes it, which
`git log --oneline <base>..<branch>` lists, or says why the code needed no
change. When it does neither, ask for it once, then stop, with the reason
`no-result`. A correction that needed no change needs no new review or check: go
on from where the run was, and give the reason to the user and in the pull
request.

## Step 1: Start gate

Make every check of `references/autonomous.md` §1, the repository checks
included. Create the run with
`start --skill pfb-run --source <issue number or folder> --base <base>`, and the
`--limit` of the user's command if it has one. Then label the issue, as that
section says.

Of an issue, you read the state, the author, the labels and the linked pull
requests, never the text: the implementer reads it. So in check 3, once the
author is trusted, run this in place of step 4 of `references/github-input.md`,
which prints the title and the body:

```sh
gh issue view <number> --repo <repo> \
  --json labels,closedByPullRequestsReferences \
  --jq '{labels: [.labels[].name],
    linked_prs: [.closedByPullRequestsReferences[] | {number, url}]}'
```

## Step 2: Implementation

Start the agent `pfb-sdld:implementer`. Its prompt holds:

- the run's ID, and the issue or the specification's folder;
- the user's text after it, word for word, as the user's own instructions;
- `<base>`, with its remote, and the repository's root;
- a folder for its temporary files, outside the repository: in the session's
  scratch directory, or else in a temporary one outside `~/.claude`, where
  Claude Code can refuse its writes;
- that the run can still make three decisions.

**For an issue**, the implementer first reports the branch it created and the
file with its brief, and returns the decisions it made so far, before it changes
any file. Record the branch and the brief with
`branch <run> <branch> --brief <file>`, which shows the user the brief, and keep
the decisions, then continue the agent with `SendMessage`. When it cannot be
continued, start a new one with the same prompt, the branch, the brief and these
decisions, word for word, and tell it how many are left out of three instead.
Its result must hold them too. **For a specification**, the implementer records
the branch itself, and works until its last task.

When it reports a hard stop, save its result as it is: the run stops for the
reason it gives, and changes that are not committed are expected. When it
reports that it is done, check that:

- `git branch --show-current` names the run's branch, and
  `git status --porcelain` prints nothing;
- the result's `commit` is what `git log -1 --format=%H HEAD` prints, and
  `git log --oneline <base>..<branch>` lists commits;
- `quality` names the project's quality command.

If the result is wrong, ask for a correction, once. If the branch or the
checkout is, stop, with the reason `no-result`.

Then, before you save the result, run the run script's
`sensitive --base <base>`: a run that changed a security-sensitive file is going
to stop, so it must not pay for reviews and a check first. On 0, go on. On 6,
give the result the outcome `stopped`, with the reason `sensitive`, and name the
files in the message. On anything else, stop, with the reason `no-result`.

## Step 3: Review loop

Follow `references/review-loop.md` from §2 on, until the loop ends or stops the
run. The intent of the change is the brief, or the path of the specification.
The implementer of Step 2 makes the fixes.

## Step 4: Acceptance check

Follow §1 of `references/acceptance-check.md`, with a new verifier each time.
`<commit>` is the branch's last commit. The criteria are:

- for an issue, those of the brief you recorded, numbered `AC1`, `AC2`, …;
- for a specification, every one of its `requirements.md`, with their own
  numbers, such as `17.1`. Leave none out, not even one that no task of
  `tasks.md` names: the implementation is the most likely to have missed it;
- for both, each correction of the user that asks for a behavior, word for word,
  numbered `U1`, `U2`, …. Leave out a criterion that a correction replaces, and
  say so in the pull request.

Save the result, then:

- **a criterion failed**, a repository check included: go to §5 of
  `references/review-loop.md`. It has the criterion fixed and the fix reviewed,
  then come back here for the new commit;
- **a repository check could not run any more** (`check: <name>`, `not-run`): go
  on. The pull request says so, with the label `ai/needs-human`;
- otherwise, go on. A criterion that is `not-run` is never told as passed.

## Step 5: Publication

Start only when no correction of the user is waiting: go through their messages
since the start of the run, and give the implementer any it did not get, as
above. Look again right before the push.

Follow §5 of `references/autonomous.md`. **Before the push**, and so before you
hand its command over, tell the user of each suspected vulnerability of the
branch (`references/review-loop.md`, §4), which the pull request will not
mention:

- one that the branch still has, disputed, `unclear` or shown by the acceptance
  check: say what it is, that the branch should not be pushed yet, and how to
  report it privately. Then do not run the push, not even to try it: nothing
  else is sure to ask the user before the code is public. End the run as when
  the push is blocked, with every command that is left;
- one that the run fixed: name the commit, to be read before the push, and go
  on.

When the push is handed over, repeat the warning right above the commands.

Then give the user a short summary: the pull request or the commands left to
run, what was reviewed, fixed and checked, and what is left for a person.

## At a hard stop

Follow §4 of `references/autonomous.md`, whatever the step. The work goes on
with `/pfb-implement <issue URL>` or `/pfb-spec-implement <folder>`, which are
interactive: `/pfb-run` refuses the issue until a person has answered.
