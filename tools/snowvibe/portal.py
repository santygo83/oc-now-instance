"""Portal story (theme, catalog, pages and images, menu, portal): theme generation, discovery and the five build stages.

Everything is looked up by name on the instance, so any stage can be run alone, in any session, on any laptop.
"""
import datetime
import json
import re
from pathlib import Path

from . import colour, validate
from .common import Stop
from .snow import SnowError

STAGES = ("theme", "catalog", "pages", "menu", "portal")
HERE = Path(__file__).resolve().parent
SECURITY = "snc_internal,snc_external"
THEME_VARS = 67  # the template; the sp_skeleton layout adds $sp-tagline-color

# The out-of-box /sp home page as read on dev363010 on 2026-10-26: containers > rows > columns > (widget name, title),
# in display order. Discovery compares the live source portal with this and STOPs on any difference, so an upgrade
# that changes /sp is noticed before anything is mirrored from it.
SKELETON_FINGERPRINT = [
    [[[("Homepage Search", "How can we help?")]]],
    [[[("Icon Link", "Request Something")], [("Icon Link", "Knowledge Base")], [("Icon Link", "Get Help")]]],
    [[[("Current Status", "Current Status"), ("KB News", "News"), ("KB Top Rated", "Top Rated Articles")],
      [("My Surveys", "My Surveys"), ("Announcements", "Announcements")],
      [("Login", "Login"), ("Approvals", "My Approvals"), ("Simple List", "My Open Incidents"), ("Simple List", "My Service Requests")]],
     [[("(no widget)", ""), ("SC Scroll to top", "")]]],
]
SKELETON_MENU = [("100", "Knowledge"), ("200", "Catalog"), ("300", "Requests"), ("400", "Approvals"), ("500", "My Favorites"), ("500", "System Status")]
SKELETON_SEARCH = [("Knowledge Bases", "100"), ("Catalogs", "300")]
# Which /sp instance each skeleton widget mirrors its options from: (widget name, instance title).
SKELETON_SOURCE = {
    "Current Status": ("Current Status", "Current Status"), "KB News": ("KB News", "News"),
    "KB Top Rated": ("KB Top Rated", "Top Rated Articles"), "My Surveys": ("My Surveys", "My Surveys"),
    "Announcements": ("Announcements", "Announcements"), "Approvals": ("Approvals", "My Approvals"),
    "Simple List: My open incidents": ("Simple List", "My Open Incidents"),
    "Simple List: My open requests": ("Simple List", "My Service Requests")}
MY_REQUESTS = {"title": "My Open Requests", "table": "sc_req_item", "filter": "active=true^requested_for=javascript:gs.getUserID()"}
QUICK_LINK_SOURCE = ("Request Something", "Knowledge Base", "Get Help")  # /sp tiles, mirrored in this order


class Ctx:
    def __init__(self, story, snow, root):
        self.story, self.snow, self.root = story, snow, Path(root)
        p = story.params
        self.p = p
        self.sfx = p["portal"]["url_suffix"]
        self.pal = p["branding"]["palette"]
        self.bands = p["branding"]["home_backgrounds"]
        self.cat_name = p["catalog"]["name"]
        self.notice = p["catalog"]["item_notice"]
        self.layout = validate.layout(p)
        self.skeleton = self.layout == "sp_skeleton"
        self.page_ids = {"home": p["portal"]["homepage"], "help": "%s_help" % self.sfx,
                         "accessibility_statement": "%s_accessibility_statement" % self.sfx}
        self.images = [(Path(i["file"]).name, i["file"]) for i in p["branding"]["illustrations"]["items"]]
        # hooks the shared stages read, so another story kind (portal_assemble) can reuse them with its own parameters
        self.menu_items = p["content"]["menu_items"]
        self.cat_home_id = p["portal"]["catalog_home_page"]
        self.kb_home_id = p["portal"].get("kb_home_page") or ""

    def theme_scss(self):
        return theme_scss(self.story)

    def page_public(self, key):
        """Whether a page this story builds is public. The one-story layouts link only to their public pages from the menu."""
        return True

    def us_name(self, stage):
        return self.story.update_set_name(stage=stage)

    def dep(self, table, q, what):
        """A record an earlier stage created, found by name. In dry-run a missing one becomes a placeholder."""
        rec = self.snow.one(table, q)
        if rec:
            return rec["sys_id"]
        if self.snow.dry_run:
            return "DRYRUN-%s" % what.replace(" ", "-")
        raise Stop("%s not found (%s). Run the earlier stage first." % (what, q))


# ----------------------------------------------------------------- theme scss --
def theme_var_count(story):
    return THEME_VARS + (1 if validate.layout(story.params) == "sp_skeleton" else 0)


def theme_scss(story):
    """The theme variables for this story's palette: plain hex, derived shades computed, nothing copied from Coral.
    67 from the template; the sp_skeleton layout adds $sp-tagline-color (the hero search title), as /sp sets it."""
    p = story.params
    return render_theme(p["branding"]["palette"], p["branding"]["home_backgrounds"], validate.layout(p) == "sp_skeleton")


