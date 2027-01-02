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
  r21-23 the six HOLDING cells (c14-19) the chase runs through, then MAINTENANCE S (c13-18, r24-25) and the
         CHANGING ROOM (c10-13, r23) into the staff lobby
  r24-35 OUTSIDE (c4-11): the yard behind the facility with the helicopter, open to the sky; the top of the
         elevator (c2-3, r27-28) opens onto it. Only reached by the elevator

Around the route, the rest of the facility (MAZE_CORRIDORS / MAZE_ROOMS below): a ring corridor on row -3
with the archive, records, four cells, generator hall, pump room and high security storage north of it;
quarters, security, lab storage, a clean room, decontamination, specimen and cold storage between the ring and
row 2; showers, a locker room, a break room and the west maintenance block along the west spine (column 1);
safe-class storage, research lab B, three cells, surgery, imaging, storage B, kennels, a library and a quiet
room in the middle block (row 7, column 17, row 13); the east wing along the east spine (column 38): isolation,
quarantine, morgue, security, reactor control, three cells, the incinerator and the motor pool; and the lower
level along row 26 (maintenance, the 682 service access, storage, pump room 2, three cells, deep storage, the
transformer room). Nothing out there is needed for the story. While you follow Grifinik and the girl,
invisible walls close the way into the north ring (and everything north of it) and the east wing (and the lower
level behind it): see build_gates.

Route of Grifinik and the girl (they walk side by side, Grifinik 35 cm right of the corridor's middle and the
girl beside him on his left; they never stand and wait where you can see them, only out of your sight, and
never step into the side rooms. The dead guards glow and are gone a few seconds after you have seen them):
Wing C door ->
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
import env_art  # noqa: E402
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
    if collision in (None, "BlockAll") and not pitch and not label.startswith(("Rubble", "Shutter")):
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
zone("OUTSIDE", 4, 11, 24, 35)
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
    ((3, 28), (4, 28)),                              # service elevator (top) -> outside
)}
GLASS = {_edge((c, 20), (c, 21)) for c in range(20, 31)}   # the 682 chamber's glass front
# the walls between the holding cells that SCP-682 smashes through during the chase (row 22, the middle of each
# cell): built as separate pieces (SmashWall_N) instead of being part of the grid walls
SMASH_EDGES = [_edge((c, 22), (c - 1, 22)) for c in range(19, 14, -1)]
# where it runs (through those walls): out of the corridor into HOLDING 1, west along row 22, then the doors of
# the maintenance room and the changing room, to the staff lobby
CHASE_PATH = [(19, 20), (19, 22), (14, 22), (14, 24), (13, 24), (13, 23), (10, 23), (10, 22)]


# ---------------------------------------------------------------------------
# The rest of the facility: a maze of corridors and 63 more rooms around the route
# ---------------------------------------------------------------------------
# Grifinik's route stays where it is. New corridors branch off it (a sign hangs where they do), loop back
# into it or end in dead ends, and every new room has a sign over its doorway. You can explore all of it
# while you follow them (they wait for you out of sight), but nothing out there is needed for the story.

# corridors: (c0, c1, r0, r1) rectangles of corridor cells
MAZE_CORRIDORS = [
    (1, 30, -3, -3),      # the north ring
    (31, 37, -3, -3),     # ...on to the east wing
    (1, 1, -2, 9),        # west spine, north part (joins the first corridor at row 10)
    (1, 1, 11, 20),       # west spine, south part
    (2, 9, 2, 2),         # row 2 west: from the west spine to the corner at column 10
    (10, 10, -2, 1),      # column 10 goes on north to the ring
    (24, 24, -2, 1),      # column 24 goes on north to the ring
    (12, 12, 3, 6),       # from the corridor to the lab south into the middle block
    (11, 23, 7, 7),       # row 7 across the middle block: column 10 to column 24
    (17, 17, 8, 13),      # column 17 south
    (11, 16, 13, 13),     # row 13 west (dead end)
    (2, 7, 15, 15),       # row 15 in the west maintenance block (dead end at the supply room)
    (30, 30, -2, 9),      # column 30: from the ring past cold storage down into the cafeteria
    (31, 37, 5, 5),       # row 5 east
    (38, 38, -3, 26),     # the east spine
    (33, 37, 15, 15),     # row 15 east: from column 32 to the east spine
    (13, 37, 26, 26),     # the lower corridor along the south (dead end in the west)
]

# rooms: (zone, sign, kind, c0, c1, r0, r1, doorways); a doorway is (cell in the room, the cell outside it)
MAZE_ROOMS = [
    # north of the ring
    ("ARCHIVE", "ARCHIVE", "shelves", 2, 5, -7, -4, [((3, -4), (3, -3))]),
    ("RECORDS", "RECORDS", "shelves", 6, 9, -7, -4, [((8, -4), (8, -3))]),
    ("CELL_N1", "CELL N-1", "cell", 11, 12, -6, -4, [((11, -4), (11, -3))]),
    ("CELL_N2", "CELL N-2", "cell", 13, 14, -6, -4, [((13, -4), (13, -3))]),
    ("CELL_N3", "CELL N-3", "cell", 15, 16, -6, -4, [((15, -4), (15, -3))]),
    ("CELL_N4", "CELL N-4", "cell", 17, 18, -6, -4, [((17, -4), (17, -3))]),
    ("OBS_N", "OBSERVATION N", "office", 19, 21, -7, -4, [((20, -4), (20, -3))]),
    ("GENERATOR", "GENERATOR HALL", "machines", 22, 27, -7, -4, [((23, -4), (23, -3)), ((26, -4), (26, -3))]),
    ("PUMPS_N", "PUMP ROOM 1", "tanks", 28, 30, -7, -4, [((29, -4), (29, -3))]),
    ("HIGH_SEC", "HIGH SECURITY STORAGE", "vault", 31, 37, -7, -4, [((34, -4), (34, -3))]),
    # between the ring and the corridor through the lab
    ("QUARTERS_A", "QUARTERS A", "bunks", 2, 5, -2, 1, [((3, 1), (3, 2))]),
    ("QUARTERS_B", "QUARTERS B", "bunks", 6, 9, -2, 1, [((7, 1), (7, 2)), ((8, -2), (8, -3))]),
    ("SECURITY_N", "SECURITY N", "security", 11, 12, -2, 1, [((11, 0), (10, 0))]),
    ("LAB_STORE", "LAB STORAGE", "storage", 13, 15, -2, -1, [((14, -2), (14, -3))]),
    ("CLEAN_ROOM", "CLEAN ROOM", "lab", 16, 18, -2, -1, [((17, -2), (17, -3))]),
    ("DECON", "DECONTAMINATION", "showers", 19, 20, -2, 1, [((19, -2), (19, -3))]),
    ("SPECIMENS", "SPECIMEN STORAGE", "storage", 21, 23, -2, 1, [((23, 0), (24, 0))]),
    ("COLD_STORE", "COLD STORAGE", "storage", 25, 29, -2, 1, [((25, 0), (24, 0)), ((29, -1), (30, -1))]),
    ("RECEIVING", "RECEIVING", "crates", 25, 29, 2, 4, [((29, 3), (30, 3))]),
    ("COMMS", "COMMUNICATIONS", "servers", 31, 34, -2, 4, [((32, 4), (32, 5))]),
    ("ARCHIVE_E", "ARCHIVE E", "shelves", 35, 37, -2, 4, [((36, 4), (36, 5))]),
    # the west wing
    ("SHOWERS", "SHOWERS", "showers", 2, 4, 3, 5, [((3, 3), (3, 2))]),
    ("LOCKER_RM", "LOCKER ROOM", "lockers", 5, 6, 3, 5, [((5, 3), (5, 2))]),
    ("BREAK_W", "BREAK ROOM", "kitchen", 7, 9, 3, 6, [((9, 5), (10, 5))]),
    ("JANITOR", "JANITOR", "storage", 2, 2, 6, 9, [((2, 7), (1, 7))]),
    # the middle block (between column 10, column 24, the lab and row 17)
    ("CONT_LOW", "SAFE-CLASS STORAGE", "lockers", 13, 16, 5, 6, [((14, 6), (14, 7))]),
    ("LAB_B", "RESEARCH LAB B", "lab", 19, 23, 3, 6, [((21, 6), (21, 7)), ((23, 4), (24, 4))]),
    ("CELL_M1", "CELL M-1", "cell", 11, 12, 8, 9, [((11, 8), (11, 7))]),
    ("CELL_M2", "CELL M-2", "cell", 13, 14, 8, 9, [((13, 8), (13, 7))]),
    ("CELL_M3", "CELL M-3", "cell", 15, 16, 8, 9, [((15, 8), (15, 7))]),
    ("SURGERY", "SURGERY", "medical", 18, 20, 8, 10, [((18, 9), (17, 9))]),
    ("IMAGING", "IMAGING", "medical", 21, 23, 8, 10, [((22, 8), (22, 7))]),
    ("STORAGE_B", "STORAGE B", "crates", 11, 16, 10, 12, [((16, 11), (17, 11))]),
    ("KENNELS", "KENNELS", "kennels", 18, 23, 11, 13, [((18, 12), (17, 12))]),
    ("LIBRARY", "LIBRARY", "shelves", 11, 13, 14, 16, [((12, 14), (12, 13))]),
    ("QUIET_RM", "QUIET ROOM", "benches", 14, 16, 14, 16, [((15, 14), (15, 13))]),
    # the west maintenance block
    ("MAINT_W", "MAINTENANCE", "machines", 2, 4, 11, 14, [((2, 12), (1, 12))]),
    ("WORKSHOP", "WORKSHOP", "workshop", 5, 7, 13, 14, [((6, 14), (6, 15))]),
    ("BOILER", "BOILER ROOM", "machines", 2, 4, 16, 19, [((3, 16), (3, 15))]),
    ("WATER", "WATER TREATMENT", "tanks", 5, 7, 16, 18, [((6, 16), (6, 15))]),
    ("SUPPLY", "SUPPLY", "crates", 8, 9, 13, 18, [((8, 15), (7, 15))]),
    ("SECURITY_W", "SECURITY W", "security", 2, 7, 20, 22, [((2, 20), (1, 20))]),
    # the east wing
    ("ISOLATION", "ISOLATION WARD", "medical", 33, 37, 6, 9, [((34, 6), (34, 5))]),
    ("QUARANTINE", "QUARANTINE", "medical", 33, 37, 10, 14, [((35, 14), (35, 15))]),
    ("MORGUE", "MORGUE", "morgue", 33, 37, 16, 19, [((35, 16), (35, 15))]),
    ("SECURITY_E", "SECURITY E", "security", 33, 37, 20, 23, [((37, 21), (38, 21))]),
    ("REACTOR", "REACTOR CONTROL", "consoles", 39, 43, -3, 2, [((39, 0), (38, 0))]),
    ("CELL_E1", "CELL E-1", "cell", 39, 41, 4, 6, [((39, 5), (38, 5))]),
    ("CELL_E2", "CELL E-2", "cell", 39, 41, 8, 10, [((39, 9), (38, 9))]),
    ("CELL_E3", "CELL E-3", "cell", 39, 41, 12, 14, [((39, 13), (38, 13))]),
    ("INCINERATOR", "INCINERATOR", "machines", 39, 43, 16, 19, [((39, 17), (38, 17))]),
    ("MOTOR_POOL", "MOTOR POOL", "vehicles", 39, 43, 21, 25, [((39, 23), (38, 23))]),
    # the chase (v8): six narrow holding cells south of the 682 corridor, their doors zig-zag (top, bottom, top...),
    # then the maintenance room and the changing room into the staff lobby. SCP-682 goes straight through
    # the walls between the cells (SMASH_EDGES).
    ("HOLD_1", "HOLDING 1", "holding", 19, 19, 21, 23, [((19, 21), (19, 20)), ((19, 23), (18, 23))]),
    ("HOLD_2", "HOLDING 2", "holding", 18, 18, 21, 23, [((18, 21), (17, 21))]),
    ("HOLD_3", "HOLDING 3", "holding", 17, 17, 21, 23, [((17, 23), (16, 23))]),
    ("HOLD_4", "HOLDING 4", "holding", 16, 16, 21, 23, [((16, 21), (15, 21))]),
    ("HOLD_5", "HOLDING 5", "holding", 15, 15, 21, 23, [((15, 23), (14, 23))]),
    ("HOLD_6", "HOLDING 6", "holding", 14, 14, 21, 23, [((14, 23), (14, 24))]),
    ("CHANGING", "CHANGING ROOM", "lockers", 10, 13, 23, 23, [((13, 23), (13, 24)), ((10, 23), (10, 22))]),
    # the lower level along the south
    ("MAINT_S", "MAINTENANCE S", "machines", 13, 18, 24, 25, [((14, 24), (14, 23))]),
    ("CHAMBER_SVC", "682 SERVICE ACCESS", "machines", 20, 26, 24, 25, [((23, 25), (23, 26))]),
    ("STORE_D", "STORAGE D", "crates", 27, 33, 24, 25, [((30, 25), (30, 26))]),
    ("BREAK_S", "BREAK ROOM S", "kitchen", 34, 37, 24, 25, [((35, 25), (35, 26))]),
    ("STORAGE_C", "STORAGE C", "crates", 13, 17, 27, 30, [((15, 27), (15, 26))]),
    ("PUMPS_S", "PUMP ROOM 2", "tanks", 18, 21, 27, 30, [((19, 27), (19, 26))]),
    ("CELL_S1", "CELL S-1", "cell", 22, 23, 27, 29, [((22, 27), (22, 26))]),
    ("CELL_S2", "CELL S-2", "cell", 24, 25, 27, 29, [((24, 27), (24, 26))]),
    ("CELL_S3", "CELL S-3", "cell", 26, 27, 27, 29, [((26, 27), (26, 26))]),
    ("DEEP_STORE", "DEEP STORAGE", "crates", 28, 33, 27, 31, [((30, 27), (30, 26))]),
    ("TRANSFORMER", "TRANSFORMER ROOM", "machines", 34, 37, 27, 30, [((35, 27), (35, 26))]),
]

