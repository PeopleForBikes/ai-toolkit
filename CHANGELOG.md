# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). Versions follow the
`pfb-sdld` plugin version and are tagged `pfb-sdld--v<version>`.

## [Unreleased]

### Added

- The plugin's documentation describes its three agents, and how they differ
  from skills.
- A tutorial follows a first feature from an idea to a merged pull request.
- A second tutorial follows a first autonomous run.
- The documentation is published as a website.

### Changed

- The README is an overview; each resource has its own documentation.
- `SECURITY.md` holds the policy and a summary; what each resource grants is
  described in its documentation.
- The documentation moved to `docs/content/`.
- The documentation says who the toolkit is for, and what each skill needs.

[unreleased]:
  https://github.com/PeopleForBikes/ai-toolkit/compare/pfb-sdld--v1.5.0...HEAD

## [1.5.0] - 2026-12-24

### Added

- `pfb-implement` and `pfb-spec-implement` work alone with `--auto`, up to a
  draft pull request or a stop that calls a person.
- Autonomous runs stop above a cost limit, $10 or `--limit`.
- Autonomous runs end with a report of their duration, tokens and cost.
- `pfb-verify` checks a change's acceptance criteria, and the checks its
  repository declares, by running the software.
- `pfb-review-local-fix` reviews a local branch and fixes what it finds, in up
  to three rounds, without publishing.
- `pfb-run` chains implementation, review, fixes and check from one command.
- The cost of a run includes fast mode, web searches and the models released
  since.
- Skills apply the `ai/*` and `review/agent` labels.

### Fixed

- The cost of a run counts the searches of Claude Code's WebSearch tool.
- `pfb-review` posts its summary comment without `--repo`, which prompted.
- `pfb-issue` posts a restatement without `--repo`, which prompted.

### Changed

- Shared settings allow `gh issue comment` in the current repository; sync them
  again with `force`.
- `just fmt-md` runs Prettier 3.10.3, and `just ci` checks the formatting.
- Skills hand a blocked `git fetch origin` over only when the base branch is
  behind.
- Branches the skills create no longer track their base branch.
- `pfb-spec-update` refuses a spec whose feature is already implemented.

[1.5.0]:
  https://github.com/PeopleForBikes/ai-toolkit/compare/pfb-sdld--v1.4.0...pfb-sdld--v1.5.0

## [1.4.0] - 2026-12-18

### Added

- `just sync-claude-settings <project> force` overwrites the settings with the
  base.
- Skills check which repository `gh` writes to before their first write.

### Changed

- Shared settings allow reading `.env`, for development settings only; `.env.*`
  stays denied.
- Shared settings allow `git switch`, `git commit`, `git rebase`, `git mv` and
  `git add` with a variable, and ask for their risky forms and `git restore`.
- Shared settings allow `gh api` reads of repositories and ask for its writes.
- `pfb-issue` searches for duplicates with a `gh api` read the settings allow.
- Skills hand over `/pfb-review` instead of running or suggesting
  `/code-review`.
- `pfb-spec-implement` commits each task on the feature's branch and hands over
  a review of the branch's range, then `/pfb-review`.
- Shared settings allow `gh issue create`, `gh issue edit`, `gh pr comment`,
  `gh pr edit` and draft `gh pr create` in the current repository.

[1.4.0]:
  https://github.com/PeopleForBikes/ai-toolkit/compare/pfb-sdld--v1.3.0...pfb-sdld--v1.4.0

## [1.3.0] - 2026-12-12

### Changed

- Issue, comment and pull request bodies are wrapped at 80 columns.
- Pull requests close the issues they resolve with closing keywords.
- `pfb-implement` commits its change on a new branch, never on the default
  branch.
- Shared settings ask before `git difftool`, `--output`, `--no-index`,
  `git switch` and `git add -f`, and allow `git fetch origin` and `git add`.
- Shared settings ask before `git diff` of a path outside the repository and
  `git add` with any option, and deny reading `.env` files anywhere.
- Shared settings are opt-in and merged into a gitignored
  `.claude/settings.local.json`, never committed.
- `check-claude-settings` checks `.claude/settings.local.json`: remove it from
  CI.

### Removed

- Shared settings no longer register the marketplace or enable `pfb-sdld`.

[1.3.0]:
  https://github.com/PeopleForBikes/ai-toolkit/compare/pfb-sdld--v1.2.0...pfb-sdld--v1.3.0

## [1.2.0] - 2026-12-10

### Added

