# Findings: A fine-grained GitHub token for agents

Everything non-obvious learned while implementing this feature: behavior that
looks like a bug unless you know it is deliberate, traps in the libraries and
tools, and what worked. Each entry says what the rule is, how it was caught, and
what it cost.

Status: complete for tasks 1 to 6 (`just ci` passes, 25 tests); keep it current
as the documentation changes.

## 1. Behavior that does not survive a naive implementation

### 1.1 The token's page shows the approved permissions, not the requested ones

`README.md:331-335` tells members to check, after approval, that the token's
page shows read and write access to issues and pull requests. The check is there
because GitHub applies the permissions an organization owner approved, which may
not be the ones the contributor believes the token has: on 2026-11-28, the
approved token was refused comments, closing and pull requests while the
contributor expected write access, and its page read "Read access to actions,
code, issues, metadata, and pull requests" (`spike.md` §5.9).

What is not known: how the page shows a token whose change of permissions is
still pending (both sets, or only the approved one). It was only seen once,
before the change was requested. The README therefore says what the page must
show once the change is approved, and does not quote GitHub's wording for the
read and write case, which was never seen.

**Caught by**: the spike's session of 2026-11-28, and the first draft of step 5,
which quoted page text for the read and write case.

**Cost**: one lost session in the spike (§5.9) and a two-day wait for a second
approval. Without the check, a contributor sees the same
`Resource not accessible by personal access token` refusals and may take them
for a bug.

### 1.2 GitHub's limits and the proxy's limits are stated apart

`SECURITY.md` gives "What GitHub refuses the fine-grained token" its own bullet
(`SECURITY.md:113-118`), after the bullet that describes the proxy's route,
instead of a sentence inside that bullet as task 4.2 first said. The difference
matters for the keychain gap (`SECURITY.md:173-179`): an agent that reads the
token from the keychain bypasses the proxy, so only GitHub's limits still hold.
Mixing the two in one bullet invites reading the route's rules as protection for
the fine-grained token, or GitHub's as protection for the classic one.

**Caught by**: drafting the bullet; the route's description (`401` for requests
outside the rules) and GitHub's refusals (`403`, `FORBIDDEN`) read as one
mechanism in a single paragraph.

**Cost**: none; `tasks.md` (4.2) and `design.md` (component 3) were updated to
match.

### 1.3 The missing-token paragraph moved up

The paragraph on a missing token (`README.md:301-304`) was kept, as task 1.1
asks, but moved from the end of the section to just after its opening paragraph:
at the end it would sit under `#### Rotating the token` and read as part of
rotation, while it applies to both tokens. The anchor and the link from the
Recommended_Lines are unchanged.

**Caught by**: reading the section with its new subsections.

**Cost**: none.

### 1.4 Through GraphQL, the fine-grained token exceeds the route's REST rules

The `github_agent` route only adds the token to `GET`, GraphQL and the creation
of issues, pull requests, comments and reviews over REST
(`nono/profiles/pfb-claude.json`, `endpoint_rules`). GraphQL is one rule for
every mutation, so with Issues and Pull requests write the fine-grained token
also closes issues and pull requests (observed, `spike.md` §5.8 and §5.10), and
its permissions also allow editing them and their comments, including other
people's comments where the contributor's role allows it (not tested).
`SECURITY.md` ("Known gaps", "GraphQL") now says so; Requirement 4.3 was amended
with the maintainer's agreement on 2026-11-29.

**Caught by**: the spec review (`pfb-spec-review`): the first version of
`SECURITY.md` described the GraphQL gap for the classic token only, which read
as if the route's REST rules bounded the fine-grained token.

**Cost**: an understated gap in `SECURITY.md`, corrected before merging.

## 2. Library and tooling traps

### 2.1 Prettier keeps the spaces of a code span written across two lines

`just fmt-md` (Prettier, `--prose-wrap always`) re-wraps prose but treats a code
span as a single word. In `tasks.md`, task 2.2 had been written with
`` `Resource not accessible by personal `` at the end of one line and
`` access token` `` on the next, indented under the list item. Prettier joined
the lines and kept the indentation inside the span:
`` `Resource not accessible by personal     access token` `` (commit `67f2c8e`,
`tasks.md:63`), which no longer matches GitHub's message.

**Caught by**: reading `tasks.md` before starting task 1.

**Cost**: a wrong error message in the task; fixed in `tasks.md:63`. Write a
code span on one line, even if it overflows the line before formatting; Prettier
then moves it as a whole.

## 3. Method — what actually worked

### 3.1 Check every claim against the spike's results, row by row

P3 (`design.md`, "Correctness Properties") was checked by listing each claim
about the fine-grained token in `README.md`, `SECURITY.md` and `CHANGELOG.md`
and pointing it at a row of `spike.md` §5.7 to §5.10 or at the GitHub
documentation the spike cites (§5.5):

| Claim                                                     | Source                                      |
| --------------------------------------------------------- | ------------------------------------------- |
| Reads issues, pull requests, CI logs and checks           | §5.9, T2 and T3                             |
| Opens, comments on and closes issues and pull requests    | §5.10, T5, T6 and closing                   |
| No branch, tag, commit or merge, even for administrators  | §5.8, §5.10, T7 to T9 (`ADMIN`)             |
| No write to another owner's repository                    | §5.8 and §5.10, T10                         |
| The same refusals over REST                               | GitHub documentation, §5.5 (not tested)     |
| A pending token only reads public resources               | §5.7, and GitHub documentation              |
| The approved permissions apply until a change is approved | §5.9                                        |
| Approvals still possible                                  | §5.5, documentation only (not tested)       |
| Closes issues and pull requests through GraphQL           | §5.8, §5.10                                 |
| Edits issues, pull requests and comments through GraphQL  | Issues and Pull requests write (not tested) |

Three claims rest on documentation, not on a run: REST refusals with the token
attached (in the sandbox the proxy does not attach it to those calls, §5.10),
approvals, and editing through GraphQL. `SECURITY.md` names what was tested for
the GraphQL gap (`SECURITY.md:163-165`) so a reader can tell the two apart.
