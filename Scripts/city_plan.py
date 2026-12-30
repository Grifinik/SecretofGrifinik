"""Mission 3's city as plain numbers: every gray box, every light and the robot's ways through it. No Unreal in here.

build_city.py places the boxes in L_City, test_city.py walks the ways with the real player. Positions of streets, blocks and
buildings come from Docs/Mission3/city.json (the map Alex approved); what is inside the buildings and what stands in the way
during the chase is decided here. Everything in cm, +X right and +Y down on the map, the ground is z = 0.

Check it without Unreal (about ten seconds: a pretend player walks every way and says where they would get stuck):
    python Scripts/city_plan.py
"""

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
START = (250.0, -2050.0, 90.0)   # where you begin, on the landing lot, and where you look
STOP = 15.0                      # seconds you hold your breath behind a door in the chase

boxes, lights, signs, tours = [], [], [], {}
plan = json.load(open(DATA, encoding="utf-8"))
rng = random.Random(3)
_n = {}


def box(name, x0, y0, z0, x1, y1, z1, kind="Wall", folder="City", yaw=0.0, pitch=0.0, roll=0.0):
    """A box from corner to corner (turned round its middle)."""
    x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
    if min(x1 - x0, y1 - y0, z1 - z0) < 0.5:
        return
    _n[name] = _n.get(name, 0) + 1
    boxes.append({"name": f"{name}_{_n[name]}", "c": ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
                  "s": (x1 - x0, y1 - y0, z1 - z0), "kind": kind, "folder": folder, "yaw": yaw, "pitch": pitch, "roll": roll})


def thing(name, x, y, z, sx, sy, sz, yaw=0.0, kind="Thing", folder="City/Things", pitch=0.0, roll=0.0):
    box(name, x - sx / 2, y - sy / 2, z, x + sx / 2, y + sy / 2, z + sz, kind, folder, yaw, pitch, roll)


def light(x, y, z, radius=1100.0):
    lights.append((x, y, z, radius))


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

def rect(d):
    return (*d["min"], *d["max"])


def building(name):
    return next(d for d in plan["buildings"] if d["name"] == name)


