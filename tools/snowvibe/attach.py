"""Attach story: set the flow on the catalog item and place one test order through the catalog API."""
import base64
import datetime
import json
import re

from .common import Check, Stop, diff_snapshot, latest_update_set, scan_and_wait, snapshot, update_set_entries


class Ctx:
    def __init__(self, story, snow, root, required_by=None):
        self.story, self.snow, self.root = story, snow, root
        p = self.p = story.params
        self.item_name, self.flow_name, self.approver_name = p["item_name"], p["flow_name"], p["approver_user_name"]
        self.order = p["test_order"]
        computed = (datetime.date.today() + datetime.timedelta(days=self.order["required_by_days_ahead"])).isoformat()
        self.required_by = required_by or computed
        self.required_by_override = required_by

    def item(self):
        rows = self.snow.query("sc_cat_item", "name=" + self.item_name, 5)
        if len(rows) != 1:
            raise Stop("expected exactly one catalog item named '%s', found %d" % (self.item_name, len(rows)))
        return rows[0]

    def flow(self):
        rows = self.snow.query("sys_hub_flow", "name=" + self.flow_name, 5)
        if len(rows) != 1:
            raise Stop("expected exactly one flow named '%s', found %d" % (self.flow_name, len(rows)))
        f = rows[0]
        if f["status"] != "published" or f["active"] != "true":
            raise Stop("flow '%s' is not published and active" % self.flow_name)
        return f

    def approver(self):
        rows = self.snow.query("sys_user", "user_name=%s^active=true" % self.approver_name, 3)
        if len(rows) != 1:
            raise Stop("approver '%s' is not exactly one active user" % self.approver_name)
        return rows[0]

    def pending(self):
        return len(self.snow.query("sysapproval_approver", "approver.user_name=%s^state=requested" % self.approver_name, 1000))

    def order_variables(self, item_id):
        """Check every test value against the item's real variables and return the variables to send."""
        s = self.snow
        vars_ = s.query("item_option_new", "cat_item=%s^ORDERBYorder" % item_id, 50)
        by = {v["name"]: v for v in vars_}
        out = dict(self.order["variables"])
        for k, val in out.items():
            if k not in by:
                raise Stop("test value for '%s' but the item has no such variable" % k)
            v = by[k]
            choices = [c["value"] for c in s.query("question_choice", "question=" + v["sys_id"], 50)]
            if choices and val not in choices:
                raise Stop("test value %r for '%s' is not one of its choices %s" % (val, k, choices))
            if v.get("validate_regex"):
                rx = s.get("question_regex", v["validate_regex"])["regex"]
                if not re.search(rx, str(val)):
                    raise Stop("test value %r for '%s' fails the validation rule %s" % (val, k, rx))
        if "required_by" in by:
            out["required_by"] = self.required_by
        missing = [n for n, v in by.items() if v["mandatory"] == "true" and n not in out]
        if missing:
            raise Stop("mandatory variables without a test value: %s" % missing)
        return out


def catalog_api_view(ctx, item_id):
    req = {"batch_request_id": "vis", "enforce_order": True, "rest_requests": [{
        "id": "g", "method": "GET", "url": "/api/sn_sc/v1/servicecatalog/items/" + item_id,
        "headers": [{"name": "Accept", "value": "application/json"}], "exclude_response_headers": True}]}
    r = (ctx.snow.batch(req, raw=True, read_only=True) or [{}])[0]
    res = (r.get("body") or {}).get("result") or {}
    return r.get("status_code"), res


