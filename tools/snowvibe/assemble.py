"""Portal-assemble story (framework 1.2.0): a portal built on a page set that a pages story already built and recorded.

Four stages, one update set each: theme, catalog, menu, portal. The theme, catalog and menu stages are the portal
kind's own (portal.stage_theme, stage_catalog, stage_menu) through the same Ctx hooks; only the portal record stage
is this module's. No page is created or changed: discovery and verify prove every page equals its config record.
"""
import datetime
import time
from pathlib import Path

import yaml

from . import portal, portal_verify, story as story_mod, validate
from .common import Check, Stop, latest_update_set, update_set_entries

STAGES = ("theme", "catalog", "menu", "portal")
SEARCH_FIELDS = ("search_application", "enable_ais", "search_results_configuration", "ts_index_group")
DEFAULTS = {  # fields this kind never sets; left at the platform default, as on /sp
    "alternate_portal": "", "sp_chat_queue": "", "communication_channels": "", "embeddable_macroponents": "",
    "enable_embeddables": "false", "enable_certificate_based_authentication": "false", "quick_start_config": "",
    "css_variables": "", "logo": "", "icon": "", "kb_knowledge_base": "", "dark_theme": ""}
TABLES = "sp_theme m2m_sp_theme_css_include sc_catalog sc_category sc_cat_item item_option_new sp_instance_menu sp_rectangle_menu_item sp_portal m2m_sp_portal_search_source".split()


def _stock(v):
    return str(v or "")[6:] if str(v or "").startswith("stock:") else ""


class Ctx:
    def __init__(self, story, snow, root):
        self.story, self.snow, self.root = story, snow, Path(root)
        p = self.p = story.params
        self.pages_story = story_mod.related(story, p["depends_on"]["pages_story"])
        pp = self.pages_story.params
        self.prefix = pp["page_set"]["prefix"]
        self.page_ids = {pg["key"]: "%s_%s" % (self.prefix, pg["key"]) for pg in pp["pages"]}
        self.access = {pg["key"]: pg["access"] for pg in pp["pages"]}
        self.sfx = p["portal"]["url_suffix"]
        self.pal = p["branding"]["palette"]
        self.bands = pp["page_backgrounds"]
        self.cat_name = p["catalog"]["name"]
        self.notice = p["catalog"]["item_notice"]
        self.layout, self.skeleton = "assemble", False
        self.images = []
        self.menu_items = p["menu_items"]
        self.cat_home_id = _stock(p["portal"]["catalog_home_page"])
        self.kb_home_id = _stock(p["portal"].get("kb_home_page"))
        self.home_key = p["portal"]["homepage"][5:]
        hero = any(s["type"] == "hero_search" for pg in pp["pages"] for s in pg["sections"])
        # True: $sp-tagline-color = text; 1.3.0 theme.tagline_colour sets it (a light tagline on a dark hero band)
        self.tagline = (p["theme"].get("tagline_colour") or True) if hero else False

    def theme_scss(self):
        return portal.render_theme(self.pal, self.bands, self.tagline)

    def theme_vars(self):
        return portal.THEME_VARS + (1 if self.tagline else 0)

    def page_public(self, key):
        return self.access[key] == "public"

    def us_name(self, stage):
        return self.story.update_set_name(stage=stage)

    def dep(self, table, q, what):
        rec = self.snow.one(table, q)
        if rec:
            return rec["sys_id"]
        if self.snow.dry_run:
            return "DRYRUN-%s" % what.replace(" ", "-")
        raise Stop("%s not found (%s). Run the earlier stage first." % (what, q))

    def pages_record(self):
        """The page story's config record (written by its configs step): the page snapshot this portal depends on."""
        path = self.root / self.pages_story.config_file()
        if not path.exists():
            return None
        return yaml.safe_load(path.read_text(encoding="utf-8").split("\n", 2)[-1]) or {}

    def stock_pages(self):
        ids = {f: _stock(self.p["portal"].get(f)) for f in ("login_page", "notfound_page", "kb_home_page", "catalog_home_page", "catalog_category_home_page")}
        for i in self.menu_items:
            x = validate.parse_menu_item(i)
            if x and x[2] and x[2].startswith("stock:"):
                ids["menu: " + x[0]] = x[2][6:]
        return {k: v for k, v in ids.items() if v}


