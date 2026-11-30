"""Pages story (framework 1.2.0; 1.3.0 adds configured widget-row entries, column sizes and custom widgets): an
industry page set built on its own, before any portal shows it.

Each page is a list of sections from a fixed library (validate.PAGE_SECTION_TYPES); each section is one full-width
container in its band colour. Widgets are looked up by name or id; settings of widgets /sp also uses are copied from
the /sp instance (portal.mirror), never guessed. One update set for the whole set. Everything is read before the first
write, so a stopped build has written nothing, or resumes from what verify shows.
"""
import datetime
import json
import time
import xml.dom.minidom
from pathlib import Path

import yaml

from . import portal, story as story_mod, validate, widgets as custom_mod
from .common import Check, Stop

SOURCE_PORTAL = "sp"  # where copied widget settings come from; discovery compares it with portal.SKELETON_FINGERPRINT
BASE_WIDGETS = {"HTML": "name=HTML^sys_scope=global", "Icon Link": "name=Icon Link^sys_scope=global",
                "Homepage Search": "name=Homepage Search^sys_scope=global"}
TABLES = "sp_page sp_container sp_row sp_column sp_instance sp_instance_ais sp_instance_link sp_instance_vlist db_image".split()


class Ctx:
    def __init__(self, story, snow, root):
        self.story, self.snow, self.root = story, snow, Path(root)
        p = self.p = story.params
        self.prefix = p["page_set"]["prefix"]
        self.roles = p["page_set"]["default_roles"]
        self.bands = p["page_backgrounds"]
        self.pages = p["pages"]
        self.page_ids = {pg["key"]: "%s_%s" % (self.prefix, pg["key"]) for pg in self.pages}
        self.access = {pg["key"]: pg["access"] for pg in self.pages}
        ill = p.get("illustrations") or {}
        self.images = [(Path(i["file"]).name, i["file"]) for i in (ill.get("items") or [])] if ill.get("draw_original_svgs") else []
        self.palette = story_mod.related(story, p["branding_source"]).params["branding"]["palette"]
        self.custom = p.get("custom_widgets") or []
        self.reports = {}  # (title, table) -> sys_report, filled by build and verify

    def entries(self):
        """Every widget_row entry of every page, as dicts with a 'widget' key (validate.row_columns)."""
        return [e for pg in self.pages for s in pg["sections"] if s["type"] == "widget_row" for _, items in validate.row_columns(s) for e in items]

    def report_keys(self):
        return sorted({(e["report_title"], e["report_table"]) for e in self.entries() if e["widget"] == "Report"})

    def us_name(self, stage=None):
        return self.story.update_set_name()

    # ------------------------------------------------------------ what the pages use --
    def widget_names(self):
        names = {"HTML"}
        for pg in self.pages:
            for s in pg["sections"]:
                if s["type"] == "hero_search":
                    names.add("Homepage Search")
                if s["type"] == "quick_links":
                    names.add("Icon Link")
                if s["type"] == "list":
                    names.add("Simple List: My open requests")  # the same Simple List widget
        names.update(e["widget"] for e in self.entries() if not e["widget"].startswith(validate.CUSTOM))
        return sorted(names)

    def stock_targets(self):
        out = set()
        for pg in self.pages:
            for s in pg["sections"]:
                for q in s.get("links") or []:
                    if q["target"].startswith("stock:"):
                        out.add(q["target"][6:])
        out.update(e["list_page"][6:] for e in self.entries() if e.get("list_page"))
        return sorted(out)

    def needs_source(self):
        """True when a section copies /sp settings: an sp_skeleton hero, or a widget /sp also places."""
        for pg in self.pages:
            for s in pg["sections"]:
                if s["type"] == "hero_search" and pg.get("model") == "sp_skeleton":
                    return True
        return any(_mirrors(e) for e in self.entries())


def _mirrors(e):
    """A plain entry (a name, no options) of a widget /sp also places copies that instance's settings."""
    return len(e) == 1 and e["widget"] in portal.SKELETON_SOURCE


def widget_query(name):
    return BASE_WIDGETS.get(name) or validate.PAGE_WIDGETS.get(name) or validate.OPTION_WIDGETS[name]


def _custom_lookup(ctx):
    """{custom:<id>: instance widget}, or Stop naming what differs from src/ (run package, import, commit)."""
    out = {}
    for cw in ctx.custom:
        w, diff = custom_mod.compare(ctx.snow, ctx.root, cw)
        if diff:
            raise Stop("custom widget %s: %s. Run 'package', then a person imports and commits %s" % (
                cw["id"], (", ".join(diff) + " differ from src/") if w else diff[0], custom_mod.us_name(ctx.story)))
        out[validate.CUSTOM + cw["id"]] = w
    return out


def _report_lookup(ctx):
    for title, table in ctx.report_keys():
        rows = ctx.snow.query("sys_report", "title=%s^table=%s" % (title, table), 3)
        if len(rows) != 1:
            raise Stop("report '%s' on %s: %d found (need exactly one)" % (title, table, len(rows)))
        ctx.reports[(title, table)] = rows[0]


