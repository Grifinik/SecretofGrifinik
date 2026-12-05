"""Automatic play test for L_Breakout.

Starts Play-In-Editor, then walks a "robot player" through the whole mission by teleporting it
around (following the escort guard, stepping into each story trigger) and using things with the
real Interact (E) code path. It checks that every beat happens, in order and with the right pacing,
and writes PASS/FAIL lines to Saved/test_breakout_report.txt.

The long scripted parts (escort, the conversation and the guards' cutscene) run at 4x game speed
so the test doesn't take minutes; the pacing checks measure game time, not real time.

Run:  .\\Scripts\\run_build.ps1 test_breakout -TimeoutSec 600
"""

import os
import time
import traceback

import unreal

REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "test_breakout_report.txt")
MAP = "/Game/Breakout/Maps/L_Breakout"
TIMEOUT = 480          # seconds (real time) for the whole test
STEP_TIMEOUT = 100     # seconds (real time) a "wait until" step may keep waiting
FAST = 4.0             # game speed while waiting for scripted scenes

KEEP_EDITOR_OPEN = True   # tells run_build.ps1 not to quit; we quit when the test is done

LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
GS = unreal.GameplayStatics

AGAIN = "again"   # a step returns this to be run again a moment later ("wait until ...")

results = []
subtitles = []    # (game time, text) every time the subtitle changes
state = {}


def check(name, ok, detail=""):
    results.append(("PASS" if ok else "FAIL", name, str(detail)))
    (unreal.log if ok else unreal.log_warning)(f"[BreakoutTest] {'PASS' if ok else 'FAIL'} {name} {detail}")


def world():
    return UES.get_game_world()


def actor(label):
    for a in GS.get_all_actors_of_class(world(), unreal.Actor):
        if a.get_actor_label() == label:
            return a
    return None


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


def hud():
    return GS.get_player_controller(world(), 0).get_hud()


def game_time():
    return GS.get_time_seconds(world())


def speed(x):
    GS.set_global_time_dilation(world(), x)


def tp(x, y, z=100.0):
    player().set_actor_location(unreal.Vector(x, y, z), False, True)


def look_at(x, y, z):
    """Turn the camera toward a point (run it twice: the camera position shifts a little as you turn)."""
    pc = GS.get_player_controller(world(), 0)
    cam = GS.get_player_camera_manager(world(), 0).get_camera_location()
    pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, unreal.Vector(x, y, z)))


def cam_z():
    return GS.get_player_camera_manager(world(), 0).get_camera_location().z


def keycards():
    return [str(n) for n in prop(player(), "Keycards")]


def dist2d(a, b):
    return ((a.x - b.x) ** 2 + (a.y - b.y) ** 2) ** 0.5


def guards():
    return [actor(f"Guard_{i}") for i in range(1, 5)]


def pools():
    return [actor(f"BloodPool_{i}") for i in range(1, 5)]


def director():
    return actor("StoryDirector")


def said(text, since=0.0):
    return any(text.lower() in s.lower() for t, s in subtitles if t >= since)


# ---------------------------------------------------------------------------
# Test steps: (seconds to wait BEFORE running, function)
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
    check("4 guards hidden at start", all(hidden(g) for g in guards()))
    check("blood pools hidden at start", all(hidden(b) for b in pools()))
    check("guard keycard hidden at start", hidden(actor("Keycard_Level3_Guard")) is True)
    check("alarm lights off at start", hidden(actor("Light_Alarm_00")) is True)
    check("main lights on at start", hidden(actor("Light_Main_00")) is False)
    locked = {n: prop(actor(n), "bLocked") for n in ("Door_Security", "Door_Observation", "Door_StorageA",
                                                     "Door_Security_Office", "Door_SubjectG", "Door_Exit")}
    check("doors off the escort path locked at start", all(locked.values()), locked)
    cm = prop(p, "character_movement")
    check("slower walk speed (170)", abs(cm.get_editor_property("max_walk_speed") - 170) < 1 and
          abs(prop(p, "Walk Speed") - 170) < 1, cm.get_editor_property("max_walk_speed"))
    check("sprint speed unchanged (600)", abs(prop(p, "Sprint Speed") - 600) < 1, prop(p, "Sprint Speed"))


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
    check("escort: guard starts walking, objective 'Follow the guard'",
          "follow the guard" in str(prop(hud(), "ObjectiveText")).lower(), prop(hud(), "ObjectiveText"))


