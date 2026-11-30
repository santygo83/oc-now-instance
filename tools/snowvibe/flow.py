"""Approval flow story: a Flow Designer flow (Service Catalog trigger + one Ask For Approval) built from a model flow.

The flow header is drafted through the Table API and the body is published through the processflow API.
Nothing is attached to the item here; the attach story does that.
"""
import base64
import copy
import json
import re
import uuid

from .common import Check, Stop, diff_snapshot, latest_update_set, scan_and_wait, snapshot, update_set_entries

FIXED_APPROVER = re.compile(r"^ApprovesAnyU\[\{\{static\.[0-9a-f]{32}\}\}\]OrRejectsAnyU\[\{\{static\.[0-9a-f]{32}\}\}\]$")
COMMON_WORDS = {"request", "approval", "flow", "the", "for"}


class Ctx:
    def __init__(self, story, snow, root):
        self.story, self.snow, self.root = story, snow, root
        p = self.p = story.params
        self.flow = p["flow"]
        self.reason = p["approval"]["reason"]
        self.approver_name = p["approval"]["approver_user_name"]
        self.item_name = p["item_name"]

    def item(self):
        rows = self.snow.query("sc_cat_item", "name=" + self.item_name, 5)
        if len(rows) != 1:
            raise Stop("expected exactly one catalog item named '%s', found %d" % (self.item_name, len(rows)))
        return rows[0]

    def approver(self):
        rows = self.snow.query("sys_user", "user_name=%s^active=true" % self.approver_name, 3)
        if len(rows) != 1:
            raise Stop("approver '%s' is not exactly one active user (found %d)" % (self.approver_name, len(rows)))
        return rows[0]


def get_flow(snow, flow_id):
    req = {"batch_request_id": "g", "enforce_order": True, "rest_requests": [{
        "id": "g", "method": "GET", "url": "/api/now/processflow/flow/" + flow_id,
        "headers": [{"name": "Accept", "value": "application/json"}], "exclude_response_headers": True}]}
    res = snow.batch(req, raw=True, read_only=True)
    body = (res[0].get("body") or {}) if res else {}
    data = (body.get("result") or {}).get("data")
    if not data:
        raise Stop("could not read flow %s through the Flow Designer API (status %s)" % (flow_id, res[0].get("status_code") if res else "?"))
    return data


def shape_problems(data):
    """Empty list when the flow has exactly the model shape: one Service Catalog trigger, one Ask For Approval with a fixed approver."""
    bad = []
    if data.get("status") != "published" or not data.get("active"):
        bad.append("not published and active")
    trig = [t.get("name") for t in data.get("triggerInstances", [])]
    acts = data.get("actionInstances", [])
    if trig != ["Service Catalog"]:
        bad.append("trigger is %s" % trig)
    if [a.get("name") for a in acts] != ["Ask For Approval"]:
        bad.append("actions are %s" % [a.get("name") for a in acts])
    if data.get("flowLogicInstances") or data.get("subFlowInstances"):
        bad.append("has logic or subflow steps")
    for a in acts:
        for i in a.get("inputs", []):
            if i.get("scriptActive"):
                bad.append("input %s is in script mode" % i.get("name"))
            if i.get("name") == "approval_conditions" and not FIXED_APPROVER.match(i.get("value") or ""):
                bad.append("approver is not a fixed user value")
    return bad


def find_models(ctx):
    """Published, active flows with exactly the model shape, newest first. Returns [(record, data)]."""
    s = ctx.snow
    wanted = ctx.p.get("model_flow", {}).get("name")
    if wanted:
        rows = s.query("sys_hub_flow", "name=%s^status=published^active=true" % wanted, 3)
    else:
        rows = s.query("sys_hub_flow", "status=published^active=true^type=flow^nameLIKEApproval Flow^ORDERBYDESCsys_created_on", 25)
    out = []
    for r in rows:
        try:
            data = get_flow(s, r["sys_id"])
        except Stop:
            continue
        if not shape_problems(data):
            out.append((r, data))
    return out


