"""Short play test: nobody can be walked through, and nobody blocks your way (GrifinikManners.cpp).

A robot player sprints into every kind of person from three sides, walks through doorways where somebody stands, stands in
the way of people who walk, and goes to the helicopter with the squad (walking, running ahead, standing in the hangar's big
door, leaving as the last one: nobody may walk into a wall). climb: everybody climbs into the helicopter, you too; hand_over:
the soldier takes your pistol. aim1 and aim2 measure how much the gun moves. In Mission 2 it walks in line with the soldiers
(line; line_refused: you did not pick up the phone) and tries to run off to every side. It checks that you never get into anybody, that they
step aside, look at you and go back to their place, that nobody pushes you, and that nobody ends up in a wall or in
somebody else. The director's own story stands still meanwhile. Writes Saved/test_people_report.txt.

Run:  .\\Scripts\\run_build.ps1 test_people -TimeoutSec 400 -Phase mission1        (or mission2, squad, chase, line, line_refused, aim1, aim2, no_pistol,
      hand_over, hand_over_refused, climb)
"""

import math
import os
import sys
import time
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import watchman  # noqa: E402    (he looks at everybody while this test runs)

REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "test_people_report.txt")
PHASE = os.environ.get("BREAKOUT_PHASE", "all")
PHASE = "mission1" if PHASE == "all" else PHASE
MISSION1 = PHASE in ("mission1", "chase", "aim1")
MAP = "/Game/Breakout/Maps/L_Breakout" if MISSION1 else "/Game/Offshore/Maps/L_Offshore"
TIMEOUT = 330
KEEP_EDITOR_OPEN = True   # run_build.ps1 does not quit; we do when the test is done
WALK, SPRINT = 170.0, 600.0

LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
GS, SL, TL, MAN = unreal.GameplayStatics, unreal.SystemLibrary, unreal.GrifinikTestLibrary, unreal.GrifinikManners
V = unreal.Vector
results, notes = [], []
ctx = {"phase": "load", "t": 0.0, "started": time.time(), "gen": None, "wake": 0.0}
everybody = {}


def check(name, ok, detail=""):
    results.append(("PASS" if ok else "FAIL", name, str(detail)))
    (unreal.log if ok else unreal.log_warning)(f"[PeopleTest] {'PASS' if ok else 'FAIL'} {name} {detail}")


def note(text):
    notes.append(text)
    unreal.log(f"[PeopleTest] .. {text}")


def world():
    return UES.get_game_world()


def actor(label):
    if not everybody:
        everybody.update({a.get_actor_label(): a for a in GS.get_all_actors_of_class(world(), unreal.Actor)})
    return everybody.get(label)


def prop(o, n):
    return o.get_editor_property(n)


def me():
    return GS.get_player_character(world(), 0)


def now():
    return GS.get_time_seconds(world())


