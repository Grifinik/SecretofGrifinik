"""Robots walk Mission 3's gray city: the ways and speeds of city_plan.py, with real collision.

Every way (streets, buildings with all rooms and stairs) has its own robot, with the player's size and steps. They all walk at
the same time while time runs three times as fast, so that takes only as long as the longest way. Then the real player runs the
chase at the real speed, so its time counts, goes up in the school (that closes the avenue) and walks through the hospital to the
square. Nobody may get stuck. Writes Saved/test_city_<phase>_report.txt.

Run:  .\\Scripts\\run_build.ps1 test_city -Phase all        (about 5 minutes; or chase, school, houses, streets; several with commas)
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
WANT = ("chase", "school", "houses", "streets") if PHASE == "all" else PHASE.split(",")
KEEP_EDITOR_OPEN = True          # run_build.ps1 does not quit; we do when the test is done
FASTER = 3.0                     # how fast time runs while the robots walk (not in the chase)


def part(name):
    return "chase" if name == "Chase" else "streets" if name.split(" ")[0] in ("Route", "Side", "Street") else "houses"


WAYS = [n for n in city_plan.tours if part(n) in WANT]
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
GS, V = unreal.GameplayStatics, unreal.Vector
results, notes = [], []
ctx = {"phase": "load", "started": time.time(), "runs": [], "after": [], "t": 0.0}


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


def robots():
    """One for each way, only for this run (the level is not saved). They walk through each other, not through walls."""
    you = unreal.get_default_object(unreal.load_asset("/Game/City/Blueprints/BP_CityWalker").generated_class())
    r, h = you.capsule_component.get_unscaled_capsule_radius(), you.capsule_component.get_unscaled_capsule_half_height()
    for name in WAYS:
        if part(name) == "chase":
            continue
        x, y, z = city_plan.tours[name][0][:3]
        a = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.Character, V(x, y, z + h + 5))
        a.set_actor_label("Robot " + name)
        a.capsule_component.set_capsule_size(r, h)
        a.capsule_component.set_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN, unreal.CollisionResponseType.ECR_IGNORE)
        m = a.character_movement
        for k in ("max_step_height", "gravity_scale", "max_acceleration", "braking_deceleration_walking", "ground_friction",
                  "perch_radius_threshold", "use_flat_base_for_floor_checks"):
            m.set_editor_property(k, you.character_movement.get_editor_property(k))
        m.set_walkable_floor_angle(you.character_movement.get_walkable_floor_angle())
        m.set_editor_property("run_physics_with_no_controller", True)
    note(f"player and robots: {2 * r:.0f} cm wide, {2 * h:.0f} cm tall")


def walk_way(p, name, way, when=""):
    """From point to point like a player who holds the stick."""
    move, half = p.character_movement, p.capsule_component.get_scaled_capsule_half_height()
    x, y, z = way[0][:3]
    p.set_actor_location(V(x, y, z + half + 5), False, True)
    move.set_editor_property("velocity", V(0, 0, 0))
    yield 0.4
    t0, stuck, far = now(), [], 0.0

    def feet():
        q = p.get_actor_location()
        return q.x, q.y, q.z - p.capsule_component.get_scaled_capsule_half_height()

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
                p.set_actor_location(V(goal[0], goal[1], goal[2] + half + 5), False, True)
                yield 0.3
                break
            move.set_editor_property("max_walk_speed", city_plan.SPRINT if d > 60 else 300.0)
            p.add_movement_input(V(dx / d, dy / d, 0.0), 1.0, True)
            yield 0.0
        if abs(feet()[2] - goal[2]) > 60 and not stuck:
            stuck.append(f"at height {feet()[2]:.0f} instead of {goal[2]:.0f} at ({goal[0]:.0f}, {goal[1]:.0f})")
        if mode == "crouch":
            p.un_crouch()
        if mode == "stop":
            yield city_plan.STOP
    sec = now() - t0
    check(f"{when}{name}: walked from end to end", not stuck,
          f"{far / 100:.0f} m in {sec:.0f} s" + (f"; stuck {len(stuck)}: {stuck[:4]}" if stuck else ""))
    if name == "Chase":
        check("the chase takes about 3 minutes", abs(sec - city_plan.CHASE_SECONDS) < 20, f"{sec:.0f} s")


def barriers_shut():
    """How many of the barriers that come after the school stand there now, and how many are solid."""
    walls = [a.get_component_by_class(unreal.StaticMeshComponent) for a in GS.get_all_actors_of_class(world(), unreal.Actor)
             if a.get_class().get_name().startswith("BP_CityBarrier")]
    return (len(walls), sum(w.is_visible() for w in walls),
            sum(w.get_collision_enabled() == unreal.CollisionEnabled.QUERY_AND_PHYSICS for w in walls))


def after_school(p):
    """Up to floor 2 of the school, then the rest of the way with the real player: is the avenue closed, does the hospital let you
    through, how long is it from the school to the square?"""
    n, seen, solid = barriers_shut()
    check("before the school nothing is closed", n == len(city_plan.later) and seen == solid == 0, f"{n} barriers, {seen} seen, {solid} solid")
    up = next(q for q in city_plan.tours["School"] if q[2] > 300)
    p.set_actor_location(V(up[0], up[1], up[2] + 110), False, True)
    yield 0.6
    n, seen, solid = barriers_shut()
    check("on floor 2 of the school the ways close", n == seen == solid > 0, f"{n} barriers, {seen} seen, {solid} solid")
    t0 = now()
    for name in [w for w in city_plan.tours if w.startswith(("Route 7", "Route 8"))]:
        yield from walk_way(p, name, city_plan.tours[name], "after the school, ")
    note(f"from the school to the institute's door, sprinting: {now() - t0:.0f} s")


def start_runs():
    q, c = me().get_actor_location(), me().capsule_component.get_scaled_capsule_half_height()
    check("you start on the landing lot", math.hypot(q.x - city_plan.START[0], q.y - city_plan.START[1]) < 100 and abs(q.z - c) < 25,
          f"({q.x:.0f}, {q.y:.0f}), feet {q.z - c:.0f}, {me().get_class().get_name()}")
    who = {a.get_actor_label(): a for a in GS.get_all_actors_of_class(world(), unreal.Character)}
    for name in WAYS:
        p = me() if part(name) == "chase" else who.get("Robot " + name)
        if p is None:
            check(f"{name}: has a robot", False)
            continue
        ctx["runs" if p != me() else "after"].append([walk_way(p, name, city_plan.tours[name]), 0.0])
    if "school" in WANT:
        ctx["after"].append([after_school(me()), 0.0])
    if ctx["runs"]:
        GS.set_global_time_dilation(world(), FASTER)


def finish():
    ctx["phase"] = "done"
    ok = sum(r[0] == "PASS" for r in results)
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(f"{'PASSED' if ok == len(results) else 'FAILED'} {ok} / {len(results)}   ({PHASE}, {time.time() - ctx['started']:.0f} s)\n")
        for s, n, d in sorted(results, key=lambda r: r[0]):
            f.write(f"{s}  {n}  ({d})\n")
        f.write("\n" + "\n".join(notes) + "\n")
    LES.editor_request_end_play()


def tick(dt):
    try:
        ctx["t"] += dt
        if ctx["phase"] == "load":
            if not LES.load_level("/Game/City/Maps/L_City"):
                raise RuntimeError("could not load L_City: run build_city first")
            robots()
            LES.editor_request_begin_play()
            ctx.update(phase="begin", t=0.0)
        elif ctx["phase"] == "begin":
            if LES.is_in_play_in_editor() and world() and me() and now() > 1.0:
                start_runs()
                ctx.update(phase="run", frames=0, t=0.0)
            elif ctx["t"] > 60:
                raise RuntimeError("play did not start")
        elif ctx["phase"] == "run":
            ctx["frames"] += 1
            t = now()
            for run in list(ctx["runs"]):
                if t >= run[1]:
                    pause = next(run[0], None)
                    if pause is None:
                        ctx["runs"].remove(run)
                    else:
                        run[1] = t + pause
            if not ctx["runs"] and ctx["after"]:
                GS.set_global_time_dilation(world(), 1.0)
                ctx["runs"] = [ctx["after"].pop(0)]          # (one after the other)
            if not ctx["runs"]:
                note(f"{ctx['frames'] / max(ctx['t'], 0.1):.0f} steps a second")
                finish()
        elif ctx["phase"] == "done" and not LES.is_in_play_in_editor():
            unreal.unregister_slate_post_tick_callback(ctx["handle"])
            unreal.SystemLibrary.quit_editor()
    except Exception:
        check("the test itself", False, traceback.format_exc())
        finish()


ctx["handle"] = unreal.register_slate_post_tick_callback(tick)