# ------------------------------------------------------------------- discovery --
def _page_changes(ctx):
    """[(page id, what differs)] between the instance and the page story's config record."""
    rec = ctx.pages_record()
    if not rec or "page_snapshot" not in rec:
        return [("config record", "missing or has no page_snapshot: run the page story's configs step")]
    out = []
    for key, snap in rec["page_snapshot"].items():
        r = ctx.snow.one("sp_page", "id=" + snap["id"])
        if not r:
            out.append((snap["id"], "not found"))
        elif (r["sys_updated_on"], r["sys_mod_count"]) != (snap["sys_updated_on"], snap["sys_mod_count"]):
            out.append((snap["id"], "changed (%s, mod %s; recorded %s, mod %s)" % (r["sys_updated_on"], r["sys_mod_count"], snap["sys_updated_on"], snap["sys_mod_count"])))
    return out


# When a portal is inserted with enable_ais true, the platform seeds AI Search suggestion reader groups ("Popular
# searches", "Ask Now Assist", "Suggested results") and one link row each, in the same transaction, so they land in
# the portal update set. Observed on dev363010 on 2026-10-27 (3 groups, 3 links); the tools never write these tables.
AI_SEARCH_PLATFORM_TABLES = ("sys_suggestion_reader_group", "m2m_sys_suggestion_reader_sys_suggestion_reader_group")


def update_entry_table(entry):
    """The table of a sys_update_xml row: its name is '<table>_<32-hex sys_id>'."""
    name = entry.get("name") or ""
    return name[:-33] if len(name) > 33 and name[-33] == "_" else name


def classify_portal_entries(entries, nsources, enable_ais):
    """(ok, detail, platform counts) for the portal update set. Ours, exactly: 1 sp_portal, 1 sys_properties (the
    platform's resize-text property), nsources m2m_sp_portal_search_source. With enable_ais, the AI Search suggestion
    tables are allowed as platform side effects, in equal numbers of groups and links; any other table is a failure."""
    counts = {}
    for e in entries:
        t = update_entry_table(e)
        counts[t] = counts.get(t, 0) + 1
    want = {"sp_portal": 1, "sys_properties": 1, "m2m_sp_portal_search_source": nsources}
    ours = {t: counts.get(t, 0) for t in want}
    platform = {t: counts[t] for t in AI_SEARCH_PLATFORM_TABLES if t in counts}
    other = {t: c for t, c in counts.items() if t not in want and t not in AI_SEARCH_PLATFORM_TABLES}
    problems = ["%s %d (want %d)" % (t, ours[t], c) for t, c in want.items() if ours[t] != c]
    if other:
        problems.append("unexpected %s" % other)
    if platform and not enable_ais:
        problems.append("AI Search suggestion records although enable_ais is false: %s" % platform)
    if enable_ais and platform and len(set(platform.values())) != 1:
        problems.append("suggestion groups and links differ in number: %s" % platform)
    detail = "%d records: %s" % (len(entries), ", ".join("%s x%d" % kv for kv in sorted(counts.items())))
    return not problems, (detail + ("; " + "; ".join(problems) if problems else "")), platform


def _source(ctx):
    """The search source portal: (record, [(source name, source sys_id, order)])."""
    srch = ctx.p.get("search") or {}
    if srch.get("mode") != "same_as_source":
        return None, []
    src = ctx.snow.one("sp_portal", "url_suffix=" + srch["source_portal"])
    if not src:
        raise Stop("search source portal /%s not found" % srch["source_portal"])
    rows = ctx.snow.query("m2m_sp_portal_search_source", "sp_portal=" + src["sys_id"], 50)
    out = [((ctx.snow.get("sp_search_source", r["sp_search_source"]) or {}).get("name"), r["sp_search_source"], r["order"]) for r in rows]
    return src, sorted(out, key=lambda t: int(float(t[2] or 0)))


