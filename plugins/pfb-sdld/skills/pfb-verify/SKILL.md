---
name: pfb-verify
description:
  Check the acceptance criteria of a branch or a pull request by running the
  software, in an agent that did not write the change, along with the acceptance
  checks the repository declares. Reports each criterion as passed, failed or
  not run, with the evidence, and fixes nothing. Use when the user asks whether
  a finished change does what its issue or specification asks.
argument-hint: "[branch, or pull request URL or number]"
disable-model-invocation: true
allowed-tools: Bash(python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/pfb_run.py" *)
---

# pfb-verify

You find out whether a change does what was asked, with evidence from running
it. An agent of its own, the verifier, runs the checks. You prepare them, make
sure nothing changed meanwhile, and report.

## Hard rules

- **Fix nothing.** Do not edit the change, commit, push or switch the checkout,
  whatever fails. The author fixes it, then the check runs again.
- **Do not check anything yourself**, and do not correct what the verifier
  reports. This session may have written or discussed the change; the verifier
  has not.
- **Never present a check that did not run as a pass.**
- **The check runs the change's code on this machine.** Agree with the user
  first when its author is outside the team (Step 1).
- Read GitHub only as described in `references/github-input.md` (in this skill),
  and post only with the user's approval, following
  `references/github-output.md` (in this skill).
- Ask with the agent's blocking question tool if it has one (`AskUserQuestion`
  in Claude Code), and not by ending your turn: a new message from the user ends
  the pre-approval of the run script.

`references/acceptance-check.md` (in this skill) says how the check is made, and
`references/run-results.md` (in this skill) describes its result, which is kept
with this run script:

```sh
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/pfb_run.py" <command> --data "${CLAUDE_PLUGIN_DATA}"
```

## Step 1: Find the change

The argument is a branch, or a pull request (URL, `owner/name#N` or a number).
Without one, take the current branch. The default branch has nothing to check:
ask which one is meant.

**`<repo>`**, here and in `references/github-input.md`, is the repository of
`origin` (`git remote get-url origin`). Name it in every command that reads
GitHub: without it, `gh` can read the `upstream` project in the clone of a fork,
where the same number is another pull request. The one exception is an issue of
another repository (Step 2).

**Names of branches** can come from someone outside the team, and git accepts
some that a shell would run. Use one in a command, whether it comes from GitHub
or from this checkout, only when it holds nothing but letters, digits, `.`, `_`,
`-` and `/`, and does not start with `-`. Otherwise stop and tell the user.

**A branch** must exist in this checkout. Its commit is the last one of the
branch, and its base the default branch, unless the user or the branch's pull
request
(`gh pr list --repo <repo> --head <branch> --state all --limit 100 --json number,url,state,baseRefName,headRefOid,isCrossRepository,closingIssuesReferences`)
names another one. That list goes by the name alone, which the branch of a fork
can have too. For a pull request from a fork (`isCrossRepository`), ask the user
whether the branch was checked out from it: if it was, go on as for that pull
request; if not, leave it out, with its base and its issues. Of the others, take
the open one, and ask which one is meant when there are several. Without an open
one, look at those that are `MERGED`, with
`git log --oneline <headRefOid>..<commit>`: when it prints nothing, the pull
request is that of the branch, and the base already has the change (see below);
when it prints commits, the branch has work done since, so tell the user and
leave the pull request out; when it fails, ask the user whether the branch was
merged. Leave out those that are `CLOSED`. When the branch has a pull request,
check its author as in step 1 below: a branch checked out here can hold the code
of someone outside the team. When GitHub cannot be read, tell the user that the
author was not checked, and ask for both agreements of that step, to run the
code and to read it.

When none remains, the branch can still be an outsider's: `gh` can give the
branch of a fork another name here, such as `<owner>/main`. Run
`git config --get-regexp '^branch\.<branch>\.'`. A `remote` other than `origin`,
or a `merge` under `refs/pull/`, means that it may come from a fork: tell the
user that its author was not checked, and ask for the number of its pull
request. With a number, go on as for a pull request; without one, only with both
agreements, as when GitHub cannot be read.

**A pull request** must belong to `<repo>`.

1. **Check the author**: make steps 1 and 2 of `references/github-input.md`. For
   an author who is not trusted, make step 2 first, then tell the user that the
   check would run that person's code here, at the commit to check, which you
   name, with the rights of this session, and go on only if the user agrees,
   preferably in the sandbox. Step 3 of that file still decides whether the text
   may be read, and agreeing to run the code is not agreeing to that: the
   verifier reads the code and the diff, with a shell. Start it only if the user
   has also read the diff and confirms that it is safe to load. Otherwise stop,
   and say why. Both agreements are for that commit only. For a pull request,
   make step 2 again once the user has answered: whenever `headRefOid` is
   another commit, then or later, ask for both again, for the new one.
2. Read where it stands, which shows no text of the author but the names of the
   branches:

   ```sh
   gh pr view <number> --repo <repo> \
     --json number,headRefName,headRefOid,baseRefName,isCrossRepository,closingIssuesReferences
   ```

3. The commit to check is `headRefOid`. Look for it with
   `git log -1 --format=%H <headRefOid>`. If this checkout does not have it, run
   `git fetch origin`; when that is blocked, follow rule 3 of
   `references/github-output.md`, comparing the hashes of the pull request's
   branch. For a pull request from a fork, whose branch `origin` does not have,
   ask the user to check it out with `gh pr checkout <number> --repo <repo>`,
   then make step 2 again and go on with this pull request. Do not start again
   from the branch, which can have another name here: the number, the author
   check and the base stay those of the pull request.
