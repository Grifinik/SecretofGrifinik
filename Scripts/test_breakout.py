"""Automatic play test for L_Breakout.

Starts Play-In-Editor, then walks a "robot player" through the whole mission by teleporting it
around (following the escort guard, then sneaking after Grifinik and the girl on the girl's trail,
getting lost once, stepping into each story trigger). The robot teleports; the game itself never does
while you follow them (fear makes you RUN into cover, and when you are lost you only hear where they are).
and using things with the real Interact (E) code path. It checks that every beat happens, in order
and with the right pacing, and writes PASS/FAIL lines to Saved/test_breakout_report.txt.

It plays the mission three times:
  run 1: the whole story, and you ANSWER the phone (polite soldiers in the elevator). The save file is deleted
         first, so this is a first playthrough: you talk to the girl and pick her questions (keys 1 2 3).
  run 2: starts at the phone call (the director's DebugStart = 1) and you IGNORE it (guns at the top)
  run 3: starts locked in with the girl (DebugStart = 2): a later playthrough, so you can skip her conversation

The long scripted parts run at 4x-8x game speed so the test doesn't take half an hour; the pacing
checks measure game time, not real time.

Run:  .\\Scripts\\run_build.ps1 test_breakout -TimeoutSec 1400
"""

import math
import os
import re
import sys
import time
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import watchman  # noqa: E402    (he looks at everybody while this test runs)

REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "test_breakout_report.txt")
MAP = "/Game/Breakout/Maps/L_Breakout"
TIMEOUT = 1250         # seconds (real time) for the whole test
STEP_TIMEOUT = 150     # seconds (real time) a "wait until" step may keep waiting
FAST = 4.0             # game speed while waiting for scripted scenes
FASTER = 8.0           # game speed while following Grifinik and the girl
RUN_SPEED = 650.0      # build_gameplay.py: how fast fear carries you into a hiding spot (cm/s)
SAVE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "SaveGames", "Breakout.sav")
# The menu's progress save (where Continue starts). Playing the mission writes it, so the test puts your own
# Progress.sav aside first and brings it back at the end.
PROGRESS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "SaveGames", "Progress.sav")
PROGRESS_ASIDE = PROGRESS + ".before_test"
PROGRESS_NONE = PROGRESS + ".none_before_test"
WRONG_WAY = "I don't think they went this way"   # build_gameplay.py WRONG_WAY_LINE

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


_found = {"world": None, "actors": {}}


def actor(label):
    """The actor with this label in the running game. Remembered per Play session: the level has thousands of
    actors, and some are looked up every frame."""
    w = world()
    try:
        same = _found["world"] is not None and w is not None and _found["world"] == w
    except Exception:
        same = False
    if not same:
        _found["world"], _found["actors"] = w, {}
    a = _found["actors"].get(label)
    if a is not None and unreal.SystemLibrary.is_valid(a):
        return a
    for a in GS.get_all_actors_of_class(w, unreal.Actor):
        if a.get_actor_label() == label:
            _found["actors"][label] = a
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


def step_dist2d(p, a, b, longest=800.0):
    """How close something moving from a to b (one frame) came to p: at 8x speed a fast glow can pass its closest
    point between two frames. A jump longer than `longest` is not a movement: then only b counts."""
    dx, dy = b.x - a.x, b.y - a.y
    l2 = dx * dx + dy * dy
    if l2 < 1e-6 or l2 > longest * longest:
        return dist2d(p, b)
    t = max(0.0, min(1.0, ((p.x - a.x) * dx + (p.y - a.y) * dy) / l2))
    qx, qy = a.x + t * dx, a.y + t * dy
    return ((p.x - qx) ** 2 + (p.y - qy) ** 2) ** 0.5


def clear_line(a, b):
    """The director's own line-of-sight test (nothing solid between a and b)."""
    r = director().call_method("ClearLine", (a, b))
    return bool(r[0] if isinstance(r, tuple) else r)


def sees_them(p=None):
    """Could you see Grifinik or the girl from where you stand (the same test the director uses)?"""
    p = p or player().get_actor_location()
    eye = unreal.Vector(p.x, p.y, p.z + 60.0)
    g, gr = actor("Girl_SubjectG").get_actor_location(), actor("Grifinik").get_actor_location()
    return clear_line(eye, unreal.Vector(g.x, g.y, 120.0)) or clear_line(eye, unreal.Vector(gr.x, gr.y, 160.0))


def soldiers():
    return [actor(f"Soldier_{i}") for i in range(1, 5)]


def lift_soldiers():
    return [actor(f"Soldier_Elevator_{i}") for i in range(1, 4)]


def end_soldiers():
    return [actor(f"Soldier_Outside_{i}") for i in range(1, 9)]


def pools():
    return [actor(f"BloodPool_{i}") for i in range(1, 5)]


def fallen(a):
    return bool(prop(a, "bDead"))


def body(a):
    """The template mannequin of a story actor (its Body component)."""
    for c in a.get_components_by_class(unreal.SkeletalMeshComponent):
        if c.get_name().startswith("Body"):
            return c
    return None


def playing_on(mesh):
    """The name of the animation a body plays."""
    ai = mesh.get_anim_instance()
    an = ai.get_animation_asset() if ai else None
    return an.get_name() if an else ""


def playing(a):
    """The animation a person's body plays now."""
    b = [c for c in a.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name().startswith("Body")][0]
    x = b.get_anim_instance().get_animation_asset()
    return x.get_name() if x else "nothing"


def gun(a):
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        if c.get_name().startswith("Gun"):
            return c
    return None


def body_look(a):
    """(mesh, material of slot 0, mannequin shown, placeholder cylinder shown)"""
    b = body(a)
    if b is None:
        return None
    try:
        m = b.get_skeletal_mesh_asset()
    except Exception:
        m = b.get_editor_property("skeletal_mesh_asset")
    mt = b.get_material(0)
    if isinstance(mt, unreal.MaterialInstanceDynamic):   # (Grifinik's mood colour makes a copy of his while you play)
        mt = mt.get_editor_property("parent")
    return (m.get_name() if m else None, mt.get_name() if mt else None,
            b.is_visible(), a.static_mesh_component.is_visible())


def comp(a, name):
    for c in a.get_components_by_class(unreal.SceneComponent):
        if c.get_name() == name or c.get_name().startswith(name + "_"):
            return c
    return None


def own_hands(p, weapon, who):
    """Your own arms: (on this weapon and seen, the right clothes, the same arms of your body are hidden)."""
    h, body = comp(p, weapon + "Hands"), prop(p, "CamRig")
    return (h.is_visible(), h.static_mesh.get_name() == f"SM_{who}_Hands_{weapon}",
            all(body.is_bone_hidden_by_name(f"upperarm_{s}") for s in "lr"))


def no_hands(p):
    body = prop(p, "CamRig")
    return not any(comp(p, w + "Hands").is_visible() for w in ("Pistol", "Rifle")) and not any(
        body.is_bone_hidden_by_name(f"upperarm_{s}") for s in "lr")


def glow_color(a, name):
    """The colour of one of Grifinik's glowing armour parts, read from its material (r, g, b)."""
    real = bool(prop(a, "bRealBody"))   # (his realistic body: the visor and the chest line are material slot 1)
    c0 = body(a) if real else comp(a, name)
    m = c0.get_material(1 if real else 0) if c0 else None
    if m is None:
        return None
    for fn in ("k2_get_vector_parameter_value", "get_vector_parameter_value"):
        if hasattr(m, fn):
            try:
                c = getattr(m, fn)("MoodColor" if real else "Color")
                return (round(c.r, 2), round(c.g, 2), round(c.b, 2))
            except Exception:
                pass
    return None


def visor_color(a):
    """The colour of Grifinik's curved visor (the middle of the arc)."""
    return glow_color(a, "VisorArc3")


def mat_of(a, name):
    c0 = comp(a, name)
    m = c0.get_material(0) if c0 else None
    return m.get_name() if m else None


GREEN_PARTS = [f"VisorArc{i}" for i in range(1, 7)] + [f"ChestArc{i}" for i in range(1, 7)] + ["SpeckL", "SpeckR"]
ORANGE_PARTS = [f"Flank{s}{i}" for s in ("L", "R", "LowL", "LowR") for i in range(1, 4)] + \
    [f"Arm{p}{s}{i}" for s in "LR" for p in "UF" for i in range(1, 7)] + \
    ["OrbShoulderL", "OrbShoulderR", "OrbKneeL", "OrbKneeR"]


def armour_look(a):
    """(visor colour, chest line colour, shoulder speck colour, materials of some of the orange parts)"""
    return (visor_color(a), glow_color(a, "ChestArc4"), glow_color(a, "SpeckL"),
            tuple(mat_of(a, n) for n in ("FlankL1", "ArmUL1", "OrbShoulderL", "OrbKneeR")))


def red(c):
    return c is not None and c[0] > 0.5 and c[1] < 0.2


def green(c):
    return c is not None and c[1] > 0.5 and c[0] < 0.2


ANIM_WATCH = ("Guard_Escort", "Girl_SubjectG", "Grifinik", "Soldier_1")


def watch_anims():
    """Every frame of run 1: which animation each of them plays while moving / standing, and the colour of
    Grifinik's visor whenever he can be seen (red/green, in the order it happened)."""
    w = state["anims"]
    for n, a in w["actors"].items():
        w["seen"].setdefault(n, set()).add((bool(prop(a, "bMoving") and not prop(a, "bPaused")), prop(a, "CurAnim")))
    gr = w["actors"]["Grifinik"]
    if not hidden(gr):
        mode = "red" if prop(gr, "bHostile") else "green"
        if not w["visor"] or w["visor"][-1][0] != mode:
            w["visor"].append((mode,) + armour_look(gr))
    if "guard_turn" in state:
        watch_guard_turn()


def watch_guard_turn():
    """From the moment you fall behind: how fast the escort's body turns, how far he looks round, whether he steps."""
    e, w = actor("Guard_Escort"), state["guard_turn"]
    now, yaw = game_time(), body(e).get_world_rotation().yaw
    if w["t"] and now > w["t"]:
        w["fast"] = max(w["fast"], abs((yaw - w["yaw"] + 180) % 360 - 180) / (now - w["t"]))
    w["t"], w["yaw"] = now, yaw
    if prop(e, "bPaused"):
        w["look"] = max(w["look"], abs(unreal.GrifinikStoryLibrary.get_look_yaw(body(e))))
        w["steps"] = w["steps"] or prop(e, "CurAnim") == 4


def visor_modes():
    return [v[0] for v in state["anims"]["visor"]]


def chest(a):
    """Where the mannequin's chest is (between the pelvis and the upper spine)."""
    b = body(a)
    p0, p1 = b.get_socket_location("pelvis"), b.get_socket_location("spine_05")
    return unreal.Vector((p0.x + p1.x) / 2, (p0.y + p1.y) / 2, (p0.z + p1.z) / 2)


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


def scene():
    """Your part in the scene in the girl's room (Source: GrifinikSceneView): NONE, STAND, FALL, SIT or GET_UP."""
    return unreal.GrifinikSceneView.of(player()).get_stage()


