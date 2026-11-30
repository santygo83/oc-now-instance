"""Catalog item story: a category, an item and its variables in an existing catalog, reusing a validation rule."""
import re

from .common import Check, Stop, diff_snapshot, latest_update_set, scan_and_wait, snapshot, update_set_entries

TYPE_LABEL = {"select": "Select Box", "text": "Single Line Text", "text_rule": "Single Line Text",
              "multi_line": "Multi Line Text", "date": "Date", "checkbox": "CheckBox"}


class Ctx:
    def __init__(self, story, snow, root):
        self.story, self.snow, self.root = story, snow, root
        p = self.p = story.params
        self.cat_name = p["catalog"]["name"]
        self.category = p["category"]
        self.item = p["item"]
        self.notice = p["item"]["notice"]
        self.vars = p["variables"]
        self.cur = p.get("currency", "")

    def text(self, s):
        return (s or "").replace("{params.item.notice}", self.notice).replace("{params.currency}", self.cur)

    def catalog(self):
        rows = self.snow.query("sc_catalog", "title=" + self.cat_name, 3)
        if len(rows) != 1:
            raise Stop("expected exactly one catalog named '%s', found %d" % (self.cat_name, len(rows)))
        return rows[0]

    def rule(self):
        """The validation rule: by name when given, otherwise the one whose regex equals the parameter exactly.
        All rules are compared in code: never put '^' in an encoded query value (it is the query separator)."""
        rules = self.snow.query("question_regex", "", 500)
        want = self.p["amount_rule"]["regex"]
        named = self.p["amount_rule"].get("reuse_existing_rule_name")
        hits = [r for r in rules if (r["name"] == named if named else r["regex"] == want)]
        if named and hits and hits[0]["regex"] != want:
            raise Stop("rule '%s' exists but its regex is %r, not %r" % (named, hits[0]["regex"], want))
        if len(hits) != 1:
            raise Stop("expected exactly one existing validation rule with regex %s, found %d. Creating one needs approval "
                       "(question_regex write): create it by hand and re-run." % (want, len(hits)))
        if hits[0]["active"] != "true":
            raise Stop("validation rule '%s' is inactive" % hits[0]["name"])
        return hits[0], len(rules)

    def type_code(self, label):
        rows = self.snow.query("sys_choice", "name=question^element=type^inactive=false^label=" + label, 3)
        if len(rows) != 1:
            raise Stop("no unique variable type labelled '%s'" % label)
        return rows[0]["value"]


def discover(ctx):
    s = ctx.snow
    out = []
    add = out.append
    add("##### 1. PREFLIGHT #####")
    add(s.auth_test().strip())
    add("pinned update set: %s (will not be reused)" % (s.us_current() or {}).get("name"))
    cat = ctx.catalog()
    add("catalog '%s': %s active=%s" % (ctx.cat_name, cat["sys_id"], cat["active"]))
    cats = s.query("sc_category", "sc_catalog=" + cat["sys_id"], 50)
    add("categories in the catalog: %s" % ", ".join("%s (order %s)" % (c["title"], c["order"]) for c in cats))
    mine = [c for c in cats if c["title"] == ctx.category["title"]]
    add("category '%s' in this catalog: %s" % (ctx.category["title"], "exists, will be reused" if mine else "free, will be created"))
    taken = s.query("sc_cat_item", "sc_catalogs=%s^name=%s" % (cat["sys_id"], ctx.item["name"]), 3)
    add("item '%s' in this catalog: %s" % (ctx.item["name"], "EXISTS (%d)" % len(taken) if taken else "free"))
    elsewhere = s.query("sc_cat_item", "name=" + ctx.item["name"], 10)
    add("same item name in any catalog: %d" % len(elsewhere))
    rule, nrules = ctx.rule()
    add("validation rule: '%s' (%s) regex %s, %d rules compared" % (rule["name"], rule["sys_id"], rule["regex"], nrules))
    add("variable type codes: " + ", ".join("%s=%s" % (t, ctx.type_code(l)) for t, l in sorted({(v["type"], TYPE_LABEL[v["type"]]) for v in ctx.vars})))
    allow = set((ctx.root / ".snow" / "allowlist.txt").read_text(encoding="utf-8").split())
    need = "sc_category sc_cat_item item_option_new question_choice".split()
    add("allowlist: %s" % ("covered" if set(need) <= allow else "MISSING %s" % sorted(set(need) - allow)))
    add("existing items in this catalog (shape): %s" % ", ".join("%s (access_type=%s)" % (i["name"], i["access_type"]) for i in s.query("sc_cat_item", "sc_catalogs=" + cat["sys_id"], 10)))
    add("automatic 'not available for' rows on this catalog's items: %d" % len(s.query("sc_cat_item_user_criteria_no_mtom", "sc_cat_item.sc_catalogs=" + cat["sys_id"], 20)))
    portals = s.query("sp_portal", "sc_catalog=" + cat["sys_id"], 5)
    snap = {"catalogs": snapshot(s, "sc_catalog"), "items": snapshot(s, "sc_cat_item", "sc_catalogs=" + cat["sys_id"]),
            "categories": snapshot(s, "sc_category", "sc_catalog=" + cat["sys_id"]), "rules": snapshot(s, "question_regex"),
            "portals": snapshot(s, "sp_portal", "sc_catalog=" + cat["sys_id"])}
    add("baseline saved: %d catalogs, %d items, %d categories, %d rules, %d portal(s) using this catalog" % tuple(
        len(snap[k]) for k in ("catalogs", "items", "categories", "rules", "portals")))
    add("")
    add("RESULT: %s" % ("name clash" if taken else "ready to plan"))
    return out, snap


