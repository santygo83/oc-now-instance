"""Phase 4 for a portal story: verify from data. Read only (plus Instance Scan requests when scan=True)."""
import re
import time
import xml.dom.minidom
from pathlib import Path

from . import portal, validate
from .common import Check
from .portal import SECURITY, scss_vars


def _norm(t):
    return (t or "").replace("\r", "").rstrip("\n")


def verify(ctx, scan=False, snapshot=None):
    s, p, sfx = ctx.snow, ctx.p, ctx.sfx
    cks = []

    def add(stage, name, ok, detail=""):
        cks.append(Check(stage, name, ok, detail))
        return ok

    pr = s.one("sp_portal", "url_suffix=" + sfx)
    th = s.one("sp_theme", "name=" + p["theme"]["name"])
    cat = s.one("sc_catalog", "title=" + ctx.cat_name)
    menu = s.one("sp_instance_menu", "title=" + p["portal"]["main_menu"])
    if not (pr and th and cat and menu):
        add("all", "records exist", False, "portal=%s theme=%s catalog=%s menu=%s" % (bool(pr), bool(th), bool(cat), bool(menu)))
        return cks
    cat_id = cat["sys_id"]

    us_count = us_counter(ctx)
    verify_theme(ctx, th, add, us_count, ctx.theme_scss(), portal.theme_var_count(ctx.story))
    verify_catalog(ctx, cat, add, us_count)

    # ------------------------------------------------------------------ pages --
    pg = {k: s.one("sp_page", "id=" + v) for k, v in ctx.page_ids.items()}
    if ctx.skeleton:
        _verify_pages_skeleton(ctx, pg, add, us_count)
    else:
        _verify_pages_bands(ctx, pg, add, us_count)

    # ------------------------------------------------------------------- menu --
    items = s.query("sp_rectangle_menu_item", "sp_rectangle_menu=%s^ORDERBYorder" % menu["sys_id"], 20)
    want = [validate.parse_menu_item(i) for i in p["content"]["menu_items"]]
    pages = {k: (v or {}).get("sys_id") for k, v in pg.items()}
    ok = len(items) == len(want) and all(it["active"] == "true" for it in items)
    for it, (label, kind, target) in zip(items, want):
        d = portal.menu_item_row(ctx, label, kind, target, pages)
        ok = ok and it["label"] == label and it["type"] == kind and it["sp_page"] == d.get("sp_page", "") and it["condition"] == d.get("condition", "")
    add("menu", "%d menu items in order, active, pointing at the right pages, with the planned conditions" % len(want), ok)
    n, nm = us_count("menu")
    add("menu", "update set holds %d records" % (1 + len(want)), n == 1 + len(want), "%s: %s" % (nm, n))

    # ----------------------------------------------------------------- portal --
    stock = {k: (s.one("sp_page", "id=" + p["portal"][k]) or {}).get("sys_id") for k in ("login_page", "notfound_page", "catalog_home_page", "catalog_category_home_page")}
    kb = (s.one("sp_page", "id=" + p["portal"]["kb_home_page"]) or {}).get("sys_id") if p["portal"].get("kb_home_page") else ""
    app, sources = portal.search_settings(ctx)
    exp = {"title": p["portal"]["title"], "theme": th["sys_id"], "homepage": (pg["home"] or {}).get("sys_id"), "sp_rectangle_menu": menu["sys_id"],
           "kb_knowledge_page": kb, "login_page": stock["login_page"], "notfound_page": stock["notfound_page"], "sc_catalog": cat_id,
           "sc_catalog_page": stock["catalog_home_page"], "sc_category_page": stock["catalog_category_home_page"], "search_application": app}
    bad = [k for k, v in exp.items() if pr[k] != v]
    add("portal", "every portal field as planned", not bad, "differs: %s" % bad if bad else "")
    empty = ("logo", "logo_alt_text", "icon", "dark_theme", "kb_knowledge_base", "css_variables") + (() if app else ("search_application",))
    add("portal", "%s left empty" % ", ".join(e.replace("_", " ") for e in empty), all(pr[k] == "" for k in empty))
    rows = s.query("m2m_sp_portal_search_source", "sp_portal=" + pr["sys_id"], 20)
    got = sorted((r["sp_search_source"], r["order"]) for r in rows)
    add("portal", "search sources: %s" % (", ".join("%s %s" % (k, v[1]) for k, v in sources.items()) or "none"), got == sorted(sources.values()),
        "%d row(s)" % len(rows))
    prop = s.query("sys_properties", "name=glide.service_portal.resize_text.%s.enable_rem_conversion" % sfx, 2)
    add("portal", "platform property glide.service_portal.resize_text.%s.enable_rem_conversion exists" % sfx, len(prop) == 1)
    n, nm = us_count("portal")
    add("portal", "update set holds the portal, the property and %d search source row(s) (%d records)" % (len(sources), 2 + len(sources)),
        n == 2 + len(sources), "%s: %s" % (nm, n))

    # --------------------------------------------------------------- baseline --
    if snapshot:
        for kind, table in (("portals", "sp_portal"), ("themes", "sp_theme"), ("catalogs", "sc_catalog")):
            now = {r["sys_id"]: r for r in portal._snap(s, table)}
            before = {r["sys_id"]: r for r in snapshot[kind]}
            changed = [k for k, v in before.items() if k in now and (now[k]["sys_updated_on"] != v["sys_updated_on"] or now[k]["sys_mod_count"] != v["sys_mod_count"])]
            add("all", "no existing %s changed since the baseline" % kind, not changed,
                "%d before, %d now, %d changed" % (len(before), len(now), len(changed)))
        if ctx.skeleton and snapshot.get("skeleton"):
            now = {r["sys_id"]: r for r in portal.skeleton_snapshot(s, p["skeleton"]["source_portal"])}
            before = snapshot["skeleton"]
            changed = [r["table"] for r in before if r["sys_id"] not in now or now[r["sys_id"]]["sys_updated_on"] != r["sys_updated_on"]
                       or now[r["sys_id"]]["sys_mod_count"] != r["sys_mod_count"]]
            add("all", "the skeleton portal /%s, its home page, menu and search sources are unchanged" % p["skeleton"]["source_portal"], not changed,
                "%d records compared, %d changed %s" % (len(before), len(changed), changed or ""))
    else:
        add("all", "baseline comparison", None, "no snapshot saved (run 'discover' before building to enable it)")

    if scan:
        for table, sid in (("sp_portal", pr["sys_id"]), ("sp_theme", th["sys_id"]), ("sp_page", pg["home"]["sys_id"] if pg["home"] else None)):
            if not sid:
                continue
            pid = s.scan_point(table, sid)
            msg = "not started"
            for _ in range(14):
                r = s.progress(pid) if pid else None
                if r and str(r.get("status")) in ("2", "3", "4"):
                    msg = r.get("status_message")
                    break
                time.sleep(8)
            ok = msg is not None and ("0 warning(s), 0 error(s)" in msg)
            add("all", "Instance Scan on %s" % table, ok if table != "sp_page" else (ok or "0 error(s)" in (msg or "")),
                msg + (" (a 'public page' finding on the home page is expected)" if table == "sp_page" else ""))
    return cks