def d2(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


def at(a):
    return a.get_actor_location()


def touch(a):
    """Your middle and theirs are this far apart when you touch."""
    return 34.0 + 50.0 * a.static_mesh_component.get_world_scale().x


def put_me(x, y, z):
    me().set_actor_location(V(x, y, z), False, True)
    me().character_movement.set_editor_property("velocity", V(0, 0, 0))


def walk(ux, uy, pace):
    me().character_movement.set_editor_property("max_walk_speed", pace)
    me().add_movement_input(V(ux, uy, 0.0), 1.0, True)


def until(fn, sec):
    end = now() + sec
    while now() < end and not fn():
        yield


def wait(sec):
    yield from until(lambda: False, sec)


def ready(a, x, y, z, yaw):
    """Somebody stands here now, whatever the story had for them."""
    if prop(a, "bDead"):
        a.call_method("StandUp")
    a.call_method("StopFollow")
    a.call_method("StopWander")
    a.call_method("StopOwn")
    for n in ("bPace", "bPaused", "bHideAtEnd", "bLeading"):
        TL.set_variable(a, n, "False")
    TL.set_variable(a, "SitStage", "0")
    a.call_method("Appear")
    a.set_actor_location_and_rotation(V(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False, True)


WALLS = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1


def open_way(x, y, z, ux, uy, far, r=34.0):
    hit = SL.sphere_trace_single(world(), V(x, y, z), V(x + ux * far, y + uy * far, z), r, WALLS, False, [me()],
                                 unreal.DrawDebugTrace.NONE, True)
    return not (hit and hit.to_tuple()[0])


def in_wall(a):
    kinds = [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1]      # what never moves
    hits = SL.sphere_overlap_actors(world(), at(a), 18.0, kinds, None, [a, me()])
    return [h.get_actor_label() for h in hits or []]


def too_close(a, others):
    return [o.get_actor_label() for o in others if o != a and not prop(o, "hidden") and abs(at(o).z - at(a).z) < 100 and d2(at(o), at(a)) < 45.0]


def from_three_sides(a, what, x, y, z, yaw, others=()):
    """You sprint into them from three sides: never through, they step aside and come back."""
    ready(a, x, y, z, yaw)
    put_me(x + 160, y, z + 8)
    yield from wait(0.5)
    home, need = at(a), touch(a)
    least, aside, back, walls, away = 999.0, 0, [], [], []
    before = MAN.times_aside(a), MAN.times_let_through(a)
    for ux, uy in ((-1, 0), (0, 1), (1, 0)):
        n0 = MAN.times_aside(a)
        put_me(home.x - ux * 150, home.y - uy * 150, z + 8)
        yield from wait(0.15)
        t0 = now()
        while now() - t0 < 1.1:
            walk(ux, uy, SPRINT)
            yield
            least = min(least, d2(at(me()), at(a)))
        away.append(round(d2(at(a), home)))
        walls += in_wall(a) + too_close(a, others)
        aside += MAN.times_aside(a) > n0
        yield from until(lambda: d2(at(a), home) < 1.0 and not prop(a, "bAside"), 4.0)
        back.append(round(d2(at(a), home), 1))
    turned = abs(unreal.MathLibrary.normalize_axis(a.get_actor_rotation().yaw - yaw))
    through = MAN.times_let_through(a) - before[1]
    check(f"{what}: you can't get into them from three sides", least > need - 4.0 and through == 0,
          f"closest {least:.0f} cm of {need:.0f}, let through {through}")
    check(f"...they step aside for you and go back to their place", aside >= 2 and max(back) < 3.0 and turned < 3.0,
          f"aside {aside} of 3, by {away} cm; back within {max(back)} cm, turned {turned:.0f}")
    check(f"...and don't stand in a wall or in somebody", not walls, walls)


def doorway(who, what, x, y, z, ux, uy, crowd=()):
    """Somebody stands in the doorway you walk through (walking pace)."""
    def through(people=()):
        t0 = now()
        st["least"] = 999.0
        while now() - t0 < 8.0:
            q = at(me())
            if (q.x - x) * ux + (q.y - y) * uy > 160.0:
                break
            off = (q.x - x) * -uy + (q.y - y) * ux
            k = max(-0.5, min(0.5, -off / 80.0))                 # (back to the middle of the way, like a player)
            n = math.hypot(1.0, k)
            walk((ux - uy * k) / n, (uy + ux * k) / n, WALK)
            yield
            st["least"] = min([st["least"]] + [d2(at(me()), at(a)) for a in people])
        st["took"] = now() - t0
    st = {}
    for i, a in enumerate((who,) + tuple(crowd)):
        ready(a, 0, 0, -5000 - 300 * i, 0.0)
    put_me(x - ux * 220, y - uy * 220, z + 8)
    yield from wait(0.3)
    yield from through()
    alone = st["took"]
    put_me(x - ux * 220, y - uy * 220, z + 8)
    ready(who, x, y, z, math.degrees(math.atan2(-uy, -ux)))
    for i, a in enumerate(crowd):
        side = (-70, 70, 0, -70, 70)[i]
        far = (75, 75, 110, 150, 150)[i]
        ready(a, x + ux * far - uy * side, y + uy * far + ux * side, z, math.degrees(math.atan2(-uy, -ux)))
    yield from wait(0.4)
    group = (who,) + tuple(crowd)
    n0, m0 = sum(MAN.times_let_through(a) for a in group), sum(MAN.times_aside(a) for a in group)
    yield from through(group)
    late = st["took"] - alone
    limit = 1.5 if not crowd else 3.0
    passed = sum(MAN.times_let_through(a) for a in group) - n0
    check(f"{what}: the way is free again within {limit:g} s", late < limit and (passed or st["least"] > touch(who) - 4.0),
          f"{alone:.1f} s alone, {late:+.1f} s; closest {st['least']:.0f} cm, {sum(MAN.times_aside(a) for a in group) - m0} stepped aside, let through {passed}")
    yield from wait(0.2)
    bad = [w for a in group for w in in_wall(a) + too_close(a, group)]
    check("...and nobody stands in a wall or in somebody", not bad, bad)


def in_their_way(a, what, x, y, z, ux, uy):
    """You stand in the way of somebody who walks."""
    ready(a, x - ux * 250, y - uy * 250, z, math.degrees(math.atan2(uy, ux)))
    put_me(x, y, z + 8)
    yield from wait(0.4)
    you, least = at(me()), 999.0
    goal = V(x + ux * 250, y + uy * 250, z)
    a.call_method("GoTo", (goal, WALK))
    t0 = now()
    while now() - t0 < 9.0 and prop(a, "bMoving"):
        yield
        least = min(least, d2(at(me()), at(a)))
    took, moved = now() - t0, d2(at(me()), you)
    check(f"{what} walks round you: nobody pushes you", moved < 1.0 and least > touch(a) - 2.0, f"you moved {moved:.1f} cm, closest {least:.0f} cm")
    check("...and gets where they want to go", d2(at(a), goal) < 12.0 and took < 500.0 / WALK + 2.0, f"{took:.1f} s for 5 m")
    ready(a, x - ux * 250, y - uy * 250, z, 0.0)
    a.call_method("GoTo", (V(x, y, z), WALK))                    # (right where you stand)
    yield from until(lambda: not prop(a, "bMoving"), 6.0)
    check("...who has to go where you stand stops next to you", not prop(a, "bMoving") and touch(a) - 2.0 < d2(at(a), you) < touch(a) + 30.0,
          f"{d2(at(a), you):.0f} cm")


def find_door(labels, z):
    """The first of these doorways with 3 m of free way on both sides."""
    for n in labels:
        door = actor(n)
        if not door or abs(at(door).z - z) > 400:
            continue
        yaw = door.get_actor_rotation().yaw
        c, (ux, uy) = at(door), (-math.sin(math.radians(yaw)), math.cos(math.radians(yaw)))
        if not prop(door, "bOpen"):
            TL.set_variable(door, "bLocked", "False")
            door.call_method("OpenDoor")
            yield from wait(2.0)
        if open_way(c.x, c.y, z + 10, ux, uy, 260) and open_way(c.x, c.y, z + 10, -ux, -uy, 260):
            ctx["door"] = (n, c.x, c.y, ux, uy)
            return
    ctx["door"] = None


def still(director):
    """The story waits."""
    director.set_actor_tick_enabled(False)
    director.call_method("PlayerFreeze", (False,))
    director.call_method("Cinematic", (False,))


def mission1():
    d = actor("StoryDirector")
    yield from wait(1.5)
    still(d)
    grif, girl = actor("Grifinik"), actor("Girl_SubjectG")
    for a in (grif, girl):
        a.call_method("StopFollow")
    grif.set_actor_location(V(0, 0, -5000), False, True)
    spot = None
    for i in range(31 * 31):                                      # the cells of the maze: 4 m wide corridors
        x, y = 2900.0 + 400.0 * (i % 31), 4000.0 - 400.0 * (i // 31)
        down = SL.line_trace_single(world(), V(x, y, 100), V(x, y, -30), WALLS, False, [me()], unreal.DrawDebugTrace.NONE, True)
        if spot or not (down and down.to_tuple()[0]):
            continue
        far = {(ux, uy): next((f for f in (290, 120) if open_way(x, y, 100, ux, uy, f)), 0) for ux, uy in ((1, 0), (-1, 0), (0, 1), (0, -1))}
        for along in (True, False):
            if all(far[u] >= (290 if (u[0] != 0) == along else 120) for u in far):
                spot = (x, y, along)
    check("a free piece of corridor for the test", spot is not None, spot)
    x, y, along = spot
    people = {"Guard_Escort": "a guard of the facility", "Soldier_1": "a soldier of the girl's room", "Soldier_Elevator_1": "a soldier at the elevator",
              "Soldier_Outside_1": "a soldier outside", "Girl_SubjectG": "the girl"}
    for label, what in people.items() if PHASE == "mission1" else ():
        a = actor(label)
        z = 75.0 if a == girl else 90.0
        yield from from_three_sides(a, what, x, y, z, 90.0)
        ready(a, 0, 0, -5000, 0.0)
        a.call_method("Vanish")
    if PHASE == "mission1":
        yield from others(x, y, along)
    yield from in_the_chase(girl, spot)


def others(x, y, along):
    ux, uy = (1, 0) if along else (0, 1)
    yield from in_their_way(actor("Soldier_1"), "a soldier", x, y, 90.0, ux, uy)
    actor("Soldier_1").call_method("Vanish")
    yield from find_door([n for n in everybody if n.startswith("Door_")], 90.0)
    check("a doorway for the test", ctx["door"] is not None, ctx["door"])
    if ctx["door"]:
        n, x, y, ux, uy = ctx["door"]
        yield from doorway(actor("Soldier_1"), f"a soldier stands in the doorway {n}", x, y, 90.0, ux, uy)
        yield from doorway(actor("Soldier_1"), "four soldiers stand in and behind the doorway", x, y, 90.0, ux, uy,
                           [actor(f"Soldier_{i}") for i in (2, 3, 4)])
        a = actor("Soldier_1")
        ready(a, x, y, 90.0, 0.0)
        a.call_method("Fall")
        yield from wait(2.5)
        put_me(x - ux * 200, y - uy * 200, 98)
        t0 = now()
        yield from until(lambda: walk(ux, uy, WALK) or (at(me()).x - x) * ux + (at(me()).y - y) * uy > 150, 5.0)
        check("somebody who lies on the floor is not in your way", now() - t0 < 350.0 / WALK + 0.6, f"{now() - t0:.1f} s")


def in_the_chase(girl, spot):
    ux, uy = (1, 0) if spot[2] else (0, 1)
    ready(girl, spot[0], spot[1], 75.0, 0.0)
    put_me(spot[0] - ux * 140, spot[1] - uy * 140, 98)
    hold, off = lambda: TL.set_variable(me(), "bFearLegs", "True"), 0     # (as from SCP-682's roar to the staff lobby)
    yield from until(lambda: not hold(), 0.2)
    n0, t0, least = (MAN.times_aside(girl), MAN.times_let_through(girl)), now(), 999.0
    while now() - t0 < 3.0 and (at(me()).x - spot[0]) * ux + (at(me()).y - spot[1]) * uy < 80.0:
        off += not prop(me(), "bFearLegs")
        hold()
        walk(ux, uy, SPRINT)
        yield
        least = min(least, d2(at(me()), at(girl)))
    check("in the chase nobody is in your way", least < 20.0 and now() - t0 < 2.5 and n0 == (MAN.times_aside(girl), MAN.times_let_through(girl)),
          f"closest {least:.0f} cm, {now() - t0:.1f} s, switched off by the story {off} times, aside {MAN.times_aside(girl) - n0[0]}, "
          f"shape {girl.static_mesh_component.get_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN)}")
    TL.set_variable(me(), "bFearLegs", "False")


def mission2():
    d = actor("OffshoreDirector")
    yield from wait(1.5)
    still(d)
    people = {"Escort_Front": "the soldier who greets you", "Villain": "the General", "Elite_N0": "an elite guard", "Quartermaster": "the quartermaster",
              "Squad_Kade": "Kade", "Squad_Mira": "Mira", "Squad_Bronn": "Bronn", "Trainee0": "somebody in training", "Instructor": "the instructor",
              "Shooter0": "somebody at the shooting range"}
    x, y = next((x, y) for x in range(-1400, 1500, 100) for y in range(-700, 500, 100)
                if all(open_way(x, y, 100, ux, uy, 290) for ux, uy in ((1, 0), (-1, 0), (0, 1), (0, -1))))
    note(f"free place on the deck: {x} {y}")
    for label, what in people.items():
        a = actor(label)
        if a is None:
            check(f"{what} is there", False, label)
            continue
        yield from from_three_sides(a, what, x, y, 90.0, 90.0)
        ready(a, 0, 0, -5000, 0.0)
    kade = actor("Squad_Kade")
    yield from in_their_way(kade, "Kade", x, y, 90.0, 1, 0)
    squad = [actor(f"Squad_{n}") for n in ("Kade", "Mira", "Bronn", "Teo", "Ash", "Lukas")]
    for label, z in (("Door_Hangar", 90.0), ("Door_Armory", -910.0)):
        yield from find_door([label], z)
        check(f"the doorway {label}", ctx["door"] is not None)
        if ctx["door"]:
            _n, x, y, ux, uy = ctx["door"]
            if label == "Door_Armory" and actor("Armory_Block"):
                actor("Armory_Block").set_actor_enable_collision(False)
            yield from doorway(kade, f"Kade stands in {label}", x, y, z, ux, uy)
            yield from doorway(kade, f"the whole squad stands in {label}", x, y, z, ux, uy, squad[1:])


NAMES = ("Kade", "Mira", "Bronn", "Teo", "Ash", "Lukas")
HANGAR_LINE = ((780, 1130), (600, 1320), (420, 1320), (960, 1320), (1140, 1320), (780, 1320))   # where they line up (build_offshore.py)
YOUR_WAY = [(700, 960), (200, 850), (0, 640), (-330, 300), (-470, 230)]     # out of the hangar; 10 m from the pad they would board
THE_DOOR = (-1250.0, 25.0)                                               # outside the helicopter's door


class Watch:
    """Looks at all six every 0.2 s: does anybody walk on the spot, or in a wall, in somebody, or into you?"""
    def __init__(self, people):
        self.people, self.next, self.seen = people, 0.0, {n: [] for n in NAMES}
        self.stuck, self.walls, self.pairs, self.least, self.looks, self.long = [], [], [], 999.0, 0, 0.0

    def __call__(self):
        q = at(me())
        self.least = min([self.least] + [d2(q, at(a)) for a in self.people if abs(at(a).z - q.z) < 100])
        if now() < self.next:
            return
        self.next = now() + 0.2
        self.looks += 1
        for n, a in zip(NAMES, self.people):
            p, walks = at(a), prop(a, "bMoving") and not prop(a, "bPaused")
            self.seen[n] = [x for x in self.seen[n] if now() - x[0] < 1.55] + [(now(), p, walks)] if walks else []
            old = self.seen[n][:1]
            if old and now() - old[0][0] > 1.45 and d2(old[0][1], p) < 20.0:
                self.stuck.append((n, round(p.x), round(p.y)))
            self.walls += [(n, w, round(p.x), round(p.y)) for w in in_wall(a)]
        self.pairs += [f"{NAMES[i]}-{NAMES[k]}" for i in range(6) for k in range(i + 1, 6) if d2(at(self.people[i]), at(self.people[k])) < 30.0]


def line_up(d, people, x, y):
    """Everybody in the hangar again, you at x, y; the squad sets off."""
    for a, (px, py) in zip(people, HANGAR_LINE):
        ready(a, px, py, 90.0, -90.0)
    put_me(x, y, 100)
    yield from wait(0.6)
    d.call_method("SquadFollow")


def go(points, pace, watch):
    for x, y in points:
        t0 = now()
        while now() - t0 < 20.0:
            q = at(me())
            k = math.dist((q.x, q.y), (x, y))
            if k < 25:
                break
            walk((x - q.x) / k, (y - q.y) / k, pace)
            yield
            watch()


def stay(sec, watch, fn=lambda: False):
    end = now() + sec
    while now() < end and not fn():
        yield
        watch()


def nobody_stuck(what, w):
    check(f"{what}: nobody walks into a wall", not w.stuck and not w.walls and w.looks > 20, f"{w.looks} looks; stuck {w.stuck[:4]}, in a wall {w.walls[:4]}")
    check("...nor into you or into somebody", w.least > 56.0 and len(w.pairs) < 0.03 * 15 * w.looks, f"closest to you {w.least:.0f} cm; {len(w.pairs)} times in each other {sorted(set(w.pairs))}")


def squad():
    """To the helicopter with the squad: they walk ahead of you, on ways of their own, and wait for you."""
    d = actor("OffshoreDirector")
    yield from until(lambda: prop(d, "bLanding"), 30.0)
    TL.set_variable(d, "bLanding", "False")
    d.call_method("StartHeli")
    yield from wait(0.2)
    d.call_method("PlayerFreeze", (False,))
    d.call_method("Cinematic", (False,))
    people = [actor(f"Squad_{n}") for n in NAMES]
    places = [list(prop(a, "RouteB"))[-1] for a in people]
    # (at their place, or half a step before it, because you stand far behind them)
    there = lambda: all(d2(at(a), p) < 60.0 and (prop(a, "bPaused") or not prop(a, "bMoving")) for a, p in zip(people, places))
    out = lambda a: at(a).y < 680.0

    hangs = {n: sorted(str(t.get_attach_parent_socket_name()) for t in a.get_attached_actors() if t.get_actor_label().startswith(f"Squad_{n}_"))
             for n, a in zip(NAMES, people)}
    check("everybody's rifle and strap hang on their back itself, not in the air behind them", all(h == ["spine_05", "spine_05"] for h in hangs.values()), hangs)

    # ---- you go on from the save: everybody is outside already, nobody walks back to the door
    w, north, best, back = Watch(people), -9999.0, [1e9] * 6, [0.0] * 6
    end = now() + 6.0
    while now() < end:
        yield
        w()
        north = max([north] + [at(a).y for a in people])
        for i, (a, p) in enumerate(zip(people, places)):
            best[i] = min(best[i], d2(at(a), p))
            back[i] = max(back[i], d2(at(a), p) - best[i])
    # (whoever still waits for their turn steps aside, 75 cm, for the ones who walk past)
    check("from the save: they set off, and nobody goes back to the hangar", prop(d, "SquadOff") == 6 and north < 680.0 and max(back) < 100.0,
          (prop(d, "SquadOff"), round(north), [round(b) for b in back]))

    # ---- you walk straight to the helicopter, as fast as you walk
    yield from line_up(d, people, 800, 1000)
    w = Watch(people)
    yield from stay(3.2, w)
    long = math.dist((800, 1000), YOUR_WAY[0]) + sum(math.dist(p, r) for p, r in zip(YOUR_WAY, YOUR_WAY[1:]))
    t0 = now()
    yield from go(YOUR_WAY, WALK, w)
    took = now() - t0
    ahead = [n for n, a in zip(NAMES, people) if d2(at(a), V(*THE_DOOR, 0)) < d2(at(me()), V(*THE_DOOR, 0)) - 40.0]
    check("you walk straight there: the squad does not slow you down", took < long / WALK + 2.0, f"{took:.1f} s for {long / 100:.0f} m ({long / WALK:.1f} s alone)")
    check("...all six are ahead of you, nobody behind", len(ahead) == 6 and not any(prop(a, "bFollowLeader") for a in people),
          "ahead (cm): " + ", ".join(f"{n} {d2(at(me()), V(*THE_DOOR, 0)) - d2(at(a), V(*THE_DOOR, 0)):.0f} ({d2(at(a), q):.0f} to his place)" for n, a, q in zip(NAMES, people, places)))
    yield from stay(12.0, w, there)
    yield from stay(2.0, w)
    nobody_stuck("you walk straight there", w)
    check("...they wait at the helicopter, each in a place of their own", there(), [round(d2(at(a), p)) for a, p in zip(people, places)])
    q = at(me())
    off = [abs(round(unreal.MathLibrary.normalize_axis(a.get_actor_rotation().yaw - math.degrees(math.atan2(q.y - at(a).y, q.x - at(a).x))))) for a in people]
    check("...and look at you", max(off) < 25, off)
    lane = Way([V(*YOUR_WAY[-1], 0), V(*THE_DOOR, 0)])
    room = [round(lane.of(p)[1]) for p in places]
    apart = min(d2(p, r) for i, p in enumerate(places) for r in places[:i])
    check("...your way to the door is free, and they don't stand in a clump", min(room) > 90 and apart > 110, (room, round(apart)))

    # ---- you run ahead of them
    yield from line_up(d, people, 760, 960)
    w = Watch(people)
    yield from go(YOUR_WAY[1:], SPRINT, w)
    behind = sum(d2(at(a), V(*THE_DOOR, 0)) > d2(at(me()), V(*THE_DOOR, 0)) for a in people)
    yield from stay(22.0, w, there)
    nobody_stuck("you run ahead of them", w)
    check("...they come after you and go to their places", behind == 6 and there(), (behind, [round(d2(at(a), p)) for a, p in zip(people, places)]))

    # ---- you stand in the big door
    yield from line_up(d, people, 0, 690)
    w = Watch(people)
    yield from stay(16.0, w, lambda: all(out(a) for a in people))
    check("you stand in the big door: they go round you", all(out(a) for a in people), [n for n, a in zip(NAMES, people) if not out(a)])
    yield from stay(4.0, w)
    nobody_stuck("you stand in the big door", w)

    # ---- you stay in the hangar and leave as the last one
    yield from line_up(d, people, 1000, 1000)
    w = Watch(people)
    yield from stay(12.0, w)
    q = at(me())
    waits = [n for n, a in zip(NAMES, people) if prop(a, "bPaused")]
    before = [at(a) for a in people]
    yield from stay(3.0, w)
    looks = [abs(round(unreal.MathLibrary.normalize_axis(a.get_actor_rotation().yaw - math.degrees(math.atan2(q.y - at(a).y, q.x - at(a).x))))) for a in people]
    check("you stay behind: they stop and look at you", len(waits) == 6 and max(d2(at(a), b) for a, b in zip(people, before)) < 5 and max(looks) < 25, (waits, looks))
    yield from go(YOUR_WAY, WALK, w)
    yield from stay(12.0, w, there)
    nobody_stuck("you leave as the last one", w)
    check("...they went on when you came", there(), [round(d2(at(a), p)) for a, p in zip(people, places)])
    note("let through: " + ", ".join(f"{n} {MAN.times_let_through(a)}" for n, a in zip(NAMES, people)))

    # ---- on board
    yield from go([(-900, 110)], WALK, w)
    yield from until(lambda: prop(d, "bCanBoard"), 40.0)
    check("everybody gets into the helicopter, and you can board", prop(d, "bCanBoard"), [prop(a, "SitStage") for a in people])


# ---------------------------------------------------------------------------
# The two scenes of Mission 2: the soldier takes your pistol; everybody climbs into the helicopter
# ---------------------------------------------------------------------------
VIEW = unreal.GrifinikSceneView
NORM = unreal.MathLibrary.normalize_axis


def stage():
    return str(VIEW.of(me()).get_stage()).split(".")[-1].split(":")[0].strip("<> ")


def eyes():
    c = GS.get_player_camera_manager(world(), 0)
    r = c.get_camera_rotation()
    return c.get_camera_location(), r.yaw, r.pitch


class Eyes:
    """How far your eyes jump and how fast your view turns, from one picture to the next."""
    def __init__(self):
        self.last, self.jump, self.turn, self.where = None, 0.0, 0.0, ""

    def __call__(self):
        p, yaw, pitch = eyes()
        if self.last:
            t = max(0.004, now() - self.last[0])
            fast = (p - self.last[1]).length() / t
            turn = abs(NORM(yaw - self.last[2])) / t
            if fast > self.jump:
                self.jump, self.where = fast, f"{stage()} {VIEW.of(me()).get_stage_time():.2f}: {(p - self.last[1]).length():.1f} cm in {now() - self.last[0]:.3f} s"
            self.turn = max(self.turn, turn)
        self.last = (now(), p, yaw)


def bone(a, name):
    return a.get_component_by_class(unreal.SkeletalMeshComponent).get_socket_location(name)


def hand_over(refused=False):
    """The soldier in front takes the pistol from Mission 1."""
    d, a, s = actor("OffshoreDirector"), actor("Escort_Front"), VIEW.of(me())
    yield from until(lambda: prop(d, "bLanding"), 30.0)
    GS.set_global_time_dilation(world(), 6.0)
    yield from until(lambda: prop(d, "bLanded") and not prop(me(), "bFrozen"), 90.0)
    GS.set_global_time_dilation(world(), 1.0)
    check("you refused the call" if refused else "you answered the call", bool(prop(d, "bRefused")) == refused)
    put_me(-1150, 25, 100)
    first = "Gun. Now. Slowly." if refused else "One thing first, doctor. Your pistol. House rules."
    after = "Soldier: Good." if refused else "Thank you. You will not need it here."
    yield from until(lambda: listen() or stage() == "APPROACH", 20.0)
    check(f"the soldier in front comes to you: '{first}'", any(first in t for _t, t in told) and prop(me(), "bFrozen"), [t for _t, t in told])
    begin = at(me())
    check("your own pistol is put away for it", prop(me(), "Weapon") == 0 and 6 not in list(prop(me(), "Items")))
    yield from until(lambda: stage() == "HAND_OVER", 3.0)
    mine, his = me().get_editor_property("mesh").get_world_location(), a.get_component_by_class(unreal.SkeletalMeshComponent).get_world_location()
    f, r = a.get_actor_forward_vector(), a.get_actor_right_vector()
    m = mine - his
    turned = abs(NORM(me().get_actor_rotation().yaw - a.get_actor_rotation().yaw))
    check("you stand face to face, 92 cm apart", abs(m.x * f.x + m.y * f.y - 92.0) < 2 and abs(m.x * r.x + m.y * r.y + 4.0) < 2 and turned > 178,
          (round(m.x * f.x + m.y * f.y), round(m.x * r.x + m.y * r.y), round(turned)))
    check("...you made a small step, not a slide", d2(begin, at(me())) < 80, round(d2(begin, at(me()))))
    see, seen, far, near, low = Eyes(), [], 0.0, 1e9, 1e9
    gun = s.get_handed_pistol()
    while stage() == "HAND_OVER":
        see()
        t = s.get_stage_time()
        if gun.is_visible():
            seen.append(t)
            g = gun.get_world_location()
            if 2.5 < t < 3.55:
                far = max(far, (g - bone(a, "hand_l")).length())
            if 1.3 < t < 2.2:
                near = min(near, (g - bone(a, "hand_l")).length())
                low = min(low, abs(NORM(eyes()[1] - math.degrees(math.atan2(g.y - eyes()[0].y, g.x - eyes()[0].x)))))
        yield
        listen()
    check("you see the pistol from your coat to his hip", seen and seen[0] < 1.05 and 3.5 < seen[-1] < 3.7, (round(seen[0], 2), round(seen[-1], 2)) if seen else None)
    check("...he has it in his left hand", far < 16, (round(near), round(far)))
    check("...in the middle of your view while you hold it out", low < 12, round(low))
    check("your eyes never jump", see.jump < 220 and see.turn < 260, (round(see.jump), see.where, round(see.turn)))
    yield from until(listen, 1.0)
    check(f"then: '{after}'", any(after in t for _t, t in told), [t for _t, t in told][-2:])
    yield from until(lambda: listen() or not prop(me(), "bFrozen"), 6.0)
    cam = me().get_component_by_class(unreal.CameraComponent)
    check("you can walk again, with your normal body and without a pistol", not prop(me(), "bFrozen") and stage() == "NONE" and not gun.is_visible()
          and cam.get_attach_parent().is_visible() and prop(me(), "Weapon") == 0 and bool(prop(d, "bHandedOver")), stage())
    yield from until(lambda: listen() or LINE.in_line(me()), 5.0)
    check("...the line starts, and he leads you like before", LINE.in_line(me()) and not prop(a, "bOwnAnim"))
    p = at(a)
    yield from along(Way([at(a)] + list(prop(d, "RouteDeck"))), lambda: d2(at(a), p) > 200, 8.0, [], True)
    check("...he walks", d2(at(a), p) > 200, round(d2(at(a), p)))


def climb():
    """At the helicopter: the squad climbs in one after the other, then you."""
    d, s = actor("OffshoreDirector"), VIEW.of(me())
    yield from until(lambda: prop(d, "bLanding"), 30.0)
    TL.set_variable(d, "bLanding", "False")
    d.call_method("StartHeli")
    yield from wait(0.2)
    d.call_method("PlayerFreeze", (False,))
    d.call_method("Cinematic", (False,))
    people = [actor(f"Squad_{n}") for n in NAMES]
    heli = actor("Helicopter")
    places = [list(prop(a, "RouteB"))[-1] for a in people]
    put_me(-350, 330, 100)
    yield from until(lambda: all(d2(at(a), p) < 60.0 and not prop(a, "bMoving") for a, p in zip(people, places)), 25.0)
    check("they wait for you at the helicopter, nobody is in it yet", prop(d, "Stage") == 13 and not any(prop(a, "SitStage") for a in people), [prop(a, "SitStage") for a in people])

    talk = lambda: sum(t.get_actor_enable_collision() for a in people for t in a.get_attached_actors() if t.get_actor_label().startswith("Talk_"))
    could = talk()
    # ---- you come near
    put_me(-560, 250, 100)
    yield from until(lambda: prop(d, "Stage") == 14, 3.0)
    yield from wait(0.1)
    check("you can talk to them while they wait, not while they climb in", could == 6 and talk() == 0, (could, talk()))
    t0, began, last, fast, close, came = now(), {}, {}, {}, 1e9, 0.0
    way = [(-900, 110), (-1215, 60)]
    while now() - t0 < 40.0 and not prop(d, "bCanBoard"):
        q = at(me())
        if way:
            r = math.dist(way[0], (q.x, q.y))
            if r < 60:
                way.pop(0)
                came = now() - t0
            else:
                walk((way[0][0] - q.x) / r, (way[0][1] - q.y) / r, WALK)
        for n, a in zip(NAMES, people):
            if prop(a, "SitStage") == 3 and n not in began:
                began[n] = now() - t0
            hip = bone(a, "pelvis")
            if n in last:
                fast[n] = max(fast.get(n, 0.0), (hip - last[n][1]).length() / max(0.004, now() - last[n][0]))
            last[n] = (now(), hip)
        yield
        listen()
    ready_, order = now() - t0, sorted(began, key=began.get)
    gaps = [round(began[b] - began[a], 1) for a, b in zip(order, order[1:])]
    check("they climb in one after the other, Kade last", len(began) == 6 and order[-1] == "Kade" and min(gaps) > 1.1, (order, gaps))
    check("nobody jumps to a seat: their bodies move smoothly", max(fast.values()) < 620, {n: round(v) for n, v in fast.items()})
    seats = [round(d2(at(a), prop(a, "SitPlace"))) for a in people]
    h = heli.get_actor_location()
    check("all six sit in the helicopter", all(x < 3 for x in seats) and all(d2(at(a), h) < 270 for a in people), seats)
    check("...each in a seat of their own", min(d2(at(a), at(b)) for i, a in enumerate(people) for b in people[i + 1:]) > 55)
    check("Kade: 'In you get, doc'", any("In you get, doc" in t for _t, t in told))
    check("you don't wait long at the door", came > 0 and ready_ - came < 9.5, (round(came, 1), round(ready_, 1)))

    # ---- you
    yield from until(lambda: not way or listen(), 1.0)
    put_me(-1215, 60, 100)
    me().get_controller().set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=175.0))
    yield from wait(0.3)
    TL.set_variable(me(), "PendingTopic", "30")
    yield from until(lambda: stage() == "APPROACH", 3.0)
    see, pushed, seat, far, low = Eyes(), 0, None, 0.0, 1e9
    floor = 55.0
    while now() - t0 < 80.0 and stage() in ("APPROACH", "CLIMB"):
        see()
        if stage() == "CLIMB" and 1.2 < s.get_stage_time() < 2.4:     # the mouse pulls to the side the whole time
            pc = me().get_controller()
            r = pc.get_control_rotation()
            pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=r.pitch, yaw=r.yaw + 3.0))
            pushed += 1
        yield
    check("you climb in and sit down", stage() == "SEAT" and pushed > 10, stage())
    check("your eyes never jump, and the view turns round only once", see.jump < 330 and see.turn < 420, (round(see.jump), see.where, round(see.turn)))
    yield from wait(1.5)
    p, yaw, pitch = eyes()
    mesh = s.get_fall_body()
    hip = mesh.get_socket_location("pelvis")
    check("you sit: your eyes are 110 to 135 cm above the cabin's floor, on the seat by the door", 110 < p.z - floor < 135 and d2(hip, V(-1500 + 36, 40, 0)) < 25,
          (round(p.z - floor), round(hip.x), round(hip.y)))
    check("...and look out of the door", abs(NORM(yaw)) < 40, round(NORM(yaw)))
    check("nobody sits in your lap", min((bone(a, "pelvis") - hip).length() for a in people) > 60, round(min((bone(a, "pelvis") - hip).length() for a in people)))
    yield from until(lambda: listen() or any("Kade drags the door shut" in t for _t, t in told), 6.0)
    check("'Kade drags the door shut, and the deck drops away into the rain.'", any("Kade drags the door shut" in t for _t, t in told))


