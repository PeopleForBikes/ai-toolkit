# nono profiles

`pfb-claude.json` is the [nono](https://nono.sh/) sandbox profile used to run AI
agents across our projects. Review
[what it grants](https://peopleforbikes.github.io/ai-toolkit/nono/security/) and
create
[the agent's GitHub token](https://peopleforbikes.github.io/ai-toolkit/nono/github-token/).
Then, from the root of a clone of this repository:

```console
nono pull nolabs-ai/claude
just install-nono-profiles
nono run --profile pfb-claude claude
```

[The profile's documentation](https://peopleforbikes.github.io/ai-toolkit/nono/)
says what it does and how to update it.