def discover(ctx):
    s, p = ctx.snow, ctx.p
    out = []
    add = out.append
    problems = 0
    add("##### 1. PREFLIGHT AND NAME CHECKS #####")
    add(s.auth_test().strip())
    add("pinned update set: %s (will not be reused)" % (s.us_current() or {}).get("name"))
    for label, table, q in (("portal url_suffix /%s" % ctx.sfx, "sp_portal", "url_suffix=" + ctx.sfx), ("portal title", "sp_portal", "title=" + p["portal"]["title"]),
                            ("theme '%s'" % p["theme"]["name"], "sp_theme", "name=" + p["theme"]["name"]), ("catalog '%s'" % ctx.cat_name, "sc_catalog", "title=" + ctx.cat_name),
                            ("menu '%s'" % p["portal"]["main_menu"], "sp_instance_menu", "title=" + p["portal"]["main_menu"])):
        n = len(s.query(table, q, 2))
        problems += n
        add("%-48s %s" % (label + ":", "free" if not n else "EXISTS (STOP)"))

    add("")
    add("##### 2. THE PAGE SET FROM %s #####" % ctx.pages_story.id)
    done = ctx.pages_story.path.parent.name == "Completed_Stories"
    problems += not done
    add("page story %s: %s" % (ctx.pages_story.path.name, "completed" if done else "NOT in Completed_Stories: STOP (build the pages first)"))
    for key, pid in ctx.page_ids.items():
        r = s.one("sp_page", "id=" + pid)
        add("page %-32s %s" % (pid, ("%s public=%s (story: %s)" % (r["sys_id"], r["public"], ctx.access[key])) if r else "NOT FOUND"))
        problems += not r or r["public"] != str(ctx.access[key] == "public").lower()
    changes = _page_changes(ctx)
    problems += bool(changes)
    add("pages against the page story's config record: %s" % ("unchanged" if not changes else "STOP: %s" % "; ".join("%s %s" % c for c in changes)))

    add("")
    add("##### 3. STOCK PAGES, THEME, SEARCH #####")
    for label, pid in ctx.stock_pages().items():
        pg = s.one("sp_page", "id=" + pid)
        problems += not pg
        add("%-34s %-16s %s" % (label, pid, ("%s public=%s roles=%s" % (pg["sys_id"], pg["public"], pg["roles"] or "-")) if pg else "NOT FOUND: STOP"))
    hdr = s.query("sp_header_footer", "name=" + p["theme"]["header"], 3)
    problems += len(hdr) != 1
    add("header '%s': %s" % (p["theme"]["header"], "found" if len(hdr) == 1 else "NOT FOUND or ambiguous"))
    ref = s.one("sp_theme", "name=" + p["theme"]["reference_theme"])
    if ref:
        css, js = portal._includes(s, ref["sys_id"])
        needed = portal._include_vars(s, css)
        have = portal.scss_vars(ctx.theme_scss())
        problems += bool(needed - have) + bool(js)
        add("reference theme %s: %d css include(s), %d js; stock includes reference %d variables, generated theme defines %d, missing %s" % (
            ref["name"], len(css), len(js), len(needed), len(needed & have), sorted(needed - have) or "none"))
    else:
        problems += 1
        add("reference theme '%s' NOT FOUND" % p["theme"]["reference_theme"])
    add("theme variables: %d%s" % (ctx.theme_vars(), (" (with $sp-tagline-color %s: the page set uses hero_search)" % (ctx.tagline if isinstance(ctx.tagline, str) else "= text")) if ctx.tagline else ""))
    src, sources = _source(ctx)
    if src:
        add("search copied from /%s: %s; sources %s" % (src["url_suffix"], ", ".join("%s=%s" % (f, src[f] or "-") for f in SEARCH_FIELDS),
                                                      ", ".join("%s %s" % (n, o) for n, _, o in sources)))
    else:
        add("search: none")
    add("Multi Line Text type code: %s" % portal._type_code(s, "Multi Line Text"))
    allow = set((ctx.root / ".snow" / "allowlist.txt").read_text(encoding="utf-8").split())
    missing = sorted(set(TABLES) - allow)
    problems += bool(missing)
    add("allowlist: %s" % ("all %d tables covered" % len(TABLES) if not missing else "MISSING %s: ask before adding" % missing))

    snap = {"taken": datetime.datetime.now().isoformat(timespec="seconds"), "portals": portal._snap(s, "sp_portal"),
            "themes": portal._snap(s, "sp_theme"), "catalogs": portal._snap(s, "sc_catalog")}
    add("")
    add("##### 4. BASELINE SNAPSHOT #####")
    add("portals=%d themes=%d catalogs=%d (saved to .snow/runs)" % (len(snap["portals"]), len(snap["themes"]), len(snap["catalogs"])))
    add("")
    add("RESULT: %s" % ("ready to plan" if not problems else "%d problem(s): STOP" % problems))
    return out, snap


