"""The look of Mission 3's city as plain numbers: which piece of a house front, which roof, lamp, car or bush stands where.

No Unreal in here (and no numpy), so it can be looked at in Blender too. city_plan.py says where streets, houses and obstacles are;
the gray boxes stay as what you bump into, this lays the art over them. build_city.py puts it into L_City (city_art.py).
Everything random comes from an own random.Random: the plan's numbers must not move.

    D = make(city_plan)        after city_plan.build()
    D["items"]   {(mesh, wall surface, group): [[x, y, z, yaw, pitch, roll, sx, sy, sz, wall r, g, b, glass, paint r, g, b], ...]}
    D["boxes"]   {name of a gray box: (surface, (r, g, b))}        what the gray box itself looks like from now on
    D["hide"]    names of gray boxes that only stay as collision (their look is a mesh)
    D["drop"]    names of gray boxes that are not built at all (only things on roofs)
    D["solid"]   new boxes you can stand on: the pavements
    D["roofs"], D["kerbs"] ...  what the cloud makes single meshes from (ArtSource/City/tools)
"""

import math
import random

import street_fight

FLOOR, BAY, FRONT = 320.0, 360.0, 18.0
PAVE, PAVE_H, KERB = 175.0, 11.0, 14.0
OUT = {"n": (0, -1, 180.0), "s": (0, 1, 0.0), "w": (-1, 0, 90.0), "e": (1, 0, -90.0)}       # a front looks to +Y; yaw turns it round
WHITE = (1.0, 1.0, 1.0)
SPILLED = {"Suitcase": (29, 22, 130, 68), "Tyres": (10, 12, 168, 92)}         # (middle and size of a thing with what lies beside it, cm)
PLASTERS = [(.84, .70, .46), (.92, .84, .68), (.78, .55, .46), (.66, .72, .60), (.66, .70, .74), (.88, .86, .82), (.74, .47, .36), (.90, .76, .60),
            (.60, .60, .58)]
PANELS = [(1, 1, 1), (1.12, 1.08, 1.0), (.86, .90, .96), (1.1, .98, .84), (.90, .96, .88), (.82, .82, .84)]
BRICKS = [(1, 1, 1), (.84, .80, .80), (1.14, 1.06, .96), (.95, .82, .74), (1.35, 1.38, 1.15)]
SHEETS = [(.56, .68, .62), (.60, .68, .76), (.86, .84, .78), (.72, .58, .48), (.66, .68, .66)]
PAINTS = [(.95, .95, .92), (.95, .95, .92), (.52, .42, .34), (.46, .56, .46), (.48, .56, .64), (.80, .76, .66)]
OFFICE_PAINTS = [(.34, .46, .52), (.60, .34, .26), (.42, .50, .38), (.72, .66, .50), (.36, .38, .42)]
GLASS = [0] * 30 + [1] * 13 + [2] * 14 + [3] * 19 + [4] * 8 + [5] * 5 + [6] * 6 + [7] * 5
TILE = {"P": "CityPanel", "T": "CityPlaster", "B": "CityBrick", "O": "CityPanel", "W": "CitySheet"}


