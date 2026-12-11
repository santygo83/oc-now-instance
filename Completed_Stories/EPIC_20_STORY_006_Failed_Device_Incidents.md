# EPIC 20 STORY 006: Failed device incidents with NIS2 reporting dates

Part 6 of 10. Depends on: STORY 003.

## Story
**As a** nurse, **I want** to report a failed machine quickly, **so that** it is fixed, and a failure of a critical machine is recognised for NIS2.

## Parameters
```yaml
params:
  record_producer: "Report a failed medical device"       # creates a standard incident
  variables: [device (medical devices only, mandatory), what_happened (mandatory), patient_affected (yes/no), cyber_suspected (yes/no)]
  rules:
    - "critical device: impact 1 and urgency 1 if patient affected, else impact 2 and urgency 1 (priority stays calculated by ServiceNow)"
    - "set the device to non-operational while its incident is open; operational again on resolve if no other open incident"
    - "critical device: work note with the NIS2 dates from the opened time: early warning +24 h, incident notification +72 h, final report one month after the notification"
  notification: "critical device incident -> security group from the property"
```
Fluent: `CatalogItemRecordProducer`, `BusinessRule` on `incident` and `ScriptInclude` (`HcnisIncidentService`), `EmailNotification`.

Note: the app **records the dates only**; it does not track submissions or approvals (EPIC 14 STORY 006 shows the fuller version).

## Acceptance criteria
1. A report creates an incident linked to the device with the expected priority (critical and non-critical case).
2. The device status changes on open and on resolve.
3. A critical-device incident has the work note with correct dates; a non-critical one does not.
4. The rules run only for medical devices: an ordinary incident is untouched. `scan point` 0 errors.

## Naming and files
- Config record: `config/EPIC_20_STORY006_incidents.yaml`; Git tag `hcnis-0.6.0`.

## Definition of done
Report and rollback. Move this file to `Completed_Stories/`. Commit only your files. Do not push.
