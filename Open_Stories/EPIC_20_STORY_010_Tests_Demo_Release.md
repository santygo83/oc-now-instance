# EPIC 20 STORY 010: Automated tests, demo scenario, guide and release

Part 10 of 10. Depends on: STORIES 001–009.

## Story
**As the** delivery lead, **I want** tests, a demo script and a release note, **so that** the app can be shown and maintained by someone else.

## Parameters
```yaml
params:
  atf_suite: "Health Device NIS2"          # server steps only: catalog UI steps need a browser test runner
  tests: [critical device incident gets priority and NIS2 dates, new device gets one check per control, result sets next review]
  scenario: "order a ventilator -> approve -> deliver (device appears) -> checks created -> report it failed -> priority and NIS2 dates -> resolve -> record one check non-compliant -> portal and dashboard before and after"
  guide: "docs/hcnis/EPIC_20_STORY010_demo_guide.md (one page: story line, clicks, questions, disclaimer)"
  release: "docs/hcnis/EPIC_20_STORY010_release_note.md: version 1.0.0, install command, roll-forward steps, what Fluent did not cover"
```
Fluent: `Test`, `TestSuite`.

## Acceptance criteria
1. The suite runs and passes; the scenario reaches its last step with expected and actual results recorded.
2. A fresh clone builds with `npm ci` and `now-sdk build`.
3. A Fluent coverage list: what was written in Fluent, what needed `Record`, what could not be done in Fluent.

## Naming and files
- Config record: `config/EPIC_20_STORY010_release.yaml`; Git tag `hcnis-1.0.0`.

## Definition of done
Report. Move this file and `EPIC_20.md` to `Completed_Stories/`. Commit only your files. Do not push.
