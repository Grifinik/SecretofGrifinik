"""Automatic play test for L_Breakout.

Starts Play-In-Editor, then walks a "robot player" through the whole mission by teleporting it
around (following the escort guard, then sneaking after Grifinik and the girl on the girl's trail,
getting lost once, stepping into each story trigger)
and using things with the real Interact (E) code path. It checks that every beat happens, in order
and with the right pacing, and writes PASS/FAIL lines to Saved/test_breakout_report.txt.

It plays the mission twice:
  run 1: the whole story, and you ANSWER the phone (polite soldiers in the elevator)
  run 2: starts at the phone call (the director's DebugStart = 1) and you IGNORE it (guns at the top)

The long scripted parts run at 4x-8x game speed so the test doesn't take half an hour; the pacing
checks measure game time, not real time.

Run:  .\\Scripts\\run_build.ps1 test_breakout -TimeoutSec 1400
"""

import os
import re
import time
import traceback

import unreal

REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "test_breakout_report.txt")
MAP = "/Game/Breakout/Maps/L_Breakout"
TIMEOUT = 1250         # seconds (real time) for the whole test
STEP_TIMEOUT = 150     # seconds (real time) a "wait until" step may keep waiting
FAST = 4.0             # game speed while waiting for scripted scenes
FASTER = 8.0           # game speed while following Grifinik and the girl

KEEP_EDITOR_OPEN = True   # tells run_build.ps1 not to quit; we quit when the test is done

LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
GS = unreal.GameplayStatics

AGAIN = "again"   # a step returns this to be run again a moment later ("wait until ...")

results = []
subtitles = []    # (run, game time, text) every time the subtitle changes
state = {"run": 1}


def check(name, ok, detail=""):
    tag = f"[run {state['run']}] " if state["run"] > 1 else ""
    results.append(("PASS" if ok else "FAIL", tag + name, str(detail)))
    (unreal.log if ok else unreal.log_warning)(f"[BreakoutTest] {'PASS' if ok else 'FAIL'} {tag}{name} {detail}")


def world():
    return UES.get_game_world()


def actor(label):
    for a in GS.get_all_actors_of_class(world(), unreal.Actor):
        if a.get_actor_label() == label:
            return a
    return None


def actors_like(pattern):
    rx = re.compile(pattern)
    return [a for a in GS.get_all_actors_of_class(world(), unreal.Actor) if rx.fullmatch(a.get_actor_label())]


def prop(obj, name):
    return obj.get_editor_property(name)


def hidden(a):
    for n in ("hidden", "bHidden"):
        try:
            return bool(a.get_editor_property(n))
        except Exception:
            pass
    return None


def player():
    return GS.get_player_pawn(world(), 0)


def pc():
    return GS.get_player_controller(world(), 0)


def hud():
    return pc().get_hud()


def director():
    return actor("StoryDirector")


def game_time():
    return GS.get_time_seconds(world())


def speed(x):
    GS.set_global_time_dilation(world(), x)


def tp(x, y, z=100.0):
    player().set_actor_location(unreal.Vector(x, y, z), False, True)


def look_at(x, y, z):
    """Turn the camera toward a point (run it twice: the camera position shifts a little as you turn)."""
    cam = GS.get_player_camera_manager(world(), 0).get_camera_location()
    pc().set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, unreal.Vector(x, y, z)))


def cam_z():
    return GS.get_player_camera_manager(world(), 0).get_camera_location().z


def keycards():
    return [str(n) for n in prop(player(), "Keycards")]


def dist2d(a, b):
    return ((a.x - b.x) ** 2 + (a.y - b.y) ** 2) ** 0.5


def soldiers():
    return [actor(f"Soldier_{i}") for i in range(1, 5)]


def lift_soldiers():
    return [actor(f"Soldier_Elevator_{i}") for i in range(1, 4)]


def end_soldiers():
    return [actor(f"Soldier_Hangar_{i}") for i in range(1, 9)]


def pools():
    return [actor(f"BloodPool_{i}") for i in range(1, 5)]


def fallen(a):
    r = a.get_actor_rotation()
    return abs(r.roll) > 60 or abs(r.pitch) > 60


def material_name(a):
    try:
        return a.static_mesh_component.get_material(0).get_name()
    except Exception as e:
        return f"? {e}"


def said(text, since=0.0):
    return any(text.lower() in s.lower() for run, t, s in subtitles if run == state["run"] and t >= since)


def objective():
    return str(prop(hud(), "ObjectiveText"))


def movement_mode():
    return prop(player(), "character_movement").get_editor_property("movement_mode")


def frozen():
    return bool(prop(player(), "bFrozen"))


def aim_and_use(target_label, x, y, z, name):
    """Steps: aim twice at a point, then check the focus and press E."""
    def aim():
        look_at(x, y, z)

    def use():
        p = player()
        f = prop(p, "FocusActor")
        check(f"looking at {name} -> focus + prompt", f == actor(target_label),
              f"{f.get_actor_label() if f else None} prompt={prop(hud(), 'PromptText')}")
        p.call_method("DoInteract")
    aim.__name__ = f"aim_{name}"
    use.__name__ = f"use_{name}"
    return [(0.3, aim), (0.3, aim), (0.3, use)]


def wait_room_free():
    def fn():
        if prop(director(), "bRoomBusy"):
            return AGAIN
    fn.__name__ = "wait_room_free"
    return (0.3, fn)

# ---------------------------------------------------------------------------
# Run 1: the whole mission, answering the phone
# ---------------------------------------------------------------------------