# ------------------------------------------------------------------- discovery --
def discover(ctx):
    s, p = ctx.snow, ctx.p
    out = []
    add = out.append
    problems = 0
    add("##### 1. PREFLIGHT AND NAME CHECKS #####")
    add(s.auth_test().strip())
    add("pinned update set: %s (will not be reused)" % (s.us_current() or {}).get("name"))
    add("palette: from %s" % p["branding_source"])
    for key, pid in ctx.page_ids.items():
        n = len(s.query("sp_page", "id=" + pid, 2))
        problems += n
        add("page %-32s %s" % (pid + ":", "free" if not n else "EXISTS (STOP)"))
    for name, f in ctx.images:
        n = len(s.query("db_image", "name=" + name, 2))
        problems += n
        add("image %-31s %s; local file %s" % (name + ":", "free" if not n else "EXISTS (STOP)", "present" if (ctx.root / f).exists() else "MISSING (draw it before the build)"))

    add("")
    add("##### 2. WIDGETS AND TARGET PAGES #####")
    public_pages = [pg["key"] for pg in ctx.pages if pg["access"] == "public"]
    for n in ctx.widget_names():
        rows = s.query("sp_widget", widget_query(n), 3)
        if len(rows) != 1:
            problems += 1
            add("widget %-30s NOT FOUND or ambiguous (%d): STOP" % (n, len(rows)))
            continue
        w = rows[0]
        on_public = [pg["key"] for pg in ctx.pages if pg["access"] == "public" and n in _page_widgets(pg)]
        bad = on_public and w["public"] != "true"
        problems += bool(bad)
        add("widget %-30s %s public=%s roles=%s table=%s%s" % (n, w["sys_id"], w["public"], w["roles"] or "-", w["data_table"],
                                                              "  NOT PUBLIC on public page(s) %s: STOP" % on_public if bad else ""))
    for pid in ctx.stock_targets():
        pg = s.one("sp_page", "id=" + pid)
        problems += not pg
        add("stock page %-26s %s" % (pid, ("%s public=%s roles=%s" % (pg["sys_id"], pg["public"], pg["roles"] or "-")) if pg else "NOT FOUND: STOP"))
    for title, table in ctx.report_keys():
        rows = s.query("sys_report", "title=%s^table=%s" % (title, table), 3)
        problems += len(rows) != 1
        add("report %-30s %s" % ("'%s' on %s" % (title, table), rows[0]["sys_id"] if len(rows) == 1 else "%d found (need exactly one): STOP" % len(rows)))
    for cw in ctx.custom:
        try:
            w, diff = custom_mod.compare(s, ctx.root, cw)
        except Stop as e:
            problems += 1
            add("custom widget %-23s %s: STOP" % (cw["id"], e))
            continue
        problems += bool(diff)
        on_public = [pg["key"] for pg in ctx.pages if pg["access"] == "public" and validate.CUSTOM + cw["id"] in _page_widgets(pg)]
        add("custom widget %-23s %s" % (cw["id"], ("%s public=%s, equals src/widgets/%s.*" % (w["sys_id"], w["public"], cw["stem"])) if not diff else
            "%s: STOP. Run 'package', then a person imports and commits %s" % ((", ".join(diff) + " differ from src/") if w else diff[0], custom_mod.us_name(ctx.story))))
        if on_public and w and w["public"] != "true":
            problems += 1
            add("  NOT PUBLIC on public page(s) %s: STOP" % on_public)
    add("public pages: %s; signed-in pages: %s" % (", ".join(public_pages) or "none", ", ".join(k for k in ctx.access if k not in public_pages)))

    snap = {"taken": datetime.datetime.now().isoformat(timespec="seconds"), "portals": portal._snap(s, "sp_portal"),
            "themes": portal._snap(s, "sp_theme"), "stock_pages": _stock_snap(ctx)}
    if ctx.needs_source():
        add("")
        add("##### 3. SETTINGS COPIED FROM /%s (read only) #####" % SOURCE_PORTAL)
        src = portal.skeleton_source(s, SOURCE_PORTAL)
        same = portal.fingerprint(src) == portal.SKELETON_FINGERPRINT
        problems += not same
        add("/%s home page tree: %s" % (SOURCE_PORTAL, "matches the recorded skeleton" if same else "CHANGED since framework 1.1.0 recorded it: STOP"))
        for n in sorted({e["widget"] for e in ctx.entries() if _mirrors(e)}):
            add("  %-30s copies /%s '%s'" % (n, SOURCE_PORTAL, portal.SKELETON_SOURCE[n][1]))
        snap["skeleton"] = portal.skeleton_snapshot(s, SOURCE_PORTAL)

    add("")
    add("##### 4. ALLOWLIST AND BASELINE #####")
    allow = set((ctx.root / ".snow" / "allowlist.txt").read_text(encoding="utf-8").split())
    missing = sorted(set(TABLES) - allow)
    problems += bool(missing)
    add("allowlist: %s" % ("all %d tables covered" % len(TABLES) if not missing else "MISSING %s: ask before adding" % missing))
    add("records to write: %d" % validate.pages_total(p))
    add("baseline: portals=%d themes=%d stock pages=%d%s (saved to .snow/runs)" % (
        len(snap["portals"]), len(snap["themes"]), len(snap["stock_pages"]), (" /%s records=%d" % (SOURCE_PORTAL, len(snap["skeleton"]))) if "skeleton" in snap else ""))
    add("")
    add("RESULT: %s" % ("ready to plan" if not problems else "%d problem(s): STOP" % problems))
    return out, snap


def _page_widgets(pg):
    names = {"HTML"} if any(s["type"] in ("security_notice", "heading", "text", "illustration_cards") for s in pg["sections"]) else set()
    for s in pg["sections"]:
        names.update({"hero_search": ["Homepage Search"], "quick_links": ["Icon Link"], "list": ["Simple List: My open requests"]}.get(s["type"], []))
        if s["type"] == "widget_row":
            names.update(e["widget"] for _, items in validate.row_columns(s) for e in items)
    return names


