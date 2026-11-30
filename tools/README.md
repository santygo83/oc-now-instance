# tools/ — story workflow tools

One command per step of the story workflow. Every read and write of the instance goes through `bin/snow`; nothing here talks to
ServiceNow directly. Written for the portal, catalog item, approval flow and attach-flow stories (`EPIC_<n>_STORY_00x_*.md`).

```
python tools/run_story.py <story> validate     Step 0: parameters and colour contrast. No instance access.
python tools/run_story.py <story> discover     Phase 1, read only. Grounding Report + baseline snapshot (.snow/runs/).
python tools/run_story.py <story> plan         Phase 2. Portal stories write config/<id>_plan.md and _theme_variables.scss.
python tools/run_story.py <story> package      1.3.0, pages stories with custom_widgets: src/widgets/ -> imports/<update set>.update_set.xml.
python tools/run_story.py <story> build        Phase 3. Needs --approved, or --dry-run to rehearse. Portal: --stage theme|catalog|pages|menu|portal|all
                                               1.4.0, flow stories: --resume finishes a build that stopped after the draft was created (reuses the draft, creates nothing new).
python tools/run_story.py <story> verify       Phase 4, read only. Add --scan for the Instance Scan.
python tools/run_story.py <story> configs      Writes the config/ record(s) from the instance's current state.
python tools/run_story.py <story> complete     Moves the story from Open_Stories/ to Completed_Stories/.
python tools/sync_framework.py --source <framework repo> [--apply]   Brings this repo's framework files up to date (SETUP.md step 12).
```

`<story>` is a path or a prefix, for example `EPIC_8_STORY_001`.

## The gates stay human

The tools do not approve anything. A real `build` refuses to run without `--approved`, which a person passes only after
approving the plan (and after "approve defaults" for the Grounding Report). `--dry-run` runs every read for real, prints every
write instead of making it, and returns placeholder ids, so a build can be rehearsed against the live instance.

## What each story kind does

| Kind | Detected by | Build writes |
|---|---|---|
| portal | `params.portal` + `params.branding` | 5 stages, one update set each: theme (3 records), catalog, pages and images, menu, portal |
| item | `params.variables` + `params.catalog` | category (if missing), item, variables, choices; reuses an existing validation rule |
| flow | `params.flow` + `params.approval` | draft flow header, then publishes the body through the processflow API; model flow found automatically |
| attach | `params.test_order` | sets `flow_designer_flow` on the item, then places ONE test order |
| pages (1.2.0; 1.3.0) | `params.story_kind: pages` | an industry page set in one update set: each page a list of sections from the section library; no portal. 1.3.0: sized, configured widget rows and custom widgets (delivered by `package`) |
| portal_assemble (1.2.0) | `params.story_kind: portal_assemble` | theme, catalog, menu, portal (4 update sets) on a page set a pages story built and recorded; creates no page |

## Pages first, portal later (1.2.0)

A **pages** story builds the pages a vertical needs and nothing else, so a person can review the content before a portal
publishes it. Each page is a list of sections; each section is one full-width container in its band colour, built from
a fixed library: `security_notice`, `hero_search`, `heading`, `text`, `quick_links`, `widget_row`, `list`,
`illustration_cards` (see `validate.PAGE_SECTION_TYPES` and the story template for what each writes). Links use
`page:<key>` for a page of the set and `stock:<id>` for a stock page; a link to a signed-in page carries the set's
`default_roles`. Widgets `/sp` also places copy that instance's settings (`portal.mirror`); not-public widgets on a
public page are a STOP. The palette is **read** from the portal story named in `branding_source`, so both stories
share one palette. `configs` records every page's `sys_updated_on` and `sys_mod_count` (`page_snapshot`).

A **portal_assemble** story names its pages story in `depends_on`. Discovery STOPs unless that story is in
`Completed_Stories/` and every page still equals its `page_snapshot`. The theme, catalog and menu stages are the portal
kind's own; the portal stage writes every `sp_portal` field from a table the plan prints (set, copied from the search
source portal, or left at its default with the reason), never `default` true, then the search source rows in the source
portal's order. Menu items to a signed-in page of the set get the `canSeePage` condition.

## Designed home pages (1.3.0)

1.3.0 extends the **pages** kind so a page drawn by a designer (a dark hero, sized columns of configured widgets, a
custom widget) can be built by the tools instead of by hand. Nothing in a 1.2 story changes meaning.

- **Sized columns.** A `widget_row` column may be `{size: 1..12, widgets: [...]}`; the sizes of a row add up to 12
  (`sp_column.size_sm`). The 1.2 form, a list of lists of names with equal columns, still works. A row is all one form.
- **Configured entries.** A widget entry is a name from the 1.2 library, or a mapping `{widget: <name>, ...}` that sets
  the widget's own options (the `option_schema` names read from the instance):

  | widget | keys | written |
  |---|---|---|
  | `Cool Clock` | `title` (caption), `zone` (IANA), `second_hand_colour` | `sp_instance` title; `zone`, `c_color` |
  | `Report` | `report_title`, `report_table`, `show_title`, `title` | `report_id` = the one `sys_report` with that title on that table (found, never created; none or several is a STOP) |
  | `Simple List` | `title`, `table`, `filter`, `max` (1-50), `list_page` (`stock:<id>`), `secondary_fields` | `sp_instance_vlist` table, filter, `maximum_entries`, `sp_page`, `default_roles` |
  | `Approvals` | `title`, `max` | `portal` true, `max_number_of_elements_shown_on_the_list`; not public, so never on a public page |
  | `HTML` | `text`, `title` | the `html` option |
  | `custom:<id>` | `title` | an instance of a custom widget the story declares |

