# Design Document: A fine-grained GitHub token for agents

## Overview

A documentation change. The `github_agent` route of
`nono/profiles/pfb-claude.json` already reads whatever token the Agent_Item
holds and adds it to the requests its rules allow; the spike showed that a
Member_Token in that item works with the profile unchanged (`spike.md` §5.9,
§5.10). What changes is which token contributors create, and what the
documentation says the agent can do with it.

Three files change: `README.md` (the token section and the Recommended_Lines),
`SECURITY.md` (the GitHub section and the known gaps), and `CHANGELOG.md`. Every
statement about the Member_Token's behavior comes from the spike's live
sessions; nothing is claimed that was not observed or is not GitHub's documented
behavior cited there.

No file of the plugin changes, so `plugins/pfb-sdld/.claude-plugin/plugin.json`
and `.claude-plugin/marketplace.json` keep their version. The profile keeps
version 2.0.0 and `scripts/test_nono_profiles.py` stays as it is.

## Architecture

Unchanged; the token in the keychain is the only moving part:

```mermaid
flowchart LR
    contributor["Contributor"] -- "creates" --> token["Fine-grained token"]
    owner["Organization owner"] -- "approves" --> token
    contributor -- "security -U" --> item[("Keychain: nono/github_agent")]
    item --> route["Route github_agent (unchanged)"]
    agent["Agent in the sandbox"] -- "placeholder" --> route
    route -- "allowed calls, real token" --> api["api.github.com"]
    api -- "enforces the token's permissions" --> api
```

For outside contributors the same item holds a Classic_Token, as today.

## Components and Interfaces

### 1. `README.md`, section "The agent's GitHub token" (`README.md:285-313`)

The heading stays, so the links `#the-agents-github-token` (`README.md:49`,
`README.md:190`, `SECURITY.md:100`) keep working. The opening paragraph
(`README.md:287-290`) and the paragraph on a missing token (`README.md:310-313`)
stay; the latter moves to just after the opening paragraph, since it applies to
both tokens and would otherwise sit under "Rotating the token" (`findings.md`
1.3). The numbered steps (`README.md:292-308`) are replaced by four subsections:

**`#### Organization members: a fine-grained token`** (Requirement 1)

1. On GitHub: _Settings → Developer settings → Personal access tokens →
   Fine-grained tokens → Generate new token_.
2. Resource owner **PeopleForBikes**; expiry **90 days**; repository access
   **Only select repositories**, listing the public repositories you work on.
3. Repository permissions, and only these:

   | Permission    | Access         |
   | ------------- | -------------- |
   | Metadata      | Read (forced)  |
   | Contents      | Read           |
   | Issues        | Read and write |
   | Pull requests | Read and write |
   | Actions       | Read           |

   No organization or account permission.

4. Request the approval and wait for an organization owner. Until then the token
   only reads public resources.
5. After approval, open the token's page: it shows the permissions in force, and
   must show read and write access to issues and pull requests (GitHub's wording
   for that case was never seen, so it is not quoted; `findings.md` 1.1). Adding
   a repository or changing a permission later needs a new approval; GitHub
   keeps applying the approved permissions until then.
6. Store the token (the command prompts for it), install the profile, restart
   sessions: the existing commands.

Then one paragraph on what GitHub refuses this token, as observed: creating a
branch or a tag, committing, merging, and writing to repositories of another
owner, through REST and GraphQL alike, even for a repository administrator
(Requirement 1.8). It links to `SECURITY.md`.

**`#### Outside contributors: a classic token`** (Requirement 2)

Fine-grained tokens owned by PeopleForBikes are for members; outside
contributors create the Classic_Token instead, with the current steps (scopes
`public_repo` and `read:org`, an expiry of 90 days, the same `security`
command), and read its gaps in `SECURITY.md` (`SECURITY.md#known-gaps`).

**`#### Switching from a classic token`** (Requirement 3)

Create the Member_Token and wait for its approval; replace the item's value with
`security add-generic-password -U -s nono -a github_agent -w`; start a new
session, and check both that `gh` works there and that the token's page shows
read and write access to issues and pull requests (member step 5), since
`gh issue list` also works with a pending or read-only token (`spike.md` §5.7,
§5.9); then revoke the Classic_Token on GitHub. The profile and its installation
do not change.

**`#### Rotating the token`**

The existing rotation sentence (`README.md:306-308`), for both tokens, noting
that a new Member_Token needs a new approval.

### 2. `README.md`, Recommended_Lines (`README.md:182-191`)

"add two lines" becomes "add these lines"; the two existing bullets stay
(Requirement 5.2) and two are added:

- when GitHub answers `Resource not accessible by personal access token` (HTTP
  `403`, or a `FORBIDDEN` GraphQL error), stop and tell the contributor which
  action was refused; do not retry it with another token, command or host
  (Requirement 5.1);
- for an issue found in a dependency, do not submit anything: check the
  dependency's existing issues for a duplicate, write the issue text, and a
  patch if there is one, to the session's scratch directory (or a temporary
  directory when the agent has none), make the patch with `git format-patch`
  from a clone in that directory, state which tests ran, and give the
  contributor the full paths (Requirement 6).