# ---------------------------------------------------------------------------
# How steady you aim: scared in Mission 1, calm in Mission 2
# ---------------------------------------------------------------------------
def aim():
    d = actor("StoryDirector" if MISSION1 else "OffshoreDirector")
    if MISSION1:
        yield from wait(1.5)
    else:
        yield from until(lambda: prop(d, "bLanding"), 30.0)
        TL.set_variable(d, "bLanding", "False")
        d.call_method("GiveGear")
    for who, call in ((d, "PlayerFreeze"), (d, "Cinematic")):
        who.call_method(call, (False,))
    p, pc = me(), me().get_controller()
    put_me(*((at(p).x, at(p).y, at(p).z) if MISSION1 else (1120, -1300, -900)))
    if MISSION1:
        p.call_method("GivePistol")
    norm = unreal.MathLibrary.normalize_axis
    for gun, kind in ((1, "the pistol"),) if MISSION1 else ((2, "the pistol"), (3, "the rifle")):
        for fear in (0.0, 1.0):
            TL.set_variable(p, "Weapon", str(gun))
            pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0))
            p.call_method("AimStart")
            TL.set_variable(p, "Fear", str(fear))
            yield from wait(0.3)
            r0 = pc.get_control_rotation()
            shakes, log, t0 = prop(p, "FearShakes"), [], now()
            while now() - t0 < 5.0:
                TL.set_variable(p, "Fear", str(fear))
                yield
                r = pc.get_control_rotation()
                log.append((norm(r.pitch - r0.pitch), norm(r.yaw - r0.yaw)))
            up, side = [x[0] for x in log], [x[1] for x in log]
            wide, high = max(side) - min(side), max(up) - min(up)
            jump = max(max(abs(b[0] - a[0]), abs(b[1] - a[1])) for a, b in zip(log, log[1:]))
            turns = sum((b - a) * (c - b) < 0 for a, b, c in zip(up, up[1:], up[2:]))
            shakes = prop(p, "FearShakes") - shakes
            text = (f"in 5 s: {high:.2f} degrees up and down, {wide:.2f} to the sides; the biggest jump from one picture to the next "
                    f"{jump:.3f}; it changes direction {turns} times ({len(log)} pictures); the view shakes {shakes} times")
            what = f"aiming {kind}, {'very scared' if fear else 'not scared'}"
            if MISSION1:
                most = 0.35 * (0.4 + fear)
                check(f"{what}: it trembles as before", prop(p, "bAiming") and most * 0.8 < jump <= most + 0.005 and turns > len(log) * 0.4, text)
            else:
                most = 0.25 if gun == 2 else 0.15
                check(f"{what}: calm, only your breath", prop(p, "bAiming") and most * 1.5 < high < most * 2.2 and wide < most * 1.6 and jump < 0.02
                      and turns < 5 and shakes == 0, text)
            p.call_method("AimStop")


