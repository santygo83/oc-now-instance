"""Step 0: validate a story's parameters before any instance work. Pure functions, no instance access."""
import re

from . import colour

PALETTE_ROLES = ("primary secondary tertiary accent_on_dark navbar_bg navbar_text page_bg surface text text_muted "
                 "success warning_text critical").split()
BAND_ROLES = ("security_notice quick_links catalog_entry highlights announcements my_requests").split()
SKELETON_BAND_ROLES = ("security_notice hero quick_links widgets highlights").split()
# The stock widgets the sp_skeleton layout may place in its widget row; the value is how the tools look each one up.
SKELETON_WIDGETS = {
    "Current Status": "id=current-status", "KB News": "name=KB News^sys_scope=global",
    "KB Top Rated": "name=KB Top Rated^sys_scope=global", "My Surveys": "id=surveys", "Announcements": "id=announcements",
    "Approvals": "name=Approvals^sys_scope=global", "Simple List: My open incidents": "id=widget-simple-list",
    "Simple List: My open requests": "id=widget-simple-list"}
QUICK_LINK_TARGETS = ("catalog category home page", "kb home page", "help")
QUICK_LINK_TEMPLATES = ("Circle Icon", "Color Box")
VARIABLE_TYPES = {"select", "text", "text_rule", "multi_line", "date", "checkbox"}


def layout(p):
    """'sp_skeleton' when the story mirrors an existing portal's home page, 'bands' for the six-band home page."""
    return "sp_skeleton" if "skeleton" in p else "bands"


def band_roles(p):
    return SKELETON_BAND_ROLES if layout(p) == "sp_skeleton" else BAND_ROLES


class Report:
    def __init__(self):
        self.problems = []
        self.info = []
        self.rows = []  # contrast rows for portal stories

    def bad(self, msg):
        self.problems.append(msg)

    def note(self, msg):
        self.info.append(msg)

    @property
    def ok(self):
        return not self.problems

    def render(self):
        lines = list(self.info)
        lines += ["  PROBLEM: " + p for p in self.problems]
        lines.append("RESULT: " + ("PASS" if self.ok else "FAIL (%d problem%s)" % (len(self.problems), "" if len(self.problems) == 1 else "s")))
        return "\n".join(lines)


def _get(d, path, report, required=True, kind=None):
    cur = d
    for k in path.split("."):
        if not isinstance(cur, dict) or k not in cur:
            if required:
                report.bad("missing required parameter: " + path)
            return None
        cur = cur[k]
    if required and (cur is None or (isinstance(cur, (str, list, dict)) and len(cur) == 0)):
        report.bad("required parameter is empty: " + path)
        return None
    if kind and cur is not None and not isinstance(cur, kind):
        report.bad("%s must be %s, got %r" % (path, kind.__name__ if isinstance(kind, type) else kind, cur))
    return cur


# --------------------------------------------------------------------- portal --
def parse_menu_item(text):
    """'Home -> home' -> (label, 'page', 'home'); '... -> catalog home (menu type sc)' -> (label, 'sc', None);
    '... -> kb home (menu type kb)' -> (label, 'kb', None); '... -> stock page my_requests' -> (label, 'page', 'stock:my_requests')."""
    m = re.match(r"^\s*(.+?)\s*->\s*(.+?)\s*$", text)
    if not m:
        return None
    label, target = m.group(1), m.group(2)
    if "menu type sc" in target or target.startswith("catalog home"):
        return label, "sc", None
    if "menu type kb" in target or target.startswith("kb home"):
        return label, "kb", None
    s = re.fullmatch(r"stock page\s+([A-Za-z0-9_]+)", target)
    if s:
        return label, "page", "stock:" + s.group(1)
    if target.startswith("page:"):  # a page of the story's page set (portal_assemble)
        return label, "page", target[5:]
    return label, "page", target


