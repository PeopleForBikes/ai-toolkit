# Requirements Document: A fine-grained GitHub token for agents

## Introduction

Agents running in the `pfb-claude` nono sandbox use a GitHub token of the
contributor's account, injected by the profile's `github_agent` route. Today the
README asks for a classic token (`public_repo`, `read:org`), whose reach GitHub
does not limit to PeopleForBikes: through GraphQL it can write code and merge
wherever the contributor can, including in other organizations' repositories,
which matters for contributors who are contractors elsewhere.

The spike `specs/0001-agent-github-identity/spike.md` concluded Conditional Go
for replacing it, for organization members, with a fine-grained token owned by
PeopleForBikes: on ai-toolkit, the agent read pull requests, issues, CI logs and
checks, opened, commented on and closed issues and pull requests, and GitHub
refused it every branch, tag, commit and merge and every write outside the
organization (§5.8 to §5.10). The profile does not change.

This feature documents that token, keeps the classic one for outside
contributors, updates the security documentation, and adds the agent
instructions that go with it.

**In scope**:

- `README.md`: the member token, the outside contributor's token, switching from
  the classic token, and the lines recommended for each project's `CLAUDE.md` /
  `AGENTS.md` (a refused request, issues in dependencies).
- `SECURITY.md`: the agent's token and the known gaps.
- `CHANGELOG.md`: the change, under `Unreleased`.

**Out of scope**:

- Any change to `nono/profiles/pfb-claude.json` or its tests: the route, its
  rules (including `POST /repos/*/*/pulls/*/reviews`, kept), the keychain item
  and the profile version stay as they are.
- Letting agents push (No-Go, spike §6), the keychain grant
  (`specs/0002-keychain-grant-yanked`), branch and tag protections on GitHub,
  and a skill for issues in dependencies.
- Creating, approving or revoking tokens: contributors and organization owners
  do that on GitHub.
- A plugin version bump: no file the plugin ships changes.

## Glossary

- **Member_Token**: a fine-grained personal access token with resource owner
  PeopleForBikes, created by an organization member for their agent.
- **Classic_Token**: a classic personal access token with the `public_repo` and
  `read:org` scopes, the agent's token before this feature.
- **Agent_Item**: the keychain item nono reads for the `github_agent` route:
  service `nono`, account `github_agent`.
- **Owner_Approval**: an organization owner's approval of a Member_Token, or of
  a change to its repositories or permissions. Until it is given, GitHub applies
  the permissions approved before, or only reads public resources for a new
  token.
- **Refusal**: GitHub's answer to a request the token's permissions do not
  allow: `Resource not accessible by personal access token`, with HTTP `403`
  over REST or a `FORBIDDEN` error over GraphQL.
- **Recommended_Lines**: the lines the README asks projects to copy into their
  `CLAUDE.md` / `AGENTS.md` when agents run in the nono profile.
- **Dependency_Report**: an issue, and optionally a tested patch, for a project
  PeopleForBikes depends on.

## Requirements

### Requirement 1: The member token

**User Story:** As an organization member, I want step-by-step instructions for
my agent's token, so that the agent can work on PeopleForBikes repositories
without being able to write code, merge or reach other organizations.

#### Acceptance Criteria

1. The README SHALL describe the Member_Token as the token for organization
   members: fine-grained, resource owner PeopleForBikes, repository access "Only
   select repositories", listing the public repositories the contributor works
   on.
2. The README SHALL list its repository permissions, and only these: Metadata
   read, Contents read, Issues read and write, Pull requests read and write,
   Actions read; and no organization or account permission.
3. The README SHALL recommend an expiry of 90 days.
4. The README SHALL state that the token needs an Owner_Approval, and that until
   it is given the token only reads public resources.
5. The README SHALL tell the contributor to check, after approval, that the
   token's page on GitHub shows read and write access to issues and pull
   requests, since it shows the permissions in force.
6. The README SHALL state that adding a repository or changing a permission
   later needs a new Owner_Approval, and that GitHub applies the permissions
   approved before until then.
7. The README SHALL give the command that stores the token in the Agent_Item
   with a prompt for its value, and the command that replaces it (`-U`).
