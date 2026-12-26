# PeopleForBikes AI Toolkit

The AI resources PeopleForBikes uses across its projects. They are written for
PeopleForBikes contributors and shared with anyone who finds them useful.

| Resource                                                                                 | What it is                                                           |
| :--------------------------------------------------------------------------------------- | :------------------------------------------------------------------- |
| [**Agent skills**](https://peopleforbikes.github.io/ai-toolkit/pfb-sdld/)                | `pfb-sdld`, a Claude Code plugin for a specification-driven workflow |
| [**Claude Code settings**](https://peopleforbikes.github.io/ai-toolkit/claude-settings/) | Opt-in permission rules, merged into a contributor's own settings    |
| [**nono profiles**](https://peopleforbikes.github.io/ai-toolkit/nono/)                   | The sandbox profile used to run AI agents across our projects        |

Each resource can be used on its own.

## Quick start

### Agent skills

Inside Claude Code:

```console
/plugin marketplace add PeopleForBikes/ai-toolkit
/plugin install pfb-sdld@pfb-plugins
```

Then try `/pfb-spec-new add a --version flag to the CLI`. The
[plugin's documentation](https://peopleforbikes.github.io/ai-toolkit/pfb-sdld/)
lists the twelve skills and shows how they fit together, from an idea to a
merged pull request.

### Claude Code settings

From a clone of this repository, merge the shared rules into your own,
gitignored settings for a project:

```console
just sync-claude-settings path/to/project
```

See
[Claude Code settings](https://peopleforbikes.github.io/ai-toolkit/claude-settings/)
for what the rules allow, ask and deny, and what to check in the project first.

### nono profiles

Review
[what the profile grants](https://peopleforbikes.github.io/ai-toolkit/nono/security/),
and create
[the agent's GitHub token](https://peopleforbikes.github.io/ai-toolkit/nono/github-token/).
Then, from a clone of this repository:

```console
nono pull nolabs-ai/claude
just install-nono-profiles
nono run --profile pfb-claude claude
```

See [nono profiles](https://peopleforbikes.github.io/ai-toolkit/nono/) for what
the profile does and how to update it.

## Going further

- [Tutorial](https://peopleforbikes.github.io/ai-toolkit/pfb-sdld/tutorial/):
  your first feature, from an idea to a merged pull request.
- [Autonomous tutorial](https://peopleforbikes.github.io/ai-toolkit/pfb-sdld/tutorial-autonomous/):
  your first autonomous run, from one command to a draft pull request.
- [Typical workflow](https://peopleforbikes.github.io/ai-toolkit/pfb-sdld/workflow/):
  which skill to use, and when.
- [Autonomous runs](https://peopleforbikes.github.io/ai-toolkit/pfb-sdld/autonomous-runs/):
  from an issue to a draft pull request with one command.
- [Adopting the skills in a project](https://peopleforbikes.github.io/ai-toolkit/pfb-sdld/adopting/):
  what to add to a repository.
- [SECURITY.md](SECURITY.md): what each resource lets an agent do, and how to
  report a vulnerability.
- [CHANGELOG.md](CHANGELOG.md): what changed in each release.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the layout of the repository, how to
try and validate changes, and how to release.

## License

Everything is released under the [MIT license](LICENSE).