def shop():
    b, r, h = "Shop", rect(building("Shop")), 380.0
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
    signs.append(("SHOP", 2667, y0 - 5, 330, -90))
    tours["Shop"] = [(2667, -167, 0), (2667, 1000, 0), (2667, 1790, 0), (3200, 1790, 0), (3200, 2250, 0), (3200, 1790, 0),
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
    b, r, h = "Apartments", rect(building("Apartments")), 320.0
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
    signs.append(("APARTMENTS", x0 - 5, -7083, 300, 180))
    signs.append(("APARTMENTS", 6690, y0 - 5, 300, -90))


def tower():
    b, r, h = "Tower", rect(building("Tower")), 340.0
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
    signs.append(("TOWER", 15200, y0 - 5, 300, -90))


def market():
    b, r, h = "Market", rect(building("Market")), 700.0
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
    signs.extend([("MARKET", x0 - 5, -15583, 520, 180), ("MARKET", x1 + 5, -15583, 520, 0)])
    tours[b] = [(27700, -14550, 0), (27700, -13800, 0), (28300, -13800, 0), (27700, -13800, 0)]


def school():
    b, h = "School", 380.0
    main, gym, canteen = (rect(w) for w in building(b)["wings"])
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
        wall(b, "y", aw, n1, s1, z, hh, holes=[door((p + q) / 2) for p, q in row1])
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
    signs.extend([("SCHOOL", gx0 - 5, -2917, 330, 180), ("SCHOOL", x0 - 5, 0, 330, 180)])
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
    signs.append(("INSTITUTE", 17104, y1 + 5, 330, 90))


def hospital():
    b, r, h = "Hospital", rect(building("Hospital")), 360.0
    x0, y0, x1, y1 = r
    cn, cs = 2842.0, 3128.0
    st = Stairs(b, 30700.0, cs + INT / 2 + 320.0, -1, h)
    n_x = [x0 + EXT, 29200.0, 30480.0, 32020.0, 33300.0, x1 - EXT]       # north: 2 rooms, the hall, 2 rooms
    s_x = [(x0 + EXT, 29308.0), (29308.0, 30692.0), (31658.0, 33008.0), (33008.0, x1 - EXT)]
    nm, sm = [(p + q) / 2 for p, q in zip(n_x, n_x[1:])], [(p + q) / 2 for p, q in s_x]
    way = [(31250, 900, 0), (31250, 1700, 0)]
    for k in range(3):
        z, hh = k * h, h - 30
        shell(b, r, z, h, north=[(31250, 260, 0, 260)] if k == 0 else ())
        slab(b, r, z + h, [st.hole] if k < 2 else (), kind="Floor" if k < 2 else "Roof")
        if k == 2:
            break                                # the last floor is closed
        some = (0, 3), (1, 3)                    # upstairs only four rooms are open
        no, so = (range(5), range(4)) if k == 0 else some
        wall(b, "x", cn, x0 + EXT, x1 - EXT, z, hh,
             holes=[door(nm[i]) for i in no if i != 2] + ([(31250, 900, 0, 280)] if k == 0 else []))
        wall(b, "x", cs, x0 + EXT, x1 - EXT, z, hh, holes=[door(sm[i]) for i in so] + [door(30780, 140)])
        for x in n_x[1:-1]:
            wall(b, "y", x, y0 + EXT, cn, z, hh)
        for x in (29308.0, 30692.0, 31658.0, 33008.0):
            wall(b, "y", x, cs, y1 - EXT, z, hh)
        wall(b, "x", cs + INT / 2 + 328, 30692, 31658, z, hh)
        for i in no:
            light(nm[i], 2050, z + 300)
        for i in so:
            light(sm[i], 3900, z + 300)
            thing("Hospital_Bed", sm[i], 4300, z, 200, 90, 80)
        for x in (28600, 30000, 31250, 32600, 34000):
            light(x, 2985, z + 300, 900)
        light(31200, 3220, z + 300, 700)
        st.flight(k, blocked=k == 1)
        if k == 0:
            way += [(31250, 2985, z)]
        for i in no:
            if i != 2:
                way += [(nm[i], 2985, z), (nm[i], 2050, z), (nm[i], 2985, z)]
        for i in reversed(so):
            way += [(sm[i], 2985, z), (sm[i], 3800, z), (sm[i], 2985, z)]
        p = st.points(0)
        if k == 0:
            way += [(30780, 2985, 0), (30780, p[3][1], 0)] + p + [(30780, 2985, h)]
        else:
            way += [(30780, 2985, h)] + p[::-1] + [(30780, p[3][1], 0), (30780, 2985, 0)]
    tours[b] = way
    signs.append(("HOSPITAL", 31250, y0 - 5, 330, -90))


def cinema():
    b, r, h = "Cinema", rect(building("Cinema")), 650.0
    x0, y0, x1, y1 = r
    shell(b, r, 0, h, west=[door(-3583, 240, 260)], east=[door(-2917, 160)], glass=False)
    wall(b, "y", 32392, y0 + EXT, y1 - EXT, 0, h, holes=[door(-3583, 160), door(-1900, 160)])
    slab(b, r, h + 30, kind="Roof")
    for i in range(8):
        box("Cinema_Seats", 32800 + i * 150, -4450, 0, 32850 + i * 150, -1900, 100, "Thing", "City/Cinema")
    box("Cinema_Screen", 34590, -4700, 150, 34610, -3200, 560, "Mark", "City/Cinema")
    thing("Cinema_Counter", 32000, -2200, 0, 90, 700, 105)
    light(32000, -3400, 500, 1500)
    for x, y in ((32700, -4400), (32700, -2000), (34000, -4400), (34000, -2000)):
        light(x, y, 500, 1500)
    signs.append(("CINEMA", x0 - 5, -3583, 400, 180))
    tours[b] = [(32000, -3583, 0), (32250, -1900, 0), (32600, -1900, 0), (32600, -1600, 0), (34250, -1600, 0), (34350, -2917, 0)]


def police():
    b, r, h = "Police", rect(building("Police")), 340.0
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
    signs.append(("POLICE", 13950, y0 - 5, 300, -90))


def church():
    b, r = "Church", rect(building("Church"))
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
    signs.extend([("CHURCH", x0 - 5, 11300, 420, 180), ("CHURCH", 28400, y0 - 5, 350, -90)])


# ---------------------------------------------------------------------------
# The city around them
# ---------------------------------------------------------------------------

EDGE = (-4500.0, -18300.0, 42500.0, 12700.0)     # you can walk up to here


def ground():
    x0, y0, x1, y1 = EDGE
    box("Ground", x0 - 3000, y0 - 3000, -20, x1 + 3000, y1 + 3000, 0, "Ground", "City/Ground")
    for name, s in plan["streets"].items():
        box("Street_" + name, *s["min"], 0, *s["max"], 1.5, "Street", "City/Ground")
    for name, s in plan["open_places"].items():
        box("Place_" + name, *s["min"], 0, *s["max"], 2.5, "Street", "City/Ground")


def blocks():
    for i, r in enumerate(plan["ruins"]):
        x0, y0, x1, y1 = rect(r)
        along_x = x1 - x0 > y1 - y0
        lo, hi = (x0, x1) if along_x else (y0, y1)
        n = max(2, round((hi - lo) / 1300))
        cuts = [lo] + sorted(lo + (hi - lo) * (j + rng.uniform(-0.2, 0.2)) / n for j in range(1, n)) + [hi]
        for a, c in zip(cuts, cuts[1:]):
            h = rng.uniform(900, 2000)
            q = (a, y0, c, y1) if along_x else (x0, a, x1, c)
            box(f"Ruin{i}", q[0], q[1], 0, q[2], q[3], h, "Ruin", "City/Ruins")
            if rng.random() < 0.7:               # a broken piece of the floor above
                w = rng.uniform(0.3, 0.7)
                box(f"Ruin{i}", q[0], q[1], h, q[0] + (q[2] - q[0]) * w, q[1] + (q[3] - q[1]) * w, h + rng.uniform(150, 420),
                    "Ruin", "City/Ruins")


def rubble(name, x0, y0, x1, y1, low=280.0, high=520.0):
    """A heap you can't get over: a solid core and big stones on it."""
    box(name, x0, y0, 0, x1, y1, low, "Rubble", "City/Rubble")
    n = max(2, int((x1 - x0) * (y1 - y0) / 180000))
    for _ in range(min(n, 14)):
        s = rng.uniform(150, 320)
        thing(name + "_Stone", rng.uniform(x0 + s / 2, max(x0 + s / 2 + 1, x1 - s / 2)), rng.uniform(y0 + s / 2, max(y0 + s / 2 + 1, y1 - s / 2)),
              low - 80, s, s * rng.uniform(0.6, 1.0), rng.uniform(120, high - low + 80), rng.uniform(0, 90), "Rubble", "City/Rubble",
              rng.uniform(-14, 14), rng.uniform(-14, 14))


def edge():
    """All round the city: broken blocks shoulder to shoulder, a heap of rubble at the end of every street."""
    x0, y0, x1, y1 = EDGE
    for axis, at, sign, lo, hi in (("x", y0, -1, x0 - 900, x1 + 900), ("x", y1, 1, x0 - 900, x1 + 900),
                                   ("y", x0, -1, y0, y1), ("y", x1, 1, y0, y1)):
        a = lo
        while a < hi:
            c = min(hi, a + rng.uniform(900, 2200))
            c = hi if hi - c < 500 else c
            h, d = rng.uniform(500, 1700), rng.uniform(600, 900)
            q = (a, at, c, at + sign * d) if axis == "x" else (at, a, at + sign * d, c)
            box("Edge", q[0], q[1], 0, q[2], q[3], h, "Ruin", "City/Edge")
            a = c


def vehicle(kind, x, y, yaw):
    if kind == "Truck":
        thing("Truck", x, y, 0, 780, 250, 130, yaw, "Vehicle", "City/Vehicles")
        thing("Truck_Top", x, y, 130, 700, 245, 170, yaw, "Vehicle", "City/Vehicles")
    elif kind == "Bus":
        thing("Bus", x, y, 0, 1150, 255, 300, yaw, "Vehicle", "City/Vehicles")
    else:
        thing("Car", x, y, 0, 430, 180, 80, yaw, "Fire", "City/Vehicles")
        thing("Car_Top", x, y, 80, 220, 160, 60, yaw, "Fire", "City/Vehicles")


def vehicles():
    m = plan["marks"]
    for kind, key in (("Truck", "trucks"), ("Bus", "bus"), ("Car", "burning_cars")):
        for v in m[key]:
            vehicle(kind, *v["at"], v["yaw"])
    thing("Helicopter", m["heli_start"][0], m["heli_start"][1] - 700, 0, 1100, 260, 300, 0, "Vehicle", "City/Vehicles")
    c = m["collapsed_block_on_main_street"]
    rubble("Collapsed", c["min"][0], -1000, c["max"][0], 1000, 350, 700)


def wagon(name, x0, y0, x1, y1, under=False):
    box(name, x0, y0, CRAWL if under else 0, x1, y1, 420, "Vehicle", "City/Chase")


def hut(name, x0, y0, x1, y1, axis):
    """A small room you have to go through: a door on both ends (here you hold your breath)."""
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    b = name
    wall(b, "x", y0 + 8, x0, x1, 0, 270, holes=[door(mx)] if axis == "y" else ())
    wall(b, "x", y1 - 8, x0, x1, 0, 270, holes=[door(mx)] if axis == "y" else ())
    wall(b, "y", x0 + 8, y0, y1, 0, 270, holes=[door(my)] if axis == "x" else ())
    wall(b, "y", x1 - 8, y0, y1, 0, 270, holes=[door(my)] if axis == "x" else ())
    box(name + "_Roof", x0, y0, 270, x1, y1, 290, "Roof", "City/" + b)
    light(mx, my, 230, 600)


def fence(x0, y0, x1, y1):
    t = 6.0
    box("Fence", x0 - (t if x0 == x1 else 0), y0 - (t if y0 == y1 else 0), 0, x1 + (t if x0 == x1 else 0), y1 + (t if y0 == y1 else 0),
        330, "Fence", "City/Chase")


def chase():
    """What stands in your way between the north street and the school, and the way through it."""
    n, s = -17250.0, -14167.0                    # the rail yard
    fence(7500, n, 23083, n)
    fence(7500, n, 7500, s)
    fence(7500, s, 8667, s)
    fence(9500, s, 23083, s)
    wagon("Wagon", 10550, -16800, 10850, -15500)
    wagon("Wagon", 10550, -15480, 10850, s)
    wagon("Wagon", 12850, n, 13150, -15950)
    wagon("Wagon", 12850, -15930, 13150, -14600)
    for x in (14700, 15300, 15900):              # three tracks: crawl under the wagons
        wagon("Wagon_Under", x - 150, -16400, x + 150, -15100, under=True)
        wagon("Wagon", x - 150, n, x + 150, -16400)
        wagon("Wagon", x - 150, -15100, x + 150, s)
    hut("SignalBox", 17500, -17000, 18300, -16500, "x")
    wagon("Wagon", 17750, n, 18050, -17000)
    wagon("Wagon", 17750, -16500, 18050, s)
    wagon("Wagon", 20450, n, 20750, -15950)
    wagon("Wagon", 20450, -15930, 20750, -14600)
    way = [(10417, -10000, 0), (9083, -10000, 0), (9083, -15583, 0), (10200, -17025, 0), (11100, -17025, 0), (12600, -14385, 0),
           (13400, -14385, 0), (14400, -15750, 0), (16200, -15750, 0, "crouch"), (17300, -16750, 0), (17900, -16750, 0, "stop"),
           (18500, -16750, 0), (20200, -14385, 0), (21000, -14385, 0), (22300, -15583, 0), (23700, -15583, 0),
           # the market: round the rows of stalls
           (24250, -13900, 0), (24500, -13900, 0), (25800, -17350, 0), (26200, -17350, 0), (27150, -14550, 0), (27700, -14550, 0),
           (28300, -15583, 0), (29000, -15583, 0)]
    # behind the market: along two fences, then under a bus
    fence(28750, -13250, 28750, -11000)
    fence(22917, -11000, 28750, -11000)
    fence(28750, -14300, 30350, -14300)
    fence(29250, -12900, 30833, -12900)
    rubble("Heap_Alley", 30833, -15083, 31400, -14583)
    wagon("Bus_Under", 29400, -11750, 30100, -11450, under=True)
    wagon("Bus_Side", 28756, -11750, 29400, -11450)
    wagon("Bus_Side", 30100, -11750, 30833, -11450)
    way += [(30590, -14600, 0), (30590, -14000, 0), (29000, -13200, 0), (29000, -12600, 0), (29750, -12000, 0), (29750, -11200, 0, "crouch")]
    # the north street: two buses across it; the way on to the east is closed
    rubble("Heap_North", 31000, -11000, 32200, -9083)
    wagon("Bus_Across", 28780, -10994, 29030, -9500)
    wagon("Bus_Across", 27980, -10600, 28230, -9083)
    way += [(29350, -9290, 0), (28500, -9290, 0), (28500, -10800, 0), (27700, -10800, 0), (27200, -9400, 0)]
    # down the third cross street: through a shed, under a truck
    hut("Shed", 26900, -7900, 27500, -7300, "y")
    rubble("Heap_Shed", 26417, -7750, 26900, -7450)
    rubble("Heap_Shed", 27500, -7750, 27917, -7450)
    wagon("Truck_Under", 26900, -6450, 27500, -6150, under=True)
    rubble("Heap_Truck", 26417, -6500, 26900, -6100)
    rubble("Heap_Truck", 27500, -6500, 27917, -6100)
    rubble("Heap_South", 26417, -4500, 27917, -4000)
    way += [(27200, -8100, 0), (27200, -7600, 0, "stop"), (27200, -6700, 0), (27200, -5900, 0, "crouch"), (27400, -5250, 0)]
    # between the blocks to the cinema; the ways round the cinema are closed
    wagon("Truck_Across", 29280, -5750, 29530, -4950)
    wagon("Truck_Across", 30180, -5300, 30430, -4500)
    rubble("Heap_Cinema", 31700, -5750, 32500, -5000)
    rubble("Heap_Lane", 31000, -2700, 31583, -2300)
    way += [(29100, -4725, 0), (29750, -4725, 0), (30000, -5520, 0), (30650, -5520, 0), (31290, -4900, 0), (31290, -3583, 0),
            (32000, -3583, 0), (32600, -3583, 0), (32600, -4700, 0), (34250, -4700, 0), (34350, -2917, 0), (36833, -2917, 0)]
    tours["Chase"] = way


def story_way():
    """The rest of the mission's way (outside; the buildings have their own)."""
    tours["Way"] = [(250, -1917, 0), (833, -167, 0), (2667, -167, 0), (4167, -167, 0), (4167, -7083, 0), (4700, -7083, 0)]
    tours["Way2"] = [(6690, -9300, 0), (6690, -10000, 0), (11167, -10000, 0)]
    tours["Way3"] = [(36300, 0, 0), (35000, -300, 0), (28000, -300, 0), (26400, 450, 0), (23700, 450, 0), (22900, 0, 0), (21000, 0, 0), (18750, -833, 0), (17104, -3700, 0)]
    # and once round the outer streets, so every street has been walked
    tours["Streets"] = [(4167, -10000, 0), (4167, 8750, 0), (12750, 8750, 0), (12750, -6000, 0), (13050, -6600, 0), (13050, -7600, 0), (12300, -8000, 0), (12300, -10000, 0),
                        (19800, -10000, 0)]
    tours["Streets2"] = [(12750, 8750, 0), (19700, 8750, 0), (19700, 9150, 0), (23400, 9150, 0), (23400, 8750, 0), (27167, 8750, 0),
                         (27167, 1200, 0), (27167, 8750, 0), (35417, 8750, 0), (35417, -10000, 0), (32700, -10000, 0),
                         (35417, -10000, 0), (37500, -10000, 0)]


def build():
    for some in (boxes, lights, signs, tours, _n):
        some.clear()
    rng.seed(3)
    ground()
    blocks()
    edge()
    vehicles()
    for f in (shop, apartments, tower, market, school, institute, hospital, cinema, police, church):
        f()
    chase()
    story_way()
    return boxes


# ---------------------------------------------------------------------------
# A pretend player, to find mistakes without Unreal
# ---------------------------------------------------------------------------

class Walker:
    CELL = 400.0

    def __init__(self):
        self.grid = {}
        for b in boxes:
            (cx, cy, cz), (sx, sy, sz) = b["c"], b["s"]
            a = math.radians(b["yaw"])
            b["cs"] = math.cos(a), math.sin(a)
            tilt = 0.12 * max(sx, sy) if b["pitch"] or b["roll"] else 0.0
            b["z"] = cz - sz / 2 - tilt, cz + sz / 2 + tilt
            rx = abs(sx / 2 * b["cs"][0]) + abs(sy / 2 * b["cs"][1]) + 40
            ry = abs(sx / 2 * b["cs"][1]) + abs(sy / 2 * b["cs"][0]) + 40
            if sx > 30000 and sy > 30000:
                continue                         # the ground is always there
            for i in range(int((cx - rx) // self.CELL), int((cx + rx) // self.CELL) + 1):
                for j in range(int((cy - ry) // self.CELL), int((cy + ry) // self.CELL) + 1):
                    self.grid.setdefault((i, j), []).append(b)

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
    w = Walker()
    bad = []
    for name, way in tours.items():
        sec, far, wrong = w.walk(name, way)
        bad += wrong
        print(f"{name:11} {far / 100:6.0f} m {sec:5.0f} s  {len(way):3} points  {'ok' if not wrong else str(len(wrong)) + ' problems'}")
    print(f"{len(boxes)} boxes, {len(lights)} lights, {len(bad)} problems")
    for t in bad[:40]:
        print("  ", t)
    return len(bad)


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