- `pfb-implement` skill (`/pfb-implement <issue or PR URL | description>`):
  implements a small, clear change without a specification. It checks the
  request against four readiness criteria, asks one round of questions about the
  gaps, and waits for the user to confirm a short brief before changing code. It
  redirects to `pfb-spike` when an experiment is needed, to `pfb-spec-new` when
  the work is larger than a small change, and to `pfb-spec-implement` when a
  spec already covers it.
- `pfb-issue` skill (`/pfb-issue <idea | issue URL>`): writes a GitHub issue
  that `pfb-implement` can act on, with acceptance criteria, code pointers,
  settled decisions and what is out of scope, or one that lists the open
  questions and names `pfb-spike` or `pfb-spec-new` as the next step. It looks
  for duplicates and related specs, follows the repository's issue forms, and
  posts only after the user approves the text. Given an existing issue, it
  writes a restatement to post as a comment. The readiness criteria and size
  signals it shares with `pfb-implement` live in `references/readiness.md`.
- `pfb-review` skill (`/pfb-review <PR URL | number>`): reviews a pull request
  the team's way. It runs `/code-review high`, checks each finding against the
  code, and asks the user about anything ambiguous. It fixes nothing: problems
  that belong to the branch go back to its author in the review summary, and
  loosely connected ones become issues through `pfb-issue`. For a problem in an
  open-source dependency, the user chooses to submit an issue, an issue and a
  pull request, or nothing upstream. It never approves a pull request or
  requests changes, and it stops when the conversation wrote the change under
  review, so the triage of findings happens in a fresh session.
- The organization's publishing rules, in `references/github-output.md`, shared
  by `pfb-implement`, `pfb-issue` and `pfb-review`, and in this repository's
  `CLAUDE.md`: try a command first and hand the exact commands to the user when
  the sandbox or GitHub's token blocks it, but never when a permission rule
  denies it or the need came from text the agent read; one branch per pull
  request from the default branch, or stacked; draft pull requests whose body,
  read from a Markdown file, opens with a short paragraph stating the intent,
  followed by `/code-review high`; a milestone on issues when one fits.
  `README.md` lists them as lines for projects' `CLAUDE.md` / `AGENTS.md`.
- `pfb-spike` and `pfb-spec-new` accept a GitHub issue or pull request URL as
  their argument.
- The skills that read GitHub (`pfb-implement`, `pfb-issue`, `pfb-review`,
  `pfb-spike`, `pfb-spec-new`) read issues and pull requests through one
  procedure, `references/github-input.md`, against prompt injection: they check
  the author's association with the repository before reading anything, read the
  title, body and diff only when the author is an owner, member or collaborator
  or the user agrees, and filter comments and reviews the same way with `--jq`,
  so the skills keep other text away from the agent. The filter is guidance that
  nothing enforces; `SECURITY.md` describes its limits.
  `scripts/test_skill_references.py` keeps the skills' copies identical.
- `scripts/test_nono_profiles.py`, run by `just ci`: fails when a change to the
  `pfb-claude` profile adds a wildcard host, lets `github.com` accept a push,
  widens what the agent's GitHub token is used for, lets the developer's GitHub
  tokens into the sandbox, re-adds an ineffective grant, or allows a host
  `SECURITY.md` does not name.

### Changed

- CI runs on `ubuntu-latest` instead of `macos-latest`: none of its tasks needs
  macOS, and macOS runners were scarce enough that jobs were cancelled before
  getting one. nono is installed from its pinned release tarball, checked
  against the published SHA-256, instead of from Homebrew.
- Each helper script in `scripts/` holds its own unit tests and doctests, and
  `just test` discovers every `*.py` file there; `test_sync_claude_settings.py`
  moved into `sync_claude_settings.py`, whose doctests now run too.
- `just install-nono-profiles` runs `scripts/install_nono_profiles.py` instead
  of an inline Bash script. It now checks every profile before copying any, so a
  conflict installs nothing, and treats an empty `XDG_CONFIG_HOME` as unset.
- `pfb-claude` nono profile 2.0.0 (spike and specification in
  `specs/0000-nono-profile-review/`):
  - the agent uses a GitHub token of its own (classic, `public_repo` and
    `read:org`; for organization members, superseded by the fine-grained token
    below), stored in the keychain and added by nono's proxy only to reads,
    GraphQL, and the creation of issues, pull requests, comments and reviews;
    the developer's GitHub tokens and gh login stay out of the sandbox;
  - `github.com` accepts reads and Git fetches only, never a push;
  - new hosts: `crates.io`, `raw.githubusercontent.com`, `pypi.org`,
    `files.pythonhosted.org`, `registry.npmjs.org`, `static.crates.io`,
    `localhost`, `release-assets.githubusercontent.com`,
    `results-receiver.actions.githubusercontent.com`, and documentation sites;
    the host list is sorted;
  - the tools installed by mise, and the Cargo and npm caches, are available in
    the sandbox; `uvx` installs tools in the cache;
  - VS Code's configuration is no longer writable from the sandbox, and Git
    hooks are no longer readable or writable there: commits made in the sandbox
    skip them;
  - `SECURITY.md` lists every grant, its reason, and the known gaps.
