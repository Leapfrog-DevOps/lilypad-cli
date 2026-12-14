# Lilypad command reference

| Command | What it does | Who |
|---|---|---|
| `lilypad auth <email> [--new]` | Emails your 30-day key: the current one again while valid, else a new one. `--new` replaces it (old copies stop working). 1/min per email. | Anyone |
| `lilypad login <key>` | Saves key to `~/.config/lilypad/key` (mode 600). Local only. | Local |
| `lilypad logout` | Deletes saved key. Local only. | Local |
| `lilypad whoami` | Your email, key expiry, role (user, sales, elite, admin) and active-demo cap. | Any valid key |
| `lilypad list [--client C]` | Demos not yet destroyed (set up, building, live, failed) with client, owner, status, expiry and estimated monthly cost (`data[].monthlyCost`) plus a total; optionally one client's. | Any valid key |
| `lilypad setup [<name>] [--conf FILE] [--repo <url>] [opts]` | Saves demo config. No deploy. Rerun replaces whole config. | Anyone for new/destroyed name (fresh record, GitHub access required, creator too); creator after |
| `lilypad create <name>` (alias `deploy`) | Builds repo, creates stack. Also deploys an UNDEPLOYED (expired or undeployed) project again: no setup needed, latest commit, new 30-day lifetime. Async. | Creator or admin |
| `lilypad setup --sample` | Prints a documented sample conf file (`> demoproject.conf`). Local only. | Local |
| `lilypad redeploy <name>` | Rebuilds latest commit, rolls service, applies `setup` edits; also retries a FAILED demo (builds and creates it again). Async. | Creator or admin |
| `lilypad status <name>` | State, URL, owner, commit, size, expiry, estimated cost (`data.cost`: monthly, daily, soFar), total requests (`data.requests`: total, since; null before deploy), task counts, settled flag; a failed demo adds a `Last failure:` line (`data.lastFailure`) with the cause. | Creator or admin |
| `lilypad logs <name> [lines]` | The running app's container logs. Default 50, max 500. | Creator or admin |
| `lilypad build-logs <name> [lines]` | The latest build's log (running, succeeded or failed) and its status. Default 50, max 500. | Creator or admin |
| `lilypad metrics <name>` | Requests from the load balancer: `data.requests` (`1h`, `24h`, `7d`, `total`), `codes` (`2xx`, `4xx`, `5xx` app errors only), `latencyMs` (`p50`, `p95` over 24h, null with no traffic), `lastRequestAt` (null if none), `since`, `asOf`. No `requests` key before the demo is deployed. ~2 min lag; requests, not unique visitors. | Creator or admin |
| `lilypad shared <name>` | The repo's `SHARED.md` as the last successful deploy captured it: `message` is the markdown itself, `data.markdown`, `sha`, `commit`, `capturedAt` (all "" when the repo has none; `message` then says where to add one). Read-only. `status` carries only `data.hasShared`. | Creator or admin |
| `lilypad history <name> [lines]` | The project's event log, newest first: `data.events[]` of `{at, type, by, detail}` (`by` is an email or `schedule`), `data.total`. Types: setup, setup-updated, deploy-started, build-failed, live, deploy-failed, redeploy-started, redeployed, redeploy-failed, extended, pinned, unpinned, expiry-warned, undeploy-started, undeployed, expired, destroy-started. Default 20, max 100 (the log keeps 100). Read-only. | Creator or admin |
| `lilypad extend <name>` | Expiry = now + 30 days; 90-day cap per deployment. Async. | Creator or admin |
| `lilypad undeploy <name>` | Takes a RUNNING demo offline: deletes stack and images, keeps the project (settings, GitHub access, address, SHARED.md notes, history). Status becomes UNDEPLOYED; `create` deploys it again. Kept 90 days after its last use, then released. Not counted toward the cap. Async. Refused (409) when not deployed or pinned. | Creator or admin |
| `lilypad destroy <name>` | Deletes everything: stack, images and the project (settings, GitHub access, notes, history); frees the name. Irreversible. Async. Refused (409) for a pinned demo. Use `undeploy` to keep the project. | Creator or admin |
| `lilypad pin <name>` / `lilypad unpin <name>` | Permanent: no expiry, not destroyable, not counted toward cap; redeploy keeps it. `unpin` = back to 30 days. RUNNING only. Async. | Admin |
| `lilypad config url <URL>` | Saves the platform URL (https only). Local only. | Local |
| `lilypad update` | Reinstalls the latest CLI; key and URL kept. | Local |
| `lilypad '<json>'` / `lilypad -` | Raw JSON body from argument or stdin. | Per action |

