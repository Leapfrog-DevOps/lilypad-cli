---
name: lilypad
description: Deploy and manage disposable demos on the Lilypad self-serve demo platform with the installed `lilypad` CLI. Use when the user wants to turn a GitHub repo into a live demo, or to authenticate, set up, create, redeploy, check status, read app or build logs, see request metrics, read a demo's SHARED.md notes, extend, list or destroy a Lilypad demo, or mentions Lilypad, an `lpk_` key, or `lilypad` commands.
---

# Lilypad

Lilypad builds a GitHub repo (needs a `Dockerfile`) and serves it at a public URL under the platform's demo domain (`{name}.<domain>`, or `{name}-{client}.<domain>` when a client is given). Demos expire after 30 days: the demo is undeployed (offline) and the project stays, so `lilypad create <name>` deploys it again. This skill drives the platform through the `lilypad` command on PATH (install: see the lilypad-cli README). On Windows it is `lilypad.cmd` (PowerShell CLI).

## Before any command

1. `lilypad` must be on PATH: check `command -v lilypad` (Windows: `Get-Command lilypad`). If missing, tell the user to install it from the lilypad-cli README. Do not install it yourself from an unverified source.
2. **URL**: the CLI reads the platform URL from `LILYPAD_URL` or the file saved by the installer (`lilypad config url <URL>`).
   - If a command says "no platform URL configured", **ask the user** for the URL (see "Asking the user for input"), then have them run `lilypad config url <URL>` themselves, or `export LILYPAD_URL=...` for the session.
   - Never guess or invent a URL, and never search the machine or the internet for one.
3. **Key**: `LILYPAD_KEY` env var, else `~/.config/lilypad/key`. Missing or HTTP 401: do the auth flow below.
4. In a restricted sandbox, if `curl` to the URL fails (network blocked), stop and tell the user to run the commands locally. Do not invent results.

## Asking the user for input

Never guess a missing value. For every input the user must supply, ask one question that offers a **default option first** (marked "(Recommended)" when a default exists) plus manual input. In Claude Code use AskUserQuestion (user types manual values under "Other"; batch up to 4 questions per call). In Claude.ai ask in chat: state the default and say "or type your own". Skip a question when the user already gave the value.

| Input | Default option | Manual input |
|---|---|---|
| Platform URL | value already configured, if any | paste URL |
| Email for `auth` | email from context if known | type `@lftechnology.com` address |
| Key (`lpk_...`) | "I already ran `lilypad login`" | paste key (or run `login` themselves) |
| Demo name (project) | repo name, lowercased, invalid chars to `-`, if it passes the name rule | type name |
| Client | none | type client slug (e.g. `acme`) |
| Repo URL | git remote `origin` of the current repo, if GitHub | type `https://github.com/<org>/<repo>` |
| Branch | `main` | type branch |
| Port | `8080` | type 1-65535 |
| Health path | `/` | type path |
| Size | `tiny` | small / medium / large (admin only) |
| Env file | none | type file path |
| Log lines | `50` | type 1-500 |
| GitHub access | "Public repo (no credential)" if the repo is public, else "Deploy key file (Recommended)" | "`GITHUB_AUTH`/`GITHUB_PAT` was exported before launch"; "PAT is on my clipboard" (run via `pbpaste`); "I will run setup myself". Only list options that fit. Question text adds: "Or type a PAT under Other (not recommended: it stays in the transcript)". Typing under Other is the manual input. |
| Confirm destroy / redeploy | "Cancel" | "Yes, proceed" |

Ask for the destructive confirmation with the safe option as the default. Ask once per workflow, not once per command.

## Auth flow (identity is a verified email)

```bash
lilypad auth you@lftechnology.com   # emails a 30-day key; exact @lftechnology.com, no "+" aliases
lilypad login lpk_...               # saves key, mode 600
lilypad whoami
```

- After `auth` succeeds, tell the user: the key arrives within a minute from "Lilypad", subject "Your Lilypad access key". **Check the spam/junk folder too** if it is not in the inbox. If still missing after a few minutes, wait out the 1-minute limit and run `auth` again (it sends the same key again while it is valid).
- The user must read the key from the email and give it to you (or run `login` themselves). Never invent or guess one.
- Never print, echo, log or repeat the key, any PAT or any private key back. Never `cat` a deploy key file. Pass keys through env or the saved file, never as part of a visible message.
- `auth` emails the current key again while it is valid, so copies on other machines keep working; an expired key gets a new one. `auth --new <email>` replaces the key at once: every saved copy stops working. Use `--new` only when the user asks for a new key or says the key leaked. 1 email per address per minute.
- The CLI rejects any address that is not a plain `@lftechnology.com` one (other domains, `+` aliases, subdomains) before contacting the platform. Check the address yourself first and ask the user for their company email instead of trying a personal one.

