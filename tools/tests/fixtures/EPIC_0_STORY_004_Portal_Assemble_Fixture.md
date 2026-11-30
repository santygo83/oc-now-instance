# EPIC 0 STORY 004 (test fixture): Build the "{params.portal.title}" portal on the page set from {params.depends_on.pages_story}

You are an expert ServiceNow Service Portal developer and product owner. Follow CLAUDE.md hard rules; where this story is stricter, it wins.

Part 2 of 2. STORY 001 built and verified the pages. This story builds everything that turns them into a portal: **theme, catalog, main menu, search and the portal record**. It creates no page, and changes none.

## Story
**As a** {params.identity.audience} of {params.identity.customer_name},
**I want** a branded portal at /{params.portal.url_suffix} that shows the reviewed {params.identity.industry} pages,
**so that** I can find help, search and raise service requests in one place.

## How to read this story
- Every value in `params` is filled by the Product Owner. `{params.x.y}` in the text means that value. Each parameter line ends with a comment: **label | type | required or optional | rule**. The values shown are demo defaults for the Travel vertical and are runnable as they stand.
- **To reuse this story for another customer or industry**, change only `params`. The palette here is the **single source** of colour for both stories: the page story reads it through its `branding_source`.
- **Before any instance work, validate the parameters.** A required value that is empty, or one that breaks its rule, is a STOP: say which parameter and why, and ask. Never invent a value, and never change a colour silently.
- Targets use one vocabulary in both stories: `page:<key>` is a page from the page story (`<prefix>_<key>`); `stock:<id>` is an existing stock page.
- In the plan, include a **parameter echo table**, and a **portal field table** covering all 33 fields of `sp_portal` (below): value written, or left at its default with the reason.

## Tooling note (read first)
This story uses the **`portal_assemble`** story kind, which `tools/run_story.py` supports from framework **1.2.0** (`story_kind: portal_assemble` selects it). Work it with the usual commands and gates: `validate`, `discover` (STOP; it refuses to go on unless STORY 001 is completed and its pages are unchanged), `plan` (STOP; writes the plan with the portal field table and the theme variables), `build --stage all --approved` (four update sets), `verify --scan`, `configs`, `complete`.

## Reference: the default portal settings on this instance
Read from `dev363010` on 2026-10-27. Discovery re-reads them; a difference is reported, and a difference in a value this story copies is a STOP.

| Setting | `/sp` (Service Portal) | Note |
|---|---|---|
| Theme | Coral, Stock Header, no footer, fixed navbar | the theme family this story's theme is generated from |
| Home / login / 404 | `index` (signed-in only) / `landing` (public) / `404` (public) | |
| KB page / catalog pages | `kb_view2` / empty (platform default `sc_home`) / empty | |
| Main menu | "SP Header Menu": Knowledge (kb), Catalog (sc), Requests (`my_requests`), Approvals (scripted), System Status (url), My Favorites | each item has a `canSeePage` or `gs.isLoggedIn()` condition |
| Search | search application "Service Portal Default Search Application", `enable_ais` true, a search results configuration and an index group; sources Knowledge Bases (100), Catalogs (300) | `/rtl` copied the application and sources but not `enable_ais` and the two references |
| Other flags | `default` false (the instance default portal is `/esc`), `enable_favorites` false, `rtl_enabled` true, `enable_embeddables` false, certificate login false | |
| Logo, icon | attachments on the portal record | `bin/snow` cannot create them: blocked |

Portals already on this instance include `/demo` "Meridian Air Service Centre" (airline-themed) and `/esc` (default). Names chosen here must not clash with any of them.

