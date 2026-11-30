"""Tests for the story tools.

Offline tests always run:      python -m unittest discover -s tools/tests
Live tests also read the instance (no writes, no orders):   SNOWVIBE_LIVE=1 python -m unittest discover -s tools/tests -v
"""
import copy
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from snowvibe import assemble, attach, colour, flow, item, pages, portal, portal_verify, story, validate  # noqa: E402
from snowvibe.common import Stop  # noqa: E402
from snowvibe.snow import Snow, bash_path  # noqa: E402

LIVE = os.environ.get("SNOWVIBE_LIVE") == "1"
FIXTURE = ROOT / "tools" / "tests" / "fixtures" / "EPIC_0_STORY_001_Portal_Fixture.md"  # a valid portal story, so the tests do not depend on this repo having stories
SKELETON = ROOT / "tools" / "tests" / "fixtures" / "EPIC_0_STORY_002_Portal_Skeleton_Fixture.md"  # a valid sp_skeleton portal story
PAGES = ROOT / "tools" / "tests" / "fixtures" / "EPIC_0_STORY_003_Pages_Fixture.md"  # a valid pages story (palette from ASSEMBLE)
ASSEMBLE = ROOT / "tools" / "tests" / "fixtures" / "EPIC_0_STORY_004_Portal_Assemble_Fixture.md"  # a valid portal_assemble story on PAGES


def _parametrised(f):
    """Stories written with a params block. Older free-text stories in a repo are not tested here."""
    text = f.read_text(encoding="utf-8").replace("\r\n", "\n")
    return "```yaml\nparams:" in text


def _completed(pattern="EPIC_*.md"):
    """Completed stories from EPIC 5 on (earlier EPICs were free-text stories)."""
    out = []
    for f in (ROOT / "Completed_Stories").glob(pattern):
        m = re.match(r"EPIC_(\d+)_", f.name)
        if m and int(m.group(1)) >= 5:
            out.append(f)
    return out


def _load_tool_story(f):
    """The story, or None for a story worked by hand (no tool kind)."""
    try:
        return story.load(f)
    except story.StoryError as e:
        if "cannot tell what kind" in str(e):
            return None
        raise


ALL = sorted(f for f in list((ROOT / "Open_Stories").glob("EPIC_*.md")) + _completed() if _parametrised(f))


