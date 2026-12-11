# EPIC 20 STORY 007: Compliance check process

Part 7 of 10. Depends on: STORIES 002 and 003.

## Story
**As a** compliance manager, **I want** every medical device checked against every active control and reminded when a check is due, **so that** gaps are visible early.

## Parameters
```yaml
params:
  generate: "after insert of a medical device: one check per active control, result not_checked"
  review: "when result changes from not_checked: next_review = today + property check.review_months"
  overdue_job: "daily: next_review passed -> result not_checked and one email to the managers"
  score: "compliant checks / all checks, shown as a percentage (illustrative)"
  demo_checks: "16 checks (4 devices x 4 controls) with a mix of results, as demo data"
```
Fluent: `BusinessRule`, `ScriptInclude` (`HcnisComplianceService`), `ScheduledScript`, `EmailNotification`, demo `Record`s.

## Acceptance criteria
1. A new medical device gets exactly one check per active control; no duplicates on update.
2. Setting a result sets the next review date; the job resets an overdue check (tested with a temporary date).
3. `getScore()` equals a count of the records. No query inside a loop; `scan point` 0 errors.

## Naming and files
- Config record: `config/EPIC_20_STORY007_compliance-checks.yaml`; Git tag `hcnis-0.7.0`.

## Definition of done
Report and rollback. Move this file to `Completed_Stories/`. Commit only your files. Do not push.
