# EPIC 20 STORY 008: Portal — order, report and view compliance

Part 8 of 10. Depends on: STORIES 004, 006 and 007.

## Story
**As a** hospital employee, **I want** one portal to order machines, report a failure and see our NIS2 position, **so that** I do not need the ServiceNow back end.

## Parameters
```yaml
params:
  portal: { title: "Health Device NIS2", url_suffix: hcnis, catalog: "Health Machines" }
  pages:
    hcnis_home: "three actions: Order a machine, Report a failed device, My requests"
    catalog: "standard Service Portal catalog and item pages (browse and order)"
    hcnis_compliance: "widget: score, checks by result and by control, list of non-compliant devices; every figure opens its records"
  access: "compliance page limited to the manager role"
  theme: "simple theme, WCAG 2.1 AA contrast"
  footer: "Hypothetical demonstration data. Figures are illustrative; legal references are unverified; this is not a certification."
```
Fluent: `ServicePortal`, `SPTheme`, `SPPage`, `SPWidget`, `SPMenu`.

## Acceptance criteria
1. From the portal an item can be ordered and a failed device reported (proven through the portal page and catalog APIs; a person also clicks it).
2. Every compliance figure equals the count of the records it links to.
3. Widget code: no query in a loop, no hard-coded sys_id.

## Naming and files
- Config record: `config/EPIC_20_STORY008_portal.yaml`; Git tag `hcnis-0.8.0`.

## Definition of done
Report the URL, checks and rollback. Move this file to `Completed_Stories/`. Commit only your files. Do not push.
