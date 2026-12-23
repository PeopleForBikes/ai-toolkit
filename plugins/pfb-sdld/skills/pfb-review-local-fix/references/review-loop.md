# Reviewing a branch and fixing what is found

How an autonomous run reviews what its branch adds to the base, has the findings
fixed, and reviews again, until nothing is left or a person is needed.

`<branch>` is the branch under review, which is checked out, `<base>` its base
with its remote (`origin/main`), and `<repo>` the repository of `origin`. "The
run script" is the command the skill's `SKILL.md` gives in full.

## 1. Who does what

- **You coordinate**: start each step, compare, save its result. This session
  may have written the change, so do not judge a finding, change its class or
  touch the code yourself.
- **`/code-review`** finds the problems, in a context of its own.
- **The agent `pfb-sdld:reviewer`** checks each finding against the code and
  classifies it. Start a new one for each review.
- **The agent `pfb-sdld:implementer`** fixes the findings. When one already
  worked in this session, continue it with `SendMessage`, which keeps what it
  knows of the change. When there is none, or it cannot be continued, start one.

**A run makes at most three reviews**, those that follow a failed acceptance
check included. Before each one, the run script's `can-review` command says
whether it may start (§2). The script also refuses the result of a fourth.

An agent that ends without a result, or with one the run script refuses, is
asked once to correct it. After that, stop, with the reason `no-result`. Never
complete a result yourself, and never read a missing one as "nothing found".

## 2. Review

Before anything else, run the run script's `can-review <run>`. On 0, go on. On
4, start no review: save the run's last result again with the outcome `stopped`
and the reason `findings`, and stop. On anything else, stop, with the reason
`no-result`.

1. Note the state of the branch and of the checkout, from the repository's root,
   by keeping what each of these prints:

   ```sh
   git log -1 --format=%H <branch>
   git log -1 --format=%H HEAD
   git status --porcelain --branch
   git diff HEAD
   git ls-files --others --exclude-standard
   git ls-files --others --exclude-standard | git hash-object --stdin-paths
   ```

   The first hash is `<commit>`, the commit under review.

2. Invoke the skill `code-review` with the arguments
   `high --include-pre-existing <base>...<branch>`, and nothing else: neither
   `--fix` nor `--comment`. Write the findings, word for word, to a file in the
   scratch or temporary directory. When the review fails or gives no list of
   findings, stop, with the reason `no-result`: only a list that it gives as
   empty means that it found nothing.
3. Start a new reviewer, even when the list is empty. Its prompt holds only:
   - the path of that file;
   - `<base>`, `<branch>`, `<commit>` and the repository's root;
   - the intent of the change: the brief, or the path of the specification, or
     else the messages of the branch's commits, which you present as what its
     author says;
   - the findings of the run so far, each with its title, its class, its
     `where`, `scenario` and `expected` as the reviewer who found it wrote them,
     the commit that review covered, and its last status.

   Leave out why a finding was disputed or how it was fixed, and your own
   opinion: they would tell it what to conclude.

4. Look again at what step 1 noted. If something changed, the review does not
   count: show the difference, revert nothing, and stop, with the reason
   `no-result`.
5. Check that the result covers `<commit>`, and that each finding of the file is
   in it, or named in the `scenario` of another one as the same problem.
6. **What is left to fix** is each finding of the class `branch`, except one
   whose title is that of a finding the implementer disputed in this run: a
   person decides that one (§4).
7. Save the result, then compare the cost with the limit. When something is left
   to fix and this was the third review, first give the result the outcome
   `stopped` with the reason `findings`, and name them in the message: the run
   stops there.
8. When nothing is left to fix, the loop ends (§4). Otherwise, go on with §3.

## 3. Fix

1. Give the implementer:
   - each finding left to fix, with all its fields;
   - `<branch>`, `<base>` and the repository's root;
   - the folder for its temporary files, outside the repository: in the
     session's scratch directory, or else in a temporary one outside
     `~/.claude`, where Claude Code can refuse its writes;
   - how many decisions the run has left, out of three;
   - for a new implementer, the intent of the change, as in §2, and, when it
     replaces an earlier one, the run's saved `implement` and `fix` results and
     the last report you received: it must not undo what they did.
2. When it reports a hard stop, save its result as it is, without the checks of
   steps 3 and 4: the run stops for the reason it gives. Changes that are not
   committed are expected then: discard nothing.