def build(ctx, stage=None):
    s = ctx.snow
    cat = ctx.catalog()
    rule, _ = ctx.rule()
    if s.query("sc_cat_item", "sc_catalogs=%s^name=%s" % (cat["sys_id"], ctx.item["name"]), 2):
        raise Stop("item '%s' already exists in catalog '%s'" % (ctx.item["name"], ctx.cat_name))
    codes = {t: ctx.type_code(l) for t, l in {(v["type"], TYPE_LABEL[v["type"]]) for v in ctx.vars}}
    existing = s.query("sc_category", "sc_catalog=%s^title=%s" % (cat["sys_id"], ctx.category["title"]), 3)
    name = ctx.story.update_set_name()
    s.log("--- update set %s" % name)
    s.us_create(name)
    ids = {"catalog": cat["sys_id"], "rule": rule["sys_id"], "variables": {}}
    if existing:
        ids["category"] = existing[0]["sys_id"]
    else:
        ids["category"] = s.create("sc_category", {"title": ctx.category["title"], "sc_catalog": cat["sys_id"], "order": str(ctx.category["order"]),
                                                   "homepage_renderer": "Default", "active": "true"})["sys_id"]
    item = s.create("sc_cat_item", {"name": ctx.item["name"], "short_description": ctx.item["short_description"],
                                    "description": "<p>%s</p>" % ctx.notice, "sc_catalogs": cat["sys_id"], "category": ids["category"],
                                    "active": "true" if ctx.item.get("active", True) else "false"})
    ids["item"] = item["sys_id"]
    for v in ctx.vars:
        d = {"cat_item": ids["item"], "name": v["name"], "question_text": ctx.text(v["label"]), "type": codes[v["type"]],
             "order": str(v["order"]), "mandatory": str(bool(v["mandatory"])).lower(), "active": "true"}
        if v.get("help_text"):
            d["help_text"] = ctx.text(v["help_text"])
            d["show_help"] = "true"
        if v["type"] == "text_rule":
            d["validate_regex"] = rule["sys_id"]
        q = s.create("item_option_new", d)["sys_id"]
        ids["variables"][v["name"]] = q
        for i, text in enumerate(v.get("choices") or [], 1):
            s.create("question_choice", {"question": q, "text": text, "value": text, "order": str(i * 100)})
    return ids


