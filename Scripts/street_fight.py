"""The fight you see from the school's window in Mission 3 (GrifinikStreetFight.cpp): Kade, Mira and Lukas stand back to back
behind a few barriers in front of the school, about thirty Watchers all round them, and Ash shoots from a roof far away.

Everybody's place is plain data in here, checked against the gray city of city_plan.py. build_city.py calls place().
    python Scripts/street_fight.py                checks it without Unreal: does everybody stand free, can they run, do you see
                                                  them from the window, does no shot hit one of the three, is your way free
Before it in Unreal: import_characters -Phase "Enemy,Squad,Mira", import_watchers_vehicles -Phase EnemyTruck, build_fx. Its
glow material needs a renderer, once: run_build.ps1 build_city -WithRHI -Offscreen.
"""

import ast
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import city_plan  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = "City/StreetFight"

# ------------------------------------------------------------------------------------------------ where everything is (cm)
# what they hide behind: it stands there always, also after the fight. (name, kind, x, y, height from the ground, size, yaw)
BARRIER = (260.0, 46.0, 98.0)
COVERS = [("Barrier", "Wall", 57925, 470, 0, BARRIER, 86), ("Barrier", "Wall", 58045, 292, 0, BARRIER, -22),
          ("Barrier", "Wall", 58330, 262, 0, BARRIER, 4), ("Wreck", "Vehicle", 58130, 735, 0, (430.0, 180.0, 80.0), -7),
          ("Wreck", "Vehicle", 58110, 737, 80, (220.0, 160.0, 60.0), -7),
          # the Watchers'
          ("Barrier", "Wall", 57000, 330, 0, BARRIER, 97), ("Barrier", "Wall", 56970, -430, 0, BARRIER, 80),
          ("Barrier", "Wall", 57640, 1120, 0, BARRIER, 8), ("Wreck", "Vehicle", 57880, -1290, 0, (430.0, 180.0, 80.0), 12),
          ("Wreck", "Vehicle", 57900, -1286, 80, (220.0, 160.0, 60.0), 12)]
# the Watchers' trucks: only there while you watch (x, y, yaw of the nose, where the gun on the roof aims)
TRUCKS = [(56150, -330, 3, (57925, 400, 40)), (57330, -1500, 92, (58010, 250, 40))]

KADE, MIRA, LUKAS = 1, 2, 3
OURS = [(KADE, (58045, 470)), (MIRA, (58175, 385)), (LUKAS, (58190, 545))]
# what the Watchers shoot at: the outer sides of the barriers and of the wreck, and the street in front of them
AT_US = {"W": ((57902, 380, 55), (57902, 470, 70), (57902, 555, 45), (57760, 430, 2)),
         "N": ((57985, 284, 60), (58060, 262, 75), (58290, 236, 62), (58380, 243, 45), (58180, 150, 2)),
         "S": ((57990, 845, 50), (58080, 834, 62), (58230, 815, 55), (57960, 940, 2)),
         "SW": ((57902, 540, 60), (57915, 765, 50), (57800, 690, 2)), "E": ((58425, 250, 60), (58340, 240, 70), (58470, 200, 2))}
# what the three shoot at: always past the Watchers, into what stands beside them
AT_THEM = {KADE: ((57020, 300, 70), (56995, 380, 85), (56700, -210, 90), (56990, 720, 2)),
           MIRA: ((56990, -480, 60), (57800, -1205, 60), (57960, -1180, 50), (57400, -900, 2)),
           LUKAS: ((57650, 1500, 168), (57380, 1480, 165), (57860, 1500, 170))}

# the Watchers who stand: (x, y, which side of our three he shoots at)
STAND = [(56890, 255, "W"), (56755, 604, "W"), (56930, 530, "W"), (56850, -360, "W"), (56870, -500, "W"), (56866, 21, "W"),
         (57110, -690, "N"), (57409, -773, "N"), (57687, -1177, "N"), (57473, -940, "N"), (57939, -1088, "N"), (57783, -1101, "N"),
         (58430, -980, "E"), (58560, -900, "E"), (56942, 1261, "SW"), (57150, 990, "SW"), (57376, 1267, "SW"), (57560, 1215, "S"),
         (57740, 1225, "S"), (57920, 1150, "S")]