def us_counter(ctx):
    """us_count(stage) -> (records in the story's update set for that stage, its name)."""
    s = ctx.snow

    def us_count(stage):
        rows = s.query("sys_update_set", "nameSTARTSWITH%s-^nameENDSWITH-%s" % (ctx.story.id, stage), 5)
        if len(rows) != 1:
            return None, "found %d update sets" % len(rows)
        return len(s.query("sys_update_xml", "update_set=" + rows[0]["sys_id"], 500)), rows[0]["name"]
    return us_count


def verify_theme(ctx, th, add, us_count, scss, nv):
    """The theme checks every portal kind shares: header, generated variables, includes, stylesheet errors, update set."""
    s, p = ctx.snow, ctx.p
    hdr = s.one("sp_header_footer", "name=" + p["theme"]["header"])
    add("theme", "header, footer, fixed navbar", th["header"] == (hdr or {}).get("sys_id") and th["footer"] == "" and
        th["navbar_fixed"] == str(bool(p["theme"].get("navbar_fixed", True))).lower(),
        "header=%s footer=%r navbar_fixed=%s" % (th["header"][:8], th["footer"], th["navbar_fixed"]))
    live = _norm(th["css_variables"])
    add("theme", "live css_variables identical to the generated theme", live == _norm(scss))
    names = [n for n in re.findall(r"^\$([a-z0-9-]+):", live, re.M)]
    add("theme", "%d variables, no duplicates, no design-token wrappers" % nv, len(names) == nv and len(set(names)) == nv and "sp-rg" not in live,
        "%d variables, %d distinct" % (len(names), len(set(names))))
    ref = s.one("sp_theme", "name=" + p["theme"]["reference_theme"])
    if ref:
        css, js = portal._includes(s, ref["sys_id"])
        mine = {r["sp_css_include"] for r in s.query("m2m_sp_theme_css_include", "sp_theme=" + th["sys_id"], 50)}
        add("theme", "same CSS includes as %s, no JS includes" % ref["name"], mine == set(css) and
            not s.query("m2m_sp_theme_js_include", "sp_theme=" + th["sys_id"], 5), "%d css include(s)" % len(mine))
        missing = portal._include_vars(s, css) - scss_vars(live)
        add("theme", "every variable the stock includes reference is defined", not missing, "missing: %s" % (sorted(missing) or "none"))
    add("theme", "no stylesheet errors in the system log (last 24 h)", not s.query("syslog", "messageLIKEscss^sys_created_on>=javascript:gs.hoursAgoStart(24)", 5))
    n, nm = us_count("theme")
    add("theme", "update set holds the 3 theme records", n == 3, "%s: %s" % (nm, n))



