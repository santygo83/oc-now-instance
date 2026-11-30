#!/usr/bin/env python3
"""Run one step of the story workflow.

    python tools/run_story.py <story> validate
    python tools/run_story.py <story> discover                    read only; saves the baseline snapshot
    python tools/run_story.py <story> plan [--force]
    python tools/run_story.py <story> package                     pages stories with custom_widgets: src/widgets -> imports/ update set XML
    python tools/run_story.py <story> build [--stage STAGE|all] [--dry-run] [--approved]
    python tools/run_story.py <story> verify [--scan]
    python tools/run_story.py <story> configs [--force]
    python tools/run_story.py <story> complete                    move the story to Completed_Stories/

<story> is a path, or a prefix such as EPIC_8_STORY_001. Every instance read and write goes through bin/snow.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from snowvibe import assemble, attach, docs, flow, item, pages, portal, portal_verify, story as story_mod, validate, widgets  # noqa: E402
from snowvibe.common import Stop  # noqa: E402
from snowvibe.snow import Snow, SnowError  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / ".snow" / "runs"


def make_ctx(st, snow, required_by=None):
    if st.kind == "portal":
        return portal.Ctx(st, snow, ROOT)
    if st.kind == "pages":
        return pages.Ctx(st, snow, ROOT)
    if st.kind == "portal_assemble":
        return assemble.Ctx(st, snow, ROOT)
    if st.kind == "item":
        return item.Ctx(st, snow, ROOT)
    if st.kind == "flow":
        return flow.Ctx(st, snow, ROOT)
    return attach.Ctx(st, snow, ROOT, required_by=required_by)


def handler(st):
    return {"portal": (portal.discover, None, portal_verify.verify), "item": (item.discover, item.build, item.verify),
            "flow": (flow.discover, flow.build, flow.verify), "attach": (attach.discover, attach.build, attach.verify),
            "pages": (pages.discover, pages.build, pages.verify), "portal_assemble": (assemble.discover, None, assemble.verify)}[st.kind]


# story kinds built in named stages, one update set each: (stage names, builders)
STAGED = {"portal": (portal.STAGES, portal.BUILDERS), "portal_assemble": (assemble.STAGES, assemble.BUILDERS)}
SNAPSHOT_KW = ("portal", "pages", "portal_assemble")  # verify(ctx, scan, snapshot=...); the others take snapshot_before


def snap_path(st):
    return RUNS / ("%s-before.json" % st.id)


def load_snapshot(st):
    p = snap_path(st)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def print_checks(cks):
    for c in cks:
        print(c.line())
    f = sum(c.ok is False for c in cks)
    print("\nSUMMARY: %d passed, %d failed, %d information" % (sum(c.ok is True for c in cks), f, sum(c.ok is None for c in cks)))
    return f


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("step", choices=["validate", "discover", "plan", "package", "build", "verify", "configs", "complete"])
    ap.add_argument("--stage", help="portal stories: theme, catalog, pages, menu, portal; portal_assemble stories: theme, catalog, menu, portal; or all")
    ap.add_argument("--dry-run", action="store_true", help="build: run every read for real, print every write instead of making it")
    ap.add_argument("--approved", action="store_true", help="build: confirm that the plan was approved by a person")
    ap.add_argument("--scan", action="store_true", help="verify: also run and poll the Instance Scan")
    ap.add_argument("--force", action="store_true", help="plan/configs: overwrite files that already exist")
    ap.add_argument("--required-by", help="attach: the required_by date the approved plan named (YYYY-MM-DD)")
    ap.add_argument("--resume", action="store_true", help="flow: finish a build that stopped after the draft was created (reuses the draft, creates nothing new)")
    a = ap.parse_args(argv)

    try:
        st = story_mod.load(story_mod.find(ROOT, a.story))
        if a.step == "validate":
            r = validate.check(st)
            print("%s (%s story)" % (st.id, st.kind))
            print(r.render())
            return 0 if r.ok else 1

        snow = Snow(ROOT, dry_run=a.dry_run)
        ctx = make_ctx(st, snow, a.required_by)
        discover, build, verify = handler(st)

        if a.step == "discover":
            lines, snap = discover(ctx)
            print("\n".join(lines))
            RUNS.mkdir(parents=True, exist_ok=True)
            snap_path(st).write_text(json.dumps(snap, indent=1, default=str), encoding="utf-8")
            print("\nbaseline saved to %s" % snap_path(st).relative_to(ROOT))
            return 0

        if a.step == "plan":
            r = validate.check(st)
            if not r.ok:
                print(r.render())
                return 1
            if st.kind in ("portal", "portal_assemble", "pages"):
                if st.kind == "pages":
                    targets = {ROOT / "config" / ("%s_plan.md" % st.id): pages.plan(ctx)}
                else:
                    plan, scss = docs.portal_plan(ctx) if st.kind == "portal" else assemble.plan(ctx)
                    targets = {ROOT / "config" / ("%s_plan.md" % st.id): plan, ROOT / "config" / ("%s_theme_variables.scss" % st.id): scss}
                for path, text in targets.items():
                    if path.exists() and not a.force:
                        print("REFUSED: %s exists (use --force to overwrite)" % path.relative_to(ROOT))
                        return 1
                for path, text in targets.items():
                    path.write_text(text, encoding="utf-8", newline="\n")
                    print("wrote", path.relative_to(ROOT))
            else:
                print(docs.generic_plan(ctx, st.kind))
            return 0

        if a.step == "package":
            if st.kind != "pages" or not ctx.custom:
                print("package: only a pages story that declares custom_widgets has anything to package")
                return 1
            r = validate.check(st)
            if not r.ok:
                print(r.render())
                return 1
            _, lines = widgets.package(ctx)
            print("\n".join(lines))
            return 0

        if a.step == "build":
            r = validate.check(st)
            if not r.ok:
                print(r.render())
                print("\nStep 0 failed: nothing was written.")
                return 1
            if not a.dry_run and not a.approved:
                print("REFUSED: building writes to the instance. Re-run with --approved once a person has approved the plan, "
                      "or with --dry-run to rehearse it.")
                return 1
            if st.kind in STAGED:
                names, builders = STAGED[st.kind]
                stages = list(names) if a.stage in (None, "all") else [a.stage]
                if a.stage is None:
                    print("no --stage given: building all %d stages in order, stopping at the first failure" % len(names))
                bad = [x for x in stages if x not in names]
                if bad:
                    print("unknown stage %s; use one of %s or all" % (bad, ", ".join(names)))
                    return 1
            else:
                stages = [None]
            for stage in stages:
                try:
                    if a.resume and st.kind != "flow":
                        print("--resume is supported for flow stories only.")
                        return 1
                    if st.kind in STAGED:
                        ids = STAGED[st.kind][1][stage](ctx)
                    elif st.kind == "flow":
                        ids = build(ctx, stage, resume=a.resume)
                    else:
                        ids = build(ctx, stage)
                except (Stop, SnowError) as e:
                    print("\nSTOPPED%s: %s" % (" in stage " + stage if stage else "", e))
                    if snow.writes:
                        print("%d write(s) were made before the stop. Check the partial state read-only (verify shows what exists), then "
                              "resume in the same update set without duplicating or deleting anything." % len(snow.writes))
                    else:
                        print("Nothing was written.")
                    return 2
                print("\nDONE%s: %s" % (" stage " + stage if stage else "", json.dumps(ids, indent=1, default=str)))
            if a.dry_run:
                print("\n[dry-run] %d write(s) were skipped; nothing was created." % len(snow.writes))
            return 0

        if a.step in ("verify", "configs"):
            cks = verify(ctx, scan=a.scan, snapshot=load_snapshot(st)) if st.kind in SNAPSHOT_KW else verify(ctx, scan=a.scan, snapshot_before=load_snapshot(st))
            f = print_checks(cks)
            if a.step == "verify":
                return 1 if f else 0
            if f and not a.force:
                print("\nREFUSED: %d check(s) failed. Fix them, or use --force to record the state as it is." % f)
                return 1
            existing = []
            if st.kind in STAGED:
                existing = [ROOT / st.config_file(x) for x in STAGED[st.kind][0] if (ROOT / st.config_file(x)).exists()]
            elif (ROOT / st.config_file()).exists():
                existing = [ROOT / st.config_file()]
            if existing and not a.force:
                print("\nREFUSED: %s already exist(s) (use --force to overwrite, or write by hand)." % ", ".join(str(p.relative_to(ROOT)) for p in existing))
                return 1
            writer = {"pages": pages.write_config, "portal_assemble": assemble.write_configs}.get(st.kind)
            for p in (writer(ctx, cks, ROOT) if writer else docs.write_configs(ctx, st.kind, cks, ROOT)):
                print("wrote", Path(p).relative_to(ROOT))
            return 0

        if a.step == "complete":
            src = st.path
            if src.parent.name != "Open_Stories":
                print("%s is not in Open_Stories/; nothing to move." % src.name)
                return 0
            dst = ROOT / "Completed_Stories" / src.name
            dst.parent.mkdir(exist_ok=True)
            shutil.move(str(src), str(dst))
            print("moved to", dst.relative_to(ROOT))
            return 0
    except (story_mod.StoryError, Stop, SnowError) as e:
        print("ERROR: %s" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
