# SETUP — a new workstation, from scratch to your first story

Goal: a clean Windows laptop that can run a development story end to end through Claude Code. Budget about 45 minutes the first
time. `RUNBOOK-Windows.md` is the older walkthrough for a first SLA and business rule; this file is the handover path for an existing
client repo. macOS and Linux notes are at the end of each step.

Run `bash bin/doctor` at any point. It checks everything below, prints what is wrong, changes nothing and never prints a secret.

---

## 0. What you need before you start

| You need | From |
|---|---|
| Your own Claude account (Pro, Max, Team or Enterprise) | Your organisation. Do not use someone else's sign-in. |
| Read and write access to this repo's remote | The repo owner (the URL, plus a Git credential for you) |
| An OAuth client on the target instance, mapped to **your own** integration user | An instance admin (step 5) |
| The target instance short name (for this repo: `tsystemsinternationalgmbhdemo19`) | The repo owner |

Why your own integration user and OAuth client: the pinned update set is stored on the instance against the integration user, so
two people sharing one user overwrite each other's pinned update set; the audit trail stops saying who did what; and one lost
laptop means rotating credentials for everybody.

## 1. Install the tools

PowerShell, as a normal user:

```powershell
winget install --id Git.Git -e
```
```powershell
winget install --id jqlang.jq -e
```
```powershell
winget install Python.Python.3.13
```

Close and reopen the terminal, then check:

```powershell
git --version
jq --version
python --version
curl --version
```

`bin/snow` is a bash script and needs bash 4+, `curl` and `jq`. Git for Windows supplies Git Bash; `curl` ships with Windows 10 and later.
Python 3.10+ is for `tools/run_story.py`, not for `bin/snow`.

*macOS or Linux:* `brew install jq python` or `sudo apt install jq curl python3 python3-pip git`. Everything else is the same.

## 2. Install Claude Code

Pick one. The commands change over time, so confirm them against the official Claude Code documentation.

- **Native installer (PowerShell):** `irm https://claude.ai/install.ps1 | iex`
- **WinGet:** `winget install Anthropic.ClaudeCode`
- **npm (needs Node.js 18+):** `npm install -g @anthropic-ai/claude-code`
- **Claude desktop app** (it has a Code tab): download from claude.ai/download.

Claude Code on Windows runs shell commands through Git Bash. If it ever says it *requires git-bash*, point it at the shell and restart the terminal:

```powershell
setx CLAUDE_CODE_GIT_BASH_PATH "C:\Program Files\Git\bin\bash.exe"
```

Sign in with your own account the first time you start it.

## 3. Get the repo

```powershell
git clone <repo-url> D:\work\demo19
```
```powershell
cd D:\work\demo19
```
```powershell
git config user.name "Your Name"
```
```powershell
git config user.email "you@company.com"
```

`.gitattributes` forces LF line endings, which keeps `bin/snow` working on Windows. Do not change it. Keep the path free of spaces if you can.

## 4. Install the tools' Python dependency

```powershell
python -m pip install -r tools/requirements.txt
```

## 5. Credentials: the OAuth client and `.env`

**An instance admin does this once per developer** (the only clicking in the platform UI):

1. In the instance, open System OAuth, then Application Registry.
2. New, then "Create an OAuth API endpoint for external clients".
3. Name it `SnowVibe Agent - <your name>`. Save, reopen it, and copy the Client ID and Client Secret.
4. Set the grant type to Client Credentials and set the OAuth application user to your integration user.

This instance enforces MFA, so OAuth is the only working path; basic authentication does not work here. Which roles the integration
user needs is a decision for whoever owns the instance. The stories use the Table API, the Service Catalog order API and the Flow
Designer processflow API. `CLAUDE.md` says never to grant `admin` or `security_admin`; agree the minimum set with the instance owner.

**You then create `.env`** (git-ignored, never committed, never pasted into chat or email):

```bash
cp .env.example .env
```

| Variable | Value |
|---|---|
| `SN_INSTANCE` | the short name only, for example `tsystemsinternationalgmbhdemo19` |
| `SN_AGENT_USER` | your integration user's `user_name` |
| `SN_CLIENT_ID`, `SN_CLIENT_SECRET` | from the OAuth client |
| `SN_PROD_PATTERN` | keep the quotes, for example `"prod|prd|production"` |

Never export `SNOW_ALLOW_PROD`. Production is human-only.

## 6. Claude Code project settings (recommended)

Create `.claude/settings.json` in the repo and commit it, so nobody's Claude can bypass the hard rules in `CLAUDE.md`:

```json
{
  "permissions": {
    "deny": ["Bash(curl:*)", "Read(./.env)", "Read(./.snow/.token)"]
  }
}
```

This blocks direct `curl` calls (rule 1: all instance access goes through `bin/snow`) and stops Claude reading your secrets.
`bin/snow` itself still works, because it runs as `bash bin/snow`. In the CLI, `/permissions` shows the effective rules.