def verify_catalog(ctx, cat, add, us_count):
    """The catalog checks every portal kind shares: catalog, categories, placeholder items, availability rows, update set."""
    s, p, cat_id = ctx.snow, ctx.p, cat["sys_id"]
    add("catalog", "catalog active", cat["active"] == "true")
    code = portal._type_code(s, "Multi Line Text")
    cats = {}
    for i, c in enumerate(p["catalog"]["categories"], 1):
        r = s.one("sc_category", "sc_catalog=%s^title=%s" % (cat_id, c))
        cats[c] = r
        add("catalog", "category '%s' (order %d, Default renderer, active)" % (c, i * 100),
            bool(r) and r["order"] == str(i * 100) and r["active"] == "true" and r["homepage_renderer"] == "Default")
    for it in p["catalog"]["items"]:
        r = s.one("sc_cat_item", "sc_catalogs=%s^name=%s" % (cat_id, it["name"]))
        if not r:
            add("catalog", "item '%s' exists in the new catalog" % it["name"], False)
            continue
        ok = (r["active"] == "true" and r["category"] == (cats.get(it["category"]) or {}).get("sys_id") and r["workflow"] == ""
              and r["flow_designer_flow"] == "" and r["roles"] == "" and r["description"] == "<p>%s</p>" % ctx.notice)
        add("catalog", "item '%s': active, right category, no workflow/flow/roles, notice in description" % it["name"], ok)
        v = s.query("item_option_new", "cat_item=" + r["sys_id"], 10)
        add("catalog", "item '%s': exactly one variable your_message (type %s, mandatory, notice as help text)" % (it["name"], code),
            len(v) == 1 and v[0]["name"] == "your_message" and v[0]["type"] == code and v[0]["mandatory"] == "true" and v[0]["help_text"] == ctx.notice)
        add("catalog", "item '%s': no 'available for' rows" % it["name"], not s.query("sc_cat_item_user_criteria_mtom", "sc_cat_item=" + r["sys_id"], 5))
    nno = s.query("sc_cat_item_user_criteria_no_mtom", "sc_cat_item.sc_catalogs=" + cat_id, 20)
    crit = sorted({r["user_criteria"] for r in nno})
    names = [(s.get("user_criteria", c) or {}).get("name") for c in crit]
    add("catalog", "automatic 'not available for' rows (instance default; reported, not removed)", None, "%d row(s), user criteria %s" % (len(nno), names))
    ni, nc = len(p["catalog"]["items"]), len(p["catalog"]["categories"])
    n, nm = us_count("catalog")
    add("catalog", "update set holds %d records (%d written + %d platform generated)" % (1 + nc + 2 * ni + 2 + 2 * ni, 1 + nc + 2 * ni, 2 + 2 * ni),
        n == 1 + nc + 2 * ni + 2 + 2 * ni, "%s: %s" % (nm, n))


def _counts(s, pid):
    return (len(s.query("sp_container", "sp_page=" + pid, 50)), len(s.query("sp_row", "sp_container.sp_page=" + pid, 100)),
            len(s.query("sp_column", "sp_row.sp_container.sp_page=" + pid, 100)), len(s.query("sp_instance", "sp_column.sp_row.sp_container.sp_page=" + pid, 100)))


