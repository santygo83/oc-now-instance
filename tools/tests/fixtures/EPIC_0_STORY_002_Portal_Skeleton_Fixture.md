# EPIC 0 STORY 002 (test fixture): Build the "{params.portal.title}" Service Portal on the out-of-box /sp skeleton, with its own branding and a service catalog

You are an expert ServiceNow Service Portal developer. Follow CLAUDE.md hard rules; where this story is stricter, it wins.

## Story
**As a** {params.identity.audience} of {params.identity.customer_name},
**I want** a branded, accessible self-service portal laid out like the standard ServiceNow Service Portal,
**so that** I can search, find help and raise service requests in one familiar place.

## How to read this story
- Every value in `params` below is filled by the Product Owner. `{params.x.y}` in the text means that value.
- Each parameter line ends with a comment: **label | type | required or optional | rule**. The values shown are demo defaults and are runnable as they stand.
- **Before any instance work, validate the parameters.** A required value that is empty, or any value that breaks its rule, is a STOP: say which parameter and why, and ask. Never invent a value, and never change a colour silently.
- In the plan, include a **parameter echo table**: parameter, record and field it lands in, exact value written. After the build, every parameter must appear in that table or be listed as "not applied" with the reason.

## Goal
Create the portal "{params.portal.title}" at /{params.portal.url_suffix} for {params.identity.customer_name} ({params.identity.industry}). Its **structure copies the out-of-box Service Portal (`/sp`)**: the same page layout, the same stock widgets, the same kind of menu, the same theme family and the same search sources. Its **look comes from `params.branding`**: its own theme, colour bands and illustrations. Every record is new; the `/sp` portal and its pages, menu, theme and widgets are read, never copied or edited.

## Tooling note (read first)
This story uses the **`sp_skeleton` layout**, which `tools/run_story.py` supports from framework **1.1.0** (the `skeleton` block in `params` selects it). Work it with the usual commands and gates: `validate`, `discover` (STOP), `plan` (STOP), `build --stage all --approved`, `verify --scan`, `configs`, `complete`. With framework 1.0.0 the validator STOPs on this story; sync the framework first (`SETUP.md` step 12).

## Skeleton reference: the out-of-box `/sp` portal
Read from `dev363010` on 2026-10-26. Discovery must re-read it and STOP if anything below has changed.

| Part | `/sp` today |
|---|---|
| Portal | "Service Portal", theme **Coral** (Stock Header, fixed navbar, no footer), homepage `index`, login page `landing`, KB page `kb_view2`, catalog pages empty (platform default `sc_home`), search application "Service Portal Default Search Application", search sources "Knowledge Bases" (order 100) and "Catalogs" (order 300) |
| Home page `index` | `public` false (signed-in only), 3 containers, all `container` width |
| Container 1 (hero) | background image (cover); one column; **Homepage Search** widget (`sp_instance_ais`), title "How can we help?", size lg |
| Container 2 (quick links, class `homepage-quicklinks`) | one row, 3 columns (size 4, sm 6); **Icon Link** widgets, template "Circle Icon": "Request Something" (glyph briefcase, colour-box template, page `sc_category`, "Browse the catalog for services and items you need"), "Knowledge Base" (glyph book, page `kb_view2`, "Browse and search for articles, rate or submit feedback"), "Get Help" (glyph child, "Contact support to make a request, or report a problem") |
| Container 3 (class `padding-top-lg`) | row 1, 3 columns (sm 4), in display order. Column 1: **Current Status** (standalone), **KB News** "News", **KB Top Rated** "Top Rated Articles". Column 2: **My Surveys**, **Announcements** (paginate, 5 records, view-all page `announcements`). Column 3: Login, **Approvals** "My Approvals" (option `portal` true), **Simple List** "My Open Incidents" (`incident`, open and opened by me), **Simple List** "My Service Requests" (`service_task`). Row 2: "SC Scroll to top" and an instance with no widget |
| Menu "SP Header Menu" (Header Menu widget) | Knowledge (type kb, `kb_view2`), Catalog (type sc), Requests (page `my_requests`), Approvals (type scripted), System Status (url `?id=services_status`), My Favorites (page, only when favourites are enabled). Each item has a `GlideSPScriptable.canSeePage(...)` or `gs.isLoggedIn()` condition |