# ------------------------------------------------------------------- portal stage --
def _portal_values(ctx, theme, menu, cat, pages):
    """(field, value, decision) for every sp_portal field this kind writes or deliberately leaves."""
    s, pt = ctx.snow, ctx.p["portal"]

    def stock_id(v):
        pid = _stock(v)
        if not pid:
            return ""
        r = s.one("sp_page", "id=" + pid)
        if not r:
            raise Stop("stock page %s not found" % pid)
        return r["sys_id"]
    rows = [("title", pt["title"], "params"), ("url_suffix", ctx.sfx, "params"), ("homepage", pages[ctx.home_key], "page:%s" % ctx.home_key),
            ("login_page", stock_id(pt["login_page"]), pt["login_page"]), ("notfound_page", stock_id(pt["notfound_page"]), pt["notfound_page"]),
            ("kb_knowledge_page", stock_id(pt.get("kb_home_page")), pt.get("kb_home_page") or "empty"),
            ("sc_catalog_page", stock_id(pt["catalog_home_page"]), pt["catalog_home_page"]),
            ("sc_category_page", stock_id(pt["catalog_category_home_page"]), pt["catalog_category_home_page"]),
            ("sp_rectangle_menu", menu, "the menu stage"), ("theme", theme, "the theme stage"), ("sc_catalog", cat, "the catalog stage"),
            ("hide_portal_name", str(bool(pt.get("hide_portal_name", False))).lower(), "params"),
            ("enable_favorites", str(bool(pt.get("enable_favorites", False))).lower(), "params"),
            ("rtl_enabled", str(bool(pt.get("rtl_enabled", False))).lower(), "params"),
            ("logo_alt_text", (pt.get("logo") or {}).get("alt_text") or "", "params (empty without a logo)"),
            ("default", "false", "always false: true would change the instance default portal"), ("inactive", "false", "active")]
    src, _ = _source(ctx)
    for f in SEARCH_FIELDS:
        rows.append((f, (src or {}).get(f, "") if src else ("false" if f == "enable_ais" else ""),
                     "copied by reference from /%s" % src["url_suffix"] if src else "search mode none"))
    rows += [(f, v, "left at default, not in scope") for f, v in DEFAULTS.items()]
    return rows


def stage_portal(ctx):
    s, p = ctx.snow, ctx.p
    if s.one("sp_portal", "url_suffix=" + ctx.sfx):
        raise Stop("a portal with url_suffix %s already exists" % ctx.sfx)
    changes = _page_changes(ctx)
    if changes and not s.dry_run:
        raise Stop("a page of the page set changed since its config record: %s" % changes)
    theme = ctx.dep("sp_theme", "name=" + p["theme"]["name"], "theme")
    menu = ctx.dep("sp_instance_menu", "title=" + p["portal"]["main_menu"], "menu")
    cat = ctx.dep("sc_catalog", "title=" + ctx.cat_name, "catalog")
    pages = {k: ctx.dep("sp_page", "id=" + v, "page " + v) for k, v in ctx.page_ids.items()}
    values = _portal_values(ctx, theme, menu, cat, pages)
    _, sources = _source(ctx)
    portal._begin(ctx, "portal")
    rec = {f: v for f, v, why in values if why != "left at default, not in scope" and v != ""}
    ids = {"portal": s.create("sp_portal", rec)["sys_id"], "search_sources": {}}
    for name, sid, order in sources:
        ids["search_sources"][name] = s.create("m2m_sp_portal_search_source", {"sp_portal": ids["portal"], "sp_search_source": sid, "order": order})["sys_id"]
    return ids


BUILDERS = {"theme": portal.stage_theme, "catalog": portal.stage_catalog, "menu": portal.stage_menu, "portal": stage_portal}