def _stock_snap(ctx):
    out = []
    for pid in ctx.stock_targets():
        r = ctx.snow.one("sp_page", "id=" + pid)
        if r:
            out.append({"sys_id": r["sys_id"], "id": pid, "sys_updated_on": r["sys_updated_on"], "sys_mod_count": r["sys_mod_count"]})
    return out


# ------------------------------------------------------------------------ plan --
def _section_widgets(s):
    t = s["type"]
    if t == "hero_search":
        return "HTML (hidden h1), Homepage Search" if s.get("h1") else "Homepage Search"
    if t == "quick_links":
        return "Icon Link x%d" % len(s["links"])
    if t == "widget_row":
        return " | ".join("%s: %s" % (size, ", ".join(_entry_label(e) for e in items)) for size, items in validate.row_columns(s))
    if t == "list":
        return "Simple List (%s)" % s["table"]
    if t == "illustration_cards":
        return "HTML x3"
    return "HTML"


def _entry_label(e):
    n = e["widget"]
    if len(e) == 1:
        return n
    if n == "Cool Clock":
        return "Cool Clock '%s' (%s)" % (e["title"], e["zone"])
    if n == "Report":
        return "Report '%s' on %s" % (e["report_title"], e["report_table"])
    if n == "Simple List":
        return "Simple List '%s' on %s, max %s" % (e["title"], e["table"], e.get("max", 5))
    return "%s '%s'" % (n, e.get("title") or (e.get("text") or "")[:40])


def _section_targets(s):
    if s["type"] == "quick_links":
        return "; ".join("%s -> %s" % (q["title"], q["target"]) for q in s["links"])
    if s["type"] == "list":
        return "`%s`" % s["filter"]
    if s["type"] == "widget_row":
        return "; ".join("`%s`" % e["filter"] for _, items in validate.row_columns(s) for e in items if e.get("filter"))
    return ""


def plan(ctx):
    """Phase 2 plan for a pages story, as markdown (written to config/<id>_plan.md)."""
    p, st = ctx.p, ctx.story
    rep = validate.check(st)
    if not rep.ok:
        raise Stop("Step 0 fails; run validate: " + "; ".join(rep.problems))
    L = []
    a = L.append
    a("# EPIC %d STORY %s: Phase 2 plan (not yet applied)" % (st.epic, st.number))
    a("")
    a("Page set **%s** for %s (%s). Nothing below has been written to the instance. Generated by `tools/run_story.py plan` (framework pages kind)." % (
        ctx.prefix, p["identity"]["customer_name"], p["identity"]["industry"]))
    a("")
    a("Update set: `%s`. Palette from `%s`. Records written by me: **%d** (%d pages, %d illustrations)." % (
        ctx.us_name(), p["branding_source"], validate.pages_total(p), len(ctx.pages), len(ctx.images)))
    a("")
    a("## Parameter echo")
    rows = [("identity.*", "page text and the config record only", "%s / %s / %s" % (p["identity"]["customer_name"], p["identity"]["industry"], p["identity"]["audience"])),
            ("identity.accessibility_standard", "contrast threshold", p["identity"]["accessibility_standard"]),
            ("branding_source", "palette read from that story, not written here", p["branding_source"]),
            ("page_set.prefix", "`sp_page.id` = <prefix>_<key>", ctx.prefix),
            ("page_set.default_roles", "`roles` on Icon Links to signed-in pages and on lists", ctx.roles),
            ("page_set.update_set_pattern", "update set name", ctx.us_name()),
            ("page_backgrounds (%d)" % len(ctx.bands), "`sp_container.background_color` per section", ", ".join("%s %s" % kv for kv in ctx.bands.items())),
            ("illustrations", "%d `db_image` records" % len(ctx.images), ", ".join(n for n, _ in ctx.images) or "none"),
            ("security_text", "HTML in every security_notice section", "as in the story, with its [CUSTOMER TO SUPPLY] marker"),
            ("restrictions", "content rule, not written", p["restrictions"][:80] + "..."),
            ("pages (%d)" % len(ctx.pages), "`sp_page` and its containers, rows, columns, instances", ", ".join(ctx.page_ids.values()))]
    a(_table(["Parameter", "Record and field", "Value written"], rows))
    a("")
    a("## Pages")
    for pg in ctx.pages:
        c = validate.page_counts(pg)
        a("### `%s` - %s (%s%s)" % (ctx.page_ids[pg["key"]], pg["title"], "public" if pg["access"] == "public" else "signed-in only",
                                    ", model sp_skeleton" if pg.get("model") == "sp_skeleton" else ""))
        a("Containers / rows / columns / instances: %d / %d / %d / %d; records %d." % (c + (1 + sum(c),)))
        a("")
        a(_table(["#", "Section", "Band", "Widgets", "Targets / filter", "h1"],
                 [(i, s["type"], "%s `%s`" % (s["band"], ctx.bands[s["band"]]), _section_widgets(s), _section_targets(s), s.get("h1", ""))
                  for i, s in enumerate(pg["sections"], 1)]))
        a("")
    a("Links to a signed-in page (a stock page that is not public, or a page of this set with access signed_in) carry roles `%s`. "
      "Widgets /%s also places copy that instance's settings (never its place or identity); 'My open requests' lists `sc_req_item`." % (ctx.roles, SOURCE_PORTAL))
    a("")
    if ctx.custom:
        a("## Custom widgets")
        a("Written in `src/widgets/` first and delivered as update set `%s` by `tools/run_story.py <story> package`; a person imports, previews and commits it. "
          "Build STOPs unless each widget on the instance equals its src/ files, field for field; verify checks it again." % custom_mod.us_name(st))
        a("")
        a(_table(["id", "Name", "Public", "Files"], [(c["id"], c["name"], c["public"], "`src/widgets/%s.*`" % c["stem"]) for c in ctx.custom]))
        a("")
    if ctx.report_keys():
        a("Reports are found by title and table, exactly one each, never created: %s." % ", ".join("'%s' on %s" % k for k in ctx.report_keys()))
        a("")
    a("## Contrast (%s)" % p["identity"]["accessibility_standard"])
    tight = sorted(rep.rows, key=lambda r: r[3] / r[4])[:5]
    a("%d pairs, **all pass** (palette from %s, bands from this story). Tightest: %s." % (len(rep.rows), p["branding_source"], "; ".join("%s %.2f" % (t[0], t[3]) for t in tight)))
    a("")
    a(_table(["Pair", "Foreground / background", "Ratio", "Need"], [(n, "`%s` / `%s`" % (fg, bg), "%.2f" % r, need) for n, fg, bg, r, need, ok in rep.rows]))
    a("")
    if ctx.images:
        a("## Illustration briefs")
        a("Original SVGs, 480 x 320, flat, palette colours only, no text, no faces, no real brands. I cannot view them; a person has to.")
        a("")
        a(_table(["File", "Shows"], [("`%s`" % i["file"], i["shows"]) for i in p["illustrations"]["items"]]))
        a("")
    a("## Left for the customer")
    a("Every `[CUSTOMER TO SUPPLY]` marker in the parameters goes onto the pages as written. Content follows: %s" % p["restrictions"])
    a("")
    a("## Rollback")
    a("Back out `%s`. No portal shows these pages yet, so nothing else depends on them until the portal story is built." % ctx.us_name())
    a("")
    return "\n".join(L)