Read just the text of a reply: `lilypad status <name> | jq -r .message`. Structured detail is under `.data`.

## setup options

| Option | Default | Notes |
|---|---|---|
| `--repo <url>` | required | `https://github.com/<org>/<repo>` |
| `--client <c>` | none | 1-20 chars `[a-z0-9-]`. Address becomes `<name>-<client>`, tag `Client`. Fixed once deployed; omit on rerun to keep. |
| `--branch <name>` | `main` | |
| `--port <n>` | `8080` | 1-65535 |
| `--health <path>` | `/` | Must return 200-399 with no login |
| `--size <s>` | `tiny` | tiny, small, medium, large (admin only) |
| `--env-file <file>` | none | `KEY=VALUE` per line, keys `[A-Z_][A-Z0-9_]*`. Omit to clear. |
| `--notes <text>` | keep stored | Free-text notes, up to 1000 chars, `\n` for a line break. Omit to keep; `--notes ""` clears. Full in `status` (`data.notes`), 40-char preview in `list`. Not for secrets. |

Conf file: `lilypad setup --conf demoproject.conf`. `.env` style, one `KEY=VALUE` per line, `#` comments, quotes allowed. Keys: `NAME`, `REPO`, `CLIENT`, `BRANCH`, `PORT`, `HEALTH`, `SIZE`, `ENV_FILE`, `NOTES` (same as the options; relative `ENV_FILE` is relative to the conf file). Options on the command line override the file; `<name>` overrides `NAME`. Parsed as text, never run; unknown or repeated keys are errors with the line number. GitHub access is not a conf key.

GitHub access: `$GITHUB_AUTH` (alias `$GITHUB_PAT`) or hidden prompt (TTY only). Never an option. Value is one of: `public`; a deploy key private-key file path (CLI sends the file text; `.pub` refused; no passphrase); a fine-grained PAT. Raw JSON takes the same in `githubPat` (key text, any newline layout). `status` data shows `githubAuth`: `pat`, `deploy-key` or `public`.

## Raw JSON API

POST to the platform URL, header `X-Lilypad-Key: <key>`, body `{"action": "...", "name": "...", "args": {...}}`.

```bash
lilypad '{"action":"logs","name":"acme-poc","args":{"lines":100}}'
jq -Rs '{action:"setup",name:"acme-poc",args:{repoUrl:"https://github.com/org/repo",githubPat:"...",env:.}}' demo.env | lilypad -
```

Setup `args` keys: `repoUrl`, `branch`, `port`, `healthPath`, `size`, `env` (file text), `githubPat`. Use stdin (`-`) whenever the body holds a secret.

## Environment variables

| Variable | Purpose |
|---|---|
| `LILYPAD_KEY` | Key instead of saved file (CI, sandboxes) |
| `LILYPAD_URL` | Platform URL (overrides the saved one) |
| `LILYPAD_EMAIL_DOMAIN` | Allowed email domain for `auth` |
| `LILYPAD_CONFIG_DIR` | PowerShell CLI: config directory (default `%APPDATA%\lilypad`) |
| `GITHUB_AUTH` | GitHub access for `setup`: PAT, deploy key file path, or `public` (`GITHUB_PAT` is an alias) |
| `XDG_CONFIG_HOME` | Moves key and URL files (default `~/.config`) |

## Lifecycle

setup, create, BUILDING (3-5 min), DEPLOYING (2-5 min), RUNNING, day 27 warning email, day 30 expiry: UNDEPLOYING, then UNDEPLOYED (offline; the project, its settings and its name stay, and the creator gets an email). `undeploy` does the same on request. From UNDEPLOYED, `create` deploys it again with no new setup, `setup` edits it, `destroy` deletes it. An UNDEPLOYED project nobody uses for 90 days is released (DESTROYED). `destroy` goes DESTROYING, then DESTROYED. A destroyed name is free for anyone, the old creator included: `setup` replaces the old record and needs the PAT again, and `create` needs that new `setup` first. A name that never went live is released after 30 days without update.