## Scope
- **New:** one `sp_portal`; one `sp_theme` (unless `params.theme.mode` is `use_existing`) whose `css_variables` you write from `params.branding`; the pages in `params.content.pages`, with the home page built on the skeleton above; the main menu and its items; the portal's search-source rows; a **service catalog** (`sc_catalog`, `sc_category`, `sc_cat_item` with variables); illustrations (`db_image`).
- **Reference only (never copy or edit):** the `/sp` portal and everything it uses, every stock widget (look up by name or id), the stock header and footer, the stock CSS include records, the search application and search sources, and every stock page named in `params.portal` or `params.content.menu_items`. The out-of-box "Service Catalog" and its items are not touched.
- **Deliberate differences from `/sp`, each reported in the plan:**
  1. A **security notice band** comes first on the home and help pages (a rule of these stories; `/sp` has none).
  2. The hero has a **background colour** (`home_backgrounds.hero`), not a background image: a container image is an attachment and `bin/snow` cannot create one.
  3. The **Login widget is left out**: the home page is signed-in only, so it never shows.
  4. **"My Service Requests" becomes "My Open Requests" and lists `sc_req_item`**, open and requested for me, instead of `service_task`, so orders from this catalog appear there.
  5. **Approvals** in the menu points at the stock `approvals` page (type page) instead of the scripted item: these stories copy no scripts.
  6. **My Favorites** is left out of the menu: it depends on a portal setting this story does not set.
  7. **Get help** and **Accessibility statement** are added to the menu and are public pages.
  8. A **highlights band** with the three illustrations sits below the widget row (branding the PO asked for; `/sp` has none).
  9. `quick_start_config` stays empty: on `/sp` it points at `/sp`'s own records.
  10. The **second row** of `/sp`'s widget container (a scroll-to-top helper and an instance with no widget) is left out: it is not part of the layout.
  11. Every home section is a **full-width (`container-fluid`) band**, so its colour runs edge to edge; `/sp` uses fixed-width containers. The container classes (`homepage-quicklinks`, `padding-top-lg`) are kept.

