+++
title = "Update the settings"
description = "Get new shared rules, and drop the ones that were retired."
weight = 2
+++

[Update your clone](https://github.com/PeopleForBikes/ai-toolkit/blob/main/CONTRIBUTING.md#updating-your-clone)
of this repository first: these commands use its rules, and an old clone would
miss the new ones and report nothing. Then run them from its root.

| To                                      | Run                                               |
| :-------------------------------------- | :------------------------------------------------ |
| See which shared rules you are missing  | `just check-claude-settings path/to/project`      |
| Add them, and keep everything else      | `just sync-claude-settings path/to/project`       |
| Replace your file with the shared rules | `just sync-claude-settings path/to/project force` |

The check lists the missing rules and exits with status 1 when there are any.

## Add the new rules

The merge combines lists and merges objects; for anything else, your value wins.
It never removes a rule, even one the shared settings no longer have.

## Drop the retired rules

A retired rule can still have an effect: an ask rule prompts even when an allow
rule matches the same command. For example, the old `Bash(git commit*)` keeps
asking although the shared rules now allow `git commit`. To take the shared
rules exactly as they are now, replace your file:

```console
just sync-claude-settings path/to/project force
```

{% <devlab.callout type="warning" title="This drops your own entries too"> %}

Copy the ones you want to keep before, and add them back after.

{% </devlab.callout> %}

If you synced with an early version of this toolkit, your file may also still
have these entries. Replacing the file removes them, or you can delete them
yourself:

- `extraKnownMarketplaces` and `enabledPlugins`, which install the `pfb-sdld`
  plugin;
- the deny rule `Read(//**/.env)`.
