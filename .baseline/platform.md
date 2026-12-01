# The platform framework

> **Verbatim copy of [`github-baselines`](https://github.com/edwardjensen/github-baselines) `baseline/.baseline/platform.md`, version in [`VERSION`](VERSION). Don't edit it in this repo.** Digests homelab-infrastructure decisions up to 0115 (2026-11-30).

Eddie's environment is managed from one repo, [homelab-infrastructure][homelab]: where things run, where data lives, how secrets, cloud resources, the tailnet, monitoring and schedules are handled. Each rule here is a one-line digest of a decision there, cited by number; **homelab-infrastructure is the source of truth**, and where this file and it disagree, it wins (and this file needs a PR). Anything new built on top must fit this framework, not contradict it.

**Roles, not machines.** This file never names a server or the tool that fills a role, because both change. *The app platform* is where apps run; it has a *deploy agent* that pulls from homelab-infrastructure's `main` and a *reverse proxy* in front. Which host and tools those are today is in homelab's [hosts][hosts] and [applications][apps] docs.

## The governing rule

**No repo provisions infrastructure itself.** A repo declares what it needs; the infrastructure lands as a PR in homelab-infrastructure, which Eddie applies. **Before introducing anything this file doesn't already cover** (a host or hosting service, a cloud resource, a secret store, a scheduler, a database, a monitoring or alerting tool, a third party with write access, or a new way of deploying), **stop and raise it as a homelab-infrastructure issue labelled `decision`.** Don't improvise, and don't build a "temporary" version.

## If you need X, it goes here

| Need | Where it lives | The rule |
|---|---|---|
| **A name** | [infrastructure-tags.md][tags] in homelab | Chosen first, then used everywhere: repo, GHCR image, `stacks/<app>/`, database, the cloud `app` tag, Cloudflare's `<app>-…` prefix, Healthchecks check names, cost lines ([0057]). |
| **Somewhere to run** | The app platform: a Docker Compose stack in homelab's `stacks/<app>/` (`app.yml`, `compose.yaml`, `secrets.sops.env`) | Compose, not Kubernetes ([0007]). Pulled from `main` by the deploy agent, never pushed by CI ([0014], [0028], [0092]). Each app on its own network, containers hardened ([0025]); an API may join a named consumer's network only through an exception declared in `app.yml` ([0100]); no swap, staging gives way first ([0091]). Raw LAN TCP is declared as `lan_tcp` ([0080]). How: [add-an-app.md][add-app]. |
| **A release** | A `vX.Y.Z` tag in the app repo, then a pin PR in homelab | Staging runs the app's `:main`; production runs `vX.Y.Z@sha256:…`, the same image staging ran, copied, never rebuilt, so the digests are identical; an app may instead stamp its version into one added layer ([0089]); the tag is the approval ([0031], [0034]). homelab's Dependabot opens the pin PR, and Eddie merges it: nothing auto-merges ([0030], [0108]). A release that changes the stack (settings, secrets, mounts, a data folder, a service) ships as one PR carrying the image and the change together, and Dependabot's bump of that version is closed ([0108]). A silly app with no data may run production on `:main` ([0035]). |
| **A database** | The app platform's host PostgreSQL 18 over its Unix socket; one database per app and environment (`<app>_prod`, `<app>_staging`), declared in homelab | No database container for production data ([0005], [0024]). The database's comment names its environment, and anything destructive checks it. A whole-server backup of every database runs every six hours to Azure, one dump per database; for a database-only app it is the backup ([0077], [0099], [0105]). A staging database's owner may read its production database, and only read it (`readers` in homelab's entry), so staging refreshes straight from production with `pg_dump`; the sync still refuses unless its target's comment says staging ([0104]). |
| **Migrations** | The app's image entrypoint, or a one-shot `migrate` service in the stack | The entrypoint takes a pre-migration backup, then migrates, then serves, and production refuses to start without its backup settings ([0088]); a one-shot service runs before the app starts and, in production, takes a forced backup before migrating ([0032]). What a database-only app's pre-migration copy is, with no backup engine of its own, is still to settle ([0105]). |
| **Secrets** | Runtime: SOPS-encrypted `stacks/<app>/secrets.sops.env` in homelab. Build-time only: GitHub. Short non-secret values: the stack's `compose.yaml` | Eddie's age key lives only in 1Password; no agent can decrypt ([0027], [0029]). One API key per app and environment; a model gateway's as its row says ([0110]). |
| **AWS** | Nothing new: AWS is being wound down, and new cloud resources go to Azure ([0103]). What exists is CloudFormation in homelab's `aws/cloudformation/`, one stack per consumer | Never the console ([0050], [0051]). Names start `app-<app>-…` or `iac-…` ([0054]). Tags `managed-by`, `purpose`, `used-by`, and `app` on anything for one app, enforced in CI ([0057]). No secret in a template; no account ID in any file. Eddie deploys through the scoped deployer role ([0079]); only Eddie runs `aws` ([0052]). One IAM identity per job, scoped to it (a backup writer can only write). A key locked to an address goes through the static-IP front door ([0073]). How: [aws-access.md][aws-access]. |
| **Cloudflare** | DNS records: homelab's `cloudflare/dns/zones.yml` (OpenTofu). Anything else: named `<app>-…` and listed in `monitoring/costs/apps.yml` | Never the dashboard ([0067]). Every kept domain has a mail profile, DMARC `p=reject` ([0069]). Certificates come from the app platform's scoped DNS-01 token, so a new zone means widening it ([0068]). Only Eddie runs `wrangler`, `cloudflared` and `tofu plan`/`apply`, with a token made per run ([0053]). Apps' email moves from AWS to Cloudflare Email Service; a sender's stored token is an exception to [0053], recorded for each sender ([0103]). How: [cloudflare-dns.md][cf-dns]. |
| **Azure** | A Bicep deployment stack in homelab's `azure/`, one stack per consumer; an Entra object comes from a script Eddie runs ([0098]) | Never the portal ([0098]). Names `app-…` or `iac-…` and the same four tags as AWS; a stack denies deletion and never deletes what a template drops; one identity per job, scoped to it, with a certificate generated where it's used, never a secret in a template; shared keys off ([0098], [0099]). Azure holds the file server's offsite backup vault, which no cleanup touches, and the app platform's whole-server database backup ([0099]); apps' own backups go there too, one stack and one identity per app and environment ([0103]); the working emergency admin accounts this waited for exist, so apps' own data may move there ([0098], [0106]). Administrators can't reset their own passwords; another admin, or an emergency account, does ([0107]). One tenant, which is also the identity provider for Eddie's mail and the tailnet's sign-in; admin through just-in-time elevation (PIM); everyday access is read-only; only Eddie runs `az`; no tenant, subscription, object or application ID in any file ([0097]). |
| **A language model** | OpenRouter's organisation, held as code in homelab's `openrouter/` (`organisation.yml`, OpenTofu), never its dashboard and never a personal account ([0110]) | An app's keys sit in its workspace, one per app and environment (`<app>-<env>`), each with a daily limit (staging's never above production's; a dev key may be higher) and an expiry (a year; dev keys, held in 1Password, 90 days). Eddie makes a key with homelab's `new-key.sh`, which writes it straight into the stack's SOPS file, and OpenTofu adopts it, never creates it, so no key is in state. The models a stack names must be on its workspace's or app's list, changed in the same PR (checked in CI). One baseline everywhere: no training on prompts, zero data retention, secrets blocked; any data region. Only Eddie runs `tofu` and `new-key.sh`, with the read/write management key from 1Password through `op run` ([0110]). The balance and every key's spend reach Grafana through a separate read-only key and alert before the credit runs out ([0109]). How: [openrouter-organisation.md][or-org]. |
| **Being reachable** | Internal names under `edwardjenseninternal.com` or an app's own zone, and `-ts` names over the tailnet | Nothing on the app platform is public, and it sends no HSTS ([0048]). A public endpoint is its own decision ([0071]), and once it exists it's probed for uptime (Monitoring below, [0115]). Check public DNS through a public resolver (`dig @1.1.1.1`); internal zones are split-horizon. |
| **The tailnet** | homelab's `tailscale/policy.hujson`, by PR only | CI has **no** tailnet access ([0092]). A new tag or grant is Eddie's deliberate decision, with tests ([0036]). Users sign in through the Azure tenant ([0097]). |
| **Backups** | **An app that keeps files:** its own engine for its database and files together, on a schedule set in its stack (a cron line for a new app), to its own Azure Blob storage ([0103], [0105]). **A database-only app:** none of its own; the platform's whole-server backup holds its database ([0105]) | Every app's data has an offsite backup it can be restored from ([0004], [0039], [0105]). The platform's rules judge each backup's metrics (a failed run and two cycles without a new backup are *Today*, three cycles *Urgent*), so it needs no Healthchecks check ([0096]). No real data goes in until a backup holding it has landed and been restored. |
| **Anything scheduled** | An app's schedule: a cron line in its stack's settings, not code ([0072]). A host's: a systemd timer from its Ansible role | Nightly work goes on the nightly timeline ([0066]): app backups 00:15–00:55 Central; a weekly staging refresh takes a Sunday slot from 08:00, a daily one its own slot ([0072]); nothing new 02:00–02:59; never the host-patching slot 01:00–01:40. Fixed points on it: the deploy agent polls hourly at :05, never at 01:05 or 02:05 ([0094]), and each host applies main to itself at 20:10 ([0095]). How: [maintenance-windows.md][windows]. |
| **Monitoring** | homelab's `monitoring/`, the permanent source of truth ([0042]) | **Grafana judges from data; Healthchecks.io only says "no contact"** ([0096]). Alert rules are code, in two tiers by severity (Urgent: loud, evidence of real damage now; Today: silent), never alert on a lost connection (a query error keeps a rule's state), and say what to do. A check (`monitoring/healthchecks/checks.yml`, [0044]) is only for a job with no metrics, a host's liveness and the watchdog, with a grace of at least one period, so a missing ping alerts only after the next run is also missing. An app's `/metrics` follows the metrics standard and is scraped from `monitoring/victoriametrics/scrape.yml` ([0059]); a periodic job exports its last success, its last result and a stale-after gauge. Dashboards go in the area folders ([0085]). Whether a public address is up is probed every minute from the monitoring host, one target per URL with a tier; a rule fires only while an unrelated canary site still answers, so the monitoring host losing its own link is lost contact, never an alert. Only a public site down for 5 minutes is Urgent ([0115]). The one alert outside Grafana is a sign-in on an emergency admin account, from the identity provider's own monitoring, so it works with the homelab down ([0106]). |
| **Cost** | homelab's `monitoring/costs/apps.yml` | Count only what the app consumes on its own; overhead is never split ([0057]). |
| **Dependencies** | Dependabot in each repo; homelab's Dependabot for production pins | Not Renovate, and no second bot ([0030]). How: [dependency-updates.md][dep-pattern]. |
| **Retirement** | homelab's [retire-an-app.md][retire] | Record why and what it taught; a stopped app's credentials stop working, even if it may return ([0015]). |

