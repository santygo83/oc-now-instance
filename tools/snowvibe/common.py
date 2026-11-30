"""Small helpers shared by the story handlers."""
import datetime
import time



class Check:
    """One verification result. ok is True (pass), False (fail) or None (information only)."""

    def __init__(self, stage, name, ok, detail=""):
        self.stage, self.name, self.ok, self.detail = stage, name, ok, detail

    def line(self):
        tag = "INFO" if self.ok is None else ("PASS" if self.ok else "FAIL")
        return "%-4s [%-7s] %s%s" % (tag, self.stage, self.name, (" - " + self.detail) if self.detail else "")


class Stop(Exception):
    """A guard failed. Report it and stop; when raised before the update set is created nothing has been written."""


def latest_update_set(snow, story_id, like=None):
    q = "nameSTARTSWITH%s-" % story_id
    if like:
        q += "^nameENDSWITH-%s" % like
    rows = snow.query("sys_update_set", q + "^ORDERBYDESCsys_created_on", 5)
    return rows[0] if rows else None


def update_set_entries(snow, us):
    return snow.query("sys_update_xml", "update_set=" + us["sys_id"], 500) if us else []


def scan_and_wait(snow, table, sys_id, tries=14):
    pid = snow.scan_point(table, sys_id)
    if not pid:
        return None
    for _ in range(tries):
        r = snow.progress(pid)
        if r and str(r.get("status")) in ("2", "3", "4"):
            return r.get("status_message")
        time.sleep(8)
    return "scan did not finish in time"


def snapshot(snow, table, q="", fields=("sys_id", "sys_updated_on", "sys_mod_count", "name", "title")):
    return [{k: r.get(k) for k in fields if k in r} for r in snow.query(table, q, 500)]


def diff_snapshot(before, now):
    """sys_ids whose sys_updated_on or sys_mod_count differ from the baseline (new and removed records are ignored)."""
    b = {r["sys_id"]: r for r in before}
    n = {r["sys_id"]: r for r in now}
    return [k for k, v in b.items() if k in n and (n[k]["sys_updated_on"] != v["sys_updated_on"] or n[k]["sys_mod_count"] != v["sys_mod_count"])]


def today():
    return datetime.date.today()
