+++
title = "The agent's GitHub token"
description = "How to create, install and rotate the token the agent uses."
weight = 1
+++

The agent uses its own GitHub token, never yours. nono reads it from your login
keychain, outside the sandbox, and adds it only to the GitHub API requests the
profile allows: reading, GraphQL, and creating issues, pull requests, comments
and reviews. Inside the sandbox, `GITHUB_TOKEN` holds a placeholder.

Without the token, sessions still start, but `gh` is not logged in inside the
sandbox: GitHub commands fail until the token exists. The line recommended in
[Adopting the skills in a project](@/pfb-sdld/adopting.md) makes the agent stop
and ask you when that happens.

The setup is only verified on macOS: the commands below that store the token use
`security`, the command-line tool of the macOS keychain.

Which token to create depends on whether you are a member of the PeopleForBikes
organization on GitHub.

## Organization members: a fine-grained token

1. On GitHub, open _Settings → Developer settings → Personal access tokens →
   Fine-grained tokens_ and select _Generate new token_.
2. Choose **PeopleForBikes** as the resource owner, an expiry of **90 days**,
   and, under repository access, **Only select repositories**: the public
   repositories you work on.
3. Give it these repository permissions, and no others:

   | Permission    | Access         |
   | ------------- | -------------- |
   | Metadata      | Read (forced)  |
   | Contents      | Read           |
   | Issues        | Read and write |
   | Pull requests | Read and write |
   | Actions       | Read           |

   Leave every organization and account permission at _No access_.

4. Generate it and request the organization's approval. An organization owner
   reviews the request; until it is approved, the token only reads public
   resources.
5. Once it is approved, open the token's page on GitHub: it shows the
   permissions in force, and must show read and write access to issues and pull
   requests. Adding a repository or changing a permission later needs a new
   approval, and GitHub keeps applying the permissions approved before until
   then.
6. Store it in the keychain; the command prompts for the token, so it stays out
   of your shell history:

   ```console
   security add-generic-password -s nono -a github_agent -w
   ```

7. Install the profile and restart running sessions. When updating,
   [update your clone](https://github.com/PeopleForBikes/ai-toolkit/blob/main/CONTRIBUTING.md#updating-your-clone)
   of this repository first, then run `just install-nono-profiles force`.

GitHub itself limits what this token does, through the REST API and GraphQL
alike: the agent reads code, issues, pull requests and CI logs, and opens,
comments on and closes issues and pull requests, but cannot create a branch or a
tag, commit or merge, even in a repository you administer, nor write to a
repository PeopleForBikes does not own. See
[what the profile grants](@/nono/security.md#github).

## Outside contributors: a classic token

Fine-grained tokens owned by PeopleForBikes are only available to organization
members. Outside contributors create a classic token instead:

1. Create a classic personal access token (GitHub → Settings → Developer
   settings → Personal access tokens → Tokens (classic)) with only the
   `public_repo` and `read:org` scopes, and an expiry (90 days is a good
   default).
2. Store it in the keychain; the command prompts for the token:

   ```console
   security add-generic-password -s nono -a github_agent -w
   ```

3. Install the profile and restart running sessions. When updating,
   [update your clone](https://github.com/PeopleForBikes/ai-toolkit/blob/main/CONTRIBUTING.md#updating-your-clone)
   of this repository first, then run `just install-nono-profiles force`.

GitHub does not limit a classic token to PeopleForBikes: read
[its gaps](@/nono/security.md#known-gaps).

## Switching from a classic token

Organization members who already use a classic token:

1. Create the fine-grained token as described above, and wait for its approval.
2. Replace the token in the keychain; the command prompts for the new one:

   ```console
   security add-generic-password -U -s nono -a github_agent -w
   ```

3. Start a new session, and check that `gh` works in it (for example
   `gh issue list`). This only shows that the token reads, which a pending or
   read-only token also does: check its page too, as in step 5 of the member
   steps above.
4. Revoke the classic token on GitHub.

The profile and its installation do not change.

## Rotating the token

To rotate either token, store the new one with
`security add-generic-password -U -s nono -a github_agent -w` and start a new
session. A new fine-grained token needs the organization's approval first.