def _skeleton(p, r, unsupported):
    """Step 0 checks that only the sp_skeleton layout has."""
    _get(p, "skeleton.source_portal", r)
    if _get(p, "skeleton.home_page_signed_in_only", r, kind=bool) is False:
        unsupported("skeleton.home_page_signed_in_only", "only true has been built: several skeleton widgets are not public")
    _get(p, "portal.kb_home_page", r)  # the Knowledge quick link and menu item need it
    _get(p, "content.hero_tagline", r)
    links = _get(p, "content.quick_links", r, kind=list) or []
    if len(links) != 3:
        r.bad("content.quick_links must hold exactly 3 tiles (got %d)" % len(links))
    for q in links:
        for k in ("title", "glyph", "target", "template", "description"):
            if not q.get(k):
                r.bad("quick link missing %s: %r" % (k, q))
        if q.get("target") not in QUICK_LINK_TARGETS:
            r.bad("quick link %r: target must be one of %s" % (q.get("title"), list(QUICK_LINK_TARGETS)))
        if q.get("template") not in QUICK_LINK_TEMPLATES:
            r.bad("quick link %r: template must be one of %s" % (q.get("title"), list(QUICK_LINK_TEMPLATES)))
    cols = _get(p, "content.widget_columns", r, kind=list) or []
    if len(cols) != 3 or not all(isinstance(c, list) and c for c in cols):
        r.bad("content.widget_columns must be 3 non-empty lists of widget names")
    else:
        names = [n for c in cols for n in c]
        for n in names:
            if n not in SKELETON_WIDGETS:
                r.bad("content.widget_columns: %r is not a widget the tools can place (use %s)" % (n, sorted(SKELETON_WIDGETS)))
        if len(names) != len(set(names)):
            r.bad("content.widget_columns names a widget twice")
    srcs = _get(p, "portal.search_sources", r, required=False, kind=list) or []
    if srcs and not _get(p, "portal.search_application", r, required=False):
        r.bad("portal.search_sources is set but portal.search_application is empty")
    items = _get(p, "content.menu_items", r, kind=list) or []
    parsed = [parse_menu_item(i) for i in items]
    if any(x is None for x in parsed):
        r.bad("content.menu_items: every entry must look like 'Label -> target'")
    for x in parsed:
        if x and x[1] == "page" and not x[2].startswith("stock:") and x[2] not in ("home", "help", "accessibility_statement"):
            r.bad("content.menu_items: %r points at %r, which is neither a new page nor 'stock page <id>'" % (x[0], x[2]))


