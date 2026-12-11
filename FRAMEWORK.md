# SnowVibe — A ServiceNow Vibe-Coding Framework for Claude Code

**Author:** Enterprise Architecture / ServiceNow Practice
**Version:** 1.0 · September 2026
**Target releases:** Washington DC and later (validated against Zurich / Australia families)

---

## 1. What we are building, in one paragraph

A **file-first, API-only delivery layer** that lets a consultant sit in Claude Code, describe an outcome in plain English ("set the banner logo to the client's mark, switch the date format to dd-MM-yyyy, and write a business rule that stamps the resolve code on close"), and have the agent turn that into *tracked, reviewable, reversible* changes on a ServiceNow sub-production instance — with no clicking in the platform UI. Every change lands inside a named update set, is written to a Git-backed local repo as the source of truth, is scanned and tested before it is considered done, and is promoted to the next instance through the normal ITSM change path.

The unlock is not "AI writes ServiceNow code." It is **the loop**: intent → plan → diff → apply-in-update-set → verify → commit → promote, running in seconds instead of a half-day of form navigation.

---

## 2. Design principles

| # | Principle | Why it matters |
|---|---|---|
| 1 | **The repo is the source of truth, the instance is a deployment target** | Lets you diff, review, PR, and roll back. Without this you have an agent that mutates a black box. |
| 2 | **Nothing is written outside an update set** | Gives you a rollback handle and a promotion artifact that your client's CAB already understands. |
| 3 | **Plan before apply, always** | Every write is preceded by a read of current state and a printed diff. The agent never blind-writes. |
| 4 | **Sub-production only, enforced in code** | The CLI refuses production hostnames unless an explicit override flag is passed by a human. |
| 5 | **Narrow, allowlisted surface** | The agent can touch ~40 tables, not 3,000. Everything else needs a human. |
| 6 | **Verification is part of "done"** | Instance Scan + ATF run after every apply. A change that breaks a scan rule is not complete. |
| 7 | **Every agent action is auditable** | Local JSONL audit log plus an instance-side audit table. You must be able to answer "what did the bot change on 14 Sep at 11:04?" |

---

## 3. Architecture

```mermaid
flowchart TB
  subgraph DEV["Consultant workstation"]
    CC["Claude Code / Codex agent"]
    SK["Skills: servicenow-config / -dev / -release"]
    REPO["Git repo — source of truth<br/>config/ · src/ · tests/ · .snow/"]
    CLI["snow CLI (bash + curl + jq)"]
    CC --> SK --> CLI
    CLI <--> REPO
  end

  subgraph GUARD["Guardrail layer (client-side)"]
    ALLOW["Table allowlist"]
    PLAN["Plan / diff gate"]
    PROD["Prod-instance block"]
    AUD["Audit log .snow/audit.jsonl"]
  end

  CLI --> GUARD

  subgraph SN["ServiceNow sub-prod instance"]
    OAUTH["OAuth 2.0 token endpoint<br/>/oauth_token.do"]
    TAPI["Table API /api/now/table/*"]
    ATT["Attachment API /api/now/attachment"]
    BATCH["Batch API /api/now/v1/batch"]
    CICD["CI/CD API /api/sn_cicd/*"]
    US["Update set engine"]
    SCAN["Instance Scan"]
    ATF["ATF suites"]
  end

  GUARD -->|Bearer token| OAUTH
  GUARD --> TAPI & ATT & BATCH & CICD
  TAPI --> US
  CICD --> SCAN & ATF

  subgraph PROMO["Promotion"]
    DEVI["DEV"] -->|retrieve / preview / commit| TESTI["TEST"] -->|change request| PRODI["PROD"]
  end
  US --> PROMO
```

### Layer map

| Layer | Component | Owned by |
|---|---|---|
| L0 | Instance topology — PDI/DEV, TEST, PROD | Platform team |
| L1 | Identity — integration user, OAuth client, roles, IP/adaptive auth policy | Security |
| L2 | `snow` CLI — thin, auditable curl wrapper; the *only* way the agent touches the instance | Practice tooling |
| L3 | Repo — `config/`, `src/`, `tests/`, `.snow/` | Project team |
| L4 | Claude Code layer — `CLAUDE.md`, skills, subagents, hooks, slash commands | Practice enablement |
| L5 | Guardrails — allowlist, plan/apply, prod block, audit | Practice tooling |
| L6 | Verify & promote — Instance Scan, ATF, update set promotion, CI/CD API | Release management |

---

## 4. Layer 1 — Identity and access

### 4.1 The integration user

Create one **per project, per instance**, never shared across clients.

| Field | Value |
|---|---|
| `user_name` | `svc.vibe.<project>` |
| `first_name` / `last_name` | `SnowVibe` / `Agent (<project>)` |
| `web_service_access_only` | `true` — blocks interactive UI login |
| `locked_out` | `false` |
| `internal_integration_user` | `true` — excludes from subscription counts where licensing allows |
| `time_zone` / `date_format` | Pin explicitly so agent-written dates are deterministic |