def s_fall_behind():
    tp(100, -500)
    state["e0"] = actor("Guard_Escort").get_actor_location()


def s_escort_waits():
    e = actor("Guard_Escort")
    moved = dist2d(e.get_actor_location(), state["e0"])
    check("escort: guard stops and waits when you fall behind", prop(e, "bPaused") is True and moved < 40, f"moved {moved:.0f}")


def follow_guard(stage_done):
    """Stay right behind the escort until the director reaches stage_done."""
    e = actor("Guard_Escort")
    loc = e.get_actor_location()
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


def s_go_secdoor():
    tp(1080, 0)


def s_aim_secdoor():
    look_at(1200, 0, 150)


def s_use_secdoor():
    p = player()
    check("looking at security door -> focus", prop(p, "FocusActor") == actor("Door_Security"), prop(p, "FocusActor"))
    p.call_method("DoInteract")


def s_after_secdoor():
    d = actor("Door_Security")
    check("security door opened with Level2 card", prop(d, "bOpen") is True)


def s_follow_to_obs():
    if follow_guard(4) == AGAIN:
        return AGAIN
    check("escort: Observation B door opened by the guard", prop(actor("Door_Observation"), "bOpen") is True)
    check("escort: guard brought you to Observation B", actor("Guard_Escort").get_actor_location().y > 600,
          actor("Guard_Escort").get_actor_location())
    check("objective: look through the glass", "glass" in str(prop(hud(), "ObjectiveText")).lower(),
          prop(hud(), "ObjectiveText"))


def s_try_skip():
    tp(2300, 0)   # the corridor outside the girl's room (beat 3 area) - too early


def s_skip_blocked():
    check("story can't be skipped (beat 3 area ignored this early)", prop(actor("Trigger_Beat3"), "bFired") is False)
    check("girl's door still locked", prop(actor("Door_SubjectG"), "bLocked") is True)


def s_beat1():
    state["t_beat1"] = game_time()
    tp(1850, 500)


def s_after_beat1():
    if prop(actor("Door_SubjectG"), "bLocked"):
        return AGAIN
    check("beat 1: girl behind the glass", said("glass", state["t_beat1"]))
    check("beat 1: she speaks in your head", said("in your head", state["t_beat1"]))
    check("beat 1: girl's door unlocked", True)


def s_beat2():
    state["t_beat2"] = game_time()
    tp(2300, 560)


def s_beat2_locked():
    check("beat 2: guard locks you in", prop(actor("Door_SubjectG"), "bLocked") is True and
          prop(actor("Door_SubjectG"), "bOpen") is False)


def s_wait_alarm():
    if hidden(actor("Light_Alarm_00")):
        return AGAIN
    state["t_alarm"] = game_time()
    check("beat 2: alarm only once you are inside", state["t_alarm"] - state["t_beat2"] > 2.0,
          f"{state['t_alarm'] - state['t_beat2']:.1f}s after entering")
    check("beat 2: main lights off", hidden(actor("Light_Main_00")) is True)


def s_wait_guards():
    if hidden(guards()[0]):
        return AGAIN
    state["t_guards"] = game_time()
    talk = state["t_guards"] - state["t_alarm"]
    check("conversation with the girl lasts about a minute", 50 <= talk <= 90, f"{talk:.0f}s")
    check("conversation: the girl talks", said("Girl:", state["t_alarm"]))
    check("cutscene: black bars on", prop(hud(), "bCinematic") is True)
    check("cutscene: you stand between the guards and the girl",
          dist2d(player().get_actor_location(), unreal.Vector(2300, 545, 0)) < 60, player().get_actor_location())
    check("cutscene: girl is behind you",
          dist2d(actor("Girl_SubjectG").get_actor_location(), unreal.Vector(2300, 700, 0)) < 40,
          actor("Girl_SubjectG").get_actor_location())


