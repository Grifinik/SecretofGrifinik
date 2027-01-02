"""Tries out the watchman (watchman.py): mistakes made on purpose in Mission 2's hangar, and whether he finds each of them.

First he looks for a while at the squad as it should be (nothing may be found), then: Kade is put into a wall, Mira hangs 40 cm
in the air, Teo sinks into the floor, Ash walks through a wall, Bronn's rifle hangs 60 cm behind his back, and one of the
soldiers holds his gun beside himself. Writes Saved/test_watchman_report.txt.

Run:  .\\Scripts\\run_build.ps1 test_watchman -TimeoutSec 240
"""

import os
import sys
import time
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import watchman  # noqa: E402

REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "test_watchman_report.txt")
KEEP_EDITOR_OPEN = True   # run_build.ps1 does not quit; we do when the test is done
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
GS, V = unreal.GameplayStatics, unreal.Vector
results, ctx = [], {"phase": "load", "t": 0.0, "started": time.time(), "run": None, "wake": 0.0}
WALL = (-100.0, 2200.0)      # the hangar's long wall at the back: a place in it


def check(name, ok, detail=""):
    results.append(("PASS" if ok else "FAIL", name, str(detail)))
    (unreal.log if ok else unreal.log_warning)(f"[Watchman] {'PASS' if ok else 'FAIL'} {name} {detail}")


def actor(name):
    return next(a for a in GS.get_all_actors_of_class(UES.get_game_world(), unreal.Actor) if a.get_actor_label() == name)


def put(a, x=None, y=None, z=None):
    p = a.get_actor_location()
    a.set_actor_location(V(p.x if x is None else x, p.y if y is None else y, p.z if z is None else z), False, True)


def still(a):
    """Here they stand, whatever the story has for them."""
    for n in ("StopFollow", "StopWander", "StopOwn", "Appear"):
        a.call_method(n)


def rifle(a):
    return next(b for b in a.get_attached_actors() if b.get_actor_label().endswith("_Rifle"))


def seen(who, what):
    return [f"{k[1]} ({v[2]:.1f} s)" for k, v in watchman.found.items() if k[0] == who and k[1].startswith(what)]


def run():
    d = actor("OffshoreDirector")
    d.set_actor_tick_enabled(False)                                   # (the story stands still meanwhile)
    for n in ("Kade", "Mira", "Teo", "Ash", "Bronn", "Lukas"):
        still(actor("Squad_" + n))
    yield 4.0
    check("the squad as it should be: nothing found", not watchman.found, dict(list(watchman.found.items())[:8]))
    check("he sees people", len(watchman.count["people"]) > 6, sorted(watchman.count["people"]))
    watchman.found.clear()
    kade, mira, teo, ash, bronn = (actor("Squad_" + n) for n in ("Kade", "Mira", "Teo", "Ash", "Bronn"))
    z = mira.get_actor_location().z
    gun = rifle(bronn)
    gun.add_actor_world_offset(bronn.get_component_by_class(unreal.SkeletalMeshComponent).get_right_vector() * -60.0, False, True)
    soldier = next(((c["who"], k) for k, c in watchman.people.items() if any(g.get_owner() == c["who"] for g, _m in watchman.guns(c["who"], k))), None)
    if soldier:
        for g, _m in list(watchman.guns(*soldier)):
            if g.get_owner() == soldier[0]:
                g.add_world_offset(V(0.0, 0.0, 50.0), False, True)
        soldier = soldier[0]
    y = ash.get_actor_location().y
    for i in range(75):                                               # three seconds
        put(kade, *WALL)
        put(mira, z=z + 40.0)
        put(teo, z=z - 30.0)
        put(ash, y=2050.0 + i * 5.0, x=300.0)
        yield 0.04
    put(ash, y=y)
    check("Kade in a wall", seen("Squad_Kade", "in a wall"), seen("Squad_Kade", ""))
    check("Mira in the air", seen("Squad_Mira", "in the air"), seen("Squad_Mira", ""))
    check("Teo in the floor", seen("Squad_Teo", "in the floor"), seen("Squad_Teo", ""))
    check("Ash through a wall", seen("Squad_Ash", "through a wall"), seen("Squad_Ash", ""))
    check("Bronn's rifle behind his back", seen("Squad_Bronn", "gun"), seen("Squad_Bronn", ""))
    check("a soldier's gun out of the hand", bool(soldier) and seen(soldier.get_actor_label(), "gun"), soldier and soldier.get_actor_label())
    meant = {"Squad_" + n for n in ("Kade", "Mira", "Teo", "Ash", "Bronn")} | ({soldier.get_actor_label()} if soldier else set())
    check("nobody else", not {k[0] for k in watchman.found} - meant, sorted({k for k in watchman.found if k[0] not in meant})[:8])
    check("no mistakes in the watchman himself", not watchman.count["errors"], watchman.count["errors"])


def finish():
    ctx["phase"] = "done"
    unreal.unregister_slate_post_tick_callback(ctx["handle"])
    good = sum(r[0] == "PASS" for r in results)
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(f"{'PASSED' if results and good == len(results) else 'FAILED'} {good} / {len(results)}\n\n")
        f.writelines(f"{r[0]}  {r[1]}  {r[2]}\n" for r in results)
        f.write(f"\nguns at most {watchman.count['gun']:.1f} cm from a hand, {watchman.count['back']:.1f} from a back; {watchman.count['looks']} looks, {watchman.count['ms'] / max(watchman.count['looks'], 1):.0f} ms each\n")
    try:
        LES.editor_request_end_play()
    except Exception:  # noqa: BLE001
        pass
    unreal.SystemLibrary.quit_editor()


def tick(dt):
    try:
        if time.time() - ctx["started"] > 200:
            raise RuntimeError("took too long")
        if ctx["phase"] == "load":
            ctx["phase"] = "play"
            if not LES.load_level("/Game/Offshore/Maps/L_Offshore"):
                raise RuntimeError("could not load L_Offshore")
            next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
                 if a.get_actor_label() == "OffshoreDirector").set_editor_property("DebugStart", 3)      # (only for this test: the level is not saved)
            LES.editor_request_begin_play()
        elif ctx["phase"] == "play":
            w = UES.get_game_world()
            if w and LES.is_in_play_in_editor() and GS.get_time_seconds(w) > 2.0:
                ctx.update(phase="run", run=run())
        elif ctx["phase"] == "run" and GS.get_time_seconds(UES.get_game_world()) >= ctx["wake"]:
            pause = next(ctx["run"], None)
            if pause is None:
                finish()
            else:
                ctx["wake"] = GS.get_time_seconds(UES.get_game_world()) + pause
    except Exception:  # noqa: BLE001
        check("the test itself", False, traceback.format_exc())
        finish()


ctx["handle"] = unreal.register_slate_post_tick_callback(tick)