def render_theme(pal, bands, tagline=False):
    """The theme variables for a palette and the band colours it will sit on (the bands set the computed input border).
    tagline adds $sp-tagline-color (the hero search title): a hex string sets it (1.3.0, theme.tagline_colour), True means text."""
    d = colour.derive(pal, bands)
    tokens = dict(d)
    tokens.update({"primary": pal["primary"], "secondary": pal["secondary"], "tertiary": pal["tertiary"],
                   "accent": pal["accent_on_dark"], "navbar": pal["navbar_bg"], "navbar_text": pal["navbar_text"],
                   "page": pal["page_bg"], "surface": pal["surface"], "text": pal["text"], "muted": pal["text_muted"],
                   "success": pal["success"], "warning": pal["warning_text"], "critical": pal["critical"]})
    tokens["text_rgb"] = "%d, %d, %d" % colour.hx(pal["text"])
    tokens["accent_rgb"] = "%d, %d, %d" % colour.hx(pal["accent_on_dark"])
    tpl = (HERE / "templates" / "theme_variables.scss.tpl").read_text(encoding="utf-8")
    out = re.sub(r"\{\{(\w+)\}\}", lambda m: tokens[m.group(1)], tpl)
    if tagline:
        out = out.rstrip("\n") + "\n$sp-tagline-color: %s;\n" % (tagline if isinstance(tagline, str) else pal["text"])
    names = re.findall(r"^\$([a-z0-9-]+):", out, re.M)
    want = THEME_VARS + (1 if tagline else 0)
    if len(names) != want or len(set(names)) != want:
        raise Stop("theme should define %d distinct variables, found %d" % (want, len(names)))
    return out


def scss_header(story):
    return "// EPIC %d STORY %s - theme variables for the %s (generated by tools/run_story.py plan)" % (
        story.epic, story.number, story.params["portal"]["title"])


def scss_vars(text):
    return set(re.findall(r"^\$([A-Za-z0-9_-]+):", text, re.M))


# ------------------------------------------------------------------ discovery --
def discover(ctx):
    """Phase 1, read only. Returns (lines for the Grounding Report, snapshot dict)."""
    s, p, sfx = ctx.snow, ctx.p, ctx.sfx
    out = []
    add = out.append
    add("##### 1. PREFLIGHT AND NAME CHECKS #####")
    add(s.auth_test().strip())
    cur = s.us_current()
    add("pinned update set: %s (will not be reused)" % (cur or {}).get("name"))

    def free(label, table, q):
        n = len(s.query(table, q, 3))
        add("%-44s %s" % (label + ":", "free" if n == 0 else "EXISTS (%d)" % n))
        return n
    clash = 0
    clash += free("portal url_suffix=%s" % sfx, "sp_portal", "url_suffix=" + sfx)
    clash += free("portal title", "sp_portal", "title=" + p["portal"]["title"])
    clash += free("theme '%s'" % p["theme"]["name"], "sp_theme", "name=" + p["theme"]["name"])
    for pid in ctx.page_ids.values():
        clash += free("page " + pid, "sp_page", "id=" + pid)
    clash += free("menu '%s'" % p["portal"]["main_menu"], "sp_instance_menu", "title=" + p["portal"]["main_menu"])
    clash += free("catalog '%s'" % ctx.cat_name, "sc_catalog", "title=" + ctx.cat_name)
    for name, _ in ctx.images:
        clash += free("image " + name, "db_image", "name=" + name)
    for c in p["catalog"]["categories"]:
        rows = s.query("sc_category", "title=" + c, 20)
        add("category '%s' in other catalogs: %d (same name elsewhere is expected; every check is per catalog)" % (c, len(rows)))
    for it in p["catalog"]["items"]:
        rows = s.query("sc_cat_item", "name=" + it["name"], 20)
        add("item '%s' in other catalogs: %d" % (it["name"], len(rows)))
    for _, f in ctx.images:
        add("local image file %s: %s" % (f, "present" if (ctx.root / f).exists() else "MISSING (draw it before stage C)"))

    add("")
    add("##### 2. STOCK PAGES AND WIDGETS #####")
    for pid in {p["portal"]["kb_home_page"], p["portal"]["login_page"], p["portal"]["notfound_page"],
                p["portal"]["catalog_home_page"], p["portal"]["catalog_category_home_page"]} - {"", None}:
        pg = s.one("sp_page", "id=" + pid)
        add("stock page %-12s %s" % (pid, ("%s public=%s roles=%s" % (pg["sys_id"], pg["public"], pg["roles"])) if pg else "NOT FOUND"))
    for label, q in (("HTML", "name=HTML^sys_scope=global"), ("Icon Link", "name=Icon Link^sys_scope=global"),
                     ("Simple List", "id=widget-simple-list"), ("Header Menu", "name=Header Menu")):
        w = s.query("sp_widget", q, 1)
        add("widget %-12s %s" % (label, ("%s public=%s" % (w[0]["sys_id"], w[0]["public"])) if w else "NOT FOUND"))
    hdr = s.query("sp_header_footer", "name=" + p["theme"]["header"], 3)
    add("header '%s': %s" % (p["theme"]["header"], "found" if len(hdr) == 1 else "NOT FOUND or ambiguous (%d)" % len(hdr)))
    skel = _discover_skeleton(ctx, add) if ctx.skeleton else 0

    add("")
    add("##### 3. REFERENCE THEME AND INCLUDES #####")
    ref = s.one("sp_theme", "name=" + p["theme"]["reference_theme"])
    if not ref:
        add("reference theme '%s' NOT FOUND" % p["theme"]["reference_theme"])
    else:
        css, js = _includes(s, ref["sys_id"])
        add("reference theme %s: %d css include(s), %d js include(s)" % (ref["name"], len(css), len(js)))
        needed = _include_vars(s, css)
        have = scss_vars(theme_scss(ctx.story))
        add("variables the stock includes reference: %d; defined by the generated theme: %d; missing: %s" % (
            len(needed), len(needed & have), sorted(needed - have) or "none"))
        if js:
            add("NOTE: the reference theme has JS includes; the tools do not copy those (STOP)")

    add("")
    add("##### 4. TYPE CODES AND ALLOWLIST #####")
    add("Multi Line Text type code: %s" % _type_code(s, "Multi Line Text"))
    allow = set((ctx.root / ".snow" / "allowlist.txt").read_text(encoding="utf-8").split())
    tables = "sp_portal sp_theme sp_page sp_container sp_row sp_column sp_instance sp_instance_link sp_instance_vlist sp_instance_menu sp_rectangle_menu_item m2m_sp_theme_css_include sc_catalog sc_category sc_cat_item item_option_new question_choice db_image".split()
    if ctx.skeleton:
        tables += ["sp_instance_ais", "m2m_sp_portal_search_source"]
    add("allowlist: %s" % ("all %d tables covered" % len(tables) if set(tables) <= allow else "MISSING " + str(sorted(set(tables) - allow))))
    add("logo and icon: parameters %s" % ("empty, nothing to apply" if not (p["portal"]["logo"].get("file") or p["portal"]["icon"].get("file")) else "NOT empty: BLOCKED"))

    snap = {"taken": datetime.datetime.now().isoformat(timespec="seconds"),
            "portals": _snap(s, "sp_portal"), "themes": _snap(s, "sp_theme"), "catalogs": _snap(s, "sc_catalog")}
    if ctx.skeleton:
        snap["skeleton"] = skeleton_snapshot(s, p["skeleton"]["source_portal"])
    add("")
    add("##### 5. BASELINE SNAPSHOT #####")
    add("portals=%d themes=%d catalogs=%d%s (saved to .snow/runs)" % (len(snap["portals"]), len(snap["themes"]), len(snap["catalogs"]),
        (" skeleton records=%d" % len(snap["skeleton"])) if ctx.skeleton else ""))
    add("")
    res = []
    if clash:
        res.append("name clashes found: %d" % clash)
    if skel:
        res.append("skeleton problems: %d (STOP)" % skel)
    add("RESULT: %s" % ("; ".join(res) if res else "all new names are free" + ("; skeleton ready to mirror" if ctx.skeleton else "")))
    return out, snap