class Offline(unittest.TestCase):
    def test_every_story_parses_and_validates(self):
        if not ALL:
            self.skipTest("no stories in this repo yet")
        for f in ALL:
            st = _load_tool_story(f)
            if st is None:
                continue  # a story worked by hand (no tool kind), such as a one-off page; nothing for the tools to check
            r = validate.check(st)
            self.assertTrue(r.ok, "%s: %s" % (f.name, r.problems))

    def test_contrast_known_values(self):
        self.assertAlmostEqual(colour.contrast("#FFFFFF", "#000000"), 21.0, places=1)
        self.assertAlmostEqual(colour.contrast("#777777", "#FFFFFF"), 4.48, places=1)

    def test_validator_catches_a_bad_colour(self):
        st = story.load(FIXTURE)
        st.params["branding"]["palette"]["primary"] = "#CCCCCC"  # white text on a light primary fails
        self.assertFalse(validate.check(st).ok)
        st.params["branding"]["palette"]["primary"] = "not-a-colour"
        self.assertFalse(validate.check(st).ok)

    def test_validator_stops_on_unsupported_options(self):
        st = story.load(FIXTURE)
        st.params["portal"]["logo"] = {"file": "x.png", "alt_text": "x"}
        r = validate.check(st)
        self.assertTrue(any("BLOCKED" in p for p in r.problems))

    def test_theme_matches_what_was_applied(self):
        """The generated theme must equal the variables that were actually applied for the portals built from these stories."""
        done = 0
        for f in _completed("EPIC_*_STORY_001_Portal_*.md"):
            st = _load_tool_story(f)
            if st is None or st.kind != "portal":  # a hand-worked parent story, or another kind with the same name pattern
                continue
            ref = ROOT / "config" / ("%s_theme_variables.scss" % st.id)
            if not ref.exists() or st.epic < 5:
                continue
            applied = "\n".join(ref.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")[1:])
            self.assertEqual(portal.theme_scss(st), applied, f.name)
            done += 1
        if not done:
            self.skipTest("no built portal story in this repo yet")

    def test_theme_has_67_plain_hex_variables(self):
        st = story.load(FIXTURE)
        text = portal.theme_scss(st)
        self.assertNotIn("{{", text)
        self.assertNotIn("sp-rgb", text)
        self.assertEqual(len(portal.scss_vars(text)), 67)

    def test_bash_path(self):
        if os.name == "nt":
            self.assertEqual(bash_path("C:/Users/a b/x.json"), "/c/Users/a b/x.json")
            self.assertEqual(bash_path(r"D:\work\x.json"), "/d/work/x.json")

    def test_menu_item_parser(self):
        self.assertEqual(validate.parse_menu_item("Home -> home"), ("Home", "page", "home"))
        self.assertEqual(validate.parse_menu_item("Request a service -> catalog home (menu type sc)"), ("Request a service", "sc", None))
        self.assertEqual(validate.parse_menu_item("Knowledge -> kb home (menu type kb)"), ("Knowledge", "kb", None))
        self.assertEqual(validate.parse_menu_item("Requests -> stock page my_requests"), ("Requests", "page", "stock:my_requests"))

    # ------------------------------------------------------------ sp_skeleton --
    def test_skeleton_story_validates(self):
        st = story.load(SKELETON)
        self.assertEqual(validate.layout(st.params), "sp_skeleton")
        r = validate.check(st)
        self.assertTrue(r.ok, r.problems)
        self.assertTrue(any("text on band hero" in row[0] for row in r.rows), "the hero band must be in the contrast table")

    def test_band_story_is_unchanged_by_the_skeleton_layout(self):
        st = story.load(FIXTURE)
        self.assertEqual(validate.layout(st.params), "bands")
        self.assertEqual(len(portal.scss_vars(portal.theme_scss(st))), 67)
        st.params["portal"]["search_sources"] = ["Catalogs"]  # search settings belong to the skeleton layout only
        self.assertFalse(validate.check(st).ok)

    def test_skeleton_theme_adds_the_tagline_colour(self):
        st = story.load(SKELETON)
        text = portal.theme_scss(st)
        self.assertEqual(len(portal.scss_vars(text)), 68)
        self.assertIn("$sp-tagline-color: %s;" % st.params["branding"]["palette"]["text"], text)

    def test_skeleton_validator_stops(self):
        cases = [
            (("branding", "home_backgrounds"), lambda b: b.pop("hero"), "missing home band: hero"),
            (("content",), lambda c: c.update(home_sections=["hero", "security_notice", "quick_links", "widgets", "highlights"]), "home_sections"),
            (("content",), lambda c: c["widget_columns"][0].append("Login"), "not a widget the tools can place"),
            (("content",), lambda c: c["quick_links"][0].update(target="somewhere"), "target must be one of"),
            (("content",), lambda c: c["menu_items"].append("Odd -> nowhere"), "neither a new page"),
            (("skeleton",), lambda k: k.update(home_page_signed_in_only=False), "skeleton.home_page_signed_in_only"),
        ]
        for path, change, expect in cases:
            st = story.load(SKELETON)
            node = st.params
            for k in path:
                node = node[k]
            change(node)
            r = validate.check(st)
            self.assertTrue(any(expect in p for p in r.problems), "%s: %s" % (expect, r.problems))

    def test_skeleton_counts(self):
        st = story.load(SKELETON)
        home, total = portal.skeleton_counts(st.params)
        self.assertEqual(home, (5, 5, 11, 16))
        self.assertEqual(total, 54)

    def test_mirror_overrides_both_copies_of_an_option(self):
        class Fake:
            def get(self, table, sys_id):
                return {"sys_id": sys_id, "sys_class_name": table, "sys_updated_on": "x", "sp_column": "c", "order": "3",
                        "title": "My Service Requests", "table": "service_task", "filter": "active=true", "glyph": "",
                        "widget_parameters": json.dumps({"table": {"value": "service_task", "displayValue": "service_task"}, "size": {"value": "md"}})}
        table, d = portal.mirror(Fake(), {"sys_id": "1", "sys_class_name": "sp_instance_vlist"}, **portal.MY_REQUESTS)
        self.assertEqual(table, "sp_instance_vlist")
        self.assertEqual((d["title"], d["table"], d["filter"]), (portal.MY_REQUESTS["title"], "sc_req_item", portal.MY_REQUESTS["filter"]))
        self.assertNotIn("service_task", d["widget_parameters"])
        for k in ("sys_id", "sys_updated_on", "sp_column", "order", "glyph"):
            self.assertNotIn(k, d)

    # ------------------------------------------------------- pages, portal_assemble --
    def test_run_story_compiles(self):
        import py_compile
        py_compile.compile(str(ROOT / "tools" / "run_story.py"), doraise=True)

    def test_kinds_come_from_story_kind(self):
        self.assertEqual(story.load(PAGES).kind, "pages")
        self.assertEqual(story.load(ASSEMBLE).kind, "portal_assemble")
        self.assertEqual(story.load(PAGES).update_set_name(date="20260101"), "EPIC_0_STORY003-20260101-pages")
        self.assertEqual(story.load(ASSEMBLE).update_set_name(stage="menu", date="20260101"), "EPIC_0_STORY004-20260101-menu")

    def test_pages_and_assemble_validate(self):
        for f in (PAGES, ASSEMBLE):
            r = validate.check(story.load(f))
            self.assertTrue(r.ok, "%s: %s" % (f.name, r.problems))
            self.assertTrue(r.rows, "%s: no contrast table" % f.name)

    def test_pages_record_counts(self):
        p = story.load(PAGES).params
        self.assertEqual([validate.page_counts(pg) for pg in p["pages"]],
                         [(5, 5, 12, 14), (3, 3, 5, 5), (3, 3, 5, 5), (3, 3, 6, 6), (2, 2, 2, 2), (1, 1, 1, 1)])
        self.assertEqual(validate.pages_total(p), 107)

    def test_pages_validator_stops(self):
        def first(p, key):
            return [pg for pg in p["pages"] if pg["key"] == key][0]
        cases = [
            (lambda p: first(p, "help")["sections"].append({"type": "heading", "band": "content", "h1": "Again", "text": "x"}), "exactly one <h1>"),
            (lambda p: first(p, "home")["sections"][2]["links"][0].update(target="page:nowhere"), "not in this story"),
            (lambda p: first(p, "help")["sections"].append({"type": "widget_row", "band": "widgets", "columns": [["Approvals"]]}), "not public"),
            (lambda p: first(p, "plan")["sections"][0].update(band="missing"), "not in page_backgrounds"),
            (lambda p: first(p, "home")["sections"].insert(1, {"type": "carousel", "band": "hero"}), "section library"),
            (lambda p: first(p, "before_you_go")["sections"].reverse(), "security notice must be the first"),
            (lambda p: p.update(branding_source="EPIC_0_STORY_999"), "branding_source"),
        ]
        for change, expect in cases:
            st = story.load(PAGES)
            change(st.params)
            r = validate.check(st)
            self.assertTrue(any(expect in x for x in r.problems), "%s: %s" % (expect, r.problems))

    def test_assemble_validator_stops(self):
        cases = [
            (lambda p: p["depends_on"].update(page_prefix="xyz"), "page_prefix"),
            (lambda p: p["portal"].update(homepage="page:nowhere"), "is not a page of"),
            (lambda p: p["menu_items"].append("Lost -> page:nowhere"), "not in EPIC_0_STORY003"),
            (lambda p: p["portal"].update(default=True), "default portal"),
            (lambda p: p["portal"].update(login_page="landing"), "must be stock:<id>"),
            (lambda p: p["branding"]["palette"].update(secondary="#E07050"), "contrast FAIL"),
        ]
        for change, expect in cases:
            st = story.load(ASSEMBLE)
            change(st.params)
            r = validate.check(st)
            self.assertTrue(any(expect in x for x in r.problems), "%s: %s" % (expect, r.problems))

    def test_portal_update_set_classified_by_table(self):
        sid = "a" * 32

        def rows(*tables):
            return [{"name": "%s_%s" % (t, sid)} for t in tables]
        base = rows("sp_portal", "sys_properties", "m2m_sp_portal_search_source", "m2m_sp_portal_search_source")
        ai = rows(*["sys_suggestion_reader_group"] * 3 + ["m2m_sys_suggestion_reader_sys_suggestion_reader_group"] * 3)
        self.assertTrue(assemble.classify_portal_entries(base, 2, False)[0])
        ok, _, platform = assemble.classify_portal_entries(base + ai, 2, True)
        self.assertTrue(ok)
        self.assertEqual(platform, {"sys_suggestion_reader_group": 3, "m2m_sys_suggestion_reader_sys_suggestion_reader_group": 3})
        self.assertFalse(assemble.classify_portal_entries(base + ai, 2, False)[0])  # AI records without AI Search
        self.assertFalse(assemble.classify_portal_entries(base + rows("sys_script"), 2, True)[0])  # anything else
        self.assertFalse(assemble.classify_portal_entries(base[:-1], 2, True)[0])  # a search source missing
        self.assertFalse(assemble.classify_portal_entries(base + ai[:4], 2, True)[0])  # groups and links differ
        self.assertEqual(assemble.update_entry_table({"name": "m2m_sp_portal_search_source_" + sid}), "m2m_sp_portal_search_source")

    def test_menu_parser_page_targets(self):
        self.assertEqual(validate.parse_menu_item("Get help -> page:help"), ("Get help", "page", "help"))

    def test_assemble_theme_uses_the_page_bands_and_the_tagline(self):
        class NoSnow:
            dry_run = True
        ctx = assemble.Ctx(story.load(ASSEMBLE), NoSnow(), ROOT)
        text = ctx.theme_scss()
        self.assertEqual(len(portal.scss_vars(text)), 68)  # the page set uses hero_search
        self.assertEqual(ctx.page_ids["home"], "trv_home")
        self.assertFalse(ctx.page_public("home"))
        self.assertTrue(ctx.page_public("help"))
        self.assertEqual((ctx.cat_home_id, ctx.kb_home_id), ("sc_home", "kb_view2"))

    def test_menu_rows_condition_signed_in_set_pages(self):
        class OneSnow:
            dry_run = True

            def one(self, table, q):
                return {"sys_id": "S-" + q.split("=", 1)[1]}
        ctx = assemble.Ctx(story.load(ASSEMBLE), OneSnow(), ROOT)
        pages_map = {k: "P-" + k for k in ctx.page_ids}
        rows = {lab: portal.menu_item_row(ctx, lab, kind, tgt, pages_map) for lab, kind, tgt in (validate.parse_menu_item(i) for i in ctx.menu_items)}
        self.assertEqual(rows["Travel disruptions"]["condition"], 'GlideSPScriptable.canSeePage("trv_disruptions")')
        self.assertNotIn("condition", rows["Get help"])
        self.assertEqual(rows["Plan a trip"]["condition"], 'GlideSPScriptable.canSeePage("sc_home")')
        self.assertEqual(rows["My trips"]["sp_page"], "S-my_requests")

    def test_skeleton_plan_rows_name_every_difference(self):
        rows = __import__("snowvibe.docs", fromlist=["docs"]).skeleton_rows(story.load(SKELETON).params)
        text = " ".join(" ".join(r) for r in rows)
        for word in ("security notice", "Login", "sc_req_item", "scripts", "My Favorites", "highlights", "image attachment"):
            self.assertIn(word, text)

    # ------------------------------------------------------------ framework 1.3.0 --
    DESIGN_ROW = {"type": "widget_row", "band": "widgets", "columns": [
        {"size": 3, "widgets": [{"widget": "Simple List", "title": "Incidents", "table": "incident", "max": 7, "list_page": "stock:sc_home",
                                 "filter": "active=true^caller_id=javascript:gs.getUserID()^ORDERBYDESCsys_updated_on"},
                                {"widget": "Approvals", "title": "My Approvals", "max": 5}]},
        {"size": 6, "widgets": [{"widget": "Cool Clock", "title": "Time at the office", "zone": "America/Los_Angeles", "second_hand_colour": "#F0AD4E"}]},
        {"size": 3, "widgets": [{"widget": "Report", "report_title": "All Incidents by Category", "report_table": "incident"}, "custom:user-card"]}]}
    CUSTOM = {"id": "user-card", "name": "User Card", "stem": "EPIC_0_STORY003_user_card", "public": False}

    def _design(self, row=None, hero_h1=None):
        st = story.load(PAGES)
        home = [pg for pg in st.params["pages"] if pg["key"] == "home"][0]
        i = [n for n, s in enumerate(home["sections"]) if s["type"] == "widget_row"][0]
        home["sections"][i] = copy.deepcopy(row or self.DESIGN_ROW)
        st.params["custom_widgets"] = [dict(self.CUSTOM)]
        if hero_h1:
            home["sections"][0].pop("h1")
            [s for s in home["sections"] if s["type"] == "hero_search"][0]["h1"] = hero_h1
        return st, home

    def test_design_widget_row_validates_and_counts(self):
        st, home = self._design(hero_h1="Demo Travel Services")
        r = validate.check(st)
        self.assertTrue(r.ok, r.problems)
        # the 1.2 home was (5, 5, 12, 14) with 3 columns / 5 widgets in its row; now 3 columns / 5 entries, and the hero gains its hidden h1
        self.assertEqual(validate.page_counts(home), (5, 5, 12, 15))
        self.assertEqual([size for size, _ in validate.row_columns(self.DESIGN_ROW)], [3, 6, 3])
        self.assertEqual([size for size, _ in validate.row_columns({"columns": [["A"], ["B"], ["C"]]})], [4, 4, 4])  # the 1.2 form

    def test_design_widget_row_stops(self):
        def row(change):
            r = copy.deepcopy(self.DESIGN_ROW)
            change(r)
            return r
        cases = [
            (row(lambda r: r["columns"][1].update(size=5)), "adding up to 12"),
            (row(lambda r: r["columns"].append(["KB News"])), "lists of names or all {size, widgets}"),
            (row(lambda r: r["columns"][2]["widgets"].append("custom:nowhere")), "not declared in custom_widgets"),
            (row(lambda r: r["columns"][1]["widgets"][0].update(zone="Pacific Time")), "IANA time zone"),
            (row(lambda r: r["columns"][2]["widgets"][0].pop("report_table")), "Report needs report_table"),
            (row(lambda r: r["columns"][0]["widgets"][0].update(max=500)), "max must be 1 to 50"),
            (row(lambda r: r["columns"][0]["widgets"][0].update(list_page="page:help")), "list_page must be stock:<id>"),
            (row(lambda r: r["columns"][0]["widgets"].append({"widget": "Carousel", "title": "x"})), "not in the section library"),
        ]
        for r, expect in cases:
            st, _ = self._design(r)
            rep = validate.check(st)
            self.assertTrue(any(expect in x for x in rep.problems), "%s: %s" % (expect, rep.problems))
        st, _ = self._design()
        help_ = [pg for pg in st.params["pages"] if pg["key"] == "help"][0]
        help_["sections"].append({"type": "widget_row", "band": "widgets", "columns": [{"size": 12, "widgets": ["custom:user-card"]}]})
        self.assertTrue(any("not public, so it cannot sit on the public page" in x for x in validate.check(st).problems))
        st, _ = self._design(hero_h1=True)
        self.assertTrue(any("text of the visually hidden <h1>" in x for x in validate.check(st).problems))

    def test_design_entries_build_the_widgets_own_options(self):
        class NoSnow:
            dry_run = True
        ctx = pages.Ctx(story.load(PAGES), NoSnow(), ROOT)
        ctx.reports[("All Incidents by Category", "incident")] = {"sys_id": "r" * 32, "title": "All Incidents by Category"}
        widgets = {n: {"sys_id": n[:4]} for n in ("Simple List", "Approvals", "Cool Clock", "Report", "custom:user-card")}
        stock = {"sc_home": {"sys_id": "p" * 32, "id": "sc_home"}}
        built = [pages._entry(ctx, widgets, stock, {}, e) for _, items in validate.row_columns(self.DESIGN_ROW) for e in items]
        tables = [t for t, _ in built]
        self.assertEqual(tables, ["sp_instance_vlist", "sp_instance", "sp_instance", "sp_instance", "sp_instance"])
        vl, appr, clock, rep, custom = (p for _, p in built)
        self.assertEqual((vl["table"], vl["maximum_entries"], vl["sp_page"], vl["roles"]), ("incident", "7", "p" * 32, ctx.roles))
        self.assertEqual(json.loads(vl["widget_parameters"])["list_page"]["value"], "p" * 32)
        self.assertEqual(json.loads(appr["widget_parameters"]), {"portal": {"value": "true", "displayValue": "true"},
                                                                 "max_number_of_elements_shown_on_the_list": {"value": "5", "displayValue": "5"}})
        self.assertEqual(clock["title"], "Time at the office")
        self.assertEqual({k: v["value"] for k, v in json.loads(clock["widget_parameters"]).items()}, {"zone": "America/Los_Angeles", "c_color": "#F0AD4E"})
        self.assertEqual(json.loads(rep["widget_parameters"])["report_id"], {"value": "r" * 32, "displayValue": "All Incidents by Category"})
        self.assertEqual(custom["sp_widget"], "cust")
        # verify reads the same options back
        for (t, p), e in zip(built, [e for _, items in validate.row_columns(self.DESIGN_ROW) for e in items]):
            if t == "sp_instance":
                self.assertTrue(pages._entry_ok(ctx, widgets, stock, e, dict(p)), e["widget"])

    def test_custom_widget_package_round_trip(self):
        from snowvibe import widgets as custom_mod
        import xml.etree.ElementTree as ET
        files = {"template": "<div>{{c.data.name}}</div>\n", "css": ".x { color: $text-color; }\n", "client_script": "api.controller = function () {};\n",
                 "script": "(function () { data.name = gs.getUserDisplayName(); })();\n", "option_schema": "[]\n"}
        ext = {"template": "template.html", "css": "style.scss", "client_script": "client.js", "script": "server.js", "option_schema": "option_schema.json"}
        cw = dict(self.CUSTOM)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            d = tmp / "src" / "widgets"
            d.mkdir(parents=True)
            for f, text in files.items():
                (d / ("%s.%s" % (cw["stem"], ext[f]))).write_text(text, encoding="utf-8", newline="\n")
            meta = {"table": "sp_widget", "fields": {"id": cw["id"], "name": cw["name"], "public": False, "description": "(STORY-003) test"},
                    "files": {f: "%s.%s" % (cw["stem"], e) for f, e in ext.items()}}
            (d / (cw["stem"] + ".meta.json")).write_text(json.dumps(meta), encoding="utf-8")

            class FakeSnow:
                dry_run, rows = True, []

                def query(self, table, q, n):
                    return list(self.rows)
            st, _ = self._design()
            ctx = pages.Ctx(st, FakeSnow(), tmp)
            out, lines = custom_mod.package(ctx)
            self.assertEqual(out.name, "%s.update_set.xml" % custom_mod.us_name(st))
            rec = ET.fromstring(ET.parse(out).getroot().find("sys_update_xml").findtext("payload"))[0]
            for f, text in files.items():
                self.assertEqual(rec.findtext(f), text, f)
            self.assertEqual((rec.findtext("id"), rec.findtext("public")), ("user-card", "false"))
            ctx.snow.rows = [dict({c.tag: c.text or "" for c in rec})]
            self.assertEqual(custom_mod.compare(ctx.snow, tmp, cw)[1], [])  # imported as packaged: equal
            ctx.snow.rows[0]["script"] = "edited on the instance"
            self.assertEqual(custom_mod.compare(ctx.snow, tmp, cw)[1], ["script"])
            self.assertIn("UPDATES the existing widget", custom_mod.package(ctx)[1][0])  # reuses the instance sys_id
            meta["fields"]["public"] = True
            (d / (cw["stem"] + ".meta.json")).write_text(json.dumps(meta), encoding="utf-8")
            with self.assertRaises(Stop):
                custom_mod.package(ctx)  # the sidecar disagrees with the story

    def test_tagline_colour_sets_the_theme_and_is_checked_on_the_hero_band(self):
        class NoSnow:
            dry_run = True
        st = story.load(ASSEMBLE)
        hero = story.load(PAGES).params["page_backgrounds"]["hero"]
        st.params["theme"]["tagline_colour"] = st.params["branding"]["palette"]["text"]
        self.assertTrue(validate.check(st).ok)
        self.assertTrue(any(r[0].startswith("tagline tagline_colour on band hero") for r in validate.check(st).rows))
        st.params["theme"]["tagline_colour"] = hero  # invisible on its own band
        self.assertTrue(any("contrast FAIL hero tagline" in x for x in validate.check(st).problems))
        st.params["theme"]["tagline_colour"] = "#ABC"
        self.assertTrue(any("tagline_colour must be a 6-digit hex" in x for x in validate.check(st).problems))
        st = story.load(ASSEMBLE)
        st.params["theme"]["tagline_colour"] = "#111111"
        ctx = assemble.Ctx(st, NoSnow(), ROOT)
        self.assertIn("$sp-tagline-color: #111111;", ctx.theme_scss())
        self.assertEqual(len(portal.scss_vars(ctx.theme_scss())), 68)

    def test_flow_body_is_fixed_approver_with_no_leaks(self):
        donor = _donor()
        mine = {"id": "f" * 32, "name": "Request Cash Order Approval Flow", "internalName": "request_cash_order_approval_flow", "description": "EPIC 9 STORY 003: cash"}
        body = flow.build_body(donor, mine, "a" * 32, "Pat Approver", "Approval required for cash order request", "Request Cash Order Approval Flow")
        inputs = {i["name"]: i for i in body["actionInstances"][0]["inputs"]}
        self.assertEqual(inputs["approval_conditions"]["value"], "ApprovesAnyU[{{static.%s}}]OrRejectsAnyU[{{static.%s}}]" % ("a" * 32, "a" * 32))
        self.assertFalse(any(i["scriptActive"] for i in inputs.values()))
        self.assertEqual(flow.shape_problems(dict(donor, status="published", active=True)), [])
        with self.assertRaises(Stop):  # a body that still carries the model's wording must be refused
            flow.build_body(donor, dict(mine, name="Request Spare Parts Approval Flow"), "a" * 32, "Pat", "Approval required for cash order request", "Request Cash Order Approval Flow")

    def test_flow_shape_rejects_script_mode(self):
        d = _donor()
        d["actionInstances"][0]["inputs"][0]["scriptActive"] = True
        self.assertTrue(flow.shape_problems(d))

    def test_leak_guard_ignores_json_keys_and_longer_words(self):
        """A model called '... Order ...' must not trip on the JSON key "order" or on the word "ordered" in a new description."""
        donor = dict(_donor(), name="Request Branch Cash Order Approval Flow")
        mine = {"id": "f" * 32, "name": "Request Claims Visit Approval Flow", "internalName": "request_claims_visit_approval_flow",
                "description": "EPIC 9 STORY 003: when a claims visit request is ordered, send it for approval.", "order": "1"}
        body = flow.build_body(donor, mine, "a" * 32, "Pat", "Approval required for claims visit request", "Request Claims Visit Approval Flow")
        self.assertEqual(len(body["actionInstances"]), 1)
        # but the model's own words, as whole words in a value, are still refused
        with self.assertRaises(Stop):
            flow.build_body(donor, dict(mine, description="send this cash request for approval"), "a" * 32, "Pat", "Approval required for claims visit request", "Request Claims Visit Approval Flow")

    def test_flow_resume_needs_a_draft(self):
        """build(resume=True) refuses to run unless exactly one draft flow with the name exists."""
        class FakeSnow:
            dry_run = False
            def query(self, table, q, limit=100):
                return {"sc_cat_item": [{"sys_id": "i", "flow_designer_flow": "", "workflow": "", "sc_catalogs": ""}],
                        "sys_hub_flow": []}.get(table, [])
            def log(self, *a): pass
        class Story:
            id, epic, number = "EPIC_9_STORY003", 9, "003"
            params = {"item_name": "x", "flow": {"name": "F", "internal_name": "f", "priority": "MEDIUM", "run_as": "user", "description_text": "d"},
                      "approval": {"reason": "r", "approver_user_name": "u"}}
        ctx = flow.Ctx.__new__(flow.Ctx)
        ctx.story, ctx.snow, ctx.root, ctx.p = Story, FakeSnow(), ROOT, Story.params
        ctx.flow, ctx.reason, ctx.approver_name, ctx.item_name = Story.params["flow"], "r", "u", "x"
        with self.assertRaises(Stop):
            flow.build(ctx, resume=True)


def _donor():
    ui = "11111111-1111-1111-1111-111111111111"
    pill = "{{static.%s}}" % ("b" * 32)
    inputs = [{"name": n, "value": v, "displayValue": v, "scriptActive": False} for n, v in (
        ("record", "{{Service Catalog_1.request_item}}"), ("table", "sc_req_item"), ("approval_reason", "Approval required for spare parts request"),
        ("approval_field", "approval"), ("journal_field", "approval_history"),
        ("approval_conditions", "ApprovesAnyU[%s]OrRejectsAnyU[%s]" % (pill, pill)))]
    cache = [{"name": "Service Catalog_1.request_item", "label": "Trigger - Service Catalog Requested Item Record", "usedInstances": {ui: ["record"]}},
             {"name": pill, "label": "Someone", "usedInstances": {ui: ["approval_conditions"]}}]
    return {"name": "Request Spare Parts Approval Flow", "status": "published", "active": True,
            "triggerInstances": [{"id": "t", "name": "Service Catalog"}],
            "actionInstances": [{"id": "a", "name": "Ask For Approval", "uiUniqueIdentifier": ui, "inputs": inputs, "order": "1", "parent": ""}],
            "flowLogicInstances": [], "subFlowInstances": [], "label_cache": cache}


@unittest.skipUnless(LIVE, "set SNOWVIBE_LIVE=1 to run the read-only tests against the instance")
class Live(unittest.TestCase):
    """Read only. These re-verify stories that were already built, so a pass proves the tools see the instance as it is."""

    @classmethod
    def setUpClass(cls):
        cls.snow = Snow(ROOT)
        cls.snow.auth_test()

    def _built(self, kind):
        out = []
        for f in _completed():
            st = _load_tool_story(f)
            if st and st.kind == kind:
                out.append(st)
        return out

    def _run(self, st, mod, **kw):
        ctx = (portal.Ctx if st.kind == "portal" else mod.Ctx)(st, self.snow, ROOT)
        fn = portal_verify.verify if st.kind == "portal" else mod.verify
        return fn(ctx, **kw)

    def test_built_pages_and_assembled_portals_verify(self):
        for kind, mod in (("pages", pages), ("portal_assemble", assemble)):
            for st in self._built(kind):
                cks = self._run(st, mod)
                self.assertEqual([c.line() for c in cks if c.ok is False], [], st.id)

    def test_dry_run_pages_build_writes_the_planned_record_count(self):
        """Rehearse an open pages story whose names are free; the writes must equal validate.pages_total."""
        src = [f for f in ALL if f.parent.name == "Open_Stories" and getattr(_load_tool_story(f), "kind", None) == "pages"]
        if not src:
            self.skipTest("no open pages story to rehearse")
        st = story.load(src[0])
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "config" / "images").mkdir(parents=True)
            for i in (st.params.get("illustrations") or {}).get("items") or []:
                (tmp / i["file"]).write_text("<svg xmlns='http://www.w3.org/2000/svg'/>", encoding="utf-8")
            snow = Snow(ROOT, dry_run=True, log=lambda *_: None)
            ctx = pages.Ctx(st, snow, tmp)
            pages.build(ctx)
            made = [w for w in snow.writes if w[0] != "us create"]
            self.assertEqual(len(made), validate.pages_total(st.params))

    def test_built_portals_verify(self):
        for st in self._built("portal"):
            cks = self._run(st, None)
            self.assertEqual([c.line() for c in cks if c.ok is False], [], st.id)

    def test_built_items_verify(self):
        for st in self._built("item"):
            cks = self._run(st, item)
            self.assertEqual([c.line() for c in cks if c.ok is False], [], st.id)

    def test_built_flows_verify(self):
        for st in self._built("flow"):
            cks = self._run(st, flow)
            self.assertEqual([c.line() for c in cks if c.ok is False], [], st.id)

    def test_built_attachments_verify(self):
        for st in self._built("attach"):
            cks = self._run(st, attach)
            self.assertEqual([c.line() for c in cks if c.ok is False], [], st.id)

    def test_dry_run_portal_build_writes_the_planned_record_counts(self):
        """Rehearse all five stages of a story whose names are free; the write counts must equal the plan (bands: 65 for 3 items; sp_skeleton: 77)."""
        src = [f for f in ALL if f.parent.name == "Open_Stories" and getattr(_load_tool_story(f), "kind", None) == "portal"]
        if not src:
            self.skipTest("no open portal story to rehearse")
        st = story.load(src[0])
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "config" / "images").mkdir(parents=True)
            for _, f in [(Path(i["file"]).name, i["file"]) for i in st.params["branding"]["illustrations"]["items"]]:
                (tmp / f).write_text("<svg xmlns='http://www.w3.org/2000/svg'/>", encoding="utf-8")
            snow = Snow(ROOT, dry_run=True, log=lambda *_: None)
            ctx = portal.Ctx(st, snow, tmp)
            ctx.root = tmp
            p = st.params
            want = {"theme": 3, "catalog": 1 + len(p["catalog"]["categories"]) + 2 * len(p["catalog"]["items"]),
                    "pages": portal.skeleton_counts(p)[1] if ctx.skeleton else 47, "menu": 1 + len(p["content"]["menu_items"]),
                    "portal": 1 + len(p["portal"].get("search_sources") or [])}
            for stage in portal.STAGES:
                before = len(snow.writes)
                portal.BUILDERS[stage](ctx)
                made = [w for w in snow.writes[before:] if w[0] != "us create"]
                self.assertEqual(len(made), want[stage], "%s stage wrote %d, plan says %d" % (stage, len(made), want[stage]))


if __name__ == "__main__":
    unittest.main()