def s_start_checks():
    p = player()
    check("player is BP_BreakoutPlayer", p is not None and "BP_BreakoutPlayer" in p.get_class().get_name(),
          p.get_class().get_name() if p else None)
    h = hud()
    check("HUD is BP_BreakoutHUD", h is not None and "BP_BreakoutHUD" in h.get_class().get_name(),
          h.get_class().get_name() if h else None)
    check("escort guard waiting in the hub", hidden(actor("Guard_Escort")) is False)
    check("Grifinik hidden at start", hidden(actor("Grifinik")) is True)
    check("soldiers hidden at start", all(hidden(g) for g in soldiers() + lift_soldiers() + end_soldiers()))
    check("blood pools + dead escort hidden at start", all(hidden(b) for b in pools()) and
          hidden(actor("Fallen_Escort")) is True and hidden(actor("Fallen_Escort_Blood")) is True)
    check("guard keycard hidden at start", hidden(actor("Keycard_Level3_Guard")) is True)
    check("alarm lights off at start", hidden(actor("Light_Alarm_000")) is True)
    check("main lights on at start", hidden(actor("Light_Main_000")) is False)
    locked = {n: prop(actor(n), "bLocked") for n in ("Door_Security", "Door_Observation", "Door_StorageA",
                                                     "Door_Security_Office", "Door_SubjectG", "Door_WingC",
                                                     "Door_Elevator")}
    check("doors off the escort path locked at start", all(locked.values()), locked)
    cm = prop(p, "character_movement")
    check("slower walk speed (170)", abs(cm.get_editor_property("max_walk_speed") - 170) < 1 and
          abs(prop(p, "Walk Speed") - 170) < 1, cm.get_editor_property("max_walk_speed"))
    check("sprint speed unchanged (600)", abs(prop(p, "Sprint Speed") - 600) < 1, prop(p, "Sprint Speed"))
    n = len(actors_like(r"Fallen_\d\d")) + 1   # + the escort guard
    check("30-40 dead Foundation guards along the route (with the escort)", 30 <= n <= 40, n)
    sm, gm = material_name(soldiers()[0]), material_name(actor("Guard_Escort"))
    check("the 4 soldiers wear a different uniform than the Foundation guards",
          sm == "MI_Soldier" and gm == "MI_Guard" and material_name(actors_like(r"Fallen_\d\d")[0]) == "MI_Guard",
          f"soldier={sm} guard={gm}")


def s_title():
    check("title text shown", "SECRET OF GRIFINIK" in str(prop(hud(), "BigText")), prop(hud(), "BigText"))


def s_crouch():
    state["cam0"] = cam_z()
    player().call_method("StartCrouch")


def s_crouch_check():
    p = player()
    drop = state["cam0"] - cam_z()
    check("crouch: character crouches", prop(p, "is_crouched") is True)
    check("crouch: camera goes down", drop > 40, f"{drop:.0f} cm")
    p.call_method("StopCrouch")


def s_uncrouch_check():
    check("crouch: stands up again", prop(player(), "is_crouched") is False and abs(cam_z() - state["cam0"]) < 3,
          f"{cam_z():.0f} vs {state['cam0']:.0f}")
    speed(FAST)


def s_wait_card():
    if "Level2" not in keycards():
        return AGAIN
    check("escort guard hands you the Level 2 card", True, keycards())


def s_wait_escort_moving():
    e = actor("Guard_Escort")
    if not prop(e, "bMoving"):
        return AGAIN
    check("escort: guard starts walking, objective 'Follow the guard'", "follow the guard" in objective().lower(),
          objective())


def s_fall_behind():
    tp(100, -500)
    state["e0"] = actor("Guard_Escort").get_actor_location()


def s_escort_waits():
    e = actor("Guard_Escort")
    moved = dist2d(e.get_actor_location(), state["e0"])
    check("escort: guard stops and waits when you fall behind", prop(e, "bPaused") is True and moved < 40,
          f"moved {moved:.0f}")


def follow_guard(stage_done):
    """Stay right behind the escort until the director reaches stage_done."""
    loc = actor("Guard_Escort").get_actor_location()
    tp(loc.x - 60, loc.y, 100)
    if prop(director(), "EscortStage") < stage_done:
        return AGAIN


def s_follow_to_secdoor():
    if follow_guard(2) == AGAIN:
        return AGAIN
    e = actor("Guard_Escort")
    check("escort: guard waits at the security door", dist2d(e.get_actor_location(), unreal.Vector(1090, 95, 0)) < 40,
          e.get_actor_location())
    check("escort: security door unlocked for you", prop(actor("Door_Security"), "bLocked") is False)
    tp(1080, 0)


def s_after_secdoor():
    check("security door opened with Level2 card", prop(actor("Door_Security"), "bOpen") is True)


def s_follow_to_obs():
    if follow_guard(4) == AGAIN:
        return AGAIN
    check("escort: Observation B door opened by the guard", prop(actor("Door_Observation"), "bOpen") is True)
    check("escort: guard brought you to Observation B", actor("Guard_Escort").get_actor_location().y > 600,
          actor("Guard_Escort").get_actor_location())
    check("objective: look through the glass", "glass" in objective().lower(), objective())


def s_try_skip():
    tp(2300, 60)   # in front of the girl's door (the shove happens here) - too early


def s_skip_blocked():
    check("story can't be skipped (the girl's door area does nothing this early)",
          prop(actor("Trigger_Beat2"), "bFired") is False)
    check("girl's door still locked", prop(actor("Door_SubjectG"), "bLocked") is True)


def s_beat1():
    state["t_beat1"] = game_time()
    tp(1850, 500)


def s_after_beat1():
    if prop(director(), "UnlockedBeat") < 2:
        return AGAIN
    check("beat 1: girl behind the glass", said("glass", state["t_beat1"]))
    check("beat 1: she speaks in your head", said("in your head", state["t_beat1"]))
    check("beat 1: the guard takes you to her door", "door" in objective().lower(), objective())


def s_shove():
    state["t_shove"] = game_time()
    tp(2300, 60)


def s_shove_glimpse():
    if hidden(soldiers()[0]):
        return AGAIN
    xs = [round(s.get_actor_location().x) for s in soldiers()]
    check("shove: the guard sees soldiers down the Wing C corridor", all(x > 2750 for x in xs) and
          prop(actor("Door_WingC"), "bOpen") is True, xs)