def _snap(s, table):
    return [{"sys_id": r["sys_id"], "sys_updated_on": r["sys_updated_on"], "sys_mod_count": r["sys_mod_count"]} for r in s.query(table, "", 500)]


def _includes(s, theme_id):
    css = [r["sp_css_include"] for r in s.query("m2m_sp_theme_css_include", "sp_theme=" + theme_id, 50)]
    js = [r["sp_js_include"] for r in s.query("m2m_sp_theme_js_include", "sp_theme=" + theme_id, 50)]
    return css, js


def _include_vars(s, css_include_ids):
    text = ""
    for cid in css_include_ids:
        inc = s.get("sp_css_include", cid)
        sp_css = inc.get("sp_css")
        if sp_css:
            text += (s.get("sp_css", sp_css).get("css") or "") + "\n"
    return {v[1:] for v in re.findall(r"\$[a-zA-Z0-9_-]+", text)}


def _type_code(s, label):
    rows = s.query("sys_choice", "name=question^element=type^inactive=false^label=" + label, 3)
    if len(rows) != 1:
        raise Stop("cannot find exactly one question type labelled '%s'" % label)
    return rows[0]["value"]


# ------------------------------------------------------------- sp skeleton --
def _order_key(rec, name=""):
    try:
        return (int(float(rec.get("order") or 0)), name)
    except ValueError:
        return (0, name)


def skeleton_source(s, sfx):
    """Read the source portal (read only): its home page tree in display order, its menu items and its search sources."""
    pr = s.one("sp_portal", "url_suffix=" + sfx)
    if not pr:
        raise Stop("skeleton source portal /%s not found" % sfx)
    home = s.get("sp_page", pr["homepage"])
    names = {}

    def wname(wid):
        if not wid:
            return "(no widget)"
        if wid not in names:
            names[wid] = (s.get("sp_widget", wid) or {}).get("name")
        return names[wid]
    tree, records = [], [("sp_portal", pr), ("sp_page", home)]
    for c in sorted(s.query("sp_container", "sp_page=" + home["sys_id"], 50), key=_order_key):
        records.append(("sp_container", c))
        rows = []
        for r in sorted(s.query("sp_row", "sp_container=" + c["sys_id"], 50), key=_order_key):
            records.append(("sp_row", r))
            cols = []
            for k in sorted(s.query("sp_column", "sp_row=" + r["sys_id"], 50), key=_order_key):
                records.append(("sp_column", k))
                inst = s.query("sp_instance", "sp_column=" + k["sys_id"], 50)
                for i in inst:
                    i["_widget"] = wname(i["sp_widget"])
                    records.append(("sp_instance", i))
                cols.append(sorted(inst, key=lambda i: _order_key(i, i["_widget"])))
            rows.append(cols)
        tree.append(rows)
    menu = s.get("sp_instance_menu", pr["sp_rectangle_menu"]) if pr["sp_rectangle_menu"] else None
    items = s.query("sp_rectangle_menu_item", "sp_rectangle_menu=" + pr["sp_rectangle_menu"], 50) if menu else []
    records += [("sp_instance_menu", menu)] if menu else []
    records += [("sp_rectangle_menu_item", i) for i in items]
    search = s.query("m2m_sp_portal_search_source", "sp_portal=" + pr["sys_id"], 50)
    records += [("m2m_sp_portal_search_source", x) for x in search]
    src_names = {x["sp_search_source"]: (s.get("sp_search_source", x["sp_search_source"]) or {}).get("name") for x in search}
    return {"portal": pr, "home": home, "tree": tree, "menu": menu, "menu_items": items, "search": search,
            "search_names": src_names, "records": records}


