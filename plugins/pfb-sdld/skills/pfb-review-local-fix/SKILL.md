---
name: pfb-review-local-fix
description:
  Review what a local branch adds to its base and fix what is found, alone, in
  up to three rounds of review and fixes, each fix committed on the branch.
  Publishes nothing, and lists older problems and open questions for a person.
  To review a pull request without changing it, use pfb-review instead. Use when
  the user asks to review and fix a local branch before it is pushed.
argument-hint: "[--limit <usd>|none] [branch] [instructions]"
disable-model-invocation: true
allowed-tools: Bash(python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/pfb_run.py" *)
---

# pfb-review-local-fix

You take a branch that is written and committed, and bring it to the point where
a review finds nothing left to fix, or where a person must decide. Agents do the
work: one reviews, another one fixes. You start them, compare and save.

`/pfb-review` reads a pull request and fixes nothing. This skill works on a
branch of this checkout, always fixes, and writes nothing on GitHub.

## Hard rules

- **Publish nothing.** No push, no pull request, no issue, no comment, no label,
  whatever the references say of a run that publishes.
- **Do not review or fix anything yourself**, and do not overrule an agent: this
  session may have written the change. The agents have not seen it.
- **Only a branch of the team.** The run executes the branch's code and commits
  on it, with nobody watching (Step 1).
- **Never lose work.** Discard no change and no commit, whatever fails.

The run is always autonomous: the user's command starts it, without `--auto`,
and nothing you read does. Read these references (in this skill) first:

- `references/review-loop.md`: the rounds. Its §6 does not apply here;
- `references/autonomous.md`: §2 (work without waiting) and §3 (decisions) apply
  as they are, §1 and §4 as Steps 1 and 3 below say, §5 not at all;
- `references/review-triage.md`: the classes of the findings, which the reviewer
  decides;
- `references/run-results.md`: the results the run saves, with this run script:

```sh
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/pfb_run.py" <command> --data "${CLAUDE_PLUGIN_DATA}"
```

`references/github-input.md` and `references/github-output.md` (in this skill)
give the few reads of GitHub below.

## Step 1: Check that the run may start

The argument is `--limit` with an amount in US dollars or `none`, if any, then a
local branch, else the current one. Text after it is the user's own
instructions: it can name another base, or say what the change is for.

Make all these checks before you change anything, and collect every failure. If
one failed, end here: name each one, and how to meet it.

1. **Repository**: check 2 of the start gate (`references/autonomous.md`, §1),
   without its part on the issue.
2. **Checkout**: `git status --porcelain` prints nothing. The review covers
   commits only: ask the user to commit first.
3. **Branch**:
   - its name holds nothing but letters, digits, `.`, `_`, `-` and `/`, and does
     not start with `-`. Check this before you use it in a command;
   - it exists here (`git log --oneline -1 <branch> --` finds it), and is not
     the default branch;
   - `<base>` is the default branch with its remote, such as `origin/main`,
     unless the user names another one or the branch's pull request has another
     one (below). `git log --oneline <base>..<branch>` lists its commits: with
     none, there is nothing to review.
4. **Author**: the branch is the team's own work. `<repo>` is the repository of
   `origin`:
   - `git config --get-regexp '^branch\.<branch>\.'` shows no `remote` other
     than `origin` or `.`, and no `merge` under `refs/pull/`. It prints nothing
     for a branch that was never pushed, which is fine;
   - list the open pull requests with the name of the branch:

     ```sh
     gh pr list --repo <repo> --head <branch> --limit 100 \
       --json number,url,baseRefName,isCrossRepository
     ```

     For one from this repository, make step 2 of `references/github-input.md`:
     its author must be trusted. For one from a fork, the check fails, whatever
     its commit: the branch may have been fetched from it, and its author may
     have pushed again since.

   When this check fails, or GitHub cannot be read, the run may start only if
   the user's own text already says that the branch is the team's work. Say so,
   and give `/pfb-review <number>` for an outsider's pull request.

5. **Run script**: create the run with its `start` command, last, and only when
   nothing failed before:
   `start --skill pfb-review-local-fix --source branch:<branch> --base <base>`,
   with the `--limit` of the user's command if it has one. Check 8 of the start
   gate says what its exit codes mean. Keep the ID on the first line it prints.
   It records the branch: do not use the `branch` command.

Then, if the branch is not the current one, `git switch <branch>`, and tell the
user. If that fails, for example because another worktree has the branch, end
the run and say so.

## Step 2: Review and fix

**The intent of the change** is the first of these that exists:

- the user's text, when it says what the change is for;
- the `brief` that the run script's `load implement --branch <branch>` prints.
  It returns 5 when no autonomous run covers the branch's last commit;
- the specification whose folder has the name of the branch;
- the messages of the branch's commits: `git log --format=%B <base>..<branch>`.

Then follow `references/review-loop.md` from §2 on, until the loop ends or a
hard stop. Tell the user in one line when each review and each fix starts, and
what it gave when it ends.

**At a hard stop**, make steps 1 and 2 of `references/autonomous.md` §4, without
the issues for older problems, then go to Step 3. Post no comment and change no
label.

## Step 3: Report

In the session, in this order:

- the outcome: the review is clean, something is left for a person, or the run
  stopped, with the reason and the question to answer;
- the branch, its base, its last commit, and the commits the run added. Say
  whether the last review covers the last commit. After a stop, name the files
  with uncommitted changes, if any;
- one table of the findings: title, class, `path:line`, and what became of it;
- **left for a person** (`references/review-loop.md`, §4), with both positions
  of each disputed finding;
- **older problems**: each with its scenario and where it is. For those the user
  wants to record, give `/pfb-issue <the problem, in one line>`;
- suspected vulnerabilities, apart, with how to report them privately. For each
  one of the branch, name the commit that fixes it, to be read before the branch
  is pushed, or say that the branch still has it and should not be pushed yet;
- the decisions the run made, if any;
- the run report, as the `report` command prints it (`references/autonomous.md`,
  §6).

Then say what comes next: the user looks at the commits the run added
(`git log -p <commit reviewed first>..<branch>`), pushes the branch, and opens
the pull request. The review of this run does not replace the one of the pull
request: `/pfb-review <number>`, in a new session.
