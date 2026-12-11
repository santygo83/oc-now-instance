# EPIC 20 STORY 003: Medical devices in the CMDB

Part 3 of 10. Depends on: STORY 001.

## Story
**As a** medical technician, **I want** our health machines kept as CIs, **so that** orders, incidents and checks all point to the same device.

## Parameters
```yaml
params:
  class: cmdb_ci_hardware
  marking: { category: "Medical device", subcategory: "<machine type>" }
  standard_fields_used: [name, serial_number, model_number, manufacturer, department, location, owned_by, install_status, operational_status]
  module: "Medical devices (cmdb_ci_hardware filtered to category = Medical device)"
  kritis_rule: "a device is KRITIS-critical when its subcategory is in property x_1785871_hcnis.kritis.device_types"
  script_include: "HcnisDeviceService: isMedical(ci), isCritical(ci)  (no query inside a loop)"
  demo_devices: 4                           # 2 critical (ventilator, infusion pump), 2 not (ultrasound, lab analyzer)
```
Fluent: `ScriptInclude`, module `Record`, demo CIs as `Record` with `$meta.installMethod: 'demo'`.

## Verify first
- `operational_status` and `install_status` choice values on the instance.
- That demo rows in the standard CMDB table install from a scoped app (if not, record the gap and create them through `bin/snow`).

## Acceptance criteria
1. The module shows exactly the 4 demo devices.
2. `isCritical` is true for the 2 critical types and false for the others; changing the property changes the answer.
3. `scan point` 0 errors on the script include.

## Naming and files
- Config record: `config/EPIC_20_STORY003_devices.yaml`; Git tag `hcnis-0.3.0`.

## Definition of done
Report and rollback. Move this file to `Completed_Stories/`. Commit only your files. Do not push.