# ------------------------------------------------------------------------ plan --
def plan(ctx):
    """(plan markdown, theme scss) for a portal-assemble story. Read only."""
    s, p, st = ctx.snow, ctx.p, ctx.story
    rep = validate.check(st)
    if not rep.ok:
        raise Stop("Step 0 fails; run validate: " + "; ".join(rep.problems))
    scss = ctx.theme_scss()
    pages = {k: (s.one("sp_page", "id=" + v) or {}).get("sys_id", "(not built)") for k, v in ctx.page_ids.items()}
    values = _portal_values(ctx, "(theme stage)", "(menu stage)", "(catalog stage)", pages)
    menu = [(lab, kind) + (portal.menu_item_row(ctx, lab, kind, tgt, pages),) for lab, kind, tgt in (validate.parse_menu_item(i) for i in ctx.menu_items)]
    _, sources = _source(ctx)
    ref = s.one("sp_theme", "name=" + p["theme"]["reference_theme"])
    ninc = len(portal._includes(s, ref["sys_id"])[0]) if ref else 0
    ncat, nitem = len(p["catalog"]["categories"]), len(p["catalog"]["items"])
    totals = {"A theme": 1 + ninc, "B catalog": 1 + ncat + 2 * nitem, "C menu": 1 + len(menu), "D portal": 1 + len(sources)}
    L = []
    a = L.append
    a("# EPIC %d STORY %s: Phase 2 plan (not yet applied)" % (st.epic, st.number))
    a("")
    a("Portal **%s** at `/%s` on the page set of %s (prefix `%s`). Nothing below has been written. Generated by `tools/run_story.py plan` (framework portal_assemble kind)." % (
        p["portal"]["title"], ctx.sfx, ctx.pages_story.id, ctx.prefix))
    a("")
    a("Update sets: %s. **Planned totals written by me: %d** (%s). No page is created or changed." % (
        ", ".join("`%s`" % ctx.us_name(x) for x in STAGES), sum(totals.values()), ", ".join("%s %d" % kv for kv in totals.items())))
    a("")
    a("## Stage A: theme")
    a("`sp_theme` `%s`, header `%s`, `navbar_fixed` %s, %d variables from `config/%s_theme_variables.scss` (palette from this story, input border computed against the page set's bands%s), and the %d CSS include rows of `%s`." % (
        p["theme"]["name"], p["theme"]["header"], p["theme"].get("navbar_fixed", True), ctx.theme_vars(), st.id,
        ("; `$sp-tagline-color` = %s, for the hero search" % (ctx.tagline if isinstance(ctx.tagline, str) else "text")) if ctx.tagline else "", ninc, p["theme"]["reference_theme"]))
    a("")
    a("## Stage B: catalog")
    a("`sc_catalog` \"%s\"; categories %s (order 100, 200, ...); %d placeholder items, each with the notice in its description and one mandatory \"Your message\" variable. No workflow, no flow." % (
        ctx.cat_name, ", ".join('"%s"' % c for c in p["catalog"]["categories"]), nitem))
    a("")
    a("## Stage C: menu")
    a(_table(["Label", "Type", "Page", "Condition"], [(lab, kind, d.get("sp_page", ""), d.get("condition", "")) for lab, kind, d in menu]))
    a("")
    a("## Stage D: portal - every sp_portal field")
    a(_table(["Field", "Value", "From"], values))
    a("")
    a("Then %d `m2m_sp_portal_search_source` row(s): %s." % (len(sources), ", ".join("%s (order %s)" % (n, o) for n, _, o in sources) or "none"))
    a("")
    a("## Contrast (%s)" % p["identity"]["accessibility_standard"])
    tight = sorted(rep.rows, key=lambda r: r[3] / r[4])[:5]
    a("%d pairs, **all pass** (this palette on the page set's bands). Tightest: %s." % (len(rep.rows), "; ".join("%s %.2f" % (t[0], t[3]) for t in tight)))
    a("")
    a("## Rollback")
    a("Set the portal inactive, then back out the update sets in reverse (portal, menu, catalog, theme). The pages stay: %s has its own rollback." % ctx.pages_story.id)
    a("")
    return "\n".join(L), portal.scss_header(st) + "\n" + scss


def _table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    return "\n".join(out + ["| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |" for r in rows])


