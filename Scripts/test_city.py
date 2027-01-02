"""Robots walk Mission 3's gray city: the ways and speeds of city_plan.py, with real collision.

Every way (streets, buildings with all rooms and stairs) has its own robot, with the player's size and steps. They all walk at
the same time while time runs three times as fast, so that takes only as long as the longest way. Then the real player runs the
chase at the real speed, with the monster behind them, so its time counts; lets the monster catch them; is too loud in the first
small room (that is the part "caught"); goes up in the school (that closes the avenue) and walks through the hospital to the
square. Nobody may get stuck. Writes Saved/test_city_<phase>_report.txt.

Run:  .\\Scripts\\run_build.ps1 test_city -Phase all        (about 7 minutes; or chase, caught, school, houses, streets; several with commas)

The scene in the school (GrifinikRescue.cpp) plays once in a game, so each of its two robots has a run of its own:
    -Phase rescue    you come up the north stairs, sprinting, then watch
    -Phase rescue2   you come from the south, crouched, and in the scene you keep walking, pull the mouse aside, jump and crouch
With the environment variable PICTURES (a folder; needs -WithRHI -Offscreen) it takes pictures of it with your eyes: PICTURES_AT
is their times in seconds since it began, with commas.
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
import watchman  # noqa: E402

city_plan = importlib.reload(city_plan)
city_plan.build()
PHASE = os.environ.get("BREAKOUT_PHASE", "all")
REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", f"test_city_{PHASE.replace(',', '_')}_report.txt")
WANT = ("chase", "caught", "school", "houses", "streets") if PHASE == "all" else PHASE.split(",")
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


def prop(p, name):
    return p.get_editor_property(name)


def put(p, name, value):
    unreal.GrifinikTestLibrary.set_variable(p, name, str(value))


def look(p, dx, dy):
    """The player looks that way (nobody sprints backwards in the hunt). Robots have no eyes."""
    c = p.get_controller()
    if c:
        c.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=math.degrees(math.atan2(dy, dx))))


def walk_way(p, name, way, when="", breath=False):
    """From point to point like a player who holds the stick. breath: with Shift held, so the player gets out of breath."""
    if breath:
        put(p, "Wants to Sprint", True)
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
            if not breath or not prop(p, "Recovering"):          # (out of breath the player staggers on, slower)
                move.set_editor_property("max_walk_speed", city_plan.SPRINT if d > 60 else 300.0,
                                         unreal.PropertyAccessChangeNotifyMode.NEVER)
            look(p, dx, dy)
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


def hunt():
    """What the monster is doing (GrifinikHunter.h, GetHunt)."""
    h = GS.get_actor_of_class(world(), unreal.GrifinikHunter)
    if h is None:
        return None
    state, gap, way, speed, catches, breaks, heard, fooled, over = h.get_hunt()
    return {"state": str(state).split(".")[-1].split(":")[0], "gap": gap, "way": way, "speed": speed, "catches": catches, "breaks": breaks,
            "heard": heard, "fooled": fooled, "over": over, "at": h.get_actor_location()}


def watched(way, seen):
    """Walks `way` and writes down what the monster does meanwhile."""
    for pause in way:
        h = hunt()
        if h:
            if not seen["states"] or seen["states"][-1][1] != h["state"]:
                seen["states"].append((round(now() - seen["t0"], 1), h["state"], round(h["gap"])))
            if h["state"] in ("RUNS", "DROPS", "BANGS"):
                seen["gaps"].append(h["gap"])
            if h["state"] != "WAITS" and prop(me(), "bFearLegs"):
                left = prop(me(), "Sprint Meter")
                if left < seen["breath"][0]:
                    seen["breath"] = (left, round(now() - seen["t0"], 1))
                seen["tired"] = seen["tired"] or prop(me(), "Recovering")
        yield pause


def chased(p):
    """The whole chase with the monster behind you: it must never have you while you run, and never lose you."""
    if hunt() is None:
        check("the monster is there", False, "no GrifinikHunter in the level")
        return
    burning = [f.get_clouds() for f in GS.get_all_actors_of_class(world(), unreal.GrifinikFlare)]
    check("red flares burn all along the chase", len(burning) == len(city_plan.flares) and min(burning, default=0) > 10,
          f"{len(burning)} of {len(city_plan.flares)}, clouds of smoke: {min(burning, default=0)} to {max(burning, default=0)}")
    seen = {"t0": now(), "states": [], "gaps": [], "breath": (999.0, 0.0), "tired": False}
    yield from watched(walk_way(p, "Chase", city_plan.tours["Chase"], breath=True), seen)
    h, gaps = hunt(), sorted(seen["gaps"]) or [0.0]
    names_ = [s[1] for s in seen["states"]]
    check("the monster sees you, roars and comes on all fours", names_[:4] in (["WAITS", "ROARS", "DROPS", "RUNS"], ["ROARS", "DROPS", "RUNS", "BANGS"])
          or names_[:3] == ["ROARS", "DROPS", "RUNS"], names_[:5])
    check("who keeps running is never caught", h["catches"] == 0, f"{h['catches']} times; closest {gaps[0]:.0f} cm, mostly {gaps[len(gaps) // 2]:.0f} cm")
    check("your breath only just lasts", not seen["tired"] and 1.0 < seen["breath"][0] < 15.0,
          f"least {seen['breath'][0]:.1f} s of 46 at second {seen['breath'][1]}, out of breath: {seen['tired']}")
    check("after the hunt you sprint as before", prop(p, "Sprint Time") > 1000 and not prop(p, "bFearLegs"), prop(p, "Sprint Time"))
    check("it stays behind you, close but not in you", gaps[0] > 280 and gaps[len(gaps) // 2] < 1800 and gaps[-1] < 6500,
          f"{gaps[0]:.0f} to {gaps[-1]:.0f} cm")
    check("it breaks what is too narrow for it", h["breaks"] >= 5, f"{h['breaks']} times")
    check("it gives up at both small rooms when you hold still", h["fooled"] == 2 and h["heard"] == 0, f"fooled {h['fooled']}, heard {h['heard']}")
    check("in the school the hunt is over", h["over"], h["state"])
    note("the monster (second, what, distance in cm): " + "; ".join(f"{a} {b} {c}" for a, b, c in seen["states"]))


def until_caught(p, more, seconds, way=None):
    """Waits (or walks `way`) until the monster has you once more. Returns how long it took, None if it did not."""
    t0, n = now(), hunt()["catches"]
    while now() < t0 + seconds:
        if hunt()["catches"] > n:
            more["at"], more["it"] = p.get_actor_location(), hunt()["at"]
            return now() - t0
        pause = next(way, None) if way else None
        yield pause or 0.0
    return None


def killed_while(p, more, seconds, way, speed=600.0, backwards=False, begun=None):
    """You move like `way` says (a function: your feet, the monster -> where to, or None to stand) until the monster has you.
    Returns how long that took after it first was within 7 m (and begun, if given, was true), None if it did not get you."""
    put(p, "Wants to Sprint", speed > 200.0)
    p.character_movement.set_editor_property("max_walk_speed", speed, unreal.PropertyAccessChangeNotifyMode.NEVER)
    t0, n, close, fast = now(), hunt()["catches"], None, []
    while now() < t0 + seconds:
        h, q = hunt(), p.get_actor_location()
        if h["catches"] > n:
            more.update(at=q, it=h["at"], fast=sorted(fast)[len(fast) // 2] if fast else 0.0)
            return now() - (close or now())
        if close is None and h["gap"] < 700 and (begun is None or begun()):
            close = now()
        if close:
            fast.append(p.get_velocity().length())
        to = way((q.x, q.y), (h["at"].x, h["at"].y), h["gap"])
        if to and math.hypot(*to) > 0.01:
            d = math.hypot(*to)
            look(p, *(-v if backwards else v for v in to))
            p.add_movement_input(V(to[0] / d, to[1] / d, 0.0), 1.0, True)
        yield 0.0
    return None


def along(points):
    """For killed_while: from point to point."""
    left = [q[:2] for q in points]

    def way(q, _it, _gap):
        while len(left) > 1 and math.dist(q, left[0]) < 60:
            left.pop(0)
        return left[0][0] - q[0], left[0][1] - q[1]
    return way


def round_and_round(middle, r):
    """For killed_while: in circles around a place."""
    def way(q, _it, _gap):
        x, y = q[0] - middle[0], q[1] - middle[1]
        d = math.hypot(x, y)
        if d < 1.0:                              # (exactly in the middle: first step out)
            return 1.0, 0.0
        pull = max(-1.5, min(1.5, (r - d) / r * 2.0))
        return -y / d + x / d * pull, x / d + y / d * pull
    return way


def caught(p):
    """It gets you when you stand still, run backwards, run in circles, stop near it, when you are out of breath, and in the
    apartments. Each time you start again in the street. Then you move in the first small room: it hears you.
    Run it in a city of its own: after `chase` the wagons are broken and there is nothing left to crawl under."""
    start, more = city_plan.tours["Chase"][0], {}
    p.set_actor_location(V(start[0], start[1], 110), False, True)
    yield 0.5

    def again(what):
        h, q = hunt(), p.get_actor_location()
        check(f"{what}: you start again in the street, and it is not on top of you",
              math.hypot(q.x - start[0], q.y - start[1]) < 600 and h["gap"] > 1900 and h["state"] in ("ROARS", "DROPS", "RUNS"),
              f"at ({q.x:.0f}, {q.y:.0f}), the monster {h['gap']:.0f} cm away, {h['state']}")
        check(f"{what}: you can move and have breath again", not GS.get_player_controller(world(), 0).is_move_input_ignored()
              and prop(p, "Sprint Meter") > 40 and not prop(p, "Recovering"), f"{prop(p, 'Sprint Meter'):.0f} s")

    def too_easy(what, most, seconds, way, least=0.0, **how):
        sec = yield from killed_while(p, more, seconds, way, **how)
        check(f"{what}: it has you at once", sec is not None and sec < most and (not least or more["fast"] > least),
              "NOT caught" if sec is None else f"{sec:.1f} s after it was within 7 m (at most {most}); you ran {more['fast']:.0f} cm/s")
        yield 2.2
        again(what)

    street = city_plan.tours["Chase"][1:9]
    yield from too_easy("standing still", 1.5, 25, lambda *_: None)
    yield from too_easy("running backwards", 3.0, 25, along(street), least=250.0, backwards=True)
    yield from too_easy("running in circles in the street", 4.0, 25, round_and_round(start, 250.0), least=450.0)
    ahead = along(street)
    yield from too_easy("stopping when it is close", 2.0, 30, lambda q, it, gap: ahead(q, it, gap) if gap > 690 else None)

    put(p, "Sprint Meter", 4.0)
    put(p, "LastBreath", 4.0)
    sec = yield from until_caught(p, more, 40, walk_way(p, "(out of breath)", city_plan.tours["Chase"][:9], breath=True))
    check("who is out of breath is caught", sec is not None, f"after {sec or 0:.1f} s (4 s of breath)")
    yield 2.2
    again("out of breath")

    # in the corridor of the apartments: round and round, running and walking
    hall = [(19633, start[1]), (19633, -22508)]
    for what, speed, most in (("running", 600.0, 4.0), ("walking", 170.0, 2.0)):
        inside, turn = along(hall), round_and_round(hall[1], 90.0)
        there = []

        def way(q, it, gap):
            there.extend([1] if math.dist(q, hall[1]) < 80 else [])
            return turn(q, it, gap) if there else inside(q, it, gap)
        if speed < 200.0:
            yield from walk_way(p, "into the corridor", [(start[0], start[1], 0), (*hall[0], 0), (*hall[1], 0)], breath=True)
        yield from too_easy(f"{what} around in the apartments", most, 30, way, least=speed * 0.75, speed=speed, begun=lambda: bool(there))

    # into the apartments by the north door, up the first stairs (the end of the tour through the house, backwards)
    up = [q[:3] for q in city_plan.tours["Apartments"][-8:]][::-1]
    b0 = hunt()["breaks"]
    sec = yield from until_caught(p, more, 45, walk_way(p, "into the apartments and upstairs",
                                                        [(start[0], start[1], 0), (up[0][0], start[1], 0)] + up, breath=True))
    check("it comes after you into the apartments and up the stairs", sec is not None and more["it"].z > 150 and more["at"].z > 350,
          f"caught after {sec or 0:.1f} s (about 19 s of way); you at height {more['at'].z:.0f}, it at ({more['it'].x:.0f}, {more['it'].y:.0f}, "
          f"{more['it'].z:.0f}), broke {hunt()['breaks'] - b0} things in the house")
    yield 2.2
    again("upstairs")

    was = hunt()
    x0, y0, x1, y1 = city_plan.huts[0]
    way = []
    for point in city_plan.tours["Chase"]:
        way.append(point[:3] + (() if len(point) < 4 or point[3] == "stop" else point[3:]))
        if x0 < point[0] < x1 and y0 < point[1] < y1:
            break
    yield from walk_way(p, "the chase up to the first small room", way, breath=True)
    check("running again after that, you are not caught", hunt()["catches"] == was["catches"])
    t0 = now()
    while hunt()["heard"] == was["heard"] and now() < t0 + 12:
        side = 1.0 if int((now() - t0) * 1.5) % 2 else -1.0       # (up and down in the room)
        p.character_movement.set_editor_property("max_walk_speed", 300.0, unreal.PropertyAccessChangeNotifyMode.NEVER)
        p.add_movement_input(V(0, side, 0), 1.0, True)
        yield 0.0
    check("who moves in the small room is heard", hunt()["heard"] == was["heard"] + 1, f"after {now() - t0:.1f} s")
    sec = yield from until_caught(p, more, 15)
    check("and it comes in through the wall", sec is not None, f"after {sec or 0:.1f} s")
    yield 2.2
    h, q = hunt(), p.get_actor_location()
    check("also round a corner it starts again far enough behind you", h["gap"] > 1900 and h["state"] == "ROARS",
          f"you at ({q.x:.0f}, {q.y:.0f}), it at ({h['at'].x:.0f}, {h['at'].y:.0f}), {h['gap']:.0f} cm away, {h['state']}")
    put(p, "Wants to Sprint", False)


def barriers_shut():
    """How many of the barriers that come after the school stand there now, and how many are solid."""
    those = [a for a in GS.get_all_actors_of_class(world(), unreal.Actor) if a.get_class().get_name().startswith("BP_CityBarrier")]
    walls = [a.get_component_by_class(unreal.StaticMeshComponent) for a in those]
    looks = [a.get_editor_property("Look") if has(a, "Look") else None for a in those]      # (what you see instead of the gray box)
    return (len(walls), sum(w.is_visible() or (k is not None and not k.get_editor_property("hidden")) for w, k in zip(walls, looks)),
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


# the scene: (second, what you should see then, how far from the middle of your view at most, in degrees)
WATCH = 4.6              # (ResWatch in GrifinikRescue.cpp: so long you look at the fight in the street; everything after it comes later by this)
RESCUE = ((3.0, "street", 24), (6.2, "street", 24), *((round(t + WATCH, 2), what, most) for t, what, most in (
          (3.2, "Bronn", 40), (7.45, "head", 38), (8.6, "head", 30), (9.25, "head", 30), (11.9, "head", 32), (13.9, "head", 32), (14.5, "soldier", 40),
          (15.3, "soldier", 40), (17.2, "soldier", 30), (19.5, "soldier", 30), (26.5, "Bronn", 40))))


def rescue(p, rude):
    """The scene with the monster, Bronn and Grifinik's soldier, with the real player. rude: one who does everything else but watch."""
    s = GS.get_actor_of_class(world(), unreal.GrifinikRescue)
    if s is None:
        check("the scene is in the school", False, "no GrifinikRescue in the level")
        return
    o, tour = s.get_actor_location(), city_plan.tours["School"]
    half = p.capsule_component.get_scaled_capsule_half_height()
    eyes = GS.get_player_camera_manager(world(), 0)
    folder, times = os.environ.get("PICTURES", ""), [float(t) for t in os.environ.get("PICTURES_AT", "").split(",") if t]
    times = times or [0.5 * i for i in range(2, 76)]

    def here(a=None):
        """Where somebody is, in the scene (the player: the feet)."""
        q = a or p.get_actor_location()
        return q.x - o.x, q.y - o.y, q.z - o.z - (0 if a else half)

    def go(goal):
        q = here()
        dx, dy = goal[0] - q[0], goal[1] - q[1]
        d = max(math.hypot(dx, dy), 0.1)
        p.add_movement_input(V(dx / d, dy / d, 0.0), 1.0, True)
        return d

    start = tour[25] if rude else tour[9]
    p.set_actor_location(V(start[0], start[1], start[2] + half + 5), False, True)
    look(p, 0.0, -1.0 if rude else 1.0)
    yield 0.5
    if rude:
        p.crouch()
    put(p, "Wants to Sprint", not rude)
    t0 = now()
    while s.get_scene()[0] < 0.0 and now() < t0 + 25.0:
        if not rude:
            p.character_movement.set_editor_property("max_walk_speed", city_plan.SPRINT, unreal.PropertyAccessChangeNotifyMode.NEVER)
        go((-148.0, -260.0))
        yield 0.0
    began = here()
    check("the scene begins beside Bronn", s.get_scene()[0] >= 0.0, f"at ({began[0]:.0f}, {began[1]:.0f}) after {now() - t0:.1f} s")
    if s.get_scene()[0] < 0.0:
        return
    yield 0.1
    check("the hunt is over", hunt() is None, hunt())

    wall, seen, places, his, cuts, t0 = list(RESCUE), [], {}, {}, [], now()
    street, fight = GS.get_actor_of_class(world(), unreal.GrifinikStreetFight), None
    wait = {"at": 0.0, "low": False}
    usual = narrow = eyes.get_fov_angle()
    stutters, first = [t + WATCH for t in (10.6, 11.0, 11.4, 11.8)] if rude else [], s.get_scene()[0]
    while not s.get_scene()[5] and now() < t0 + 55.0:
        clock, cut, head, soldier, there, _ = s.get_scene()
        narrow = min(narrow, eyes.get_fov_angle())
        if rude:
            p.add_movement_input(V(math.cos(clock), math.sin(clock * 0.7), 0.0), 1.0, True)
            p.add_controller_yaw_input(2.5 if int(clock / 3) % 2 else -2.5)
            if now() > wait["at"]:
                wait["at"] = now() + 0.8
                wait["low"] = not wait["low"]
                p.crouch() if wait["low"] else p.un_crouch()
                p.jump()
        if stutters and clock >= stutters[0]:
            stutters.pop(0)
            time.sleep(0.3)                                        # (the PC stutters)
        if len(cuts) < cut:
            cuts.append(round(clock, 2))
        if street and not fight and clock >= 3.4 + WATCH:
            fight = street.get_fight()
        places[round(clock, 1)], his[round(clock, 1)] = here(), here(s.get_editor_property("bronn").get_world_location())
        if folder and times and clock >= times[0]:
            unreal.GrifinikTestLibrary.request_ui_screenshot(os.path.join(folder, f"rescue_{times.pop(0):05.2f}.png"))
        if wall and clock >= wall[0][0]:
            at, what, most = wall.pop(0)
            bronn = s.get_editor_property("bronn").get_socket_location("head")
            goal = {"head": head, "soldier": soldier, "Bronn": bronn, "street": V(58045.0, 470.0, 170.0)}[what]          # (the street: Kade's head)
            eye, ahead = eyes.get_camera_location(), eyes.get_camera_rotation().get_forward_vector()
            to = goal - eye
            off = math.degrees(math.acos(max(-1.0, min(1.0, to.dot(ahead) / max(to.length(), 1.0)))))
            hit = unreal.SystemLibrary.line_trace_single(world(), eye, goal, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [p, s],
                                                         unreal.DrawDebugTrace.NONE, True)
            seen.append((at, what, round(off), round(to.length()), hit is None, off < most or rude, what != "soldier" or there))
        yield 0.0
    clock, cut, head, soldier, there, over = s.get_scene()
    check("a stutter does not push the scene and your view apart", abs((now() - t0) - (clock - first)) < 0.15,
          f"{now() - t0:.2f} s went by, the scene went on {clock - first:.2f} s")
    check("what matters is in your view and nothing stands before it", len(seen) == len(RESCUE) and all(x[4] and x[5] and x[6] for x in seen),
          "; ".join(f"{a} s {w}: {d} degrees, {far} cm{'' if free else ' HIDDEN'}{'' if ok else ' NOT IN VIEW'}{'' if th else ' NOT THERE'}"
                    for a, w, d, far, free, ok, th in seen))
    check("three cuts", cut == 3 and len(cuts) == 3, cuts)
    if street:
        n, stand, shots, hits, shown = fight or (0, 0, 0, 0, False)
        check("they fight in the street while you look", n == 33 and stand == 28 - hits and shots > 60 and hits == 2 and shown,
              f"{n} bodies, {stand} stand, {shots} shots, Ash hit {hits}, {'to be seen' if shown else 'HIDDEN'}")

    check("you look closer at the street, and then as usual again", narrow < usual * 0.7 and abs(eyes.get_fov_angle() - usual) < 0.1,
          f"{usual:.0f} degrees, closest {narrow:.0f}, at the end {eyes.get_fov_angle():.0f}")

    def was(second, who=None):
        who = places if who is None else who
        return who.get(second) or who.get(round(second + 0.1, 1)) or (9999.0, 9999.0, 9999.0)
    a, b, c = was(4.0), was(round(6.3 + WATCH, 1)), was(round(14.0 + WATCH, 1))
    check("you stand still at the window", math.hypot(a[0] - b[0], a[1] - b[1]) < 8 and math.hypot(a[0] + 165, a[1] + 190) < 30,
          f"({a[0]:.0f}, {a[1]:.0f}) and ({b[0]:.0f}, {b[1]:.0f})")
    d, e = was(round(12.0 + WATCH, 1), his), was(round(26.0 + WATCH, 1), his)
    check("Bronn is in the room with you", all(10 < v[0] < 200 and abs(v[1]) < 290 for v in (d, e)),
          f"at {12 + WATCH:.1f} s ({d[0]:.0f}, {d[1]:.0f}), at {26 + WATCH:.1f} s ({e[0]:.0f}, {e[1]:.0f})")
    check("you lie in the room", 130 < c[0] < 330 and abs(c[1]) < 80 and abs(c[2]) < 15, tuple(round(v) for v in c))
    check("it ends and you have your hands back", over and not prop(p, "bFrozen") if over and has(p, "bFrozen") else over, f"{clock:.1f} s")
    if not over:
        return
    yield 0.3
    put(p, "Wants to Sprint", False)
    p.un_crouch()
    yield 0.5
    if rude:                                                       # the way back north is full of monster
        t0 = now()
        for goal in ((20.0, 70.0), (-120.0, 60.0), (-120.0, -700.0)):
            while go(goal) > 25.0 and now() < t0 + 7.0:
                yield 0.0
        q = here()
        check("you can't walk through what is left of it", q[1] > -125.0 and abs(q[2]) < 30.0, tuple(round(v) for v in q))
        way = [(q[0], q[1]), (-60.0, 60.0)]
    else:
        q = here()
        way = [(q[0], q[1]), (60.0, 75.0), (-60.0, 75.0)]
    z = city_plan.tours["School"][25][2]
    way = [(x + o.x, y + o.y, z) for x, y in way + [(-60.0, 190.0), (-90.0, 360.0)]] + [tuple(w) for w in tour[38:45]]
    yield from walk_way(p, "out of the room and down the south stairs", way, "after the scene, ")
    n, shown, solid = barriers_shut()
    check("the avenue is closed now", n == shown == solid > 0, f"{n} barriers, {shown} seen, {solid} solid")
    if street:
        left = street.get_fight()
        check("nobody of the fight is left when you are down", left[0] == 0 and not left[4], left)


def has(a, name):
    try:
        a.get_editor_property(name)
        return True
    except Exception:  # noqa: BLE001
        return False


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
        ctx["runs" if p != me() else "after"].append([chased(p) if p == me() else walk_way(p, name, city_plan.tours[name]), 0.0])
    if "caught" in WANT:
        ctx["after"].append([caught(me()), 0.0])
    if "school" in WANT:
        ctx["after"].append([after_school(me()), 0.0])
    if {"rescue", "rescue2"} & set(WANT):
        ctx["after"].append([rescue(me(), "rescue2" in WANT), 0.0])
    if ctx["runs"]:
        GS.set_global_time_dilation(world(), FASTER)


def finish():
    ctx["phase"] = "done"
    watchman.report(check, least=0)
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
            if os.environ.get("PICTURES"):
                os.makedirs(os.environ["PICTURES"], exist_ok=True)
                if not unreal.GrifinikTestLibrary.start_play_in_new_window(1600, 900):
                    raise RuntimeError("play did not start")
            else:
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
