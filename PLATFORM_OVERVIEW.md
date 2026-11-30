# SnowVibe: platform overview

Read this first on a new laptop, a new account or a new Claude session. It explains what the platform is, how the repositories and folders
fit together, and what each folder is for. Then read `CLAUDE.md` (the rules for this repo) and `SETUP.md` (how to get a workstation ready).

## 1. What it is

SnowVibe is a **file-first, API-only delivery layer for ServiceNow**. A consultant describes an outcome as a plain-English story, and
Claude Code turns it into tracked, reviewable, reversible changes on a ServiceNow sub-production instance, with no clicking in the platform UI.

- **The repo is the source of truth.** The instance is only a deployment target.
- **Nothing is written outside a named update set**, so every change has a rollback handle and a promotion artifact.
- **Every instance read and write goes through one script, `bin/snow`.** It enforces a table allowlist, refuses production and writes an audit log.
- **Work is gated by people.** Claude reads, reports and plans; a person approves before anything is built.
- **Verification is part of done:** read-back, baseline comparison and an Instance Scan.

```
 story (.md)  ->  Claude Code + CLAUDE.md rules  ->  tools/run_story.py  ->  bin/snow  ->  ServiceNow dev instance
 (Open_Stories)     follows the workflow and gates       validate, plan,         guard rails      update sets, records
                                                         build, verify                            (OAuth, one integration user)
        ^                                                                                              |
        +------------------  config/ records, Completed_Stories/, Git commit  <------------------------+
```

## 2. The repositories

There is **one framework repository and one repository per client instance**. Branches are not used to separate clients.

| Repository | Local folder | Instance | What it holds |
|---|---|---|---|
| `snowvibe-framework` | `_template` | none (it has no `.env` on purpose) | The shared framework and an empty client skeleton. The source of truth for `bin/`, `tools/` and the shared docs. |
| `demo19` | `demo19` | `tsystemsinternationalgmbhdemo19` (T-Systems / BMW demo) | Stories, config and source for that client. |
| `internal-pdi` | `internal-pdi` | `dev363010` (personal developer instance, safe to break) | The sandbox used for learning and experiments. |
| `snowvibe-console` | `snowvibe-console` (next to `snowvibe-clients`) | none | The optional local web app that works the stories of the repos above from a browser (section 9). It is a tool, not a client: it holds no stories and no `.env`. |

- The client and framework repositories are private on GitHub under `santygo83`. The default branch is `main`.
- **Hard rule: a repo talks to one instance only.** To start a new client, create a new repo from the framework; never repoint `.env`.
- **Framework changes are made in the framework repo**, tagged, and copied into client repos with `tools/sync_framework.py`. Never edit the framework files directly in a client copy.
- Each client repo records which framework version it has in `.snowvibe-version`.

## 3. Folder structure and what each part is for

Ownership tells you who may change a file: **framework** files come from the framework repo through the sync; **client** files belong to that one repo.

### Root files

| Path | Owner | Significance |
|---|---|---|
| `CLAUDE.md` | client | The project brief Claude reads on every session: hard rules, the workflow, the backlog convention, naming, scripting standards and the definition of done. |
| `FRAMEWORK.md` | framework | The full design document: principles, architecture, the `snow` CLI contract, repo layout, the agent loop, verification and risks. |
| `SETUP.md` | framework | How to get a clean workstation ready, from prerequisites to a first story, and how to pull framework updates. |
| `RUNBOOK-Windows.md` | framework | An older walkthrough of a first SLA and business rule on Windows. |
| `PORTAL_PLAYBOOK.md` | framework | How to slice a "build us a portal" request into small, independently shippable stories. |
| `PLATFORM_OVERVIEW.md` | framework | This file. |
| `.env` | client, **not in Git** | Instance name, integration user and OAuth credentials for this laptop. Never commit it, never paste it into chat. |
| `.env.example` | framework | The template for `.env`. |
| `.gitignore`, `.gitattributes` | framework | What is not committed, and the rule that forces LF line endings (without it `bin/snow` breaks on Windows). |
| `framework.manifest.json` | framework | Lists which files the framework owns, which the client keeps, and which tables the tools need. Read by the sync script. |
| `.snowvibe-version` | client | Written by the sync: the framework version this repo has, and a hash of each synced file. Commit it. |

### `bin/` : the scripts you run

| Path | Significance |
|---|---|
| `bin/snow` | **The only channel to the instance.** A bash script (needs bash 4+, curl, jq) that authenticates with OAuth, enforces the allowlist, requires a pinned update set for every write, blocks production, and logs every call. Commands: `auth test`, `us create/current/contents`, `get`, `query`, `create`, `update`, `plan`, `apply`, `prop`, `image upload`, `push`, `pull`, `scan point`, `atf`, `progress`, `batch`. |
| `bin/doctor` | One-command preflight for a workstation: tools, repo, `.env`, instance connection and guard rails. Changes nothing and never prints a secret. |

