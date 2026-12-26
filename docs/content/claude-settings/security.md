+++
title = "What the shared settings grant"
description = "What the rules allow, ask and deny, and the gaps they leave."
weight = 3
+++

`claude/settings/base.json` applies only to contributors who merge it into their
own, gitignored `.claude/settings.local.json` (`just sync-claude-settings`). It
pre-approves the steps the skills run on every change, so that a run does not
stop for a prompt once the user has confirmed its brief, or started it with
`--auto` (spike `specs/0003-software-factory`).

{% <devlab.callout type="warning" title="Not a security boundary"> %}

These rules match the command as the agent writes it, and leave
[known gaps](#known-gaps). The nono profile is what limits what the agent can
reach.

{% </devlab.callout> %}

In the tables below, a command runs without a prompt unless it is written in one
of the forms under "Asks for".

## Reading

| Command                                                                                                                          | Asks for                                                                        |
| :------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------ |
| `git status`, `git branch`, `git branch --show-current`, `git remote get-url origin`                                             | nothing: only these exact commands are allowed                                  |
| `git log`, `git show`                                                                                                            | `--output`, which writes a file                                                 |
| `git diff`                                                                                                                       | `--output`; `--no-index` and paths outside the repository, which print any file |
| `gh pr view`, `list`, `diff` and `checks`; `gh issue view` and `list`; `gh run view` and `list`; `gh label list`; `gh repo view` | a command that names `.env` or `secrets/`                                       |
| `gh api` on `repos/…` and `search/issues`                                                                                        | [anything that writes](#gh-api)                                                 |
| `nono why`                                                                                                                       | nothing                                                                         |

`git difftool` always asks, since it runs a program.

The skills use `git remote get-url origin` to compare your remote with the
repository `gh` writes to: see
[what the filter does not cover](@/pfb-sdld/security.md#what-the-filter-does-not-cover).

### Paths given to `git diff`

Git switches to `--no-index` by itself when a path points outside the working
tree. So `git diff` asks for these paths, written plainly or in quotes:

- an absolute path, or one in the home directory;
- a path with a `..` segment;
- a variable, such as `$HOME`.

### `gh api`

The skills read `repos/…` paths for the
[author check](@/pfb-sdld/security.md#issues-and-pull-requests-read-by-the-skills),
the milestones and the inline review comments. These forms ask:

| Form                                              | Why                                                |
| :------------------------------------------------ | :------------------------------------------------- |
| `-X`, `--method`                                  | They choose the request's method                   |
| `-f`, `-F`, `--field`, `--raw-field`, `--input`   | They switch the request to a `POST`                |
| `graphql`                                         | It can run mutations                               |
| `-i`                                              | `gh` bundles it with the next flag (`-if title=…`) |
| A quote before a dash (`'-f'`), `$` or a backtick | The shell could build one of the flags above       |

The nono profile adds the agent token to more than these reads: to every `GET`,
to GraphQL and to the creations listed in [GitHub](@/nono/security.md#github).

## Local Git steps

These steps can be undone, and reach GitHub only through `git push`, which asks
when written [plainly](#forms-that-match-no-rule).

| Command            | Asks for                                     | Because these forms                    |
| :----------------- | :------------------------------------------- | :------------------------------------- |
| `git fetch origin` | `--upload-pack`                              | can run a program                      |
| `git add`          | any option, such as `-f`, `--force` or `-Af` | can stage ignored files such as `.env` |
| `git switch`       | `-f`, `--force`, `--discard-changes`         | throw away local changes               |
|                    | `-C`, `--force-create`                       | reset a branch                         |
|                    | `-m`, `--merge`                              | can lose staged changes                |
|                    | `--orphan`                                   | start a branch without history         |
| `git commit`       | `-a`, `--all`                                | commit more than the staged files      |
|                    | `--amend`                                    | rewrite the last commit                |
|                    | `-n`, `--no-verify`                          | skip checks                            |
| `git rebase`       | `-x`, `--exec`, `-s`, `--strategy`           | run a command or a program             |
|                    | `-i`, `--interactive`                        | open an editor                         |
|                    | any quote, `$` or backtick                   | could build `-x` through the shell     |
| `git mv`           | `-f`, `--force`                              | overwrite a file                       |

- **`git fetch`**: only the exact command `git fetch origin` is allowed. Other
  forms prompt in the default mode.
- **`git add`**: files are added by name, also through a variable.
- **`git switch`**: it goes to a new or an existing branch. Without the options
  above, Git refuses to switch when local changes would be overwritten.
- **`git rebase`**: the skills' forms, such as `git rebase origin/main` and
  `--onto`, need no quotes. The reflog keeps the commits a rebase replaces.

Git accepts any unambiguous prefix of a long option (`--amen` for `--amend`), so
the rules match the shortest one (`--am`). `gh` does not shorten flags.

## Writing to GitHub

These commands let the agent publish text without a prompt, in the current
repository only: see
[what the filter does not cover](@/pfb-sdld/security.md#what-the-filter-does-not-cover).

| Command                | Asks for, besides another repository                                                |
| :--------------------- | :---------------------------------------------------------------------------------- |
| `gh issue create`      | `-e`, `-w`                                                                          |
| `gh issue edit`        | nothing more                                                                        |
| `gh issue comment`     | `-e`, `--editor`, `-w`, `--web`, `--delete-last`, `--edit-last`                     |
| `gh pr create --draft` | `-d`, `-e`, `-f`, `-w`, `--draft=` with any value, or another flag before `--draft` |
| `gh pr edit`           | nothing more                                                                        |
| `gh pr comment`        | `-e`, `-w`, `--delete-last`, `--edit-last`                                          |

- **Another repository**: all six ask for `--repo` and `-R`. The commands that
  edit or comment also ask for any URL, since `gh` accepts a port or an
  uppercase host.
- **One-letter switches**: `gh` bundles `-d`, `-e`, `-f` and `-w` with the next
  flag, which could hide `-R other/repo`.
- **`--delete-last` and `--edit-last`**: they delete or rewrite a published
  comment.
- **Drafts only**: the skills write `gh pr create --draft …`. A pull request
  that is not a draft prompts even with `--dangerously-skip-permissions`.
- **Secret files**: any `gh` command that names `.env` or `secrets/` asks. `gh`
  reads the files given to `--body-file`, `--attach` or `--template` itself,
  past the `Read` deny rules.

### Why `gh issue comment` is allowed

An autonomous run that must stop says why on its issue, when nobody may be there
to answer a prompt (`specs/0003-software-factory`).

The risk: an agent steered by injected text could comment on any issue of the
current repository, under the contributor's name, with anything it can read.
When the contributor is a member, the other skills then read that comment as
trusted text. Delete any comment from your account that you did not expect.

## Commands that always ask

These are hard to undo, or the skills do not need them. They ask when written as
below: [some other forms](#forms-that-match-no-rule), such as `git -C . push`,
match no rule.

- **Git**: `git push`, `git reset`, `git restore`, `git merge`, and
  `git checkout`, which also discards changes to files.
- **Pull requests and issues**: `gh pr merge`, `gh pr close`, `gh pr review`,
  `gh pr ready`, `gh issue close`.
- **Repository**: `gh repo fork`, `gh release create`, `gh workflow run`.

## What is denied

- **Reading `.env.*` files**, such as `.env.local` or `.env.production`,
  anywhere on the filesystem (`//**/.env.*`). This includes a parent folder when
  Claude starts in a subfolder.
- **Reading `secrets/` folders**, anywhere.
- **Running `curl`, `wget` and `sudo`.**

**Reading `.env` is allowed**: agents need it to find the development database.
If you use these rules, keep only local development settings in it, never
secrets.

## Without permission prompts

With `--dangerously-skip-permissions` (`just nono-claude-danger`):

| A command that matches                          | Does                                                                                           |
| :---------------------------------------------- | :--------------------------------------------------------------------------------------------- |
| a deny rule                                     | is still blocked                                                                               |
| an ask rule                                     | still prompts, or is refused when the run cannot prompt, such as `claude -p`                   |
| no rule, such as `git tag` or `gh label create` | runs without asking, apart from a few built-in safeguards, such as removing the home directory |

A contributor who did not sync the settings has none of these deny and ask
rules.

## Settings synced before

An ask rule prompts even when another settings file allows the same command, and
syncing only adds by default. So settings synced before keep their old, broader
ask rules, such as `Bash(git commit*)`, `Bash(gh issue comment*)` or
`Bash(git diff*)` (which matched `git difftool`), and keep asking for commands
the base now allows.
[Drop the retired rules](@/claude-settings/update.md#drop-the-retired-rules) to
stop this.

## Known gaps

`scripts/test_claude_settings.py`, run by `just ci`, checks which rule decides
the commands the skills run and their risky forms, and lists the main gaps.

### Another way to run or read the same thing

The deny rules do not match:

- the same program started another way: `/usr/bin/curl`, `sh -c '…'`, a script;
- a script that opens a `.env.*` file itself;
- `git` printing such a file: `git show` of a committed copy, or `git diff` of a
  path outside the repository.

### Risky forms that run without a prompt

A rule only matches text, so these forms match the allow rules:

| Form                                                        | Example                                        | Effect                                                                                           |
| :---------------------------------------------------------- | :--------------------------------------------- | :----------------------------------------------------------------------------------------------- |
| Escapes and split quotes                                    | `\/etc/hosts`, `.''.`, `'-f'`                  | The shell builds a path or an option the rules do not see                                        |
| Brace and glob expansion                                    | `{-f,.env}`, `.?/`                             | The same                                                                                         |
| A variable that holds an option                             | `git add $files`, with `-f` in `$files`        | Stages ignored files                                                                             |
| An expansion that needs no assignment                       | `${UNSET:--f}`                                 | The same                                                                                         |
| A relative path after an allowed `cd` out of the repository | `git diff` of two files there                  | Prints files outside the repository                                                              |
| `git diff` outside a Git repository                         | `git diff` of any two paths                    | Git always compares the two paths directly                                                       |
| Bundled options, the risky letter not first                 | `git commit -qa`, `git rebase -kx …`           | Commits more than the staged files; runs a command                                               |
| A path after `git commit`                                   | `git commit -m wip .`                          | Commits every tracked change under `.`, staged or not                                            |
| A file as the commit message                                | `git commit -F <file>`                         | Copies any file the agent can read into the message                                              |
| A branch from another fork                                  | `gh pr create --draft --head <owner>:<branch>` | Opens a draft pull request under the contributor's name; a person must still review and merge it |

**Look at what a branch commits before pushing it** (`git show --stat`). Since
`git commit` is allowed too, an ignored file staged through one of these forms,
such as `.env.local`, is committed without a prompt: only `git push` asks.

No rule can catch `<owner>:<branch>`: it would also match every title with a
colon, and a rule cannot end with a literal `:*`, which Claude Code reads as a
trailing wildcard.

### Git hooks

The allowed `git commit`, `git switch` and `git rebase` run the repository's Git
hooks. nono denies `.git/hooks`, but not hooks kept in the working tree:

- `core.hooksPath` set to `.husky/`;
- `lefthook.yml`;
- a `repo: local` entry in `.pre-commit-config.yaml`.

An agent that edits one runs its command at the next commit, without a Bash
prompt. Review changes to those files as you would a script.

### Forms that match no rule

These prompt in the default mode, but run with `--dangerously-skip-permissions`:

- options before the subcommand: `git -C . push`, `git -C . diff .. .`,
  `git --no-pager diff`;
- `git stage -f`, which is `git add -f` under another name;
- a variable assignment before the command, unless Claude Code knows it is safe:
  `GH_REPO=other/repo gh issue create …` matches neither the allow rule nor the
  `--repo` ask rule. An ask rule does match past any assignment.

## See also

Claude Code's documentation on
[permission modes](https://code.claude.com/docs/en/permission-modes) and
[permission rules](https://code.claude.com/docs/en/permissions).