def discover(ctx):
    s = ctx.snow
    out = []
    add = out.append
    add("##### 1. PREFLIGHT #####")
    add(s.auth_test().strip())
    add("pinned update set: %s (will not be reused)" % (s.us_current() or {}).get("name"))
    item = ctx.item()
    add("item '%s': %s active=%s flow=%r workflow=%r" % (ctx.item_name, item["sys_id"], item["active"], item["flow_designer_flow"], item["workflow"]))
    if item["flow_designer_flow"] or item["workflow"]:
        add("PROBLEM: the item already has a flow or workflow")
    n1 = len(s.query("sys_hub_flow", "name=" + ctx.flow["name"], 3))
    n2 = len(s.query("sys_hub_flow", "internal_name=" + ctx.flow["internal_name"], 3))
    add("flow name '%s': %s | internal name %s: %s" % (ctx.flow["name"], "free" if not n1 else "EXISTS", ctx.flow["internal_name"], "free" if not n2 else "EXISTS"))
    appr = ctx.approver()
    add("approver %s: %s (%s) active, locked_out=%s" % (ctx.approver_name, appr["name"], appr["sys_id"], appr["locked_out"]))
    allow = set((ctx.root / ".snow" / "allowlist.txt").read_text(encoding="utf-8").split())
    add("allowlist sys_hub_flow: %s" % ("covered" if "sys_hub_flow" in allow else "MISSING (add only after approval)"))
    models = find_models(ctx)
    add("")
    add("##### 2. MODEL FLOW #####")
    if not models:
        add("PROBLEM: no published flow has exactly the required shape")
    for i, (r, d) in enumerate(models):
        add("%s %s (%s) created %s" % ("USE  " if i == 0 else "other", r["name"], r["sys_id"], r["sys_created_on"]))
    flows = snapshot(s, "sys_hub_flow", "status=published^active=true^type=flow")
    snap = {"flows": flows, "items": snapshot(s, "sc_cat_item", "sc_catalogs=" + (item["sc_catalogs"] or "").split(",")[0] if item["sc_catalogs"] else "")}
    add("baseline saved: %d published flows, %d items in the item's catalog" % (len(snap["flows"]), len(snap["items"])))
    add("")
    problems = n1 or n2 or item["flow_designer_flow"] or item["workflow"] or not models
    add("RESULT: %s" % ("fix the problems above" if problems else "ready to plan"))
    return out, snap


def build_body(donor, mine, approver_id, approver_label, reason, new_name):
    """The publish body: the model's trigger and action with new ids, the approver and reason replaced, every input out of script mode."""
    F = mine["id"]

    def set_in(inputs, name, value, display=None):
        for x in inputs:
            if x["name"] == name:
                x["value"] = value
                x["displayValue"] = value if display is None else display
                return
        raise Stop("model action has no input called " + name)

    data = copy.deepcopy(mine)
    trig = copy.deepcopy(donor["triggerInstances"][0])
    trig["id"] = uuid.uuid4().hex
    trig["flowSysId"] = F
    data["triggerInstances"] = [trig]
    afa = copy.deepcopy([a for a in donor["actionInstances"] if a["name"] == "Ask For Approval"][0])
    ui = str(uuid.uuid4())
    afa["id"], afa["flowSysId"], afa["uiUniqueIdentifier"], afa["order"], afa["parent"] = uuid.uuid4().hex, F, ui, "1", ""
    pill = "{{static.%s}}" % approver_id
    set_in(afa["inputs"], "record", "{{Service Catalog_1.request_item}}", "")
    set_in(afa["inputs"], "table", "sc_req_item", "Requested Item")
    set_in(afa["inputs"], "approval_reason", reason)
    set_in(afa["inputs"], "approval_field", "approval", "approval")
    set_in(afa["inputs"], "journal_field", "approval_history", "approval_history")
    set_in(afa["inputs"], "approval_conditions", "ApprovesAnyU[%s]OrRejectsAnyU[%s]" % (pill, pill))
    for x in afa["inputs"]:  # a script-mode leftover overrides the fixed approver
        x["scriptActive"] = False
        x.pop("script", None)
        x.pop("scriptAsJsonString", None)
    data["actionInstances"], data["flowLogicInstances"], data["subFlowInstances"] = [afa], [], []
    by_name = {c["name"]: c for c in donor["label_cache"]}
    rec = copy.deepcopy(by_name["Service Catalog_1.request_item"])
    rec["usedInstances"] = {ui: ["record"]}
    appr = copy.deepcopy(by_name.get(pill) or {"name": pill, "label": approver_label, "reference": "sys_user", "reference_display": "User",
                                                 "type": "reference", "base_type": "reference", "attributes": {}})
    appr["usedInstances"] = {ui: ["approval_conditions"]}
    data["label_cache"] = [rec, appr]
    data["labelCacheAsJsonString"] = json.dumps(data["label_cache"])
    data["status"], data["isPublished"], data["masterSnapshotId"] = "draft", False, ""
    # nothing of the model's own wording may survive. Only text VALUES count, matched as whole words: a JSON key such as
    # "order" or a longer word such as "ordered" is not the model's wording.
    text = "\n".join(_strings(data)).lower()
    old_reason = next(i["value"] for i in donor["actionInstances"][0]["inputs"] if i["name"] == "approval_reason")
    if old_reason and old_reason.lower() != reason.lower() and old_reason.lower() in text:
        raise Stop("the model's approval reason survived in the new body")
    new_words = set(re.findall(r"[a-z]{4,}", (new_name + " " + reason).lower())) | COMMON_WORDS
    leaked = [w for w in set(re.findall(r"[a-z]{4,}", donor["name"].lower())) - new_words if re.search(r"\b%s\b" % re.escape(w), text)]
    if leaked:
        raise Stop("model wording leaked into the new body: %s" % sorted(leaked))
    return data


