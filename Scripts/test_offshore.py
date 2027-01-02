"""Automatic play test for Mission 2 "The Assignment" (L_Offshore).

Starts Play-In-Editor in its own window and walks a "robot player" through the mission (teleporting behind the
soldier who leads you, pressing E with the real Interact code, picking the questions with keys 1 2 3 through the
player's Choose functions, firing at the range). It checks every beat and writes PASS/FAIL lines to
Saved/test_offshore_report.txt, screenshots to Saved/Screenshots/Mission2.

  run 1: the whole mission with no save (= you answered the phone in Mission 1): the landing, the walk across the
         deck, the elevator, the command hall and the conversation (two questions picked, the third left to the
         timer), the hand on your shoulder, the armory (can't leave before you have everything), the firing range,
         the hangar and the squad, the squad walking ahead of you and waiting, boarding, the end card, the map
  run 2: the save says you refused the phone: the colder soldiers, the rifle behind you, as far as the hall
  run 3-6: Debug Start 1-4 (the command hall, the armory, the hangar, the flight deck); run 6 plays to the end

The scripted parts run at 4x game speed; the squad walk runs at normal speed.
Your own Progress.sav is put aside first and brought back at the end.
Leave the PC alone while it runs (about 12 minutes): the game window takes the keyboard and the mouse.

Run:  .\\Scripts\\run_build.ps1 test_offshore -WithRHI -TimeoutSec 1800
"""

import math
import os
import sys
import time
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import watchman  # noqa: E402    (he looks at everybody while this test runs)

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, ".."))
REPORT = os.path.join(PROJECT, "Saved", "test_offshore_report.txt")
SHOTS = os.path.join(PROJECT, "Saved", "Screenshots", "Mission2")
MAP = "/Game/Offshore/Maps/L_Offshore"
PROGRESS = os.path.join(PROJECT, "Saved", "SaveGames", "Progress.sav")
PROGRESS_ASIDE = PROGRESS + ".before_offshore_test"
PROGRESS_NONE = PROGRESS + ".none_before_offshore_test"
TIMEOUT = 1700
STEP_TIMEOUT = 150
POLL = 0.1
FAST = 4.0
WIDTH, HEIGHT = 1600, 900

# build_offshore.py
DZ = -1000.0
HP = (-1500.0, 0.0)
LIFT = (1650.0, 0.0)
GEAR = [(13, "vest", 9), (14, "earpiece", 2), (15, "flashlight", 3), (16, "sidearm", 7), (17, "magazines", 2),
        (18, "rifle", 6)]   # (item id, label key, half height of the thing on the counter)
SQUAD = [("Kade", "squad leader", "I lead this circus"), ("Mira", "medic", "Medic. If you get hurt"),
         ("Bronn", "heavy gunner", "I carry the big gun"), ("Teo", "radio and tech", "anything with a battery"),
         ("Ash", "scout and sniper", "...Ash."), ("Lukas", "rifleman", "Stick with me")]

KEEP_EDITOR_OPEN = True

LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
GS = unreal.GameplayStatics
TL = unreal.GrifinikTestLibrary
PL = unreal.GrifinikProgressLibrary

AGAIN = "again"
results = []
subtitles = []
state = {"run": 1, "shots": [], "bigtexts": set()}


def check(name, ok, detail=""):
    tag = f"[run {state['run']}] " if state["run"] > 1 else ""
    results.append(("PASS" if ok else "FAIL", tag + name, str(detail)))
    (unreal.log if ok else unreal.log_warning)(f"[OffshoreTest] {'PASS' if ok else 'FAIL'} {tag}{name} {detail}")


# ---------------------------------------------------------------------------
# Looking at the game
# ---------------------------------------------------------------------------

def world():
    return UES.get_game_world()


def level():
    w = world()
    return str(GS.get_current_level_name(w, True)) if w else ""


_found = {"world": None, "actors": {}}


def actor(label):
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


def prop(obj, name):
    return obj.get_editor_property(name)


def body(a):
    """The figure of a story actor (its Body component)."""
    return next((c for c in a.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name().startswith("Body")), None)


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
    return actor("OffshoreDirector")


def stage():
    return int(prop(director(), "Stage"))


def game_time():
    return GS.get_time_seconds(world())


def speed(x):
    GS.set_global_time_dilation(world(), x)


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


def tp(x, y, z=100.0):
    p = player()
    if dist2d(p.get_actor_location(), V(x, y, z)) > 400.0:
        state["t_jump"] = game_time()   # a long jump of the robot: the soldiers need a moment to catch up
    p.set_actor_location(V(x, y, z), False, True)


def tp_in(x, y):
    tp(x, y, DZ + 100.0)


def sweep_to(x, y, z):
    """Walk-like move: the capsule stops at the first thing that blocks it."""
    player().set_actor_location(V(x, y, z), True, False)
    return player().get_actor_location()


def look_at(x, y, z):
    cam = GS.get_player_camera_manager(world(), 0).get_camera_location()
    pc().set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, V(x, y, z)))


def face_yaw(yaw):
    pc().set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))


def dist2d(a, b):
    return ((a.x - b.x) ** 2 + (a.y - b.y) ** 2) ** 0.5


def ploc():
    return player().get_actor_location()


def said(text, since=0.0):
    return any(text.lower() in s.lower() for run, t, s in subtitles if run == state["run"] and t >= since)


def objective():
    return str(prop(hud(), "ObjectiveText"))


def frozen():
    return bool(prop(player(), "bFrozen"))


def items():
    return [int(i) for i in prop(player(), "Items")]


def barrel(a):
    """How steep a rifle points: 0 level, -1 straight at the floor."""
    return round(gun(a).get_forward_vector().z, 2)


def gun(a):
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        if c.get_name().startswith("Gun"):
            return c
    return None


def in_hands(a):
    """How far the rifle's grip is from the right fingers and its handguard from the left ones (cm), and the bone it
    hangs on (build_gameplay.py: RIFLE_PARTS)."""
    c = {x.get_name().split("_")[0]: x for x in a.get_components_by_class(unreal.StaticMeshComponent)}
    b = [x for x in a.get_components_by_class(unreal.SkeletalMeshComponent) if x.get_name().startswith("Body")][0]
    d = [(c[n].get_world_location() - b.get_socket_location(s)).length() if n in c else 999.0
         for n, s in (("RifleGrip", "middle_02_r"), ("RifleGuard", "middle_01_l"))]
    return round(d[0], 1), round(d[1], 1), str(gun(a).get_attach_socket_name())


def own_hands(p, weapon):
    """Your own arms in the squad's gear: (seen on this weapon, the right ones, your body's arms are hidden)."""
    h = next(c for c in p.get_components_by_class(unreal.StaticMeshComponent) if c.get_name().startswith(weapon + "Hands"))
    body = prop(p, "CamRig")
    return (h.is_visible(), h.static_mesh.get_name() == f"SM_Squad_Hands_{weapon}",
            all(body.is_bone_hidden_by_name(f"upperarm_{b}") for b in "lr"))


def body_mat(a):
    for c in a.get_components_by_class(unreal.SkeletalMeshComponent):
        if c.get_name().startswith("Body"):
            m = c.get_material(0)
            return m.get_name() if m else None
    return None


def light(a, name):
    for c in a.get_components_by_class(unreal.PointLightComponent):
        if c.get_name().startswith(name):
            return c
    return None


def squad():
    return [actor(f"Squad_{n}") for n, _r, _l in SQUAD]


def escort_a():
    return actor("Escort_Front")


def escort_b():
    return actor("Escort_Back")


def villain():
    return actor("Villain")


def slung(m):
    """The rifle slung on a squad member's back (its parts: the real rifle and its strap)."""
    return [a for a in m.get_attached_actors() if a.get_actor_label().startswith(m.get_actor_label() + "_")]


