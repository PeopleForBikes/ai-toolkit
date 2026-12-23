# Checking acceptance criteria by running the software

How to tell whether a change does what was asked: each acceptance criterion gets
a result from running the software, never from reading the change. §1 is for the
session that starts the check, the rest for the verifier, an agent that neither
wrote nor reviewed the change.

`<base>` is the base branch with its remote (`origin/main`), or the commit the
user named for a change that is already merged, `<commit>` the full hash of the
commit under check, `<default>` the repository's default branch.

## 1. Start the verifier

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

   `<branch>` is `origin/<branch>` when only `origin` has it, and for a pull
   request from a fork, always the local branch it was checked out to. The last
   command gives the content of the files git does not track, which the others
   do not show. If it fails, as on a repository inside this one, say in the
   report that those files were not compared.

2. Start the agent `pfb-sdld:verifier`. It reads the code and the diff: when
   their author is outside the team, or was not checked, start it only once the
   user agreed to that for `<commit>`, and not only to running them. Its prompt
   holds only:
   - the criteria, each with an ID and its text, word for word;
   - `<base>`, `<commit>`, `<default>` and the repository's root;
   - whether the checkout is clean and at `<commit>`;
   - an empty folder of its own, in the session's scratch directory, or else in
     a temporary one outside `~/.claude`, where Claude Code can refuse the
     verifier's writes.

   Give it nothing else: not the implementer's reasoning, decisions or tests,
   nor your own opinion of the change. They would tell it what to find.

3. When it reports back, look again at what step 1 noted. If the branch, the
   commit checked out or a file changed, the check does not count: show the
   difference, revert nothing, and give the result the outcome `stopped` with
   the reason `no-result`.
4. Compare its result with the `plan.md` it wrote before it ran anything (§3):
   each criterion you gave has one result, with the expected result of the plan.
   When one is missing or differs, or the form is wrong, ask for a corrected
   result, once. After that, there is no result: never complete it yourself, and
   never read a missing result as a pass.

The verifier can take as long as the repository's checks: wait for its report,
and give no result before it. **If it is stopped, or ends without one**, what it
started can still be running and hold a database: look for the commands that
name its folder, stop those, and remove its worktrees.

## 2. Where to run

- **The change**: in the checkout when it is clean and at `<commit>`. Otherwise,
  in a worktree of that commit, in your folder:
  `git worktree add --detach <folder>/change <commit>`.
- **The base**: always in a worktree of its own:
  `git worktree add --detach <folder>/base <base>`.
- Do not edit, commit, stash or switch anything in the checkout, and send the
  output of the checks to your folder. What a build leaves in ignored files is
  fine.
- To provoke an error, such as a file that cannot be read, use a copy in your
  folder (with `HOME` set to it, for example), and check the path before you
  change anything. Never touch the user's own files, caches or settings.
- Use the services that already run, such as a local database. Do not start,
  stop or reconfigure one: a person does. Do not run a check that would write to
  a service other people use.
- At the end, remove each worktree you created with
  `git worktree remove --force <folder>/<name>`. Leave the rest of your folder.

## 3. Write the expected results first

Before you run anything, write `<folder>/plan.md`, with for each criterion:

- **method**: the command or the steps, on which input;
- **expected**: what you will see if the criterion holds, precise enough that
  someone else would agree whether it happened.

Take them from the criterion and from how the software is used. You may read the
code to find how to run it, and the diff to know what it touches. Do not read
what the implementer says of the change: the pull request, the commit messages,
a `findings.md`. Do not change an expected result once you have seen the actual
one. If the method turns out wrong, add the new one below the first, with the
reason, before you run it.

When a criterion can be read in two ways that give different results, do not
choose: it is `not-run`, and the question goes in `open`.

## 4. Run each check

- Run the software as its user would: the command line, the API, a query on the
  result it produces. Write down what you saw: the command, its exit code, and
  the lines that matter.
- The tests written with the change are not evidence, since they check what the
  implementer understood. Use your own input. One exception: when the criterion
  asks for a test, run that test on the change, where it must pass, and against
  the code of the base, where it must fail. For this, copy it into a worktree of
  the base other than the one of §5.