### 4.2 Roles — the honest position

For **configuration and development work** (business rules, script includes, system properties, UI policies) the platform requires `admin`. There is no supported least-privilege carve-out that lets you write `sys_script` without it. Do not pretend otherwise in your security review. Instead, make the blast radius the control:

1. **Sub-production only.** The integration user exists on DEV and TEST. It does **not** exist on PROD. Production changes go through update set promotion approved by a human.
2. **IP-restricted.** Bind the account to your delivery VPN egress range using Adaptive Authentication or IP Address Access Control.
3. **`security_admin` is excluded.** ACL work (`sys_security_acl`) requires elevated privilege that does not survive a REST session cleanly — treat ACLs as a human-in-the-loop task and have the agent produce the *proposed* ACL as a reviewed XML/JSON artifact instead of writing it.
4. **Audited.** Field-level audit on the allowlisted tables, plus the local audit log.
5. **Rotated.** Credential lifetime tied to the project phase, revoked at go-live.

### 4.3 OAuth 2.0 — client credentials

Inbound **client credentials** grant is supported from the **Washington DC** release onward, and the grant is mapped to a user on the OAuth Entity record itself — which is exactly what you want for an unattended agent (no password in the pipeline, no interactive consent).

**Setup:**
1. *System OAuth → Application Registry → New → Create an OAuth API endpoint for external clients.*
2. Name: `SnowVibe Agent (<project>)`. Note the Client ID and Client Secret.
3. Set the grant type to **Client Credentials** and set the **user** field to `svc.vibe.<project>`.
4. Keep the access token lifetime short (30 minutes is plenty for a working session).

**Token call:**

```bash
curl -s -X POST "https://$SN_INSTANCE.service-now.com/oauth_token.do" \
  -d "grant_type=client_credentials" \
  -d "client_id=$SN_CLIENT_ID" \
  -d "client_secret=$SN_CLIENT_SECRET" | jq -r .access_token
```

Basic auth is supported by the CLI as a fallback for personal developer instances only. It is not acceptable on a client instance.

### 4.4 Secret handling

Secrets live in the OS keychain or your secrets manager, surfaced as environment variables. `.env` is **git-ignored** and `.env.example` is committed. The CLI never echoes the token; the audit log records a token fingerprint (first 6 chars of a SHA-256), never the token.

---

## 5. Layer 2 — The `snow` CLI contract

One bash script, curl + jq, no runtime dependencies. This is the agent's entire vocabulary — if it is not a `snow` subcommand, the agent cannot do it. That constraint is the product.

```
snow auth test                            # who am I, which instance, is it prod?
snow whoami

# --- update set lifecycle ---
snow us create "<name>" [--desc "..."]    # create + pin in one step
snow us pin <sys_id>                      # set current update set for the integration user
snow us current                           # what am I currently writing into?
snow us list [--state in_progress]
snow us complete <sys_id>
snow us export <sys_id> > out.xml         # unload XML for the repo

# --- generic record ops (allowlist-enforced) ---
snow get <table> <sys_id> [--fields a,b]
snow query <table> "<encoded_query>" [--fields a,b] [--limit n]
snow create <table> <json|@file>
snow update <table> <sys_id> <json|@file>
snow plan <table> <sys_id> <json|@file>   # prints a field-level diff, writes nothing
snow apply <table> <sys_id> <json|@file>  # plan + confirm + write + audit

# --- configuration shortcuts ---
snow prop get <name>
snow prop set <name> <value> [--type string|boolean|integer]
snow image upload <file.png> [--name my_logo.png]   # db_image via Attachment API
snow branding logo <file.png>                        # image upload + property wiring

# --- development ---
snow push br   <path/to/rule.js>          # business rule from .js + .meta.json
snow push si   <path/to/include.js>       # script include
snow push cs   <path/to/client.js>        # client script
snow push sr   <path/to/api.js>           # scripted REST resource
snow pull <table> <sys_id> <dest_dir>     # instance -> repo, for reverse engineering

# --- verify ---
snow scan point <table> <sys_id>          # Instance Scan point scan
snow scan full
snow atf suite <suite_sys_id>
snow progress <progress_id>

# --- housekeeping ---
snow audit [--since 1h]
snow batch @requests.json                 # /api/now/v1/batch for bulk config
```

### Key implementation behaviours