def _table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    return "\n".join(out + ["| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |" for r in rows])


# ----------------------------------------------------------------------- build --
def build(ctx, stage=None):
    s = ctx.snow
    # guards and every lookup before the first write
    for pid in ctx.page_ids.values():
        if s.query("sp_page", "id=" + pid, 2):
            raise Stop("page %s already exists" % pid)
    for name, f in ctx.images:
        if s.query("db_image", "name=" + name, 2):
            raise Stop("image %s already exists" % name)
        if not (ctx.root / f).exists():
            raise Stop("local image file missing: %s (draw it first, 480x320 SVG in the palette)" % f)
    widgets = {}
    for n in ctx.widget_names() + ["Icon Link", "Homepage Search", "Simple List: My open requests"]:
        rows = s.query("sp_widget", widget_query(n), 3)
        if len(rows) != 1:
            raise Stop("widget '%s' not found or ambiguous" % n)
        widgets[n] = rows[0]
    widgets.update(_custom_lookup(ctx))
    _report_lookup(ctx)
    for pg in ctx.pages:
        if pg["access"] == "public":
            for n in _page_widgets(pg):
                if widgets[n]["public"] != "true":
                    raise Stop("widget '%s' is not public, so it cannot sit on public page %s" % (n, pg["key"]))
    stock = {}
    for pid in ctx.stock_targets():
        r = s.one("sp_page", "id=" + pid)
        if not r:
            raise Stop("stock page %s not found" % pid)
        stock[pid] = r
    src = portal.skeleton_source(s, SOURCE_PORTAL) if ctx.needs_source() else None
    if src and portal.fingerprint(src) != portal.SKELETON_FINGERPRINT:
        raise Stop("/%s no longer matches the recorded skeleton; run discover" % SOURCE_PORTAL)
    mirrored = {}
    if src:
        mirrored["hero"] = portal.mirror(s, portal.skeleton_instance(src, "Homepage Search", "How can we help?"))
        for n in portal.SKELETON_SOURCE:
            over = dict(portal.MY_REQUESTS) if n == "Simple List: My open requests" else {}
            mirrored[n] = portal.mirror(s, portal.skeleton_instance(src, *portal.SKELETON_SOURCE[n]), **over)

    s.log("--- update set %s" % ctx.us_name())
    s.us_create(ctx.us_name())
    ids = {"images": {}, "pages": {}}
    for name, f in ctx.images:
        ids["images"][name] = s.image_upload(ctx.root / f, name)
    w = portal._Pages(ctx, {"html": widgets["HTML"]["sys_id"], "link": widgets["Icon Link"]["sys_id"],
                            "list": widgets["Simple List: My open requests"]["sys_id"]})
    for pg in ctx.pages:  # every page first, so page: targets resolve
        ids["pages"][pg["key"]] = w.page(ctx.page_ids[pg["key"]], pg["title"], public=pg["access"] == "public")
        s.log("page %s created" % ctx.page_ids[pg["key"]])
    for pg in ctx.pages:
        page = ids["pages"][pg["key"]]
        for order, sec in enumerate(pg["sections"], 1):
            cont = w.cont(page, order, "container-fluid", ctx.bands[sec["band"]])
            _section(ctx, w, widgets, stock, ids, mirrored, pg, sec, w.row(cont))
        s.log("page %s: %d sections" % (ctx.page_ids[pg["key"]], len(pg["sections"])))
    return ids