- For something the change fixes or adds, run the same check on the base too
  when that is cheap. If the base gives the same result, the check proves
  nothing: find a better one.
- **A long command** outlives one call. Start it in the background, with its
  output and then its exit code written to files in your folder, and wait for
  the second file in calls shorter than the limit of your tool. Name your folder
  in the command, so that it can be found if you are stopped. Do not report back
  while it runs.

Give each criterion one result:

| Result    | When                                                                                               |
| :-------- | :------------------------------------------------------------------------------------------------- |
| `passed`  | You ran the software, and saw what the plan expects                                                |
| `failed`  | You ran it, and saw something else                                                                 |
| `not-run` | You could not run it, or it cannot be observed; `reason` says why, and what would make it possible |

A check that stops because of its surroundings, such as a database that no
longer answers, is `not-run`: it says nothing of the change. So is one you
interrupted. Keep the results you already have, and go on with the checks that
do not need what is missing.

## 5. The repository's own checks

A repository can declare checks of its results, under the heading
`## Acceptance checks` of its `CLAUDE.md`:

```markdown
## Acceptance checks

### <name of the check>

- **Applies to:** the paths whose changes need it, as globs
- **Needs:** a command that succeeds when what the check needs is available
- **Run:** the command, with `<base>` and `<branch>` as placeholders
- **Read:** how to tell "same" from "differs" in its output
- **Takes:** about how long
```

1. Read them on the default branch: `git show origin/<default>:CLAUDE.md`. If it
   prints only the name of another file, a link, read that one the same way. Do
   not use the copy in the checkout or in your context, which the change may
   have edited. No such heading means no repository check: say so in your
   report, and check the criteria alone.
2. List what the change touches with
   `git diff --name-only --no-renames <base>...<commit>`, and keep the checks
   whose **Applies to** matches a file of the list. Without `--no-renames`, a
   file moved out of the paths of a check shows only its new path.
3. If the change modifies a check, the code its command runs, its reference data
   or its declaration, name the files in `open`: a person must look at them.
4. Add the check to `plan.md`: exactly which files, columns or values will
   differ, and why, from the criteria and the code. For a change that should
   alter no result, that is "nothing differs". Do it before the next step: a
   check that cannot run needs its method and expected result too.
5. Run its **Needs** command, from the worktree of the base (§2): in the
   checkout, the change could edit what this command calls, and so decide that
   the check does not run. If it fails, the check is `not-run`.
6. Run it **from the worktree of the base**, so that the check and its reference
   data are those of the base branch, whatever the change does to them. Replace
   `<branch>` with `<commit>`, and `<base>` with the commit the change started
   from, so that what the base gained since does not show as a difference:
   `git rev-parse <base>...<commit>` prints it on the line that starts with `^`.
7. Read the output as **Read** says. A difference the plan does not expect, or
   an expected one that is missing, is `failed`. An expected difference is
   evidence: put it in `observed`.

## 6. Report

Return the result of the step `verify`, as JSON, in the form of
`references/run-results.md`:

- `outcome` is `done` once every criterion has a result, failed ones included;
  `commit` is `<commit>`.
- `criteria` has one entry for each criterion you were given, with its ID and
  its text, then one for each repository check that applies, with the ID
  `check: <name>`. `method` and `expected` are those of the plan.
- `observed` is evidence, not an opinion: the command and what it printed,
  shortened to what decides. Leave out secrets and local paths.
- `vulnerability` is `true` when what you saw, on the change or on the base,
  shows that someone could read, change, run or stop something they should not,
  whatever the `result`. When in doubt, it is `true`: such evidence is kept off
  GitHub. An entry of `open` that shows one starts with
  `Suspected vulnerability:`.
- `decisions` and `findings` are empty: you decide nothing, and a failed
  criterion speaks for itself.
- `open` holds the questions and files a person must look at. `learnings` holds
  what is worth keeping, and is there even when it is empty.

After the JSON, say in one line which repository checks ran, which do not apply,
or that the repository declares none.