- **Custom widgets.** `custom_widgets: [{id, name, stem, public}]`. The code lives in `src/widgets/<stem>.*`
  (template, style, client, server, option schema) with a `<stem>.meta.json` sidecar whose `id`, `name` and `public`
  must equal the story's. `bin/snow` does not write `sp_widget`, so `package` writes
  `imports/<pages update set>-widgets.update_set.xml` (stable sys_ids; an existing widget is updated, not duplicated)
  and reads it back. A person imports, previews and commits it. `discover` and `build` STOP until the widget on the
  instance equals `src/` field for field; `verify` checks it again, so an edit made on the instance is caught.
- **Hidden `<h1>`.** `hero_search` takes an optional `h1` text: the Homepage Search title is an `<h2>`, so the page's
  one `<h1>` is a visually hidden (`sr-only`) HTML instance above the search, in the same column.
- **Tagline colour.** A portal_assemble story may set `theme.tagline_colour`; it becomes `$sp-tagline-color` instead of
  the text colour, and validate checks it at 4.5:1 on every band a `hero_search` sits on, so a dark hero is possible.

## Portal layouts

A portal story picks its home-page layout by its parameters:

| Layout | Selected by | Home page |
|---|---|---|
| `bands` | no `params.skeleton` (EPIC 5 and 6) | six colour bands: security notice, quick links, request a service, highlights, announcements, my requests; public |
| `sp_skeleton` (1.1.0) | `params.skeleton.source_portal` | mirrors the out-of-box `/sp` home page: security notice, hero search, three quick links, the stock widget row, highlights; signed-in only |

For `sp_skeleton`, the tools **read** the source portal and never change it. `discover` compares its home page tree, menu and search
sources with the fingerprint recorded in `portal.py` (`SKELETON_FINGERPRINT`, read from `/sp` on 2026-10-26) and STOPs on any
difference, so a platform upgrade that changes `/sp` is noticed before anything is mirrored. Each new widget instance copies the
settings of its `/sp` counterpart (never its column, order or identity); "My Open Requests" lists `sc_req_item` instead of
`service_task`. The menu takes `-> kb home (menu type kb)`, `-> catalog home (menu type sc)`, `-> stock page <id>` and the new
pages; every item to a signed-in page gets the `GlideSPScriptable.canSeePage` condition `/sp` uses. The portal also gets the
search application and the `m2m_sp_portal_search_source` rows, in `/sp`'s order. The theme adds `$sp-tagline-color` (68 variables).
Deliberate differences from `/sp` (security notice first, hero colour instead of image, no Login widget, no scripted Approvals item,
no My Favorites, highlights band, full-width bands) are listed in the plan's skeleton table. The baseline also covers every `/sp`
record that was read, and `verify` proves none of them changed.

## It stops instead of guessing

Only what has actually been built and checked is supported. These are STOPs in `validate`, with the reason printed:
`theme.mode` or `catalog.mode` other than `create_new`; `portal.catalog_home_page: create_new`; a logo or icon file (blocked: `bin/snow`
cannot create that attachment); `knowledge_base`, `theme.footer`, `theme.dark_theme` non-empty; `draw_original_svgs: false`; page
lists other than the standard three pages; for `bands`, menu lists other than the standard four items and any search setting; for
`sp_skeleton`, a home page that is not signed-in only, a widget the tools cannot place, a quick-link target or template they do not
know, and a menu item that points at neither a new page nor a stock page; creating a validation rule (needs approval; create it by hand).
Extend the tools and add a test before lifting any of these.

Other guards: names that already exist, widgets that are not public, a missing stock page, missing local illustration files,
a model flow that does not have exactly the required shape, test values that are not choices of their variable, a changed day
(`--required-by`), and any model wording surviving in a new flow body.

## Notes

- **Illustrations are not drawn by the tools.** Draw the SVGs (480x320, palette colours, no text, no faces) into `config/images/`
  before the pages stage; `discover` lists any that are missing.
- **Highlight headings** are an optional story parameter, `content.highlight_headings` (three texts). Without it the headings are
  `[CUSTOMER TO SUPPLY: heading]`.
- **Resuming a stopped build.** A stage that stops part-way leaves records behind. `verify` shows what exists. Resume in the same
  update set without duplicating or deleting; the stage guards (name already exists) will refuse to start over.
- `configs` and `plan` refuse to overwrite existing files without `--force`. Decisions and deviations are written by hand into the
  config file under a `decisions:` key; regenerating overwrites them.
- Everything is looked up by name on the instance, so any stage or step can run alone, in any session, on any laptop.

## Tests

```
python -m unittest discover -s tools/tests                      offline, about a second
SNOWVIBE_LIVE=1 python -m unittest discover -s tools/tests -v   also re-verifies every built story against the instance (read only, several minutes)
```

The offline tests include a golden check: the theme generated from each built portal story must equal the variables that were applied.

The sync's own tests are in `tools/tests/test_sync.py`; `tools/tests/fixtures/` holds a valid portal story so the tests do not depend on a repo having stories.
