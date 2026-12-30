"""How many pictures a second Mission 3's gray city gets with 30 soldiers in the square (nothing is saved in the level).

Puts them there only for this run, plays in a 1600 x 900 window that nobody sees, and measures from four places: the main
street, down in the square, the school's window on floor 2 (down the avenue), the tower's roof (the whole city). Each time without soldiers, with 30 who stand and with 30 who
walk about. Writes Saved/test_city_crowd_report.txt and a picture of each place into Saved/Screenshots/City.

Run:  .\\Scripts\\run_build.ps1 test_city_crowd -WithRHI -Offscreen
"""

import math
import os
import sys
import time
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_offshore as B  # noqa: E402    (its soldiers)
import city_plan as C  # noqa: E402

SAVED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved")
REPORT = os.path.join(SAVED, "test_city_crowd_report.txt")
PICTURES = os.path.abspath(os.path.join(SAVED, "Screenshots", "City"))
KEEP_EDITOR_OPEN = True
HOW_MANY = int(os.environ.get("CROWD", "30"))
SECONDS = 4.0                    # each measurement
SQUARE = C.rect(C.plan["open_places"]["square"])
PLACES = {"main street": ((3000, 0, 100), 0.0, 2.0), "square": ((SQUARE[0] + 1500, SQUARE[3] - 800, 100), -40.0, 2.0),
          "school window": ((*C.spot("School", 38760, 300), 480), 180.0, -3.0),
          "tower roof": ((*C.spot("Tower", 15200, 4720), 3160), -80.0, -30.0)}
LES, UES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
GS, SL, TL, V = unreal.GameplayStatics, unreal.SystemLibrary, unreal.GrifinikTestLibrary, unreal.Vector
lines = []
ctx = {"phase": "load", "gen": None, "wake": 0.0, "t": 0.0, "frames": None}


def say(text):
    lines.append(text)
    unreal.log("[Crowd] " + text)


def world():
    return UES.get_game_world()


def command(text):
    SL.execute_console_command(world(), text)


def crowd():
    """Rows and small groups in the square, everybody looks at the institute's door."""
    for i in range(HOW_MANY):
        x, y = SQUARE[0] + 2200 + (i % 6) * 1100, SQUARE[1] + 1600 + (i // 6) * 1300
        B.person(f"Crowd{i}", (x + (i * 137) % 260, y + (i * 211) % 240, B.FZ), -90.0, ("Squaddie", "Elite")[i % 3 == 0], "Soldier")


def measure(what):
    yield 1.5
    ctx["frames"] = []
    yield SECONDS
    f, ctx["frames"] = sorted(ctx["frames"]), None
    mid, slow = f[len(f) // 2], f[int(len(f) * 0.95)]
    say(f"{what:42} {len(f) / sum(f):5.0f} pictures/s   (usual {mid * 1000:.1f} ms, slow ones {slow * 1000:.1f} ms)")


def script():
    yield 2.0
    level = int(os.environ.get("QUALITY", "2"))              # 2 is High, what the game runs with here (the editor alone would take 3)
    for c in ("t.MaxFPS 0", "r.VSync 0", "r.VSyncEditor 0", *(f"sg.{q}Quality {level}" for q in (
            "ViewDistance", "AntiAliasing", "Shadow", "GlobalIllumination", "Reflection", "PostProcess", "Texture", "Effects", "Foliage",
            "Shading"))):
        command(c)
    me, pc = GS.get_player_character(world(), 0), GS.get_player_controller(world(), 0)
    size = TL.get_viewport_size(world())
    people = [a for a in GS.get_all_actors_of_class(world(), unreal.Actor) if a.get_actor_label().startswith("Crowd")]
    say(f"{size.x} x {size.y}, {len(people)} soldiers, screen percentage {SL.get_console_variable_float_value('r.ScreenPercentage'):.0f}, "
        f"quality {level}")
    walked = []
    me.character_movement.set_movement_mode(unreal.MovementMode.MOVE_FLYING)
    for state in ("no soldiers", f"{len(people)} stand", f"{len(people)} walk"):
        for a in people:
            off = state == "no soldiers"
            a.set_actor_hidden_in_game(off)
            a.set_actor_tick_enabled(not off)
            for c in a.get_components_by_class(unreal.SkeletalMeshComponent):
                c.set_component_tick_enabled(not off)
            if state.endswith("walk"):
                a.call_method("Wander", (a.get_actor_location(), 500.0, me))
        for name, (at, yaw, pitch) in PLACES.items():
            me.set_actor_location(V(*at), False, True)
            pc.set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
            was = [a.get_actor_location() for a in people]
            yield from measure(f"{name}, {state}")
            if state.endswith("walk"):
                walked.append(sum(1 for a, p in zip(people, was) if a.get_actor_location().distance(p) > 10.0))
            if state.endswith("walk"):
                TL.request_ui_screenshot(os.path.join(PICTURES, name.replace(" ", "_") + ".png"))
                yield 0.6
    say(f"how many went somewhere, in each place: {walked}")


def finish():
    ctx["phase"] = "done"
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    LES.editor_request_end_play()


def tick(dt):
    try:
        ctx["t"] += dt
        t = time.perf_counter()
        if ctx["frames"] is not None and "last" in ctx:
            ctx["frames"].append(t - ctx["last"])
        ctx["last"] = t
        if ctx["phase"] == "load":
            if not LES.load_level("/Game/City/Maps/L_City"):
                raise RuntimeError("could not load L_City: run build_city first")
            crowd()
            os.makedirs(PICTURES, exist_ok=True)
            if not TL.start_play_in_new_window(1600, 900):
                raise RuntimeError("play did not start")
            ctx.update(phase="begin", t=0.0)
        elif ctx["phase"] == "begin":
            if LES.is_in_play_in_editor() and world() and GS.get_player_character(world(), 0):
                ctx.update(phase="run", gen=script())
            elif ctx["t"] > 90:
                raise RuntimeError("play did not start in 90 s")
        elif ctx["phase"] == "run":
            if t >= ctx["wake"]:
                pause = next(ctx["gen"], "end")
                if pause == "end":
                    finish()
                elif pause:
                    ctx["wake"] = t + pause
        elif ctx["phase"] == "done" and not LES.is_in_play_in_editor():
            unreal.unregister_slate_post_tick_callback(ctx["handle"])
            SL.quit_editor()
    except Exception:
        say("FAILED: " + traceback.format_exc())
        finish()


ctx["handle"] = unreal.register_slate_post_tick_callback(tick)