# ---------------------------------------------------------------------------
# Mission 2: the soldiers and you walk in one line (GrifinikEscort.cpp)
# ---------------------------------------------------------------------------
LINE = unreal.GrifinikEscort
told = []          # (game time, subtitle)


class Way:
    """The track, seen from above, measured here once more (not with the game's own numbers)."""
    def __init__(self, points):
        self.p = [(q.x, q.y) for q in points]
        self.s = [0.0]
        for a, b in zip(self.p, self.p[1:]):
            self.s.append(self.s[-1] + math.dist(a, b))
        self.long = self.s[-1]

    def of(self, q):
        """(how far along, how far beside)"""
        best = (0.0, 1e9)
        for (a, b, s0) in zip(self.p, self.p[1:], self.s):
            long = math.dist(a, b)
            t = max(0.0, min(long, ((q.x - a[0]) * (b[0] - a[0]) + (q.y - a[1]) * (b[1] - a[1])) / long))
            d = math.dist((q.x, q.y), (a[0] + (b[0] - a[0]) * t / long, a[1] + (b[1] - a[1]) * t / long))
            if d < best[1]:
                best = (s0 + t, d)
        return best

    def point(self, s):
        for (a, b, s0) in zip(self.p, self.p[1:], self.s):
            long = math.dist(a, b)
            if s <= s0 + long or b == self.p[-1]:
                t = (s - s0) / long
                return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t

    def ahead(self, q, turn=0.0):
        """The direction along the track at q (turn: 90 = to the right of it, 180 = back)."""
        s = self.of(q)[0]
        x, y = self.point(min(self.long, s + 70.0))
        a = math.atan2(y - q.y, x - q.x) if turn == 0.0 else math.atan2(y - self.point(s)[1], x - self.point(s)[0])
        a += math.radians(turn)
        return math.cos(a), math.sin(a)


