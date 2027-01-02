"""Mission 3's city as plain numbers: every gray box, every light and the robot's ways through it. No Unreal in here.

build_city.py places the boxes in L_City, test_city.py walks the ways with the real player. Where streets, blocks and
buildings stand comes from Docs/Mission3/city.json (the map Alex approved). Here are the floor plans of the ten buildings (they
stand wherever the map puts them, turned as it says), and what stands in the way during the chase: that is put along the map's
way by itself, until the robot needs about three minutes. Everything in cm, +X right and +Y down on the map, the ground is z = 0.

Check it without Unreal (about ten seconds: a pretend player walks every way and says where they would get stuck):
    python Scripts/city_plan.py
"""

import array
import heapq
import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "Docs", "Mission3", "city.json")
EXT, INT = 30.0, 15.0            # how thick walls are, outside and inside
DOOR, DOOR_H = 120.0, 220.0
RISE, TREAD = 17.0, 30.0         # a stair's step at most this high, and this deep
CRAWL = 130.0                    # what you have to crawl under starts this high
RADIUS, TALL, CROUCHED, STEP = 34.0, 192.0, 120.0, 45.0      # the player
SPRINT, CROUCH = 600.0, 110.0    # cm/s (build_gameplay.py)
STOP = 15.0                      # seconds you hold your breath behind a door in the chase

CHASE_SECONDS = 180.0            # Alex: about 3 minutes
FLARES_APART = 40                # the next red flare of the chase is at most this far away (m)

boxes, lights, signs, tours, notes = [], [], [], {}, []
left_out = []
later = []                       # boxes that only appear after the school scene
huts = []                        # the small rooms of the chase (x0, y0, x1, y1)
flares = []                      # red flares that show the chase's way (x, y, height of the floor)
openings = []                    # every door and window: (building, runs along "x"/"y", x, y, wall's thickness, width, from, up to)
plan = json.load(open(DATA, encoding="utf-8"))
START = (*map(float, plan["marks"]["player_start"]), 90.0)       # where you begin and where you look (to the main street)
rng = random.Random(3)
_n = {}

# The floor plans are drawn in the numbers of the first map: min corner and size. The frame moves them to where the map wants
# them now ("turn": 0, 90, 180 or 270 degrees clockwise).
PLANS = {"Shop": (1667, 833, 3583, 2583), "Apartments": (4917, -9000, 8500, -4500), "Tower": (13667, 4583, 16750, 7750),
         "Market": (23083, -17917, 28750, -13250), "School": (36667, -3583, 42167, 3583), "Institute": (13917, -8667, 20417, -3833),
         "Hospital": (27917, 1250, 34583, 4667), "Cinema": (31583, -5000, 34667, -1250), "Police": (11667, 9667, 16250, 12000),
         "Church": (26250, 9667, 30583, 12083)}
SCHOOL_UP = (420.0, 720.0)       # floor 2 of the school: who is here closes the ways round the hospital
SCHOOL_WINGS = ((38667, -3583, 42042, 3417), (36667, -3583, 38917, -1167), (36667, 1000, 38917, 3417))
# the chase goes through these: from one door to the other
THROUGH = {"Market": [(22780, -15583, 0), (23700, -15583, 0), (24250, -13900, 0), (24500, -13900, 0), (25800, -17350, 0), (26200, -17350, 0),
                      (27150, -14550, 0), (27700, -14550, 0), (28300, -15583, 0), (29050, -15583, 0)],
           "Cinema": [(31290, -3583, 0), (32000, -3583, 0), (32600, -3583, 0), (32600, -4700, 0), (34250, -4700, 0), (34350, -2917, 0),
                      (34960, -2917, 0)]}
frame = None                     # (design x, y, width, depth, turn, map x, y)


def here(x, y):
    """A point of a floor plan on the map."""
    if not frame:
        return x, y
    dx, dy, w, d, turn, mx, my = frame
    u, v = x - dx, y - dy
    u, v = {0: (u, v), 90: (d - v, u), 180: (w - u, d - v), 270: (v, w - u)}[turn]
    return mx + u, my + v


def spot(name, x, y):
    """Where a point of this building's floor plan is on the map now."""
    global frame
    d = next(b for b in plan["buildings"] if b["name"] == name)
    x0, y0, x1, y1 = PLANS[name]
    old, frame = frame, (x0, y0, x1 - x0, y1 - y0, int(d.get("turn", 0)), *d["min"])
    p = here(x, y)
    frame = old
    return p


