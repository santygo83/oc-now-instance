# Service Portal Delivery Playbook

Reusable pattern for building a rebranded Service Portal clone (`/sp` → `/<suffix>`)
for any customer, in any domain (finance, automotive, manufacturing, retail, ...).
Distilled from `internal-pdi`'s STORY-003 ("Parcel Services Portal") build — the
first end-to-end run of this pattern. Copy this file's ideas, not its example
domain: everything below is a template with `{{PLACEHOLDERS}}`.

Applies on top of the normal workflow in `CLAUDE.md` (restate → read state →
plan/diff → approval → apply in an update set → verify → report). This playbook
only adds: (a) an intake step to gather domain specifics before writing any
story, and (b) a recommended way to slice one large portal ask into several
small, independently-shippable stories instead of one monolithic one.

---

## 1. When a "build us a portal" request comes in

A full portal (base shell + catalog + KB + branding + navigation) is a
100–150 record build across 5+ ServiceNow table families. STORY-003 did it
as one story and it worked, but it also produced the two biggest risks of
this kind of build in a single pass: a near-miss accidental edit to an OOB
record, and a rushed, incomplete search-source-scoping step at the end when
time/attention had run out. **Default to the phased breakdown in §4** unless
the ask is genuinely small (e.g. "just reskin the homepage, no new catalog").
Phasing gives the customer/PO a working, reviewable checkpoint after each
story instead of one big-bang delivery.

## 2. Step 0 — Customer intake

Before writing *any* story, run this as a prompt (to the customer/PO, or as
the opening message to Claude Code if the consultant already has answers):

> We're building you a dedicated Service Portal, separate from any OOB or
> shared portal on this instance. To scope it, I need:
>
> 1. **Portal identity** — display name, and the short URL suffix it should
>    live at (e.g. `/finco`, `/autoworks`). One word, lowercase, no spaces.
> 2. **Domain** — one line describing the business (e.g. "commercial auto
>    insurance claims", "automotive parts B2B ordering"). This drives the
>    naming of catalog categories, KB topics, and homepage copy — it is not
>    used to invent ServiceNow logic that doesn't exist.
> 3. **Catalog** — do you want a Service Catalog with categories/items for
>    this portal? If yes, list the top-level categories (3–10) and, for each,
>    1–3 example request types. Should items have real variables/workflow, or
>    are these placeholders for now (no fulfilment logic)?
> 4. **Knowledge Base** — do you want a KB? If yes, list the categories
>    (2–5) and roughly how many articles, and whether real article content
>    exists yet or placeholder text is fine for now.
> 5. **Homepage** — which of the OOB homepage tiles should carry over
>    (search, "my open requests", "my recent requests", "get help"/contact,
>    knowledge/FAQ tile), and what should each be relabeled to for this
>    domain?
> 6. **Navigation** — the 4–7 items you want in the header menu, and what
>    each should link to (a page already covered by #3/#4/#5, or something
>    else — say what).
> 7. **Branding** — primary color / logo, if you have them now. If not, say
>    so — a theme record will be created with placeholder colors that can be
>    updated later without touching anything else (see STORY-PORTAL-05).
> 8. **Access** — who can see this portal: all logged-in users, or a specific
>    group/role/company? If a group/role, give its exact name so I can verify
>    it exists rather than guessing (per `CLAUDE.md` rule 4).
>
> I will not invent table names, field names, or a target population for
> anything you leave vague — I'll ground each answer against the instance
> first and flag anything I can't resolve rather than guessing.

Record the answers as a `Portal_Story.md`-style intake doc in the customer's
repo (see STORY-003's `Portal_Story.md` / `homepage_mapping.md` for the shape:
requirements → open questions → a Mapping Report that grounds every OOB
assumption against the real instance before any write happens).

## 3. Monolithic vs phased

| | Single story | Phased (§4) |
|---|---|---|
| Good for | small tweaks to an existing portal; a homepage-only reskin | any new portal from scratch |
| Record count | < 30 | 100+ |
| Review checkpoints | one, at the end | one per phase |
| Risk of an isolation mistake (editing OOB by accident) | higher — many edits happen back-to-back under time pressure | lower — each phase is small enough to verify fully before moving on |

**Default recommendation: always phase a new portal.** It costs nothing but a
few extra update sets, and each one gets its own Instance Scan and rollback
point.

## 4. The phased story set

Copy these into the customer's `STORIES.md` under `## Open`, filling in the
`{{PLACEHOLDERS}}` from the intake answers. Keep them in this order — each
depends on the portal record from Phase 1 existing. Assign real `STORY-NNN`
IDs per that repo's numbering (see `CLAUDE.md` → Naming conventions); the
`PORTAL-0x` labels below are just this playbook's internal reference.

- **PORTAL-01 — Base portal shell.** Clone `/sp`'s structure only (portal
  record, homepage page/container/row/column/instance tree, an empty theme,
  an empty header menu) into `/{{URL_SUFFIX}}`, with no content changes yet —
  every widget instance keeps its OOB title and config. Purpose: prove the
  clone mechanics and the new portal loads before any domain content exists.
  Verify: portal loads at `/{{URL_SUFFIX}}`, structural counts match `/sp`
  exactly, Instance Scan clean, zero `/sp` records touched.