## Parameters (filled by the Product Owner)
```yaml
params:
  story_kind: portal_assemble                                 # Story kind | choice [portal_assemble] | required

  identity:
    customer_name: "Demo Travel Group"                        # Customer name | text | required | must equal the page story's
    industry: "travel: leisure holidays, business travel and group tours"   # Industry | text | required
    audience: "travellers, travel consultants and customer service agents"   # Audience | text | required
    accessibility_standard: "WCAG 2.1 AA"                     # Accessibility standard | choice [WCAG 2.1 AA, WCAG 2.2 AA] | required

  depends_on:
    pages_story: "EPIC_0_STORY_003"                          # Page story | story id | required | must be in Completed_Stories with its config record; its pages must be unchanged since that record
    page_prefix: "trv"                                        # Page id prefix | text | required | must equal the page story's page_set.prefix

  portal:                                                     # sp_portal fields this story sets; the rest are in the portal field table
    title: "Demo Travel Services Portal"                      # Title (title) | text | required | unused
    url_suffix: "trv"                                         # URL suffix (url_suffix) | letters/digits/underscore | required | unused
    homepage: "page:home"                                     # Homepage (homepage) | page:<key> | required | a page from the page story
    login_page: "stock:landing"                               # Login page (login_page) | stock:<id> | required | as /sp
    notfound_page: "stock:404"                                # 404 page (notfound_page) | stock:<id> | required
    kb_home_page: "stock:kb_view2"                            # KB home page (kb_knowledge_page) | stock:<id> | optional | as /sp
    catalog_home_page: "stock:sc_home"                        # Catalog home page (sc_catalog_page) | stock:<id> | required | the page /sp uses by default
    catalog_category_home_page: "stock:sc_category"           # Catalog category page (sc_category_page) | stock:<id> | required
    main_menu: "Demo Travel Services Portal Header Menu"      # Main menu (sp_rectangle_menu) | new menu title | required | unused
    knowledge_base: ""                                        # Knowledge base (kb_knowledge_base) | existing KB name | optional | empty = none
    hide_portal_name: false                                   # Hide portal name | boolean | optional
    logo: { file: "", alt_text: "" }                          # Logo and alt text | file + text | optional | a file is BLOCKED (attachment); empty = unset
    icon: { file: "" }                                        # Browser tab icon | file | optional | a file is BLOCKED; empty = unset
    enable_favorites: false                                   # Favourites (enable_favorites) | boolean | optional | as /sp
    rtl_enabled: false                                        # Right-to-left (rtl_enabled) | boolean | optional | true only for a right-to-left language portal

  search:
    mode: same_as_source                                      # Search | choice [same_as_source, none] | required | same_as_source copies, by reference, the source portal's search_application, enable_ais, search_results_configuration and ts_index_group, and adds its search sources in its order
    source_portal: "sp"                                       # Source portal | url_suffix | required when mode is same_as_source | read only

  theme:
    mode: create_new                                          # Theme | choice [create_new, use_existing] | required
    name: "Demo Travel Services Theme"                        # Theme name | text | required | unused with create_new
    reference_theme: "Coral"                                  # Reference theme | existing theme name | required | variable names and CSS includes
    header: "Stock Header"                                    # Header | existing header name | required
    footer: ""                                                # Footer | existing footer name | optional | empty = none
    navbar_fixed: true                                        # Fixed header | boolean | optional
    dark_theme: ""                                            # Dark theme | existing theme name | optional | empty = none

  branding:
    palette:                                                  # The single source of colour for both stories; 6-digit hex
      primary: "#0A5C8A"        # Primary (buttons, links, focus) | colour | required
      secondary: "#B4451F"      # Secondary (coloured panel and card headers) | colour | required
      tertiary: "#5B3F8C"       # Tertiary (info colour, highlights) | colour | required
      accent_on_dark: "#F4B942" # Accent on dark (menu hover line, focus ring on the dark navbar only) | colour | required
      navbar_bg: "#0B2540"      # Navbar background | colour | required
      navbar_text: "#FFFFFF"    # Navbar text | colour | required
      page_bg: "#F4F8FB"        # Page background | colour | required
      surface: "#FFFFFF"        # Card and form surface | colour | required
      text: "#16212B"           # Body text | colour | required
      text_muted: "#4A5763"     # Secondary text | colour | required
      success: "#1B6E3A"        # Success | colour | required
      warning_text: "#7A4A00"   # Warning text | colour | required
      critical: "#B3261E"       # Critical / error | colour | required

  catalog:
    mode: create_new                                          # Catalog | choice [create_new, use_existing, none] | required
    name: "Travel Services Catalog"                           # Catalog name | text | required | unused with create_new
    who_can_see: signed_in                                    # Who can see | choice [signed_in] | required | public is a STOP
    categories: ["Trips and bookings", "Travel support"]      # Categories | list | required
    items:                                                    # Placeholder items, no fulfilment; each has one mandatory "Your message" variable; real request items come in later item stories
      - { name: "Ask a travel question",              category: "Travel support",     short_description: "Send a question to the travel support team" }
      - { name: "Request a callback",                 category: "Travel support",     short_description: "Ask the travel team to call you back" }
      - { name: "Report a problem with this website", category: "Travel support",     short_description: "Tell us if something on this site does not work" }
    item_notice: "Do not include passport numbers, booking references, payment card numbers or other personal data in this form."   # Item notice | text | required

  menu_items:                                                 # Main menu, in order | list | required | 'Label -> target'; kb and sc items and stock pages get the canSeePage condition, as on /sp
    - "Plan a trip -> catalog home (menu type sc)"
    - "Travel guides -> kb home (menu type kb)"
    - "My trips -> stock page my_requests"
    - "Approvals -> stock page approvals"
    - "Travel disruptions -> page:disruptions"
    - "Before you travel -> page:before_you_go"
    - "Get help -> page:help"
    - "Accessibility statement -> page:accessibility_statement"

  governance:
    restrictions: "No real airline's, rail operator's, hotel brand's or travel body's name, logo, colours or wording; no prices, fares, availability, visa, health, insurance, safety or legal advice; no promises about delays, refunds or compensation."   # Content restrictions | text | required
    update_set_pattern: "EPIC_0_STORY004-{date}-{stage}"     # Update sets | text | required | stage = theme, catalog, menu, portal
```