## Deploy workflow

1. `lilypad setup <name> --repo https://github.com/<org>/<repo> [--client C] [--branch B] [--port N] [--health /path] [--size tiny|small|medium|large] [--env-file FILE] [--notes TEXT]`
   - **Conf file**: with several options, offer to write them to a `demoproject.conf` (`.env` style: `NAME REPO CLIENT BRANCH PORT HEALTH SIZE ENV_FILE NOTES`; `lilypad setup --sample` prints a template) and run `lilypad setup --conf demoproject.conf`. Command-line options override the file. **Never put GitHub access or any secret in it**: it is not a conf key and the CLI rejects it.
   - Saves config only. Rerunning **replaces the whole config**: repeat every option to keep it. Omitting `--env-file` clears env vars. Omitting `--notes` keeps the stored notes (`--notes ""` clears; up to 1000 chars, no secrets). Omitting `--client` keeps the stored client; the client is fixed once deployed (destroy and set up again to change it).
   - **GitHub access**, one of three; the platform works out which. Read from `$GITHUB_AUTH` (alias `$GITHUB_PAT`) or a hidden prompt, never an option. Needed on first setup and on any setup of a destroyed name, even your own. Blank on rerun of a live demo keeps the stored one; a new value switches kind. `status` shows the kind as `githubAuth`.
     - `public`: public repo, no credential. Not a secret: `GITHUB_AUTH=public lilypad setup ...` is fine in a command.
     - **Deploy key** (private repos, preferred for agents): a key file path is not a secret, so `GITHUB_AUTH=~/.ssh/lilypad_<name> lilypad setup ...` is fine in a command. The CLI reads the file. To make one: `ssh-keygen -t ed25519 -N "" -f ~/.ssh/lilypad_<name>`, then the user adds the `.pub` (safe to show) under the repo's Settings > Deploy keys with write access off. No passphrase. Never read or print the private file.
     - **PAT**: fine-grained, read-only Contents on that one repo.
   - A prompt cannot run in an agent shell, and env set in one Bash call does not persist to the next. Do not ask the user to paste a PAT or private key into chat, and never put a literal one in a command (it lands in the transcript). Ways to supply a PAT:
     1. User exports `GITHUB_AUTH` (or `GITHUB_PAT`) in their terminal, then launches Claude Code from that shell. Check with `[ -n "${GITHUB_AUTH:-${GITHUB_PAT:-}}" ] && echo set`, never print it.
     2. User copies the PAT to the clipboard and runs `! GITHUB_AUTH=$(pbpaste) lilypad setup <name> --repo ...` (macOS; `xclip -o` / `wl-paste` on Linux).
     3. **Paste in chat (not recommended).** Not a listed option: it is the manual input (Other) of the PAT question, and the question text says it is not recommended because the PAT stays in the transcript. If the user types a PAT there (or in chat), send it only through a stdin heredoc, never as an argument or env prefix (visible in `ps`):
        ```bash
        lilypad - <<'EOF'
        {"action":"setup","name":"<name>","args":{"repoUrl":"<url>","githubPat":"<pat>"}}
        EOF
        ```
        Add the other `setup` args (client, branch, port, healthPath, size) to the same JSON; for env vars, merge file text with `jq -c --rawfile env FILE '.args.env=$env' <<'EOF' | lilypad -`. Never repeat the PAT in later messages or files. Afterwards tell the user to revoke the token if the transcript is shared.
     4. Claude.ai has no user shell, so typing the PAT in chat is the only way there: say it is not recommended first, and suggest running `setup` locally instead.