def s_wait_room():
    if not prop(director(), "bInRoom"):
        return AGAIN
    p = player().get_actor_location()
    state["t_room"] = prop(director(), "RoomStart")
    check("shove: you are pushed into the girl's room", p.y > 320, p)
    check("shove: the door is closed and locked behind you", prop(actor("Door_SubjectG"), "bLocked") is True and
          prop(actor("Door_SubjectG"), "bOpen") is False)
    check("shove: the guard dropped his keycard by the door", hidden(actor("Keycard_Level3_Guard")) is False and
          dist2d(actor("Keycard_Level3_Guard").get_actor_location(), unreal.Vector(2230, 290, 0)) < 30)
    check("shove: alarm (red lights) after you are inside", hidden(actor("Light_Alarm_000")) is False and
          hidden(actor("Light_Main_000")) is True)
    check("shove: gunshots only muffled through the door", said("muffled", state["t_shove"]))
    check("shove: you can move again in the room", not frozen() and movement_mode() != unreal.MovementMode.MOVE_NONE,
          movement_mode())
    pl = player()
    check("scared: you flinch at the shove and the shots (a quick jolt of the camera)", prop(pl, "Flinches") >= 2,
          prop(pl, "Flinches"))
    check("scared: the camera sways a little while you are scared", prop(pl, "FearShakes") >= 1, prop(pl, "FearShakes"))
    check("scared: you hear yourself breathing hard", prop(pl, "Breaths") >= 1, prop(pl, "Breaths"))
    tp(2300, 430)


def s_room_hint_gate():
    check("in the room the girl only talks when you talk to her", not said("Girl:", state["t_room"]))


def s_after_room_talks():
    d = director()
    n = prop(d, "RoomTalks")
    check("room: talked to her and looked around (4+ things)", n >= 4, n)
    check("room: she answers mysteriously", said("came early", state["t_room"]) and said("Girl:", state["t_room"]))
    check("room: drawings of a tall black figure with orange dots", said("orange dots", state["t_room"]))


def s_wait_soldiers():
    if not prop(hud(), "bCinematic"):
        return AGAIN
    state["t_arrive"] = game_time()
    gap = state["t_arrive"] - state["t_room"]
    check("you spend about 1-2 minutes with the girl", 60 <= gap <= 125, f"{gap:.0f}s")


def s_cutscene_checks():
    p = player()
    check("cutscene: black bars on", prop(hud(), "bCinematic") is True)
    check("cutscene: body locked (no walking)", frozen() and movement_mode() == unreal.MovementMode.MOVE_NONE,
          movement_mode())
    check("cutscene: free look (look input not blocked)", pc().is_look_input_ignored() is False)
    r0 = pc().get_control_rotation()
    pc().set_control_rotation(unreal.Rotator(roll=0.0, pitch=r0.pitch, yaw=r0.yaw + 50.0))
    state["yaw_turned"] = r0.yaw + 50.0
    check("cutscene: you stand between the soldiers and the girl",
          dist2d(p.get_actor_location(), unreal.Vector(2300, 545, 0)) < 60, p.get_actor_location())
    check("scared: fear is high when the soldiers come in", prop(p, "Fear") > 0.5, prop(p, "Fear"))
    check("cutscene: girl is behind you",
          dist2d(actor("Girl_SubjectG").get_actor_location(), unreal.Vector(2300, 700, 0)) < 40,
          actor("Girl_SubjectG").get_actor_location())


def s_free_look_kept():
    yaw = pc().get_control_rotation().yaw
    d = abs((yaw - state["yaw_turned"] + 180) % 360 - 180)
    check("cutscene: the camera stays where you turned it", d < 2, f"{yaw:.0f} vs {state['yaw_turned']:.0f}")


def room_finals():
    return [prop(s, "RouteA")[-1] for s in soldiers()]


def s_wait_wander():
    """The soldiers are told to hold their spots: from now on watch them every frame."""
    if not all(prop(s, "bWander") for s in soldiers()):
        return AGAIN
    state["room"] = {"ss": soldiers(), "finals": room_finals(), "arrived": [None] * 4, "max": [0.0] * 4,
                     "moved": [0.0] * 4, "turned": [0.0] * 4}
    state["watch_room"] = True


def watch_room():
    """Every frame while the soldiers stand in the room: how far they move from their spot, and head turns."""
    w = state["room"]
    ss = w["ss"]
    if not all(prop(s, "bWander") for s in ss):   # they turn to Grifinik and shoot: stop watching
        state["watch_room"] = False
        return
    pl = player().get_actor_location()
    for i, s in enumerate(ss):
        l = s.get_actor_location()
        if w["arrived"][i] is None:
            if dist2d(l, w["finals"][i]) < 10:
                w["arrived"][i] = l
            continue
        w["max"][i] = max(w["max"][i], dist2d(l, w["finals"][i]))
        w["moved"][i] = max(w["moved"][i], dist2d(l, w["arrived"][i]))
        if not prop(s, "bMoving"):
            face = unreal.MathLibrary.find_look_at_rotation(l, pl).yaw
            w["turned"][i] = max(w["turned"][i], abs((s.get_actor_rotation().yaw - face + 180) % 360 - 180))


def s_wait_grifinik():
    if hidden(actor("Grifinik")) or not all(fallen(s) for s in soldiers()):
        return AGAIN
    state["watch_room"] = False
    check("cutscene: Grifinik appears", True)
    check("cutscene: the soldiers fall", True)
    check("cutscene: blood pools under them", all(hidden(b) is False for b in pools()))
    xs = [round(s.get_actor_location().x) for s in soldiers()]
    ys = [round(s.get_actor_location().y) for s in soldiers()]
    check("cutscene: the soldiers stand in a line between you and the door",
          all(260 < y < 420 for y in ys) and all(2050 < x < 2560 for x in xs), list(zip(xs, ys)))
    if state.get("room_error"):
        check("room watcher ran without errors", False, state["room_error"])
    w = state.get("room")
    if not w or None in w["arrived"]:
        check("cutscene: all four soldiers reached their spots", False, w and w["arrived"])
        return
    check("cutscene: the soldiers barely move (one small step at most)", max(w["max"]) < 50,
          [round(m) for m in w["max"]])
    alive = sum(1 for m, t in zip(w["moved"], w["turned"]) if m >= 3 or t >= 5)
    check("cutscene: they still shift a little and turn their heads (not frozen)", alive >= 2,
          f"moved {[round(m) for m in w['moved']]} turned {[round(t) for t in w['turned']]}")


def s_wait_lie():
    if prop(player(), "LieTarget") > -100:
        return AGAIN
    state["t_lie"] = game_time()


def s_lying():
    drop = state["cam0"] - cam_z()
    check("you are knocked down: camera low on the floor", drop > 80, f"{drop:.0f} cm lower")
    check("lying: body locked, free look", frozen() and pc().is_look_input_ignored() is False)
    check("scared: a startled jolt at every loud moment (flinches)", prop(player(), "Flinches") >= 5,
          prop(player(), "Flinches"))