# Doorways with a real door (BP_Door, slides up); every other doorway is open. locked: says its message;
# open: the door stands open, slid up into the wall (a 200 cm doorway, no door actor); shut: closed, [E] opens it; card3: needs the Level 3 keycard (you have it by then);
# card4: needs Level 4 clearance (nobody has it). Rooms behind a locked door stay dark and empty.
ROOM_DOORS = {
    "ARCHIVE": ("shut", ""),
    "HIGH_SEC": ("card4", ""),
    "CELL_N1": ("locked", "Cell N-1. Sealed. The lock panel is dead."),
    "CELL_N2": ("open", ""),
    "CELL_N3": ("locked", "Cell N-3. Sealed from the inside."),
    "CELL_N4": ("open", ""),
    "SECURITY_N": ("card3", ""),
    "COMMS": ("shut", ""),
    "CELL_M1": ("open", ""),
    "CELL_M2": ("locked", "Cell M-2. The door will not move."),
    "CELL_M3": ("open", ""),
    "SECURITY_W": ("card3", ""),
    "ISOLATION": ("shut", ""),
    "QUARANTINE": ("locked", "Quarantine. Locked down by order of the site director."),
    "MORGUE": ("shut", ""),
    "SECURITY_E": ("card3", ""),
    "REACTOR": ("shut", ""),
    "CELL_E1": ("locked", "Cell E-1. Locked. Nothing answers when you knock."),
    "CELL_E2": ("open", ""),
    "CELL_E3": ("locked", "Cell E-3. Sealed. The lock panel is dead."),
    "INCINERATOR": ("shut", ""),
    "CELL_S1": ("open", ""),
    "CELL_S2": ("locked", "Cell S-2. Locked. The door is warm to the touch."),
    "CELL_S3": ("open", ""),
}

# Signs where a new corridor leaves the route (and two more inside the maze): (cell you come from, cell of the
# new corridor, text seen from where you come from, text seen from the new corridor). Where a corridor meets
# a corridor the sign hangs from the ceiling; where the new corridor goes out through a wall it is on the wall.
JUNCTION_SIGNS = [
    ((1, 10), (1, 9), "WEST WING", "WING C"),
    ((1, 10), (1, 11), "MAINTENANCE", "WING C"),
    ((10, 2), (10, 1), "NORTH WING", "WING C"),
    ((10, 2), (9, 2), "WEST WING", "WING C"),
    ((12, 2), (12, 3), "CONTAINMENT M", "WING C"),
    ((10, 7), (11, 7), "CONTAINMENT M", "WING C"),
    ((24, 7), (23, 7), "CONTAINMENT M", "WING C"),
    ((24, 2), (24, 1), "NORTH WING", "WING C"),
    ((30, 10), (30, 9), "NORTH WING", ""),
    ((32, 15), (33, 15), "EAST WING", "WING C"),
    ((37, -3), (38, -3), "EAST WING", "NORTH WING"),
    ((38, 26), (37, 26), "LOWER LEVEL", "EAST WING"),
]

# More dead guards out in the rest of the facility, far from Grifinik's route (like all the others they glow and
# are gone a few seconds after you have seen them). (x, y, yaw, death animation: 0 falls backward, 1 forward)
DEAD_ELSEWHERE = [
    (cx(5), cy(-3) + 60, 0.0, 1),          # the north ring
    (cx(27), cy(-3) - 50, 180.0, 0),
    (cx(38) + 50, cy(8), -90.0, 1),        # the east spine
    (cx(38) - 40, cy(20), 90.0, 0),
    (cx(20), cy(26) + 50, 0.0, 1),         # the lower corridor
    (cx(33), cy(26) - 40, 180.0, 1),
    (cx(1) + 40, cy(16), 90.0, 1),         # the west spine
    (cx(19), cy(7) - 50, 180.0, 0),        # row 7
    (cx(24), cy(-5), 0.0, 1),              # generator hall
    (cx(3), cy(-5), 90.0, 0),              # archive
    (cx(35), cy(18), 0.0, 1),              # morgue
    (cx(35), cy(22), 180.0, 0),            # security E
    (cx(40), cy(0), 90.0, 1),              # reactor control
    (cx(20), cy(12), 0.0, 1),              # kennels
    (cx(4), cy(-1), 0.0, 0),               # quarters A
    (cx(30), cy(29), 90.0, 1),             # deep storage
    (cx(41), cy(23), 180.0, 0),            # motor pool
]

MAZE_CELLS = set()   # the new corridor cells (lit a little more sparsely than the route)


def add_maze():
    for c0, c1, r0, r1 in MAZE_CORRIDORS:
        for c in range(c0, c1 + 1):
            for r in range(r0, r1 + 1):
                if ZONES.get((c, r), "COR") != "COR":
                    err(f"maze corridor over {ZONES[(c, r)]} at {(c, r)}")
                if (c, r) not in ZONES:
                    MAZE_CELLS.add((c, r))
                    ZONES[(c, r)] = "COR"
    for zn, _sign, _kind, c0, c1, r0, r1, _doors in MAZE_ROOMS:
        for c in range(c0, c1 + 1):
            for r in range(r0, r1 + 1):
                if (c, r) in ZONES:
                    err(f"room {zn} over {ZONES[(c, r)]} at {(c, r)}")
                ZONES[(c, r)] = zn
    for zn, _sign, _kind, _c0, _c1, _r0, _r1, doors in MAZE_ROOMS:
        for a, b in doors:
            if ZONES.get(a) != zn or not ZONES.get(b) or ZONES.get(b) == zn or abs(a[0] - b[0]) + abs(a[1] - b[1]) != 1:
                err(f"bad doorway of {zn}: {a} -> {b}")
            (DOORS if zn in ROOM_DOORS else OPEN).add(_edge(a, b))
    OPEN.add(_edge((30, 9), (30, 10)))   # column 30 comes down into the cafeteria


add_maze()


def doorway(a, b):
    """The middle of the edge between cell a and the next cell b, and the unit vector from a toward b."""
    return ((cx(a[0]) + cx(b[0])) / 2, (cy(a[1]) + cy(b[1])) / 2), (b[0] - a[0], a[1] - b[1])


def facing(ux, uy):
    """Yaw of the direction (ux, uy)."""
    return math.degrees(math.atan2(uy, ux))


def zone_at(x, y):
    return ZONES.get((round((x - 2900.0) / S), round((4000.0 - y) / S)))


def check_maze():
    """Every room and corridor can be reached on foot from the Wing C door (all doors open)."""
    def passable(a, b):
        za, zb = ZONES.get(a), ZONES.get(b)
        return bool(za and zb) and (za == zb or _edge(a, b) in OPEN or _edge(a, b) in DOORS)
    seen, todo = {(0, 10)}, [(0, 10)]
    while todo:
        c, r = todo.pop()
        for n in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)):
            if n not in seen and passable((c, r), n):
                seen.add(n)
                todo.append(n)
    lost = sorted({z for k, z in ZONES.items() if k not in seen} - {"CHAMBER", "OUTSIDE", "LIFTTOP", "WEST"})
    if lost:
        err(f"rooms you cannot reach from the Wing C door: {lost}")
    log(f"facility: {len(set(ZONES.values())) - 2} rooms, {sum(1 for z in ZONES.values() if z == 'COR')} corridor cells "
        f"({len(MAZE_CELLS)} new), all reachable from the Wing C door")


