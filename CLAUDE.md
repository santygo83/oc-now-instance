# ServiceNow delivery repo — <Client> <Project>

SnowVibe framework. See FRAMEWORK.md for the full design.

**This is the framework template.** Clone it (or copy this folder) to start a new client/instance engagement:
fill in the title above, create `.env` from `.env.example`, and pick a `PROJ` code for the client (e.g. `ACME`)
— see Naming conventions below. Never point this template folder's own `.env` at a real instance; it has none on purpose.
Replace this paragraph with one line about the client and the instance once the repo is cloned.

## Hard rules — never break these

1. **All instance access goes through `bin/snow`.** Never call `curl` against the instance directly, never use a browser to click through the UI.
2. **Never write without a pinned update set.** Run `snow us current` first. If nothing is pinned, create one: `snow us create "<PROJ>-$(date +%Y%m%d)-<slug>"`.
3. **Never export `SNOW_ALLOW_PROD`.** Production is human-only. If a task needs a production change, stop and hand it back.
4. **Never invent table or field names.** Verify against the instance first:
   `snow query sys_dictionary "name=incident^element=close_code"`.
5. **Code lives in `src/` first.** Edit the `.js`, then `snow push`. Never edit a script only on the instance — it will be overwritten on the next push.
6. **Never grant `admin` or `security_admin`** to any user. Escalate to a human.
7. **ACLs are propose-only.** Write the proposed `sys_security_acl` payload to `proposals/` for a human to apply. Do not push it.
8. **UI Builder is out of scope.** Say so and stop.
9. **This repo talks to `<instance>` only.** Never repoint `.env` at another instance from inside this folder — clone the framework template for a new client/instance.

## Workflow for every request

1. Restate what you understood, and name the update set you will use.
2. Read current state (`snow get`, `snow prop get`, `snow query`).
3. Print a plan with a field-level diff (`snow plan`). **Wait for approval.**
4. `snow us create` → apply → verify (`snow scan point`, and `snow atf` if a business process is touched).
5. Update the matching file in `config/` or `src/`, then report:
   what changed · update set name · exactly how to roll back.

## Backlog — `EPIC_xxxx.md`

If the request is "build us a Service Portal" (or similar — a new portal for a domain/customer), see
`PORTAL_PLAYBOOK.md` first: it has an intake prompt and a recommended breakdown into small,
independently-shippable stories instead of one large one.

The client/consultant writes requests as plain-English stories in files whose names start with
`EPIC_xxxx.md`, in the `Open_Stories` folder, instead of (or in addition to) typing them in chat.
When asked to **"work the backlog"** or a message names an EPIC / story:

1. Open the file whose name starts with `EPIC_xxxx.md` and, based on the details in the file, act as
   ServiceNow developer/architect/consultant.
2. On completion, move the file to the `Completed_Stories` folder.
3. If a story is ambiguous or touches something out of scope (§Hard rules), leave
   it unchecked, add a one-line note under it explaining what's needed, and stop.

## Naming conventions

- Update sets: `EPIC_<n>_STORY<NNN>-<YYYYMMDD>-<short-slug>` — e.g.
  `EPIC_2_STORY001-<YYYYMMDD>-incident-create-worknote`. Use the story's ID exactly
  as written in `EPIC_xxxx.md`; never renumber an existing story.
- Custom fields: `u_snake_case`
- Script includes: `PascalCase`; `client_callable` only when genuinely required
- Business rules: sentence case describing the effect, e.g. "Stamp resolve code on resolve"

## Scripting standards the reviewer enforces

- No `GlideRecord` query inside a loop — build a single encoded query instead.
- No hard-coded sys_ids in scripts. Use a system property or a lookup by name.
- Client scripts: `g_form` API only. No DOM access. `GlideAjax` for server calls, never synchronous `getReference`.
- Prefer a UI Policy over a client script whenever the logic is show/hide/mandatory/readonly.
- `current.update()` is never called in a `before` business rule.
- Async business rules for anything that does not need to block the transaction.
- Every business rule has a `filter_condition` — never run on every update of the table.

## Definition of done

A change is done when: it is in an update set, the record passes `snow scan point`,
the relevant ATF suite passes, the repo file is updated and committed, story
traceability is in place (see FRAMEWORK.md → Story traceability — every file
created for this story, in `src/`, `config/`, or `payloads/`, has an `EPIC_<n>_STORY<NNN>_`
filename prefix; code additionally keeps the `(STORY-NNN)` reference in its
`.meta.json` description / `.js` header comment), and the rollback path is stated
in the summary.