def on_back(m):
    """Where the rifle sits: how far behind the soldier's middle, how high above it, and how long it is (cm)."""
    r = [a for a in slung(m) if a.get_actor_label().endswith("_Rifle")]
    if not r:
        return None
    d = r[0].get_actor_location() - m.get_actor_location()
    f = m.get_component_by_class(unreal.SkeletalMeshComponent).get_right_vector()    # the way the body faces: it turns after the actor
    box = r[0].static_mesh_component.get_editor_property("static_mesh").get_bounding_box()   # (a cube or the real rifle)
    return (round(-(d.x * f.x + d.y * f.y)), round(d.z), round(r[0].get_actor_scale3d().x * (box.max.x - box.min.x)))


def rifles_on_backs(ms):
    """True when every rifle is a rifle (half a metre to a metre long) across the soldier's back at shoulder height."""
    b = [on_back(m) for m in ms]
    return all(x is not None and 8 <= x[0] <= 60 and 10 <= x[1] <= 90 and 50 <= x[2] <= 100 for x in b), b


def heli():
    return actor("Helicopter")


def map_progress():
    r = PL.get_progress_summary(world())
    if r is None:
        return False, "", "", "", False
    mission, cp, _title, loc, _visited, done = r[-6:]
    return str(mission) not in ("", "None"), str(mission), str(cp), str(loc), bool(done)


def story_state():
    st = PL.get_story_state(world())
    if not st:
        return [], []
    return [str(m) for m in st[0]], [str(f) for f in st[-1]]


def shot(name):
    os.makedirs(SHOTS, exist_ok=True)
    path = os.path.join(SHOTS, name + ".png")
    if os.path.exists(path):
        os.remove(path)
    TL.request_ui_screenshot(path)
    state["shots"].append(path)


def yaw_to(a, b):
    """Degrees between a's facing and the direction from a to b."""
    al, bl = a.get_actor_location(), b if isinstance(b, unreal.Vector) else b.get_actor_location()
    want = math.degrees(math.atan2(bl.y - al.y, bl.x - al.x))
    have = a.get_actor_rotation().yaw
    return abs((want - have + 180.0) % 360.0 - 180.0)


def behind(a, back=200.0):
    """A spot `back` cm behind a story actor (the opposite way it faces)."""
    l, f = a.get_actor_location(), a.get_actor_forward_vector()
    return l.x - f.x * back, l.y - f.y * back


def follow_until(name, done, zf=100.0, back=200.0):
    """Robot follows the soldier who leads (teleport behind him) until done() is true."""
    def fn():
        if done():
            return None
        x, y = behind(escort_a(), back)
        z = ploc().z if zf is None else zf
        state.setdefault("lined", {}).setdefault((state["run"], name), []).append(in_line())
        tp(x, y, z)
        look_at(escort_a().get_actor_location().x, escort_a().get_actor_location().y, z + 60)
        watch_escort_b()
        return AGAIN
    fn.__name__ = name
    return fn


def in_line():
    return bool(unreal.GrifinikEscort.in_line(player()))


def lined(name, where):
    """You were in the line all the way (the first and the last moments may be before and after it)."""
    seen = state.get("lined", {}).get((state["run"], name), [])
    check(f"{where} you walk in line with the soldiers", len(seen) > 10 and sum(seen) >= 0.9 * len(seen), (sum(seen), len(seen)))


def watch_escort_b():
    if game_time() - state.get("t_jump", -99.0) < 5.0:
        return   # (right after the robot jumped somewhere he can't be next to you yet)
    d = dist2d(escort_b().get_actor_location(), ploc())
    state.setdefault("eb_d", []).append(d)


def aim_and_use(label, x, y, z, name, prompt=None):
    """Look at a point (x None: at the actor itself, z above it), then press E. The actor is looked up when the step
    runs (there is no game yet while the step lists are made)."""
    def aim():
        if x is None:
            l = actor(label).get_actor_location()
            look_at(l.x, l.y, l.z + z)
        else:
            look_at(x, y, z)

    def use():
        p = player()
        f = prop(p, "FocusActor")
        pr = str(prop(hud(), "PromptText"))
        ok = f == actor(label) and (prompt is None or prompt.lower() in pr.lower())
        check(f"looking at {name} -> focus + prompt", ok, f"{f.get_actor_label() if f else None} prompt={pr}")
        p.call_method("DoInteract")
    aim.__name__ = f"aim_{name}"
    use.__name__ = f"use_{name}"
    return [(0.2, aim), (0.2, aim), (0.2, use)]


def wait_stage(n, then=None):
    def fn():
        if stage() < n:
            return AGAIN
        return then() if then else None
    fn.__name__ = f"s_wait_stage_{n}"
    return fn


def wait_until(cond, name, then=None):
    def fn():
        if not cond():
            return AGAIN
        return then() if then else None
    fn.__name__ = name
    return fn


def busy_free():
    return game_time() > float(prop(director(), "BusyUntil"))


# ---------------------------------------------------------------------------
# Run 1: the whole mission (no save: you answered the phone)
# ---------------------------------------------------------------------------

def s_ready():
    if not (LES.is_in_play_in_editor() and world() is not None and director() is not None and player() is not None
            and prop(director(), "bReady")):
        return AGAIN


def s_start_checks():
    p = player()
    check("the mission level is L_Offshore", level() == "L_Offshore", level())
    check("player is BP_BreakoutPlayer", "BP_BreakoutPlayer" in p.get_class().get_name(), p.get_class().get_name())
    check("HUD is BP_BreakoutHUD", "BP_BreakoutHUD" in hud().get_class().get_name(), hud().get_class().get_name())
    d = director()
    check("no save: you answered the phone in Mission 1 (polite escorts)", prop(d, "bRefused") is False)
    check("the landing: the helicopter flies in with you inside, you can only look around",
          prop(d, "bLanding") and frozen() and (ploc() - heli().get_actor_location()).length() < 250,
          (prop(d, "bLanding"), frozen(), round((ploc() - heli().get_actor_location()).length())))
    check("...from out over the sea", dist2d(heli().get_actor_location(), V(*HP, 0)) > 2500,
          heli().get_actor_location())
    ea, eb = escort_a(), escort_b()
    check("two soldiers wait at the helipad", ea is not None and eb is not None and not hidden(ea) and not hidden(eb))
    check("answered: the escorts have slung their rifles (no gun in their hands)",
          prop(ea, "AnimSet") == 0 and prop(eb, "AnimSet") == 0 and not gun(ea).is_visible() and not gun(eb).is_visible(),
          (prop(ea, "AnimSet"), prop(eb, "AnimSet")))
    elites = [actor(f"Elite_{s}{i}") for s in "NS" for i in range(4)]
    check("eight elite soldiers in the command hall", all(e is not None for e in elites))
    check("the elite soldiers wear the elite armour", all(body_mat(e) == "M_Elite_v2" for e in elites),
          [body_mat(e) for e in elites][:2])
    check("...and they keep their rifles in their hands", all(prop(e, "AnimSet") == 1 and gun(e).is_visible() for e in elites))
    hold = [in_hands(e) for e in elites if prop(e, "CurAnim") == 1]   # (the ones who stand still and aim)
    check("...the grip in the right hand, the handguard in the left (cm to the fingers)",
          len(hold) > 0 and all(r < 9 and l < 12 and s == "hand_r" for r, l, s in hold), hold[:3])
    low = [barrel(e) for e in elites]
    check("...held low, the barrels point at the floor (they are calm)", all(b < -0.3 for b in low), low)
    check("the General waits at the window", villain() is not None and body_mat(villain()) == "M_General_v2",
          body_mat(villain()) if villain() else None)
    check("...his title is General (subtitles, his name)", str(prop(villain(), "DisplayName")) == "General",
          prop(villain(), "DisplayName"))
    mats = [body_mat(m) for m in squad()]
    check("six soldiers for your squad, each in slightly different colours", len(set(mats)) == 6 and None not in mats,
          mats)
    sl = [len(slung(m)) for m in squad()]
    check("...each of them carries a rifle, slung on the back", sl == [2] * 6 and
          all(not hidden(a) for m in squad() for a in slung(m)), sl)
    ok, b = rifles_on_backs(squad())
    check("...across the back at shoulder height (behind, above the middle, length in cm)", ok, b)
    check("doors locked at the start (hall, armory, hangar)",
          all(prop(actor(n), "bLocked") for n in ("Door_Hall", "Door_Armory", "Door_Hangar")))
    check("it rains (rain around you outside)", actor("Rain") is not None and not hidden(actor("Rain")))
    # (the test runs the editor with -NoSound: there the sounds can't play, so only check they exist)
    check("rain, wind and sea sounds exist", all(unreal.load_asset(f"/Game/Breakout/Audio/{n}") is not None
                                                 for n in ("S_Rain", "S_Wind", "S_Sea", "S_Rotor", "S_Thunder")))
    check("the save: Mission 2, the helipad", map_progress()[1:3] == ("offshore", "arrival"), map_progress())
    crew = {c.get_name(): c for c in heli().get_components_by_class(unreal.SkeletalMeshComponent)}
    check("a pilot and a co-pilot fly the helicopter", all(n in crew and crew[n].is_visible() and crew[n].get_skeletal_mesh_asset() is not None
                                                           for n in ("Pilot", "Copilot")), sorted(crew))
    seats = [on_bench(e) for e in (escort_a(), escort_b())]
    check("the two soldiers who greet you fly in with you, on the bench across from you (cm from the seat)", all(s < 25 for s in seats) and
          all(prop(e, "SitStage") == 3 for e in (escort_a(), escort_b())), seats)
    shot("01_flying_in")
    speed(FAST)


