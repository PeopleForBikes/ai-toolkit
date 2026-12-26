+++
title = "nono profiles"
description = "The sandbox profile used to run AI agents across our projects."
weight = 3
sort_by = "weight"
template = "docs.html"
page_template = "doc-page.html"
+++

[nono](https://nono.sh/) runs AI agents in an OS-enforced sandbox.
`nono/profiles/pfb-claude.json` is a single profile meant for all our projects
rather than one per project: most of them need the same access (Overpass and
Geofabrik downloads, services on port 3000, PostgreSQL on port 5432), and
per-project profiles would add overhead for little security gain.

It extends the `nolabs-ai/claude` pack and adds a reviewed list of hosts
(package registries, GitHub, documentation, OpenStreetMap), the tools installed
by mise, and a GitHub token dedicated to the agent, which nono's proxy adds to
the agent's requests without the agent ever seeing it. It also keeps the
developer's own GitHub tokens out of the sandbox, refuses pushes over HTTPS, and
blocks Git hooks and VS Code's configuration. Review
[what it grants, and the gaps it leaves](@/nono/security.md), before installing.

The setup is only verified on macOS.

## Install

Create [the agent's GitHub token](@/nono/github-token.md) first, then install
the profile and use it:

```console
nono pull nolabs-ai/claude
just install-nono-profiles
nono run --profile pfb-claude claude
```

`just install-nono-profiles` copies the profiles into
`$XDG_CONFIG_HOME/nono/profiles/` (`~/.config/nono/profiles/` by default). It
refuses to overwrite a local copy that differs and shows the difference; run
`just install-nono-profiles force` to overwrite it. Inspect the fully resolved
policy with `nono profile show pfb-claude`.

## Update

[Update your clone](https://github.com/PeopleForBikes/ai-toolkit/blob/main/CONTRIBUTING.md#updating-your-clone)
of this repository first, then run `just install-nono-profiles force`: the
command copies the profile from the clone, and an old clone would reinstall old
sandbox grants.