def on_floor():
    return unreal.GrifinikSceneView.of(player()).is_down()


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
    check("a longer sprint: 9 s before you are out of breath (the template: 3)",
          abs(prop(p, "Sprint Time") - 9.0) < 0.01 and abs(prop(p, "Sprint Meter") - 9.0) < 0.01,
          (prop(p, "Sprint Time"), prop(p, "Sprint Meter")))
    n = len(actors_like(r"Fallen_\d\d")) + 1   # + the escort guard
    check("30-40 dead Foundation guards along the route (with the escort)", 30 <= n <= 40, n)
    rooms = {re.sub(r"_\d$", "", a.get_actor_label()[len("Sign_Room_"):]) for a in actors_like(r"Sign_Room_.+")}
    junctions = actors_like(r"Sign_Junction_\d\d")
    check("the facility is much bigger: 60+ more rooms, each with a sign over its doorway, and signs where the "
          "maze corridors branch off", len(rooms) >= 60 and len(junctions) >= 10,
          f"{len(rooms)} rooms, {len(junctions)} junction signs")
    rd = actors_like(r"Door_Room_.+")
    locked = [a for a in rd if prop(a, "bLocked")]
    opened = [n for n in ("CELL_N2", "CELL_N4", "CELL_M1", "CELL_M3", "CELL_E2", "CELL_S1", "CELL_S3")
              if actor(f"Sign_Room_{n}") and not actor(f"Door_Room_{n}")]
    check("doors of the new rooms: some cells stand open, some rooms are locked, the rest open with E",
          len(rd) >= 15 and len(opened) >= 5 and len(locked) >= 5 and not any(prop(a, "bOpen") for a in rd),
          f"{len(rd)} doors, {len(opened)} cells open, {len(locked)} locked")
    far = actors_like(r"Dead_\d\d")
    check("more dead guards lie out in the rest of the facility, in death poses",
          len(far) >= 12 and all(prop(a, "bDead") and prop(a, "CurAnim") == 9 for a in far), len(far))
    state["dead_far"] = far
    sm, gm = material_name(soldiers()[0]), material_name(actor("Guard_Escort"))
    check("the 4 soldiers wear a different uniform than the Foundation guards",
          sm == "MI_Soldier" and gm == "MI_Guard" and material_name(actors_like(r"Fallen_\d\d")[0]) == "MI_Guard",
          f"soldier={sm} guard={gm}")
    # everyone wears their realistic body (import_characters.py)
    guard, sold = ("SKM_Guard_v2", "M_Guard_v2"), ("SKM_Villain_v2", "M_Villain_v2")
    want = {"Girl_SubjectG": ("SKM_Girl_v2", "M_Girl_v2"), "Grifinik": ("SKM_Grifinik_v2", "M_Grifinik_v2"),
            "Guard_Escort": guard, "Fallen_01": guard, "Fallen_Escort": guard, "Soldier_1": sold,
            "Soldier_Elevator_1": sold, "Soldier_Outside_1": sold}
    looks = {n: body_look(actor(n)) for n in want}
    bad = {n: looks[n] for n in want if not looks[n] or looks[n][:2] != want[n]}
    check("guards, soldiers, Grifinik and the girl wear their realistic bodies", not bad, bad)
    worn = [c.get_name() for n in want if bool(prop(actor(n), "bRealBody"))
            for c in actor(n).get_components_by_class(unreal.StaticMeshComponent)
            if c.get_name().startswith(("Gear", "Helmet", "Visor", "ChestPlate")) and c.is_visible()]
    check("...with their own gear: no graybox helmets, vests or armour on top", not worn and
          bool(prop(actor("Guard_Escort"), "bRealBody")), worn[:5])
    every = actors_like(r"Fallen_\d\d") + actors_like(r"Dead_\d\d") + soldiers() + lift_soldiers() + end_soldiers() + \
        [actor(n) for n in ("Girl_SubjectG", "Grifinik", "Guard_Escort", "Fallen_Escort")]
    shown = [a.get_actor_label() for a in every if not (body_look(a) and body_look(a)[2] and not body_look(a)[3])]
    check("every character shows its mannequin, no placeholder cylinders", not shown and len(every) > 50, shown[:5])
    e = actor("Guard_Escort")
    feet = body(e).get_world_location().z
    check("the mannequins stand on the floor", abs(feet) < 5, f"feet at z {feet:.1f}")
    gs, gg = body(actor("Grifinik")).get_world_scale().z, body(actor("Girl_SubjectG")).get_world_scale().z
    check("Grifinik is the tallest (x1.22), the girl a teenager (x0.865: 157 cm)", abs(gs - 1.22) < 0.01 and abs(gg - 0.865) < 0.001,
          f"{gs:.2f} / {gg:.2f}")
    armed = soldiers() + lift_soldiers() + end_soldiers()
    check("the grey soldiers carry rifles (rifle poses), the guards do not",
          all(gun(a).is_visible() and prop(a, "AnimSet") == 1 for a in armed) and not gun(e).is_visible() and
          prop(e, "AnimSet") == 0)
    check("...the rifles hang on their right hands", all(str(gun(a).get_attach_socket_name()) == "hand_r" for a in armed),
          str(gun(armed[0]).get_attach_socket_name()))
    dead = actors_like(r"Fallen_\d\d")
    check("the dead guards lie in death poses (template death animations, fallen forward and backward)",
          all(prop(a, "bDead") and prop(a, "CurAnim") == 9 for a in dead) and
          len({prop(a, "DeathAnim") for a in dead}) == 2, sorted({prop(a, "DeathAnim") for a in dead}))
    dead.sort(key=lambda a: a.get_actor_label())
    lie = [p.get_name() if p else f"the end of fall {prop(a, 'DeathAnim')}" for a, p in ((a, prop(a, "DeadPose")) for a in dead)]
    off = []
    for a in dead:
        w, f, r = prop(a, "DeathOffset"), a.get_actor_forward_vector(), a.get_actor_right_vector()
        off.append(round(dist2d(chest(a), a.get_actor_location() + f * w.x + r * w.y)))
    check("...in at least eight different ways, never two neighbours the same, each with his chest where his blood is",
          len(set(lie)) >= 8 and all(x != y for x, y in zip(lie, lie[1:])) and max(off) < 60, (len(set(lie)), max(off)))
    gr = actor("Grifinik")
    real = bool(prop(gr, "bRealBody"))
    if real:   # his armour is one model with the body
        c1 = body(gr).get_material(1)
        worn = [c.get_name() for c in gr.get_components_by_class(unreal.StaticMeshComponent) if c.is_visible()]
        check("Grifinik wears his real armour (nothing of the graybox one on top)", not worn and c1 is not None and
              "BP_Grifinik" in gr.get_class().get_name(), (worn[:5], c1.get_name() if c1 else None))
    else:
        bones = {"Helmet": "head", "VisorArc1": "head", "VisorArc6": "head", "ChestPlate": "spine_05",
                 "ChestArc1": "spine_05", "ChestArc6": "spine_05", "FlankL1": "spine_05", "FlankLowL3": "spine_03",
                 "FlankR1": "spine_05", "FlankLowR3": "spine_03", "ArmUL1": "upperarm_l", "ArmFL6": "lowerarm_l",
                 "ArmUR1": "upperarm_r", "ArmFR6": "lowerarm_r", "OrbShoulderL": "clavicle_l", "SpeckL": "clavicle_l",
                 "OrbShoulderR": "clavicle_r", "SpeckR": "clavicle_r", "OrbKneeL": "calf_l", "OrbKneeR": "calf_r",
                 "ShoulderL": "clavicle_l", "ShoulderR": "clavicle_r", "Belt": "pelvis",
                 "BracerL": "lowerarm_l", "BracerR": "lowerarm_r"}
        bad = {}
        for n, b in bones.items():
            c = comp(gr, n)
            got = (c.get_attach_parent().get_name() if c and c.get_attach_parent() else None,
                   str(c.get_attach_socket_name()) if c else None, c.is_visible() if c else None)
            if not c or not got[0].startswith("Body") or got[1] != b or not got[2]:
                bad[n] = got
        check("Grifinik wears the armour from the sketch: helmet with a curved visor, chest plate with a curved line, "
              "brackets down his sides, lightning down his arms, orbs on his shoulders and knees, belt, bracers "
              "(fixed to his bones)", not bad and "BP_Grifinik" in gr.get_class().get_name(), bad)
    gear_bad = {}
    for who, cls, want in GEAR_CHECK:
        a = actor(who)
        if not a or cls not in a.get_class().get_name():
            gear_bad[who] = a.get_class().get_name() if a else None
            continue
        if prop(a, "bRealBody"):
            continue   # (its helmet and vest are part of the body)
        for n, b in want.items():
            c = comp(a, n)
            got = (c.get_attach_parent().get_name() if c and c.get_attach_parent() else None,
                   str(c.get_attach_socket_name()) if c else None, c.is_visible() if c else None)
            if not c or not got[0].startswith("Body") or got[1] != b or not got[2]:
                gear_bad[f"{who}.{n}"] = got
    check("the girl (and everyone still a mannequin) wears the graybox gear, fixed to the bones (girl: hair, hospital "
          "band)", not gear_bad, gear_bad)
    if not prop(actor("Girl_SubjectG"), "bRealBody"):
        hd = comp(actor("Girl_SubjectG"), "GearHair").get_world_location()
        hs = body(actor("Girl_SubjectG")).get_socket_location("head")
        check("...and her hair sits on her head", dist2d(hd, hs) < 10 and 0 < hd.z - hs.z < 20,
              (round(dist2d(hd, hs)), round(hd.z - hs.z)))
    names = [c.get_name() for c in gr.get_components_by_class(unreal.SceneComponent)]
    old = [n for n in names if re.match(r"(Visor|Crest|Chevron[LR]|Buckle)(_|$)", n)]
    check("the old orange V stripe on his chest (and the old visor slit) are gone", not old, old)
    if not real:
        off = {n: glow_color(gr, n) for n in GREEN_PARTS if not green(glow_color(gr, n))}
        off.update({n: mat_of(gr, n) for n in ORANGE_PARTS if mat_of(gr, n) != "MI_GrifTrim"})
        check("green: the visor, the line across his chest and the specks in his shoulder orbs; orange: everything else",
              not off, off)
        fw = gr.get_actor_forward_vector()

        def ahead(a, b):
            la, lb = comp(gr, a).get_world_location(), comp(gr, b).get_world_location()
            return (la.x - lb.x) * fw.x + (la.y - lb.y) * fw.y + (la.z - lb.z) * fw.z
        va, ca = ahead("VisorArc3", "Helmet"), ahead("ChestArc4", "ChestPlate")
        check("the visor curves across the front of his helmet, the green line across the front of his chest",
              va > 8 and ca > 0, f"visor {va:.0f} cm, chest line {ca:.1f} cm in front")
        hd = dist2d(comp(gr, "Helmet").get_world_location(), body(gr).get_socket_location("head")) + \
            abs(comp(gr, "Helmet").get_world_location().z - body(gr).get_socket_location("head").z - 10)
        check("his helmet sits on his head", hd < 15, round(hd))
    vc = visor_color(gr)
    check("instead of eyes, a glowing curved visor across his helmet: green (calm) to begin with",
          green(vc) and prop(gr, "bHostile") is False, vc)
    gates = actors_like(r"Gate_\d\d_[A-Z]+")
    check("invisible walls at the ways into the other sections (north ring, east wing, lower level), off for now",
          len(gates) >= 5 and all(hidden(g) for g in gates) and not any(g.get_actor_enable_collision() for g in gates),
          f"{len(gates)}: {sorted({g.get_actor_label().split('_')[-1] for g in gates})}")
    state["gates"] = gates
    check("a first playthrough (no save file): you haven't heard the girl's conversation before",
          prop(director(), "bTalkHeardBefore") is False and not os.path.exists(SAVE))
    state["anims"] = {"actors": {n: actor(n) for n in ANIM_WATCH}, "seen": {}, "visor": []}
    state["watch_anims"] = True


def map_progress():
    """What the menu's progress save says now: (has a game, mission, checkpoint, location, mission complete)."""
    # Python leaves out the true/false result: it gives the 6 values, or None when there is no saved game
    r = unreal.GrifinikProgressLibrary.get_progress_summary(world())
    if r is None:
        return False, "", "", "", False
    mission, cp, _title, loc, _visited, done = r[-6:]
    has = str(mission) not in ("", "None")
    return has, str(mission), str(cp), str(loc), bool(done)


def check_checkpoint(name, checkpoint):
    p = map_progress()
    check(f"the map remembers this checkpoint: {name}", p[:4] == (True, "breakout", checkpoint, "facility") and not p[4], p)


def s_title():
    check("title text shown", "SECRET OF GRIFINIK" in str(prop(hud(), "BigText")), prop(hud(), "BigText"))
    check_checkpoint("the night shift (the mission's start)", "night_shift")


def s_crouch():
    state["cam0"] = cam_z()
    player().call_method("StartCrouch")


def s_crouch_check():
    p = player()
    drop = state["cam0"] - cam_z()
    check("crouch: character crouches", prop(p, "is_crouched") is True)
    check("crouch: camera goes down", drop > 40, f"{drop:.0f} cm")
    p.call_method("StopCrouch")
    r = pc().get_control_rotation()
    pc().set_control_rotation(unreal.Rotator(roll=0.0, pitch=-85.0, yaw=r.yaw))     # you try to look straight down


def s_uncrouch_check():
    check("crouch: stands up again", prop(player(), "is_crouched") is False and abs(cam_z() - state["cam0"]) < 3,
          f"{cam_z():.0f} vs {state['cam0']:.0f}")
    r = pc().get_control_rotation()
    low = unreal.MathLibrary.normalize_axis(r.pitch)
    check("looking down stops before you see into your own collar", -62.0 < low < -50.0, f"{low:.0f} degrees")
    pc().set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=r.yaw))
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
    state["guard_turn"] = {"t": 0.0, "yaw": 0.0, "fast": 0.0, "look": 0.0, "steps": False}


def s_escort_waits():
    e = actor("Guard_Escort")
    moved = dist2d(e.get_actor_location(), state["e0"])
    check("escort: guard stops and waits when you fall behind", prop(e, "bPaused") is True and moved < 40,
          f"moved {moved:.0f}")
    dead = actors_like(r"Fallen_\d\d") + [actor("Fallen_Escort")] + actors_like(r"Dead_\d\d")
    hz = {a.get_actor_label(): (round(body(a).get_socket_location("head").z),
                                round(body(a).get_socket_location("pelvis").z)) for a in dead}
    up = {k: v for k, v in hz.items() if not (v[0] < 60 and -10 < v[1] < 40)}
    check("the dead guards go limp after the death animation and lie on the floor (not frozen half-fallen)",
          not up and all(prop(a, "bRagdoll") for a in dead), up or max(v[0] for v in hz.values()))
    off = {a.get_actor_label(): round(dist2d(chest(a), actor(a.get_actor_label() + "_Blood").get_actor_location()))
           for a in dead}
    far = {k: v for k, v in off.items() if v > 60}
    check("each dead guard's blood is under his body", not far, far or max(off.values()))
    seen = state["anims"]["seen"].get("Guard_Escort", set())
    check("escort: walk animation while he walks, idle while he stands and waits", {(True, 2), (False, 1)} <= seen,
          sorted(seen))


def s_escort_turns():
    """He stands with his back to you, looks over his shoulder first, and only then turns round, with small steps."""
    if not said("You coming, doc?") and not said("This way, doc."):
        return AGAIN
    e, w = actor("Guard_Escort"), state.pop("guard_turn")
    left = unreal.GrifinikStoryLibrary.body_turn_left(body(e))
    check("escort: he turns round to you softly, with small steps (never faster than a person)",
          w["fast"] < 260 and w["steps"] and left < 10, {**w, "left": round(left, 1)})
    check("escort: he looks back at you over his shoulder", w["look"] > 25, round(w["look"]))
    check("escort: he calls you", True)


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
    check_checkpoint("locked in Subject G's room", "girls_room")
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


def choices():
    """What the HUD shows: (title, choice 1, choice 2, choice 3)."""
    h = hud()
    return [str(prop(h, n)) for n in ("ChoiceTitle", "ChoiceA", "ChoiceB", "ChoiceC")]


QUESTIONS = ["Those men in grey... who are they?", "You spoke to me before. In my head. How?",
             "Who are you waiting for?", "Aren't you scared?", "What did they do to you in here?",
             "What happens to me now?"]


def offered(*qs):
    return [f"[{k}]  {QUESTIONS[q]}" for k, q in enumerate(qs, 1)]


def s_talk_round1():
    d = director()
    if not (prop(d, "bChoosing") and prop(d, "ChoiceRound") == 1):
        return AGAIN
    c = choices()
    check("talk: ONE [E] and the conversation goes on by itself (she talks, then you pick what to ask)",
          said("came early", state["t_room"]) and prop(d, "bTalkStarted") is True and prop(d, "bRoomBusy") is True)
    check("talk: three questions to pick from on screen (keys 1 2 3)",
          c[0].startswith("Ask her") and c[1:] == offered(0, 1, 2), c)
    state["t_q1"] = game_time()
    player().call_method("Choose2")   # key 2


def s_talk_round2():
    d = director()
    if not (prop(d, "bChoosing") and prop(d, "ChoiceRound") == 2):
        return AGAIN
    c = choices()
    check("talk: you pick question 2 - she answers with her line from before",
          said("You: You spoke to me before", state["t_q1"]) and said("You always say goodnight to me", state["t_q1"]))
    check("talk: between the questions the shooting outside comes closer", said("A burst of shots", state["t_q1"]))
    check("talk: next time only the questions you haven't asked yet (and a new one)", c[1:] == offered(0, 2, 3), c)
    state["t_q2"] = game_time()
    player().call_method("Choose3")   # key 3


def s_talk_round3():
    d = director()
    if not (prop(d, "bChoosing") and prop(d, "ChoiceRound") == 3):
        return AGAIN
    c = choices()
    check("talk: a new question, a new answer", said("You: Aren't you scared?", state["t_q2"]) and
          said("I stopped being scared", state["t_q2"]) and said("turns to the door", state["t_q2"]))
    check("talk: third round - again only questions not asked yet", c[1:] == offered(0, 2, 4), c)
    state["t_q3"] = game_time()   # now pick nothing: after a while you ask the first one