- **Prod block.** If `SN_INSTANCE` matches `SN_PROD_PATTERN` (default `prod|prd|^[a-z]+$` for vanity domains), every write subcommand aborts unless `SNOW_ALLOW_PROD=1` is exported *in that shell by a human*. The agent is instructed never to export it.
- **Allowlist.** `.snow/allowlist.txt` — one table per line. `create`/`update`/`apply`/`push` reject anything not listed. Reads are unrestricted.
- **Auto-pin check.** Every write subcommand first calls `us current`. If no update set is pinned, it aborts with a clear message. This single check is what makes the whole thing safe.
- **Audit.** Append one JSON line per mutating call to `.snow/audit.jsonl`: timestamp, instance, table, sys_id, subcommand, update set, diff summary, HTTP status.
- **Idempotency.** `push` commands look up by a natural key (`name` + `collection` for business rules, `api_name` for script includes) and update in place rather than creating duplicates. This is the number-one failure mode of naive API automation — a fifth copy of the same business rule.

### Update set pinning

The "current update set" is a user preference, so the CLI writes it for the integration user:

```bash
# find or create the preference
sys_user_preference: { user: <int_user_sys_id>, name: "sys_update_set", value: <update_set_sys_id>, type: "string" }
```

For scoped-application work the preference name is suffixed with the application scope sys_id. `snow us pin` handles both and then re-reads with `snow us current` to prove the pin took — never assume the write worked.

> **Verify once per instance.** Run `snow us create "SNOWVIBE-SMOKE"`, `snow prop set my.test.prop hello`, then check the update set contains a `sys_update_xml` row. If it does not, update set capture is not working for your integration user and nothing else in this framework is safe. Do this on day one.

---

## 6. Layer 3 — Repository layout

```
<project>-snowvibe/
├── CLAUDE.md                  # project brief the agent reads on every session
├── .env.example
├── .snow/
│   ├── allowlist.txt
│   ├── instances.json         # dev/test/prod hostnames + prod flags
│   └── audit.jsonl            # git-ignored
├── bin/
│   └── snow                   # the CLI
├── config/                    # declarative configuration, one file per concern
│   ├── 01-branding.yaml
│   ├── 02-system-properties.yaml
│   ├── 03-email.yaml
│   ├── 04-company-locations.yaml
│   ├── 05-users-groups-roles.yaml
│   ├── 06-sla.yaml
│   ├── 07-assignment-lookup.yaml
│   ├── 08-choices.yaml
│   ├── 09-catalog.yaml
│   └── 10-notifications.yaml
├── src/
│   ├── business_rules/
│   │   └── incident_stamp_resolve_code.js
│   │   └── incident_stamp_resolve_code.meta.json
│   ├── script_includes/
│   ├── client_scripts/
│   └── scripted_rest/
├── tests/
│   └── atf_suites.yaml        # suite sys_ids mapped to what they cover
├── assets/
│   └── client-logo.png
└── updatesets/
    └── SNOWVIBE-2026-09-11-branding.xml
```

**The `.meta.json` sidecar** is what makes code round-trip cleanly. Example for a business rule:

```json
{
  "table": "sys_script",
  "natural_key": { "name": "Stamp resolve code on close", "collection": "incident" },
  "fields": {
    "name": "Stamp resolve code on close",
    "collection": "incident",
    "when": "before",
    "order": 100,
    "active": true,
    "action_update": true,
    "filter_condition": "state=6^EQ",
    "description": "Copies close_code to u_resolve_code when incident is resolved."
  }
}
```

The `.js` file holds the script body only. `snow push br` merges the two, looks up by natural key, and PUTs or POSTs. Reviewers read the `.js` in a PR like normal code.

### Story traceability

So six months from now, anyone can trace a file back to the request that caused
it, from a directory listing alone, without opening anything or archaeology
through git log or `STORIES.md`.

**Every file created specifically for one story — in `src/`, `config/`, or
`payloads/` alike — gets that story's ID as a filename prefix:**
`STORY_NNN_<short-name>.<ext>`. Examples:

- `src/business_rules/STORY_001_incident_created_by_worknote.js` (+ its `.meta.json`)
- `config/STORY_003_users-groups-roles.yaml`
- `payloads/STORY_006_sla-p2-response.json`

For `src/` code specifically, this is **in addition to**, not instead of, the
existing content reference — a business rule's `.meta.json` `description` still
carries `(STORY-NNN)` too, and so does the `.js` header comment. That's not
redundant: the filename is what makes the repo scannable locally, but the
`description` is what ships onto the live `sys_script` record itself, where
nobody can see the local filename at all. Someone auditing the record on the
instance only has the description to go on. `config/`/`payloads/` don't have
this same on-instance visibility gap in the same way, so the filename prefix
alone is enough there — no `story:` field cluttering the YAML/JSON content.

**This changes the original one-file-per-category model in §6's repo layout**
(`01-branding.yaml`, `02-system-properties.yaml`, ...): those numbered files, and
generic seed examples like `incident_p1_escalation_note.js`, remain as unprefixed
starter material in a fresh clone of this template — nothing to trace, they're not
tied to any story. Real per-client work creates a new `STORY_NNN_`-prefixed file
per story instead of accumulating into a shared category file or reusing a seed
file's name. Two stories that both touch groups produce two separate files
(`STORY_003_...`, `STORY_009_...`), not one growing `05-users-groups-roles.yaml`
— more files, but each one's provenance is unambiguous at a glance.

