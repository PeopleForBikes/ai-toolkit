---
title:
  nono's route rules or GitHub's permissions — what limits the agent's token
date: 2026-11-29
updated: 2026-11-29
category: integration-issues
status: active
tags: [nono, github, graphql, token, endpoint-rules, security]
modules: [nono/profiles/pfb-claude.json, docs/content/nono/security.md]
spec: specs/0001-agent-github-identity
related:
  - specs/0001-agent-github-identity/findings.md
  - specs/learnings/integration-issues/nono-credential-route-behavior.md
  - specs/learnings/integration-issues/fine-grained-token-approval-in-an-organization.md
superseded_by:
---

# nono's route rules or GitHub's permissions — what limits the agent's token

## Context

The profile's `github_agent` route adds the agent's GitHub token only to the
requests its `endpoint_rules` list (`nono/profiles/pfb-claude.json:92-99`):
`GET`, `POST /graphql`, and the REST calls that create issues, pull requests,
comments and reviews. Two limits apply to the agent's GitHub access, and they
are easy to confuse when documenting or changing the route.

## Symptom

A first version of `SECURITY.md` described the GraphQL gap for the classic token
only, which read as if the route's REST rules also bounded the fine-grained
token. Yet the spike saw the fine-grained token close issues and pull requests
through GraphQL (`gh issue close`, `gh pr close`), which no REST rule of the
route allows (`specs/0001-agent-github-identity/spike.md` §5.8, §5.10). The spec
review caught it.

## What Did Not Work

- Reading the endpoint rules as the agent's permissions: they decide which
  requests carry the token, not what the token may do.
- Narrowing GraphQL in nono: a rule matches a method and a path
  (`crates/nono-proxy/src/config.rs`, globset on the normalized path, nono
  0.82.0), and every GraphQL query and mutation is `POST /graphql`. Removing the
  rule breaks most of `gh`, which uses GraphQL for nearly everything.

## Root Cause

- **The proxy's rules** bound REST only, and only while the token stays in the
  proxy. A request outside them reaches GitHub without the token (`401`).
- **The token's own permissions** bound everything else: every GraphQL mutation,
  and any use of the token outside the sandbox. The token is readable in the
  login keychain (`docs/content/nono/security.md`), so an agent that reads it
  bypasses the proxy entirely.

So with a classic token, GraphQL can merge, commit or delete a branch wherever
the contributor can write; with the fine-grained token (Contents read, Issues
and Pull requests write), GitHub refuses those (§5.8, §5.10) but GraphQL still
allows closing, and per its permissions editing, issues, pull requests and
comments (`docs/content/nono/security.md`; editing not tested).

## Solution

`docs/content/nono/security.md` states each limit with who enforces it: the
route's REST rules in the token bullet, GitHub's refusals in their own bullet
(`docs/content/nono/security.md`, "These limits are GitHub's, not the proxy's"),
and the GraphQL gap for both tokens.

## Prevention

- When deciding what an agent may do on GitHub, set it in the token's
  permissions; treat the route's rules as defense in depth for REST.
- When adding a rule or documenting a gap, ask what happens through GraphQL and
  with the token used outside the sandbox.
- Revisit if nono gains GraphQL operation filtering (as it has for AWS
  operations), or if the keychain grant goes
  (`specs/0002-keychain-grant-yanked/yanked.md`).
