# EPIC 20 STORY 009: Dashboard and reports

Part 9 of 10. Depends on: STORY 007.

## Story
**As a** manager, **I want** a dashboard in ServiceNow, **so that** I can follow compliance, device incidents and orders.

## Parameters
```yaml
params:
  dashboard: "Health Device NIS2"
  reports:
    - "Compliance checks by result"
    - "Non-compliant checks by control"
    - "Open medical device incidents by priority"
    - "Machine orders by stage"
    - "Medical devices by operational status"
  first_choice: "Fluent Dashboard() with its widgets"
  fallback: "if the dashboard does not render or cannot hold these, plain reports (Record on sys_report) with a menu module each; say which was used and why"
```
Fluent: `Dashboard`, `Record` for reports.

## Acceptance criteria
1. Each report's total equals the record count of its filter.
2. A person opens the dashboard (or the reports) and each shows data.
3. Drill-down from each report opens the records.

## Naming and files
- Config record: `config/EPIC_20_STORY009_dashboard.yaml`; Git tag `hcnis-0.9.0`.

## Definition of done
Report and rollback. Move this file to `Completed_Stories/`. Commit only your files. Do not push.