def s_wait_grifinik():
    if hidden(actor("Grifinik")) or not all(abs(g.get_actor_rotation().roll) > 60 for g in guards()):
        return AGAIN
    ys = [round(g.get_actor_location().y) for g in guards()]
    check("cutscene: guards came in and face you", all(300 < y < 400 for y in ys), ys)
    check("cutscene: Grifinik appears", True)
    check("cutscene: the guards fall", True)
    check("cutscene: blood pools under them", all(hidden(b) is False for b in pools()))


def s_wait_escape():
    if not prop(actor("Grifinik"), "bMoving"):
        return AGAIN
    cut = game_time() - state["t_guards"]
    check("guards' cutscene lasts about a minute", 45 <= cut <= 90, f"{cut:.0f}s")
    check("cutscene over: controls back", prop(hud(), "bCinematic") is False)
    check("escape: guard keycard visible", hidden(actor("Keycard_Level3_Guard")) is False)
    check("escape: girl's door unlocked+open", prop(actor("Door_SubjectG"), "bLocked") is False and
          prop(actor("Door_SubjectG"), "bOpen") is True)
    check("escape: Wing C door open", prop(actor("Door_WingC"), "bOpen") is True)
    actor("Keycard_Level3_Guard").call_method("Interact", (player(),))


def s_after_card3():
    check("picked up Level3 keycard", "Level3" in keycards(), keycards())


def s_beat3():
    state["t_beat3"] = game_time()
    tp(2300, 0)


def s_after_beat3():
    rolls = [round(abs(g.get_actor_rotation().roll)) for g in guards()]
    check("beat 3: dead guards stand up", all(r < 5 for r in rolls), rolls)
    check("beat 3: blood pools stay", all(hidden(b) is False for b in pools()))


def s_guards_follow():
    gs = guards()
    if not all(prop(g, "bMoving") or hidden(g) for g in gs):
        return AGAIN
    check("beat 3: risen guards walk after Grifinik", all(g.get_actor_location().x > 2350 or hidden(g) for g in gs) or
          all(prop(g, "bMoving") for g in gs), [round(g.get_actor_location().x) for g in gs])
    speed(1.0)


def s_beat4():
    m = actor("SCP-682")
    state["m0"] = m.get_actor_location()
    tp(3950, 0)


def s_after_beat4():
    m = actor("SCP-682")
    check("beat 4: chamber glass gone", hidden(actor("ChamberGlass_682")) is True)
    check("beat 4: 682 is chasing", prop(m, "bChasing") is True)


def s_chase_moves():
    m = actor("SCP-682")
    p = player().get_actor_location()
    d0, d1 = dist2d(state["m0"], p), dist2d(m.get_actor_location(), p)
    check("682 moves toward the player", d1 < d0 - 200, f"{d0:.0f} -> {d1:.0f}")


def s_get_caught():
    m = actor("SCP-682").get_actor_location()
    tp(m.x, m.y + 240, 100)


def s_after_caught():
    p = player().get_actor_location()
    check("caught -> respawn at checkpoint", dist2d(p, unreal.Vector(2950, 0, 0)) < 150, p)
    m = actor("SCP-682")
    check("caught -> 682 back home", dist2d(m.get_actor_location(), unreal.Vector(3400, -800, 0)) < 50 and
          prop(m, "bChasing") is False, m.get_actor_location())
    check("caught -> chase trigger re-armed", prop(actor("Trigger_Beat4"), "bFired") is False)


def s_beat4_again():
    tp(3950, 0)


def s_hide():
    check("beat 4 again: 682 chasing again", prop(actor("SCP-682"), "bChasing") is True)
    tp(3950, 725, 100)   # inside Locker_SideB_1


def s_after_hide():
    check("hiding in locker detected", prop(player(), "bInHidingSpot") is True)
    m = actor("SCP-682")
    check("682 gave up and turns back", prop(m, "bChasing") is False and prop(m, "bMoving") is True)


def s_beat5():
    tp(4600, 0)


def s_after_beat5():
    check("beat 5: phone ringing", prop(actor("Phone"), "bRinging") is True)
    tp(4830, 460)   # in front of the desk (it starts at x=4890; standing inside it pushes you out)


def s_aim_phone():
    loc = actor("Phone").get_actor_location()
    look_at(loc.x, loc.y, loc.z + 5)