def _images(ctx, add):
    s = ctx.snow
    for name, f in ctx.images:
        img = s.one("db_image", "name=" + name)
        att = s.query("sys_attachment", "table_name=db_image^table_sys_id=%s" % img["sys_id"], 3) if img else []
        add("pages", "image %s uploaded as image/svg+xml" % name, len(att) == 1 and att[0]["content_type"] == "image/svg+xml")
        try:
            xml.dom.minidom.parse(str(ctx.root / f))
            add("pages", "local file %s is well-formed XML" % f, True)
        except Exception as e:
            add("pages", "local file %s is well-formed XML" % f, False, str(e)[:80])


def _security_first(ctx, pg):
    s, first = ctx.snow, []
    for k in ("home", "help"):
        if pg[k]:
            c1 = s.query("sp_container", "sp_page=%s^order=1" % pg[k]["sys_id"], 1)
            ins = s.query("sp_instance", "sp_column.sp_row.sp_container=" + c1[0]["sys_id"], 5) if c1 else []
            first.append(any(ctx.p["content"]["security_text"] in i["widget_parameters"] for i in ins))
    return first == [True, True]


def _html_checks(ctx, add, markers):
    s, sfx = ctx.snow, ctx.sfx
    inst = s.query("sp_instance", "sp_column.sp_row.sp_container.sp_page.idSTARTSWITH%s_" % sfx, 200)
    wp = [i["widget_parameters"] for i in inst]
    add("pages", "%d HTML instances carry [CUSTOMER TO SUPPLY] text" % markers, sum("CUSTOMER TO SUPPLY" in x for x in wp) == markers)
    add("pages", "inline styles: 1 white-text wrapper on the dark band + 3 image width rules, nothing else",
        sum(("color:" + ctx.pal["navbar_text"]) in x for x in wp) == 1 and sum("max-width:100%" in x for x in wp) == 3 and sum("style=" in x for x in wp) == 4)
    add("pages", "3 stored <img> tags", sum("<img" in x for x in wp) == 3)


def _verify_pages_bands(ctx, pg, add, us_count):
    s, p = ctx.snow, ctx.p
    expect = {"home": (6, 6, 9, 9), "help": (1, 2, 2, 2), "accessibility_statement": (1, 1, 1, 1)}
    for k, e in expect.items():
        r = pg[k]
        if not r:
            add("pages", "page %s exists" % ctx.page_ids[k], False)
            continue
        got = _counts(s, r["sys_id"])
        add("pages", "%s: public, published, containers/rows/columns/instances = %s" % (ctx.page_ids[k], "/".join(map(str, e))),
            r["public"] == "true" and r["draft"] == "false" and r["roles"] == "" and got == e, "got %s" % "/".join(map(str, got)))
    if pg["home"]:
        cont = s.query("sp_container", "sp_page=%s^ORDERBYorder" % pg["home"]["sys_id"], 10)
        want = [ctx.bands[k].upper() for k in p["content"]["home_sections"]]
        got = [c["background_color"].upper() for c in cont]
        add("pages", "six home bands: colours match the parameters, all container-fluid", got == want and all(c["width"] == "container-fluid" for c in cont),
            "got %s" % " ".join(got))
        _html_checks(ctx, add, 8)
        add("pages", "security notice is the first section on the home and help pages", _security_first(ctx, pg))
    wid = portal._widgets(s, check_public=False)
    add("pages", "widgets on the public pages are public", all((s.get("sp_widget", i) or {}).get("public") == "true" for i in wid.values()))
    _images(ctx, add)
    n, nm = us_count("pages")
    add("pages", "update set holds the 47 page and image records", n == 47, "%s: %s" % (nm, n))