def portal(story):
    r = Report()
    p = story.params
    for path in ("identity.customer_name", "identity.industry", "identity.audience", "portal.title", "portal.homepage",
                 "portal.login_page", "portal.notfound_page", "portal.catalog_home_page",
                 "portal.catalog_category_home_page", "portal.main_menu", "theme.name", "theme.reference_theme",
                 "theme.header", "catalog.name", "catalog.item_notice", "content.security_text",
                 "governance.brand_restrictions", "governance.update_set_pattern"):
        _get(p, path, r)
    std = _get(p, "identity.accessibility_standard", r)
    if std and std not in ("WCAG 2.1 AA", "WCAG 2.2 AA"):
        r.bad("identity.accessibility_standard must be WCAG 2.1 AA or WCAG 2.2 AA, got %r" % std)
    sfx = _get(p, "portal.url_suffix", r)
    if sfx and not re.fullmatch(r"[A-Za-z0-9_]+", str(sfx)):
        r.bad("portal.url_suffix may only hold letters, digits and underscore: %r" % sfx)
    home = _get(p, "portal.homepage", r)
    if home and sfx and home != "%s_home" % sfx:
        r.bad("portal.homepage must be '<url_suffix>_home' (%s_home); got %r" % (sfx, home))

    # --- what these tools can build; anything else is a STOP, never a guess ---
    def unsupported(path, why):
        r.bad("not supported by the tools yet (%s): %s. Build this part by hand or extend the tools." % (path, why))
    if _get(p, "theme.mode", r) not in (None, "create_new"):
        unsupported("theme.mode", "only create_new has been built and checked")
    if _get(p, "catalog.mode", r) not in (None, "create_new"):
        unsupported("catalog.mode", "only create_new has been built and checked")
    if p.get("portal", {}).get("catalog_home_page") == "create_new":
        unsupported("portal.catalog_home_page", "create_new (a custom catalog home page) has never been built")
    logo = (p.get("portal", {}).get("logo") or {})
    icon = (p.get("portal", {}).get("icon") or {})
    if logo.get("file") or icon.get("file"):
        r.bad("BLOCKED: portal.logo/icon are stored as an attachment on ZZ_YYsp_portal and bin/snow cannot create one. "
              "Leave them empty and ask a person.")
    for path in ("portal.knowledge_base", "theme.footer", "theme.dark_theme"):
        v = _get(p, path, r, required=False)
        if v:
            unsupported(path, "only the empty value has been built and checked")
    if _get(p, "branding.illustrations.draw_original_svgs", r, kind=bool) is False:
        unsupported("branding.illustrations.draw_original_svgs", "false has not been built")

    # --- palette and bands ---
    pal = _get(p, "branding.palette", r, kind=dict) or {}
    bands = _get(p, "branding.home_backgrounds", r, kind=dict) or {}
    for role in PALETTE_ROLES:
        v = pal.get(role)
        if v is None:
            r.bad("missing palette role: " + role)
        elif not colour.HEX.match(str(v)):
            r.bad("palette.%s is not a 6-digit hex colour: %r" % (role, v))
    roles = band_roles(p)
    for role in roles:
        v = bands.get(role)
        if v is None:
            r.bad("missing home band: " + role)
        elif not colour.HEX.match(str(v)):
            r.bad("home_backgrounds.%s is not a 6-digit hex colour: %r" % (role, v))
    extra = sorted(set(bands) - set(roles))
    if extra:
        r.bad("home_backgrounds has bands this layout does not use: %s" % extra)
    secs = _get(p, "content.home_sections", r, kind=list) or []
    if list(secs) != list(roles):
        r.bad("content.home_sections must be exactly %s, in that order (got %s)" % (roles, secs))
    # --- pages, menu, captions, catalog ---
    pages = _get(p, "content.pages", r, kind=list) or []
    if list(pages) != ["home", "help", "accessibility_statement"]:
        unsupported("content.pages", "only [home, help, accessibility_statement] has been built")
    if layout(p) == "sp_skeleton":
        _skeleton(p, r, unsupported)
    else:
        items = _get(p, "content.menu_items", r, kind=list) or []
        parsed = [parse_menu_item(i) for i in items]
        if any(x is None for x in parsed) or [x[0] for x in parsed] != ["Home", "Request a service", "Get help", "Accessibility statement"]:
            unsupported("content.menu_items", "expected 'Home -> home', 'Request a service -> catalog home (menu type sc)', "
                                              "'Get help -> help', 'Accessibility statement -> accessibility_statement'")
        for path in ("portal.search_application", "portal.search_sources"):
            if _get(p, path, r, required=False):
                unsupported(path, "search settings are only built by the sp_skeleton layout")
    caps = _get(p, "content.highlights_captions", r, kind=list) or []
    ill = (p.get("branding", {}).get("illustrations") or {}).get("items") or []
    if len(caps) != 3 or len(ill) != 3:
        r.bad("content.highlights_captions and branding.illustrations.items must each hold exactly 3 entries "
              "(captions %d, illustrations %d)" % (len(caps), len(ill)))
    cats = _get(p, "catalog.categories", r, kind=list) or []
    citems = _get(p, "catalog.items", r, kind=list) or []
    for it in citems:
        for k in ("name", "category", "short_description"):
            if not it.get(k):
                r.bad("catalog item missing %s: %r" % (k, it))
        if it.get("category") not in cats:
            r.bad("catalog item '%s' names category %r which is not in catalog.categories" % (it.get("name"), it.get("category")))
    if _get(p, "catalog.who_can_see", r) not in (None, "signed_in"):
        r.bad("STOP: catalog.who_can_see must be signed_in (public is a STOP)")

    # --- contrast ---
    if all(role in pal for role in PALETTE_ROLES) and len(bands) == len(roles) and r.ok:
        d = colour.derive(pal, bands)
        r.rows = colour.contrast_rows(pal, bands, d)
        fails = [x for x in r.rows if not x[5]]
        r.note("layout: %s | palette roles: %d | bands: %d | url_suffix: %s | pairs checked: %d | failures: %d" % (
            layout(p), len(pal), len(bands), sfx, len(r.rows), len(fails)))
        for name, fg, bg, ratio, need, _ in fails:
            r.bad("contrast FAIL %s: %s on %s = %.2f (need %.1f). Report the pair and the nearest passing colour; do not change it silently." % (name, fg, bg, ratio, need))
        tight = sorted(r.rows, key=lambda x: x[3] / x[4])[:5]
        r.note("tightest five: " + "; ".join("%s %.2f" % (t[0], t[3]) for t in tight))
    return r


