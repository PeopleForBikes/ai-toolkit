+++
title = "What the shared settings grant"
description = "What the rules allow, ask and deny, and the gaps they leave."
weight = 1
+++

`claude/settings/base.json` applies only to contributors who merge it into their
own, gitignored `.claude/settings.local.json` (`just sync-claude-settings`); no
PeopleForBikes repository commits Claude Code settings. It pre-approves
read-only `git` and `gh` commands, `nono why`, and the steps the skills run on
every change, so that a run does not stop for a prompt once the user has
confirmed its brief, or started it with `--auto` (spike
`specs/0003-software-factory`). Git accepts any unambiguous prefix of a long
option (`--amen` for `--amend`), so the ask rules below match the shortest one
(`--am`); `gh` does not shorten flags.

## What they allow

- **Local `git` steps**, which can be undone and reach GitHub only through
  `git push`, which still asks:
  - `git fetch origin` (the exact command; other forms prompt in the default
    mode, and `--upload-pack`, which can run a program, is an ask rule);
  - `git remote get-url origin`, which the skills compare with the repository
    `gh` writes to (see
    [what the filter does not cover](@/pfb-sdld/security.md#what-the-filter-does-not-cover));
  - `git add` of files by name, also through a variable (an option written
    plainly asks, so that `-f`, `--force` and bundled forms such as `-Af`, which
    stage ignored files such as `.env`, prompt);
  - `git switch`, to a new or an existing branch (it asks for
    `--discard-changes`, `-f`, `--force`, `-C` and `--force-create`, which throw
    away local changes or reset a branch, `-m` and `--merge`, which can lose
    staged changes, and `--orphan`; without them, Git refuses to switch when
    local changes would be overwritten);
  - `git commit` (it asks for `-a`, `--all`, `--amend`, `--no-verify` and `-n`,
    which commit more than the staged files, rewrite the last commit or skip
    checks; a path after `git commit` also commits more, see the gaps below);
  - `git rebase` (it asks for `--exec`, `-x`, `--strategy` and `-s`, which run a
    command or a program, and `-i` and `--interactive`, and for any quote, `$`
    or backtick, through which the shell could build `-x`; the skills' forms,
    such as `git rebase origin/main` and `--onto`, have none); the reflog keeps
    the commits a rebase replaces;
  - `git mv` (it asks for `-f` and `--force`, which overwrite a file).
- **GitHub writes in the current repository**: `gh issue create`,
  `gh issue edit`, `gh issue comment`, `gh pr comment`, `gh pr edit`, and
  `gh pr create` of a draft, written `gh pr create --draft …` as the skills do
  (it asks when another flag comes first, and for `--draft=` with any value, so
  a pull request that is not a draft prompts even with
  `--dangerously-skip-permissions`). Each asks when it names another repository
  (`--repo`, `-R`, or any URL for `gh issue edit`, `gh pr edit`,
  `gh issue comment` and `gh pr comment`, since `gh` accepts a port or an
  uppercase host), `gh pr create`, `gh issue create`, `gh issue comment` and
  `gh pr comment` ask for the one-letter switches `gh` bundles with the next
  flag (`-d`, `-e`, `-f` and `-w` before `-R other/repo`), and
  `gh issue comment` and `gh pr comment` ask for `--delete-last` and
  `--edit-last`, which delete or rewrite a published comment. `gh issue comment`
  also asks for `--editor` and `--web`. Any `gh` command that names `.env` or
  `secrets/` asks, since `gh` reads the files given to `--body-file`, `--attach`
  or `--template` itself, past the `Read` deny rules. They let the agent publish
  text without a prompt: see
  [what the filter does not cover](@/pfb-sdld/security.md#what-the-filter-does-not-cover).
  - `gh issue comment` is allowed because an autonomous run that must stop says
    why on its issue, when nobody may be there to answer a prompt
    (`specs/0003-software-factory`). An agent steered by injected text could use
    it to comment on any issue of the current repository, under the
    contributor's name, with anything it can read. When the contributor is a
    member, the other skills then read that comment as trusted text: delete any
    comment from your account that you did not expect.
- **`gh api` reads** of `repos/…` paths, such as the
  [author check](@/pfb-sdld/security.md#issues-and-pull-requests-read-by-the-skills),
  the milestones and the inline review comments. Any `gh api` that writes asks:
  `-X`, `--method`, `-f`, `-F`, `--field`, `--raw-field`, `--input` (the last
  five switch it to a `POST`), `graphql`, which can run mutations, and `-i`,
  which `gh` bundles with the next flag (`-if title=…`); so does any quote
  before a dash (`'-f'`), `$` or backtick, through which the shell could build
  one of them. The nono profile adds the agent token to every `GET`, to GraphQL
  and to the creations listed in [GitHub](@/nono/security.md#github), not only
  to the reads these rules allow.

## What they ask and deny

**It asks** before the commands it lists that change a repository or GitHub in
ways that are hard to undo or that the skills do not need (such as
`git checkout`, which also discards changes to files, `git restore`, `git push`,
`git reset`, `gh pr review` or `gh pr merge`), and before `git difftool` and
`git diff`, `git log` or `git show` with `--output`, which run a program or
write a file, and `git diff --no-index`, which prints any file. Git also
switches to that mode by itself when a path points outside the working tree, so
`git diff` asks for an absolute path, a path in the home directory, a path with
a `..` segment or a variable (`$HOME`), written plainly or in quotes.

**It denies** reading `.env.*` files anywhere on the filesystem (`//**/.env.*`,
such as `.env.local` or `.env.production`, also in a parent folder when Claude
starts in a subfolder) and `secrets/` folders anywhere, and running `curl`,
`wget` and `sudo`.

**It allows reading `.env`**, which agents need to find the development
database: keep only local development settings in it, never secrets, if you use
these rules.

**Settings synced before**: an ask rule prompts even when another settings file
allows the same command, which also covers the broader `Bash(git diff*)` rule
(it matched `git difftool`) that settings synced before keep, since syncing only
adds by default. For the same reason, settings synced before keep asking for the
commands above (`Bash(git commit*)`, `Bash(gh issue comment*)`, …) until the
contributor overwrites them with `just sync-claude-settings <project> force`,
which also drops their own entries.

The base does not register the `pfb-plugins` marketplace or enable the
`pfb-sdld` plugin: the settings, the plugin and the nono profile are
independent.

## Without permission prompts

With `--dangerously-skip-permissions` (`just nono-claude-danger`), the synced
deny rules still block and ask rules still prompt (a run that cannot prompt,
such as `claude -p`, refuses the command); a contributor who did not sync them
has none. Apart from a few built-in safeguards, such as removing the home
directory, everything else runs without asking, including commands no rule
lists, such as `git tag` or `gh label create`.

## Known gaps

**These rules are not a security boundary.** They match the command as the agent
writes it: the same program started another way (`/usr/bin/curl`, `sh -c '…'`, a
script) is not matched, and the `.env.*` rules do not cover a script that opens
the file itself, nor `git` printing it (`git show` of a committed copy, or
`git diff` of a path outside the repository).

- These forms match the allow rules and run without a prompt: a path or an
  option the shell builds when it runs the command (escapes and split quotes
  such as `\/etc/hosts`, `.''.` or `'-f'`, brace and glob expansion such as
  `{-f,.env}` or `.?/`), a relative path after an allowed `cd` out of the
  repository, any `git diff` run outside a git repository, where git always
  compares two paths directly, and a variable that holds an option
  (`git add $files` with `-f` in `$files`). Since `git commit` is allowed too, a
  file staged that way, such as an ignored `.env.local`, is committed without a
  prompt, and so is an option built by an expansion that needs no assignment
  (`${UNSET:--f}`): only `git push` asks, so look at what a branch commits
  (`git show --stat`) before pushing it.
- These risky forms match the allow rules too, because a rule only matches text:
  bundled options whose risky letter is not first (`git commit -qa`,
  `git rebase -kx …`, which runs a command), a path after `git commit`
  (`git commit -m wip .` commits every tracked change under `.`, staged or not),
  `git commit -F <file>`, which copies any file the agent can read into the
  commit message, and `gh pr create --head <owner>:<branch>`, which opens a
  draft pull request from another fork's branch under the contributor's name; it
  still needs a person's review and merge. A rule for `owner:branch` would also
  match every title with a colon, and a rule cannot end with a literal `:*`,
  which Claude Code reads as a trailing wildcard.
- The allowed `git commit`, `git switch` and `git rebase` run the repository's
  Git hooks. nono denies `.git/hooks`, but not hooks kept in the working tree
  (`core.hooksPath` set to `.husky/`, `lefthook.yml`, a `repo: local` entry in
  `.pre-commit-config.yaml`): an agent that edits one runs its command at the
  next commit, without a Bash prompt. Review changes to those files as you would
  a script.
- An allow rule matches past only the leading variable assignments Claude Code
  knows are safe, and an ask rule past any of them, so
  `GH_REPO=other/repo gh issue create …` matches neither the allow rule nor the
  `--repo` ask rule.
- These forms match no rule, so they prompt in the default mode but run with
  `--dangerously-skip-permissions`: options before the subcommand
  (`git -C . diff .. .`, `git --no-pager diff`), `git stage -f`, which is
  `git add -f` under another name, and the forms above with a variable
  assignment the allow rules do not skip.

`scripts/test_claude_settings.py`, run by `just ci`, checks which rule decides
the commands the skills run and their risky forms, and lists these gaps.

The nono profile is what limits what the agent can reach.

See Claude Code's documentation on
[permission modes](https://code.claude.com/docs/en/permission-modes) and
[permission rules](https://code.claude.com/docs/en/permissions).
