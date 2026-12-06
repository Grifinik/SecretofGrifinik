"""Builds the graybox level /Game/Breakout/Maps/L_Breakout for Mission 1 "The Breakout".

Run it with Scripts/run_build.ps1 build_breakout  (AFTER build_fx and build_gameplay: it places those assets).
It deletes and rebuilds the whole level every time.

Top view, X = east, Y = north, 1 unit = 1 cm, walls 400 high.

WEST PART (start of the mission, hand-placed):

                 +--------+
                 |SECURITY|
   +-------------+--[  ]--+      +------+------+
   |                      |      | OBS  | GIRL |
   |        HUB      start|      |  B  ||glass||
   |   PlayerStart        +--||--+-[ ]--+-[D]--+---||--> Wing C door (x 2700) into the big facility
   |                         SEC     CORRIDOR      WING C
   |                      +--||--+-[ ]--+------+---
   +----------------------+      |STOR A|
                                 +------+

THE FACILITY (east of x 2700) is laid out on a grid of 400 x 400 cm cells, see ZONES below.
Cell (c, r) has its centre at x = 2900 + 400c, y = 4000 - 400r. Row 10 is the corridor at y = 0.

  r0-4   RESEARCH LAB (c13-18); the corridor on row 2 runs through it
  r5-8   SERVER ROOM (c25-28), off the corridor on column 24
  r7-9   OFFICES (c3-6), north of the first corridor
  r10    first corridor (c0-10) from the Wing C door
  r10-14 CAFETERIA (c26-31); the corridor on row 12 runs through it
  r11-12 ARMORY (c5-8), south of the first corridor
  r14-16 DORMITORY (c18-22), north of the corridor on row 17
  r17    corridor (c15-32) between column 32 and column 15
  r18-19 MEDICAL BAY (c26-30), south of the corridor on row 17
  r18-22 STAFF LOBBY (c10-13) with lockers; SERVICE ELEVATOR (c8-9, r19-20) behind it
  r20    corridor (c14-30) in front of the glass wall of the SCP-682 CHAMBER (c20-30, r21-23)
  r24-31 HANGAR (c4-11) and the top of the elevator (c2-3, r27-28): only reached by the elevator

Route of Grifinik and the girl (they never stand and wait where you can see them, only out of your sight, and
never step into the side rooms: Grifinik collects every dead guard within reach as he walks past, the ones in
the side rooms too): Wing C door ->
east on row 10 (past the offices and the armory) -> north on column 10 -> east on row 2 through the lab ->
south on column 24 (past the server room) -> east on row 12 through the cafeteria -> south on column 32 ->
west on row 17 (past the medical bay and the dormitory) -> south on column 15 -> east on row 20 to the
glass of the 682 chamber. You watch from SpySpot at the west end of the chamber; the chase goes back west
to the staff lobby (lockers) and the service elevator.

Hiding spots all along that route (see "Hiding spots" below): get too close to them, or ahead of them, and
fear takes over: you run into the nearest one (along its run path) and stay there until they have moved on.
"""

import math
import os
import random
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bo_lib as L  # noqa: E402
from bo_lib import vec, log, err  # noqa: E402

REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "build_breakout_report.txt")
MAP = L.MAP_DIR + "/L_Breakout"

H = 400.0       # wall height
T = 20.0        # wall thickness
DOOR_H = 300.0  # doorway height

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def mat(name):
    return unreal.load_asset(f"{L.MAT_DIR}/{name}.{name}")


def rot(yaw=0.0, pitch=0.0, roll=0.0):
    return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)


def spawn(cls, loc, yaw=0.0, label=None, folder=None):
    a = EAS.spawn_actor_from_class(cls, vec(*loc), rot(yaw))
    if not a:
        raise RuntimeError(f"could not spawn {cls} at {loc}")
    if label:
        a.set_actor_label(label)
    if folder:
        a.set_folder_path(folder)
    return a


def spawn_bp(name, loc, yaw=0.0, label=None, folder=None):
    return spawn(L.bp_class(name), loc, yaw, label or name.replace("BP_", ""), folder)


def setp(obj, **props):
    for k, v in props.items():
        L.try_set(obj, k, v)


def V(x, y, z):
    return vec(x, y, z)

# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

_meshes = {}
_count = {"n": 0}
SOLIDS = []   # (x, y, half length, half width, yaw, z bottom, z top, label) of every box you can't walk through


def mesh(path):
    if path not in _meshes:
        _meshes[path] = unreal.load_asset(path)
    return _meshes[path]


def box(label, center, size, material, folder="Geometry", shape=L.CUBE, yaw=0.0, pitch=0.0, collision=None):
    """Box (or other basic shape) with its size in cm. The basic shapes are 100 cm big."""
    if min(size) <= 0.5:
        return None
    _count["n"] += 1
    a = spawn(unreal.StaticMeshActor, center, yaw, label, folder)
    if pitch:
        a.set_actor_rotation(rot(yaw, pitch), False)
    smc = a.static_mesh_component
    smc.set_static_mesh(mesh(shape))
    smc.set_material(0, material)
    if collision:
        smc.set_collision_profile_name(collision)
    a.set_actor_scale3d(vec(size[0] / 100.0, size[1] / 100.0, size[2] / 100.0))
    if collision in (None, "BlockAll") and not pitch and not label.startswith("Rubble"):
        SOLIDS.append((center[0], center[1], size[0] / 2, size[1] / 2, yaw, center[2] - size[2] / 2,
                       center[2] + size[2] / 2, label))
    return a


def segment_blocked(p, q, margin=15.0, zlo=20.0, zhi=160.0):
    """Labels of the solid boxes (walls, props) the straight line p -> q runs into at body height
    (with `margin` cm to spare)."""
    hits = []
    for bx, by, hx, hy, yaw, z0, z1, label in SOLIDS:
        if z1 < zlo or z0 > zhi:
            continue
        rr = math.hypot(hx, hy) + margin
        if max(p[0], q[0]) < bx - rr or min(p[0], q[0]) > bx + rr or max(p[1], q[1]) < by - rr or \
                min(p[1], q[1]) > by + rr:
            continue
        c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        loc = [((x - bx) * c + (y - by) * s_, -(x - bx) * s_ + (y - by) * c) for x, y in (p, q)]
        (ax, ay), (ex, ey) = loc
        t0, t1, ok = 0.0, 1.0, True
        for d, lo, hi, a0 in ((ex - ax, -hx - margin, hx + margin, ax), (ey - ay, -hy - margin, hy + margin, ay)):
            if abs(d) < 1e-9:
                if a0 < lo or a0 > hi:
                    ok = False
                continue
            ta, tb = (lo - a0) / d, (hi - a0) / d
            if ta > tb:
                ta, tb = tb, ta
            t0, t1 = max(t0, ta), min(t1, tb)
            if t0 > t1:
                ok = False
        if ok:
            hits.append(label)
    return hits


def _segments(a0, a1, gaps):
    gaps = sorted(gaps)
    solids, cur = [], a0
    for g0, g1, zb, zt in gaps:
        if g0 > cur:
            solids.append((cur, g0))
        cur = max(cur, g1)
    if cur < a1:
        solids.append((cur, a1))
    return solids, gaps


def wall_x(name, x, y0, y1, gaps=(), material=None, folder="Geometry/Walls"):
    """Wall on the line X = x, from y0 to y1. Gaps: (y_start, y_end, z_bottom, z_top)."""
    m = material or WALL
    solids, openings = _segments(y0, y1, gaps)
    for i, (a, b) in enumerate(solids):
        box(f"{name}_{i}", (x, (a + b) / 2, H / 2), (T, b - a, H), m, folder)
    for j, (a, b, zb, zt) in enumerate(openings):
        if zb > 0:
            box(f"{name}_low{j}", (x, (a + b) / 2, zb / 2), (T, b - a, zb), m, folder)
        if zt < H:
            box(f"{name}_top{j}", (x, (a + b) / 2, (zt + H) / 2), (T, b - a, H - zt), m, folder)


def wall_y(name, y, x0, x1, gaps=(), material=None, folder="Geometry/Walls"):
    """Wall on the line Y = y, from x0 to x1. Gaps: (x_start, x_end, z_bottom, z_top)."""
    m = material or WALL
    solids, openings = _segments(x0, x1, gaps)
    for i, (a, b) in enumerate(solids):
        box(f"{name}_{i}", ((a + b) / 2, y, H / 2), (b - a, T, H), m, folder)
    for j, (a, b, zb, zt) in enumerate(openings):
        if zb > 0:
            box(f"{name}_low{j}", ((a + b) / 2, y, zb / 2), (b - a, T, zb), m, folder)
        if zt < H:
            box(f"{name}_top{j}", ((a + b) / 2, y, (zt + H) / 2), (b - a, T, H - zt), m, folder)


def door_gap(c, w=200.0):
    return (c - w / 2, c + w / 2, 0.0, DOOR_H)


def open_gap(c, w):
    return (c - w / 2, c + w / 2, 0.0, H)