def edge_kind(a, b):
    za, zb = ZONES.get(a), ZONES.get(b)
    if za == zb:
        return None
    e = _edge(a, b)
    if e in GLASS or e in SMASH_EDGES:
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
    cs = [c for (c, r), z in ZONES.items() if z != "WEST"]
    rs = [r for (c, r), z in ZONES.items() if z != "WEST"]
    fx0, fx1, fy0, fy1 = room_rect(min(cs), max(cs), min(rs), max(rs))
    fc, fs = ((fx0 + fx1) / 2, (fy0 + fy1) / 2), (fx1 - fx0, fy1 - fy0)
    box("Floor_Facility", (*fc, -10), (*fs, 20), FLOOR)
    # the ceiling over everything but the yard outside (open sky there)
    ox0, ox1, oy0, oy1 = OUTSIDE_RECT
    for name, x0, x1, y0, y1 in (("West", fx0, ox0, fy0, fy1), ("East", ox1, fx1, fy0, fy1),
                                 ("North", ox0, ox1, oy1, fy1), ("South", ox0, ox1, fy0, oy0)):
        box(f"Ceiling_Facility_{name}", ((x0 + x1) / 2, (y0 + y1) / 2, H + 10), (x1 - x0, y1 - y0, 20), CEIL)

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
    box("GirlChair", (2050, 715, 22), (50, 50, 45), DESK, P)   # in the corner next to the window (she stands at it)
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
    build_outside()
    build_room_props()
    check_maze()
    return glass


# ---------------------------------------------------------------------------
# Outside: the yard behind the facility (no ceiling, night sky), the helipad and the waiting helicopter
# ---------------------------------------------------------------------------
OUTSIDE_RECT = (cx(4) - S / 2, cx(11) + S / 2, cy(35) - S / 2, cy(24) + S / 2)   # west x, east x, south y, north y
HELI_SPOT = (cx(8), cy(32))   # the helicopter (nose toward the elevator, west)
FLOOD_POLES = [(7200, -7900), (7200, -9700), (4800, -9800), (4700, -6100)]


SKY_CODE = """float3 d = normalize(-V);
float up = saturate(d.z);
float3 c = lerp(float3(0.30, 0.48, 1.0), float3(0.05, 0.10, 0.30), sqrt(up)) * Sky;
float3 cell = floor(d * 70.0);
float h = frac(sin(dot(cell, float3(127.1, 311.7, 74.7))) * 43758.5453);
float3 o = frac(sin(float3(dot(cell, float3(269.5, 183.3, 246.1)), dot(cell, float3(113.5, 271.9, 124.6)),
                           dot(cell, float3(419.2, 371.9, 61.7)))) * 43758.5453);
float r = length(d - normalize(cell + 0.2 + 0.6 * o));
float star = saturate((0.0017 - r) / 0.0012) * step(0.985, h) * (0.25 + 0.75 * frac(h * 971.0)) * saturate(up * 5.0);
return c + star * Stars;"""


