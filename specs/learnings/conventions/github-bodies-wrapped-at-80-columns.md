---
title: GitHub bodies are wrapped at 80 columns on purpose
date: 2026-12-11
updated: 2026-12-11
category: conventions
status: active
tags: [github, markdown, wrapping, line-breaks, review]
modules:
  - plugins/pfb-sdld/skills/pfb-implement/references/github-output.md
  - plugins/pfb-sdld/skills/pfb-issue/references/github-output.md
  - plugins/pfb-sdld/skills/pfb-review/references/github-output.md
related: []
superseded_by:
---

# GitHub bodies are wrapped at 80 columns on purpose

## Context

Rule 2 of the organization's publishing rules has the agent write every issue,
comment and pull request body to a file, wrapping prose at 80 columns by hand
(`plugins/pfb-sdld/skills/pfb-implement/references/github-output.md:33`, the
same in the `pfb-issue` and `pfb-review` copies). It came from #17 and #18.

## Symptom

`/code-review` flagged the wrapping as a bug in two of the four reviews of #17
and #18: GitHub renders every line break in an issue, pull request, comment or
discussion body as a visible break, so a wrapped paragraph does not reflow with
the window.

That is true of the rendered page, not only the raw Markdown. The HTML GitHub
generated for the description of #18 has a `<br>` at each of its 20 line breaks:

```sh
gh api repos/PeopleForBikes/ai-toolkit/pulls/18 \
  -H 'Accept: application/vnd.github.html+json' --jq .body_html
```

Markdown files in the repository behave differently: there a single line break
is a space.

## What Did Not Work

- Formatting and linting each body with the repository's tools, or `oxfmt` when
  it had none (#17): deciding when those tools were safe to run kept leaking (a
  contributor's change on `main`, a branch the agent could not tell it created,
  a `node_modules` installed from another branch). #18 dropped every tool: the
  agent wraps as it writes and runs nothing on the body.

## Root Cause

A decision, not a bug. The options were:

- **One line per paragraph**: the paragraphs reflow on GitHub, but the raw
  Markdown has very long lines.
- **Wrapped at 80 columns**: GitHub shows a break at each wrap; the raw Markdown
  reads like the repository's own Markdown, which `just fmt-md` wraps at 80
  columns (`justfile:17`).

The team looked at the rendered description and the raw Markdown of #18 and
chose the wrapped form: both look the way it wants.

## Solution

Keep the rule as it is. A wrapped line must not start with `-`, `+`, `*`, `>` or
`#` followed by a space, or with a number followed by `.` or `)`, because GitHub
would render it as a list item, a quote or a heading
(`plugins/pfb-sdld/skills/pfb-implement/references/github-output.md:35`). A line
starting with `#17` is fine: GitHub needs a space after `#`.

## Prevention

When a review flags the visible line breaks in a body, point to this learning
rather than changing the rule. Revisit it if the team wants paragraphs to reflow
with the window width.