def watch_revival():
    """Runs every frame during the revival and remembers what happened, so no short moment is missed."""
    w = state.setdefault("rev", {"aura": False, "niagara_active": False, "glow_max": 0.0, "glow_off_aura": False,
                                 "shadow": False, "z0": None, "sink": False})
    ss = soldiers()
    s0 = ss[0]
    if all(prop(s, "bAuraOn") for s in ss):
        w["aura"] = True
    if s0.get_component_by_class(unreal.NiagaraComponent).is_active():
        w["niagara_active"] = True
    glow = s0.get_component_by_class(unreal.PointLightComponent).get_editor_property("intensity")
    w["glow_max"] = max(w["glow_max"], glow)
    if w["glow_max"] > 1000 and glow < 1 and prop(s0, "bAuraOn"):
        w["glow_off_aura"] = True
    if not hidden(actor("GrifinikShadow")):
        if not w["shadow"]:
            w["z0"] = s0.get_actor_location().z
        w["shadow"] = True
    if w["z0"] is not None and not hidden(s0) and s0.get_actor_location().z < w["z0"] - 20:
        w["sink"] = True


def s_start_watch():
    state["watch_revival"] = True


def s_wait_sunk():
    if not all(hidden(s) for s in soldiers()):
        return AGAIN
    state["watch_revival"] = False
    w = state.get("rev", {})
    if state.get("rev_error"):
        check("revival watcher ran without errors", False, state["rev_error"])
    a = soldiers()[0].get_component_by_class(unreal.NiagaraComponent)
    check("revival: orange particle aura on the dead soldiers (Niagara NS_ArmyAura)",
          w.get("aura") and "NS_ArmyAura" in a.get_editor_property("asset").get_name(),
          f"{a.get_editor_property('asset').get_name()} (particles running: {w.get('niagara_active')}, "
          f"none without a GPU)")
    check("revival: the bodies glow", w.get("glow_max", 0) > 1000, w.get("glow_max"))
    check("revival: the glow stops, the aura stays", w.get("glow_off_aura"))
    check("revival: Grifinik's shadow spreads on the floor", w.get("shadow"))
    check("revival: the bodies slowly sink into his shadow, then they are gone", w.get("sink"))
    check("revival: their aura is off once they are gone", not any(prop(s, "bAuraOn") for s in soldiers()))

# --- Grifinik and the girl leave without you; you follow them and spy on them ---------------------------

def s_wait_leaders_leave():
    g, gr = actor("Girl_SubjectG"), actor("Grifinik")
    if not (prop(g, "bLeading") and prop(g, "bMoving")):
        return AGAIN
    state["t_walk"] = game_time()
    check("Grifinik and the girl leave while you are still on the floor (they don't wait for you)",
          frozen() and prop(player(), "LieTarget") < -100 and prop(gr, "bLeading") is True and
          prop(gr, "bMoving") is True)
    state["walk"] = {"girl": g, "grif": gr, "dir": director(), "trail": [], "fallen": actors_like(r"Fallen_\d\d") + [actor("Fallen_Escort")],
                     "aura_d": {}, "z0": {}, "sink": set(), "widx": prop(director(), "WalkIndex"), "far_lines": []}
    state["watch_walk"] = True


def watch_walk():
    """Every frame while they walk: remember where the girl was (her trail), whether a line of their talk
    started while you were too far away to hear it, and what happens to every dead guard."""
    w = state["walk"]
    now = game_time()
    g = w["girl"].get_actor_location()
    if not w["trail"] or now - w["trail"][-1][0] >= 0.25:
        w["trail"].append((now, g.x, g.y))
        if len(w["trail"]) > 800:
            del w["trail"][:200]
    wi = prop(w["dir"], "WalkIndex")
    if wi != w["widx"]:
        dp = dist2d(g, player().get_actor_location())
        if dp > 850:
            w["far_lines"].append((wi, round(dp)))
        w["widx"] = wi
    gp = w["grif"].get_actor_location()
    for f in w["fallen"]:
        n = f.get_actor_label()
        if n not in w["aura_d"]:
            if prop(f, "bAuraOn"):
                w["aura_d"][n] = dist2d(f.get_actor_location(), gp)
                w["z0"][n] = f.get_actor_location().z
        elif n not in w["sink"] and not hidden(f) and f.get_actor_location().z < w["z0"][n] - 20:
            w["sink"].add(n)


def keep_back(near, far):
    """Go to the newest point of the girl's trail that is at least `near` (and at most `far`) cm behind her."""
    w = state["walk"]
    g, gr = w["girl"].get_actor_location(), w["grif"].get_actor_location()
    for t, x, y in reversed(w["trail"]):
        p = unreal.Vector(x, y, 0.0)
        d = dist2d(p, g)
        if d >= near:
            if d <= far:
                tp(x, y)
                return True
            return False
    return False


def follow_trail():
    """Sneak after them on her trail: close enough to hear them, not so close that Grifinik notices you."""
    w = state["walk"]
    g, gr = w["girl"].get_actor_location(), w["grif"].get_actor_location()
    for t, x, y in reversed(w["trail"]):
        p = unreal.Vector(x, y, 0.0)
        d = dist2d(p, g)
        if d >= 450:
            if d <= 780 and dist2d(p, gr) >= 380:
                tp(x, y)
            return


def s_wait_rise():
    if prop(player(), "LieTarget") < -1:
        return AGAIN
    state["t_rise"] = game_time()


def s_wait_risen():
    if abs(cam_z() - state["cam0"]) > 8:
        return AGAIN
    el = game_time() - state["t_rise"]
    check("scared: you get up slowly (3+ s), still unable to walk", el >= 3.0 and frozen(), f"{el:.1f}s")


def s_wait_getup():
    if frozen():
        return AGAIN
    lie = game_time() - state["t_lie"]
    check("you lie on the floor for about a minute", 45 <= lie <= 110, f"{lie:.0f}s")
    check("cutscene over: black bars off", prop(hud(), "bCinematic") is False)
    check("objective: take the guard's keycard", "keycard" in objective().lower(), objective())
    g = state["walk"]["girl"]
    d = dist2d(g.get_actor_location(), player().get_actor_location())
    check("they did not wait: Grifinik and the girl are already far away", prop(g, "bMoving") is True and d > 900,
          round(d))
    check("scared: the fear fades again once it's quiet", prop(player(), "Fear") < 0.5, prop(player(), "Fear"))


