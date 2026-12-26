+++
title = "Claude Code settings"
description = "Opt-in permission rules, merged into a contributor's own settings."
weight = 2
sort_by = "weight"
template = "docs.html"
page_template = "doc-page.html"
+++

`claude/settings/base.json` holds permission rules that pair well with the
[nono profile](@/nono/_index.md). They are opt-in: PeopleForBikes repositories
never commit Claude Code settings, so each contributor chooses whether to use
them, and external contributors are not bound by our choices. The rules are:

- **allow**: read-only `git` and `gh` commands (`gh api` reads of `repos/…`
  included), `nono why`, and the steps the skills run on every change:
  `git fetch origin`, `git add`, `git switch`, `git commit`, `git rebase`,
  `git mv`, and in the current repository `gh issue create`, `gh issue edit`,
  `gh issue comment`, `gh pr comment`, `gh pr edit` and `gh pr create --draft`;
- **ask**: the risky forms of those commands (`git switch -f`,
  `git commit --amend`, `git rebase --exec`, `gh api` that writes, a `gh`
  command aimed at another repository, …), anything else that changes a
  repository or GitHub in a way that is hard to undo (`git checkout`,
  `git restore`, `git push`, `git reset`, `gh pr merge`, …), and `git` commands
  that run a program, write a file or reach files outside the repository or
  ignored ones (`git difftool`, `--output`, `--no-index`, `git diff` of a path
  outside the repository, `git add` with any option);
- **deny**: reading `.env.*` files and `secrets/` folders anywhere, `curl`,
  `wget`, `sudo`. Reading `.env` is allowed, so keep only local development
  settings in it, never secrets.

[What the shared settings grant](@/claude-settings/security.md) explains each
rule and the gaps they leave.

The settings, the [`pfb-sdld` plugin](@/pfb-sdld/_index.md) and the nono profile
are independent: use any of them without the others.

## Install

Each PeopleForBikes project lists both settings files in its `.gitignore`, in
any folder (workspace members included), so neither can be committed by mistake.
Check that the project has these lines before you sync:

```gitignore
**/.claude/settings.json
**/.claude/settings.local.json
```

Then merge the base into your settings for the project:

```console
just sync-claude-settings path/to/project
```

This writes `path/to/project/.claude/settings.local.json`. Claude Code reads a
project's `.claude/settings.json` and `.claude/settings.local.json` whether or
not they are committed: the first is meant to be shared with the team, the
second to stay personal, so the shared rules go into the second. Permission
rules from every settings file are combined, and a deny rule applies even if
another file allows the same thing. Rules in your own file bind only you.

## Update

[Update your clone](https://github.com/PeopleForBikes/ai-toolkit/blob/main/CONTRIBUTING.md#updating-your-clone)
of this repository first: the commands below use its rules, and an old clone
would miss the new ones and report nothing.

The merge only adds: your own rules (e.g. `Bash(uv run pytest*)` or
`Bash(cargo test*)`) and other settings are kept. Lists are combined, objects
merged, and your value wins for anything else. Running it again is harmless.
Once your clone is up to date, check whether new shared rules are missing; the
check exits with status 1 and lists them:

```console
just check-claude-settings path/to/project
```

Since the merge only adds, it never drops a rule the base no longer has, and an
ask rule prompts even when an allow rule matches the same command: the old
`Bash(git commit*)` would keep asking after the base allows `git commit`. To
take the base as it is now, overwrite your file with a copy of it:

```console
just sync-claude-settings path/to/project force
```

This drops your own entries in that file too: copy the ones you want to keep
before, and add them back after.

## Clones with several remotes

In a clone with more than one GitHub remote, such as a fork with an `upstream`
remote, run `gh repo set-default <owner>/<repo>` before using these settings:
otherwise `gh` writes to `upstream`, and the shared rules let the agent create
issues and comment there without a prompt.

Personal preferences (model, theme, telemetry, …) belong in your own settings,
not in the base.

## Projects that committed their settings

Earlier versions of this toolkit merged the base into a committed
`.claude/settings.json`. To move such a project to opt-in settings:

1. Add the two lines above to its `.gitignore`.
2. Stop tracking the file with `git rm --cached .claude/settings.json`. Your
   copy stays on disk and keeps working, now ignored.
3. Remove the `just check-claude-settings` step from its CI: it now checks
   `.claude/settings.local.json`, which a CI checkout never has, so it fails.
4. Warn the other contributors: pulling this change deletes their copy of
   `.claude/settings.json`, with the shared rules and any rules of the project's
   own. Those who want to keep them copy the file before pulling, with
   `cp .claude/settings.json .claude/settings.local.json`; those who only want
   the shared rules run `just sync-claude-settings` after pulling.

Syncing only adds by default, so contributors who synced before keep the
`extraKnownMarketplaces` and `enabledPlugins` entries the base used to add,
which install the `pfb-sdld` plugin, and the `Read(//**/.env)` deny rule the
base no longer has; delete them from your own file if you do not want them, or
overwrite it with `just sync-claude-settings path/to/project force`.
