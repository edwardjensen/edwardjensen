# AGENTS.md

Instructions for any AI agent or person working in this repo. They live in shared files so every tool reads the same rules:

1. **How work is done here:** [`.baseline/working-agreement.md`](.baseline/working-agreement.md). Issues are the only to-do list; one branch and one open PR per repo at a time; never push to `main` or merge; signed commits through 1Password; no agent ever handles a secret value.
2. **The framework anything new must fit:** [`.baseline/platform.md`](.baseline/platform.md). This repo provisions no infrastructure itself; anything not covered there is raised as a decision first.
3. **This repo's spec** (what it is, its scope guardrail, stack, structure, commands, tests, and its own rules): [`CLAUDE.md`](CLAUDE.md). It's named for Claude Code but is the one spec for every tool; ignore its `@` import lines, which point at the files above.

The `.baseline/` files are verbatim copies from [`github-baselines`](https://github.com/edwardjensen/github-baselines); don't edit them here.
