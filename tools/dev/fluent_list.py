"""(EPIC 20 STORY 001) Summarise what a Fluent build would install: records per table, deletes, and anything outside the app scope.

Usage: python -I tools/dev/fluent_list.py fluent/hcnis
"""
import collections
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

app = Path(sys.argv[1])
scope_id = json.loads((app / "now.config.json").read_text(encoding="utf-8"))["scopeId"]
counts, deletes, foreign, unreadable = collections.Counter(), [], [], []
for f in sorted((app / "dist").rglob("*.xml")):
    folder = f.parent.name
    if "update" not in folder and "unload" not in folder:
        continue
    demo = "demo" in folder
    try:
        root = ET.parse(f).getroot()
    except ET.ParseError as e:
        unreadable.append("%s: %s" % (f.name, e))
        continue
    for rec in root:
        action = rec.get("action", "")
        counts[rec.tag + ("  (demo data)" if demo else "")] += 1
        if "delete" in action.lower():
            deletes.append("%s %s" % (rec.tag, f.name))
        scope = rec.findtext("sys_scope")
        if scope and scope != scope_id:
            foreign.append("%s %s scope=%s" % (rec.tag, f.name, scope))
print("--- records an install would send (table: count)")
for table, n in sorted(counts.items()):
    print("  %-34s %d" % (table, n))
print("total records: %d | deletes: %d | outside the app scope: %d | unreadable files: %d" % (sum(counts.values()), len(deletes), len(foreign), len(unreadable)))
for line in deletes + foreign + unreadable:
    print("  !", line)