def _html(ctx, w, col, markup, order=1):
    return w.mirrored(col, order, "sp_instance", {"sp_widget": w.w["html"], "title": "",
                                                    "widget_parameters": json.dumps({"html": {"value": markup, "displayValue": markup}})})


def _target(ctx, stock, ids, target):
    """(sp_page sys_id, signed-in?) for page:<key> or stock:<id>."""
    if target.startswith("page:"):
        return ids["pages"][target[5:]], ctx.access[target[5:]] != "public"
    r = stock[target[6:]]
    return r["sys_id"], r["public"] != "true"


def _section(ctx, w, widgets, stock, ids, mirrored, pg, sec, row):
    t, pal = sec["type"], ctx.palette
    h1 = "<h1>%s</h1>" % sec["h1"] if sec.get("h1") else ""
    if t == "security_notice":
        _html(ctx, w, w.col(row, 12), '<div style="color:%s"><p><strong>%s</strong></p>%s</div>' % (pal["navbar_text"], ctx.p["security_text"], h1))
    elif t == "heading":
        _html(ctx, w, w.col(row, 12), "%s<p>%s</p>" % (h1, sec["text"]))
    elif t == "text":
        _html(ctx, w, w.col(row, 12), h1 + "".join("<p>%s</p>" % b for b in sec["blocks"]))
    elif t == "hero_search":
        col, order = w.col(row, "", size_sm="12"), 0
        if isinstance(sec.get("h1"), str):  # 1.3.0: the search title is an <h2>, so the page's <h1> is visually hidden above it
            _html(ctx, w, col, '<h1 class="sr-only">%s</h1>' % sec["h1"], order=0)
            order = 1
        if pg.get("model") == "sp_skeleton" and "hero" in mirrored:
            table, base = mirrored["hero"]
            w.mirrored(col, order, table, dict(base, title=sec["title"]))
        else:
            w.mirrored(col, order, "sp_instance_ais", {"sp_widget": widgets["Homepage Search"]["sys_id"], "title": sec["title"], "size": "lg"})
    elif t == "quick_links":
        n = len(sec["links"])
        for i, q in enumerate(sec["links"], 1):
            page, signed_in = _target(ctx, stock, ids, q["target"])
            w.mirrored(w.col(row, 12 // n, i, size_sm="6"), 0, "sp_instance_link", {
                "sp_widget": widgets["Icon Link"]["sys_id"], "title": q["title"], "type": "page", "sp_page": page, "glyph": q["glyph"],
                "short_description": q["description"], "roles": ctx.roles if signed_in else "", "color": "default", "size": "md",
                "widget_parameters": json.dumps({"link_template": {"value": q["template"], "displayValue": q["template"]}})})
    elif t == "widget_row":
        for i, (size, entries) in enumerate(validate.row_columns(sec), 1):
            col = w.col(row, "", i, size_sm=str(size))
            for j, e in enumerate(entries):
                table, payload = _entry(ctx, widgets, stock, mirrored, e)
                w.mirrored(col, j, table, payload)
    elif t == "list":
        wp = {"table": {"value": sec["table"], "displayValue": sec["table"]}, "filter": {"value": sec["filter"], "displayValue": sec["filter"]},
              "secondary_fields": {"value": "number,sys_updated_on", "displayValue": "number,sys_updated_on"}}
        w.mirrored(w.col(row, 12), 0, "sp_instance_vlist", {"sp_widget": widgets["Simple List: My open requests"]["sys_id"], "title": sec["title"],
                                                           "table": sec["table"], "filter": sec["filter"], "roles": ctx.roles, "widget_parameters": json.dumps(wp)})
    elif t == "illustration_cards":
        for i, ((name, _), head, cap) in enumerate(zip(ctx.images, sec["headings"], sec["captions"]), 1):
            _html(ctx, w, w.col(row, 4, i), '<img src="/%s" alt="" style="max-width:100%%;height:auto;border-radius:8px"><h2>%s</h2><p>%s</p>' % (name, head, cap))
    else:
        raise Stop("unknown section type %s" % t)


def _p(v):
    return {"value": v, "displayValue": v}


def _entry(ctx, widgets, stock, mirrored, e):
    """(table, payload) for one widget_row entry. Option names are the widgets' own option_schema names on the instance."""
    n = e["widget"]
    if _mirrors(e) and n in mirrored:
        return mirrored[n]
    wid = widgets[n]["sys_id"]
    if n.startswith(validate.CUSTOM):
        return "sp_instance", {"sp_widget": wid, "title": e.get("title", "")}
    if len(e) == 1:  # a plain 1.2 entry
        payload = {"sp_widget": wid, "title": ""}
        if n == "Simple List: My open requests":
            payload.update(portal.MY_REQUESTS, roles=ctx.roles)
        return ("sp_instance_vlist" if n.startswith("Simple List") else "sp_instance"), payload
    if n == "Cool Clock":
        wp = {"zone": _p(e["zone"])}
        if e.get("second_hand_colour"):
            wp["c_color"] = _p(e["second_hand_colour"])
        return "sp_instance", {"sp_widget": wid, "title": e["title"], "widget_parameters": json.dumps(wp)}
    if n == "Report":
        rep = ctx.reports[(e["report_title"], e["report_table"])]
        wp = {"report_id": {"value": rep["sys_id"], "displayValue": rep["title"]}, "show_title": _p(str(e.get("show_title", True)).lower())}
        return "sp_instance", {"sp_widget": wid, "title": e.get("title", e["report_title"]), "widget_parameters": json.dumps(wp)}
    if n == "Simple List":
        wp = {"table": _p(e["table"]), "filter": _p(e["filter"]), "secondary_fields": _p(e.get("secondary_fields", "number,sys_updated_on"))}
        payload = {"sp_widget": wid, "title": e["title"], "table": e["table"], "filter": e["filter"], "roles": ctx.roles,
                   "maximum_entries": str(e.get("max", 5))}
        if e.get("list_page"):
            pg = stock[e["list_page"][6:]]
            wp["list_page"] = {"value": pg["sys_id"], "displayValue": pg["id"]}
            payload["sp_page"] = pg["sys_id"]
        payload["widget_parameters"] = json.dumps(wp)
        return "sp_instance_vlist", payload
    if n == "Approvals":
        wp = {"portal": _p("true")}
        if "max" in e:
            wp["max_number_of_elements_shown_on_the_list"] = _p(str(e["max"]))
        return "sp_instance", {"sp_widget": wid, "title": e.get("title", "My Approvals"), "widget_parameters": json.dumps(wp)}
    if n == "HTML":
        return "sp_instance", {"sp_widget": wid, "title": e.get("title", ""), "widget_parameters": json.dumps({"html": _p(e["text"])})}
    raise Stop("widget_row entry %r has no builder" % n)