def discover(ctx):
    s = ctx.snow
    out = []
    add = out.append
    add("##### 1. PREFLIGHT #####")
    add(s.auth_test().strip())
    add("pinned update set: %s (will not be reused)" % (s.us_current() or {}).get("name"))
    item, flow, appr = ctx.item(), ctx.flow(), ctx.approver()
    add("item '%s': %s active=%s flow=%r workflow=%r" % (ctx.item_name, item["sys_id"], item["active"], item["flow_designer_flow"], item["workflow"]))
    add("flow '%s': %s published and active" % (ctx.flow_name, flow["sys_id"]))
    add("approver %s: %s (%s)" % (ctx.approver_name, appr["name"], appr["sys_id"]))
    add("today %s -> required_by %s (%d days ahead)" % (datetime.date.today(), ctx.required_by, ctx.order["required_by_days_ahead"]))
    add("pending approvals for %s: %d (expect %d after the test)" % (ctx.approver_name, ctx.pending(), ctx.pending() + 1))
    vars_ = ctx.order_variables(item["sys_id"])
    add("test values checked against the item's variables, choices and rules: %s" % json.dumps(vars_))
    code, res = catalog_api_view(ctx, item["sys_id"])
    add("catalog API as the ordering account: HTTP %s, %d variables, visible_standalone=%s, availability=%s, catalogs=%s" % (
        code, len(res.get("variables") or []), res.get("visible_standalone"), res.get("availability"), [c.get("title") for c in res.get("catalogs", [])]))
    add("orders so far for this item: %d" % len(s.query("sc_req_item", "cat_item=" + item["sys_id"], 5)))
    snap = {"flows": snapshot(s, "sys_hub_flow", "status=published^active=true^type=flow"),
            "items": snapshot(s, "sc_cat_item", "sc_catalogs=" + item["sc_catalogs"].split(",")[0]) if item["sc_catalogs"] else [],
            "item_before": item}
    add("")
    problems = item["flow_designer_flow"] or item["workflow"] or code != 200
    add("RESULT: %s" % ("fix the problems above" if problems else "ready to plan"))
    return out, snap


def build(ctx, stage=None):
    s = ctx.snow
    item, flow, appr = ctx.item(), ctx.flow(), ctx.approver()
    if item["flow_designer_flow"] or item["workflow"]:
        raise Stop("item '%s' already has a flow or workflow" % ctx.item_name)
    if ctx.required_by_override and ctx.required_by_override != (datetime.date.today() + datetime.timedelta(days=ctx.order["required_by_days_ahead"])).isoformat():
        raise Stop("the day has changed: today plus %d days is no longer %s. Re-plan with the new date." % (ctx.order["required_by_days_ahead"], ctx.required_by_override))
    variables = ctx.order_variables(item["sys_id"])
    code, _ = catalog_api_view(ctx, item["sys_id"])
    if code != 200:
        raise Stop("the ordering account cannot read the item through the catalog API (HTTP %s)" % code)
    before_pending = ctx.pending()
    name = ctx.story.update_set_name()
    s.log("--- update set %s" % name)
    s.us_create(name)
    before = dict(item)
    s.update("sc_cat_item", item["sys_id"], {"flow_designer_flow": flow["sys_id"]})
    after = s.get("sc_cat_item", item["sys_id"]) if not s.dry_run else dict(item, flow_designer_flow=flow["sys_id"])
    changed = {k: (before.get(k), after.get(k)) for k in after if k not in ("sys_updated_on", "sys_mod_count", "sys_updated_by") and before.get(k) != after.get(k)}
    s.log("fields changed on the item (before -> after): %s" % json.dumps(changed))
    ids = {"item": item["sys_id"], "flow": flow["sys_id"], "item_changes": changed, "pending_before": before_pending}
    if not ctx.order["place_order"]:
        s.log("place_order is false: the attach is done and the runtime checks were skipped")
        return ids
    body = {"sysparm_quantity": str(ctx.order["quantity"]), "variables": variables}
    req = {"batch_request_id": "order", "enforce_order": True, "rest_requests": [{
        "id": "order", "method": "POST", "url": "/api/sn_sc/v1/servicecatalog/items/%s/order_now" % item["sys_id"],
        "headers": [{"name": "Content-Type", "value": "application/json"}, {"name": "Accept", "value": "application/json"}],
        "body": base64.b64encode(json.dumps(body).encode()).decode(), "exclude_response_headers": True}]}
    s.log("placing ONE test order (no retries)")
    r = (s.batch(req, raw=True) or [{}])[0]
    res = (r.get("body") or {}).get("result") or {}
    if r.get("status_code") != 200 and not s.dry_run:
        raise Stop("ORDER FAILED (HTTP %s): %s. Not retrying. Check the flow's Ask For Approval step for script mode first, then the flow log."
                   % (r.get("status_code"), json.dumps(r.get("body"))[:300]))
    ids.update({"request": res.get("number"), "request_sys_id": res.get("sys_id")})
    return ids


def stored_values(snow, ritm_id):
    got = {}
    for m in snow.query("sc_item_option_mtom", "request_item=" + ritm_id, 50):
        opt = snow.get("sc_item_option", m["sc_item_option"])
        q = snow.get("item_option_new", opt["item_option_new"])
        got[q["name"]] = opt["value"]
    return got


