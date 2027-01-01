"""Short play test of the part of Mission 1 where you sneak after Grifinik and the girl, up to the end of SCP-682's chase.

A robot player that does what a player must not get away with: it sprints after them the whole way, down the middle and
along both walls, steps out of hiding spots right in front of them, and turns up at SCP-682's corridor early, late and
from the far end. It checks that you never get past Grifinik, that the scene at the glass always starts in time, and
that you can outrun SCP-682 (but not outwalk it).

The walk is started directly (StartLeading), so the test only takes a few minutes. Writes Saved/test_spying_report.txt.

Run:  .\\Scripts\\run_build.ps1 test_spying -TimeoutSec 900      (one part only: -Phase walk, hide, glass or chase)
"""

import math
import os
import sys
import time
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import watchman  # noqa: E402    (he looks at everybody while this test runs)

REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "test_spying_report.txt")
MAP = "/Game/Breakout/Maps/L_Breakout"
TIMEOUT = 700          # seconds (real time) for the whole test
STEP_TIMEOUT = 170     # ...and for one step
SPRINT, FEAR_SPRINT, WALK = 600.0, 720.0, 250.0
TOO_CLOSE = 700.0      # patch_blueprints.py
PHASE = os.environ.get("BREAKOUT_PHASE", "all")   # all, walk (sprinting after them), hide, glass or chase
KEEP_EDITOR_OPEN = True   # run_build.ps1 does not quit; we do when the test is done

LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
GS = unreal.GameplayStatics
AGAIN = "again"
results, lines = [], []
st = {}


def check(name, ok, detail=""):
    results.append(("PASS" if ok else "FAIL", name, str(detail)))
    (unreal.log if ok else unreal.log_warning)(f"[SpyTest] {'PASS' if ok else 'FAIL'} {name} {detail}")


def world():
    return UES.get_game_world()


def actor(label):
    a = st.setdefault("actors", {}).get(label)
    if a is None:
        for x in GS.get_all_actors_of_class(world(), unreal.Actor):
            st["actors"][x.get_actor_label()] = x
        a = st["actors"].get(label)
    return a


def prop(o, n):
    return o.get_editor_property(n)


def put(o, **values):
    """Sets variables of the running game (they are private to their Blueprint, so not with set_editor_property)."""
    for n, v in values.items():
        text = "(X={x},Y={y},Z={z})".format(**v) if isinstance(v, dict) else str(v)
        if not unreal.GrifinikTestLibrary.set_variable(o, n, text):
            raise RuntimeError(f"{o.get_name()}.{n} can't be set to {text}")
    for n, v in values.items():
        if isinstance(v, dict):
            continue
        got = prop(o, n)
        if (abs(got - v) > 0.01) if isinstance(v, (int, float)) and not isinstance(v, bool) else got != v:
            raise RuntimeError(f"{o.get_name()}.{n} is {got}, not {v}")


def player():
    return GS.get_player_pawn(world(), 0)


def director():
    return actor("StoryDirector")


def grif():
    return actor("Grifinik")


def girl():
    return actor("Girl_SubjectG")


def now():
    return GS.get_time_seconds(world())


def speed(x):
    GS.set_global_time_dilation(world(), x)