def line_state():
    return LINE.get_line(me())


def listen():
    s = str(prop(me().get_controller().get_hud(), "SubtitleText"))
    if s and (not told or told[-1][1] != s):
        told.append((now(), s))


def push(way, turn, sec, pace=SPRINT):
    """Keys held for a while, in a direction of the track. Returns what happened."""
    start, end = at(me()), now() + sec
    s0, seen = way.of(start)[0], {"beside": 0.0, "speed": 0.0, "back": 0.0, "near": 1e9, "near_b": 1e9, "jerk": 0.0}
    last, t0 = start, now()
    while now() < end:
        walk(*way.ahead(at(me()), turn), pace)
        yield
        listen()
        q = at(me())
        s, beside = way.of(q)
        seen["beside"] = max(seen["beside"], beside)
        if now() - t0 > 0.7:       # (from a run into the line's pace)
            seen["speed"] = max(seen["speed"], me().get_velocity().length())
        seen["back"] = max(seen["back"], s0 - s)
        seen["near"] = min(seen["near"], d2(q, at(actor("Escort_Front"))))
        seen["near_b"] = min(seen["near_b"], d2(q, at(actor("Escort_Back"))))
        seen["jerk"] = max(seen["jerk"], d2(q, last))
        last = q
    return {k: round(v, 1) for k, v in seen.items()}