## Portal field table (all 33 fields of `sp_portal`; the plan repeats it with the values)
| Field | This story |
|---|---|
| `title`, `url_suffix`, `homepage`, `login_page`, `notfound_page`, `kb_knowledge_page`, `sc_catalog_page`, `sc_category_page`, `sp_rectangle_menu`, `theme`, `sc_catalog`, `hide_portal_name`, `enable_favorites`, `rtl_enabled` | set from `params` |
| `search_application`, `enable_ais`, `search_results_configuration`, `ts_index_group` | copied by reference from `search.source_portal` when `search.mode` is `same_as_source`; empty / false with `none` |
| `kb_knowledge_base`, `dark_theme`, `logo_alt_text` | from `params`; empty by default |
| `logo`, `icon` | empty: attachments are **blocked** (`bin/snow` cannot create them); a file is a STOP |
| `default` | **false, always**: true would change the instance's default portal (`/esc`) for everyone; a request for true is a STOP for a human |
| `inactive` | false |
| `css_variables` | empty: all colour lives in the theme |
| `quick_start_config` | empty: on `/sp` it points at `/sp`'s own records |
| `alternate_portal`, `sp_chat_queue`, `communication_channels`, `embeddable_macroponents`, `enable_embeddables`, `enable_certificate_based_authentication` | left at their defaults (empty / false), as on `/sp`; not in scope |

## Scope
- **New:** one `sp_theme` and its include rows (unless `use_existing`); one `sc_catalog` with its categories, placeholder items and their variable (unless `use_existing` or `none`); one menu (`sp_instance_menu`) and its items; one `sp_portal`; its `m2m_sp_portal_search_source` rows.
- **Reference only:** every page of the page story (read, never edited); stock pages, widgets, header and CSS includes; the search source portal and its search records; the out-of-box Service Catalog.
- **Not in scope:** creating or changing any page; logo and icon; the instance default portal; real request items (later item stories, as STORY 002 to 004 in earlier EPICs).

## Workflow (stop at each gate)
0. **Validate the parameters**, and the dependency: the page story exists and is in `Completed_Stories/`; its prefix equals `depends_on.page_prefix`; `customer_name` matches. Every `page:` target names a page key in the page story; every `stock:` target is a page id. Check the palette by relative luminance: white or `surface` text on `primary`, `secondary`, `tertiary`, `success` and on the pressed-button shade; `navbar_text` on `navbar_bg` and its hover shade; `primary`, `secondary`, `tertiary`, `text`, `text_muted`, `critical`, `warning_text`, `success` on `page_bg` and `surface`; the focus ring and computed input border on `page_bg` and `surface` (3:1); `accent_on_dark` on `navbar_bg` and its hover shade (3:1); **and every band in the page story's `page_backgrounds`**, as that story checks them. A failing colour is a STOP with the pair, the ratio and the nearest passing alternative.
1. **Discovery, read-only, then STOP.** A Grounding Report:
   - auth test, pinned update set; the title, suffix, theme name, catalog name, menu title unused (note any portal with a similar title);
   - **every page of the page story**: sys_id, `public`, `roles`, and `sys_updated_on` / `sys_mod_count` equal to its config record (a change since STORY 001 is a STOP);
   - every `stock:` page: sys_id, `public`, `roles`; the header; the reference theme's includes and the variables they reference;
   - the search source portal's search fields and sources, read by reference;
   - snapshot of every portal, theme and catalog (including `/sp` and the out-of-box Service Catalog);
   - every table written is in `.snow/allowlist.txt`; open questions.
