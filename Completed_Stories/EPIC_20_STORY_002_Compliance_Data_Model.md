# EPIC 20 STORY 002: Compliance data model and control catalogue

Part 2 of 10. Depends on: STORY 001.

## Story
**As a** compliance manager, **I want** a short list of NIS2 controls and a place to record whether each device meets them, **so that** compliance is a record, not an opinion.

## Parameters
```yaml
params:
  tables:                                   # the only custom tables of this app, 5 fields each
    control:                                # x_1785871_hcnis_control
      fields: [name, nis2_reference, domain (access|incident|supply_chain|continuity), description, active]
    check:                                  # x_1785871_hcnis_check
      fields: [control (reference), device (reference cmdb_ci), result (not_checked|compliant|partly|non_compliant), next_review (date), notes]
  layouts: "list and form for both tables; menu modules Controls and Compliance checks"
  catalogue:                                # hypothetical, legal references unverified
    - { name: "Access to the device is controlled",          nis2_reference: "Art. 21(2)(i)", domain: access }
    - { name: "Device incidents are handled and reported",   nis2_reference: "Art. 21(2)(b)", domain: incident }
    - { name: "Supplier security is agreed in the contract", nis2_reference: "Art. 21(2)(d)", domain: supply_chain }
    - { name: "A fallback exists if the device fails",       nis2_reference: "Art. 21(2)(c)", domain: continuity }
```
Fluent: `Table`, columns, `Form`, `List`, application menu modules, `Record` with `$meta.installMethod: 'demo'`.

## Acceptance criteria
1. Both tables exist with exactly these fields (read back from `sys_dictionary`).
2. The 4 controls are installed as demo data; installing again does not duplicate them.
3. Build is type-clean; install succeeds.

## Naming and files
- Config record: `config/EPIC_20_STORY002_data-model.yaml`; Git tag `hcnis-0.2.0`.

## Definition of done
Report and rollback. Move this file to `Completed_Stories/`. Commit only your files. Do not push.
