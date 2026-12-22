"""Throwaway: in-game screenshots of the new helicopter (Mission 2 flight deck, cabin seat, hangar, the teaser,
Mission 1's yard). Saved/HeliShots/*.png. Not part of the build; delete before committing.

Run:  .\\Scripts\\run_build.ps1 _peek_heli -WithRHI -TimeoutSec 900
"""

import os
import shutil
import time
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, ".."))
SHOTS = os.path.join(PROJECT, "Saved", "HeliShots")
LOG = os.path.join(SHOTS, "peek_log.txt")
SAVES = [os.path.join(PROJECT, "Saved", "SaveGames", n) for n in ("Progress.sav", "Breakout.sav")]
WIDTH, HEIGHT = 1600, 900
KEEP_EDITOR_OPEN = True

LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
GS = unreal.GameplayStatics
TL = unreal.GrifinikTestLibrary
lines = []


def note(s):
    lines.append(str(s))
    unreal.log(f"[HeliPeek] {s}")


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


def world():
    return UES.get_game_world()


def player():
    return GS.get_player_pawn(world(), 0)


def pc():
    return GS.get_player_controller(world(), 0)


def actor(label):
    for a in GS.get_all_actors_of_class(world(), unreal.Actor):
        if a.get_actor_label() == label:
            return a
    return None


def editor_actor(label):
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == label:
            return a
    return None


def tp(x, y, z=100.0):
    player().set_actor_location(V(x, y, z), False, True)


def look_at(x, y, z):
    cam = GS.get_player_camera_manager(world(), 0).get_camera_location()
    pc().set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, V(x, y, z)))


def shot(name):
    os.makedirs(SHOTS, exist_ok=True)
    path = os.path.join(SHOTS, name + ".png")
    if os.path.exists(path):
        os.remove(path)
    TL.request_ui_screenshot(path)
    p = player().get_actor_location()
    note(f"shot {name}: player at ({p.x:.0f}, {p.y:.0f}, {p.z:.0f})")


def describe(label):
    a = actor(label)
    if a is None:
        note(f"{label}: not found")
        return
    parts = []
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        m = c.get_editor_property("static_mesh")
        parts.append(f"{c.get_name()}={m.get_name() if m else None}")
    l = a.get_actor_location()
    note(f"{label} at ({l.x:.0f}, {l.y:.0f}, {l.z:.0f}) yaw {a.get_actor_rotation().yaw:.0f}: {', '.join(parts)}")


# a scene: (map, debug start, [(seconds to wait, action)])
def deck_steps():
    return [
        (7.0, lambda: (describe("Helicopter"), describe("Helicopter_Parked"))),
        (0.1, lambda: (tp(-650, -1000), look_at(-1500, 0, 170))),
        (3.0, lambda: shot("M2_FlightDeck")),
        (0.1, lambda: (tp(-850, 330), look_at(-1420, 20, 160))),
        (3.0, lambda: shot("M2_CabinDoor")),
        (0.1, lambda: (tp(-1460, 40, 152), look_at(-1500, -330, 175))),
        (3.0, lambda: shot("M2_Seat_Cockpit")),
        (0.1, lambda: look_at(-1040, 60, 140)),
        (2.0, lambda: shot("M2_Seat_Door")),
        (0.1, lambda: (tp(1000, 1000), look_at(150, 1650, 170))),
        (3.0, lambda: shot("M2_Hangar_Parked")),
    ]


def teaser_steps():
    return [
        (4.0, lambda: (describe("Heli"), look_at(150, -650, 180))),
        (1.0, lambda: shot("Teaser_Heli")),
        (4.0, lambda: look_at(150, -650, 180)),
        (0.5, lambda: shot("Teaser_Heli_Later")),
    ]


def yard_steps():
    # Debug Start 1: you begin free in the staff lobby (no intro); the yard has no ceiling, so jump out there
    return [
        (4.0, lambda: describe("Helicopter")),
        (0.1, lambda: (tp(4750, -8350), look_at(6100, -8800, 200))),
        (3.0, lambda: shot("M1_Yard_Approach")),
        (0.1, lambda: (tp(5300, -9450), look_at(5900, -8800, 160))),
        (3.0, lambda: shot("M1_Heli_Near")),
    ]


SCENES = [("/Game/Offshore/Maps/L_Offshore", "OffshoreDirector", 4, deck_steps),
          ("/Game/Offshore/Maps/L_CityTeaser", None, 0, teaser_steps),
          ("/Game/Breakout/Maps/L_Breakout", "StoryDirector", 1, yard_steps)]