def along(way, done, sec, log, both, pace=WALK):
    """Walks with the line until done(). log: (your way, theirs, all three sideways) every 0.1 s."""
    a, b, end, nxt = actor("Escort_Front"), actor("Escort_Back"), now() + sec, 0.0
    while now() < end and not done():
        walk(*way.ahead(at(me())), pace)
        yield
        listen()
        if now() >= nxt:
            nxt = now() + 0.1
            m, f, r = (way.of(at(x)) for x in (me(), a, b))
            log.append((m[0], f[0], r[0] if both else None, m[1], f[1], r[1] if both else 0.0))
    return done()


def in_step(name, log, both, skip=30):
    """The order and the gaps, once everybody is on the way."""
    some = [x for x in log[skip:]]
    if len(some) < 10:
        check(f"{name}: long enough to look at the line", False, len(log))
        return
    front = sorted(f - m for m, f, *_ in some)
    check(f"{name}: the soldier in front stays ahead of you, 1.5 to 3.6 m", 150 < front[0] and front[-1] < 365, (round(front[0]), round(front[-1])))
    if both:
        rear = sorted(m - r for m, _f, r, *_ in some)
        check(f"...the other one behind you, 1.5 to 3.2 m", 150 < rear[0] and rear[-1] < 320, (round(rear[0]), round(rear[-1])))
    side = [round(max(x[i] for x in some)) for i in (3, 4, 5)]
    check(f"...all on one track (nobody more than 60 cm beside it)", max(side) < 60, side)