## Parameters (filled by the Product Owner)
```yaml
params:
  identity:
    customer_name: "Demo Retail Group"                       # Customer name | text | required | fictional unless the PO supplies a real name
    industry: "retail: high-street stores, an online shop and distribution centres"   # Industry | text | required
    audience: "store managers, sales assistants and stock teams"             # Audience | text | required
    accessibility_standard: "WCAG 2.1 AA"                       # Accessibility standard | choice [WCAG 2.1 AA, WCAG 2.2 AA] | required

  skeleton:
    source_portal: "sp"                                         # Skeleton portal | url_suffix of an existing portal | required | read only; its layout, widgets, menu and search sources are mirrored
    home_page_signed_in_only: true                              # Home page signed-in only | boolean | required | true as on /sp; the help and accessibility pages stay public

  portal:                       # one entry per field of the Service Portal record (sp_portal); the field name is in the label
    title: "Demo Retail Services Portal"                     # Title (title) | text | required
    url_suffix: "rtl"                                           # URL suffix (url_suffix) | text, letters/digits/underscore | required | must be unused
    homepage: "rtl_home"                                        # Homepage (homepage) | new page id | required | created by this story
    kb_home_page: "kb_view2"                                    # KB home page (kb_knowledge_page) | stock page id | optional | referenced; as on /sp
    login_page: "landing"                                       # Login page (login_page) | stock page id | required | referenced; as on /sp
    notfound_page: "404"                                        # 404 page (notfound_page) | stock page id | required | referenced
    catalog_home_page: "sc_home"                                # Catalog home page (sc_catalog_page) | stock page id | required | referenced; the page /sp uses by default
    catalog_category_home_page: "sc_category"                   # Catalog category home page (sc_category_page) | stock page id | required | referenced
    main_menu: "Demo Retail Services Portal Header Menu"     # Main menu (sp_rectangle_menu) | new menu title | required
    search_application: "Service Portal Default Search Application"   # Search application (search_application) | existing search application name | optional | referenced; as on /sp
    search_sources: ["Knowledge Bases", "Catalogs"]             # Search sources | existing sp_search_source names | optional | one m2m_sp_portal_search_source row each, same order as on /sp
    logo: { file: "", alt_text: "" }                            # Logo (logo) and Logo alt text (logo_alt_text) | image file path + text | optional | alt text is required when a file is given; empty = leave unset
    icon: { file: "" }                                          # Icon (icon, the browser tab icon) | image file path | optional | empty = leave unset
    hide_portal_name: false                                     # Hide portal name (hide_portal_name) | boolean | optional | true only when the logo already shows the name
    knowledge_base: ""                                          # Knowledge base (kb_knowledge_base) | existing knowledge base name | optional | empty = none

  theme:
    mode: create_new                                            # Theme (theme) | choice [create_new, use_existing] | required
    name: "Demo Retail Services Theme"                       # Theme name | text | required | with use_existing, the name of the existing theme (then no theme records are written)
    reference_theme: "Coral"                                    # Reference theme | existing theme name | required | read for variable names and CSS includes; the theme /sp uses
    header: "Stock Header"                                      # Header (header) | existing header name | required | referenced; as on /sp
    footer: ""                                                  # Footer (footer) | existing footer name | optional | empty = none, as on /sp
    navbar_fixed: true                                          # Fixed header (navbar_fixed) | boolean | optional | as on /sp
    dark_theme: ""                                              # Dark theme (dark_theme on the portal) | existing theme name | optional | empty = none

  branding:                     # all colours: 6-digit hex; the agent validates and computes every contrast ratio
    palette:
      primary: "#0B6E4F"        # Primary (buttons, links, focus) | colour | required
      secondary: "#B93C0B"      # Secondary (coloured panel and card headers) | colour | required
      tertiary: "#1D4ED8"       # Tertiary (info colour, highlights) | colour | required
      accent_on_dark: "#FBBF24" # Accent on dark (menu hover line, focus ring on the dark navbar only) | colour | required
      navbar_bg: "#9F1239"      # Navbar background | colour | required
      navbar_text: "#FFFFFF"    # Navbar text | colour | required
      page_bg: "#F3F8F5"        # Page background | colour | required
      surface: "#FFFFFF"        # Card and form surface | colour | required
      text: "#1C2321"           # Body text | colour | required
      text_muted: "#4B5753"     # Secondary text | colour | required
      success: "#166534"        # Success | colour | required
      warning_text: "#7C4A03"   # Warning text | colour | required
      critical: "#B42318"       # Critical / error | colour | required
    home_backgrounds:           # full-width band colour behind each home page section, one container each; values are the PO's earlier band colours
      security_notice: "#1E3A5F"        # Security notice band | colour | required
      hero: "#E6F0FA"                   # Hero (search) band | colour | required | replaces the hero background image of /sp; was the request-a-service band
      quick_links: "#F3F8F5"            # Quick links band | colour | required
      widgets: "#F3F8F5"                # Widget row band (approvals, lists, status, knowledge, surveys, announcements) | colour | required | was the my-requests band
      highlights: "#FEF0E6"             # Highlights band | colour | required
    illustrations:
      draw_original_svgs: true          # Draw original illustrations | boolean | optional | true = draw the items below; false = none and no highlights band
      items:                            # drawn in the palette; no stock photos, no real brands, no text, no people's faces
        - { file: "config/images/rtl-storefront.svg", shows: "a shop front with a striped awning and a shopping basket" }
        - { file: "config/images/rtl-products.svg",   shows: "stacked parcels beside a price tag shape" }
        - { file: "config/images/rtl-checkout.svg",   shows: "a shopping trolley beside a card payment terminal" }

  content:
    pages: [home, help, accessibility_statement]                # Pages | list | required | not_found and login use the stock pages
    home_sections: [security_notice, hero, quick_links, widgets, highlights]   # Home sections, top to bottom | list | required | each name must exist in home_backgrounds
    menu_items:                                                 # Main menu items, in order | list | required | as on /sp, with the deliberate differences listed in Scope
      - "Knowledge -> kb home (menu type kb)"
      - "Catalog -> catalog home (menu type sc)"
      - "Requests -> stock page my_requests"
      - "Approvals -> stock page approvals"
      - "System Status -> stock page services_status"
      - "Get help -> help"
      - "Accessibility statement -> accessibility_statement"
    security_text: "Customer privacy comes first: never share customer names, addresses, order details or payment details outside approved systems. [CUSTOMER TO SUPPLY: the incident-reporting contact and the approved wording]"   # Security notice | text | required
    hero_tagline: "How can we help?"                            # Hero search title | text | required | the /sp wording
    quick_links:                                                # Quick-link tiles | 3 entries | required | /sp titles, glyphs and descriptions
      - { title: "Request Something", glyph: "briefcase", target: "catalog category home page", template: "Color Box", description: "Browse the catalog for services and items you need" }
      - { title: "Knowledge Base",    glyph: "book",      target: "kb home page",               template: "Circle Icon", description: "Browse and search for articles, rate or submit feedback" }
      - { title: "Get Help",          glyph: "child",     target: "help",                       template: "Circle Icon", description: "Contact support to make a request, or report a problem" }
    widget_columns:                                             # Widget row, 3 columns of stock widgets, top to bottom | required | looked up by name or id; options as on /sp unless stated; column order as /sp displays them
      - ["Current Status", "KB News", "KB Top Rated"]
      - ["My Surveys", "Announcements"]
      - ["Approvals", "Simple List: My open incidents", "Simple List: My open requests"]
    highlights_captions: ["[CUSTOMER TO SUPPLY: short caption]", "[CUSTOMER TO SUPPLY: short caption]", "[CUSTOMER TO SUPPLY: short caption]"]   # Highlight captions | 3 texts | required when images are drawn

  catalog:
    mode: create_new                                            # Catalog | choice [create_new, use_existing, none] | required
    name: "Retail Services Catalog"                          # Catalog name | text | required | with use_existing, the existing catalog's name
    who_can_see: signed_in                                      # Who can see | choice [signed_in] | required | the stock catalog pages require signed-in users; "public" is a STOP
    categories: ["General enquiries", "Customer support"]         # Categories | list | required
    items:                                                      # Placeholder items, no fulfilment; each has one mandatory "Your message" multi-line variable
      - { name: "Ask a customer support question",  category: "Customer support",     short_description: "Send a question to the customer support team" }
      - { name: "Request a callback",            category: "General enquiries",  short_description: "Ask the service team to call you back" }
      - { name: "Report a problem with this website", category: "General enquiries", short_description: "Tell us if something on this site does not work" }
    item_notice: "Do not include customer names, addresses, order numbers, payment card numbers or other personal data in this form."   # Item notice | text | required | shown in every item's description and in the variable's help text

  governance:
    brand_restrictions: "No real retailer's, brand's or marketplace's name, logo, colours or wording; no award, certification, sustainability, price or discount claims."   # Brand restrictions | text | required
    update_set_pattern: "EPIC_0_STORY002-{date}-{stage}"        # Update set pattern | text | required
    approver: "the requester"                                   # Approver | text | optional
```