ctx = {"phase": "load", "scene": 0, "i": 0, "t": 0.0, "started": time.time(), "handle": None, "steps": []}


def backup_saves():
    os.makedirs(os.path.dirname(SAVES[0]), exist_ok=True)
    for p in SAVES:
        if os.path.exists(p):
            shutil.copy2(p, p + ".before_peek")
        else:
            open(p + ".none_before_peek", "w").close()


def restore_saves():
    for p in SAVES:
        try:
            if os.path.exists(p + ".before_peek"):
                os.replace(p + ".before_peek", p)
            elif os.path.exists(p + ".none_before_peek"):
                if os.path.exists(p):
                    os.remove(p)
                os.remove(p + ".none_before_peek")
        except Exception:
            note("restore " + p + ": " + traceback.format_exc().splitlines()[-1])


def finish():
    ctx["phase"] = "done"
    try:
        if LES.is_in_play_in_editor():
            LES.editor_request_end_play()
    except Exception:
        pass
    restore_saves()
    os.makedirs(SHOTS, exist_ok=True)
    with open(LOG, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    if ctx["handle"] is not None:
        unreal.unregister_slate_post_tick_callback(ctx["handle"])
    unreal.SystemLibrary.quit_editor()


def tick(dt):
    # load_level and starting Play pump Slate, which calls this again before it returns: never run it inside itself
    if ctx["phase"] == "done" or ctx.get("busy"):
        return
    ctx["busy"] = True
    try:
        step()
    finally:
        ctx["busy"] = False


def step():
    try:
        now = time.time()
        if now - ctx["started"] > 840:
            note("timeout")
            finish()
            return
        ph = ctx["phase"]
        if ph == "load":
            if LES.is_in_play_in_editor():
                return
            if ctx["scene"] >= len(SCENES):
                ctx["phase"], ctx["t"] = "wait_files", now
                return
            mp, dname, ds, steps = SCENES[ctx["scene"]]
            ctx["phase"] = "loading"
            LES.load_level(mp)
            if dname:
                d = editor_actor(dname)
                if d:
                    d.set_editor_property("DebugStart", ds)   # only for this run, the level is not saved
            ctx["steps"], ctx["i"] = steps(), 0
            ctx["phase"], ctx["t"] = "start_pie", now
        elif ph == "start_pie":
            if TL.start_play_in_new_window(WIDTH, HEIGHT):
                ctx["phase"], ctx["t"] = "wait_pie", now
            elif now - ctx["t"] > 30:
                note("PIE did not start")
                finish()
        elif ph == "wait_pie":
            if LES.is_in_play_in_editor() and world() is not None and player() is not None:
                ctx["phase"], ctx["t"] = "steps", now
            elif now - ctx["t"] > 60:
                note("PIE did not start")
                finish()
        elif ph == "steps":
            wait, fn = ctx["steps"][ctx["i"]]
            if now - ctx["t"] >= wait:
                try:
                    fn()
                except Exception:
                    note("step failed: " + traceback.format_exc().splitlines()[-1])
                ctx["t"] = now
                ctx["i"] += 1
                if ctx["i"] >= len(ctx["steps"]):
                    ctx["phase"], ctx["t"] = "end_pie", now
        elif ph == "end_pie":
            if now - ctx["t"] < 1.5:   # let the last screenshot be written
                return
            if LES.is_in_play_in_editor():
                LES.editor_request_end_play()
                ctx["phase"], ctx["t"] = "ended", now
            else:
                ctx["phase"] = "ended"
        elif ph == "ended":
            if not LES.is_in_play_in_editor() and now - ctx["t"] > 2.0:
                mp, dname, _ds, _s = SCENES[ctx["scene"]]
                if dname:
                    d = editor_actor(dname)
                    if d:
                        d.set_editor_property("DebugStart", 0)
                ctx["scene"] += 1
                ctx["phase"] = "load"
        elif ph == "wait_files":
            if now - ctx["t"] > 3.0:
                for n in sorted(os.listdir(SHOTS)) if os.path.isdir(SHOTS) else []:
                    if n.endswith(".png"):
                        note(f"file {n}: {os.path.getsize(os.path.join(SHOTS, n))} bytes")
                finish()
    except Exception:
        note("harness: " + traceback.format_exc())
        finish()


backup_saves()
ctx["handle"] = unreal.register_slate_post_tick_callback(tick)