def d2(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


def cx(c):
    return 2900.0 + 400.0 * c


def cy(r):
    return 4000.0 - 400.0 * r


def tp(x, y):
    player().set_actor_location(unreal.Vector(x, y, 100.0), False, True)


def free():
    p = player()
    return not prop(p, "bFrozen") and not prop(p, "bRunning")


def said(text):
    return any(text.lower() in s.lower() for s in lines)


# ---- the route
def route():
    if not st.get("route"):
        st["route"] = [(v.x, v.y) for v in prop(grif(), "Waypoints")]
    return st["route"]


def progress(loc):
    """How far along the route the point nearest to loc is (cm), and how far beside the route loc is."""
    best, walked, at = 1e18, 0.0, 0.0
    for (ax, ay), (bx, by) in zip(route(), route()[1:]):
        vx, vy = bx - ax, by - ay
        l2 = vx * vx + vy * vy
        k = 0.0 if l2 == 0 else max(0.0, min(1.0, ((loc.x - ax) * vx + (loc.y - ay) * vy) / l2))
        d = math.dist((loc.x, loc.y), (ax + vx * k, ay + vy * k))
        if d < best:
            best, at = d, walked + math.sqrt(l2) * k
        walked += math.sqrt(l2)
    return at, best


def point(at, side=0.0):
    """The point `at` cm along the route, `side` cm to the right of it, and the index of the next waypoint."""
    for i, ((ax, ay), (bx, by)) in enumerate(zip(route(), route()[1:])):
        seg = math.dist((ax, ay), (bx, by))
        if at <= seg or i == len(route()) - 2:
            k = min(at, seg) / seg
            ux, uy = (bx - ax) / seg, (by - ay) / seg
            return ax + (bx - ax) * k - uy * side, ay + (by - ay) * k + ux * side, i + 1
        at -= seg


def put_leaders(at):
    x, y, i = point(at)
    for a, side in ((grif(), 0.0), (girl(), -70.0)):
        px, py, _ = point(at, side)
        a.set_actor_location(unreal.Vector(px, py, a.get_actor_location().z), False, True)
    g = grif()
    put(g, WpIndex=i)
    put(g, bMoving=True)
    l = g.get_actor_location()
    put(girl(), LastLeaderLoc={"x": l.x, "y": l.y, "z": l.z})
    for a in (g, girl()):
        put(a, HoldUntil=0.0)


def follow_again(leaders, me):
    """Back to the walk (after a scene was taken over): they are `leaders` cm along the route, you at (x, y)."""
    d, p = director(), player()
    put(d, SpyStage=0)
    put(d, bHiding=False)
    put(d, bSpyHinted=False)
    put(p, bRunning=False)
    for f, a in (("Cinematic", False), ("PlayerCower", False), ("PlayerFreeze", False)):
        d.call_method(f, (a,))
    for a in (grif(), girl()):
        put(a, MoveSpeed=115.0)
        put(a, bHeldBack=False)
    put(d, bHeldBack=False)
    put(d, HiddenSince=now())
    put_leaders(leaders)
    tp(*me)
    put(d, NextOverwhelm=0.0)
    put(d, bFollowing=True)


# ---- every frame
def walk_to(x, y, pace=SPRINT):
    """One frame of walking there with the game's own movement (it slides along walls and crates like a player)."""
    p = player()
    loc = p.get_actor_location()
    n = math.hypot(x - loc.x, y - loc.y) or 1.0
    p.character_movement.set_editor_property("max_walk_speed", pace)
    p.add_movement_input(unreal.Vector((x - loc.x) / n, (y - loc.y) / n, 0.0), 1.0, True)
    return n


def robot(dt):
    """Sprints on along the route whenever it can move, the way a player would (walls and crates stop it)."""
    p = player()
    if not st.get("robot") or not free() or dt <= 0:
        return
    loc = p.get_actor_location()
    door = actor("Door_WingC")    # (it shuts behind them; a player opens it with E)
    if not prop(door, "bOpen") and d2(loc, door.get_actor_location()) < 200:
        door.call_method("OpenDoor")
    out = st.get("out")
    if out:                       # first out of the hiding spot, the way fear carried it in
        if walk_to(out[0].x, out[0].y) < 60 or now() > st["out_by"]:
            out.pop(0)
            st["out_by"] = now() + 1.5
        return
    at, _off = progress(loc)
    side = st.get("dodge", 0.0) if now() < st.get("around", 0.0) else st["side"]
    tx, ty, _i = point(at + 160.0, side)
    walk_to(tx, ty)
    t0, l0 = st.get("mark", (0.0, loc))
    if now() - t0 > 0.6:
        if d2(loc, l0) < 60 and now() - t0 < 1.0:      # something in the way: back to the middle for a moment, or past it
            st["around"] = now() + 1.2
            ways = (0.0, 150.0, -150.0)
            st["dodge"] = ways[(ways.index(st.get("dodge", -150.0)) + 1) % 3]
            hit = unreal.SystemLibrary.sphere_trace_single(world(), loc, unreal.Vector(tx, ty, loc.z), 30.0, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                           False, [p], unreal.DrawDebugTrace.NONE, True)
            what = hit.to_tuple()[9] if hit else None
            unreal.log(f"[SpyTest] .. in the way at {loc.x:.0f} {loc.y:.0f}: {what.get_actor_label() if what else '?'}")
        st["mark"] = (now(), loc)


def watch(dt):
    """Remembers how close you come to them, whether you are ever in front of them, and where fear carries you."""
    d, p = director(), player()
    if not prop(d, "bFollowing"):
        return
    loc = p.get_actor_location()
    gap = min(d2(loc, grif().get_actor_location()), d2(loc, girl().get_actor_location()))
    lead = progress(loc)[0] - progress(grif().get_actor_location())[0]
    w = st["w"]
    if free():
        w["min_free"] = min(w["min_free"], gap)
        w["max_lead"] = max(w["max_lead"], lead)
    elif prop(p, "bRunning"):
        w["min_run"] = min(w["min_run"], gap)
        w["max_lead_run"] = max(w["max_lead_run"], lead)
    n = prop(d, "Overwhelms")
    if n != w["n"]:
        w["n"] = n
        w["at"].append(round(gap))
        if not prop(d, "bHasBest"):
            w["stay"].append((round(loc.x), round(loc.y), round(gap)))
    r = prop(d, "Releases")
    if r != w["r"]:   # the next time along another wall
        w["r"] = r
        if prop(d, "bHasBest"):
            i = prop(d, "BestIndex")
            st["out"], st["out_by"] = [prop(d, n)[i] for n in ("HideRunC", "HideRunB", "HideRunA")], now() + 1.5
        st["side"] = {0.0: 125.0, 125.0: -125.0, -125.0: 0.0}[st["side"]]


def fresh_watch():
    d = director()
    st["w"] = {"min_free": 1e9, "min_run": 1e9, "max_lead": -1e9, "max_lead_run": -1e9, "n": prop(d, "Overwhelms"),
               "r": prop(d, "Releases"), "at": [], "stay": []}


# ---- steps
def s_start():
    d = director()
    if prop(d, "bInRoom") is not True:
        return AGAIN
    put(d, bInRoom=False)
    d.call_method("StartLeading")
    st["side"] = 0.0
    put_leaders(1800.0)      # (in the game you are still on the floor while they leave)
    tp(2580, 0)
    fresh_watch()
    st["watch"] = True
    st["robot"] = PHASE in ("all", "walk")      # (the other parts put it where they need it)
    speed(8.0)


def s_sprint_whole_way():
    """The robot sprints after them from the Wing C door to SCP-682's corridor."""
    d = director()
    if prop(d, "bFollowing"):
        return AGAIN
    speed(1.0)
    w = st["w"]
    st["robot"] = False
    check("sprinting after them the whole way: fear stops you again and again, from about 7 m away",
          len(w["at"]) >= 12 and min(w["at"]) > 480, f"{len(w['at'])} times, at {min(w['at'])}-{max(w['at'])} cm")
    check("...you are never in front of Grifinik, not even while you run into cover",
          w["max_lead"] < -150 and w["max_lead_run"] < -150, f"at most {w['max_lead']:.0f} free, {w['max_lead_run']:.0f} running")
    check("...and never come close to one of them", w["min_free"] > 480 and w["min_run"] > 300,
          f"{w['min_free']:.0f} free, {w['min_run']:.0f} running")
    check("...there was always a hiding spot behind you (you never had to crouch in the open)", len(w["stay"]) <= 1, w["stay"][:5])
    p, s = player().get_actor_location(), actor("SpySpot").get_actor_location()
    st["taken_at"] = p.x
    check("SCP-682's corridor: the scene takes over before you can pass the crate", prop(player(), "bFrozen") and p.x < s.x + 60,
          (round(p.x), round(p.y)))
    check("...black bars, no objective any more", prop(d, "bCinematic") is True)


def s_taken(name):
    """Waits until the takeover is over (you crouch behind the crate) and checks it, then stops the scene there."""
    def fn():
        d, p = director(), player()
        if prop(d, "SpyStage") != 1:
            return AGAIN
        loc, s = p.get_actor_location(), actor("SpySpot").get_actor_location()
        g, h = girl().get_actor_location(), grif().get_actor_location()
        check(f"{name}: you crouch behind the crate, held there", d2(loc, s) < 40 and prop(p, "bFrozen") is True and
              abs(prop(p, "LieTarget") + 60) < 1 and not prop(p, "bRunning"), (round(loc.x), round(loc.y)))
        check(f"{name}: Grifinik and the girl are at the glass or walk there in front of you", min(g.x, h.x) > s.x + 600,
              (round(g.x), round(h.x)))
        put(d, SpyStage=9)   # (test) the scene itself waits
    fn.__name__ = "s_taken " + name
    return fn


def s_nooks():
    """Hidden in front of them: the robot stands in a hiding spot ahead and steps out when they are close."""
    k = st.setdefault("nook_i", 0)
    d, p = director(), player()
    spots = [s for s in prop(d, "HideSpots") if "Nook" in s.get_actor_label() and 2500 < progress(s.get_actor_location())[0] < 26000]
    use = spots[2::max(1, len(spots) // 5)][:5]
    w = st["w"]
    if "nook" not in st:
        if k >= len(use):
            speed(1.0)
            check("stepping out of 5 hiding spots right in front of them: fear pulls you back in and they pass you",
                  len(st["nook_ok"]) == 5 and all(st["nook_ok"]), st["nook_ok"])
            check("...a free step in front of them never takes you anywhere", max(st["nook_far"]) < 260, st["nook_far"])
            return None
        s = use[k].get_actor_location()
        at, _ = progress(s)
        follow_again(at - (900 if k % 2 else 600), (s.x, s.y))
        st["nook"] = (s, at, now())
        st["nook_n"], st["nook_r"] = prop(d, "Overwhelms"), prop(d, "Releases")
        st.setdefault("nook_ok", [])
        st.setdefault("nook_far", []).append(0.0)
        speed(3.0)
        return AGAIN
    s, at, t0 = st["nook"]
    gap = at - progress(grif().get_actor_location())[0]
    if prop(d, "Overwhelms") == st["nook_n"]:
        if gap < 480 and free():   # out, and on along the route as fast as you can
            loc = p.get_actor_location()
            tx, ty, _i = point(progress(loc)[0] + 200.0)
            walk_to(tx, ty)
            st["nook_far"][-1] = max(st["nook_far"][-1], round(d2(p.get_actor_location(), s)))
        return AGAIN if now() - t0 < 60 else fail_nook()
    if prop(d, "Releases") == st["nook_r"]:
        return AGAIN if now() - t0 < 100 else fail_nook()
    st["nook_ok"].append(progress(p.get_actor_location())[0] < progress(grif().get_actor_location())[0] - 900)
    del st["nook"]
    st["nook_i"] = k + 1
    return AGAIN


def fail_nook():
    st["nook_ok"].append(False)
    del st["nook"]
    st["nook_i"] += 1
    return AGAIN


def last(x):
    """How far along the route x (on the last leg, SCP-682's corridor) is."""
    return progress(unreal.Vector(x, -3965, 0))[0]


def s_setup_past():
    """They are just round the corner, you sprint after them along the wall."""
    follow_again(last(9700.0), (8900.0, -3700.0))
    fresh_watch()
    st["side"], st["robot"] = 125.0, True
    speed(3.0)


def s_past():
    if prop(director(), "bFollowing"):
        return AGAIN
    st["robot"] = False
    w = st["w"]
    check("sprinting past them in SCP-682's corridor does not work either", w["max_lead"] < -150 and w["max_lead_run"] < -150 and
          w["min_free"] > 480, f"lead {w['max_lead']:.0f}/{w['max_lead_run']:.0f}, {w['min_free']:.0f} cm")


def s_setup_late():
    """They stand at the glass already; you come round the corner much later, on foot."""
    follow_again(last(13050.0) - 5.0, (8900.0, -2900.0))
    speed(3.0)
    st["t_late"] = now()


def s_late_waits():
    d = director()
    if now() - st["t_late"] < 8.0:
        return AGAIN
    check("late: they stand at the glass and the scene waits for you", prop(d, "bFollowing") is True and not prop(grif(), "bMoving") and
          prop(d, "SpyStage") == 0 and free())
    st["robot"], st["side"] = True, 0.0


def s_late():
    d = director()
    if prop(d, "bFollowing"):
        return AGAIN
    st["robot"] = False
    p = player().get_actor_location()
    check("late: it starts at the corner, long before you are near them", p.x < 9400 and d2(p, grif().get_actor_location()) > 3000,
          (round(p.x), round(p.y)))


def s_setup_far_end():
    """You turn up at the far end of the corridor (from the maze side, or through a hole in the plan): in front of them."""
    st["fades"] = prop(director(), "Fades")
    follow_again(last(9300.0), (11800.0, -4000.0))


def s_far_end():
    if prop(director(), "bFollowing"):
        return AGAIN
    check("from the far end: the screen goes dark for the change (no run through them)",
          prop(director(), "Fades") > st["fades"] and not prop(player(), "bRunning"))


def s_scene():
    """The last time the scene goes on: the glass breaks, the chase begins."""
    follow_again(last(11200.0), (9900.0, -4000.0))
    lines.clear()
    speed(6.0)


def s_scene_glass():
    if not said("stand at the glass wall"):
        return AGAIN
    h = grif().get_actor_location()
    gl = actor("ChamberGlass_682").get_actor_location()
    check("the scene's first picture waits until both stand at the glass", not prop(grif(), "bMoving") and d2(h, gl) < 450 and
          d2(girl().get_actor_location(), h) < 130, (round(d2(h, gl)), round(d2(girl().get_actor_location(), h))))


# the way through the cells (test_breakout.py CELL_RUN), then the lobby
WAY = [(19, 22), (19, 23), (18, 23), (18, 21), (17, 21), (17, 23), (16, 23), (16, 21), (15, 21), (15, 23), (14, 23), (14, 24),
       (13, 24), (13, 23), (10, 23), (10, 21.4)]


def s_chase_starts():
    p = player()
    if prop(p, "bFrozen"):
        return AGAIN
    speed(1.0)
    cm = p.character_movement
    check("the chase: you can sprint faster than usual, with fresh breath for a bit longer than the way", prop(p, "bFearLegs") is True and
          abs(prop(p, "Sprint Speed") - FEAR_SPRINT) < 1 and prop(p, "Sprint Meter") > prop(p, "Sprint Time") - 0.6 > 9.5,
          (prop(p, "Sprint Speed"), prop(p, "Sprint Meter"), prop(p, "Sprint Time")))
    st["walk_speed"] = prop(p, "Walk Speed")
    fresh_chase()
    st["way_end"] = len(WAY) - 1


def legs(on):
    """Lets go of the sprint key, or holds it down."""
    p = player()
    unreal.GrifinikTestLibrary.set_variable(p, "Wants to Sprint", str(on))
    if not prop(p, "Recovering"):
        # (without the notification: it would build the actor again and set its variables back)
        p.character_movement.set_editor_property("max_walk_speed", prop(p, "Sprint Speed") if on else prop(p, "Walk Speed"),
                                                 unreal.PropertyAccessChangeNotifyMode.NEVER)


def runner(sprint, stops, clumsy=0.0):
    """Runs through the cells like a player, on its own legs (so it gets out of breath): corner to corner; `stops` = how
    long it stands still at every fourth corner (s); `clumsy` = what it loses at every single corner (s)."""
    def fn():
        p, m = player(), actor("SCP-682")
        t = now()
        if st["chase_t"] is None:
            st["chase_t"] = t
            if stops:
                st["stand"] = t + 2.0            # (and you need a moment to turn round before you run at all)
            return AGAIN
        dt, st["chase_t"] = t - st["chase_t"], t
        if prop(p, "bFearLegs"):
            st["breath"] = prop(p, "Sprint Meter") / prop(p, "Sprint Time")
            st["ran"] = st.get("ran", 0.0) + dt
            if prop(p, "Recovering") and "empty" not in st:
                st["empty"] = (round(st["ran"], 1), st["way"])
        if prop(m, "bChasing"):
            if not st["chased"]:
                st["chased"], st["snaps0"] = True, prop(m, "Snaps")
            st["gaps"].append(d2(m.get_actor_location(), p.get_actor_location()))
            if st["gaps"][-1] <= min(st["gaps"]):
                a, b = p.get_actor_location(), m.get_actor_location()
                st["near_at"] = f"corner {st['way']}, you {a.x:.0f} {a.y:.0f}, it {b.x:.0f} {b.y:.0f}"
            if 2 <= st["way"] <= 9:      # (in the zigzag of the cells: how far it stays behind you, along the row of cells)
                st["behind"] = min(st["behind"], m.get_actor_location().x - p.get_actor_location().x)
            st["snaps"] = prop(m, "Snaps") - st["snaps0"]
        if said("slams you to the floor") or st.get("ran", 0.0) > 30.0:
            return None
        if st["way"] >= st.get("way_end", len(WAY)) or prop(director(), "bCinematic"):
            return None
        if t < st.get("stand", 0.0):
            return AGAIN
        if st["way"] == 0 and p.get_actor_location().x > cx(19) + 90:   # (first along the corridor to the corner)
            corner = (19, 20)
        else:
            corner = None
        legs(sprint)
        c, r = corner or WAY[st["way"]]
        loc = p.get_actor_location()
        dx, dy = cx(c) - loc.x, cy(r) - loc.y
        n = math.hypot(dx, dy)
        if n <= 60 and not corner:
            st["way"] += 1
            if stops and st["way"] % 4 == 0:
                st["stand"] = t + stops      # a mistake: stuck at the door for a moment
            elif clumsy:
                st["stand"] = t + clumsy     # (a person overshoots the door a little and has to turn back)
        GS.get_player_controller(world(), 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=-5.0, yaw=math.degrees(math.atan2(dy, dx))))
        p.add_movement_input(unreal.Vector(dx / max(n, 1.0), dy / max(n, 1.0), 0.0), 1.0)
        return AGAIN
    fn.__name__ = f"s_run_{'sprint' if sprint else 'walk'}_{stops or clumsy}"
    return fn


def s_caught_walking():
    check("walking away from it is not enough: it catches you", said("slams you to the floor"), f"closest {min(st['gaps']):.0f} cm")
    p = player()
    check("caught: your legs are normal again until it comes back", prop(p, "bFearLegs") is False and
          abs(prop(p, "Sprint Speed") - SPRINT) < 1, prop(p, "Sprint Speed"))
    lines.clear()   # (you wake up in the corridor; a few steps on it comes again)
    t = actor("Trigger_Beat3").get_actor_location()
    tp(t.x, t.y)
    fresh_chase()
    st["way_end"] = len(WAY)


def tale():
    """What the chase was like."""
    g = sorted(st["gaps"])
    return (f"{st['ran']:.1f} s on the way, breath left {100 * st['breath']:.0f} %, out of breath {st.get('empty', 'never')}, 682: closest {g[0]:.0f} ({st.get('near_at')}), "
            f"half of the time under {g[len(g) // 2]:.0f}, farthest {g[-1]:.0f} cm, snapped {st['snaps']} times; way {st['way']}, {len(g)} frames")


def fresh_chase():
    legs(False)
    for k in ("empty", "ran", "stand"):
        st.pop(k, None)
    st["way"], st["chase_t"], st["gaps"], st["chased"], st["behind"], st["snaps"] = 0, None, [], False, 9999.0, 0


def s_ran_from_the_first():
    g = sorted(st["gaps"])
    check("the first chase, a clean run: it does not get you", not said("slams you to the floor") and st["way"] >= len(WAY) - 1, tale())
    st["clean"] = st["breath"]
    check("...at the lobby you are nearly out of breath (a little is left)", 0.02 < st["breath"] < 0.16 and "empty" not in st, f"{100 * st['breath']:.0f} %")
    check("...and it is right behind you the whole way (its jaws are 2 m before its middle), and snaps at you", 380 < g[len(g) // 2] < 760 and
          st["snaps"] >= 2, tale())
    once_more()


def once_more():
    """Everything back to the start of the chase."""
    actor("SCP-682").call_method("ReturnHome")
    actor("Trigger_Beat3").call_method("Rearm")
    lines.clear()
    t = actor("Trigger_Beat3").get_actor_location()
    tp(t.x, t.y)
    fresh_chase()


def s_second_chase():
    if not prop(actor("SCP-682"), "bChasing"):
        return AGAIN
    p = player()
    check("the second chase: fast again", prop(p, "bFearLegs") is True and abs(prop(p, "Sprint Speed") - FEAR_SPRINT) < 1)


def s_clumsy():      # (this run ends at the last corner too, so the chase can start again)
    legs(False)
    check("a clumsy run (half a second lost at every corner): you still get away", not said("slams you to the floor") and
          st["way"] >= len(WAY) - 1, tale())
    check("...because it stays behind you: it never bursts into the cell you have to go through next", 150 < st["behind"] < 9999,
          f"at least {st['behind']:.0f} cm behind you along the cells")
    once_more()


def s_got_away():
    if not prop(director(), "bCinematic") and not said("slams you to the floor"):
        return AGAIN
    g = st["gaps"]
    legs(False)
    check("a worse run (2 s until you run at all, three stops of a second): less breath left than on the clean run, and you still get away", not said("slams you to the floor") and
          len(g) > 20 and min(g) > 150 and st["breath"] < st["clean"], tale())
    p = player()
    check("in the staff lobby your legs are normal again", prop(p, "bFearLegs") is False and
          abs(prop(p, "Sprint Speed") - SPRINT) < 1, prop(p, "Sprint Speed"))


STEPS = [(1.0, s_start)]
if PHASE in ("all", "walk"):
    STEPS += [(0.1, s_sprint_whole_way), (0.0, s_taken("sprinting after them"))]
if PHASE in ("all", "rest", "hide"):
    STEPS += [(0.2, s_nooks), (0.2, s_setup_past), (0.0, s_past), (0.0, s_taken("sprinting past"))]
if PHASE in ("all", "rest", "glass"):
    STEPS += [(0.2, s_setup_late), (0.1, s_late_waits), (0.0, s_late), (0.0, s_taken("late")),
              (0.2, s_setup_far_end), (0.0, s_far_end), (0.0, s_taken("from the far end"))]
if PHASE in ("all", "rest", "glass", "chase"):
    STEPS += [(0.2, s_scene), (0.0, s_scene_glass), (0.0, s_chase_starts), (0.0, runner(True, 0.0)), (0.0, s_ran_from_the_first),
              (0.2, s_second_chase), (0.0, runner(True, 0.0, 0.5)), (0.0, s_clumsy),
              (0.2, s_second_chase), (0.0, runner(False, 0.0)), (0.5, s_caught_walking),
              (0.2, s_second_chase), (0.0, runner(True, 1.0)), (0.1, s_got_away)]
ctx = {"phase": "load", "t": 0.0, "i": 0, "started": time.time(), "step": None, "game": None, "handle": None}


def finish():
    ctx["phase"] = "done"
    watchman.report(check)
    try:
        speed(1.0)
        LES.editor_request_end_play()
        st["editor_director"].set_editor_property("DebugStart", 0)
    except Exception:
        pass
    ok = sum(1 for r in results if r[0] == "PASS")
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(f"PASSED {ok} / {len(results)}\n\n" + "".join(f"{a}  {b}  {c}\n" for a, b, c in results))
        f.write("\nSUBTITLES\n" + "\n".join(st.get("all_lines", [])) + "\n")
    unreal.log(f"[SpyTest] finished: {ok}/{len(results)} passed")
    unreal.unregister_slate_post_tick_callback(ctx["handle"])
    unreal.SystemLibrary.quit_editor()


def heartbeat():
    """Every 5 seconds a line in the log: where everybody is (to see where something hangs)."""
    d, p, g = director(), player(), grif()
    if len(route()) < 2:
        return
    at, off = progress(p.get_actor_location())
    unreal.log(f"[SpyTest] .. {STEPS[ctx['i']][1].__name__} t={now():.0f} you {at:.0f} ({off:.0f} beside, {p.get_actor_location().x:.0f} {p.get_actor_location().y:.0f}) him {progress(g.get_actor_location())[0]:.0f} "
               f"of {st.setdefault('long', sum(math.dist(a, b) for a, b in zip(route(), route()[1:]))):.0f}, "
               + " ".join(n for o, n in ((d, "bFollowing"), (d, "bHiding"), (d, "bHeldBack"), (d, "bLost"), (p, "bFrozen"), (p, "bRunning"),
                                         (g, "bPaused"), (g, "bMoving"), (d, "bGatesOn")) if has(o, n) and prop(o, n))
               + f" fear {prop(d, 'Overwhelms')}/{prop(d, 'Releases')} frame {ctx['frames'] / 5.0:.0f}/s")
    ctx["frames"] = 0


def has(o, n):
    try:
        prop(o, n)
        return True
    except Exception:
        return False


def every_frame():
    t = now()
    ctx["frames"] = ctx.get("frames", 0) + 1
    if time.time() - ctx.get("beat", 0.0) > 5.0 and director():
        ctx["beat"] = time.time()
        heartbeat()
    dt = 0.0 if ctx["game"] is None else t - ctx["game"]
    ctx["game"] = t
    s = str(prop(GS.get_player_controller(world(), 0).get_hud(), "SubtitleText"))
    if s and (not st.get("all_lines") or not st["all_lines"][-1].endswith(s)):
        st.setdefault("all_lines", []).append(f"{t:7.1f}  {s}")
        lines.append(s)
    if st.get("watch"):
        watch(dt)
    robot(dt)


def tick(_dt):
    if ctx["phase"] == "done":
        return
    try:
        t = time.time()
        if t - ctx["started"] > TIMEOUT:
            check("test finished in time", False, f"stuck at step {ctx['i']} ({STEPS[ctx['i']][1].__name__})")
            finish()
        elif ctx["phase"] == "load":
            ctx["phase"] = "loading"
            LES.load_level(MAP)
            d = [a for a in EAS.get_all_level_actors() if a.get_actor_label() == "StoryDirector"][0]
            d.set_editor_property("DebugStart", 2)   # only for this test, the level is not saved
            st["editor_director"] = d
            LES.editor_request_begin_play()
            ctx["phase"], ctx["t"] = "wait_pie", t
        elif ctx["phase"] == "wait_pie":
            if LES.is_in_play_in_editor() and world() is not None and player() is not None:
                ctx["phase"], ctx["t"] = "steps", t
        elif ctx["phase"] == "steps":
            every_frame()
            wait, fn = STEPS[ctx["i"]]
            if t - ctx["t"] < wait:
                return
            ctx["step"] = ctx["step"] or t
            try:
                r = fn()
            except Exception:
                check(fn.__name__, False, " | ".join(traceback.format_exc().splitlines()[-3:]))
                finish()   # (a mistake in the test itself: the steps after it would only wait for nothing)
                return
            if r == AGAIN and t - ctx["step"] < STEP_TIMEOUT:
                return
            if r == AGAIN:
                check(fn.__name__ + " (waited too long)", False, f"{STEP_TIMEOUT}s")
            ctx["step"], ctx["t"] = None, t
            unreal.log(f"[SpyTest] step {ctx['i']} {fn.__name__} done")
            ctx["i"] += 1
            if ctx["i"] >= len(STEPS):
                finish()
    except Exception:
        check("test harness", False, traceback.format_exc())
        finish()


ctx["handle"] = unreal.register_slate_post_tick_callback(tick)