## Counter-patterns: never introduce these

- CI that deploys, SSHes into a server or joins the tailnet ([0092]); a production compose file in an app repo; `:latest` or an unpinned image in production ([0031], [0034]).
- A database container holding production data ([0005]); staging with any access to production's database beyond reading it ([0104]).
- Runtime secrets in GitHub or a committed `.env`; a secret in a CloudFormation template or a workflow's `run:` line ([0029]).
- Anything new in AWS ([0103]). Anything made by hand in the AWS console, the Cloudflare dashboard or the Azure portal; a resource without its tags or name prefix; an account, tenant or subscription ID in a file; one IAM user shared between jobs ([0050], [0052], [0057], [0067], [0097], [0098]).
- A new hosting platform, SaaS, scheduler host, monitoring tool, secret store or dependency bot without a decision; a third party with write access to homelab-infrastructure ([0030]). A production pin that merges itself ([0108]).
- An OpenRouter key made in its dashboard, in a personal account or by OpenTofu; a key without a limit or an expiry; a model a stack uses that isn't on its workspace's list ([0110]).
- Nightly work outside its window on the timeline, or an app's schedule hard-coded in code ([0066], [0072]).
- Data with no offsite backup; an app's files with no backup engine of the app's own; a backup that has never been restored ([0004], [0105]).
- An alert that needs no action; a Healthchecks check for something a rule can judge from metrics; an alert on one missed run or on a lost connection; an alert with no tier ([0044], [0096]). Defaults that name real resources.

