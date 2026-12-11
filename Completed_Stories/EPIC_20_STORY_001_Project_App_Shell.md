# EPIC 20 STORY 001: Project, application shell, roles, settings and safety wrapper

Part 1 of 10 (read `Open_Stories/EPIC_20.md` first; P1–P3 must be done).

## Story
**As the** delivery lead, **I want** the Fluent project, the application and its guard rails, **so that** every later story is built the same safe way.

## Parameters
```yaml
params:
  folder: "fluent/hcnis/"
  app: { name: "Health Device NIS2", scope: x_1785871_hcnis, version: "0.1.0", sdk: "4.14.4" }
  roles: [x_1785871_hcnis.user, x_1785871_hcnis.manager, x_1785871_hcnis.admin]   # admin contains the others
  properties:
    x_1785871_hcnis.kritis.device_types: "Ventilator,Infusion pump,Patient monitor"
    x_1785871_hcnis.reporting.early_warning_hours: 24
    x_1785871_hcnis.reporting.notification_hours: 72
    x_1785871_hcnis.check.review_months: 12
    x_1785871_hcnis.notify.security_group: "HCNIS Security"
  menu: "Health Device NIS2"
  wrapper: "tools/dev/EPIC_20_STORY001_fluent.sh"        # the pilot wrapper for fluent/hcnis, installing demo data
```
Fluent: `init`, `Role`, `Property`, `ApplicationMenu`.

## Acceptance criteria
1. The app, 3 roles, 5 properties and the menu are installed and read back through `bin/snow`.
2. The wrapper refuses a wrong instance, a production name, a missing `--approved` and `--reinstall`.
3. A second install of the same version changes nothing (record count).
4. ACL proposal skeleton in `proposals/` (not in the build).

## Naming and files
- Config record: `config/EPIC_20_STORY001_app-shell.yaml`; Git tag `hcnis-0.1.0`.

## Definition of done
Report version, records and rollback. Move this file to `Completed_Stories/`. Commit only your files. Do not push.
