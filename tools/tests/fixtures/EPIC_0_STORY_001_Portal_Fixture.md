# EPIC 8 STORY 001: Build the "{params.portal.title}" Service Portal from scratch, with branding and a service catalog

You are an expert ServiceNow Service Portal developer. Follow CLAUDE.md hard rules; where this story is stricter, it wins.

## Story
**As a** {params.identity.audience} of {params.identity.customer_name},
**I want** a branded, accessible self-service portal with a service catalog,
**so that** I can find help and raise service requests in one place.

## How to read this story
- Every value in `params` below is filled by the Product Owner. `{params.x.y}` in the text means that value.
- Each parameter line ends with a comment: **label | type | required or optional | rule**. The values shown are demo defaults and are runnable as they stand.
- **Before any instance work, validate the parameters.** A required value that is empty, or any value that breaks its rule, is a STOP: say which parameter and why, and ask. Never invent a value, and never change a colour silently.
- In the plan, include a **parameter echo table**: parameter, record and field it lands in, exact value written. After the build, every parameter must appear in that table or be listed as "not applied" with the reason.

## Goal
Create the portal "{params.portal.title}" at /{params.portal.url_suffix} for {params.identity.customer_name} ({params.identity.industry}), with its own theme, pages, main menu, service catalog and a colourful, accessible look. Nothing cloned, no out-of-box record modified.

## Scope
- **New:** one `sp_portal`; one `sp_theme` (unless `params.theme.mode` is `use_existing`) whose `css_variables` you write from `params.branding`; one `sp_page` per entry in `params.pages` (with containers, rows, columns, instances); the main menu with its items; a **service catalog** (`sc_catalog`, `sc_category`, `sc_cat_item` with variables); optional illustrations (`db_image`); and, only when `params.portal.catalog_home_page` is `create_new`, a custom catalog home page.
- **Reference only (never copy or edit):** stock widgets (look up by id or name), stock header and footer, stock CSS include records, and every stock page named in `params.portal` (login, 404, KB home, catalog pages). The out-of-box "Service Catalog" and its items are not touched.