- **PORTAL-02 — Catalog.** Create `{{CUSTOMER}} Catalog`, its categories
  (from intake #3), and items (placeholder or with real variables, per
  intake #3). Link the catalog to the portal (`sc_catalog` field). Do not
  touch the homepage yet.

- **PORTAL-03 — Knowledge Base.** Create `{{CUSTOMER}} Knowledge`, its
  categories and articles (from intake #4). Link to the portal
  (`kb_knowledge_base` field). Note: `kb_category`'s parent is polymorphic
  (`parent_table`+`parent_id`), not a direct KB reference — verify the exact
  fields against `sys_dictionary` before writing, don't assume.

- **PORTAL-04 — Catalog/KB landing pages.** Clone `sc_landing` →
  `{{URL_SUFFIX}}_sc_landing` and `kb_home` → `{{URL_SUFFIX}}_kb_home`,
  pointing at the new catalog/KB from PORTAL-02/03. Set
  `sc_catalog_page`/`kb_knowledge_page` on the portal record.

- **PORTAL-05 — Homepage content and branding.** Repurpose the homepage
  widget instances per intake #5 (relabel tiles, repoint links/tables to the
  new catalog/KB/request tables — verify each widget's actual data-source
  option by reading its server script, since `widget_parameters` often
  carries options not listed in `option_schema`). Apply theme colors/logo
  from intake #7 to the theme record created in PORTAL-01. Keeping this
  separate from PORTAL-01 means branding can change later (a new logo, a
  color tweak) without re-touching structure.

- **PORTAL-06 — Navigation.** Build the header/rectangle menu items from
  intake #6, pointing at the pages created in PORTAL-01/04.

- **PORTAL-07 — Search scoping.** Create catalog/KB-scoped search sources
  (copy the relevant OOB `sys_search_source` + its
  `sys_search_source_filter` with an encoded query limiting results to the
  new catalog/KB) and link them via `m2m_sp_portal_search_source`, replacing
  any generic/unscoped sources used as a placeholder in PORTAL-01. Don't skip
  this one under time pressure — it was the gap STORY-003 shipped without.

- **PORTAL-08 — Access scope.** Apply the restriction from intake #8 (a
  User Criteria + `sp_portal`/`sc_cat_item` linkage, or leave open to all
  logged-in users if that's what was asked). Only create a `user_criteria`
  record if intake #8 named a real, verified group/role/company — otherwise
  leave unrestricted and say so, same precedent as STORY-002's AKS1 gap.

Each phase gets its own update set (`<PROJ>-STORY-NNN-<slug>`), its own
Instance Scan, and moves to `STORIES.md`'s `## Done` with what changed / the
update set name / rollback, exactly like every other story in this repo.

## 5. Guardrails carried forward from STORY-003

- **Never write to a sys_id you haven't just confirmed is the clone, not the
  original.** Before editing any homepage/menu/page instance, dot-walk it
  back to its page (`sp_column → sp_row → sp_container → sp_page`) and
  confirm the page is the new portal's, not `/sp`'s. STORY-003 got this
  wrong once, caught it via the grounding-data comparison, and reverted
  before real damage — but the fix is cheaper than the incident: check
  ancestry *before* the write, not after.
- **Subclassed `sp_instance` rows lose fields if queried/created via the base
  table.** `sp_instance_link`, `sp_instance_ais`, `sp_instance_vlist` (and
  likely others) carry extra fields only visible when you `get`/`create`
  using their own table name. Always read `sys_class_name` first and branch.
- **Never run two `bin/snow`-driven background scripts against the same repo
  concurrently** — they race on the shared OAuth token cache file and one
  will crash partway through. Run page-clone scripts sequentially even when
  it's tempting to parallelize for speed.
- **Never pass `/dev/stdin` as a `bin/snow` payload argument** — `read_payload()`
  only treats `@`-prefixed args as files; build the JSON into a shell
  variable first and pass that.
- **A widget's real configurable options can exceed its documented
  `option_schema`.** Read the widget's server script before assuming an
  option doesn't exist just because it's undocumented.
- **`kb_category`'s parent link is polymorphic**, not a direct FK — verify
  via `sys_dictionary` rather than assuming a `kb_knowledge_base` field
  exists on it.
- Ground every OOB structural assumption in a Mapping Report (see STORY-003's
  `parcel-services-portal/07_homepage/homepage_mapping.md`) **before** the
  build starts, with a STOP marker that only clears once open questions are
  resolved with the customer/PO — don't guess field names or defaults under
  time pressure.

## 6. Known limitations to disclose up front, not discover at the end

Set expectations with the customer/PO before starting: even a fully-built
portal from this playbook will still need, as separate human/manual steps
per `CLAUDE.md`'s Definition of Done —
- WCAG AA contrast check on the applied theme colors,
- responsive rendering check at mobile/tablet/desktop widths,
- a functional login as a real non-admin end user (not the API integration
  account), and
- PO sign-off.

None of these can be fully verified by an agent working through `bin/snow`
alone; say so rather than claiming a build is "done-done" without them.