### `.snow/` : guard-rail data

| Path | Significance |
|---|---|
| `allowlist.txt` | The tables `bin/snow` may write. Client-owned, security-sensitive: add a table only deliberately and after asking. |
| `audit.jsonl` | Local log of every write (git-ignored). |
| `runs/` | Baseline snapshots saved by the tools' `discover` step, used later to prove nothing existing changed (git-ignored). |
| `.token` | Cached OAuth token (git-ignored). |

### `tools/` : the story tools (framework)

| Path | Significance |
|---|---|
| `run_story.py` | One command per workflow step: `validate`, `discover`, `plan`, `build`, `verify`, `configs`, `complete`. A real build refuses to run without `--approved`; `--dry-run` rehearses against the live instance. |
| `sync_framework.py` | Brings a client repo up to the framework version; never touches client-owned files; reports conflicts instead of overwriting. |
| `snowvibe/` | The library: story parser, validators and colour/contrast maths, the `bin/snow` wrapper, and one handler per story kind (portal, catalog item, approval flow, attach flow, pages, portal assembly), plus plan and config writers. |
| `snowvibe/templates/`, `snowvibe/data/` | The 67-variable theme template and the variable role descriptions. |
| `tests/` | Offline tests (a valid portal story as fixture, sync tests) plus read-only live tests that re-verify built stories. |
| `dev/` | **Client-only** one-off scripts that cloned one industry's four stories into the next. Not synced; kept as worked examples. |
| `requirements.txt`, `README.md` | The one Python dependency (PyYAML) and the tools reference. |

### Stories and what was built

| Path | Significance |
|---|---|
| `Open_Stories/` | The backlog. Stories written as `EPIC_<n>_STORY_<nnn>_<name>.md`, each with a `params` block a Product Owner fills in. |
| `Completed_Stories/` | Finished stories, moved here by `run_story.py complete`. |
| `config/` | The record of what was built: `EPIC_<n>_STORY<NNN>_<stage>.yaml` (update set, sys_ids, parameter echo, what was verified, rollback), the plan (`..._plan.md`) and the generated theme (`..._theme_variables.scss`). Older declarative config (`01-branding.yaml`, `06-sla.yaml`) also lives here. |
| `config/images/` | The SVG illustrations drawn for portal stories (for example `bnk-*.svg`). They are uploaded to the instance by the pages stage. |
| `src/` | Code that lives in the instance (business rules, script includes, client scripts), edited here first and deployed with `bin/snow push`. Each script has a `.meta.json` sidecar naming its table and natural key. |
| `payloads/` | JSON payloads used by older stories to create or update records. |
| `proposals/` | Where ACL proposals are written for a human to apply (ACLs are propose-only). Created when first needed. |

### Folders you may see only in some repos

- `sn-audit-output/` and `servicenow-customization-audit-prompt.md` (in `demo19`): material from an instance audit. Local, not committed.
- `parcel-services-portal/` (in `internal-pdi`): artifacts from an early portal build.
- `.claude/` (in `internal-pdi`): Claude Code's local state, not project configuration.

## 4. How a story is worked

Stories come in six kinds. The classic industry set is one each of the first four, in order:

| Story | Kind | Builds |
|---|---|---|
| 001 | portal | A themed Service Portal (`/suffix`) with a service catalog, pages, menu and illustrations, in five stages (theme, catalog, pages, menu, portal). |
| 002 | item | A catalog item with variables and choices, reusing an existing validation rule. |
| 003 | flow | A Flow Designer approval flow, published but not attached. |
| 004 | attach | Attaches the flow to the item and places one test order to prove it. |

Since framework 1.2.0 a portal can also be built pages first, so a person reviews the content before a portal publishes it:

| Kind | Builds |
|---|---|
| pages | An industry page set in one update set, each page a list of sections from a fixed library; no portal. Since 1.3.0 also designed home pages: sized, configured widget rows and custom widgets (delivered by the `package` step). |
| portal_assemble | Theme, catalog, menu and portal (four update sets) on a page set a completed pages story built; creates no page. |

Portal stories can use the `bands` layout or, since 1.1.0, the `sp_skeleton` layout that mirrors the out-of-box `/sp` home page. `tools/README.md` has the details of every kind.

**The gated workflow** (every step is a command in `tools/run_story.py`):

1. **Step 0, validate** the parameters and colour contrast.
2. **Discover**, read-only: a Grounding Report. A person replies **approve defaults**.
3. **Plan**: the exact records, parameter echo and contrast table. A person replies **approve the plan**.
4. **Build** in one update set per stage, reading every record back.
5. **Verify** from data: baseline comparison and an Instance Scan.
6. **Record**: write the `config/` files, move the story to `Completed_Stories/`, commit when asked.

In Claude Code you say `work EPIC_<n>_STORY_<nnn>_<name>` and the loop above runs, stopping at each gate. A stage that fails stops the run.