Retrofit this onto older files opportunistically (the next time you're touching one
for another reason) rather than as a standalone cleanup pass across the whole repo.

---

## 7. Layer 4 — The Claude Code layer

### 7.1 `CLAUDE.md` (project memory)

Keep it short and imperative. This is the highest-leverage file in the repo.

```markdown
# ServiceNow delivery repo — <Client> <Project>

## Hard rules
- All instance access goes through `bin/snow`. Never call curl against the instance directly.
- Never write to an instance without a pinned update set. Check `snow us current` first.
- Never export SNOW_ALLOW_PROD. Production is human-only.
- Never invent table or field names. Verify with `snow get sys_dictionary ...` before writing.
- Every code change lands in `src/` first, then is pushed. Never edit only on the instance.

## Workflow
1. Restate the request and name the update set you will use.
2. Read current state (`snow get` / `snow prop get`).
3. Show a plan with a diff. Wait for approval.
4. `snow us create` → apply → `snow scan point` → `snow atf suite` if relevant.
5. Summarise: what changed, update set name, how to roll back.

## Naming
- Update sets: `<PROJ>-<YYYYMMDD>-<short-slug>`
- Custom fields: `u_<snake_case>`
- Script includes: PascalCase, client_callable only when genuinely needed.
```

### 7.2 Skills

Three skills, deliberately split along how a consultant actually thinks about the work:

| Skill | Triggers on | What it knows |
|---|---|---|
| `servicenow-config` | "change the banner", "set the date format", "configure email", "load the groups", "set up the SLAs" | The 10-configuration catalog in §9, property names, table names, per-config plan/apply/rollback recipes |
| `servicenow-dev` | "write a business rule", "create a script include", "add a client script", "build a scripted REST API" | File-first workflow, `.meta.json` contract, ServiceNow scripting standards, Instance Scan rules, ATF gating |
| `servicenow-release` | "make an update set", "promote this to test", "roll this back", "what did we change" | Update set lifecycle, retrieve/preview/commit, CI/CD API, back-out procedure, release notes generation |

Skill files are proposed alongside this document and can be saved directly into your account.

### 7.3 Subagents

Defined in `.claude/agents/` in the repo:

| Agent | Model | Purpose |
|---|---|---|
| `sn-config` | Sonnet | Executes configuration tasks from `config/*.yaml`. High volume, low judgement. |
| `sn-dev` | Opus | Writes and reviews platform code. Needs judgement about async rules, query efficiency, scope. |
| `sn-reviewer` | Opus | Read-only. Reviews a diff against ServiceNow best practice before apply. Never holds write credentials. |
| `sn-verifier` | Sonnet | Runs Instance Scan + ATF, interprets results, reports pass/fail. |

The `sn-reviewer` split matters: a separate read-only agent reviewing the plan catches "you just made a business rule that runs a GlideRecord query inside a loop on the incident table" before it reaches the instance.

### 7.4 Hooks

| Hook | Action |
|---|---|
| `PreToolUse` on Bash matching `bin/snow (create\|update\|apply\|push)` | Assert an update set is pinned; assert instance is not prod; block otherwise |
| `PostToolUse` on `bin/snow push *` | Auto-run `snow scan point` on the record just written |
| `Stop` | Append a session summary to `.snow/session-log.md` and print the update set name |

### 7.5 Slash commands

`/sn-new-updateset`, `/sn-plan`, `/sn-apply`, `/sn-verify`, `/sn-promote`, `/sn-rollback`, `/sn-status`.

---

## 8. The agent loop

```
1. INTENT      Consultant: "Change the banner logo to the client mark and set the
                            header to their navy blue."
2. GROUND      Agent reads: current glide.product.image.light, glide.product.image,
                            css.$navpage-header-bg-color, existing db_image records.
3. PLAN        Agent prints a diff:
                 glide.product.image.light : "logo.png"  ->  "acme_logo.png"   [NEW]
                 css.$navpage-header-bg-color : "#293e40" -> "#0B2545"
                 db_image: create acme_logo.png (24 KB, 240x80)
               No writes yet.
4. GATE        Human approves. (Or the plan is auto-approved for tasks on the
               low-risk list in the config skill.)
5. TRACK       snow us create "ACME-20260911-branding"
6. APPLY       snow image upload assets/acme-logo.png --name acme_logo.png
               snow prop set glide.product.image.light acme_logo.png
               snow prop set css.$navpage-header-bg-color "#0B2545"
7. VERIFY      snow scan point sys_properties <sys_id>
               Visual check: agent fetches the login page and confirms the asset resolves.
8. RECORD      config/01-branding.yaml updated in repo, committed, PR opened.
9. REPORT      "Done. Update set ACME-20260911-branding (3 records).
                Roll back: back out that update set, or restore
                glide.product.image.light = 'logo.png'."
```