def on_bench(who):
    """How far his hips are from the bench of the helicopter (cm, in the helicopter's own space)."""
    p = heli().get_actor_transform().inverse_transform_location(body(who).get_socket_location("pelvis"))
    return round(max(abs(p.y + 86.0) - 15.0, abs(p.z - 105.0) - 15.0, abs(p.x) - 190.0, 0.0))


def s_guards_out():
    """After touchdown: both soldiers climb out, then you may."""
    d = director()
    if not said("skids slam"):
        return AGAIN
    ea, eb = escort_a(), escort_b()
    if frozen():
        state["out_first"] = [prop(e, "SitStage") == 0 and dist2d(e.get_actor_location(), heli().get_actor_location()) > 150 for e in (ea, eb)]
        return AGAIN
    check("after touchdown the two soldiers get out first, then you", state.get("out_first") == [True, True] and prop(d, "bLanded"),
          state.get("out_first"))


def s_landed():
    if not prop(director(), "bLanded") or frozen():
        return AGAIN
    check("the title card: MISSION 2 - THE ASSIGNMENT", any("MISSION 2 - THE ASSIGNMENT" in b for b in state["bigtexts"]),
          state["bigtexts"])
    check("the pilot talks on the way in", said("Coming in"))
    check("the helicopter lands on the helipad", dist2d(heli().get_actor_location(), V(*HP, 0)) < 30 and
          abs(heli().get_actor_location().z) < 5, heli().get_actor_location())
    check("after landing you can move: climb out", not frozen() and "Climb out" in objective(), objective())
    check("the dead guard's pistol from Mission 1 is still in your pocket", 6 in items() and prop(player(), "Weapon") == 1, items())
    speed(1.0)
    shot("02_landed")


def s_climb_out():
    speed(FAST)
    tp(-1150, 25)
    state["t_out"] = game_time()


def s_greeted():
    if stage() < 1:
        return AGAIN
    check("climbing out: the soldiers greet you (answered: polite)", True)


def s_greet_line():
    if not said("Welcome to the platform", state["t_out"]):
        return AGAIN
    check("...'Welcome to the platform, careful, the deck is slippery'", True)


def s_house_rules():
    """The soldier in front comes to you and takes the pistol from Mission 1."""
    d, ea = director(), escort_a()
    if str(unreal.GrifinikSceneView.of(player()).get_handed_pistol()) == "None" and not in_line():
        state["rules"] = (round(dist2d(ea.get_actor_location(), ploc())), round(yaw_to(ea, player())), frozen())
        return AGAIN
    refused = prop(d, "bRefused")
    near, turned, held = state["rules"]
    check("the soldier in front comes to you: " + ("'Gun. Now. Slowly.'" if refused else "'One thing first, doctor. Your pistol. House rules.'"),
          said("Gun. Now. Slowly." if refused else "One thing first, doctor. Your pistol. House rules.") and 60 < near < 130 and held,
          state["rules"])
    check("...and your pistol is gone", 6 not in items() and prop(player(), "Weapon") == 0, (items(), prop(player(), "Weapon")))


def s_escort_moving():
    if not in_line():
        return AGAIN
    check("...then you can walk again", not frozen())
    if prop(director(), "bRefused"):
        check("refused: 'Soldier: Good.'", said("Soldier: Good."))
        return None
    check("the soldier in front leads you across the deck", True)
    eb = escort_b()
    last = list(prop(eb, "Waypoints"))[-1]
    end = list(prop(escort_a(), "Waypoints"))[-1]
    check("the second soldier walks behind you, on the same track", in_line() and prop(eb, "bMoving") and not prop(eb, "bFollowLeader")
          and dist2d(last, end) < 1.0, (in_line(), prop(eb, "bMoving"), round(dist2d(last, end))))
    check("the objective: follow the soldiers, stay in line", "Follow the soldiers, stay in line" in objective(), objective())


def s_fall_behind():
    ea = escort_a()
    if ea.get_actor_location().x < -650:
        x, y = behind(ea, 200)
        tp(x, y)
        return AGAIN
    l = ea.get_actor_location()
    tp(l.x - 800, l.y)
    state["t_behind"] = game_time()


def s_escort_waits():
    ea = escort_a()
    check("you fall behind: the soldier in front waits for you, facing you",
          prop(ea, "bPaused") and yaw_to(ea, player()) < 30, (prop(ea, "bPaused"), round(yaw_to(ea, player()))))


def s_cant_wander():
    if "push_from" not in state:
        tp(*behind(escort_a(), 200))
        state["push_from"], state["t_push"] = ploc(), game_time()
    if game_time() - state["t_push"] < 2.5:       # (real keys: to the training area, as fast as you can)
        player().add_movement_input(V(0, -1, 0), 1.0, True)
        return AGAIN
    # (how far you went says nothing: he looked at you, so "behind him" was sometimes beside the track already, and it gave 21, 22 or 46)
    beside = unreal.GrifinikEscort.get_line(player())[0]
    check("you can't leave the line on the deck: a metre to the side, not more", 60 < beside < 130,
          f"{beside:.0f} cm beside the track, {state['push_from'].y - ploc().y:.0f} cm of it by walking")
    tp(0, -300)
    p = sweep_to(0, -1000, 100)
    check("you can't wander off into the training area (a fence)", p.y > -490, p)
    tp(-300, 300)
    p = sweep_to(-300, 1200, 100)
    check("...or into the hangar (its wall)", p.y < 700, p)


def s_deck_done():
    check("soldiers train behind the fence ('AGAIN! You think the storm cares')", said("You think the storm cares"))
    check("answered: '...Don't mind them'", said("Don't mind them"))
    lined("s_follow_deck", "over the deck")
    check("the escort tells you about the elevator", said("Elevator's inside"))
    check("the helicopter has flown off", hidden(heli()) is True and not prop(director(), "bHeliLeaving"))
    # (the robot followed the soldier into the lift, so the ride can start in the same frame and the objective is
    # never shown: then it is enough that the ride started)
    seen = [o for r, o in state.get("objectives", set()) if r == state["run"] and "Step into the elevator" in o]
    riding = not prop(director(), "bLiftWaiting")
    check("at the elevator: 'Step into the elevator' (or you're in it already and it goes)", bool(seen) or riding,
          (objective(), riding))
    d = state.get("eb_d", [])
    check("the soldier behind you stays behind you on the deck", bool(d) and max(d) < 700,
          round(max(d)) if d else None)
    state["eb_d"] = []
    shot("03_elevator")


def s_ride_down():
    # only step in while the lift still waits (the robot may be in it already), never pull the player back up
    state["t_lift"] = game_time() - 5.0
    if prop(director(), "bLiftWaiting"):
        tp(*LIFT)


