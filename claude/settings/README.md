# Claude Code settings

`base.json` holds opt-in permission rules that each contributor merges into
their own, gitignored settings for a project. From the root of a clone of this
repository:

```console
just sync-claude-settings path/to/project
```

[The settings' documentation](https://peopleforbikes.github.io/ai-toolkit/claude-settings/install/)
says what to check in the project first, and
[what the rules allow, ask and deny](https://peopleforbikes.github.io/ai-toolkit/claude-settings/security/).
