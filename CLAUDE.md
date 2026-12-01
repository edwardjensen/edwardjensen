# CLAUDE.md

> **Standing instruction: keep this file current.** It describes this repo **as it is now**, in one file. Every change that alters what's written here updates it **in the same PR**; a stale spec is a bug, so if you find it wrong, fix it before continuing. Unbuilt things are marked *(planned)*. Lessons go in as rules, in the PR that learned them.

**Last updated:** 2026-12-01 (the README no longer says pinned repositories are the public side, because the work worth pinning is private; the essays are the public record. Earlier the same day: `.github/copilot-instructions.md` retired; it and the two unused release-tag rulesets are listed in `.baseline-skip`. Earlier the same day: the "Protect main" ruleset made lighter, with no PR rule, no required check and no bypass, because GitHub refused the GitHub Actions app as a bypass actor on a personal-account repo. Earlier: retrofitted to github-baselines v16 in #2: this spec, the `ci` check, Dependabot for Actions, the GitHub rules as code, and the refresh committing through the API. Earlier the same day, #1: the README brought in line with edwardjensen.net v15 and the schedule given a keepalive)

## What edwardjensen is

The repo behind Eddie's GitHub profile: its `README.md` is what github.com/edwardjensen shows. The README is a short bio, his five newest essays from edwardjensen.net, and his links elsewhere. A daily workflow refreshes the essays list from the site's JSON Feed.

**Scope guardrail:** this is one profile README and the script that keeps its essays list current, not a site, a dashboard or an app. A request that would make it one is rejected, not built smaller; content belongs on edwardjensen.net or edwardjensen.github.io.

## Where things stand

| State | What |
|---|---|
| ✅ Current | The README matches edwardjensen.net v15 (#1); `update-readme.yml` refreshes it daily, on every push to `main`, and by hand. |

## Stack

| Part | Choice |
|---|---|
| Script | Python 3.12 (set in `update-readme.yml`), standard library only |
| Feed | `https://www.edwardjensen.net/feed.json` (JSON Feed 1.1, the 10 newest essays), or the `SITE_JSON_FEED` repository variable when it's set |
| Runs on | GitHub Actions; nothing here is hosted on the homelab platform |

Not an app: none of `.baseline/app-development.md` applies.

## Structure

```text
README.md                             the profile; the essays list sits between the BLOG-POSTS markers, and the KEEPALIVE marker at the end holds the last keepalive date
update_readme.py                      fetches the feed and rewrites the essays list (bold linked title, then the date)
.github/workflows/update-readme.yml   the refresh: runs the script and commits the README through the contents API
.github/workflows/ci.yml              the ci check
```

## Commands

```bash
python3 update_readme.py                        # rewrites the essays list in README.md from the live feed
SITE_JSON_FEED=<url> python3 update_readme.py   # from another feed
```

## CI/CD

- **`ci`** (`ci.yml`, on pull requests): gitleaks over the whole history, ShellCheck when a shell script changes, and the baseline's docs, Dependabot-coverage and repo-rules checks.
- **`update-readme.yml`** (daily at 06:00 UTC, push to `main`, manual): runs `update_readme.py`. If the README changed, it commits it to `main` through the contents API with `GITHUB_TOKEN` (hence `contents: write`), so GitHub signs the commit. If nothing changed and the last commit is more than 50 days old, it bumps the README's `KEEPALIVE` date and commits that instead, because GitHub disables a scheduled workflow after 60 days without a commit. Commits made with `GITHUB_TOKEN` start no further workflow runs.
- **Dependabot** keeps the Actions current. Bumped by hand: the Python version in `update-readme.yml`, and the gitleaks and ShellCheck versions and checksums in `ci.yml`.

## Testing

No tests: run the script locally and read the diff (five essays, newest first, in the site's own capitalisation). `ci` checks only the repo's hygiene.

## Known limitations

- If GitHub ever disables the schedule anyway, re-enable it with `gh workflow enable "Update README with recent blog posts" -R edwardjensen/edwardjensen`; a push to `main` doesn't run a disabled workflow.

## Rules specific to this repo

- **Issues and the board:** this repo's own work goes in its issues (working agreement §3 says where everything else goes); the project board is *Homelab*.
- **No Copilot instructions file:** `.github/copilot-instructions.md` was retired on 2026-12-01 and is listed in `.baseline-skip`, so a `--seed` sync doesn't bring it back. Claude Code reads this file, and other agents read `AGENTS.md`, which points here. Instructions for any tool go in this file, not in a tool-specific copy.
- **No release-tag rulesets:** nothing here is tagged as a release, so `.baseline-skip` also lists `release-tags-create.json` and `release-tags-immutable.json`; "Protect main" is the repo's only ruleset.
- **Overrides working agreement §4 (the `main` ruleset) in part:** "Protect main" here enforces only no deletion, no force push and signed commits. It has no PR rule, no required `ci` check and no bypass, so `update-readme.yml` can commit the refreshed README straight to `main` (its contents-API commits are signed by GitHub, so they pass). Every other change still goes through a PR by the working agreement, though GitHub doesn't enforce it here. Only that workflow commits to `main` directly, and only `README.md`. Eddie chose this on 2026-12-01, after GitHub refused the GitHub Actions app as a bypass actor ("must be part of the ruleset source or owner organization": app bypass needs an organization), and over running his own GitHub App or opening a PR for each new essay.
- **Keep the markers:** `update_readme.py` writes only between `<!-- BLOG-POSTS:START -->` and `<!-- BLOG-POSTS:END -->`, and the keepalive needs the `<!-- KEEPALIVE: YYYY-MM-DD -->` line. An edit to the README keeps all three.
- **The feed's shape comes from edwardjensen.net:** the script reads `title`, `url` and `date_published` from each item. If the site's feed changes, change the script in the same PR that notices.

## Shared rules

The rules below are verbatim copies from [`github-baselines`](https://github.com/edwardjensen/github-baselines), kept in sync by its `scripts/sync-baseline.sh`; don't edit them here.

@.baseline/working-agreement.md
@.baseline/platform.md
@.baseline/claude-code.md

## Memory

@.claude/memory/MEMORY.md