def s_down():
    if stage() < 3:
        return AGAIN
    check("the elevator takes you down into the platform", ploc().z < DZ + 250, ploc())
    check("...both soldiers with you", escort_a().get_actor_location().z < -500 and escort_b().get_actor_location().z < -500)
    check("answered: 'You did the right thing tonight'", said("You did the right thing", state["t_lift"]))
    check("you can move again after the ride", not frozen())


def s_hall():
    d = director()
    check("the hall: the save says the command hall", map_progress()[2] == "villain_room", map_progress())
    check("the hall door opened for you", prop(actor("Door_Hall"), "bOpen"))
    lined("s_follow_corridor", "through the corridor")
    check("in the hall you are free again", not in_line())
    check("answered corridor line: 'he doesn't bite. Usually'", said("doesn't bite"))
    shot("04_command_hall")
    pane = actor("Hall_Window").get_components_by_class(unreal.StaticMeshComponent)[0].get_material(0)
    check("behind the window: the night sea", pane is not None and pane.get_name() == "M_SeaWindow", pane and pane.get_name())
    n = prop(d, "Flashes")
    d.call_method("Lightning")
    check("lightning also lights the sea behind the window", prop(d, "Flashes") == n + 1 and sea_flash() > 0.9, sea_flash())


def sea_flash():
    return unreal.MaterialLibrary.get_scalar_parameter_value(
        world(), unreal.load_asset("/Game/Art/Env/Materials/MPC_Weather"), "SeaFlash")


def s_dark_again():
    if sea_flash() > 0.0:
        return AGAIN
    check("...and then it is dark again", True)


def s_greet_done():
    if not prop(director(), "bGreetDone"):
        return AGAIN
    check("the General greets you: 'You answered when we called'", said("You answered when we called"))
    check("...he turns from the window to you", yaw_to(villain(), player()) < 35, round(yaw_to(villain(), player())))
    check("'Walk up to the General'", "Walk up to the General" in objective(), objective())


def s_walk_up():
    tp_in(-1980, 160)   # past the end of the map table, about 3.4 m from him


def s_talk_started():
    if stage() < 5:
        return AGAIN
    check("next to him the conversation starts; you stay where you are (free look)", frozen())
    state["villain_min"] = 99999.0
    state["glow_max"] = 0.0
    state["hand_s"], state["hand_far"] = 0.0, []
    state.pop("hand_0", None)
    state["watch_villain"] = True


def s_round(n, pick):
    def fn():
        d = director()
        if not prop(d, "bChoosing") or int(prop(d, "ChoiceRound")) != n:
            return AGAIN
        h = hud()
        a, b, c = str(prop(h, "ChoiceA")), str(prop(h, "ChoiceB")), str(prop(h, "ChoiceC"))
        if n == 1:
            check("the questions: [1] Who are you? / [2] Where are we? / [3] Why am I here?",
                  a == "[1]  Who are you?" and b == "[2]  Where are we?" and c == "[3]  Why am I here?", (a, b, c))
            check("...with a title", "1, 2 or 3" in str(prop(h, "ChoiceTitle")), prop(h, "ChoiceTitle"))
            if "t_shot5" not in state:
                shot("05_questions")
                state["t_shot5"] = game_time()
            if game_time() - state["t_shot5"] < 1.0:
                return AGAIN   # (let the screenshot show the questions before picking one)
        if n == 2:
            check("round 2: the question you asked is gone, a new one came", "Who are you?" not in a + b + c and
                  "Who was the man in armor?" in a + b + c, (a, b, c))
        if pick:
            player().call_method(f"Choose{pick}")
        else:
            state["t_timer"] = game_time()
    fn.__name__ = f"s_round{n}"
    return fn


def s_timer_picked():
    d = director()
    if prop(d, "bChoosing"):
        return AGAIN
    check("round 3: nothing pressed - after 15 s you ask the first question",
          game_time() - state["t_timer"] > 13.0, round(game_time() - state["t_timer"], 1))


