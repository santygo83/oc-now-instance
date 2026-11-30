"""Custom widgets of a pages story (framework 1.3.0).

A custom widget's code lives in src/widgets/<stem>.* with a <stem>.meta.json sidecar (fields, and which file holds
which sp_widget field). bin/snow does not write sp_widget, so the 'package' step turns those files into an update set
XML under imports/ that a person loads, previews and commits. Discovery and build then STOP unless the widget on the
instance equals src/ field for field; verify checks it again.
"""
import datetime
import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from .common import Stop

CODE_FIELDS = ("template", "css", "client_script", "script", "option_schema")


def _src(root, cw):
    """(meta, {field: text}) for one custom_widgets entry, checked against the story."""
    base = Path(root) / "src" / "widgets"
    mp = base / (cw["stem"] + ".meta.json")
    if not mp.exists():
        raise Stop("custom widget %s: %s is missing (write the widget in src/widgets first)" % (cw["id"], mp.relative_to(root)))
    meta = json.loads(mp.read_text(encoding="utf-8"))
    f = meta.get("fields") or {}
    want = {"id": cw["id"], "name": cw["name"], "public": cw["public"]}
    diff = ["%s %r (story says %r)" % (k, f.get(k), v) for k, v in want.items() if f.get(k) != v]
    if diff:
        raise Stop("custom widget %s: %s differs from the story: %s" % (cw["id"], mp.name, ", ".join(diff)))
    if set(meta.get("files") or {}) != set(CODE_FIELDS):
        raise Stop("custom widget %s: %s must map exactly %s to files" % (cw["id"], mp.name, ", ".join(CODE_FIELDS)))
    files = {}
    for field, name in meta["files"].items():
        if not name.startswith(cw["stem"] + "."):
            raise Stop("custom widget %s: %s does not carry the stem %s" % (cw["id"], name, cw["stem"]))
        path = base / name
        if not path.exists():
            raise Stop("custom widget %s: %s is missing" % (cw["id"], path.relative_to(root)))
        files[field] = path.read_text(encoding="utf-8")
    json.loads(files["option_schema"] or "[]")  # must parse
    return meta, files


def record(root, cw, sys_id):
    """The sp_widget record the update set writes, as {field: text}."""
    meta, files = _src(root, cw)
    f = meta["fields"]
    rec = {"sys_id": sys_id, "sys_class_name": "sp_widget", "id": f["id"], "name": f["name"], "description": f.get("description", ""),
           "public": str(f["public"]).lower(), "roles": f.get("roles", ""), "data_table": f.get("data_table", "sp_instance"),
           "controller_as": f.get("controller_as", "c"), "has_preview": str(f.get("has_preview", False)).lower()}
    rec.update(files)
    return rec


def compare(snow, root, cw):
    """(instance record or None, [fields that differ from src/])."""
    meta, files = _src(root, cw)
    rows = snow.query("sp_widget", "id=" + cw["id"], 2)
    if len(rows) != 1:
        return None, ["%d widgets with id %s" % (len(rows), cw["id"])]
    w = rows[0]
    diff = [k for k, v in files.items() if (w.get(k) or "") != v]
    if w.get("name") != cw["name"]:
        diff.append("name")
    if w.get("public") != str(cw["public"]).lower():
        diff.append("public")
    return w, diff


def us_name(story, date=None):
    return story.update_set_name(date=date) + "-widgets"


def package(ctx):
    """Write imports/<update set>.update_set.xml holding every custom widget. Reads the instance only to reuse the
    sys_id of a widget that already exists (so the update set updates it instead of adding a second one)."""
    root, st = ctx.root, ctx.story
    us = us_name(st)
    out, lines = root / "imports" / ("%s.update_set.xml" % us), []

    def sid(seed):
        return hashlib.md5((us + seed).encode()).hexdigest()

    recs = []
    for cw in ctx.custom:
        have = ctx.snow.query("sp_widget", "id=" + cw["id"], 2)
        if len(have) > 1:
            raise Stop("custom widget %s: %d widgets carry that id on the instance; a person removes the extra one" % (cw["id"], len(have)))
        wid = have[0]["sys_id"] if have else hashlib.md5(("sp_widget:" + cw["id"]).encode()).hexdigest()
        recs.append(record(root, cw, wid))
        lines.append("widget %-24s %s sys_id %s; files %s.*" % (cw["id"], "UPDATES the existing widget," if have else "new,", wid, cw["stem"]))

    xml = ET.Element("unload", unload_date=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    rs = ET.SubElement(xml, "sys_remote_update_set", action="INSERT_OR_UPDATE")
    rus = sid("remote_update_set")
    desc = "%s: custom widgets %s, generated from src/widgets by tools/run_story.py package. %d record(s)." % (
        st.id, ", ".join(c["id"] for c in ctx.custom), len(recs))
    for k, v in [("application", "global"), ("application_name", "Global"), ("application_scope", "global"), ("description", desc), ("name", us),
                 ("remote_sys_id", sid("remote_sys_id")), ("state", "loaded"), ("sys_class_name", "sys_remote_update_set"), ("sys_id", rus)]:
        ET.SubElement(rs, k).text = v
    rs.find("application").set("display_value", "Global")
    for fields in recs:
        rec = ET.Element("sp_widget", action="INSERT_OR_UPDATE")
        for k, v in fields.items():
            ET.SubElement(rec, k).text = v
        ru = ET.Element("record_update", table="sp_widget")
        ru.append(rec)
        ux = ET.SubElement(xml, "sys_update_xml", action="INSERT_OR_UPDATE")
        for k, v in [("action", "INSERT_OR_UPDATE"), ("application", "global"), ("category", "customer"), ("name", "sp_widget_%s" % fields["sys_id"]),
                     ("payload", '<?xml version="1.0" encoding="UTF-8"?>' + ET.tostring(ru, encoding="unicode")), ("remote_update_set", rus),
                     ("replace_on_upgrade", "false"), ("sys_id", sid("ux" + fields["sys_id"])), ("target_name", fields["name"]), ("type", "Widget"),
                     ("update_domain", "global")]:
            ET.SubElement(ux, k).text = v
        ux.find("application").set("display_value", "Global")
        ux.find("remote_update_set").set("display_value", us)
    ET.indent(xml, space="  ")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text('<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(xml, encoding="unicode") + "\n", encoding="utf-8", newline="\n")

    # read it back: well-formed, one entry per widget, every payload equals its record and the src/ files
    back = ET.parse(out).getroot()
    uxs = back.findall("sys_update_xml")
    if len(uxs) != len(recs):
        raise Stop("package: wrote %d entries, expected %d" % (len(uxs), len(recs)))
    want = {r["sys_id"]: r for r in recs}
    for ux in uxs:
        got = ET.fromstring(ux.findtext("payload"))[0]
        if {c.tag: (c.text or "") for c in got} != want[got.findtext("sys_id")]:
            raise Stop("package: the payload for %s does not read back equal" % got.findtext("id"))
    lines.append("wrote %s: well-formed, %d widget record(s), every payload reads back equal to src/" % (out.relative_to(root), len(recs)))
    lines.append("NEXT (a person): System Update Sets > Retrieved Update Sets > Import Update Set from XML > %s, then Preview and Commit. "
                 "Then re-run discover: it STOPs until the widget on the instance equals src/." % out.name)
    return out, lines