2. `lilypad status <name> | jq -r .data.lastMessage` should say "Repo readable, Dockerfile found" (a deploy key says "Deploy key saved…": it is checked when the build clones). If token, "not public" or Dockerfile error, fix and rerun `setup`.
3. `lilypad create <name>` (alias `deploy`). Async. Then poll `lilypad status <name> | jq -r .message` about once a minute. BUILDING 3-5 min, DEPLOYING 2-5 min, then RUNNING with `Settled: yes`. Give the user the URL.
4. Changes: edit the conf file (or repeat all `setup` options) and rerun `setup`, then `lilypad redeploy <name>`.
5. Other: `lilypad logs <name> [lines]` (the running app's container logs) and `lilypad build-logs <name> [lines]` (the latest build: clone, docker build, push; running or finished), both default 50, max 500, kept 7 days; `lilypad extend <name>` (now + 30 days, 90-day lifetime cap), `lilypad list [--client C]`, `lilypad history <name> [lines]` (what happened to the project, newest first: deploys, failures, expiry; `data.events`), `lilypad undeploy <name>` (take it offline, keep the project; `create` deploys it again), `lilypad destroy <name>` (deletes everything, frees the name), admin-only `lilypad pin|unpin <name>` (permanent: no expiry, not undeployable or destroyable).
6. Usage: `lilypad metrics <name>` shows requests in the last hour, 24 hours, 7 days and in total, 2xx/4xx/app 5xx, response time p50/p95 over 24 hours and the last request (`data.requests`, `codes`, `latencyMs`, `lastRequestAt`); `status` shows only the total (`Requests:` line, `data.requests.total`). Use it when the user asks whether a demo is being used. About 2 minutes behind, counts requests not visitors, and app 5xx leave out the load balancer's own 502/503/504.
7. Cost: `status` shows the demo's estimated cost (`Cost:` line, `data.cost`: per month, per day and so far since it first went live, at list prices); `list` shows it per live demo plus a total. Quote it when the user asks what a demo costs; it is an estimate and leaves out the shared platform.
8. Notes: a repo may carry an optional `SHARED.md` at its root, on the deployed branch (logins, a walkthrough, known issues). Lilypad reads it on every successful `create`/`redeploy` (up to 32 KB) and shows it only to the creator and admins: `lilypad shared <name>` (raw text: `| jq -r .message`; `data.markdown`, `sha`, `commit`, `capturedAt`), the web client's Shared tab and `/lilypad shared` in Slack. Visitors of the demo never see it. No file is not an error (`message` says how to add one). Edits show after the next `redeploy`; `extend`, `pin`, `undeploy` and expiry keep the notes; `destroy` deletes them. When the user wants notes kept with a demo, suggest a SHARED.md and a redeploy; nothing in it they would not post in a team Slack channel.

Name rule: `^[a-z][a-z0-9-]{1,22}[a-z0-9]$` (3-24 chars). Reserved: www, api, admin, app, mail, status, help, test, core, dns.
Client rule (optional): `^[a-z0-9]([a-z0-9-]{0,18}[a-z0-9])?$` (1-20 chars). Commands still take the name, not `name-client`.
Sizes (CPU units / MiB): tiny 256/512 (default), small 512/1024, medium 1024/2048, large 2048/4096 (admin only).
Defaults: branch `main`, port `8080`, health `/` (must return 200-399 without login; add open `/health` if app is behind auth).

## Rules for the agent

- **Confirm before `destroy`** (irreversible: it deletes the project, its settings and history; offer `undeploy` when the user only wants it offline), before `undeploy` (takes a live demo offline), before `redeploy` on someone's live demo, before an admin's `create`/`redeploy` of a demo they don't own (name the owner from `status`), and before `create`/`redeploy` of a name the user has not named explicitly.
- `create`, `redeploy`, `extend`, `undeploy`, `destroy` are async: reply "accepted" only. Verify with `status`. Do not claim success until `status` shows RUNNING and `Settled: yes`, or UNDEPLOYED / DESTROYED.
- An UNDEPLOYED project (expired, or after `undeploy`) needs no new `setup`: `lilypad create <name>` deploys it again from the latest commit. It is kept 90 days after its last use (`list` shows `keptUntil`), then released. When a user says a demo "expired" or "is gone", check `status` first: it is usually UNDEPLOYED and one `create` away from being live again. `lilypad history <name>` shows what happened to it.
- Only the creator may `setup` (existing). Creator or admin may `create`, `redeploy`, `status`, `logs`, `build-logs`, `metrics`, `shared`, `history`, `extend`, `undeploy`, `destroy`; when an admin deploys someone else's demo, the creator gets a note. Max 5 active demos per person (25 for sales, 50 for elite and admins); `whoami` shows the role and cap.
- Env vars via `--env-file` are visible to the platform operators: no real secrets. 
- Platform adds no auth to demos. App's own job.
- Email arrives once per create/redeploy outcome, a reminder 3 days before expiry, and a notice when the demo expires and is undeployed.
- On FAILED, run `status` and quote its `Last failure:` line to the user before suggesting fixes. `redeploy` is allowed from FAILED (it builds and creates again).
- On errors, map via [references/troubleshooting.md](references/troubleshooting.md).

## Reference

- [references/commands.md](references/commands.md): every command, options, raw JSON API, env vars.
- [references/troubleshooting.md](references/troubleshooting.md): HTTP codes and common failures.
- Per-command help: `lilypad <command> --help`.