## Workflow (stop at each gate)
0. **Validate the parameters** (see "How to read this story"). Also check the colours: every pair in "Contrast pairs" below, computed by relative luminance, must pass. If a PO colour fails, do not change it: report the pair, the ratio, and the nearest passing alternative, and STOP.
1. **Discovery, read-only, then STOP.** Give me a Grounding Report:
   - auth test, pinned update set, and proof that the suffix, title, catalog name, category names, item names, theme name, menu title, image file names and every new page id (`params.portal.homepage`, `<suffix>_<page>`) are unused (note any same-named record in another catalog);
   - **the skeleton:** re-read the `/sp` portal, its home page tree (containers, rows, columns, instances and each instance's widget, table, options and roles), its menu items and its search sources, and compare them with "Skeleton reference" above. Any difference is a STOP: report it and ask;
   - snapshot of `sys_updated_on` and `sys_mod_count` for every portal, theme and catalog (including the out-of-box Service Catalog and the `/sp` portal, its home page and its menu);
   - real field lists (mandatory flagged) for the tables you will write, including `sp_portal`, `sp_theme`, `sp_container` (note `background_color`), `sp_instance_ais`, `sp_instance_link`, `sp_instance_vlist`, `m2m_sp_portal_search_source`, `sc_catalog`, `sc_category`, `sc_cat_item`, `item_option_new`, `question_choice`, `db_image`;
   - that every stock page named in `params.portal` and `params.content.menu_items` exists, with its sys_id, `public` flag and `roles`;
   - every widget in `content.widget_columns`, the Homepage Search, Icon Link and Header Menu widgets: sys_id, `public` flag, `roles`, `data_table` and `option_schema`; and the option values `/sp` uses on each;
   - the real SCSS variable name for each palette role, read from the reference theme, and the full list of variables the attached stock stylesheets reference; say so if a role has no variable;
   - the CSS and JS includes attached to the reference theme (`m2m_sp_theme_*_include`);
   - the search application and the two search sources by name, with sys_ids;
   - **logo and icon:** how a stock portal stores them, and whether `bin/snow` can create the same kind of attachment. `bin/snow branding logo` changes instance-wide properties and **must not be used**. If there is no supported way to do it, report the logo and icon parameters as blocked, leave the fields empty, and ask; do not edit `bin/snow`;
   - that `bin/snow image upload` works for SVG, and that every table you will write is in `.snow/allowlist.txt` (list any missing, and ask before adding);
   - open questions.
2. **Plan, then STOP for approval.** Exact records and field values per stage, the parameter echo table, a **skeleton table** (each `/sp` part, the matching new record, and any deliberate difference), the theme variable table (role, variable, old, new), the contrast table for all pairs below, and a brief for each illustration.
3. **Build in five stages, one update set each (`{params.governance.update_set_pattern}` with stage = theme, catalog, pages, menu, portal), then read back every record.** Stop on the first failure; when a stage stops part-way, check the partial state read-only and resume in the same update set without duplicating or deleting anything, and say so in the report.
   - **A Theme** (skipped when `theme.mode` is `use_existing`): create it with `header` (and `footer`, `navbar_fixed`) from `params.theme`, then create include rows pointing at the same stock include records as the reference theme. `css_variables` come from `params.branding.palette` per the role table below.
   - **B Catalog** (when `catalog.mode` is `create_new`): create the `sc_catalog`, then each `sc_category` inside it (`order` 100, 200, ...), then each `sc_cat_item` (active, in its category and catalog, no workflow, no flow), then its one mandatory Multi Line Text variable named "Your message" with `catalog.item_notice` as help text and in the item description. Stop if any parent record fails.
   - **C Pages and images:** first draw and upload the illustrations (when enabled). Then the pages:
     - **Home** (`public` = not `skeleton.home_page_signed_in_only`, `roles` empty): one `container-fluid` container per entry in `content.home_sections`, in order, each with `background_color` from `home_backgrounds`:
       1. `security_notice`: one HTML instance with `content.security_text` and the page's single `<h1>` (the portal title), text in `navbar_text`.
       2. `hero`: one column; a Homepage Search instance (`sp_instance_ais`) titled `content.hero_tagline`, size lg, other options as on `/sp`.
       3. `quick_links`: one row, 3 columns (size 4, sm 6); one Icon Link (`sp_instance_link`, type page) per `content.quick_links` entry, with its title, glyph, short description and template; targets resolved to the catalog category home page, the KB home page and the new help page.
       4. `widgets`: one row, 3 columns (sm 4, as on `/sp`); the stock widgets in `content.widget_columns`, in order, each instance copying the settings of its `/sp` counterpart (never its place or identity). "Simple List: My open incidents" copies `/sp`'s table and filter. "Simple List: My open requests" copies `/sp`'s "My Service Requests" with title "My Open Requests", table `sc_req_item` and filter `active=true^requested_for=javascript:gs.getUserID()`.
       5. `highlights`: one row, 3 columns; each an HTML instance with one illustration (root path `/<name>.svg`, `alt=""`), a heading and its caption.
     - **Get help** and **Accessibility statement** (`public` true): the security notice first on the help page, `<h1>` once per page, `[CUSTOMER TO SUPPLY]` text as in EPIC 6.
   - **D Menu:** menu record (stock Header Menu widget) titled `portal.main_menu`, with one item per `content.menu_items` entry, in order. Types: `kb` and `sc` as on `/sp`; `page` for the stock pages and the two new pages. Every item to a signed-in page gets the condition `GlideSPScriptable.canSeePage("<page id>")`, as on `/sp`; the two public pages get none.
   - **E Portal:** every `params.portal` field: `title`, `url_suffix`, `homepage`, `kb_knowledge_page`, `login_page`, `notfound_page`, `sc_catalog_page`, `sc_category_page`, `sp_rectangle_menu`, `theme`, `dark_theme`, `search_application`, `logo`, `logo_alt_text`, `icon`, `hide_portal_name`, `kb_knowledge_base`; plus `sc_catalog` = the catalog; everything else default. Then one `m2m_sp_portal_search_source` row per `portal.search_sources` entry, with the same `order` as on `/sp`. A field whose parameter is empty stays empty.
4. **Verify from data** (you cannot see a rendered page).

## Colour roles to theme variables
Use the real variable names found in discovery; the names below were present in the reference theme when this story was written. Every variable the attached stock stylesheets reference must be defined, as plain hex values (not design-token functions); shades and tints not given in `params` are computed from the palette, never copied from the reference theme.

| Palette role | Applied to |
|---|---|
| `primary` | `$brand-primary`, `$btn-primary-bg`, `$btn-primary-border`, `$link-color`, `$input-border-focus`, selected-tab variables; computed dark and darker shades for hover and active states, and lighter tints for focus backgrounds |
| `secondary` | `$panel-primary-heading-bg`, `$panel-default-heading-bg` (coloured card and panel headers; their text colour is `surface`) |
| `tertiary` | `$brand-info` |
| `accent_on_dark` | `$navbar-inverse-link-hover-border`, `$navbar-inverse-link-focus-ring` (dark surfaces only) |
| `navbar_bg`, `navbar_text` | `$navbar-inverse-bg`, `$navbar-inverse-link-color` and the hover variables |
| `page_bg` | `$body-bg`, `$sp-page-bg`, `$sp-homepage-bg` |
| `surface` | `$panel-bg`, `$background-primary` |
| `text`, `text_muted` | `$text-color`, `$text-muted` |
| `success`, `warning_text`, `critical` | `$brand-success`, `$brand-warning`, `$brand-danger` |

`/sp` also sets `$sp-tagline-color` (the hero title colour): set it to `text`, which must pass on the `hero` band. No fonts or corner radii are parametrized: the reference theme defines no variables for them. No custom CSS beyond theme variables.

## Contrast pairs (all must pass `params.identity.accessibility_standard`: 4.5:1 for text, 3:1 for interface elements)
White (or `surface`) text on `primary`, `secondary`, `tertiary`, `success`; `navbar_text` on `navbar_bg` and on its hover shade; `primary` and `secondary` and `tertiary` as text on `page_bg`, `surface` and each band in `home_backgrounds` except `security_notice`; `text` and `text_muted` on `page_bg`, `surface` and every light band; `critical` and `warning_text` on `surface`, `page_bg` and the light bands; `navbar_text` and `accent_on_dark` on the `security_notice` band; `accent_on_dark` on `navbar_bg` and its hover shade; the primary focus ring on `page_bg`, `surface` and every light band; the input border (computed) on `surface`, `page_bg` and the `hero` band (the search box sits there); plus each section's own text on its band. `accent_on_dark` is used only on dark surfaces; never lighten `primary`.

## Acceptance criteria
- Every parameter is applied or listed as "not applied" with a reason, in the parameter echo table.
- **Skeleton match:** the new home page has the same sections, columns and stock widgets as `/sp` in the same order, apart from the deliberate differences listed in Scope; the skeleton table shows each one. The menu has the items in `content.menu_items`, in order, with the conditions stated. The portal has the same search application and search sources as `/sp`.
- The theme defines **every SCSS variable the attached stock stylesheets reference** (count them from the include's source) and has the **same include rows** as the reference theme. All values are plain hex.
- All contrast pairs pass; the table shows each ratio.
- Every widget placed on a **public** page (help, accessibility statement) is `public = true`. Widgets that are not public (Approvals, My Surveys, Announcements) sit only on the signed-in home page. The security notice is the first section on the home and help pages.
- Each home section sits in a container whose `background_color` equals its parameter.
- Snapshot comparison shows **no existing portal, theme, catalog, the out-of-box "Service Catalog", or the `/sp` portal, its pages or its menu changed**.
- **Catalog visibility checklist, each line PASS or FAIL with evidence:** every item active; every item has a category; every category linked to the new catalog and active; no "available for" rows; the portal's `sc_catalog` is the new catalog; `sc_catalog_page` and `sc_category_page` are the pages named in the parameters; each item has exactly one variable (type code looked up, not assumed) and no workflow or flow. **Report** any automatic "not available for" row the platform adds to new items (name the user criteria and who it excludes); do not remove it.
- Catalog placement matches `who_can_see`. If it were `public`, STOP and ask.
- Images (when drawn): uploaded as `image/svg+xml`; the stored HTML still contains every image tag; the SVG files are well-formed XML.
- `bin/snow scan point` on the portal, the theme and every new page: 0 errors, polled to completion.
- Structural counts equal the plan, and every created record is in the right update set. The only unlisted records may be platform-generated (the `glide.service_portal.resize_text.<suffix>.enable_rem_conversion` property, catalog link and view records).

## Rules
- All access through `bin/snow`; no curl, no browser; run one `bin/snow` script at a time.
- Read before writing; never guess a table, field, widget or sys_id.
- Mirror `/sp` by **reading** it; never clone, copy-insert or edit an `/sp` record.
- ACLs are propose-only (`proposals/`); no SSO or UI Builder work; never grant admin roles. Copy no scripts (scripted menu items, widget server scripts).
- Do not invent a logo, wording, phone number, address, rate, fee or statistic. Mark gaps `[CUSTOMER TO SUPPLY: ...]`. The only wording taken from `/sp` is the hero title and the three quick-link titles and descriptions. No award, certification, sustainability, price or discount claims, and no promises about stock, delivery or opening times.
- No real customer, order or payment data, even as sample content. No catalog variable may ask for it; every item carries `catalog.item_notice`. Plain language, and never colour alone to show state.
- Catalog items are placeholders with no fulfilment: say in the summary that orders create requests nobody is routed to yet.
- A missing or 403 resource: stop and report; do not work around it. Do not edit `bin/snow`, `tools/` or the allowlist without asking.
- You cannot view the illustrations or the rendered pages; say so, and ask a person to look.

## Deliver
- One `config/EPIC_0_STORY002_<stage>.yaml` per stage (theme, catalog, pages, menu, portal): values written, parameter echo, skeleton table (pages stage), sys_ids, update set, what was and was not verified, and the rollback step. Illustration files go in `config/images/`.
- A final summary: portal URL, update sets, records per stage, the skeleton table, contrast table, open items, placeholders, and a manual checklist for a person in a browser: keyboard and focus, screen reader, 200% zoom and 320 px, high contrast; **signed out**, `/rtl` goes to the login page and the help and accessibility pages open by their ids; **signed in**, the home page looks like `/sp` in this portal's colours, search returns knowledge and catalog results, the three quick links open their pages, the widget row shows approvals, open incidents and open requests, status, knowledge, surveys and announcements, the menu items open their pages, the catalog shows only the new catalog and the items open and submit; band colours and images display; the logo and icon if set.
- On completion, move this file to `Completed_Stories/`. Commit only files you created. Do not push.