def find_test_ritm(ctx, item_id):
    """The requested item this story ordered: the newest one whose stored values equal the test values.
    Falls back to the newest order, so other people's later orders do not hide it."""
    rows = ctx.snow.query("sc_req_item", "cat_item=%s^ORDERBYDESCsys_created_on" % item_id, 10)
    sent = {k: str(v) for k, v in ctx.order["variables"].items()}
    for r in rows:
        got = stored_values(ctx.snow, r["sys_id"])
        if all(got.get(k) == v for k, v in sent.items()):
            return r, got, len(rows)
    return (rows[0], stored_values(ctx.snow, rows[0]["sys_id"]), len(rows)) if rows else (None, {}, 0)


def verify(ctx, scan=False, snapshot_before=None):
    s = ctx.snow
    cks = []

    def add(name, ok, detail=""):
        cks.append(Check("attach", name, ok, detail))

    item, flow, appr = ctx.item(), ctx.flow(), ctx.approver()
    add("item has the flow attached and no legacy workflow", item["flow_designer_flow"] == flow["sys_id"] and item["workflow"] == "")
    if not ctx.order["place_order"]:
        add("test order", None, "place_order is false: runtime checks were skipped")
        return cks
    ritm, got, norders = find_test_ritm(ctx, item["sys_id"])
    if not ritm:
        add("a test order exists for the item", False)
        return cks
    sent = {k: str(v) for k, v in ctx.order["variables"].items()}
    matched = all(got.get(k) == v for k, v in sent.items())
    add("found the test order %s among the item's %d newest orders (matched by its values)" % (ritm["number"], norders), matched,
        "" if matched else "no recent order carries these test values; checking the newest order instead")
    add("requested item %s created, approval=requested, quantity %s" % (ritm["number"], ctx.order["quantity"]),
        ritm["approval"] == "requested" and ritm["quantity"] == str(ctx.order["quantity"]), "approval=%s quantity=%s" % (ritm["approval"], ritm["quantity"]))
    nvars = len(s.query("item_option_new", "cat_item=" + item["sys_id"], 50))
    add("every variable captured on the requested item (%d)" % nvars, len(got) == nvars, "found %d" % len(got))
    add("the values sent were stored as given", matched, json.dumps({k: got.get(k) for k in sent}))
    appr_rows = s.query("sysapproval_approver", "sysapproval=" + ritm["sys_id"], 5)
    add("one approval row for %s in state requested on this requested item" % ctx.approver_name,
        len(appr_rows) == 1 and appr_rows[0]["approver"] == appr["sys_id"] and appr_rows[0]["state"] == "requested",
        "%d row(s)" % len(appr_rows))
    ctxs = s.query("sys_flow_context", "flow=%s^ORDERBYDESCsys_created_on" % flow["sys_id"], 5)
    mine = [c for c in ctxs if ritm["sys_id"] in str(c.get("source_record"))]
    add("flow execution for this requested item is WAITING", len(mine) == 1 and mine[0]["state"] == "WAITING", mine[0]["state"] if mine else "no context found")
    if mine:
        errs = s.query("sys_flow_log", "context=%s^levelINerror,warn,2,3" % mine[0]["sys_id"], 10)
        add("no errors or warnings in the flow log", not errs, "%d" % len(errs))
    add("pending approvals for %s now" % ctx.approver_name, None, str(ctx.pending()))
    us = latest_update_set(s, ctx.story.id)
    n = len(update_set_entries(s, us))
    add("update set holds the catalog item (1 entry)", n == 1, "%s: %d" % ((us or {}).get("name"), n))
    if snapshot_before:
        flows = diff_snapshot(snapshot_before["flows"], snapshot(s, "sys_hub_flow", "status=published^active=true^type=flow"))
        items = [i for i in diff_snapshot(snapshot_before["items"], snapshot(s, "sc_cat_item", "sc_catalogs=" + item["sc_catalogs"].split(",")[0])) if i != item["sys_id"]]
        add("no other flow or catalog item changed since the baseline", not flows and not items, "%d flow(s), %d item(s) changed" % (len(flows), len(items)))
    else:
        add("baseline comparison", None, "no snapshot saved (run 'discover' before building to enable it)")
    if scan:
        msg = scan_and_wait(s, "sc_cat_item", item["sys_id"])
        add("Instance Scan on the item", msg is not None and "0 warning(s), 0 error(s), and 0 finding(s)" in msg, msg or "not started")
    return cks
