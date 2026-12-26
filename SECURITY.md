# Security Policy

This repository ships configuration that controls what AI coding agents may do
on a contributor's machine: Claude Code permission rules, `nono` sandbox
profiles and agent skills. A mistake in any of them can grant an agent more
access than intended, so we treat them as security-sensitive.

## Reporting a vulnerability

Please do **not** open a public issue for security problems. Report them
privately through GitHub's
[private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability):
open the repository's **Security** tab and select **Report a vulnerability**.

Examples of what to report:

- a permission rule in `claude/settings/base.json` that allows more than its
  intent (e.g. a wildcard that matches destructive commands);
- a `nono` profile grant that exposes credentials or files beyond what is
  documented;
- a skill or hook instruction that could make an agent leak data, run unexpected
  commands or write outside the folders it documents.

## What the shared configuration grants

Before installing a resource, review what you are opting into. Each has a page
with everything it grants and the gaps it leaves:

| Resource             | What it lets an agent do                                                                  | Details                                                                                  |
| :------------------- | :---------------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------- |
| Claude Code settings | Run common `git` and `gh` commands without a prompt, some of which write to GitHub        | [Shared settings](https://peopleforbikes.github.io/ai-toolkit/claude-settings/security/) |
| `pfb-sdld` plugin    | Read issues and pull requests, run a change's code, and work without a person if asked to | [Skills](https://peopleforbikes.github.io/ai-toolkit/pfb-sdld/security/)                 |
| nono profile         | Reach the listed files, hosts and ports, and use a GitHub token of its own                | [`pfb-claude` profile](https://peopleforbikes.github.io/ai-toolkit/nono/security/)       |

What to know before you start:

- **The nono profile is what limits what the agent can reach.** The permission
  rules match commands as text, and the skills are instructions: neither is a
  security boundary.
- **The agent can publish under your name.** With the shared settings, it
  creates issues, comments and draft pull requests in the current repository
  without a prompt. Keep only local development settings in `.env`, never
  secrets.
- **It cannot push from the sandbox**: the profile refuses every push. The
  shared settings ask before one.
- **It can approve a pull request in your name**, with either kind of token.
  Check who approved before merging.
- **It can read the login keychain**, which Claude Code needs. Keep tokens with
  wider scopes out of it.
- **Do not combine `--dangerously-skip-permissions`** with work from an outside
  contributor's issue, nor use it for an autonomous run outside the sandbox.

## Supported versions

Only the latest release is supported. Update the plugin with
`claude plugin update pfb-sdld@pfb-plugins`. For the nono profile,
[update your clone](CONTRIBUTING.md#updating-your-clone) of this repository
first, then run `just install-nono-profiles force`: an old clone would reinstall
old sandbox grants.