def _params(inst):
    try:
        return json.loads(inst.get("widget_parameters") or "{}")
    except ValueError:
        return {}


def _entry_ok(ctx, widgets, stock, e, inst):
    """True when a built instance matches its widget_row entry."""
    n = e["widget"]
    if (inst.get("sp_widget") or "") != (widgets.get(n) or {}).get("sys_id"):
        return False
    if len(e) == 1 or n.startswith(validate.CUSTOM):
        return True
    wp = {k: (v.get("value") if isinstance(v, dict) else v) for k, v in _params(inst).items()}
    if n == "Cool Clock":
        return inst["title"] == e["title"] and wp.get("zone") == e["zone"] and wp.get("c_color") == e.get("second_hand_colour")
    if n == "Report":
        return wp.get("report_id") == ctx.reports.get((e["report_title"], e["report_table"]), {}).get("sys_id")
    if n == "Simple List":
        lst = ctx.snow.one("sp_instance_vlist", "sys_id=" + inst["sys_id"]) or {}
        pg = stock.get((e.get("list_page") or "")[6:], {}).get("sys_id", "")
        return lst.get("title") == e["title"] and lst.get("table") == e["table"] and lst.get("filter") == e["filter"] \
            and lst.get("maximum_entries") == str(e.get("max", 5)) and (lst.get("sp_page") or "") == (pg if e.get("list_page") else "")
    if n == "Approvals":
        return inst["title"] == e.get("title", "My Approvals") and wp.get("portal") == "true"
    if n == "HTML":
        return wp.get("html") == e["text"]
    return False


# ---------------------------------------------------------------------- verify --
def _html_value(inst):
    try:
        return json.loads(inst.get("widget_parameters") or "{}").get("html", {}).get("value", "")
    except ValueError:
        return ""