def fingerprint(src):
    return [[[[(i["_widget"], i["title"]) for i in col] for col in row] for row in cont] for cont in src["tree"]]


def menu_fingerprint(src):
    return sorted((i["order"], i["label"]) for i in src["menu_items"])


def search_fingerprint(src):
    return sorted(((src["search_names"].get(x["sp_search_source"]), x["order"]) for x in src["search"]), key=lambda t: int(t[1] or 0))


def skeleton_snapshot(s, sfx):
    """sys_updated_on and sys_mod_count of every source record a skeleton story reads, to prove later that none changed."""
    return [{"table": t, "sys_id": r["sys_id"], "sys_updated_on": r["sys_updated_on"], "sys_mod_count": r["sys_mod_count"]}
            for t, r in skeleton_source(s, sfx)["records"]]


def skeleton_instance(src, widget_name, title):
    for cont in src["tree"]:
        for row in cont:
            for col in row:
                for i in col:
                    if i["_widget"] == widget_name and i["title"] == title:
                        return i
    raise Stop("the source portal has no '%s' instance titled '%s'" % (widget_name, title))


def mirror(s, inst, **overrides):
    """A create payload that copies a source instance's own settings (its class table, read in full), never its place or
    identity: system fields, the column, the order and the instance id are left out, and empty values are not copied."""
    full = s.get(inst["sys_class_name"], inst["sys_id"]) or {}
    d = {k: v for k, v in full.items() if v not in ("", None) and not k.startswith("sys_") and k not in ("sp_column", "order", "id")}
    d.update(overrides)
    # an option can live both in a column and inside widget_parameters; an override must change both copies
    if d.get("widget_parameters") and "widget_parameters" not in overrides:
        try:
            wp = json.loads(d["widget_parameters"])
        except ValueError:
            raise Stop("instance %s has widget_parameters that are not JSON" % inst["sys_id"])
        hit = [k for k in overrides if k in wp]
        for k in hit:
            wp[k] = {"value": overrides[k], "displayValue": overrides[k]}
        if hit:
            d["widget_parameters"] = json.dumps(wp)
    return inst["sys_class_name"], d


def _discover_skeleton(ctx, add):
    s, p = ctx.snow, ctx.p
    sfx = p["skeleton"]["source_portal"]
    add("")
    add("##### 2b. SKELETON SOURCE /%s (read only) #####" % sfx)
    problems = 0
    src = skeleton_source(s, sfx)
    got = fingerprint(src)
    same = got == SKELETON_FINGERPRINT
    add("home page %s public=%s: tree %s" % (src["home"]["id"], src["home"]["public"], "matches the recorded skeleton" if same else "CHANGED (STOP)"))
    if not same:
        problems += 1
        add("  recorded: %s" % SKELETON_FINGERPRINT)
        add("  live:     %s" % got)
    for c, cont in enumerate(src["tree"], 1):
        add("  container %d: %s" % (c, " | ".join(", ".join("%s%s" % (i["_widget"], (" '%s'" % i["title"]) if i["title"] else "") for i in col) or "-" for row in cont for col in row)))
    mf = menu_fingerprint(src)
    add("menu: %s" % ("matches (%s)" % ", ".join(l for _, l in mf) if mf == SKELETON_MENU else "CHANGED (STOP): %s" % mf))
    problems += mf != SKELETON_MENU
    sf = search_fingerprint(src)
    add("search sources: %s" % ("matches (%s)" % ", ".join("%s %s" % t for t in sf) if sf == SKELETON_SEARCH else "CHANGED (STOP): %s" % sf))
    problems += sf != SKELETON_SEARCH
    wanted = [("Homepage Search", "name=Homepage Search^sys_scope=global", "Homepage Search", "How can we help?"),
              ("Icon Link", "name=Icon Link^sys_scope=global", "Icon Link", "Request Something")]
    wanted += [(n, validate.SKELETON_WIDGETS[n]) + SKELETON_SOURCE[n] for c in p["content"]["widget_columns"] for n in c]
    for label, q, wn, title in wanted:
        rows = s.query("sp_widget", q, 3)
        try:
            srcw = skeleton_instance(src, wn, title)["sp_widget"]
        except Stop:
            srcw = None
        ok = len(rows) == 1 and rows[0]["sys_id"] == srcw
        problems += not ok
        add("widget %-30s %s" % (label, ("%s public=%s roles=%s, same as on /%s" % (rows[0]["sys_id"], rows[0]["public"], rows[0]["roles"] or "-", sfx))
                                  if ok else "NOT FOUND, ambiguous, or not the widget /%s uses (STOP)" % sfx))
    for label, kind, target in (validate.parse_menu_item(i) for i in p["content"]["menu_items"]):
        if target and target.startswith("stock:"):
            pg = s.one("sp_page", "id=" + target[6:])
            problems += not pg
            add("menu '%s' -> stock page %s: %s" % (label, target[6:], ("%s public=%s roles=%s" % (pg["sys_id"], pg["public"], pg["roles"])) if pg else "NOT FOUND"))
    app = p["portal"].get("search_application")
    if app:
        a = s.query("sys_search_context_config", "name=" + app, 3)
        same = len(a) == 1 and a[0]["sys_id"] == src["portal"]["search_application"]
        problems += not same
        add("search application '%s': %s" % (app, ("%s, same as on /%s" % (a[0]["sys_id"], sfx)) if same else "NOT FOUND or not the one /%s uses" % sfx))
    for n in p["portal"].get("search_sources") or []:
        x = s.query("sp_search_source", "name=" + n, 3)
        problems += len(x) != 1
        add("search source '%s': %s" % (n, x[0]["sys_id"] if len(x) == 1 else "NOT FOUND or ambiguous"))
    add("widget stylesheets: $sp-tagline-color is set by the theme (text colour); the other variables the skeleton widgets use "
        "keep their platform defaults, as on /%s" % sfx)
    add("skeleton: %s" % ("ready to mirror" if not problems else "%d problem(s): STOP" % problems))
    return problems


