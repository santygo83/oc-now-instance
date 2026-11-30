# Runbook — first two changes on Windows

**Goal:** from a clean Windows machine, create **one SLA definition** and **one business rule**
on a ServiceNow instance, entirely through Claude Code, both tracked in an update set and
both reversible. Budget ~30 minutes the first time, ~2 minutes every time after.

Nothing here touches the platform UI except to *look* at the result.

---

## 0. What you need

| | |
|---|---|
| A ServiceNow instance you can break | A free **Personal Developer Instance** — sign in at developer.servicenow.com and request one. Do **not** do your first run on a client instance. |
| Claude Code on Windows | Already installed. |
| Git for Windows | Claude Code on Windows runs shell commands through **Git Bash**, so this is required anyway. |
| `jq` | One command, below. |

---

## 1. Prerequisites (10 minutes, once)

Open **PowerShell** and run:

```powershell
winget install --id Git.Git -e
winget install --id jqlang.jq -e
```

Close and reopen the terminal, then confirm both are on PATH:

```powershell
git --version
jq --version
```

If Claude Code ever says *"requires git-bash"*, point it at the shell explicitly — set a
user environment variable and restart your terminal:

```powershell
setx CLAUDE_CODE_GIT_BASH_PATH "C:\Program Files\Git\bin\bash.exe"
```

> **WSL alternative.** If you already use WSL, run everything inside WSL instead —
> `sudo apt install jq curl` and skip the Git Bash notes. Both paths work; pick one and stay on it.

---

## 2. Put the repo on your machine

Unzip `snowvibe-starter.zip` somewhere sensible, e.g. `C:\dev\snowvibe`, then:

```powershell
cd D:\Cloud_Course\ServiceNow_Vibe_Coding\snowvibe-starter\snowvibe
git init
git add .
git commit -m "SnowVibe framework starter"
```

The `git init` matters. The repo is the rollback mechanism for code, not a nicety.

---

## 3. Credentials

### 3a. Create the OAuth client in ServiceNow (the UI, once — this is the only clicking)

1. In your instance, search the filter navigator for **Application Registry**
   (*System OAuth → Application Registry*).
2. **New → Create an OAuth API endpoint for external clients.**
3. Name: `SnowVibe Agent`. Save. Reopen it and copy the **Client ID** and **Client Secret**.
4. Set the grant type to **Client Credentials** and set the mapped **user** to the account
   you want the agent to act as. On a PDI that is `admin`; on a client instance it is your
   `svc.vibe.<project>` integration user.

> Client credentials for inbound OAuth is available from the **Washington DC** release
> onward. If your instance is older, use the basic-auth fallback below and only on a PDI.

### 3b. Write `.env`

In Git Bash, from the repo root:

```bash
cp .env.example .env
```

Edit `.env`:

```ini
SN_INSTANCE=dev123456          # just the short name, not the full URL
SN_AGENT_USER=admin            # the user_name the OAuth client maps to
SN_CLIENT_ID=<client id>
SN_CLIENT_SECRET=<client secret>
SN_PROD_PATTERN=prod|prd|production
```

Fallback if your release predates client credentials — **PDI only, never a client instance**:

```ini
SN_USER=admin
SN_PASS=<your PDI password>
```

`.env` is already in `.gitignore`. Confirm with `git status` that it does not appear.

---

## 4. Smoke test — do not skip this

```bash
chmod +x bin/snow
bin/snow auth test
```

Expected:

```
instance : dev123456
auth as  : admin
is prod  : no
updateset: none pinned
allowlist: 50 tables
```

Now prove that update set capture actually works for this user. **If this step fails,
nothing else in the framework is safe.**

```bash
bin/snow us create "DEMO-$(date +%Y%m%d)-smoke" "Smoke test"
bin/snow prop set snowvibe.smoke.test hello
bin/snow us contents <the sys_id printed by us create>
```

You should see one `sys_properties` row in the update set. If the set is empty, stop and
fix that before going further — everything downstream depends on it.

---

## 5. Open Claude Code in the repo

