#!/usr/bin/env python3
"""Bring a client repo up to the current framework version.

    # from a client repo
    python tools/sync_framework.py --source ../_template            show what would change (nothing is written)
    python tools/sync_framework.py --source ../_template --apply    copy it

    # from the framework repo, into a client repo that has no tools yet
    python tools/sync_framework.py --target ../some-client --apply

The framework repo's framework.manifest.json lists what the framework owns. Only those files are copied. A client's own
files (CLAUDE.md, .env, .snow/allowlist.txt, config/, src/, stories) are never touched.

A file that a person changed in the client repo since the last sync is a conflict: it is skipped and listed, and
overwritten only with --force. The last sync is recorded in the client repo's .snowvibe-version (commit it).
The allowlist is never edited: if it lacks a table the framework's tools write, that is reported for a human to decide.
"""
import argparse
import datetime
import hashlib
import json
import sys
from pathlib import Path

STATE = ".snowvibe-version"


def norm(b):
    return b.replace(b"\r\n", b"\n")


def sha(path):
    return hashlib.sha256(norm(Path(path).read_bytes())).hexdigest()


def excluded(rel, manifest):
    for e in manifest.get("exclude", []):
        if e.endswith("/") and rel.startswith(e):
            return True
        if e.startswith(".") and rel.endswith(e):
            return True
        if not e.endswith("/") and not e.startswith(".") and e in rel.split("/"):
            return True
    return False


def owned_files(root, manifest):
    out = []
    for pat in manifest["owned"]:
        if pat.endswith("/**"):
            base = root / pat[:-3]
            out += [p.relative_to(root).as_posix() for p in sorted(base.rglob("*")) if p.is_file()]
        elif (root / pat).is_file():
            out.append(pat)
    return sorted({r for r in out if not excluded(r, manifest)})


def merge_missing_lines(src_text, dst_text):
    """Lines of src that dst lacks, in order, each block under its own comment. Returns the text to append ('' if none)."""
    have = {l.strip() for l in dst_text.splitlines()}
    add, pending = [], None
    for line in src_text.splitlines():
        s = line.strip()
        if not s:
            pending = None
            continue
        if s.startswith("#"):
            pending = line
            continue
        if s not in have:
            if pending is not None and pending.strip() not in have:
                add += ["", pending]
                have.add(pending.strip())
            add.append(line)
            have.add(s)
    return ("\n".join(add) + "\n") if add else ""


def plan(source, target, force=False):
    manifest = json.loads((source / "framework.manifest.json").read_text(encoding="utf-8"))
    state_path = target / STATE
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {"files": {}}
    recorded = state.get("files", {})
    actions = []  # (kind, rel)
    for rel in owned_files(source, manifest):
        s, t = source / rel, target / rel
        if not t.exists():
            actions.append(("NEW", rel))
        elif sha(s) == sha(t):
            actions.append(("UNCHANGED", rel))
        elif recorded.get(rel) == sha(t):
            actions.append(("UPDATE", rel))
        elif rel not in recorded:
            actions.append(("OVERWRITE" if force else "DIFFERS", rel))
        else:
            actions.append(("OVERWRITE" if force else "CONFLICT", rel))
    gone = sorted(set(recorded) - {r for _, r in actions})
    merges = []
    for rel in manifest.get("merge_lines", []):
        if (source / rel).exists():
            dst = (target / rel).read_text(encoding="utf-8") if (target / rel).exists() else ""
            extra = merge_missing_lines((source / rel).read_text(encoding="utf-8"), dst)
            if extra:
                merges.append((rel, extra))
    allow = target / ".snow" / "allowlist.txt"
    have = {l.strip() for l in allow.read_text(encoding="utf-8").splitlines()} if allow.exists() else set()
    missing_tables = [t for t in manifest.get("required_tables", []) if t not in have]
    return manifest, actions, gone, merges, missing_tables


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", help="the framework repo (default: this repo, when it is the framework)")
    ap.add_argument("--target", help="the client repo (default: this repo)")
    ap.add_argument("--apply", action="store_true", help="write the changes (default: show them)")
    ap.add_argument("--force", action="store_true", help="also overwrite files that differ or that a person changed")
    a = ap.parse_args(argv)
    here = Path(__file__).resolve().parents[1]
    if not a.source and not a.target:
        ap.error("give --source (run from a client repo) or --target (run from the framework repo)")
    source = Path(a.source).resolve() if a.source else here
    target = Path(a.target).resolve() if a.target else here
    if source == target:
        ap.error("source and target are the same folder")
    if not (source / "framework.manifest.json").exists():
        ap.error("%s has no framework.manifest.json: not a framework repo" % source)
    manifest, actions, gone, merges, missing = plan(source, target, a.force)
    print("framework %s  %s  ->  %s" % (manifest["version"], source, target))
    order = ["NEW", "UPDATE", "OVERWRITE", "DIFFERS", "CONFLICT"]
    for kind in order:
        for k, rel in actions:
            if k == kind:
                print("  %-9s %s" % (k, rel))
    n_same = sum(1 for k, _ in actions if k == "UNCHANGED")
    print("  %d file(s) already up to date" % n_same)
    for rel, extra in merges:
        print("  MERGE     %s: add %d line(s): %s" % (rel, len(extra.strip().splitlines()), " | ".join(l for l in extra.splitlines() if l.strip())[:100]))
    for rel in gone:
        print("  GONE      %s is no longer in the framework (delete it by hand if unused)" % rel)
    if missing:
        print("  NOTE      .snow/allowlist.txt lacks tables the framework tools write: %s" % ", ".join(missing))
        print("            Not changed. Add them deliberately if you will use those tools in this repo.")
    todo = [(k, r) for k, r in actions if k in ("NEW", "UPDATE", "OVERWRITE")]
    blocked = [(k, r) for k, r in actions if k in ("DIFFERS", "CONFLICT")]
    if blocked:
        print("\n%d file(s) differ from the framework and were not recorded as synced. They are skipped; review them and use --force to overwrite." % len(blocked))
    if not a.apply:
        print("\nDry run: nothing was written. Re-run with --apply.")
        return 2 if blocked else 0
    for k, rel in todo:
        dst = target / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(norm((source / rel).read_bytes()))
        try:
            dst.chmod((source / rel).stat().st_mode & 0o777)
        except OSError:
            pass
    for rel, extra in merges:
        p = target / rel
        text = p.read_text(encoding="utf-8") if p.exists() else ""
        p.write_text(text.rstrip("\n") + "\n" + extra if text else extra, encoding="utf-8", newline="\n")
    files = {rel: sha(target / rel) for rel in owned_files(source, manifest)
             if (target / rel).exists() and sha(target / rel) == sha(source / rel)}  # only what is now in step with the framework
    (target / STATE).write_text(json.dumps({"framework": manifest["name"], "version": manifest["version"],
                                            "synced": datetime.datetime.now().isoformat(timespec="seconds"), "files": files}, indent=1) + "\n", encoding="utf-8")
    print("\nApplied: %d file(s) written, %d merge(s). Recorded %s in %s. Review with git diff, run tests, then commit." % (len(todo), len(merges), manifest["version"], STATE))
    return 2 if blocked else 0


if __name__ == "__main__":
    sys.exit(main())