# ---------------------------------------------------------------------- stages --
def _begin(ctx, stage):
    ctx.snow.log("--- stage %s: update set %s" % (stage, ctx.us_name(stage)))
    return ctx.snow.us_create(ctx.us_name(stage))


def stage_theme(ctx):
    s, p = ctx.snow, ctx.p
    if s.one("sp_theme", "name=" + p["theme"]["name"]):
        raise Stop("theme '%s' already exists" % p["theme"]["name"])
    hdr = s.one("sp_header_footer", "name=" + p["theme"]["header"])
    ref = s.one("sp_theme", "name=" + p["theme"]["reference_theme"])
    if not hdr or not ref:
        raise Stop("header '%s' or reference theme '%s' not found" % (p["theme"]["header"], p["theme"]["reference_theme"]))
    css, js = _includes(s, ref["sys_id"])
    if js:
        raise Stop("reference theme has JS includes; the tools only copy CSS includes")
    scss = ctx.theme_scss()
    missing = _include_vars(s, css) - scss_vars(scss)
    if missing:
        raise Stop("the stock includes reference variables the generated theme does not define: %s" % sorted(missing))
    _begin(ctx, "theme")
    theme = s.create("sp_theme", {"name": p["theme"]["name"], "header": hdr["sys_id"],
                                  "navbar_fixed": str(bool(p["theme"].get("navbar_fixed", True))).lower(),
                                  "css_variables": scss})
    ids = {"theme": theme["sys_id"], "includes": []}
    for inc in css:
        ids["includes"].append(s.create("m2m_sp_theme_css_include", {"sp_theme": theme["sys_id"], "sp_css_include": inc})["sys_id"])
    return ids


def stage_catalog(ctx):
    s, p = ctx.snow, ctx.p
    if s.one("sc_catalog", "title=" + ctx.cat_name):
        raise Stop("catalog '%s' already exists" % ctx.cat_name)
    code = _type_code(s, "Multi Line Text")
    _begin(ctx, "catalog")
    cat = s.create("sc_catalog", {"title": ctx.cat_name, "active": "true"})["sys_id"]
    ids = {"catalog": cat, "categories": {}, "items": {}}
    for i, c in enumerate(p["catalog"]["categories"], 1):
        ids["categories"][c] = s.create("sc_category", {"title": c, "sc_catalog": cat, "order": str(i * 100), "active": "true",
                                                         "homepage_renderer": "Default"})["sys_id"]
    for it in p["catalog"]["items"]:
        iid = s.create("sc_cat_item", {"name": it["name"], "short_description": it["short_description"],
                                       "category": ids["categories"][it["category"]], "sc_catalogs": cat, "active": "true",
                                       "description": "<p>%s</p>" % ctx.notice})["sys_id"]
        s.create("item_option_new", {"cat_item": iid, "name": "your_message", "question_text": "Your message", "type": code,
                                     "mandatory": "true", "order": "100", "help_text": ctx.notice, "show_help": "true"})
        ids["items"][it["name"]] = iid
    return ids