def s_after_getup():
    check("you get back on your feet (camera up)", abs(cam_z() - state["cam0"]) < 8,
          f"{cam_z():.0f} vs {state['cam0']:.0f}")
    tp(2290, 420)


def s_after_card3():
    check("picked up the guard's Level 3 keycard", "Level3" in keycards(), keycards())
    check("objective: follow them, keep your distance", "follow" in objective().lower() and
          "see you" in objective().lower(), objective())
    check("the dead escort guard was collected too (gone, only his blood is left)",
          hidden(actor("Fallen_Escort")) is True and hidden(actor("Fallen_Escort_Blood")) is False)
    sd, gr = actor("GrifinikShadow"), state["walk"]["grif"]
    check("Grifinik's shadow travels under him", hidden(sd) is False and
          dist2d(sd.get_actor_location(), gr.get_actor_location()) < 80)


def s_wing_closed():
    d = actor("Door_WingC")
    check("the Wing C door shut behind them; the guard's card opens it", prop(d, "bOpen") is False and
          prop(d, "bLocked") is False and prop(d, "bRequiresCard") is True and str(prop(d, "RequiredCard")) == "Level3")
    tp(2580, 0)


def s_after_wing():
    check("Wing C door opened with the Level 3 card", prop(actor("Door_WingC"), "bOpen") is True)
    speed(FASTER)


def s_catch_up():
    w = state["walk"]
    d = dist2d(w["girl"].get_actor_location(), player().get_actor_location())
    check("they are far ahead by the time you are through the door", d > 1500, round(d))
    follow_trail()


def s_follow_a_bit():
    follow_trail()
    if prop(director(), "WalkIndex") < 8:
        return AGAIN
    check("walking: you hear the girl talk to Grifinik while you sneak after them", said("Girl:", state["t_walk"]))


def s_echo():
    if "t_echo" not in state:
        state["t_echo"] = game_time()
    keep_back(1100.0, 2300.0)
    if not said("voice echoes", state["t_echo"]):
        return AGAIN
    check("too far to hear the words: only her voice echoing ahead", True)


def s_spy_close():
    keep_back(80.0, 200.0)


def s_spy_check():
    d = director()
    check("spying: come too close and Grifinik stops and turns his head toward you",
          prop(d, "Notices") >= 1 and said("knows you're there", state["t_walk"]), prop(d, "Notices"))


def s_lost_setup():
    w, d = state["walk"], director()
    state["lost0"] = prop(d, "LostCount")
    state["g_lost"] = w["girl"].get_actor_location()
    state["t_lost"] = game_time()
    tp(7300, -4000)   # far away from them (the staff lobby)


def s_lost_wait():
    if prop(director(), "LostCount") <= state["lost0"] or not said("You lost them", state["t_lost"]):
        return AGAIN
    el = game_time() - state["t_lost"]
    g = state["walk"]["girl"].get_actor_location()
    p = player().get_actor_location()
    check("lost them: after a while the screen fades and you pick up their trail again", el >= 38, f"{el:.0f}s")
    check("lost them: you are put back on their trail, a little behind them", dist2d(p, g) < 2200, round(dist2d(p, g)))
    check("they kept walking while you were gone (they never wait)", dist2d(g, state["g_lost"]) > 1500,
          round(dist2d(g, state["g_lost"])))


def s_follow_to_682():
    if prop(director(), "bFollowing"):
        follow_trail()
        return AGAIN
    speed(FAST)
    d, w = director(), state["walk"]
    walk = game_time() - state["t_walk"]
    check("the walk behind Grifinik and the girl takes 5+ minutes", walk >= 270, f"{walk / 60:.1f} min")
    n, total = prop(d, "WalkIndex"), len(prop(d, "WalkKinds"))
    check("walking: you heard (almost) their whole conversation", n >= 0.85 * total, f"{n}/{total}")
    check("walking: Grifinik answers with gestures or silence", said("Grifinik", state["t_walk"]))
    check("walking: they only talk while you are close enough to hear", not w["far_lines"], w["far_lines"][:5])
    fl = w["fallen"]
    check("Grifinik collects every dead guard he passes", prop(d, "Collected") == len(fl) and len(w["aura_d"]) == len(fl),
          f"{prop(d, 'Collected')} collected, {len(w['aura_d'])} glowed, of {len(fl)}")
    far = {k: round(v) for k, v in w["aura_d"].items() if v > 520}
    check("each body only starts to glow when Grifinik is near it", not far, far)

# --- SCP-682: Grifinik breaks it out, the girl greets it, it sniffs you, then the chase ------------------

def s_spy_placed():
    p = player()
    sp = actor("SpySpot").get_actor_location()
    check("682 scene: you hide and watch from the end of the corridor",
          dist2d(p.get_actor_location(), sp) < 80, p.get_actor_location())
    check("682 scene: you cower (camera lower), body locked, free look", abs(prop(p, "LieTarget") + 60) < 1 and
          frozen() and pc().is_look_input_ignored() is False, prop(p, "LieTarget"))
    check("682 scene: black bars on", prop(hud(), "bCinematic") is True)
    m = actor("SCP-682").get_actor_location()
    check("682 scene: the glass is still whole and SCP-682 is inside", hidden(actor("ChamberGlass_682")) is False and
          m.y < -4300, m)
    state["flinch0"], state["breath0"] = prop(p, "Flinches"), prop(p, "Breaths")


def s_wait_glass():
    if not hidden(actor("ChamberGlass_682")):
        return AGAIN
    m = actor("SCP-682").get_actor_location()
    gr = actor("Grifinik").get_actor_location()
    gl = actor("ChamberGlass_682").get_actor_location()
    check("Grifinik breaks the glass (682 is still inside when it shatters)",
          m.y < -4300 and prop(director(), "bMonsterOut") is False, m)
    check("Grifinik stands at the glass, his hand on it, cracks spread", dist2d(gr, gl) < 450 and
          said("hand flat against the glass") and said("Cracks spread"), round(dist2d(gr, gl)))
    check("scared: you flinch when it shatters", prop(player(), "Flinches") > state["flinch0"])


