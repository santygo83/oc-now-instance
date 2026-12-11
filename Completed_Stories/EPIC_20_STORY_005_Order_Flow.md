# EPIC 20 STORY 005: Order approval and fulfilment flow

Part 5 of 10. Depends on: STORIES 003 and 004.

## Story
**As a** department head, **I want** to approve machine orders, and **as a** medical technician to record delivery, **so that** only approved machines enter the CMDB.

## Process
`Requested → Department head approval → Fulfilment task "Deliver and test the machine" → Device CI(s) created → Closed complete`
(rejected: item closed, nothing created).

## Parameters
```yaml
params:
  flow: "HCNIS machine order"              # catalog trigger, set on the 3 items
  approver: "dept_head of the department variable"
  fulfilment_group: "HCNIS Medical Technology"
  on_task_closed: "create one cmdb_ci_hardware per quantity: category Medical device, subcategory from the item, department, location, operational"
  notifications: [approval needed, order rejected, machine ready]
  quantity_limit: "first step of the flow: reject the item (with a comment) if the quantity answer is not 1-5; the catalog API accepts any value (STORY 004 finding)"
```
Fluent: `Flow` (service catalog trigger, ask for approval, catalog task, create record), `EmailNotification`.

## Verify first
- Use departments whose head has notifications **enabled** (the pilot's first email test failed only for this reason).

## Acceptance criteria
1. A new order asks the department head for approval; rejection creates no CI.
2. Approval creates the fulfilment task; closing it creates exactly `quantity` CIs (checked with quantity 2; temporary CIs removed).
3. The flow opens and is readable in Flow Designer (a person checks).
4. An order with quantity 7 (through the catalog API) is rejected: no approval, no task, no CI.

## Naming and files
- Config record: `config/EPIC_20_STORY005_order-flow.yaml`; Git tag `hcnis-0.5.0`.

## Definition of done
Report one order end to end and rollback. Move this file to `Completed_Stories/`. Commit only your files. Do not push.