def _verify_pages_skeleton(ctx, pg, add, us_count):
    s, p = ctx.snow, ctx.p
    home_counts, total = portal.skeleton_counts(p)
    signed_in = p["skeleton"].get("home_page_signed_in_only", True)
    expect = {"home": (home_counts, not signed_in), "help": ((1, 2, 2, 2), True), "accessibility_statement": ((1, 1, 1, 1), True)}
    for k, (e, public) in expect.items():
        r = pg[k]
        if not r:
            add("pages", "page %s exists" % ctx.page_ids[k], False)
            continue
        got = _counts(s, r["sys_id"])
        add("pages", "%s: %s, published, containers/rows/columns/instances = %s" % (ctx.page_ids[k], "public" if public else "signed-in only", "/".join(map(str, e))),
            r["public"] == str(public).lower() and r["draft"] == "false" and r["roles"] == "" and got == e, "got %s" % "/".join(map(str, got)))
    if not pg["home"]:
        return
    cont = s.query("sp_container", "sp_page=%s^ORDERBYorder" % pg["home"]["sys_id"], 10)
    want = [ctx.bands[k].upper() for k in p["content"]["home_sections"]]
    got = [c["background_color"].upper() for c in cont]
    add("pages", "%d home bands: colours match the parameters, all container-fluid" % len(want), got == want and all(c["width"] == "container-fluid" for c in cont),
        "got %s" % " ".join(got))

    # the home page tree: widget per column, in order, as the plan describes
    def widget(q):
        return (s.one("sp_widget", q) or {}).get("sys_id")
    html, link = widget("name=HTML^sys_scope=global"), widget("name=Icon Link^sys_scope=global")
    plan = [[[html]], [[widget("name=Homepage Search^sys_scope=global")]], [[link], [link], [link]],
            [[widget(validate.SKELETON_WIDGETS[n]) for n in col] for col in p["content"]["widget_columns"]], [[html], [html], [html]]]
    tree = []
    for c in cont:
        cols = []
        for r in s.query("sp_row", "sp_container=%s^ORDERBYorder" % c["sys_id"], 10):
            for k in s.query("sp_column", "sp_row=%s^ORDERBYorder" % r["sys_id"], 10):
                cols.append([i["sp_widget"] for i in sorted(s.query("sp_instance", "sp_column=" + k["sys_id"], 20), key=portal._order_key)])
        tree.append(cols)
    add("pages", "home page tree: security notice, hero search, 3 quick links, widget row %s, 3 highlights"
        % "/".join(str(len(c)) for c in p["content"]["widget_columns"]), tree == plan)
    hero = s.query("sp_instance_ais", "sp_column.sp_row.sp_container=" + cont[1]["sys_id"], 3) if len(cont) > 1 else []
    add("pages", "hero search titled '%s'" % p["content"]["hero_tagline"], len(hero) == 1 and hero[0]["title"] == p["content"]["hero_tagline"])
    kb = (s.one("sp_page", "id=" + p["portal"]["kb_home_page"]) or {}).get("sys_id")
    cc = (s.one("sp_page", "id=" + p["portal"]["catalog_category_home_page"]) or {}).get("sys_id")
    target = {"catalog category home page": cc, "kb home page": kb, "help": (pg["help"] or {}).get("sys_id")}
    tiles = s.query("sp_instance_link", "sp_column.sp_row.sp_container=" + cont[2]["sys_id"], 5) if len(cont) > 2 else []
    tiles = {t["title"]: t for t in tiles}
    ok = len(tiles) == 3
    for q in p["content"]["quick_links"]:
        t = tiles.get(q["title"]) or {}
        ok = ok and t.get("glyph") == q["glyph"] and t.get("short_description") == q["description"] and t.get("sp_page") == target[q["target"]] and t.get("type") == "page"
    add("pages", "3 quick links: titles, glyphs, descriptions and target pages as planned", ok)
    lists = s.query("sp_instance_vlist", "sp_column.sp_row.sp_container.sp_page=" + pg["home"]["sys_id"], 5)
    mine = [l for l in lists if l["title"] == portal.MY_REQUESTS["title"]]
    add("pages", "'%s' lists %s with the requested-for-me filter, and nothing points at service_task" % (portal.MY_REQUESTS["title"], portal.MY_REQUESTS["table"]),
        len(mine) == 1 and mine[0]["table"] == portal.MY_REQUESTS["table"] and mine[0]["filter"] == portal.MY_REQUESTS["filter"]
        and "service_task" not in mine[0]["widget_parameters"])
    _html_checks(ctx, add, 7)
    add("pages", "security notice is the first section on the home and help pages", _security_first(ctx, pg))
    add("pages", "the HTML widget on the public help and accessibility pages is public", (s.get("sp_widget", html) or {}).get("public") == "true")
    _images(ctx, add)
    n, nm = us_count("pages")
    add("pages", "update set holds the %d page and image records" % total, n == total, "%s: %s" % (nm, n))