# ----------------------------------------------------------------------- item --
def item(story):
    r = Report()
    p = story.params
    for path in ("customer_name", "requester_role", "catalog.name", "category.title", "item.name", "item.short_description",
                 "item.notice", "amount_rule.regex"):
        _get(p, path, r)
    _get(p, "category.order", r, kind=int)
    if p.get("item", {}).get("active") is not True:
        r.bad("item.active must be true")
    rx = (p.get("amount_rule") or {}).get("regex")
    if rx:
        try:
            re.compile(rx)
        except re.error as e:
            r.bad("amount_rule.regex does not compile: %s" % e)
    vars_ = p.get("variables") or []
    if not vars_:
        r.bad("variables is empty")
    names, last = set(), 0
    for v in vars_:
        n = v.get("name")
        if v.get("type") not in VARIABLE_TYPES:
            r.bad("variable %s: type %r is not allowed (use %s)" % (n, v.get("type"), sorted(VARIABLE_TYPES)))
        if not isinstance(v.get("order"), int) or v["order"] <= last:
            r.bad("variable %s: order %r is not ascending" % (n, v.get("order")))
        else:
            last = v["order"]
        if n in names:
            r.bad("duplicate variable name " + str(n))
        names.add(n)
        if not isinstance(n, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", n):
            r.bad("variable name %r is not snake_case" % n)
        if not v.get("label"):
            r.bad("variable %s has no label" % n)
        if not isinstance(v.get("mandatory"), bool):
            r.bad("variable %s: mandatory must be true or false" % n)
        ch = v.get("choices")
        if v.get("type") == "select":
            if not ch or len(ch) != len(set(ch)):
                r.bad("variable %s: select needs a non-empty list of unique choices" % n)
        elif ch:
            r.bad("variable %s is not a select but has choices" % n)
        if v.get("type") == "text_rule" and v.get("rule") != "amount_rule":
            r.bad("variable %s: text_rule must say 'rule: amount_rule'" % n)
    r.note("item: %s | catalog: %s | category: %s (%s) | variables: %d" % (
        p.get("item", {}).get("name"), p.get("catalog", {}).get("name"), p.get("category", {}).get("title"),
        p.get("category", {}).get("order"), len(vars_)))
    return r


# ----------------------------------------------------------------------- flow --
def flow(story):
    r = Report()
    p = story.params
    for path in ("approval_owner_role", "item_name", "flow.name", "flow.internal_name", "flow.description_text",
                 "approval.reason", "approval.approver_user_name"):
        _get(p, path, r)
    if (p.get("flow") or {}).get("run_as") not in ("user", "system"):
        r.bad("flow.run_as must be user or system")
    if (p.get("flow") or {}).get("priority") not in ("LOW", "MEDIUM", "HIGH"):
        r.bad("flow.priority must be LOW, MEDIUM or HIGH")
    iname = (p.get("flow") or {}).get("internal_name") or ""
    if not re.fullmatch(r"[a-z][a-z0-9_]*", iname):
        r.bad("flow.internal_name must be lower case with underscores: %r" % iname)
    if (p.get("approval") or {}).get("decision") != "approves or rejects":
        r.bad("approval.decision must be 'approves or rejects' (the only decision in scope)")
    r.note("flow: %s | item: %s | approver: %s" % ((p.get("flow") or {}).get("name"), p.get("item_name"),
                                                   (p.get("approval") or {}).get("approver_user_name")))
    return r


# --------------------------------------------------------------------- attach --
def attach(story):
    r = Report()
    p = story.params
    for path in ("approval_owner_role", "item_name", "flow_name", "approver_user_name"):
        _get(p, path, r)
    t = p.get("test_order") or {}
    if not isinstance(t.get("place_order"), bool):
        r.bad("test_order.place_order must be true or false")
    if not str(t.get("quantity", "")).isdigit() or int(t["quantity"]) < 1:
        r.bad("test_order.quantity must be a whole number of 1 or more")
    if not isinstance(t.get("required_by_days_ahead"), int) or t["required_by_days_ahead"] < 14:
        r.bad("test_order.required_by_days_ahead must be an integer of 14 or more")
    if not t.get("variables"):
        r.bad("test_order.variables is empty")
    r.note("attach flow '%s' to item '%s' | place_order: %s" % (p.get("flow_name"), p.get("item_name"), t.get("place_order")))
    return r


# ---------------------------------------------------------------------- pages --
PAGE_SECTION_TYPES = ("security_notice", "hero_search", "heading", "text", "quick_links", "widget_row", "list", "illustration_cards")
PAGE_WIDGETS = dict(SKELETON_WIDGETS, **{"KB Most Viewed": "name=KB Most Viewed^sys_scope=global"})
# 1.3.0: widgets a widget_row entry may configure with options ({widget: <name>, ...}); the value is the lookup
OPTION_WIDGETS = {"Cool Clock": "id=widget-cool-clock", "Report": "id=report", "Simple List": "id=widget-simple-list",
                  "Approvals": "name=Approvals^sys_scope=global", "HTML": "name=HTML^sys_scope=global"}
NOT_PUBLIC_WIDGETS = ("Announcements", "Approvals", "My Surveys")  # discovery re-reads every widget's public flag
LINK_TEMPLATES = ("Top Icon", "Circle Icon", "Color Box")
TARGET = re.compile(r"^(page:[a-z][a-z0-9_]*|stock:[A-Za-z0-9_]+)$")
TIME_ZONE = re.compile(r"^[A-Za-z]+(/[A-Za-z0-9_+-]+){1,2}$")
CUSTOM = "custom:"


def row_columns(section):
    """A widget_row's columns as [(size, [entry, ...])], each entry a dict with a 'widget' key.
    Two forms: the 1.2 form, a list of lists of names (equal columns), and the 1.3 form, a list of
    {size, widgets} whose widgets are names or {widget: <name>, ...options}."""
    cols = section.get("columns") or []
    out = []
    for c in cols:
        if isinstance(c, dict):
            size, items = c.get("size"), c.get("widgets") or []
        else:
            size, items = (12 // len(cols) if cols else 12), c or []
        out.append((size, [dict(i) if isinstance(i, dict) else {"widget": i} for i in items]))
    return out


def _palette_rows(r, pal, bands, std):
    """Contrast for a palette and its bands; failures are problems, a summary line is a note."""
    for role in PALETTE_ROLES:
        if not colour.HEX.match(str(pal.get(role, ""))):
            r.bad("palette.%s is missing or not a 6-digit hex colour: %r" % (role, pal.get(role)))
    for k, v in bands.items():
        if not colour.HEX.match(str(v)):
            r.bad("band %s is not a 6-digit hex colour: %r" % (k, v))
    if not r.ok:
        return
    r.rows = colour.contrast_rows(pal, bands, colour.derive(pal, bands))
    for name, fg, bg, ratio, need, ok in r.rows:
        if not ok:
            r.bad("contrast FAIL %s: %s on %s = %.2f (need %.1f). Report the pair and the nearest passing colour; do not change it silently." % (name, fg, bg, ratio, need))
    tight = sorted(r.rows, key=lambda x: x[3] / x[4])[:5]
    r.note("contrast (%s): %d pairs, %d failures; tightest: %s" % (std, len(r.rows), sum(not x[5] for x in r.rows), "; ".join("%s %.2f" % (t[0], t[3]) for t in tight)))


def page_counts(page):
    """(containers, rows, columns, instances) one page of a pages story writes, per the section library."""
    rows = cols = inst = 0
    for s in page["sections"]:
        rows += 1
        if s["type"] == "quick_links":
            cols += len(s["links"]); inst += len(s["links"])
        elif s["type"] == "widget_row":
            rc = row_columns(s)
            cols += len(rc); inst += sum(len(items) for _, items in rc)
        elif s["type"] == "illustration_cards":
            cols += 3; inst += 3
        elif s["type"] == "hero_search" and s.get("h1"):
            cols += 1; inst += 2  # a visually hidden <h1>, then the search
        else:
            cols += 1; inst += 1
    return len(page["sections"]), rows, cols, inst


def pages_total(p):
    """Every record a pages story writes: per page 1 + containers + rows + columns + instances, plus the illustrations."""
    imgs = len((p.get("illustrations") or {}).get("items") or []) if (p.get("illustrations") or {}).get("draw_original_svgs") else 0
    return imgs + sum(1 + sum(page_counts(pg)) for pg in p["pages"])


def pages(story):
    r = Report()
    p = story.params
    for path in ("identity.customer_name", "identity.industry", "identity.audience", "branding_source", "page_set.prefix",
                 "page_set.default_roles", "page_set.update_set_pattern", "security_text", "restrictions"):
        _get(p, path, r)
    std = _get(p, "identity.accessibility_standard", r)
    if std and std not in ("WCAG 2.1 AA", "WCAG 2.2 AA"):
        r.bad("identity.accessibility_standard must be WCAG 2.1 AA or WCAG 2.2 AA, got %r" % std)
    prefix = (p.get("page_set") or {}).get("prefix") or ""
    if prefix and not re.fullmatch(r"[a-z][a-z0-9_]*", prefix):
        r.bad("page_set.prefix must be lower case letters, digits and underscore: %r" % prefix)
    bands = _get(p, "page_backgrounds", r, kind=dict) or {}
    ill = p.get("illustrations") or {}
    images = ill.get("items") or [] if ill.get("draw_original_svgs") else []
    pgs = _get(p, "pages", r, kind=list) or []
    keys = [x.get("key") for x in pgs]
    if len(keys) != len(set(keys)):
        r.bad("pages: duplicate page keys %s" % sorted({k for k in keys if keys.count(k) > 1}))
    custom = {}
    for cw in _get(p, "custom_widgets", r, required=False, kind=list) or []:
        cid = str(cw.get("id", ""))
        if not re.fullmatch(r"[a-z][a-z0-9-]*", cid):
            r.bad("custom_widgets: id %r must be lower case letters, digits and hyphen" % cid)
        if cid in custom:
            r.bad("custom_widgets: id %r is listed twice" % cid)
        for f in ("name", "stem"):
            if not cw.get(f):
                r.bad("custom_widgets %r: %s is required" % (cid, f))
        if not isinstance(cw.get("public"), bool):
            r.bad("custom_widgets %r: public must be true or false" % cid)
        if cw.get("stem") and not re.fullmatch(r"EPIC_\d+_STORY\d+_[a-z0-9_]+", str(cw["stem"])):
            r.bad("custom_widgets %r: stem %r must look like EPIC_<n>_STORY<NNN>_<name> (the src/widgets file prefix)" % (cid, cw["stem"]))
        custom[cid] = cw
    for pg in pgs:
        k = pg.get("key")
        where = "page %r" % k
        if not isinstance(k, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", k):
            r.bad("%s: key must be snake_case" % where)
        if not pg.get("title"):
            r.bad("%s: title is empty" % where)
        if pg.get("access") not in ("public", "signed_in"):
            r.bad("%s: access must be public or signed_in" % where)
        if pg.get("model", "none") not in ("none", "sp_skeleton"):
            r.bad("%s: model must be none or sp_skeleton" % where)
        secs = pg.get("sections") or []
        if not secs:
            r.bad("%s: no sections" % where)
            continue
        if any(s.get("type") == "security_notice" for s in secs) and secs[0].get("type") != "security_notice":
            r.bad("%s: the security notice must be the first section" % where)
        h1 = sum(1 for s in secs if s.get("h1"))
        if h1 != 1:
            r.bad("%s: needs exactly one <h1> (sections setting h1: %d)" % (where, h1))
        for i, s in enumerate(secs, 1):
            t, here = s.get("type"), "%s section %d" % (where, i)
            if t not in PAGE_SECTION_TYPES:
                r.bad("%s: type %r is not in the section library %s" % (here, t, list(PAGE_SECTION_TYPES)))
                continue
            if s.get("band") not in bands:
                r.bad("%s: band %r is not in page_backgrounds" % (here, s.get("band")))
            if t == "hero_search" and not s.get("title"):
                r.bad("%s: hero_search needs a title" % here)
            if t == "hero_search" and s.get("h1") and not isinstance(s["h1"], str):
                r.bad("%s: hero_search h1 must be the text of the visually hidden <h1> (the search title is an <h2>)" % here)
            if t == "heading" and not (s.get("h1") and s.get("text")):
                r.bad("%s: heading needs h1 and text" % here)
            if t == "text" and not (isinstance(s.get("blocks"), list) and s["blocks"]):
                r.bad("%s: text needs a non-empty blocks list" % here)
            if t == "list":
                for f in ("title", "table", "filter"):
                    if not s.get(f):
                        r.bad("%s: list needs %s" % (here, f))
            if t == "quick_links":
                links = s.get("links") or []
                if not 1 <= len(links) <= 6:
                    r.bad("%s: quick_links needs 1 to 6 links" % here)
                for q in links:
                    for f in ("title", "glyph", "target", "template", "description"):
                        if not q.get(f):
                            r.bad("%s: link missing %s: %r" % (here, f, q))
                    tg = str(q.get("target", ""))
                    if not TARGET.match(tg):
                        r.bad("%s: link %r target must be page:<key> or stock:<id>" % (here, q.get("title")))
                    elif tg.startswith("page:") and tg[5:] not in keys:
                        r.bad("%s: link %r targets page %r, which is not in this story" % (here, q.get("title"), tg[5:]))
                    if q.get("template") not in LINK_TEMPLATES:
                        r.bad("%s: link %r template must be one of %s" % (here, q.get("title"), list(LINK_TEMPLATES)))
            if t == "widget_row":
                _widget_row(r, here, s, pg, custom)
            if t == "illustration_cards":
                if len(images) != 3 or len(s.get("captions") or []) != 3 or len(s.get("headings") or []) != 3:
                    r.bad("%s: illustration_cards needs 3 drawn illustrations, 3 headings and 3 captions" % here)
    if r.ok:
        try:
            src = story_mod().related(story, p["branding_source"])
            pal = src.params["branding"]["palette"]
            r.note("palette from %s (%s)" % (src.id, src.path.name))
        except Exception as e:
            r.bad("branding_source %r: cannot read its palette (%s)" % (p.get("branding_source"), e))
            pal = None
        if pal:
            _palette_rows(r, pal, bands, std)
    if r.ok:
        r.note("pages: %d | records: %d (with %d illustrations) | prefix: %s" % (len(pgs), pages_total(p), len(images), prefix))
    return r


def _widget_row(r, here, s, pg, custom):
    """1.3.0 widget_row rules: 1 to 4 columns; sizes 1-12 adding up to 12 in the {size, widgets} form; every entry a
    known widget, with the options its kind needs; not-public widgets never on a public page."""
    cols = s.get("columns") or []
    if not isinstance(cols, list) or not 1 <= len(cols) <= 4:
        r.bad("%s: widget_row needs 1 to 4 columns" % here)
        return
    sized = [isinstance(c, dict) for c in cols]
    if any(sized) and not all(sized):
        r.bad("%s: widget_row columns must all be lists of names or all {size, widgets}" % here)
        return
    rc = row_columns(s)
    if all(sized):
        sizes = [size for size, _ in rc]
        if not all(isinstance(x, int) and 1 <= x <= 12 for x in sizes) or sum(sizes) != 12:
            r.bad("%s: column sizes must be whole numbers 1 to 12 adding up to 12 (got %s)" % (here, sizes))
    public = pg.get("access") == "public"
    for size, items in rc:
        if not items:
            r.bad("%s: a widget_row column is empty" % here)
        for e in items:
            n = str(e.get("widget", ""))
            if n.startswith(CUSTOM):
                cw = custom.get(n[len(CUSTOM):])
                if not cw:
                    r.bad("%s: %r is not declared in custom_widgets" % (here, n))
                elif public and not cw.get("public"):
                    r.bad("%s: custom widget %r is not public, so it cannot sit on the public page" % (here, n))
                continue
            if len(e) == 1 and n in PAGE_WIDGETS:
                pass  # a plain 1.2 entry
            elif n not in OPTION_WIDGETS:
                r.bad("%s: widget %r is not in the section library (names: %s; with options: %s)" % (here, n, sorted(PAGE_WIDGETS), sorted(OPTION_WIDGETS)))
                continue
            if public and n in NOT_PUBLIC_WIDGETS:
                r.bad("%s: widget %r is not public, so it cannot sit on the public page" % (here, n))
            if len(e) == 1 and n in PAGE_WIDGETS:
                continue
            if n == "Cool Clock":
                if not e.get("title"):
                    r.bad("%s: Cool Clock needs a title (the caption under the clock)" % here)
                if not TIME_ZONE.match(str(e.get("zone", ""))):
                    r.bad("%s: Cool Clock zone must be an IANA time zone such as Europe/London, got %r" % (here, e.get("zone")))
                if e.get("second_hand_colour") and not colour.HEX.match(str(e["second_hand_colour"])):
                    r.bad("%s: Cool Clock second_hand_colour must be a 6-digit hex colour" % here)
            elif n == "Report":
                for f in ("report_title", "report_table"):
                    if not e.get(f):
                        r.bad("%s: Report needs %s (the existing report is found by title and table)" % (here, f))
            elif n == "Simple List":
                for f in ("title", "table", "filter"):
                    if not e.get(f):
                        r.bad("%s: Simple List needs %s" % (here, f))
                if "max" in e and not (isinstance(e["max"], int) and 1 <= e["max"] <= 50):
                    r.bad("%s: Simple List max must be 1 to 50" % here)
                if e.get("list_page") and not re.fullmatch(r"stock:[A-Za-z0-9_]+", str(e["list_page"])):
                    r.bad("%s: Simple List list_page must be stock:<id>" % here)
            elif n == "Approvals":
                if "max" in e and not (isinstance(e["max"], int) and 1 <= e["max"] <= 50):
                    r.bad("%s: Approvals max must be 1 to 50" % here)
            elif n == "HTML":
                if not e.get("text"):
                    r.bad("%s: HTML needs text" % here)


def story_mod():
    from . import story  # late import: story imports nothing from here, but keep validate importable on its own
    return story


# ------------------------------------------------------------ portal_assemble --
def portal_assemble(story):
    r = Report()
    p = story.params

    def unsupported(path, why):
        r.bad("not supported by the tools yet (%s): %s. Build this part by hand or extend the tools." % (path, why))
    for path in ("identity.customer_name", "identity.industry", "identity.audience", "depends_on.pages_story", "depends_on.page_prefix",
                 "portal.title", "portal.url_suffix", "portal.homepage", "portal.login_page", "portal.notfound_page",
                 "portal.catalog_home_page", "portal.catalog_category_home_page", "portal.main_menu", "theme.name",
                 "theme.reference_theme", "theme.header", "governance.restrictions", "governance.update_set_pattern"):
        _get(p, path, r)
    std = _get(p, "identity.accessibility_standard", r)
    if std and std not in ("WCAG 2.1 AA", "WCAG 2.2 AA"):
        r.bad("identity.accessibility_standard must be WCAG 2.1 AA or WCAG 2.2 AA, got %r" % std)
    sfx = (p.get("portal") or {}).get("url_suffix") or ""
    if sfx and not re.fullmatch(r"[A-Za-z0-9_]+", sfx):
        r.bad("portal.url_suffix may only hold letters, digits and underscore: %r" % sfx)
    if _get(p, "theme.mode", r) not in (None, "create_new"):
        unsupported("theme.mode", "only create_new has been built and checked")
    if _get(p, "catalog.mode", r) not in (None, "create_new"):
        unsupported("catalog.mode", "only create_new has been built and checked")
    pt = p.get("portal") or {}
    if (pt.get("logo") or {}).get("file") or (pt.get("icon") or {}).get("file"):
        r.bad("BLOCKED: portal.logo/icon are attachments on the portal record and bin/snow cannot create one. Leave them empty and ask a person.")
    for path in ("portal.knowledge_base", "theme.footer", "theme.dark_theme"):
        if _get(p, path, r, required=False):
            unsupported(path, "only the empty value has been built and checked")
    if pt.get("default"):
        r.bad("STOP: portal.default true would change the instance's default portal for everyone; a human decides that")
    if not str(pt.get("homepage", "")).startswith("page:"):
        r.bad("portal.homepage must be page:<key> (a page of the page story)")
    for f in ("login_page", "notfound_page", "catalog_home_page", "catalog_category_home_page", "kb_home_page"):
        v = pt.get(f)
        if v and not str(v).startswith("stock:"):
            r.bad("portal.%s must be stock:<id>, got %r" % (f, v))
    srch = p.get("search") or {}
    if srch.get("mode") not in ("same_as_source", "none"):
        r.bad("search.mode must be same_as_source or none")
    if srch.get("mode") == "same_as_source" and not srch.get("source_portal"):
        r.bad("search.source_portal is required when search.mode is same_as_source")
    # catalog
    if (p.get("catalog") or {}).get("mode", "create_new") == "create_new":
        for path in ("catalog.name", "catalog.item_notice"):
            _get(p, path, r)
        cats = _get(p, "catalog.categories", r, kind=list) or []
        for it in _get(p, "catalog.items", r, kind=list) or []:
            for k in ("name", "category", "short_description"):
                if not it.get(k):
                    r.bad("catalog item missing %s: %r" % (k, it))
            if it.get("category") not in cats:
                r.bad("catalog item '%s' names category %r which is not in catalog.categories" % (it.get("name"), it.get("category")))
        if _get(p, "catalog.who_can_see", r) not in (None, "signed_in"):
            r.bad("STOP: catalog.who_can_see must be signed_in (public is a STOP)")
    # the page story this portal shows
    pages_story = None
    try:
        pages_story = story_mod().related(story, p["depends_on"]["pages_story"])
        if pages_story.kind != "pages":
            r.bad("depends_on.pages_story %s is a %s story, not a pages story" % (pages_story.id, pages_story.kind))
            pages_story = None
    except Exception as e:
        r.bad("depends_on.pages_story %r: cannot load it (%s)" % ((p.get("depends_on") or {}).get("pages_story"), e))
    if pages_story:
        pp = pages_story.params
        keys = {x["key"] for x in pp["pages"]}
        if pp["page_set"]["prefix"] != (p.get("depends_on") or {}).get("page_prefix"):
            r.bad("depends_on.page_prefix %r differs from the page story's prefix %r" % (p["depends_on"].get("page_prefix"), pp["page_set"]["prefix"]))
        if pp["identity"]["customer_name"] != (p.get("identity") or {}).get("customer_name"):
            r.bad("identity.customer_name differs from the page story's")
        if str(pt.get("homepage", "")).startswith("page:") and pt["homepage"][5:] not in keys:
            r.bad("portal.homepage %r is not a page of %s" % (pt["homepage"], pages_story.id))
        items = _get(p, "menu_items", r, kind=list) or []
        for i in items:
            x = parse_menu_item(i)
            raw = i.split("->", 1)[1].strip() if "->" in i else ""
            if x is None:
                r.bad("menu item %r must look like 'Label -> target'" % i)
            elif raw.startswith("page:") and x[2] not in keys:
                r.bad("menu item %r points at page %r, which is not in %s" % (x[0], x[2], pages_story.id))
            elif x[1] == "page" and not raw.startswith(("page:", "stock page")):
                r.bad("menu item %r: a page target must be page:<key> or 'stock page <id>'" % x[0])
            elif x[1] == "kb" and not pt.get("kb_home_page"):
                r.bad("menu item %r is a kb item but portal.kb_home_page is empty" % x[0])
        pal = _get(p, "branding.palette", r, kind=dict) or {}
        tc = (p.get("theme") or {}).get("tagline_colour")
        if tc is not None and not colour.HEX.match(str(tc)):
            r.bad("theme.tagline_colour must be a 6-digit hex colour, got %r" % tc)
        if r.ok:
            _palette_rows(r, pal, pp["page_backgrounds"], std)
        if r.ok:
            # 1.3.0: $sp-tagline-color (the hero search title) is checked on every band a hero_search sits on
            fg = tc or pal["text"]
            for band in sorted({s["band"] for x in pp["pages"] for s in x["sections"] if s["type"] == "hero_search"}):
                bg = pp["page_backgrounds"][band]
                ratio = colour.contrast(fg, bg)
                r.rows.append(("tagline %s on band %s" % ("tagline_colour" if tc else "text", band), fg, bg, ratio, 4.5, ratio >= 4.5))
                if ratio < 4.5:
                    r.bad("contrast FAIL hero tagline: %s on band %s %s = %.2f (need 4.5). Set theme.tagline_colour." % (fg, band, bg, ratio))
            r.note("pages from %s (%d pages, prefix %s) | menu items: %d | url_suffix: %s" % (pages_story.id, len(keys), pp["page_set"]["prefix"], len(items), sfx))
    return r


def check(story):
    return {"portal": portal, "item": item, "flow": flow, "attach": attach, "pages": pages,
            "portal_assemble": portal_assemble}[story.kind](story)