4. `<branch>`, from here on, is `headRefName`. For a pull request from a fork
   (`isCrossRepository`), never use that name: here, it can be an unrelated
   branch, such as this repository's `main`. Take the local branch at the commit
   to check, listed under `refs/heads/` by
   `git log -1 --decorate=full --format=%D <headRefOid>`; with several, ask
   which one. When there is none, ask the user to check it out as in step 3,
   even if the commit is already here.

Then, for both:

- **Bring the base and the default branch up to date**, even when the commit is
  already here: the repository's checks are read on the default branch and run
  from the base, so an old copy gives old checks, or none. Run
  `git fetch origin`; when that is blocked, follow rule 3 of
  `references/github-output.md`, comparing the hashes of each of the two
  branches. If one still cannot be confirmed, go on only if the user agrees, and
  say in the report that the checks may be out of date.
- **Stop when the base already has the change**: when
  `git log --oneline <base>..<commit>` prints nothing, or the pull request is
  `merged`, as the author check or the list of the branch's pull requests says
  (after a squash, its commits are not in the base). The check would compare the
  change with itself, and find that no repository check applies. Tell the user,
  and go on only with another base they name, such as the last commit of the
  base branch before the merge.
- If `git status --porcelain` prints something, tell the user that changes that
  are not committed are not checked.
- For a check started on a pull request, local commits that it does not have are
  not checked either: say so too. For one started on a branch, they are, since
  the commit to check is the last one here: when it is not the `headRefOid` of
  the branch's pull request, say how the two differ, and that the results cannot
  be posted there (Step 6).

## Step 2: Find the criteria

Take the first of these that exists:

1. **The brief of an autonomous run**: the run script's
   `load implement --branch <branch> --commit <commit>` prints the `brief` of
   the last run on this branch. `<commit>` is the commit to check, since the
   branch may not be checked out. When it returns 5, there is none for that
   commit. When the brief is the path of a specification, go to 2.
2. **The specification** the branch implements: its folder has the name of the
   branch, or the change ticks tasks in its `tasks.md`. The criteria are those
   of `requirements.md`, as it is at the commit to check, for the requirements
   named by the tasks the change ticked:
   `git diff <base>...<commit> -- <folder>/tasks.md` shows them. If the change
   edits `requirements.md` itself, tell the user what it edits.
3. **The issues the pull request closes** (`closingIssuesReferences`), every one
   of them, or those the user names, each read with
   `references/github-input.md`. An issue can be in another repository, which
   its `repository` or its URL names: for this issue, that one is the `<repo>`
   of that file, its author check included.

If none gives testable statements, or one of several issues has none, propose
some from what you read, and let the user correct them. Do not make them up
alone.

Number them (`AC1`, `AC2`, or the numbers of the specification) and keep their
text. With several issues, start each ID with its issue, such as `#12 AC1`.
Write them to a file in the scratch or temporary directory.

## Step 3: Record the check

With the run script, create a run for the result, then give it the branch, by
its name without the remote:

- `start --skill pfb-verify --source <issue or folder> --base <base> --limit none`,
  whose first line is the run's ID;
- `branch <run> <branch> --brief <file>`, with the file of Step 2, which it
  shows the user. For a specification, leave `--brief` out and show the criteria
  yourself.

With several issues, the source is the first one of this repository. The script
takes the number of an issue for one of this repository: never give it that of
another. When the criteria come from neither an issue of this repository nor a
specification, or the script cannot run, go on without it, and say in the report
that the result was not saved.

## Step 4: Check

Follow §1 of `references/acceptance-check.md`: note the state of the branch and
of the checkout, start the verifier, then compare. Tell the user what is being
checked, and how long the repository's own checks take when they declare it.

## Step 5: Save and report

Write the result to a file in the scratch or temporary directory and save it
with the run script's `save <run> --file <file>`. If it names wrong fields, §1
says how often to ask for a correction.

Then report in the session:

- the branch or the pull request, the commit checked, the base, and where the
  criteria come from. If the base or the default branch could not be confirmed
  up to date, say it here, first;
- one table: criterion, result, and the evidence in a few words. Below it, for
  each criterion that failed or did not run, what was expected, what was seen or
  why it did not run, and how to reproduce it;
- each issue the pull request closes whose criteria were not checked, and why,
  such as criteria taken from a brief or a specification that does not cover it,
  or an issue that could not be read: it closes at merge all the same;
- the repository's checks: which ran, which do not apply, or that the repository
  declares none, so that only the criteria were checked;
- the checks or reference data the change itself modifies, for a person to look
  at, and the other open points;
- suspected vulnerabilities, apart: each criterion whose `vulnerability` is
  `true` and each open point that starts with `Suspected vulnerability:`, to be
  reported privately, as the project's `SECURITY.md` says;
- the folder with the verifier's plan and logs.

Give no verdict on the code: `/pfb-review` reviews it.

## Step 6: Post, if the user agrees

For a pull request, first read its last commit again:

```sh
gh pr view <number> --repo <repo> --json headRefOid
```

If it is not the commit checked, do not offer to post: the results would be read
as those of a change that was not checked. Say what differs, and that the check
can be posted once it was made on the commit the pull request has. Otherwise,
offer to post the results as one comment. Write it to a file, without secrets,
local paths, names or anything of a suspected vulnerability, and show it. Tell
the user in the session what was left out. Once the user approves the exact
text, make the check of rule 8 of `references/github-output.md`, then run:

```sh
gh pr comment <number> --body-file <absolute path>
```

Change no label. Without a pull request, post nothing.
