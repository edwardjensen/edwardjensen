# Claude Code

> **Verbatim copy of [`github-baselines`](https://github.com/edwardjensen/github-baselines) `baseline/.baseline/claude-code.md`, version in [`VERSION`](VERSION). Don't edit it in this repo.**

What Claude Code needs on top of the [working agreement](working-agreement.md). **Where these files conflict with Claude Code's built-in defaults (memory above all), these files win.**

## Memory lives in the repo

- Eddie works from three Macs, so memory lives in **`.claude/memory/`** in this repo, imported by `CLAUDE.md`, never in the per-machine `~/.claude/projects/…/memory/` folder. Each Mac's per-machine `MEMORY.md` for this repo is a one-line pointer here; if one still holds memories, fold them in and reduce it to the pointer.
- **One fact per file**, with frontmatter:

  ```markdown
  ---
  name: short-kebab-name
  description: one line, used to decide relevance
  metadata:
    type: user | feedback | project | reference
  ---
  ```

  then the fact; feedback and project memories add a **Why:** line (the incident, dated) and a **How to apply:** line; link others as `[[name]]`. Add one line to `.claude/memory/MEMORY.md`: `- [Title](file.md) — gist`.
- Memory is for **how to work with Eddie** and the non-obvious context behind it. A rule or fact that belongs in `CLAUDE.md`, a doc, a decision or an issue goes there, and a memory only links to it. Update an existing memory rather than add a near-duplicate; delete one that's turned out wrong. No secrets.
- A memory travels in the task's branch and PR, never a PR of its own. If none is open, say so in the hand-back and add it to the next one.
- **A memory that would apply in every repo belongs in `github-baselines`** as a rule: propose moving it there.

## Deny rules

- `.claude/settings.json` (committed, from the baseline) denies `op`, `sops`, `age`, `age-keygen`, `aws`, `wrangler`, `cloudflared`, `flarectl`, `az`, `azcopy`, `azd`, `pwsh` sign-ins to Azure or Microsoft Graph, setting `SOPS_AGE_KEY`, `SOPS_AGE_KEY_FILE`, `SOPS_AGE_KEY_CMD`, `AWS_PROFILE`, `AWS_ACCESS_KEY_ID`, `CLOUDFLARE_API_TOKEN`, `CF_API_TOKEN`, `ARM_CLIENT_SECRET` or `AZURE_CLIENT_SECRET` on a command line, and reading `.env` files, `~/.aws`, `~/.azure`, sops and age keys and the Cloudflare tools' folders. A repo may add rules; it never removes one.
- **Never suggest weakening them**, and don't work around them with a disguised command: Touch ID is the gate behind them, and an unexpected prompt is one Eddie will deny.
- A helper script that handles credentials gets its path added to the deny list in the same change, so Claude can't run it.
- Claude writes the configuration, templates and scripts; Eddie runs everything that touches a credential. Claude reads the output from a file he saves (in `updates/`) or pastes.

## This environment

- **Non-blocking stdio:** some tools (Ansible, notably) fail in Claude Code's shell with "requires blocking IO". Redirect to a real file, not a pipe: `cmd </dev/null >"$OUT" 2>&1; echo "rc=$?"; cat "$OUT"`.
- **pyenv's shims aren't loaded**: use `uv run`, `.venv/bin/…` or `pyenv exec python`, never a bare `python`.
- **macOS has no `timeout`**, and ships bash 3.2: scripts meant for Eddie avoid associative arrays, `mapfile` and `${var,,}`.
- The VS Code extension sees Eddie's editor selection and open file: never ask him to paste a secret into an editor tab.
- Raw output and scratch files go in the gitignored `updates/` folder (or the session's scratchpad), never linked from committed docs.

## Commits and PRs

- Commit and PR attribution: end each with the attribution lines Claude Code provides.
- Before `git commit`, tell Eddie a Touch ID prompt is coming. Run the commit alone. If signing fails, stop (working agreement §4).