def night_sky(at):
    """A huge ball around everything that you only see over the yard: very dark blue with faint stars. It glows by itself
    and is left out of the bounced light, so it does not light the yard."""
    mel, path = unreal.MaterialEditingLibrary, f"{L.MAT_DIR}/M_NightSky"
    if L.EAL.does_asset_exist(path):
        m = unreal.load_asset(path)
        mel.delete_all_material_expressions(m)
    else:
        m = L.asset_tools().create_asset("M_NightSky", L.MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    c = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
    pins = []
    for n in ("V", "Sky", "Stars"):
        pin = unreal.CustomInput()
        pin.set_editor_property("input_name", n)
        pins.append(pin)
    for k, v in (("code", SKY_CODE), ("description", "Night sky"), ("inputs", pins),
                 ("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)):
        c.set_editor_property(k, v)
    mel.connect_material_expressions(mel.create_material_expression(m, unreal.MaterialExpressionCameraVectorWS, -600, -100),
                                     "", c, "V")
    for i, (n, v) in enumerate((("Sky", 0.02), ("Stars", 0.6))):
        p = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -600, 50 + 100 * i)
        p.set_editor_property("parameter_name", n)
        p.set_editor_property("default_value", v)
        mel.connect_material_expressions(p, "", c, n)
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    L.EAL.save_loaded_asset(m, only_if_is_dirty=False)
    a = box("NightSky", at, (60000, 60000, 60000), m, "Outside", shape=L.SPHERE, collision="NoCollision")
    setp(a.static_mesh_component, cast_shadow=False, affect_dynamic_indirect_lighting=False,
         affect_distance_field_lighting=False, can_ever_affect_navigation=False)


def build_outside():
    O = "Outside"
    night_sky((HELI_SPOT[0], HELI_SPOT[1], 0))
    x0, x1, y0, y1 = OUTSIDE_RECT
    box("Outside_Ground", ((x0 + x1) / 2, (y0 + y1) / 2, 0.5), (x1 - x0, y1 - y0, 1), WALL, O)
    hx, hy = HELI_SPOT
    box("Helipad", (hx, hy, 1.5), (1500, 1500, 2), DARK, O, shape=L.CYLINDER, collision="NoCollision")
    box("Helipad_Ring", (hx, hy, 1.2), (1580, 1580, 2), HAZARD, O, shape=L.CYLINDER, collision="NoCollision")
    for name, dx, dy, sx, sy in (("H_L", 0, -170, 400, 50), ("H_R", 0, 170, 400, 50), ("H_M", 0, 0, 50, 340)):
        box(f"Helipad_{name}", (hx + dx, hy + dy, 3), (sx, sy, 2), HAZARD, O, collision="NoCollision")
    for i, (c, r, sx, sy, sz) in enumerate(((4, 33, 300, 200, 160), (11, 32, 200, 200, 200), (10, 35, 400, 250, 220),
                                            (5, 25, 250, 200, 120))):
        box(f"Outside_Crate_{i}", cell(c, r, sz / 2), (sx, sy, sz), DESK, O)
    box("Outside_Truck", cell(10, 25, 120), (700, 260, 240), DARK, O)
    for i, (x, y) in enumerate(FLOOD_POLES):
        box(f"Floodlight_{i}_Pole", (x, y, 400), (20, 20, 800), DARK, O)
        box(f"Floodlight_{i}_Lamp", (x, y, 800), (70, 70, 40), LOCKER, O)


# ---------------------------------------------------------------------------
# Furniture of the new rooms (graybox)
# ---------------------------------------------------------------------------
# Things against the walls: parts (name, offset along the wall, distance of its centre from the wall face,
# z of its centre, (along, depth, height), material)
WALL_ITEMS = {
    "shelf": [("Shelf", 0, 25, 110, (180, 50, 220), "LOCKER")],
    "cabinet": [("Cabinet", 0, 30, 90, (100, 60, 180), "LOCKER")],
    "desk": [("Desk", 0, 40, 37.5, (180, 80, 75), "DESK"), ("Monitor", -20, 25, 100, (60, 8, 45), "DARK")],
    "console": [("Console", 0, 45, 55, (200, 90, 110), "DARK"), ("Screen", 0, 12, 160, (160, 8, 80), "DARK")],
    "bunk": [("Bunk", 0, 45, 45, (200, 90, 90), "LOCKER"), ("BunkTop", 0, 45, 150, (200, 90, 15), "LOCKER")],
    "lockers": [("Lockers", 0, 30, 100, (200, 60, 200), "LOCKER")],
    "counter": [("Counter", 0, 35, 47.5, (200, 70, 95), "LOCKER")],
    "fridge": [("Fridge", 0, 40, 100, (90, 80, 200), "PAPER")],
    "stall": [("Stall", 0, 60, 105, (8, 120, 210), "WALL")],
    "cage": [("Cage", 0, 60, 75, (180, 120, 150), "DARK")],
    "drawers": [("Drawers", 0, 40, 110, (200, 80, 220), "LOCKER")],
    "bench": [("Bench", 0, 30, 22, (200, 60, 45), "DESK")],
    "workbench": [("Workbench", 0, 40, 45, (200, 80, 90), "DESK"), ("Vice", 50, 25, 100, (30, 20, 20), "DARK")],
    "pump": [("Pump", 0, 40, 60, (100, 80, 120), "DARK")],
    "crate": [("Crate", 0, 50, 50, (100, 100, 100), "DESK")],
    "bed": [("Bed", 0, 45, 40, (200, 90, 80), "PAPER")],
    "pipes": [("Pipes", 0, 25, 150, (180, 50, 300), "DARK")],
}
# Things in the middle of a room (one in every cell that is not against a wall): parts (name, offset along
# the room's long side, offset across it, z of its centre, size (along, across, height), material, shape)
MID_ITEMS = {
    "shelfrow": [("ShelfRow", 0, 0, 110, (300, 60, 220), "LOCKER", "cube")],
    "table": [("Table", 0, 0, 45, (300, 120, 90), "DESK", "cube"), ("Equipment", 60, 0, 120, (60, 50, 60), "DARK", "cube")],
    "desk": [("Desk", 0, 0, 37.5, (180, 80, 75), "DESK", "cube"), ("Monitor", -20, 20, 100, (60, 8, 45), "DARK", "cube")],
    "machine": [("Machine", 0, 0, 125, (260, 220, 250), "DARK", "cube"),
                ("MachineTop", 0, 0, 262, (160, 120, 25), "LOCKER", "cube")],
    "tank": [("Tank", 0, 0, 150, (200, 200, 300), "LOCKER", "cyl"), ("TankBase", 0, 0, 5, (240, 240, 10), "DARK", "cyl")],
    "rack": [("Rack", 0, 0, 110, (160, 80, 220), "DARK", "cube")],
    "medbed": [("Bed", 0, 0, 40, (200, 90, 80), "PAPER", "cube"), ("Drip", 60, 70, 90, (10, 10, 180), "DARK", "cube")],
    "cafetable": [("Table", 0, 0, 38, (160, 100, 76), "DESK", "cube")],
    "bench": [("Bench", 0, 0, 22, (240, 60, 45), "DESK", "cube")],
    "autopsy": [("Table", 0, 0, 42, (200, 90, 85), "PAPER", "cube"), ("Drain", 0, 0, 86, (40, 40, 2), "DARK", "cyl")],
    "vehicle": [("Vehicle", 0, 0, 110, (500, 220, 220), "DARK", "cube"), ("Cab", 150, 0, 255, (180, 200, 70), "DARK", "cube")],
}
# kind: (wall items, chance a place along the wall stays empty, gap between things (min, max), middle item,
#        middle items in every cell (1) or every other (2); "core" = one reactor core in the middle of the room)
ROOM_KINDS = {
    "shelves": (["shelf"], 0.15, (20, 60), "shelfrow", 1),
    "cell": (["bed"], 0.5, (150, 300), None, 1),
    "office": (["desk", "cabinet"], 0.3, (40, 120), "desk", 1),
    "machines": (["pipes", "cabinet"], 0.4, (60, 200), "machine", 1),
    "tanks": (["pump"], 0.3, (80, 200), "tank", 1),
    "bunks": (["bunk", "lockers"], 0.15, (40, 80), None, 1),
    "security": (["desk", "console", "lockers"], 0.3, (40, 120), None, 1),
    "storage": (["shelf"], 0.2, (20, 60), "shelfrow", 1),
    "lab": (["cabinet", "counter"], 0.3, (40, 120), "table", 1),
    "showers": (["stall"], 0.0, (120, 120), "bench", 1),
    "crates": (["shelf", "crate"], 0.3, (40, 120), "crates", 1),
    "servers": (["console"], 0.3, (40, 120), "rack", 1),
    "lockers": (["lockers"], 0.1, (10, 30), "bench", 1),
    "kitchen": (["counter", "fridge"], 0.2, (20, 80), "cafetable", 1),
    "medical": (["cabinet", "bed"], 0.3, (60, 150), "medbed", 1),
    "kennels": (["cage"], 0.1, (20, 40), None, 1),
    "benches": (["bench"], 0.3, (60, 160), "bench", 1),
    "workshop": (["workbench", "cabinet"], 0.2, (40, 100), "machine", 1),
    "morgue": (["drawers"], 0.0, (10, 20), "autopsy", 1),
    "consoles": (["console"], 0.1, (40, 80), "core", 0),
    "vehicles": (["crate", "shelf"], 0.4, (80, 200), "vehicle", 2),
}
WALL_INSET = 135.0   # things along a wall keep this far from the room's corners
DOOR_CLEAR = 200.0   # ...and this far (plus half their size) from a doorway


def room_rect(c0, c1, r0, r1):
    """The wall lines of a room: west x, east x, south y, north y."""
    return cx(c0) - S / 2, cx(c1) + S / 2, cy(r1) - S / 2, cy(r0) + S / 2


def dead_elsewhere_spots():
    """Where the dead out in the facility lie (feet and chest), so the furniture leaves them room."""
    out = []
    for x, y, yaw, death in DEAD_ELSEWHERE:
        out += [(x, y), chest_spot(x, y, yaw, death)]
    return out


def mid_parts(mid, rng):
    if mid != "crates":
        return MID_ITEMS[mid]
    parts = []
    for k in range(rng.randint(1, 3)):
        s = rng.uniform(90, 170)
        ox, oy = rng.uniform(-70, 70), rng.uniform(-70, 70)
        parts.append((f"Crate{k}", ox, oy, s / 2, (s, s, s), "DESK", "cube"))
        if rng.random() < 0.4:
            parts.append((f"Crate{k}Top", ox, oy, s + s * 0.3, (s * 0.6, s * 0.6, s * 0.6), "DESK", "cube"))
        if k == 0 and s > 150:
            break
    return parts


def build_room_props():
    """Graybox furniture in every new room: things along the walls and, in the bigger rooms, a row in the
    middle; never in front of a doorway or on one of the dead. Rooms behind a locked door stay empty."""
    keys = {"DESK": DESK, "LOCKER": LOCKER, "DARK": DARK, "WALL": WALL, "PAPER": mat("MI_Paper"), "HAZARD": HAZARD}
    shapes = {"cube": L.CUBE, "cyl": L.CYLINDER}
    avoid = dead_elsewhere_spots()
    all_doors = [e for room in MAZE_ROOMS for e in room[7]]
    n, left_out = 0, []      # (n counts on through all rooms; a piece that is left out keeps its number: placement.json
    #                          knows every piece by its label, with other numbers the models stay gray boxes)
    for zn, _sign, kind, c0, c1, r0, r1, doors in MAZE_ROOMS:
        if ROOM_DOORS.get(zn, ("",))[0] == "locked" or kind not in ROOM_KINDS:
            continue
        walls, skip, (g0, g1), mid, every = ROOM_KINDS[kind]
        rng = random.Random(sum((i + 1) * ord(ch) for i, ch in enumerate(zn)))
        x0, x1, y0, y1 = room_rect(c0, c1, r0, r1)
        dpts = [doorway(a, b)[0] for a, b in doors]
        # (the doorways that belong to the room next door: a cabinet stood in the one to the changing room, in the chase)
        theirs = [doorway(a, b)[0] for a, b in all_doors if (a, b) not in doors and
                  any(c0 <= c <= c1 and r0 <= r <= r1 for c, r in (a, b))]
        f = f"Props/Rooms/{zn}"

        def free(x, y, half):
            return all(math.dist((x, y), q) > DOOR_CLEAR + half for q in dpts) and \
                all(math.dist((x, y), q) > 120 + half for q in avoid)

        def in_their_way(x, y, half):
            if all(math.dist((x, y), q) > DOOR_CLEAR + half for q in theirs):
                return False
            left_out.append(f"{zn}_{n:03d}")
            return True

        for (sx, sy), (ux, uy), (nx, ny), length in (((x0, y1), (1, 0), (0, -1), x1 - x0), ((x0, y0), (1, 0), (0, 1), x1 - x0),
                                                     ((x0, y0), (0, 1), (1, 0), y1 - y0), ((x1, y0), (0, 1), (-1, 0), y1 - y0)):
            pos = WALL_INSET
            while True:
                item = WALL_ITEMS[rng.choice(walls)]
                along = max(p[4][0] for p in item)
                depth = max(p[2] + p[4][1] / 2 for p in item)
                if pos + along > length - WALL_INSET:
                    break
                ax, ay = sx + ux * (pos + along / 2), sy + uy * (pos + along / 2)
                spot = (ax + nx * depth / 2, ay + ny * depth / 2, max(along, depth) / 2)
                if rng.random() >= skip and free(*spot):
                    for name, off, dist, z, size, m in (() if in_their_way(*spot) else item):
                        box(f"{zn}_{name}_{n:03d}", (ax + ux * off + nx * (T / 2 + 2 + dist), ay + uy * off + ny * (T / 2 + 2 + dist), z),
                            size, keys[m], f, yaw=facing(ux, uy))
                    n += 1
                pos += along + rng.uniform(g0, g1)

        if mid == "core":   # the reactor: one core in the middle, a hazard ring on the floor round it
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            box(f"{zn}_CoreRing", (mx, my, 1), (420, 420, 2), HAZARD, f, shape=L.CYLINDER, collision="NoCollision")
            box(f"{zn}_Core", (mx, my, 170), (300, 300, 340), DARK, f, shape=L.CYLINDER)
            box(f"{zn}_CoreBand", (mx, my, 200), (310, 310, 40), HAZARD, f, shape=L.CYLINDER, collision="NoCollision")
            n += 1
        elif mid:
            long_x = (c1 - c0) >= (r1 - r0)
            for c in range(c0 + 1, c1):
                for r in range(r0 + 1, r1):
                    if every > 1 and (c + r) % every:
                        continue
                    mx, my = cx(c), cy(r)
                    if not free(mx, my, 160):
                        continue
                    parts = mid_parts(mid, rng)
                    for name, oa, oc, z, (sa, sc, sh), m, shape in (() if in_their_way(mx, my, 160) else parts):
                        px, py = (mx + oa, my + oc) if long_x else (mx - oc, my + oa)
                        box(f"{zn}_{name}_{n:03d}", (px, py, z), (sa, sc, sh), keys[m], f, shape=shapes[shape],
                            yaw=0.0 if long_x else 90.0)
                    n += 1
    log(f"furniture in the new rooms: {n} pieces, {len(left_out)} left out in front of a doorway of the room next door: {left_out}")

# ---------------------------------------------------------------------------
# Fallen Foundation guards (props: body + head + blood)
# ---------------------------------------------------------------------------


def girl_path():
    """Where the girl walks (Grifinik walks 40 cm beside her). They stay in the corridors and walk straight
    through the lab and the cafeteria; they never step into the side rooms."""
    return [(2300, 420), (2300, 0), cell(0, 10)[:2],
            cell(10, 10)[:2], cell(10, 2)[:2], cell(24, 2)[:2],            # past the offices and the armory, up column 10, through the lab
            cell(24, 12)[:2], cell(32, 12)[:2], cell(32, 17)[:2],          # past the server room, through the cafeteria, down column 32
            cell(15, 17)[:2], cell(15, 20)[:2], (cx(25) - 120, cy(20) - 80)]   # past the medical bay and the dormitory, to 682's glass


GRIF_END = (cx(25) + 150, cy(20) - 90)   # Grifinik's last step: at the glass (the girl beside him)
GRIF_SIDE = 35.0   # Grifinik walks this far right of the corridor's middle; the girl walks beside him on his left
                   # (GIRL_SIDE in build_gameplay.py), so together they walk down the middle

# The corridor legs of the route get a dead guard every 1100 cm (a little to the side, roughly along the
# corridor); every side room gets two, a few metres inside its doorway. Positions are fixed (seeded), so every
# build is the same.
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
    He lies in one of the poses of DEAD_POSES; the blood is under his chest. Only the forward and
    backward falls (the sideways ones throw the body 2 m to the side, into the wall), whichever lands him
    nearer the middle of the corridor."""
    f = "Story/FallenGuards"
    death = death_for(x, y, yaw)
    body = story_actor("BP_Guard", f"Fallen_{i:02d}", (x, y, 90), (0.55, 0.55, 1.8), GUARD_M, yaw,
                       head=SKIN, folder=f, DisplayName="Guard")
    give_body(body, "Guard", dead=True, death=death, pose=dead_pose(death))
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
    setp(c, intensity=float(lumens), attenuation_radius=float(radius), light_color=color, cast_shadows=shadows,
         source_radius=8.0, soft_source_radius=25.0,   # a lamp, not a tiny dot, mirrored in the floor
         max_draw_distance=9000.0, max_distance_fade_range=2000.0)   # far away it costs nothing
    return a


# the light of a room by what it is used for: (color, how strong compared with a corridor lamp)
WARM, NEUTRAL, COLD, DIM = (255, 226, 190), (255, 236, 210), (228, 239, 255), (255, 216, 170)
LIGHT_LOOK = {"lab": (COLD, 1.1), "medical": (COLD, 1.1), "showers": (COLD, 1.0), "servers": (COLD, 0.9),
              "cell": (COLD, 0.8), "kennels": (COLD, 0.8), "bunks": (WARM, 0.8), "kitchen": (WARM, 1.0),
              "office": (WARM, 1.0), "benches": (WARM, 0.9), "shelves": (NEUTRAL, 0.9), "machines": (DIM, 0.9),
              "tanks": (DIM, 0.9), "crates": (DIM, 0.9), "workshop": (DIM, 1.0), "storage": (NEUTRAL, 0.9)}
WEAK_LAMPS = {(1100, 0): 0.4}   # right in front of a wall: at full strength it burns a white spot into it
# the rooms of the story: cells (c0, c1, r0, r1), lamps (along x, along y), look
STORY_LIGHTS = [((13, 18, 0, 4), (3, 3), COLD, 1.0), ((26, 31, 10, 14), (3, 3), NEUTRAL, 1.0),
                ((3, 6, 7, 9), (2, 2), WARM, 1.0), ((5, 8, 11, 12), (2, 1), NEUTRAL, 1.2),
                ((25, 28, 5, 8), (2, 2), COLD, 0.9), ((20, 30, 21, 23), (4, 1), COLD, 1.1),
                ((10, 13, 18, 22), (2, 3), NEUTRAL, 1.0), ((8, 9, 19, 20), (1, 1), NEUTRAL, 1.1),
                ((18, 22, 14, 16), (3, 1), WARM, 1.1), ((26, 30, 18, 19), (3, 1), COLD, 0.9)]


# where the light of a ceiling lamp comes from: right under the ceiling (360) it burnt a white spot into it
LAMP_Z = 295


def shared_out(spots, power):
    """A room with several lamps: one is strong and throws shadows, the others are weaker (all the same: flat light from everywhere)."""
    if len(spots) < 2:
        return [(x, y, power, False) for x, y in spots]
    best = (len(spots) // 2) if len(spots) % 2 or len(spots) > 4 else 1
    return [(x, y, power * (1.4 if i == best else 0.72 + 0.1 * (i % 2)), i == best) for i, (x, y) in enumerate(spots)]


def lamp_grid(rect, nx, ny):
    """Lamp spots spread evenly over a room (west x, east x, south y, north y)."""
    x0, x1, y0, y1 = rect
    return [(x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny) for j in range(ny) for i in range(nx)]


def build_lights():
    main, alarm = [], []
    red = unreal.Color(r=255, g=52, b=32, a=255)
    night = unreal.Color(r=176, g=200, b=255, a=255)
    cold = unreal.Color(r=200, g=220, b=255, a=255)
    main_spots = [(250, -300), (250, 300), (750, -300), (750, 300), (600, 900), (1100, 0), (1700, 0), (2300, 0),
                  (1700, 500), (2300, 500), (1700, -500)]
    alarm_spots = [(500, 0), (600, 900), (1400, 0), (2400, 0), (1700, 500), (2300, 500), (1700, -500)]
    fills = [(950, 0), (1900, 0), (2000, 500)]   # faint cold emergency light between the red lamps
    # facility corridors: a light on every other cell, a red one on every third
    for (c, r), z in sorted(ZONES.items()):
        if z != "COR":
            continue
        if (c, r) in MAZE_CELLS:   # the new corridors: a little darker
            if (c + r) % 3 == 0:
                main_spots.append((cx(c), cy(r)))
            if (c + r) % 5 == 0:
                alarm_spots.append((cx(c), cy(r)))
            elif (c + r) % 5 == 2:
                fills.append((cx(c), cy(r)))
            continue
        if (c + r) % 2 == 0:
            main_spots.append((cx(c), cy(r)))
        if (c + r) % 3 == 0:
            alarm_spots.append((cx(c), cy(r)))
        elif (c + r) % 3 == 1:
            fills.append((cx(c), cy(r)))
    lamps = [(x, y, NEUTRAL, WEAK_LAMPS.get((x, y), 1.0), False) for x, y in main_spots]
    for cells, (nx, ny), color, power in STORY_LIGHTS:
        rect = room_rect(*cells)
        lamps += [(x, y, color, k, shadow) for x, y, k, shadow in shared_out(lamp_grid(rect, nx, ny), power)]
        alarm_spots += [(x + 60, y + 60) for x, y in lamp_grid(rect, max(1, nx - 1), 1)]
        fills += lamp_grid(rect, nx, 1)
    for zn, _sign, kind, c0, c1, r0, r1, _d in MAZE_ROOMS:
        if ROOM_DOORS.get(zn, ("",))[0] == "locked" or kind == "vault":
            continue   # nobody gets in there: left dark
        rect = room_rect(c0, c1, r0, r1)
        color, power = LIGHT_LOOK.get(kind, (NEUTRAL, 1.0))
        nx, ny = (max(1, math.ceil((n - 1) / 2)) for n in (c1 - c0 + 1, r1 - r0 + 1))   # up to 3 cells: one lamp
        if nx * ny == 1 and (c1 - c0 + 1) * (r1 - r0 + 1) >= 6:
            power *= 1.5
        lamps += [(x, y, color, k, shadow) for x, y, k, shadow in shared_out(lamp_grid(rect, nx, ny), power)]
        spots = lamp_grid(rect, max(1, nx - 1), max(1, ny - 1))
        alarm_spots += [(x + 60, y + 60) for x, y in spots]
        fills += spots
    fills += lamp_grid(room_rect(10, 13, 18, 22), 2, 2)   # the staff lobby: you must find the way to the elevator
    for i, (x, y, (r, g, b), power, shadow) in enumerate(lamps):
        main.append(point_light(f"Light_Main_{i:03d}", (x, y, LAMP_Z), 3500 * power, 950 if power < 1.3 else 1150,
                                unreal.Color(r=r, g=g, b=b, a=255), shadow, "Lights/Main"))
    # the alarm: red lamps, weak enough that the walls next to them keep their shape, and a little cold light
    for i, (x, y) in enumerate(alarm_spots):
        alarm.append(point_light(f"Light_Alarm_{i:03d}", (x, y, 335), 1150, 1200, red, i < 7, "Lights/Alarm"))
    for i, (x, y) in enumerate(fills):
        alarm.append(point_light(f"Light_AlarmFill_{i:03d}", (x, y, 260), 360, 1000, night, False, "Lights/Alarm"))
    # the top of the elevator and the yard outside have their own power: always on
    point_light("Light_LiftTop", (cx(2), cy(27), 370), 4500, 1400, cold, False, "Lights/Outside")
    for i, (c, r) in enumerate(((5, 27), (6, 25), (9, 26), (5, 31))):
        point_light(f"Light_Outside_{i}", (cx(c), cy(r), 500), 3000, 2000, cold, False, "Lights/Outside")
    hx, hy = HELI_SPOT
    for i, (x, y) in enumerate(FLOOD_POLES):   # floodlights on the poles, pointed at the helipad
        a = spawn(unreal.SpotLight, (x, y, 780), 0.0, f"Light_Flood_{i}", "Lights/Outside")
        a.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(vec(x, y, 780), vec(hx, hy, 0)), False)
        c = a.get_component_by_class(unreal.SpotLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        setp(c, intensity_units=unreal.LightUnits.LUMENS)
        # wide and weak: together they light the yard evenly, the concrete shows everywhere
        setp(c, intensity=4000.0, attenuation_radius=4500.0, outer_cone_angle=60.0, light_color=cold, cast_shadows=i < 2)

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


def label_text(text, loc, yaw, size=34.0, label=None, plate=True):
    """Wall sign on a dark plate, so you can read it next to a lamp too. The text faces the actor's +X direction (yaw 0 =
    readable from +X)."""
    a = spawn(unreal.TextRenderActor, loc, yaw, label or "Sign_" + text.replace(" ", "_"), "Signs")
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
    if plate:
        at, size = L.plate_behind(a)
        box("SignPlate_" + a.get_actor_label()[5:], at, size, DARK, "Signs", collision="NoCollision")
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
    label_text("HELIPAD", (cx(4) - 185, cy(28) + 140, 340), 0, 30)
    # the new rooms: a sign over every doorway, on the corridor side
    for zn, sign, _kind, _c0, _c1, _r0, _r1, doors in MAZE_ROOMS:
        for k, (a, b) in enumerate(doors):
            (mx, my), (ux, uy) = doorway(a, b)
            label_text(sign, (mx + ux * 15, my + uy * 15, 340), facing(ux, uy), 24 if len(sign) < 14 else 20,
                       label=f"Sign_Room_{zn}" + (f"_{k + 1}" if k else ""))
    # where the new corridors branch off: a plate hanging from the ceiling, readable from both sides
    for i, (a, b, front, back) in enumerate(JUNCTION_SIGNS):
        (mx, my), (ux, uy) = doorway(b, a)   # (ux, uy) points back to where you come from
        if edge_kind(a, b) is None:
            box(f"Sign_Junction_{i:02d}_Plate", (mx, my, 337), (230, 6, 46), DARK, "Signs", yaw=facing(ux, uy) + 90,
                collision="NoCollision")
            label_text(front, (mx + ux * 5, my + uy * 5, 352), facing(ux, uy), 24, label=f"Sign_Junction_{i:02d}",
                       plate=False)
            if back:
                label_text(back, (mx - ux * 5, my - uy * 5, 352), facing(-ux, -uy), 24, label=f"Sign_Junction_{i:02d}_Back",
                           plate=False)
        else:
            label_text(front, (mx + ux * 15, my + uy * 15, 340), facing(ux, uy), 24, label=f"Sign_Junction_{i:02d}")

# ---------------------------------------------------------------------------
# Gameplay actors
# ---------------------------------------------------------------------------

def door(label, loc, yaw, material, **props):
    d = spawn_bp("BP_Door", loc, yaw, label, "Gameplay/Doors")
    m = [c for c in d.get_components_by_class(unreal.StaticMeshComponent) if c.get_name().startswith("DoorMesh")]
    if m and not env_art.door_look(m[0], material):
        m[0].set_material(0, material)
    setp(d, **props)
    return d


def head_of(a):
    h = [c for c in a.get_components_by_class(unreal.StaticMeshComponent) if c.get_name().startswith("Head")]
    return h[0] if h else None


# Everyone wears a realistic body (import_characters.py, bo_lib.PEOPLE). Whoever has none imported: the template
# mannequins (Quinn for the girl), tinted per group (MI_Body_<Group>_A/B).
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


# How the dead lie (ArtSource/Anims/scripts/dead.py; patch_blueprints.py, dead_poses()): on the back or the side for who fell backward (0),
# on the face for who fell forward (1). Nobody lies at the end of the template's fall any more: a body out of sight never gets to that last
# picture, so it stood for 0.3 s, dropped on the spot and lay up to 1 m beside its blood (measured 2 Jan 2027).
DEAD_POSES = {0: ("Wide", "Curled_M", "Wound", "Side", "Wide", "Curled", "Wide_M", "Side_M", "Wound_M"),
              1: ("Crawl", "Face_M", "Crawl", "Crawl_M", "Face")}
_poses_used = {0: 0, 1: 0}


def dead_pose(death):
    """The next pose in turn, so neighbours lie differently."""
    name = DEAD_POSES[death][_poses_used[death] % len(DEAD_POSES[death])]
    _poses_used[death] += 1
    return name


def give_body(a, group, scale=1.0, quinn=False, rifle=False, dead=False, death=0, pose=None):
    """Show the group's realistic body, or the template mannequin in the group's colours, instead of the placeholder
    cylinder (the story actor's Body component, see build_gameplay.py). rifle: rifle poses and a black rifle; dead: lies dead."""
    sk = [c for c in a.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name().startswith("Body")]
    if not sk:
        err(f"{a.get_actor_label()}: no Body component")
        return a
    ox, oy = death_offset(death)
    real = L.real_body(group)
    if real:
        m, ma = real
        mb = L.second_material(group)
    else:
        m = mesh(QUINN if quinn else MANNY)
        ma, mb = mat(f"MI_Body_{group}_A"), mat(f"MI_Body_{group}_B")
    # the Blueprint applies these at BeginPlay; the component edits below are only for the editor view
    setp(a, bUseBody=True, BodyScale=float(scale), AnimSet=1 if rifle else 0, bStartDead=dead, DeathAnim=death,
         DeathOffset=vec(ox * scale, oy * scale, 0.0), BodyMesh=m, BodyMatA=ma, BodyMatB=mb,
         bRealBody=bool(real))
    if pose:
        anim = unreal.load_asset(f"/Game/Characters/Anims/A_Dead_{pose}")
        if anim is None:
            err(f"A_Dead_{pose} is missing (make_story_anims.py)")
        setp(a, DeadPose=anim)
    # setting the actor's properties made its components new: take the Body that is there now
    b = [c for c in a.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name().startswith("Body")][0]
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
        if g.get_name().startswith(("Gun", "Rifle")):   # (all its parts: RIFLE_PARTS in build_gameplay.py)
            g.set_visibility(rifle and not dead)
    return a


def story_actor(bp_name, label, loc, scale, material, yaw=0.0, shape=None, head=None, folder="Story", **props):
    a = spawn_bp(bp_name, loc, yaw, label, folder)
    a.set_actor_scale3d(vec(*scale))
    smc = a.static_mesh_component
    if shape:
        smc.set_static_mesh(mesh(shape))
    smc.set_material(0, material)
    smc.set_collision_profile_name("OverlapAllDynamic")   # (solid for you in the game: GrifinikManners.cpp)
    h = head_of(a)
    if h:
        h.set_collision_profile_name("NoCollision")
        if head is not None:
            h.set_material(0, head)
    setp(a, **props)
    return a


NEAR_MISS_X = 2900.0 + S * 14 - S / 2   # the staff lobby's east wall (between columns 13 and 14)
NEAR_MISS_Y = cy(22) - S / 2            # ...and its south wall: come in from the changing room and 682 nearly gets you


def build_rubble():
    """The ceiling that comes down in the doorway between the changing room and the staff lobby when SCP-682's
    tail smashes the wall. Hidden until then (the director shows it). Only the big heap blocks; the rest is looks."""
    x0, y0, f = cx(10), NEAR_MISS_Y, "Story/Rubble"
    ex, ey = cx(13) + S / 2, cy(20)   # the open edge between the lobby (13,20) and the corridor (14,20)
    nc = "NoCollision"
    parts = [
        box("Rubble_Heap", (x0, y0 - 20, 115), (390, 260, 230), WALL, f, collision="BlockAll"),
        box("Rubble_Heap_Top", (x0 + 20, y0 - 30, 245), (300, 180, 60), CEIL, f, yaw=12, collision=nc),
        box("Rubble_Slab_1", (x0 - 90, y0 + 40, 170), (260, 170, 22), CEIL, f, yaw=110, pitch=50, collision=nc),
        box("Rubble_Slab_2", (x0 + 100, y0 + 20, 200), (240, 160, 22), WALL, f, yaw=65, pitch=-55, collision=nc),
        box("Rubble_Beam", (x0 - 10, y0, 290), (26, 420, 26), DARK, f, yaw=10, pitch=25, collision=nc),
        box("Rubble_Chunk_1", (x0 + 50, y0 + 150, 22), (45, 50, 44), WALL, f, yaw=30, collision=nc),
        box("Rubble_Chunk_2", (x0 - 120, y0 + 165, 18), (36, 40, 36), CEIL, f, yaw=65, collision=nc),
        box("Rubble_Chunk_3", (x0 + 140, y0 + 135, 15), (30, 30, 30), WALL, f, yaw=10, collision=nc),
        box("Rubble_Chunk_4", (x0 - 40, y0 + 185, 12), (24, 26, 24), CEIL, f, yaw=45, collision=nc),
        box("Rubble_Hole", (x0, y0, H - 3), (380, 300, 4), DARK, f, collision=nc),   # the hole in the ceiling
        # the same collapse also closes the lobby's east side (the corridor back to the cells): after the
        # chase the only way left is the elevator
        box("Rubble_Heap_East", (ex, ey, 115), (260, 390, 230), WALL, f, collision="BlockAll"),
        box("Rubble_Heap_East_Top", (ex - 10, ey + 20, 245), (180, 300, 60), CEIL, f, yaw=-10, collision=nc),
        box("Rubble_Slab_East", (ex + 30, ey - 80, 180), (240, 160, 22), CEIL, f, yaw=20, pitch=50, collision=nc),
        box("Rubble_Chunk_East_1", (ex - 160, ey + 60, 20), (40, 46, 40), WALL, f, yaw=30, collision=nc),
        box("Rubble_Chunk_East_2", (ex - 150, ey - 110, 15), (30, 30, 30), CEIL, f, yaw=60, collision=nc),
        box("Rubble_Hole_East", (ex, ey, H - 3), (300, 380, 4), DARK, f, collision=nc),
    ]
    return [p for p in parts if p]


def build_chase():
    """The lockdown shutter that cuts the corridor off west of the 682 chamber (hidden until 682 is out), the
    walls between the holding cells that 682 bursts through (SmashWall_N) and the debris each one leaves
    (SmashWall_N_Debris_K, hidden until it bursts)."""
    f = "Story/Chase"
    shutter = box("Shutter_Lockdown", (cx(19) - S / 2 - 18, cy(20), H / 2), (30, S - T, H), HAZARD, f, collision="BlockAll")
    walls, debris = [], []
    for i, (a, b) in enumerate(SMASH_EDGES):
        c = max(a[0], b[0])
        x, y = cx(c) - S / 2, cy(22)
        w = box(f"SmashWall_{i + 1}", (x, y, H / 2), (T + 6, S - T, H), WALL, f, collision="BlockAll")
        w.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)   # it is moved away when it bursts
        walls.append(w)
        for k, (dx, dy, z, sz, yaw) in enumerate(((-90, -70, 30, (90, 70, 60), 25), (-150, 60, 22, (70, 60, 44), 70),
                                                   (-60, 110, 15, (120, 40, 30), -15))):
            d = box(f"SmashWall_{i + 1}_Debris_{k + 1}", (x + dx, y + dy, z), sz, WALL, f, yaw=yaw, collision="NoCollision")
            d.set_actor_hidden_in_game(True)
            debris.append(d)
    if len(walls) != 5 or len(debris) != 15:
        err(f"chase: {len(walls)} smash walls, {len(debris)} debris")
    return shutter, walls, debris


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
        # just round the corner into the west spine, south of the first corridor (the crossing at column 1
        # has no wall left for a corridor nook)
        ("Nook_Spine", cx(1) - SPOT_LAT, cy(11), [("Crate_A", (cx(1) - 145, cy(11) + 105, 55), (90, 100, 110), "DESK", 0),
                                                ("Crate_B", (cx(1) - 145, cy(11) - 105, 55), (90, 100, 110), "DESK", 0),
                                                ("Crate_B_Top", (cx(1) - 150, cy(11) - 105, 135), (70, 70, 50), "DESK", 0)],
         [(cx(1), cy(10)), (cx(1), cy(11))]),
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


def build_room_doors():
    """The real doors of the new rooms (see ROOM_DOORS); the BP_Door panel is 200 wide along its local X."""
    out = []
    for zn, _sign, _kind, _c0, _c1, _r0, _r1, doors in MAZE_ROOMS:
        if zn not in ROOM_DOORS:
            continue
        how, msg = ROOM_DOORS[zn]
        if how == "open":
            continue
        props = {"locked": dict(bLocked=True, LockedMessage=msg), "shut": {},
                 "card3": dict(bRequiresCard=True, RequiredCard="Level3", CardLabel="the Level 3 keycard",
                               Prompt="[E] Open security door"),
                 "card4": dict(bRequiresCard=True, RequiredCard="Level4", CardLabel="Level 4 clearance",
                               Prompt="[E] Open the vault door")}[how]
        for k, (a, b) in enumerate(doors):
            (mx, my), (ux, _uy) = doorway(a, b)
            out.append(door(f"Door_Room_{zn}" + (f"_{k + 1}" if k else ""), (mx, my, 0), 90.0 if ux else 0.0,
                            mat("MI_SecurityDoor") if how.startswith("card") else mat("MI_Door"), **props))
    return out


def build_dead_elsewhere():
    """The dead out in the rest of the facility (DEAD_ELSEWHERE): lying dead like the others (and, like them, in
    the director's Fallen list: they glow and are gone a few seconds after you have seen them)."""
    f = "Story/DeadElsewhere"
    out, bad = [], []
    for i, (x, y, yaw, death) in enumerate(DEAD_ELSEWHERE):
        label = f"Dead_{i + 1:02d}"
        body = story_actor("BP_Guard", label, (x, y, 90), (0.55, 0.55, 1.8), GUARD_M, yaw, head=SKIN, folder=f,
                           DisplayName="Guard")
        give_body(body, "Guard", dead=True, death=death, pose=dead_pose(death))
        bx, by = chest_spot(x, y, yaw, death)
        blood = box(f"{label}_Blood", (bx, by, 1), (130, 100, 2), BLOOD, f, shape=L.CYLINDER, yaw=yaw + 20,
                    collision="NoCollision")
        bleed(body, blood)
        out.append(body)
        if not zone_at(x, y) or zone_at(x, y) != zone_at(bx, by):
            bad.append((label, "falls out of", zone_at(x, y), zone_at(bx, by)))
        hits = segment_blocked((x, y), (bx, by), margin=40.0)
        if hits:
            bad.append((label, "falls onto", hits[:3]))
    if bad:
        err(f"dead guards out in the facility: {bad}")
    return out


def section_of(c, r):
    """The parts of the facility that are closed while you follow Grifinik and the girl (None = open)."""
    if ZONES.get((c, r)) in (None, "CHAMBER", "OUTSIDE", "LIFTTOP", "WEST"):
        return None
    if r <= -3:
        return "NORTH"   # the north ring and everything north of it
    if c >= 38:
        return "EAST"    # the east spine and its rooms
    if r >= 24:
        return "LOWER"   # the lower level (only reached through the east wing)
    return None


def build_gates():
    """Invisible walls (they block you, not the line of sight) on every way from the part you can walk in while
    you follow them into another section. The director turns them on while you follow them and says "I don't
    think they went this way" when you come close to one (GateTick)."""
    def passable(a, b):
        za, zb = ZONES.get(a), ZONES.get(b)
        return bool(za and zb) and (za == zb or _edge(a, b) in OPEN or _edge(a, b) in DOORS)
    seen, todo = {(0, 10)}, [(0, 10)]
    while todo:
        c, r = todo.pop()
        for n in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)):
            if n not in seen and passable((c, r), n) and not section_of(*n):
                seen.add(n)
                todo.append(n)
    gates, route = [], girl_path()
    for c, r in sorted(seen):
        for n in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)):
            if n in ZONES and passable((c, r), n) and section_of(*n):
                x, y = (cx(c) + cx(n[0])) / 2, (cy(r) + cy(n[1])) / 2
                size = (20, S, 300) if n[0] != c else (S, 20, 300)
                g = box(f"Gate_{len(gates) + 1:02d}_{section_of(*n)}", (x, y, 150), size, WALL, "Story/Gates",
                        collision="InvisibleWall")
                g.set_actor_hidden_in_game(True)
                gates.append(g)
                if dist_to_path(x, y, route) < 1200:
                    err(f"invisible wall {g.get_actor_label()} only {dist_to_path(x, y, route):.0f} cm from the route")
    if len(gates) < 5:
        err(f"only {len(gates)} invisible walls into the other sections")
    open_rooms = sorted({ZONES[k] for k in seen} & {zn for zn, *_rest in MAZE_ROOMS})
    log(f"while you follow them: {len(open_rooms)} of the {len(MAZE_ROOMS)} other rooms open, {len(gates)} invisible "
        f"walls: {[g.get_actor_label() for g in gates]}")
    return gates