For development the loop is identical, with steps 6–7 replaced by `snow push br` → `snow scan point` → `snow atf suite`.

---

## 9. The 10 configurations consultants change on every implementation

These are chosen on two criteria: (a) they happen on essentially every new implementation, and (b) they are cleanly and safely API-addressable. Each is a recipe the `servicenow-config` skill carries.

### 9.1 Instance branding — logo, banner, header colour, product name

| | |
|---|---|
| **Tables / properties** | `db_image` (image store), `sys_properties`: `glide.product.image.light` (takes priority for Platform UI and login page), `glide.product.image` (fallback), `glide.product.name` (browser tab / product name), `glide.product.description` (UI16 banner text), `css.$navpage-header-bg-color`, `css.$navpage-header-divider-color`, `css.base.color` |
| **Method** | Attachment API to load the PNG into `db_image`, then Table API on `sys_properties` |
| **Critical gotcha** | The property value must be the **image name** (`acme_logo.png`), *not* an attachment sys_id. Images attached directly to a `sys_properties` record are **not preserved through a clone** — always use `db_image`. The `core_company` "UI16 Banner Image" field is likewise not clone-safe. |
| **Next Experience note** | UI16 banner properties do not drive the Next Experience header. For UI22 header branding you also need the theme records (`sys_ux_theme` and related) — verify the exact theme wiring on your release before scripting it. |
| **Risk** | Low. Cosmetic, instantly visible, trivially reversible. |
| **Rollback** | Restore prior property values (captured in the plan) or back out the update set. |

### 9.2 Global system properties baseline

| | |
|---|---|
| **Table** | `sys_properties` |
| **Typical set** | `glide.sys.date_format`, `glide.sys.time_format`, `glide.sys.default.tz`, `glide.ui.date_format`, `glide.ui.session_timeout`, `glide.ui.per_page`, `glide.ui.list.max_rows`, `glide.ui.attachment.max_size`, `glide.sys.log.max_size`, `glide.ui.escape_text`, `glide.ui.polaris.enable` |
| **Method** | `snow prop set` — or a single `/api/now/v1/batch` call for the whole baseline |
| **Risk** | Medium. `glide.ui.session_timeout` and date formats affect every user; date-format changes can break string-parsing scripts. |
| **Rollback** | Values are single-field; the plan diff captures the previous value for every key. |

### 9.3 Email configuration and notification safety

| | |
|---|---|
| **Tables / properties** | `sys_email_account` (SMTP/IMAP accounts), `sys_properties`: `glide.email.smtp.active`, `glide.email.read.active`, `glide.email.test.user`, `glide.email.override` |
| **Method** | Table API |
| **Why it's always first** | On a fresh sub-prod instance you must **disable outbound email or divert it to a test address** before loading real user data, or the client's employees get 4,000 notifications from a half-configured instance. Make this the agent's first configuration task on any new instance, before user load. |
| **Risk** | High if done wrong, in the direction of spamming real people. Treat "enable outbound email" as human-approval-only. |
| **Rollback** | Property restore. |

### 9.4 Company, locations, departments, cost centres

| | |
|---|---|
| **Tables** | `core_company`, `cmn_location`, `cmn_department`, `cmn_cost_center`, `cmn_building` |
| **Method** | Bulk insert via `/api/now/v1/batch`, or Import Set API (`/api/now/import/<staging_table>`) when the client supplies a spreadsheet |
| **Agent value** | This is pure grunt work — 200 locations from a client spreadsheet, deduplicated, parent-child hierarchy resolved. Perfect agent task. |
| **Risk** | Low, but watch referential integrity: create parents before children, resolve `parent` by name lookup and fail loudly on ambiguity. |
| **Rollback** | Back out the update set (data records are not always update-set-tracked — for data, keep the created sys_ids in the audit log and delete by that list). |

### 9.5 Users, groups, roles and group membership

| | |
|---|---|
| **Tables** | `sys_user`, `sys_user_group`, `sys_user_role`, `sys_user_grmember`, `sys_user_has_role` |
| **Method** | Batch API or Import Set API from the client's org spreadsheet |
| **Gotcha** | `sys_user_grmember` is a many-to-many join — build the membership matrix locally and push it, do not loop one API call per person per group (that is 3,000 calls). Group **manager** and **parent** are references; resolve them in a second pass after all groups exist. |
| **Risk** | Medium. Role grants are security-relevant — the agent should refuse to grant `admin` or `security_admin` and escalate to a human. |
| **Rollback** | Deactivate rather than delete; keep sys_ids in the audit log. |

### 9.6 SLA definitions and schedules

