# EPIC 20: Health Device NIS2 — order, run and check medical machines (built with ServiceNow Fluent)

A very basic scoped application for a hospital under NIS2 / KRITIS:

1. **Order** health machines from a service catalog (standard `sc_request` / `sc_req_item`); an approved, delivered machine appears in the CMDB.
2. **Report a failed device** as a standard `incident`; critical devices are prioritised and get the NIS2 reporting dates.
3. **Check compliance**: each medical device is checked against a few NIS2 controls (the only 2 custom tables).
4. **See it**: a portal to order, report and view compliance; a dashboard with reports.

Demo organisation (fictional): **Klinikum Beispielstadt**. Work the 10 stories **in order**.

## Design decisions (change before STORY 001)

| # | Decision | Consequence |
|---|---|---|
| D1 | Scoped app `x_1785871_hcnis`, "Health Device NIS2", source in `fluent/hcnis/` | Separate from the pilot (`mdpilot`) and EPIC 12 / 14 / 15 |
| D2 | Devices are standard CIs in **`cmdb_ci_hardware`** (a child of `cmdb_ci`) with `category = Medical device`, `subcategory` = machine type | No new CMDB fields |
| D3 | Requests use `sc_request` / `sc_req_item`; failed devices use `incident` | Standard processes, no copies |
| D4 | **Only 2 custom tables, 5 fields each**: compliance control and compliance check | Nothing else is custom data |
| D5 | KRITIS-critical machine types are a **system property**, not a field | Easy to change per customer |
| D6 | **Everything the app owns is written in Fluent**, demo data included; `bin/snow` is used only to read and verify | One owner per record |
| D7 | Dashboard with Fluent `Dashboard()`; plain reports if that does not work (STORY 009 decides) | No UI Builder data brokers (EPIC 13 issue still open) |
| D8 | **ACLs are propose-only** (CLAUDE.md rule 7): written in Fluent under `proposals/`, outside the build; a person applies them | Until then the demo runs as admin |
| D9 | Releases: one app version per story (0.1.0 … 1.0.0), a Git tag each. **Undo = roll forward** (remove the definition, install a new version) | The pilot showed that installing older code does not remove what a newer version added |

## Before STORY 001: your approval is needed

| # | What | Why |
|---|---|---|
| P1 | Accept the pilot's open points (EPIC 16 STORY 001): rollback context untested, non-admin install untested, publishing untried | So this EPIC is a **PDI demo app**, not yet a client delivery method |
| P2 | Add to `CLAUDE.md`: "EPIC 20 delivery lane: for scope `x_1785871_hcnis` on dev363010, `now-sdk init`, `build`, `transform`, `explain` and `query` may be used, and `install` only through the EPIC 20 wrapper after approval. For this EPIC, app version + Git tag replace the update-set requirement of rule 2 and of the definition of done." | Fluent installs do not use update sets |
| P3 | Keep the SDK login `pdi-pilot` and the deny rules in `.claude/settings.json` | Already in place |

## Rules for every story
- Restate, read, plan, **wait for approval**, build, verify, report.
- Install only through the wrapper; never `--reinstall`. A plain install **silently overwrites** edits made on the instance: change source, not the instance
  (if someone did edit there, run `transform` deliberately and review the diff).
- Never invent a table or field; verify standard fields on the instance first.
- Demo rows are Fluent `Record()` with `$meta: { installMethod: 'demo' }` (untagged data rows can break later installs).
- Legal references are unverified; the app never states that the hospital is compliant. All data is hypothetical.

## Stories

| Story | Title | Version |
|---|---|---|
| 001 | Project, application shell, roles, settings and safety wrapper | 0.1.0 |
| 002 | Compliance data model and control catalogue | 0.2.0 |
| 003 | Medical devices in the CMDB | 0.3.0 |
| 004 | Service catalog for health machines | 0.4.0 |
| 005 | Order approval and fulfilment flow | 0.5.0 |
| 006 | Failed device incidents with NIS2 reporting dates | 0.6.0 |
| 007 | Compliance check process | 0.7.0 |
| 008 | Portal: order, report and view compliance | 0.8.0 |
| 009 | Dashboard and reports | 0.9.0 |
| 010 | Automated tests, demo scenario, guide and release | 1.0.0 |
