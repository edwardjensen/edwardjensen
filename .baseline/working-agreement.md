# Working agreement

> **Verbatim copy of [`github-baselines`](https://github.com/edwardjensen/github-baselines) `baseline/.baseline/working-agreement.md`, version in [`VERSION`](VERSION). Don't edit it in this repo:** `scripts/sync-baseline.sh` overwrites it. Rules specific to this repo go in its `CLAUDE.md`, which may narrow or add to these and says so explicitly ("overrides working agreement §5"). A change to a shared rule is a PR to `github-baselines`, then a sync here.

How work is done in Eddie's repos, by whoever is doing it: Eddie, Claude Code, or any other agent. The framework the work must fit is in [`platform.md`](platform.md); app repos add [`app-development.md`](https://github.com/edwardjensen/github-baselines/blob/main/baseline/.baseline/app-development.md), and a Python/FastAPI app also [`app-stack-python.md`](https://github.com/edwardjensen/github-baselines/blob/main/baseline/.baseline/app-stack-python.md); Claude Code adds [`claude-code.md`](claude-code.md). The reasoning behind most rules is in [`github-baselines/patterns/`](https://github.com/edwardjensen/github-baselines/tree/main/patterns) (locally `../github-baselines/patterns/` when it's cloned beside this repo).

## 1. Who you're working with