def s_talk_done():
    d = director()
    if not prop(d, "bTalkDone"):
        return AGAIN
    log = [int(x) for x in prop(d, "ChoiceLog")]
    check("talk: pick nothing and after 15 s you ask the first question", log == [2, 3, 1] and
          said("You: Those men in grey", state["t_q3"] + 13.5) and said("The grey ones want me", state["t_q3"]), log)
    check("talk: she ends it holding your sleeve; the questions are gone from the screen",
          said("takes your sleeve", state["t_q3"]) and choices()[1] == "" and prop(d, "bRoomBusy") is False, choices())
    check("talk: the game remembers that you heard her (save file), so next time you can skip it",
          os.path.exists(SAVE), SAVE)


def s_after_room_talks():
    d = director()
    n = prop(d, "RoomTalks")
    check("room: looked around and talked to her (3+ things)", n >= 3, n)
    check("room: she answers mysteriously", said("came early", state["t_room"]) and said("Girl:", state["t_room"]))
    check("room: drawings of a tall black figure with orange dots", said("orange dots", state["t_room"]))
    check("...drawn with a pencil; the crayon pictures are from when she was little; and one is of you",
          said("Pencil drawings", state["t_room"]) and said("She was little", state["t_room"]) and said("tired at your desk", state["t_room"]))


