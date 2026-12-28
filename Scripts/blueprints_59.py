"""Looks after the saved Blueprints in UE 5.9 without rebuilding them.

    .\\Scripts\\run_build.ps1 blueprints_59 -Phase probe      # do the stand-ins in ue59_tools.py work? (temporary Blueprint)
    .\\Scripts\\run_build.ps1 blueprints_59 -Phase resave     # load, compile and save every Blueprint of both missions
    .\\Scripts\\run_build.ps1 blueprints_59 -Phase graphs     # write every graph as text to Saved/graphs/<Blueprint>/
    .\\Scripts\\run_build.ps1 blueprints_59 -Phase roundtrip  # write graphs back unchanged and compare (saves nothing)

roundtrip takes about 6 minutes for all; $env:BREAKOUT_ONLY = "BP_Door.EventGraph,BP_SCP682.Hurt" does only those.

Report: Saved/blueprints_59_report.txt
"""

import difflib
import os
import re
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bo_lib as L  # noqa: E402
from bo_lib import log, err  # noqa: E402
import ue59_tools as T  # noqa: E402

PHASE = os.environ.get("BREAKOUT_PHASE", "probe")
ONLY = [x for x in os.environ.get("BREAKOUT_ONLY", "").replace(" ", "").split(",") if x]   # "BP_Door.EventGraph,..."
SAVED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved")
REPORT = os.path.join(SAVED, "blueprints_59_report.txt")
FOLDERS = ("/Game/Breakout/Blueprints", "/Game/Offshore/Blueprints")
FIRST = ("BP_Interactable", "BP_StoryActor", "BP_BreakoutSave", "BP_BreakoutPlayer", "BP_BreakoutHUD")   # others use them
PROBE = "/Game/Probe59"


def blueprints():
    """Every Blueprint of both missions, those that others are made from first."""
    out = []
    for folder in FOLDERS:
        for p in L.EAL.list_assets(folder, recursive=True, include_folder=False):
            a = unreal.load_asset(p)
            if isinstance(a, unreal.Blueprint):
                out.append(a)
            else:
                err(f"not a Blueprint (or it did not load): {p}")
    order = {n: i for i, n in enumerate(FIRST)}
    return sorted(out, key=lambda b: (order.get(b.get_name(), len(FIRST)), b.get_name()))


def compile_messages(bp):
    """Compiles; the compiler's messages as text ('' for none)."""
    msgs = [str(m) for m in T.BT.compile_blueprint(bp)]
    st = bp.get_editor_property("status")
    return msgs, st


def graphs_of(bp):
    return [g.get_name() for g in unreal.BlueprintToolset.list_graphs(bp)]


def quoted(name):
    return name if re.fullmatch(r"\w+", name) else f"`{name}`"


# ---------------------------------------------------------------------------

def probe():
    for n in ("BlueprintToolset", "BlueprintDslToolset", "ActorToolset", "ObjectToolset", "ToolsetRegistry"):
        log(f"unreal.{n}: {hasattr(unreal, n)}")
    for n in (T.DSL, "EditorToolset.ObjectToolset", "NiagaraToolsets.NiagaraToolset_System", "NiagaraToolsets.NiagaraToolset"):
        log(f"toolset {n}: registered {unreal.ToolsetRegistry.is_toolset_registered(n)}")
    L.wipe_dir(PROBE)
    bp = T.BT.create(PROBE, "BP_Probe", unreal.Actor)
    try:
        for name, t in (("bFlag", "bool"), ("Count", "int"), ("Speed", "float"), ("Label", "name"), ("Line", "string"),
                        ("Spot", "Vector"), ("Turn", "Rotator"), ("Tint", "LinearColor"),
                        ("Who", unreal.Actor.static_class()), ("Hider", L.bp_class("BP_HidingSpot"))):
            for array in (False, True):
                n = name + ("s" if array else "")
                try:
                    L.add_var(bp, n, t, array=array, editable=True)
                except Exception as e:
                    err(f"variable {n}: {e}")
        L.add_comp(bp, unreal.StaticMeshComponent, "Box")
        L.add_fn(bp, "Probe", inputs=(("A", "float"), ("Who2", unreal.Actor.static_class()), ("Pts", ("array", "Vector"))),
                 outputs=(("Ok", "bool"),))
        L.add_event(bp, "Custom|Ping")
        L.set_defaults(bp, {"Speed": 2.5, "Count": 3, "bFlag": True, "Line": "hello"})
        cdo = T.BT.get_default_object(bp)
        got = [cdo.get_editor_property(p) for p in ("Speed", "Count", "bFlag", "Line")]
        (log if got == [2.5, 3, True, "hello"] else err)(f"defaults read back: {got}")
        w = T.write_dsl(bp, "(fn `Probe`\n  (params (A) (Who2) (Pts))\n  (set `self.Speed` (+ A 1.0))\n  (return true))", "Probe")
        log(f"write warnings: {w}")
        msgs, st = compile_messages(bp)
        log(f"compile: {st} {msgs}")
        log("read back:\n" + T.read_dsl(bp))
        try:
            T.write_dsl(bp, "(fn `Probe` (`HUD|DrawText` 1))", "Probe")
            err("a wrong graph text did not raise")
        except RuntimeError as e:
            log(f"a wrong graph text raises, good: {str(e)[:300]}")
        if L.write_graph(bp, "Probe", "(fn Probe (A) (@SetSpeed A))"):
            err("an old graph text was accepted")
        else:
            log("an old graph text is refused, good: " + L.ERRORS.pop())
    finally:
        L.open_blank_map()
        L.wipe_dir(PROBE)