| | |
|---|---|
| **Tables** | `contract_sla`, `cmn_schedule`, `cmn_schedule_span`, `sla_condition_class` |
| **Method** | Table API; conditions written as encoded query strings |
| **Agent value** | A P1/P2/P3/P4 matrix across Incident, Request and Change is 16–24 near-identical records that differ only in duration and condition. Generating them from a YAML matrix is an hour of clicking reduced to one command. |
| **Risk** | Medium. Encoded query conditions are easy to get subtly wrong — always follow with an ATF test that creates a ticket and asserts the right SLA attaches. |
| **Rollback** | Update set back-out. |

### 9.7 Assignment rules and data lookup rules

| | |
|---|---|
| **Tables** | `sysrule_assignment` (assignment rules), `dl_matcher` / `dl_definition` (data lookup definitions), `dl_u_priority` and related lookup tables |
| **Method** | Table API |
| **Agent value** | Priority lookup (impact × urgency → priority) and category → assignment group routing are matrix problems. Generate the full cross-product from a table in the SOW. |
| **Risk** | Medium. Bad routing is invisible until tickets pile up in the wrong queue. Gate with ATF. |
| **Rollback** | Update set back-out. |

### 9.8 Choice lists — category, subcategory, close codes, states

| | |
|---|---|
| **Tables** | `sys_choice`, plus `sys_dictionary` / `sys_documentation` for labels |
| **Method** | Table API. Key fields: `name` (table), `element` (field), `value`, `label`, `sequence`, `dependent_value`, `inactive`, `language` |
| **Gotcha** | Dependent subcategories use `dependent_value` pointing at the parent choice's `value`, not its label. Deactivate (`inactive=true`) rather than delete OOB choices — deleting breaks historic records' display values. |
| **Risk** | Low–medium. Very visible to users, easy to reverse. |
| **Rollback** | Re-activate the OOB set; update set back-out. |

### 9.9 Service catalog — categories, items, variables, variable sets

| | |
|---|---|
| **Tables** | `sc_catalog`, `sc_category`, `sc_cat_item`, `item_option_new` (variables), `io_set_item` + `item_option_new_set` (variable sets), `sc_cat_item_category` |
| **Method** | Table API, created in dependency order: catalog → category → item → variables |
| **Agent value** | The highest-volume repetitive task in any ITSM implementation. 40 catalog items with 8 variables each is 360 records. Define them in YAML, generate, review the diff. |
| **Risk** | Medium. Variable `order`, `type` (integer codes — 6 = single line text, 5 = select box, 8 = reference, 21 = list collector) and `question_text` must be exact. Keep a type-code map in the skill. |
| **Rollback** | Update set back-out; items can be deactivated instantly (`active=false`). |

### 9.10 Notifications — email notifications and templates

| | |
|---|---|
| **Tables** | `sysevent_email_action` (notifications), `sysevent_email_template` (templates), `sys_email_layout`, `sysevent_register` (events) |
| **Method** | Table API |
| **Agent value** | Two jobs: (a) bulk-deactivate the ~200 OOB notifications you don't want firing on a new instance, and (b) create the client's branded set. Both are query-and-patch operations. |
| **Risk** | Medium–high in the "notifications fired to real people" direction. Always do §9.3 first. |
| **Rollback** | Update set back-out; reactivate by sys_id list. |

### Honourable mentions (11–15)

Worth adding to the skill once the first ten are proven: form layout and sections (`sys_ui_section`, `sys_ui_element`), related lists (`sys_ui_related_list`), UI policies and client scripts (`sys_ui_policy`, `sys_script_client`), Service Portal branding (`sp_theme`, `sp_css`, `sp_instance`), and plugin activation via the CI/CD API (`POST /api/sn_cicd/plugin/{plugin_id}/activate`).

---

## 10. Development scope — what the agent writes

| Artifact | Table | Agent-suitable? | Notes |
|---|---|---|---|
| Business rule | `sys_script` | ✅ Yes | File-first. Enforce: no `GlideRecord` in a loop, use `setWorkflow(false)` deliberately, prefer async for non-blocking work |
| Script include | `sys_script_include` | ✅ Yes | `client_callable` only when genuinely needed; extends `AbstractAjaxProcessor` when it is |
| Client script | `sys_script_client` | ✅ Yes | Enforce `g_form` API only; no DOM access; use `GlideAjax`, never synchronous `getReference` |
| UI policy / UI action | `sys_ui_policy`, `sys_ui_action` | ✅ Yes | Prefer UI policy over client script — the agent should propose the downgrade |
| Scripted REST API | `sys_ws_definition`, `sys_ws_operation` | ✅ Yes | Two-record pattern; the agent must create the definition first |
| Transform map / field map | `sys_transform_map`, `sys_transform_entry` | ✅ Yes | Good agent task, tedious by hand |
| Scheduled job | `sysauto_script` | ✅ Yes | Force `active=false` on creation; a human turns it on |
| ACL | `sys_security_acl` | ⚠️ Propose only | Requires elevated `security_admin`; agent produces the artifact, human applies |
| Flow / subflow | `sys_hub_flow` | ✅ Yes | Authored through the Flow Designer processflow API (the `flow` story kind); `sys_hub_flow` is allowlisted. |
| UI Builder page / workspace | `sys_ux_*` | ✅ Yes | Snapshot-based; author via the CI/CD app-repo API, or add the target `sys_ux_*` tables to the allowlist first. |