# ---------------------------------------------------------------------------
# The facility grid
# ---------------------------------------------------------------------------

S = 400.0


def cx(c):
    return 2900.0 + S * c


def cy(r):
    return 4000.0 - S * r


def cell(c, r, z=0.0):
    return (cx(c), cy(r), z)


ZONES = {}


def zone(name, c0, c1, r0, r1):
    for c in range(c0, c1 + 1):
        for r in range(r0, r1 + 1):
            ZONES[(c, r)] = name


zone("COR", 0, 10, 10, 10)
zone("COR", 10, 10, 2, 10)
zone("COR", 11, 12, 2, 2)
zone("LAB", 13, 18, 0, 4)
zone("COR", 19, 24, 2, 2)
zone("COR", 24, 24, 2, 12)
zone("SERVER", 25, 28, 5, 8)
zone("COR", 25, 25, 12, 12)
zone("CAFE", 26, 31, 10, 14)
zone("COR", 32, 32, 12, 17)
zone("COR", 15, 31, 17, 17)
zone("DORMS", 18, 22, 14, 16)
zone("MEDICAL", 26, 30, 18, 19)
zone("COR", 15, 15, 18, 19)
zone("COR", 14, 30, 20, 20)
zone("CHAMBER", 20, 30, 21, 23)
zone("LOBBY", 10, 13, 18, 22)
zone("LIFT", 8, 9, 19, 20)
zone("OFFICE", 3, 6, 7, 9)
zone("ARMORY", 5, 8, 11, 12)
zone("LIFTTOP", 2, 3, 27, 28)
zone("HANGAR", 4, 11, 24, 31)
ZONES[(-1, 10)] = "WEST"   # the hand-built west corridor (only its doorway edge counts)


def _edge(a, b):
    return tuple(sorted((a, b)))


OPEN = {_edge(a, b) for a, b in (
    ((12, 2), (13, 2)), ((18, 2), (19, 2)),          # through the lab
    ((25, 12), (26, 12)), ((31, 12), (32, 12)),      # through the cafeteria
    ((4, 9), (4, 10)),                               # offices
    ((6, 10), (6, 11)),                              # armory
    ((24, 6), (25, 6)),                              # server room
    ((20, 16), (20, 17)),                            # dormitory
    ((28, 17), (28, 18)),                            # medical bay
    ((13, 20), (14, 20)),                            # staff lobby
)}
DOORS = {_edge(a, b) for a, b in (
    ((-1, 10), (0, 10)),                             # Wing C door
    ((9, 20), (10, 20)),                             # service elevator (bottom)
    ((3, 28), (4, 28)),                              # service elevator (top) -> hangar
)}
GLASS = {_edge((c, 20), (c, 21)) for c in range(20, 31)}   # the 682 chamber's glass front


def edge_kind(a, b):
    za, zb = ZONES.get(a), ZONES.get(b)
    if za == zb:
        return None
    e = _edge(a, b)
    if e in GLASS:
        return None
    if e in DOORS:
        return "door"
    if e in OPEN:
        return "open"
    return "solid"


def build_grid_walls():
    lines = {}   # ('x', x) or ('y', y) -> set of (start, end, kind)
    for (c, r), z in ZONES.items():
        if z == "WEST":
            continue
        for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = edge_kind((c, r), (c + dc, r + dr))
            if not k:
                continue
            if dc:   # vertical wall at x between the two cells
                x = cx(c) + dc * S / 2
                lines.setdefault(("x", round(x)), set()).add((cy(r) - S / 2, cy(r) + S / 2, k))
            else:    # horizontal wall at y between the two cells
                y = cy(r) - dr * S / 2
                lines.setdefault(("y", round(y)), set()).add((cx(c) - S / 2, cx(c) + S / 2, k))
    n_runs = 0
    for (axis, pos), edge_set in sorted(lines.items()):
        edges = sorted(edge_set)
        runs, run = [], []
        for e in edges:
            if run and abs(run[-1][1] - e[0]) > 1:
                runs.append(run)
                run = []
            run.append(e)
        if run:
            runs.append(run)
        for run in runs:
            a0, a1 = run[0][0] - T / 2, run[-1][1] + T / 2
            gaps = []
            for s0, s1, kind in run:
                if kind == "door":
                    gaps.append(door_gap((s0 + s1) / 2, 200.0))
                elif kind == "open":
                    gaps.append(door_gap((s0 + s1) / 2, 240.0))
            name = f"W{axis.upper()}{pos}_{n_runs}"
            if axis == "x":
                wall_x(name, pos, a0, a1, gaps)
            else:
                wall_y(name, pos, a0, a1, gaps)
            n_runs += 1
    log(f"grid walls: {n_runs} runs")

# ---------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------

def build_geometry():
    # floor + ceiling: the west part and the whole facility grid
    box("Floor_West", (1250, 0, -10), (2900, 2800, 20), FLOOR)
    box("Ceiling_West", (1250, 0, H + 10), (2900, 2800, 20), CEIL)
    box("Floor_Facility", (10100, -2200, -10), (14800, 12800, 20), FLOOR)
    box("Ceiling_Facility", (10100, -2200, H + 10), (14800, 12800, 20), CEIL)

    # ---- west part (hand-placed)
    wall_x("Hub_W", 0, -600, 600)
    wall_y("Hub_S", -600, 0, 1000)
    wall_y("Hub_N", 600, 0, 1000, [door_gap(600)])
    wall_x("Hub_E", 1000, -600, 600, [open_gap(0, 400)])
    wall_x("Sec_W", 300, 600, 1200)
    wall_x("Sec_E", 900, 600, 1200)
    wall_y("Sec_N", 1200, 300, 900)
    wall_y("Cor_N", 200, 1000, 2710, [door_gap(1700), door_gap(2300)])
    wall_y("Cor_S", -200, 1000, 2710, [door_gap(1700)])
    wall_x("SecDoorWall", 1200, -200, 200, [door_gap(0)])
    wall_x("Obs_W", 1400, 200, 800)
    wall_y("Obs_N", 800, 1400, 2000)
    wall_x("ObsGlassWall", 2000, 200, 800, [(350, 650, 100, 300)])
    box("ObservationGlass", (2000, 500, 200), (8, 300, 200), GLASS_M, "Geometry/Glass")
    wall_y("Girl_N", 800, 2000, 2600)
    wall_x("Girl_E", 2600, 200, 800)
    wall_x("Sto_W", 1400, -800, -200)
    wall_x("Sto_E", 2000, -800, -200)
    wall_y("Sto_S", -800, 1400, 2000)

    # ---- the facility
    build_grid_walls()
    glass = box("ChamberGlass_682", ((cx(20) + cx(30)) / 2, cy(20) - S / 2, H / 2), (S * 11, 12, H), GLASS_M,
                "Geometry/Glass")

    # ---- props (west)
    P = "Props"
    paper, crayon, orange = mat("MI_Paper"), mat("MI_Crayon"), mat("MI_CrayonOrange")
    box("SecurityDesk", (600, 1050, 37.5), (220, 80, 75), DESK, P)
    box("SecurityMonitor", (560, 1075, 100), (60, 8, 45), DARK, P)
    box("ObservationDesk", (1460, 500, 37.5), (80, 320, 75), DESK, P)
    box("ObservationMonitor1", (1450, 430, 100), (8, 60, 45), DARK, P)
    box("ObservationMonitor2", (1450, 570, 100), (8, 60, 45), DARK, P)
    box("ObservationCoffee", (1470, 640, 81), (9, 9, 12), paper, P, shape=L.CYLINDER)
    box("GirlBed", (2490, 660, 25), (180, 100, 50), LOCKER, P)
    box("GirlPillow", (2555, 660, 56), (40, 70, 12), paper, P)
    box("GirlChair", (2180, 500, 22), (50, 50, 45), DESK, P)
    box("StorageCrate1", (1500, -300, 50), (100, 100, 100), DESK, P)
    box("StorageCrate2", (1900, -300, 40), (80, 80, 80), DESK, P)
    # the girl's drawings on the east wall: paper sheets, each with a tall black figure and orange dots
    for i, (y, z) in enumerate(((400, 170), (480, 120), (560, 175), (620, 115), (430, 95))):
        box(f"Drawing_{i}", (2588, y, z), (2, 45, 55), paper, "Props/Drawings", collision="NoCollision")
        box(f"Drawing_{i}_Figure", (2586, y, z), (2, 8, 36), crayon, "Props/Drawings", collision="NoCollision")
        for j in range(3):
            box(f"Drawing_{i}_Dot{j}", (2585, y - 14 + 14 * j, z + 10 - 9 * (j % 2)), (2, 3, 3), orange,
                "Props/Drawings", collision="NoCollision")

    # ---- props (facility)
    F = "Props/Facility"
    for i, (c, r) in enumerate(((14, 1), (16, 1), (14, 3), (16, 3), (17, 1), (17, 3))):
        box(f"LabTable_{i}", cell(c, r, 45), (300, 120, 90), DESK, F)
        box(f"LabEquipment_{i}", (cx(c) + 60, cy(r), 120), (60, 50, 60), DARK, F)
    for i, (c, r) in enumerate(((27, 11), (29, 11), (27, 13), (29, 13), (30, 14), (28, 14))):
        box(f"CafeTable_{i}", cell(c, r, 38), (160, 100, 76), DESK, F)
    box("CafeCounter", (cx(31) + 100, cy(10) - 40, 55), (120, 380, 110), LOCKER, F)
    for i, c in enumerate((3, 4, 5, 6)):
        box(f"OfficeDesk_{i}", (cx(c), cy(7) + 60, 37.5), (180, 80, 75), DESK, F)
        box(f"OfficeMonitor_{i}", (cx(c) - 20, cy(7) + 80, 100), (60, 8, 45), DARK, F)
    for i, c in enumerate((5, 6, 7, 8)):
        box(f"ArmoryRack_{i}", (cx(c), cy(12) - 140, 100), (300, 60, 200), LOCKER, F)
    for i, r in enumerate((5, 6, 7, 8)):
        for j, c in enumerate((26, 27, 28)):
            box(f"ServerRack_{i}_{j}", (cx(c), cy(r), 110), (80, 160, 220), DARK, F)
    for i, c in enumerate((18, 19, 21, 22)):
        box(f"DormBunk_{i}", (cx(c), cy(14) + 140, 45), (200, 90, 90), LOCKER, F)
        box(f"DormBunkTop_{i}", (cx(c), cy(14) + 140, 150), (200, 90, 15), LOCKER, F)
    for i, c in enumerate((26, 27, 29, 30)):
        box(f"MedicalBed_{i}", (cx(c), cy(19) - 140, 40), (200, 90, 80), mat("MI_Paper"), F)
    box("SpyCover_Crate", (cx(19) + 100, cy(20) + 140, 45), (80, 80, 90), DESK, F)
    box("ChamberHazard", (cx(25), cy(20) - 260, 1), (S * 11, 60, 2), HAZARD, F)
    box("ChamberDebris1", cell(21, 23, 60), (160, 200, 120), WALL, F)
    box("ChamberDebris2", cell(28, 22, 40), (90, 90, 80), WALL, F)
    box("ChamberDebris3", cell(25, 23, 30), (120, 80, 60), WALL, F)
    box("LobbyBench_1", (cx(11) + 200, cy(20) + 120, 22), (240, 60, 45), DESK, F)
    box("LobbyBench_2", (cx(11) + 200, cy(20) - 120, 22), (240, 60, 45), DESK, F)
    box("LiftHazard", (cx(9) + 150, cy(20), 1), (60, 300, 2), HAZARD, F)
    box("LiftWallPanel", (cx(8) - 185, cy(19) - 200, 150), (8, 500, 300), LIFT_M, F)
    box("LiftTopWallPanel", (cx(2) - 185, cy(27) - 200, 150), (8, 500, 300), LIFT_M, F)
    for i, (c, r, sx, sy, sz) in enumerate(((5, 25, 300, 200, 160), (10, 25, 200, 200, 200), (10, 30, 400, 250, 220),
                                            (5, 31, 250, 200, 120), (8, 31, 600, 120, 90))):
        box(f"HangarCrate_{i}", cell(c, r, sz / 2), (sx, sy, sz), DESK, F)
    box("HangarTruck", cell(9, 27, 120), (700, 260, 240), DARK, F)
    return glass