def s_answer_phone():
    p = player()
    cam = GS.get_player_camera_manager(world(), 0)
    check("looking at phone -> focus", prop(p, "FocusActor") == actor("Phone"),
          f"{prop(p, 'FocusActor')} player={p.get_actor_location()} cam={cam.get_camera_location()} rot={cam.get_camera_rotation()}")
    p.call_method("DoInteract")


def s_after_answer():
    check("phone answered (stopped ringing)", prop(actor("Phone"), "bRinging") is False)
    check("voice on the phone", "voice" in str(prop(hud(), "SubtitleText")).lower(), prop(hud(), "SubtitleText"))


def s_after_call():
    check("after call: exit door unlocked", prop(actor("Door_Exit"), "bLocked") is False)
    tp(5470, 0)


def s_aim_exit():
    look_at(5600, 0, 150)


def s_use_exit():
    p = player()
    check("looking at exit door -> focus", prop(p, "FocusActor") == actor("Door_Exit"), prop(p, "FocusActor"))
    p.call_method("DoInteract")


def s_after_exit():
    check("exit door opened with Level3 card", prop(actor("Door_Exit"), "bOpen") is True)
    tp(5900, 0)


def s_end():
    check("beat 6: mission end text", "END OF MISSION 1" in str(prop(hud(), "BigText")), prop(hud(), "BigText"))


STEPS = [
    (2.0, s_start_checks), (1.0, s_title),
    (0.3, s_crouch), (0.8, s_crouch_check), (0.8, s_uncrouch_check),
    (0.2, s_wait_card), (0.2, s_wait_escort_moving), (0.5, s_fall_behind), (1.0, s_escort_waits),
    (0.1, s_follow_to_secdoor), (0.3, s_go_secdoor), (0.3, s_aim_secdoor), (0.3, s_aim_secdoor), (0.3, s_use_secdoor), (0.5, s_after_secdoor),
    (0.1, s_follow_to_obs), (0.3, s_try_skip), (0.5, s_skip_blocked),
    (0.2, s_beat1), (0.5, s_after_beat1),
    (0.2, s_beat2), (0.3, s_beat2_locked), (0.2, s_wait_alarm), (0.2, s_wait_guards), (0.2, s_wait_grifinik),
    (0.2, s_wait_escape), (0.3, s_after_card3),
    (0.2, s_beat3), (0.3, s_after_beat3), (0.2, s_guards_follow),
    (0.5, s_beat4), (1.8, s_after_beat4), (0.8, s_chase_moves), (0.1, s_get_caught), (1.0, s_after_caught),
    (0.5, s_beat4_again), (1.8, s_hide), (1.0, s_after_hide),
    (0.5, s_beat5), (0.5, s_after_beat5), (0.5, s_aim_phone), (0.3, s_aim_phone), (0.5, s_answer_phone), (1.0, s_after_answer),
    (10.0, s_after_call), (0.5, s_aim_exit), (0.3, s_aim_exit), (0.5, s_use_exit), (1.5, s_after_exit), (1.0, s_end),
]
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
    passed = sum(1 for r in results if r[0] == "PASS")
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(f"PASSED {passed} / {len(results)}\n\n")
        for r in results:
            f.write(f"{r[0]}  {r[1]}  {r[2]}\n")
        f.write("\nSUBTITLES (game time)\n")
        for t, s in subtitles:
            f.write(f"{t:7.1f}  {s}\n")
    unreal.log(f"[BreakoutTest] finished: {passed}/{len(results)} passed")
    if ctx["handle"] is not None:
        unreal.unregister_slate_post_tick_callback(ctx["handle"])
    unreal.SystemLibrary.quit_editor()


def record_subtitle():
    try:
        s = str(prop(hud(), "SubtitleText"))
        if s and (not subtitles or subtitles[-1][1] != s):
            subtitles.append((game_time(), s))
    except Exception:
        pass


def tick(dt):
    if ctx["phase"] == "done":
        return
    try:
        now = time.time()
        if now - ctx["started"] > TIMEOUT:
            check("test finished in time", False, f"stuck at {ctx['phase']} step {ctx['i']}")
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
            record_subtitle()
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