## 7. Check the workstation

```powershell
bash bin/doctor
```

Fix every `[FAIL]`. `[WARN]` lines are advice (no git remote yet, uncommitted files, no `.claude/settings.json`). Then prove update-set
capture works for your user, because everything downstream depends on it:

```bash
bash bin/snow us create "SETUP-$(date +%Y%m%d)-smoke" "setup smoke test"
```
```bash
bash bin/snow prop set snowvibe.setup.smoke hello
```
```bash
bash bin/snow us contents <the sys_id printed by us create>
```

The update set must hold one `sys_properties` row. If it is empty, stop: update-set capture is not working for this user.

## 8. Your first story (do this on a sandbox instance, not the client)

Put a story file in `Open_Stories/` (named `EPIC_<n>_STORY_<nnn>_<name>.md`), open Claude Code in the repo folder and say:

> work EPIC_9_STORY_001_&lt;name&gt;

The run follows these gates; nothing is built until you approve:

| Step | What happens | Command behind it | You |
|---|---|---|---|
| 0 | Parameters and colour contrast checked | `tools/run_story.py <story> validate` | read the result |
| 1 | Read-only discovery, Grounding Report | `... discover` | reply **approve defaults** |
| 2 | Plan with parameter echo, contrast table, variable table | `... plan` (portal stories) | reply **approve the plan** |
| 3 | Build, one update set per stage | `... build --stage all --approved` | wait; a failure stops the run |
| 4 | Verify from data, Instance Scan | `... verify --scan` | read the result |
| 5 | Config records, story moved to `Completed_Stories/` | `... configs`, `... complete` | review, then say **commit these files** |

You can run any command yourself. `python tools/run_story.py <story> build --stage all --dry-run` rehearses a build against the live
instance and creates nothing. See `tools/README.md` for the options and what the tools refuse to do.

Portal stories also need three illustration SVGs in `config/images/` before the pages stage. Claude draws them; a person has to look at them.

## 9. Two laptops, one repo

- **Sync through Git.** Pull before you start, push when you finish.
- **One integration user per laptop**, or never run both at once (the pinned update set is per user).
- **Per machine, not in Git:** `.env`, `.snow/.token`, `.snow/audit.jsonl`, `.snow/runs/`, and Claude's memory notes. Anything the next
  developer must know belongs in `CLAUDE.md` or `FRAMEWORK.md`.

## 10. When something goes wrong

| Symptom | Cause and fix |
|---|---|
| `could not resolve host` | Temporary network or DNS drop. Retry; nothing was written. |
| `requires git-bash` | Set `CLAUDE_CODE_GIT_BASH_PATH` (step 2) and restart the terminal. |
| `$'\r': command not found` | CRLF line endings. Re-clone, or `sed -i 's/\r$//' bin/snow`. |
| `jq: command not found` | The terminal was not restarted after installing. |
| `SN_INSTANCE not set` | `.env` missing from the repo root. |
| `OAuth failed` | The grant type is not Client Credentials, or no user is mapped on the OAuth client. |
| `REFUSED: no update set pinned` | Expected. `bash bin/snow us create "<name>"`. |
| `REFUSED: table 'x' is not in the allowlist` | Expected. Ask before adding the table to `.snow/allowlist.txt`. |
| HTTP 403 on a write | Your integration user lacks a role, or the table is protected. |
| HTTP 502 on a personal developer instance | The instance is hibernating; wake it from developer.servicenow.com. |
| `bin/doctor` says the pinned update set is `Default` | Create a story update set before any write; `Default` captures nothing useful. |

## 11. Retiring a laptop

Rotate or delete that laptop's OAuth client secret, delete `.env` and `.snow/.token`, and sign out of Claude Code.

## 12. Updating the framework in a client repo (maintainers)

The framework (`bin/snow`, `bin/doctor`, `tools/`, `SETUP.md`, `FRAMEWORK.md`, `RUNBOOK-Windows.md`, `PORTAL_PLAYBOOK.md`) lives in its own
repo, `snowvibe-framework`. Each client repo has its own copy. To bring a client repo up to date:

```bash
git clone <framework-repo-url> ../snowvibe-framework
```
```bash
python tools/sync_framework.py --source ../snowvibe-framework
```
```bash
python tools/sync_framework.py --source ../snowvibe-framework --apply
```

The first command shows what would change and writes nothing. Only the framework's files are copied: `CLAUDE.md`, `.env`,
`.snow/allowlist.txt`, `config/`, `src/` and the stories are never touched. A file someone edited in the client repo since the last sync
is listed as a conflict and skipped; `--force` overwrites it. If the allowlist lacks a table the tools write, the sync reports it and
leaves the decision to you. Afterwards run `python -m unittest discover -s tools/tests`, `bash bin/doctor`, and commit `.snowvibe-version`
together with the changes. Improvements to the framework are made in the framework repo and tagged, never directly in a client copy.