def tries(name, way, both, sec=2.2, on=3.0):
    """Trying to run off to every side. (on: not longer than the way that is left: at its end you are free)"""
    for turn, where in ((-90.0, "left"), (90.0, "right")):
        got = yield from push(way, turn, sec)
        check(f"{name}: running off to the {where}: you stay within a metre of the track, at a walk", got["beside"] < 106 and got["speed"] < 180 and got["jerk"] < 25, got)
        yield from push(way, 0.0, 0.9, WALK)
    got = yield from push(way, 180.0, sec + 0.6)
    check(f"{name}: running back: no further than 1.6 m", got["back"] < 160 and got["speed"] < 180, got)
    if both:
        check("...and the soldier behind you is not run over", got["near_b"] > touch(actor("Escort_Back")) - 6, got["near_b"])
    got = yield from push(way, 0.0, on)
    check(f"{name}: running ahead: you don't pass the soldier in front", got["near"] > 95 and got["speed"] < 180, got)


def free_here(name, ux, uy, sec=1.6):
    """Not in the line: you may walk and run where you like."""
    check(f"{name}: you are free again", not LINE.in_line(me()))
    p = at(me())
    yield from until(lambda: walk(ux, uy, SPRINT), sec)
    check("...you can run there", d2(p, at(me())) > 230, round(d2(p, at(me()))))


def line(refused=False):
    d, a, b = actor("OffshoreDirector"), actor("Escort_Front"), actor("Escort_Back")
    yield from until(lambda: prop(d, "bLanding"), 30.0)
    GS.set_global_time_dilation(world(), 6.0)
    yield from until(lambda: prop(d, "bLanded") and not prop(me(), "bFrozen"), 90.0)
    GS.set_global_time_dilation(world(), 1.0)
    check("you refused the call" if refused else "you answered the call", bool(prop(d, "bRefused")) == refused)
    put_me(-1150, 25, 100)
    yield from until(lambda: listen() or LINE.in_line(me()), 26.0)
    text = str(prop(me().get_controller().get_hud(), "ObjectiveText"))
    check("on the deck the line starts, and the objective says so", LINE.in_line(me()) and "stay in line" in text, text)
    spot = at(me())
    yield from wait(1.0)
    check("...nothing moves you by itself", d2(at(me()), spot) < 1.0, round(d2(at(me()), spot), 1))

    # ---- over the deck
    way, log = Way([at(a)] + list(prop(d, "RouteDeck"))), []
    yield from along(way, lambda: way.of(at(me()))[0] > 900, 14.0, log, True)
    in_step("the deck", log, True)
    yield from tries("the deck", way, True)
    # you stand still
    p, t0, n0 = at(me()), now(), len(told)
    yield from until(listen, 5.0)
    check("you stand: the soldier in front waits and looks at you", prop(a, "bPaused") and d2(at(a), p) < 480, round(d2(at(a), p)))
    q = at(b)
    yield from until(listen, 1.0)
    check("...the one behind you waits too, close behind you", d2(at(b), q) < 1 and 60 < d2(at(b), p) < 260, (round(d2(at(b), q), 1), round(d2(at(b), p))))
    want = "Move. Stay in line." if refused else "Keep moving, doctor. Stay in line."
    calls = lambda: [round(t - t0, 1) for t, s in told if want in s]
    yield from until(lambda: listen() or calls(), 16.0)
    check(f"...then: '{want}'", len(calls()) == 1 and calls()[0] > 7.0, calls())
    yield from until(listen, 10.0)
    check("...only once", len(calls()) == 1, calls())
    log = []
    yield from along(way, lambda: prop(d, "Stage") >= 3, 40.0, log, True, SPRINT)
    text = " | ".join(s for _t, s in told)
    check("in the line to the elevator, and down", prop(d, "Stage") >= 3 and at(me()).z < -500, prop(d, "Stage"))
    for words in (("Walk. I'm right behind you", "never lowers", "Eyes front") if refused else ("Stay between us", "You think the storm cares", "Don't mind them")) + ("Elevator's inside",):
        check(f"...no talk is lost: '{words}'", words in text)

    # ---- the corridor
    here = [round(at(x).x) for x in (a, me(), b)]
    check("down there everybody is in line at once: he, you, the other one", here[0] < here[1] < here[2] and here[2] - here[0] < 420, here)
    way, log = Way([V(1545, 0, 0)] + list(prop(d, "RouteCorridor")) + [list(prop(d, "HallAside"))[0]]), []
    yield from along(way, lambda: way.of(at(me()))[0] > 560, 9.0, log, True)
    in_step("the corridor", log, True, 20)
    yield from tries("the corridor", way, True, 1.8)
    log = []
    yield from along(way, lambda: prop(d, "bInHall"), 25.0, log, True)
    check("...into the hall, the soldier with you", prop(d, "bInHall"), at(me()))
    yield from wait(0.3)
    yield from free_here("the General's hall", 0.0, -1.0)
    yield from wait(5.0)
    post = prop(d, "EscortBPost")
    check("...the soldier behind you takes his post", d2(at(b), post) < 40, round(d2(at(b), post)))

    # ---- to the armory: the soldier alone, and you start far from the track (the talk with the General is left out)
    TL.set_variable(d, "bGreetDone", "False")
    v = at(actor("Villain"))
    spot = next((v.x + x, v.y + y) for x, y in ((330, 0), (300, 160), (300, -160), (250, 250)) if open_way(v.x + x, v.y + y, -900, 1, 0, 120))
    put_me(*spot, -900)
    TL.set_variable(d, "Stage", "6")
    d.call_method("LineGo", (prop(d, "RouteArmory"), False))
    way = Way([at(a)] + list(prop(d, "RouteArmory")))
    beside, width = line_state()[-4:-2]
    check("to the armory you start outside the strip: it is as wide as you are away", way.of(at(me()))[1] > 110 and width > beside + 100, (round(beside), round(width)))
    yield from wait(0.6)
    check("...and does not pull you in", d2(at(me()), V(*spot, 0)) < 1.0)
    log = []
    ok = yield from along(way, lambda: way.of(at(me()))[1] < 60 and way.of(at(me()))[0] > 250, 14.0, log, False)
    check("...you get into the line by walking", ok, tuple(round(x) for x in way.of(at(me()))))
    yield from tries("to the armory", way, False, 1.8)
    log = []
    yield from along(way, lambda: prop(d, "Stage") >= 7, 20.0, log, False)
    yield from free_here("at the armory", 1.0, 0.0)
    put_me(700, -450, -900)
    yield from wait(0.3)
    yield from free_here("in the armory", 1.0, 0.0, 1.2)

    # ---- back to the elevator
    TL.set_variable(d, "bArmoryDone", "True")
    if actor("Armory_Block"):
        actor("Armory_Block").set_actor_enable_collision(False)
    put_me(1120, -1300, -900)
    yield from wait(0.3)
    check("at the firing range: no line", not LINE.in_line(me()))
    put_me(700, -260, -900)
    yield from until(lambda: walk(0.0, 1.0, WALK) or LINE.in_line(me()), 5.0)
    check("out of the armory: the soldier takes you back, in line", LINE.in_line(me()) and prop(d, "Stage") == 8, prop(d, "Stage"))
    way, log = Way([at(a)] + list(prop(d, "RouteToLift"))), []
    ok = yield from along(way, lambda: way.of(at(me()))[1] < 60 and way.of(at(me()))[0] > 420, 9.0, log, False)
    check("...you start beside him, and he gets ahead of you", ok and way.of(at(a))[0] > way.of(at(me()))[0] + 100, (round(way.of(at(a))[0]), round(way.of(at(me()))[0])))
    yield from tries("to the elevator", way, False, 1.4)
    log = []
    yield from along(way, lambda: prop(d, "Stage") >= 10, 30.0, log, False, SPRINT)
    check("...up again", prop(d, "Stage") >= 10 and at(me()).z > -300, prop(d, "Stage"))

    # ---- to the hangar
    way, log = Way([V(1545, 0, 0)] + list(prop(d, "RouteHangar"))), []
    yield from along(way, lambda: way.of(at(me()))[0] > 620, 9.0, log, False)
    in_step("to the hangar", log, False, 20)
    yield from tries("to the hangar", way, False, 1.4, 0.8)
    yield from along(way, lambda: prop(d, "Stage") >= 11, 20.0, log, False)
    put_me(800, 960, 100)
    yield from wait(0.3)
    yield from free_here("in the hangar", -1.0, 0.0)
    note("said: " + " | ".join(f"{s[:60]}" for _t, s in told))
    note(f"let through: front {MAN.times_let_through(a)}, back {MAN.times_let_through(b)}; aside: {MAN.times_aside(a)}, {MAN.times_aside(b)}")


