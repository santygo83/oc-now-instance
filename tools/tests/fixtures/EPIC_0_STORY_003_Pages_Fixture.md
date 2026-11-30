# EPIC 0 STORY 003 (test fixture): Build the "{params.identity.industry}" page set for {params.identity.customer_name} (pages only, no portal)

You are an expert ServiceNow Service Portal developer and product owner. Follow CLAUDE.md hard rules; where this story is stricter, it wins.

Part 1 of 2. This story builds the **pages** an industry needs, on their own. STORY 002 builds the **portal** that shows them (theme, catalog, menu, portal record). Pages first lets a person review and sign off the content before anything is published as a portal.

## Story
**As a** {params.identity.audience} of {params.identity.customer_name},
**I want** a set of pages laid out like the standard ServiceNow Service Portal and written for {params.identity.industry},
**so that** the portal built in STORY 002 has reviewed, industry-specific pages to show.

## How to read this story
- Every value in `params` is filled by the Product Owner. `{params.x.y}` in the text means that value. Each parameter line ends with a comment: **label | type | required or optional | rule**. The values shown are demo defaults for the Travel vertical and are runnable as they stand.
- **To reuse this story for another customer or industry**, change only `params`: `identity`, `page_set.prefix`, `page_backgrounds`, `illustrations`, `security_text`, `restrictions` and the `pages` list. The text below the parameters never names an industry.
- **Before any instance work, validate the parameters.** A required value that is empty, or one that breaks its rule, is a STOP: say which parameter and why, and ask. Never invent a value, and never change a colour silently.
- In the plan, include a **parameter echo table** (parameter, record and field, exact value). After the build, every parameter must appear in it or be listed as "not applied" with the reason.