def s_wait_soldiers():
    if not prop(hud(), "bCinematic"):
        girl = body(actor("Girl_SubjectG"))
        hand, elbow, wrist = (girl.get_socket_location(b) for b in ("middle_02_l", "lowerarm_r", "hand_r"))
        state.setdefault("her_arm", []).append((hand - (elbow + wrist) * 0.5).length())
        out = girl.get_socket_location("lowerarm_l") - girl.get_socket_location("spine_03")
        state.setdefault("her_elbow", []).append(math.hypot(out.x, out.y))
        return AGAIN
    state["t_arrive"] = game_time()
    gap = state["t_arrive"] - state["t_room"]
    check("you spend about 1-2 minutes with the girl", 60 <= gap <= 125, f"{gap:.0f}s")
    blinks = unreal.GrifinikStoryLibrary.get_eyes(body(actor("Girl_SubjectG")))[0]
    check("...and her eyes live: she blinks", blinks >= 8, f"{blinks} times")
    arm = sorted(state.get("her_arm") or [999.0])
    check("...she stands shyly, one hand on her other arm (A_Girl_Idle)", arm[len(arm) // 2] < 11.0,
          f"her hand is {arm[len(arm) // 2]:.0f} cm from the middle of her forearm, {playing(actor('Girl_SubjectG'))}")
    out = sorted(state.get("her_elbow") or [0.0])
    check("...and that arm goes round her body, not through it", out[len(out) // 2] > 17.0,
          f"her elbow is {out[len(out) // 2]:.0f} cm beside her spine (8 cm was inside her chest)")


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
            if dist2d(l, w["finals"][i]) < 30:   # (a wander step may start the moment he gets there)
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
    check("cutscene: they play death animations and drop their rifles",
          all(prop(s, "CurAnim") == 9 and not gun(s).is_visible() for s in soldiers()),
          [(prop(s, "CurAnim"), gun(s).is_visible()) for s in soldiers()])
    state["pool_d"] = [9999.0] * 4
    state["lie_z"] = [9999.0] * 4
    state["in_wall"] = [None] * 4
    state["watch_pools"] = True
    seen = state["anims"]["seen"].get("Soldier_1", set())
    check("the soldiers come in at a jog, rifles raised", (True, 3) in seen, sorted(seen))
    v = state["anims"]["visor"]
    check("Grifinik's visor burns red when he comes for the soldiers - and so do the line across his chest and the "
          "specks in his shoulder orbs; the orange parts stay orange",
          bool(v) and v[0][0] == "red" and red(v[0][1]) and red(v[0][2]) and red(v[0][3]) and
          all(n == "MI_GrifTrim" for n in v[0][4]), v[:1])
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
    if not on_floor():
        return AGAIN
    state["t_lie"] = game_time()


def s_lying():
    drop = state["cam0"] - cam_z()
    p = player()
    legs = unreal.GrifinikSceneView.of(p).get_fall_body()
    check("you are thrown on your butt: the camera sinks to a sitting person's eyes", 55 < drop < 110, f"{drop:.0f} cm lower")
    check("...and you see your own body sitting there, your legs in front of you (not the standing one)",
          legs is not None and legs.is_visible() and playing_on(legs) in ("A_FP_Fall", "A_FP_Sit") and
          legs.get_socket_location("pelvis").z < 40, legs and (legs.is_visible(), playing_on(legs)))
    check("lying: body locked, free look", frozen() and pc().is_look_input_ignored() is False)
    check("scared: a startled jolt at every loud moment (flinches)", prop(player(), "Flinches") >= 5,
          prop(player(), "Flinches"))


def watch_revival():
    """Runs every frame during the revival and remembers what happened, so no short moment is missed."""
    w = state.setdefault("rev", {"aura": False, "niagara_active": False, "glow_max": 0.0, "jump": 0.0, "glow": 0.0,
                                 "drift": [9999.0] * 4, "gone": [False] * 4, "from": [None] * 4, "to": [None] * 4,
                                 "sparks": {}})
    ss = soldiers()
    s0 = ss[0]
    if all(prop(s, "bAuraOn") for s in ss):
        w["aura"] = True
    if s0.get_component_by_class(unreal.NiagaraComponent).is_active():
        w["niagara_active"] = True
    glow = s0.get_component_by_class(unreal.PointLightComponent).get_editor_property("intensity")
    w["glow_max"] = max(w["glow_max"], glow)
    w["jump"], w["glow"] = max(w["jump"], glow - w["glow"]), glow
    for i, s in enumerate(ss):
        if prop(s, "CollectStage") == 1 and w["from"][i] is None:
            w["from"][i] = game_time()
        if prop(s, "CollectStage") >= 2 and w["to"][i] is None:
            w["to"][i] = game_time()
    for soul in unreal.GameplayStatics.get_all_actors_of_class(world(), unreal.GrifinikSoul):
        w["sparks"][soul.get_name()] = (prop(soul, "Count"), max(prop(soul, "Arrived"), w["sparks"].get(soul.get_name(), (0, 0))[1]),
                                        prop(soul, "Dissolving"), prop(soul, "Missing"))
    gp = actor("Grifinik").get_actor_location()
    for i, s in enumerate(ss):
        if prop(s, "CollectStage") == 2:   # the body is gone, its glow drifting over to Grifinik
            au = s.get_component_by_class(unreal.NiagaraComponent).get_world_location()
            w["drift"][i] = min(w["drift"][i], dist2d(au, gp))
            if not body(s).is_visible() and not hidden(s):
                w["gone"][i] = True


def s_start_watch():
    state["watch_revival"] = True


def in_wall(s):
    """Which parts of a dead person are behind a wall, seen from where they stood."""
    a, out = s.get_actor_location(), []
    for part in ("pelvis", "spine_05", "head"):
        q = body(s).get_socket_location(part)
        z = max(q.z, 30.0)
        if unreal.SystemLibrary.line_trace_single_for_objects(world(), unreal.Vector(a.x, a.y, z), unreal.Vector(q.x, q.y, z),
                                                              [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1], False, [s],
                                                              unreal.DrawDebugTrace.NONE, True):
            out.append(part)
    return out


def watch_pools():
    """While the dead soldiers lie there (before Grifinik takes them): how close each blood pool is to the body."""
    for i, (s, b) in enumerate(zip(soldiers(), pools())):
        if not hidden(b) and prop(s, "CollectStage") == 0 and not hidden(s):
            state["pool_d"][i] = min(state["pool_d"][i], dist2d(chest(s), b.get_actor_location()))
            if prop(s, "bRagdoll"):
                state["lie_z"][i] = min(state["lie_z"][i], body(s).get_socket_location("head").z)
                state["in_wall"][i] = in_wall(s)
            if prop(s, "bAuraOn"):
                au = s.get_component_by_class(unreal.NiagaraComponent).get_world_location()
                state["aura_body"] = max(state.get("aura_body", 0.0), dist2d(au, chest(s)))


def s_wait_gone():
    if not all(hidden(s) for s in soldiers()):
        return AGAIN
    state["watch_revival"] = False
    state["watch_pools"] = False
    if state.get("pool_error"):
        check("blood pool watcher ran without errors", False, state["pool_error"])
    check("cutscene: their blood spreads under them once they lie still", all(hidden(b) is False for b in pools()))
    check("cutscene: each blood pool lies under its fallen soldier", max(state["pool_d"]) < 60,
          [round(d) for d in state["pool_d"]])
    check("the dead soldiers go limp and drop to the floor (lying, or slumped against a wall)",
          max(state["lie_z"]) < 75,
          [round(z) for z in state["lie_z"]])
    check("...and none of them has fallen into a wall", state["in_wall"] == [[]] * 4, state["in_wall"])
    check("the orange aura sits on the bodies", 0 < state.get("aura_body", 0.0) < 50, round(state.get("aura_body", 0.0)))
    w = state.get("rev", {})
    if state.get("rev_error"):
        check("revival watcher ran without errors", False, state["rev_error"])
    a = soldiers()[0].get_component_by_class(unreal.NiagaraComponent)
    check("revival: orange particle aura on the dead soldiers (Niagara NS_ArmyAura)",
          w.get("aura") and "NS_ArmyAura" in a.get_editor_property("asset").get_name(),
          f"{a.get_editor_property('asset').get_name()} (particles running: {w.get('niagara_active')}, "
          f"none without a GPU)")
    check("revival: the bodies glow", w.get("glow_max", 0) > 1000, w.get("glow_max"))
    check("revival: the light comes up softly (no flash)", w["jump"] < 1500, f"most at once {w['jump']:.0f} of {w['glow_max']:.0f}")
    took = [round(b - a, 1) if a and b else None for a, b in zip(w["from"], w["to"])]
    check("revival: each body takes 4 to 5 seconds to come apart", all(t and 4.0 <= t <= 5.5 for t in took), took)
    check("revival: body, gear and gun really dissolve (every part has its dissolving material)",
          len(w["sparks"]) >= 4 and all(d > 0 and m == 0 for _c, _a, d, m in w["sparks"].values()), w["sparks"])
    check("revival: their sparks fly to Grifinik and get there", all(a >= 0.9 * c > 0 for c, a, _d, _m in w["sparks"].values()),
          [(a, c) for c, a, _d, _m in w["sparks"].values()])
    check("revival: no shadow on the floor any more (they don't sink into it)", not actors_like(r"GrifinikShadow.*"))
    check("revival: one by one each body comes apart and is gone (only the glow is left)", all(w["gone"]), w["gone"])
    check("revival: ...and that glow drifts through the air to Grifinik", max(w["drift"]) < 100,
          [round(d) for d in w["drift"]])
    gr = actor("Grifinik")
    check("revival: the sparks gather around Grifinik (his aura flares up with each one, and stays)",
          prop(gr, "Pulses") >= 4 and prop(gr, "bAuraOn") is True, prop(gr, "Pulses"))
    check("revival: said so", said("turns to sparks"))
    check("revival: their aura is off once they are gone", not any(prop(s, "bAuraOn") for s in soldiers()))
    v = state["anims"]["visor"]
    check("after the kill his visor (and the chest line) turn calm green", visor_modes() == ["red", "green"] and
          green(v[-1][1]) and green(v[-1][2]) and green(visor_color(actor("Grifinik"))), v)

# --- Grifinik and the girl leave without you; you follow them and spy on them ---------------------------

def s_wait_leaders_leave():
    g, gr = actor("Girl_SubjectG"), actor("Grifinik")
    if not (prop(g, "bLeading") and prop(g, "bMoving")):
        return AGAIN
    state["t_walk"] = game_time()
    check("revival: said that their glow gathers around Grifinik", said("gather around him"))
    check("Grifinik and the girl leave while you are still on the floor (they don't wait for you)",
          frozen() and on_floor() and prop(gr, "bLeading") is True and
          prop(gr, "bMoving") is True)
    state["walk"] = {"girl": g, "grif": gr, "dir": director(), "trail": [], "fallen": actors_like(r"Fallen_\d\d") + [actor("Fallen_Escort")],
                     "dead": state["dead_far"], "glow_at": {}, "seen_d": {}, "pair": [],
                     "drift": {}, "gone": set(), "widx": prop(director(), "WalkIndex"), "far_lines": [], "prev_p": None,
                     "t_prev": game_time(), "walk_t": 0.0, "held_seen": 0, "held_seen_max": 0,
                     "run_prev": None, "run_t0": None, "run_ratio": 0.0, "run_durs": []}
    state["watch_walk"] = True


def watch_walk():
    """Every frame while they walk: remember where the girl was (her trail), whether a line of their talk
    started while you were too far away to hear it, what happens to every dead guard, how long they really
    walk, whether they ever stand waiting where you could see them, and how you run into cover."""
    w = state["walk"]
    now = game_time()
    dt, w["t_prev"] = now - w["t_prev"], now
    g = w["girl"].get_actor_location()
    gp = w["grif"].get_actor_location()
    if prop(w["grif"], "bMoving") and not prop(w["grif"], "bPaused"):
        w["walk_t"] += dt
        if w["walk_t"] > 6.0:   # (she first has to catch up with him, out of her room)
            yaw = math.radians(w["grif"].get_actor_rotation().yaw)
            w["pair"].append((dist2d(g, gp), (g.x - gp.x) * -math.sin(yaw) + (g.y - gp.y) * math.cos(yaw)))
    if prop(w["dir"], "bHeldBack") and sees_them():
        w["held_seen"] += 1
        w["held_seen_max"] = max(w["held_seen_max"], w["held_seen"])
    else:
        w["held_seen"] = 0
    pr = player()
    pl = pr.get_actor_location()
    if prop(pr, "bRunning"):
        if w["run_t0"] is None:
            w["run_t0"] = now
        if w["run_prev"] is not None and dt > 0:
            w["run_ratio"] = max(w["run_ratio"], dist2d(pl, w["run_prev"]) / (RUN_SPEED * dt + 1.0))
        w["run_prev"] = pl
    else:
        if w["run_t0"] is not None:
            w["run_durs"].append(round(now - w["run_t0"], 2))
            w["run_t0"] = None
        w["run_prev"] = None
    if "pistol_at" not in state and prop(w["dir"], "bPistolTaken"):   # you walked past the slumped guard
        state["pistol_at"] = (now, prop(hud(), "bCinematic"), frozen(), prop(pr, "LieTarget"))
    if not w["trail"] or now - w["trail"][-1][0] >= 0.25:
        w["trail"].append((now, g.x, g.y))
        if len(w["trail"]) > 800:
            del w["trail"][:200]
    wi = prop(w["dir"], "WalkIndex")
    p = player().get_actor_location()
    if wi != w["widx"]:
        # the line may have started in the same frame as fear pulled you into cover (at 8x speed): where you
        # stood one frame earlier counts too
        dp = dist2d(g, p) if w["prev_p"] is None else min(dist2d(g, p), dist2d(g, w["prev_p"]))
        if dp > 1150:   # (WALK_TALK_RANGE 1100)
            w["far_lines"].append((wi, round(dp)))
        w["widx"] = wi
    w["prev_p"] = p
    for f in w["fallen"] + w["dead"]:
        n = f.get_actor_label()
        st = prop(f, "CollectStage")
        if n not in w["seen_d"] and prop(f, "SeenAt") > 0:   # how far away you were when you saw him
            w["seen_d"][n] = dist2d(f.get_actor_location(), p)
        if st >= 1 and n not in w["glow_at"]:                # when his body started to glow
            w["glow_at"][n] = (now, prop(f, "SeenAt"), prop(f, "CollectAt"))
        if st >= 2 and n not in w.setdefault("apart", {}):
            w["apart"][n] = round(now - w["glow_at"][n][0], 1)
        if st == 2:   # gone; its glow drifting over to Grifinik
            au = f.get_component_by_class(unreal.NiagaraComponent).get_world_location()
            prev = w.setdefault("prev_glow", {}).get(n)
            d = dist2d(au, gp) if prev is None else step_dist2d(gp, prev, au)
            w["drift"][n] = min(w["drift"].get(n, 1e9), d)
            w["prev_glow"][n] = au
            if prev is not None:                             # (at 8x speed it flies up to 2.5 m from one picture to the next)
                w.setdefault("glow_step", {})[n] = max(w.get("glow_step", {}).get(n, 0.0), dist2d(prev, au))
            if not body(f).is_visible() and not hidden(f):
                w["gone"].add(n)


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


def look_around():
    """Look at the nearest dead guard along their route you haven't seen yet (if one can be seen from here),
    otherwise at the girl - like a player who looks around while sneaking after them."""
    w = state["walk"]
    pr = player()
    if prop(pr, "bRunning") or prop(pr, "bInHidingSpot"):
        return
    p = pr.get_actor_location()
    eye = unreal.Vector(p.x, p.y, p.z + 60.0)
    near = []
    for f in w["fallen"]:
        if prop(f, "SeenAt") > 0 or prop(f, "CollectStage") != 0 or hidden(f):
            continue
        l = f.get_actor_location()
        if dist2d(l, p) < 2500:
            near.append((dist2d(l, p), l))
    for _d, l in sorted(near, key=lambda x: x[0]):
        at = unreal.Vector(l.x, l.y, 30.0)
        if clear_line(eye, at):
            pc().set_control_rotation(unreal.MathLibrary.find_look_at_rotation(eye, at))
            return
    g = w["girl"].get_actor_location()
    pc().set_control_rotation(unreal.MathLibrary.find_look_at_rotation(eye, unreal.Vector(g.x, g.y, 120.0)))


def follow_trail():
    """Sneak after them on her trail: close enough to hear them, not so close that fear takes over."""
    w = state["walk"]
    if prop(w["dir"], "bHiding"):
        return
    g, gr = w["girl"].get_actor_location(), w["grif"].get_actor_location()
    for t, x, y in reversed(w["trail"]):
        p = unreal.Vector(x, y, 0.0)
        d = dist2d(p, g)
        if d >= 790:
            if d <= 1060 and dist2d(p, gr) >= 790:   # (fear comes at 700, their words carry 1100)
                tp(x, y)
            break
    look_around()


def grif_route():
    """Grifinik's route (x, y) and how far along it he is."""
    gr = state["walk"]["grif"]
    pts = [(v.x, v.y) for v in prop(gr, "Waypoints")]
    return pts, progress(pts, gr.get_actor_location())


def progress(pts, loc):
    """How far along the route (cm from its start) the point nearest to loc is."""
    best, walked, at = 1e18, 0.0, 0.0
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        vx, vy = bx - ax, by - ay
        l2 = vx * vx + vy * vy
        k = 0.0 if l2 == 0 else max(0.0, min(1.0, ((loc.x - ax) * vx + (loc.y - ay) * vy) / l2))
        d = math.dist((loc.x, loc.y), (ax + vx * k, ay + vy * k))
        if d < best:
            best, at = d, walked + math.sqrt(l2) * k
        walked += math.sqrt(l2)
    return at


def point_on(pts, at):
    walked = 0.0
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        seg = math.dist((ax, ay), (bx, by))
        if walked + seg >= at and seg > 0:
            k = (at - walked) / seg
            return ax + (bx - ax) * k, ay + (by - ay) * k
        walked += seg
    return None


def s_wait_rise():
    if scene() != unreal.GrifinikScene.GET_UP:
        return AGAIN
    state["t_rise"] = game_time()
    state["rise_anim"] = playing_on(unreal.GrifinikSceneView.of(player()).get_fall_body())


def s_wait_risen():
    if scene() == unreal.GrifinikScene.GET_UP:
        state["rise_frozen"] = state.get("rise_frozen", True) and frozen()
    if abs(cam_z() - state["cam0"]) > 8 or scene() != unreal.GrifinikScene.NONE:
        return AGAIN
    check("you get up with your own hands and legs (animation)", state["rise_anim"] == "A_FP_GetUp", state["rise_anim"])
    b = unreal.GrifinikSceneView.of(player()).get_fall_body()
    check("...and then you have your normal body back", b.is_visible() is False and prop(player(), "use_controller_rotation_yaw"))
    el = game_time() - state["t_rise"]
    check("scared: you get up slowly (3+ s), still unable to walk", el >= 3.0 and state["rise_frozen"], f"{el:.1f}s")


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


def blocked_by(person):
    """Somebody as big as you goes through this person, from the front and from behind: does the person stop them?"""
    q, f = person.get_actor_location(), person.get_actor_forward_vector()
    hits = [unreal.SystemLibrary.capsule_trace_single_by_profile(
        world(), unreal.Vector(q.x + f.x * far, q.y + f.y * far, 98), unreal.Vector(q.x - f.x * far, q.y - f.y * far, 98), 34.0, 88.0, "Pawn",
        False, [actor("Grifinik"), actor("SCP-682")], unreal.DrawDebugTrace.NONE, True) for far in (130, -130)]
    return [bool(h and person in h.to_tuple()) for h in hits]


def s_wait_held():
    """Past the Wing C door they walk on until they are well out of your sight, then wait there for you."""
    dr, g = director(), state["walk"]["girl"]
    d = dist2d(g.get_actor_location(), player().get_actor_location())
    if (not prop(dr, "bHeldBack") or prop(state["walk"]["grif"], "bPaused") is not True) and d < 2600:
        return AGAIN
    check("...but they only walk on until you cannot see them any more, and wait there out of sight",
          prop(dr, "bHeldBack") is True and prop(dr, "HeldCount") >= 1 and prop(state["walk"]["grif"], "bPaused") is True and
          not sees_them(), (prop(dr, "bHeldBack"), prop(dr, "HeldCount"), round(d)))
    check("you can't walk through the girl", not frozen() and all(blocked_by(g)), (frozen(), blocked_by(g)))


def s_after_getup():
    check("you get back on your feet (camera up)", abs(cam_z() - state["cam0"]) < 8,
          f"{cam_z():.0f} vs {state['cam0']:.0f}")
    tp(2290, 420)


def s_after_card3():
    check("picked up the guard's Level 3 keycard", "Level3" in keycards(), keycards())
    check("objective: follow them, keep your distance", "follow" in objective().lower() and
          "see you" in objective().lower(), objective())
    esc = actor("Fallen_Escort")
    check("the dead escort guard is one of the dead: he lies there until you see him, then glows and is gone like "
          "the others (Grifinik does not just take him walking past)",
          esc in prop(director(), "Fallen") and hidden(actor("Fallen_Escort_Blood")) is False and
          (prop(esc, "CollectStage") == 0 or prop(esc, "SeenAt") > 0), (prop(esc, "CollectStage"), prop(esc, "SeenAt")))
    gr = state["walk"]["grif"]
    check("Grifinik walks with his army's orange sparks around him (one more for every body he takes)",
          prop(gr, "bAuraOn") is True and prop(gr, "Pulses") >= 4, prop(gr, "Pulses"))
    d = director()
    spots = prop(d, "HideSpots")
    kinds = {k: len(actors_like(rx)) for k, rx in (
        ("crates", r"Nook_\d\d_Crate_A"), ("carts", r"Nook_\d\d_Cart_A"), ("desks", r"Nook_\d\d_Desk_A"),
        ("cabinets", r"Nook_\d\d_Cabinet_A"), ("pillars", r".*_Pillar_[NS]_Pillar"), ("tables", r"Hide_.*_Table_.*"),
        ("lockers", r"Locker_.*"), ("half-open doors", r"Door_.*_Ajar"))}
    check("many hiding spots along their route: crates, carts, desks, cabinets, pillars, tables, lockers, "
          "half-open doors", len(spots) >= 45 and all(n >= 4 for n in kinds.values()), f"{len(spots)} spots, {kinds}")


def s_wing_closed():
    d = actor("Door_WingC")
    check("the Wing C door shut behind them; it opens without a card (the guard's card is optional)",
          prop(d, "bOpen") is False and prop(d, "bLocked") is False and prop(d, "bRequiresCard") is False)
    tp(2580, 0)


def s_after_wing():
    check("Wing C door opens", prop(actor("Door_WingC"), "bOpen") is True)
    speed(FASTER)


def s_catch_up():
    w = state["walk"]
    d = dist2d(w["girl"].get_actor_location(), player().get_actor_location())
    check("they are ahead of you, walking on, by the time you are through the door",
          d > 700 and prop(w["grif"], "bPaused") is False, round(d))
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
    d = director()
    state["ow0"], state["rel0"] = prop(d, "Overwhelms"), prop(d, "Releases")
    state["runs0"], state["fades0"] = prop(player(), "Runs"), prop(d, "Fades")
    state["t_ow"] = game_time()
    state["fl_ow"] = prop(player(), "Flinches")
    if not keep_back(80.0, 200.0):
        return AGAIN


def hidden_check(what):
    d, p = director(), player()
    if prop(d, "Overwhelms") <= state["ow0"] or not said("Fear grabs you", state["t_ow"]):
        return AGAIN
    if prop(p, "bRunning") or prop(p, "Runs") <= state["runs0"]:
        return AGAIN
    w = state["walk"]
    pl = p.get_actor_location()
    dg = min(dist2d(pl, w["girl"].get_actor_location()), dist2d(pl, w["grif"].get_actor_location()))
    check(f"{what}: fear takes over (pounding heart, heavy breathing, a jolt of the camera)",
          prop(p, "Fear") > 0.8 and prop(p, "Flinches") > state["fl_ow"], f"fear {prop(p, 'Fear'):.2f}")
    durs = w["run_durs"][-1:] or [99]
    check(f"{what}: your legs carry you there - you run into cover in about a second (no teleport, the screen "
          f"never goes dark)", w["run_ratio"] < 1.5 and durs[0] <= 2.7 and prop(d, "Fades") == state["fades0"],
          f"step/expected {w['run_ratio']:.2f}, run {durs[0]}s, fades {prop(d, 'Fades') - state['fades0']}")
    check(f"{what}: you dive into the nearest hiding spot, crouched, and can't move",
          prop(p, "bInHidingSpot") is True and ((prop(d, "bHiding") is True and frozen() and
          abs(prop(p, "LieTarget") + 60) < 1) or prop(d, "Releases") >= prop(d, "Overwhelms")),
          (prop(p, "bInHidingSpot"), frozen(), prop(p, "LieTarget"), prop(d, "Releases"), prop(d, "Overwhelms")))
    check(f"{what}: the hiding spot is not right next to them", dg > 250, round(dg))
    check(f"{what}: Grifinik and the girl just walk on (they never stop for you)",
          prop(w["grif"], "bLeading") is True and not said("turns his head", state["t_ow"]))
    state["t_hide"] = game_time()


def released_check(what):
    d, p = director(), player()
    if prop(d, "Releases") <= state["rel0"]:
        return AGAIN
    w = state["walk"]
    pl = p.get_actor_location()
    dg = min(dist2d(pl, w["girl"].get_actor_location()), dist2d(pl, w["grif"].get_actor_location()))
    pts, at = grif_route()
    mine = progress(pts, pl)
    check(f"{what}: you come out once they have moved on, behind them again",
          not frozen() and abs(prop(p, "LieTarget")) < 1 and dg > 1050 and mine < at and
          said("They have moved on", state["t_ow"]), f"{round(dg)} cm away, you at {mine:.0f}, him at {at:.0f}")
    r = pc().get_control_rotation()
    check(f"{what}: the camera is level again afterwards (not stuck tilted)", abs(r.roll) < 0.5,
          f"roll {r.roll:.1f}, pitch {r.pitch:.1f}")


def s_look_after_hide():
    r = pc().get_control_rotation()
    state["yaw_hide"] = r.yaw + 40.0
    pc().set_control_rotation(unreal.Rotator(roll=0.0, pitch=-5.0, yaw=state["yaw_hide"]))


def s_look_after_hide_kept():
    r = pc().get_control_rotation()
    d = abs((r.yaw - state["yaw_hide"] + 180) % 360 - 180)
    check("after hiding you can look around freely again (the view stays where you turn it)",
          d < 2 and abs(r.roll) < 0.5 and abs(r.pitch + 5.0) < 2, f"yaw off {d:.1f}, roll {r.roll:.1f}, pitch {r.pitch:.1f}")


def s_spy_hidden():
    return hidden_check("too close")


def s_spy_released():
    return released_check("too close")


def s_spy_ahead():
    """Run past them and wait ahead on their route: they come toward you and fear takes over again."""
    d = director()
    state["ow0"], state["rel0"] = prop(d, "Overwhelms"), prop(d, "Releases")
    state["t_ow"] = game_time()
    state["fl_ow"] = prop(player(), "Flinches")
    state["runs0"], state["fades0"] = prop(player(), "Runs"), prop(d, "Fades")
    pts, at = grif_route()
    p = point_on(pts, at + 950.0)
    if p is None:
        check("ahead of them: room left on their route to get ahead", False, at)
        return
    tp(p[0] - 40.0, p[1] - 40.0)


def s_spy_ahead_hidden():
    return hidden_check("ahead of them")


def s_spy_ahead_released():
    return released_check("ahead of them (you can't get past them)")


def s_lost_setup():
    w, d = state["walk"], director()
    state["lost0"] = prop(d, "LostCount")
    state["g_lost"] = w["girl"].get_actor_location()
    state["t_lost"] = game_time()
    tp(7300, -4000)   # far away from them (the staff lobby)
    look_at(8300, -4000, 160)   # looking east


def lost_word():
    """Where the girl is as seen from where you look: ahead / behind / right / left (as the director says it)."""
    p, g = player().get_actor_location(), state["walk"]["girl"].get_actor_location()
    yaw = math.radians(GS.get_player_camera_manager(world(), 0).get_camera_rotation().yaw)
    fx, fy, dx, dy = math.cos(yaw), math.sin(yaw), g.x - p.x, g.y - p.y
    fa, ra = fx * dx + fy * dy, fx * dy - fy * dx
    return "Far ahead of you" if fa > abs(ra) else "behind you" if -fa > abs(ra) else \
        "off to your right" if ra > 0 else "off to your left"


def s_lost_wait():
    if prop(director(), "LostCount") <= state["lost0"] or not said("voice echoes through the corridors", state["t_lost"]):
        return AGAIN
    el = game_time() - state["t_lost"]
    g = state["walk"]["girl"].get_actor_location()
    p = player().get_actor_location()
    word = lost_word()
    check("lost them: after a while you hear the girl's voice from where they are (no fade, no teleport)",
          el >= 18 and dist2d(p, unreal.Vector(7300, -4000, 0)) < 60, f"{el:.0f}s")
    check("lost them: the voice comes from the right direction (ahead / left / right / behind you)",
          said(word, state["t_lost"]), word)
    check("they waited for you out of sight (they did not walk on without you)",
          dist2d(g, state["g_lost"]) < 600 and prop(director(), "bHeldBack") is True,
          round(dist2d(g, state["g_lost"])))


def door_said(label, text, what):
    """After pressing E on a door: it said `text` (or None), and it is open or not as `opened` says."""
    def fn():
        if text and not said(text, state["t_door"]):
            return AGAIN
        d = actor(label)
        opened = what.endswith("opens")
        check(f"maze door: {what}", prop(d, "bOpen") is opened, (prop(d, "bOpen"), prop(d, "bLocked")))
    fn.__name__ = f"door_{label}"
    return (0.3, fn)


def at_door(x, y, dx, dy):
    """Stand 140 cm in front of a door (in the corridor), then aim at it and press E."""
    def fn():
        tp(x + dx * 140, y + dy * 140)
        state["t_door"] = game_time()
    return (0.2, fn)


def maze_doors():
    out = []
    for label, (x, y), (dx, dy), text, what in (
            ("Door_Room_CELL_N1", (7300, 5400), (0, -1), "Cell N-1. Sealed", "a locked cell says so and stays shut"),
            ("Door_Room_HIGH_SEC", (16500, 5400), (0, -1), "You need Level 4 clearance",
             "the vault needs Level 4 clearance (you don't have it)"),
            ("Door_Room_SECURITY_N", (7100, 4000), (-1, 0), None, "a security room door: your Level 3 card opens"),
            ("Door_Room_ARCHIVE", (4100, 5400), (0, -1), None, "the archive door opens")):
        out += [at_door(x, y, dx, dy), *aim_and_use(label, x, y, 150, label[len("Door_Room_"):].lower()),
                door_said(label, text, what)]
    return out


def s_gate_try():
    """While you follow them, wander off toward another part of the facility (the north ring)."""
    gs = state["gates"]
    off = [g.get_actor_label() for g in gs if not g.get_actor_enable_collision()]
    check("while you follow them the invisible walls are on", prop(director(), "bFollowing") is True and not off,
          off[:4])
    g = min(gs, key=lambda a: dist2d(a.get_actor_location(), unreal.Vector(6900, 5000, 0)))
    gl, sc = g.get_actor_location(), g.get_actor_scale3d()
    state["gate"] = (g.get_actor_label(), gl.x, gl.y, sc.x > sc.y)
    state["ww0"], state["t_gate"] = prop(director(), "WrongWays"), game_time()
    tp(gl.x, gl.y - 170.0)
    look_at(gl.x, gl.y + 1000.0, 160.0)


def s_gate_walk():
    p, d = player(), director()
    n, gx, gy, across_y = state["gate"]
    z = p.get_actor_location().z
    p.set_actor_location(unreal.Vector(gx, gy + 300.0, z), True, False)   # try to walk on, north
    y = p.get_actor_location().y
    d.call_method("SetGates", (False,))   # the same without the wall
    tp(gx, gy - 170.0, z)
    p.set_actor_location(unreal.Vector(gx, gy + 300.0, z), True, False)
    y2 = p.get_actor_location().y
    d.call_method("SetGates", (True,))
    tp(gx, gy - 170.0, z)
    check(f"wander off into another part of the facility and an invisible wall stops you ({n}; without it "
          f"you could walk on)", across_y and y < gy - 15 and y2 > gy + 200, f"stopped at {y:.0f}, wall at {gy:.0f}, "
          f"without it {y2:.0f}")


def s_gate_said():
    if prop(director(), "WrongWays") <= state["ww0"] or not said(WRONG_WAY, state["t_gate"]):
        return AGAIN
    check("...and you think: I don't think they went this way", True)


DEAD_FAR = "Dead_08"   # build_breakout.py DEAD_ELSEWHERE: in the row 7 corridor, far away from their route


def s_dead_far_setup():
    b = actor(DEAD_FAR)
    bl = b.get_actor_location()
    check("a dead guard far from their route still lies there, as you haven't seen him yet",
          prop(b, "SeenAt") <= 0 and prop(b, "CollectStage") == 0 and body(b).is_visible())
    at = unreal.Vector(bl.x, bl.y, 30.0)
    for dx in (1600.0, -1600.0, 1200.0, -1200.0, 800.0, -800.0):
        sx, sy = bl.x + dx, bl.y + 50.0   # along the corridor (he lies 50 cm off its middle)
        if clear_line(unreal.Vector(sx, sy, 160.0), at) and \
                clear_line(unreal.Vector(sx, sy, 90.0), unreal.Vector(bl.x, bl.y, 90.0)):
            tp(sx, sy)
            state["dead_far_from"] = abs(dx)
            state["t_dead_far"] = game_time()
            return
    check("found a spot to see the far dead guard from", False, bl)


def s_dead_far_seen():
    if "t_dead_far" not in state:
        return
    b = actor(DEAD_FAR)
    bl = b.get_actor_location()
    look_at(bl.x, bl.y, 30.0)
    if prop(b, "CollectStage") < 1 and game_time() - state["t_dead_far"] < 20.0:
        return AGAIN
    w = state["walk"]
    seen, ga = prop(b, "SeenAt"), w["glow_at"].get(DEAD_FAR)
    check(f"you look at him from {state['dead_far_from'] / 100:.0f} m away: about 2 s later his body "
          f"starts to come apart (gone about 4.5 s later)", seen > 0 and ga is not None and 1.8 <= ga[0] - seen <= 3.1,
          f"seen at {seen:.1f}, glowing at {ga[0] if ga else None}")


GUARD_GEAR = {"GearHelmet": "head", "GearVestF": "spine_05", "GearVestB": "spine_05", "GearPouch2": "spine_03",
              "GearRadio": "spine_05", "GearBelt": "pelvis", "GearHolster": "thigh_r", "GearPatch": "upperarm_l"}
SOLDIER_GEAR = {"GearHelmet": "head", "GearStripe3": "head", "GearGoggles": "head", "GearMask": "head",
                "GearVestF": "spine_05", "GearVestStripe": "spine_05", "GearPack": "spine_05", "GearBelt": "pelvis",
                "GearArmbandL": "upperarm_l", "GearArmbandR": "upperarm_r", "GearKneeL": "calf_l", "GearKneeR": "calf_r"}
GIRL_GEAR = {"GearHair": "head", "GearHairBack": "head", "GearWristband": "lowerarm_l"}
GEAR_CHECK = [("Guard_Escort", "BP_Guard", GUARD_GEAR), ("Fallen_01", "BP_Guard", GUARD_GEAR),
              ("Guard_Slumped_Pistol", "BP_Guard", GUARD_GEAR), ("Soldier_1", "BP_Soldier", SOLDIER_GEAR),
              ("Soldier_Elevator_1", "BP_Soldier", SOLDIER_GEAR), ("Soldier_Outside_1", "BP_Soldier", SOLDIER_GEAR),
              ("Girl_SubjectG", "BP_Girl", GIRL_GEAR)]


def s_dead_far_gone():
    b = actor(DEAD_FAR)
    if "t_dead_far" not in state or prop(b, "CollectStage") == 0:
        return
    if prop(b, "CollectStage") < 3:
        return AGAIN
    w = state["walk"]
    dr = w["drift"].get(DEAD_FAR, 1e9)
    step = w.get("glow_step", {}).get(DEAD_FAR, 0.0)        # (from one picture to the next: the next one would be at him)
    shown = [n for n in GUARD_GEAR if comp(b, n) and comp(b, n).is_visible()]
    check("...his helmet and vest go with him (nothing of his gear is left lying there)", not shown, shown)
    check("...then he is gone, and his glow drifts all the way over to Grifinik (only his blood is left)",
          DEAD_FAR in w["gone"] and dr < max(150.0, 1.2 * step) and hidden(b) and hidden(actor(DEAD_FAR + "_Blood")) is False,
          f"glow came within {dr:.0f} cm of him, {step:.0f} cm a picture")


# --- the slumped guard with the pistol; the notebook and the things in the rooms --------------------------

ITEM = {"coat": 0, "nametag": 1, "pen": 2, "notebook": 3, "card2": 4, "card3": 5, "pistol": 6, "memo": 7,
        "badge": 8, "photo": 9, "lighter": 10, "tape": 11, "key": 12}   # build_gameplay.py ITEMS order


def items():
    return [int(n) for n in prop(player(), "Items")]


def use_at(label, z, name):
    """Steps: aim at an actor (wherever the level put it), then press E."""
    def aim():
        a = actor(label).get_actor_location()
        look_at(a.x, a.y, z)

    def use():
        p = player()
        f = prop(p, "FocusActor")
        check(f"looking at {name} -> focus + prompt", f == actor(label),
              f"{f.get_actor_label() if f else None} prompt={prop(hud(), 'PromptText')}")
        p.call_method("DoInteract")
    aim.__name__ = f"aim_{name}"
    use.__name__ = f"use_{name}"
    return [(0.3, aim), (0.3, aim), (0.3, use)]


def s_pistol_setup():
    state["missed0"] = "pistol_missed" in [str(f) for f in list(unreal.GrifinikProgressLibrary.get_story_state(world()))[-1]]
    g = actor("Guard_Slumped_Pistol")
    if "pistol_at" in state:   # sneaking after them on her trail you came close to him: the scene already ran
        state["t_pistol"] = state["pistol_at"][0] - 0.05
        state["items0"] = items()
        return
    t = actor("Talk_PistolGuard").get_actor_location()
    gl = g.get_actor_location()
    check("the slumped guard with the pistol is still there - he does not vanish when you see him",
          hidden(g) is False and body(g).is_visible() and prop(g, "CollectStage") == 0 and
          g not in prop(director(), "Fallen"), prop(g, "SeenAt"))
    ux, uy = t.x - gl.x, t.y - gl.y
    n = max(1.0, (ux * ux + uy * uy) ** 0.5)
    state["pistol_dir"] = (ux / n, uy / n)   # from him into the corridor (he sits against the wall)
    check("he sits against the wall, his pistol in his hand (no rag doll)", prop(g, "bSlumped") is True and prop(g, "bOwnAnim") is True and
          pistol_in_hand(g) is not None, (prop(g, "bSlumped"), prop(g, "bOwnAnim")))
    near = [(x, y) for _t, x, y in state["walk"]["trail"] if 300 < math.dist((x, y), (gl.x, gl.y)) < 550]
    x, y = near[-1] if near else (gl.x + ux / n * 270, gl.y + uy / n * 270)
    tp(x, y)   # on the girl's trail, a few steps before him: nothing happens yet
    state["t_pistol"] = game_time()
    state["items0"] = items()


def s_pistol_walk_up():
    if "pistol_at" in state:
        return
    check("a few steps away from him nothing happens yet", prop(director(), "bPistolTaken") is False)
    gl, (ux, uy) = actor("Guard_Slumped_Pistol").get_actor_location(), state["pistol_dir"]
    tp(gl.x + ux * 130, gl.y + uy * 130)   # walk up to him: at his feet


def pistol_in_hand(g):
    """The pistol that hangs in the slumped guard's hand (GrifinikSceneView.PutPistolInHand)."""
    return next((c for c in g.get_components_by_class(unreal.StaticMeshComponent) if c.get_name() == "HisPistol"), None)


def s_pistol_scene():
    d = director()
    if not prop(d, "bPistolTaken"):
        return AGAIN
    _t, cine, frz, _lie = state.get("pistol_at") or (0, prop(hud(), "bCinematic"), frozen(), 0)
    check("walk up to him: the short scene starts by itself, black bars, body locked", cine is True and frz,
          "walking past on their trail" if "pistol_at" in state else "walked up")
    speed(1.0)
    state["take"], state["watch_take"] = [], True


def watch_take():
    """The scene itself, frame by frame: where your eyes, your hand and the pistol are."""
    v, g = unreal.GrifinikSceneView.of(player()), actor("Guard_Slumped_Pistol")
    gun_, me_ = v.get_scene_pistol(), v.get_fall_body() or player().mesh
    if v.get_stage() != unreal.GrifinikScene.TAKE or not gun_:
        return
    q, hand, cam = gun_.get_world_location(), me_.get_socket_location("ik_hand_gun"), pc().player_camera_manager
    eye, to = cam.get_camera_location(), cam.get_camera_rotation().get_forward_vector()
    see, head = q - eye, body(g).get_socket_location("head")
    off = math.degrees(math.acos(max(-1.0, min(1.0, (see.x * to.x + see.y * to.y + see.z * to.z) / see.length()))))
    state["take"].append((v.get_stage_time(), (q.x, q.y, q.z), (q - hand).length(), off, prop(g, "CollectStage"), (eye - head).length()))


def s_pistol_taken():
    if prop(director(), "bTakingPistol"):
        return AGAIN
    flags = [str(f) for f in list(unreal.GrifinikProgressLibrary.get_story_state(world()))[-1]]
    check("the save remembers that you took it (Mission 2 asks for it)", state.get("missed0") is True and "pistol_missed" not in flags, (state.get("missed0"), flags))
    state["watch_take"] = False
    if state.get("take_error"):
        check("the pistol watcher ran without errors", False, state["take_error"])
    speed(FAST)
    t = state["take"]
    hold = [x for x in t if 2.4 <= x[0] <= 4.3]
    check("you kneel at his side and open his fingers: the pistol lies still in his hand and near the middle of your view",
          len(hold) > 20 and max(math.dist(x[1], hold[0][1]) for x in hold) < 1.0 and max(x[3] for x in hold) < 25,
          f"{len(t)} frames, up to {max([x[3] for x in hold] or [99]):.0f} degrees off the middle")
    jump = max([math.dist(a[1], c[1]) for a, c in zip(t, t[1:]) if 4.2 <= a[0] <= 4.6 and c[0] - a[0] < 0.05] or [99])
    late = [x[2] for x in t if x[0] > 4.6]
    check("...then it is in your hand, without a jump", late and max(late) < 0.5 and jump < 4.0, f"biggest step {jump:.1f} cm in one frame")
    check("your eyes never come too close to his helmet", min(x[5] for x in t) > 30, f"{min(x[5] for x in t):.0f} cm")
    check("he does not glow before you are done", all(x[4] == 0 for x in t) and t[-1][0] > 9.8, f"{t[-1][0]:.1f} s")


def s_pistol_after():
    if frozen() or not said("RIGHT mouse", state["t_pistol"]):
        return AGAIN
    p, g = player(), actor("Guard_Slumped_Pistol")
    check("you take his pistol: one magazine, 8 rounds", prop(p, "Ammo") == 8 and ITEM["pistol"] in items(),
          (prop(p, "Ammo"), items()))
    check("the scene: you open his fingers, one magazine", said("open his fingers", state["t_pistol"]) and
          said("One magazine", state["t_pistol"]))
    check("when it is over he glows and is gone too", prop(g, "CollectStage") >= 1, prop(g, "CollectStage"))
    check("how to use it is explained", said("RIGHT mouse", state["t_pistol"]))


def s_notebook_open():
    p = player()
    p.call_method("ToggleNotebook")
    check("TAB opens the notebook (no item wheel)", prop(p, "bNotebookOpen") is True and prop(hud(), "bNotebook") is True)
    have = items()
    check("in your pockets: lab coat, name tag, pen, notebook, both keycards and the pistol",
          all(ITEM[k] in have for k in ("coat", "nametag", "pen", "notebook", "card2", "card3", "pistol")), have)
    check("...with a mouse cursor, and the view stands still", pc().get_editor_property("show_mouse_cursor") is True and
          pc().is_look_input_ignored() is True)

    def click(what, leave=False, page=True):
        for n, v in (("HoverItem", have.index(what) if what is not None else -1), ("bHoverLeave", leave), ("bHoverPage", page)):
            unreal.GrifinikTestLibrary.set_variable(hud(), n, str(v))
        p.call_method("NotebookClick")
    was = prop(p, "Weapon")
    click(ITEM["pistol"])
    away = prop(p, "Weapon")
    click(ITEM["pistol"])
    check("a click on the pistol puts it away, another click takes it in your hand", was == 1 and away == 0 and
          prop(p, "Weapon") == 1, (was, away, prop(p, "Weapon")))
    click(ITEM["coat"])
    check("a click on something else tells you about it", "Lots of pockets" in str(prop(hud(), "SubtitleText")),
          prop(hud(), "SubtitleText"))
    click(None)
    check("a click on empty paper does nothing", prop(hud(), "bNotebook") is True)
    click(None, page=False)
    check("a click outside closes it", prop(hud(), "bNotebook") is False)
    p.call_method("ToggleNotebook")
    p.call_method("ToggleNotebook")
    check("TAB again closes it, and the mouse looks around again", prop(hud(), "bNotebook") is False and
          pc().is_look_input_ignored() is False and pc().get_editor_property("show_mouse_cursor") is False)
    it = actor("Item_lighter").get_actor_location()
    tp(it.x + 100, it.y + 130, 100)   # in the doorway of the break room just off column 10


def s_item_taken():
    if actor("Item_lighter") is not None and ITEM["lighter"] not in items():
        return AGAIN
    check("a lighter in the break room: [E] puts it in your pocket and you say what it is",
          ITEM["lighter"] in items() and said("lighter", state["t_pistol"]), items())


def s_pockets_full():
    p = player()
    p.call_method("AddItem", (ITEM["memo"],))
    used = p.call_method("UsedSlots")
    used = used[0] if isinstance(used, tuple) else used
    ok = p.call_method("AddItem", (ITEM["badge"],))
    ok = ok[0] if isinstance(ok, tuple) else ok
    check("realistic pockets: with the pistol, the cards and two things found they are full (8 places)",
          used == 8 and not ok and ITEM["badge"] not in items(), (used, ok, items()))
    p.call_method("ToggleNotebook")
    p.call_method("Choose1")   # in the notebook: 1 leaves the first thing you found behind
    check("in the notebook, key 1 leaves a found thing behind (the lighter)", ITEM["lighter"] not in items() and
          ITEM["memo"] in items(), items())
    p.call_method("ToggleNotebook")


def s_follow_to_682():
    d0 = director()
    if prop(d0, "bFollowing"):
        state["fades_spy"], state["runs_spy"] = prop(d0, "Fades"), prop(player(), "Runs")
        w0, sp = state["walk"], actor("SpySpot").get_actor_location()
        state["spy_near"] = round(min(dist2d(player().get_actor_location(), w0[n].get_actor_location()) for n in ("girl", "grif")))
        state["spy_x"] = round(player().get_actor_location().x - sp.x)
        follow_trail()
        return AGAIN
    speed(FAST)
    d, w = director(), state["walk"]
    walk = w["walk_t"]
    check("the walk behind Grifinik and the girl takes about 5 minutes (time they really walk)", 280 <= walk <= 330,
          f"{walk / 60:.1f} min walking, {(game_time() - state['t_walk']) / 60:.1f} min in all")
    check("they never stood waiting where you could see them", w["held_seen_max"] <= 2,
          f"{w['held_seen_max']} frames, held back {prop(d, 'HeldCount')} times")
    check("spying: fear took over at least twice and you always got out again",
          prop(d, "Overwhelms") >= 2 and prop(d, "Releases") >= 2 and prop(d, "bHiding") is False,
          (prop(d, "Overwhelms"), prop(d, "Releases")))
    n, total = prop(d, "WalkIndex"), len(prop(d, "WalkKinds"))
    check("walking: you heard (almost) their whole conversation", n >= 0.85 * total, f"{n}/{total}")
    check("walking: Grifinik answers with gestures or silence", said("Grifinik", state["t_walk"]))
    check("walking: they only talk while you are close enough to hear", not w["far_lines"], w["far_lines"][:5])
    esc = "Fallen_Escort"
    ga = w["glow_at"]
    never = sorted(n for n, (t, sn, at) in ga.items() if n != esc and sn <= 0)
    late = {n: round(t - sn, 1) for n, (t, sn, at) in ga.items() if n != esc and sn > 0 and not 1.8 <= t - sn <= 3.1}
    late.update({n + " (planned)": round(at - sn, 2) for n, (t, sn, at) in ga.items()
                 if n != esc and sn > 0 and not 2.09 <= at - sn <= 2.51})
    check("the dead guards: about 2 s after you have seen one his body starts to come apart (gone ~4.5 s later) - never before",
          len(ga) > 10 and not never and not late, f"{len(ga)} glowed; without being seen: {never[:4]}; delay: {late}")
    far_seen = max(list(w["seen_d"].values()) or [0.0])
    odd = {n: t for n, t in w.get("apart", {}).items() if not 4.0 <= t <= 5.6}
    check("...each of them comes apart slowly, in 4 to 5 seconds", len(w.get("apart", {})) > 10 and not odd, odd or len(w["apart"]))
    check("...at any distance (you saw some of them from far away)", far_seen > 1000, f"up to {far_seen / 100:.0f} m")
    route = [f for f in w["fallen"] if f.get_actor_label() != esc]
    taken = [f for f in route if prop(f, "CollectStage") > 0]
    check("you looked around while you followed them: most of the dead along their way were seen and taken",
          len(taken) >= 0.7 * len(route) and prop(d, "Collected") >= len(taken), f"{len(taken)}/{len(route)}")
    lying = [f.get_actor_label() for f in w["fallen"] + w["dead"]
             if f.get_actor_label() != esc and prop(f, "SeenAt") <= 0 and
             (prop(f, "CollectStage") != 0 or hidden(f) or not body(f).is_visible())]
    check("the dead you never saw are still lying there", not lying, lying[:5])
    pair = w["pair"]
    near = sum(1 for dd, sd in pair if 35 <= dd <= 150) / max(1, len(pair))
    left = sum(1 for dd, sd in pair if sd < 0) / max(1, len(pair))
    check("the girl walks right beside Grifinik (on his left), not behind him",
          len(pair) > 100 and near >= 0.85 and left >= 0.85,
          f"{near:.0%} of the time within 1.5 m of him, {left:.0%} on his left ({len(pair)} samples)")
    seen = state["anims"]["seen"]
    an = {n: sorted(seen.get(n, set())) for n in ("Grifinik", "Girl_SubjectG")}
    check("walking: Grifinik and the girl walk with the walk animation and stand idle when they stop",
          all({(True, 2), (False, 1)} <= seen.get(n, set()) for n in ("Grifinik", "Girl_SubjectG")), an)
    check("his visor stays green the whole walk", visor_modes() == ["red", "green"], state["anims"]["visor"])

# --- SCP-682: Grifinik breaks it out, the girl greets it, it sniffs you, then the chase ------------------

def s_spy_placed():
    p = player()
    sp = actor("SpySpot").get_actor_location()
    if prop(p, "bRunning") or dist2d(p.get_actor_location(), sp) > 80 or prop(director(), "SpyStage") < 1:
        return AGAIN
    check("682 scene: you hide and watch from the end of the corridor",
          dist2d(p.get_actor_location(), sp) < 80, p.get_actor_location())
    check("682: the scene takes over at the corner, before you can walk along the open corridor or come near them",
          state["spy_x"] < 60 and state["spy_near"] > 600, (state["spy_x"], state["spy_near"]))
    check("682 scene: you run there on your own legs, no fade", prop(p, "Runs") == state["runs_spy"] + 1 and
          prop(director(), "Fades") == state["fades_spy"],
          (prop(p, "Runs") - state["runs_spy"], prop(director(), "Fades") - state["fades_spy"]))
    check("682 scene: you cower (camera lower), body locked, free look", abs(prop(p, "LieTarget") + 60) < 1 and
          frozen() and pc().is_look_input_ignored() is False, prop(p, "LieTarget"))
    check("682 scene: black bars on", prop(hud(), "bCinematic") is True)
    m = actor("SCP-682").get_actor_location()
    check("682 scene: the glass is still whole and SCP-682 is inside", hidden(actor("ChamberGlass_682")) is False and
          m.y < -4300, m)
    state["flinch0"], state["breath0"] = prop(p, "Flinches"), prop(p, "Breaths")
    # pretend you left the guard's card by the door: the backup card must turn up in the changing room
    p.set_editor_property("Keycards", [n for n in prop(p, "Keycards") if str(n) != "Level3"])
    p.set_editor_property("Items", [n for n in prop(p, "Items") if int(n) != ITEM["card3"]])
    check("(test) without the guard's card now", "Level3" not in keycards(), keycards())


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
    girl = actor("Girl_SubjectG")
    check("...while the scene moves you, the girl is not in your way", frozen() and not any(blocked_by(girl)), (frozen(), blocked_by(girl)))
    n = prop(girl, "Glances")
    check("she looks back at you now and then (every 12 to 25 s), not all the time", n >= 4 and 11.0 < game_time() / n < 45.0,
          f"{n} times, every {game_time() / max(n, 1):.0f} s")


def s_wait_sniff():
    if not said("It sniffs you"):
        return AGAIN
    p = player()
    m = actor("SCP-682")
    dm = dist2d(m.get_actor_location(), p.get_actor_location())
    check("she presses her forehead to its snout", said("forehead against its scaly snout"))
    check("682 sniffs the air, comes over and sniffs you", said("sniffs the air") and dm < 500, round(dm))
    pl = p.get_actor_location()
    turned = {}
    for n in ("Grifinik", "Girl_SubjectG"):
        a = actor(n)
        face = unreal.MathLibrary.find_look_at_rotation(a.get_actor_location(), pl).yaw
        turned[n] = round(abs((a.get_actor_rotation().yaw - face + 180) % 360 - 180))
    check("Grifinik and the girl stay and watch; they turn your way too",
          hidden(actor("Girl_SubjectG")) is False and hidden(actor("Grifinik")) is False and
          all(t < 45 for t in turned.values()), turned)
    check("they don't want it to go after you, but it doesn't listen",
          said("Leave him alone") and said("a warning") and said("doesn't even look back"))
    check("scared: fear at its peak, heavy breathing", prop(p, "Fear") > 0.85 and prop(p, "Breaths") > state["breath0"],
          f"fear {prop(p, 'Fear'):.2f}")
    check("682 doesn't chase you yet", prop(m, "bChasing") is False)


def cx(c):
    return 2900.0 + 400.0 * c


def cy(r):
    return 4000.0 - 400.0 * r


def s_wait_run():
    if frozen():
        return AGAIN
    check("then the chase: bars off, you can move, objective 'escape'", prop(hud(), "bCinematic") is False and
          "escape" in objective().lower() and abs(prop(player(), "LieTarget")) < 1, objective())
    check("the chase trigger is used up", prop(actor("Trigger_Beat3"), "bFired") is True)
    on = [g.get_actor_label() for g in state["gates"] if g.get_actor_enable_collision()]
    check("once you are not following them any more, the invisible walls are gone", not on, on[:4])
    sh = actor("Shutter_Lockdown")
    check("a lockdown shutter slams down across the corridor west: the only way is through the cells",
          hidden(sh) is False and sh.get_actor_enable_collision() and said("lockdown shutter"))
    state["t_chase"] = game_time()
    tp(cx(19), cy(22))   # into HOLDING 1


def s_chase_on():
    m = actor("SCP-682")
    if not prop(m, "bChasing"):
        return AGAIN
    speed(1.0)
    state["d0"] = dist2d(m.get_actor_location(), player().get_actor_location())
    check("chase: SCP-682 is chasing you", True)
    bc = actor("Keycard_Level3_Backup")
    check("you left the guard's card behind, so another Level 3 card lies in the changing room",
          hidden(bc) is False and prop(director(), "bBackupShown") is True)
    w = state["walk"]
    state["watch_walk"] = False
    if state.get("walk_error"):
        check("walk watcher ran without errors", False, state["walk_error"])
    far = {k: round(v) for k, v in w["drift"].items() if v > max(150.0, 1.2 * w.get("glow_step", {}).get(k, 0.0))}   # (the next picture would be at him)
    done = {f.get_actor_label(): f for f in w["fallen"] + w["dead"] if prop(f, "CollectStage") >= 3}
    blood = [n for n in done if hidden(actor(n + "_Blood")) is not False]
    check("every collected body came apart and was gone, and its glow drifted over to Grifinik (only blood is left)",
          len(done) > 10 and all(hidden(f) for f in done.values()) and set(done) <= w["gone"] and
          set(done) <= set(w["drift"]) and not far and not blood,
          f"{len(done)} done: gone {len(set(done) & w['gone'])}, drifted {len(set(done) & set(w['drift']))}, "
          f"not reaching him {far}, blood missing {blood[:3]}")


def s_lobby_shortcut():
    """(test) Straight into the staff lobby without going through the cells: that must not end the chase."""
    state["shortcut_t"] = game_time()
    tp(cx(12), cy(21))


def s_no_shortcut():
    m = actor("SCP-682")
    check("the jaw-snap at the end of the chase only comes after you have run through the cells (not when you "
          "turn up in the lobby some other way)", prop(m, "bChasing") is True and prop(director(), "bCollapsed") is False
          and prop(hud(), "bCinematic") is False and not said("jaws snap", state["shortcut_t"]))
    tp(cx(19), cy(22))   # back into HOLDING 1


def chase_moves(name):
    def fn():
        p = player().get_actor_location()
        d1 = dist2d(actor("SCP-682").get_actor_location(), p)
        check(name, d1 < state["d0"] - 200, f"{state['d0']:.0f} -> {d1:.0f}")
    fn.__name__ = "s_chase_moves"
    return fn


def s_get_caught():
    if prop(actor("SCP-682"), "bChasing"):   # (you stood still: it may have you already)
        m = actor("SCP-682").get_actor_location()
        tp(m.x - 100, m.y, 100)


def s_after_caught():
    p = player().get_actor_location()
    cp = actor("Checkpoint_Chase").get_actor_location()
    check("caught -> respawn at checkpoint", dist2d(p, cp) < 150, p)
    m = actor("SCP-682")
    check("caught -> 682 back home", dist2d(m.get_actor_location(), prop(m, "HomeLocation")) < 50 and
          prop(m, "bChasing") is False, m.get_actor_location())
    check("caught -> chase trigger re-armed", prop(actor("Trigger_Beat3"), "bFired") is False)
    speed(1.0)


def s_aim_girl():
    if frozen():
        return AGAIN
    player().call_method("AimStart")   # right mouse: raise the pistol
    g = actor("Girl_SubjectG").get_actor_location()
    look_at(g.x, g.y, 110.0)


def s_refuse_girl():
    p = player()
    g = actor("Girl_SubjectG").get_actor_location()
    look_at(g.x, g.y, 110.0)
    check("pistol raised (right mouse), your hands shake", prop(p, "bAiming") is True and comp(p, "PistolMesh").is_visible())
    check("...held by your own hands in the lab coat", all(own_hands(p, "Pistol", "Scientist")), own_hands(p, "Pistol", "Scientist"))
    check("aimed at the girl: the gun goes down by itself", prop(p, "bNoShoot") is True and
          comp(p, "PistolMesh").get_editor_property("relative_location").z < -30,
          comp(p, "PistolMesh").get_editor_property("relative_location"))
    state["ammo0"], state["t_aim"] = prop(p, "Ammo"), game_time()
    p.call_method("Fire")
    check("...and won't fire at her", prop(p, "Ammo") == state["ammo0"] and prop(p, "Refusals") >= 1, prop(p, "Ammo"))


def s_aim_682():
    check("...'Not them. Your arm won't do it.'", said("Not them", state["t_aim"]))
    m = actor("SCP-682").get_actor_location()
    look_at(m.x, m.y, m.z)


def s_shoot_682():
    p = player()
    m = actor("SCP-682")
    ml = m.get_actor_location()
    look_at(ml.x, ml.y, ml.z)
    if prop(p, "bNoShoot"):
        return AGAIN
    state["pitch0"] = pc().get_control_rotation().pitch
    p.call_method("Fire")
    check("aimed at SCP-682: you fire (one round less)", prop(p, "Ammo") == state["ammo0"] - 1 and prop(p, "Shots") == 1,
          prop(p, "Ammo"))
    check("the pistol kicks hard (the aim jumps up)", pc().get_control_rotation().pitch > state["pitch0"] + 2,
          f"{state['pitch0']:.1f} -> {pc().get_control_rotation().pitch:.1f}")
    check("a hit: it barely notices (a flinch, a short stumble)", prop(p, "Hits682") == 1 and prop(m, "Hits") == 1 and
          prop(m, "StumbleUntil") > game_time(), (prop(p, "Hits682"), prop(m, "Hits"), prop(m, "StumbleUntil"), game_time()))
    p.call_method("AimStop")


def s_after_shot():
    check("the pistol down: the hands are gone with it, your body has its arms back", no_hands(player()))
    check("...'It barely flinches'", said("barely flinches", state["t_aim"]))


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


NEAR_MISS_Y = cy(22) - 200.0   # build_breakout.py: the lobby's south wall (the changing room door in it)
# the way through the cells (zig-zag through their doors), the maintenance room and the changing room
CELL_RUN = [(19, 22), (19, 23), (18, 23), (18, 21), (17, 21), (17, 23), (16, 23), (16, 21), (15, 21), (15, 23),
            (14, 23), (14, 24), (13, 24), (13, 23), (12, 23)]


def rubble():
    return actors_like(r"Rubble_.*")


def s_run_cells():
    """Stay ahead of it: step on to the next spot of the way whenever it comes within 8 m."""
    m = actor("SCP-682")
    i = state.setdefault("cell_i", 0)
    if i == 0:
        check("the corridor is still open (no rubble yet)", all(hidden(r) for r in rubble()) and len(rubble()) >= 5,
              len(rubble()))
    pl = player().get_actor_location()
    gap = dist2d(m.get_actor_location(), pl)
    if i < len(CELL_RUN) and (i == 0 or gap < 800):
        c, r = CELL_RUN[i]
        tp(cx(c), cy(r))
        state["cell_i"] = i + 1
        state.setdefault("gaps", []).append(round(gap))
        return AGAIN
    if i < len(CELL_RUN) or gap > 900:
        return AGAIN
    walls = actors_like(r"SmashWall_\d$")
    debris = actors_like(r"SmashWall_\d_Debris_\d")
    check("682 bursts straight through the walls between the cells (all 5)", prop(m, "Smashed") == 5 and
          len(walls) == 5 and all(hidden(w) and not w.get_actor_enable_collision() for w in walls),
          prop(m, "Smashed"))
    check("...and leaves broken wall on the floor", len(debris) == 15 and all(hidden(d) is False for d in debris))
    check("you ran through 9 rooms (6 cells, maintenance, changing room) without being caught",
          prop(m, "bChasing") is True and said("RUN!", state["t_chase"]), state.get("gaps"))
    check("the backup keycard is noticed as you run past it", said("another Level 3 keycard", state["t_chase"]))


def s_take_backup():
    c = actor("Keycard_Level3_Backup").get_actor_location()
    tp(c.x + 110, c.y - 30)
    look_at(c.x, c.y, c.z)


def s_aim_backup():
    c = actor("Keycard_Level3_Backup").get_actor_location()
    look_at(c.x, c.y, c.z)   # again, from where you stand now (the focus follows a frame later)


def s_take_backup2():
    c = actor("Keycard_Level3_Backup")
    cl = c.get_actor_location()
    look_at(cl.x, cl.y, cl.z)
    f = prop(player(), "FocusActor")
    check("looking at the backup keycard -> focus + prompt", f == c, f"{f.get_actor_label() if f else None} "
          f"{dist2d(cl, player().get_actor_location()):.0f} cm")
    player().call_method("DoInteract")


def s_backup_taken():
    check("you grab the keycard on the run (E)", "Level3" in keycards(), keycards())
    tp(cx(10), cy(23))


def s_run_to_lobby():
    check("chase: 682 right behind you", prop(actor("SCP-682"), "bChasing") is True)
    check("Grifinik and the girl still stand at the glass and watch", hidden(actor("Girl_SubjectG")) is False and
          hidden(actor("Grifinik")) is False)
    tp(cx(10), NEAR_MISS_Y + 120)   # through the door into the staff lobby


def s_after_near_miss():
    m, p = actor("SCP-682"), player()
    if not said("jaws snap shut", state["t_chase"]):
        return AGAIN
    ml, pl = m.get_actor_location(), p.get_actor_location()
    check("682 nearly gets you: it lunges, its jaws snap shut right in front of your face",
          prop(m, "bChasing") is False and dist2d(ml, pl) < 560 and prop(hud(), "bCinematic") is True,
          round(dist2d(ml, pl)))
    check("...but you are not caught (no blackout), you are in the lobby, it in the changing room",
          pl.y > NEAR_MISS_Y > ml.y and dist2d(pl, actor("Checkpoint_Chase").get_actor_location()) > 2000, (pl, ml))
    face = unreal.MathLibrary.find_look_at_rotation(pl, ml).yaw
    yaw = pc().get_control_rotation().yaw
    check("the camera turns to face it", abs((yaw - face + 180) % 360 - 180) < 30, f"{yaw:.0f} vs {face:.0f}")
    state["nm"] = ml


def s_wait_collapse():
    if not prop(director(), "bCollapsed"):
        return AGAIN
    m, pl = actor("SCP-682"), player().get_actor_location()
    ml = m.get_actor_location()
    check("then it stops, turns around and goes back toward Grifinik and the girl",
          ml.x > state["nm"].x + 300 and prop(m, "bMoving") is True, f"{state['nm'].x:.0f} -> {ml.x:.0f}")
    rb = rubble()
    heap = actor("Rubble_Heap").get_actor_location()
    check("its tail smashes the wall: the ceiling comes down in the doorway between you and it",
          said("tail swings around") and all(hidden(r) is False for r in rb) and
          actor("Rubble_Heap").get_actor_enable_collision() and abs(heap.x - cx(10)) < 50 and pl.y > heap.y,
          f"you {pl.y:.0f}, rubble {heap.y:.0f}")


def s_rubble_blocks():
    if frozen():
        return AGAIN
    p = player()
    z = p.get_actor_location().z
    tp(cx(10), NEAR_MISS_Y + 250, z)
    p.set_actor_location(unreal.Vector(cx(10), NEAR_MISS_Y - 300, z), True, False)   # try to go back through
    y = p.get_actor_location().y
    check("the rubble blocks the way back: the only way is forward, to the elevator", y > NEAR_MISS_Y + 50, round(y))
    east = actor("Rubble_Heap_East").get_actor_location()
    tp(east.x - 250, east.y, z)
    p.set_actor_location(unreal.Vector(east.x + 300, east.y, z), True, False)   # try the corridor east of the lobby
    x = p.get_actor_location().x
    check("...and the lobby's east side is buried too: no way back to the cells", x < east.x - 50 and
          hidden(actor("Rubble_Heap_East")) is False, round(x))
    tp(cx(12), cy(20), z)
    check("Grifinik and the girl are gone when the dust settles", hidden(actor("Girl_SubjectG")) is True and
          hidden(actor("Grifinik")) is True)


def s_try_locker():
    l = actor("Locker_Lobby_1").get_actor_location()
    tp(l.x, l.y, 100)


def s_after_locker():
    check("the lobby lockers still work as hiding places", prop(player(), "bInHidingSpot") is True)
    tp(cx_lobby(), -4000)


def s_wait_ring():
    if not prop(director(), "bPhoneAwaiting"):
        return AGAIN
    check("right after the chase your phone rings", said("phone is ringing", state["t_chase"]))
    check_checkpoint("the staff lobby (the phone rings after the chase)", "after_chase")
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
    check("answered: they hold their rifles (standing, walking or turning round with small steps)",
          all(prop(s, "CurAnim") in (1, 2, 4) and gun(s).is_visible() for s in lift_soldiers()),
          [prop(s, "CurAnim") for s in lift_soldiers()])
    check("...held low: they are calm", all(playing(s).startswith("A_Rifle_Calm") for s in lift_soldiers()),
          [playing(s) for s in lift_soldiers()])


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
    check("the top doors open: you are outside", True)
    state["runs_top"] = prop(player(), "Runs")
    rot = comp(actor("Helicopter"), "Rotor")
    state["rotor0"] = rot.get_editor_property("relative_rotation").yaw


def s_wait_outside():
    if not said("you are OUTSIDE"):
        return AGAIN
    check("the end: you walk out of the elevator yourself (cutscene), into the yard",
          prop(player(), "Runs") > state["runs_top"] and frozen() and prop(hud(), "bCinematic") is True, prop(player(), "Runs"))
    heli = actor("Helicopter")
    check("outside: open sky over the yard (no ceiling), a helicopter on the pad, its rotor turning",
          not actors_like(r"Ceiling_Facility$") and len(actors_like(r"Ceiling_Facility_.*")) >= 3 and
          dist2d(heli.get_actor_location(), actor("Helipad").get_actor_location()) < 50 and
          abs(comp(heli, "Rotor").get_editor_property("relative_rotation").yaw - state["rotor0"]) > 1, said("helicopter waits"))


def s_walk_to_heli():
    d = director()
    if prop(d, "UnlockedBeat") < 6 or frozen():
        return AGAIN
    pl = player().get_actor_location()
    check("...and you are standing outside, not in the elevator", pl.x > 4600 and prop(player(), "bRunning") is False and
          prop(player(), "LieTarget") > -10, (round(pl.x), round(pl.y), prop(player(), "LieTarget")))
    ls = lift_soldiers()
    check("answered: they walk you to the helicopter, two ahead of you and one behind", "helicopter" in objective().lower() and
          [prop(s, "bPace") for s in ls] == [True, True, False] and prop(ls[2], "bFollowLeader") is True and prop(ls[2], "LeaderActor") == player(),
          (objective(), [prop(s, "bPace") for s in ls]))
    heli = actor("Helicopter").get_actor_location()
    state["heli_d0"] = [dist2d(s.get_actor_location(), heli) for s in lift_soldiers()]
    t = actor("Trigger_Beat6_Helicopter").get_actor_location()
    tp(t.x - 500, t.y)


def s_boarded():
    if not said("ground drops away"):
        return AGAIN
    heli = actor("Helicopter").get_actor_location()
    now = [dist2d(s.get_actor_location(), heli) for s in lift_soldiers()]
    ends = [prop(s, "RouteA")[-1] for s in lift_soldiers()]
    check("you walk up to it and climb in; the soldiers walk you over to it",
          all(n < d0 - 50 for n, d0 in zip(now, state["heli_d0"])) and all(dist2d(e, heli) < 1000 for e in ends),
          [(round(d0), round(n)) for d0, n in zip(state["heli_d0"], now)])


def s_wait_end():
    if "END OF MISSION 1" not in str(prop(hud(), "BigText")):
        return AGAIN
    speed(1.0)   # the map opens 6.5 s after the end card: time for the last checks in the mission
    check("mission end text", True, prop(hud(), "BigText"))
    p = map_progress()
    check("the map remembers that the mission is complete: Continue now starts Mission 2 at its beginning",
          p[0] and p[1] == "offshore" and p[2] == "arrival" and p[3] == "offshore" and not p[4], p)
    r = unreal.GrifinikProgressLibrary.get_pending_reveal(world())
    check("...and shows the flight from the facility to the new place first",
          r is not None and [str(x) for x in r[-2:]] == ["facility", "offshore"], r)
    st = unreal.GrifinikProgressLibrary.get_story_state(world())
    flags = [str(f) for f in st[-1]] if st else []
    want = "phone_answered" if state["run"] == 1 else "phone_refused"
    other = "phone_refused" if state["run"] == 1 else "phone_answered"
    check(f"the save remembers the phone call for Mission 2 ({want})", want in flags and other not in flags, flags)
    check("Mission 1 is in the save as completed", st is not None and "breakout" in [str(m) for m in st[0]], st)


def s_to_map():
    """After the end card the map opens by itself: the camera over the facility, then the flight to the new place."""
    w = world()
    if w is None or GS.get_current_level_name(w, True) != "L_MainMenu":
        return AGAIN
    rv = str(unreal.GrifinikTestLibrary.get_menu_reveal(w))
    if rv != "facility>offshore":
        return AGAIN
    check("after the end card the map opens: the flight from the facility to the offshore platform", True, rv)


def s_ending_answer():
    check("ending (answered): calm, polite soldiers", said("Someone wants to meet you") and said("good guys"))
    check("ending: soldiers outside are spread out and moving",
          all(hidden(s) is False and prop(s, "bWander") for s in end_soldiers()))
    check("ending (answered): none of them raises his weapon", all(playing(s).startswith("A_Rifle_Calm") for s in end_soldiers()),
          sorted({playing(s) for s in end_soldiers()}))
    check("ending: free look (look input not blocked)", pc().is_look_input_ignored() is False)


def s_story_rules():
    state["watch_anims"] = False
    if state.get("anim_error"):
        check("animation watcher ran without errors", False, state["anim_error"])
    check("Grifinik's visor: red only before the kill, green the rest of the night", visor_modes() == ["red", "green"],
          state["anims"]["visor"])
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
        key = f"end_requested_{state['run']}"
        if not state.get(key):
            speed(1.0)
            state[key] = True
            LES.editor_request_end_play()
        return AGAIN


def start_run(n, debug_start):
    def fn():
        if LES.is_in_play_in_editor():
            return AGAIN
        d = editor_director()
        d.set_editor_property("DebugStart", debug_start)   # only for this test, the level is not saved
        state["editor_director"] = d             # during Play the actor list shows the play world, so keep it
        state["run"] = n
        LES.editor_request_begin_play()
    fn.__name__ = f"s_start_run{n}"
    return fn


def s_wait_pie2():
    if not (LES.is_in_play_in_editor() and world() is not None and player() is not None and director() is not None):
        return AGAIN
    state["editor_director"].set_editor_property("DebugStart", 0)


def s_run2_start():
    p = player().get_actor_location()
    check("debug start: you begin in the staff lobby, the corridor behind you caved in, with both cards",
          dist2d(p, actor("LobbySpot").get_actor_location()) < 150 and "Level3" in keycards() and
          all(hidden(r) is False for r in rubble()), p)
    check("a later playthrough remembers that you heard the girl's conversation (the save file)",
          prop(director(), "bTalkHeardBefore") is True)
    speed(FAST)


def s_run2_ring():
    if not prop(director(), "bPhoneAwaiting"):
        return AGAIN
    check_checkpoint("the staff lobby, also when you start there (Debug Start 1)", "after_chase")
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


def s_run3_start():
    d = director()
    if not prop(d, "bInRoom"):
        return AGAIN
    p = player().get_actor_location()
    state["t_room"] = prop(d, "RoomStart")
    check("debug start 2: you begin locked in with the girl, and you have heard her before",
          dist2d(p, unreal.Vector(2300, 430, 0)) < 80 and prop(d, "bTalkHeardBefore") is True, p)
    speed(2.0)


def s_skip_offer():
    d = director()
    if not (prop(d, "bChoosing") and prop(d, "bSkipOffer")):
        return AGAIN
    c = choices()
    check("a later playthrough: [E] on her offers to skip the conversation",
          c[0].startswith("You have been here before") and c[1] == "[1]  Talk to her" and c[2].startswith("[2]  Skip")
          and c[3] == "", c)
    state["t_skip"] = game_time()
    player().call_method("Choose2")   # key 2


def s_skipped():
    d = director()
    if not prop(d, "bTalkDone"):
        return AGAIN
    check("you skip it (key 2): one short line and it's over",
          said("You talk for a while", state["t_skip"]) and not said("came early", state["t_room"]) and
          prop(d, "ChoiceRound") == 0 and choices()[1] == "" and [int(x) for x in prop(d, "ChoiceLog")] == [2],
          [int(x) for x in prop(d, "ChoiceLog")])


def s_girl_again():
    if not said("says nothing", state["t_skip"]):
        return AGAIN
    check("talk to her again afterwards: she just holds on to your sleeve", True)


def s_window():
    if not said("You looked tired", state["t_skip"]):
        return AGAIN
    check("room: through the window - Observation B, your coffee still on the desk",
          said("Your coffee is still on the desk", state["t_skip"]))


def s_ending_ignore():
    check("ignored: you ride up alone", said("You are alone"))
    check("ending (ignored): soldiers point guns at you and take you", said("ON THE FLOOR") and said("Take him"))
    me = player().get_actor_location()
    near = [round(dist2d(s.get_actor_location(), me)) for s in end_soldiers()[:2]]
    check("ignored: you walk out of the elevator, two soldiers right in front of you", me.x > 4600 and
          all(n < 320 for n in near), (round(me.x), near))
    check("ignored: you are knocked down", prop(player(), "LieTarget") < -100)
    check("ending: soldiers outside are moving, not frozen",
          all(prop(s, "bWander") for s in end_soldiers()))
    check("ignored: their rifles are up", all(playing(s).startswith(("MF_Rifle", "A_Rifle_Step")) for s in end_soldiers()),
          sorted({playing(s) for s in end_soldiers()}))


RUN1 = [
    (2.0, s_start_checks), (1.0, s_title),
    (0.3, s_crouch), (0.8, s_crouch_check), (0.8, s_uncrouch_check),
    (0.2, s_wait_card), (0.2, s_wait_escort_moving), (0.5, s_fall_behind), (1.0, s_escort_waits), (0.0, s_escort_turns),
    (0.1, s_follow_to_secdoor), *aim_and_use("Door_Security", 1200, 0, 150, "security door"), (0.5, s_after_secdoor),
    (0.1, s_follow_to_obs), (0.3, s_try_skip), (0.5, s_skip_blocked),
    (0.2, s_beat1), (0.5, s_after_beat1),
    (0.3, s_shove), (0.2, s_shove_glimpse), (0.2, s_wait_room), (0.3, s_room_hint_gate),
    (0.1, lambda: tp(2420, 500)), *aim_and_use("Talk_Drawings", 2580, 500, 150, "the drawings"), wait_room_free(),
    (0.1, lambda: tp(2400, 500)), *aim_and_use("Talk_Bed", 2490, 660, 50, "the bed"), wait_room_free(),
    (0.1, lambda: tp(2300, 430)), *aim_and_use("Talk_Girl", 2200, 500, 110, "the girl"),
    (0.2, s_talk_round1), (0.3, s_talk_round2), (0.3, s_talk_round3), (0.2, s_talk_done),
    (0.2, s_after_room_talks), (0.2, s_wait_soldiers), (2.5, s_cutscene_checks), (0.5, s_free_look_kept),
    (0.2, s_wait_wander), (0.2, s_wait_grifinik),
    (0.2, s_wait_lie), (0.0, s_start_watch), (1.5, s_lying), (0.2, s_wait_gone),
    (0.2, s_wait_leaders_leave), (0.2, s_wait_rise), (0.1, s_wait_risen), (0.2, s_wait_getup), (0.2, s_wait_held), (2.0, s_after_getup),
    *aim_and_use("Keycard_Level3_Guard", 2230, 290, 4, "the guard's keycard"), (0.5, s_after_card3),
    (0.2, s_wing_closed), *aim_and_use("Door_WingC", 2700, 0, 150, "the Wing C door"), (0.8, s_after_wing),
    (0.2, s_catch_up), (0.2, s_follow_a_bit), (0.2, s_echo), (0.2, s_spy_close), (0.2, s_spy_hidden), (0.3, s_spy_released),
    (0.1, s_look_after_hide), (0.4, s_look_after_hide_kept),
    (0.2, s_spy_ahead), (0.2, s_spy_ahead_hidden), (0.3, s_spy_ahead_released),
    (0.2, s_lost_setup), (0.2, s_lost_wait), *maze_doors(),
    (0.2, s_gate_try), (0.3, s_gate_walk), (0.2, s_gate_said),
    (0.2, s_dead_far_setup), (0.3, s_dead_far_seen), (0.2, s_dead_far_gone),
    (0.2, s_pistol_setup), (1.0, s_pistol_walk_up), (0.0, s_pistol_scene), (0.0, s_pistol_taken),
    (0.5, s_pistol_after), (0.2, s_notebook_open), *use_at("Item_lighter", 82.0, "the lighter"), (0.3, s_item_taken),
    (0.2, s_pockets_full), (0.2, s_follow_to_682),
    (1.5, s_spy_placed), (0.2, s_wait_glass), (0.2, s_wait_greet), (0.2, s_wait_sniff), (0.1, s_wait_run),
    (0.1, s_chase_on), (2.0, chase_moves("chase: 682 snaps at you, then runs at you")),   # (after 2.6 s it would have you)
   
    (0.1, s_get_caught), (1.0, s_after_caught),
    (0.3, s_aim_girl), (0.3, s_refuse_girl), (0.2, s_aim_682), (0.0, s_shoot_682), (0.3, s_after_shot),
    (0.5, s_chase_again), (2.0, s_after_chase_again), (0.1, s_wait_out),
    (1.0, chase_moves("chase again: 682 comes out of its chamber and runs at you")), (0.1, s_lobby_shortcut), (0.5, s_no_shortcut),
    (0.1, s_run_cells), (0.1, s_take_backup), (0.1, s_aim_backup), (0.2, s_take_backup2), (0.3, s_backup_taken),
    (0.1, s_run_to_lobby), (0.2, s_after_near_miss), (0.2, s_wait_collapse), (0.2, s_rubble_blocks),
    (0.3, s_try_locker), (0.4, s_after_locker), (0.3, s_wait_ring), (0.5, s_answer),
    (2.0, s_after_answer), (0.2, s_wait_lift_soldiers), (0.2, s_wait_lift_open),
    *aim_and_use("Door_Elevator", 6700, -4000, 150, "the elevator door"), (0.8, s_after_lift_door),
    (0.2, s_ride), (0.2, s_wait_top), (0.2, s_wait_top_door), (0.1, s_wait_outside), (0.2, s_walk_to_heli),
    (0.2, s_boarded), (0.2, s_wait_end), (0.5, s_ending_answer),
    (0.1, s_story_rules), (0.2, s_to_map),
]
RUN2 = [
    (0.5, s_end_pie), (0.5, start_run(2, 1)), (0.5, s_wait_pie2), (1.0, s_run2_start), (0.2, s_run2_ring),
    (3.0, s_after_ignore), (0.2, s_run2_wait_lift),
    *aim_and_use("Door_Elevator", 6700, -4000, 150, "the elevator door"), (0.8, s_after_lift_door),
    (0.2, s_ride), (0.2, s_wait_top), (0.2, s_wait_top_door), (0.2, s_wait_end), (0.5, s_ending_ignore),
    (0.2, s_to_map),
]
RUN3 = [
    (0.5, s_end_pie), (0.5, start_run(3, 2)), (0.5, s_wait_pie2), (1.0, s_run3_start),
    *aim_and_use("Talk_Girl", 2200, 500, 110, "the girl"), (0.2, s_skip_offer), (0.2, s_skipped), wait_room_free(),
    *aim_and_use("Talk_Girl", 2200, 500, 110, "the girl"), (0.2, s_girl_again), wait_room_free(),
    (0.1, lambda: tp(2130, 420)), *aim_and_use("Talk_Window", 2025, 500, 200, "the window"), (0.2, s_window),
]
STEPS = RUN1 + RUN2 + RUN3
POLL = 0.2   # seconds between tries of a "wait until" step

ctx = {"phase": "load", "t": 0.0, "i": 0, "handle": None, "started": time.time(), "step_started": None, "again": False}


def finish():
    ctx["phase"] = "done"
    watchman.report(check)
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
    restore_progress()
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
            # opening a level keeps the editor ticking, and so calls this function again while the level loads:
            # change the phase first, or it would open the level over and over (the editor now starts on the
            # menu map, so L_Breakout really has to be loaded here)
            ctx["phase"] = "loading"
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
                for key, watcher, err_key in (("watch_anims", watch_anims, "anim_error"),
                                              ("watch_revival", watch_revival, "rev_error"),
                                              ("watch_pools", watch_pools, "pool_error"),
                                              ("watch_room", watch_room, "room_error"),
                                              ("watch_walk", watch_walk, "walk_error"),
                                              ("watch_take", watch_take, "take_error")):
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


def put_progress_aside():
    """Moves your own Progress.sav out of the way (a leftover from a test that crashed is kept as it is)."""
    if os.path.exists(PROGRESS_ASIDE) or os.path.exists(PROGRESS_NONE):
        if os.path.exists(PROGRESS):
            os.remove(PROGRESS)
        return
    if os.path.exists(PROGRESS):
        os.replace(PROGRESS, PROGRESS_ASIDE)
    else:
        os.makedirs(os.path.dirname(PROGRESS), exist_ok=True)
        open(PROGRESS_NONE, "w").close()


def restore_progress():
    """Brings your own Progress.sav back (or removes the test's one if you had none)."""
    try:
        if os.path.exists(PROGRESS_ASIDE):
            os.replace(PROGRESS_ASIDE, PROGRESS)
        elif os.path.exists(PROGRESS_NONE):
            if os.path.exists(PROGRESS):
                os.remove(PROGRESS)
            os.remove(PROGRESS_NONE)
    except Exception:
        unreal.log_warning("[BreakoutTest] could not restore Progress.sav: " + traceback.format_exc().splitlines()[-1])


if os.path.exists(SAVE):
    os.remove(SAVE)   # run 1 is a first playthrough (the save file only remembers that you heard the girl)
put_progress_aside()  # and the map has never seen you before
ctx["handle"] = unreal.register_slate_post_tick_callback(tick)