def resave():
    bps = blueprints()
    log(f"{len(bps)} Blueprints")
    for bp in bps:
        n = bp.get_name()
        msgs, st = compile_messages(bp)
        bad = st not in (unreal.BlueprintStatus.BS_UP_TO_DATE,)
        log(f"{n}: {st}, {len(msgs)} message(s), graphs {len(graphs_of(bp))}")
        for m in msgs:
            (err if bad else log)(f"{n}: {m}")
        if bad and not msgs:
            err(f"{n}: status {st} without a message")
    if L.ERRORS:
        log("nothing saved because of the problems above")
        return
    for bp in bps:
        if not L.EAL.save_loaded_asset(bp, only_if_is_dirty=False):
            err(f"{bp.get_name()}: not saved")
    log("all saved")


def dump(names=()):
    out = os.path.join(SAVED, "graphs")
    count = 0
    for bp in blueprints():
        n = bp.get_name()
        if names and n not in names:
            continue
        d = os.path.join(out, n)
        os.makedirs(d, exist_ok=True)
        for g in graphs_of(bp):
            try:
                text = T.read_dsl(bp, quoted(g))
            except RuntimeError as e:
                err(f"read {n}.{g}: {e}")
                continue
            if text.strip():
                with open(os.path.join(d, re.sub(r"[^\w-]", "_", g) + ".txt"), "w", encoding="utf-8", newline="\n") as f:
                    f.write(text)
                count += 1
    log(f"{count} graphs written to {os.path.abspath(out)}")


def roundtrip():
    """Every graph: read, write back unchanged, compile, read again. Nothing is saved."""
    same = changed = failed = 0
    for bp in blueprints():
        n = bp.get_name()
        before = {}
        for g in graphs_of(bp):
            if ONLY and f"{n}.{g}" not in ONLY:
                continue
            try:
                before[g] = T.read_dsl(bp, quoted(g))
            except RuntimeError as e:
                failed += 1
                err(f"read {n}.{g}: {e}")
        wrote = []
        for g, text in before.items():
            if not text.strip():
                continue
            try:
                for w in T.write_dsl(bp, text, quoted(g)):
                    log(f"{n}.{g}: warning: {w}")
                wrote.append(g)
            except RuntimeError as e:
                failed += 1
                err(f"write {n}.{g}: {str(e)[:600]}")
        if not wrote:
            continue
        msgs, st = compile_messages(bp)
        if st != unreal.BlueprintStatus.BS_UP_TO_DATE:
            err(f"{n} after the round trip: {st} {msgs[:5]}")
        for g in wrote:
            after = T.read_dsl(bp, quoted(g))
            if after == before[g]:
                same += 1
            else:
                changed += 1
                d = difflib.unified_diff(before[g].splitlines(), after.splitlines(), "before", "after", lineterm="", n=0)
                err(f"{n}.{g}: the text changed\n" + "\n".join(d))
    log(f"round trip: {same} the same, {changed} changed, {failed} failed")


def main():
    try:
        with L.tool_raising_exceptions():
            {"probe": probe, "resave": resave, "graphs": dump, "roundtrip": roundtrip}[PHASE]()
    except Exception:
        err("FATAL: " + traceback.format_exc())
    L.report(REPORT)


main()