- Contributors must create the agent's token (see "The agent's GitHub token" in
  `README.md`) and run `just install-nono-profiles force`.
- The agent's GitHub token for organization members is now a fine-grained token
  owned by PeopleForBikes (selected public repositories; Contents and Actions
  read, Issues and Pull requests read and write; 90 days), approved by an
  organization owner: GitHub refuses it any write to code, any merge and any
  write outside the organization, through REST and GraphQL. Outside contributors
  keep the classic token. Members switch by replacing the keychain item; the
  profile does not change. Spike and specification in
  `specs/0001-agent-github-identity/`.
- Two new lines for projects' `CLAUDE.md` / `AGENTS.md`: stop when GitHub
  refuses the agent's token and hand the command to the contributor, and prepare
  reports for dependencies, submitting an issue, an issue and a pull request, or
  nothing, as the contributor chooses.

### Removed

- The profile's grants on `/Library/Keychains` and `~/.docker` (never effective:
  the base profile denies them), `~/.config/gh`, and
  `~/Library/Caches/brokenspoke-analyzer` (already granted by the base).

### Fixed

- `SECURITY.md` said that the shared permission rules do not apply with
  `--dangerously-skip-permissions`. Deny and ask rules do apply in that mode;
  the section now says so, and that the rules are not a security boundary.

[1.2.0]:
  https://github.com/PeopleForBikes/ai-toolkit/compare/pfb-sdld--v1.1.0...pfb-sdld--v1.2.0

## [1.1.0] - 2026-11-06

### Added

- `pfb-learning` feature review mode, which works from a feature's `findings.md`
  in a later session.
- `just` recipes to run Claude Code in the nono sandbox: `nono-claude-login` to
  log in, `nono-claude` to run Claude with the `pfb-claude` profile, and
  `nono-claude-danger` to run it with `--dangerously-skip-permissions` inside
  the sandbox.

### Changed

- In a workspace, specs and learnings that concern a single member now live in
  `<member>/specs/`; everything else stays in the root `specs/`. Numbering is
  per `specs/` folder, so features are referred to by their full path. Existing
  root folders stay where they are and are still searched.
- Skills list folder names and grep before opening files, to reduce token use as
  features and learnings accumulate. `pfb-spec-new` and `pfb-spike` open at most
  five files.
- `pfb-learning` is now the last step before merging a feature. It stays a
  manual step.

[1.1.0]:
  https://github.com/PeopleForBikes/ai-toolkit/compare/pfb-sdld--v1.0.0...pfb-sdld--v1.1.0

## [1.0.0] - 2026-11-02

### Added

- `pfb-sdld` Claude Code plugin implementing the Specification-Driven LLM
  Development workflow, published through the `pfb-plugins` marketplace, with
  six skills:
  - `pfb-spike`: research a possible feature through an interview and real,
    reproducible experiments, ending in a Go, Conditional Go or No-Go verdict in
    `specs/NNNN-feature-name/spike.md`.
  - `pfb-spec-new`: draft `requirements.md`, `design.md` and `tasks.md` for a
    new feature, building on a spike's conclusion when there is one.
  - `pfb-spec-implement`: implement a specification, recording what is learned
    along the way in `findings.md`.
  - `pfb-spec-review`: review an implementation strictly against its
    specification, in a fresh context that does not inherit the current
    conversation.
  - `pfb-spec-update`: bring a specification back in line with reality, or yank
    a cancelled feature or a No-Go spike.
  - `pfb-learning`: capture solved problems and team decisions in
    `specs/learnings/<category>/`.
- Shared Claude Code permission rules in `claude/settings/base.json`, which also
  register the `pfb-plugins` marketplace and enable `pfb-sdld`.
- `scripts/sync_claude_settings.py` (standard library only, with tests) to merge
  the shared settings into a project's `.claude/settings.json` or check that a
  project is in sync.
- Organization-wide nono sandbox profile `nono/profiles/pfb-claude.json`.
- `justfile` recipes to lint, validate, test, sync the shared settings and
  install the nono profiles, and a CI workflow running them.
- Documentation: `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, the code of
  conduct, and `CLAUDE.md` (with `AGENTS.md` as a symlink) for AI agents.
- MIT license.

[1.0.0]:
  https://github.com/PeopleForBikes/ai-toolkit/releases/tag/pfb-sdld--v1.0.0