# ---------------------------------------------------------------------- verify --
def verify(ctx, scan=False, snapshot=None):
    s, p = ctx.snow, ctx.p
    cks = []

    def add(stage, name, ok, detail=""):
        cks.append(Check(stage, name, ok, detail))
        return ok

    pr = s.one("sp_portal", "url_suffix=" + ctx.sfx)
    th = s.one("sp_theme", "name=" + p["theme"]["name"])
    cat = s.one("sc_catalog", "title=" + ctx.cat_name)
    menu = s.one("sp_instance_menu", "title=" + p["portal"]["main_menu"])
    if not (pr and th and cat and menu):
        add("all", "records exist", False, "portal=%s theme=%s catalog=%s menu=%s" % (bool(pr), bool(th), bool(cat), bool(menu)))
        return cks
    us_count = portal_verify.us_counter(ctx)
    portal_verify.verify_theme(ctx, th, add, us_count, ctx.theme_scss(), ctx.theme_vars())
    portal_verify.verify_catalog(ctx, cat, add, us_count)
    pages = {k: (s.one("sp_page", "id=" + v) or {}).get("sys_id") for k, v in ctx.page_ids.items()}
    items = s.query("sp_rectangle_menu_item", "sp_rectangle_menu=%s^ORDERBYorder" % menu["sys_id"], 30)
    want = [validate.parse_menu_item(i) for i in ctx.menu_items]
    ok = len(items) == len(want) and all(it["active"] == "true" for it in items)
    for it, (label, kind, target) in zip(items, want):
        d = portal.menu_item_row(ctx, label, kind, target, pages)
        ok = ok and it["label"] == label and it["type"] == kind and it["sp_page"] == d.get("sp_page", "") and it["condition"] == d.get("condition", "")
    add("menu", "%d menu items in order, active, pointing at the planned pages, with the planned conditions" % len(want), ok)
    n, nm = us_count("menu")
    add("menu", "update set holds %d records" % (1 + len(want)), n == 1 + len(want), "%s: %s" % (nm, n))
    values = _portal_values(ctx, th["sys_id"], menu["sys_id"], cat["sys_id"], pages)
    bad = [f for f, v, why in values if str(pr.get(f, "")) != str(v)]
    add("portal", "all %d portal fields as planned (set, copied or left at default)" % len(values), not bad, "differs: %s" % bad if bad else "")
    add("portal", "default is false (the instance default portal is unchanged)", pr["default"] == "false")
    _, sources = _source(ctx)
    rows = s.query("m2m_sp_portal_search_source", "sp_portal=" + pr["sys_id"], 20)
    add("portal", "search sources as on the source portal: %s" % (", ".join("%s %s" % (nm_, o) for nm_, _, o in sources) or "none"),
        sorted((r["sp_search_source"], r["order"]) for r in rows) == sorted((sid, o) for _, sid, o in sources), "%d row(s)" % len(rows))
    prop = s.query("sys_properties", "name=glide.service_portal.resize_text.%s.enable_rem_conversion" % ctx.sfx, 2)
    add("portal", "platform property glide.service_portal.resize_text.%s.enable_rem_conversion exists" % ctx.sfx, len(prop) == 1)
    us = latest_update_set(s, ctx.story.id, "portal")
    entries = update_set_entries(s, us)
    ok, detail, platform = classify_portal_entries(entries, len(sources), pr.get("enable_ais") == "true")
    add("portal", "update set holds the portal, the property and %d search source row(s)%s, and nothing else" % (
        len(sources), ", plus the AI Search suggestion records the platform adds" if pr.get("enable_ais") == "true" else ""),
        ok, "%s: %s" % ((us or {}).get("name"), detail))
    if platform:
        add("portal", "platform-added AI Search suggestion records (reported, not removed; backed out with the update set)", None,
            ", ".join("%s x%d" % kv for kv in sorted(platform.items())))
    changes = _page_changes(ctx)
    add("all", "no page of %s changed since its config record" % ctx.pages_story.id, not changes, "; ".join("%s %s" % c for c in changes))
    if snapshot:
        for kind, table in (("portals", "sp_portal"), ("themes", "sp_theme"), ("catalogs", "sc_catalog")):
            now = {r["sys_id"]: r for r in portal._snap(s, table)}
            changed = [r["sys_id"] for r in snapshot[kind] if r["sys_id"] in now and (now[r["sys_id"]]["sys_updated_on"], now[r["sys_id"]]["sys_mod_count"]) != (r["sys_updated_on"], r["sys_mod_count"])]
            add("all", "no existing %s changed since the baseline" % kind, not changed, "%d before, %d now, %d changed" % (len(snapshot[kind]), len(now), len(changed)))
    else:
        add("all", "baseline comparison", None, "no snapshot saved (run 'discover' before building to enable it)")
    if scan:
        for table, sid in (("sp_portal", pr["sys_id"]), ("sp_theme", th["sys_id"])):
            pid = s.scan_point(table, sid)
            msg = "not started"
            for _ in range(15):
                r = s.progress(pid) if pid else None
                if r and str(r.get("status")) in ("2", "3", "4"):
                    msg = r.get("status_message")
                    break
                time.sleep(8)
            add("all", "Instance Scan on %s: 0 warnings, 0 errors" % table, "0 warning(s), 0 error(s)" in (msg or ""), msg)
    return cks