## Parameters (filled by the Product Owner)
```yaml
params:
  identity:
    customer_name: "Demo Banking Group"                       # Customer name | text | required | fictional unless the PO supplies a real name
    industry: "banking: retail banking, business banking and mortgage lending"   # Industry | text | required
    audience: "branch advisers, loan officers and operations teams"             # Audience | text | required
    accessibility_standard: "WCAG 2.1 AA"                       # Accessibility standard | choice [WCAG 2.1 AA, WCAG 2.2 AA] | required

  portal:                       # one entry per field of the Service Portal record (sp_portal); the field name is in the label
    title: "Demo Banking Services Portal"                     # Title (title) | text | required
    url_suffix: "bnk"                                           # URL suffix (url_suffix) | text, letters/digits/underscore | required | must be unused
    homepage: "bnk_home"                                        # Homepage (homepage) | new page id | required | created by this story
    kb_home_page: "kb_category"                                 # KB home page (kb_knowledge_page) | stock page id | optional | referenced; empty = none
    login_page: "login"                                         # Login page (login_page) | stock page id | required | referenced
    notfound_page: "404"                                        # 404 page (notfound_page) | stock page id | required | referenced
    catalog_home_page: "sc_category"                            # Catalog home page (sc_catalog_page) | stock page id, or "create_new" | required
    catalog_category_home_page: "sc_category"                   # Catalog category home page (sc_category_page) | stock page id | required | referenced
    main_menu: "Demo Banking Services Portal Header Menu"     # Main menu (sp_rectangle_menu) | new menu title | required
    logo: { file: "", alt_text: "" }                            # Logo (logo) and Logo alt text (logo_alt_text) | image file path + text | optional | alt text is required when a file is given; empty = leave unset
    icon: { file: "" }                                          # Icon (icon, the browser tab icon) | image file path | optional | empty = leave unset
    hide_portal_name: false                                     # Hide portal name (hide_portal_name) | boolean | optional | true only when the logo already shows the name
    knowledge_base: ""                                          # Knowledge base (kb_knowledge_base) | existing knowledge base name | optional | empty = none

  theme:
    mode: create_new                                            # Theme (theme) | choice [create_new, use_existing] | required
    name: "Demo Banking Services Theme"                       # Theme name | text | required | with use_existing, the name of the existing theme (then no theme records are written)
    reference_theme: "Coral"                                    # Reference theme | existing theme name | required | read for variable names and CSS includes
    header: "Stock Header"                                      # Header (header) | existing header name | required | referenced
    footer: ""                                                  # Footer (footer) | existing footer name | optional | empty = none
    navbar_fixed: true                                          # Fixed header (navbar_fixed) | boolean | optional
    dark_theme: ""                                              # Dark theme (dark_theme on the portal) | existing theme name | optional | empty = none

  branding:                     # all colours: 6-digit hex; the agent validates and computes every contrast ratio
    palette:
      primary: "#0F766E"        # Primary (buttons, links, focus) | colour | required
      secondary: "#9A3412"      # Secondary (coloured panel and card headers) | colour | required
      tertiary: "#4338CA"       # Tertiary (info colour, highlights) | colour | required
      accent_on_dark: "#FCD34D" # Accent on dark (menu hover line, focus ring on the dark navbar only) | colour | required
      navbar_bg: "#0B3B3C"      # Navbar background | colour | required
      navbar_text: "#FFFFFF"    # Navbar text | colour | required
      page_bg: "#F3F4FA"        # Page background | colour | required
      surface: "#FFFFFF"        # Card and form surface | colour | required
      text: "#1E293B"           # Body text | colour | required
      text_muted: "#475569"     # Secondary text | colour | required
      success: "#166534"        # Success | colour | required
      warning_text: "#78350F"   # Warning text | colour | required
      critical: "#B91C1C"       # Critical / error | colour | required
    home_backgrounds:           # full-width band colour behind each home page section; a section named here gets its own container
      security_notice: "#1E1B4B"        # Security notice band | colour | required
      quick_links: "#F3F4FA"            # Quick links band | colour | required
      catalog_entry: "#E0F2F1"          # Request-a-service band | colour | required
      highlights: "#FDF3E1"             # Highlights band | colour | required
      announcements: "#FFFFFF"          # Announcements band | colour | required
      my_requests: "#F3F4FA"            # My requests band | colour | required
    illustrations:
      draw_original_svgs: true          # Draw original illustrations | boolean | optional | true = draw the items below; false = none and no highlights images
      items:                            # drawn in the palette; no stock photos, no real brands, no text, no people's faces
        - { file: "config/images/bnk-branch.svg", shows: "a bank building with columns and steps" }
        - { file: "config/images/bnk-savings.svg",   shows: "a piggy bank beside a stack of coins" }
        - { file: "config/images/bnk-vault.svg",     shows: "a vault door with a round handle" }

  content:
    pages: [home, help, accessibility_statement]                # Pages | list of [home, help, accessibility_statement] plus any extra id | required | not_found and login use the stock pages
    menu_items: ["Home -> home", "Request a service -> catalog home (menu type sc)", "Get help -> help", "Accessibility statement -> accessibility_statement"]   # Main menu items | list | required
    home_sections: [security_notice, quick_links, catalog_entry, highlights, announcements, my_requests]   # Home sections, top to bottom | list | required | each name must exist in home_backgrounds
    security_text: "Account security comes first: never share customer account numbers, PINs, passwords or one-time codes outside approved systems. [CUSTOMER TO SUPPLY: the fraud-reporting contact and the approved wording]"   # Security notice | text | required
    catalog_home_custom:        # used only when portal.catalog_home_page is "create_new"
      page_id: "bnk_catalog_home"       # Page id | new page id | required when used
      title: "Banking services"       # Page title | text | required when used
      roles: "snc_external,snc_internal"   # Roles | list | required when used | signed-in only
    highlights_captions: ["[CUSTOMER TO SUPPLY: short caption]", "[CUSTOMER TO SUPPLY: short caption]", "[CUSTOMER TO SUPPLY: short caption]"]   # Highlight captions | 3 texts | required when images are drawn

  catalog:
    mode: create_new                                            # Catalog | choice [create_new, use_existing, none] | required
    name: "Banking Services Catalog"                          # Catalog name | text | required | with use_existing, the existing catalog's name
    who_can_see: signed_in                                      # Who can see | choice [signed_in] | required | the stock catalog pages require signed-in users; "public" is a STOP
    categories: ["General enquiries", "Account support"]         # Categories | list | required
    items:                                                      # Placeholder items, no fulfilment; each has one mandatory "Your message" multi-line variable
      - { name: "Ask an account support question",  category: "Account support",     short_description: "Send a question to the account support team" }
      - { name: "Request a callback",            category: "General enquiries",  short_description: "Ask the service team to call you back" }
      - { name: "Report a problem with this website", category: "General enquiries", short_description: "Tell us if something on this site does not work" }
    item_notice: "Do not include account numbers, card numbers, PINs, passwords, one-time codes or other personal financial data in this form."   # Item notice | text | required | shown in every item's description and in the variable's help text

  governance:
    brand_restrictions: "No real bank's, regulator's or payment scheme's name, logo, colours or wording; no regulatory, licence, deposit-protection, interest-rate, fee or credit-approval claims."   # Brand restrictions | text | required
    update_set_pattern: "EPIC_8_STORY001-{date}-{stage}"        # Update set pattern | text | required
    approver: "the requester"                                   # Approver | text | optional
```