def s_wait_greet():
    if not said("Hello, big one"):
        return AGAIN
    g, m = actor("Girl_SubjectG").get_actor_location(), actor("SCP-682").get_actor_location()
    check("SCP-682 crawls out of the broken chamber", prop(director(), "bMonsterOut") is True and m.y > -4450, m)
    check("the girl greets it warmly, right next to it", dist2d(g, m) < 450 and
          hidden(actor("Girl_SubjectG")) is False, round(dist2d(g, m)))


def s_wait_sniff():
    if not said("SCP-682 sniffs you"):
        return AGAIN
    p = player()
    m = actor("SCP-682")
    dm = dist2d(m.get_actor_location(), p.get_actor_location())
    check("she presses her forehead to its snout", said("forehead against its scaly snout"))
    check("682 sniffs the air, comes over and sniffs you", said("sniffs the air") and dm < 500, round(dm))
    check("Grifinik and the girl vanish before it reaches you", hidden(actor("Girl_SubjectG")) is True and
          hidden(actor("Grifinik")) is True)
    check("scared: fear at its peak, heavy breathing", prop(p, "Fear") > 0.85 and prop(p, "Breaths") > state["breath0"],
          f"fear {prop(p, 'Fear'):.2f}")
    check("682 doesn't chase you yet", prop(m, "bChasing") is False)


def s_wait_run():
    if frozen():
        return AGAIN
    check("then the chase: bars off, you can move, objective 'escape'", prop(hud(), "bCinematic") is False and
          "escape" in objective().lower() and abs(prop(player(), "LieTarget")) < 1, objective())
    check("the chase trigger is used up", prop(actor("Trigger_Beat3"), "bFired") is True)
    state["t_chase"] = game_time()
    tp(9300, -4000)   # run west, toward the staff lobby


def s_chase_on():
    m = actor("SCP-682")
    if not prop(m, "bChasing"):
        return AGAIN
    speed(1.0)
    state["d0"] = dist2d(m.get_actor_location(), player().get_actor_location())
    check("chase: SCP-682 is chasing you", True)
    w = state["walk"]
    state["watch_walk"] = False
    if state.get("walk_error"):
        check("walk watcher ran without errors", False, state["walk_error"])
    check("every collected body sank into his shadow and is gone (only blood is left)",
          all(hidden(f) for f in w["fallen"]) and len(w["sink"]) == len(w["fallen"]) and
          hidden(actor("Fallen_01_Blood")) is False, f"sank {len(w['sink'])}/{len(w['fallen'])}")


def chase_moves(name):
    def fn():
        p = player().get_actor_location()
        d1 = dist2d(actor("SCP-682").get_actor_location(), p)
        check(name, d1 < state["d0"] - 200, f"{state['d0']:.0f} -> {d1:.0f}")
    fn.__name__ = "s_chase_moves"
    return fn


def s_get_caught():
    m = actor("SCP-682").get_actor_location()
    tp(m.x - 240, m.y, 100)


def s_after_caught():
    p = player().get_actor_location()
    cp = actor("Checkpoint_Chase").get_actor_location()
    check("caught -> respawn at checkpoint", dist2d(p, cp) < 150, p)
    m = actor("SCP-682")
    check("caught -> 682 back home", dist2d(m.get_actor_location(), prop(m, "HomeLocation")) < 50 and
          prop(m, "bChasing") is False, m.get_actor_location())
    check("caught -> chase trigger re-armed", prop(actor("Trigger_Beat3"), "bFired") is False)


def s_chase_again():
    t = actor("Trigger_Beat3").get_actor_location()
    tp(t.x, t.y)


def s_after_chase_again():
    check("chase again: it smells you again and comes out", prop(actor("SCP-682"), "bChasing") is True)


def s_wait_out():
    if prop(actor("SCP-682"), "bExiting"):
        return AGAIN
    p = player().get_actor_location()
    state["d0"] = dist2d(actor("SCP-682").get_actor_location(), p)


def s_hide():
    check("chase again: 682 chasing again", prop(actor("SCP-682"), "bChasing") is True)
    check("Grifinik and the girl are gone", hidden(actor("Girl_SubjectG")) is True and
          hidden(actor("Grifinik")) is True)
    l = actor("Locker_Lobby_1").get_actor_location()
    tp(l.x, l.y, 100)


def s_after_hide():
    if prop(actor("SCP-682"), "bChasing"):
        return AGAIN
    check("hiding in a lobby locker detected", prop(player(), "bInHidingSpot") is True)
    check("682 gave up and turns back", prop(actor("SCP-682"), "bMoving") is True)


def s_wait_ring():
    if not prop(director(), "bPhoneAwaiting"):
        return AGAIN
    check("right after the chase your phone rings", said("phone is ringing", state["t_chase"]))
    check("objective: answer [E] or ignore [Q]", "answer" in objective().lower() and "ignore" in objective().lower(),
          objective())
    tp(cx_lobby(), -4000)


def cx_lobby():
    return 7700.0


def s_answer():
    player().call_method("DoInteract")   # E answers, you don't have to look at anything
    state["t_call"] = game_time()
    speed(FAST)


def s_after_answer():
    d = director()
    check("phone answered with E", prop(d, "bPhoneAwaiting") is False and prop(d, "bAnswered") is True)
    check("a calm voice on the phone", said("Voice:", state["t_call"]))


def s_wait_lift_soldiers():
    if hidden(lift_soldiers()[0]):
        return AGAIN
    check("answered: soldiers wait IN the elevator", all(hidden(s) is False for s in lift_soldiers()) and
          all(s.get_actor_location().x < 6700 for s in lift_soldiers()),
          [round(s.get_actor_location().x) for s in lift_soldiers()])


def s_wait_lift_open():
    if prop(actor("Door_Elevator"), "bLocked"):
        return AGAIN
    check("after the call: elevator unlocked", prop(director(), "UnlockedBeat") == 4)
    tp(6820, -4000)


def s_after_lift_door():
    check("elevator door opens with the Level 3 card", prop(actor("Door_Elevator"), "bOpen") is True)
    t = actor("Trigger_Beat4").get_actor_location()
    tp(t.x, t.y)