def talk_point(label, loc, scale, topic, prompt, attach_to=None):
    t = spawn_bp("BP_TalkPoint", loc, 0.0, label, "Story/TalkPoints")
    t.set_actor_scale3d(vec(*scale))
    setp(t, Topic=topic, Prompt=prompt)
    if attach_to:
        t.attach_to_actor(attach_to, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                          unreal.AttachmentRule.KEEP_WORLD, False)
    return t


def side_path(pts, d):
    """The path pts moved d cm to the right of the walking direction (minus = left), corners mitred."""
    def right(a, b):
        vx, vy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(vx, vy)
        return -vy / n, vx / n      # x forward, y right (as GetRightVector in the game)
    out = []
    for i, p in enumerate(pts):
        ns = ([right(pts[i - 1], p)] if i > 0 else []) + ([right(p, pts[i + 1])] if i < len(pts) - 1 else [])
        ox, oy = ns[0]
        if len(ns) == 2:
            k = 1.0 + ns[0][0] * ns[1][0] + ns[0][1] * ns[1][1]
            if k > 1e-6:
                ox, oy = (ns[0][0] + ns[1][0]) / k, (ns[0][1] + ns[1][1]) / k
        out.append((p[0] + ox * d, p[1] + oy * d))
    return out


def leader_route(side=0.0, z=75.0, end=None):
    """Grifinik and the girl: from her room through the whole facility to the glass of SCP-682's chamber
    (side: cm right of the corridor's middle)."""
    pts = [V(x, y, z) for x, y in side_path(girl_path(), side)]
    if end:
        pts.append(V(end[0], end[1], z))
    return pts