## 5. The hard rules (from `CLAUDE.md`)

1. All instance access goes through `bin/snow`; no direct `curl`, no clicking through the UI.
2. Never write without a pinned update set.
3. Never export `SNOW_ALLOW_PROD`; production is human-only.
4. Never invent table or field names; verify against the instance.
5. Code lives in `src/` first, then `bin/snow push`.
6. Never grant `admin` or `security_admin`.
7. ACLs are propose-only.
8. UI Builder is out of scope.
9. This repo talks to its own instance only.

## 6. Conventions worth knowing

- **Update sets:** `EPIC_<n>_STORY<NNN>-<YYYYMMDD>-<slug>`. Portal stories use one per stage (`...-theme`, `-catalog`, `-pages`, `-menu`, `-portal`).
- **Files created for a story** carry the `EPIC_<n>_STORY<NNN>_` prefix; code also keeps the story reference in its header comment or `.meta.json`.
- **Never invent content:** gaps are marked `[CUSTOMER TO SUPPLY: ...]`. No real brands, logos, statistics or personal data, even as samples.
- **Contrast:** every colour pair a story names must pass WCAG (4.5:1 for text, 3:1 for interface elements) before anything is built.
- **The instance adds an automatic "not available for: SNC External" row** to every new catalog item. It is reported and left in place.
- **The tools stop instead of guessing.** Anything never built and checked (a logo, a custom catalog home, an existing theme) is a STOP.

## 7. What is not in Git

`.env` and credentials, the cached token, the audit log, `.snow/runs/`, and Claude's memory notes. Each laptop needs its own OAuth client. The console's
`config.json` and `data/` (chat history, approval log) are also laptop-only. Anything the
next developer must know belongs in `CLAUDE.md`, `FRAMEWORK.md` or this file, not in a memory note.

## 8. Planned integration

An **EPIC Generator** (a ServiceNow app) will turn a Teams transcript or an email into stories. The plan is for it to publish each story file by pull request
into the right client repo's `Open_Stories/`, with status posted back to the story record. The four human gates stay in place.

## 9. The SnowVibe Console (optional screen)

The console is a **local web app** in its own repository, `snowvibe-console`. It is a convenience layer: everything it does can still be done from
a terminal with the commands in section 10, and nothing about the rules in this file changes when it is used.

- **What it gives you.** A backlog of the open stories of every client repo, a Claude Code chat per story, the human gates as buttons (approve
  defaults, rehearse, approve the plan, commit, push), an approval log, and KPIs: stories completed, update sets, records written, checks passed
  and token use.
- **What it is not.** It does not talk to ServiceNow. It starts `claude` inside the client repo, so `CLAUDE.md`, `bin/snow`, the allowlist and the
  pinned-update-set rule apply exactly as before. It never sets `SNOW_ALLOW_PROD`, never reads `.env`, and removes API-key variables so the
  Claude subscription login is used.
- **Where it runs.** On the laptop only, at `http://127.0.0.1:8765`. Start it with `start.cmd` in the console folder. Setup and use are in that
  repo's `README.md`; each client repo it should work with is listed in its `config.json`.
- **How the gates are enforced.** Not by the chat text but by the server. Each run gets one of three permission profiles: `read`, `rehearse` or
  `build`. The `build` profile exists for the single turn that follows the **Approve the plan** click, and only after the plan was shown and the
  reader confirmed it. Approvals are logged with a fingerprint of the story file and of the plan.
- **What a client repo must provide for it.** `tools/run_story.py` and `bin/snow` (so the story steps can run), and stories in `Open_Stories/` with
  the `params` block described in `FRAMEWORK.md`. Story files moved to `Completed_Stories/` are what the KPI "stories completed" counts.
- **Reading its numbers.** Token tiles for "all sessions" count every Claude conversation in the repo's project folder, not only story builds; the
  tiles for "runs from this console" are only what ran through it. "List price" is an estimate, not a bill.

## 10. Quick reference

```
bash bin/doctor                                              check this workstation
python tools/run_story.py <story> validate                   Step 0
python tools/run_story.py <story> discover                   read-only Grounding Report
python tools/run_story.py <story> plan                       the Phase 2 plan
python tools/run_story.py <story> build --stage all --approved   build (after approval)
python tools/run_story.py <story> verify --scan              verify from data
python tools/run_story.py <story> configs                    write the config records
python tools/sync_framework.py --source ../snowvibe-framework   pull framework updates (add --apply to copy)
python -m unittest discover -s tools/tests                   offline self-test
```

**Glossary.** *Update set*: ServiceNow's container for a change. *Pinned update set*: the one the integration user's writes land in. *Allowlist*: the tables `bin/snow` may write.
*Grounding Report*: the read-only discovery result. *Gate*: a point where a person must approve. *Baseline*: the snapshot used to prove nothing existing changed.