## Workflow (stop at each gate)
0. **Validate the parameters** (see "How to read this story"). Also check the colours: every pair in "Contrast pairs" below, computed by relative luminance, must pass. If a PO colour fails, do not change it: report the pair, the ratio, and the nearest passing alternative, and STOP.
1. **Discovery, read-only, then STOP.** Give me a Grounding Report:
   - auth test, pinned update set, and proof that the suffix, title, catalog name, category names, item names, theme name, menu title, image file names and every new page id (`params.portal.homepage`, `<suffix>_<page>`, `catalog_home_custom.page_id`) are unused (note any same-named record in another catalog);
   - snapshot of `sys_updated_on` and `sys_mod_count` for every portal, theme and catalog (including the out-of-box Service Catalog);
   - real field lists (mandatory flagged) for the tables you will write, including `sp_portal`, `sp_theme`, `sp_container` (note `background_color`), `sc_catalog`, `sc_category`, `sc_cat_item`, `item_option_new`, `question_choice`, `db_image`;
   - that every stock page named in `params.portal` exists, with its sys_id, `public` flag and `roles`;
   - the real SCSS variable name for each palette role, read from the reference theme, and the full list of variables the attached stock stylesheets reference; say so if a role has no variable;
   - the CSS and JS includes attached to the reference theme (`m2m_sp_theme_*_include`);
   - for each home section and each custom catalog home page block, the stock widget (id, `option_schema`, `public` flag, instance table from `sp_widget.data_table`), and the Icon Link template choices;
   - **logo and icon:** how a stock portal stores them (read the record: the field holds the sys_id of an attachment; read that attachment's table and file name), and whether `bin/snow` can create the same kind of attachment. `bin/snow branding logo` changes instance-wide properties and **must not be used**. If there is no supported way to do it, report the logo and icon parameters as blocked, leave the fields empty, and ask; do not edit `bin/snow`;
   - that `bin/snow image upload` works for SVG, and that every table you will write is in `.snow/allowlist.txt` (list any missing, and ask before adding);
   - open questions.
2. **Plan, then STOP for approval.** Exact records and field values per stage, the parameter echo table, the theme variable table (role, variable, old, new), the contrast table for all pairs below, and a brief for each illustration.
3. **Build in five stages, one update set each (`{params.governance.update_set_pattern}` with stage = theme, catalog, pages, menu, portal), then read back every record.** Stop on the first failure; when a stage stops part-way, check the partial state read-only and resume in the same update set without duplicating or deleting anything, and say so in the report.
   - **A Theme** (skipped when `theme.mode` is `use_existing`): create it with `header` (and `footer`, `navbar_fixed`) from `params.theme`, then create include rows pointing at the same stock include records as the reference theme. `css_variables` come from `params.branding.palette` per the role table below.
   - **B Catalog** (when `catalog.mode` is `create_new`): create the `sc_catalog`, then each `sc_category` inside it (`order` 100, 200, ...), then each `sc_cat_item` (active, in its category and catalog, no workflow, no flow), then its one mandatory Multi Line Text variable named "Your message" with `catalog.item_notice` as help text and in the item description. Stop if any parent record fails.
   - **C Pages and images:** first draw and upload the illustrations (when enabled); then the custom catalog home page (only for `create_new`; `public` false and `roles` from `catalog_home_custom`); then the portal pages (`public` true, `<h1>` once per page). Each home section is its own container with `background_color` from `home_backgrounds`; keep text and links on the band passing contrast. The first section on the home and help pages is the security notice (`content.security_text`). "Request a service" is an Icon Link to the catalog home page, hidden from guests by instance roles `snc_internal,snc_external`; "My open requests" is a Simple List on `sc_req_item` with filter `active=true^requested_for=javascript:gs.getUserID()` and the same roles. Reference images by root path (`/<name>.svg`) with `alt=""` (decorative; the meaning must be in the adjacent text).
   - **D Menu:** menu record (stock Header Menu widget) titled `portal.main_menu`, with one item per entry in order. "Request a service" uses the stock menu item type `sc` with the condition `GlideSPScriptable.canSeePage("<catalog home page id>")`.
   - **E Portal:** every `params.portal` field: `title`, `url_suffix`, `homepage`, `kb_knowledge_page`, `login_page`, `notfound_page`, `sc_catalog_page`, `sc_category_page`, `sp_rectangle_menu`, `theme`, `dark_theme`, `logo`, `logo_alt_text`, `icon`, `hide_portal_name`, `kb_knowledge_base`; plus `sc_catalog` = the catalog; everything else default. A field whose parameter is empty stays empty.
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

No fonts or corner radii are parametrized: the reference theme defines no variables for them. No custom CSS beyond theme variables.

## Contrast pairs (all must pass `params.identity.accessibility_standard`: 4.5:1 for text, 3:1 for interface elements)
White (or `surface`) text on `primary`, `secondary`, `tertiary`, `success`; `navbar_text` on `navbar_bg` and on its hover shade; `primary` and `secondary` and `tertiary` as text on `page_bg`, `surface` and each band in `home_backgrounds`; `text` and `text_muted` on `page_bg`, `surface` and every band; `critical` and `warning_text` on `surface`, `page_bg` and the bands; `accent_on_dark` on `navbar_bg` and its hover shade; the primary focus ring on `page_bg` and `surface`; the input border (computed) on `surface` and `page_bg`; plus each section's own text on its band. `accent_on_dark` is used only on dark surfaces; never lighten `primary`.

## Acceptance criteria
- Every parameter is applied or listed as "not applied" with a reason, in the parameter echo table.
- The theme defines **every SCSS variable the attached stock stylesheets reference** (count them from the include's source) and has the **same include rows** as the reference theme. All values are plain hex.
- All contrast pairs pass; the table shows each ratio.
- Every widget placed on a public page is `public = true` (flag any that is not and propose an alternative). The security notice is the first section on the home and help pages.
- Each home section sits in a container whose `background_color` equals its parameter.
- Snapshot comparison shows **no existing portal, theme, catalog, or the out-of-box "Service Catalog" changed**.
- **Catalog visibility checklist, each line PASS or FAIL with evidence:** every item active; every item has a category; every category linked to the new catalog and active; no "available for" rows; the portal's `sc_catalog` is the new catalog; `sc_catalog_page` and `sc_category_page` are the pages named in the parameters; each item has exactly one variable (type code looked up, not assumed) and no workflow or flow. **Report** any automatic "not available for" row the platform adds to new items (name the user criteria and who it excludes); do not remove it.
- Catalog placement matches `who_can_see`. If it were `public`, STOP and ask.
- Images (when drawn): uploaded as `image/svg+xml`; the stored HTML still contains every image tag; the SVG files are well-formed XML.
- `bin/snow scan point` on the portal, the theme and any new page: 0 errors, polled to completion.
- Structural counts equal the plan, and every created record is in the right update set. The only unlisted records may be platform-generated (the `glide.service_portal.resize_text.<suffix>.enable_rem_conversion` property, catalog link and view records).

## Rules
- All access through `bin/snow`; no curl, no browser; run one `bin/snow` script at a time.
- Read before writing; never guess a table, field, widget or sys_id.
- ACLs are propose-only (`proposals/`); no SSO or UI Builder work; never grant admin roles.
- Do not invent a logo, wording, phone number, address, rate, fee or statistic. Mark gaps `[CUSTOMER TO SUPPLY: ...]`. No regulatory, licensing, insurance or deposit-protection claims, no financial advice, and no rates, fees or promises about opening times.
- No real customer, account, card or personal financial data, even as sample content. No catalog variable may ask for it; every item carries `catalog.item_notice`. Plain language, and never colour alone to show state.
- Catalog items are placeholders with no fulfilment: say in the summary that orders create requests nobody is routed to yet.
- A missing or 403 resource: stop and report; do not work around it. Do not edit `bin/snow` or the allowlist without asking.
- You cannot view the illustrations or the rendered pages; say so, and ask a person to look.

## Deliver
- One `config/EPIC_8_STORY001_<stage>.yaml` per stage (theme, catalog, pages, menu, portal): values written, parameter echo, sys_ids, update set, what was and was not verified, and the rollback step. Illustration files go in `config/images/`.
- A final summary: portal URL, update sets, records per stage, contrast table, open items, placeholders, and a manual checklist for a person in a browser (keyboard and focus, screen reader, 200% zoom and 320 px, high contrast, public pages open while signed out, "my requests" and "Request a service" hidden while signed out, band colours and images display, the logo and icon if set; signed in, the catalog shows only the new catalog and the items open and submit).
- On completion, move this file to `Completed_Stories/`. Commit only files you created. Do not push.