def route_length():
    pts = leader_route()
    return sum(math.dist((a.x, a.y), (b.x, b.y)) for a, b in zip(pts, pts[1:]))


# ---------------------------------------------------------------------------
# v8: the slumped guard with the pistol, things to find in the empty rooms, the backup keycard
# ---------------------------------------------------------------------------
PISTOL_TOPIC = 10   # BP_TalkPoint topic: the director's TakePistol scene


SLUMPED_WALL = 23.0   # A_Guard_Slumped: his back is this far behind the middle of his body (story_anims.json)


def pistol_guard_spot(avoid):
    """About halfway along their route: a corridor spot against a solid wall, well away from the other dead. He sits there
    with his back to the wall. Returns where he sits (x, y), the yaw (away from the wall) and a point on his legs (x, y)."""
    pts = girl_path()
    legs = [(a, b, math.dist(a, b)) for a, b in zip(pts, pts[1:])]
    total = sum(n for _a, _b, n in legs)
    for frac in [0.5 + k * 0.02 * sgn for k in range(0, 12) for sgn in (1, -1)]:
        d = total * frac
        for (ax, ay), (bx, by), n in legs:
            if d > n:
                d -= n
                continue
            ux, uy = (bx - ax) / n, (by - ay) / n
            px, py = ax + ux * d, ay + uy * d
            cell_here = (round((px - 2900.0) / S), round((4000.0 - py) / S))
            for side in (1, -1):
                nx, ny = -uy * side, ux * side                       # toward the wall on this side
                wall_cell = (cell_here[0] + round(nx), cell_here[1] - round(ny))
                if ZONES.get(cell_here) != "COR" or edge_kind(cell_here, wall_cell) != "solid":
                    continue
                lat = S / 2 - 10.0 - SLUMPED_WALL                     # (the wall's face is 10 cm before the cell's edge)
                fx, fy = cx(cell_here[0]) + nx * lat, cy(cell_here[1]) + ny * lat
                fx, fy = (fx, py) if abs(ux) < 0.5 else (px, fy)       # stay on the walking line along the corridor
                if all(math.dist((fx, fy), q) > 380 for q in avoid):
                    return (fx, fy), facing(-nx, -ny), (fx - nx * 45.0, fy - ny * 45.0)
            break
    err("no spot for the slumped guard with the pistol")
    return (cx(24), cy(8)), 0.0, (cx(24) + 45, cy(8))