class _Pages:
    """Helpers that write the page tree. Each checks what it is given so a typo stops before it writes."""

    def __init__(self, ctx, widgets):
        self.s, self.w = ctx.snow, widgets

    def page(self, pid, title, public=True):
        return self.s.create("sp_page", {"id": pid, "title": title, "public": str(public).lower(), "roles": "", "draft": "false"})["sys_id"]

    def cont(self, page, order, width, bg="", cls=""):
        d = {"sp_page": page, "order": str(order), "width": width}
        if bg:
            d["background_color"] = bg
        if cls:
            d["class_name"] = cls
        return self.s.create("sp_container", d)["sys_id"]

    def row(self, cont, order=1):
        return self.s.create("sp_row", {"sp_container": cont, "order": str(order)})["sys_id"]

    def col(self, row, size, order=1, size_sm="12"):
        return self.s.create("sp_column", {"sp_row": row, "order": str(order), "size": str(size), "size_sm": str(size_sm)})["sys_id"]

    def mirrored(self, col, order, table, payload):
        return self.s.create(table, dict(payload, sp_column=col, order=str(order), active="true"))["sys_id"]

    def html(self, col, title, html):
        return self.s.create("sp_instance", {"sp_column": col, "sp_widget": self.w["html"], "order": "1", "active": "true", "title": title,
                                             "widget_parameters": json.dumps({"html": {"value": html, "displayValue": html}})})["sys_id"]

    def link(self, col, title, page, glyph, roles):
        return self.s.create("sp_instance_link", {"sp_column": col, "sp_widget": self.w["link"], "order": "1", "active": "true", "title": title,
                                                  "type": "page", "sp_page": page, "glyph": glyph, "roles": roles,
                                                  "widget_parameters": json.dumps({"link_template": {"value": "Top Icon", "displayValue": "Top Icon"}})})["sys_id"]

    def vlist(self, col):
        f = "active=true^requested_for=javascript:gs.getUserID()"
        return self.s.create("sp_instance_vlist", {"sp_column": col, "sp_widget": self.w["list"], "order": "1", "active": "true",
                                                   "title": "My open requests", "roles": SECURITY,
                                                   "widget_parameters": json.dumps({
                                                       "table": {"value": "sc_req_item", "displayValue": "Requested Item"},
                                                       "filter": {"value": f, "displayValue": f},
                                                       "secondary_fields": {"value": "number,sys_updated_on", "displayValue": "number,sys_updated_on"},
                                                       "rounded_images": {"value": True, "displayValue": True}})})["sys_id"]


def _widgets(s, check_public=True):
    found = {}
    for key, q in (("html", "name=HTML^sys_scope=global"), ("link", "name=Icon Link^sys_scope=global"), ("list", "id=widget-simple-list")):
        rows = s.query("sp_widget", q, 2)
        if len(rows) != 1:
            raise Stop("widget lookup '%s' found %d records" % (q, len(rows)))
        if check_public and rows[0]["public"] != "true":
            raise Stop("widget '%s' is not public, so it cannot sit on a public page" % rows[0]["name"])
        found[key] = rows[0]["sys_id"]
    return found


def stage_pages(ctx):
    s, p = ctx.snow, ctx.p
    widgets = _widgets(s)
    cat_home = s.one("sp_page", "id=" + p["portal"]["catalog_home_page"])
    if not cat_home:
        raise Stop("stock catalog home page '%s' not found" % p["portal"]["catalog_home_page"])
    for pid in ctx.page_ids.values():
        if s.one("sp_page", "id=" + pid):
            raise Stop("page %s already exists" % pid)
    for name, f in ctx.images:
        if s.one("db_image", "name=" + name):
            raise Stop("image %s already exists" % name)
        if not (ctx.root / f).exists():
            raise Stop("local image file missing: %s (draw it first, 480x320 SVG in the palette)" % f)
    if ctx.skeleton:
        return _pages_skeleton(ctx, widgets, cat_home)
    _begin(ctx, "pages")
    ids = {"images": {}, "pages": {}}
    for name, f in ctx.images:
        ids["images"][name] = s.image_upload(ctx.root / f, name)
    w = _Pages(ctx, widgets)
    pal, bands, content = ctx.pal, ctx.bands, p["content"]
    home = ids["pages"]["home"] = w.page(ctx.page_ids["home"], "Home")
    help_ = ids["pages"]["help"] = w.page(ctx.page_ids["help"], "Get help")
    acc = ids["pages"]["accessibility_statement"] = w.page(ctx.page_ids["accessibility_statement"], "Accessibility statement")
    sec = content["security_text"]
    # home: one container per band, in content.home_sections order
    c = w.cont(home, 1, "container-fluid", bands["security_notice"])
    k = w.col(w.row(c), 12)
    w.html(k, "", '<div style="color:%s"><p><strong>%s</strong></p><h1>%s</h1></div>' % (pal["navbar_text"], sec, p["portal"]["title"]))
    c = w.cont(home, 2, "container-fluid", bands["quick_links"])
    r = w.row(c)
    k1, k2 = w.col(r, 6, 1), w.col(r, 6, 2)
    c = w.cont(home, 3, "container-fluid", bands["catalog_entry"])
    w.link(w.col(w.row(c), 12), "Request a service", cat_home["sys_id"], "briefcase", SECURITY)
    c = w.cont(home, 4, "container-fluid", bands["highlights"])
    r = w.row(c)
    heads = content.get("highlight_headings") or ["[CUSTOMER TO SUPPLY: heading]"] * 3
    for i, ((name, _), cap, head) in enumerate(zip(ctx.images, content["highlights_captions"], heads), 1):
        w.html(w.col(r, 4, i), "", '<img src="/%s" alt="" style="max-width:100%%;height:auto;border-radius:8px"><h2>%s</h2><p>%s</p>' % (name, head, cap))
    c = w.cont(home, 5, "container-fluid", bands["announcements"])
    w.html(w.col(w.row(c), 12), "Announcements", "<p>[CUSTOMER TO SUPPLY: current announcements]</p>")
    c = w.cont(home, 6, "container-fluid", bands["my_requests"])
    w.vlist(w.col(w.row(c), 12))
    _help_and_statement(w, help_, acc, sec)
    # quick links need the page ids
    w.link(k1, "Get help", help_, "child", "")
    w.link(k2, "Accessibility statement", acc, "book", "")
    return ids