```powershell
cd D:\Cloud_Course\ServiceNow_Vibe_Coding\snowvibe-starter\snowvibe
claude
```

Claude Code reads `CLAUDE.md` automatically — that file is what makes it use `bin/snow`
instead of improvising curl calls. Save the three SnowVibe skills to your account first
(`servicenow-config`, `servicenow-dev`, `servicenow-release`) so they load on demand.

---

## 6. Task A — the SLA

### The prompt to paste

```
Create the P1 incident resolution SLA defined in config/06-sla.yaml.

Before you write anything:
- read an existing OOB SLA with `bin/snow query contract_sla "collection=incident" 3`
  and confirm the field names in my payload match what the instance actually uses
- confirm the schedule "8-5 weekdays" exists
- confirm incident state 3 = On Hold, 6 = Resolved, 7 = Closed on this instance

Then show me the plan. Do not create anything until I approve.
```

### What it should do

Grounding first — it reads a real SLA record rather than trusting the payload:

```bash
bin/snow query contract_sla "collection=incident" 3
bin/snow query cmn_schedule "name=8-5 weekdays" 1
bin/snow query sys_choice "name=incident^element=state" 20
```

Then it creates the update set, then the record. The schedule is passed **by name**, not
by a hard-coded sys_id — that is what `SNOW_INPUT_DISPLAY=1` is for:

```bash
bin/snow us create "DEMO-$(date +%Y%m%d)-sla-p1" "P1 incident resolution SLA"
SNOW_INPUT_DISPLAY=1 bin/snow create contract_sla @payloads/sla-p1-incident-resolution.json
```

### The payload

`payloads/sla-p1-incident-resolution.json` — 4 business hours, starts on P1, pauses on hold,
stops on resolved or closed:

| Field | Value | Note |
|---|---|---|
| `collection` | `incident` | the Table field on `contract_sla` |
| `type` | `SLA` | SLA / OLA / Underpinning contract |
| `target` | `resolution` | vs `response` |
| `duration` | `1970-01-01 04:00:00` | duration fields are an offset from 1970-01-01. 1 day 8 hours = `1970-01-02 08:00:00` |
| `schedule` | `8-5 weekdays` | resolved by display value |
| `start_condition` | `priority=1^active=true^EQ` | encoded query |
| `pause_condition` | `state=3^EQ` | On Hold |
| `stop_condition` | `state=6^ORstate=7^EQ` | Resolved or Closed |

### Prove it works — creating the record is not the same as it working

```
Now prove the SLA attaches. Create a P1 test incident, read task_sla for it,
and show me the SLA name and the planned end time.
```

```bash
bin/snow create incident '{"short_description":"SLA smoke test","priority":1,"impact":1,"urgency":1}'
bin/snow query task_sla "task=<incident_sys_id>"
```

One row, pointing at `P1 Incident Resolution - 4 hours`. **Zero rows means the
`start_condition` did not match** — check that `priority` really landed as 1 (the priority
data lookup may have recalculated it from impact and urgency).

---

## 7. Task B — the business rule

### The prompt to paste

```
Push the business rule in src/business_rules/incident_p1_escalation_note.js.

Before pushing, verify the fields it touches exist on incident (work_notes,
priority, assignment_group) via sys_dictionary. Show me the plan first.
```

### What it should do

```bash
bin/snow us create "DEMO-$(date +%Y%m%d)-br-p1-note" "P1 escalation work note"
bin/snow push br src/business_rules/incident_p1_escalation_note.js
```

`push` reads the `.js` (the script body) and the `.meta.json` sidecar (everything else),
looks the record up by its natural key — `name` + `collection` — and **updates in place
if it already exists**. Run it five times and you still have one business rule. This is the
single most important behaviour in the CLI; naive API automation ends up with five copies.

It then auto-runs an Instance Scan on the new record. On a PDI the `sn_cicd` plugin may not
be active, in which case you get a warning rather than a failure — that is expected.

### Prove it works

```
Update the test incident from P3 to P1 and show me the work notes.
```