# (room, item key in build_gameplay.py ITEMS order, what you think when you take it, label)
ITEM_IDS = {"memo": 7, "badge": 8, "photo": 9, "lighter": 10, "tape": 11, "key": 12}
ROOM_ITEMS = [
    ("QUARTERS_A", "badge", "An ID badge on a bunk. Agent R. Kowal. I take it - someone should remember him."),
    ("LOCKER_RM", "photo", "A photo taped inside a locker door. A family at the sea. I keep it."),
    ("BREAK_W", "lighter", "A lighter by the coffee machine. Almost empty. Into the pocket."),
    ("LAB_B", "tape", "A cassette: 'G - session 14'. Her sessions... I take it."),
    ("WORKSHOP", "key", "A small key with a tag: LOCKER 9. Might be useful."),
    ("LIBRARY", "memo", "A torn memo about Subject G. My hands go cold reading it."),
]
ITEM_MESHES = {"badge": "SM_IDBadge", "photo": "SM_Photograph", "lighter": "SM_Lighter", "tape": "SM_Cassette",
               "key": "SM_SmallKey", "memo": "SM_TornMemo"}   # ArtSource/Items
ROOM_LOOKS = [   # too big to carry: [E] only looks at them
    ("MAINT_W", "Extinguisher", "A fire extinguisher. Too heavy to run with.", (30, 30, 70), "HAZARD", L.CYLINDER),
    ("WORKSHOP", "Toolbox", "A toolbox. Everything in it is too big for my pockets.", (60, 30, 30), "DARK", L.CUBE),
]


def room_table_spot(zn, side=1):
    """A small table just inside the room's first doorway, to one side of the way in."""
    for z, _sign, _kind, _c0, _c1, _r0, _r1, doors in MAZE_ROOMS:
        if z == zn:
            a, b = doors[0]
            (mx, my), (ux, uy) = doorway(b, a)   # (ux, uy): from the doorway into the room
            px, py = -uy * side, ux * side
            return mx + ux * 130 + px * 130, my + uy * 130 + py * 130
    err(f"no room {zn}")
    return 0.0, 0.0