2. **Plan, then STOP for approval.** Records and field values per stage; the parameter echo table; the **portal field table** with values; the theme variable table (role, variable, old, new); the contrast table; the menu table (label, type, target page sys_id, condition).
3. **Build in four stages, one update set each** (`{params.governance.update_set_pattern}` with stage = theme, catalog, menu, portal), reading back every record. Stop on the first failure; resume in the same update set without duplicating or deleting.
   - **A Theme:** as the earlier portal stories: `css_variables` from the palette (every variable the stock includes reference, plain hex, shades computed, nothing copied), same include rows as the reference theme, `$sp-tagline-color` = `text` when the page story uses `hero_search`.
   - **B Catalog:** as the earlier portal stories: catalog, categories (`order` 100, 200, ...), placeholder items (active, no workflow, no flow), one mandatory "Your message" variable with `item_notice` as help text and in the description.
   - **C Menu:** the stock Header Menu widget; one item per `menu_items` entry, in order. `sc`: condition `GlideSPScriptable.canSeePage("<catalog home page id>")`; `kb`: `sp_page` = the KB page, same condition on its id; `stock page <id>`: type page, same condition; `page:<key>`: type page, `sp_page` = the page built by STORY 001, no condition when that page is public, `canSeePage` when it is signed-in only.
   - **D Portal:** every field per the portal field table; then the search source rows.
4. **Verify from data** (you cannot see a rendered page).

## Acceptance criteria
1. Every parameter is applied or listed as "not applied" with a reason; the portal field table shows all 33 fields.
2. The theme defines every variable the stock includes reference, as plain hex, with the reference theme's include rows; all contrast pairs pass.
3. The catalog visibility checklist passes, as in the earlier portal stories (items active, in category and catalog, one variable each, no workflow or flow, no "available for" rows; any automatic "not available for" row is reported, not removed).
4. The menu has the planned items, in order, pointing at the planned pages, with the planned conditions.
5. The portal's `homepage` is the page story's home page; every page field points at the planned page; `default` is false; search fields and source rows equal the source portal's.
6. **No page from the page story changed**, and no existing portal, theme, catalog or `/sp` record changed (snapshot comparison).
7. Every record is in the right update set; counts equal the plan (the platform adds the `glide.service_portal.resize_text.<suffix>.enable_rem_conversion` property and catalog link records).
8. `bin/snow scan point` on the portal and the theme: 0 warnings, 0 errors.

## Rules
- All access through `bin/snow`; no curl, no browser; read before writing; never guess a table, field, widget or sys_id.
- Never set `default` true, never edit a page from the page story, never edit `/sp` or another portal.
- Do not invent names, wording, prices, fares, schedules or advice. Mark gaps `[CUSTOMER TO SUPPLY: ...]`. Follow `governance.restrictions`.
- Catalog items are placeholders with no fulfilment: say in the summary that orders create requests nobody is routed to yet.
- ACLs are propose-only; no UI Builder; never grant admin roles. A missing or 403 resource: stop and report.
- You cannot view the portal; say so, and give a person the manual checklist.

## Naming and files
- Update sets: `EPIC_0_STORY004-<YYYYMMDD>-theme`, `-catalog`, `-menu`, `-portal`
- Config records: `config/EPIC_0_STORY004_<stage>.yaml` per stage (values written, parameter echo, sys_ids, update set, verified and not verified, rollback), plus the portal field table in `config/EPIC_0_STORY004_portal.yaml`.

## Definition of done
Report the portal URL, the update sets, records per stage, the portal field table, the contrast table, placeholders and open items, and a manual checklist for a person in a browser: signed out, `/trv` goes to the login page and the public pages open by id; signed in, the home page and every menu item open, search returns knowledge and catalog results, the quick links reach their pages, the widget rows show data, the catalog shows only the new catalog and its items open and submit; keyboard and focus, screen reader, 200% zoom and 320 px, high contrast. **Rollback:** set the portal inactive, then back out the update sets in reverse (portal, menu, catalog, theme); the pages stay (STORY 001 has its own rollback). On completion, move this file to `Completed_Stories/`. Commit only files you created. Do not push.