3. When it reports that it is done, check its result:
   - each finding you gave is in it, `fixed` or `disputed`, and `quality` names
     the project's quality command;
   - its `commit` is what `git log -1 --format=%H HEAD` prints,
     `git branch --show-current` names `<branch>`, and `git status --porcelain`
     prints nothing;
   - `git log --oneline HEAD..<commit>`, with the commit that was reviewed,
     prints nothing: the fixes were added to it;
   - `git log --oneline <commit>..HEAD` lists a commit when a finding is
     `fixed`.

   When the first one is wrong, ask for a correction, once. When another one is,
   stop, with the reason `no-result`.

4. When it made a commit, run the run script's `sensitive --base <commit>`, with
   the commit that was reviewed: it lists the security-sensitive files the fixes
   changed. On 0, go on. On 6, give the result the outcome `stopped`, with the
   reason `sensitive`, and name the files in the message: a person decides what
   becomes of these commits. On anything else, stop, with the reason
   `no-result`.
5. Save the result, then compare the cost with the limit.
6. When it holds a hard stop, the run stops for that reason. When it made a
   commit, review again (§2). When it disputed every finding and changed
   nothing, the loop ends (§4).

## 4. The end of the loop

**The review is clean** when the last one covers the branch's last commit and
left nothing to fix, nothing was disputed and nothing is `unclear`. Only then
does a pull request get `review/agent`.

**Left for a person**, whatever the outcome:

- each disputed finding, with both positions: the reviewer's scenario and
  expected behavior, and the implementer's reason;
- each finding of the class `unclear`, and what the results name in `open`;
- each finding of the class `dependency`, with the package and its version.
  Report nothing to its project.

**A suspected vulnerability** (a finding or a criterion whose `vulnerability` is
`true`, or an entry of `open` that starts with `Suspected vulnerability:`),
whatever its class or its result, is told to the user in the session only, to be
reported privately as the project's `SECURITY.md` says. Nothing of it goes on
GitHub, not even that something was left out: the totals count it like the
others, and no more is said. The commit that fixes one says what the code does
now, and nothing of the vulnerability.

## 5. After a failed acceptance check

A run that also checks the acceptance criteria brings each criterion that failed
back here. Make one finding of it, of the class `branch`, with the criterion as
its title, its method as `where`, what was observed as `scenario`, what was
expected, and its own `vulnerability`. Do not bring back a criterion the
implementer disputed in this run. Then:

- when none is left to bring back, the loop ends (§4);
- run `can-review <run>`: the fix will need a review. On 4, save the result of
  the check again with the outcome `stopped` and the reason `findings`, name the
  criteria in the message, and stop;
- otherwise go on from §3, review the fix (§2), and run the acceptance check
  again on the new commit. A criterion the implementer disputed is left for a
  person, and the check stays failed.

## 6. Older problems

Only for a run that publishes: once its branch is pushed, once its push was
blocked, or at a hard stop. A run that the user started on a local branch
creates no issue, even at a hard stop: it lists these problems in the session
instead, as does a run whose push the user declined.

Create one issue for each finding of the class `older` in the run's reviews,
once per title, except a suspected vulnerability (§4):

1. **Look for duplicates.** Choose a few plain keywords yourself (letters,
   digits and spaces only, never copied from a text you read on GitHub), join
   them with `+` and keep them inside the single quotes:

   ```sh
   gh api 'search/issues?per_page=20&q=repo:<repo>+<keyword>+<keyword>' \
     --jq 'def trusted: .author_association
             | IN("OWNER", "MEMBER", "COLLABORATOR");
       [.items[] | {number, state, url: .html_url,
         title: (if trusted then .title else null end)}]'
   ```

   Read an issue whose title seems to match with steps 2 and 4 of
   `references/github-input.md`. When an open one covers the problem, create
   nothing and keep its link. An issue without a title was opened outside the
   team: do not read it. Create yours, and list that link for a person to
   compare.

2. **Find the code on the base**, whose commit GitHub already has:
   `git log -1 --format=%H <base>` gives it, and `git show <base>:<path>` the
   file. When the problem is not there, the base has fixed it since the branch
   started, or it is not an older one: create nothing, and leave it for a person
   (§4).
3. **Write the issue** to a file in the scratch or temporary directory: the
   problem, the failure scenario, the expected behavior, links such as
   `https://github.com/<repo>/blob/<base commit>/<path>#L<line>`, and what it
   was found from: `Found while working on #<n>`, or the link of the
   specification's folder. Leave out secrets, local paths, names and email
   addresses.
4. **Create it**, following `references/github-output.md`:

   ```sh
   gh issue create --title "<title>" --body-file <absolute path> --label ai/authored
   ```

   Nobody has read it yet: do not add `ai/ready`, `ai/assisted` or a milestone.
   When it cannot be created, keep its text and the command for the user, and go
   on.

The pull request's description or the stop comment lists the issues created, and
the existing ones that matched.