8. The README SHALL state what the Member_Token cannot do, as observed in the
   spike: create branches or tags, commit, merge, or write to repositories of
   another owner, through REST or GraphQL.

### Requirement 2: The outside contributor's token

**User Story:** As an outside contributor, I want to know which token my agent
can use, so that I can still work with the profile although I am not an
organization member.

#### Acceptance Criteria

1. The README SHALL state that outside contributors cannot use a Member_Token
   and use a Classic_Token instead.
2. The README SHALL keep the Classic_Token steps (scopes, expiry, the commands
   for the Agent_Item).
3. The README SHALL point outside contributors to the Classic_Token's gaps in
   `SECURITY.md`.

### Requirement 3: Switching from the classic token

**User Story:** As a member who already uses a Classic_Token, I want to know how
to switch, so that I am not left without a working agent or with two tokens.

#### Acceptance Criteria

1. The README SHALL describe the switch: create the Member_Token, wait for the
   Owner_Approval, replace the Agent_Item's value, start a new session.
2. The README SHALL tell the contributor to revoke the Classic_Token once a
   session works with the Member_Token.
3. The README SHALL state that the profile and its installation do not change
   for the switch.

### Requirement 4: Security documentation

**User Story:** As a contributor reviewing what I opt into, I want `SECURITY.md`
to describe the agent's token accurately, so that I know what an agent can do
with it.

#### Acceptance Criteria

1. `SECURITY.md` SHALL describe the Member_Token for organization members and
   the Classic_Token for outside contributors, both stored in the Agent_Item.
2. `SECURITY.md` SHALL state that GitHub refuses the Member_Token any write to
   code (branches, tags, commits), any merge and any write outside
   PeopleForBikes, through REST and GraphQL alike.
3. `SECURITY.md` SHALL keep the GraphQL gap as a known gap of the Classic_Token,
   and SHALL state that, through GraphQL, the Member_Token can also act on
   issues and pull requests beyond the `github_agent` route's REST rules, in the
   selected repositories: close them (observed in the spike) and edit them, and
   edit comments, including other people's where the contributor's role allows
   it (Issues and Pull requests write; not tested).
4. `SECURITY.md` SHALL keep the pull request approval gap for both tokens.
5. `SECURITY.md` SHALL keep the keychain gap, and state that GitHub's limits on
   the Member_Token apply wherever the token is used.
6. `SECURITY.md` SHALL keep describing the `github_agent` route's rules as they
   are.

### Requirement 5: A refused request

**User Story:** As a contributor, I want the agent to stop when GitHub refuses
its token, so that it does not look for another way to authenticate.

#### Acceptance Criteria

1. The Recommended_Lines SHALL tell the agent that, WHEN GitHub answers with a
   Refusal, it stops and tells the contributor which action was refused, instead
   of retrying with another token, another command or another host.
2. The Recommended_Lines SHALL keep the existing lines on CI logs and on a
   missing token.

### Requirement 6: Issues in dependencies

**User Story:** As a contributor who finds a bug in a dependency through the
agent, I want the agent to prepare the report, so that I can submit it after
reading it.

#### Acceptance Criteria

1. The Recommended_Lines SHALL tell the agent that, WHEN it finds an issue in a
   dependency, it prepares a Dependency_Report and does not submit it.
2. The Recommended_Lines SHALL tell the agent to check the dependency's existing
   issues for a duplicate first.
3. The Recommended_Lines SHALL tell the agent to write the issue text, and a
   patch if it has one, to its session's scratch directory, and to give the
   contributor the full paths.
4. WHERE the report includes a patch, the Recommended_Lines SHALL tell the agent
   to make it with `git format-patch` from a clone in the scratch directory, and
   to state which tests it ran.

### Requirement 7: Changelog

**User Story:** As a user of the toolkit, I want the change in the changelog, so
that I know I should switch tokens.

#### Acceptance Criteria

1. `CHANGELOG.md` SHALL record the change under `Unreleased`: the Member_Token
   for members, the Classic_Token kept for outside contributors, the new
   Recommended_Lines, and that the profile does not change.