# ---------------------------------------------------------------------------
# Fallen Foundation guards (props: body + head + blood)
# ---------------------------------------------------------------------------

COLLECT_RANGE = 750.0   # must match build_gameplay.py: Grifinik collects every dead guard closer than this


def girl_path():
    """Where the girl walks (Grifinik walks 40 cm beside her). They stay in the corridors and walk straight
    through the lab and the cafeteria; they never step into the side rooms."""
    return [(2300, 420), (2300, 0), cell(0, 10)[:2],
            cell(10, 10)[:2], cell(10, 2)[:2], cell(24, 2)[:2],            # past the offices and the armory, up column 10, through the lab
            cell(24, 12)[:2], cell(32, 12)[:2], cell(32, 17)[:2],          # past the server room, through the cafeteria, down column 32
            cell(15, 17)[:2], cell(15, 20)[:2], (cx(25) - 120, cy(20) - 80)]   # past the medical bay and the dormitory, to 682's glass


GRIF_END = (cx(25) + 150, cy(20) - 90)   # Grifinik's last step: beside the girl at the glass

# The corridor legs of the route get a dead guard every 1100 cm (a little to the side, roughly along the
# corridor); every side room gets two, a few metres inside its doorway (Grifinik collects them from the
# corridor). Positions are fixed (seeded), so every build is the same.
MAIN_LEGS = [(cell(0, 10)[:2], cell(10, 10)[:2]), (cell(10, 10)[:2], cell(10, 2)[:2]), (cell(10, 2)[:2], cell(24, 2)[:2]),
             (cell(24, 2)[:2], cell(24, 12)[:2]), (cell(24, 12)[:2], cell(32, 12)[:2]), (cell(32, 12)[:2], cell(32, 17)[:2]),
             (cell(32, 17)[:2], cell(15, 17)[:2]), (cell(15, 17)[:2], cell(15, 20)[:2]), (cell(15, 20)[:2], cell(17, 20)[:2])]
# The side rooms beside the route: doorway centre, the direction into the room, and on which side of the
# doorway its door is hinged (+1 / -1 along the wall). Each room gets a door left half open (with room to
# crouch behind it), a locker on the other side of the doorway, and two dead guards a few metres inside.
SIDE_ROOMS = [("Offices", (cx(4), cy(9) - S / 2), (0, 1), 1),
              ("Armory", (cx(6), cy(11) + S / 2), (0, -1), 1),
              ("Server", (cx(24) + S / 2, cy(6)), (1, 0), 1),
              ("Dorms", (cx(20), cy(17) + S / 2), (0, 1), 1),
              ("Medical", (cx(28), cy(18) + S / 2), (0, -1), 1)]


def room_point(room, along, depth):
    """World x, y in a side room: `along` cm along its doorway wall (+ = the door's hinge side), `depth` cm in."""
    _n, (x, y), (ix, iy), side = room
    ax, ay = iy * side, -ix * side
    return x + ax * along + ix * depth, y + ay * along + iy * depth


def room_yaw(room, along_turn):
    """Yaw facing along the room's doorway wall (toward the hinge side), turned by along_turn degrees."""
    _n, _c, (ix, iy), side = room
    return math.degrees(math.atan2(-ix * side, iy * side)) + along_turn


ROOM_GUARDS = [(*room_point(rm, -170, 320), room_yaw(rm, 15)) for rm in SIDE_ROOMS] + \
              [(*room_point(rm, -40, 400), room_yaw(rm, 195)) for rm in SIDE_ROOMS]


def fallen_positions():
    rng = random.Random(42)
    out = []
    for (x0, y0), (x1, y1) in MAIN_LEGS:
        length = math.dist((x0, y0), (x1, y1))
        ux, uy = (x1 - x0) / length, (y1 - y0) / length
        along = math.degrees(math.atan2(uy, ux))
        d, side = 600.0, 1
        while d < length - 300:
            lat = side * rng.uniform(80, 110)
            out.append((x0 + ux * d - uy * lat, y0 + uy * d + ux * lat, along + rng.uniform(-25, 25) + (180 if side < 0 else 0)))
            d += 1100.0
            side = -side
    return out + ROOM_GUARDS


def dist_to_path(x, y, pts):
    best = 1e9
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        vx, vy = bx - ax, by - ay
        L2 = vx * vx + vy * vy
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((x - ax) * vx + (y - ay) * vy) / L2))
        best = min(best, math.dist((x, y), (ax + vx * t, ay + vy * t)))
    return best


def death_for(x, y, yaw):
    """Forward or backward fall: whichever lands the chest nearer the middle of the route."""
    return min((0, 1), key=lambda d: dist_to_path(*chest_spot(x, y, yaw, d), girl_path()))


def fallen_guard(i, x, y, yaw):
    """A dead Foundation guard lying on the floor (a story actor, so Grifinik can collect him) + his blood.
    The mannequin plays a death animation to its end; the blood is under his chest. Only the forward and
    backward falls (the sideways ones throw the body 2 m to the side, into the wall), whichever lands him
    nearer the middle of the corridor."""
    f = "Story/FallenGuards"
    death = death_for(x, y, yaw)
    body = story_actor("BP_StoryActor", f"Fallen_{i:02d}", (x, y, 90), (0.55, 0.55, 1.8), GUARD_M, yaw,
                       head=SKIN, folder=f, DisplayName="Guard")
    give_body(body, "Guard", dead=True, death=death)
    bx, by = chest_spot(x, y, yaw, death)
    blood = box(f"Fallen_{i:02d}_Blood", (bx, by, 1), (130, 100, 2), BLOOD, f,
                shape=L.CYLINDER, yaw=yaw + 20, collision="NoCollision")
    bleed(body, blood)
    return body