## Adding an app, in order

1. Its name in [infrastructure-tags.md][tags] (homelab PR).
2. The repo, from `github-baselines` (`scripts/sync-baseline.sh --seed --kind app`).
3. A homelab issue for its hosting, then homelab PRs for: its `app-<app>-*` Azure stacks ([0103]); `stacks/<app>/` (awaiting its first image); its DNS records; its database entry; its scrape job, alert rules (and a Healthchecks check only for a job with no metrics), an uptime probe if it has a public address ([0115]), and cost lines; its Dependabot coverage; if it calls a model, its OpenRouter keys and model list ([0110]).
4. In the app repo: the image, `/api/health`, `/metrics`, `APP_ENV`, its own backup if it keeps files ([`app-development.md`](https://github.com/edwardjensen/github-baselines/blob/main/baseline/.baseline/app-development.md), app repos only). The GHCR package grants homelab-infrastructure Read.
5. The first backup holding its data taken and restored (the whole-server one, for a database-only app); only then real data.

[homelab]: https://github.com/edwardjensen/homelab-infrastructure
[hosts]: https://github.com/edwardjensen/homelab-infrastructure/tree/main/docs/hosts
[apps]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/applications/index.md
[tags]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/applications/infrastructure-tags.md
[add-app]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/runbooks/add-an-app.md
[retire]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/runbooks/retire-an-app.md
[windows]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/runbooks/maintenance-windows.md
[aws-access]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/runbooks/aws-access.md
[cf-dns]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/runbooks/cloudflare-dns.md
[dep-pattern]: https://github.com/edwardjensen/github-baselines/blob/main/patterns/dependency-updates.md
[or-org]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/runbooks/openrouter-organisation.md
[0004]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0004-per-app-database-backups.md
[0005]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0005-host-postgresql-unix-socket.md
[0007]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0007-docker-compose-not-kubernetes.md
[0014]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0014-as2-pull-based-gitops.md
[0015]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0015-silly-app-test-bed.md
[0024]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0024-as2-postgresql.md
[0025]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0025-as2-container-isolation.md
[0027]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0027-sops-age-in-1password.md
[0028]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0028-as2-traefik-and-doco-cd.md
[0029]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0029-app-secrets-in-sops.md
[0030]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0030-dependabot-not-renovate.md
[0031]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0031-environment-promotion-on-as2.md
[0034]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0034-push-sensitive-staging-and-dev-window.md
[0035]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0035-silly-apps-may-run-production-on-main.md
[0036]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0036-tailnet-policy-in-homelab-infrastructure.md
[0039]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0039-vms-backed-up-by-wsb-apps-own-data.md
[0042]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0042-monitoring-folder-source-of-truth.md
[0044]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0044-healthchecks-and-pushover-alerting.md
[0048]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0048-no-hsts-on-as2.md
[0050]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0050-new-aws-resources-from-code.md
[0051]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0051-aws-as-code-with-cloudformation.md
[0052]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0052-aws-ground-rules.md
[0053]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0053-cloudflare-ground-rules.md
[0054]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0054-aws-app-and-iac-name-prefixes.md
[0057]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0057-cost-by-application.md
[0059]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0059-scrape-prometheus-endpoints-with-victoriametrics.md
[0066]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0066-maintenance-windows.md
[0067]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0067-cloudflare-dns-as-code-with-opentofu.md
[0068]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0068-as2-keeps-its-scoped-dns01-token.md
[0069]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0069-mail-policy-on-every-domain.md
[0071]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0071-stockpot-mcp-reachable-from-claude-ai.md
[0072]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0072-stockpot-backup-and-sync-schedules-as-settings.md
[0073]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0073-static-ip-egress-front-door.md
[0077]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0077-whole-server-postgresql-backup-beside-apps.md
[0079]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0079-eddie-signs-in-as-a-restrained-iam-user.md
[0080]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0080-smb-for-scanners-through-traefik-on-a-dedicated-address.md
[0085]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0085-grafana-folders-shared-by-dashboards-and-alerts.md
[0088]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0088-cms-migrates-in-its-entrypoint.md
[0091]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0091-container-memory-no-swap-staging-yields.md
[0092]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0092-the-tailnet-gives-ci-no-access.md
[0032]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0032-crm-first-database-app-on-as2.md
[0089]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0089-cms-production-moves-to-as2-on-the-entrypoint.md
[0094]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0094-doco-cd-polls-hourly-clear-of-the-windows.md
[0095]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0095-hosts-apply-main-daily-with-ansible-pull.md
[0096]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0096-alerts-grafana-judges-healthchecks-listens.md
[0097]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0097-azure-ground-rules.md
[0098]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0098-azure-as-code-with-bicep-deployment-stacks.md
[0099]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0099-postgresql-backup-moves-to-azure-blob.md
[0100]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0100-folio-suite-on-the-app-platform.md
[0103]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0103-leave-aws-backups-to-azure-email-to-cloudflare.md
[0104]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0104-staging-reads-production-database-through-a-reader-grant.md
[0105]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0105-database-only-apps-rely-on-the-whole-server-backup.md
[0106]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0106-breakglass-signin-alert-from-azure-monitor.md
[0107]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0107-admins-without-self-service-password-reset.md
[0108]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0108-own-app-bumps-wait-for-eddie.md
[0109]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0109-openrouter-balance-monitoring.md
[0110]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0110-openrouter-organisation-as-code.md
[0115]: https://github.com/edwardjensen/homelab-infrastructure/blob/main/docs/decisions/0115-uptime-probed-from-the-monitoring-vm.md
