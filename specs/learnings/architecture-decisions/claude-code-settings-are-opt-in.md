---
title: Claude Code settings are opt-in and never committed
date: 2026-12-12
updated: 2026-12-12
category: architecture-decisions
status: active
tags: [claude-code, settings, permissions, gitignore, opt-in, nono]
modules:
  - claude/settings/base.json
  - scripts/sync_claude_settings.py
  - justfile
  - .gitignore
  - docs/content/claude-settings/install.md
  - docs/content/claude-settings/migrate.md
related: []
superseded_by:
---

# Claude Code settings are opt-in and never committed

## Context

The toolkit ships shared Claude Code permission rules in
`claude/settings/base.json`, meant to pair with the nono profile. Until #23, the
README told each project to merge them into a committed `.claude/settings.json`
and to run `just check-claude-settings` in CI, and the base also registered the
`pfb-plugins` marketplace and enabled `pfb-sdld`. Issue #22 records the change.

## Symptom

The question: should the shared settings bind everyone who opens a project? Some
external contributors do not want our nono sandbox, our Claude Code settings or
our plugin, and a committed settings file imposes the rules (and, through the
base, the plugin) on all of them.

## What Did Not Work

- **Committed `.claude/settings.json`** (the previous setup): it forces our
  choices on external contributors.
- **Merging into the user's `~/.claude/settings.json`**: nothing lands in a
  repository, but the `curl`/`wget` denies and the plugin would apply to every
  project the person opens, not only PeopleForBikes ones.
- **Having the sync script check `git check-ignore`**: the team preferred each
  project's own `.gitignore` to a check in the script.

## Root Cause

Claude Code reads a project's `.claude/settings.json` and
`.claude/settings.local.json` whether or not they are committed (per Claude
Code's documentation, not tested here). The first is meant to be shared, the
second to stay personal; permission rules from every settings file are combined,
and a deny rule wins. So committing is what makes rules apply to everyone, and
leaving both files untracked makes them a personal choice.

## Solution

Decided in #22, implemented in #23:

- No PeopleForBikes repository commits Claude Code settings. Each project's
  `.gitignore` lists `**/.claude/settings.json` and
  `**/.claude/settings.local.json` (`.gitignore:4`,
  `docs/content/claude-settings/install.md`). The `**/` is needed: a pattern
  with an inner slash is anchored to the `.gitignore`'s folder, so
  `.claude/settings.json` alone missed `member/.claude/settings.json` in a
  scratch repository's `git check-ignore`.
- A contributor who wants the shared rules runs
  `just sync-claude-settings <project>`, which merges the base into their own
  `<project>/.claude/settings.local.json` (`justfile:40`);
  `just check-claude-settings` (`justfile:44`) is for them after an update, not
  for CI.
- The base holds only permission rules: the settings, the plugin and the nono
  profile are independent (`CLAUDE.md:63`).

Consequences accepted with the decision:

- The deny and ask rules no longer apply by default, including under
  `just nono-claude-danger` (`docs/content/claude-settings/security.md`).
- A project whose CI ran `just check-claude-settings` fails until the step is
  removed: the check now reads a file a CI checkout never has.
- Untracking a committed `.claude/settings.json` deletes it from other
  contributors' clones on their next pull (standard git behavior, raised in the
  review of #23 and not reproduced here). The migration note
  (`docs/content/claude-settings/migrate.md`) has them copy it to
  `.claude/settings.local.json` first.

## Prevention

`CLAUDE.md:63` states the rule for agents working here. Do not add plugin
entries or other coupling back to `base.json`, and keep the `**/` in the ignore
patterns. Revisit the decision if PeopleForBikes gets managed settings through
an organization plan, or if Claude Code plugins can carry permission rules.