## Tooling note (read first)
This story uses the **`pages`** story kind, which `tools/run_story.py` supports from framework **1.2.0** (`story_kind: pages` selects it). Work it with the usual commands and gates: `validate`, `discover` (STOP), `plan` (STOP; writes `config/<id>_plan.md`), `build --approved` (one update set), `verify --scan`, `configs` (records every page's snapshot, which STORY 002 depends on), `complete`. With an older framework the story cannot be parsed; sync the framework first (`SETUP.md` step 12).

## Reference: the out-of-box `/sp` home page on this instance
Read on 2026-10-27. The `sp_skeleton` model below mirrors it; discovery re-reads it and STOPs on any difference (framework 1.1.0 records it as `SKELETON_FINGERPRINT`).

| `/sp` part | Widget (instance table) | Public |
|---|---|---|
| Hero, background image | Homepage Search "How can we help?" (`sp_instance_ais`) | yes |
| Quick links, 3 columns | Icon Link "Request Something", "Knowledge Base", "Get Help" (`sp_instance_link`) | yes |
| Widget row, column 1 | Current Status · KB News · KB Top Rated | yes |
| Widget row, column 2 | My Surveys · Announcements | **no** |
| Widget row, column 3 | Login · Approvals · Simple List "My Open Incidents" · Simple List "My Service Requests" | Approvals **no** |
| Page `index` | signed-in only (`public` false) | |

## Parameters (filled by the Product Owner)
```yaml
params:
  story_kind: pages                                           # Story kind | choice [pages] | required | tells the tools this is a page-set story

  identity:
    customer_name: "Demo Travel Group"                        # Customer name | text | required | fictional unless the PO supplies a real name
    industry: "travel: leisure holidays, business travel and group tours"   # Industry | text | required
    audience: "travellers, travel consultants and customer service agents"   # Audience | text | required
    accessibility_standard: "WCAG 2.1 AA"                     # Accessibility standard | choice [WCAG 2.1 AA, WCAG 2.2 AA] | required

  branding_source: "EPIC_0_STORY_004"                        # Where the palette lives | story id of the portal story | required | the 13 palette roles are read from that story so the pages and the portal share one palette; that story must exist in Open_Stories or Completed_Stories

  page_set:
    prefix: "trv"                                             # Page id prefix | text, letters/digits/underscore | required | every page id is <prefix>_<key>; must be unused
    default_roles: "snc_internal,snc_external"                # Roles for signed-in pages and links | roles | required | used for access: signed_in pages and for links to signed-in stock pages
    update_set_pattern: "EPIC_0_STORY003-{date}-pages"       # Update set | text | required | one update set for the whole page set

  page_backgrounds:                                           # Band colours | 6-digit hex | required | each section names one; contrast is checked against the palette from branding_source
    security_notice: "#0B2540"                                # Dark band for the security notice | colour | required | text on it is navbar_text
    hero: "#E3F0F8"                                           # Hero (search) band | colour | required
    quick_links: "#F4F8FB"                                    # Quick links band | colour | required
    widgets: "#F4F8FB"                                        # Widget row band | colour | required
    content: "#FFFFFF"                                        # Text content band | colour | required
    highlights: "#FDF1E7"                                     # Illustration cards band | colour | required

  illustrations:
    draw_original_svgs: true                                  # Draw original illustrations | boolean | required | 480x320 SVG, palette colours only, no text, no faces, no real brands
    items:
      - { file: "config/images/trv-journey.svg",  shows: "a suitcase beside a winding road leading to hills" }
      - { file: "config/images/trv-plane.svg",    shows: "a plain aircraft silhouette over clouds, no airline markings" }
      - { file: "config/images/trv-map.svg",      shows: "a folded map with a dotted route and a location pin" }

  security_text: "Protect traveller privacy: never share passport numbers, booking references, payment card details or travel plans outside approved systems. [CUSTOMER TO SUPPLY: the incident-reporting contact and the approved wording]"   # Security notice | text | required | first section on every page that lists it

  restrictions: "No real airline's, rail operator's, hotel brand's or travel body's name, logo, colours or wording; no prices, fares, availability, visa, health, insurance, safety or legal advice; no promises about delays, refunds or compensation."   # Content restrictions | text | required

  pages:                                                      # The page set | list | required | key, title, access, sections; section types are listed under "Section library"
    - key: home
      title: "Home"
      access: signed_in                                       # Access | choice [public, signed_in] | required | signed_in = public false, as /sp index
      model: sp_skeleton                                      # Model | choice [none, sp_skeleton] | optional | sp_skeleton = the hero, quick links and widget row copy their /sp counterparts' settings
      sections:
        - { type: security_notice, band: security_notice, h1: "Demo Travel Services" }
        - { type: hero_search, band: hero, title: "Where can we help you travel?" }
        - type: quick_links
          band: quick_links
          links:
            - { title: "Plan a trip",    glyph: "plane",        target: "stock:sc_home",     template: "Color Box",   description: "Browse travel services and raise a request" }
            - { title: "My trips",       glyph: "suitcase",     target: "stock:my_requests", template: "Circle Icon", description: "See the travel requests you have raised" }
            - { title: "Travel guides",  glyph: "book",         target: "stock:kb_view2",    template: "Circle Icon", description: "[CUSTOMER TO SUPPLY: what the travel guides cover]" }
            - { title: "Get help",       glyph: "life-ring",    target: "page:help",         template: "Circle Icon", description: "Contact the travel support team" }
        - type: widget_row
          band: widgets
          columns:
            - ["Current Status", "KB Most Viewed"]
            - ["Announcements"]
            - ["Approvals", "Simple List: My open requests"]
        - { type: illustration_cards, band: highlights, headings: ["[CUSTOMER TO SUPPLY: heading]", "[CUSTOMER TO SUPPLY: heading]", "[CUSTOMER TO SUPPLY: heading]"], captions: ["[CUSTOMER TO SUPPLY: short caption]", "[CUSTOMER TO SUPPLY: short caption]", "[CUSTOMER TO SUPPLY: short caption]"] }

    - key: plan
      title: "Plan and book travel"
      access: signed_in
      sections:
        - { type: heading, band: content, h1: "Plan and book travel", text: "[CUSTOMER TO SUPPLY: how travel is requested and who approves it]" }
        - type: quick_links
          band: quick_links
          links:
            - { title: "Request travel",      glyph: "plane",     target: "stock:sc_home",     template: "Color Box",   description: "Raise a travel request" }
            - { title: "My travel requests",  glyph: "list",      target: "stock:my_requests", template: "Circle Icon", description: "Track your requests" }
            - { title: "Approvals",           glyph: "check",     target: "stock:approvals",   template: "Circle Icon", description: "Requests waiting for your decision" }
        - { type: list, band: widgets, title: "My open travel requests", table: sc_req_item, filter: "active=true^requested_for=javascript:gs.getUserID()" }

    - key: before_you_go
      title: "Before you travel"
      access: signed_in
      sections:
        - { type: security_notice, band: security_notice, h1: "Before you travel" }
        - { type: text, band: content, blocks: ["[CUSTOMER TO SUPPLY: travel documents the organisation requires]", "[CUSTOMER TO SUPPLY: where to find the approved travel policy]", "[CUSTOMER TO SUPPLY: who to contact before departure]"] }
        - type: widget_row
          band: widgets
          columns:
            - ["KB Most Viewed"]
            - ["KB Top Rated"]
            - ["KB News"]

    - key: disruptions
      title: "Travel disruptions"
      access: signed_in
      sections:
        - { type: heading, band: content, h1: "Travel disruptions", text: "[CUSTOMER TO SUPPLY: what to do when travel is disrupted, and the out-of-hours contact]" }
        - type: widget_row
          band: widgets
          columns:
            - ["Current Status"]
            - ["Announcements"]
            - ["Simple List: My open requests"]
        - type: quick_links
          band: quick_links
          links:
            - { title: "Report a travel problem", glyph: "exclamation-triangle", target: "stock:sc_home", template: "Color Box",   description: "Tell us about a disrupted trip" }
            - { title: "Get help",                glyph: "life-ring",            target: "page:help",     template: "Circle Icon", description: "Contact the travel support team" }

    - key: help
      title: "Get help"
      access: public
      sections:
        - { type: security_notice, band: security_notice, h1: "Get help" }
        - { type: text, band: content, blocks: ["[CUSTOMER TO SUPPLY: contact details, opening hours and how to get help]"] }

    - key: accessibility_statement
      title: "Accessibility statement"
      access: public
      sections:
        - { type: text, band: content, h1: "Accessibility statement", blocks: ["[CUSTOMER TO SUPPLY: the accessibility statement]"] }
```

## Section library (the only section types; anything else is a STOP)
Every section is one `container-fluid` container whose `background_color` is its `band`. Widgets are looked up by name or id, never by a guessed sys_id. A section on a **public** page may only use widgets whose `public` flag is true.

| Type | Records it writes | Widget (instance table) | Rules |
|---|---|---|---|
| `security_notice` | 1 row, 1 column, 1 instance | HTML | `security_text` in a `navbar_text` wrapper, then the page's `<h1>` from `h1`. If a page lists it, it is the page's **first** section |
| `hero_search` | 1 row, 1 column, 1 instance | Homepage Search (`sp_instance_ais`) | title from `title`; with `model: sp_skeleton` the other options copy `/sp`'s hero |
| `heading` | 1 row, 1 column, 1 instance | HTML | the page's `<h1>` from `h1`, then `text` as a paragraph |
| `text` | 1 row, 1 column, 1 instance | HTML | optional `h1`; each entry of `blocks` is one paragraph |
| `quick_links` | 1 row, one column per link (size 12 / number of links, sm 6), 1 instance each | Icon Link (`sp_instance_link`, type page) | `target` is `page:<key>` (a page in this set) or `stock:<id>` (an existing stock page); `template` is a `link_template` choice: Top Icon, Circle Icon or Color Box; a link to a signed-in stock page gets `default_roles` |
| `widget_row` | 1 row, one column per entry of `columns` (sm 12 / number of columns), one instance per widget | stock widgets by name: Current Status, KB News, KB Top Rated, KB Most Viewed, Announcements, Approvals, My Surveys, "Simple List: My open requests", "Simple List: My open incidents" | settings copied from the matching `/sp` instance when there is one; "My open requests" lists `sc_req_item`, filter `active=true^requested_for=javascript:gs.getUserID()`; not-public widgets are a STOP on a public page |
| `list` | 1 row, 1 column, 1 instance | Simple List (`sp_instance_vlist`) | `title`, `table`, `filter` from the section; roles `default_roles` |
| `illustration_cards` | 1 row, 3 columns, 3 instances | HTML | each: `<img src="/<file name>" alt="">`, `<h2>` heading, caption paragraph; needs exactly 3 illustrations, headings and captions |

Exactly one `<h1>` per page: from the first section that sets `h1`. Any section that sets a second `h1` is a STOP.

## Scope
- **New:** one `sp_page` per entry in `pages` (id `<prefix>_<key>`, `title`, `public` from `access`, `roles` empty, `draft` false); its containers, rows, columns and widget instances per the section library; the illustrations (`db_image`).
- **Reference only:** the `/sp` portal and its records; every stock widget; every stock page named by a `stock:` target. Nothing existing is edited.
- **Not in scope:** the portal, theme, catalog and menu (STORY 002); real names, prices, fares, schedules, advice or claims (see `restrictions`); a custom catalog page.

## Workflow (stop at each gate)
0. **Validate the parameters.** Every page key is unique and snake_case; every `page:` target names a key in this set; every section type is in the library; every `band` exists in `page_backgrounds`; one `<h1>` per page; a security notice, where listed, is first; widgets on public pages are public (read in discovery). Read the 13 palette roles from `branding_source`, then check, by relative luminance: `text`, `text_muted`, `primary`, `secondary`, `tertiary`, `critical`, `warning_text`, `success` (4.5:1) and the computed input border (3:1) on every light band; `navbar_text` (4.5:1) and `accent_on_dark` (3:1) on the dark `security_notice` band. If a colour fails, report the pair, the ratio and the nearest passing alternative, and STOP.
1. **Discovery, read-only, then STOP.** A Grounding Report:
   - auth test, pinned update set; every page id `<prefix>_<key>` and every image name unused;
   - each widget the sections use: sys_id, `public`, `roles`, `data_table`; for `model: sp_skeleton`, the `/sp` tree compared with the reference table above (any change is a STOP);
   - each `stock:` target page: sys_id, `public`, `roles`;
   - snapshot (`sys_updated_on`, `sys_mod_count`) of every portal, theme and stock page referenced, and of the `/sp` records read;
   - every table written is in `.snow/allowlist.txt`;
   - open questions.
2. **Plan, then STOP for approval.** Per page: id, access, and a section table (type, band, widget, records, targets); the parameter echo table; the contrast table; record totals; a brief for each illustration.
3. **Build in one update set** (`{params.page_set.update_set_pattern}`), illustrations first, then pages in list order, sections top to bottom. Every lookup happens before the first write. Stop on the first failure; resume in the same update set without duplicating or deleting anything.
4. **Verify from data** (you cannot see a rendered page), and run `bin/snow scan point` on every new page.

## Acceptance criteria
1. One page per entry, with id, title, `public` and `draft` as planned; per page, the counts of containers, rows, columns and instances equal the plan.
2. Each section's container has its band colour and `container-fluid`; sections are in the listed order; the security notice, where listed, is first.
3. Exactly one `<h1>` per page.
4. Every quick link: title, glyph, description, template, target page and roles as planned. Every `page:` target resolves to the page built here; every `stock:` target to the stock page.
5. Every widget on a public page is public; every widget is the one named, looked up, not guessed.
6. "My open requests" lists `sc_req_item` and nothing points at `service_task`.
7. Illustrations uploaded as `image/svg+xml`; the local files are well-formed XML; every `<img>` is stored.
8. All records are in the one update set; no existing portal, theme, stock page or `/sp` record changed.
9. Instance Scan on every new page: 0 errors (a "Review Public Service Portal Pages" finding on a public page is expected and reported).

## Rules
- All access through `bin/snow`; no curl, no browser; read before writing; never guess a table, field, widget or sys_id.
- Do not invent names, wording, phone numbers, addresses, prices, fares, schedules, statistics or advice. Mark gaps `[CUSTOMER TO SUPPLY: ...]`. Follow `restrictions`.
- No real traveller, booking or payment data, even as sample content. Plain language; never colour alone to show state.
- ACLs are propose-only; no UI Builder; never grant admin roles. Copy no scripts.
- You cannot view the illustrations or the rendered pages; say so, and ask a person to look (preview any page in any portal with `?id=<page id>`).

## Naming and files
- Update set: `EPIC_0_STORY003-<YYYYMMDD>-pages`
- Config record: `config/EPIC_0_STORY003_pages-travel.yaml` (keys: update_set, sys_ids per page, parameter_echo, sections per page, contrast, verified_now, not_verified, rollback). Illustrations in `config/images/`.

## Definition of done
Report the pages, the update set, what was verified, what was not (rendering, glyphs, how the pages look in a portal theme, signed-out behaviour), placeholders left, and the rollback: back out the update set. STORY 002 must not start until this story is in `Completed_Stories/`. On completion, move this file there. Commit only files you created. Do not push.
