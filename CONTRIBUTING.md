# Contributing

## General guidelines

The PeopleForBikes AI Toolkit follows the
[BNA Mechanics Contributing Guidelines](https://peopleforbikes.github.io/contributing/).
Refer to them for general principles.

## Requirements

- [Just]
- [Python] 3.10+ (standard library only)
- [Node.js] (for `npx`, used by the Markdown linters)
- [Claude Code] (for `claude plugin validate`)
- [nono] (for `nono profile validate`)
- [Zola] 0.23.6+ (only to build or preview the documentation site)

## Layout

```text
ai-toolkit/
├── .claude-plugin/marketplace.json   # marketplace "pfb-plugins"
├── .github/workflows/
│   ├── ci.yaml                       # runs `just ci`
│   └── docs.yaml                     # builds and publishes the site
├── docs/                             # documentation site (Zola)
│   ├── zola.toml
│   ├── content/                      # pages, one folder per resource
│   └── themes/devlab-theme/          # copy of the theme, not edited
├── plugins/pfb-sdld/
│   ├── README.md                     # overview
│   ├── .claude-plugin/plugin.json
│   ├── agents/                       # reviewer, implementer, verifier
│   ├── scripts/pfb_run.py            # record and report of autonomous runs
│   └── skills/
│       ├── pfb-spike/                # SKILL.md + assets/spike-template.md
│       ├── pfb-spec-new/             # SKILL.md + assets/ (spec templates)
│       ├── pfb-spec-implement/       # SKILL.md + assets/ + references/
│       ├── pfb-implement/            # small changes without a spec
│       ├── pfb-issue/                # issues pfb-implement can act on
│       ├── pfb-review/               # PR review: /code-review high → issues
│       ├── pfb-review-local-fix/     # reviews a local branch and fixes it
│       ├── pfb-verify/               # acceptance check, by running the change
│       ├── pfb-run/                  # one command: implement, review, check
│       ├── pfb-spec-review/
│       ├── pfb-spec-update/
│       └── pfb-learning/             # SKILL.md + assets/learning-template.md
├── claude/settings/
│   ├── README.md                     # overview
│   └── base.json                     # opt-in shared permission rules
├── nono/profiles/
│   ├── README.md                     # overview
│   └── pfb-claude.json               # organization-wide sandbox profile
├── scripts/                          # settings merge, profile install, tests
├── justfile
├── CLAUDE.md (AGENTS.md)             # instructions for AI agents
├── CONTRIBUTING.md · SECURITY.md · code-of-conduct.md · LICENSE
```

Each skill is a `SKILL.md` file: YAML frontmatter (`name`, `description`,
`argument-hint`) followed by the instructions the agent follows. The
`description` decides when the agent picks the skill on its own, so keep it
specific.

## Making changes

1. Fork the repository and create a branch.
2. Make your change:
   - **Skills** live in `plugins/<plugin>/skills/<skill>/SKILL.md`. Keep the
     `pfb-` prefix and a specific `description`: it decides when agents pick the
     skill on their own.
   - **Claude Code settings** live in `claude/settings/base.json`. Only add
     rules that make sense for every PeopleForBikes project; project-specific
     rules belong in each contributor's own settings, never in a committed file.
   - **nono profiles** live in `nono/profiles/`. Explain any new grant in the
     pull request and in
     [the profile's security page](https://peopleforbikes.github.io/ai-toolkit/nono/security/).
3. Try it locally (see [Local development](#local-development)).
4. Update the documentation in `docs/content/` (see
   [Documentation](#documentation)). The `README.md` files stay overviews: a
   short description and a link, no details.
5. Run `just fmt-md` and `just ci` before committing.
6. If the change should reach users, bump `version` in the plugin's
   `.claude-plugin/plugin.json` and the marketplace `metadata.version`.
7. Open a pull request.

Changes to permissions, sandbox profiles or anything an agent executes are
reviewed as security-sensitive: describe what the change grants and why.

### Updating the prices

An autonomous run computes its cost from a table in
`plugins/pfb-sdld/scripts/pfb_run.py`. Update it when Anthropic changes its
prices or releases a model: until then, a run with the new model does not start
unless its cost limit is turned off.

1. Read every price again on Anthropic's [pricing page], and not from memory or
   from an agent's answer.
2. In `PRICES`, add or change the models, by API ID and without a date: input,
   5-minute cache write, 1-hour cache write, cache read and output, in US
   dollars per million tokens. A price that depends on the length of the prompt
   goes in `LONG_PROMPT_PRICES`. `FAST_PRICES` holds the input and output prices
   in fast mode, and `WEB_SEARCH_PRICE` the price of one web search.
3. Set `PRICES_DATE` to the day you read the page: every report shows it.
4. Run `just test`. A test checks the ratios between the prices of a model, such
   as a 5-minute cache write at 1.25 times the input: if Anthropic changes one,
   change the test too.

## Local development

### Load the skills from the working tree

Start Claude Code with the plugin loaded directly from your clone. Edits to the
skills are picked up the next time you start a session; nothing is installed.

```console
claude --plugin-dir ./plugins/pfb-sdld
```

To use the skills on another project while developing them, pass the absolute
path to this folder instead.

### Install from the local marketplace

This copies the plugin into Claude Code's plugin cache, so edits require an
update to be picked up.

```console
claude plugin marketplace add ./
claude plugin install pfb-sdld@pfb-plugins
```

After changing a skill:

```console
claude plugin marketplace update pfb-plugins
claude plugin update pfb-sdld@pfb-plugins
```

If you already installed the marketplace from GitHub, remove it first
(`claude plugin marketplace remove pfb-plugins`): both use the same name.

### Validate

```console
just ci
```

It lints the Markdown, validates the plugin marketplace, the plugins and the
nono profiles, and runs the tests of the helper scripts. To see the loaded
skills and their token cost:

```console
claude --plugin-dir ./plugins/pfb-sdld plugin details pfb-sdld
```

### Documentation

The pages in `docs/content/` are published with [Zola] at
<https://peopleforbikes.github.io/ai-toolkit/> when a change reaches `main`. To
preview them:

```console
just serve-docs
```

- Link to another page with `@/pfb-sdld/skills.md#pfb-issue`: Zola checks these
  links, and `just build-docs` fails when one is broken. They do not work when
  the file is read on GitHub.
- Link to any other file of the repository with its GitHub URL.
- `just lint-spellcheck` checks the spelling. Add the names and terms it does
  not know to `pfb-words.txt`.

[`docs/themes/README.md`](docs/themes/README.md) says where the theme comes from
and how to update it.

## Updating your clone

The nono profile and the shared settings are copied from your clone of this
repository: an old clone would reinstall old sandbox grants, or miss new rules
and report nothing. Update it before you update either of them:

```console
git switch main
git pull
```

In the clone of a fork, `git pull` usually reads the fork, which can be behind
and still say "Already up to date". Pull from the PeopleForBikes repository
instead:

```console
git switch main
git pull https://github.com/PeopleForBikes/ai-toolkit.git main
```

If the clone has an `upstream` remote for that repository,
`git pull upstream main` does the same.

## Releasing

For maintainers:

1. Merge the changes through pull requests and make sure CI passes.
2. Bump `version` in `plugins/pfb-sdld/.claude-plugin/plugin.json` and keep
   `metadata.version` in `.claude-plugin/marketplace.json` consistent. Installed
   copies only pick up changes when the version changes.
3. In [CHANGELOG.md](CHANGELOG.md), move the `Unreleased` entries under a new
   heading for the version and date, and update the comparison links.
4. Tag the release. `claude plugin tag` checks that `plugin.json` and the
   marketplace entry agree, then creates and pushes a `pfb-sdld--v<version>`
   tag:

   ```console
   claude plugin tag ./plugins/pfb-sdld --push
   ```

Users then update the plugin with:

```console
claude plugin marketplace update pfb-plugins
claude plugin update pfb-sdld@pfb-plugins
```

The nono profile and the shared settings are copied from the user's clone of
this repository, so they [update the clone](#updating-your-clone) first. Then,
from the clone:

```console
just install-nono-profiles force
```

Contributors who use the shared settings pick up new rules the next time they
run `just sync-claude-settings`; `just check-claude-settings` tells them when
that is due. Both use the rules of the clone, so it must be up to date for them
too.

[claude code]: https://claude.com/claude-code
[just]: https://just.systems/
[node.js]: https://nodejs.org/
[nono]: https://nono.sh/
[pricing page]: https://platform.claude.com/docs/en/about-claude/pricing
[python]: https://www.python.org/
[zola]: https://www.getzola.org/
