"""The only door to the instance: a thin wrapper around ``bin/snow``.

Reads run for real. In dry-run mode every write is printed and skipped, and a fake sys_id is returned so a build
can be rehearsed against the live instance without creating anything.
"""
import itertools
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


class SnowError(Exception):
    pass


def repo_root():
    return Path(__file__).resolve().parents[2]  # tools/snowvibe/snow.py -> repo root


def bash_path(p):
    """A path Git Bash understands: C:/Users/x becomes /c/Users/x (an '@C:/...' argument is mangled otherwise)."""
    p = Path(p).as_posix()
    if os.name == "nt" and len(p) > 2 and p[1] == ":" and p[0].isalpha():
        return "/" + p[0].lower() + p[2:]
    return p


def find_bash():
    """Git Bash on Windows (bare 'bash' can resolve to WSL), plain bash elsewhere."""
    if os.name != "nt":
        return shutil.which("bash") or "bash"
    for c in (os.environ.get("CLAUDE_CODE_GIT_BASH_PATH"),
              r"C:\Program Files\Git\bin\bash.exe",
              r"C:\Program Files (x86)\Git\bin\bash.exe"):
        if c and Path(c).exists():
            return c
    raise SnowError("Git Bash not found. Install Git for Windows or set CLAUDE_CODE_GIT_BASH_PATH.")


class Snow:
    def __init__(self, root=None, dry_run=False, log=print):
        self.root = Path(root) if root else repo_root()
        self.bash = find_bash()
        self.dry_run = dry_run
        self.log = log
        self._fake = itertools.count(1)
        self.writes = []  # (command, table, summary) of every write made or skipped

    # ------------------------------------------------------------ plumbing --
    def _run(self, args, env=None, check=True):
        e = os.environ.copy()
        if env:
            e.update(env)
        p = subprocess.run([self.bash, "bin/snow", *args], cwd=str(self.root), env=e, capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        if check and p.returncode != 0:
            raise SnowError("bin/snow %s failed (exit %d): %s" % (" ".join(args[:3]), p.returncode,
                                                                 (p.stderr or p.stdout).strip()[:600]))
        return p

    def _json(self, args, env=None):
        p = self._run(args, env=env)
        out = p.stdout.strip()
        if not out:
            return None
        try:
            return json.loads(out)
        except json.JSONDecodeError:
            raise SnowError("bin/snow %s did not return JSON: %s" % (" ".join(args[:3]), out[:300]))

    def _tmp(self, obj):
        fd, path = tempfile.mkstemp(suffix=".json", prefix="snowvibe_")
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f)
        return path

    def _skip(self, cmd, table, summary):
        self.writes.append((cmd, table, summary))
        self.log("  [dry-run] %s %s %s" % (cmd, table, summary))

    # --------------------------------------------------------------- reads --
    def query(self, table, q, limit=100):
        return self._json(["query", table, q, str(limit)]) or []

    def get(self, table, sys_id):
        return self._json(["get", table, sys_id])

    def one(self, table, q):
        """Exactly one record, or None. More than one is an error: the caller asked for a unique thing."""
        rows = self.query(table, q, 3)
        if len(rows) > 1:
            raise SnowError("expected one %s for '%s', found %d" % (table, q, len(rows)))
        return rows[0] if rows else None

    def auth_test(self):
        return self._run(["auth", "test"]).stdout

    def us_current(self):
        p = self._run(["us", "current"], check=False)
        try:
            return json.loads(p.stdout)
        except Exception:
            return None

    # -------------------------------------------------------------- writes --
    def us_create(self, name):
        if self.dry_run:
            self._skip("us create", "sys_update_set", name)
            return {"name": name, "sys_id": "DRYRUN-US-%d" % next(self._fake)}
        self._run(["us", "create", name])
        cur = self.us_current()
        if not cur or cur.get("name") != name:
            raise SnowError("update set '%s' was created but is not the pinned one" % name)
        self.writes.append(("us create", "sys_update_set", name))
        return cur

    def create(self, table, payload):
        if self.dry_run:
            self._skip("create", table, json.dumps(payload)[:140])
            return {"sys_id": "DRYRUN-%s-%d" % (table, next(self._fake))}
        path = self._tmp(payload)
        try:
            rec = self._json(["create", table, "@" + bash_path(path)])
        finally:
            os.unlink(path)
        if not rec or not rec.get("sys_id"):
            raise SnowError("create %s returned no sys_id" % table)
        self.writes.append(("create", table, rec["sys_id"]))
        return rec

    def update(self, table, sys_id, payload):
        if self.dry_run:
            self._skip("update", table, "%s %s" % (sys_id, json.dumps(payload)[:120]))
            return {"sys_id": sys_id}
        path = self._tmp(payload)
        try:
            rec = self._json(["update", table, sys_id, "@" + bash_path(path)])
        finally:
            os.unlink(path)
        self.writes.append(("update", table, sys_id))
        return rec

    def image_upload(self, file, name):
        if self.dry_run:
            self._skip("image upload", "db_image", "%s <- %s" % (name, file))
            return "DRYRUN-IMG-%d" % next(self._fake)
        p = self._run(["image", "upload", bash_path(file), name])
        parts = p.stdout.strip().split()
        if len(parts) < 2:
            raise SnowError("image upload printed no sys_id: " + p.stdout)
        self.writes.append(("image upload", "db_image", parts[-1]))
        return parts[-1]

    def batch(self, requests, raw=True, read_only=False):
        """POST /api/now/v1/batch. Pass read_only=True only for batches of GETs (they run even in dry-run)."""
        if self.dry_run and not read_only:
            self._skip("batch", "-", "%d request(s)" % len(requests.get("rest_requests", [])))
            return [{"id": r.get("id"), "status_code": 200, "body": {"result": {"number": "DRYRUN"}}}
                    for r in requests.get("rest_requests", [])]
        path = self._tmp(requests)
        try:
            return self._json(["batch", "@" + bash_path(path)], env={"SNOW_BATCH_RAW": "1" if raw else "0"})
        finally:
            os.unlink(path)

    def scan_point(self, table, sys_id):
        if self.dry_run:
            self._skip("scan point", table, sys_id)
            return None
        res = self._json(["scan", "point", table, sys_id])
        return ((res or {}).get("links") or {}).get("progress", {}).get("id")

    def progress(self, pid):
        return self._json(["progress", pid])
