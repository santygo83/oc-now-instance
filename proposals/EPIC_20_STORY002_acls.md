# EPIC 20 STORY 002 — ACL proposal (PROPOSE-ONLY)

> Not part of the Fluent build and never installed. ACLs are propose-only (hard rule 7 /
> design decision D8): a person must review and apply these. Until then only admins see
> the two custom tables.

## Tables created by this story

| Table | Purpose |
|---|---|
| `x_2325281_hcnis_control` | NIS2 control catalogue (read-mostly) |
| `x_2325281_hcnis_check`   | per-device compliance check rows |

## Roles (from STORY 001)

| Role | Scope |
|---|---|
| `x_2325281_hcnis.user` | Health Device NIS2 |
| `x_2325281_hcnis.manager` | Health Device NIS2 |
| `x_2325281_hcnis.admin` | Health Device NIS2 (contains the other two) |

## Proposed access (skeleton — to be applied by a human)

| Table | Operation | Roles |
|---|---|---|
| `x_2325281_hcnis_control` | read | user, manager, admin |
| `x_2325281_hcnis_control` | create/write/delete | admin |
| `x_2325281_hcnis_check` | read | user, manager, admin |
| `x_2325281_hcnis_check` | create/write | manager, admin |
| `x_2325281_hcnis_check` | delete | admin |

Field-level ACLs on the `u_*`-less columns are not required — both tables are owned by
this scope. No ACL payload is installed by this story.
