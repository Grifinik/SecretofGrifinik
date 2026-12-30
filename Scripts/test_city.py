"""A robot player walks Mission 3's gray city: the ways and speeds of city_plan.py, with the real player and real collision.

It has to come through every door, up every stair and along the whole chase without getting stuck, and it measures how long
the chase takes. Writes Saved/test_city_report.txt.

Run:  .\\Scripts\\run_build.ps1 test_city -Phase chase        (or streets,houses1,houses2,institute; all)
"""

import importlib
import math
import os
import sys
import time
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import city_plan  # noqa: E402

city_plan = importlib.reload(city_plan)
city_plan.build()
PHASE = os.environ.get("BREAKOUT_PHASE", "all")
REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", f"test_city_{PHASE.replace(',', '_')}_report.txt")
PARTS = {"chase": ["Chase", "Market"], "streets": ["Way", "Way2", "Way3", "Streets", "Streets2"],
         "houses1": ["Shop", "Apartments", "Tower", "Church", "Cinema"], "houses2": ["School", "Hospital", "Police"],
         "institute": ["Institute"]}
WAYS = [w for p in PARTS.values() for w in p] if PHASE == "all" else [w for p in PHASE.split(",") for w in PARTS[p]]
KEEP_EDITOR_OPEN = True          # run_build.ps1 does not quit; we do when the test is done
CHASE_WANTED = 180.0             # seconds, about
FASTER = 3.0                     # how much faster time runs, except in the chase (that one is measured)

LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
GS, V = unreal.GameplayStatics, unreal.Vector
results, notes = [], []
ctx = {"phase": "load", "started": time.time(), "gen": None, "wake": 0.0, "t": 0.0}


def check(name, ok, detail=""):
    results.append(("PASS" if ok else "FAIL", name, str(detail)))
    (unreal.log if ok else unreal.log_warning)(f"[CityTest] {'PASS' if ok else 'FAIL'} {name} {detail}")


def note(text):
    notes.append(text)
    unreal.log(f"[CityTest] .. {text}")


def world():
    return UES.get_game_world()


def me():
    return GS.get_player_character(world(), 0)


def now():
    return GS.get_time_seconds(world())


def feet():
    q = me().get_actor_location()
    return q.x, q.y, q.z - me().capsule_component.get_scaled_capsule_half_height()


def walk_way(name, way):
    """From point to point like a player who holds the stick. Returns seconds and where it got stuck."""
    p, move = me(), me().character_movement
    x, y, z = way[0][:3]
    p.set_actor_location(V(x, y, z + 100), False, True)
    move.set_editor_property("velocity", V(0, 0, 0))
    yield 0.4
    t0, stuck, far = now(), [], 0.0
    for goal in way[1:]:
        mode = goal[3] if len(goal) > 3 else ""
        if mode == "crouch":
            p.crouch()
        d0 = math.hypot(goal[0] - feet()[0], goal[1] - feet()[1])
        limit = now() + d0 / (city_plan.CROUCH if mode == "crouch" else city_plan.SPRINT) * 1.6 + 2.5
        last = None
        while True:
            fx, fy, fz = feet()
            dx, dy = goal[0] - fx, goal[1] - fy
            d = math.hypot(dx, dy)
            if last:
                far += math.hypot(fx - last[0], fy - last[1])
            last = (fx, fy)
            if d < 28.0:
                break
            if now() > limit:
                stuck.append(f"at ({fx:.0f}, {fy:.0f}, {fz:.0f}) on the way to {tuple(round(v) for v in goal[:3])}")
                p.set_actor_location(V(goal[0], goal[1], goal[2] + 100), False, True)
                yield 0.3
                break
            move.set_editor_property("max_walk_speed", city_plan.SPRINT if d > 60 else 300.0)
            p.add_movement_input(V(dx / d, dy / d, 0.0), 1.0, True)
            yield
        if abs(feet()[2] - goal[2]) > 60 and not stuck:
            stuck.append(f"at height {feet()[2]:.0f} instead of {goal[2]:.0f} at ({goal[0]:.0f}, {goal[1]:.0f})")
        if mode == "crouch":
            p.un_crouch()
        if mode == "stop":
            yield city_plan.STOP
    return now() - t0, far, stuck


def script():
    yield 1.0
    note(f"player {me().get_class().get_name()}, step {me().character_movement.get_editor_property('max_step_height'):.0f} cm, "
         f"jump {me().character_movement.get_editor_property('jump_z_velocity'):.0f}")
    q = me().get_actor_location()
    check("you start on the landing lot", math.hypot(q.x - city_plan.START[0], q.y - city_plan.START[1]) < 100 and abs(feet()[2]) < 20,
          f"({q.x:.0f}, {q.y:.0f}), feet {feet()[2]:.0f}")
    for name in WAYS:
        GS.set_global_time_dilation(world(), 1.0 if name == "Chase" else FASTER)
        sec, far, stuck = yield from walk_way(name, city_plan.tours[name])
        check(f"{name}: walked from end to end", not stuck, f"{far / 100:.0f} m in {sec:.0f} s" + (f"; stuck {len(stuck)}: {stuck[:4]}" if stuck else ""))
        if name == "Chase":
            check("the chase takes about 3 minutes", abs(sec - CHASE_WANTED) < 20, f"{sec:.0f} s")


def finish():
    ctx["phase"] = "done"
    ok = sum(r[0] == "PASS" for r in results)
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(f"{'PASSED' if ok == len(results) else 'FAILED'} {ok} / {len(results)}   ({PHASE}, {time.time() - ctx['started']:.0f} s)\n")
        for s, n, d in results:
            f.write(f"{s}  {n}  ({d})\n")
        f.write("\n" + "\n".join(notes) + "\n")
    LES.editor_request_end_play()


def tick(dt):
    try:
        ctx["t"] += dt
        if ctx["phase"] == "load":
            if not LES.load_level("/Game/City/Maps/L_City"):
                raise RuntimeError("could not load L_City: run build_city first")
            LES.editor_request_begin_play()
            ctx.update(phase="begin", t=0.0)
        elif ctx["phase"] == "begin":
            if LES.is_in_play_in_editor() and world() and me():
                ctx.update(phase="run", gen=script())
            elif ctx["t"] > 60:
                raise RuntimeError("play did not start")
        elif ctx["phase"] == "run":
            if now() >= ctx["wake"]:
                pause = next(ctx["gen"], "end")
                if pause == "end":
                    finish()
                elif pause:
                    ctx["wake"] = now() + pause
        elif ctx["phase"] == "done" and not LES.is_in_play_in_editor():
            unreal.unregister_slate_post_tick_callback(ctx["handle"])
            unreal.SystemLibrary.quit_editor()
    except Exception:
        check("the test itself", False, traceback.format_exc())
        finish()


ctx["handle"] = unreal.register_slate_post_tick_callback(tick)