def s_ride():
    if not prop(hud(), "bCinematic"):
        return AGAIN
    check("ride: elevator doors shut, cutscene", frozen() and prop(actor("Door_Elevator"), "bOpen") is False)


def s_wait_top():
    p = player().get_actor_location()
    if not (p.x < 4400 and p.y < -6400):
        return AGAIN
    check("ride: you arrive at the top", True, p)
    if state["run"] == 1:
        check("ride: the soldiers ride up with you", all(s.get_actor_location().y < -6400 for s in lift_soldiers()),
              [round(s.get_actor_location().y) for s in lift_soldiers()])


def s_wait_top_door():
    if not prop(actor("Door_Elevator_Top"), "bOpen"):
        return AGAIN
    check("the top doors open onto the hangar", True)


def s_wait_end():
    if "END OF MISSION 1" not in str(prop(hud(), "BigText")):
        return AGAIN
    check("mission end text", True, prop(hud(), "BigText"))


def s_ending_answer():
    check("ending (answered): calm, polite soldiers", said("Someone wants to meet you") and said("good guys"))
    check("ending: soldiers in the hangar are spread out and moving",
          all(hidden(s) is False and prop(s, "bWander") for s in end_soldiers()))
    check("ending: free look (look input not blocked)", pc().is_look_input_ignored() is False)


def s_story_rules():
    texts = [s for run, t, s in subtitles if run == 1]
    bad = [s for s in texts if s.lower().startswith("grifinik:")]
    check("Grifinik never says a word", not bad, bad[:3])
    bad = [s for s in texts if any(p in s.lower() for p in ("follow us", "come with us", "take the guard"))]
    check("the girl never says 'follow us' / 'come with us' / 'take the guard's keycard'", not bad, bad[:3])
    check("the girl talks a lot", sum(1 for s in texts if s.startswith("Girl")) >= 15,
          sum(1 for s in texts if s.startswith("Girl")))

# ---------------------------------------------------------------------------
# Run 2: start at the phone call, ignore it
# ---------------------------------------------------------------------------

def editor_director():
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == "StoryDirector":
            return a
    return None


def s_end_pie():
    if LES.is_in_play_in_editor():
        if not state.get("end_requested"):
            speed(1.0)
            state["end_requested"] = True
            LES.editor_request_end_play()
        return AGAIN


def s_start_run2():
    if LES.is_in_play_in_editor():
        return AGAIN
    d = editor_director()
    d.set_editor_property("DebugStart", 1)   # only for this test, the level is not saved
    state["editor_director"] = d             # during Play the actor list shows the play world, so keep it
    state["run"] = 2
    LES.editor_request_begin_play()


def s_wait_pie2():
    if not (LES.is_in_play_in_editor() and world() is not None and player() is not None and director() is not None):
        return AGAIN
    state["editor_director"].set_editor_property("DebugStart", 0)


def s_run2_start():
    p = player().get_actor_location()
    check("debug start: you begin at the chase checkpoint with both cards",
          dist2d(p, actor("Checkpoint_Chase").get_actor_location()) < 150 and "Level3" in keycards(), p)
    speed(FAST)


def s_run2_ring():
    if not prop(director(), "bPhoneAwaiting"):
        return AGAIN
    speed(1.0)
    player().call_method("DoIgnore")   # Q
    state["t_ignore"] = game_time()
    speed(FAST)


def s_after_ignore():
    d = director()
    check("phone ignored with Q", prop(d, "bPhoneAwaiting") is False and prop(d, "bAnswered") is False)
    check("ignored: a threatening text message", said("WE SEE YOU", state["t_ignore"]))


def s_run2_wait_lift():
    if prop(actor("Door_Elevator"), "bLocked"):
        return AGAIN
    check("ignored: nobody waits in the elevator", all(hidden(s) for s in lift_soldiers()))
    tp(6820, -4000)


def s_ending_ignore():
    check("ignored: you ride up alone", said("You are alone"))
    check("ending (ignored): soldiers point guns at you and take you", said("ON THE FLOOR") and said("Take him"))
    door = actor("Door_Elevator_Top").get_actor_location()
    near = [round(dist2d(s.get_actor_location(), door)) for s in end_soldiers()[:2]]
    check("ignored: two soldiers wait right at the elevator doors", all(n < 260 for n in near), near)
    check("ignored: you are knocked down", prop(player(), "LieTarget") < -100)
    check("ending: soldiers in the hangar are moving, not frozen",
          all(prop(s, "bWander") for s in end_soldiers()))


