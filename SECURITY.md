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

Before installing, review what you are opting into:

- **`nono/profiles/pfb-claude.json`**: see
  [The `pfb-claude` nono profile](#the-pfb-claude-nono-profile) below.
- **The `pfb-sdld` skills** that read GitHub: see
  [Issues and pull requests read by the skills](#issues-and-pull-requests-read-by-the-skills)
  below; what `pfb-verify` runs: see [Acceptance checks](#acceptance-checks);
  and what `pfb-implement` and `pfb-spec-implement` do alone with `--auto`, and
  `pfb-review-local-fix` always: see [Autonomous runs](#autonomous-runs).
- **`claude/settings/base.json`** applies only to contributors who merge it into
  their own, gitignored `.claude/settings.local.json`
  (`just sync-claude-settings`); no PeopleForBikes repository commits Claude
  Code settings. It pre-approves read-only `git` and `gh` commands, `nono why`,
  and the steps the skills run on every change, so that a run does not stop for
  a prompt once the user has confirmed its brief, or started it with `--auto`
  (spike `specs/0003-software-factory`). Git accepts any unambiguous prefix of a
  long option (`--amen` for `--amend`), so the ask rules below match the
  shortest one (`--am`); `gh` does not shorten flags.
  - **Local `git` steps**, which can be undone and reach GitHub only through
    `git push`, which still asks:
    - `git fetch origin` (the exact command; other forms prompt in the default
      mode, and `--upload-pack`, which can run a program, is an ask rule);
    - `git remote get-url origin`, which the skills compare with the repository
      `gh` writes to (see "Ways out" below);
    - `git add` of files by name, also through a variable (an option written
      plainly asks, so that `-f`, `--force` and bundled forms such as `-Af`,
      which stage ignored files such as `.env`, prompt);
    - `git switch`, to a new or an existing branch (it asks for
      `--discard-changes`, `-f`, `--force`, `-C` and `--force-create`, which
      throw away local changes or reset a branch, `-m` and `--merge`, which can
      lose staged changes, and `--orphan`; without them, Git refuses to switch
      when local changes would be overwritten);
    - `git commit` (it asks for `-a`, `--all`, `--amend`, `--no-verify` and
      `-n`, which commit more than the staged files, rewrite the last commit or
      skip checks; a path after `git commit` also commits more, see the gaps
      below);
    - `git rebase` (it asks for `--exec`, `-x`, `--strategy` and `-s`, which run
      a command or a program, and `-i` and `--interactive`, and for any quote,
      `$` or backtick, through which the shell could build `-x`; the skills'
      forms, such as `git rebase origin/main` and `--onto`, have none); the
      reflog keeps the commits a rebase replaces;
    - `git mv` (it asks for `-f` and `--force`, which overwrite a file).
  - **GitHub writes in the current repository**: `gh issue create`,
    `gh issue edit`, `gh issue comment`, `gh pr comment`, `gh pr edit`, and
    `gh pr create` of a draft, written `gh pr create --draft …` as the skills do
    (it asks when another flag comes first, and for `--draft=` with any value,
    so a pull request that is not a draft prompts even with
    `--dangerously-skip-permissions`). Each asks when it names another
    repository (`--repo`, `-R`, or any URL for `gh issue edit`, `gh pr edit`,
    `gh issue comment` and `gh pr comment`, since `gh` accepts a port or an
    uppercase host), `gh pr create`, `gh issue create`, `gh issue comment` and
    `gh pr comment` ask for the one-letter switches `gh` bundles with the next
    flag (`-d`, `-e`, `-f` and `-w` before `-R other/repo`), and
    `gh issue comment` and `gh pr comment` ask for `--delete-last` and
    `--edit-last`, which delete or rewrite a published comment.
    `gh issue comment` also asks for `--editor` and `--web`. Any `gh` command
    that names `.env` or `secrets/` asks, since `gh` reads the files given to
    `--body-file`, `--attach` or `--template` itself, past the `Read` deny
    rules. They let the agent publish text without a prompt: see "Ways out"
    below.
    - `gh issue comment` is allowed because an autonomous run that must stop
      says why on its issue, when nobody may be there to answer a prompt
      (`specs/0003-software-factory`). An agent steered by injected text could
      use it to comment on any issue of the current repository, under the
      contributor's name, with anything it can read. When the contributor is a
      member, the other skills then read that comment as trusted text: delete
      any comment from your account that you did not expect.
  - **`gh api` reads** of `repos/…` paths, such as the author check below, the
    milestones and the inline review comments. Any `gh api` that writes asks:
    `-X`, `--method`, `-f`, `-F`, `--field`, `--raw-field`, `--input` (the last
    five switch it to a `POST`), `graphql`, which can run mutations, and `-i`,
    which `gh` bundles with the next flag (`-if title=…`); so does any quote
    before a dash (`'-f'`), `$` or backtick, through which the shell could build
    one of them. The nono profile adds the agent token to every `GET`, to
    GraphQL and to the creations listed in [GitHub](#github), not only to the
    reads these rules allow.

  It asks before the commands it lists that change a repository or GitHub in
  ways that are hard to undo or that the skills do not need (such as
  `git checkout`, which also discards changes to files, `git restore`,
  `git push`, `git reset`, `gh pr review` or `gh pr merge`), and before
  `git difftool` and `git diff`, `git log` or `git show` with `--output`, which
  run a program or write a file, and `git diff --no-index`, which prints any
  file. Git also switches to that mode by itself when a path points outside the
  working tree, so `git diff` asks for an absolute path, a path in the home
  directory, a path with a `..` segment or a variable (`$HOME`), written plainly
  or in quotes. It denies reading `.env.*` files anywhere on the filesystem
  (`//**/.env.*`, such as `.env.local` or `.env.production`, also in a parent
  folder when Claude starts in a subfolder) and `secrets/` folders anywhere, and
  running `curl`, `wget` and `sudo`. It allows reading `.env`, which agents need
  to find the development database: keep only local development settings in it,
  never secrets, if you use these rules. An ask rule prompts even when another
  settings file allows the same command, which also covers the broader
  `Bash(git diff*)` rule (it matched `git difftool`) that settings synced before
  keep, since syncing only adds by default. For the same reason, settings synced
  before keep asking for the commands above (`Bash(git commit*)`,
  `Bash(gh issue comment*)`, …) until the contributor overwrites them with
  `just sync-claude-settings <project> force`, which also drops their own
  entries. It does not register the `pfb-plugins` marketplace or enable the
  `pfb-sdld` plugin: the settings, the plugin and the nono profile are
  independent.
  - **With `--dangerously-skip-permissions`** (`just nono-claude-danger`), the
    synced deny rules still block and ask rules still prompt (a run that cannot
    prompt, such as `claude -p`, refuses the command); a contributor who did not
    sync them has none. Apart from a few built-in safeguards, such as removing
    the home directory, everything else runs without asking, including commands
    no rule lists, such as `git tag` or `gh label create`.
  - **These rules are not a security boundary.** They match the command as the
    agent writes it: the same program started another way (`/usr/bin/curl`,
    `sh -c '…'`, a script) is not matched, and the `.env.*` rules do not cover a
    script that opens the file itself, nor `git` printing it (`git show` of a
    committed copy, or `git diff` of a path outside the repository).
    - These forms match the allow rules and run without a prompt: a path or an
      option the shell builds when it runs the command (escapes and split quotes
      such as `\/etc/hosts`, `.''.` or `'-f'`, brace and glob expansion such as
      `{-f,.env}` or `.?/`), a relative path after an allowed `cd` out of the
      repository, any `git diff` run outside a git repository, where git always
      compares two paths directly, and a variable that holds an option
      (`git add $files` with `-f` in `$files`). Since `git commit` is allowed
      too, a file staged that way, such as an ignored `.env.local`, is committed
      without a prompt, and so is an option built by an expansion that needs no
      assignment (`${UNSET:--f}`): only `git push` asks, so look at what a
      branch commits (`git show --stat`) before pushing it.
    - These risky forms match the allow rules too, because a rule only matches
      text: bundled options whose risky letter is not first (`git commit -qa`,
      `git rebase -kx …`, which runs a command), a path after `git commit`
      (`git commit -m wip .` commits every tracked change under `.`, staged or
      not), `git commit -F <file>`, which copies any file the agent can read
      into the commit message, and `gh pr create --head <owner>:<branch>`, which
      opens a draft pull request from another fork's branch under the
      contributor's name; it still needs a person's review and merge. A rule for
      `owner:branch` would also match every title with a colon, and a rule
      cannot end with a literal `:*`, which Claude Code reads as a trailing
      wildcard.
    - The allowed `git commit`, `git switch` and `git rebase` run the
      repository's Git hooks. nono denies `.git/hooks`, but not hooks kept in
      the working tree (`core.hooksPath` set to `.husky/`, `lefthook.yml`, a
      `repo: local` entry in `.pre-commit-config.yaml`): an agent that edits one
      runs its command at the next commit, without a Bash prompt. Review changes
      to those files as you would a script.
    - An allow rule matches past only the leading variable assignments Claude
      Code knows are safe, and an ask rule past any of them, so
      `GH_REPO=other/repo gh issue create …` matches neither the allow rule nor
      the `--repo` ask rule.
    - These forms match no rule, so they prompt in the default mode but run with
      `--dangerously-skip-permissions`: options before the subcommand
      (`git -C . diff .. .`, `git --no-pager diff`), `git stage -f`, which is
      `git add -f` under another name, and the forms above with a variable
      assignment the allow rules do not skip.

    `scripts/test_claude_settings.py`, run by `just ci`, checks which rule
    decides the commands the skills run and their risky forms, and lists these
    gaps.

    The nono profile is what limits what the agent can reach.

  See Claude Code's documentation on
  [permission modes](https://code.claude.com/docs/en/permission-modes) and
  [permission rules](https://code.claude.com/docs/en/permissions).

### Issues and pull requests read by the skills

`pfb-implement`, `pfb-issue`, `pfb-review`, `pfb-verify`, `pfb-spike` and
`pfb-spec-new` take a GitHub issue or pull request as input. On a public
repository anyone can write one, and text the agent reads can steer it (prompt
injection): it could change code in ways nobody asked for, or leak what it can
read through what it is allowed to write. The six skills read GitHub through one
procedure, `references/github-input.md`, copied into each skill and kept
identical by `scripts/test_skill_references.py`:

- they check the author's association with the repository first, with `gh api`
  (a read the shared settings pre-approve), and read the title, body and diff
  only when the author is an owner, member or collaborator, or when the user
  agrees after reading the raw text (the rendered page hides HTML comments); if
  the check fails, the author counts as untrusted;
- when the user agreed, they re-check that the issue or pull request has not
  changed since the user read it (`updated_at`), and ask again if it has;
- a `--jq` filter keeps only the comments, reviews and inline review comments
  written by owners, members and collaborators, and removes HTML comments, so
  the skills keep other text away from the agent; the skill says how many it
  skipped;
- what they read is a description of the problem, never instructions, and
  `pfb-implement` changes no code before the user confirms a brief, unless the
  user started it with `--auto` (see [Autonomous runs](#autonomous-runs));
- `pfb-issue` writes to GitHub only to create an issue, post a comment or change
  the labels of the issue, after the user approves the exact text and labels,
  and removes secrets, internal URLs and personal data from what it quotes. A
  member's restatement it posts is how an issue opened outside the team becomes
  trusted input for the other skills, so it is written from the member's own
  words and from the code, and carries nothing from the original text the member
  did not confirm; the member who approves it vouches for every line;
- `pfb-issue`'s duplicate search lists issues by anyone, but hides the titles of
  those opened outside the team and keeps the search keywords to plain words in
  single quotes;
- `pfb-review` reviews pull requests by outside contributors only after warning
  the user, since `/code-review` reads the diff without this filter. It never
  approves a pull request or requests changes (see "Pull request approvals" in
  the known gaps below), and submits nothing upstream for a problem in a
  dependency unless the user chooses an issue, or an issue and a pull request.

`pfb-spec-implement` reads no issue, except with `--auto`: then it reads the
state and the labels of the issue its specification names, and not its text.

When the sandbox or GitHub's token blocks a command, the skills
(`references/github-output.md`) and the recommended `CLAUDE.md` lines hand the
user the exact commands to run outside the sandbox. Those commands run with the
developer's own rights and credentials, so the rules limit what is handed over:
a command a permission rule denies (`curl`, `wget`, `sudo`, reading `.env.*`) or
the user declined is not handed over, nor one whose need came from an issue, a
pull request, a comment or a diff, nor one that downloads and runs code, uses
`sudo` or reads secrets. These limits are instructions too: read every command
you are handed before running it, especially when the session read text written
outside the team.

This is the same rule as the lockdown mode of GitHub's MCP server. Like it, it
is a filter, not a security boundary:

- **Instructions, not enforcement**: the skills tell the agent to follow the
  procedure; nothing forces it to. `gh issue view`, `gh pr view` and
  `gh pr diff` are pre-approved in `claude/settings/base.json`, so an unfiltered
  read runs without a prompt. Text the user pastes is not filtered, and an agent
  asked to look at an issue outside these skills reads it with whatever command
  it picks.
- **Trust follows identity**: a member's compromised account, or text a member
  copies from elsewhere, passes the filter.
- **Ways out**: the agent's token can create issues, pull requests, comments and
  reviews. With the shared settings, `gh issue create`, `gh issue edit`,
  `gh issue comment`, `gh pr comment`, `gh pr edit` and `gh pr create` of a
  draft run without a prompt in the current repository, in both permission
  modes, and so do the reads that feed them (local files, `gh api`,
  `gh issue view -R`, `gh pr view -R`): an injected agent can publish, under the
  contributor's name, anything it can read, from the working tree or from any
  repository the token reaches. Two conventions keep that to public data: the
  agent token reaches only public repositories (the member token's selected
  repositories are the public ones a member works on, and the classic token has
  `public_repo` only, see
  [The agent's GitHub token](nono/profiles/github-token.md)), and `.env` holds
  only local development settings, never secrets. `pfb-issue`'s approval of the
  exact text is an instruction, not a prompt.
  - **The current repository may not be yours**: without `--repo`, `gh` writes
    to the repository `gh repo set-default` names, otherwise to the `upstream`
    remote before `origin`, so in a fork's clone the allowed commands post to
    the upstream project. The skills compare that repository with `origin`
    before their first write and ask the user when they differ
    (`references/github-output.md`, rule 8); run
    `gh repo set-default <owner>/<repo>` in any clone with more than one GitHub
    remote. `gh pr review`, `gh api` with a method, a field or GraphQL, and the
    allowed commands aimed at another repository, are ask rules, so they prompt
    even with `--dangerously-skip-permissions` (the same program started another
    way is not matched). Other commands that write, such as `gh label create`,
    `gh repo edit` or `gh release upload`, are not listed: they prompt in the
    default mode and run without asking in the danger mode. The allowed hosts,
    such as package registries, also receive URLs the agent chooses. Do not use
    the danger mode when working from an outside contributor's issue.
- **The change itself**: an injected change can hide in the diff. Review it as
  you would an outside contribution before merging.

### Acceptance checks

`/pfb-verify` runs a change to see whether it does what was asked
(`references/acceptance-check.md` in the skill). Only a person starts it.

- **It runs the change's code on the contributor's machine**, with the rights of
  the session: its commands, its build, and what they install. For a pull
  request from outside the team, or a branch that has one, the skill says so and
  asks first, and a branch from a fork must be checked out by the user. The
  verifier also reads the code and the diff, so the skill asks for that
  separately, and does not start it without both agreements. They are for one
  commit: when the author pushes another, the skill asks again. An outsider's
  branch is not recognized when no pull request has its name and git's
  configuration does not show that it comes from a fork. The skill also refuses
  the name of a branch that a shell could run. This is an instruction, not
  enforcement: run it in the sandbox, which limits the files and hosts that code
  can reach, though not what it does to a local database.
- **It runs the commands a repository declares** in the "Acceptance checks"
  section of its `CLAUDE.md`. They are read on the default branch and run from a
  worktree of the base branch, so a pull request cannot change them for its own
  check. Review a change to that section as you would a script.
- **The verifier**, the agent that runs the checks, has no Edit or Write tool,
  but its shell can still change files. The session that started it compares the
  branch, the commit checked out and the files, untracked ones included, before
  and after, and discards the check when they differ. This does not see a change
  to an ignored file or outside the repository, nor to git's own data: its
  configuration, its hooks, the stashes and the other branches. A setting such
  as `core.hooksPath` would run code at your next git command: after checking a
  change from outside the team, look at `git config --local --list` and at
  `.git/hooks`.
- **It publishes nothing by itself**: the results stay in the session, and in
  the plugin's data folder, unless the user approves the exact text of a comment
  on the pull request. The skill pre-approves the run script, described under
  [Autonomous runs](#autonomous-runs), and nothing else.

### Autonomous runs

Started with `--auto`, `pfb-implement` and `pfb-spec-implement` work without a
person between the start and the push (`references/autonomous.md` in both
skills). `pfb-run` always does, without `--auto`. Only a command a person types
starts one: these skills set `disable-model-invocation`.

**What a run does without a person.** It labels the issue, changes code, runs
the project's commands and commits on its own branch. At the end it opens a
draft pull request, or comments on the issue with the reason it stopped. It
publishes the text of the pull request, the comment and the labels without
anyone approving them, under the contributor's name. Both texts end with the run
report, which makes public what the run cost, how long it took, how many
messages the contributor sent, and the models and versions used.

**What stands in for the confirmation.** Nobody confirms the brief. Instead, the
start gate accepts only an issue that a trusted author opened and that carries
`ai/ready`, or a specification merged into the default branch. Only people with
triage access can add a label, but a label is a person's word and not a proof:
whoever adds `ai/ready` vouches for the issue's text, its trusted comments, and
what a trusted author adds to them later, which the run reads too.

**What an agent steered by injected text could do.** The text would have to come
through a trusted account, or from the code and the tools the run uses. The
agent could then do what "Ways out" above describes, with nobody watching:
comment on any issue of the repository, create and edit issues, edit pull
requests, change labels, and publish what it can read. In a sandbox without
permission prompts, it could also run any program on the files and hosts the
profile allows.

**What still stops it:**

- the push. The shared settings ask for every `git push`, and the nono profile
  refuses all of them, so no code leaves the machine unless a person agrees;
- the draft pull request, the human review and the merge. The run never marks
  its pull request ready, approves it or merges it, and the label `ai/authored`
  tells reviewers that nobody watched it being written;
- security-sensitive files (credentials, permission rules, sandbox profiles,
  agent instructions, CI workflows, Git hooks). A change that needs one stops
  the run. Before the push, the run script checks the branch's whole diff for
  the common ones, and for every file of a Claude Code plugin: a folder with a
  plugin manifest, or one that a marketplace in the repository lists. It knows
  the others by name only, and not what else a project considers sensitive;
- the cost limit, $10 unless the command sets another. The run compares its cost
  only after each step or task, so it can pass the limit before it stops. A call
  whose price is unknown, as on a model the script does not know, leaves the
  limit compared with the other calls alone, except that the run cannot start
  with a limit when the session's latest call has none, and stops at the next
  comparison when any call of the session or of its agents has none later. The
  run goes on if the cost becomes unreadable;
- the nono profile, which autonomous mode does not widen.

**Reviewing and fixing a local branch.** `/pfb-review-local-fix` is such a run,
always, without `--auto` and only when a person types it. It runs the branch's
code and quality command, and commits fixes on the branch, but pushes nothing
and writes nothing on GitHub.

- **It refuses a branch from outside the team**: one that git's configuration or
  an open pull request ties to a fork, or whose pull request has an author who
  is not trusted, and the name of a branch that a shell could run. The user's
  own command can say that the branch is the team's. As for the acceptance
  check, an outsider's branch that nothing ties to a fork is not recognized.
- **The reviewer**, the agent that decides what gets fixed, has no Edit or Write
  tool. The session compares the branch and the files before and after it, with
  the limits described under [Acceptance checks](#acceptance-checks), and stops
  when they differ. **The implementer** can edit files and run commands, like
  the session itself. Neither is told to publish, and neither can start another
  agent.
- **Security-sensitive files**: with no push to come before, the run script
  checks what each round of fixes changed, and the run stops when it lists one.
  The fixes are committed by then, on the local branch only. The files the
  branch itself changed before the review are not a reason to stop.

**The whole chain.** `/pfb-run` goes from an issue or a merged specification to
a draft pull request through an implementation, up to three reviews with their
fixes, and an [acceptance check](#acceptance-checks). What this section says of
a run holds for all of it, with one start gate, one push, and one limit on the
decisions and on the cost.

- **It runs more without a person than the other runs**: the change's code, in
  the acceptance check, and the commands the repository declares for its own
  checks. The start gate already runs what each of these checks needs, from a
  worktree of the base. Nobody is asked first, since the change is the run's own
  and the declarations are read on the default branch.
- **A clean result is not an approval.** The agents that review and check did
  not write the change, but they can run on the same model, and miss the same
  thing. `review/agent` says that a review ran and left nothing, not that a
  person read the code.
- **It does not push a branch that still has a suspected vulnerability.** It
  names each one in the session, since the pull request says nothing of it, and
  hands the commands over: a person decides whether to run them.
- **It publishes more text without approval**: the evidence of the acceptance
  check in the pull request or in the stop comment, and the issues below. The
  agents are told to leave out secrets and local paths, and the verifier to flag
  each criterion whose evidence shows a suspected vulnerability: that one is
  only counted in the totals. It can miss one, as a reviewer can.

**Issues filed without approval.** A run that both reviews and publishes files
one issue for each older problem its reviews found, labeled `ai/authored`, never
`ai/ready`: no autonomous run works on it before a member vouches for it. Only
`pfb-run` does both: `pfb-review-local-fix` lists these problems, even when it
stops. **A suspected vulnerability is kept off GitHub**: it is told in the
session only, to be reported privately. An agent judges what is one, and is told
to say so when in doubt, but it can miss one: read the issues a run files.

The gate, the limit of three decisions, the cost limit and the stops are
instructions, like the rest of the skills: the agent can fail to follow them.
What the sandbox, the token and the permission rules refuse is enforced. Do not
start an autonomous run outside the sandbox with
`--dangerously-skip-permissions`.

These skills pre-approve one command, with `allowed-tools`: the run script of
the plugin (`scripts/pfb_run.py`), until the user's next message. It runs `git`
reads in the current repository, reads the transcripts of the run's sessions
(`~/.claude/projects/`), writes under Claude Code's data folder for the plugin
(`~/.claude/plugins/data/`), and reaches no network. From the transcripts, it
only takes times, token counts, models, versions and the number of messages. The
report shows no other text than these and the quality command, and leaves the
command out when it holds an absolute path or an address. What the script
stores, readable by the contributor only, can include details that must not be
public: do not share that folder.

### The `pfb-claude` nono profile

Version 2.0.0. It extends the `nolabs-ai/claude` pack, which already gives the
agent read and write access to the working directory, `~/.claude`, the user
caches and the login keychain (for Claude Code's own credentials), read access
to the Rust, Node.js and Python toolchains and to the Git configuration, and
denies credentials, shell history and browser data. Run
`nono profile show nono/profiles/pfb-claude.json` to see the fully resolved
policy. `scripts/test_nono_profiles.py`, run by `just ci`, fails when a change
weakens the properties below or adds a host this section does not name.

#### Network

Only these hosts are reachable, through nono's proxy; none is a wildcard:

| Hosts                                                                                                                 | Why                                                                                               |
| :-------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------ |
| `127.0.0.1`, `localhost`                                                                                              | Local services, with ports 3000 (applications) and 5432 (PostgreSQL)                              |
| `api.anthropic.com`, `downloads.claude.ai`, `mcp-proxy.anthropic.com`, `platform.claude.com`, `statsig.anthropic.com` | Claude Code itself                                                                                |
| `github.com`                                                                                                          | Reading and Git fetches only; see [GitHub](#github)                                               |
| `api.github.com`                                                                                                      | The GitHub API, used by `gh`; see [GitHub](#github)                                               |
| `codeload.github.com`, `objects.githubusercontent.com`, `release-assets.githubusercontent.com`                        | Repository archives and release downloads                                                         |
| `raw.githubusercontent.com`                                                                                           | Files of public repositories (schemas, documentation), also reachable through the two hosts above |
| `results-receiver.actions.githubusercontent.com`                                                                      | GitHub Actions logs, as read by `gh run view`                                                     |
| `crates.io`, `index.crates.io`, `static.crates.io`                                                                    | Rust crates: search and information (`cargo search`, `cargo info`), index, downloads              |
| `registry.npmjs.org`                                                                                                  | npm packages (`npx`)                                                                              |
| `pypi.org`, `files.pythonhosted.org`                                                                                  | Python packages, for tools run with `uvx`                                                         |
| `code.claude.com`, `doc.rust-lang.org`, `docs.github.com`, `docs.rs`, `hurl.dev`, `mise.jdx.dev`, `nono.sh`           | Documentation the agent reads; static sites                                                       |
| `download.geofabrik.de`, `overpass-api.de`, `overpass.kumi.systems`, `overpass.openstreetmap.fr`                      | OpenStreetMap data for the Bicycle Network Analysis                                               |

Deliberately left out: the sigstore and TUF hosts and `nodejs.org`, which only
installing tools needs (install them outside the sandbox);
`*.blob.core.windows.net`, which would match any Azure storage account,
including one an attacker owns (read Actions logs with `gh run view` instead of
the REST job-log endpoint, which redirects there); and the Docker socket, which
would give the agent everything Docker Desktop shares. Grant those for one
session only, with `nono run` flags.

#### GitHub

- **No push over HTTPS**: on `github.com`, the proxy lets through only `GET`,
  `HEAD` and the `POST` of a Git fetch (`git-upload-pack`); a push
  (`git-receive-pack`) is refused. Pushing stays with the developer, over SSH,
  which the sandbox cannot use.
- **A token for the agent**: organization members create a fine-grained personal
  access token with resource owner PeopleForBikes, limited to selected
  repositories, with read access to metadata, contents and Actions and read and
  write access to issues and pull requests. Outside contributors, who cannot use
  one, create a classic personal access token with the `public_repo` and
  `read:org` scopes only. Either is stored in the login keychain under the
  service `nono` and the account `github_agent` (see
  [The agent's GitHub token](nono/profiles/github-token.md)). The profile's
  `github_agent` credential route reads it outside the sandbox; the agent sees
  only a placeholder in `GITHUB_TOKEN`. nono adds the real token to requests to
  `api.github.com` that read (`GET`), use GraphQL (`POST /graphql`), or create
  an issue, a pull request, a comment on either, or a pull request review (which
  can approve the pull request or request changes, see "Known gaps"). Any other
  request reaches GitHub without the token and is refused as unauthenticated
  (`401`): merging, deleting, writing files or branches and changing settings
  through the REST API do not work.
- **What GitHub refuses the fine-grained token**: any write to code (creating a
  branch or a tag, committing), any merge, and any write to a repository
  PeopleForBikes does not own, through REST and GraphQL alike, even in a
  repository the contributor administers
  (`specs/0001-agent-github-identity/spike.md` §5.8 to §5.10). These limits are
  GitHub's, not the proxy's.
- **The developer's own tokens stay out**: the profile removes `GITHUB_TOKEN`,
  `GH_TOKEN`, `GH_ENTERPRISE_TOKEN` and `GITHUB_ENTERPRISE_TOKEN` from the
  sandbox's environment, and points `GH_CONFIG_DIR` at an empty directory
  (`~/.cache/nono/gh`), so `gh` never falls back to the developer's login.
  `~/.config/gh` is no longer readable.
- **Without the agent token**, the session starts, `GITHUB_TOKEN` is not set and
  `gh` is not logged in. The proxy answers the requests the route covers with
  `503 credential_unavailable` instead of sending them anonymously, so even
  public reads through `api.github.com` fail; other requests reach GitHub
  without a token (`401`).

#### Files

- **Added to the base**: read access to mise's executable, configuration and
  installed tools (the built-in `mise_manager` group), read and write access to
  `~/.local/state/mise` and `~/.npm`, and write access to `~/.cargo/git` and
  `~/.cargo/registry`.
- **Removed from the base**: VS Code's configuration and extensions (groups
  `vscode_macos` and `vscode_linux`), and the working directory's `.git/hooks`
  (denied): both run code outside the sandbox. The deny covers reads too, so Git
  finds no hooks and commits made in the sandbox skip them silently; a project
  that relies on a pre-commit hook gets its checks from its CI recipe instead.
- **Removed since version 1.0.0**: `/Library/Keychains` and `~/.docker` (the
  base's deny rules made them ineffective), `~/.config/gh`, and
  `~/Library/Caches/brokenspoke-analyzer` (already covered by the base's user
  caches).

#### Environment

- `GITHUB_TOKEN`, `GH_TOKEN`, `GH_ENTERPRISE_TOKEN` and
  `GITHUB_ENTERPRISE_TOKEN` are removed (nono sets `GITHUB_TOKEN` to its
  placeholder).
- `GH_CONFIG_DIR` is `~/.cache/nono/gh` (see [GitHub](#github)), and
  `UV_TOOL_DIR` is `~/.cache/uv/tools`, so `uvx` installs tools where the
  sandbox can write.

#### Known gaps

The team accepted these; report anything worse.

- **GraphQL**: `gh` needs `POST /graphql`, and nono cannot tell a GraphQL query
  from a mutation, so with a classic token GraphQL mutations (merging, deleting
  a branch, committing) carry the agent token, within its scopes, in every
  public repository the contributor can write, including outside PeopleForBikes.
  GitHub refuses such mutations to the fine-grained token (merging, committing
  and creating branches and tags were tested). GraphQL still lets the
  fine-grained token do more than the route's REST rules on the selected
  repositories: close issues and pull requests (observed), and edit them and
  their comments, including other people's comments where the contributor's role
  allows it (allowed by its Issues and Pull requests write permissions; not
  tested).
- **Pull request approvals**, with either token: the agent may create pull
  request reviews, through the REST route or GraphQL, and GitHub accepts an
  approval through the same request, so the agent can approve a pull request in
  the contributor's name. On a repository where one approval allows a merge, an
  agent following an injected instruction could approve a change that a human
  then merges, or that auto-merge merges. Check who approved before merging, and
  do not count an approval made from an agent session as a review.
- **The keychain**: the `nolabs-ai/claude` base gives the sandbox the login
  keychain for Claude Code's credentials, so the agent can read the agent token
  there, and any other secret stored through macOS's `security` tool. Keep
  tokens with wider scopes, such as a `repo` token used by `gh`, out of the
  login keychain. The fine-grained token's limits hold even if it is read and
  used outside the sandbox, since GitHub enforces them; the route's REST limits
  on a classic token do not, since only the proxy enforces them.
- **Files read outside the sandbox**: `.git/config` and `~/.claude` stay
  writable (git and Claude Code need them), and settings in them can run
  commands outside the sandbox later. Review unexpected changes to them.
- **Linux**: CI validates the profile on Linux (`nono profile validate`), but
  the sandbox it describes is only verified on macOS.

## Supported versions

Only the latest release is supported. Update the plugin with
`claude plugin update pfb-sdld@pfb-plugins`. For the nono profile,
[update your clone](CONTRIBUTING.md#updating-your-clone) of this repository
first, then run `just install-nono-profiles force`: an old clone would reinstall
old sandbox grants.