def _strings(obj):
    """Every string value in a nested structure (never the keys)."""
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _strings(v)


def build(ctx, stage=None, resume=False):
    """Build and publish the flow. With resume=True, finish a build that stopped after the draft header was created:
    the existing draft is reused (nothing is duplicated or deleted) and only the publish is done."""
    s = ctx.snow
    item = ctx.item()
    if item["flow_designer_flow"] or item["workflow"]:
        raise Stop("item '%s' already has a flow or workflow" % ctx.item_name)
    existing = s.query("sys_hub_flow", "name=" + ctx.flow["name"], 3) + s.query("sys_hub_flow", "internal_name=" + ctx.flow["internal_name"], 3)
    if resume:
        drafts = {r["sys_id"]: r for r in existing}
        if len(drafts) != 1 or list(drafts.values())[0]["status"] != "draft":
            raise Stop("--resume needs exactly one draft flow named '%s' (found %d record(s))" % (ctx.flow["name"], len(drafts)))
        us = latest_update_set(s, ctx.story.id)
        cur = s.us_current()
        if not us or not cur or cur.get("sys_id") != us["sys_id"]:
            raise Stop("--resume needs this story's update set pinned (%s)" % (us or {}).get("name"))
    elif existing:
        raise Stop("a flow named '%s' / %s already exists" % (ctx.flow["name"], ctx.flow["internal_name"]))
    appr = ctx.approver()
    models = find_models(ctx)
    if not models:
        raise Stop("no published flow has exactly the required shape to use as a model")
    model, donor = models[0]
    s.log("model flow: %s (%s)" % (model["name"], model["sys_id"]))
    header = {"name": ctx.flow["name"], "description": "EPIC %d STORY %s: %s" % (ctx.story.epic, ctx.story.number, ctx.p["flow"]["description_text"]),
              "type": "flow", "status": "draft", "active": "false", "flow_priority": ctx.flow["priority"], "run_as": ctx.flow["run_as"],
              "access": "public", "callable_by_client_api": "false"}
    if resume:
        flow = list(drafts.values())[0]
        s.log("resuming in update set %s with the existing draft flow %s (no new records)" % (us["name"], flow["sys_id"]))
    else:
        name = ctx.story.update_set_name()
        s.log("--- update set %s" % name)
        s.us_create(name)
        flow = s.create("sys_hub_flow", header)
    if s.dry_run:
        mine = copy.deepcopy(donor)
        mine["id"], mine["name"], mine["internalName"], mine["description"] = flow["sys_id"], ctx.flow["name"], ctx.flow["internal_name"], header["description"]
    else:
        mine = get_flow(s, flow["sys_id"])
    if mine.get("internalName") != ctx.flow["internal_name"]:
        raise Stop("the platform derived internal name %r, not %r. Fix flow.internal_name in the story. The draft flow %s exists; "
                   "delete it in Flow Designer before retrying." % (mine.get("internalName"), ctx.flow["internal_name"], flow["sys_id"]))
    body = build_body(donor, mine, appr["sys_id"], appr["name"], ctx.reason, ctx.flow["name"])
    if any(i.get("scriptActive") for a in body["actionInstances"] for i in a["inputs"]):
        raise Stop("an input is in script mode; stopping before publish")
    s.log("body check: 1 trigger, 1 action, 0 logic, 0 script-mode inputs")
    req = {"batch_request_id": "pub", "enforce_order": True, "rest_requests": [{
        "id": "snap", "method": "POST", "url": "/api/now/processflow/flow/%s/snapshot" % flow["sys_id"],
        "headers": [{"name": "Content-Type", "value": "application/json"}, {"name": "Accept", "value": "application/json"}],
        "body": base64.b64encode(json.dumps(body).encode()).decode(), "exclude_response_headers": True}]}
    res = s.batch(req, raw=True)
    r = (res or [{}])[0]
    result = (r.get("body") or {}).get("result") or {}
    ok = r.get("status_code") == 200 and not result.get("errorCode") and (result.get("data") or {}).get("status") == "published"
    if not s.dry_run and not ok:
        raise Stop("publish failed: status %s, %s. Do not retry another way; report it." % (r.get("status_code"), result.get("errorMessage")))
    return {"flow": flow["sys_id"], "model": model["sys_id"], "snapshot": (result.get("data") or {}).get("masterSnapshotId")}