RUN1 = [
    (2.0, s_start_checks), (1.0, s_title),
    (0.3, s_crouch), (0.8, s_crouch_check), (0.8, s_uncrouch_check),
    (0.2, s_wait_card), (0.2, s_wait_escort_moving), (0.5, s_fall_behind), (1.0, s_escort_waits),
    (0.1, s_follow_to_secdoor), *aim_and_use("Door_Security", 1200, 0, 150, "security door"), (0.5, s_after_secdoor),
    (0.1, s_follow_to_obs), (0.3, s_try_skip), (0.5, s_skip_blocked),
    (0.2, s_beat1), (0.5, s_after_beat1),
    (0.3, s_shove), (0.2, s_shove_glimpse), (0.2, s_wait_room), (0.3, s_room_hint_gate),
    *aim_and_use("Talk_Girl", 2200, 500, 110, "the girl"), wait_room_free(),
    (0.1, lambda: tp(2420, 500)), *aim_and_use("Talk_Drawings", 2580, 500, 150, "the drawings"), wait_room_free(),
    (0.1, lambda: tp(2400, 500)), *aim_and_use("Talk_Bed", 2490, 660, 50, "the bed"), wait_room_free(),
    (0.1, lambda: tp(2130, 420)), *aim_and_use("Talk_Window", 2025, 500, 200, "the window"), wait_room_free(),
    (0.2, s_after_room_talks), (0.2, s_wait_soldiers), (2.5, s_cutscene_checks), (0.5, s_free_look_kept),
    (0.2, s_wait_wander), (0.2, s_wait_grifinik),
    (0.2, s_wait_lie), (0.0, s_start_watch), (1.5, s_lying), (0.2, s_wait_sunk),
    (0.2, s_wait_leaders_leave), (0.2, s_wait_rise), (0.1, s_wait_risen), (0.2, s_wait_getup), (2.0, s_after_getup),
    *aim_and_use("Keycard_Level3_Guard", 2230, 290, 4, "the guard's keycard"), (0.5, s_after_card3),
    (0.2, s_wing_closed), *aim_and_use("Door_WingC", 2700, 0, 150, "the Wing C door"), (0.8, s_after_wing),
    (0.2, s_catch_up), (0.2, s_follow_a_bit), (0.2, s_echo), (0.2, s_spy_close), (1.0, s_spy_check),
    (0.2, s_lost_setup), (0.2, s_lost_wait), (0.2, s_follow_to_682),
    (1.5, s_spy_placed), (0.2, s_wait_glass), (0.2, s_wait_greet), (0.2, s_wait_sniff), (0.1, s_wait_run),
    (0.1, s_chase_on), (1.0, chase_moves("chase: 682 runs at you")), (0.1, s_get_caught), (1.0, s_after_caught),
    (0.5, s_chase_again), (2.0, s_after_chase_again), (0.1, s_wait_out),
    (1.0, chase_moves("chase again: 682 comes out of its chamber and runs at you")),
    (0.3, s_hide), (0.3, s_after_hide), (0.3, s_wait_ring), (0.5, s_answer),
    (2.0, s_after_answer), (0.2, s_wait_lift_soldiers), (0.2, s_wait_lift_open),
    *aim_and_use("Door_Elevator", 6700, -4000, 150, "the elevator door"), (0.8, s_after_lift_door),
    (0.2, s_ride), (0.2, s_wait_top), (0.2, s_wait_top_door), (0.2, s_wait_end), (0.5, s_ending_answer),
    (0.1, s_story_rules),
]
RUN2 = [
    (0.5, s_end_pie), (0.5, s_start_run2), (0.5, s_wait_pie2), (1.0, s_run2_start), (0.2, s_run2_ring),
    (3.0, s_after_ignore), (0.2, s_run2_wait_lift),
    *aim_and_use("Door_Elevator", 6700, -4000, 150, "the elevator door"), (0.8, s_after_lift_door),
    (0.2, s_ride), (0.2, s_wait_top), (0.2, s_wait_top_door), (0.2, s_wait_end), (0.5, s_ending_ignore),
]
STEPS = RUN1 + RUN2
POLL = 0.2   # seconds between tries of a "wait until" step

ctx = {"phase": "load", "t": 0.0, "i": 0, "handle": None, "started": time.time(), "step_started": None, "again": False}


def finish():
    ctx["phase"] = "done"
    unreal.log(f"[BreakoutTest] finish() called after step {ctx['i']}")
    try:
        if LES.is_in_play_in_editor():
            speed(1.0)
            LES.editor_request_end_play()
    except Exception:
        pass
    try:
        d = state.get("editor_director") or editor_director()
        if d:
            d.set_editor_property("DebugStart", 0)
    except Exception:
        pass
    passed = sum(1 for r in results if r[0] == "PASS")
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(f"PASSED {passed} / {len(results)}\n\n")
        for r in results:
            f.write(f"{r[0]}  {r[1]}  {r[2]}\n")
        f.write("\nSUBTITLES (run, game time)\n")
        for run, t, s in subtitles:
            f.write(f"{run} {t:7.1f}  {s}\n")
    unreal.log(f"[BreakoutTest] finished: {passed}/{len(results)} passed")
    if ctx["handle"] is not None:
        unreal.unregister_slate_post_tick_callback(ctx["handle"])
    unreal.SystemLibrary.quit_editor()


def record_subtitle():
    try:
        s = str(prop(hud(), "SubtitleText"))
        last = [x for x in subtitles if x[0] == state["run"]]
        if s and (not last or last[-1][2] != s):
            subtitles.append((state["run"], game_time(), s))
    except Exception:
        pass


def tick(dt):
    if ctx["phase"] == "done":
        return
    try:
        now = time.time()
        if now - ctx["started"] > TIMEOUT:
            check("test finished in time", False, f"stuck at {ctx['phase']} step {ctx['i']} "
                                                  f"({STEPS[ctx['i']][1].__name__ if ctx['i'] < len(STEPS) else ''})")
            finish()
            return
        if ctx["phase"] == "load":
            LES.load_level(MAP)
            unreal.SystemLibrary.execute_console_command(UES.get_editor_world(), "MAP CHECK")
            LES.editor_request_begin_play()
            unreal.log("[BreakoutTest] PIE requested")
            ctx["phase"], ctx["t"] = "wait_pie", now
        elif ctx["phase"] == "wait_pie":
            if LES.is_in_play_in_editor() and world() is not None and player() is not None:
                unreal.log("[BreakoutTest] PIE running, starting steps")
                ctx["phase"], ctx["t"] = "steps", now
            elif now - ctx["t"] > 60:
                check("PIE started", False, "Play-In-Editor did not start")
                finish()
        elif ctx["phase"] == "steps":
            if world() is not None and LES.is_in_play_in_editor():
                record_subtitle()
                for key, watcher, err_key in (("watch_revival", watch_revival, "rev_error"),
                                              ("watch_room", watch_room, "room_error"),
                                              ("watch_walk", watch_walk, "walk_error")):
                    if state.get(key):
                        try:
                            watcher()
                        except Exception:
                            state[err_key] = traceback.format_exc().splitlines()[-1]
            wait, fn = STEPS[ctx["i"]]
            if now - ctx["t"] >= (POLL if ctx["again"] else wait):
                if ctx["step_started"] is None:
                    ctx["step_started"] = now
                try:
                    r = fn()
                except Exception:
                    check(fn.__name__, False, traceback.format_exc().splitlines()[-1])
                    r = None
                ctx["t"] = now
                if r == AGAIN and now - ctx["step_started"] < STEP_TIMEOUT:
                    ctx["again"] = True
                    return
                if r == AGAIN:
                    check(fn.__name__ + " (waited too long)", False, f"{STEP_TIMEOUT}s")
                ctx["again"], ctx["step_started"] = False, None
                ctx["i"] += 1
                if ctx["i"] >= len(STEPS):
                    ctx["phase"] = "done"
                    finish()
    except Exception:
        check("test harness", False, traceback.format_exc())
        ctx["phase"] = "done"
        finish()


ctx["handle"] = unreal.register_slate_post_tick_callback(tick)
