+++
title = "Stop committing a project's settings"
description = "Move a project that tracks .claude/settings.json to opt-in settings."
weight = 4
+++

Earlier versions of this toolkit merged the shared rules into a committed
`.claude/settings.json`. If a project still tracks that file, move it to opt-in
settings once, for everyone:

1. Add
   [the two ignore lines](@/claude-settings/install.md#1-check-that-git-ignores-your-settings)
   to its `.gitignore`.
2. Stop tracking the file. Your copy stays on disk and keeps working, now
   ignored:

   ```console
   git rm --cached .claude/settings.json
   ```

3. Remove the `just check-claude-settings` step from its CI: it now checks
   `.claude/settings.local.json`, which a CI checkout never has, so it fails.
4. Warn the other contributors before you merge, as described below.

## What to tell the other contributors

Pulling this change deletes their copy of `.claude/settings.json`, with the
shared rules and any rules of the project's own.

- **To keep all these rules**, copy the file before pulling. `-n` keeps an
  existing `.claude/settings.local.json`, which Git could not restore:

  ```console
  cp -n .claude/settings.json .claude/settings.local.json
  ```

  If you already have that file, nothing is copied: add the rules you want to
  keep to it by hand, before pulling.

- **To keep only the shared rules**,
  [install the settings](@/claude-settings/install.md) after pulling.