def build_room_items():
    out, keys = [], {"DESK": DESK, "DARK": DARK, "HAZARD": HAZARD}
    for zn, key, text in ROOM_ITEMS:
        x, y = room_table_spot(zn)
        box(f"ItemTable_{zn}", (x, y, 40), (70, 70, 80), DESK, "Gameplay/Items")
        it = spawn_bp("BP_Pickup", (x, y, 82), 30.0, f"Item_{key}", "Gameplay/Items")
        setp(it, ItemId=ITEM_IDS[key], ExamineText="You: " + text, Prompt="[E] Take it")
        im = [c for c in it.get_components_by_class(unreal.StaticMeshComponent) if c.get_name().startswith("ItemMesh")]
        if im:
            env_art.item_look(im[0], ITEM_MESHES[key], (0, 0, -2))
        out.append(it)
    for zn, name, text, size, m, shape in ROOM_LOOKS:
        x, y = room_table_spot(zn, -1)
        lk = spawn_bp("BP_Pickup", (x, y, size[2] / 2), 0.0, f"Look_{name}", "Gameplay/Items")
        setp(lk, ItemId=-1, ExamineText=text, Prompt="[E] Look at it")
        im = [c for c in lk.get_components_by_class(unreal.StaticMeshComponent) if c.get_name().startswith("ItemMesh")]
        if im and not env_art.item_look(im[0], "SM_" + name, (0, 0, -size[2] / 2)):
            im[0].set_static_mesh(mesh(shape))
            im[0].set_material(0, keys[m])
            im[0].set_relative_scale3d(vec(size[0] / 100, size[1] / 100, size[2] / 100))
        out.append(lk)
    log(f"things to find: {len(ROOM_ITEMS)} to take, {len(ROOM_LOOKS)} to look at")
    return out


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
    # Wing C: after Grifinik and the girl go through, it shuts behind them; it opens again without a card
    # (the guard's card is yours to take or leave)
    wing_door = door("Door_WingC", (2700, 0, 0), 90.0, mat("MI_SecurityDoor"),
                     bLocked=True, LockedMessage="Wing C is sealed. Authorized personnel only.",
                     bRequiresCard=False, Prompt="[E] Open Wing C door")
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
    girl = story_actor("BP_Girl", "Girl_SubjectG", (2200, 500, 75), (0.45, 0.45, 1.5), mat("MI_Girl"), 180.0,
                       head=skin, DisplayName="Girl", MoveSpeed=230.0, bSweepRoute=False,
                       RouteA=leader_route(), RouteB=[V(2235, 610, 75)])
    give_body(girl, "Girl", 0.865, quinn=True)   # 157 cm: she is 16 or 17
    # Grifinik waits invisible just inside the door, behind where the soldiers will stand
    grif = story_actor("BP_Grifinik", "Grifinik", (2300, 250, 110), (0.6, 0.6, 2.2), mat("MI_Grifinik"), 90.0,
                       head=mat("MI_Grifinik"), DisplayName="Grifinik", MoveSpeed=230.0, bSweepRoute=False,
                       RouteA=leader_route(GRIF_SIDE, 110.0, end=GRIF_END), RouteB=[V(2300, 400, 110)])
    give_body(grif, "Grifinik", 1.22)
    # the Foundation guard who walks you from the hub to Observation B and then to the girl's door
    escort = story_actor("BP_Guard", "Guard_Escort", (430, 110, 90), (0.55, 0.55, 1.8), mat("MI_Guard"), 180.0,
                         head=skin, DisplayName="Guard", MoveSpeed=150.0, bSweepRoute=False,
                         RouteA=[V(700, 90, 90), V(1090, 95, 90)],
                         RouteB=[V(1300, 95, 90), V(1700, 95, 90), V(1700, 330, 90), V(1600, 680, 90)],
                         RouteC=[V(1700, 330, 90), V(1730, 80, 90), V(2120, 70, 90)])
    give_body(escort, "Guard")
    # ...and where he lies afterwards (shown once you get up)
    fallen_escort = story_actor("BP_Guard", "Fallen_Escort", (2450, -110, 90), (0.55, 0.55, 1.8),
                                mat("MI_Guard"), 30.0, head=skin, folder="Story/FallenGuards", DisplayName="Guard")
    give_body(fallen_escort, "Guard", dead=True, death=1, pose="Face")
    fe_blood = box("Fallen_Escort_Blood", (*chest_spot(2450, -110, 30.0, 1), 1), (150, 110, 2), BLOOD,
                   "Story/FallenGuards", shape=L.CYLINDER, yaw=50, collision="NoCollision")
    bleed(fallen_escort, fe_blood)

    # the four soldiers in grey and red: first seen down the Wing C corridor, then they come for the girl
    soldiers, pools = [], []
    finals = [(2130, 310), (2250, 350), (2370, 350), (2490, 320)]   # a line between you and the door
    for i, lane in enumerate((-120, -40, 40, 120)):   # (the doorway is 200 wide: the outer two close up before it)
        off = -60 + 40 * i
        fx, fy = finals[i]
        s = story_actor("BP_Soldier", f"Soldier_{i + 1}", (3300 + 130 * i, lane, 90), (0.55, 0.55, 1.8),
                        SOLDIER, 180.0, head=helmet, DisplayName="Soldier", MoveSpeed=260.0, bSweepRoute=False,
                        WanderSpeed=40.0, RouteA=[V(2750, max(-70, min(70, lane)), 90), V(2300 + off, 60, 90), V(2300 + off * 0.5, 260, 90), V(fx, fy, 90)])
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
                          RouteA=[V(cx(25) - 75, cy(20) - 351, 60)],   # (its snout at the girl's face)
                          # (the third point: after the chase it leaves through the changing room, patch_blueprints.py)
                          RouteB=[V(cx(25), cy(20), 60), V(*home), V(cx(13) - 150, cy(23), 60)],
                          RouteC=[V(cx(24), cy(20), 60), V(*sniff)])
    if any(c.get_name().startswith("Beast") for c in monster.get_components_by_class(unreal.SkeletalMeshComponent)):
        monster.static_mesh_component.set_visibility(False)   # its model is there: no gray box, no head
        if head_of(monster):
            head_of(monster).set_visibility(False)
    # the pistol's shots (a Visibility trace) hit it
    monster.static_mesh_component.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY,
                                                                    unreal.CollisionResponseType.ECR_BLOCK)
    # where you hide and watch the 682 scene: right behind the crate (SpyCover_Crate), looking east along the glass over it
    spy_spot = spawn(unreal.TargetPoint, (cx(19) + 14, cy(20) + 140, 100), 0.0, "SpySpot", "Story")
    # the chase: a shutter cuts the corridor off, so you run through the holding cells, the maintenance room and
    # the changing room into the staff lobby while 682 bursts through the walls between the cells. Once you are
    # in the lobby it nearly gets you, turns back, and its tail brings the ceiling down in the doorway.
    shutter, smash_walls, smash_debris = build_chase()
    setp(monster, NearMissX=NEAR_MISS_X, NearMissY=NEAR_MISS_Y, ChasePath=[V(cx(c), cy(r), 60) for c, r in CHASE_PATH],
         SmashWalls=smash_walls, SmashDebris=smash_debris)
    rubble = build_rubble()
    # another Level 3 keycard on the changing room floor (shown only if you left the guard's card by the door)
    backup = spawn_bp("BP_Keycard", (cx(11) + 60, cy(23) + 40, 2), 20.0, "Keycard_Level3_Backup", "Gameplay/Keycards")
    backup.set_actor_scale3d(vec(1.8, 1.8, 1.8))
    setp(backup, CardName="Level3", CardLabel="Level 3 keycard", Prompt="[E] Take the Level 3 keycard")
    lobby_spot = spawn(unreal.TargetPoint, (cx(12), cy(20), 100), 180.0, "LobbySpot", "Story")

    # story triggers (box is 200x200x200 at scale 1)
    trigger(1, (1850, 500, 0), (1.2, 2.5, 1.5))                        # Observation B, in front of the glass
    trigger(2, (2300, 60, 0), (1.6, 0.9, 1.5))                         # in front of the girl's door: the shove
    chase = trigger(3, (cx(19), cy(20), 0), (1.0, 2.0, 1.5))           # west end of the 682 chamber (chase again)
    trigger(4, (cx(8) + 150, cy(19) - 200, 0), (2.0, 2.0, 1.5))        # inside the service elevator
    hx, hy = HELI_SPOT
    heli = spawn_bp("BP_Helicopter", (hx, hy, 0), 180.0, "Helicopter", "Outside")
    # walk up to it: you board. The box sits 1.5 m toward the nose (west, where you come from): the helicopter's
    # nose reaches 4.9 m in front of its rotor, so the box still reaches 2.5 m past it.
    heli_trigger = trigger(6, (hx - 150, hy, 0), (6.0, 5.0, 1.5), "Trigger_Beat6_Helicopter")

    checkpoint = spawn(unreal.TargetPoint, (cx(23), cy(20), 100), 180.0, "Checkpoint_Chase", "Story")
    lift_bottom = spawn(unreal.TargetPoint, (cx(8) + 200, cy(19) - 200, 100), 0.0, "Elevator_Bottom", "Story")
    lift_top = spawn(unreal.TargetPoint, (cx(2) + 200, cy(27) - 200, 100), 0.0, "Elevator_Top", "Story")

    # soldiers waiting in the elevator (if you answer the phone) and in the hangar at the top
    lb = (cx(8) + 200, cy(19) - 200)
    lift_soldiers = []
    # RouteA (if you answered): from outside the elevator at the top to the helicopter (top coordinates)
    to_heli = [(hx - 650, hy + 300), (hx - 650, hy - 300), (hx - 800, hy)]
    # RouteB: out of the elevator at the top, through its door (x 4300, y -7300 to -7100) and past you (you stand at 4720, -7230).
    # Before, they walked straight ahead through the wall beside it (patch_blueprints.py, through_doors())
    out_of_it = [((3900, -6930), (4215, -7165), (4400, -7165), (4560, -7055), (4900, -7000)),
                 ((3900, -7270), (4215, -7235), (4400, -7250), (4545, -7400), (4900, -7400)),
                 ((4225, -6900), (4240, -7140), (4400, -7150), (4520, -6900))]
    # RouteA goes on from where RouteB ends: the second one leads. (Before, he came back first, right in front of you, and
    # brushed past the first one)
    to_it = ((4900, -7050), (4960, -7700), (4900, -7350))
    for i, (dx, dy, yaw) in enumerate(((-300, 300, 0), (-300, -300, 0), (310, 300, -90))):
        tx, ty = to_heli[i]
        lift_soldiers.append(give_body(story_actor("BP_Soldier", f"Soldier_Elevator_{i + 1}",
                                                   (lb[0] + dx, lb[1] + dy, 90), (0.55, 0.55, 1.8), SOLDIER, yaw,
                                                   head=helmet, DisplayName="Soldier", MoveSpeed=120.0,
                                                   bSweepRoute=False, WanderSpeed=50.0, bCalm=True,
                                                   RouteA=[V(*to_it[i], 90), V(tx, ty, 90)],
                                                   RouteB=[V(x, y, 90) for x, y in out_of_it[i]]),
                                       "Soldier", rifle=True))
    end_soldiers = []
    for i, (c, r) in enumerate(((5, 26), (6, 25), (8, 26), (10, 28), (9, 30), (5, 30), (6, 34), (10, 33))):
        end_soldiers.append(give_body(story_actor("BP_Soldier", f"Soldier_Outside_{i + 1}", cell(c, r, 90),
                                                  (0.55, 0.55, 1.8), SOLDIER, 180.0, head=helmet, DisplayName="Soldier",
                                                  MoveSpeed=120.0, bSweepRoute=False, WanderSpeed=60.0),
                                      "Soldier", rifle=True))

    # dead Foundation guards all along the route (they glow and are gone a few seconds after you have seen them)
    spots = fallen_positions()
    fallen = [fallen_guard(i + 1, x, y, yaw) for i, (x, y, yaw) in enumerate(spots)]
    if not 30 <= len(fallen) + 1 <= 40:
        err(f"{len(fallen) + 1} dead guards, expected 30-40")
    dead_far = build_dead_elsewhere()
    # the slumped guard about halfway along their route: he keeps lying there until you take his pistol
    (gx, gy), gyaw, gchest = pistol_guard_spot([(x, y) for x, y, _w in spots] + [chest_spot(x, y, w, death_for(x, y, w))
                                                                               for x, y, w in spots])
    pistol_guard = story_actor("BP_Guard", "Guard_Slumped_Pistol", (gx, gy, 90), (0.55, 0.55, 1.8), GUARD_M,
                               gyaw, head=SKIN, folder="Story/PistolGuard", DisplayName="Guard")
    give_body(pistol_guard, "Guard")
    setp(pistol_guard, bSlumped=True)      # (he sits there and holds his pistol: patch_blueprints.py, pistol())
    pg_blood = box("Guard_Slumped_Pistol_Blood", ((gx + gchest[0]) / 2, (gy + gchest[1]) / 2, 1), (110, 90, 2), BLOOD, "Story/PistolGuard",
                   shape=L.CYLINDER, collision="NoCollision")
    bleed(pistol_guard, pg_blood)
    pistol_point = talk_point("Talk_PistolGuard", (gchest[0], gchest[1], 60), (1.4, 1.4, 1.0), PISTOL_TOPIC,
                              "[E] Take his pistol")
    log(f"the slumped guard with the pistol: ({gx:.0f}, {gy:.0f}), facing {gyaw:.0f}")
    items = build_room_items()
    room_doors = build_room_doors()
    gates = build_gates()
    log(f"the rest of the facility: {len(room_doors)} room doors, {len(dead_far)} more dead guards far from the "
        f"route, {len(gates)} invisible walls into the other sections")
    hide_spots, hide_paths = build_hiding_spots([(x, y, yaw, death_for(x, y, yaw)) for x, y, yaw in spots] +
                                                [(2450, -110, 30.0, 1), (gx, gy, gyaw, 1)])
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
         Fallen=[fallen_escort] + fallen + dead_far, Rubble=rubble, LobbySpot=lobby_spot, Gates=gates,
         MainLights=main_lights, AlarmLights=alarm_lights, PistolGuard=pistol_guard, PistolPoint=pistol_point,
         Shutter=shutter, BackupCard=backup, Helicopter=heli, HeliTrigger=heli_trigger)
    for prop in ("Girl", "Grifinik", "Monster", "GirlDoor", "WingDoor", "GuardCard", "ChaseTrigger", "Checkpoint",
                 "ChamberGlass", "Escort", "SecurityDoor", "ObsDoor", "PlayerSpot", "GirlSpot", "ShoveSpot",
                 "FallenEscort", "FallenEscortBlood", "GirlTalkPoint", "LiftDoor", "LiftTopDoor",
                 "LiftBottom", "LiftTop", "SpySpot", "LobbySpot", "PistolGuard", "PistolPoint", "Shutter",
                 "BackupCard", "Helicopter", "HeliTrigger"):
        try:
            if d.get_editor_property(prop) is None:
                err(f"director.{prop} is not set")
        except Exception as e:
            err(f"director.{prop}: {e}")
    for prop, n in (("Soldiers", 4), ("LiftSoldiers", 3), ("EndSoldiers", 8), ("BloodPools", 4),
                    ("Fallen", len(fallen) + 1 + len(dead_far)), ("Gates", len(gates)),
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

        env_art.dress("breakout", next(a for a in EAS.get_all_level_actors() if a.get_actor_label() == "StoryDirector"))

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
