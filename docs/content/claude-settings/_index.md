+++
title = "Claude Code settings"
description = "Opt-in permission rules, merged into a contributor's own settings."
weight = 2
sort_by = "weight"
template = "docs.html"
page_template = "doc-page.html"
+++

Claude Code asks before it runs most commands. These shared rules let it run the
routine ones without a prompt, keep asking before the risky ones, and block a
few.

They are opt-in: PeopleForBikes repositories never commit Claude Code settings,
so each contributor chooses whether to use them, and external contributors are
not bound by our choices.

## What the rules do

| Claude Code     | For                                             | Such as                                                                                         |
| :-------------- | :---------------------------------------------- | :---------------------------------------------------------------------------------------------- |
| **Runs**        | Commands that only read                         | `git status`, `git log`, `gh pr view`, `gh api` reads                                           |
| **Runs**        | Local Git steps                                 | `git add`, `git switch`, `git commit`, `git rebase`                                             |
| **Runs**        | Issues and draft pull requests, this repository | `gh issue create`, `gh issue comment`, `gh pr create --draft`                                   |
| **Asks before** | Changes that are hard to undo                   | `git push`, `git reset`, `git restore`, `gh pr merge`                                           |
| **Asks before** | Risky forms of the commands above               | `git commit --amend`, `git switch -f`, `gh api` that writes, `gh` writing to another repository |
| **Refuses**     | Secrets, downloads and administrator rights     | reading `.env.*` files and `secrets/` folders, `curl`, `wget`, `sudo`                           |

[What the shared settings grant](@/claude-settings/security.md) explains each
rule. The rules themselves are in
[`base.json`](https://github.com/PeopleForBikes/ai-toolkit/blob/main/claude/settings/base.json).

{% <devlab.callout type="warning" title="Never keep secrets in .env"> %}

Claude Code may read `.env`, which agents need to find the development database.
Keep only local development settings in it.

{% </devlab.callout> %}

## What they do not do

The rules match the text of a command, so they are not a security boundary: the
same program started another way can get past them. The
[nono profile](@/nono/_index.md) is what limits what an agent can reach, and the
two pair well.

The settings, the [`pfb-sdld` plugin](@/pfb-sdld/_index.md) and the nono profile
are independent: use any of them without the others. The settings do not install
or enable the plugin.
