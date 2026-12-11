# EPIC 20 STORY 004: Service catalog for health machines

Part 4 of 10. Depends on: STORY 001.

## Story
**As a** clinician, **I want** to order a health machine from a catalog, **so that** the request is complete and trackable.

## Parameters
```yaml
params:
  catalog: "Health Machines"               # no hyphens: an out-of-box rule restricts catalog names
  category: "Medical machines"
  items: ["Order a ventilator", "Order an infusion pump", "Order a patient monitor"]
  variable_set: [department (cmn_department, mandatory), location, quantity (1-5), needed_by (date), justification (mandatory)]
  records_created: "standard sc_request and sc_req_item"
```
Fluent: `Record` for catalog and category (no dedicated API seen), `CatalogItem`, `VariableSet`, `CatalogClientScript` or `CatalogUiPolicy` only if needed.

## Acceptance criteria
1. The 3 items are in the catalog and category.
2. An order through the catalog API creates one request and one requested item holding the variable values.
3. Quantity outside 1–5 is refused.

## Naming and files
- Config record: `config/EPIC_20_STORY004_catalog.yaml`; Git tag `hcnis-0.4.0`.

## Definition of done
Report and rollback. Move this file to `Completed_Stories/`. Commit only your files. Do not push.
