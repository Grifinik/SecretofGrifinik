"""Short play test: nobody can be walked through, and nobody blocks your way (GrifinikManners.cpp).

A robot player sprints into every kind of person from three sides, walks through doorways where somebody stands, stands in
the way of people who walk, and goes to the helicopter with the squad. It checks that you never get into anybody, that they
step aside, look at you and go back to their place, that nobody pushes you, and that nobody ends up in a wall or in
somebody else. The director's own story stands still meanwhile. Writes Saved/test_people_report.txt.

Run:  .\\Scripts\\run_build.ps1 test_people -TimeoutSec 400 -Phase mission1        (or mission2, squad, chase)
"""

import math
import os
import time
import traceback

import unreal

REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "test_people_report.txt")
PHASE = os.environ.get("BREAKOUT_PHASE", "all")
PHASE = "mission1" if PHASE == "all" else PHASE
MISSION1 = PHASE in ("mission1", "chase")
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


def squad():
    """To the helicopter with the squad, at walking pace: as fast as if you were alone, and nobody in anybody."""
    d = actor("OffshoreDirector")
    yield from until(lambda: prop(d, "bLanding"), 30.0)
    TL.set_variable(d, "bLanding", "False")
    d.call_method("StartHeli")
    yield from wait(0.2)
    d.call_method("PlayerFreeze", (False,))
    d.call_method("Cinematic", (False,))
    yield from wait(2.0)
    names = ("Kade", "Mira", "Bronn", "Teo", "Ash", "Lukas")
    people = [actor(f"Squad_{n}") for n in names]
    way = [(420, 420), (40, 590), (-420, 300), (-900, 150), (-1190, 60)]
    q = at(me())
    long = math.dist((q.x, q.y), way[0]) + sum(math.dist(p, r) for p, r in zip(way, way[1:]))
    t0, i, least, inside, frames, pairs = now(), 0, 999.0, 0, 0, {}
    while i < len(way) and now() - t0 < 60.0:
        q = at(me())
        k = math.dist((q.x, q.y), way[i])
        if k < 25:
            i += 1
            continue
        walk((way[i][0] - q.x) / k, (way[i][1] - q.y) / k, WALK)
        yield
        frames += 1
        least = min([least] + [d2(q, at(a)) for a in people])
        close = [f"{names[n]}-{names[m]}" for n in range(6) for m in range(n + 1, 6) if d2(at(people[n]), at(people[m])) < 30.0]
        inside += bool(close)
        for k in close:
            pairs.setdefault(k, round(now() - t0, 1))
    took = now() - t0
    check("the squad does not slow you down on the way to the helicopter", i == len(way) and took < long / WALK + 2.0, f"{took:.1f} s for {long / 100:.0f} m ({long / WALK:.1f} s alone)")
    check("...you never get into anybody", least > 56.0, f"closest {least:.0f} cm")
    check("...and they don't walk in each other", inside < frames * 0.03, f"{100.0 * inside / max(1, frames):.1f} % of the time {pairs or ''}")
    note("let through: " + ", ".join(f"{n} {MAN.times_let_through(a)}" for n, a in zip(names, people)))
    yield from until(lambda: prop(d, "bCanBoard"), 40.0)
    check("everybody gets into the helicopter, and you can board", prop(d, "bCanBoard"), [prop(a, "SitStage") for a in people])


def finish():
    ctx["phase"] = "done"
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
            if PHASE != "squad":
                d.set_editor_property("DebugStart", 2 if MISSION1 else 3)   # only for this test, the level is not saved
            LES.editor_request_begin_play()
            ctx["phase"] = "wait"
        elif ctx["phase"] == "wait":
            if LES.is_in_play_in_editor() and world() is not None and me() is not None:
                ctx["phase"], ctx["gen"] = "run", {"mission1": mission1, "chase": mission1, "mission2": mission2, "squad": squad}[PHASE]()
        elif ctx["phase"] == "run":
            next(ctx["gen"])
    except StopIteration:
        finish()
    except Exception:
        check("test harness", False, " | ".join(traceback.format_exc().splitlines()[-4:]))
        finish()


ctx["handle"] = unreal.register_slate_post_tick_callback(tick)