# who runs from one cover to the next, and back: (the places, which side he shoots at from each)
RUN = [(((56994, -612), (57330, -560), (57640, -760)), ("W", "N", "N")), (((57060, 640), (57420, 800)), ("W", "SW")),
       (((58220, -1060), (57640, -930)), ("N", "N")), (((56720, 120), (57100, 60)), ("W", "W")),
       (((57174, 738), (57730, 1010)), ("SW", "S"))]
# who lies there from the beginning: (x, y, where he looked, in degrees)
DEAD = [(57675, 40, 40), (57390, -330, 20), (57700, -520, 60), (57510, 526, 170), (58330, -560, 110)]

SNIPER = (45900, -900, 3285)                     # Ash lies on this roof (House295), 120 m away
VICTIMS = [2, 5, 1]                      # in this order, of STAND: two while you stand at the window, one later (the others are behind a roof for her)

# ------------------------------------------------------------------------------------------------ how big they are
MUZZLE = (81.0, 15.2, 148.0)                     # ahead of his middle, to his right, up (the rifle in the aiming pose)
TRUCK = (38.5, 470.0 * 2, 362.0, 491.0)          # its middle ahead of its origin, length, width, height (SM_EnemyTruck_Body)
TRUCK_GUN = (-68.0, 0.0, 368.0, 212.0)           # the gun's axis, and how long it is
SCALES = {KADE: 1.03, MIRA: 0.97, LUKAS: 1.0}    # (build_offshore.py)
BODY = 42.0                                      # so much room everybody needs round them
EYE = (60853.0, 413.0, 545.0)                    # your eyes at the window (GrifinikRescue.cpp), measured in the game
SHOWN_ABOVE, GONE_BELOW = 220.0, 180.0           # your feet on the stairs: from nowhere between the floors you see the street


# ------------------------------------------------------------------------------------------------ looking and measuring
def box_of(x, y, z, size, yaw):
    a = math.radians(yaw)
    return {"name": "", "c": (x, y, z + size[2] / 2), "s": size, "cs": (math.cos(a), math.sin(a)), "yaw": yaw, "pitch": 0.0, "roll": 0.0,
            "z": (z, z + size[2])}


def covers():
    return [dict(box_of(x, y, z, size, yaw), name=name, kind=kind) for name, kind, x, y, z, size, yaw in COVERS]


def trucks():
    out = []
    for x, y, yaw, _ in TRUCKS:
        a = math.radians(yaw)
        out.append(dict(box_of(x + TRUCK[0] * math.cos(a), y + TRUCK[0] * math.sin(a), 0, TRUCK[1:], yaw), name="Truck"))
    return out


def solid(boxes):
    """What can hide or stop something (not the ground)."""
    return [b for b in boxes if not b["name"].startswith(("Ground", "Plot", "Street_", "Place_"))]


def beside(boxes, x0, y0, x1, y1):
    """Only what stands in this part of the city."""
    out = []
    for b in boxes:
        r = math.hypot(*b["s"][:2]) / 2
        if x0 - r < b["c"][0] < x1 + r and y0 - r < b["c"][1] < y1 + r:
            out.append(b)
    return out


def meets(p, q, boxes):
    """(how far on the way from p to q, 0 to 1, the box) where the first box is, or None."""
    first = None
    d = [b - a for a, b in zip(p, q)]
    for b in boxes:
        (cx, cy, cz), (sx, sy, sz), (c, s) = b["c"], b["s"], b["cs"]
        o = p[0] - cx, p[1] - cy, p[2] - cz
        t0, t1 = 0.0, 1.0
        for at, v, half in ((o[0] * c + o[1] * s, d[0] * c + d[1] * s, sx / 2), (-o[0] * s + o[1] * c, -d[0] * s + d[1] * c, sy / 2),
                            (o[2], d[2], sz / 2)):
            if abs(v) < 1e-9:
                if abs(at) > half:
                    t1 = -1.0
                continue
            a, z = sorted(((-half - at) / v, (half - at) / v))
            t0, t1 = max(t0, a), min(t1, z)
        if t0 < t1 and (first is None or t0 < first[0]):
            first = t0, b
    return first


def off_line(m, p, q):
    """How near the line from p to q comes to somebody at m (on the map)."""
    d = q[0] - p[0], q[1] - p[1]
    t = max(0.0, min(1.0, ((m[0] - p[0]) * d[0] + (m[1] - p[1]) * d[1]) / max(d[0] ** 2 + d[1] ** 2, 1e-9)))
    return math.dist(m[:2], (p[0] + d[0] * t, p[1] + d[1] * t))