class Near:
    """Which solid things (x0, y0, x1, y1, height) are at a point."""

    def __init__(self, some, cell=1500.0):
        self.c, self.g = cell, {}
        for r in some:
            for i in range(int(r[0] // cell), int(r[2] // cell) + 1):
                for j in range(int(r[1] // cell), int(r[3] // cell) + 1):
                    self.g.setdefault((i, j), []).append(r)

    def at(self, x, y):
        return [r for r in self.g.get((int(x // self.c), int(y // self.c)), ()) if r[0] < x < r[2] and r[1] < y < r[3]]

    def free(self, x, y, dx, dy, far=700.0, step=50.0, z=0.0, own=None):
        """How far from here in this direction until something higher than z stands there."""
        a = 20.0
        while a < far:
            if any(r[4] > z and r is not own for r in self.at(x + dx * a, y + dy * a)):
                return a
            a += step
        return far


class Dress:
    def __init__(self, plan):
        self.C, self.items, self.boxes, self.hide, self.drop, self.solid = plan, {}, {}, set(), set(), []
        self.roofs, self.kerbs, self.lines, self.wires = [], [], [], []
        self.r = random.Random(11)
        p = plan.plan
        self.streets = {n: tuple(map(float, (*s["min"], *s["max"]))) for n, s in p["streets"].items()}
        self.places = {n: tuple(map(float, (*s["min"], *s["max"]))) for n, s in p["open_places"].items()}
        self.enter = {b["name"]: tuple(map(float, plan.rect(b))) for b in p["buildings"]}
        self.by = {b["name"]: b for b in plan.boxes}

    def put(self, mesh, x, y, z, yaw=0.0, s=(1, 1, 1), wall="", tint=WHITE, glass=0, paint=WHITE, pitch=0.0, roll=0.0, group="Fronts"):
        if mesh == "Band":
            roll += 180.0       # SM_City_Band looks down (2 Jan 2027): without this nobody sees the lawns, the lines in the paving and the rugs
        self.items.setdefault((mesh, wall, group), []).append(
            [round(v, 3) for v in (x, y, z, yaw, pitch, roll, *s, *tint, glass, *paint)])

    # ------------------------------------------------------------------------------------------------ houses
    def solids(self):
        out = []
        for b in self.C.boxes:
            part = b["folder"].split("/")[-1]
            if part in ("Houses", "Ruins", "Edge") and b["c"][2] - b["s"][2] / 2 < 1 and abs(b["yaw"]) < 0.1:
                x, y, _ = b["c"]
                w, d, h = b["s"]
                out.append((x - w / 2, y - d / 2, x + w / 2, y + d / 2, h, b["name"]))
        for n, r in self.enter.items():
            out.append((*r, 1200.0, n))
        return out

    def on_street(self, x, y):
        for n, s in self.streets.items():
            if s[0] < x < s[2] and s[1] < y < s[3]:
                return n
        for n, s in self.places.items():
            if s[0] < x < s[2] and s[1] < y < s[3]:
                return n
        return None

    def faces(self, rc):
        """(side, length, outward dx, dy, yaw, point(t) at t cm along the face)"""
        x0, y0, x1, y1 = rc[:4]
        for k, (dx, dy, yaw) in OUT.items():
            if dx == 0:
                at = (lambda t, y=(y0 if k == "n" else y1), a=(x1 if k == "n" else x0), s=(-1 if k == "n" else 1): (a + s * t, y))
                yield k, x1 - x0, dx, dy, yaw, at
            else:
                at = (lambda t, x=(x0 if k == "w" else x1), a=(y0 if k == "w" else y1), s=(1 if k == "w" else -1): (x, a + s * t))
                yield k, y1 - y0, dx, dy, yaw, at

    def style(self, i, f):
        r, s, n = self.r, f.get("style", "flats"), f.get("floors", 3)
        if s == "flats":
            return "T" if n <= 4 and r.random() < 0.8 or n == 5 and r.random() < 0.45 else "P"
        return {"brick": "B", "office": "O", "warehouse": "W"}.get(s, "P")

    def columns(self, st, n, front, main):
        """What each bay of a front is: (on the ground, above)."""
        r, out = self.r, []
        if st == "P":
            step, off = r.choice((4, 5)), r.randrange(4)
            kinds = r.choice((("P_Win", "P_Balc"), ("P_Win2", "P_Log"), ("P_Win", "P_Win2"), ("P_Win", "P_Balc", "P_Small")))
            for i in range(n):
                if front and (i + off) % step == 0:
                    out.append(("P_Ent", "P_Stair"))
                elif front or r.random() < 0.45:
                    out.append(("P_Gnd", kinds[i % len(kinds)]))
                else:
                    out.append(("P_Blank", "P_Small" if r.random() < 0.3 else "P_Blank"))
        elif st == "T":
            a, b = r.choice((("T_Win", "T_Balc"), ("T_Win2", "T_Win"), ("T_Win", "T_Win"), ("T_Win2", "T_Balc")))
            door = r.randrange(n)
            for i in range(n):
                g = "T_Door" if i == door and front else ("T_Shop", "T_Shut")[r.random() < 0.4] if front and r.random() < (0.85 if main else 0.35) \
                    else "T_Gnd" if front or r.random() < 0.5 else "T_Blank"
                out.append((g, (b if i % 3 == 1 else a) if front or r.random() < 0.6 else "T_Blank"))
        elif st == "B":
            a, b = r.choice((("B_Win", "B_Win2"), ("B_Win", "B_Win"), ("B_Win2", "B_Win2"), ("B_Win", "B_Esc")))
            door = r.randrange(n)
            for i in range(n):
                g = "B_Door" if i == door and front else "B_Shop" if front and r.random() < (0.8 if main else 0.25) \
                    else "B_Board" if r.random() < 0.25 else "B_Gnd" if front or r.random() < 0.5 else "B_Blank"
                out.append((g, (b if i % 4 == 2 else a) if front or r.random() < 0.55 else "B_Blank"))
        elif st == "O":
            door = n // 2
            for i in range(n):
                out.append(("O_Door" if i == door and front else "O_Gnd", "O_Win" if front or r.random() < 0.75 else "O_Blank"))
        else:
            gate = r.randrange(n)
            for i in range(n):
                g = "W_Gate" if front and (i == gate or r.random() < 0.18) else "W_Door" if i == gate + 1 and front else "W_Win" if r.random() < 0.6 else "W_Blank"
                out.append((g, "W_Win" if r.random() < 0.15 else "W_Up"))
        return out

    def houses(self):
        solids = self.solids()
        self.near = near = Near(solids)
        fill = self.C.plan["filler"]
        for rc in solids:
            name = rc[5]
            if not name.startswith("House"):
                continue
            i = int(name[5:].split("_")[0])
            f = fill[i]
            if f.get("style") == "ruin":
                continue
            self.house(name, rc, f, self.style(i, f), near, i)
        self.ruins(near)

    def house(self, name, rc, f, st, near, i):
        r = self.r
        n = int(round(rc[4] / FLOOR))
        tint = r.choice({"P": PANELS, "T": PLASTERS, "B": BRICKS, "O": PANELS, "W": SHEETS}[st])
        k = r.uniform(.86, 1.08)
        tint = tuple(round(c * k, 3) for c in tint)
        paint = r.choice(OFFICE_PAINTS if st == "O" else PAINTS)
        wall = TILE[st]
        for q in (f"House{i}_1", f"House{i}_Hut_1"):
            if q in self.by:
                self.boxes[q] = (wall, tint)
        hut = f"House{i}_Hut_1" in self.by
        slope = st in "TB" and not hut and n <= 6 and min(rc[2] - rc[0], rc[3] - rc[1]) > 700
        seen = {}
        for side, length, dx, dy, yaw, at in self.faces(rc):
            m = max(1, int(round(length / BAY)))
            w = length / m
            mx, my = at(length / 2)
            way = next((s for s in (self.on_street(mx + dx * a, my + dy * a) for a in (60, 260, 520)) if s), None)
            front = way is not None
            cols = self.columns(st, m, front, way in ("main_street", "avenue", "square"))
            any_ = False
            for j, (g, up) in enumerate(cols):
                x, y = at((j + .5) * w)
                high = [near.free(x, y, dx, dy, 260.0, 40.0, z * FLOOR + 200, rc) for z in range(n)]
                for z in range(n):
                    if high[z] < 240:            # (hardly anybody looks into such a gap: there the box itself has the wall's look)
                        continue
                    any_ = True
                    piece = g if z == 0 else up
                    if st == "P" and piece == "P_Stair" and z == n - 1 and False:
                        piece = "P_Blank"
                    self.put(piece, x, y, z * FLOOR, yaw, (w / BAY, 1, 1), wall, tint, r.choice(GLASS), paint)
                    if z == 0 and piece in ("T_Shop", "B_Shop", "T_Shut"):
                        self.sign(x, y, yaw, dx, dy, w, paint)
                if st in "TB" and high[n - 1] >= 240:
                    self.put(st + "_Cornice", x, y, n * FLOOR, yaw, (w / BAY, 1, 1), wall, tint, 0, paint)
            seen[side] = any_
        for cx, cy, sx, sy, a, b in ((rc[0], rc[1], -1, -1, "w", "n"), (rc[2], rc[1], 1, -1, "e", "n"), (rc[0], rc[3], -1, 1, "w", "s"), (rc[2], rc[3], 1, 1, "e", "s")):
            if not (seen[a] and seen[b]):
                continue
            if st == "T":
                for z in range(n):
                    self.put("Quoin", cx, cy, z * FLOOR, {(-1, 1): 0.0, (1, 1): -90.0, (1, -1): 180.0, (-1, -1): 90.0}[(sx, sy)], paint=paint)
            else:
                self.put("Cube", cx + sx * 7, cy + sy * 7, n * FLOOR / 2, 0, (.24, .24, n * FLOOR / 100), wall, tint)
        edge = f"House{i}_Edge_1"
        if edge in self.by:
            self.boxes[edge] = ("CityConcrete" if st not in "W" else "CitySheet", WHITE if st != "W" else tint)
        if slope:
            self.roofs.append((*rc[:4], n * FLOOR + 36, r.uniform(.52, .72), r.randrange(1, 4), r.randrange(1 << 20)))
        else:
            self.flat_roof(rc, n * FLOOR + 45, r)

    def flat_roof(self, rc, z, r):
        """aerials, vents and tanks: the outline against the sky"""
        x0, y0, x1, y1 = rc[0] + 120, rc[1] + 120, rc[2] - 120, rc[3] - 120
        if x1 - x0 < 200 or y1 - y0 < 200:
            return
        self.put("Cube", (rc[0] + rc[2]) / 2, (rc[1] + rc[3]) / 2, z + 1, 0, ((rc[2] - rc[0] + 40) / 100, (rc[3] - rc[1] + 40) / 100, .04), "CityRoof")
        for _ in range(r.randrange(2, 6)):
            self.put(r.choice(("Aerial", "Aerial2", "Vent", "Vent2", "Aerial", "Dish", "RoofTank")), r.uniform(x0, x1), r.uniform(y0, y1), z, r.uniform(0, 360), group="Roofs",
                     paint=r.choice(PAINTS))

    def sign(self, x, y, yaw, dx, dy, w, paint):
        r = self.r
        if r.random() < 0.72:
            tilt = r.uniform(-11, 9) if r.random() < 0.3 else 0.0
            self.put("Sign", x + dx * (FRONT + 3), y + dy * (FRONT + 3), 283 - abs(tilt) * 1.5, yaw, (min(1.0, w / 380), 1, 1), glass=r.randrange(16), pitch=tilt, group="Signs")
        if r.random() < 0.3:
            self.put("Awning", x + dx * FRONT, y + dy * FRONT, 262, yaw, (w / BAY, 1, 1), paint=paint, group="Signs")

    def ruins(self, near):
        """The box ends at a whole floor; on it stand what is left of the walls, and you see the sky through their windows."""
        r = self.r
        for b in self.C.boxes:
            part = b["folder"].split("/")[-1]
            if part not in ("Ruins", "Edge") or abs(b["yaw"]) > 0.1:
                continue
            (x, y, z), (w, d, h) = b["c"], b["s"]
            if z - h / 2 > 1:                    # a piece on top: the broken walls stand there now
                self.drop.add(b["name"])
                continue
            n = max(1, int(h / FLOOR + 0.25))
            b["s"], b["c"] = (w, d, n * FLOOR), (x, y, n * FLOOR / 2)
            key = b["name"].split("_")[0] if part == "Ruins" else b["name"]
            q = random.Random(key)
            wall, tint = q.choice((("CityPlaster", q.choice(PLASTERS)), ("CityPlaster", q.choice(PLASTERS)), ("CityBrick", q.choice(BRICKS)), ("CityPanel", q.choice(PANELS))))
            self.boxes[b["name"]] = (wall, tint)
            rc = (x - w / 2, y - d / 2, x + w / 2, y + d / 2, h, b["name"])
            own = next((s for s in near.at(x, y) if s[5] == b["name"]), None)
            self.put("Cube", x, y, n * FLOOR + 2, 0, (w / 100, d / 100, .06), "CityDebris")
            for side, length, dx, dy, yaw, at in self.faces(rc):
                m = max(1, int(round(length / BAY)))
                bw = length / m
                for j in range(m):
                    px, py = at((j + .5) * bw)
                    for k in range(n):
                        if near.free(px, py, dx, dy, 260.0, 40.0, k * FLOOR + 200, own) >= 240:
                            self.put(r.choice(("R_Win", "R_Win", "R_Win2", "R_Blank", "R_Hole")), px, py, k * FLOOR, yaw, (bw / BAY, 1, 1), wall, tint, paint=(.7, .66, .6))
                    if near.free(px, py, dx, dy, 120.0, 40.0, n * FLOOR + 100, own) >= 110 and r.random() < 0.82:
                        self.put(r.choice(("C_Full", "C_Slope", "C_Low", "C_Stub", "C_Spike", "C_Low")), px, py, n * FLOOR, yaw, (bw / BAY * r.choice((1, 1, -1)), 1, 1), wall, tint)
                if near.free(*at(length / 2), dx, dy, 400.0, 40.0, 100, own) > 300 and part == "Ruins":
                    for _ in range(int(length / 500)):
                        px, py = at(r.uniform(60, length - 60))
                        s = r.uniform(.5, 1.1)
                        self.put("Heap", px + dx * 20, py + dy * 20, 0, r.uniform(0, 360), (s, s, s * r.uniform(.6, 1.1)), wall="CityDebris", group="Heaps")

    # ------------------------------------------------------------------------------------------------ streets
    def pavements(self):
        """Pavement along every street, cut where another one crosses. Exact, on the net of all edges."""
        wide = {n: s for n, s in self.streets.items() if min(s[2] - s[0], s[3] - s[1]) >= 950}
        band, core = [], []
        for n, s in wide.items():
            x_way = s[2] - s[0] > s[3] - s[1]
            p = PAVE + (60 if n in ("main_street", "avenue") else 0)
            band.append(s)
            core.append((s[0] - 190, s[1] + p, s[2] + 190, s[3] - p) if x_way else (s[0] + p, s[1] - 190, s[2] - p, s[3] + 190))
        narrow = [s for n, s in self.streets.items() if n not in wide]
        for s in narrow:
            x_way = s[2] - s[0] > s[3] - s[1]
            core.append((s[0] - 190, s[1] + 20, s[2] + 190, s[3] - 20) if x_way else (s[0] + 20, s[1] - 190, s[2] - 20, s[3] + 190))
        core += list(self.places.values())
        xs = sorted({v for q in band + core for v in (q[0], q[2])})
        ys = sorted({v for q in band + core for v in (q[1], q[3])})

        def is_(some, x, y):
            return any(q[0] < x < q[2] and q[1] < y < q[3] for q in some)
        grid = [[is_(band, (a + b) / 2, (c + d) / 2) and not is_(core, (a + b) / 2, (c + d) / 2) for c, d in zip(ys, ys[1:])] for a, b in zip(xs, xs[1:])]
        road = [[is_(core, (a + b) / 2, (c + d) / 2) and (is_(band, (a + b) / 2, (c + d) / 2) or is_(narrow, (a + b) / 2, (c + d) / 2) or is_(self.places.values(), (a + b) / 2, (c + d) / 2))
                 for c, d in zip(ys, ys[1:])] for a, b in zip(xs, xs[1:])]
        nx, ny = len(xs) - 1, len(ys) - 1
        used = [[False] * ny for _ in range(nx)]
        for i in range(nx):
            for j in range(ny):
                if not grid[i][j] or used[i][j]:
                    continue
                a = i
                while a + 1 < nx and grid[a + 1][j] and not used[a + 1][j]:
                    a += 1
                b = j
                while b + 1 < ny and all(grid[q][b + 1] and not used[q][b + 1] for q in range(i, a + 1)):
                    b += 1
                for q in range(i, a + 1):
                    for t in range(j, b + 1):
                        used[q][t] = True
                self.pave(xs[i], ys[j], xs[a + 1], ys[b + 1])
        for i in range(nx):                      # the kerb stands where pavement meets road
            for j in range(ny):
                if not grid[i][j]:
                    continue
                for di, dj, seg, out in ((-1, 0, (xs[i], ys[j], xs[i], ys[j + 1]), (-1, 0)), (1, 0, (xs[i + 1], ys[j], xs[i + 1], ys[j + 1]), (1, 0)),
                                         (0, -1, (xs[i], ys[j], xs[i + 1], ys[j]), (0, -1)), (0, 1, (xs[i], ys[j + 1], xs[i + 1], ys[j + 1]), (0, 1))):
                    a, b = i + di, j + dj
                    if 0 <= a < nx and 0 <= b < ny and road[a][b] and (seg[2] - seg[0] > 1 or seg[3] - seg[1] > 1):
                        self.kerbs.append((*seg, *out))

    def pave(self, x0, y0, x1, y1):
        """in pieces of at most 40 m (one huge plate gets ugly spots of light)"""
        nx, ny = max(1, round((x1 - x0) / 4000)), max(1, round((y1 - y0) / 4000))
        for i in range(nx):
            for j in range(ny):
                self.solid.append((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * (j + 1) / ny))

    # ------------------------------------------------------------------------------------------------ what may stand where
    def ways(self):
        """Every way somebody walks, so nothing solid comes to stand on it."""
        out, chase = [], []
        for n, w in self.C.tours.items():
            for p, q in zip(w, w[1:]):
                (chase if "hase" in n else out).append((p[0], p[1], q[0], q[1]))
        p = self.C.plan
        for r in p["route"]:
            for a, b in zip(r["points"], r["points"][1:]):
                (chase if r["name"].startswith("5") else out).append((*a[:2], *b[:2]))
        for w in p["side_ways"].values():
            for a, b in zip(w, w[1:]):
                out.append((*a[:2], *b[:2]))
        self.legs = {}
        for some, room in ((out, 0.0), (chase, 90.0)):
            for s in some:
                x0, x1, y0, y1 = min(s[0], s[2]) - 700, max(s[0], s[2]) + 700, min(s[1], s[3]) - 700, max(s[1], s[3]) + 700
                for i in range(int(x0 // 1000), int(x1 // 1000) + 1):
                    for j in range(int(y0 // 1000), int(y1 // 1000) + 1):
                        self.legs.setdefault((i, j), []).append((s, room))
        self.full = Near([])                     # gray boxes you bump into, and everything solid that is put down later
        for b in self.C.boxes + self.C.later:
            x, y, z = b["c"]
            w, d, h = b["s"]
            if b["folder"].endswith("Ground") or z + h / 2 < 25 or z - h / 2 > 230:
                continue
            c, s = abs(math.cos(math.radians(b["yaw"]))), abs(math.sin(math.radians(b["yaw"])))
            w, d = w * c + d * s, w * s + d * c
            self.block(x - w / 2, y - d / 2, x + w / 2, y + d / 2)
        m = p["marks"]
        for k, v in m.items():                   # people, monsters and the helicopter need room
            pts = [v] if isinstance(v, list) and v and isinstance(v[0], (int, float)) else v if isinstance(v, list) else []
            for q in pts:
                if isinstance(q, list) and len(q) >= 2 and isinstance(q[0], (int, float)):
                    a = 700 if "heli" in k else 320 if "monster" in k or "lizard" in k else 200
                    self.block(q[0] - a, q[1] - a, q[0] + a, q[1] + a)
        for f in self.C.flares:
            self.block(f[0] - 60, f[1] - 60, f[0] + 60, f[1] + 60)
        x, y, _ = self.C.START
        self.block(x - 250, y - 250, x + 250, y + 250)

    def block(self, x0, y0, x1, y1, h=300.0):
        r = (x0, y0, x1, y1, h, "")
        n = self.full
        for i in range(int(x0 // n.c), int(x1 // n.c) + 1):
            for j in range(int(y0 // n.c), int(y1 // n.c) + 1):
                n.g.setdefault((i, j), []).append(r)

    def way_near(self, x, y):
        """How far the next way is (the chase's counts as 90 cm nearer)."""
        best = 700.0
        for (ax, ay, bx, by), room in self.legs.get((int(x // 1000), int(y // 1000)), ()):
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy + 1e-6)))
            best = min(best, math.hypot(x - ax - dx * t, y - ay - dy * t) - room)
        return best

    def clear(self, x, y, w, d, yaw=0.0, room=70.0, gap=10.0):
        """Is there room for a thing of w x d cm, with `room` cm to every way and `gap` to everything else?"""
        c, s = abs(math.cos(math.radians(yaw))), abs(math.sin(math.radians(yaw)))
        a, b = (w * c + d * s) / 2 + gap, (w * s + d * c) / 2 + gap
        n = self.full
        for i in range(int((x - a) // n.c), int((x + a) // n.c) + 1):
            for j in range(int((y - b) // n.c), int((y + b) // n.c) + 1):
                if any(r[0] < x + a and r[2] > x - a and r[1] < y + b and r[3] > y - b for r in n.g.get((i, j), ())):
                    return False
        k = max(1, int(max(w, d) // 120))
        cc, ss = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for i in range(-k, k + 1):
            t = i / k * max(w, d) / 2
            px, py = (x + cc * t, y + ss * t) if w >= d else (x - ss * t, y + cc * t)
            if self.way_near(px, py) < min(w, d) / 2 + room:
                return False
        return True

    def stand(self, mesh, x, y, size, yaw=0.0, z=0.0, s=1.0, room=70.0, gap=10.0, off=(0.0, 0.0), group="Street", **kw):
        """A solid thing: its mesh, and a box you bump into (the monster throws it aside). False if it has no room here."""
        w, d, h = size
        if not self.clear(x, y, w * s, d * s, yaw, room, gap):
            return False
        if mesh in SPILLED:                # (what lies beside it may not lie in a wall: turned until it doesn't)
            ox, oy, sw, sd = (v * s for v in SPILLED[mesh])
            for t in (0, 180, 90, 270):
                cc, ss = math.cos(math.radians(yaw + t)), math.sin(math.radians(yaw + t))
                if self.clear(x + ox * cc - oy * ss, y + ox * ss + oy * cc, sw, sd, yaw + t, 0, 0):
                    yaw += t
                    break
            else:
                return False
        c, n = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        self.put(mesh, x - (off[0] * c - off[1] * n) * s, y - (off[0] * n + off[1] * c) * s, z, yaw, (s, s, s), group=group, **kw)
        cc, ss = abs(c), abs(n)
        a, b = (w * cc + d * ss) * s / 2, (w * ss + d * cc) * s / 2
        self.block(x - a, y - b, x + a, y + b)
        self.posts.append((round(x, 1), round(y, 1), z + h * s / 2, w * s, d * s, h * s, round(yaw, 1)))
        return True

    # ------------------------------------------------------------------------------------------------ streets and yards
    def kerb_way(self, n):
        """Along a street: its two sides as (x, y at t cm, yaw that looks to the road, length, towards the houses)."""
        s = self.streets[n]
        x_way = s[2] - s[0] > s[3] - s[1]
        L = s[2] - s[0] if x_way else s[3] - s[1]
        p = PAVE + (60 if n in ("main_street", "avenue") else 0)
        for side in (-1, 1):
            if x_way:
                e = s[1] if side < 0 else s[3]
                yield (lambda t, o, e=e, side=side: (s[0] + t, e - side * o)), (0.0 if side < 0 else 180.0), L, p, (0, side)
            else:
                e = s[0] if side < 0 else s[2]
                yield (lambda t, o, e=e, side=side: (e - side * o, s[1] + t)), (-90.0 if side < 0 else 90.0), L, p, (side, 0)

    def on_pavement(self, x, y):
        return bool(self.paved.at(x, y))

    def furnish_streets(self):
        r = self.r
        self.paved = Near([(*q, 1.0, "") for q in self.solid], 2000.0)
        wired = ("north_1", "north_2", "south_1", "south_2", "street_a", "street_g", "street_e")
        for n, s in self.streets.items():
            if min(s[2] - s[0], s[3] - s[1]) < 950:
                self.alley(n, s)
                continue
            big = n in ("main_street", "avenue")
            for k, (at, yaw, L, p, out) in enumerate(self.kerb_way(n)):
                # lamps at the kerb, on the other side poles with wires
                t, last = r.uniform(300, 900), None
                while t < L - 200:
                    x, y = at(t, p - 38)
                    if self.on_pavement(x, y):
                        if k == 0 or big or n not in wired:
                            if self.stand("Lamp" if r.random() < .78 else "LampTilted", x, y, (26, 26, 240), yaw, PAVE_H, room=60, group="Poles", paint=(.5, .52, .5)) is False \
                                    and r.random() < .0:
                                pass
                        else:
                            x, y = at(t, 34)
                            if self.stand("PowerPole", x, y, (28, 28, 240), yaw + (90 if False else 0), PAVE_H, room=60, group="Poles"):
                                if last and t - last[2] < 5200:
                                    self.wires.append((last[0], last[1], x, y, yaw))
                                last = (x, y, t)
                    t += (2600 if big else 3300) * r.uniform(.9, 1.1)
                # trees in the pavement
                if n in ("main_street", "avenue", "north_3", "street_c", "street_f", "south_1"):
                    t = r.uniform(700, 1500)
                    while t < L - 400:
                        x, y = at(t, p - 62)
                        if self.on_pavement(x, y) and r.random() < .55:
                            q = r.choice(("TreeA", "TreeB", "TreeC", "TreeA"))
                            k2 = r.uniform(.75, 1.15)
                            if self.stand(q, x, y, (34, 34, 240), r.uniform(0, 360), PAVE_H - 2, s=k2, room=70, group="Trees"):
                                self.put("Grass", x, y, PAVE_H - 2, r.uniform(0, 360), group="Grass")
                        t += r.uniform(900, 1700)
                # cars along the kerb
                t = r.uniform(200, 900)
                while t < L - 500:
                    x, y = at(t, p + 112)
                    if r.random() < (.50 if big else .33) and self.on_pavement(*at(t, p - 20)):
                        self.car(x, y, yaw + r.choice((90, -90)) + r.gauss(0, 3))
                    t += r.uniform(560, 900)
                # bins, benches and the rest at the houses
                t = r.uniform(200, 700)
                while t < L - 200:
                    x, y = at(t, 45)
                    if self.on_pavement(x, y):
                        q = r.choices(("Bin", "Bench", "Dumpster", "PhoneBox", "Hydrant", "Pallets", "Barrel", "Tyres", "Bollard", "Suitcase", "Trolley", "Kiosk", "BusStop"),
                                      (16, 10, 8, 4, 5, 6, 6, 5, 0, 7, 5, 5 if big else 1, 4))[0]
                        self.small(q, x, y, yaw, out)
                    t += r.uniform(500, 1400)
                # signs, and grass out of every crack
                t = r.uniform(0, 60)
                while t < L:
                    for o, w in ((p + 4, .30), (r.uniform(4, 26), .62)):
                        x, y = at(t, o)
                        if r.random() < w and self.on_pavement(*at(t, p - 20)):
                            g = r.choices(("GrassLow", "Grass", "Weeds", "Grass2"), (6, 5, 2, 1))[0]
                            k2 = r.uniform(.5, 1.05)
                            self.put(g, x, y, PAVE_H - 2 if o < p and self.on_pavement(x, y) else 0.5, r.uniform(0, 360), (k2, k2, k2 * r.uniform(.7, 1.1)), group="Grass")
                    t += r.uniform(70, 190)
                t = r.uniform(0, 500)
                while t < L:
                    x, y = at(t, r.uniform(20, s[2] - s[0] if s[2] - s[0] < s[3] - s[1] else s[3] - s[1]) * .5)
                    self.put(r.choice(("Papers", "Litter", "Papers", "Litter", "Heap")), x, y, PAVE_H if self.on_pavement(x, y) else 2.1, r.uniform(0, 360), group="Litter",
                             s=(1, 1, 1)) if r.random() < .8 else None
                    t += r.uniform(300, 900)
        # the corners: signs and traffic lights
        names = [n for n, s in self.streets.items() if min(s[2] - s[0], s[3] - s[1]) >= 950]
        for a in names:
            for b in names:
                sa, sb = self.streets[a], self.streets[b]
                if not (sa[2] - sa[0] > sa[3] - sa[1] and sb[2] - sb[0] < sb[3] - sb[1]) or sa[3] < sb[1] - 10 or sa[1] > sb[3] + 10 or sa[2] < sb[0] - 10 or sa[0] > sb[2] + 10:
                    continue
                lights = "main_street" in (a, b) or "avenue" in (a, b)
                for i, (x, y, yaw) in enumerate(((sb[0] - 60, sa[1] + 120, 90), (sb[2] + 60, sa[3] - 120, -90), (sb[2] + 60, sa[1] + 120, 0), (sb[0] - 60, sa[3] - 120, 180))):
                    if not self.on_pavement(x, y):
                        continue
                    if lights and r.random() < .8:
                        self.stand(r.choice(("TrafficLight", "TrafficArm")), x, y, (24, 24, 230), yaw, PAVE_H, room=50, group="Poles", paint=(.4, .42, .4))
                    elif r.random() < .6:
                        self.stand(r.choice(("RoadSign", "RoadSign", "RoadSignBent")), x, y, (14, 14, 200), yaw + r.uniform(-15, 15), PAVE_H, room=50, group="Poles", glass=r.choice((0, 1, 2, 3, 4, 6)))
        self.crossings(names)

    def small(self, q, x, y, yaw, out):
        r = self.r
        SIZE = {"Bin": (50, 50, 84), "Bench": (184, 50, 46), "Dumpster": (184, 110, 108), "PhoneBox": (100, 100, 235), "Hydrant": (34, 26, 76), "Pallets": (124, 90, 44),
                "Barrel": (60, 60, 90), "Tyres": (90, 80, 64), "Suitcase": (76, 40, 46), "Trolley": (110, 70, 100), "Kiosk": (260, 200, 250), "BusStop": (380, 150, 240)}[q]
        k = {"Kiosk": 75, "BusStop": 55, "Dumpster": 22}.get(q, 0)
        x, y = x - out[0] * k, y - out[1] * k
        paint = r.choice(((.5, .62, .46), (.55, .62, .7), (.72, .34, .26), (.82, .78, .6), (.42, .44, .44), (.9, .9, .86)))
        if q == "Barrel":
            for i in range(r.randrange(1, 4)):
                self.stand(q, x + r.uniform(-60, 60) * (out[0] == 0), y + r.uniform(-60, 60) * (out[1] == 0), SIZE, r.uniform(0, 360), PAVE_H, room=80, paint=paint)
            return
        t = yaw + (0 if q in ("Bench", "Kiosk", "BusStop", "PhoneBox", "Dumpster") else r.uniform(0, 360))
        if self.stand(q, x, y, SIZE, t, PAVE_H, room=75, paint=paint, glass=r.choice(GLASS) if q != "Kiosk" else r.choice((0, 2, 3, 4, 5))) and q == "Dumpster":
            self.put("Papers", x - out[0] * 110, y - out[1] * 110, PAVE_H, r.uniform(0, 360), group="Litter")

    def car(self, x, y, yaw, room=95, burnt=None, z=1.5):
        r = self.r
        q, size = r.choice((("CarSedan", (440, 176, 142)), ("CarSedan", (440, 176, 142)), ("CarHatch", (370, 168, 142)), ("CarVan", (460, 186, 192))))
        burnt = r.random() < .12 if burnt is None else burnt
        paint = (.20, .14, .11) if burnt else r.choice(((.80, .78, .70), (.62, .66, .70), (.34, .44, .56), (.56, .20, .15), (.42, .50, .36), (.80, .68, .38), (.30, .30, .31), (.70, .46, .30)))
        return self.stand(q, x, y, size, yaw, z, room=room, gap=25, group="Cars", glass=3 if burnt else r.choice((0, 2, 3, 3, 4, 4, 0, 2)), paint=paint)

    def crossings(self, names):
        """the white lines: broken in the middle of the road, zebra crossings"""
        for n in names:
            s = self.streets[n]
            x_way = s[2] - s[0] > s[3] - s[1]
            L = s[2] - s[0] if x_way else s[3] - s[1]
            mid = (s[1] + s[3]) / 2 if x_way else (s[0] + s[2]) / 2
            others = [self.streets[o] for o in names if o != n] + list(self.places.values())

            def crossed(a, b):
                for o in others:
                    lo, hi = (o[0], o[2]) if x_way else (o[1], o[3])
                    c, d = (o[1], o[3]) if x_way else (o[0], o[2])
                    if c < mid < d and lo - 380 < b and hi + 380 > a:
                        return True
                return False
            t = 300.0
            while t < L - 500:
                a = (s[0] if x_way else s[1]) + t
                if not crossed(a, a + 300):
                    self.lines.append((a, mid - 6, a + 300, mid + 6) if x_way else (mid - 6, a, mid + 6, a + 300))
                t += 800
            p = PAVE + (60 if n in ("main_street", "avenue") else 0)
            for o in others[:len(names) - 1]:
                lo, hi = (o[0], o[2]) if x_way else (o[1], o[3])
                c, d = (o[1], o[3]) if x_way else (o[0], o[2])
                if not c < mid < d:
                    continue
                for a in (lo - 330, hi + 50):
                    if not (s[0] if x_way else s[1]) < a < (s[2] if x_way else s[3]) - 280:
                        continue
                    b, e = (s[1] + p + 40, s[3] - p - 40) if x_way else (s[0] + p + 40, s[2] - p - 40)
                    while b < e - 50:
                        self.lines.append((a, b, a + 280, b + 50) if x_way else (b, a, b + 50, a + 280))
                        b += 100

    def alley(self, n, s):
        r = self.r
        x_way = s[2] - s[0] > s[3] - s[1]
        L, W = (s[2] - s[0], s[3] - s[1]) if x_way else (s[3] - s[1], s[2] - s[0])
        t = r.uniform(100, 400)
        while t < L - 100:
            o = r.choice((r.uniform(18, 60), W - r.uniform(18, 60)))
            x, y = (s[0] + t, s[1] + o) if x_way else (s[0] + o, s[1] + t)
            q = r.random()
            if q < .45:
                self.put(r.choice(("Grass", "Weeds", "GrassLow")), x, y, 1, r.uniform(0, 360), group="Grass")
            elif q < .7:
                self.put(r.choice(("Litter", "Papers", "Heap")), x, y, 1.5, r.uniform(0, 360), (.8, .8, .5), group="Litter", wall="CityDebris")
            elif q < .85:
                self.stand("Barrel", x, y, (60, 60, 90), r.uniform(0, 360), 1.5, room=75, paint=(.5, .6, .5))
            else:
                self.stand("Pallets", x, y, (124, 90, 44), r.choice((0, 90)), 1.5, room=75)
            t += r.uniform(120, 420)

    def furnish_plots(self):
        r = self.r
        for p in self.C.plan["plots"]:
            x0, y0, x1, y1 = self.C.rect(p)
            kind, area = p.get("kind", "court"), (x1 - x0) * (y1 - y0)
            def any_(m=150):
                return r.uniform(x0 + m, max(x0 + m, x1 - m)), r.uniform(y0 + m, max(y0 + m, y1 - m))
            for _ in range(int(area / {"court": 2.6e5, "playground": 2.6e5, "parking": 9e5, "rubble": 5e5}.get(kind, 4e5))):
                x, y = any_(40)
                k = r.uniform(.6, 1.15)
                self.put(r.choices(("Grass", "Grass2", "GrassLow", "Weeds", "Bush"), (5, 4, 4, 3, 1.2))[0], x, y, 0, r.uniform(0, 360), (k, k, k), group="Grass")
            for _ in range(int(area / 3.2e6) + 1 if kind in ("court", "playground") else 0):
                x, y = any_(300)
                k = r.uniform(.8, 1.25)
                self.stand(r.choice(("TreeA", "TreeB", "TreeC")), x, y, (36, 36, 240), r.uniform(0, 360), s=k, room=110, gap=120, group="Trees")
            for _ in range(int(area / 6e6) + 1 if kind == "court" else 0):
                x, y = any_(350)
                q = r.choice(("Laundry", "Swing", "Car", "Dumpster", "Tyres", "Barrel", "Log", "Trolley"))
                if q == "Car":
                    self.car(x, y, r.uniform(0, 360), z=0)
                elif q == "Log":
                    self.stand("Log", x, y, (430, 46, 40), r.uniform(0, 360), room=90)
                elif q in ("Laundry", "Swing"):
                    self.stand(q, x, y, {"Laundry": (410, 120, 210), "Swing": (330, 170, 232)}[q], r.choice((0, 90)), room=120, paint=r.choice(PAINTS))
                else:
                    self.stand(q, x, y, {"Dumpster": (184, 110, 108), "Tyres": (90, 80, 64), "Barrel": (60, 60, 90), "Trolley": (110, 70, 100)}[q], r.uniform(0, 360), room=80, paint=(.5, .58, .5))
            if kind == "rubble":
                for _ in range(int(area / 9e5)):
                    x, y = any_(200)
                    k = r.uniform(.8, 1.5)
                    self.put("Heap", x, y, 0, r.uniform(0, 360), (k, k, k * .8), wall="CityDebris", group="Heaps")

    def strips(self):
        """Dead grass and bushes on all the open ground between houses and streets."""
        r = self.r
        x0, y0, x1, y1 = self.C.edges()
        roads = Near([(*s, 1.0, "") for s in list(self.streets.values()) + list(self.places.values())], 2000.0)
        inside = Near([(*q, 1.0, "") for q in self.enter.values()], 2000.0)
        for _ in range(26000):
            x, y = r.uniform(x0, x1), r.uniform(y0, y1)
            if roads.at(x, y) or self.near.at(x, y) or inside.at(x, y) or self.full.at(x, y):
                continue
            k = r.uniform(.6, 1.2)
            self.put(r.choices(("Grass", "Grass2", "GrassLow", "Weeds", "Bush"), (5, 4, 5, 2, .6))[0], x, y, 0, r.uniform(0, 360), (k, k, k), group="Grass")

    def places_(self):
        """The landing lot, the square, the yards."""
        r = self.r
        x0, y0, x1, y1 = self.places["landing_lot"]
        for i in range(5):
            self.stand("Jersey", x0 + 60, y0 + 250 + 480 * i, (300, 60, 90), 90 + r.uniform(-6, 6), 2.5, room=90, group="Cars")
        for x, y, a in ((x0 + 500, y0 + 90, 2), (x0 + 950, y0 + 90, -4), (x1 - 500, y0 + 90, 3)):
            self.stand("Sandbags", x, y, (290, 46, 100), a, 2.5, room=90)
        for x, y in ((x1 - 160, y0 + 420), (x1 - 160, y0 + 800), (x0 + 300, y1 - 160), (x1 - 420, y1 - 200)):
            self.stand("Hedgehog", x, y, (130, 130, 100), r.uniform(0, 90), 2.5, room=90)
        for x, y in ((x0 + 1500, y1 - 120), (x0 + 1750, y1 - 120)):
            self.stand("RoadBlock", x, y, (200, 50, 92), r.uniform(-12, 12), 2.5, room=90, glass=6)
        x0, y0, x1, y1 = self.places["square"]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        for dx, dy in ((0, 0), (600, -900), (-900, 600), (-600, -1400), (900, 1100), (0, 1900), (1500, 0), (-1600, -300)):
            if self.stand("Monument", cx + dx, cy + dy, (560, 560, 400), 0, 2.5, room=130, gap=150, group="Cars"):
                cx, cy = cx + dx, cy + dy
                break
        for i in range(14):
            a = i * 6.2832 / 14
            x, y = cx + math.cos(a) * 1250, cy + math.sin(a) * 1250
            self.stand("Planter" if i % 2 else "Bench", x, y, (150, 150, 60) if i % 2 else (184, 50, 46), math.degrees(a) + 90, 2.5, room=90)
        # lines of darker stone: the square is paved in fields of 12.5 m
        for i in range(1, 8):
            for t in range(20):
                self.put("Band", x0 + (x1 - x0) * i / 8, y0 + (y1 - y0) * (t + .5) / 20, 2.9, 90, ((y1 - y0) / 20 / 500, 1, 1), "CityConcrete", (.62, .62, .64), group="Street")
                self.put("Band", x0 + (x1 - x0) * (t + .5) / 20, y0 + (y1 - y0) * i / 8, 2.6, 0, ((x1 - x0) / 20 / 500, 1, 1), "CityConcrete", (.62, .62, .64), group="Street")
        # the camp where people were to be fetched: tents in two rows, lamps, a queue between barriers, and what they left behind
        camp = 0
        for gx, gy in [(x0 + 1100 + 1000 * i, cy + s * o) for o in (1900, 2900, 3900, 2400, 3400) for s in (1, -1) for i in range(9)]:
            if camp >= 9:
                break
            face = 180.0 if gy > cy else 0.0
            if not self.stand("Tent", gx, gy, (440, 600, 290), face + r.uniform(-4, 4), 2.5, room=190, gap=130, group="Cars"):
                continue
            camp += 1
            f = -1 if gy > cy else 1
            self.stand("FieldLamp", gx + 330, gy + f * 380, (110, 110, 250), r.uniform(-20, 20) + face, 2.5, room=90, glass=4)
            for _ in range(7):
                q = r.choice(("Suitcase", "Suitcase", "Env:Crate_A", "Env:Crate_B", "Trolley", "Wheelchair", "Barrel", "Papers", "Litter", "Chair", "Table"))
                x, y, a = gx + r.uniform(-420, 420), gy + f * r.uniform(390, 900), r.uniform(0, 360)
                if q.startswith("Env"):
                    k = r.uniform(70, 95)
                    self.stand(q, x, y, (100, 100, 100), a, 2.5 + k / 2, s=k / 100, room=90)
                elif q in ("Papers", "Litter"):
                    self.put(q, x, y, 2.5, a, group="Litter")
                else:
                    self.stand(q, x, y, {"Suitcase": (76, 40, 46), "Trolley": (110, 70, 100), "Wheelchair": (70, 100, 92), "Barrel": (60, 60, 90), "Chair": (44, 44, 88), "Table": (122, 78, 76)}[q], a, 2.5, room=80,
                               paint=r.choice(((.5, .62, .46), (.72, .34, .26), (.55, .62, .7))))
            for k in range(3):
                self.stand("RoadBlock", gx - 330, gy + f * (440 + 235 * k), (200, 50, 92), 90 + r.uniform(-7, 7), 2.5, room=80, glass=6)
        # trees in rows along the four sides, in iron grates; some are only holes now
        for i in range(1, 12):
            for x, y in ((x0 + 420, y0 + (y1 - y0) * i / 12), (x1 - 420, y0 + (y1 - y0) * i / 12), (x0 + (x1 - x0) * i / 12, y0 + 420), (x0 + (x1 - x0) * i / 12, y1 - 420)):
                if r.random() < .78 and self.stand(r.choice(("TreeA", "TreeB", "TreeC", "TreeA")), x, y, (34, 34, 240), r.uniform(0, 360), 2, s=r.uniform(.75, 1.05), room=130, gap=60, group="Trees"):
                    self.put("TreeGrate", x, y, 2.5, 0, group="Street")
        for _ in range(90):
            x, y = r.uniform(x0 + 200, x1 - 200), r.uniform(y0 + 200, y1 - 200)
            q = r.choice(("Tree", "Lamp", "Car", "Suitcase", "Trolley", "Bin", "Kiosk", "Sandbags", "Papers", "Papers", "Litter", "Grass", "Grass", "Hedgehog", "RoadBlock"))
            if q in ("Papers", "Litter", "Grass"):
                self.put(q, x, y, 2.5, r.uniform(0, 360), group="Litter" if q != "Grass" else "Grass")
            elif q == "Tree":
                self.stand("TreeA", x, y, (34, 34, 240), r.uniform(0, 360), 2, room=130, gap=250, group="Trees")
            elif q == "Lamp":
                self.stand("Lamp", x, y, (26, 26, 240), r.uniform(0, 360), 2.5, room=130, gap=300, group="Poles", paint=(.4, .42, .4))
            elif q == "Car":
                self.car(x, y, r.uniform(0, 360), room=130, z=2.5)
            else:
                self.stand(q, x, y, {"Suitcase": (76, 40, 46), "Trolley": (110, 70, 100), "Bin": (50, 50, 84), "Kiosk": (260, 200, 250), "Sandbags": (290, 46, 100), "Hedgehog": (130, 130, 100),
                                     "RoadBlock": (200, 50, 92)}[q], r.uniform(0, 360), 2.5, room=110, glass=7 if q == "RoadBlock" else 4, paint=r.choice(((.5, .62, .46), (.72, .34, .26), (.55, .62, .7))))
        self.square_south(*self.places["square"])
        for n, (x0, y0, x1, y1) in self.places.items():
            if n in ("rail_yard", "square"):
                continue
            for _ in range(int((x1 - x0) * (y1 - y0) / 1.1e5)):
                x, y = r.uniform(x0, x1), r.uniform(y0, y1)
                if self.full.at(x, y):
                    continue
                k = r.uniform(.5, 1.0)
                q = r.choices(("GrassLow", "Grass", "Weeds", "Papers", "Litter"), (8, 7, 3, 3, 3))[0]
                self.put(q, x, y, 1.0 if q[0] in "GW" else 2.1, r.uniform(0, 360), (k, k, k * r.uniform(.6, 1)) if q[0] in "GW" else (1, 1, 1), group="Grass" if q[0] in "GW" else "Litter")
            some = {"school_yard": ("Bench", "Bench", "TreeA", "TreeC", "Bin", "Swing", "Sandpit", "Bike", "Suitcase", "TreeB", "Playground", "Barrel"), "church_yard": ("TreeA", "TreeB", "Bench", "TreeC", "Bush", "TreeB", "Bench"),
                    "landing_lot": ("Barrel", "Pallets", "Tyres", "Barrel")}.get(n, ("Barrel", "Pallets", "Trolley", "Bin", "Tyres"))
            for q in some * 2:
                x, y = r.uniform(x0 + 120, x1 - 120), r.uniform(y0 + 120, y1 - 120)
                if q.startswith("Tree") or q == "Bush":
                    self.stand(q, x, y, (36, 36, 240), r.uniform(0, 360), 1, s=r.uniform(.7, 1.0), room=120, gap=150, group="Trees")
                elif q != "Bike":
                    self.stand(q, x, y, {"Bench": (184, 50, 46), "Bin": (50, 50, 84), "Swing": (330, 170, 232), "Sandpit": (330, 330, 28), "Suitcase": (76, 40, 46), "Playground": (420, 90, 190), "Barrel": (60, 60, 90),
                                         "Pallets": (124, 90, 44), "Tyres": (90, 80, 64), "Trolley": (110, 70, 100)}[q], r.uniform(0, 360), 2, room=100, paint=r.choice(((.5, .62, .46), (.72, .34, .26), (.55, .62, .7), (.85, .74, .4))))
        x0, y0, x1, y1 = self.places["rail_yard"]
        for y in (y0 + 600, y0 + 1600, y0 + 2600, y0 + 3600):
            x = x0 + 300
            while x < x1 - 250:
                self.put("Rails", x, y, 1.0, 0, group="Street")
                x += 600
        for _ in range(1100):
            x, y = r.uniform(x0, x1), r.uniform(y0, y1)
            self.put(r.choice(("Grass", "GrassLow", "Weeds", "Grass2")), x, y, 2, r.uniform(0, 360), group="Grass")
        for _ in range(26):
            x, y = r.uniform(x0 + 200, x1 - 200), r.uniform(y0 + 200, y1 - 200)
            q, size = r.choice((("Barrel", (60, 60, 90)), ("Pallets", (124, 90, 44)), ("Tyres", (90, 80, 64)), ("LampTilted", (26, 26, 240))))
            self.stand(q, x, y, size, r.uniform(0, 360), 2.5, room=130, paint=(.45, .5, .42))

    def prop(self, mesh, x, y, size, yaw=0.0, room=90.0, gap=15.0, group="Street", z=2.5):
        """stand() for a prop of ArtSource/Env that fills a cube of 1 m: as big as `size`."""
        w, d, h = size
        if not self.clear(x, y, w, d, yaw, room, gap):
            return False
        self.put(mesh, x, y, z + h / 2, yaw, (w / 100, d / 100, h / 100), group=group)
        cc, ss = abs(math.cos(math.radians(yaw))), abs(math.sin(math.radians(yaw)))
        a, b = (w * cc + d * ss) / 2, (w * ss + d * cc) / 2
        self.block(x - a, y - b, x + a, y + b)
        self.posts.append((round(x, 1), round(y, 1), z + h / 2, w, d, h, round(yaw, 1)))
        return True

    def square_south(self, x0, y0, x1, y1):
        """The square's other half (it looked empty in the game, 2 Jan 2027): lawns gone wild, a street market, and the buses that were to fetch the people."""
        r = random.Random(23)
        ground, edge, grown = (.80, .84, .62), (.70, .70, .72), ("Grass", "Grass", "Grass2", "GrassLow", "GrassLow", "Weeds")
        # four lawns with a border of stone, old trees on them and benches that look at them
        for lx, ly, w, d in ((x0 + 2350, y0 + 7150, 2300, 1500), (x0 + 5500, y0 + 7200, 2300, 1500), (x0 + 1900, y0 + 4250, 1500, 1900), (x1 - 2200, y0 + 1150, 1900, 900)):
            for i in range(round(w / 500)):
                n = round(w / 500)
                self.put("Band", lx - w / 2 + w * (i + .5) / n, ly, 3.3, 0, (w / n / 500, d / 60, 1), "CityGround", ground, group="Street")
            for a, b, yaw, long in ((0, -d / 2, 0, w + 50), (0, d / 2, 0, w + 50), (-w / 2, 0, 90, d), (w / 2, 0, 90, d)):
                for i in range(4):
                    t = (i + .5) / 4 - .5
                    self.put("Band", lx + a + (t * long if yaw == 0 else 0), ly + b + (t * long if yaw else 0), 3.7, yaw, (long / 4 / 500, .8, 1), "CityConcrete", edge, group="Street")
            for _ in range(int(w * d / 2.4e4)):
                k = r.uniform(.6, 1.15)
                self.put(r.choice(grown), lx + r.uniform(-.48, .48) * w, ly + r.uniform(-.47, .47) * d, 2.6, r.uniform(0, 360), (k, k, k * r.uniform(.7, 1.1)), group="Grass")
            for _ in range(5):
                x, y = lx + r.uniform(-.4, .4) * w, ly + r.uniform(-.34, .34) * d
                self.stand(r.choice(("TreeA", "TreeB", "TreeC")), x, y, (34, 34, 240), r.uniform(0, 360), 2, s=r.uniform(.8, 1.15), room=130, gap=230, group="Trees")
            for i in range(3):
                self.stand("Bench" if i != 1 else "Planter", lx + (i - 1) * w * .32, ly + d / 2 + 95, (184, 50, 46) if i != 1 else (150, 150, 60), 0, 2.5, room=90)
                self.stand("Bench" if i != 2 else "Bin", lx + (i - 1) * w * .32, ly - d / 2 - 95, (184, 50, 46) if i != 2 else (50, 50, 84), 180, 2.5, room=90)
        # the market: two rows of stalls that look at each other, with what was sold there
        for row, (ly, face) in enumerate(((y1 - 2150, 0.0), (y1 - 1250, 180.0))):
            for i in range(7):
                x = x0 + 1150 + 480 * i + r.uniform(-30, 30)
                if r.random() < .12 or not self.stand("MarketStall", x, ly + r.uniform(-25, 25), (300, 220, 236), face + r.uniform(-5, 5), 2.5, room=110, gap=40, group="Cars"):
                    continue
                f = 1 if face == 0 else -1
                for _ in range(3):
                    q, size = r.choice((("Env:Crate_A", (80, 64, 62)), ("Env:Crate_B", (76, 76, 70)), ("Env:Crate_C", (110, 74, 70)), ("Barrel", (60, 60, 90)), ("Pallets", (124, 90, 44))))
                    a, b, yaw = x + r.uniform(-170, 170), ly - f * r.uniform(165, 240) if r.random() < .7 else ly + f * r.uniform(170, 260), r.uniform(0, 360)
                    if q[:3] == "Env":
                        self.prop(q, a, b, size, yaw, room=80)
                    else:
                        self.stand(q, a, b, size, yaw, 2.5, room=80, paint=r.choice(((.5, .62, .46), (.72, .34, .26), (.55, .62, .7))))
                for _ in range(2):
                    self.put(r.choice(("Papers", "Litter", "Papers")), x + r.uniform(-240, 240), ly + f * r.uniform(150, 420), 2.6, r.uniform(0, 360), group="Litter")
        # the buses: side by side, noses to the camp; the people queued between barriers, and what they carried still lies there
        for i, (turn, back) in enumerate(((2, 0), (-3, 60), (4, -40), (-11, 210))):
            x, y = x0 + 6900 + 620 * i, y1 - 2350 + back
            if not self.prop("Env:Bus", x, y, (1150, 290, 330), 90 + turn, room=150, gap=60, group="Cars"):
                continue
            for k in range(2):
                self.stand("RoadBlock", x + 300, y - 820 - 235 * k, (200, 50, 92), 90 + r.uniform(-8, 8), 2.5, room=90, glass=6)
            for _ in range(6):
                q = r.choice(("Suitcase", "Suitcase", "Suitcase", "Trolley", "Wheelchair", "Papers", "Litter"))
                a, b, yaw = x + r.uniform(-250, 280), y - r.uniform(680, 1150), r.uniform(0, 360)
                if q in ("Papers", "Litter"):
                    self.put(q, a, b, 2.6, yaw, group="Litter")
                else:
                    self.stand(q, a, b, {"Suitcase": (76, 40, 46), "Trolley": (110, 70, 100), "Wheelchair": (70, 100, 92)}[q], yaw, 2.5, room=80, paint=r.choice(((.5, .62, .46), (.72, .34, .26), (.55, .62, .7))))
        # behind the camp's tents: what was brought for the people, in stacks (here you come into the square)
        for cx, cy in ((x0 + 1500, y0 + 900), (x0 + 2500, y0 + 1050), (x0 + 3500, y0 + 850), (x0 + 6300, y0 + 1000)):
            for i in range(3):
                for j in range(2):
                    q, size = r.choice((("Env:Crate_A", (110, 84, 80)), ("Env:Crate_C", (130, 90, 88)), ("Env:Crate_B", (90, 90, 84)), ("Barrel", (60, 60, 90)), ("Pallets", (124, 90, 44))))
                    x, y, yaw = cx + 165 * (i - 1) + r.uniform(-14, 14), cy + 145 * (j - .5) + r.uniform(-12, 12), r.gauss(0, 6) + r.choice((0, 180))
                    if r.random() < .15:
                        continue
                    if q[:3] != "Env":
                        self.stand(q, x, y, size, yaw, 2.5, room=90, gap=2, paint=r.choice(((.5, .62, .46), (.55, .62, .7))))
                    elif self.prop(q, x, y, size, yaw, gap=2) and r.random() < .55:      # (a second one on top)
                        w, d, h = (v * r.uniform(.8, .95) for v in size)
                        self.put(q, x + r.uniform(-4, 4), y + r.uniform(-4, 4), 2.5 + size[2] + h / 2, yaw + r.uniform(-12, 12), (w / 100, d / 100, h / 100), group="Street")
                        self.posts.append((round(x, 1), round(y, 1), 2.5 + size[2] + h / 2, w, d, h, round(yaw, 1)))
            for _ in range(5):
                self.put(r.choice(("Papers", "Litter", "Papers")), cx + r.uniform(-450, 450), cy + r.uniform(-350, 350), 2.6, r.uniform(0, 360), group="Litter")
        # grass in the joints of the big fields
        for _ in range(260):
            i, t, k = r.randint(1, 7), r.random(), r.uniform(.3, .8)
            x, y = (x0 + (x1 - x0) * i / 8 + r.uniform(-24, 24), y0 + (y1 - y0) * t) if r.random() < .5 else (x0 + (x1 - x0) * t, y0 + (y1 - y0) * i / 8 + r.uniform(-24, 24))
            self.put(r.choice(("Grass", "GrassLow", "GrassLow", "Weeds")), x, y, 2.6, r.uniform(0, 360), (k, k, k * r.uniform(.6, 1.1)), group="Grass")
        # who kept order there: sandbags in a half circle, a lamp, a few barrels
        gx, gy = x0 + 5250, y1 - 1750
        for a in (-60, 0, 60):
            self.stand("Sandbags", gx + 330 * math.sin(math.radians(a)), gy - 330 * math.cos(math.radians(a)), (290, 46, 100), a, 2.5, room=90, gap=0)
        self.stand("FieldLamp", gx - 90, gy + 60, (110, 110, 250), 160, 2.5, room=90, glass=4)
        self.prop("Env:Crate_B", gx + 110, gy + 40, (90, 90, 80), 20)
        self.stand("Barrel", gx + 40, gy + 190, (60, 60, 90), 0, 2.5, room=80, paint=(.5, .62, .46))

    # ------------------------------------------------------------------------------------------------ what stood there as a gray box
    def over(self, b, mesh, yaw=None, s=None, dz=0.0, group="Cars", **kw):
        """A mesh that fills a cube of 1 m (the props of ArtSource/Env) in place of this box."""
        w, d, h = b["s"]
        yaw = (90.0 if d > w else 0.0) if yaw is None else yaw
        t = (d, w, h) if round(yaw) % 180 == 90 else (w, d, h)
        self.hide.add(b["name"])
        self.put(mesh, b["c"][0], b["c"][1], b["c"][2] + dz, b["yaw"] + yaw, s or tuple(v / 100 for v in t), group=group, **kw)

    def closed_end(self, b):
        """-1, 1: at which end of a long box a house stands (there a bus may stick into it)."""
        x, y, _ = b["c"]
        w, d, _ = b["s"]
        dx, dy, half = (1, 0, w / 2) if w > d else (0, 1, d / 2)
        a, c = (self.near.free(x + s * dx * half, y + s * dy * half, s * dx, s * dy, 900.0, 30.0) for s in (-1, 1))
        return -1 if a < c else 1

    def crash(self, x, y, e, long_y, far):
        """A bus or a wagon that stands in a house: the stones of the wall lie round the place where it went in."""
        q = random.Random(f"crash{x:.0f}{y:.0f}")
        dx, dy = (0, e) if long_y else (e, 0)
        t = next((t for t in range(0, int(far), 10) if any(r[4] > 100 for r in self.near.at(x + dx * t, y + dy * t))), None)
        if t is None:
            return
        for side in (-1, 1):
            a, b = x + dx * (t - 20) + dy * side * 165, y + dy * (t - 20) + dx * side * 165
            self.put("Pile", a, b, 0, q.uniform(0, 360), (.42, .42, .22), "CityDebris", group="Heaps")
            for _ in range(5):
                k = q.uniform(.15, .4)
                self.put("Chunk", a - dx * q.uniform(-20, 150) + dy * side * q.uniform(-10, 60), b - dy * q.uniform(-20, 150) + dx * side * q.uniform(-10, 60), k * 30, q.uniform(0, 360), (k, k * q.uniform(.7, 1.2), k * .7),
                         "CityBrick", group="Heaps", pitch=q.uniform(-25, 25), roll=q.uniform(-25, 25))

    def gray_things(self):
        r = self.r
        trains = {}
        for b in self.C.boxes:
            n, part, (x, y, z), (w, d, h), yaw = b["name"], b["folder"].split("/")[-1], b["c"], b["s"], b["yaw"]
            base = z - h / 2
            long_y = d > w
            if part == "Vehicles":
                if n.startswith("Car"):
                    self.hide.add(n)
                    if "_Top" in n:
                        continue
                    burnt = b["kind"] == "Fire"
                    q = random.Random(n)
                    if burnt or q.random() < .35:
                        self.put(q.choice(("Env:CarWreck_A", "Env:CarWreck_B")), x, y, 1.5, yaw, group="Cars")
                        if burnt:
                            self.fires.append((round(x, 1), round(y, 1), 12.0, round(q.uniform(.92, 1.12), 3)))
                    else:
                        self.put(q.choice(("CarSedan", "CarHatch", "CarVan")), x, y, 1.5, yaw, group="Cars", glass=q.choice((2, 3, 4, 0)),
                                 paint=q.choice(((.80, .78, .70), (.34, .44, .56), (.56, .20, .15), (.42, .50, .36), (.80, .68, .38))))
                elif n.startswith("Truck_Top"):
                    self.hide.add(n)
                elif n.startswith("Truck"):
                    self.hide.add(n)
                    self.put("Env:Truck", x, y, 151.5, yaw, (7.8, 2.5, 3.0), group="Cars")
                elif n.startswith("Bus"):
                    self.over(b, "Env:Bus", 0.0)
                elif n.startswith("Wagon"):
                    self.hide.add(n)
                    self.put("Wagon", x, y, 2, yaw, (.97, 1, 1), group="Cars", paint=r.choice(((.5, .56, .46), (.56, .36, .28), (.44, .5, .56))))
                elif n.startswith("Helicopter"):
                    self.hide.add(n)
                    self.put("Heli", x, y, 2.5, yaw + 90, group="Cars")
            elif part == "Chase":
                self.hide.add(n)
                if n.startswith("Wagon"):
                    ax = "x" if abs(d - 300) < 1 and abs(w - 300) > 1 else "y"       # (they are all 3 m wide)
                    trains.setdefault((round((y if ax == "x" else x) / 400), ax), []).append(b)
                elif "Under" in n:
                    self.put("Trailer", x, y, 1.5, 0 if w > d else 90, (1, 1, 1), group="Cars", paint=(.50, .30, .24))
                elif n.startswith("Bus"):
                    if any(o["name"].startswith("Bus_Across_Under") and math.dist(o["c"][:2], (x, y)) < 700 for o in self.C.boxes):
                        continue                 # (the trailer's wheels)
                    e, L = self.closed_end(b), 1150.0
                    k = e * (L / 2 - max(w, d) / 2)
                    self.put("Env:Bus", x + (0 if long_y else k), y + (k if long_y else 0), 166, 90 if long_y else 0, (11.5, 2.9, 3.3), group="Cars")
                    self.crash(x, y, e, long_y, L)
                elif n.startswith("Truck"):
                    self.over(b, "Env:Truck", dz=1.5)
                else:
                    self.put("Barricade", x, y, 1.5, 0, (w / 300, d / 300, 1), group="Cars", paint=(.6, .6, .54))
            elif part == "Closed":
                self.hide.add(n)
                L, a = max(w, d), 90.0 if long_y else 0.0
                m = max(1, round(L / 300))
                for i in range(m):
                    t = -L / 2 + L * i / m
                    for o in (-min(w, d) / 2 + 20, min(w, d) / 2 - 20):
                        self.put("FenceConcrete", x + (o if long_y else t), y + (t if long_y else o), 0, a, (L / m / 300, 1, 1.22), group="Cars")
            elif part == "Hiding":
                self.boxes[n] = ("CityBrick", (.9, .86, .84)) if b["kind"] == "Wall" else ("CityConcrete", WHITE)
            elif b["kind"] == "Rubble" and part in ("Rubble", "Plots"):
                self.hide.add(n)
                if "Stone" in n or part == "Plots":
                    self.put("Chunk", x, y, z, yaw, (w / 100, d / 100, h / 100), "CityConcrete", group="Heaps", pitch=b["pitch"], roll=b["roll"])
                else:
                    nx, ny = max(1, round(w / 420)), max(1, round(d / 420))
                    for i in range(nx):
                        for j in range(ny):
                            self.put("Pile", x - w / 2 + w * (i + .5) / nx, y - d / 2 + d * (j + .5) / ny, 0, r.choice((0, 180)) + r.uniform(-12, 12),
                                     (w / nx / 360 * r.uniform(1.05, 1.25), d / ny / 360 * r.uniform(1.05, 1.25), h / 280 * r.uniform(.9, 1.2)), "CityDebris", group="Heaps")
            elif part == "Plots":
                q = n.split("_")[0]
                if q in ("Bin", "Bench", "Shed", "Slide", "Sandpit"):
                    self.hide.add(n)
                    m = {"Bin": "Dumpster", "Slide": "Playground"}.get(q, q)
                    self.put(m, x + (30 if q == "Slide" else 0), y, 0, yaw, group="Street", paint=r.choice(((.5, .62, .46), (.55, .62, .7), (.72, .34, .26), (.85, .74, .4))), glass=2)
            elif part == "Gaps":
                self.boxes[n] = ("CityBrick", r.choice(BRICKS[:4]))
                if min(w, d) > 20:
                    self.put("Cube", x, y, z + h / 2 + 4, 0, (w / 100 + .1, d / 100 + .1, .08), "CityConcrete")
        self.trains(trains)

    def trains(self, trains):
        """The long wagons of the chase: one crawl way has the middle of a wagon over it, the others follow on both sides."""
        r = self.r
        for (_, axis), some in trains.items():
            i = 1 if axis == "y" else 0
            lo = min(b["c"][i] - b["s"][i] / 2 for b in some)
            hi = max(b["c"][i] + b["s"][i] / 2 for b in some)
            across = some[0]["c"][1 - i]
            under = [b["c"][i] for b in some if "Under" in b["name"]]
            spans = []
            if under:
                u = under[0]
                spans.append((u - 620, u + 620))
                for a, c in ((lo, u - 620), (u + 620, hi)):
                    n = max(0, round((c - a) / 1240))
                    spans += [(a + (c - a) * k / n, a + (c - a) * (k + 1) / n) for k in range(n)]
            else:
                n = max(1, round((hi - lo) / 1240))
                spans = [(lo + (hi - lo) * k / n, lo + (hi - lo) * (k + 1) / n) for k in range(n)]
            paint = r.choice(((.5, .56, .46), (.58, .36, .28), (.44, .5, .56)))
            for a, c in spans:
                m = (a + c) / 2
                self.put("Wagon", across if i else m, m if i else across, 2, 90 if i else 0, ((c - a) / 1290, 1, 1), group="Cars", paint=tuple(v * r.uniform(.85, 1.1) for v in paint))

    # ------------------------------------------------------------------------------------------------ the ten buildings you can enter
    def buildings(self):
        C, r = self.C, self.r
        self.rooms = {}
        for name, rc in self.enter.items():
            cf = ROOMS[name]
            mine = [b for b in C.boxes if b["folder"].split("/")[-1] == name]
            floors = [b for b in mine if b["kind"] in ("Floor", "Roof") and b["s"][2] <= 60 and b["s"][0] > 100 and b["s"][1] > 100]
            lid = Near([(b["c"][0] - b["s"][0] / 2, b["c"][1] - b["s"][1] / 2, b["c"][0] + b["s"][0] / 2, b["c"][1] + b["s"][1] / 2, b["c"][2], "") for b in floors])
            self.rooms[name] = (floors, lid)
            top = max(b["c"][2] + b["s"][2] / 2 for b in mine)
            high = cf["h"]
            for b in mine:
                (x, y, z), (w, d, h), kind, n = b["c"], b["s"], b["kind"], b["name"]
                if kind == "Wall":
                    line = round(y / 50) if w > d else round(x / 50)
                    q = random.Random(f"{name}{line}{w > d}{int(z // high)}")
                    tile, tints = cf["wall"]
                    self.boxes[n] = (f"{tile}@{high:.0f}" if tile in STOREY else tile, q.choice(tints))
                    if "_Wall" in n and abs(min(w, d) - 30) < .5:
                        self.clad(b, cf, lid, top)
                elif kind == "Floor":
                    self.boxes[n] = (cf["floor"], WHITE)
                    self.ceiling(x, y, z - h / 2, w, d, "CityCeiling")
                elif kind == "Roof":
                    self.boxes[n] = ("CityRoof" if h < 80 else "CityConcrete", WHITE)
                    if z + h / 2 > top - 60:
                        self.ceiling(x, y, z - h / 2, w, d, cf.get("ceiling", "CityCeiling"))
                elif kind == "Stair":
                    self.boxes[n] = ("CityConcrete", (.9, .9, .88))
                elif kind == "Rubble" and not n.startswith("School_WeakCeiling"):
                    self.fallen(b, n, x, y, z, w, d, h)
            self.ground_floor(name, rc, cf, floors)
        self.openings_()

    def fallen(self, b, n, x, y, z, w, d, h):
        """What came down inside a house: no smooth boxes, but heaps and broken slabs over them."""
        r = self.r

        def slab(px, py, pz, sx, sy, sz, yaw=None, tilt=30.0):
            self.put("Chunk", px, py, pz, r.uniform(0, 360) if yaw is None else yaw, (sx / 145, sy / 115, sz / 100), "CityConcrete", group="Heaps", pitch=r.uniform(-tilt, tilt), roll=r.uniform(-tilt, tilt))
        if "Stone" in n:
            self.hide.add(n)
            self.put("Chunk", x, y, z, b["yaw"], (w / 145, d / 115, h / 100), "CityConcrete", group="Heaps")
        elif "_Ceiling" in n:                      # (a corridor full to the ceiling; its box stays as something to bump into)
            self.hide.add(n)
            L, across = (w, d) if w > d else (d, w)
            ax, ay = (1, 0) if w > d else (0, 1)
            base = z - h / 2
            self.put("Cube", x, y, z, 0, ((L - 330 if ax else across - 4) / 100, (L - 330 if ay else across - 4) / 100, (h - 6) / 100), "CityDebris", group="Heaps")
            for s in (-1, 1):
                px, py = x + ax * s * (L / 2 - 165), y + ay * s * (L / 2 - 165)
                self.put("Pile", px, py, base, (0 if ax else 90) + r.choice((0, 180)), (.86, across / 400, h / 318), "CityDebris", group="Heaps")
                for _ in range(5):
                    u, v = r.uniform(-90, 120), r.uniform(-.36, .36) * across
                    slab(px + ax * s * u + ay * v, py + ay * s * u + ax * v, base + max(30, h * .62 - max(0, u) * 1.5) + r.uniform(-20, 30), r.uniform(90, 190), r.uniform(60, 120), r.uniform(18, 30), None, 42)
                slab(px + ax * s * 60, py + ay * s * 60, base + h - 62, 230, across * .7, 22, 0 if ax else 90, 24)
        else:                                      # on the stairs, in a door
            self.boxes[n] = ("CityDebris", WHITE)
            thin_x = w < d
            for s in (-1, 1):
                for _ in range(3 if "Door" in n else 1):
                    u, k = r.uniform(-.4, .4) * max(w, d), r.uniform(.2, .95)
                    slab(x + (s * w / 2 if thin_x else u), y + (u if thin_x else s * d / 2), z - h / 2 + h * k, r.uniform(40, 90), r.uniform(35, 70), r.uniform(14, 34), None, 50)
            slab(x + r.uniform(-.2, .2) * w, y + r.uniform(-.3, .3) * d, z + h / 2, r.uniform(50, 90), r.uniform(45, 80), r.uniform(16, 36), None, 30)
            if "Door" in n:
                for s in (-1, 1):
                    self.put("Heap", x + (s * 34 if thin_x else 0), y + (0 if thin_x else s * 34), z - h / 2, r.uniform(0, 360), (.36, .36, .7), "CityDebris", group="Heaps")

    def ceiling(self, x, y, z, w, d, tile):
        """In pieces of up to 12 m: Unreal hides a piece by the distance of its middle."""
        nx, ny = math.ceil(w / 1200), math.ceil(d / 1200)
        for i in range(nx):
            for j in range(ny):
                self.put("Cube", x - w / 2 + w * (i + .5) / nx, y - d / 2 + d * (j + .5) / ny, z - 1.2, 0, (w / nx / 100 - (.02 if nx == 1 else 0), d / ny / 100 - (.02 if ny == 1 else 0), .024), tile, group="Ceilings")

    def indoors(self, lid, x, y, z):
        """Is there a ceiling above this point? (the roof of a lower wing beside it does not count)"""
        return any(r[4] > z for r in lid.at(x, y))

    def clad(self, b, cf, lid, top):
        """The outside of an outside wall: 4 cm of plaster, brick or panels in front of the gray box (inside it keeps the room's wall)."""
        (x, y, z), (w, d, h) = b["c"], b["s"]
        dx, dy = (0, 1) if w > d else (1, 0)
        tile, tint = cf["out"]
        for s in (-1, 1):
            px, py = x + s * dx * 60, y + s * dy * 60
            if self.indoors(lid, px, py, z):
                continue
            self.put("Cube", x + s * dx * 17, y + s * dy * 17, z, 0, ((w + (8 if dx == 0 else 0)) / 100 if dx == 0 else .04, (d + (8 if dy == 0 else 0)) / 100 if dy == 0 else .04, h / 100), tile, tint)
            if z - h / 2 < 1 and h > 40:
                self.put("Cube", x + s * dx * 20, y + s * dy * 20, 30, 0, ((w + 6) / 100 if dx == 0 else .05, (d + 6) / 100 if dy == 0 else .05, .6), "CityConcrete", (.8, .8, .8))
            if z + h / 2 > top - 60 and h > 40:
                self.put("Cube", x + s * dx * 16, y + s * dy * 16, z + h / 2 + 4, 0, ((w + 40) / 100 if dx == 0 else .5, (d + 40) / 100 if dy == 0 else .5, .16), "CityConcrete", (.9, .9, .9))
            elif h > 250:
                self.put("Cube", x + s * dx * 20, y + s * dy * 20, z + h / 2 - 8, 0, ((w + 10) / 100 if dx == 0 else .06, (d + 10) / 100 if dy == 0 else .06, .14), "CityConcrete", (.95, .94, .9))

        L, t = (w, d) if w > d else (d, w)       # at a corner you see the end of one of the two walls
        ax, ay = (1, 0) if w > d else (0, 1)
        for s in (-1, 1):
            ex, ey = x + s * ax * L / 2, y + s * ay * L / 2
            if self.indoors(lid, ex + s * ax * 60, ey + s * ay * 60, z) or all(self.indoors(lid, ex + s * ax * 10 + q * ay * 60, ey + s * ay * 10 + q * ax * 60, z) for q in (-1, 1)):
                continue
            if any(abs(o[2] - ex) < o[5] / 2 + 8 and abs(o[3] - ey) < o[5] / 2 + 8 for o in self.C.openings if o[0] == b["folder"].split("/")[-1]):
                continue
            self.put("Cube", ex + s * ax * 2, ey + s * ay * 2, z, 0, (.04 if ax else .38, .04 if ay else .38, h / 100), tile, tint)

    def ground_floor(self, name, rc, cf, floors):
        z = 1.6
        first = min((b["c"][2] for b in floors if b["kind"] == "Floor"), default=None)
        if name == "School":
            rs = [(*self.C.spot("School", *w[:2]), *self.C.spot("School", *w[2:])) for w in self.C.SCHOOL_WINGS]
        else:
            rs = [rc]
        del first
        for q in rs:
            x0, x1, y0, y1 = min(q[0], q[2]) + 20, max(q[0], q[2]) - 20, min(q[1], q[3]) + 20, max(q[1], q[3]) - 20
            nx, ny = max(1, round((x1 - x0) / 1500)), max(1, round((y1 - y0) / 1500))
            for i in range(nx):
                for j in range(ny):
                    self.put("Cube", x0 + (x1 - x0) * (i + .5) / nx, y0 + (y1 - y0) * (j + .5) / ny, z - 1.5 + self.r.uniform(0, .02), 0,
                             ((x1 - x0) / nx / 100, (y1 - y0) / ny / 100, .03), cf["ground"], group="Floors")

    def openings_(self):
        """Frames in every window and door."""
        r = self.r
        for name, axis, x, y, t, w, low, high in self.C.openings:
            if name not in self.enter:
                continue
            cf, (floors, lid) = ROOMS[name], self.rooms[name]
            dx, dy = (0, 1) if axis == "x" else (1, 0)
            side = [self.indoors(lid, x + s * dx * 60, y + s * dy * 60, (low + high) / 2) for s in (-1, 1)]
            outside = t > 20 and side[0] != side[1]
            s = 1 if side[0] else -1             # where outside is
            yaw = {(0, 1): 0.0, (0, -1): 180.0, (1, 0): -90.0, (-1, 0): 90.0}[(dx * s, dy * s)]
            h = high - low
            base = low % cf["h"]
            paint = cf["paint"]
            if outside and base > 40:
                k = r.random()
                up = low > 300                   # (a window you can jump through has nothing in the middle)
                watch = math.dist((x, y), street_fight.EYE[:2]) < 300 and low > 300       # (here you watch the fight in the street: no splinters before it)
                self.put("OpenWinD" if watch else "OpenWinA" if not up or k < .45 else "OpenWinB" if k < .85 else "OpenWinC", x + dx * s * 15, y + dy * s * 15, low, yaw, (w / 150, 1, h / 120), "", WHITE, 0, paint, group="Windows")
            elif outside and h > 150:
                self.put("OpenDoor" if w < 190 else "OpenGate", x + dx * s * 15, y + dy * s * 15, low, yaw, (w / (120 if w < 190 else 300), 1, h / 220), "", WHITE, 0, paint, group="Windows")
            elif h > 150 and w < 400:
                leaf = w < 170 and r.random() < .55
                self.put("InDoor" if leaf else "InFrame", x, y, low, yaw + (180 if r.random() < .5 else 0), (w / 120, t / 15, h / 220), "", WHITE, 0, paint, group="Windows")

    def ground(self):
        """What the ground is made of."""
        for b in self.C.boxes:
            if b["folder"].endswith("/Ground"):
                n = b["name"]
                self.boxes[n] = ("CityGround", WHITE) if b["kind"] == "Ground" or "rail_yard" in n or "lane_to" in n else \
                    ("CityPavement", WHITE) if "square" in n or "church" in n or "school_yard" in n else ("CityRoad", WHITE)

    def furniture(self):
        """What stood in the rooms as gray boxes, and the rest of a room along its walls."""
        r = self.r
        for b in self.C.boxes:
            n, (x, y, z), (w, d, h) = b["name"], b["c"], b["s"]
            part = b["folder"].split("/")[-1]
            if part not in ("Things", "Market", "Cinema", "Church") or b["kind"] not in ("Thing", "Mark"):
                continue
            base = z - h / 2
            if "Shelf" in n:
                self.over(b, r.choice(("Env:ShelfRow", "Env:Shelf_A", "Env:Shelf_B")), group="Rooms")
            elif "Stall" in n:
                self.hide.add(n)
                self.put("MarketStall", x, y, base, (90 if d > w else 0) + r.choice((0, 180)), (max(w, d) / 300, min(w, d) / 220, 1), group="Rooms", paint=r.choice(PAINTS))
            elif "Crates" in n:
                self.over(b, r.choice(("Env:Crate_A", "Env:Crate_B", "Env:Crate_C")), group="Rooms")
            elif n.startswith("School_Desk"):
                self.hide.add(n)
                self.put("SchoolDesk", x + r.uniform(-4, 4), y + r.uniform(-4, 4), base, r.gauss(0, 3), (1, d / 200, 1), group="Rooms", paint=r.choice(((.62, .72, .62), (.7, .7, .6))))
            elif "LabTable" in n:
                self.over(b, "Env:LabTable", group="Rooms")
            elif "Bed" in n:
                self.over(b, "Env:MedBed", group="Rooms")
            elif "Seats" in n:
                self.hide.add(n)
                m = int(max(w, d) / 56)
                for i in range(m):
                    t = -max(w, d) / 2 + max(w, d) * (i + .5) / m
                    if r.random() > .06:
                        self.put("CinemaSeat", x + (t if w > d else 0), y + (0 if w > d else t), base, 90 if d > w else 0, group="Rooms", paint=(.52, .12, .10))
            elif "Screen" in n:
                self.boxes[n] = ("CityCeiling", WHITE)
            elif "Counter" in n:
                self.over(b, "Env:Counter", group="Rooms")
            elif "Police_Desk" in n:
                self.boxes[n] = ("CityParquet", (.8, .8, .8))
            elif n.startswith("Church_Bench"):
                self.hide.add(n)
                self.put("Pew", x, y, base, 90 if d > w else 0, (max(w, d) / 500, 1, 1), group="Rooms")
            elif "Altar" in n:
                self.hide.add(n)
                self.put("Altar", x, y, base, 90 if d > w else 0, group="Rooms")
            elif "Device" in n:
                self.over(b, "Env:Machine", group="Rooms")
        for name in self.enter:
            self.fill(name)
            self.isles(name)
            self.hang(name)
        self.ceiling_lamps()
        keep, self.r = self.r, random.Random(29)         # (numbers of its own: everything else stays where it was)
        self.isles("Market", MORE_GOODS, (80.0, 45.0, 70.0))
        self.under_the_sky("Market")
        self.rugs("Apartments")
        self.r = keep

    def under_the_sky(self, name):
        """Where the roof fell in: its pieces lie below the hole, and grass grows in the daylight."""
        r = self.r
        lid = self.rooms[name][1]
        x0, y0, x1, y1 = self.enter[name]
        for i in range(int((x1 - x0) / 110)):
            for j in range(int((y1 - y0) / 110)):
                x, y = x0 + (i + .5) * 110 + r.uniform(-40, 40), y0 + (j + .5) * 110 + r.uniform(-40, 40)
                if lid.at(x, y) or any(q[0] - 30 < x < q[2] + 30 and q[1] - 30 < y < q[3] + 30 and q[4] < 100 < q[5] + 60
                                       for a in (-1, 0, 1) for b in (-1, 0, 1) for q in self.inner.get((int(x // 2000) + a, int(y // 2000) + b), ())):
                    continue
                way = min((math.dist(v[:2], (x, y)) for a in (-1, 0, 1) for b in (-1, 0, 1) for v in self.way3.get((int(x // 400) + a, int(y // 400) + b), ()) if abs(v[2]) < 120), default=999)
                k = r.uniform(.5, .95)
                self.put(r.choice(("Grass", "GrassLow", "GrassLow", "Weeds")), x, y, 1.0, r.uniform(0, 360), (k, k, k * r.uniform(.5, .9)), group="Grass")
                if r.random() < .3:
                    self.put(r.choice(("Litter", "Litter", "Papers")), x, y, 1.6, r.uniform(0, 360), (.8, .8, 1), group="Litter")
                if way > 170 and r.random() < .2:
                    k = r.uniform(.35, .6)
                    self.put("Heap", x, y, 0, r.uniform(0, 360), (k, k, k * .6), "CityDebris", group="Heaps")
                if way > 150 and r.random() < .16:       # (a sheet of the roof, half on a stone)
                    self.put("Cube", x, y, 15, r.uniform(0, 360), (r.uniform(1.0, 1.9), r.uniform(.7, 1.0), .015), "CitySheet", r.choice(SHEETS), pitch=r.uniform(4, 9), roll=r.uniform(-7, 7), group="Heaps")

    def rugs(self, name):
        """Under most tables of the flats lies a rug: a border and a field in another colour."""
        r = self.r
        x0, y0, x1, y1 = self.enter[name]
        for t in [t for t in self.items.get(("Table", "", "Rooms"), ()) if x0 < t[0] < x1 and y0 < t[1] < y1 and r.random() < .8]:
            x, y, z, yaw, hw, hd = t[0], t[1], t[2], t[3] + r.gauss(0, 7), r.uniform(125, 155), r.uniform(95, 115)
            far = math.hypot(hw, hd)
            if any(q[4] < z + 100 and q[5] > z + 5 and q[0] < x + far and q[2] > x - far and q[1] < y + far and q[3] > y - far
                   for i in (-1, 0, 1) for j in (-1, 0, 1) for q in self.inner.get((int(x // 2000) + i, int(y // 2000) + j), ())):
                continue
            field, border = r.choice((((.62, .9, 1.5), (1.1, 1.3, 1.2)), ((.95, 1.0, .9), (.45, .9, .9)), ((.8, 2.2, 1.2), (1.3, 2.6, 1.4)), ((.55, .7, .7), (1.2, 2.0, 1.3))))
            z = max(z, 2.1)          # (the tiles of the ground floor end at 1.6 cm: 13 rugs lay hidden under them)
            self.put("Band", x, y, z, yaw, (hw / 250, hd / 30, 1), "Carpet", border, group="Rooms")
            self.put("Band", x, y, z + .5, yaw, ((hw - 16) / 250, (hd - 16) / 30, 1), "Carpet", field, group="Rooms")

    def isles(self, name, some=None, near=(95.0, 75.0, 80.0)):
        """What stands in the middle of a room: beds, desks, tables with chairs, screens. Further from the ways than the things along the walls."""
        some = some or ISLES.get(name)
        if not some:
            return
        r = self.r
        floors, lid = self.rooms[name]
        sets, step, much = some
        x0, y0, x1, y1 = self.enter[name]
        opens = [o for o in self.C.openings if o[0] == name]
        levels = sorted({0.5, *(round(b["c"][2] + b["s"][2] / 2, 1) for b in floors if b["kind"] == "Floor")})
        for floor in levels:
            turn = {}
            for i in range(int((x1 - x0) / step)):
                for j in range(int((y1 - y0) / step)):
                    x, y, base = x0 + (i + .5) * step + r.uniform(-25, 25), y0 + (j + .5) * step + r.uniform(-25, 25), floor
                    if r.random() > much or not self.indoors(lid, x, y, base + 50) or base > 1 and not any(abs(q[4] + 15 - base) < 5 for q in lid.at(x, y)):
                        continue
                    yaw = turn.setdefault((i // 4, j // 4), r.choice((0, 90, 180, 270))) + r.gauss(0, 3)
                    c, k = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                    parts = r.choice(sets)
                    across = round(yaw / 90) % 2
                    hw = max(abs(q[2]) + q[1][0] / 2 for q in parts)
                    hd = max(abs(q[3]) + q[1][1] / 2 for q in parts)
                    if across:
                        hw, hd = hd, hw
                    if any(abs(x - o[2]) < hw + o[5] / 2 + 110 and abs(y - o[3]) < hd + o[5] / 2 + 110 and o[6] < base + 200 and o[7] > base + 20 for o in opens) or not self.spot_free(x, y, base, hw, hd, *near):
                        continue
                    for mesh, size, u, v, more, solid, fallen in parts:
                        base = floor + (90 if mesh == "Env:Equipment_A" else 0)          # (it stands on the table)
                        px, py, w = x + c * u - k * v + r.uniform(-4, 4), y + k * u + c * v + r.uniform(-4, 4), yaw + more + r.gauss(0, 5)
                        if fallen and r.random() < .4:        # (lies on its side, and not in the wall behind it)
                            w += r.uniform(-60, 60)
                            for o in (0, 180, 90, 270):
                                if self.indoors(lid, px - 115 * math.sin(math.radians(w + o)), py + 115 * math.cos(math.radians(w + o)), base + 50):
                                    w += o
                                    break
                            self.put(mesh, px, py, base + size[0] / 2, w, group="Rooms", roll=90.0, paint=r.choice(PAINTS))
                        elif mesh.startswith("Env:"):
                            self.put(mesh, px, py, base + size[2] / 2 + .5, w, tuple(q / 100 for q in size), group="Rooms")
                        else:
                            self.put(mesh, px, py, base + .5, w, group="Rooms", paint=r.choice(PAINTS))
                        if solid:
                            q = (size[1], size[0]) if (across + round(more / 90)) % 2 else size[:2]
                            self.posts.append((round(px, 1), round(py, 1), base + size[2] / 2, *q, size[2], 0.0))
                    self.isle_used.append((x, y, floor, hw, hd))

    def spot_free(self, px, py, base, hw, hd, gap=95.0, thing=75.0, isle=80.0):
        if not hasattr(self, "isle_used"):
            self.isle_used = []
        self.room_free(px, py, base, 2, 2, (1, 0), 0, 1, "")         # (makes its lists)
        i0, j0 = int(px // 2000), int(py // 2000)
        for i in (i0 - 1, i0, i0 + 1):
            for j in (j0 - 1, j0, j0 + 1):
                for q in self.inner.get((i, j), ()):
                    if q[4] < base + 170 and q[5] > base + 10 and q[0] < px + hw + gap and q[2] > px - hw - gap and q[1] < py + hd + gap and q[3] > py - hd - gap:
                        return False
        for q in self.posts:
            if abs(q[2] - base) < 200 and abs(q[0] - px) < hw + q[3] / 2 + thing and abs(q[1] - py) < hd + q[4] / 2 + thing:
                return False
        if any(abs(q[2] - base) < 100 and abs(q[0] - px) < hw + q[3] + isle and abs(q[1] - py) < hd + q[4] + isle for q in self.isle_used):
            return False
        for i in range(int((px - 400) // 400), int((px + 400) // 400) + 1):
            for j in range(int((py - 400) // 400), int((py + 400) // 400) + 1):
                for v in self.way3.get((i, j), ()):
                    if abs(v[2] - base) < 120 and abs(v[0] - px) < hw + 80 and abs(v[1] - py) < hd + 80:
                        return False
        return not any(base - 50 < q[2] < base + 250 and abs(q[0] - px) < 300 and abs(q[1] - py) < 300 for q in KEEP_FREE)

    def hang(self, name):
        """On the walls: boards, clocks, pictures, a fire extinguisher."""
        some = WALLS.get(name)
        if not some:
            return
        r = self.r
        floors, lid = self.rooms[name]
        opens = [o for o in self.C.openings if o[0] == name]
        walls = [b for b in self.C.boxes if b["folder"].split("/")[-1] == name and b["kind"] == "Wall" and b["s"][2] > 250]
        hung = []
        for b in walls:
            (x, y, z), (w, d, h) = b["c"], b["s"]
            L, t, along = (w, d, (1, 0)) if w > d else (d, w, (0, 1))
            base = z - h / 2
            for s in (-1, 1):
                nx, ny = (0, s) if along == (1, 0) else (s, 0)
                if L < 130 or not self.indoors(lid, x + nx * (t / 2 + 50), y + ny * (t / 2 + 50), z):
                    continue
                yaw = {(0, 1): 0.0, (0, -1): 180.0, (1, 0): -90.0, (-1, 0): 90.0}[(nx, ny)]
                a = -L / 2 + r.uniform(20, 300)
                while a < L / 2 - 40:
                    mesh, wide, tall, up = r.choice(some)
                    c = a + wide / 2
                    a += wide + r.uniform(160, 900)
                    if c + wide / 2 > L / 2 - 12:
                        continue
                    px, py = x + along[0] * c + nx * (t / 2 + .6), y + along[1] * c + ny * (t / 2 + .6)
                    if any(abs(px - o[2]) * along[0] + abs(py - o[3]) * along[1] < wide / 2 + o[5] / 2 + 14 and abs(px - o[2]) * along[1] + abs(py - o[3]) * along[0] < 40
                           and o[6] < base + up + tall / 2 and o[7] > base + up - tall / 2 for o in opens):
                        continue
                    if any(q[0] == mesh and abs(q[3] - base) < 50 and math.dist(q[1:3], (px, py)) < (600 if mesh == "Env:PosterFrame" else 1500) for q in hung):
                        continue
                    hung.append((mesh, px, py, base))
                    if mesh.startswith("Env:"):
                        self.put(mesh, px, py, base + up, yaw, group="Rooms")
                    else:
                        self.put(mesh, px, py, base + up - tall / 2, yaw, group="Rooms", paint=(.24, .36, .29) if mesh == "Blackboard" else r.choice(PAINTS))

    def ceiling_lamps(self):
        """Every light in a room hangs on something."""
        r = self.r
        small = [b for b in self.C.boxes if b["folder"].endswith("/Hiding") and b["kind"] == "Roof"]
        for x, y, z, _radius in self.C.lights:
            for b in small:
                if abs(x - b["c"][0]) < b["s"][0] / 2 and abs(y - b["c"][1]) < b["s"][1] / 2:
                    self.put("Env:CeilingLamp", x, y, b["c"][2] - b["s"][2] / 2 - 2.4, 90.0 if b["s"][1] > b["s"][0] else 0.0, group="Rooms")
            for name, (floors, lid) in self.rooms.items():
                under = min((q[4] - 17.4 for q in lid.at(x, y) if q[4] > z - 40), default=None)
                if under is None:
                    # right under the joint of two roof plates (six in the market hall); no random number, or all furniture after it would move
                    joint = [q[4] - 17.4 for e in (-1, 1) for q in lid.at(x + e, y + e) if q[4] > z - 40]
                    if joint:
                        self.put("Env:CeilingLamp", x, y, min(joint), 0.0, group="Rooms")
                        break
                    continue
                if name in ("Apartments", "Church", "Shop"):
                    self.put("HangLamp", x, y, under, r.uniform(0, 360), group="Rooms", paint=r.choice(PAINTS))
                else:
                    self.put("Env:CeilingLamp", x, y, under, 90.0 * r.randint(0, 1), group="Rooms")
                break

    def fill(self, name):
        """Furniture along the walls of the rooms: only where nobody walks, and with room to pass in front."""
        r, cf = self.r, ROOMS[name]
        floors, lid = self.rooms[name]
        walls = [b for b in self.C.boxes if b["folder"].split("/")[-1] == name and b["kind"] == "Wall" and b["s"][2] > 250]
        opens = [o for o in self.C.openings if o[0] == name]
        used = []
        for b in walls:
            (x, y, z), (w, d, h) = b["c"], b["s"]
            L, t, along = (w, d, (1, 0)) if w > d else (d, w, (0, 1))
            base = z - h / 2
            if L < 150:
                continue
            for s in (-1, 1):
                nx, ny = (0, s) if along == (1, 0) else (s, 0)
                if not lid.at(x + nx * (t / 2 + 50), y + ny * (t / 2 + 50)):
                    continue
                yaw = {(0, 1): 0.0, (0, -1): 180.0, (1, 0): -90.0, (-1, 0): 90.0}[(nx, ny)]
                a = -L / 2 + r.uniform(20, 160)
                while a < L / 2 - 60:
                    mesh, size, solid = r.choice(cf["things"])
                    fw, fd, fh = size
                    c = a + fw / 2
                    a += fw + r.uniform(30, 420)
                    if c + fw / 2 > L / 2 - 8 or r.random() > cf.get("much", .8):
                        continue
                    px, py = x + along[0] * c + nx * (t / 2 + fd / 2 + 2), y + along[1] * c + ny * (t / 2 + fd / 2 + 2)
                    if any(abs(px - o[2]) < (fw if along[0] else fd) / 2 + o[5] / 2 + 60 and abs(py - o[3]) < (fd if along[0] else fw) / 2 + o[5] / 2 + 60 and o[6] < base + fh and o[7] > base + 20 for o in opens):
                        continue
                    if any(abs(px - q[0]) < (fw + q[3]) / 2 + 6 and abs(py - q[1]) < (fw + q[3]) / 2 + 6 and abs(base - q[2]) < 100 for q in used):
                        continue
                    if not self.room_free(px, py, base, fw, fd, along, nx, ny, name) or not lid.at(px, py):
                        continue
                    used.append((px, py, base, max(fw, fd)))
                    if mesh.startswith("Env:") and fd > fw:         # (the long side of the mesh is its x: a bed stands with its head to the wall)
                        self.put(mesh, px, py, base + fh / 2 + .5, yaw + 90, (fd / 100, fw / 100, fh / 100), group="Rooms")
                    elif mesh.startswith("Env:"):
                        self.put(mesh, px, py, base + fh / 2 + .5, yaw, (fw / 100, fd / 100, fh / 100), group="Rooms")
                    else:
                        self.put(mesh, px, py, base + .5, yaw, group="Rooms", paint=r.choice(PAINTS), glass=r.choice(GLASS))
                    if solid:
                        q = (fw, fd) if along[0] else (fd, fw)
                        self.posts.append((round(px, 1), round(py, 1), base + fh / 2, *q, fh, 0.0))
            # on the floor in front of it
        for b in floors:
            if b["kind"] != "Floor":
                continue
            (x, y, z), (w, d, h) = b["c"], b["s"]
            for _ in range(int(w * d / 140000)):
                self.put(r.choice(("Papers", "Papers", "Litter")), x + r.uniform(-.5, .5) * w, y + r.uniform(-.5, .5) * d, z + h / 2 + .2, r.uniform(0, 360), (.7, .7, 1), group="Litter")
        x0, y0, x1, y1 = self.enter[name]
        for _ in range(int((x1 - x0) * (y1 - y0) / 140000)):
            x, y = r.uniform(x0 + 60, x1 - 60), r.uniform(y0 + 60, y1 - 60)
            if lid.at(x, y):
                self.put(r.choice(("Papers", "Papers", "Litter")), x, y, 1.8, r.uniform(0, 360), (.7, .7, 1), group="Litter")

    def room_free(self, px, py, base, fw, fd, along, nx, ny, name):
        """Nothing stands there, no way goes through it, and you can still pass in front of it."""
        hw, hd = (fw / 2, fd / 2) if along[0] else (fd / 2, fw / 2)
        if not hasattr(self, "inner"):
            self.inner = {}
            for b in self.C.boxes:
                p = b["folder"].split("/")[-1]
                if p in self.enter or p in ("Things",):
                    c, s = b["c"], b["s"]
                    k = (int(c[0] // 2000), int(c[1] // 2000))
                    self.inner.setdefault(k, []).append((c[0] - s[0] / 2, c[1] - s[1] / 2, c[0] + s[0] / 2, c[1] + s[1] / 2, c[2] - s[2] / 2, c[2] + s[2] / 2))
            self.way3 = {}
            for w in self.C.tours.values():
                for p, q in zip(w, w[1:]):
                    L = max(1, int(math.dist(p[:2], q[:2]) // 40))
                    for i in range(L + 1):
                        v = [p[k] + (q[k] - p[k]) * i / L for k in range(3)]
                        self.way3.setdefault((int(v[0] // 400), int(v[1] // 400)), []).append(v)
        fx, fy = px + nx * (fd / 2 + 55), py + ny * (fd / 2 + 55)       # the middle of the 110 cm in front
        i0, j0 = int(px // 2000), int(py // 2000)
        for i in (i0 - 1, i0, i0 + 1):
            for j in (j0 - 1, j0, j0 + 1):
                for q in self.inner.get((i, j), ()):
                    if q[4] < base + 170 and q[5] > base + 10:
                        if q[0] < px + hw - 1 and q[2] > px - hw + 1 and q[1] < py + hd - 1 and q[3] > py - hd + 1:
                            return False
                        if q[0] < fx + (hw if along[0] else 50) and q[2] > fx - (hw if along[0] else 50) and q[1] < fy + (50 if along[0] else hd) and q[3] > fy - (50 if along[0] else hd):
                            return False
        for i in range(int((px - 250) // 400), int((px + 250) // 400) + 1):
            for j in range(int((py - 250) // 400), int((py + 250) // 400) + 1):
                for v in self.way3.get((i, j), ()):
                    if abs(v[2] - base) < 120 and abs(v[0] - px) < hw + 62 and abs(v[1] - py) < hd + 62:
                        return False
        return not any(base - 50 < q[2] < base + 250 and abs(q[0] - px) < 300 and abs(q[1] - py) < 300 for q in KEEP_FREE)


# tall columns of smoke behind the houses, seen from far away: x, y, how big (1: 16 m wide, 36 m high). The two biggest stand outside the city.
SMOKES = [(26200, 21800, 2.6), (47200, -33900, 2.2), (-8200, -20500, 2.4), (69300, 15400, 2.8), (31200, -14300, 1.7), (93000, -43000, 6.0), (-34000, 21000, 5.0)]
def later_looks(d):
    """What stands in the closed streets after you were in the school: {box: [(mesh, wall, x, y, z, yaw, pitch, roll, (sx, sy, sz))]}. A mesh with a / is an asset of its own."""
    r, out = random.Random(77), {}
    for b in d.C.later:
        (x, y, z), (w, l, h), rows = b["c"], b["s"], []
        if b["kind"] == "Vehicle":                 # two of the Watchers' trucks across the avenue, their guns on you
            for s, yaw in ((-1, 78.0), (1, -84.0)):
                tx, ty = x + 40 * s, y + 455 * s
                c, k = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                for part, at, turn in [("Body", (0, 0, 0), 0)] + [("Wheel", (px, q * 124, 64), 0 if q < 0 else 180) for px in (285, -152, -306) for q in (-1, 1)] + \
                        [("DoorL", (-409.5, -84, 226), 0), ("DoorR", (-409.5, 84, 226), 0), ("Turret", (-72, 0, 330.5), -yaw + 6 * s), ("Gun", (-68, 0, 368), -yaw + 6 * s)]:
                    rows.append((f"/Game/Vehicles/EnemyTruck/SM_EnemyTruck_{part}", "", tx + c * at[0] - k * at[1], ty + k * at[0] + c * at[1], at[2], yaw + turn, 0, 0, (1, 1, 1)))
            for i in range(4):
                rows.append(("Sandbags", "", x + 330 + r.uniform(-20, 20), y - 560 + 370 * i, 2, -90 + r.uniform(-8, 8), 0, 0, (1, 1, 1)))
            for i in range(3):
                rows.append(("Hedgehog", "", x + 560 + r.uniform(-60, 60), y - 500 + 480 * i, 2, r.uniform(0, 90), 0, 0, (1, 1, 1)))
        else:                                      # a house that fell across the street
            nx, ny = max(1, round(w / 400)), max(1, round(l / 400))
            for i in range(nx):
                for j in range(ny):
                    rows.append(("Pile", "CityDebris", x - w / 2 + w * (i + .5) / nx, y - l / 2 + l * (j + .5) / ny, 0, r.uniform(0, 360), 0, 0,
                                 (w / nx / 330, l / ny / 330, h / 318 * r.uniform(.62, .95))))
            for i in range(9 if h > 600 else 5):
                size = (r.uniform(220, 420), r.uniform(140, 300), r.uniform(20, 32))
                rows.append(("Chunk", "CityPanel" if i % 2 else "CityConcrete", x + r.uniform(-.42, .42) * w, y + r.uniform(-.42, .42) * l, h * r.uniform(.3, .72), r.uniform(0, 360), r.uniform(-48, 48), r.uniform(-30, 30),
                             (size[0] / 145, size[1] / 115, size[2] / 100)))
        out[b["name"]] = rows
    return out


STOREY = ("CityDado", "CityWallpaper")
OIL = [(.56, .72, .62), (.60, .70, .74), (.78, .74, .56)]
PAPERS = [(1, 1, 1), (.84, .94, .86), (1.0, .86, .78), (.84, .90, 1.0)]
KEEP_FREE = []                   # (x, y, z): where a scene happens
SCHOOL_T = [("Env:Lockers", (180, 50, 190), 1), ("Env:Cabinet_A", (100, 50, 180), 1), ("Env:Shelf_A", (120, 40, 190), 1), ("Plant", (60, 60, 90), 0), ("BookCase", (92, 32, 190), 1), ("Radiator", (110, 14, 62), 0),
            ("Radiator", (110, 14, 62), 0)]
ROOMS = {
    "Shop": dict(h=380.0, out=("CityPlaster", (.90, .76, .60)), wall=("CityDado", [OIL[2]]), floor="CityLino", ground="CityLino", paint=(.46, .56, .46),
                 things=[("Env:Fridge", (80, 75, 190), 1), ("Env:Shelf_B", (120, 40, 190), 1), ("Env:Crate_A", (100, 80, 80), 1), ("Pallets", (124, 90, 44), 0), ("Env:Shelf_A", (120, 40, 190), 1)]),
    "Apartments": dict(h=320.0, out=("CityPanel", (1.08, 1.04, .96)), wall=("CityWallpaper", PAPERS), floor="CityParquet", ground="CityLino", paint=(.95, .95, .92),
                       things=[("Sofa", (190, 85, 80), 1), ("Env:Bed", (100, 200, 55), 1), ("Wardrobe", (116, 60, 197), 1), ("Env:Fridge", (70, 65, 170), 1), ("Dresser", (108, 60, 87), 1), ("BookCase", (92, 32, 190), 1),
                               ("TvSet", (90, 50, 110), 1), ("Radiator", (110, 14, 62), 0), ("Radiator", (110, 14, 62), 0), ("Plant", (60, 60, 90), 0)], much=.9),
    "Tower": dict(h=340.0, out=("CityPanel", (.90, .96, 1.04)), wall=("CityDado", [(.72, .74, .74), (.64, .68, .70)]), floor="Carpet", ground="CityLino", paint=(.48, .56, .64),
                  things=[("Env:Desk_A", (160, 80, 75), 1), ("Env:Desk_B", (160, 80, 75), 1), ("Env:Cabinet_B", (100, 50, 150), 1), ("Env:Cabinet_A", (100, 50, 180), 1), ("Plant", (60, 60, 90), 0), ("Env:Shelf_B", (120, 40, 190), 1), ("Radiator", (110, 14, 62), 0)]),
    "Market": dict(h=700.0, out=("CityBrick", (.95, .86, .80)), wall=("CityBrick", [(1.32, 1.3, 1.24), (1.22, 1.24, 1.2)]), floor="BareConcrete", ground="BareConcrete", paint=(.42, .5, .44), ceiling="CitySheet",
                   things=[("Env:Crate_A", (100, 80, 80), 1), ("Env:Crate_C", (120, 90, 90), 1), ("Pallets", (124, 90, 44), 0), ("Barrel", (60, 60, 90), 1), ("Env:Fridge", (80, 75, 190), 1)], much=.6),
    "School": dict(h=380.0, out=("CityPlaster", (.92, .80, .54)), wall=("CityDado", OIL[:2]), floor="CityParquet", ground="CityLino", paint=(.95, .95, .92), things=SCHOOL_T),
    "Institute": dict(h=400.0, out=("CityConcrete", (1, 1, 1)), wall=("CityTiles", [(1, 1, 1), (.92, .97, .95)]), floor="CityLino", ground="CityLino", paint=(.48, .56, .64),
                      things=[("Env:Fridge", (80, 75, 190), 1), ("Env:Cabinet_C", (100, 50, 180), 1), ("Env:Shelf_B", (120, 40, 190), 1), ("Env:Lockers", (180, 50, 190), 1), ("Env:Machine", (160, 90, 150), 1),
                              ("Env:ServerRack", (120, 80, 200), 1)]),
    "Hospital": dict(h=360.0, out=("CityPlaster", (.80, .86, .84)), wall=("CityDado", [(.58, .76, .72), (.62, .76, .68)]), floor="CityLino", ground="CityTiles", paint=(.95, .95, .92),
                     things=[("Env:MedBed", (90, 200, 80), 1), ("Env:Cabinet_C", (100, 50, 180), 1), ("Env:Cabinet_B", (100, 50, 150), 1), ("Env:Counter_A", (160, 60, 90), 1), ("Env:Lockers", (180, 50, 190), 1), ("Radiator", (110, 14, 62), 0), ("Wheelchair", (70, 90, 92), 0),
                             ("Drip", (50, 50, 180), 0)]),
    "Cinema": dict(h=650.0, out=("CityPlaster", (.62, .30, .26)), wall=("CityPlaster", [(.42, .16, .15)]), floor="Carpet", ground="Carpet", paint=(.52, .42, .34), ceiling="CityCeiling",
                   things=[("Plant", (60, 60, 90), 0), ("Env:Bench", (180, 50, 45), 1)], much=.4),
    "Police": dict(h=340.0, out=("CityPlaster", (.64, .70, .78)), wall=("CityDado", [(.52, .60, .68)]), floor="CityLino", ground="CityLino", paint=(.48, .56, .64),
                   things=[("Env:Lockers", (180, 50, 190), 1), ("Env:Desk_A", (160, 80, 75), 1), ("Env:Cabinet_B", (100, 50, 150), 1), ("Env:Cabinet_A", (100, 50, 180), 1), ("Env:Shelf_A", (120, 40, 190), 1), ("Radiator", (110, 14, 62), 0), ("Env:Bench", (180, 50, 45), 1)]),
    "Church": dict(h=900.0, out=("RuinWall", (1, 1, 1)), wall=("CityPlaster", [(.94, .90, .82)]), floor="CityPavement", ground="CityPavement", paint=(.52, .42, .34), ceiling="CityParquet",
                   things=[("Candles", (60, 30, 110), 0), ("Env:Bench", (180, 50, 45), 1)], much=.3),
}


CHAIR = (42, 42, 88)
_desk = [("Env:Desk_A", (170, 80, 75), 0, 0, 0, 1, 0), ("Chair", CHAIR, 10, -72, 180, 0, 1)]
_desk2 = [("Env:Desk_B", (170, 80, 75), 0, 0, 0, 1, 0), ("Chair", CHAIR, -20, -80, 200, 0, 1)]
_bed = [("Env:MedBed", (200, 90, 80), 0, 0, 0, 1, 0), ("Drip", (50, 50, 180), 85, -75, 30, 0, 0)]
_bed2 = [("Env:MedBed", (200, 90, 80), 0, 0, 0, 1, 0), ("Curtain", (180, 40, 180), 0, 88, 0, 0, 0)]
_lab = [("Env:LabTable", (300, 120, 90), 0, 0, 0, 1, 0), ("Env:Equipment_A", (60, 50, 60), 96, 0, 0, 0, 0)]
_table = [("Table", (120, 76, 76), 0, 0, 0, 1, 0), ("Chair", CHAIR, -28, 62, 0, 0, 1), ("Chair", CHAIR, 26, -64, 180, 0, 1)]
_goods = [("Env:Crate_A", (100, 80, 78), 0, 0, 0, 1, 0), ("Env:Crate_B", (76, 76, 70), 104, 8, 0, 1, 0), ("Pallets", (124, 90, 44), 20, 104, 0, 1, 0)]
_goods2 = [("Env:Crate_C", (120, 90, 90), 0, 0, 0, 1, 0), ("Env:Crate_A", (80, 64, 62), -116, 6, 0, 1, 0), ("Barrel", (60, 60, 90), 10, 92, 0, 1, 0)]
# (parts of a set: mesh, its size, where (right, front), turned, solid?, may it lie on its side?), how far apart the sets are, how many of the places are used
ISLES = {
    "Hospital": ((_bed, _bed2, _bed2, [("Wheelchair", (70, 90, 92), 0, 0, 0, 0, 0)], [("Env:Cart", (110, 70, 98), 0, 0, 0, 1, 0)]), 330.0, .72),
    "Tower": ((_desk, _desk, _desk2, _desk2, [("Env:CafeTable", (160, 100, 76), 0, 0, 0, 1, 0)]), 330.0, .62),
    "Institute": ((_lab, [("Env:LabTable", (300, 120, 90), 0, 0, 0, 1, 0), ("Chair", CHAIR, 60, 92, 0, 0, 1)], [("Env:Cart", (110, 70, 98), 0, 0, 0, 1, 0)], _desk), 400.0, .6),
    "Police": ((_desk, _desk, _desk2, _table), 340.0, .6),
    "Apartments": ((_table, _table, [("Chair", CHAIR, 0, 0, 0, 0, 1)], [("Suitcase", (60, 40, 30), 0, 0, 0, 0, 0)]), 340.0, .6),
    "Shop": (([("Env:Crate_A", (90, 90, 80), 0, 0, 0, 1, 0)], [("Trolley", (60, 100, 100), 0, 0, 0, 0, 0)], [("Trolley", (60, 100, 100), 0, 0, 0, 0, 0)]), 320.0, .5),
    "Market": (([("Pallets", (124, 90, 44), 0, 0, 0, 1, 0)], [("Env:Crate_A", (100, 100, 90), 0, 0, 0, 1, 0)], [("Trolley", (60, 100, 100), 0, 0, 0, 0, 0)], [("Barrel", (60, 60, 90), 0, 0, 0, 1, 0)]), 420.0, .55),
    "School": ((_table, [("Chair", CHAIR, 0, 0, 0, 0, 1)], [("Chair", CHAIR, 0, 0, 0, 0, 1)]), 420.0, .35),
}
# (the market hall looked empty in the game, 2 Jan 2027: a second round with goods in groups)
_goods3 = [("Env:Crate_C", (120, 90, 90), 0, 0, 0, 1, 0), ("Barrel", (60, 60, 90), 104, 8, 0, 1, 0)]
_goods4 = [("Env:Crate_A", (100, 80, 78), 0, 0, 0, 1, 0), ("Env:Crate_B", (76, 76, 70), -98, 0, 0, 1, 0)]
MORE_GOODS = ((_goods, _goods2, _goods3, _goods4, [("Pallets", (124, 90, 44), 0, 0, 0, 1, 0)], [("Table", (120, 76, 76), 0, 0, 0, 1, 0)], [("Trolley", (60, 100, 100), 0, 0, 0, 0, 0)]), 260.0, .85)
_board, _clock, _hose, _aid, _fire = ("Env:NoticeBoard", 184, 114, 165), ("Env:WallClock", 40, 40, 262), ("Env:HoseCabinet", 80, 90, 130), ("Env:FirstAid", 46, 46, 150), ("Env:Extinguisher", 30, 66, 110)
# mesh, how wide and tall, its middle above the floor
WALLS = {
    "School": (_board, _board, _clock, ("Blackboard", 312, 134, 150), ("Blackboard", 312, 134, 150), ("Env:PosterFrame", 70, 100, 160), _fire),
    "Hospital": (_board, _clock, _hose, _aid, _aid, _fire, ("Env:PosterFrame", 70, 100, 160)),
    "Police": (_board, _board, _clock, ("Env:Whiteboard", 224, 124, 165), _fire, ("Env:PosterFrame", 70, 100, 160)),
    "Tower": (_board, _clock, ("Env:Whiteboard", 224, 124, 165), ("Env:PosterFrame", 70, 100, 160), _hose, _fire),
    "Institute": (_board, _clock, ("Env:Whiteboard", 224, 124, 165), _hose, _fire, _aid, ("Env:WallPhone", 26, 50, 150)),
    "Apartments": (("Env:PosterFrame", 70, 100, 160), ("Env:PosterFrame", 70, 100, 155), _clock, ("Env:WallPhone", 26, 50, 145)),
    "Shop": (_board, _clock, ("Env:PosterFrame", 70, 100, 160)),
    "Cinema": (("Env:PosterFrame", 70, 100, 160), ("Env:PosterFrame", 70, 100, 160), _fire),
    "Market": (_board, _fire, _hose),
}


NAMES = {"SHOP": 0, "APARTMENTS": 1, "TOWER": 2, "MARKET": 3, "SCHOOL": 4, "INSTITUTE": 5, "HOSPITAL": 6, "CINEMA": 7, "POLICE": 8, "CHURCH": 9}       # the boards in T_CityNames


def finish(d):
    """Kerbs, white lines, wires, tiled roofs and the boards over the entrances: all from a few small pieces too."""
    r = d.r
    for x0, y0, x1, y1, ox, oy in d.kerbs:
        L = abs(x1 - x0) + abs(y1 - y0)
        n = max(1, round(L / 300))
        yaw = {(0, 1): 0.0, (0, -1): 180.0, (1, 0): -90.0, (-1, 0): 90.0}[(ox, oy)]
        for i in range(n):
            t = (i + .5) / n
            d.put("Kerb", x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 0, yaw, (L / n / 300, 1, 1), group="Kerbs")
    for x0, y0, x1, y1 in d.lines:
        if r.random() > .06:
            d.put("Line", (x0 + x1) / 2, (y0 + y1) / 2, 1.3 + r.uniform(0, .3), 0, ((x1 - x0) / 100, (y1 - y0) / 100, 1), "CityCeiling", (.62, .62, .60), group="Lines")
    for x0, y0, x1, y1, yaw in d.wires:
        L = math.hypot(x1 - x0, y1 - y0)
        if r.random() > .12:
            d.put("Wire", x0, y0, PAVE_H + 834, math.degrees(math.atan2(y1 - y0, x1 - x0)), (L / 100, 1, L / 2600 * r.uniform(.8, 1.6)), group="Wires")
    for x0, y0, x1, y1, z, slope, chimneys, seed in d.roofs:
        q = random.Random(seed)
        w, t = x1 - x0, y1 - y0
        yaw, L, deep = (0.0, w, t) if w >= t else (90.0, t, w)
        deep += 104
        high = slope * deep / 2
        n = max(1, round(L / BAY))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        c, k = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        wall, tint = next((d.boxes[b[5]] for b in d.near.at(cx, cy) if b[5] in d.boxes), ("CityBrick", WHITE))
        shade = q.choice(((1, 1, 1), (.82, .84, .88), (1.08, .96, .9), (.72, .72, .74)))
        for i in range(n):
            u = -L / 2 + L * (i + .5) / n
            d.put("RoofBay", cx + c * u, cy + k * u, z, yaw, (L / n / BAY, deep / 1000, high / 100), tint=shade, group="Tiled")
        for s in (-1, 1):
            d.put("RoofEnd", cx + c * s * L / 2, cy + k * s * L / 2, z, yaw + (0 if s > 0 else 180), (1, deep / 1000, high / 100), wall, tint, 3, group="Tiled")
        for _ in range(chimneys):
            u, v = q.uniform(-.42, .42) * L, q.choice((-1, 1)) * q.uniform(.08, .22) * deep
            d.put("Chimney", cx + c * u - k * v, cy + k * u + c * v, z + high * (1 - 2 * abs(v) / deep) + 20, yaw, group="Roofs")
        if q.random() < .7:
            u = q.uniform(-.4, .4) * L
            d.put(q.choice(("Aerial", "Aerial2")), cx + c * u, cy + k * u, z + high - 6, yaw + q.uniform(-30, 30), (.8, .8, .8), group="Roofs")
    for text, x, y, z, yaw in d.C.signs:         # (a text looks along its +X, a board along its +Y)
        a = math.radians(yaw)
        big = 1.0 if text in ("SHOP", "APARTMENTS", "POLICE", "CHURCH") else 1.5
        d.put("NameBoard", x + math.cos(a) * 1, y + math.sin(a) * 1, z - 65 * big, yaw - 90, (big, 1, big), glass=NAMES[text], group="Signs")


def make(plan):
    d = Dress(plan)
    d.posts, d.fires = [], []
    d.ground()
    d.pavements()
    d.houses()
    d.ways()
    d.gray_things()
    d.places_()
    d.furnish_streets()
    d.furnish_plots()
    d.strips()
    d.buildings()
    d.furniture()
    street_fight.clear(d)
    finish(d)
    return {"items": d.items, "boxes": d.boxes, "hide": d.hide, "drop": d.drop, "solid": d.solid, "posts": d.posts, "fires": d.fires, "smokes": SMOKES, "later": later_looks(d)}


if __name__ == "__main__":
    import collections
    import os
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import city_plan
    city_plan.build()
    D = make(city_plan)
    c = collections.Counter()
    for (mesh, _wall, _g), some in D["items"].items():
        c[mesh] += len(some)
    print(sum(c.values()), "pieces:", dict(c.most_common()))
    print(len(D["posts"]), "solid things,", len(D["solid"]), "pavement plates")