### 3. `SECURITY.md`

- **"#### GitHub", bullet "A token for the agent"** (`SECURITY.md:97-108`):
  organization members create a Member_Token (owner PeopleForBikes, selected
  repositories, the five permissions), outside contributors a Classic_Token;
  both in the Agent_Item (Requirement 4.1). The description of the route, its
  rules and the `401` for other requests stays as it is (Requirement 4.6). A new
  bullet after it, "What GitHub refuses the fine-grained token", states what
  GitHub refuses the Member_Token, kept apart so that GitHub's limits are not
  read as the proxy's (Requirement 4.2).
- **"#### Known gaps"** (`SECURITY.md:145-168`):
  - **GraphQL**: becomes a gap of the Classic_Token: "with a classic token,
    GraphQL mutations … carry the agent token, within its scopes; GitHub refuses
    them to a fine-grained token without Contents write"; and, for the
    Member_Token, what GraphQL still allows beyond the route's REST rules on the
    selected repositories: closing issues and pull requests (observed) and
    editing them and comments (not tested) (Requirement 4.3).
  - **Pull request approvals**: stays, made explicit for both tokens and for
    GraphQL (Requirement 4.4).
  - **The keychain**: stays, with one sentence: the Member_Token's limits are
    GitHub's, so they hold wherever the token is used (Requirement 4.5).
- The bullet in "What the shared configuration grants" and the network table do
  not change.

### 4. `CHANGELOG.md`

Under `## [Unreleased]`, `### Changed`, one entry (Requirement 7.1): members use
a fine-grained token owned by PeopleForBikes (permissions, approval), outside
contributors keep the classic one, two new lines for projects' `CLAUDE.md` /
`AGENTS.md`, profile unchanged; spike in `specs/0001-agent-github-identity/`.

## Data Models

- **Agent_Item**: unchanged; generic password, service `nono`, account
  `github_agent`, value a Member_Token or a Classic_Token.
- **Member_Token**: fine-grained personal access token; resource owner
  PeopleForBikes; selected public repositories; Metadata read, Contents read,
  Issues read and write, Pull requests read and write, Actions read; 90 days.

## Correctness Properties

1. **P1, profile untouched**: `nono/profiles/pfb-claude.json` and
   `scripts/test_nono_profiles.py` are byte-identical before and after.
2. **P2, one permission list**: the permissions named in `README.md` and
   `SECURITY.md` are the same five, and are those tested in the spike (§4.1).
3. **P3, observed claims only**: every statement on what the Member_Token can or
   cannot do matches a result of `spike.md` §5.8 to §5.10, or GitHub
   documentation cited in the spike.
4. **P4, links**: every link to `#the-agents-github-token` and to
   `SECURITY.md#known-gaps` resolves to an existing heading.

## Error Handling

What the documentation tells the contributor and the agent for each failure:

| Situation                                      | What happens                                        | Documented in                                            |
| ---------------------------------------------- | --------------------------------------------------- | -------------------------------------------------------- |
| Token pending approval                         | Writes refused, public reads work                   | README, member steps 4 and 5                             |
| Permissions changed, change not yet approved   | The approved permissions apply                      | README, member step 5                                    |
| An action the token's permissions do not allow | Refusal; the agent stops and says what was refused  | Recommended_Lines (new)                                  |
| No token in the item                           | `gh` not logged in, `503 credential_unavailable`    | README, paragraph after the opening one; line (existing) |
| An issue in a dependency                       | Report prepared in the scratch directory, not filed | Recommended_Lines (new)                                  |

## Integration

- The `SECURITY.md` hosts table is untouched, so `test_hosts_documented`
  (`scripts/test_nono_profiles.py:216`) is unaffected.
- Projects that copied the Recommended_Lines get the two new ones only when they
  update their `CLAUDE.md` / `AGENTS.md`; nothing syncs them (the settings sync
  covers `claude/settings/base.json` only).
- `specs/0000-nono-profile-review/` describes the Classic_Token as the decision
  of its time; it stays as written.

## Testing Strategy

- `just ci`: Markdown lint after `just fmt-md`, profile validation, and the unit
  tests, including `scripts/test_nono_profiles.py` unchanged (P1).
- P1: `git diff --exit-code main -- nono/ scripts/` is empty.
- P2 and P3: a review of the three files against `spike.md` §4.1 and §5.8 to
  §5.10, recorded in `findings.md`.
- P4: `grep` for the two anchors and the headings they point to.
- No live session: the spike's sessions are the evidence, and the change adds no
  behavior.

## Deployment Considerations

- Each organization member creates a Member_Token, requests the approval,
  replaces the Agent_Item's value, starts a new session, then revokes the
  Classic_Token. No reinstallation of the profile.
- Organization owners approve each token, and each later change of its
  repositories or permissions.
- Outside contributors change nothing.

## Dependencies

- GitHub fine-grained personal access tokens, with owner approval enabled in the
  organization (observed in the spike).
- No new library, tool or host.