def yaw_to(p, q):
    return math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))


def muzzle(at, target, scale=1.0):
    a = math.radians(yaw_to(at, target))
    f, r, u = (v * scale for v in MUZZLE)
    return at[0] + f * math.cos(a) - r * math.sin(a), at[1] + f * math.sin(a) + r * math.cos(a), u


def truck_gun(x, y, yaw, aim):
    """Where the barrel of a truck's gun ends."""
    a = math.radians(yaw)
    gx, gy = x + TRUCK_GUN[0] * math.cos(a), y + TRUCK_GUN[0] * math.sin(a)
    b = math.radians(yaw_to((gx, gy), aim))
    return gx + TRUCK_GUN[3] * math.cos(b), gy + TRUCK_GUN[3] * math.sin(b), TRUCK_GUN[2]


def fighters():
    """Everybody, as the game gets them: who (0: a Watcher, 1 to 3: ours, -1: the gun of a truck), their places, their targets (as
    many for each place), dead: lies there from the beginning, yaw: where they look at first."""
    out = []
    for who, at in OURS:
        out.append({"who": who, "places": [at], "targets": [list(AT_THEM[who])], "dead": False, "scale": SCALES[who]})
    for x, y, side in STAND:
        out.append({"who": 0, "places": [(x, y)], "targets": [list(AT_US[side])], "dead": False, "scale": 1.0})
    for places, sides in RUN:
        few = min(len(AT_US[s]) for s in sides)
        out.append({"who": 0, "places": list(places), "targets": [list(AT_US[s][:few]) for s in sides], "dead": False, "scale": 1.0})
    for x, y, yaw in DEAD:
        out.append({"who": 0, "places": [(x, y)], "targets": [], "dead": True, "yaw": yaw, "scale": 1.0})
    for x, y, yaw, aim in TRUCKS:
        out.append({"who": -1, "places": [truck_gun(x, y, yaw, aim)], "targets": [[aim]], "dead": False, "scale": 1.0})
    for f in out:
        f.setdefault("yaw", yaw_to(f["places"][0], f["targets"][0][0]) if f["targets"] else 0.0)
    return out


def victims():
    """The sniper's next ones, as numbers of fighters()."""
    return [len(OURS) + i for i in VICTIMS]


def falls_to(at, yaw, hit):
    """Where he lies when a shot comes from `hit`: the animations carry him about 2 m away from it."""
    turn = (yaw_to(at, hit) - yaw + 180.0) % 360.0 - 180.0
    away = math.radians(yaw + (180.0 if abs(turn) < 45 else 0.0 if abs(turn) > 135 else -90.0 if turn > 0 else 90.0))
    return at[0] + 190.0 * math.cos(away), at[1] + 190.0 * math.sin(away)


def seen(at, boxes, eye=EYE, high=(165.0, 120.0, 70.0)):
    """How much of somebody you see from the window: 0 to 1."""
    return sum(meets(eye, (at[0], at[1], z), boxes) is None for z in high) / len(high)


def on_screen(p, eye=EYE, yaw=180.0):
    """Where a point is in a picture of 1600 x 900 (90 degrees wide, looking level)."""
    a = math.radians(yaw)
    dx, dy = p[0] - eye[0], p[1] - eye[1]
    far, right = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
    return 800.0 + 800.0 * right / far, 450.0 - 800.0 * (p[2] - eye[2]) / far