def crosses(name, p, q):
    p, q = p[:2], q[:2]
    r = rect(next(b for b in plan["buildings"] if b["name"] == name))
    n = int(math.dist(p, q) // 50) + 1
    return any(r[0] < p[0] + (q[0] - p[0]) * i / n < r[2] and r[1] < p[1] + (q[1] - p[1]) * i / n < r[3] for i in range(n + 1))


def box(name, x0, y0, z0, x1, y1, z1, kind="Wall", folder="City", yaw=0.0, pitch=0.0, roll=0.0):
    """A box from corner to corner (turned round its middle)."""
    x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
    if min(x1 - x0, y1 - y0, z1 - z0) < 0.5:
        return
    if frame:
        (a0, b0), (a1, b1) = here(x0, y0), here(x1, y1)
        x0, x1, y0, y1 = min(a0, a1), max(a0, a1), min(b0, b1), max(b0, b1)
    _n[name] = _n.get(name, 0) + 1
    boxes.append({"name": f"{name}_{_n[name]}", "c": ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
                  "s": (x1 - x0, y1 - y0, z1 - z0), "kind": kind, "folder": folder, "yaw": yaw, "pitch": pitch, "roll": roll})


def thing(name, x, y, z, sx, sy, sz, yaw=0.0, kind="Thing", folder="City/Things", pitch=0.0, roll=0.0):
    box(name, x - sx / 2, y - sy / 2, z, x + sx / 2, y + sy / 2, z + sz, kind, folder, yaw, pitch, roll)


def light(x, y, z, radius=1100.0):
    lights.append((*here(x, y), z, radius))


LAMP_FALL = 4.0


def lamp_strength(x, y, z, radius, lumens):
    """A lamp without the square law (build_city.py, lamps()): so strong that the floor under it gets what a real lamp of so many lumens would give it."""
    deep = z - max((b["c"][2] + b["s"][2] / 2 for b in boxes if b["kind"] in ("Floor", "Ground") and abs(b["c"][0] - x) < b["s"][0] / 2
                    and abs(b["c"][1] - y) < b["s"][1] / 2 and b["c"][2] + b["s"][2] / 2 < z - 60), default=0.0)
    real = lumens * 1e4 / (4 * math.pi) / deep ** 2 * (1 - (deep / radius) ** 4) ** 2
    return real / (1 - (deep / radius) ** 2) ** LAMP_FALL


def sign(text, x, y, z, yaw):
    signs.append((text, *here(x, y), z, yaw + (frame[4] if frame else 0)))


def wall(b, axis, at, lo, hi, z, h, t=INT, holes=(), kind="Wall"):
    """A wall along `axis` ("x": it runs along x at y = at) with openings (middle, width, from, up to), heights from z."""
    def piece(a0, a1, z0, z1):
        if axis == "x":
            box(b + "_Wall", a0, at - t / 2, z0, a1, at + t / 2, z1, kind, "City/" + b)
        else:
            box(b + "_Wall", at - t / 2, a0, z0, at + t / 2, a1, z1, kind, "City/" + b)
    a = lo
    for mid, w, low, top in sorted(holes):
        p, q = max(lo, mid - w / 2), min(hi, mid + w / 2)
        if q <= p:
            continue
        ox, oy = here((p + q) / 2, at) if axis == "x" else here(at, (p + q) / 2)
        openings.append((b, axis if not frame or frame[4] % 180 == 0 else "yx"[axis == "y"], ox, oy, t, q - p, z + low, z + min(top, h)))
        if p > a:
            piece(a, p, z, z + h)
        piece(p, q, z, z + low) if low > 0 else None
        piece(p, q, z + top, z + h) if top < h else None
        a = max(a, q)
    if a < hi:
        piece(a, hi, z, z + h)


def door(mid, w=DOOR, h=DOOR_H):
    return (mid, w, 0.0, h)


def windows(lo, hi, taken=(), w=150.0, every=430.0, low=110.0, top=230.0):
    """Windows along a wall, not where a door is (or an inside wall meets it)."""
    n = max(1, int((hi - lo - 100) // every))
    out = list(taken)
    for i in range(n):
        m = lo + (hi - lo) * (i + 0.5) / n
        if all(abs(m - t[0]) > (w + t[1]) / 2 + 25 for t in taken):
            out.append((m, w, low, top))
    return out


def shell(b, r, z, h, north=(), south=(), west=(), east=(), glass=True, **kw):
    """The four outside walls of a floor. north ... east: doors in them."""
    x0, y0, x1, y1 = r
    f = (lambda lo, hi, d: windows(lo, hi, d, **kw)) if glass else (lambda lo, hi, d: list(d))
    wall(b, "x", y0 + EXT / 2, x0, x1, z, h, EXT, f(x0, x1, north))
    wall(b, "x", y1 - EXT / 2, x0, x1, z, h, EXT, f(x0, x1, south))
    wall(b, "y", x0 + EXT / 2, y0 + EXT, y1 - EXT, z, h, EXT, f(y0 + EXT, y1 - EXT, west))
    wall(b, "y", x1 - EXT / 2, y0 + EXT, y1 - EXT, z, h, EXT, f(y0 + EXT, y1 - EXT, east))


def slab(b, r, top, holes=(), t=30.0, kind="Floor", name="_Floor"):
    """A floor (its upper side at `top`) with rectangular holes."""
    x0, y0, x1, y1 = r
    ys = sorted({y0, y1, *(min(max(v, y0), y1) for h in holes for v in (h[1], h[3]))})
    for a, c in zip(ys, ys[1:]):
        x = x0
        for h in sorted(h for h in holes if h[1] < c and h[3] > a):
            box(b + name, x, a, top - t, max(x, h[0]), c, top, kind, "City/" + b)
            x = max(x, h[2])
        box(b + name, x, a, top - t, x1, c, top, kind, "City/" + b)


class Stairs:
    """Straight flights above each other along x: up on one side, and beside it a way back to the next flight's foot.
    x: where the first landing begins, y: the flight's outer side, side: +1 when the way back lies at greater y."""

    def __init__(self, b, x, y, side, h, width=150.0, back=160.0, landing=160.0):
        self.b, self.x, self.y, self.side, self.h = b, x, y, side, h
        self.width, self.back, self.landing = width, back, landing
        self.n = math.ceil(h / RISE)
        self.run = (self.n - 1) * TREAD
        self.end = x + 2 * landing + self.run
        self.depth = width + 10 + back
        self.hole = (x + landing, min(y, y + side * width), x + landing + self.run, max(y, y + side * width))

    def flight(self, k, blocked=False):
        """From floor k to floor k + 1 (floor 0 is the ground). blocked: full of rubble."""
        z, rise = k * self.h, self.h / self.n
        for i in range(self.n - 1):
            top = z + (i + 1) * rise
            box(self.b + "_Step", self.hole[0] + i * TREAD, self.hole[1], max(z, top - 40), self.hole[0] + (i + 1) * TREAD,
                self.hole[3], top, "Stair", "City/" + self.b)
        a = self.y + self.side * self.width
        box(self.b + "_StairWall", self.hole[0], a, z, self.hole[2], a + self.side * 10, z + self.h - 30, "Wall", "City/" + self.b)
        if blocked:
            for i in range(1, 8):                # (on the steps, so your head stays free on the flight below)
                top = z + (i + 1) * rise
                box(self.b + "_StairRubble", self.hole[0] + i * TREAD, self.hole[1], top, self.hole[0] + (i + 1) * TREAD, self.hole[3],
                    top + rng.uniform(140, 210), "Rubble", "City/" + self.b)

    def top(self, k):
        """The last floor: rails round the hole."""
        z, a = k * self.h, self.y + self.side * self.width
        box(self.b + "_Rail", self.hole[0], a, z, self.hole[2], a + self.side * 10, z + 110, "Wall", "City/" + self.b)
        box(self.b + "_Rail", self.hole[0] - 10, self.hole[1], z, self.hole[0], self.hole[3], z + 110, "Wall", "City/" + self.b)

    def points(self, k):
        """Floor k's foot of the flight up, floor k + 1's head of it, and the way back to the next foot."""
        x0, x1 = self.x + self.landing / 2, self.end - self.landing / 2
        up, back = self.y + self.side * self.width / 2, self.y + self.side * (self.width + 10 + self.back / 2)
        z = (k + 1) * self.h
        return [(x0, up, k * self.h), (x1, up, z), (x1, back, z), (x0, back, z)]


def out_and_back(way, *points):
    """Into a room and out again."""
    here = way[-1]
    way += list(points) + list(reversed(points[:-1])) + [here]


# ---------------------------------------------------------------------------
# The buildings
# ---------------------------------------------------------------------------

def shop():
    b, r, h = "Shop", PLANS["Shop"], 380.0
    x0, y0, x1, y1 = r
    shell(b, r, 0, h, north=[door(2667, 160)], south=[door(2200)])
    wall(b, "x", 1900, x0 + EXT, x1 - EXT, 0, h, holes=[door(2150), door(3200)])
    wall(b, "y", 2700, 1900, y1 - EXT, 0, h)
    slab(b, r, h + 30, kind="Roof")
    for y in (1150, 1400, 1650):
        for x in (2125, 3175):
            thing("Shop_Shelf", x, y, 0, 550, 45, 180)
    for x, y in ((2250, 1300), (3150, 1300), (2150, 2250), (3150, 2250)):
        light(x, y, 330)
    sign("SHOP", 2667, y0 - 5, 330, -90)
    tours["Shop"] = [(2667, 530, 0), (2667, 1000, 0), (2667, 1790, 0), (3200, 1790, 0), (3200, 2250, 0), (3200, 1790, 0),
                     (2150, 1790, 0), (2150, 2100, 0), (2200, 2300, 0), (2200, 2800, 0)]


def flat(b, r, z, h, side_door):
    """A flat: a short hall in the middle, two rooms on each side of it. side_door: x of the wall with its front door."""
    x0, y0, x1, y1 = r
    m, mx = (y0 + y1) / 2, (x0 + x1) / 2
    qs = ((x0 + mx) / 2, (mx + x1) / 2)
    for y in (m - 100, m + 100):
        wall(b, "x", y, x0, x1, z, h, holes=[door(q) for q in qs])
    wall(b, "y", mx, y0, m - 100, z, h)
    wall(b, "y", mx, m + 100, y1, z, h)
    for q in qs:
        light(q, (y0 + m) / 2, z + h - 40, 900)
        light(q, (y1 + m) / 2, z + h - 40, 900)
    way = []
    for q in (qs if side_door < x0 else reversed(qs)):
        way += [(q, m, z), (q, (y0 + m) / 2 + 100, z), (q, m, z), (q, (y1 + m) / 2 - 100, z), (q, m, z)]
    return way


def apartments():
    b, r, h = "Apartments", PLANS["Apartments"], 320.0
    x0, y0, x1, y1 = r
    ca, cb = 6557.0, 6843.0                      # the corridor's walls
    st = Stairs(b, cb + INT / 2, -6930.0, 1, h)
    flats = {"NW": (x0 + EXT, y0 + EXT, ca - INT / 2, -7270.0), "SW": (x0 + EXT, -6896.0, ca - INT / 2, y1 - EXT),
             "NE": (cb + INT / 2, y0 + EXT, x1 - EXT, -6946.0), "SE": (cb + INT / 2, -6594.0, x1 - EXT, y1 - EXT)}
    opened = {0: ("NE",), 1: ("NW", "SE"), 2: ("NE",)}     # floor 2: papers about Grifinik (NW); floor 3: the girl's old home
    way = [(4600, -7083, 0), (5200, -7083, 0), (6700, -7083, 0)]
    for k in range(4):
        z = k * h
        shell(b, r, z, h, north=[door(6690, 160)] if k == 0 else (), west=[door(-7083, 160)] if k == 0 else ())
        slab(b, r, z + h, [st.hole] if k < 3 else (), kind="Floor" if k < 3 else "Roof")
        if k == 3:
            break                                # the top floor is closed: rubble in the stairs
        gates = {n: (f[1] + f[3]) / 2 for n, f in flats.items() if n in opened[k]}
        wall(b, "y", ca, y0 + EXT, y1 - EXT, z, h - 30,
             holes=[door(-7083, 330, 260)] + [door(m) for n, m in gates.items() if n[1] == "W"])
        wall(b, "y", cb, y0 + EXT, y1 - EXT, z, h - 30,
             holes=[(-6770, 310, 0, 260)] + [door(m) for n, m in gates.items() if n[1] == "E"])
        for y in (-7262.0, -6904.0):
            wall(b, "x", y, x0 + EXT, ca, z, h - 30)
        for y in (-6938.0, -6602.0):
            wall(b, "x", y, cb, st.end + 8, z, h - 30)
        wall(b, "y", st.end + 8, -6938, -6602, z, h - 30)
        st.flight(k, blocked=k == 2)
        for y in (-8300, -7083, -5600):
            light(6700, y, z + h - 50)
        light(st.x + 400, -6690, z + h - 50, 700)
        for n, m in gates.items():
            way += [(6700, m, z)] + flat(b, flats[n], z, h - 30, ca if n[1] == "W" else cb) + [(6700, m, z)]
        if k < 2:
            p = st.points(k)
            way += [(6700, p[0][1], z)] + p + [(6700, p[3][1], z + h)]
    for k in (1, 0):
        p = st.points(k)
        way += [(6700, p[3][1], (k + 1) * h)] + p[::-1] + [(6700, p[0][1], k * h)]
    tours[b] = way + [(6690, -8700, 0), (6690, -9300, 0)]
    sign("APARTMENTS", x0 - 5, -7083, 300, 180)
    sign("APARTMENTS", 6690, y0 - 5, 300, -90)


def tower():
    b, r, h = "Tower", PLANS["Tower"], 340.0
    x0, y0, x1, y1 = r
    st = Stairs(b, 14700.0, 6000.0, 1, h)
    s = (st.x, st.y, st.end, st.y + st.depth)
    top = 9 * h
    shell(b, r, 0, h, north=[door(15200, 240, 260)])
    slab(b, r, h, [st.hole])
    shell(b, r, h, top - h, glass=False)
    way = [(15200, 4250, 0), (15200, 5500, 0), (14450, 5700, 0), (14450, 6075, 0)]
    for k in range(9):
        z = k * h
        st.flight(k)
        way += st.points(k)
        light((s[0] + s[2]) / 2, s[1] + 240, z + h - 50, 800)
        if k:
            for y in (s[1] - 8, s[3] + 8):
                wall(b, "x", y, s[0] - 15, s[2] + 15, z, h)
            for x in (s[0] - 8, s[2] + 8):
                wall(b, "y", x, s[1], s[3], z, h)
            if k > 1:
                slab(b, s, z, [st.hole])
            box("Tower_DoorRubble", s[0], s[1] + 180, z, s[0] + 25, s[1] + 300, z + 215, "Rubble", "City/Tower")
    # the roof: a hut over the stairs, a parapet
    slab(b, r, top, [st.hole], kind="Roof")
    st.top(9)
    for y in (s[1] - 8, s[3] + 8):
        wall(b, "x", y, s[0] - 15, s[2] + 15, top, 260)
    wall(b, "y", s[0] - 8, s[1], s[3], top, 260)
    wall(b, "y", s[2] + 8, s[1], s[3], top, 260, holes=[door(s[1] + 75)])
    box("Tower_HutRoof", s[0] - 15, s[1] - 15, top + 260, s[2] + 15, s[3] + 15, top + 280, "Roof", "City/Tower")
    shell(b, r, top, 110, glass=False)
    for x, y in ((14400, 5300), (16000, 5300), (14400, 7100), (16000, 7100)):
        light(x, y, 290)
    tours[b] = way[:-2] + [(s[2] + 200, s[1] + 75, top), (16400, 4900, top), (14000, 4900, top)]
    sign("TOWER", 15200, y0 - 5, 300, -90)


def market():
    b, r, h = "Market", PLANS["Market"], 700.0
    x0, y0, x1, y1 = r
    gate = (-15583, 400, 0, 400)
    shell(b, r, 0, h, west=[gate], east=[gate], low=380.0, top=560.0, w=300.0, every=700.0)
    slab(b, r, h + 30, [(24600, -16900, 25400, -16100), (26300, -16900, 27100, -16100), (24600, -15000, 25400, -14200),
                        (26300, -15000, 27100, -14200)], kind="Roof")
    # rows of stalls: you go round the end of each one
    for x, a, c in ((24300, y0 + EXT, -14400), (25900, -16800, y1 - EXT), (27400, y0 + EXT, -14900)):
        y, i = a, 0
        while y < c - 1:
            e = min(y + 300, c)
            if i % 2:
                box("Market_Crates", x - 80, y, 0, x + 80, e, 145, "Thing", "City/Market")
            else:
                box("Market_Stall", x - 110, y, 0, x + 110, e, 260, "Thing", "City/Market")
            y, i = e, i + 1
    wall(b, "y", 27892, -14308, y1 - EXT, 0, 320, holes=[door(-13800)])
    wall(b, "x", -14308, 27892, x1 - EXT, 0, 320)
    slab(b, (27884, -14316, x1 - EXT, y1 - EXT), 350, kind="Roof")
    light(28300, -13800, 270, 700)
    for x in (23700, 25100, 26700, 28200):
        for y in (-16900, -14400):
            light(x, y, 600, 1800)
    sign("MARKET", x0 - 5, -15583, 520, 180)
    sign("MARKET", x1 + 5, -15583, 520, 0)
    tours[b] = [(27700, -14550, 0), (27700, -13800, 0), (28300, -13800, 0), (27700, -13800, 0)]


def school():
    b, h = "School", 380.0
    main, gym, canteen = SCHOOL_WINGS
    x0, y0, x1, y1 = main
    aw, bw1, bw2 = 38985.0, 40248.0, 40544.0     # walls: corridor A | row 1 | corridor B | row 2
    n1, s1 = -2632.0, 2472.0                     # the stair halls' walls
    north = Stairs(b, 39200.0, y0 + EXT, 1, h)
    south = Stairs(b, 39200.0, y1 - EXT, -1, h)
    row1 = ((-2624, -1175), (-1160, 285), (300, 900), (915, 2464))       # the third one: the hiding room
    row2 = ((-2624, -935), (-920, 770), (785, 2464))
    weak = (x0 + EXT, -150.0, aw - INT / 2, 150.0)
    for k in range(2):
        z = k * h
        shell(b, main, z, h, west=[door(0, 240, 260), door(-2000, 160), door(2200, 160)] if k == 0 else ())
        slab(b, main, z + h, [north.hole, south.hole] if k == 0 else [weak])
        hh = h - 30
        # (upstairs the hiding room's door is wide: through it you see what happens in the corridor, GrifinikRescue.cpp)
        wall(b, "y", aw, n1, s1, z, hh, holes=[door((p + q) / 2, *((300, 270) if k and p == 300 else ())) for p, q in row1])
        wall(b, "y", bw1, n1, s1, z, hh)
        wall(b, "y", bw2, n1, s1, z, hh, holes=[door((p + q) / 2) for p, q in row2])
        for y in (n1, s1):
            wall(b, "x", y, aw, bw1, z, hh)
            wall(b, "x", y, bw2, x1 - EXT, z, hh)
        for p, q in zip(row1, row1[1:]):
            wall(b, "x", (p[1] + q[0]) / 2, aw, bw1, z, hh)
        for p, q in zip(row2, row2[1:]):
            wall(b, "x", (p[1] + q[0]) / 2, bw2, x1 - EXT, z, hh)
        for rows, xa in ((row1, 39300), (row2, 40900)):
            for p, q in rows:
                light(xa + 330, (p + q) / 2, z + 320)
                if q - p > 700:
                    for i in range(3):
                        for j in (-1, 1):
                            thing("School_Desk", xa + 100 + i * 260, (p + q) / 2 + j * (q - p) / 4, z, 70, 200, 75)
        for x, y in ((38837, -2900), (38837, -1300), (38837, 300), (38837, 1900), (40396, -1600), (40396, 0), (40396, 1600),
                     (39700, -2900), (41200, -3100), (39700, 2850), (41200, 2900)):
            light(x, y, z + 320, 1000)
    north.flight(0)
    south.flight(0)
    north.top(1)
    south.top(1)
    box("School_WeakCeiling", *weak[:2], 2 * h - 30, *weak[2:], 2 * h, "Rubble", "City/School")   # here the monster comes down
    shell(b, main, 2 * h, 250, glass=False)      # the attic
    slab(b, main, 2 * h + 280, kind="Roof")
    # the gym (as high as both floors) and the canteen
    gx0, gy0, _, gy1 = gym
    for r, hh, kw, w_, n_ in ((( gx0, gy0, x0 + EXT, gy1), 700.0, {"low": 400.0, "top": 580.0, "w": 260.0}, [door(-2917, 200, 240)], ()),
                              ((canteen[0], canteen[1], x0 + EXT, canteen[3]), h, {}, (), [door(37600)])):
        wall(b, "x", r[1] + EXT / 2, r[0], x0, 0, hh, EXT, windows(r[0], x0, n_, **kw))
        wall(b, "x", r[3] - EXT / 2, r[0], x0, 0, hh, EXT, windows(r[0], x0, (), **kw))
        wall(b, "y", r[0] + EXT / 2, r[1] + EXT, r[3] - EXT, 0, hh, EXT, windows(r[1] + EXT, r[3] - EXT, w_, **kw))
        slab(b, (r[0], r[1], x0, r[3]), hh + 30, kind="Roof")
    light(37650, -2400, 600, 1800)
    light(37650, 2200, 320, 1500)
    sign("SCHOOL", gx0 - 5, -2917, 330, 180)
    sign("SCHOOL", x0 - 5, 0, 330, 180)
    up, down = north.points(0), south.points(0)
    way = [(36300, -2917, 0), (37000, -2917, 0), (38300, -2000, 0), (38837, -2000, 0), (38837, up[0][1], 0)] + up
    way += [(38837, up[3][1], h), (38837, 600, h), (39600, 600, h), (38837, 600, h)]
    for k, turn in ((1, 1), (0, -1)):            # every classroom, first upstairs and then downstairs
        z = k * h
        for p, q in row1 if turn > 0 else row1[::-1]:
            m = (p + q) / 2
            way += [(38837, m, z), (39250, m, z), (38837, m, z)]
        side = 2760.0 * turn
        way += [(38837, side, z), (40396, side, z)]
        for p, q in row2[::-turn]:
            m = (p + q) / 2
            way += [(40396, m, z), (40850, m, z), (40396, m, z)]
        way += [(40396, -side, z), (38837, -side, z)]
        if k:
            way += [(38837, 2760, h), (38837, down[3][1], h)] + down[::-1] + [(38837, down[0][1], 0)]
    tours[b] = way + [(38837, 2200, 0), (37600, 2200, 0), (37600, 600, 0), (38300, 0, 0), (38837, 0, 0), (36300, 0, 0)]


def institute():
    b, h = "Institute", 400.0
    r = (13917.0, -8667.0, 20292.0, -4000.0)     # its four wings fill this rectangle
    x0, y0, x1, y1 = r
    cn, cs = -6448.0, -6162.0                    # the long corridor's walls
    w1, w2, e1, e2 = 15608.0, 15898.0, 18312.0, 18603.0      # the wings' corridors
    labs = [x0 + EXT, 15210.0, 16473.0, 17736.0, 18999.0, x1 - EXT]
    mids = [(p + q) / 2 for p, q in zip(labs, labs[1:])]
    st = Stairs(b, 16500.0, cs + INT / 2, 1, h, width=240.0, back=200.0)
    way = [(17104, -3700, 0), (17104, -4500, 0), (16200, -5000, 0)]
    for k in range(4):
        z, hh = k * h, h - 30
        shell(b, r, z, h, south=[(17104, 300, 0, 270)] if k == 0 else [(17104, 1600, 60, 330)] if k == 3 else ())
        slab(b, r, z + h, [st.hole] if k < 3 else (), kind="Floor" if k < 3 else "Roof")
        wall(b, "x", cn, x0 + EXT, x1 - EXT, z, hh, holes=[door(m) for m in mids])
        wall(b, "x", cs, x0 + EXT, x1 - EXT, z, hh, holes=[door(15753, 220, 260), door(16200, 240, 260), door(17900, 240, 260),
                                                           door(18457, 220, 260)])
        for x in labs[1:-1]:
            wall(b, "y", x, y0 + EXT, cn, z, hh)
        for x, doors in ((w1, True), (w2, False), (e1, False), (e2, True)):
            wall(b, "y", x, cs, y1 - EXT, z, hh, holes=[door(-5600), door(-4550)] if doors else [door(-4800, 200, 260)] if k == 0 else ())
        wall(b, "x", -5092, x0 + EXT, w1, z, hh)
        wall(b, "x", -5092, e2, x1 - EXT, z, hh)
        if k:                                    # floor 1: one big entrance hall; above it a room to the square
            wall(b, "x", -5392, w2, e1, z, hh, holes=[door(16200, 160)])
        for m in mids:
            light(m, -7500, z + 340, 1300)
            thing("Institute_LabTable", m, -7900, z, 500, 90, 90)
        for x, y in ((14750, -6300), (15753, -5000), (17104, -6300), (18457, -5000), (19450, -6300), (14780, -5600), (14780, -4550),
                     (19430, -5600), (19430, -4550), (17104, -5550), (17104, -4700)):
            light(x, y, z + 340)
        if k < 3:
            st.flight(k)
        p = st.points(min(k, 2))
        back = p[3][1]
        way += [(16200, back, z), (16200, -6305, z), (15753, -6305, z)]
        for y in (-5600, -4550):
            way += [(15753, y, z), (15000, y, z), (15753, y, z)]
        way += [(15753, -6305, z)]
        for m in mids:
            way += [(m, -6305, z), (m, -7500, z), (m, -6305, z)]
        way += [(18457, -6305, z)]
        for y in (-5600, -4550):
            way += [(18457, y, z), (19200, y, z), (18457, y, z)]
        way += [(18457, -6305, z), (16200, -6305, z)]
        if k:
            way += [(16200, -5000, z), (16200, back, z)]
        if k < 3:
            way += [(16200, p[0][1], z)] + p
    st.top(3)
    thing("Institute_Device", 17104, -4700, 3 * h, 160, 90, 100, kind="Mark")
    tours[b] = way
    sign("INSTITUTE", 17104, y1 + 5, 330, 90)


def hospital():
    """In at the east door, up the stairs beside it (a ceiling came down in the corridor), across floor 2 and down again in the west."""
    b, r, h = "Hospital", PLANS["Hospital"], 360.0
    x0, y0, x1, y1 = r
    cn, cs, mid = 2842.0, 3128.0, 2985.0
    west, east = (Stairs(b, x, cs + INT / 2 + 320.0, -1, h) for x in (x0 + EXT + 8, x1 - EXT - 958))
    n_x = [x0 + EXT + (x1 - x0 - 2 * EXT) * i / 4 for i in range(5)]     # north: 4 rooms
    a, c = x0 + EXT + 966, x1 - EXT - 966
    s_x = [a + (c - a) * i / 3 for i in range(4)]                        # south: stairs, 3 rooms, stairs
    nm, sm = [(p + q) / 2 for p, q in zip(n_x, n_x[1:])], [(p + q) / 2 for p, q in zip(s_x, s_x[1:])]
    dw, de = west.x + 80, east.x + 80                                    # the doors to the stairs
    for k in range(3):
        z, hh = k * h, h - 30
        shell(b, r, z, h, west=[door(mid, 160)] if k == 0 else (), east=[door(mid, 160)] if k == 0 else ())
        holes = [west.hole, east.hole] + ([(30950, cn + 10, 31550, cs - 10)] if k == 1 else [])        # (the hole in floor 2's ceiling)
        slab(b, r, z + h, holes if k < 2 else (), kind="Floor" if k < 2 else "Roof")
        if k == 2:
            break                                # the last floor is closed
        so = (0, 2) if k == 0 else (0, 1, 2)     # (floor 1: the middle room is behind the rubble)
        wall(b, "x", cn, x0 + EXT, x1 - EXT, z, hh, holes=[door(x) for x in nm])
        wall(b, "x", cs, x0 + EXT, x1 - EXT, z, hh, holes=[door(sm[i]) for i in so] + [door(dw, 140), door(de, 140)])
        for x in n_x[1:-1]:
            wall(b, "y", x, y0 + EXT, cn, z, hh)
        for x in s_x:
            wall(b, "y", x, cs, y1 - EXT, z, hh)
        wall(b, "x", cs + INT / 2 + 328, x0 + EXT, a, z, hh)
        wall(b, "x", cs + INT / 2 + 328, c, x1 - EXT, z, hh)
        for x in nm:
            light(x, 2050, z + 300)
            thing("Hospital_Bed", x, 1500, z, 200, 90, 80)
        for i in so:
            light(sm[i], 3900, z + 300)
            thing("Hospital_Bed", sm[i], 4300, z, 200, 90, 80)
        for x in (28400, 30000, 32500, 34100):
            light(x, mid, z + 300, 900)
        for st in (west, east):
            light(st.x + 480, 3220, z + 300, 700)
            st.flight(k, blocked=k == 1)
    box("Hospital_Ceiling", 30900, cn + INT / 2, 0, 31600, cs - INT / 2, h - 30, "Rubble", "City/Hospital")
    for x in (30750, 31750):
        thing("Hospital_Stone", x, mid + 40, 0, 170, 130, 90, 25, "Rubble", "City/Hospital")
    e, w = east.points(0), west.points(0)
    up = [(de, mid, 0), (de, e[3][1], 0)] + e + [(de, mid, h)]
    down = [(dw, mid, h)] + w[::-1] + [(dw, w[3][1], 0), (dw, mid, 0)]
    THROUGH[b] = [(x1 + 300, mid, 0)] + up + down + [(x0 - 300, mid, 0)]

    def rooms(xs, z):
        """In and out of these: (x, a y inside)."""
        return [q for x, y in xs for q in ((x, mid, z), (x, y, z), (x, mid, z))]

    tours[b] = ([(x1 + 300, mid, 0)] + rooms([(nm[3], 2050), (sm[2], 3800), (nm[2], 2050)], 0) + up
                + rooms([(nm[3], 2050), (sm[2], 3800), (nm[2], 2050), (sm[1], 3800), (nm[1], 2050), (sm[0], 3800), (nm[0], 2050)], h) + down
                + rooms([(nm[0], 2050), (sm[0], 3800), (nm[1], 2050)], 0) + [(x0 - 300, mid, 0)])
    sign("HOSPITAL", x1 + 5, mid, 330, 0)
    sign("HOSPITAL", x0 - 5, mid, 330, 180)


def cinema():
    b, r, h = "Cinema", PLANS["Cinema"], 650.0
    x0, y0, x1, y1 = r
    shell(b, r, 0, h, west=[door(-3583, 240, 260)], east=[door(-2917, 160)], glass=False)
    wall(b, "y", 32392, y0 + EXT, y1 - EXT, 0, h, holes=[door(-3583, 160), door(-1900, 160)])
    slab(b, r, h + 30, kind="Roof")
    for i in range(8):
        box("Cinema_Seats", 32800 + i * 150, -4450, 0, 32850 + i * 150, -1900, 100, "Thing", "City/Cinema")
    box("Cinema_Screen", 34617, -4700, 150, 34637, -3200, 560, "Mark", "City/Cinema")
    thing("Cinema_Counter", 32000, -2200, 0, 90, 700, 105)
    light(32000, -3400, 500, 1500)
    for x, y in ((32700, -4400), (32700, -2000), (34000, -4400), (34000, -2000)):
        light(x, y, 500, 1500)
    sign("CINEMA", x0 - 5, -3583, 400, 180)
    tours[b] = [(32000, -3583, 0), (32250, -1900, 0), (32600, -1900, 0), (32600, -1600, 0), (34250, -1600, 0), (34350, -2917, 0)]


def police():
    b, r, h = "Police", PLANS["Police"], 340.0
    x0, y0, x1, y1 = r
    cn, cs = 10682.0, 10968.0
    st = Stairs(b, 13120.0, cs + INT / 2 + 320.0, -1, h)
    cells = [x0 + EXT, 12165.0, 12633.0, 13112.0]
    e = st.end + 8
    way = [(13950, 9450, 0), (13950, 10100, 0)]
    for k in range(2):
        z, hh = k * h, h - 30
        shell(b, r, z, h, north=[door(13950, 160)] if k == 0 else ())
        slab(b, r, z + h, [st.hole] if k == 0 else (), kind="Floor" if k == 0 else "Roof")
        wall(b, "x", cn, x0 + EXT, x1 - EXT, z, hh, holes=[door(12390), (13950, 600, 0, 260) if k == 0 else door(13950), door(15500)])
        south = [(p + q) / 2 for p, q in zip(cells, cells[1:])] if k == 0 else [12400.0]
        south += [14620.0, 15720.0]
        wall(b, "x", cs, x0 + EXT, x1 - EXT, z, hh, holes=[door(m) for m in south] + [door(13200, 140)])
        for x in (13092.0, 14808.0):
            wall(b, "y", x, y0 + EXT, cn, z, hh)
        for x in (cells[1:-1] if k == 0 else []) + [13112.0, e, 15208.0]:
            wall(b, "y", x, cs, y1 - EXT, z, hh)
        wall(b, "x", cs + INT / 2 + 328, 13112, e, z, hh)
        for x in (12390, 13950, 15500):
            light(x, 10150, z + 280)
            light(x, 10825, z + 280, 900)
        for m in south:
            light(m, 11500, z + 280, 800)
        p = st.points(0)
        if k == 0:
            st.flight(0)
            thing("Police_Desk", 13950, 10350, 0, 60, 60, 105)
            way += [(13720, 10350, 0), (13720, 10825, 0)]
        for m in (12390, 15500):
            way += [(m, 10825, z), (m, 10200, z), (m, 10825, z)]
        if k:
            way += [(13950, 10825, z), (13950, 10200, z), (13950, 10825, z)]
        for m in south[::-1]:
            way += [(m, 10825, z), (m, 11400, z), (m, 10825, z)]
        if k == 0:
            way += [(13200, 10825, 0), (13200, p[3][1], 0)] + p + [(13200, 10825, h)]
        else:
            way += [(13200, 10825, h)] + p[::-1] + [(13200, p[3][1], 0), (13200, 10825, 0)]
    st.top(1)
    tours[b] = way
    sign("POLICE", 13950, y0 - 5, 300, -90)


def church():
    b, r = "Church", PLANS["Church"]
    x0, y0, x1, y1 = r
    tx, ty, h, high = 27150.0, 10567.0, 340.0, 1700.0         # the tower's corner, its floors, its height
    tall = dict(w=120.0, every=520.0, low=250.0, top=650.0)
    wall(b, "x", y0 + EXT / 2, tx, x1, 0, 900, EXT, windows(tx, x1, [door(28400, 200, 280)], **tall))
    wall(b, "x", y1 - EXT / 2, x0, x1, 0, 900, EXT, windows(x0, x1, (), **tall))
    wall(b, "y", x0 + EXT / 2, ty, y1 - EXT, 0, 900, EXT, [door(11300, 240, 320)])
    wall(b, "y", x1 - EXT / 2, y0 + EXT, y1 - EXT, 0, 900, EXT, windows(y0 + EXT, y1 - EXT, (), **tall))
    slab(b, (tx, y0, x1, y1), 930, kind="Roof")
    slab(b, (x0, ty, tx, y1), 930, kind="Roof")
    for i in range(11):
        for a, c in ((10450, 11150), (11450, 11970)):
            box("Church_Bench", 27700 + i * 160, a, 0, 27745 + i * 160, c, 85, "Thing", "City/Church")
    thing("Church_Altar", 30100, 11300, 0, 120, 240, 100)
    wall(b, "y", 29692, y0 + EXT, 10508, 0, 320, holes=[door(10100)])
    wall(b, "x", 10508, 29692, x1 - EXT, 0, 320)
    slab(b, (29684, y0 + EXT, x1 - EXT, 10516), 350, kind="Roof")
    # the tower: three flights up to a balcony over the street
    st = Stairs(b, x0 + EXT, y0 + EXT, 1, h, landing=135.0)
    inside = (x0 + EXT, y0 + EXT, tx - EXT, ty - EXT)
    wall(b, "x", y0 + EXT / 2, x0, tx, 0, high, EXT, [(27050, 110, 3 * h, 3 * h + DOOR_H)])
    wall(b, "x", ty - EXT / 2, x0, tx, 0, high, EXT, [door(26400)])
    for x in (x0 + EXT / 2, tx - EXT / 2):
        wall(b, "y", x, y0 + EXT, ty - EXT, 0, high, EXT, [(10117, 160, 3 * h + 110, 3 * h + 300)])
    slab(b, (x0, y0, tx, ty), high + 30, kind="Roof")
    way = [(25900, 11300, 0), (26800, 11300, 0), (29500, 11300, 0), (29500, 10100, 0), (30000, 10100, 0), (29500, 10100, 0),
           (29500, 10300, 0), (28400, 10200, 0), (28400, 9400, 0), (28400, 10200, 0), (27500, 10200, 0), (27350, 10700, 0), (26400, 10800, 0), (26400, 10250, 0),
           (st.x + 67, 10050, 0)]
    for k in range(3):
        st.flight(k)
        slab(b, inside, (k + 1) * h, [st.hole])
        light(26700, 10250, (k + 1) * h - 50, 800)
        way += st.points(k)
    st.top(3)
    z = 3 * h
    box("Church_Balcony", x0 + 50, y0 - 230, z - 30, tx + 60, y0, z, "Floor", "City/Church")
    box("Church_BalconyRail", x0 + 50, y0 - 230, z, tx + 60, y0 - 215, z + 110, "Wall", "City/Church")
    for x in (x0 + 50, tx + 45):
        box("Church_BalconyRail", x, y0 - 230, z, x + 15, y0, z + 110, "Wall", "City/Church")
    for x, y in ((28000, 11300), (29500, 11300), (26800, 11300), (30100, 10100)):
        light(x, y, 700 if y > 10500 else 290, 1600)
    tours[b] = way[:-2] + [(27050, 9500, z), (26450, 9540, z)]
    sign("CHURCH", x0 - 5, 11300, 420, 180)
    sign("CHURCH", 28400, y0 - 5, 350, -90)


# ---------------------------------------------------------------------------
# The city around them
# ---------------------------------------------------------------------------

def rect(d):
    return (*d["min"], *d["max"])


def buildings():
    global frame
    draw = {"Shop": shop, "Apartments": apartments, "Tower": tower, "Market": market, "School": school, "Institute": institute,
            "Hospital": hospital, "Cinema": cinema, "Police": police, "Church": church}
    ways = {}
    for d in plan["buildings"]:
        name, (x0, y0, x1, y1), turn = d["name"], PLANS[d["name"]], int(d.get("turn", 0))
        w, h = x1 - x0, y1 - y0
        got = d["max"][0] - d["min"][0], d["max"][1] - d["min"][1]
        if max(abs(a - b) for a, b in zip(got, (w, h) if turn % 180 == 0 else (h, w))) > 60:
            notes.append(f"MISTAKE: the map makes {name} {got[0]} x {got[1]} cm, its floor plan (turn {turn}) is {w} x {h}")
        frame = (x0, y0, w, h, turn, *d["min"])
        draw[name]()
        tours[name] = [(*here(*p[:2]), *p[2:]) for p in tours[name]]
        if name in THROUGH:
            ways[name] = [(*here(*p[:2]), *p[2:]) for p in THROUGH[name]]
        frame = None
    return ways


def edges():
    """How far the city goes."""
    all_ = [rect(r) for k in ("buildings", "filler", "plots") for r in plan.get(k, ())]
    all_ += [rect(p) for k in ("open_places", "streets") for p in plan[k].values()]
    return min(r[0] for r in all_), min(r[1] for r in all_), max(r[2] for r in all_), max(r[3] for r in all_)


def plate(name, x0, y0, x1, y1, z0, z1, kind, size=4000.0):
    """In pieces: one huge plate gets ugly spots, or no light from the sky at all."""
    nx, ny = max(1, round((x1 - x0) / size)), max(1, round((y1 - y0) / size))
    for i in range(nx):
        for j in range(ny):
            box(name, x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, z0, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * (j + 1) / ny, z1,
                kind, "City/Ground")


DEEP = 300.0        # how far the ground goes down


def ground():
    x0, y0, x1, y1 = edges()
    # all 3 m deep, the thin streets on top too: a thin plate pushes the legs of a dead body (physics) down through the floor
    plate("Ground", x0 - 3000, y0 - 3000, x1 + 3000, y1 + 3000, -DEEP, 0, "Ground")
    for name, s in plan["streets"].items():
        plate("Street_" + name, *s["min"], *s["max"], -DEEP, 1.5, "Street")
    for name, s in plan["open_places"].items():
        plate("Place_" + name, *s["min"], *s["max"], -DEEP, 2.5, "Street")


def ruin(name, x0, y0, x1, y1, low=900.0, high=2000.0):
    """A broken house, closed, with an uneven top."""
    along_x = x1 - x0 > y1 - y0
    lo, hi = (x0, x1) if along_x else (y0, y1)
    n = max(2, round((hi - lo) / 1300))
    cuts = [lo] + sorted(lo + (hi - lo) * (j + rng.uniform(-0.2, 0.2)) / n for j in range(1, n)) + [hi]
    for a, c in zip(cuts, cuts[1:]):
        h = rng.uniform(low, high)
        q = (a, y0, c, y1) if along_x else (x0, a, x1, c)
        box(name, q[0], q[1], 0, q[2], q[3], h, "Ruin", "City/Ruins")
        if rng.random() < 0.7:                   # a broken piece of the floor above
            w = rng.uniform(0.3, 0.7)
            box(name, q[0], q[1], h, q[0] + (q[2] - q[0]) * w, q[1] + (q[3] - q[1]) * w, h + rng.uniform(150, 420), "Ruin", "City/Ruins")


def filler():
    """Ordinary houses you walk past: only a closed shell with a flat roof, sometimes a hut on it."""
    for i, f in enumerate(plan.get("filler", ())):
        x0, y0, x1, y1 = rect(f)
        h, style = f.get("floors", 3) * 320.0, f.get("style", "flats")
        if style == "ruin":
            ruin(f"House{i}", x0, y0, x1, y1, h * 0.6, h * 1.05)
            continue
        kind = {"brick": "Brick", "office": "Office", "warehouse": "Warehouse"}.get(style, "House")
        box(f"House{i}", x0, y0, 0, x1, y1, h, kind, "City/Houses")
        box(f"House{i}_Edge", x0 - 25, y0 - 25, h, x1 + 25, y1 + 25, h + 45, "Roof", "City/Houses")
        if min(x1 - x0, y1 - y0) > 900 and rng.random() < 0.5:
            x, y = rng.uniform(x0 + 100, x1 - 600), rng.uniform(y0 + 100, y1 - 500)
            box(f"House{i}_Hut", x, y, h + 45, x + 500, y + 400, h + 300, kind, "City/Houses")


def plots():
    """The open places between the houses: parking lots, playgrounds, courtyards with a few things, rubble."""
    for p in plan.get("plots", ()):
        x0, y0, x1, y1 = rect(p)
        box("Plot", x0, y0, -DEEP, x1, y1, 1.2, "Ground", "City/Ground")
        mx, my, kind = (x0 + x1) / 2, (y0 + y1) / 2, p.get("kind", "court")
        if min(x1 - x0, y1 - y0) < 900:
            continue
        if kind == "parking":
            x = x0 + 300
            while x < x1 - 250:
                for y in (y0 + 350, y1 - 350):
                    if rng.random() < 0.6:
                        car(x, y, 90 + rng.uniform(-8, 8), "Vehicle")
                x += 300
        elif kind == "playground":
            thing("Slide", mx - 350, my, 0, 420, 90, 190, rng.uniform(0, 90), folder="City/Plots")
            thing("Sandpit", mx + 250, my + 150, 0, 330, 330, 30, 0, folder="City/Plots")
            thing("Bench", mx, my - 350, 0, 180, 50, 45, 0, folder="City/Plots")
        elif kind == "rubble":
            for _ in range(int((x1 - x0) * (y1 - y0) / 700000)):
                a = rng.uniform(150, 450)
                thing("Rubble_Plot", rng.uniform(x0 + a, x1 - a), rng.uniform(y0 + a, y1 - a), -20, a, a * rng.uniform(0.5, 1),
                      rng.uniform(80, 300), rng.uniform(0, 90), "Rubble", "City/Plots", rng.uniform(-10, 10), rng.uniform(-10, 10))
        else:
            for name, w, d, h in (("Bin", 180, 110, 130), ("Bench", 180, 50, 45), ("Shed", 320, 240, 230))[:rng.choice((1, 2, 2, 3))]:
                thing(name, rng.uniform(x0 + 300, x1 - 300), rng.uniform(y0 + 300, y1 - 300), 0, w, d, h, rng.choice((0, 90)), folder="City/Plots")


def rubble(name, x0, y0, x1, y1, low=280.0, high=520.0):
    """A heap you can't get over: a solid core and big stones on it."""
    box(name, x0, y0, 0, x1, y1, low, "Rubble", "City/Rubble")
    n = max(2, int(abs(x1 - x0) * abs(y1 - y0) / 180000))
    for _ in range(min(n, 14)):
        s = rng.uniform(150, 320)
        thing(name + "_Stone", rng.uniform(x0 + s / 2, max(x0 + s / 2 + 1, x1 - s / 2)), rng.uniform(y0 + s / 2, max(y0 + s / 2 + 1, y1 - s / 2)),
              low - 80, s, s * rng.uniform(0.6, 1.0), rng.uniform(120, high - low + 80), rng.uniform(0, 90), "Rubble", "City/Rubble",
              rng.uniform(-14, 14), rng.uniform(-14, 14))


def edge():
    """All round the city: broken blocks shoulder to shoulder, so no street ends at an invisible wall."""
    x0, y0, x1, y1 = edges()
    for axis, at, sign_, lo, hi in (("x", y0, -1, x0 - 900, x1 + 900), ("x", y1, 1, x0 - 900, x1 + 900),
                                    ("y", x0, -1, y0, y1), ("y", x1, 1, y0, y1)):
        a = lo
        while a < hi:
            c = min(hi, a + rng.uniform(900, 2200))
            c = hi if hi - c < 500 else c
            h, d = rng.uniform(500, 1700), rng.uniform(600, 900)
            q = (a, at, c, at + sign_ * d) if axis == "x" else (at, a, at + sign_ * d, c)
            box("Edge", q[0], q[1], 0, q[2], q[3], h, "Ruin", "City/Edge")
            a = c


def vehicle(kind, x, y, yaw):
    if kind == "Truck":
        thing("Truck", x, y, 0, 780, 250, 130, yaw, "Vehicle", "City/Vehicles")
        thing("Truck_Top", x, y, 130, 700, 245, 170, yaw, "Vehicle", "City/Vehicles")
    elif kind == "Bus":
        thing("Bus", x, y, 0, 1150, 255, 300, yaw, "Vehicle", "City/Vehicles")
    elif kind == "Wagon":
        thing("Wagon", x, y, 0, 1250, 290, 370, yaw, "Vehicle", "City/Vehicles")
    else:
        car(x, y, yaw, "Fire" if kind == "Car" else "Vehicle")


def car(x, y, yaw, colour):
    n = _n.setdefault("cars", 0)
    _n["cars"] = n + 1
    thing(f"Car{n}", x, y, 0, 430, 180, 80, yaw, colour, "City/Vehicles")
    thing(f"Car{n}_Top", x, y, 80, 220, 160, 60, yaw, colour, "City/Vehicles")


def vehicles():
    m = plan["marks"]
    for kind, key in (("Truck", "trucks"), ("Bus", "bus"), ("Car", "burning_cars"), ("Wreck", "wrecks"), ("Wagon", "rail_wagons")):
        for v in m.get(key, ()):
            vehicle(kind, *v["at"], v["yaw"])
    x, y = m["heli_start"]
    thing("Helicopter", x, y - 700, 0, 1100, 260, 300, 0, "Vehicle", "City/Vehicles")
    c = m.get("collapsed_block_on_main_street")
    if c:                                        # (from house to house, so nobody squeezes past)
        x0, y0, x1, y1 = rect(c)
        rubble("Collapsed", x0, y0 - 100, x1, y1 + 100, 350, 700)


# ---------------------------------------------------------------------------
# The chase: what stands in the way
# ---------------------------------------------------------------------------

GAP, THICK = 420.0, 300.0


class Street:
    """One straight piece of the chase (along x or y): what is how far away on both sides of it."""

    def __init__(self, walker, p, q):
        self.w, self.p, self.q = walker, p, q
        self.long = math.dist(p, q)
        self.d = (q[0] - p[0]) / self.long, (q[1] - p[1]) / self.long
        self.ok = min(abs(self.d[0]), abs(self.d[1])) < 0.02 and self.long > 400

    def at(self, s, side=0.0):
        """s along the way, side: to the right of it."""
        return self.p[0] + self.d[0] * s - self.d[1] * side, self.p[1] + self.d[1] * s + self.d[0] * side

    def side(self, s, sign_, far=4200.0):
        """How far to the next wall (higher than a car) on this side."""
        a = 0.0
        while a < far:
            x, y = self.at(s, sign_ * a)
            if any(r[0] - 40 < x < r[2] + 40 and r[1] - 40 < y < r[3] + 40 for r in houses_in):    # (no heap inside a building)
                return a
            if any(b["z"][1] > 230 and b["z"][0] < 60 and b["kind"] not in ("Vehicle", "Fire", "Thing") for b in self.w.near(x, y, 4.0)):
                return a
            a += 40.0
        return far

    def block(self, name, kind, s0, s1, a, b, z0=0.0, z1=330.0, folder="City/Chase"):
        """A box across the way: from s0 to s1 along it, from a to b beside it."""
        (x0, y0), (x1, y1) = self.at(s0, a), self.at(s1, b)
        box(name, x0, y0, z0, x1, y1, z1, kind, folder)


def chase_line():
    """The chase on the map, cut at the buildings it goes through: ("way", points) and ("in", name, points) in turn."""
    pts = []
    for r in plan["route"]:
        if r["name"].startswith("5"):
            for p in r["points"]:
                if not pts or math.dist(pts[-1], p) > 50:
                    pts.append(tuple(p))
    parts, now = [], [pts[0]]
    todo = dict(ways_in)
    for p, q in zip(pts, pts[1:]):
        for name, way in list(todo.items()):
            r = rect(next(d for d in plan["buildings"] if d["name"] == name))
            n = int(math.dist(p, q) // 50) + 1
            if any(r[0] < p[0] + (q[0] - p[0]) * i / n < r[2] and r[1] < p[1] + (q[1] - p[1]) * i / n < r[3] for i in range(n + 1)):
                del todo[name]
                if math.dist(p, way[0][:2]) > math.dist(p, way[-1][:2]):      # (you come from the other side)
                    way = way[::-1]
                now = [c for c in now if not (r[0] - 60 < c[0] < r[2] + 60 and r[1] - 60 < c[1] < r[3] + 60)]
                parts += [("way", now + [way[0][:2]]), ("in", name, way)]
                now = [way[-1][:2]]
        r_all = [rect(d) for d in plan["buildings"] if d["name"] in ways_in]
        if not any(r[0] - 60 < q[0] < r[2] + 60 and r[1] - 60 < q[1] < r[3] + 60 for r in r_all):
            now.append(q)
    parts.append(("way", now))
    for name in todo:
        if name != "Hospital":
            notes.append(f"the chase does not go through {name}")
    return parts


def close_sides(streets, keep):
    """Rubble in every side street of the chase (not where the mission itself comes or goes)."""
    done = 0
    for st in streets:
        for sign_ in (-1, 1):
            steps = [(-700 + i * 100.0) for i in range(int((st.long + 1400) // 100) + 1)]
            far = [st.side(s, sign_) for s in steps]
            usual = sorted(f for s, f in zip(steps, far) if f < 2600 and 0 <= s <= st.long)
            if not usual:
                notes.append(f"the chase has no wall beside it from {st.p} to {st.q}, side {sign_}")
                continue
            line, i = usual[len(usual) // 2], 0
            while i < len(steps):
                if far[i] <= line + 700:
                    i += 1
                    continue
                j = i
                while j + 1 < len(steps) and far[j + 1] > line + 700:
                    j += 1
                a, c = st.at(steps[i] - 60, sign_ * (line + 40)), st.at(steps[j] + 60, sign_ * (line + 400))
                r = min(a[0], c[0]), min(a[1], c[1]), max(a[0], c[0]), max(a[1], c[1])
                if not any(inside(r, p, q, 260.0) for p, q in keep):
                    rubble("Heap", *r)
                    done += 1
                i = j + 1
    return done


def inside(r, p, q, room):
    """Does the way from p to q come this near to the rectangle?"""
    n = int(math.dist(p, q) // 60) + 1
    return any(r[0] - room < p[0] + (q[0] - p[0]) * i / n < r[2] + room and r[1] - room < p[1] + (q[1] - p[1]) * i / n < r[3] + room
               for i in range(n + 1))


def barriers(parts, every):
    """Things across the chase, one about every so many cm: round one end, then round the other, now and then under it; and two
    small rooms where you hold your breath. Returns the way through all of it."""
    way, turn, count = [], 1, 0
    total = sum(math.dist(p, q) for part in parts if part[0] == "way" for p, q in zip(part[1], part[1][1:]))
    rooms, gone = [total / 3, total * 2 / 3], 0.0
    for part in parts:
        if part[0] == "in":
            way.append(list(part[2]))
            continue
        for p, q in zip(part[1], part[1][1:]):
            st = Street(_walker, p, q)
            way.append([(*p, 0)])
            s = 900.0 + (every - 900.0) * 0.3
            usual = [sorted(st.side(a, k) for a in range(0, int(st.long) + 1, 200)) for k in (-1, 1)] if st.ok else ()
            while st.ok and s < st.long - 900:
                left, right = st.side(s, -1), st.side(s, 1)
                if max(left, right) > 3000 or left + right < 900 or any(a > u[len(u) // 2] + 200 for a, u in zip((left, right), usual)):
                    s += 300                     # (a crossing, a gap between houses, or too narrow)
                    continue
                room = bool(rooms) and gone + s > rooms[0]
                under = not room and count % 4 == 2
                name = "Wagon" if left + right > 2200 else ("Bus", "Truck", "Bus", "Fence")[count % 4] + "_Across"
                a, b = s - THICK / 2, s + THICK / 2
                if room:
                    rooms.pop(0)
                    mid = max(-left + 300, min(right - 300, 0.0))
                    x0, y0 = st.at(s - 400, mid - 250)
                    x1, y1 = st.at(s + 400, mid + 250)
                    hut("Hiding", min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), "x" if abs(st.d[0]) > 0.5 else "y")
                    st.block(name, "Vehicle", a, b, -left, mid - 250)
                    st.block(name, "Vehicle", a, b, mid + 250, right)
                    way.append([(*st.at(s - 620, mid), 0), (*st.at(s, mid), 0, "stop"), (*st.at(s + 620, mid), 0)])
                elif under:
                    mid = max(-left + 350, min(right - 350, 0.0))
                    st.block(name, "Vehicle", a, b, -left, mid - 300)
                    st.block(name, "Vehicle", a, b, mid + 300, right)
                    st.block(name + "_Under", "Vehicle", a, b, mid - 300, mid + 300, CRAWL)
                    way.append([(*st.at(a - 90, mid), 0), (*st.at(b + 90, mid), 0, "crouch")])
                else:
                    if turn > 0:
                        st.block(name, "Vehicle", a, b, -left, right - GAP)
                    else:
                        st.block(name, "Vehicle", a, b, -left + GAP, right)
                    mid = right - GAP / 2 if turn > 0 else -left + GAP / 2
                    way.append([(*st.at(a - 80, mid), 0), (*st.at(b + 80, mid), 0)])
                    turn = -turn
                count += 1
                s += every
            gone += st.long
        way.append([(*part[1][-1], 0)])
    return way


def hut(name, x0, y0, x1, y1, axis):
    """A small room you have to go through: a door on both ends (here you hold your breath)."""
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    for y in (y0 + 8, y1 - 8):
        wall(name, "x", y, x0, x1, 0, 270, holes=[door(mx)] if axis == "y" else ())
    for x in (x0 + 8, x1 - 8):
        wall(name, "y", x, y0, y1, 0, 270, holes=[door(my)] if axis == "x" else ())
    box(name + "_Roof", x0, y0, 270, x1, y1, 290, "Roof", "City/" + name)
    light(mx, my, 230, 600)


def join(ways):
    """One way out of the pieces: between them round whatever stands there."""
    out = list(ways[0])
    for piece in ways[1:]:
        p, q = out[-1], piece[0]
        if math.dist(p[:2], q[:2]) > 5:
            found = _walker.way(p, q, 2600.0)
            if not found:
                notes.append(f"MISTAKE: no way from ({p[0]:.0f}, {p[1]:.0f}) to ({q[0]:.0f}, {q[1]:.0f}) in the chase")
                found = [p[:2], q[:2]]
            out += [(*c, 0) for c in found[1:]]
        out += piece[1:]
    return out


def seconds(way):
    """How long the robot needs."""
    sec = 0.0
    for p, q in zip(way, way[1:]):
        mode = q[3] if len(q) > 3 else ""
        sec += math.dist(p[:2], q[:2]) / (CROUCH if mode == "crouch" else SPRINT) + (STOP if mode == "stop" else 0.0)
    return sec


def chase():
    global _walker
    parts = chase_line()
    # nothing burning or parked right on the way
    line = [(p, q) for part in parts if part[0] == "way" for p, q in zip(part[1], part[1][1:])]
    near = {b["name"] for b in boxes if b["folder"] == "City/Vehicles" and any(
        inside((b["c"][0] - 200, b["c"][1] - 200, b["c"][0] + 200, b["c"][1] + 200), p, q, 450.0) for p, q in line)}
    if near:
        notes.append(f"{len(near)} boxes of parked cars stood on the chase's way and are left out")
        boxes[:] = [b for b in boxes if b["name"] not in near]
    _walker = Walker()
    streets = [Street(_walker, p, q) for p, q in line]
    keep = line + [(p, q) for r in plan["route"] for p, q in zip(r["points"], r["points"][1:])]
    for b in later:                              # (these streets stay open, and you can look down them, until they close)
        c = b["c"][:2]
        keep.append((c, min((p for leg in line for p in leg), key=lambda p: math.dist(p, c))))
    n = len(boxes)
    closed = close_sides([s for s in streets if s.ok], keep)
    _walker.add(boxes[n:])
    base, lamps, state = len(boxes), len(lights), rng.getstate()
    plain, best = _walker, None
    for every in (9000, 7500, 6500, 5500, 5000, 4500, 4000, 3600, 3200, 2900, 2600, 2300):
        del boxes[base:], lights[lamps:]
        rng.setstate(state)
        _walker = Walker(boxes)
        told = len(notes)
        ways = barriers(parts, float(every))
        _walker.add(boxes[base:])
        way = join(ways)
        if len(notes) > told and every < 9000:   # (something stands so that you can't get past: not this one)
            del notes[told:]
            continue
        if best is None or seconds(way) < CHASE_SECONDS + 10:        # (as much in the way as the time allows)
            best = len(way), every, way, boxes[base:], lights[lamps:]
    boxes[base:], lights[lamps:] = best[3], best[4]
    _walker = Walker()
    way, i = best[2], 1
    while i < len(way) - 1:                      # (no detour that turns back towards the monster, like the far end of the lane)
        p, q = way[i - 1], way[i + 1]
        if not any(len(w) > 3 for w in (p, way[i], q)):
            found = _walker.way(p, q, 2600.0)
            if found and seconds([p, *[(*c[:2], 0) for c in found[1:]]]) + 1.5 < seconds([p, way[i], q]):
                notes.append(f"the chase: the corner at ({way[i][0]:.0f}, {way[i][1]:.0f}) is a detour, left out")
                way[i:i + 2] = [(*c[:2], 0) for c in found[1:]]
        i += 1
    tours["Chase"] = way
    notes.append(f"the chase: {closed} side ways closed, something in the way about every {best[1] / 100:.0f} m, {seconds(best[2]):.0f} s")


def show_the_way():
    """Red flares show the chase's way: from each one you see the next and can run straight to it. (Your squad threw them while
    it ran ahead.)"""
    way = [p[:2] for p in tours["Chase"]]
    steps, corners = [way[0]], []
    for p, q in zip(way, way[1:]):
        n = int(math.dist(p, q) // 100) + 1
        steps += [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(1, n + 1)]
        corners.append(len(steps) - 1)

    def beside(i):
        """Next to the way, where nobody stumbles over it."""
        p, q = steps[i - 1], steps[min(i + 1, len(steps) - 1)]
        d = math.dist(p, q)
        ux, uy = (q[0] - p[0]) / d, (q[1] - p[1]) / d
        for side in (130.0, -130.0, 100.0, -100.0, 70.0, -70.0):
            x, y = steps[i][0] - uy * side, steps[i][1] + ux * side
            if _walker.free(x, y, 25.0) and _walker.line(steps[i], (x, y)):
                return round(x), round(y), 0.0
        return round(steps[i][0]), round(steps[i][1]), 0.0

    at = last = 0
    while at < len(steps) - 1:
        far = max((i for i in range(at + 1, min(at + FLARES_APART, len(steps))) if _walker.line(steps[at], steps[i])), default=at)
        if far < at + 3:                         # (under a wagon: the other side)
            far = next(c for c in corners if c > at + 2)
        at = far
        if any(h[0] - 100 < steps[at][0] < h[2] + 100 and h[1] - 100 < steps[at][1] < h[3] + 100 for h in huts):
            continue                             # (in the small rooms you hide, and there is only one other door)
        if at - last >= 7 and at < len(steps) - 1:
            flares.append(beside(at))
            last = at
    notes.append(f"{len(flares)} red flares show the chase's way")


def go(name, p, q):
    found = _walker.way(p, q) or _walker.way(p, q, 9000.0, 120.0)
    if not found:
        notes.append(f"MISTAKE: {name}: no way from {p} to {q}")
        found = [p, q]
    return [(*c[:2], 0) for c in found]


def other_ways():
    """The rest of the mission's way, and every street from end to end."""
    others = [("Route " + r["name"], r["points"]) for r in plan["route"] if not r["name"].startswith("5")]
    others += [("Side " + n, pts) for n, pts in plan.get("side_ways", {}).items()]
    for name, pts in others:
        way = []
        inside_ = [p for p in pts[1:-1] if not _walker.free(*p)]
        if inside_:
            notes.append(f"{name}: the map's points {inside_} are too near to a wall, left out")
        pts = [p for p in pts if p not in inside_]
        legs, last = [], None
        for p in pts:
            if any(r[0] - 60 < p[0] < r[2] + 60 and r[1] - 60 < p[1] < r[3] + 60 for r in houses_in) and p not in (pts[0], pts[-1]):
                continue                         # (a point in a building the way goes through)
            if last:
                legs.append((last, p))
            last = p
        for p, q in legs:
            p = way[-1] if way else (*p, 0)
            through = next((n for n in ways_in if crosses(n, p, q)), None)
            if through:                          # (its own way through this building, from the nearer door)
                w = ways_in[through]
                w = w if math.dist(p[:2], w[0][:2]) < math.dist(p[:2], w[-1][:2]) else w[::-1]
                way += (go(name, p, w[0]) if not way else go(name, p, w[0])[1:]) + w[1:]
                p = way[-1]
            found = go(name, p, q)
            way += found if not way else found[1:]
        tours[name] = way
    for name, s in plan["streets"].items():
        x0, y0, x1, y1 = rect(s)
        along_x = x1 - x0 > y1 - y0
        lo, hi, mid = (x0, x1, (y0 + y1) / 2) if along_x else (y0, y1, (x0 + x1) / 2)
        pts = [(v, mid) if along_x else (mid, v) for v in [lo + 200 + i * 1500.0 for i in range(int((hi - lo - 400) // 1500) + 1)] + [hi - 200]]
        pts = [p for p in pts if _walker.free(*p)]
        met, shut, walks = 0.0, 0, [[]]
        for p, q in zip(pts, pts[1:]):
            found = _walker.way(p, q, 700.0)
            if found:
                met += math.dist(p, q)
                walks[-1] += found[1:] if walks[-1] else found
            else:
                shut += 1
                walks.append([])
        for i, some in enumerate(w for w in walks if w):
            tours[f"Street {name}" + (f" {i + 1}" if i else "")] = [(*p[:2], 0) for p in some]
        notes.append(f"street {name}: {met / 100:.0f} m to walk" + (f", closed in {shut} places" if shut else ""))


def close_gaps():
    """A wall in every gap between two houses that is narrower than 2 m."""
    solid, n = [rect(f) for k in ("filler", "buildings") for f in plan.get(k, ())], 0
    solid.sort()
    for i, a in enumerate(solid):
        for b in solid[i + 1:]:
            if b[0] > a[2] + 200:
                break
            gx, gy = max(a[0], b[0]) - min(a[2], b[2]), max(a[1], b[1]) - min(a[3], b[3])
            if max(gx, gy) <= 0 or gx > 200 or gy > 200 or (gx > 0 and gy > 0 and math.hypot(gx, gy) > 200):
                continue
            x0, x1 = sorted((max(a[0], b[0]), min(a[2], b[2])))
            y0, y1 = sorted((max(a[1], b[1]), min(a[3], b[3])))
            box("Gap", x0 - 2, y0 - 2, 0, x1 + 2, y1 + 2, 290, "Brick", "City/Gaps")
            n += 1
    notes.append(f"{n} narrow gaps between houses are walled up")


def barriers_later():
    """marks.closed: the fences stand there always, the others only after you have been on floor 2 of the school."""
    how = {"avenue": ("Vehicle", 300), "street_north": ("Ruin", 900), "street_south": ("Rubble", 420)}
    for c in plan["marks"].get("closed", ()):
        name, r = c["name"], rect(c)
        if name.startswith("fence"):
            box("Closed_" + name, *r[:2], 0, *r[2:], 300, "Fence", "City/Closed")
            continue
        kind, h = how.get(name, ("Rubble", 400))
        box("Closed_" + name, *r[:2], 0, *r[2:], h, kind, "City/Closed")
        later.append(boxes.pop())


class Flood:
    """Where you can walk on the ground, in squares of `cell` cm. r: how much room you need round you (the thinnest wall and
    2 r together must be more than a square, or the flood slips through it)."""

    def __init__(self, some, r, cell=50.0):
        self.CELL = cell
        self.x0, self.y0, x1, y1 = edges()
        cell, self.nx, self.ny = self.CELL, int((x1 - self.x0) / self.CELL) + 1, int((y1 - self.y0) / self.CELL) + 1
        self.free, self.been = bytearray(b"\1") * (self.nx * self.ny), bytearray(self.nx * self.ny)
        for b in some:
            if b["z"][1] <= STEP or b["z"][0] >= TALL or b["name"].startswith("Ground"):
                continue
            (cx, cy, _), (sx, sy, _), (c, s) = b["c"], b["s"], b["cs"]
            rx, ry = abs(sx / 2 * c) + abs(sy / 2 * s) + r, abs(sx / 2 * s) + abs(sy / 2 * c) + r
            i0, i1 = max(0, math.ceil((cx - rx - self.x0) / cell)), min(self.nx - 1, int((cx + rx - self.x0) / cell))
            for j in range(max(0, math.ceil((cy - ry - self.y0) / cell)), min(self.ny - 1, int((cy + ry - self.y0) / cell)) + 1):
                if i1 < i0:
                    break
                if not b["yaw"] % 90:
                    self.free[j * self.nx + i0:j * self.nx + i1 + 1] = bytes(i1 - i0 + 1)
                    continue
                for i in range(i0, i1 + 1):
                    dx, dy = self.x0 + i * cell - cx, self.y0 + j * cell - cy
                    if abs(dx * c + dy * s) < sx / 2 + r and abs(-dx * s + dy * c) < sy / 2 + r:
                        self.free[j * self.nx + i] = 0

    def cells(self, p):
        i, j = int((p[0] - self.x0) / self.CELL), int((p[1] - self.y0) / self.CELL)
        return [(j + b) * self.nx + i + a for a in (0, 1, -1, 2) for b in (0, 1, -1, 2) if 0 <= i + a < self.nx and 0 <= j + b < self.ny]

    def go(self, p, goal=None):
        """From p everywhere. goal: the way to it, if there is one (points on the map)."""
        free, been, nx, last = self.free, self.been, self.nx, self.nx * self.ny
        todo = [n for n in self.cells(p) if free[n] and not been[n]]
        goals, come = set(self.cells(goal)) if goal else (), array.array("i", [-1]) * last if goal else None
        for n in todo:
            been[n] = 1
        while todo:
            new = []
            for n in todo:
                if n in goals:
                    way = []
                    while n >= 0:
                        way.append((round(self.x0 + n % nx * self.CELL), round(self.y0 + n // nx * self.CELL)))
                        n = come[n]
                    return way[::-1]
                i = n % nx
                for m in (n - 1 if i else -1, n + 1 if i < nx - 1 else -1, n - nx, n + nx):
                    if 0 <= m < last and free[m] and not been[m]:
                        been[m] = 1
                        new.append(m)
                        if goal:
                            come[m] = n
            todo = new
        return None

    def there(self, p):
        return any(self.been[n] for n in self.cells(p))


def reach():
    """Can you get to every building, every way and every scare from where you start? (Over the ground; through the chase too.) And
    after the school: is there really no way round the hospital?"""
    f = Flood(boxes, RADIUS + 8.0)
    f.go(START)
    if f.there(tours["Chase"][0]):
        for p in tours["Chase"]:
            if p[2] == 0:
                f.go(p)
    for way in ways_in.values():
        if f.there(way[0]) or f.there(way[-1]):
            f.go(way[0])
            f.go(way[-1])
    for name, way in tours.items():
        if not f.there(way[0]):
            notes.append(f"MISTAKE: you can't get to {name} at ({way[0][0]:.0f}, {way[0][1]:.0f})")
    for s in plan.get("scares", ()):
        if not f.there(s["at"]):
            notes.append(f"a scare inside a wall: {s['what']} {s['at']}")
    open_, walked = sum(f.free), sum(f.been)
    notes.append(f"{walked * f.CELL ** 2 / 1e8:.1f} of {open_ * f.CELL ** 2 / 1e8:.1f} hectares outside can be walked on")
    if not later:
        return
    Walker(later)                                # (makes them ready for the check)
    school, west = (*tours["School"][0][:2],), ways_in["Hospital"][-1]
    f = Flood(boxes + later, RADIUS + 8.0)
    f.go(school)
    if not f.there(ways_in["Hospital"][0]):
        notes.append("MISTAKE: after the school you can't get to the hospital's east door")
    leak = Flood(boxes + later, 12.0, 25.0).go(school, west)       # (much thinner than a person, to be sure)
    if leak:
        notes.append(f"MISTAKE: a way round the hospital: {leak[::max(1, len(leak) // 40)]}")
    else:
        notes.append("after the school no way leads round the hospital")


def way_wins():
    """No ordinary house stands on the mission's way."""
    legs = [(p, q) for r in plan["route"] for p, q in zip(r["points"], r["points"][1:])]
    for f in list(plan.get("filler", ())):
        if any(inside(rect(f), p, q, 40.0) for p, q in legs):
            plan["filler"].remove(f)
            left_out.append(f"a house stood on the mission's way and is left out: {f['min']} to {f['max']}")
    notes.extend(left_out)


def build():
    global ways_in, houses_in, _walker
    for some in (boxes, lights, signs, tours, _n, notes, later, huts, flares, openings):
        some.clear()
    rng.seed(3)
    way_wins()
    ground()
    filler()
    plots()
    edge()
    vehicles()
    close_gaps()
    barriers_later()
    houses_in = [rect(d) for d in plan["buildings"]]
    ways_in = buildings()
    chase()
    huts.extend((b["c"][0] - b["s"][0] / 2, b["c"][1] - b["s"][1] / 2, b["c"][0] + b["s"][0] / 2, b["c"][1] + b["s"][1] / 2)
                for b in boxes if b["folder"] == "City/Hiding" and b["kind"] == "Roof")
    show_the_way()
    other_ways()
    reach()
    return boxes


ways_in, houses_in, _walker = {}, [], None


# ---------------------------------------------------------------------------
# A pretend player, to find mistakes without Unreal
# ---------------------------------------------------------------------------

class Walker:
    CELL = 400.0

    def __init__(self, some=None):
        self.grid = {}
        self.add(boxes if some is None else some)

    def add(self, some):
        for b in some:
            (cx, cy, cz), (sx, sy, sz) = b["c"], b["s"]
            a = math.radians(b["yaw"])
            b["cs"] = math.cos(a), math.sin(a)
            tilt = 0.12 * max(sx, sy) if b["pitch"] or b["roll"] else 0.0
            b["z"] = cz - sz / 2 - tilt, cz + sz / 2 + tilt
            rx = abs(sx / 2 * b["cs"][0]) + abs(sy / 2 * b["cs"][1]) + 40
            ry = abs(sx / 2 * b["cs"][1]) + abs(sy / 2 * b["cs"][0]) + 40
            if b["name"].startswith("Ground"):
                continue                         # the ground is always there
            for i in range(int((cx - rx) // self.CELL), int((cx + rx) // self.CELL) + 1):
                for j in range(int((cy - ry) // self.CELL), int((cy + ry) // self.CELL) + 1):
                    self.grid.setdefault((i, j), []).append(b)

    def free(self, x, y, r=RADIUS + 8.0):
        """Nothing stands here (on the ground)."""
        return not any(b["z"][1] > STEP and b["z"][0] < TALL for b in self.near(x, y, r))

    def line(self, p, q):
        n = max(1, int(math.dist(p, q) // 20))
        return all(self.free(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n + 1))

    def way(self, p, q, room=1200.0, cell=60.0):
        """A way over the ground from p to q round what stands there: straight pieces, or None."""
        p, q = p[:2], q[:2]
        if self.line(p, q):
            return [p, q]
        x0, y0 = min(p[0], q[0]) - room, min(p[1], q[1]) - room
        x1, y1 = max(p[0], q[0]) + room, max(p[1], q[1]) + room
        goal = round((q[0] - p[0]) / cell), round((q[1] - p[1]) / cell)
        at = lambda c: (p[0] + c[0] * cell, p[1] + c[1] * cell)
        known, best, come, heap = {(0, 0): True}, {(0, 0): 0.0}, {}, [(0.0, (0, 0))]
        while heap:
            _, c = heapq.heappop(heap)
            if max(abs(c[0] - goal[0]), abs(c[1] - goal[1])) <= 1 and self.line(at(c), q):
                cells = [c]
                while c in come:
                    c = come[c]
                    cells.append(c)
                pts = [p] + [at(c) for c in cells[::-1][1:]] + [q]
                out, i = [p], 0
                while i < len(pts) - 1:              # as straight as it goes
                    j = len(pts) - 1
                    while j > i + 1 and not self.line(pts[i], pts[j]):
                        j -= 1
                    out.append(pts[j])
                    i = j
                return out
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    d = (c[0] + dx, c[1] + dy)
                    if d == c or not (x0 <= at(d)[0] <= x1 and y0 <= at(d)[1] <= y1):
                        continue
                    if d not in known:
                        known[d] = self.free(*at(d))
                    cost = best[c] + math.hypot(dx, dy)
                    if known[d] and cost < best.get(d, 1e9) and self.line(at(c), at(d)):
                        best[d], come[d] = cost, c
                        heapq.heappush(heap, (cost + math.dist(d, goal), d))
        return None

    def near(self, x, y, r):
        for b in self.grid.get((int(x // self.CELL), int(y // self.CELL)), ()):
            c, s = b["cs"]
            dx, dy = x - b["c"][0], y - b["c"][1]
            u, v = abs(dx * c + dy * s) - b["s"][0] / 2, abs(-dx * s + dy * c) - b["s"][1] / 2
            if max(u, 0.0) ** 2 + max(v, 0.0) ** 2 < r * r:
                yield b

    def walk(self, name, way):
        """Seconds it takes, and what went wrong."""
        x, y, z = way[0][:3]
        sec, far, wrong = 0.0, 0.0, []
        for p in way[1:]:
            mode = p[3] if len(p) > 3 else ""
            d = math.hypot(p[0] - x, p[1] - y)
            n = max(1, int(d // 8))
            tall = CROUCHED if mode == "crouch" else TALL
            sx, sy = x, y
            for i in range(1, n + 1):
                x, y = sx + (p[0] - sx) * i / n, sy + (p[1] - sy) * i / n
                close = list(self.near(x, y, RADIUS))
                feet = max([0.0] + [b["z"][1] for b in close if b["z"][1] <= z + STEP])
                if feet < z - 60:
                    wrong.append(f"{name}: falls from {z:.0f} to {feet:.0f} at ({x:.0f}, {y:.0f})")
                z = feet
                hit = next((b for b in close if b["z"][1] > z + STEP and b["z"][0] < z + tall), None)
                if hit:
                    wrong.append(f"{name}: {hit['name']} in the way at ({x:.0f}, {y:.0f}, {z:.0f}) going to {p}")
                    break
            x, y = p[0], p[1]
            if abs(z - p[2]) > 25 and not wrong:
                wrong.append(f"{name}: at height {z:.0f} instead of {p[2]:.0f} at ({x:.0f}, {y:.0f})")
            z = p[2]
            far += d
            sec += d / (CROUCH if mode == "crouch" else SPRINT) + (STOP if mode == "stop" else 0.0)
        return sec, far, wrong


def main():
    build()
    w = _walker
    bad = [n for n in notes if n.startswith("MISTAKE")]
    for name, way in tours.items():
        sec, far, wrong = w.walk(name, way)
        bad += wrong
        print(f"{name[:40]:40} {far / 100:6.0f} m {sec:5.0f} s  {len(way):3} points  {'ok' if not wrong else str(len(wrong)) + ' problems'}")
    x0, y0, x1, y1 = edges()
    print(f"city {(x1 - x0) / 100:.0f} x {(y1 - y0) / 100:.0f} m, {len(boxes)} boxes, {len(lights)} lights, {len(bad)} problems")
    for t in [n for n in notes if not n.startswith("MISTAKE")] + bad[:40]:
        print("  ", t)
    return len(bad)


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