def s_talk_done():
    if not prop(director(), "bTalkDone"):
        return AGAIN
    d = director()
    asked = [int(x) for x in prop(d, "Asked")]
    check("three questions asked: who are you, why am I here, where are we", asked == [0, 2, 1], asked)
    check("who are you: no name - 'Names are dangerous things... I am simply the General'",
          said("Names are dangerous things") and said("I am simply the General"))
    check("...'we make sure the cages hold' / he never tells you his real name",
          said("make sure the cages hold") and said("never tells you his real name"))
    check("where are we: 'In the middle of the sea' / 'One of our facilities'",
          said("In the middle of the sea") and said("One of our facilities"))
    check("why am I here: 'Because she trusts you' / 'she reached out to one person'",
          said("Because she trusts you") and said("reached out to one person"))
    check("...nobody calls him Commander any more", not said("Commander"))
    check("he says Grifinik's name with contempt", said("You saw him up close, didn't you. Grifinik") and
          said("like something sour"))
    check("he knows Grifinik spared you", said("He spared you"))
    check("the lie: 'We will bring the girl home... Back to the Foundation'", said("Back to the Foundation"))
    check("he walks over and puts his hand on your shoulder", state["villain_min"] < 170 and said("hand on your shoulder"),
          round(state["villain_min"]))
    far = state["hand_far"][len(state["hand_far"]) // 2] if state["hand_far"] else (999.0, 999.0, 999.0)
    check("...the hand really lies there: on top of your shoulder, not before it", state["hand_s"] > 4.0 and math.hypot(far[0], far[1]) < 7 and 4 < far[2] < 14,
          f"{state['hand_s']:.1f} s, the middle of his hand {math.hypot(far[0], far[1]):.0f} cm beside the joint of your shoulder, {far[2]:.0f} cm above it")
    hands, _looks, _now = unreal.GrifinikStoryLibrary.get_life(body(villain()))
    check("he uses his hands while he talks", hands >= 8, f"{hands} gestures")
    check("...in between he has them behind his back (A_General_Idle)", state.get("back_s", 0.0) > 15.0, f"{state.get('back_s', 0.0):.0f} s")
    blinks = unreal.GrifinikStoryLibrary.get_eyes(body(villain()))[0]
    check("...and his eyes live: he blinks", blinks >= 8, f"{blinks} times")
    looks = [unreal.GrifinikStoryLibrary.get_life(body(e))[1] for e in (actor(f"Elite_{s}{i}") for s in "NS" for i in range(4))]
    check("his guards are alive too: they look around now and then", sum(looks) >= 8 and min(looks) >= 1, looks)
    check("a faint red glow flickers at his hand", 500 < state["glow_max"] < 800, round(state["glow_max"]))
    check("'...did his hand just glow?'", said("did his hand just glow"))
    check("'She trusts you. That's why you.'", said("She trusts you. That's why you"))
    check("he gives you six of his best, Kade leads them", said("six of my best") and said("Kade leads them"))
    check("...and sends you to the armory", said("take the doctor down to the armory"))
    check("after the talk you can move again, the soldier leads you", not frozen() and stage() == 6 and
          "armory" in objective(), (frozen(), stage(), objective()))
    state["watch_villain"] = False


def s_at_armory():
    check("at the armory: the door opens, the save says the armory",
          prop(actor("Door_Armory"), "bOpen") and map_progress()[2] == "armory", map_progress())
    check("'Armory. The quartermaster will sort you out'", said("The quartermaster will sort you out"))
    lined("s_follow_to_armory", "to the armory")
    check("at the armory you are free again", not in_line())


def s_armory_in():
    tp_in(700, -450)


def s_armory_greet():
    if not prop(director(), "bArmoryEntered"):
        return AGAIN
    state["t_qm"] = game_time()
    check("in the armory: the objective says take your gear", "Take your gear" in objective(), objective())


def s_qm_greet():
    if not said("Arms out", state["t_qm"] - 1):
        return AGAIN
    check("the quartermaster: 'Arms out'", True)
    check("you won't fire here: NoFireLine is set", len(str(prop(player(), "NoFireLine"))) > 0)


def s_try_leave():
    if not prop(director(), "bBlockOn"):
        tp_in(700, -450)
        return AGAIN
    p = sweep_to(700, 200, DZ + 100)
    check("you can't leave the armory before you have everything", p.y < -200, p)
    state["t_stop"] = game_time()


def s_qm_stop():
    if not said("Nobody leaves my armory", state["t_stop"]):
        return AGAIN
    check("...'Not so fast. Nobody leaves my armory half-dressed'", True)


def take_gear():
    steps = []
    for k, (iid, key, hh) in enumerate(GEAR):
        x = 330 + k * 130

        def go(x=x):
            tp_in(x, -545)
        go.__name__ = f"s_to_{key}"
        steps.append((0.2, go))
        steps += aim_and_use(f"Gear_{key}", x, -655, DZ + 95 + hh, f"the {key}", prompt="[E] Take")

        def got(iid=iid, key=key):
            check(f"the {key} is in your notebook", iid in items(), items())
        got.__name__ = f"s_got_{key}"
        steps.append((0.3, got))
    return steps


def s_gear_done():
    if not prop(director(), "bArmoryDone"):
        return AGAIN
    p = player()
    check("the vest replaces the lab coat and has more pockets", 0 not in items() and int(prop(p, "PocketSlots")) == 14,
          (items(), prop(p, "PocketSlots")))
    check("...'Your lab coat goes on a hook'", said("lab coat goes on a hook"))
    check("guns loaded: pistol 12 + 2 magazines, rifle 30 + 3", (prop(p, "SideAmmo"), prop(p, "SideMags"),
                                                                 prop(p, "RifleAmmo"), prop(p, "RifleMags")) == (12, 2, 30, 3),
          (prop(p, "SideAmmo"), prop(p, "SideMags"), prop(p, "RifleAmmo"), prop(p, "RifleMags")))
    check("you hold the rifle (the last thing you took)", int(prop(p, "Weapon")) == 3, prop(p, "Weapon"))
    check("everything taken: the way out is open", not prop(director(), "bBlockOn") or
          not actor("Armory_Block").get_actor_enable_collision())
    shot("06_armory")


def s_qm_done():
    if not said("Range is through there"):
        return AGAIN
    check("the quartermaster: 'you might survive a week' / 'Range is through there... your squad is waiting in the hangar'",
          said("survive a week"))


def s_flashlight():
    p = player()
    p.call_method("ToggleFlashlight")
    on = prop(p, "bFlashlightOn")
    p.call_method("ToggleFlashlight")
    check("[F] the flashlight goes on and off", on is True and prop(p, "bFlashlightOn") is False)


def s_nofire_here():
    p = player()
    p.call_method("AimStart")
    a0 = prop(p, "RifleAmmo")
    p.call_method("Fire")
    check("in the armory you don't fire ('Not here. Not with all of them watching')",
          prop(p, "RifleAmmo") == a0 and str(prop(p, "NoFireLine")) != "", prop(p, "RifleAmmo"))
    p.call_method("AimStop")


def s_to_range():
    tp_in(1120, -1300)


def s_range_aim():
    p = player()
    state["range_line"] = in_line()
    if str(prop(p, "NoFireLine")) != "":
        return AGAIN
    tl = actor("RangeTarget2").get_actor_location()
    p.call_method("AimStart")
    look_at(tl.x, tl.y, tl.z + 110)


def s_range_fire():
    p = player()
    t = actor("RangeTarget2")
    tl = t.get_actor_location()
    look_at(tl.x, tl.y, tl.z + 110)
    p.call_method("Fire")
    check("at the range you can fire: one rifle round less", prop(p, "RifleAmmo") == 29, prop(p, "RifleAmmo"))
    check("a hit: the target falls back", prop(t, "bDown") and int(prop(p, "TargetHits")) >= 1,
          (prop(t, "bDown"), prop(p, "TargetHits")))
    check("your own hands in the squad's gloves hold the rifle", all(own_hands(p, "Rifle")), own_hands(p, "Rifle"))
    state["t_down"] = game_time()
    shot("07_range")


def s_range_switch():
    p = player()
    p.call_method("SwitchWeapon")
    check("X switches to the pistol", int(prop(p, "Weapon")) == 2, prop(p, "Weapon"))
    tl = actor("RangeTarget3").get_actor_location()
    look_at(tl.x, tl.y, tl.z + 110)


def s_range_pistol():
    p = player()
    p.call_method("Fire")
    check("...now they hold the pistol, and only that", all(own_hands(p, "Pistol")) and not own_hands(p, "Rifle")[0],
          (own_hands(p, "Pistol"), own_hands(p, "Rifle")))
    check("the pistol fires too (11 left)", prop(p, "SideAmmo") == 11, prop(p, "SideAmmo"))
    p.call_method("Reload")
    check("[R] reloads: a full magazine, one spare left", (prop(p, "SideAmmo"), prop(p, "SideMags")) == (12, 1),
          (prop(p, "SideAmmo"), prop(p, "SideMags")))
    p.call_method("AimStop")
    check("the weapon down: the hands are gone, your body has its arms back",
          not any(own_hands(p, "Pistol")[::2]) and not own_hands(p, "Rifle")[0], own_hands(p, "Pistol"))


def s_target_up():
    if game_time() - state["t_down"] < 3.6:
        return AGAIN
    check("the target stands up again by itself", not prop(actor("RangeTarget2"), "bDown"))
    check("the quartermaster about the range", said("Targets stand back up"))


def s_leave_armory():
    tp_in(700, -60)


def s_left_armory():
    if stage() < 8:
        return AGAIN
    check("you walk out: the soldier takes you up to the hangar", said("Hangar's up top"))
    check("in the armory and at the firing range you were free", state.get("range_line") is False, state.get("range_line"))


def s_ride_up():
    # the robot followed the soldier into the lift, so the ride may have started already (a slow frame can even
    # bring it up before this step): only step in while the lift still waits, never pull the player back down
    state["t_up"] = game_time() - 5.0
    if prop(director(), "bLiftWaiting"):
        tp(*LIFT, z=DZ + 100)


def s_up():
    if stage() < 10:
        return AGAIN
    check("the elevator takes you back up", ploc().z > -300, ploc())
    lined("s_follow_to_lift", "back to the elevator")
    check("'Your squad is waiting in the hangar. Top deck'", said("waiting in the hangar. Top deck", state["t_up"]))
    h = heli()
    check("a helicopter is back on the helipad, rotor turning", not hidden(h) and dist2d(h.get_actor_location(), V(*HP, 0)) < 30
          and prop(director(), "bRotorOn"))


def s_hangar_open():
    check("the hangar door opens", prop(actor("Door_Hangar"), "bOpen"))
    lined("s_follow_to_hangar", "to the hangar")
    check("at the hangar you are free again", not in_line())
    tp(800, 900)


def s_hangar():
    if stage() < 12:
        return AGAIN
    check("in the hangar: the save says the hangar", map_progress()[2] == "squad", map_progress())
    state["t_hangar"] = game_time()


def s_kade_greet():
    if not (said("precious cargo") and busy_free()):
        return AGAIN
    check("answered: Kade - 'The General says you're precious cargo'", said("The General says you're precious cargo"))
    check("'Meet your squad'", "Meet your squad" in objective() and "(0 of 6)" in objective(), objective())
    shot("08_squad")


def meet_by_talking(i):
    name, role, line = SQUAD[i]
    steps = [(0.1, wait_until(busy_free, f"s_free_{name}"))]

    def go():
        l = actor(f"Squad_{name}").get_actor_location()
        tp(l.x, l.y - 150)
    go.__name__ = f"s_to_{name}"
    steps.append((0.1, go))
    steps += aim_and_use(f"Talk_{name}", None, None, 0.0, name, prompt=f"{name.upper()} - {role}")

    def heard():
        if not said(line):
            return AGAIN
        check(f"{name} introduces themself ({role})", i in [int(x) for x in prop(director(), "Met")])
    heard.__name__ = f"s_heard_{name}"
    steps.append((0.2, heard))
    return steps


def meet_by_walking(i):
    name, role, line = SQUAD[i]

    def go():
        if not busy_free():
            return AGAIN
        l = actor(f"Squad_{name}").get_actor_location()
        tp(l.x, l.y - 160)
    go.__name__ = f"s_walk_to_{name}"

    def heard():
        if not said(line):
            return AGAIN
        check(f"walking up to {name}: they introduce themself ({role})", True)
    heard.__name__ = f"s_heard_{name}"
    return [(0.1, go), (0.2, heard)]


def s_squad_ready():
    if stage() < 13:
        return AGAIN
    check("all six met", len(prop(director(), "Met")) == 6)
    check("Kade: 'That's everyone. The chopper's on the pad'", said("That's everyone"))
    check("the save says the flight deck", map_progress()[2] == "helicopter", map_progress())


def s_door_first():
    if float(prop(director(), "ShutterT")) <= 0.0:
        return AGAIN
    gone = [n for (n, _r, _l), m in zip(SQUAD, squad()) if prop(m, "bPace") or m.get_actor_location().y < 1000.0]
    check("the squad waits for Kade's order: the big door opens first", not gone and int(prop(director(), "SquadOff")) == 0, gone)


def s_following():
    if not prop(director(), "bSquadFollowing"):
        return AGAIN
    if int(prop(director(), "SquadOff")) < 6:   # (they set off one after the other)
        return AGAIN
    ahead = [n for (n, _r, _l), m in zip(SQUAD, squad()) if prop(m, "bPace")]
    check("the squad takes the lead: all six walk ahead of you, nobody behind", len(ahead) == 6 and
          not any(prop(m, "bFollowLeader") for m in squad()), ahead)
    check("the hangar door rolls up", float(prop(director(), "ShutterT")) > 0.0)
    check("'Follow your squad to the helicopter'", "Follow your squad" in objective(), objective())
    speed(1.0)
    state["walk"] = [(800, 900), (500, 900), (200, 820), (0, 560), (-200, 380), (-450, 240)]     # (they board when you are 10 m from the pad's middle)
    state["walk_i"] = 0
    state["walk_pos"] = (800.0, 900.0)
    state["squad_min"] = 99999.0
    state["watch_squad"] = True


def s_walk_squad():
    """Walks you (170 cm/s, your real pace) out of the hangar toward the helipad, the squad around you."""
    if float(prop(director(), "ShutterT")) < 0.7:
        return AGAIN
    pts, i = state["walk"], state["walk_i"]
    state.setdefault("t_walk0", game_time())
    if i >= len(pts):
        state["t_stop"] = game_time()
        return None
    x, y = state["walk_pos"]
    tx, ty = pts[i]
    d = math.hypot(tx - x, ty - y)
    stepl = 170.0 * 0.1
    n_ = max(d, 1.0)
    side = [((m.get_actor_location().x - x) * (tx - x) + (m.get_actor_location().y - y) * (ty - y)) / n_ for m in squad()]
    if game_time() - state["t_walk0"] > 5.0:
        state.setdefault("places", []).append((sum(1 for s in side if s > 110), sum(1 for s in side if abs(s) <= 110), sum(1 for s in side if s < -110)))
    if d <= stepl:
        state["walk_pos"] = (float(tx), float(ty))
        state["walk_i"] += 1
    else:
        state["walk_pos"] = (x + (tx - x) / d * stepl, y + (ty - y) / d * stepl)
    nx, ny = state["walk_pos"]
    state["walk_dir"] = (tx - x, ty - y)
    tp(nx, ny)
    face_yaw(math.degrees(math.atan2(ty - y, tx - x)))
    return AGAIN


def s_squad_stops():
    if game_time() - state["t_stop"] < 12.0 and (game_time() - state["t_stop"] < 4.0 or any(prop(m, "bMoving") and not prop(m, "bPaused") for m in squad())):
        return AGAIN
    p = ploc()
    ds = [round(dist2d(m.get_actor_location(), p)) for m in squad()]
    check("you stop: they wait for you", not any(prop(m, "bMoving") and not prop(m, "bPaused") for m in squad()), [prop(m, "bMoving") for m in squad()])
    check("...ahead of you at the helicopter, never on top of you", all(90 < d < 1000 for d in ds), ds)
    check("while you walked nobody stood in your way", state["squad_min"] > 55, round(state["squad_min"]))
    dx, dy = state["walk_dir"]
    n = math.hypot(dx, dy) or 1.0
    pl = state["places"]
    mean = [round(sum(x[i] for x in pl) / len(pl), 1) for i in range(3)]
    check("they walk ahead of you (on average, of six: ahead, beside you, behind)", mean[0] >= 4.5 and mean[2] < 0.6, mean)
    far = [round((a.get_actor_location() - m.get_actor_location()).length()) for m in squad() for a in slung(m)]
    check("...and their rifles came along on their backs", far and max(far) < 130 and rifles_on_backs(squad())[0],
          (max(far) if far else far, rifles_on_backs(squad())[1]))
    shot("09_squad_following")


def s_far_ahead():
    tp(-1300, -1500)
    face_yaw(-90.0)
    state["catch0"] = int(prop(director(), "CatchUps"))
    state["where0"] = [m.get_actor_location() for m in squad()]
    state["t_far"] = game_time()
    state["watch_squad"] = False


def s_caught_up():
    face_yaw(-90.0)
    if game_time() - state["t_far"] < 3.0:
        return AGAIN
    far = [round(dist2d(m.get_actor_location(), q)) for m, q in zip(squad(), state["where0"])]
    check("you go somewhere else, out of their sight: they wait where they are, nobody jumps to you",
          int(prop(director(), "CatchUps")) == state["catch0"] and max(far) < 60, far)


def s_to_pad():
    speed(FAST)
    tp(-1150, -480)
    face_yaw(90.0)


def s_board_squad():
    if stage() < 14:
        return AGAIN
    check("at the helicopter: 'Mount up!'", said("Mount up"))


def s_can_board():
    if not prop(director(), "bCanBoard"):
        return AGAIN
    if any(prop(m, "bMoving") for m in squad()):
        return AGAIN
    if game_time() - state.setdefault("t_sit", game_time()) < 2.5:   # (the last one is still sitting down)
        return AGAIN
    h = heli().get_actor_location()
    inside = [round(dist2d(m.get_actor_location(), h)) for m in squad()]
    check("all six climb in", all(d < 270 for d in inside), inside)
    sits = [on_bench(m) for m in squad()[1:]]
    check("...and sit on the bench, each in their own seat", all(prop(m, "SitStage") == 3 for m in squad()) and all(s < 25 for s in sits) and
          min(dist2d(a.get_actor_location(), b.get_actor_location()) for i, a in enumerate(squad()[1:]) for b in squad()[2 + i:]) > 55, sits)
    check("Kade, from his seat behind the door: 'In you get, doc'", said("In you get"))
    check("'Climb into the helicopter [E]'", "Climb into the helicopter" in objective(), objective())
    tp(-1215, 25)
    speed(1.0)
    shot("10_boarding")


def s_end_card():
    if not any("END OF MISSION 2" in b for b in state["bigtexts"]):
        return AGAIN
    check("you climb in and sit: 'END OF MISSION 2 - THE ASSIGNMENT'", "SEAT" in str(unreal.GrifinikSceneView.of(player()).get_stage()),
          unreal.GrifinikSceneView.of(player()).get_stage())
    check("'Welcome to the family, doc'", said("Welcome to the family"))
    p = map_progress()
    check("the save: Mission 2 complete (Continue shows 'To be continued')", p[1] == "offshore" and p[4], p)
    r = PL.get_pending_reveal(world())
    check("...and the map shows the flight to the next place first",
          r is not None and [str(x) for x in r[-2:]] == ["offshore", "city"], r)
    done, _flags = story_state()
    check("Mission 2 is in the save as completed", "offshore" in done, done)


def s_to_map():
    if level() != "L_MainMenu":
        return AGAIN
    if str(TL.get_menu_reveal(world())) != "offshore>city":
        return AGAIN
    check("after the end card the map opens: the flight from the platform to the next place", True)
    state["t_map"] = time.time()


def s_map_shot():
    if time.time() - state["t_map"] < 6.0:
        return AGAIN
    shot("11_map_flight")


def s_set_refused():
    PL.set_story_flag(world(), "phone_answered", False)
    PL.set_story_flag(world(), "phone_refused", True)
    check("(test) the save now says you refused the phone in Mission 1", "phone_refused" in story_state()[1],
          story_state())


# ---------------------------------------------------------------------------
# Run 2: you refused the phone (read from the save)
# ---------------------------------------------------------------------------

def s_run2_start():
    d = director()
    check("the save says you refused the phone: the director knows", prop(d, "bRefused") is True)
    eb = escort_b()
    check("refused: the soldier behind you keeps his rifle up", prop(eb, "AnimSet") == 1 and gun(eb).is_visible())
    speed(FAST)


def s_run2_landed():
    if not prop(director(), "bLanded") or frozen():
        return AGAIN
    tp(-1150, 25)
    state["t_out"] = game_time()


def s_run2_greet():
    if not said("didn't pick up the phone", state["t_out"]):
        return AGAIN
    check("refused: 'That's him. The one who didn't pick up the phone'", True)


def s_run2_rifle():
    if not said("never lowers his rifle"):
        return AGAIN
    check("refused: 'Walk. I'm right behind you - and so is my rifle'", said("so is my rifle"))
    up, low = barrel(escort_b()), barrel(escort_a())
    check("...the one behind you aims, the one in front holds his rifle low", up > -0.2 and low < -0.3, (up, low))


def s_run2_deck_done():
    check("refused: 'Eyes front. Keep walking'", said("Eyes front"))
    d = state.get("eb_d", [])
    check("the soldier with the rifle stays close behind you", bool(d) and sorted(d)[len(d) // 2] < 400,
          round(sorted(d)[len(d) // 2]) if d else None)
    state["eb_d"] = []
    state["t_lift"] = game_time() - 5.0
    if prop(director(), "bLiftWaiting"):   # (the ride may have started already: never pull the player back up)
        tp(*LIFT)


def s_run2_down():
    if stage() < 3:
        return AGAIN
    check("refused: 'Next time somebody calls you, you pick up'", said("Next time somebody calls you"))


def s_run2_hall():
    check("refused corridor line: 'Don't speak until he speaks to you'", said("Don't speak until he speaks"))


def s_run2_greet_done():
    if not prop(director(), "bGreetDone"):
        return AGAIN
    check("refused: the General - 'You didn't answer your phone. My men had to... improvise'",
          said("You didn't answer your phone"))
    shot("12_refused_hall")


# ---------------------------------------------------------------------------
# Runs 3-6: Debug Start (where Continue puts you)
# ---------------------------------------------------------------------------

def s_run3_start():
    p = ploc()
    check("Debug Start 1: the old pistol is gone already", 6 not in items() and not prop(director(), "bOldPistol"), items())
    check("Debug Start 1: you begin at the command hall's door", dist2d(p, V(-580, 0, 0)) < 150 and p.z < -500, p)
    check("...the helicopter is gone, the soldier stands aside", hidden(heli()) is True and
          dist2d(escort_a().get_actor_location(), V(-640, 300, 0)) < 60)


def s_run3_greet():
    if not prop(director(), "bGreetDone"):
        return AGAIN
    check("the General greets you there", said("Thank you, Sergeant") and map_progress()[2] == "villain_room",
          map_progress())


def s_run4_start():
    if stage() < 7:
        return AGAIN
    p = ploc()
    check("Debug Start 2: you begin in the corridor at the armory, its door open",
          dist2d(p, V(480, 60, 0)) < 200 and p.z < -500 and prop(actor("Door_Armory"), "bOpen"), p)
    check("...'Go into the armory', the save says the armory",
          "Go into the armory" in objective() and map_progress()[2] == "armory", (objective(), map_progress()))


def s_run5_start():
    p = ploc()
    check("Debug Start 3: you begin outside the hangar, its door open", dist2d(p, V(800, 520, 0)) < 200 and
          prop(actor("Door_Hangar"), "bOpen"), p)
    check("...with all your gear", all(i in items() for i, _k, _h in GEAR), items())
    check("...the helicopter waits on the helipad", not hidden(heli()) and
          dist2d(heli().get_actor_location(), V(*HP, 0)) < 30)
    tp(800, 900)


def s_run5_hangar():
    if stage() < 12:
        return AGAIN
    check("walking in: Kade greets you", True)


def s_run6_start():
    if stage() < 13:
        return AGAIN
    if int(prop(director(), "SquadOff")) < 6:   # (they set off one after the other)
        return AGAIN
    check("Debug Start 4: on the flight deck with your squad (all six ahead of you)",
          all(prop(m, "bPace") for m in squad()) and len(prop(director(), "Met")) == 6, [bool(prop(m, "bPace")) for m in squad()])
    check("...with all your gear, the hangar door open", all(i in items() for i, _k, _h in GEAR) and
          float(prop(director(), "ShutterT")) > 0.9)
    check("the save says the flight deck", map_progress()[2] == "helicopter", map_progress())
    speed(FAST)


def s_run6_to_pad():
    tp(-1150, -480)
    face_yaw(90.0)


def s_run6_board():
    if not prop(director(), "bCanBoard") or any(prop(m, "bMoving") for m in squad()):
        return AGAIN
    tp(-1215, 25)


def s_run6_end():
    if not any("END OF MISSION 2" in b for b in state["bigtexts"]):
        return AGAIN
    check("boarding ends the mission again", map_progress()[4], map_progress())


# ---------------------------------------------------------------------------
# Starting and stopping Play
# ---------------------------------------------------------------------------

def editor_director():
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == "OffshoreDirector":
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


def start_run(n, debug_start, phone=0):
    def fn():
        if LES.is_in_play_in_editor():
            return AGAIN
        d = editor_director()
        d.set_editor_property("DebugStart", debug_start)   # only for this test, the level is not saved
        d.set_editor_property("PhoneOverride", phone)
        state["editor_director"] = d
        state["run"] = n
        state["bigtexts"] = set()
        if not TL.start_play_in_new_window(WIDTH, HEIGHT):
            return AGAIN
    fn.__name__ = f"s_start_run{n}"
    return fn


def watch():
    """Every frame: subtitles, big texts, the General's distance and glow, the squad around you."""
    try:
        h = hud()
        s = str(prop(h, "SubtitleText"))
        last = [x for x in subtitles if x[0] == state["run"]]
        if s and (not last or last[-1][2] != s):
            subtitles.append((state["run"], game_time(), s))
        b = str(prop(h, "BigText"))
        if b:
            state["bigtexts"].add(b)
        o = objective()
        if o:
            state.setdefault("objectives", set()).add((state["run"], o))
    except Exception:
        pass
    if state.get("watch_villain"):
        try:
            state["villain_min"] = min(state["villain_min"], dist2d(villain().get_actor_location(), ploc()))
            if unreal.GrifinikStoryLibrary.is_hand_on_shoulder(body(villain())):
                state["hand_s"] = game_time() - state.setdefault("hand_0", game_time())
                wrist, knuckle = (body(villain()).get_socket_location(b) for b in ("hand_r", "middle_01_r"))
                his = (wrist + knuckle) * 0.5
                state["hand_far"].append(min(((his.x - p.x, his.y - p.y, his.z - p.z) for c in player().get_components_by_class(unreal.SkeletalMeshComponent)
                                              for p in (c.get_socket_location(b) for b in ("upperarm_l", "upperarm_r") if c.does_socket_exist(b))),
                                             key=lambda v: math.hypot(*v)))
            left, right = (body(villain()).get_world_transform().inverse_transform_location(body(villain()).get_socket_location(b)) for b in ("hand_l", "hand_r"))
            if left.y < -12.0 and right.y < -12.0:             # (the mesh looks along +Y)
                state["back_s"] = state.get("back_s", 0.0) + min(0.2, max(0.0, game_time() - state.get("back_t", game_time())))
            state["back_t"] = game_time()
            g = light(director(), "VillainGlow")
            state["glow_max"] = max(state["glow_max"], float(g.get_editor_property("intensity")))
        except Exception:
            state["watch_err"] = traceback.format_exc().splitlines()[-1]
    if state.get("watch_squad") and game_time() - state.get("t_walk0", game_time() + 99.0) > 2.5:
        # (not the first moments: the robot was put down at the start of the walk, maybe next to one of them)
        try:
            p = ploc()
            state["squad_min"] = min([state["squad_min"]] + [dist2d(m.get_actor_location(), p) for m in squad()])
        except Exception:
            state["watch_err"] = traceback.format_exc().splitlines()[-1]


IN_HALL = (lambda: bool(prop(director(), "bInHall")))

RUN1 = [
    (0.5, s_ready), (1.0, s_start_checks), (0.1, s_guards_out), (0.2, s_landed), (1.0, s_climb_out), (0.1, s_greeted), (0.1, s_greet_line), (0.0, s_house_rules),
    (0.1, s_escort_moving), (0.1, s_fall_behind), (1.5, s_escort_waits), (0.1, s_cant_wander),
    (0.1, follow_until("s_follow_deck", lambda: stage() >= 2)), (0.5, s_deck_done),
    (0.2, s_ride_down), (0.2, s_down),
    (0.1, follow_until("s_follow_corridor", IN_HALL, zf=DZ + 100)), (0.5, s_hall), (0.3, s_dark_again), (0.1, s_greet_done),
    (0.2, s_walk_up), (0.1, s_talk_started),
    (0.1, s_round(1, 1)), (0.1, s_round(2, 2)), (0.1, s_round(3, 0)), (0.1, s_timer_picked), (0.2, s_talk_done),
    (0.1, follow_until("s_follow_to_armory", lambda: stage() >= 7, zf=DZ + 100)), (0.3, s_at_armory),
    (0.1, s_armory_in), (0.1, s_armory_greet), (0.1, s_qm_greet), (0.3, s_try_leave), (0.1, s_qm_stop),
    *take_gear(), (0.2, s_gear_done), (0.1, s_qm_done), (0.2, s_flashlight), (0.2, s_nofire_here),
    (0.2, s_to_range), (0.3, s_range_aim), (0.4, s_range_fire), (0.5, s_range_switch), (0.4, s_range_pistol),
    (0.2, s_target_up),
    (0.2, s_leave_armory), (0.1, s_left_armory),
    (0.1, follow_until("s_follow_to_lift", lambda: stage() >= 9, zf=DZ + 100)), (0.3, s_ride_up), (0.2, s_up),
    (0.1, follow_until("s_follow_to_hangar", lambda: stage() >= 11)), (0.3, s_hangar_open), (0.1, s_hangar),
    (0.1, s_kade_greet),
    *meet_by_talking(0), *meet_by_talking(1), *meet_by_talking(2),
    *meet_by_walking(3), *meet_by_walking(4), *meet_by_walking(5),
    (0.2, s_squad_ready), (0.05, s_door_first), (0.2, s_following), (0.1, s_walk_squad), (0.1, s_squad_stops),
    (0.2, s_far_ahead), (0.3, s_caught_up), (0.5, s_to_pad), (0.1, s_board_squad), (0.2, s_can_board),
    *aim_and_use("Talk_HeliDoor", None, None, 0.0, "the helicopter door", prompt="Climb into the helicopter"),
    (0.2, s_end_card), (0.2, s_to_map), (0.2, s_map_shot), (0.2, s_set_refused),
]
RUN2 = [
    (0.5, s_end_pie), (0.5, start_run(2, 0)), (0.5, s_ready), (1.0, s_run2_start), (0.2, s_run2_landed),
    (0.1, s_run2_greet), (0.0, s_house_rules), (0.1, s_escort_moving), (0.1, s_run2_rifle),
    (0.1, follow_until("s_follow_deck", lambda: stage() >= 2, back=180)), (0.3, s_run2_deck_done), (0.2, s_run2_down),
    (0.1, follow_until("s_follow_corridor", IN_HALL, zf=DZ + 100)), (0.3, s_run2_hall), (0.1, s_run2_greet_done),
]
RUN3 = [(0.5, s_end_pie), (0.5, start_run(3, 1)), (0.5, s_ready), (2.5, s_run3_start), (0.1, s_run3_greet)]
RUN4 = [(0.5, s_end_pie), (0.5, start_run(4, 2)), (0.5, s_ready), (1.0, s_run4_start)]
RUN5 = [(0.5, s_end_pie), (0.5, start_run(5, 3)), (0.5, s_ready), (2.5, s_run5_start), (0.2, s_run5_hangar)]
RUN6 = [
    (0.5, s_end_pie), (0.5, start_run(6, 4)), (0.5, s_ready), (1.0, s_run6_start), (1.0, s_run6_to_pad),
    (0.2, s_run6_board),
    *aim_and_use("Talk_HeliDoor", None, None, 0.0, "the helicopter door", prompt="Climb into the helicopter"),
    (0.2, s_run6_end), (0.2, s_to_map),
]
STEPS = RUN1 + RUN2 + RUN3 + RUN4 + RUN5 + RUN6

ctx = {"phase": "load", "t": 0.0, "i": 0, "handle": None, "started": time.time(), "step_started": None, "again": False}


def finish():
    ctx["phase"] = "done"
    watchman.report(check)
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
            d.set_editor_property("PhoneOverride", 0)
    except Exception:
        pass
    if state.get("watch_err"):
        check("the per-frame watcher ran without errors", False, state["watch_err"])
    for p in state["shots"]:
        check(f"screenshot saved: {os.path.basename(p)}", os.path.exists(p), p)
    passed = sum(1 for r in results if r[0] == "PASS")
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(f"PASSED {passed} / {len(results)}\n\n")
        for r in results:
            f.write(f"{r[0]}  {r[1]}  {r[2]}\n")
        f.write("\nSUBTITLES (run, game time)\n")
        for run, t, s in subtitles:
            f.write(f"{run} {t:7.1f}  {s}\n")
    unreal.log(f"[OffshoreTest] finished: {passed}/{len(results)} passed")
    restore_progress()
    if ctx["handle"] is not None:
        unreal.unregister_slate_post_tick_callback(ctx["handle"])
    unreal.SystemLibrary.quit_editor()


def tick(dt):
    if ctx["phase"] == "done":
        return
    try:
        now = time.time()
        if now - ctx["started"] > TIMEOUT:
            check("test finished in time", False, f"stuck at step {ctx['i']} "
                                                  f"({STEPS[ctx['i']][1].__name__ if ctx['i'] < len(STEPS) else ''})")
            finish()
            return
        if ctx["phase"] == "load":
            ctx["phase"] = "loading"
            LES.load_level(MAP)
            d = editor_director()
            if d:
                d.set_editor_property("DebugStart", 0)
                d.set_editor_property("PhoneOverride", 0)
                state["editor_director"] = d
            ctx["phase"], ctx["t"] = "start_pie", now
        elif ctx["phase"] == "start_pie":
            if TL.start_play_in_new_window(WIDTH, HEIGHT):
                ctx["phase"], ctx["t"] = "wait_pie", now
            elif now - ctx["t"] > 30:
                check("PIE started", False, "Play-In-Editor did not start")
                finish()
        elif ctx["phase"] == "wait_pie":
            if LES.is_in_play_in_editor() and world() is not None and player() is not None:
                ctx["phase"], ctx["t"] = "steps", now
            elif now - ctx["t"] > 60:
                check("PIE started", False, "Play-In-Editor did not start")
                finish()
        elif ctx["phase"] == "steps":
            if world() is not None and LES.is_in_play_in_editor():
                watch()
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
                    finish()
    except Exception:
        check("test harness", False, traceback.format_exc())
        finish()


def put_progress_aside():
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
    try:
        if os.path.exists(PROGRESS_ASIDE):
            os.replace(PROGRESS_ASIDE, PROGRESS)
        elif os.path.exists(PROGRESS_NONE):
            if os.path.exists(PROGRESS):
                os.remove(PROGRESS)
            os.remove(PROGRESS_NONE)
    except Exception:
        unreal.log_warning("[OffshoreTest] could not restore Progress.sav: " + traceback.format_exc().splitlines()[-1])


put_progress_aside()
ctx["handle"] = unreal.register_slate_post_tick_callback(tick)