# ------------------------------------------------------------------------------------------------ the check
def check(say=print):
    """Is everybody where they can be? -> what is wrong"""
    if not city_plan.boxes:
        city_plan.build()
    wrong, everybody = [], fighters()
    people = [f for f in everybody if f["who"] >= 0]
    city = beside(solid(city_plan.boxes), 53000, -3600, 64300, 3700)
    now = city + covers() + trucks()
    walker = city_plan.Walker([dict(b) for b in now])
    def bad(text):
        wrong.append(text)

    def called(f):
        return f"{('a Watcher', 'Kade', 'Mira', 'Lukas')[f['who']]} at {tuple(round(v) for v in f['places'][0])}"

    for f in people:
        for p in f["places"]:
            if not walker.free(*p, BODY):
                bad(f"{called(f)} stands in {[b['name'] for b in walker.near(*p, BODY)]} at {p}")
        for p, q in zip(f["places"], f["places"][1:]):
            if not walker.line(p, q):
                bad(f"{called(f)} can't run from {p} to {q}")
            for g in people:
                if g is not f and not g["dead"] and len(g["places"]) == 1 and off_line(g["places"][0], p, q) < 75.0:
                    bad(f"{called(f)} runs into {called(g)}")
        for g in people:
            if g is not f and not f["dead"] and min(math.dist(p, q) for p in f["places"] for q in g["places"]) < (60.0 if g["dead"] else 95.0):
                bad(f"{called(f)} stands in {called(g)}")
    fallen = [(f, falls_to(f["places"][0], f["yaw"], (*f["places"][0][:1], f["places"][0][1], 0)) if False else
               (f["places"][0][0] + 190.0 * math.cos(math.radians(f["yaw"])), f["places"][0][1] + 190.0 * math.sin(math.radians(f["yaw"]))))
              for f in people if f["dead"]]
    fallen += [(everybody[i], falls_to(everybody[i]["places"][0], everybody[i]["yaw"], SNIPER)) for i in victims()]
    for f, to in fallen:
        if not walker.line(f["places"][0], to):
            bad(f"{called(f)} falls into something")
    say(f"{len(people)} people: {sum(f['who'] == 0 and not f['dead'] for f in people)} Watchers stand, {sum(f['dead'] for f in people)} are dead; "
        f"everybody stands free, every run is free" + ("" if not wrong else f", except: {len(wrong)}"))

    # ---- what you see from the window
    places = [(f, p) for f in people for p in (f["places"] if not f["dead"] else [])]
    hidden = []
    for f, p in places:
        part = seen(p, now)
        x, y = on_screen((*p, 90.0))
        say(f"  {('Watcher', 'Kade', 'Mira', 'Lukas')[f['who']]:8}{str(tuple(round(v) for v in p)):16} {math.dist(p, EYE[:2]) / 100:3.0f} m away, seen {part * 100:3.0f} %, "
            f"in the picture at {x:4.0f}, {y:3.0f}")
        if part < 0.6:
            why = meets(EYE, (*p, 120.0), now)
            hidden.append((f, p, why[1]["name"] if why else "its lower half"))
    for f, p, why in hidden:
        bad(f"{called(f)}: at {p} you don't see him from the window ({why})")
    for f, to in fallen:
        if meets(EYE, (*to, 25.0), now):
            bad(f"{called(f)} dies at ({to[0]:.0f}, {to[1]:.0f}), behind something")
    say(f"from the window you see {len(places) - len(hidden)} of {len(places)} places")

    # ---- the shots: nobody is hit, and every shot ends at its target
    ours, n = [(f["who"], f["places"][0]) for f in people if f["who"] > 0], 0
    for f in everybody:
        for i, p in enumerate(f["places"]):
            for t in f["targets"][i] if f["targets"] else ():
                start, n = muzzle(p, t, f["scale"]) if f["who"] >= 0 else p, n + 1
                if f["who"] <= 0:
                    near = min(off_line(at, start, t) for _, at in ours)
                    if near < 45.0:
                        bad(f"a shot from {p} to {t} goes {near:.0f} cm past one of the three")
                hit = meets(start, t, now if f["who"] >= 0 else city + covers())          # (the gun stands on its own truck)
                long = math.dist(start, t)
                if hit and hit[0] * long < long - 45.0:
                    bad(f"a shot from {p} to {t} hits {hit[1]['name']} {long * (1 - hit[0]):.0f} cm before it")
                for g in people:
                    if g is not f and not g["dead"] and g["who"] == 0:
                        for q in g["places"]:
                            if off_line(q, start, t) < 32.0 and f["who"] >= 0:
                                bad(f"a shot from {p} to {t} goes through the Watcher at {q}")
    far = beside(solid(city_plan.boxes), 44000, -4200, 58000, 2400)
    for i in victims():
        at = everybody[i]["places"][0]
        hit = meets((*SNIPER[:2], SNIPER[2] + 20.0), (*at, 130.0), far + covers() + trucks())
        if hit:
            bad(f"Ash can't hit the Watcher at {at}: {hit[1]['name']} is in the way")
    say(f"{n} lines of fire: none meets one of the three" + ("" if not [w for w in wrong if "three" in w] else " EXCEPT SOME"))

    # ---- your way: the chase, the way to the hospital and every other way stay free of what stands there always
    for name, way in city_plan.tours.items():
        room = 210.0 if name == "Chase" else 120.0           # (beside the chase there must be room for the monster too)
        for b in covers():
            r = math.hypot(*b["s"][:2]) / 2
            for p, q in zip(way, way[1:]):
                if off_line(b["c"], p, q) > r + room:
                    continue
                n = int(math.dist(p[:2], q[:2]) // 20) + 1
                if any(near_box(b, p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) < room for i in range(n + 1)):
                    bad(f"{b['name']} at {b['c'][:2]} stands in the way: {name}")
                    break

    # ---- from where you see the street while the fight comes and goes: from nowhere on the stairs
    stairs = [(x, y, z) for y in (-3475.0, 3315.0) for z, x in ((z, 61393.0 + 660.0 * z / 380.0) for z in range(int(GONE_BELOW) - 100, int(SHOWN_ABOVE) + 120, 20))]
    goals = [(*p, z) for f in people for p in f["places"] for z in (60.0, 170.0)] + [(b["c"][0], b["c"][1], 470.0) for b in trucks()]
    for x, y, z in stairs:
        if any(meets((x, y, z + 165.0), g, city) is None for g in goals):
            bad(f"on the stairs at ({x:.0f}, {y:.0f}, {z:.0f}) you would see the fight come or go")
    return wrong


def near_box(b, x, y):
    """How far a point is from a box (on the map)."""
    c, s = b["cs"]
    dx, dy = x - b["c"][0], y - b["c"][1]
    return math.hypot(max(abs(dx * c + dy * s) - b["s"][0] / 2, 0.0), max(abs(-dx * s + dy * c) - b["s"][1] / 2, 0.0))


# ------------------------------------------------------------------------------------------------ into the level
def clear(d):
    """city_dress.py: takes away what it has put where somebody of the fight stands or runs, and puts the barriers and the wrecks there."""
    spots = [(*p, 75.0) for f in fighters() if f["who"] >= 0 for p in f["places"]]
    for f in fighters():
        for p, q in zip(f["places"], f["places"][1:]):
            n = int(math.dist(p[:2], q[:2]) // 60) + 1
            spots += [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n, 75.0) for i in range(n + 1)]
    spots += [(at[0] + 190.0 * math.cos(math.radians(f["yaw"])), at[1] + 190.0 * math.sin(math.radians(f["yaw"])), 75.0)
              for f in fighters() if f["dead"] for at in f["places"]]
    stand = covers() + trucks()
    half = {"Car": 235.0, "Tree": 60.0, "Kiosk": 170.0, "BusStop": 200.0, "Bench": 100.0, "Dumpster": 105.0}

    def away(mesh, x, y):
        r = next((v for k, v in half.items() if mesh.startswith(k)), 60.0)
        return any(math.hypot(x - a, y - b) < r + c for a, b, c in spots) or any(near_box(b, x, y) < r + 15.0 for b in stand)
    gone = set()
    for (mesh, _wall, group), rows in d.items.items():
        if group in ("Street", "Cars", "Trees", "Poles", "Camp") and mesh not in ("Band", "Line"):
            keep = [v for v in rows if not (55500 < v[0] < 59000 and -2100 < v[1] < 1700 and away(mesh, v[0], v[1]))]
            gone |= {(round(v[0]), round(v[1])) for v in rows} - {(round(v[0]), round(v[1])) for v in keep}
            rows[:] = keep
    d.posts[:] = [q for q in d.posts if not any(abs(q[0] - x) < 90 and abs(q[1] - y) < 90 for x, y in gone)]
    for name, _kind, x, y, z, size, yaw in COVERS:
        if name == "Barrier":
            d.put("Jersey", x, y, 0.5, yaw, (size[0] / 300.0, size[1] / 60.0, size[2] / 90.0), group="Cars")
            d.posts.append((x, y, size[2] / 2, *size, yaw))
        elif z == 0:
            d.put("Env:CarWreck_A" if x % 20 else "Env:CarWreck_B", x, y, 1.5, yaw, group="Cars")
            d.posts.append((x, y, 78.0, 420.0, 180.0, 156.0, yaw))


def plan_lines():
    """fighters() as the lines that GrifinikStreetFight.cpp reads."""
    def points(some):
        return ";".join(",".join(f"{v:.1f}" for v in (*p, *(0.0,) * (3 - len(p)))) for p in some)
    return [f"{f['who']}|{f['scale']}|{f['yaw']:.1f}|{int(f['dead'])}|{points(f['places'])}|{'/'.join(points(t) for t in f['targets'])}" for f in fighters()]


def place():
    """Into the open level (build_city.py calls it): the actor with everybody's place, and the trucks."""
    import unreal

    import bo_lib as L
    import build_offshore as B
    import env_art
    import school_scene as S
    people, rifle, death = "/Game/Characters/People", "/Game/Characters/Mannequins/Anims/Rifle", "/Game/Characters/Mannequins/Anims/Death"
    parts, folder = [], FOLDER
    for i, (x, y, yaw, aim) in enumerate(TRUCKS):
        a = math.radians(yaw)
        gun = yaw_to((x + TRUCK_GUN[0] * math.cos(a), y + TRUCK_GUN[0] * math.sin(a)), aim)
        for n, (part, at, turn) in enumerate([("Body", (0, 0, 0), yaw)] + [("Wheel", (px, s * 124, 64), yaw + (0 if s < 0 else 180)) for px in (285, -152, -306) for s in (-1, 1)] +
                                             [("DoorL", (-409.5, -84, 226), yaw), ("DoorR", (-409.5, 84, 226), yaw), ("Turret", (-72, 0, 330.5), gun), ("Gun", (-68, 0, 368), gun)]):
            m = B.spawn(unreal.StaticMeshActor, (x + math.cos(a) * at[0] - math.sin(a) * at[1], y + math.sin(a) * at[0] + math.cos(a) * at[1], at[2]), turn,
                        f"FightTruck{i}_{part}{n}", folder)
            c = m.static_mesh_component
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_static_mesh(S.asset(f"/Game/Vehicles/EnemyTruck/SM_EnemyTruck_{part}"))
            c.set_collision_profile_name("NoCollision")
            m.set_actor_hidden_in_game(True)
            parts.append(m)
    x0, y0, x1, y1 = next(city_plan.rect(b) for b in city_plan.plan["buildings"] if b["name"] == "School")
    a = B.spawn(unreal.GrifinikStreetFight, (57600, 0, 0), 0.0, "StreetFight", folder)
    bodies, skins = [], []
    for name in ("Kade", "Mira", "Lukas"):
        real = L.real_body(name)
        if real is None:
            L.err(f"the fight in the street: {name} has no body (import_characters)")
            return
        bodies.append(real[0])
        skins += [real[1], L.second_material(name)]
    rel = unreal.MathLibrary.make_relative_transform(unreal.Transform(L.vec(*S.RIFLE_AT), unreal.Rotator(roll=0.0, pitch=0.0, yaw=90.0), L.vec(1, 1, 1)),
                                                     unreal.Transform(L.vec(*S.RIFLE_HAND[0]), unreal.Quat(*S.RIFLE_HAND[1]).rotator(), L.vec(1, 1, 1)))
    B.setp(a, plan=plan_lines(), victims=victims(), sniper=L.vec(*SNIPER), trucks=parts, rifle_place=rel,
           school_middle=L.vec((x0 + x1) / 2, (y0 + y1) / 2, 400), school_half=L.vec((x1 - x0) / 2, (y1 - y0) / 2, 500), shown_above=SHOWN_ABOVE, gone_below=GONE_BELOW,
           watcher_body=S.asset(f"{people}/Enemy/SKM_Enemy_v2"), watcher_rifle=S.asset(f"{people}/Enemy/SM_Enemy_Rifle"), our_bodies=bodies, our_skins=skins,
           our_rifle=env_art.art_mesh("SM_Rifle_Faction"), muzzle=L.vec(*MUZZLE), aim=S.asset(f"{rifle}/MF_Rifle_Idle_ADS"), run=S.asset(f"{rifle}/Jog/MF_Rifle_Jog_Fwd"),
           deaths=[S.asset(f"{death}/MM_Death_{n}_01") for n in ("Front", "Back", "Left", "Right")], flash_material=S.asset("/Game/Art/City/Materials/M_MuzzleFlash"),
           shot_sound=S.asset("/Game/Breakout/Audio/S_Gunshot"), fight_sound=S.asset("/Game/Breakout/Audio/S_Gunfire_Muffled"))
    a.get_editor_property("tracers").set_material(0, S.asset("/Game/Art/City/Materials/M_Tracer"))
    L.log(f"the fight in the street: {len(fighters())} places, {len(parts)} parts of trucks")


if __name__ == "__main__":
    problems = check()
    print("\n".join("WRONG: " + p for p in problems) or "all is well")
    raise SystemExit(1 if problems else 0)