def _help_and_statement(w, help_, acc, sec):
    c = w.cont(help_, 1, "container")
    w.html(w.col(w.row(c, 1), 12), "", "<p><strong>%s</strong></p><h1>Get help</h1>" % sec)
    w.html(w.col(w.row(c, 2), 12), "", "<p>[CUSTOMER TO SUPPLY: contact details, opening hours and how to get help]</p>")
    c = w.cont(acc, 1, "container")
    w.html(w.col(w.row(c), 12), "", "<h1>Accessibility statement</h1><p>[CUSTOMER TO SUPPLY: the accessibility statement]</p>")


def skeleton_counts(p):
    """(containers, rows, columns, instances) on the sp_skeleton home page, and the records the pages stage writes."""
    nw = sum(len(c) for c in p["content"]["widget_columns"])
    home = (5, 5, 1 + 1 + 3 + 3 + 3, 1 + 1 + 3 + nw + 3)
    nimg = len(p["branding"]["illustrations"]["items"])
    return home, nimg + 3 + sum(home) + 7 + 4


def _pages_skeleton(ctx, widgets, cat_home):
    """The home page mirrors the source portal: security notice, hero search, three quick links, the widget row, highlights."""
    s, p = ctx.snow, ctx.p
    src = skeleton_source(s, p["skeleton"]["source_portal"])
    if fingerprint(src) != SKELETON_FINGERPRINT:
        raise Stop("the source portal's home page no longer matches the recorded skeleton; run discover")
    kb = s.one("sp_page", "id=" + p["portal"]["kb_home_page"])
    cat_cat = s.one("sp_page", "id=" + p["portal"]["catalog_category_home_page"])
    if not kb or not cat_cat:
        raise Stop("KB home page or catalog category home page not found")
    # every source instance and payload is read before the first write
    hero = mirror(s, skeleton_instance(src, "Homepage Search", "How can we help?"), title=p["content"]["hero_tagline"])
    tiles = [mirror(s, skeleton_instance(src, "Icon Link", t)) for t in QUICK_LINK_SOURCE]
    row = []
    for col in p["content"]["widget_columns"]:
        out = []
        for n in col:
            over = dict(MY_REQUESTS) if n == "Simple List: My open requests" else {}
            out.append(mirror(s, skeleton_instance(src, *SKELETON_SOURCE[n]), **over))
        row.append(out)
    _begin(ctx, "pages")
    ids = {"images": {}, "pages": {}}
    for name, f in ctx.images:
        ids["images"][name] = s.image_upload(ctx.root / f, name)
    w = _Pages(ctx, widgets)
    pal, bands, content = ctx.pal, ctx.bands, p["content"]
    signed_in = p["skeleton"].get("home_page_signed_in_only", True)
    home = ids["pages"]["home"] = w.page(ctx.page_ids["home"], "Home", public=not signed_in)
    help_ = ids["pages"]["help"] = w.page(ctx.page_ids["help"], "Get help")
    acc = ids["pages"]["accessibility_statement"] = w.page(ctx.page_ids["accessibility_statement"], "Accessibility statement")
    sec = content["security_text"]
    # 1 security notice
    c = w.cont(home, 1, "container-fluid", bands["security_notice"])
    w.html(w.col(w.row(c), 12), "", '<div style="color:%s"><p><strong>%s</strong></p><h1>%s</h1></div>' % (pal["navbar_text"], sec, p["portal"]["title"]))
    # 2 hero search, as on the source portal
    c = w.cont(home, 2, "container-fluid", bands["hero"])
    w.mirrored(w.col(w.row(c), "", size_sm="12"), 0, *hero)
    # 3 quick links: the source tiles' settings, this story's titles, glyphs, descriptions, templates and targets
    c = w.cont(home, 3, "container-fluid", bands["quick_links"], "homepage-quicklinks")
    r = w.row(c)
    target = {"catalog category home page": cat_cat["sys_id"], "kb home page": kb["sys_id"], "help": help_}
    for i, (q, (table, base)) in enumerate(zip(content["quick_links"], tiles), 1):
        params = {"link_template": {"value": "Circle Icon", "displayValue": "Circle Icon"}}
        if q["template"] == "Color Box":
            params["template"] = {"value": "Color Box", "displayValue": "Color Box"}
        w.mirrored(w.col(r, 4, i, size_sm="6"), 0, table, dict(base, title=q["title"], glyph=q["glyph"], short_description=q["description"],
                                                                type="page", sp_page=target[q["target"]], widget_parameters=json.dumps(params)))
    # 4 widget row: the source portal's widgets and options, in the story's column order
    c = w.cont(home, 4, "container-fluid", bands["widgets"], "padding-top-lg")
    r = w.row(c)
    for i, col in enumerate(row, 1):
        k = w.col(r, "", i, size_sm="4")
        for j, (table, payload) in enumerate(col):
            w.mirrored(k, j, table, payload)
    # 5 highlights
    c = w.cont(home, 5, "container-fluid", bands["highlights"])
    r = w.row(c)
    heads = content.get("highlight_headings") or ["[CUSTOMER TO SUPPLY: heading]"] * 3
    for i, ((name, _), cap, head) in enumerate(zip(ctx.images, content["highlights_captions"], heads), 1):
        w.html(w.col(r, 4, i), "", '<img src="/%s" alt="" style="max-width:100%%;height:auto;border-radius:8px"><h2>%s</h2><p>%s</p>' % (name, head, cap))
    _help_and_statement(w, help_, acc, sec)
    return ids


