---
title:
  A fine-grained token's approved permissions, not its page edits, are in force
date: 2026-11-29
updated: 2026-11-29
category: integration-issues
status: active
tags: [github, fine-grained-token, approval, organization, permissions]
modules: [docs/content/nono/github-token.md, docs/content/nono/security.md]
spec: specs/0001-agent-github-identity
related:
  - specs/0001-agent-github-identity/findings.md
  - specs/learnings/integration-issues/who-limits-the-agents-github-token.md
superseded_by:
---

# A fine-grained token's approved permissions, not its page edits, are in force

## Context

PeopleForBikes requires an organization owner to approve every fine-grained
personal access token whose resource owner is the organization, and every later
change to its repositories or permissions. Agents' tokens are such tokens
(`docs/content/nono/github-token.md`), so contributors, who are usually not
owners, wait for someone else at each step.

## Symptom

- While the request is pending, reads work (`gh pr list`, `gh run view --log`,
  `gh pr checks`) and every write fails with
  `Resource not accessible by personal access token`, for example
  `GraphQL: Resource not accessible by personal access token (createIssue)`.
- After approval, some writes still fail the same way, with REST `403` and a
  header naming the permission the token is assumed to have, such as
  `X-Accepted-Github-Permissions: pull_requests=write`
  (`specs/0001-agent-github-identity/spike.md` §5.9).

## What Did Not Work

- Reading the refusal as a bug of the design or of nono: the proxy had attached
  the token (without it, GitHub answers `401`), and the same permissions worked
  on a repository the contributor owns (§5.8).
- Editing the token's permissions and retrying: the edit is a new request,
  pending again, and GitHub keeps applying what was approved before.

## Root Cause

GitHub enforces the permissions an owner approved, not the ones the contributor
selected or later edited. A pending token only reads public resources, as
GitHub's documentation states and §5.7 observed. In §5.9 the approved
permissions were read-only for issues and pull requests, and the token's page
said so ("Read access to actions, code, issues, metadata, and pull requests").
How the page shows a change that is still pending was not seen.

## Solution

- Check the token's page once it is approved: it must show read and write access
  to issues and pull requests (`docs/content/nono/github-token.md`).
  `gh issue list` is not a check: it also works with a pending or read-only
  token, so the switch steps ask for the page check before revoking the old
  token (`docs/content/nono/github-token.md`).
- Plan for an owner's delay at each step, and for the token's expiry: a token
  approved after it expires is useless.
- To test permissions before the approval, create a token with the same
  permissions whose resource owner is your own account, on a public repository
  you own with no protected branch and no workflow, so a refusal can only come
  from the token (§4.2, results in §5.8). Then repeat only what the organization
  changes on the real repository.

## Prevention

- Keep the page check in the member steps of `github-token.md`, and say what the
  page must show rather than quoting GitHub's wording for a case nobody saw.
- When a token-based test fails with `Resource not accessible`, check the
  token's page and its approval status before suspecting the design.
- Revisit if GitHub documents how pending changes appear on the token's page.