---

## 11. Verification and promotion

### Verify

```bash
snow scan point sys_script <sys_id>          # Instance Scan on the exact record
snow atf suite <suite_sys_id>                # regression suite
snow progress <progress_id>                  # poll until complete
```

Instance Scan is the closest thing ServiceNow has to a linter and it is the right gate for agent-written code — it catches the exact class of mistake an LLM makes (inefficient queries, hard-coded sys_ids, deprecated APIs, missing `current.update()` semantics).

Useful CI/CD API surface (verify paths against your release's API docs):

| Purpose | Endpoint |
|---|---|
| Point scan | `POST /api/sn_cicd/instance_scan/point_scan?target_table=&target_sys_id=` |
| Full scan | `POST /api/sn_cicd/instance_scan/full_scan` |
| Run ATF suite | `POST /api/sn_cicd/testsuite/run?test_suite_sys_id=` |
| Test results | `GET /api/sn_cicd/testsuite/results/{result_id}` |
| Activate plugin | `POST /api/sn_cicd/plugin/{plugin_id}/activate` |
| Poll progress | `GET /api/sn_cicd/progress/{progress_id}` |

### Promote

Be honest about the limit here: **ServiceNow has no out-of-the-box REST endpoint that previews and commits an update set.** You have three options:

1. **Update Source (recommended).** Configure `sys_update_set_source` on TEST pointing at DEV. The agent marks the set Complete via the Table API; retrieval, preview and commit are driven from TEST — either by a human (early in the project) or by a scheduled job that auto-commits sets matching your naming convention (later, once trust is earned).
2. **A small Scripted REST helper** in a scoped app on the target instance that wraps the platform's preview/commit APIs (`HierarchyUpdateSetPreviewer`, `HierarchyUpdateSetCommitAPI`). This is the community-standard pattern and gives you a genuine one-command promote. Budget half a day; treat it as a reusable practice asset.
3. **CI/CD API**, if the work is in a scoped application rather than global — then `app_repo/install`, `sc/apply_changes` and batch install give you a first-class pipeline with no custom code.

For a configuration-heavy ITSM implementation most work is global-scope, so option 1 or 2 is what you will actually use.

### Roll back

- **Configuration:** back out the update set (`Update Sets → Committed → Back Out`), or restore the previous values from the plan diff recorded in `.snow/audit.jsonl`.
- **Code:** revert the commit in Git and re-push — because the repo is the source of truth, this is a normal code rollback.
- **Data (users, locations, catalog items):** delete or deactivate by the sys_id list in the audit log. Data is frequently not update-set-tracked; this is exactly why the audit log exists.

---

## 12. Rollout plan

| Sprint | Outcome | Definition of done |
|---|---|---|
| **1 — Foundation** (1 week) | OAuth client, integration user, `snow` CLI, allowlist, prod block, audit log | `snow auth test` passes on DEV; smoke test proves update set capture works |
| **2 — Configuration** (2 weeks) | `servicenow-config` skill; configs 1–5 automated; `config/*.yaml` schema settled | A fresh PDI is branded, propertied, email-safed and org-loaded in under 30 minutes, entirely from the repo |
| **3 — Development** (2 weeks) | `servicenow-dev` skill; `.meta.json` contract; push/pull round-trip; Instance Scan gate; `sn-reviewer` subagent | A business rule goes from prompt to scanned, tested, committed in under 5 minutes |
| **4 — Release** (1 week) | `servicenow-release` skill; update source or scripted promote helper; ATF gate; release-note generation | DEV → TEST promotion runs as one command with a human approval |
| **5 — Hardening** (ongoing) | Configs 6–10; hooks; slash commands; onboarding doc; per-client repo template | Second consultant onboards to the framework in under a day |

**Pilot on a Personal Developer Instance, not a client instance.** Prove the loop, prove the rollback, then move to the client DEV with the security review in hand.

---

## 13. Risks and mitigations

| Risk | Likelihood | Mitigation |
|---|---|---|
| Agent writes to production | Low | CLI prod block; integration user does not exist on PROD; human-only promotion |
| Agent creates duplicate records on retry | **High** | Natural-key idempotency in every `push` command — the single most important CLI behaviour |
| Hallucinated table or field names | **High** | `CLAUDE.md` rule: verify against `sys_dictionary` before writing. Instance Scan catches the rest |
| Change escapes update set tracking | Medium | Pre-write assertion that a set is pinned; day-one smoke test; data changes additionally logged by sys_id |
| Client security team rejects `admin` integration user | Medium | Lead with the compensating controls in §4.2; offer sub-prod-only scope and time-boxed credentials |
| Over-automation of judgement work. The framework is for the repetitive 70%, not the architectural 30% |
| Agent-written code passes scan but is wrong | Medium | `sn-reviewer` read-only subagent + mandatory ATF for anything touching a business process |
| Credential leakage into a transcript | Low | Secrets only as env vars; CLI never echoes tokens; `.env` git-ignored |

---

## 14. Commercial angle

This is a sellable practice asset, not just internal tooling. Three ways to position it:

1. **Speed in the bid.** "Our configuration baseline is codified and deployed in hours, not days" lets you compress the Foundation/Sprint-0 line item in a fixed-price SOW — and the margin on that compression is yours.
2. **Quality story.** Every change is peer-reviewable in Git, scanned, and tested. That is a stronger governance narrative than most competitors bring to an RFP response.
3. **Repeatability across clients.** `config/*.yaml` becomes a versioned baseline per industry vertical. The tenth implementation costs materially less than the first.

Be careful what you promise in writing: the framework accelerates configuration and scripted development. It does not replace process design, integration architecture, or data migration judgement — and a proposal that implies otherwise will be held to it.

---

## 15. Appendix — API cheat sheet

```bash
# Token
POST /oauth_token.do   grant_type=client_credentials&client_id=..&client_secret=..

# Table API
GET    /api/now/table/{table}?sysparm_query={enc}&sysparm_fields=a,b&sysparm_limit=100
GET    /api/now/table/{table}/{sys_id}
POST   /api/now/table/{table}                      # create
PATCH  /api/now/table/{table}/{sys_id}             # update
DELETE /api/now/table/{table}/{sys_id}

# Useful params
sysparm_display_value=all|true|false
sysparm_exclude_reference_link=true
sysparm_suppress_auto_sys_field=true
sysparm_input_display_value=true                   # resolve references by display value

# Attachment API
POST /api/now/attachment/file?table_name=db_image&table_sys_id={id}&file_name=x.png
     Content-Type: image/png   (binary body)
GET  /api/now/attachment/{sys_id}/file

# Batch API — up to ~100 sub-requests in one round trip
POST /api/now/v1/batch
{ "batch_request_id":"1",
  "rest_requests":[
    {"id":"1","method":"POST","url":"/api/now/table/cmn_location","headers":[...],"body":"<base64>"}
  ]}

# Aggregate API — counts without pulling records
GET /api/now/stats/{table}?sysparm_count=true&sysparm_query={enc}

# Key tables for this framework
sys_properties  db_image  sys_update_set  sys_update_xml  sys_user_preference
sys_script  sys_script_include  sys_script_client  sys_ui_policy  sys_ui_action
sys_ws_definition  sys_ws_operation  sysauto_script  sys_dictionary  sys_choice
sc_catalog  sc_category  sc_cat_item  item_option_new
contract_sla  cmn_schedule  sysrule_assignment  dl_matcher
sysevent_email_action  sysevent_email_template  sys_email_account
core_company  cmn_location  cmn_department  sys_user  sys_user_group  sys_user_grmember
```

---

## Sources

- [Up Your OAuth 2.0 Game: Inbound Client Credentials with Washington DC — ServiceNow Community](https://www.servicenow.com/community/developer-blog/up-your-oauth2-0-game-inbound-client-credentials-with-washington/ba-p/2816891)
- [How to configure Client Credentials grant type for inbound OAuth — ServiceNow Support KB1645212](https://support.servicenow.com/kb?id=kb_article_view&sysparm_article=KB1645212)
- [Choose the Right OAuth Grant Type for ServiceNow Integration — ServiceNow Community](https://www.servicenow.com/community/platform-privacy-security-blog/choose-the-right-oauth-grant-type-for-servicenow-integration/ba-p/3385352)
- [Non-Production Instance Theming Part 3 — Logo (davidmac.pro)](https://davidmac.pro/posts/2024-04-29-sn-theming-3-logo/)
- [How to change banner image in Next Experience UI — ServiceNow Community](https://www.servicenow.com/community/next-experience-forum/how-to-change-banner-image-in-next-experience-ui/m-p/2219178)
- [ServiceNow Release Cycle 2026: Zurich, Australia, Brazil Timeline — SnowCoder](https://snowcoder.ai/blog/servicenow-release-cycle-2026)
- [Automating Remote Update Set Retrieval and Installation — ServiceNow Community](https://www.servicenow.com/community/developer-articles/automating-remote-updateset-retrieval-and-installation/ta-p/2314963)
- [DevOps — CI/CD Automation — ServiceNow Community](https://www.servicenow.com/community/developer-articles/devops-ci-cd-automation/ta-p/2320348)