def stage_menu(ctx):
    s, p = ctx.snow, ctx.p
    wid = s.one("sp_widget", "name=Header Menu")
    if not wid:
        raise Stop("stock Header Menu widget not found")
    if s.one("sp_instance_menu", "title=" + p["portal"]["main_menu"]):
        raise Stop("menu '%s' already exists" % p["portal"]["main_menu"])
    pages = {k: ctx.dep("sp_page", "id=" + v, "page " + v) for k, v in ctx.page_ids.items()}
    items = [validate.parse_menu_item(i) for i in ctx.menu_items]
    rows = [menu_item_row(ctx, label, kind, target, pages) for label, kind, target in items]  # every lookup before the first write
    _begin(ctx, "menu")
    menu = s.create("sp_instance_menu", {"title": p["portal"]["main_menu"], "sp_widget": wid["sys_id"]})["sys_id"]
    for order, d in enumerate(rows, 1):
        s.create("sp_rectangle_menu_item", dict(d, sp_rectangle_menu=menu, order=str(order * 100), active="true"))
    return {"menu": menu}


def menu_item_row(ctx, label, kind, target, pages):
    """The fields of one menu item. Public pages of the story get no condition; the catalog, the KB, stock pages and the
    story's signed-in pages are shown only to people who can see them, with the same GlideSPScriptable.canSeePage
    condition the out-of-box menu uses."""
    s = ctx.snow
    d = {"label": label, "type": kind}
    if kind == "sc":
        d["condition"] = 'GlideSPScriptable.canSeePage("%s")' % ctx.cat_home_id
    elif kind == "kb":
        kb = s.one("sp_page", "id=" + ctx.kb_home_id)
        if not kb:
            raise Stop("KB home page '%s' not found" % ctx.kb_home_id)
        d.update(sp_page=kb["sys_id"], condition='GlideSPScriptable.canSeePage("%s")' % ctx.kb_home_id)
    elif target.startswith("stock:"):
        pg = s.one("sp_page", "id=" + target[6:])
        if not pg:
            raise Stop("stock page '%s' not found" % target[6:])
        d.update(sp_page=pg["sys_id"], condition='GlideSPScriptable.canSeePage("%s")' % target[6:])
    else:
        d["sp_page"] = pages[target]
        if not ctx.page_public(target):
            d["condition"] = 'GlideSPScriptable.canSeePage("%s")' % ctx.page_ids[target]
    return d


def stage_portal(ctx):
    s, p = ctx.snow, ctx.p
    if s.one("sp_portal", "url_suffix=" + ctx.sfx):
        raise Stop("a portal with url_suffix %s already exists" % ctx.sfx)
    stock = {k: s.one("sp_page", "id=" + p["portal"][k]) for k in ("login_page", "notfound_page", "catalog_home_page", "catalog_category_home_page")}
    kb = s.one("sp_page", "id=" + p["portal"]["kb_home_page"]) if p["portal"].get("kb_home_page") else None
    if any(v is None for v in stock.values()):
        raise Stop("a stock page named in the portal parameters was not found")
    theme = ctx.dep("sp_theme", "name=" + p["theme"]["name"], "theme")
    menu = ctx.dep("sp_instance_menu", "title=" + p["portal"]["main_menu"], "menu")
    cat = ctx.dep("sc_catalog", "title=" + ctx.cat_name, "catalog")
    home = ctx.dep("sp_page", "id=" + ctx.page_ids["home"], "home page")
    app, sources = search_settings(ctx)
    _begin(ctx, "portal")
    d = {"title": p["portal"]["title"], "url_suffix": ctx.sfx, "theme": theme, "homepage": home, "sp_rectangle_menu": menu,
         "login_page": stock["login_page"]["sys_id"], "notfound_page": stock["notfound_page"]["sys_id"], "sc_catalog": cat,
         "sc_catalog_page": stock["catalog_home_page"]["sys_id"], "sc_category_page": stock["catalog_category_home_page"]["sys_id"],
         "hide_portal_name": str(bool(p["portal"].get("hide_portal_name", False))).lower(), "rtl_enabled": "false"}
    if kb:
        d["kb_knowledge_page"] = kb["sys_id"]
    if app:
        d["search_application"] = app
    ids = {"portal": s.create("sp_portal", d)["sys_id"], "search_sources": {}}
    for name, (src, order) in sources.items():
        ids["search_sources"][name] = s.create("m2m_sp_portal_search_source", {"sp_portal": ids["portal"], "sp_search_source": src, "order": order})["sys_id"]
    return ids


def search_settings(ctx):
    """(search application sys_id or '', {source name: (sys_id, order)}). The order is the one the skeleton portal uses."""
    s, p = ctx.snow, ctx.p
    name = p["portal"].get("search_application")
    app = ""
    if name:
        app = (s.one("sys_search_context_config", "name=" + name) or {}).get("sys_id")
        if not app:
            raise Stop("search application '%s' not found" % name)
    src_order = {}
    if ctx.skeleton:
        src = skeleton_source(s, p["skeleton"]["source_portal"])
        src_order = {src["search_names"].get(x["sp_search_source"]): x["order"] for x in src["search"]}
    out = {}
    for i, n in enumerate(p["portal"].get("search_sources") or [], 1):
        rec = s.one("sp_search_source", "name=" + n)
        if not rec:
            raise Stop("search source '%s' not found" % n)
        out[n] = (rec["sys_id"], src_order.get(n) or str(i * 100))
    return app, out


BUILDERS = {"theme": stage_theme, "catalog": stage_catalog, "pages": stage_pages, "menu": stage_menu, "portal": stage_portal}