def bleed(body, blood, appears=False):
    """The blood follows the body: once the body has gone limp and settled, it is moved under his chest."""
    blood.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    setp(body, Blood=blood, bHasBlood=True, bBloodAppears=appears)

# ---------------------------------------------------------------------------
# Lights, labels, post process
# ---------------------------------------------------------------------------

def point_light(label, loc, lumens, radius, color, shadows, folder):
    a = spawn(unreal.PointLight, loc, 0.0, label, folder)
    c = a.get_component_by_class(unreal.PointLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    setp(c, intensity_units=unreal.LightUnits.LUMENS)
    setp(c, intensity=float(lumens), attenuation_radius=float(radius), light_color=color, cast_shadows=shadows)
    return a


def build_lights():
    main, alarm = [], []
    white = unreal.Color(r=255, g=236, b=210, a=255)
    red = unreal.Color(r=255, g=25, b=15, a=255)
    cold = unreal.Color(r=200, g=220, b=255, a=255)
    main_spots = [(250, -300), (250, 300), (750, -300), (750, 300), (600, 900), (1100, 0), (1700, 0), (2300, 0),
                  (1700, 500), (2300, 500), (1700, -500)]
    alarm_spots = [(500, 0), (600, 900), (1400, 0), (2400, 0), (1700, 500), (2300, 500), (1700, -500)]
    # facility corridors: a light on every other cell, a red one on every third
    for (c, r), z in sorted(ZONES.items()):
        if z != "COR":
            continue
        if (c + r) % 2 == 0:
            main_spots.append((cx(c), cy(r)))
        if (c + r) % 3 == 0:
            alarm_spots.append((cx(c), cy(r)))
    rooms = [(14, 2), (17, 2), (27, 11), (30, 13), (4, 8), (6, 11), (26, 6), (27, 8), (22, 22), (25, 22), (28, 22),
             (11, 19), (12, 21), (8, 20), (19, 15), (21, 15), (27, 18), (29, 19)]
    for c, r in rooms:
        main_spots.append((cx(c), cy(r)))
        alarm_spots.append((cx(c) + 60, cy(r) + 60))
    for i, (x, y) in enumerate(main_spots):
        main.append(point_light(f"Light_Main_{i:03d}", (x, y, 360), 3500, 950, white, False, "Lights/Main"))
    for i, (x, y) in enumerate(alarm_spots):
        alarm.append(point_light(f"Light_Alarm_{i:03d}", (x, y, 360), 2400, 1200, red, i < 7, "Lights/Alarm"))
    # the hangar and the top of the elevator have their own power: always on
    for i, (c, r) in enumerate(((5, 25), (9, 25), (5, 29), (9, 29), (7, 27), (2, 27))):
        point_light(f"Light_Hangar_{i}", (cx(c), cy(r), 370), 6000, 1400, cold, False, "Lights/Hangar")

    ppv = spawn(unreal.PostProcessVolume, (500, 0, 200), 0.0, "PostProcess", "Lights")
    setp(ppv, unbound=True)
    s = ppv.get_editor_property("settings")
    for k, v in (("override_auto_exposure_min_brightness", True), ("auto_exposure_min_brightness", 1.0),
                 ("override_auto_exposure_max_brightness", True), ("auto_exposure_max_brightness", 10.0),
                 ("override_vignette_intensity", True), ("vignette_intensity", 0.6)):
        try:
            s.set_editor_property(k, v)
        except Exception as e:
            err(f"post process {k}: {e}")
    setp(ppv, settings=s)
    return main, alarm


def label_text(text, loc, yaw, size=34.0):
    """Wall sign. The text faces the actor's +X direction (yaw 0 = readable from +X)."""
    a = spawn(unreal.TextRenderActor, loc, yaw, "Sign_" + text.replace(" ", "_"), "Signs")
    c = a.get_component_by_class(unreal.TextRenderComponent)
    try:
        c.set_text(unreal.Text(text))
    except Exception:
        setp(c, text=unreal.Text(text))
    setp(c, world_size=size, text_render_color=unreal.Color(r=255, g=220, b=120, a=255))
    try:
        c.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
    except Exception:
        setp(c, horizontal_alignment=unreal.HorizTextAligment.EHTA_CENTER)
    return a


def build_signs():
    # yaw: -90 faces south (-Y), 90 faces north (+Y), 180 faces west (-X), 0 faces east (+X)
    label_text("SECURITY OFFICE", (600, 585, 330), -90)
    label_text("SECURE AREA - LEVEL 2", (1185, 0, 330), 180, 26)
    label_text("OBSERVATION B", (1700, 185, 330), -90, 30)
    label_text("SUBJECT G", (2300, 185, 330), -90, 30)
    label_text("STORAGE A", (1700, -185, 330), 90, 30)
    label_text("WING C", (2685, 0, 330), 180, 30)
    label_text("OFFICES", (cx(4), 185, 330), -90, 28)
    label_text("ARMORY", (cx(6), -185, 330), 90, 28)
    label_text("RESEARCH LAB", (cx(12) + 185, cy(2), 340), 180, 28)
    label_text("SERVER ROOM", (cx(24) + 185, cy(6), 340), 180, 26)
    label_text("CAFETERIA", (cx(25) + 185, cy(12), 340), 180, 28)
    label_text("DORMITORY", (cx(20), cy(17) + 185, 340), -90, 28)
    label_text("MEDICAL BAY", (cx(28), cy(17) - 185, 340), 90, 28)
    label_text("SCP-682 CONTAINMENT - KETER", ((cx(20) + cx(30)) / 2, cy(20) - 210, 370), 90, 30)
    label_text("STAFF LOBBY", (cx(14) - 185, cy(20), 340), 0, 28)
    label_text("SERVICE ELEVATOR", (cx(10) - 185, cy(20) + 140, 340), 0, 22)
    label_text("HANGAR 2", (cx(4) - 185, cy(28) + 140, 340), 0, 30)

# ---------------------------------------------------------------------------
# Gameplay actors
# ---------------------------------------------------------------------------

def door(label, loc, yaw, material, **props):
    d = spawn_bp("BP_Door", loc, yaw, label, "Gameplay/Doors")
    m = [c for c in d.get_components_by_class(unreal.StaticMeshComponent) if c.get_name().startswith("DoorMesh")]
    if m:
        m[0].set_material(0, material)
    setp(d, **props)
    return d


def head_of(a):
    h = [c for c in a.get_components_by_class(unreal.StaticMeshComponent) if c.get_name().startswith("Head")]
    return h[0] if h else None


# The characters are the template mannequins (Manny; Quinn for the girl), tinted per group (MI_Body_<Group>_A/B).
MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"
QUINN = "/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple.SKM_Quinn_Simple"
DEATH_ANIMS = [f"/Game/Characters/Mannequins/Anims/Death/MM_Death_{n}_01.MM_Death_{n}_01"
               for n in ("Front", "Back", "Left", "Right")]   # DeathAnim 0-3
_death_off = {}


def death_offset(i):
    """Where the chest lies (cm forward, cm right of the feet, normal-sized body) at the end of death animation i."""
    if i not in _death_off:
        off = (0.0, 0.0)
        try:
            anim = unreal.load_asset(DEATH_ANIMS[i])
            try:
                t = anim.get_play_length()
            except Exception:
                t = unreal.AnimationLibrary.get_sequence_length(anim)
            pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(anim, t, unreal.AnimPoseEvaluationOptions())
            pts = [unreal.AnimPoseExtensions.get_bone_pose(pose, b, unreal.AnimPoseSpaces.WORLD).translation
                   for b in ("pelvis", "spine_05")]
            mx, my = (pts[0].x + pts[1].x) / 2, (pts[0].y + pts[1].y) / 2
            off = (my, -mx)   # the mesh faces +Y, the actor +X (the Body is turned by -90)
        except Exception as e:
            err(f"death offset {i}: {e}")
        _death_off[i] = off
        log(f"death animation {i}: chest {off[0]:.0f} cm forward, {off[1]:.0f} cm right")
    return _death_off[i]


def chest_spot(x, y, yaw, death, scale=1.0):
    """World x, y of the chest of a body at (x, y) facing yaw, after death animation `death`."""
    ox, oy = death_offset(death)
    c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return x + (c * ox - s_ * oy) * scale, y + (s_ * ox + c * oy) * scale


def give_body(a, group, scale=1.0, quinn=False, rifle=False, dead=False, death=0):
    """Show the template mannequin in the group's colours instead of the placeholder cylinder (the story
    actor's Body component, see build_gameplay.py). rifle: rifle poses and a black rifle; dead: lies dead."""
    sk = [c for c in a.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name().startswith("Body")]
    if not sk:
        err(f"{a.get_actor_label()}: no Body component")
        return a
    ox, oy = death_offset(death)
    m = mesh(QUINN if quinn else MANNY)
    ma, mb = mat(f"MI_Body_{group}_A"), mat(f"MI_Body_{group}_B")
    # the Blueprint applies these at BeginPlay; the component edits below are only for the editor view
    setp(a, bUseBody=True, BodyScale=float(scale), AnimSet=1 if rifle else 0, bStartDead=dead, DeathAnim=death,
         DeathOffset=vec(ox * scale, oy * scale, 0.0), BodyMesh=m, BodyMatA=ma, BodyMatB=mb)
    b = sk[0]
    try:
        b.set_skeletal_mesh_asset(m)
    except Exception:
        L.try_set(b, "skeletal_mesh_asset", m)
    b.set_material(0, ma)
    b.set_material(1, mb)
    b.set_relative_scale3d(vec(scale, scale, scale))
    b.set_visibility(True)
    a.static_mesh_component.set_visibility(False)
    h = head_of(a)
    if h:
        h.set_visibility(False)
    for g in a.get_components_by_class(unreal.StaticMeshComponent):
        if g.get_name().startswith("Gun"):
            g.set_visibility(rifle and not dead)
    return a


def story_actor(bp_name, label, loc, scale, material, yaw=0.0, shape=None, head=None, folder="Story", **props):
    a = spawn_bp(bp_name, loc, yaw, label, folder)
    a.set_actor_scale3d(vec(*scale))
    smc = a.static_mesh_component
    if shape:
        smc.set_static_mesh(mesh(shape))
    smc.set_material(0, material)
    smc.set_collision_profile_name("OverlapAllDynamic")   # scripted characters never block the player
    h = head_of(a)
    if h:
        h.set_collision_profile_name("NoCollision")
        if head is not None:
            h.set_material(0, head)
    setp(a, **props)
    return a


NEAR_MISS_X = 2900.0 + S * 14 - S / 2   # the staff lobby's east wall (between columns 13 and 14)


def build_rubble():
    """The ceiling that comes down in the corridor just outside the staff lobby (cell 14, 20) when SCP-682's
    tail smashes the wall. Hidden until then (the director shows it). Only the big heap blocks; the rest is looks."""
    x0, y0, f = cx(14), cy(20), "Story/Rubble"
    nc = "NoCollision"
    parts = [
        box("Rubble_Heap", (x0 + 60, y0, 115), (240, 400, 230), WALL, f, collision="BlockAll"),
        box("Rubble_Heap_Top", (x0 + 40, y0 + 30, 245), (180, 300, 60), CEIL, f, yaw=12, collision=nc),
        box("Rubble_Slab_1", (x0 - 30, y0 - 90, 170), (260, 170, 22), CEIL, f, yaw=20, pitch=50, collision=nc),
        box("Rubble_Slab_2", (x0 + 20, y0 + 100, 200), (240, 160, 22), WALL, f, yaw=-25, pitch=-55, collision=nc),
        box("Rubble_Beam", (x0, y0 - 10, 290), (420, 26, 26), DARK, f, yaw=80, pitch=25, collision=nc),
        box("Rubble_Chunk_1", (x0 - 90, y0 + 50, 22), (50, 45, 44), WALL, f, yaw=30, collision=nc),
        box("Rubble_Chunk_2", (x0 - 105, y0 - 120, 18), (40, 36, 36), CEIL, f, yaw=65, collision=nc),
        box("Rubble_Chunk_3", (x0 - 75, y0 + 140, 15), (30, 30, 30), WALL, f, yaw=10, collision=nc),
        box("Rubble_Chunk_4", (x0 - 120, y0 - 40, 12), (26, 24, 24), CEIL, f, yaw=45, collision=nc),
        box("Rubble_Hole", (x0 + 60, y0, H - 3), (260, 380, 4), DARK, f, collision=nc),   # the hole in the ceiling
    ]
    return [p for p in parts if p]


def trigger(beat, loc, scale, label=None):
    t = spawn_bp("BP_StoryTrigger", loc, 0.0, label or f"Trigger_Beat{beat}", "Story/Triggers")
    t.set_actor_scale3d(vec(*scale))
    setp(t, BeatId=beat)
    return t


def locker(label, loc, yaw):
    return spawn_bp("BP_HidingSpot", loc, yaw, label, "Gameplay/Lockers")

# ---------------------------------------------------------------------------
# Hiding spots along the spying route
# ---------------------------------------------------------------------------
# Come too close to Grifinik and the girl (or get ahead of them) and fear takes over: you run into the
# nearest hiding spot and stay there, crouched, until they have moved on (BP_StoryDirector.Overwhelm).
# The spots: nooks between two crates / carts / desks / cabinets against the corridor walls, pillars and
# tables in the lab and the cafeteria, and in every side room a door left half open (you crouch behind it)
# and a locker. You can also step into any of them yourself.
# Every spot has a run path: A (in the corridor; the director only picks spots whose A you can see from
# where you stand), then B and C, then the spot. The build checks that no part of it runs into anything.

HIDE_REACH = 750.0     # build check: every point of their route has a hiding spot at most this far away
NOOK_EVERY = 800.0     # roughly one nook per this many cm of corridor
KEEP_CLEAR = 200.0     # cover stays this far from the dead guards (their bodies go limp and need room)
NOOK_KINDS = ("crates", "cart", "desk", "cabinet")
SPOT_LAT = 140.0       # a nook's hiding spot: this far from the middle of the corridor (the wall is at 190)


def nook_pieces(kind):
    """The cover on each side of a nook: (name, (length along the corridor, depth, height), z, material)."""
    return {"crates": [("Crate", (100, 90, 110), 55, DESK), ("CrateTop", (70, 70, 50), 135, DESK)],
            "cart": [("Cart", (110, 70, 55), 62, LOCKER), ("CartBase", (100, 60, 10), 15, DARK),
                     ("CartTray", (100, 66, 6), 95, DARK)],
            "desk": [("Desk", (110, 80, 78), 39, DESK), ("DeskMonitor", (10, 50, 40), 98, DARK)],
            "cabinet": [("Cabinet", (100, 60, 180), 90, LOCKER)]}[kind]


def corridor_nooks(avoid):
    """Where the corridor nooks go: one about every NOOK_EVERY cm of the route, sides alternating, only in
    corridor cells that are not corners, against a solid wall, and KEEP_CLEAR from the dead guards.
    Returns (spot x, y, along unit vector, toward-the-wall unit vector)."""
    out, last, side, walked = [], -1e9, 1, 0.0
    pts = girl_path()
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        length = math.dist((x0, y0), (x1, y1))
        ux, uy = (x1 - x0) / length, (y1 - y0) / length
        for j in range(1, int(round(length / S))):
            x, y = x0 + ux * j * S, y0 + uy * j * S
            c, r = round((x - 2900.0) / S), round((4000.0 - y) / S)
            if ZONES.get((c, r)) != "COR" or abs(cx(c) - x) > 1 or abs(cy(r) - y) > 1:
                continue
            if walked + j * S - last < NOOK_EVERY:
                continue
            for s in (side, -side):
                lx, ly = -uy * s, ux * s
                if edge_kind((c, r), (c + round(lx), r - round(ly))) != "solid":
                    continue
                pieces = [(x + lx * SPOT_LAT, y + ly * SPOT_LAT)] + \
                         [(x + lx * 145 + ux * a, y + ly * 145 + uy * a) for a in (-105, 105)]
                if min(math.dist(p, q) for p in pieces for q in avoid) < KEEP_CLEAR:
                    continue
                out.append((x + lx * SPOT_LAT, y + ly * SPOT_LAT, (ux, uy), (lx, ly)))
                last, side = walked + j * S, -s
                break
        walked += length
    return out


# hand-placed spots: (label, spot x, y, cover pieces [(name, centre xyz, size xyz, material key, yaw)],
#                     run path [A, B, C] (fewer points are fine))
def extra_hide_spots():
    lab, cafe = cy(2), cy(12)
    spots = [
        # the west corridor, between the observation room door and the girl's door
        ("Nook_West", 2000, 60, [("Crate_A", (1895, 145, 55), (100, 90, 110), "DESK", 0),
                                 ("Crate_B", (2105, 145, 55), (100, 90, 110), "DESK", 0),
                                 ("Crate_B_Top", (2105, 150, 135), (70, 70, 50), "DESK", 0)],
         [(2000, 0)]),
        # the corridor in front of 682's chamber, just past the corner (north side, out of the chase's way)
        ("Nook_Row20", cx(16), cy(20) + SPOT_LAT, [("Crate_A", (cx(16) - 105, cy(20) + 143, 55), (100, 90, 110), "DESK", 0),
                                                 ("Crate_B", (cx(16) + 105, cy(20) + 143, 55), (100, 90, 110), "DESK", 0),
                                                 ("Crate_A_Top", (cx(16) - 105, cy(20) + 148, 135), (70, 70, 50), "DESK", 0)],
         [(cx(16), cy(20))]),
        # the lab: two pillars beside the route (you go round them), and crouched behind the lab tables
        ("Lab_Pillar_N", cx(15), lab + 370, [("Pillar", (cx(15), lab + 260, H / 2), (60, 60, H), "WALL", 0)],
         [(cx(15) - 110, lab), (cx(15) - 110, lab + 370)]),
        ("Lab_Pillar_S", cx(15), lab - 370, [("Pillar", (cx(15), lab - 260, H / 2), (60, 60, H), "WALL", 0)],
         [(cx(15) - 110, lab), (cx(15) - 110, lab - 370)]),
        ("Lab_Table_NW", cx(14), cy(1) + 115, [], [(cx(14) + 200, lab), (cx(14) + 200, cy(1) + 115)]),
        ("Lab_Table_NE", cx(17), cy(1) + 115, [], [(cx(17) + 200, lab), (cx(17) + 200, cy(1) + 115)]),
        ("Lab_Table_SW", cx(14), cy(3) - 115, [], [(cx(14) + 200, lab), (cx(14) + 200, cy(3) - 115)]),
        ("Lab_Table_SE", cx(17), cy(3) - 115, [], [(cx(17) + 200, lab), (cx(17) + 200, cy(3) - 115)]),
        # the cafeteria: two pillars, and behind the tables
        ("Cafe_Pillar_N", cx(26), cafe + 370, [("Pillar", (cx(26), cafe + 260, H / 2), (60, 60, H), "WALL", 0)],
         [(cx(26) + 110, cafe), (cx(26) + 110, cafe + 370)]),
        ("Cafe_Pillar_S", cx(26), cafe - 370, [("Pillar", (cx(26), cafe - 260, H / 2), (60, 60, H), "WALL", 0)],
         [(cx(26) + 110, cafe), (cx(26) + 110, cafe - 370)]),
        ("Cafe_Table_N", cx(27), cy(11) + 110, [], [(cx(27) - 150, cafe), (cx(27) - 150, cy(11) + 110)]),
        ("Cafe_Table_S", cx(27), cy(13) - 110, [], [(cx(27) - 150, cafe), (cx(27) - 150, cy(13) - 110)]),
        ("Cafe_Table_SE", cx(29), cy(13) - 110, [], [(cx(29) - 150, cafe), (cx(29) - 150, cy(13) - 110)]),
    ]
    return spots


def run_path(pts):
    """[A, B, C] from 1-3 points (the last one repeated)."""
    pts = list(pts)
    return (pts + [pts[-1]] * 3)[:3]


def cover_spot(label, x, y):
    return spawn_bp("BP_CoverSpot", (x, y, 0), 0.0, label, "Gameplay/HidingSpots")


def build_hiding_spots(fallen_spots):
    """Places every hiding spot along the route; returns them and their run paths (for the director) and checks
    that the whole route has one within HIDE_REACH and that no run path goes through anything."""
    avoid = []
    for x, y, yaw, death in fallen_spots:
        avoid += [(x, y), chest_spot(x, y, yaw, death)]
    keys = {"DESK": DESK, "LOCKER": LOCKER, "DARK": DARK, "WALL": WALL}
    F = "Props/Cover"
    spots, where, paths = [], [], []

    for i, (sx, sy, (ux, uy), (lx, ly)) in enumerate(corridor_nooks(avoid)):
        kind = NOOK_KINDS[i % len(NOOK_KINDS)]
        yaw = math.degrees(math.atan2(uy, ux))
        for end, a in (("A", -105), ("B", 105)):
            for name, (pl, pd, ph), z, m in nook_pieces(kind):
                lat = 190 - pd / 2 - 2
                bx = sx - lx * SPOT_LAT + lx * lat + ux * a
                by = sy - ly * SPOT_LAT + ly * lat + uy * a
                box(f"Nook_{i:02d}_{name}_{end}", (bx, by, z), (pl, pd, ph), m, F, yaw=yaw)
        spots.append(cover_spot(f"Hide_Nook_{i:02d}_{kind}", sx, sy))
        where.append((sx, sy))
        paths.append(run_path([(sx - lx * SPOT_LAT, sy - ly * SPOT_LAT)]))   # from the middle of the corridor

    for label, sx, sy, pieces, path in extra_hide_spots():
        for name, c, size, m, yaw in pieces:
            box(f"{label}_{name}", c, size, keys[m], F, yaw=yaw)
        spots.append(cover_spot(f"Hide_{label}", sx, sy))
        where.append((sx, sy))
        paths.append(run_path(path))

    for rm in SIDE_ROOMS:
        name, _c, (ix, iy), side = rm
        # the door: hinged at the edge of the doorway, swung about 100 degrees into the room
        hx, hy = room_point(rm, 120, 0)
        ax, ay = iy * side, -ix * side
        dx, dy = ax * 0.174 + ix * 0.985, ay * 0.174 + iy * 0.985
        box(f"Door_{name}_Ajar", (hx + dx * 115, hy + dy * 115, 130), (230, 8, 260), mat("MI_Door"),
            "Props/Cover", yaw=math.degrees(math.atan2(dy, dx)))
        sx, sy = room_point(rm, 205, 75)
        spots.append(cover_spot(f"Hide_{name}_BehindDoor", sx, sy))
        where.append((sx, sy))
        # in through the doorway, round the end of the door, back behind it
        paths.append(run_path([room_point(rm, 0, -200), room_point(rm, 0, 300), room_point(rm, 230, 300)]))
        lx_, ly_ = room_point(rm, -215, 75)
        spots.append(locker(f"Locker_{name}", (lx_, ly_, 0), math.degrees(math.atan2(ix, -iy))))
        where.append((lx_, ly_))
        paths.append(run_path([room_point(rm, 0, -200), room_point(rm, 0, 120), room_point(rm, -215, 185)]))

    near = [(round(x), round(y), round(min(math.dist((x, y), q) for q in avoid))) for x, y in where
            if min(math.dist((x, y), q) for q in avoid) < KEEP_CLEAR - 60]
    if near:
        err(f"hiding spots too close to a dead guard: {near}")
    pts = girl_path()
    pts = pts[1:pts.index(cell(15, 20)[:2]) + 1]   # from the girl's door to the corner before 682's chamber
    worst = (0.0, None)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.dist((x0, y0), (x1, y1)) // 100))
        for k in range(n + 1):
            p = (x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n)
            d = min(math.dist(p, q) for q in where)
            if d > worst[0]:
                worst = (d, p)
    if worst[0] > HIDE_REACH:
        err(f"no hiding spot within {HIDE_REACH:.0f} cm of the route at {worst[1]} (nearest {worst[0]:.0f} cm)")
    log(f"{len(spots)} hiding spots along the route, the farthest point of the route is {worst[0]:.0f} cm from one")
    check_run_paths(spots, where, paths)
    return spots, paths


def check_run_paths(spots, where, paths):
    bad = []
    for s, w, p in zip(spots, where, paths):
        pts = p + [w]
        for a, b in zip(pts, pts[1:]):
            hits = segment_blocked(a, b)
            if hits:
                bad.append((s.get_actor_label() if hasattr(s, "get_actor_label") else s,
                            tuple(round(v) for v in a), tuple(round(v) for v in b), hits[:3]))
    if bad:
        err(f"run paths into hiding spots go through something: {bad}")
    else:
        log(f"run paths into all {len(spots)} hiding spots are clear")


def talk_point(label, loc, scale, topic, prompt, attach_to=None):
    t = spawn_bp("BP_TalkPoint", loc, 0.0, label, "Story/TalkPoints")
    t.set_actor_scale3d(vec(*scale))
    setp(t, Topic=topic, Prompt=prompt)
    if attach_to:
        t.attach_to_actor(attach_to, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                          unreal.AttachmentRule.KEEP_WORLD, False)
    return t


def leader_route(dx=0.0, dy=0.0, z=75.0, end=None):
    """Grifinik and the girl: from her room through the whole facility to the glass of SCP-682's chamber."""
    pts = [V(x + dx, y + dy, z) for x, y in girl_path()]
    if end:
        pts.append(V(end[0], end[1], z))
    return pts


def route_length():
    pts = leader_route()
    return sum(math.dist((a.x, a.y), (b.x, b.y)) for a, b in zip(pts, pts[1:]))


def build_gameplay_actors(chamber_glass, main_lights, alarm_lights):
    spawn(unreal.PlayerStart, (200, 0, 100), 0.0, "PlayerStart", "Gameplay")

    # the escort guard's Level 3 keycard: he drops it when he shoves you into the girl's room
    kc3 = spawn_bp("BP_Keycard", (2230, 290, 2), -30.0, "Keycard_Level3_Guard", "Gameplay/Keycards")
    kc3.set_actor_scale3d(vec(1.8, 1.8, 1.8))
    setp(kc3, CardName="Level3", CardLabel="Level 3 keycard", Prompt="[E] Take the guard's Level 3 keycard")

    # doors (BP_Door panel is 200 wide along its local X). Until the escort reaches them they stay locked.
    sec_door = door("Door_Security", (1200, 0, 0), 90.0, mat("MI_SecurityDoor"),
                    bRequiresCard=True, RequiredCard="Level2", CardLabel="the Level 2 keycard",
                    bLocked=True, LockedMessage="Wait for the guard.", Prompt="[E] Open security door")
    obs_door = door("Door_Observation", (1700, 200, 0), 0.0, mat("MI_Door"),
                    bLocked=True, LockedMessage="Locked. The guard has the code.")
    girl_door = door("Door_SubjectG", (2300, 200, 0), 0.0, mat("MI_Door"),
                     bLocked=True, LockedMessage="Subject G's room. Check on her through the observation window first.")
    door("Door_StorageA", (1700, -200, 0), 0.0, mat("MI_Door"),
         bLocked=True, LockedMessage="Storage A. Not on your rounds tonight.")
    # Wing C: after Grifinik and the girl go through, it shuts behind them; the guard's Level 3 card opens it
    wing_door = door("Door_WingC", (2700, 0, 0), 90.0, mat("MI_SecurityDoor"),
                     bLocked=True, LockedMessage="Wing C is sealed. Authorized personnel only.",
                     bRequiresCard=True, RequiredCard="Level3", CardLabel="the Level 3 keycard",
                     Prompt="[E] Open Wing C door")
    door("Door_Security_Office", (600, 600, 0), 0.0, mat("MI_Door"),
         bLocked=True, LockedMessage="Security Office. Nothing for you in there tonight.")
    lift_door = door("Door_Elevator", (cx(9) + S / 2, cy(20), 0), 90.0, mat("MI_ExitDoor"),
                     bRequiresCard=True, RequiredCard="Level3", CardLabel="the Level 3 keycard",
                     Prompt="[E] Open the service elevator")
    lift_top_door = door("Door_Elevator_Top", (cx(3) + S / 2, cy(28), 0), 90.0, mat("MI_ExitDoor"), Prompt="")

    # lockers in the staff lobby (the open side faces the room); you run in from the middle of the lobby
    lobby = [(cx(11) + 100, cy(18) + 125, 0.0), (cx(12) + 100, cy(18) + 125, 0.0),
             (cx(11) + 100, cy(22) - 125, 180.0), (cx(12) + 100, cy(22) - 125, 180.0)]
    lobby_lockers = [locker(f"Locker_Lobby_{i + 1}", (x, y, 0), yaw) for i, (x, y, yaw) in enumerate(lobby)]
    lobby_paths = [run_path([(cx(12), cy(20)), (x, y - 110 if yaw == 0.0 else y + 110)]) for x, y, yaw in lobby]

    skin, helmet = mat("MI_Skin"), mat("MI_Helmet")
    girl = story_actor("BP_StoryActor", "Girl_SubjectG", (2200, 500, 75), (0.45, 0.45, 1.5), mat("MI_Girl"), 180.0,
                       head=skin, DisplayName="Girl", MoveSpeed=230.0, bSweepRoute=False,
                       RouteA=leader_route(), RouteB=[V(2235, 610, 75)])
    give_body(girl, "Girl", 0.83, quinn=True)
    # Grifinik waits invisible just inside the door, behind where the soldiers will stand
    grif = story_actor("BP_Grifinik", "Grifinik", (2300, 250, 110), (0.6, 0.6, 2.2), mat("MI_Grifinik"), 90.0,
                       head=mat("MI_Grifinik"), DisplayName="Grifinik", MoveSpeed=230.0, bSweepRoute=False,
                       RouteA=leader_route(40.0, 40.0, 110.0, end=GRIF_END), RouteB=[V(2300, 400, 110)])
    give_body(grif, "Grifinik", 1.22)
    # the Foundation guard who walks you from the hub to Observation B and then to the girl's door
    escort = story_actor("BP_StoryActor", "Guard_Escort", (430, 110, 90), (0.55, 0.55, 1.8), mat("MI_Guard"), 180.0,
                         head=skin, DisplayName="Guard", MoveSpeed=150.0, bSweepRoute=False,
                         RouteA=[V(700, 90, 90), V(1090, 95, 90)],
                         RouteB=[V(1300, 95, 90), V(1700, 95, 90), V(1700, 330, 90), V(1600, 680, 90)],
                         RouteC=[V(1700, 330, 90), V(1730, 80, 90), V(2120, 70, 90)])
    give_body(escort, "Guard")
    # ...and where he lies afterwards (shown once you get up)
    fallen_escort = story_actor("BP_StoryActor", "Fallen_Escort", (2450, -110, 90), (0.55, 0.55, 1.8),
                                mat("MI_Guard"), 30.0, head=skin, folder="Story/FallenGuards", DisplayName="Guard")
    give_body(fallen_escort, "Guard", dead=True, death=1)
    fe_blood = box("Fallen_Escort_Blood", (*chest_spot(2450, -110, 30.0, 1), 1), (150, 110, 2), BLOOD,
                   "Story/FallenGuards", shape=L.CYLINDER, yaw=50, collision="NoCollision")
    bleed(fallen_escort, fe_blood)

    # the four soldiers in grey and red: first seen down the Wing C corridor, then they come for the girl
    soldiers, pools = [], []
    finals = [(2130, 310), (2250, 350), (2370, 350), (2490, 320)]   # a line between you and the door
    for i, lane in enumerate((-120, -40, 40, 120)):
        off = -60 + 40 * i
        fx, fy = finals[i]
        s = story_actor("BP_StoryActor", f"Soldier_{i + 1}", (3300 + 130 * i, lane, 90), (0.55, 0.55, 1.8),
                        SOLDIER, 180.0, head=helmet, DisplayName="Soldier", MoveSpeed=260.0, bSweepRoute=False,
                        WanderSpeed=40.0, RouteA=[V(2750, lane, 90), V(2300 + off, 60, 90), V(2300 + off * 0.5, 260, 90), V(fx, fy, 90)])
        give_body(s, "Soldier", rifle=True, death=0)   # shot from the front: they fall back, into the room
        soldiers.append(s)
        pool = box(f"BloodPool_{i + 1}", (fx, fy, 1), (130 + 20 * (i % 2), 110, 2), BLOOD, "Story", shape=L.CYLINDER,
                   collision="NoCollision")
        bleed(s, pool, appears=True)   # shown under each soldier once he has fallen
        pool.set_actor_hidden_in_game(True)
        pools.append(pool)

    # where the cutscene puts you (facing the door) and the girl (behind you); where the shove throws you
    player_spot = spawn(unreal.TargetPoint, (2300, 545, 100), -90.0, "Cutscene_PlayerSpot", "Story")
    girl_spot = spawn(unreal.TargetPoint, (2300, 700, 75), 0.0, "Cutscene_GirlSpot", "Story")
    shove_spot = spawn(unreal.TargetPoint, (2300, 420, 100), -90.0, "ShoveSpot", "Story")

    # things to talk to / look at while you're locked in with her
    girl_tp = talk_point("Talk_Girl", (2200, 500, 85), (0.7, 0.7, 1.6), 0, "[E] Talk to her", attach_to=girl)
    talk_point("Talk_Drawings", (2580, 500, 150), (0.35, 2.6, 1.0), 1, "[E] Look at the drawings")
    talk_point("Talk_Bed", (2490, 660, 40), (1.9, 1.1, 0.7), 2, "[E] Look at the bed")
    talk_point("Talk_Window", (2025, 500, 200), (0.3, 3.0, 2.0), 3, "[E] Look through the window")

    # SCP-682. RouteA: out of the broken chamber to the girl. RouteC: to you, to sniff you.
    # RouteB: out of the chamber into the corridor (when it chases you again) and back home.
    home = (cx(25), cy(22), 60)
    sniff = (cx(19) + 330, cy(20), 60)
    monster = story_actor("BP_SCP682", "SCP-682", home, (4.0, 1.6, 1.2), mat("MI_Monster"), 90.0,
                          shape=L.CUBE, DisplayName="SCP-682", bSweepRoute=False, ChaseSpeed=430.0,
                          RouteA=[V(cx(25), cy(20) - 380, 60)],
                          RouteB=[V(cx(25), cy(20), 60), V(*home)],
                          RouteC=[V(cx(24), cy(20), 60), V(*sniff)])
    # where you hide and watch the 682 scene (west end of the chamber, looking east along the glass)
    spy_spot = spawn(unreal.TargetPoint, (cx(19), cy(20), 100), 0.0, "SpySpot", "Story")
    # the chase: run west into the staff lobby; once you cross into it, 682 nearly gets you, turns back, and its
    # tail brings the ceiling down in the corridor behind you
    setp(monster, NearMissX=NEAR_MISS_X)
    rubble = build_rubble()
    lobby_spot = spawn(unreal.TargetPoint, (cx(12), cy(20), 100), 180.0, "LobbySpot", "Story")

    # story triggers (box is 200x200x200 at scale 1)
    trigger(1, (1850, 500, 0), (1.2, 2.5, 1.5))                        # Observation B, in front of the glass
    trigger(2, (2300, 60, 0), (1.6, 0.9, 1.5))                         # in front of the girl's door: the shove
    chase = trigger(3, (cx(19), cy(20), 0), (1.0, 2.0, 1.5))           # west end of the 682 chamber (chase again)
    trigger(4, (cx(8) + 150, cy(19) - 200, 0), (2.0, 2.0, 1.5))        # inside the service elevator

    checkpoint = spawn(unreal.TargetPoint, (cx(23), cy(20), 100), 180.0, "Checkpoint_Chase", "Story")
    lift_bottom = spawn(unreal.TargetPoint, (cx(8) + 200, cy(19) - 200, 100), 0.0, "Elevator_Bottom", "Story")
    lift_top = spawn(unreal.TargetPoint, (cx(2) + 200, cy(27) - 200, 100), 0.0, "Elevator_Top", "Story")

    # soldiers waiting in the elevator (if you answer the phone) and in the hangar at the top
    lb = (cx(8) + 200, cy(19) - 200)
    lift_soldiers = []
    for i, (dx, dy, yaw) in enumerate(((-300, 300, 0), (-300, -300, 0), (310, 300, -90))):
        lift_soldiers.append(give_body(story_actor("BP_StoryActor", f"Soldier_Elevator_{i + 1}",
                                                   (lb[0] + dx, lb[1] + dy, 90), (0.55, 0.55, 1.8), SOLDIER, yaw,
                                                   head=helmet, DisplayName="Soldier", MoveSpeed=120.0,
                                                   bSweepRoute=False, WanderSpeed=50.0), "Soldier", rifle=True))
    end_soldiers = []
    for i, (c, r) in enumerate(((5, 26), (5, 29), (6, 25), (6, 28), (6, 31), (8, 26), (8, 29), (10, 28))):
        end_soldiers.append(give_body(story_actor("BP_StoryActor", f"Soldier_Hangar_{i + 1}", cell(c, r, 90),
                                                  (0.55, 0.55, 1.8), SOLDIER, 180.0, head=helmet, DisplayName="Soldier",
                                                  MoveSpeed=120.0, bSweepRoute=False, WanderSpeed=60.0),
                                      "Soldier", rifle=True))

    # dead Foundation guards all along the route (Grifinik collects every one of them)
    spots = fallen_positions()
    fallen = [fallen_guard(i + 1, x, y, yaw) for i, (x, y, yaw) in enumerate(spots)]
    grif_path = [(v.x, v.y) for v in leader_route(40.0, 40.0, 110.0, end=GRIF_END)]
    far = [(i + 1, round(dist_to_path(x, y, grif_path))) for i, (x, y, _y) in enumerate(spots)
           if dist_to_path(x, y, grif_path) > COLLECT_RANGE - 80]
    if far:
        err(f"fallen guards too far from Grifinik's path to be collected: {far}")
    if not 30 <= len(fallen) + 1 <= 40:
        err(f"{len(fallen) + 1} dead guards, expected 30-40")
    hide_spots, hide_paths = build_hiding_spots([(x, y, yaw, death_for(x, y, yaw)) for x, y, yaw in spots] +
                                                [(2450, -110, 30.0, 1)])
    hide_spots += lobby_lockers
    hide_paths += lobby_paths
    check_run_paths(lobby_lockers, [(x, y) for x, y, _w in lobby], lobby_paths)

    # director: one actor that runs the whole mission
    d = spawn_bp("BP_StoryDirector", (300, 0, 320), 0.0, "StoryDirector", "Story")
    setp(d, Girl=girl, Grifinik=grif, Monster=monster, GirlDoor=girl_door, WingDoor=wing_door, GuardCard=kc3,
         ChaseTrigger=chase, Checkpoint=checkpoint, ChamberGlass=chamber_glass, Escort=escort, SecurityDoor=sec_door,
         ObsDoor=obs_door, PlayerSpot=player_spot, GirlSpot=girl_spot, ShoveSpot=shove_spot, HideSpots=hide_spots,
         HideRunA=[V(p[0][0], p[0][1], 100.0) for p in hide_paths], HideRunB=[V(p[1][0], p[1][1], 100.0) for p in hide_paths],
         HideRunC=[V(p[2][0], p[2][1], 100.0) for p in hide_paths],
         FallenEscort=fallen_escort, FallenEscortBlood=fe_blood, GirlTalkPoint=girl_tp, LiftDoor=lift_door,
         LiftTopDoor=lift_top_door, LiftBottom=lift_bottom, LiftTop=lift_top, DebugStart=0, SpySpot=spy_spot,
         Soldiers=soldiers, LiftSoldiers=lift_soldiers, EndSoldiers=end_soldiers, BloodPools=pools,
         Fallen=[fallen_escort] + fallen, Rubble=rubble, LobbySpot=lobby_spot,
         MainLights=main_lights, AlarmLights=alarm_lights)
    for prop in ("Girl", "Grifinik", "Monster", "GirlDoor", "WingDoor", "GuardCard", "ChaseTrigger", "Checkpoint",
                 "ChamberGlass", "Escort", "SecurityDoor", "ObsDoor", "PlayerSpot", "GirlSpot", "ShoveSpot",
                 "FallenEscort", "FallenEscortBlood", "GirlTalkPoint", "LiftDoor", "LiftTopDoor",
                 "LiftBottom", "LiftTop", "SpySpot", "LobbySpot"):
        try:
            if d.get_editor_property(prop) is None:
                err(f"director.{prop} is not set")
        except Exception as e:
            err(f"director.{prop}: {e}")
    for prop, n in (("Soldiers", 4), ("LiftSoldiers", 3), ("EndSoldiers", 8), ("BloodPools", 4), ("Fallen", len(fallen) + 1),
                    ("HideSpots", len(hide_spots)), ("HideRunA", len(hide_spots)), ("HideRunB", len(hide_spots)),
                    ("HideRunC", len(hide_spots)),
                    ("Rubble", len(rubble)),
                    ("MainLights", len(main_lights)), ("AlarmLights", len(alarm_lights))):
        try:
            got = len(d.get_editor_property(prop))
            if got != n:
                err(f"director.{prop} has {got}, expected {n}")
        except Exception as e:
            err(f"director.{prop}: {e}")
    log(f"{len(fallen) + 1} dead guards (with the escort), leaders' route {route_length():.0f} cm "
        f"= {route_length() / 115.0 / 60:.1f} min at their walking speed (LEAD_SPEED in build_gameplay.py)")

# ---------------------------------------------------------------------------

def new_level():
    if L.EAL.does_asset_exist(MAP):
        # reuse the existing map (it may be the editor's startup map, which can't be deleted while loaded)
        if not LES.load_level(MAP):
            raise RuntimeError("could not load " + MAP)
        keep = (unreal.WorldSettings,)
        actors = [a for a in EAS.get_all_level_actors() if not isinstance(a, keep)]
        EAS.destroy_actors(actors)
        left = [a.get_name() for a in EAS.get_all_level_actors() if not isinstance(a, keep)]
        log(f"cleared {len(actors)} old actors, left: {left}")
        return
    L.open_blank_map()
    L.ensure_dir(L.MAP_DIR)
    ok = False
    try:
        ok = LES.new_level(MAP, False)
    except TypeError:
        ok = LES.new_level(MAP)
    if not ok:
        raise RuntimeError("new_level failed")


def main():
    global WALL, FLOOR, CEIL, GLASS_M, DESK, LOCKER, HAZARD, DARK, GUARD_M, SKIN, BLOOD, SOLDIER, LIFT_M
    try:
      with L.tool_raising_exceptions():
        new_level()
        WALL, FLOOR, CEIL = mat("MI_Wall"), mat("MI_Floor"), mat("MI_Ceiling")
        GLASS_M, DESK, LOCKER, HAZARD, DARK = mat("M_Glass"), mat("MI_Desk"), mat("MI_Locker"), mat("MI_Hazard"), mat("MI_Phone")
        GUARD_M, SKIN, BLOOD, SOLDIER, LIFT_M = mat("MI_Guard"), mat("MI_Skin"), mat("MI_Blood"), mat("MI_Soldier"), mat("MI_Lift")

        chamber_glass = build_geometry()
        main_l, alarm_l = build_lights()
        build_signs()
        build_gameplay_actors(chamber_glass, main_l, alarm_l)

        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        ws = world.get_world_settings()
        setp(ws, default_game_mode=L.bp_class("BP_BreakoutGameMode"))

        if not LES.save_current_level():
            err("save_current_level returned False")
        log(f"level built: {_count['n']} boxes, {len(main_l)} main lights, {len(alarm_l)} alarm lights")
    except Exception:
        import traceback
        err("FATAL: " + traceback.format_exc())
    L.report(REPORT)


WALL = FLOOR = CEIL = GLASS_M = DESK = LOCKER = HAZARD = DARK = GUARD_M = SKIN = BLOOD = SOLDIER = LIFT_M = None
main()
