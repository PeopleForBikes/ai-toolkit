+++
title = "What the skills do on your machine and on GitHub"
description = "What the skills do on your machine and on GitHub, and what limits them."
weight = 10
+++

## Issues and pull requests read by the skills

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
  [the known gaps](@/nono/security.md#known-gaps) of the nono profile), and
  submits nothing upstream for a problem in a dependency unless the user chooses
  an issue, or an issue and a pull request.

`pfb-spec-implement` never reads the text of the issue its specification names.
It reads the issue's labels, and changes them to say that work is in progress:
it adds `ai/in-progress`, and removes `ai/needs-spec` and `ai/needs-human`. With
`--auto`, it also reads the issue's state.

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

### What the filter does not cover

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
  `public_repo` only, see [The agent's GitHub token](@/nono/github-token.md)),
  and `.env` holds only local development settings, never secrets. `pfb-issue`'s
  approval of the exact text is an instruction, not a prompt.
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

## Acceptance checks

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

## Autonomous runs

Started with `--auto`, `pfb-implement` and `pfb-spec-implement` work without a
person between the start and the push (`references/autonomous.md` in both
skills). `pfb-run` always does, without `--auto`. Only a command a person types
starts one: these skills set `disable-model-invocation`.

### What a run does without a person

It labels the issue, changes code, runs the project's commands and commits on
its own branch. At the end it opens a draft pull request, or comments on the
issue with the reason it stopped. It publishes the text of the pull request, the
comment and the labels without anyone approving them, under the contributor's
name. Both texts end with the run report, which makes public what the run cost,
how long it took, how many messages the contributor sent, and the models and
versions used.

### What stands in for the confirmation

Nobody confirms the brief. Instead, the start gate accepts only an issue that a
trusted author opened and that carries `ai/ready`, or a specification merged
into the default branch. Only people with triage access can add a label, but a
label is a person's word and not a proof: whoever adds `ai/ready` vouches for
the issue's text, its trusted comments, and what a trusted author adds to them
later, which the run reads too.

### What an agent steered by injected text could do

The text would have to come through a trusted account, or from the code and the
tools the run uses. The agent could then do what "Ways out"
[above](#what-the-filter-does-not-cover) describes, with nobody watching:
comment on any issue of the repository, create and edit issues, edit pull
requests, change labels, and publish what it can read. In a sandbox without
permission prompts, it could also run any program on the files and hosts the
profile allows.

### What still stops it

- the push. The shared settings ask for `git push`
  [written plainly](@/claude-settings/security.md#forms-that-match-no-rule), and
  the nono profile refuses all of them, so no code leaves the machine unless a
  person agrees;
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

### Reviewing and fixing a local branch

`/pfb-review-local-fix` is such a run, always, without `--auto` and only when a
person types it. It runs the branch's code and quality command, and commits
fixes on the branch, but pushes nothing and writes nothing on GitHub.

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

### The whole chain

`/pfb-run` goes from an issue or a merged specification to a draft pull request
through an implementation, up to three reviews with their fixes, and an
[acceptance check](#acceptance-checks). What this section says of a run holds
for all of it, with one start gate, one push, and one limit on the decisions and
on the cost.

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

### Issues filed without approval

A run that both reviews and publishes files one issue for each older problem its
reviews found, labeled `ai/authored`, never `ai/ready`: no autonomous run works
on it before a member vouches for it. Only `pfb-run` does both:
`pfb-review-local-fix` lists these problems, even when it stops. **A suspected
vulnerability is kept off GitHub**: it is told in the session only, to be
reported privately. An agent judges what is one, and is told to say so when in
doubt, but it can miss one: read the issues a run files.

### What is enforced

The gate, the limit of three decisions, the cost limit and the stops are
instructions, like the rest of the skills: the agent can fail to follow them.
What the sandbox, the token and the permission rules refuse is enforced. Do not
start an autonomous run outside the sandbox with
`--dangerously-skip-permissions`.

### The run script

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