def no_pistol():
    """You left the dead guard's pistol where it was in Mission 1: nobody asks you for one."""
    d, a, lib = actor("OffshoreDirector"), actor("Escort_Front"), unreal.GrifinikProgressLibrary
    yield from until(lambda: prop(d, "bLanding"), 30.0)
    check("a save that says nothing about it: you have the pistol", prop(d, "bOldPistol") and 6 in list(prop(me(), "Items")) and prop(me(), "Weapon") == 1,
          (prop(d, "bOldPistol"), list(prop(me(), "Items")), prop(me(), "Weapon"), lib.has_story_flag(world(), "pistol_missed")))
    d.call_method("LosePistol")
    TL.set_variable(d, "bHandedOver", "False")
    lib.set_story_flag(world(), "pistol_missed", True)
    d.call_method("BringPistol")
    check("a save that says you never took it: you have none", not prop(d, "bOldPistol") and 6 not in list(prop(me(), "Items")) and prop(me(), "Weapon") == 0)
    lib.set_story_flag(world(), "pistol_missed", False)
    GS.set_global_time_dilation(world(), 6.0)
    yield from until(lambda: prop(d, "bLanded") and not prop(me(), "bFrozen"), 90.0)
    GS.set_global_time_dilation(world(), 1.0)
    put_me(-1150, 25, 100)
    held, t0 = 0, now()
    while now() - t0 < 12.0 and not LINE.in_line(me()):
        yield
        listen()
        held += bool(prop(me(), "bFrozen"))
    text = " | ".join(s for _t, s in told)
    check("...no scene and no word about a pistol, you walk in line at once", LINE.in_line(me()) and not held and "pistol" not in text and not prop(d, "bHandedOver"),
          (round(now() - t0, 1), held, text[:160]))


def finish():
    ctx["phase"] = "done"
    watchman.report(check)
    unreal.unregister_slate_post_tick_callback(ctx["handle"])
    good = sum(r[0] == "PASS" for r in results)
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(f"PASSED {good} / {len(results)}   ({PHASE}, {time.time() - ctx['started']:.0f} s)\n\n")
        f.writelines(f"{r[0]}  {r[1]}  {r[2]}\n" for r in results)
        f.write("\n" + "\n".join(notes) + "\n")
    unreal.log(f"[PeopleTest] finished: {good}/{len(results)} passed")
    try:
        LES.editor_request_end_play()
        ctx["director"].set_editor_property("DebugStart", 0)
        if PHASE.startswith(("line", "hand_over")):
            ctx["director"].set_editor_property("PhoneOverride", 0)
    except Exception:  # noqa: BLE001
        pass
    SL.quit_editor()


def tick(_dt):
    if ctx["phase"] == "done":
        return
    try:
        t = time.time()
        if t - ctx["started"] > TIMEOUT:
            check("test finished in time", False)
            finish()
        elif ctx["phase"] == "load":
            ctx["phase"] = "loading"
            LES.load_level(MAP)
            name = "StoryDirector" if MISSION1 else "OffshoreDirector"
            d = [a for a in EAS.get_all_level_actors() if a.get_actor_label() == name][0]
            ctx["director"] = d
            if PHASE.startswith(("line", "hand_over")):
                d.set_editor_property("PhoneOverride", 2 if PHASE.endswith("refused") else 1)
            elif PHASE not in ("squad", "aim1", "aim2", "no_pistol", "climb"):
                d.set_editor_property("DebugStart", 2 if MISSION1 else 3)   # only for this test, the level is not saved
            LES.editor_request_begin_play()
            ctx["phase"] = "wait"
        elif ctx["phase"] == "wait":
            if LES.is_in_play_in_editor() and world() is not None and me() is not None:
                ctx["phase"], ctx["gen"] = "run", {"mission1": mission1, "chase": mission1, "mission2": mission2, "squad": squad, "aim1": aim, "aim2": aim, "no_pistol": no_pistol, "line": line,
                                                              "line_refused": lambda: line(True), "hand_over": hand_over, "hand_over_refused": lambda: hand_over(True), "climb": climb}[PHASE]()
        elif ctx["phase"] == "run":
            next(ctx["gen"])
    except StopIteration:
        finish()
    except Exception:
        check("test harness", False, " | ".join(traceback.format_exc().splitlines()[-4:]))
        finish()


ctx["handle"] = unreal.register_slate_post_tick_callback(tick)