def verify(ctx, scan=False, snapshot=None):
    s, p = ctx.snow, ctx.p
    cks = []

    def add(stage, name, ok, detail=""):
        cks.append(Check(stage, name, ok, detail))
        return ok

    widgets = {n: (s.query("sp_widget", widget_query(n), 2) or [{}])[0] for n in ctx.widget_names() + ["Icon Link", "Homepage Search"]}
    for cw in ctx.custom:
        try:
            w, diff = custom_mod.compare(s, ctx.root, cw)
        except Stop as e:
            w, diff = None, [str(e)]
        widgets[validate.CUSTOM + cw["id"]] = w or {}
        add("widgets", "custom widget %s on the instance equals src/widgets/%s.*" % (cw["id"], cw["stem"]), not diff, ", ".join(diff))
    for title, table in ctx.report_keys():
        rows = s.query("sys_report", "title=%s^table=%s" % (title, table), 3)
        if len(rows) == 1:
            ctx.reports[(title, table)] = rows[0]
        add("widgets", "report '%s' on %s found exactly once" % (title, table), len(rows) == 1)
    by_id = {w.get("sys_id"): n for n, w in widgets.items()}
    stock = {pid: s.one("sp_page", "id=" + pid) or {} for pid in ctx.stock_targets()}
    pages = {}
    for pg in ctx.pages:
        r = s.one("sp_page", "id=" + ctx.page_ids[pg["key"]])
        pages[pg["key"]] = r
    for pg in ctx.pages:
        key, pid, r = pg["key"], ctx.page_ids[pg["key"]], pages[pg["key"]]
        if not r:
            add(key, "page %s exists" % pid, False)
            continue
        public = pg["access"] == "public"
        want = validate.page_counts(pg)
        got = portal_counts(s, r["sys_id"])
        add(key, "%s: %s, published, title, containers/rows/columns/instances = %s" % (pid, "public" if public else "signed-in only", "/".join(map(str, want))),
            r["public"] == str(public).lower() and r["draft"] == "false" and r["title"] == pg["title"] and got == want, "got %s" % "/".join(map(str, got)))
        conts = sorted(s.query("sp_container", "sp_page=" + r["sys_id"], 50), key=portal._order_key)
        bands = [ctx.bands[sec["band"]].upper() for sec in pg["sections"]]
        add(key, "sections in order, each container-fluid in its band colour", [c["background_color"].upper() for c in conts] == bands
            and all(c["width"] == "container-fluid" for c in conts), " ".join(c["background_color"] for c in conts))
        insts = s.query("sp_instance", "sp_column.sp_row.sp_container.sp_page=" + r["sys_id"], 200)
        html = [_html_value(i) for i in insts if i["sp_widget"] == widgets["HTML"].get("sys_id")]
        add(key, "exactly one <h1>", sum(h.count("<h1>") + h.count("<h1 ") for h in html) == 1)
        if pg["sections"][0]["type"] == "security_notice" and conts:
            first = s.query("sp_instance", "sp_column.sp_row.sp_container=" + conts[0]["sys_id"], 5)
            add(key, "security notice is the first section", any(p["security_text"] in _html_value(i) for i in first))
        if public:
            used = {by_id.get(i["sp_widget"], i["sp_widget"]) for i in insts}
            add(key, "every widget on this public page is public", all(widgets.get(n, {}).get("public") == "true" for n in used), ", ".join(sorted(map(str, used))))
        for sec, c in zip(pg["sections"], conts):
            if sec["type"] == "quick_links":
                links = s.query("sp_instance_link", "sp_column.sp_row.sp_container=" + c["sys_id"], 10)
                cols = {k["sys_id"]: portal._order_key(k) for k in s.query("sp_column", "sp_row.sp_container=" + c["sys_id"], 10)}
                links.sort(key=lambda x: cols.get(x["sp_column"], (99, "")))
                ok = len(links) == len(sec["links"])
                for lk, q in zip(links, sec["links"]):
                    tgt = pages[q["target"][5:]]["sys_id"] if q["target"].startswith("page:") and pages.get(q["target"][5:]) else stock.get(q["target"][6:], {}).get("sys_id")
                    signed_in = (ctx.access.get(q["target"][5:]) != "public") if q["target"].startswith("page:") else stock.get(q["target"][6:], {}).get("public") != "true"
                    ok = ok and lk["title"] == q["title"] and lk["glyph"] == q["glyph"] and lk["short_description"] == q["description"] \
                        and lk["sp_page"] == tgt and lk["type"] == "page" and q["template"] in lk["widget_parameters"] and lk["roles"] == (ctx.roles if signed_in else "")
                add(key, "quick links: %s - titles, glyphs, targets, templates, roles" % ", ".join(q["title"] for q in sec["links"]), ok)
            if sec["type"] == "list":
                lst = s.query("sp_instance_vlist", "sp_column.sp_row.sp_container=" + c["sys_id"], 3)
                add(key, "list '%s' on %s with the planned filter" % (sec["title"], sec["table"]),
                    len(lst) == 1 and lst[0]["table"] == sec["table"] and lst[0]["filter"] == sec["filter"] and lst[0]["title"] == sec["title"])
            if sec["type"] == "hero_search":
                hero = s.query("sp_instance_ais", "sp_column.sp_row.sp_container=" + c["sys_id"], 3)
                add(key, "hero search titled '%s'" % sec["title"], len(hero) == 1 and hero[0]["title"] == sec["title"])
                if sec.get("h1"):
                    hid = [_html_value(i) for i in s.query("sp_instance", "sp_column.sp_row.sp_container=" + c["sys_id"], 5)]
                    add(key, "hero carries the visually hidden <h1> '%s'" % sec["h1"], '<h1 class="sr-only">%s</h1>' % sec["h1"] in hid)
            if sec["type"] == "widget_row":
                rc = validate.row_columns(sec)
                cols = sorted(s.query("sp_column", "sp_row.sp_container=" + c["sys_id"], 10), key=portal._order_key)
                ok = [x["size_sm"] for x in cols] == [str(size) for size, _ in rc]
                for col, (_, entries) in zip(cols, rc):
                    got = sorted(s.query("sp_instance", "sp_column=" + col["sys_id"], 10), key=portal._order_key)
                    ok = ok and len(got) == len(entries) and all(_entry_ok(ctx, widgets, stock, e, i) for e, i in zip(entries, got))
                add(key, "widget row: column sizes %s; every widget, title and option as planned" % "/".join(str(x) for x, _ in rc), ok)
        mine = s.query("sp_instance_vlist", "sp_column.sp_row.sp_container.sp_page=%s^title=%s" % (r["sys_id"], portal.MY_REQUESTS["title"]), 5)
        if mine:
            add(key, "'%s' lists sc_req_item, requested for me; nothing points at service_task" % portal.MY_REQUESTS["title"],
                all(m["table"] == "sc_req_item" and m["filter"] == portal.MY_REQUESTS["filter"] and "service_task" not in m["widget_parameters"] for m in mine))
    for name, f in ctx.images:
        img = s.one("db_image", "name=" + name)
        att = s.query("sys_attachment", "table_name=db_image^table_sys_id=%s" % img["sys_id"], 3) if img else []
        add("images", "image %s uploaded as image/svg+xml" % name, len(att) == 1 and att[0]["content_type"] == "image/svg+xml")
        try:
            xml.dom.minidom.parse(str(ctx.root / f))
            add("images", "local file %s is well-formed XML" % f, True)
        except Exception as e:
            add("images", "local file %s is well-formed XML" % f, False, str(e)[:80])
    us = s.query("sys_update_set", "name=" + ctx.us_name(), 2) or s.query("sys_update_set", "nameSTARTSWITH%s-^ORDERBYDESCsys_created_on" % ctx.story.id, 2)
    n = len(s.query("sys_update_xml", "update_set=" + us[0]["sys_id"], 500)) if us else None
    total = validate.pages_total(p)
    add("all", "update set holds the %d page and image records" % total, n == total, "%s: %s" % (us[0]["name"] if us else "no update set", n))
    if snapshot:
        for kind, table in (("portals", "sp_portal"), ("themes", "sp_theme")):
            now = {r["sys_id"]: r for r in portal._snap(s, table)}
            changed = [r["sys_id"] for r in snapshot[kind] if r["sys_id"] in now and (now[r["sys_id"]]["sys_updated_on"], now[r["sys_id"]]["sys_mod_count"]) != (r["sys_updated_on"], r["sys_mod_count"])]
            add("all", "no existing %s changed since the baseline" % kind, not changed, "%d changed" % len(changed))
        now = {r["sys_id"]: r for r in _stock_snap(ctx)}
        changed = [r["id"] for r in snapshot.get("stock_pages", []) if (now.get(r["sys_id"], {}).get("sys_updated_on"), now.get(r["sys_id"], {}).get("sys_mod_count")) != (r["sys_updated_on"], r["sys_mod_count"])]
        add("all", "no stock target page changed", not changed, ", ".join(changed))
        if snapshot.get("skeleton"):
            now = {r["sys_id"]: r for r in portal.skeleton_snapshot(s, SOURCE_PORTAL)}
            changed = [r["table"] for r in snapshot["skeleton"] if (now.get(r["sys_id"], {}).get("sys_updated_on"), now.get(r["sys_id"], {}).get("sys_mod_count")) != (r["sys_updated_on"], r["sys_mod_count"])]
            add("all", "no /%s record read for copied settings changed" % SOURCE_PORTAL, not changed, "%d compared, %d changed" % (len(snapshot["skeleton"]), len(changed)))
    else:
        add("all", "baseline comparison", None, "no snapshot saved (run 'discover' before building to enable it)")
    if scan:
        for pg in ctx.pages:
            r = pages[pg["key"]]
            if not r:
                continue
            pid = s.scan_point("sp_page", r["sys_id"])
            msg = "not started"
            for _ in range(15):
                st = s.progress(pid) if pid else None
                if st and str(st.get("status")) in ("2", "3", "4"):
                    msg = st.get("status_message")
                    break
                time.sleep(8)
            add("scan", "Instance Scan on %s: 0 errors" % ctx.page_ids[pg["key"]], "0 error(s)" in (msg or ""),
                (msg or "") + (" (a 'public page' finding is expected on public pages)" if pg["access"] == "public" else ""))
    return cks


