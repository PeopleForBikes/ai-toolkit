# PeopleForBikes AI Toolkit

The AI resources PeopleForBikes uses across its projects. They are written for
PeopleForBikes contributors and shared with anyone who finds them useful.

| Resource                                              | What it is                                                           |
| :---------------------------------------------------- | :------------------------------------------------------------------- |
| [**Agent skills**](plugins/pfb-sdld/README.md)        | `pfb-sdld`, a Claude Code plugin for a specification-driven workflow |
| [**Claude Code settings**](claude/settings/README.md) | Opt-in permission rules, merged into a contributor's own settings    |
| [**nono profiles**](nono/profiles/README.md)          | The sandbox profile used to run AI agents across our projects        |

Each resource can be used on its own.

## Quick start

### Agent skills

Inside Claude Code:

```console
/plugin marketplace add PeopleForBikes/ai-toolkit
/plugin install pfb-sdld@pfb-plugins
```

Then try `/pfb-spec-new add a --version flag to the CLI`. The
[plugin's documentation](plugins/pfb-sdld/README.md) lists the twelve skills and
shows how they fit together, from an idea to a merged pull request.

### Claude Code settings

From a clone of this repository, merge the shared rules into your own,
gitignored settings for a project:

```console
just sync-claude-settings path/to/project
```

See [Claude Code settings](claude/settings/README.md) for what the rules allow,
ask and deny, and what to check in the project first.

### nono profiles

Review [what the profile grants](nono/profiles/security.md), and create
[the agent's GitHub token](nono/profiles/github-token.md). Then, from a clone of
this repository:

```console
nono pull nolabs-ai/claude
just install-nono-profiles
nono run --profile pfb-claude claude
```

See [nono profiles](nono/profiles/README.md) for what the profile does and how
to update it.

## Going further

- [Tutorial](plugins/pfb-sdld/docs/tutorial.md): your first feature, from an
  idea to a merged pull request.
- [Autonomous tutorial](plugins/pfb-sdld/docs/tutorial-autonomous.md): your
  first autonomous run, from one command to a draft pull request.
- [Typical workflow](plugins/pfb-sdld/docs/workflow.md): which skill to use, and
  when.
- [Autonomous runs](plugins/pfb-sdld/docs/autonomous-runs.md): from an issue to
  a draft pull request with one command.
- [Adopting the skills in a project](plugins/pfb-sdld/docs/adopting.md): what to
  add to a repository.
- [SECURITY.md](SECURITY.md): what each resource lets an agent do, and how to
  report a vulnerability.
- [CHANGELOG.md](CHANGELOG.md): what changed in each release.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the layout of the repository, how to
try and validate changes, and how to release.

## License

Everything is released under the [MIT license](LICENSE).
