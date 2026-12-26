+++
title = "Install the settings"
description = "Merge the shared rules into your own settings for a project."
weight = 1
+++

You need a clone of this repository, [just](https://just.systems/), and Python
3.10 or later as `python3`. Repeat these steps for each project where you want
the rules.

## 1. Check that Git ignores your settings

The project's `.gitignore` must have these two lines, so that nobody commits
their settings by mistake. They cover every folder, workspace members included:

```gitignore
**/.claude/settings.json
**/.claude/settings.local.json
```

PeopleForBikes projects already list them. If the project tracks a
`.claude/settings.json`, [stop committing it](@/claude-settings/migrate.md)
first.

## 2. Choose the repository `gh` writes to

Skip this step if your clone of the project has only one GitHub remote. With
several, such as a fork with an `upstream` remote, run this in the project:

```console
gh repo set-default <owner>/<repo>
```

Otherwise `gh` writes to `upstream`, and the shared rules let the agent create
issues and comment there without a prompt.

## 3. Merge the rules

From the root of your clone of this repository:

```console
just sync-claude-settings path/to/project
```

This writes `path/to/project/.claude/settings.local.json`. It only adds: your
own rules and other settings stay, and running it again is harmless.

## Add your own rules

Add them to the same file, for example `Bash(uv run pytest*)` or
`Bash(cargo test*)`. Personal preferences (model, theme, telemetry, …) belong in
your own settings too, not in the shared ones.

Claude Code reads both `.claude/settings.json` and `.claude/settings.local.json`
in a project, committed or not. The first is meant to be shared with the team
and the second to stay personal, so the shared rules go into the second.
Permission rules from every settings file are combined, and a deny rule applies
even if another file allows the same thing. Rules in your own file bind only
you.