```bash
bin/snow update incident <sys_id> '{"priority":3,"impact":3,"urgency":3}'
bin/snow update incident <sys_id> '{"priority":1,"impact":1,"urgency":1}'
bin/snow get incident <sys_id> | jq -r '.work_notes'
```

Expect: `Escalated to P1 by System Administrator. Major incident procedure applies.`

---

## 8. Review and roll back

```bash
bin/snow us list                      # both sets
bin/snow us contents <sys_id>         # every row, nothing unexpected
bin/snow audit 20                     # every mutating call the agent made
```

**Roll back the business rule** — the repo is the source of truth, so this is a normal revert:

```bash
git revert HEAD
bin/snow push br src/business_rules/incident_p1_escalation_note.js
```

**Roll back the SLA** — set it inactive, or back out the update set in the UI
(*Update Sets → Committed → Back Out*):

```bash
bin/snow apply contract_sla <sys_id> '{"active":false}'
```

Deactivating stops new attachments but leaves already-running `task_sla` rows going.
Say that out loud when you demo this to a client — it is the kind of detail that builds trust.

---

## 9. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `SN_INSTANCE not set` | `.env` missing or not in the repo root | `cp .env.example .env` and fill it in |
| `OAuth failed` | Grant type not set to Client Credentials, or no user mapped on the OAuth entity | Recheck step 3a; confirm `SN_AGENT_USER` matches the mapped user |
| `could not resolve SN_AGENT_USER` | `user_name` typo | `bin/snow query sys_user "user_nameLIKEadmin" 5` |
| `REFUSED: no update set pinned` | Working as designed | `bin/snow us create "..."` |
| `REFUSED: table 'x' is not in allowlist` | Working as designed | Add the table to `.snow/allowlist.txt` deliberately |
| `HTTP 403` on write | User lacks the role, or the table is protected | On a PDI, check you are mapped to `admin` |
| Update set is empty after a change | Update set capture is not working for this user | Stop. Re-run the §4 smoke test and fix it before anything else |
| Instance scan warning on push | `sn_cicd` plugin not active (normal on a PDI) | Ignore on a PDI; activate it on a client DEV |
| `jq: command not found` | PATH not refreshed | Reopen the terminal after `winget install` |
| `requires git-bash` | Claude Code cannot find bash | `setx CLAUDE_CODE_GIT_BASH_PATH "C:\Program Files\Git\bin\bash.exe"`, restart terminal |
| Duration shows as 0 | Wrong duration format | Must be an offset from 1970-01-01, e.g. `1970-01-01 04:00:00` |

---

## 10. Once these two work

1. **Commit the working state.** `git add . && git commit -m "First SLA and business rule"` —
   this is now your reference for every future project.
2. **Do the same two tasks a second time from scratch** on a fresh PDI. If the second run
   takes under five minutes, the framework is real.
3. **Add the remaining SLAs** — P2/P3/P4 × response/resolution is 8 more records generated
   from the same YAML. That is where the time saving actually shows up.
4. **Then branding** (`config/01-branding.yaml`) — it's the most visible demo for a client,
   but do it after the SLA, because SLA work proves the harder half of the loop.
5. **Only then point it at a client DEV instance**, with a proper integration user and the
   security controls from FRAMEWORK.md §4.2 written up for their security review.

---

## Sources

- [Claude Code system requirements — Anthropic Docs](https://docs.anthropic.com/en/docs/claude-code/getting-started)
- [Up Your OAuth 2.0 Game: Inbound Client Credentials with Washington DC — ServiceNow Community](https://www.servicenow.com/community/developer-blog/up-your-oauth2-0-game-inbound-client-credentials-with-washington/ba-p/2816891)
- [SLA definition field reference — ServiceNow SDK](https://servicenow.github.io/sdk/api/sla-api)
- [Creating and configuring SLA definitions — S2 Labs](https://s2-labs.com/servicenow-admin/creating-configuring-sla-definitions/)
- [How to set a Duration field using a background script — ServiceNow Community](https://www.servicenow.com/community/developer-forum/how-to-set-duration-field-using-back-ground-script/m-p/2396462)