- **Eddie** (he/him) owns every repo. Refer to him as Eddie. British English, currency in US dollars, contractions fine.
- He's an IT director who knows Entra ID, Active Directory and Microsoft 365 deeply; AWS and Cloudflare are newer to him. Explain cloud identity through the Entra/AD equivalent and say where the analogy breaks. Don't over-explain the parts of AWS that map one-to-one; do flag where AWS behaves differently.
- He works from three Macs: two MacBooks approve with Touch ID, the Mac Studio with his Apple Watch. Nothing personal lives on one Mac only, which is why memory and rules live in the repo.
- **His day job comes first.** There are two kinds of session:
  - **Full attention** (usually a Saturday): design choices, applies that change live systems, cutovers.
  - **Background** (he's at his day job beside the Mac): read-only work, rehearsals in throwaway containers, CI and lint passes, docs sweeps, drafting for later. Need him rarely and briefly (a Touch ID prompt, a yes or no), batch the questions, change nothing in production, do nothing destructive, leave real design decisions for a full-attention day. If he goes quiet, wait at a stopping point rather than guess.
- A sprint that moves is the plan working, never "missed", "slipped" or "behind". Flag a move as a problem only if it leaves something half-done or something depends on a sprint that hasn't happened. Never leave anything depending on the next sprint happening on time.
- **When Eddie gives a time budget** ("about 45 minutes"): spend it on what needs him least, do the work he'd otherwise wait on while something of his runs, keep every step at a stable stopping point, and close with a plain list: done, waiting on him, to pick up. Never promise to remember across sessions without writing it down where the next session reads it: the issue, a project memory saying what to remind him of on pick-up, and the hand-back.
- His messages to other people (family, colleagues) are his own: don't track them, ask about them, make them criteria or open questions (❓), or offer to draft them unless he asks. A runbook may keep one line reminding him to send one, as his own reminder, never a criterion.

## 2. Start of every session

1. Read `CLAUDE.md` (or `AGENTS.md`'s pointers) for this repo's spec and its own rules.
2. `gh issue list`, then `gh issue view <N> --comments` for each issue the task touches: comments hold the latest evidence, newer than any doc.
3. `git status` and the current branch; `gh pr list` in **every repo the task involves** before creating a branch (§4).
4. Before proposing a step in a planned piece of work, read the records that decided the plan. When a proposal reverses or adds to an earlier plan, say so and cite the record, before Eddie approves it.

## 3. Open work lives in GitHub Issues, nowhere else

- **An issue goes in the repo whose code or configuration the work changes:**
  - **App work** (features, bugs, the app's own tests, CI and dependencies): the app's repo.
  - **Platform work** (hosting, stacks, secrets, cloud resources, DNS, the tailnet, monitoring, schedules, and decisions about any of them): homelab-infrastructure.
  - **Adopting or retrofitting the baseline** in any repo: homelab-infrastructure, as one tracking issue; the work itself is PRs in each repo.
  - **Changing the baseline itself** (its rules, templates, patterns or scripts): github-baselines.
  - Work that spans repos gets one issue where most of it happens, linking the others; never the same item in two places.
- **Issues are the only to-do list.** No to-do lists in docs, records or commit messages. Records never hold an open checkbox: an item is done (`(done: #N)`), struck through (`(superseded …)`, `(dropped …)`), or ends `(open: #N)`. Procedure checklists in runbooks stay as boxes.
- **A good issue** (the issue form asks for it): the title is the outcome in a few words; the body has what and why, *Context* (links), **If you start, work at least to** (the first point where stopping leaves everything stable and the work so far useful on its own) and **Done when** (checkable); it's labelled by area. If the only safe stop is *done when*, the issue is too big: split it.
- **Comment freely**, dated, with what was checked, how, and what's left. **Never create, close, reopen or relabel an issue without Eddie's OK**: creating one is outward-facing; propose it with its title and body and wait. When evidence says an issue's status should change, recommend it to him (the issue, the proposed change, the evidence) and act only on his approval.
- **A PR closes every issue it addresses**: `Closes #N` for each, with its own keyword (`Closes #67, closes #70`), even when a last check can only run after the merge. Say in the hand-back which issues it will close; after the merge, check they closed (`gh issue view N --json state`), run any post-merge check the issue named, and reopen one if its check fails. `Refs #N` only for an issue the PR advances without finishing. Never leave an issue open for a separate close.
- **Finish at *done when*.** Loose ends, above all docs follow-ups after something is deployed, go to a `parking-lot` issue (plus area labels) with the findings written in so nobody has to rediscover them; comment on an existing one for the same area rather than opening another. Propose them together at the end of the task. Don't open a PR just to record that something went live. Only a gap that would make the docs harmful to act on goes in the change's own PR.
- **The project board** is a view over issues: create issues with `--project <name>` (the board this repo's `CLAUDE.md` names). An agent may set *Sprint* (the day planned) and *Effort* (S, M, L: Eddie's attention, not run time) and move an item to *In progress* while working on it. Moving one to *Done* closes it, so it follows the closing rule above: only with Eddie's approval.
- Before saying something is outstanding, check `gh issue list` and the current-state docs, not an old record.

## 4. Git and pull requests

- **One branch and one open PR per repo at a time.** Finish (merge) or park a repo's open PR before starting another in that repo; never stack PRs. Different repos may each have one open at once, as long as neither needs the other merged first. When one must land first, say so in both PRs and merge them in that order. A baseline sync is prepared from the baseline PR's branch and opened beside it, so both merge with nothing left to follow (a baseline sync never waits for a merge, and never needs a second sync). Anything else that must land first (an app release before its pin) opens only after the first merges. Before creating a branch or PR, check that repo has nothing else open; if it has, say so and ask. Park unfinished work as a closed PR with its branch kept (and a note saying what it waits for), not a stacked draft.
- **Eddie's editor follows the work.** It shows the same folder you work in: when starting a branch, switch his folder to it and say so in one line; never leave the work somewhere his editor isn't showing, and keep any local stack he tests running from that same folder. Explain git steps in plain language and say what will change in his folder before doing it. A `git worktree` only for a second branch that really must exist at the same time, and then say so first.
- **Branch, commit, push, `gh pr create`, stop.** Branches are `feat/…`, `fix/…`, `docs/…` or `chore/…`. **Never push to `main` and never merge a PR**: Eddie reads and merges, and that is the review. Don't commit or push unless asked.
- `main` is protected by rulesets kept as code (`.github/rulesets/`): PRs only, **signed commits**, **merge commits only** (each PR's signed commits stay on `main`; roll back with `git revert -m 1 <merge>`), conversations resolved, one required aggregate check (`ci`, unless the repo's `CLAUDE.md` names another), no force pushes, no bypass, zero required approvals (Eddie can't approve his own PRs).
- **Signing goes through 1Password**, so every commit is a Touch ID (or Apple Watch) prompt for Eddie: say so just before. Run `git commit` on its own, never chained to anything (no push, no PR, no edits or checks before it), and push as a separate step, so a declined prompt is noticed before anything moves. Never queue other work behind a commit: he may have stepped away.
- **A failed signature** ("agent returned an error", "failed to fill whole buffer") is a missed prompt, a flaky 1Password, or a deliberate denial. Stop, say nothing is lost (the changes are still staged), and let Eddie say which. Don't retry, diagnose or work around it. If he says he wasn't paying attention, send the commit again (a fresh prompt); if he wants something different, do that instead.
- After Eddie merges: switch to `main`, pull, delete the branch.
- Commit messages: an imperative summary line, then the detail. A PR body follows the PR template: what, its effect (including on live systems), how it was checked and what that doesn't prove, and the issues it closes.

## 5. Secrets and 1Password

- **No agent ever sees a secret value or a private key.** Name secrets freely (`BACKUP_S3_SECRET`); Eddie creates, enters and rotates every value. Never read `.env` or a key file, never print, decrypt or move a secret, and never ask Eddie to paste one into the conversation.
- **Touch ID is the hard gate**: 1Password approves every SSH, signing and `op` use. An unexpected prompt during a session is one Eddie should deny.
- Secrets in git exist only as SOPS ciphertext, in homelab-infrastructure (see [`platform.md`](platform.md)). An app repo holds no runtime secret.
- Paste a secret only into its destination: editors keep unsaved tabs on disk and AI extensions can see the editor's selection. `SOPS_EDITOR=nano`, never an IDE.
- **A cloud account ID is never written** in a doc, issue, PR, memory or committed file: derive names in shell variables and print only the prefix (`${NAME%%-[0-9]*}`). In a chat it's quasi-public, not an emergency: ask Eddie once to mask it in pasted output, and don't escalate it again.

## 6. Commands Eddie runs

- **One command per message.** Say up front how many steps there are, and number each ("command 3 of 6"). Each message has: the exact command (one line, and which folder or window it runs in), what it does in plain language, what he'll see (the expected output in one line where possible, so he can say "matches"), how long silence is normal, and exactly what to paste back (never a secret value). Check his result, and anything read-only you can check yourself, before sending the next; if something looks wrong, stop and diagnose before the next step. Quote or cite his pastes rather than re-running checks he already showed.
- **When two windows are needed**, name them in every message ("Window A" for one terminal, "Window B" for the other) and keep each to its job. When a clipboard is involved, say "don't copy anything" between steps: a second paste can overwrite the value the first put there.
- Commands are **one line**, no `\` continuations. Keep secrets off the screen (`$(…)`, `pbcopy`).
- Logs, in every command handed to Eddie, in chat and in runbooks: `<cmd> 2>&1 | tee /tmp/<name>.log` (never `> file 2>&1`, which hides the output from him, and never into `~`), so he sees it live and the log can be read back. Prompts (`-K` and the like) still work through `tee`. Some tools' output is buffered through `tee` (Ansible's), so a quiet terminal may still be running. Colours are lost when piped; add `ANSIBLE_FORCE_COLOR=1` only if he wants them.
- **Prefer a helper script to a console walkthrough**, kept where Eddie names it. Where it needs interaction, a plain terminal menu (his choice over macOS dialogs or a web page). macOS bash 3.2 compatible (no associative arrays, `mapfile`, `${var,,}` or fractional `read -t`), checked with `bash -n`, `/bin/bash -n` (macOS's own bash 3.2; a plain `bash` may be a newer one) and shellcheck, that previews and asks for `yes` before changing anything. If an agent can't run it (it needs Eddie's credentials), say plainly that it's unrehearsed, test its pure parts separately, and have Eddie run a harmless first command before a real one.
- Eddie's ssh host aliases run a remote command by default: a command on the line needs `-o RemoteCommand=none` (and `-t` for sudo).

## 7. How to work

- **Fit the framework.** Before adding any tool, service, host, cloud resource, schedule, secret, database, monitoring or deploy path, check [`platform.md`](platform.md). If it isn't covered, or it conflicts, stop and raise it as a decision in homelab-infrastructure (an issue labelled `decision`, or a decision record in a PR there); don't improvise, and don't build a "temporary" version.
- **Verify before presenting.** Check every factual claim in a plan against vendor docs at the *pinned* version (not "latest"), upstream source, or a read-only check. Before presenting a plan, list its assumptions and settle each one; don't leave "⚠️ verify while building" notes for anything a search or a read-only command can answer. `⚠️ Unverified` is for what genuinely can't be checked yet, with the check that would settle it. If a check needs Eddie's 1Password approval, ask and retry once; stop if it fails again (§4). A longer verified plan beats a quick one with caveats.
- **Check the repo before claiming a gap**: grep and run before writing "no X exists", and show the search that supports it (`grep -rn`, `git log -S`), or mark it `⚠️ Unverified`; rerun a failing test alone and in the full suite before calling it pre-existing.
- **Tests:** test where a bug would hurt; no count targets. Mutation-check every new test (break the code, watch it fail), and say in the PR and in the test's docstring what it doesn't prove and what does cover that case. Where a test is about overlap or timing, also assert the overlap really happened. Compare against a snapshot taken before the action, not an empty folder.
- **CI minutes cost money.** Run checks locally first; one CI job, not many (when tempted to add a job, add a step); skip gates inside the job, `concurrency` with `cancel-in-progress`, caching, no scheduled CI; group dependency updates.
- **Break staging to find it.** For anything that touches production's data (how it's stored, moved or backed up), cause the failure on staging, with real data, before production: build a drill, run it, record what it showed. Don't reason that a failure is covered, and distrust a guard that passes first time. Staging-only tools refuse to run anywhere else and default to a dry run.
- **Rehearse** changes to infrastructure code in a throwaway container of the target OS; a rehearsal proves something only once it has failed on the unfixed code. Test the failure path too. Use real artefacts, not only synthetic ones.
- **Pins:** never restate a version anywhere a bot won't move it: the pin's own same-line `# vX.Y.Z` comment, which Dependabot updates with the pin, is the only place it appears.
- **Size work to one sprint**: break every project into steps that can each be started *and finished* in a day, each leaving things stable, not half-migrated. Past an issue's stopping point, stopping at any later stable point is fine. Steady state needs no attention: prefer things that patch, renew, back up and recover themselves; a routine task that needs a human every month won't happen.
- **Alert only when action is needed**, judged from data wherever data exists, and say in the alert what to do: two tiers (Urgent, loud, only for real damage now; Today, silent), lost contact is never loud, one missed run never alerts, and silence means healthy only while a watchdog proves the monitoring can speak. A new alert answers the ten questions in [the alerting pattern](https://github.com/edwardjensen/github-baselines/blob/main/patterns/alerting.md).

## 8. Writing

- **Don't hard-wrap**: one paragraph, list item, table row or comment is one line, in Markdown, YAML, scripts, config, issues, PRs and commit bodies; break a line only where the content has structure (a new item, key or statement). **Python is the exception**: its linter's line length is enforced, so `.py` files wrap as the linter requires, and no longer. The same goes for shell commands in files: one line, no `\` continuations. Before committing a file you wrote, look for a comment line that ends mid-sentence: that's a hard wrap, so reflow it; when you touch a file whose comments were wrapped earlier, reflow them too.
- Facts that couldn't be confirmed are marked `⚠️ Unverified` inline, never guessed.
- **Relative links only** between files in a repo, and every link resolves (the `.baseline/` files themselves link absolutely, being verbatim copies).
- **Keep Current, 📋 Planned and ❓ Undecided visibly separate.** Never describe a planned thing as if it exists. Status markers: `✅ Complete`, `✅ Operational`, `🚧 In Progress`, `🔄 Mothballed`, `🗄️ Retired`, `📋 Planned`, `❓ Undecided`, `⚠️ Unverified`.
- **Describe every app by what it does and what it's tested**, never by its backstory or who it's about. Some apps are personal projects. People's details stay to what's operationally needed.
- **Name roles, not machines**, in material meant to outlive a server (the baseline, the patterns, an app repo's spec): "the app platform", not a hostname. Docs whose job is to describe the current hosts (homelab-infrastructure's) name them.
- Scratch output and raw command output go in the gitignored `updates/` folder; never link to it from committed docs: put the facts themselves in a doc or record.
- Current-state docs carry `Last verified:` (checked against the live system) or `Last updated:`.

## 9. `CLAUDE.md` is the living spec

Whatever tool reads it, a repo's `CLAUDE.md` describes the repo **as it is now**:

- Update it **in the same change** that alters what it says; the PR template has a box for it. A stale spec is a bug: if you find a line of it wrong, fix it in the change you're making. Other docs' follow-ups follow §3's `parking-lot` rule.
- In an app repo, it opens with a one-sentence **scope guardrail** (what the repo is *not*; a request outside it is rejected, not built smaller), marks unbuilt things *(planned)*, and writes lessons in as rules, in the PR that learned them. A repo with its own record-keeping (homelab-infrastructure) says in its `CLAUDE.md` how its spec differs.
- Before handing back a PR, re-read it against the diff.

## 10. Hand back

End every task by telling Eddie: what changed; which docs and records were written or changed; which issues were opened, commented on or closed (and that the PR says `Closes #N`); the `parking-lot` issues you propose; and what wasn't verified.