def verify(ctx, scan=False, snapshot_before=None):
    s = ctx.snow
    cks = []

    def add(name, ok, detail=""):
        cks.append(Check("flow", name, ok, detail))

    rec = s.one("sys_hub_flow", "name=" + ctx.flow["name"])
    if not rec:
        add("flow exists", False)
        return cks
    add("table record: published, active, type flow, run as %s, priority %s, access public, not client callable" % (ctx.flow["run_as"], ctx.flow["priority"]),
        rec["status"] == "published" and rec["active"] == "true" and rec["type"] == "flow" and rec["run_as"] == ctx.flow["run_as"]
        and rec["flow_priority"] == ctx.flow["priority"] and rec["access"] == "public" and rec["callable_by_client_api"] == "false")
    add("internal name %s" % ctx.flow["internal_name"], rec["internal_name"] == ctx.flow["internal_name"])
    add("description starts with the story id", rec["description"] == "EPIC %d STORY %s: %s" % (ctx.story.epic, ctx.story.number, ctx.p["flow"]["description_text"]))
    d = get_flow(s, rec["sys_id"])
    appr = ctx.approver()
    add("Flow Designer API: published and active", d.get("status") == "published" and d.get("active") and d.get("isPublished"))
    acts = d.get("actionInstances", [])
    add("one Service Catalog trigger, one Ask For Approval, no logic or subflow steps",
        [t["name"] for t in d["triggerInstances"]] == ["Service Catalog"] and [a["name"] for a in acts] == ["Ask For Approval"]
        and not d.get("flowLogicInstances") and not d.get("subFlowInstances"))
    inputs = {i["name"]: i["value"] for a in acts for i in a["inputs"]}
    pill = "{{static.%s}}" % appr["sys_id"]
    add("record pill {{Service Catalog_1.request_item}}, table sc_req_item, reason as specified, fields approval and approval_history",
        inputs.get("record") == "{{Service Catalog_1.request_item}}" and inputs.get("table") == "sc_req_item" and inputs.get("approval_reason") == ctx.reason
        and inputs.get("approval_field") == "approval" and inputs.get("journal_field") == "approval_history")
    add("approver is the fixed user %s (active)" % ctx.approver_name, inputs.get("approval_conditions") == "ApprovesAnyU[%s]OrRejectsAnyU[%s]" % (pill, pill))
    add("no input in script mode", not any(i.get("scriptActive") for a in acts for i in a["inputs"]))
    ui = acts[0].get("uiUniqueIdentifier") if acts else None
    keyed = [u for c in d.get("label_cache", []) for u in c.get("usedInstances", {})]
    add("label cache is keyed to the live action", len(keyed) == 2 and all(u == ui for u in keyed))
    add("no non-critical errors", not d.get("nonCriticalErrors"))
    item = ctx.item()
    add("item '%s' has no legacy workflow" % ctx.item_name, item["workflow"] == "")
    if item["flow_designer_flow"] == rec["sys_id"]:
        add("flow on the item", None, "this flow is attached to the item (expected once the attach story has run)")
    elif item["flow_designer_flow"]:
        add("item has no flow from this story", False, "another flow is attached: %s" % item["flow_designer_flow"])
    else:
        add("the item still has no flow (not attached in this story)", True)
    add("exactly one flow with this name", len(s.query("sys_hub_flow", "name=" + ctx.flow["name"], 5)) == 1)
    us = latest_update_set(s, ctx.story.id)
    n = len(update_set_entries(s, us))
    add("update set holds the flow (1 entry)", n == 1, "%s: %d" % ((us or {}).get("name"), n))
    if snapshot_before:
        flows = snapshot(s, "sys_hub_flow", "status=published^active=true^type=flow")
        changed = diff_snapshot(snapshot_before["flows"], flows)
        add("no existing flow changed since the baseline (the model flow included)", not changed, "%d changed" % len(changed))
    else:
        add("baseline comparison", None, "no snapshot saved (run 'discover' before building to enable it)")
    if scan:
        msg = scan_and_wait(s, "sys_hub_flow", rec["sys_id"])
        add("Instance Scan on the flow", msg is not None and "0 warning(s), 0 error(s), and 0 finding(s)" in msg, msg or "not started")
    return cks
