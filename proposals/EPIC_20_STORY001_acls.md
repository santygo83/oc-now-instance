# EPIC 20 STORY 001 — ACL proposal skeleton (PROPOSE-ONLY)

> Not part of the Fluent build and never installed. ACLs are propose-only (hard rule 7):
> a person must review and apply these. Until then the demo runs as admin.

## Roles created by this story

| Role | Scope | Contains |
|---|---|---|
| `x_2325281_hcnis.user` | Health Device NIS2 | — |
| `x_2325281_hcnis.manager` | Health Device NIS2 | — |
| `x_2325281_hcnis.admin` | Health Device NIS2 | user, manager |

Role `sys_id`s are generated at install time and read back via `bin/snow query sys_user_role`.
Fill them in before applying any ACL.

## Proposed ACLs (skeleton — to be completed in later stories)

Standard tables used by the EPIC: `cmdb_ci` (devices), `sc_req_item` (orders),
`incident` (failed devices). Placeholder records only — no sys_ids, no operations are
finalised until the data model (STORY 002/003) and processes (STORY 005/006) exist.

```json
{
  "propose_only": true,
  "note": "Fill in role sys_ids from `bin/snow query sys_user_role` after install.",
  "acls": []
}
```
