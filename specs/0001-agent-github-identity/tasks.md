# Implementation Plan: A fine-grained GitHub token for agents

## Overview

Documentation only, in the order a contributor reads it: the README's token
section first (it defines the token the other files refer to), then the lines
for projects' `CLAUDE.md` / `AGENTS.md`, then `SECURITY.md`, which describes the
same token from the security side, and the changelog last. A checkpoint ends
each file group. Nothing under `nono/`, `scripts/`, `plugins/` or
`.claude-plugin/` changes (design, P1).

Source for every statement about the Member_Token:
`specs/0001-agent-github-identity/spike.md` §4.1 (permissions) and §5.8 to §5.10
(results).

## Tasks

- [x] 1. Rewrite the token section of `README.md`
  - [x] 1.1 Keep the heading `### The agent's GitHub token`, its opening
        paragraph and its paragraph on a missing token (`README.md:285-290`,
        `README.md:310-313`), the latter moved to just after the opening
        paragraph (`findings.md` 1.3); replace the numbered steps
        (`README.md:292-308`) with the subsections of 1.2 to 1.6.
    - _Requirements: 1.1, 2.2_
  - [x] 1.2 Add `#### Organization members: a fine-grained token`: the GitHub
        path to create it; resource owner PeopleForBikes; expiry 90 days; "Only
        select repositories" with the public repositories the contributor works
        on; the permissions table (Metadata read, Contents read, Issues and Pull
        requests read and write, Actions read) and "no organization or account
        permission"; the approval request, and that a pending token only reads
        public resources; the check of the token's page after approval (it must
        show read and write access to issues and pull requests; do not quote
        GitHub's wording, `findings.md` 1.1); that adding a repository or
        changing a permission needs a new approval, with the approved
        permissions applying until then; the existing
        `security add-generic-password -s nono -a github_agent -w` command and
        the profile installation.
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7_
  - [x] 1.3 In the same subsection, one paragraph on what GitHub refuses the
        token, through REST and GraphQL, even for a repository administrator:
        creating a branch or a tag, committing, merging, writing to another
        owner's repositories; link to `SECURITY.md`.
    - _Requirements: 1.8_
  - [x] 1.4 Add `#### Outside contributors: a classic token`: members only for
        the fine-grained token; the current classic steps (`public_repo` and
        `read:org`, 90 days, the same `security` command); a link to
        `SECURITY.md#known-gaps`.
    - _Requirements: 2.1, 2.2, 2.3_
  - [x] 1.5 Add `#### Switching from a classic token`: create the fine-grained
        token and wait for the approval; replace the item with
        `security add-generic-password -U -s nono -a github_agent -w`; start a
        new session, and check that `gh` works there and that the token's page
        shows read and write access to issues and pull requests (member step 5);
        then revoke the classic token; the profile and its installation do not
        change.
    - _Requirements: 1.7, 3.1, 3.2, 3.3_
  - [x] 1.6 Add `#### Rotating the token`: the existing rotation sentence, for
        both tokens, noting that a new fine-grained token needs a new approval.
    - _Requirements: 1.6, 1.7_

- [x] 2. Extend the lines for projects in `README.md` ("Adopting the skills in a
      project", `README.md:182-191`)
  - [x] 2.1 Change "add two lines" to wording that fits four lines; keep the two
        existing bullets as they are.
    - _Requirements: 5.2_
  - [x] 2.2 Add the refusal line: on
        `Resource not accessible by personal access token` (HTTP `403`, or a
        `FORBIDDEN` GraphQL error), stop and tell the contributor which action
        was refused; do not retry it with another token, command or host.
    - _Requirements: 5.1_
  - [x] 2.3 Add the dependency line: do not submit; check the dependency's
        existing issues for a duplicate; write the issue text, and a patch if
        there is one, to the session's scratch directory (or a temporary
        directory when the agent has none); make the patch with
        `git format-patch` from a clone in that directory and state which tests
        ran; give the contributor the full paths.
    - _Requirements: 6.1, 6.2, 6.3, 6.4_

- [x] 3. Checkpoint - README
  - Run `just fmt-md`, then `just ci`.
  - Check that `#the-agents-github-token` still resolves from `README.md:49`,
    the lines of task 2 and `SECURITY.md:100`.

- [x] 4. Update `SECURITY.md`
  - [x] 4.1 In "#### GitHub", bullet "A token for the agent"
        (`SECURITY.md:97-108`): organization members create the fine-grained
        token (owner PeopleForBikes, selected repositories, the five
        permissions), outside contributors the classic one, both in the keychain
        item `nono` / `github_agent`. Keep the description of the route, its
        rules and the `401` for other requests unchanged.
    - _Requirements: 4.1, 4.6_
  - [x] 4.2 In a new bullet after it, "What GitHub refuses the fine-grained
        token" (a separate bullet, so that GitHub's limits are not read as the
        proxy's), add: writes to code (branches, tags, commits), merges and
        writes outside PeopleForBikes, through REST and GraphQL.
    - _Requirements: 4.2_
  - [x] 4.3 In "#### Known gaps" (`SECURITY.md:145-168`): make the GraphQL gap a
        gap of the classic token, stating that GitHub refuses those mutations to
        the fine-grained token, and add what GraphQL still allows the
        fine-grained token beyond the route's REST rules on the selected
        repositories: closing issues and pull requests (observed) and editing
        them and comments, other people's included where the contributor's role
        allows it (not tested); keep the pull request approval gap and make it
        explicit for both tokens and for GraphQL; keep the keychain gap and add
        that the fine-grained token's limits are GitHub's, so they hold wherever
        the token is used.
    - _Requirements: 4.3, 4.4, 4.5_

- [x] 5. Record the change in `CHANGELOG.md`
  - Under `## [Unreleased]`, `### Changed`: members use a fine-grained token
    owned by PeopleForBikes (permissions, owner approval); outside contributors
    keep the classic token; two new lines for projects' `CLAUDE.md` /
    `AGENTS.md` (a refused request, issues in dependencies); the profile does
    not change; spike in `specs/0001-agent-github-identity/`.
  - _Requirements: 7.1_

- [x] 6. Checkpoint - Final
  - Run `just fmt-md`, then `just ci`; both must pass.
  - P1: `git diff --exit-code main -- nono/ scripts/ plugins/ .claude-plugin/`
    prints nothing.
  - P2: the permissions named in `README.md` and `SECURITY.md` are the five of
    `spike.md` §4.1, and no other.
  - P3: every statement on what the fine-grained token can or cannot do matches
    `spike.md` §5.8 to §5.10 or GitHub documentation the spike cites.
  - P4: `grep -n 'agents-github-token\|known-gaps' README.md SECURITY.md`, and
    each anchor matches an existing heading.
  - Record anything non-obvious in `findings.md`.

## Notes

- `SECURITY.md` is security-sensitive (`CLAUDE.md`, "Security"): say what the
  token cannot do only as observed in the spike, and do not describe a gap as
  closed for the classic token.
- `specs/0000-nono-profile-review/` describes the classic token as the decision
  of its time: leave it as written.
- Line numbers are those of commit `85cb7a9`; re-locate the sections by heading
  if they moved.
- Do not bump the plugin or profile version: no file they ship changes.