# ---------------------------------------------------------------------- config --
NOT_VERIFIED = {
    "theme": ["Rendered appearance: a person runs the manual checklist."],
    "catalog": ["That the items open and submit for a normal signed-in user.", "Orders create requests nobody is routed to yet, by design."],
    "menu": ["That items to signed-in pages are hidden from signed-out visitors (conditions read back, not exercised)."],
    "portal": ["Search results for this portal.", "Signed-out redirect to the login page.", "Logo and icon: blocked, left empty."]}


def write_configs(ctx, cks, root):
    s, st = ctx.snow, ctx.story
    written = []
    today = datetime.date.today().isoformat()
    for stage in STAGES:
        us = latest_update_set(s, st.id, stage)
        data = {"update_set": (us or {}).get("name"), "update_set_records": len(update_set_entries(s, us)),
                "sys_ids": {"update_set": (us or {}).get("sys_id")},
                "verified_now": [c.name + ((" (" + c.detail + ")") if c.detail and c.ok else "") for c in cks if c.ok is True and c.stage in (stage, "all")],
                "failed_checks": [c.line() for c in cks if c.ok is False and c.stage == stage],
                "not_verified": NOT_VERIFIED[stage],
                "rollback": {"strategy": "back out %s%s" % ((us or {}).get("name"), "; set the portal inactive first" if stage == "portal" else
                                                             " after the later stages (the portal references this record)")}}
        if stage == "theme":
            data["sys_ids"]["theme"] = (s.one("sp_theme", "name=" + ctx.p["theme"]["name"]) or {}).get("sys_id")
        if stage == "catalog":
            data["sys_ids"]["catalog"] = (s.one("sc_catalog", "title=" + ctx.cat_name) or {}).get("sys_id")
        if stage == "menu":
            data["sys_ids"]["menu"] = (s.one("sp_instance_menu", "title=" + ctx.p["portal"]["main_menu"]) or {}).get("sys_id")
        if stage == "portal":
            pr = s.one("sp_portal", "url_suffix=" + ctx.sfx) or {}
            data["sys_ids"]["portal"] = pr.get("sys_id")
            data["url"] = "https://<instance>.service-now.com/%s" % ctx.sfx
            data["depends_on"] = {"pages_story": ctx.pages_story.id, "pages": ctx.page_ids}
            entries = update_set_entries(s, us)
            plat = [{"table": update_entry_table(e), "record": e.get("target_name") or e.get("name")} for e in entries
                    if update_entry_table(e) in AI_SEARCH_PLATFORM_TABLES]
            if plat:
                data["platform_generated"] = {"why": "the platform seeds AI Search suggestion reader groups when a portal is inserted with "
                                                     "enable_ais true; the tools did not write them; backing out this update set removes them",
                                              "records": plat}
            data["portal_field_table"] = [{"field": f, "value": pr.get(f), "from": why} for f, _, why in _portal_values(
                ctx, "", "", "", {k: "" for k in ctx.page_ids})]
            data["rollback"]["command"] = "bin/snow update sp_portal %s '{\"inactive\":\"true\"}'" % pr.get("sys_id")
        path = Path(root) / st.config_file(stage)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# EPIC %d STORY %s, stage %s. Generated by tools/run_story.py configs on %s from the instance's current state.\n" % (st.epic, st.number, stage, today)
                        + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=200), encoding="utf-8", newline="\n")
        written.append(str(path))
    return written