def portal_counts(s, pid):
    return (len(s.query("sp_container", "sp_page=" + pid, 50)), len(s.query("sp_row", "sp_container.sp_page=" + pid, 100)),
            len(s.query("sp_column", "sp_row.sp_container.sp_page=" + pid, 200)), len(s.query("sp_instance", "sp_column.sp_row.sp_container.sp_page=" + pid, 200)))


# ---------------------------------------------------------------------- config --
NOT_VERIFIED = ["How the pages render (no browser use): a person previews each page with ?id=<page id> in any portal.",
                "How the pages look in the portal theme STORY 002 builds (the colours of links, buttons and Color Box tiles come from it).",
                "That the glyphs render, and that signed-in links are hidden from signed-out visitors once a portal shows the pages.",
                "That the copied widgets show data for a signed-in user."]


def write_config(ctx, cks, root):
    s, st = ctx.snow, ctx.story
    us = (s.query("sys_update_set", "nameSTARTSWITH%s-^ORDERBYDESCsys_created_on" % st.id, 2) or [{}])[0]
    pages, snap = {}, {}
    for key, pid in ctx.page_ids.items():
        r = s.one("sp_page", "id=" + pid) or {}
        pages[key] = r.get("sys_id")
        snap[key] = {"id": pid, "sys_id": r.get("sys_id"), "sys_updated_on": r.get("sys_updated_on"), "sys_mod_count": r.get("sys_mod_count")}
    data = {"update_set": us.get("name"),
            "sys_ids": {"update_set": us.get("sys_id"), "pages": pages, "images": {n: (s.one("db_image", "name=" + n) or {}).get("sys_id") for n, _ in ctx.images}},
            "update_set_records": len(s.query("sys_update_xml", "update_set=" + us["sys_id"], 500)) if us.get("sys_id") else 0,
            "page_snapshot": snap,
            "parameter_echo": {"prefix": ctx.prefix, "branding_source": ctx.p["branding_source"], "default_roles": ctx.roles, "bands": ctx.bands,
                               "pages": {pg["key"]: {"title": pg["title"], "access": pg["access"], "sections": [sec["type"] for sec in pg["sections"]]} for pg in ctx.pages}},
            "verified_now": [c.name + ((" (" + c.detail + ")") if c.detail and c.ok else "") for c in cks if c.ok is True],
            "failed_checks": [c.line() for c in cks if c.ok is False],
            "not_verified": NOT_VERIFIED,
            "rollback": {"strategy": "back out %s; no portal shows these pages until the portal story is built" % us.get("name")}}
    path = Path(root) / st.config_file()
    text = "# EPIC %d STORY %s on the target instance. Generated by tools/run_story.py configs on %s from the instance's current state.\n" % (st.epic, st.number, datetime.date.today().isoformat())
    text += "# page_snapshot is what the portal story compares against: a page changed after this record is a STOP there.\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=200), encoding="utf-8", newline="\n")
    return [str(path)]