def verify(ctx, scan=False, snapshot_before=None):
    s = ctx.snow
    cks = []

    def add(name, ok, detail=""):
        cks.append(Check("item", name, ok, detail))

    cat = ctx.catalog()
    cat_id = cat["sys_id"]
    item = s.one("sc_cat_item", "sc_catalogs=%s^name=%s" % (cat_id, ctx.item["name"]))
    if not item:
        add("item exists in the catalog", False)
        return cks
    category = s.one("sc_category", "sc_catalog=%s^title=%s" % (cat_id, ctx.category["title"]))
    add("category '%s' in the catalog, order %s, Default renderer, active" % (ctx.category["title"], ctx.category["order"]),
        bool(category) and category["order"] == str(ctx.category["order"]) and category["homepage_renderer"] == "Default" and category["active"] == "true")
    add("item active, in the category, with no legacy workflow and no role restriction",
        item["active"] == "true" and item["category"] == (category or {}).get("sys_id") and item["workflow"] == "" and item["roles"] == "",
        "access_type=%s" % item["access_type"])
    if item["flow_designer_flow"]:
        add("flow on the item", None, "a flow is attached (expected once the attach story has run); this story attached none")
    else:
        add("no flow on the item", True)
    add("description is the notice", item["description"] == "<p>%s</p>" % ctx.notice)
    rule, _ = ctx.rule()
    rows = s.query("item_option_new", "cat_item=%s^ORDERBYorder" % item["sys_id"], 50)
    add("exactly %d variables" % len(ctx.vars), len(rows) == len(ctx.vars), "found %d" % len(rows))
    for v, r in zip(ctx.vars, rows):
        want = (v["name"], ctx.text(v["label"]), ctx.type_code(TYPE_LABEL[v["type"]]), str(v["order"]), str(bool(v["mandatory"])).lower())
        got = (r["name"], r["question_text"], r["type"], r["order"], r["mandatory"])
        ok = want == got
        if v["type"] == "text_rule":
            ok = ok and r["validate_regex"] == rule["sys_id"]
        if v.get("help_text"):
            ok = ok and r["help_text"] == ctx.text(v["help_text"]) and r["show_help"] == "true"
        ch = s.query("question_choice", "question=%s^ORDERBYorder" % r["sys_id"], 50)
        want_ch = [(c, c, str((i + 1) * 100)) for i, c in enumerate(v.get("choices") or [])]
        ok = ok and [(c["text"], c["value"], c["order"]) for c in ch] == want_ch
        add("variable %s: label, type, order, mandatory, help text, rule and choices as specified" % v["name"], ok)
    add("validation rule used: '%s' regex %s (read back, not exercised in a form)" % (rule["name"], rule["regex"]), rule["regex"] == ctx.p["amount_rule"]["regex"])
    add("item-to-catalog and item-to-category links created (1 each)",
        len(s.query("sc_cat_item_catalog", "sc_cat_item=" + item["sys_id"], 5)) == 1 and len(s.query("sc_cat_item_category", "sc_cat_item=" + item["sys_id"], 5)) == 1)
    add("no 'available for' rows", not s.query("sc_cat_item_user_criteria_mtom", "sc_cat_item=" + item["sys_id"], 5))
    no = s.query("sc_cat_item_user_criteria_no_mtom", "sc_cat_item=" + item["sys_id"], 5)
    names = [(s.get("user_criteria", r["user_criteria"]) or {}).get("name") for r in no]
    add("automatic 'not available for' row (instance default; reported, not removed)", None, "%d row(s): %s" % (len(no), names))
    us = latest_update_set(s, ctx.story.id)
    n = len(update_set_entries(s, us))
    nch = sum(len(v.get("choices") or []) for v in ctx.vars)
    base = 1 + len(ctx.vars) + nch + 2
    add("update set holds the records (%d with the category, %d if it already existed)" % (base + 1, base), n in (base, base + 1), "%s: %d" % ((us or {}).get("name"), n))
    if snapshot_before:
        for k, table, q in (("catalogs", "sc_catalog", ""), ("items", "sc_cat_item", "sc_catalogs=" + cat_id), ("categories", "sc_category", "sc_catalog=" + cat_id),
                            ("rules", "question_regex", ""), ("portals", "sp_portal", "sc_catalog=" + cat_id)):
            changed = diff_snapshot(snapshot_before[k], snapshot(s, table, q))
            add("no existing %s changed since the baseline" % k, not changed, "%d changed" % len(changed))
    else:
        add("baseline comparison", None, "no snapshot saved (run 'discover' before building to enable it)")
    if scan:
        msg = scan_and_wait(s, "sc_cat_item", item["sys_id"])
        add("Instance Scan on the item", msg is not None and "0 warning(s), 0 error(s), and 0 finding(s)" in msg, msg or "not started")
    return cks
