"""Things for the middle of the big rooms (Mission 1), the shooting range and the deck (Mission 2): the kit of Tools/kit/models.py.
Adds them to placement.json (groups "Rooms", "Lobby", "Range", "Deck") and the invisible blocks that make them solid. Run it again after
placement.py or after a change of a level: it first takes its own old entries out.
    python3 ArtSource/Env/Tools/rooms.py
Mission 1: every room has a wish list (WISH). A wish is an island (a group in the middle) or a thing at the wall ("|name"). The place is
("?name": only if nothing before it found room) looked for, not written down: an island keeps 95 cm free all round (you walk everywhere), 2.3 m before every doorway, and both keep away
from people, hiding spots, items, triggers and everybody's ways. No room left: the wish is left out, and said.
The staff lobby and Mission 2: the places are written down (lobby(), range_(), deck())."""
import ast, json, math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FILE = os.path.join(HERE, "..", "placement.json")
KIT = {e["name"]: e for e in json.load(open(os.path.join(HERE, "..", "Props", "props_rooms.json"), encoding="utf-8"))}
GROUPS = ("Rooms", "Lobby", "Range", "Deck")
OTHER = {"SM_Papers": (50, 43, 2), "SM_Mug": (11, 8, 9), "SM_FolderStack": (35, 28, 4), "SM_Radio": (38, 16, 50), "SM_Bottle": (7, 7, 24), "SM_City_Pallets": (130, 94, 39)}
new = {"breakout": ([], []), "offshore": ([], [])}


def put(level, group, m, x, y, z=0.0, yaw=0.0, block=None, scale=1.0, tint=None):
    """block: True = as big as the kit says"""
    e = {"m": m, "loc": [round(x, 1), round(y, 1), round(z, 1)], "rot": [0, 0, round(yaw, 1)], "scale": list(scale) if isinstance(scale, tuple) else [scale] * 3, "group": group}
    if tint:
        e["tint"] = list(tint)
    new[level][0].append(e)
    size = (KIT[m]["block"] if m in KIT else OTHER.get(m)) if block is True else block
    if size:
        lo, hi = KIT[m]["bounds"] if m in KIT and block is True else ((0, 0, 0), (0, 0, 0))
        a = math.radians(yaw)
        ox, oy = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2) if block is True and m not in ("CableDrum", "RangeBooth") else (0, 0)
        new[level][1].append({"loc": [round(x + ox * math.cos(a) - oy * math.sin(a), 1), round(y + ox * math.sin(a) + oy * math.cos(a), 1), round(z + size[2] / 2, 1)],
                              "yaw": round(yaw, 1), "size": list(size), "group": group})


# ------------------------------------------------------------------------------------------------ Mission 1
CHAIRS = [(-80, -72, 4), (0, -76, -7), (80, -70, 12), (-80, 74, 174), (0, 90, 205), (80, 72, 186)]
TABLE_THINGS = [("SM_Papers", -60, 12, 75.5, 12), ("SM_Mug", -22, -18, 75.5, 50), ("SM_FolderStack", 34, 10, 75.5, -20), ("SM_Mug", 78, 22, 75.5, 200)]
ISLANDS = {      # name: [(piece, x, y, z, yaw)]
    "lounge": [("RugRed", 0, 0, 0, 0), ("CoffeeTable", 5, 12, 1.1, 2), ("Couch", 0, -74, 0, 0)],
    "lounge blue": [("RugBlue", 0, 0, 0, 0), ("CoffeeTable", -5, 12, 1.1, -3), ("Couch", 0, -74, 0, 0)],
    "pong": [("PongTable", 0, 0, 0, 0)],
    "meeting": [("LongTable", 0, 0, 0, 0)] + [("StackChair", x, y, 0, a) for x, y, a in CHAIRS] + TABLE_THINGS,
    "study": [("RugBlue", 0, 0, 0, 0), ("LongTable", 0, 0, 1.1, 0)] + [("StackChair", x, y, 1.1, a) for x, y, a in CHAIRS[:1] + CHAIRS[2:4]] + [(m, x, y, z + 1.1, a) for m, x, y, z, a in TABLE_THINGS[:3]],
    "small table": [("LongTable", 0, 0, 0, 0)] + [("StackChair", x, y, 0, a) for x, y, a in (CHAIRS[0], CHAIRS[2], CHAIRS[4])] + TABLE_THINGS[1:3],
    "hatch": [("FloorHatch", 0, 0, 0, 0), ("ToolTrolley", -168, 10, 0, 94)],
    "hatch alone": [("FloorHatch", 0, 0, 0, 0)],
    "repair": [("CableDrum", 0, 0, 0, 0), ("ToolTrolley", -135, 18, 0, 8)],
    "stock": [("DrumPallet", -75, 0, 0, 3), ("DrumPallet", 68, 8, 0, 92)],
    "delivery": [("SM_City_Pallets", 0, 0, -2, 4), ("SackTruck", 118, 6, 0, 24)],
    "gym": [("WeightBench", -75, 0, 0, 0), ("PunchBag", 95, 10, 0, 0)],
    "mopping": [("MopBucket", 0, 0, 0, 20), ("WetSign", 95, 20, 0, 15)],
}
WISH = {"bunks": ["lounge", "small table", "|PotPlant", "|WaterCooler"], "shelves": ["study", "small table", "|SackTruck"], "office": ["|WaterCooler", "|PotPlant", "small table"],
        "machines": ["hatch", "repair", "|GasBottles", "|ToolTrolley", "?hatch alone"], "tanks": ["hatch", "|GasBottles", "mopping"], "storage": ["delivery", "|SackTruck"],
        "crates": ["stock", "delivery", "|SackTruck", "|DrumPallet"], "security": ["meeting", "small table", "|WaterCooler"], "lab": ["|GasBottles"], "medical": ["mopping", "|GasBottles", "|WaterCooler"],
        "morgue": ["mopping", "|GasBottles"], "servers": ["repair", "|ToolTrolley"], "kitchen": ["meeting", "small table", "|TrayTrolley", "|WaterCooler"], "kennels": ["mopping", "|SackTruck"],
        "benches": ["lounge blue", "|PotPlant", "|PotPlant"], "consoles": ["meeting", "hatch", "|WaterCooler", "|ToolTrolley"], "vehicles": ["repair", "stock", "|GasBottles", "|ToolTrolley"],
        "workshop": ["|ToolTrolley", "|GasBottles"], "showers": ["mopping"], "lockers": ["mopping"]}
OWN = {"QUARTERS_B": ["pong", "lounge blue", "|PotPlant", "|WaterCooler"], "SECURITY_W": ["meeting", "gym", "|WaterCooler", "|PotPlant"], "SECURITY_E": ["gym", "small table", "|WaterCooler"],
       "LIBRARY": ["study", "|PotPlant", "|PotPlant"], "BREAK_S": ["pong", "small table", "|TrayTrolley", "|WaterCooler", "|PotPlant"], "GENERATOR": ["hatch", "repair", "|GasBottles", "|ToolTrolley"],
       "Dorms": ["lounge blue", "|WaterCooler", "|PotPlant"], "Offices": ["|WaterCooler", "|PotPlant", "small table"], "Medical": ["mopping", "|WaterCooler", "|PotPlant"],
       "Server": ["|ToolTrolley", "|CableDrum"], "Armory": ["|PartsTable", "|AmmoStand"], "CAFE": ["mopping", "|TrayTrolley", "|TrayTrolley", "|WaterCooler", "|PotPlant", "|PotPlant"],
       "MORGUE": ["mopping", "|GasBottles"], "REACTOR": ["meeting", "hatch", "|WaterCooler", "|ToolTrolley"],
       "MAINT_S": [], "CHANGING": []}          # (you run through these two with SCP-682 behind you: nothing in the way)


def house():
    """the rooms of Mission 1 from its script: name, kind, x0, y0, x1, y1, doorways"""
    with open(os.path.join(ROOT, "Scripts", "build_breakout.py"), encoding="utf-8") as f:
        src = f.read()
    for n in ast.parse(src).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "MAZE_ROOMS":
            maze = ast.literal_eval(n.value)
    X, Y = (lambda c: 2900.0 + 400.0 * c), (lambda r: 4000.0 - 400.0 * r)
    out = []
    for name, _t, kind, c0, c1, r0, r1, doors in maze:
        if kind not in WISH:
            continue
        out.append((name, kind, X(c0) - 200, Y(r1) - 200, X(c1) + 200, Y(r0) + 200, [((X(a[0]) + X(b[0])) / 2, (Y(a[1]) + Y(b[1])) / 2) for a, b in doors]))
    # the side rooms along the way, and the cafeteria
    zones = {}
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "zone" and len(n.args) == 5 and all(isinstance(a, ast.Constant) for a in n.args):
            a = [q.value for q in n.args]
            zones.setdefault(a[0], []).append(a[1:])
    return out, zones, X, Y


def breakout():
    sys.path.insert(0, os.path.join(ROOT, "Scripts"))
    import check_level as C
    bits, people = C.pieces("breakout")
    acts = C.build("breakout")[0]
    dice = random.Random(2027)
    keep = [(a.loc.x, a.loc.y, 150.0) for a in acts if a.loc and isinstance(getattr(a.loc, "x", None), float) and abs(a.loc.z) < 250
            and any(k in a.cls for k in ("BP_CoverSpot", "BP_HidingSpot", "BP_Pickup", "BP_TalkPoint", "BP_StoryTrigger", "BP_Keycard", "TargetPoint", "PlayerStart"))]
    keep += [(a.loc.x, a.loc.y, 135.0) for a in people]
    for a in people:                                        # (the dead fall over: their chest comes to lie DeathOffset away)
        if a._p.get("bStartDead") is True:
            d, t = a._p["DeathOffset"], C.axes(0, 0, a.rot.yaw)
            keep += [(a.loc.x + (d.x * t[0][0] + d.y * t[1][0]) * f, a.loc.y + (d.x * t[0][1] + d.y * t[1][1]) * f, 120.0) for f in (.5, 1, 1.5)]
    lines = []
    for a in people:
        for k in ("RouteA", "RouteB", "RouteC", "ChasePath"):
            w = a._p.get(k)
            if isinstance(w, (list, tuple)) and w and hasattr(w[0], "x"):
                lines += [((p.x, p.y), (q.x, q.y)) for p, q in zip(w, w[1:])]
    low = [p for p in bits if p.low[2] < 200 and p.high[2] > 3 and (p.seen or p.solid)]
    maze, zones, X, Y = house()
    rooms = [(n, OWN.get(n, WISH[k]), *r) for n, k, *r in maze]
    sides = {"Offices": ("OFFICES", "OFFICE"), "Armory": ("ARMORY",), "Server": ("SERVER",), "Dorms": ("DORMS", "DORM"), "Medical": ("MEDICAL", "MED"), "CAFE": ("CAFE",)}
    for n, names in sides.items():
        z = next((zones[k] for k in zones if k.upper() in names), None)
        if not z:
            print("no zone for", n, sorted(zones))
            continue
        for c0, c1, r0, r1 in z:
            rooms.append((n, OWN[n], X(c0) - 200, Y(r1) - 200, X(c1) + 200, Y(r0) + 200, []))

    def boxes(parts, x, y, yaw, air):
        a = math.radians(yaw)
        for m, px, py, pz, pa in parts:
            if pz > 20:
                continue
            lo, hi = KIT[m]["bounds"] if m in KIT else ([-v / 2 for v in OTHER[m][:2]] + [0], [v / 2 for v in OTHER[m][:2]] + [OTHER[m][2]])
            flat = m.startswith("Rug")
            k = 12 if flat else air
            yield C.Piece(m, (x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a), pz), (0, 0, yaw + pa),
                          [lo[0] - k, lo[1] - k, lo[2]], [hi[0] + k, hi[1] + k, hi[2]])

    def flat(p):           # (a box that stands straight, for the quick test)
        q = C.Piece("", p.at, (0, 0, 0), [-(p.high[0] - p.low[0]) / 2, -(p.high[1] - p.low[1]) / 2, -400], [(p.high[0] - p.low[0]) / 2, (p.high[1] - p.low[1]) / 2, 400])
        q.at = tuple((a + b) / 2 for a, b in zip(p.low, p.high))
        q.low, q.high = (*p.low[:2], -900.0), (*p.high[:2], 900.0)
        return q

    def fits(parts, x, y, yaw, air, room, doors, near, door=230.0):
        x0, y0, x1, y1 = room
        worst = 1e9
        if any(p.low[0] - 20 < x < p.high[0] + 20 and p.low[1] - 20 < y < p.high[1] + 20 and p.low[2] < 100 for p in near):
            return None
        for b, c in zip(boxes(parts, x, y, yaw, air), boxes(parts, x, y, yaw, 0)):
            if c.low[0] < x0 + 12 or c.high[0] > x1 - 12 or c.low[1] < y0 + 12 or c.high[1] > y1 - 12:
                return None
            for p in near:
                if p.high[2] < 3 or p.low[2] > c.high[2] + 3 and p.low[2] > 175:
                    continue
                if p.high[0] < b.low[0] or p.low[0] > b.high[0] or p.high[1] < b.low[1] or p.low[1] > b.high[1]:
                    continue
                if not hasattr(p, "flat"):
                    p.flat = flat(p)
                if b.gap(p.flat) < 0:
                    return None
            for px, py, r in keep:
                if abs(px - x) < 500 and abs(py - y) < 500 and c.near(px, py) < r:
                    return None
            for dx, dy in doors:
                d = c.near(dx, dy)
                if d < door:
                    return None
                worst = min(worst, d)
            for (ax, ay), (bx, by) in lines:
                n = max(1, int(math.hypot(bx - ax, by - ay) // 40))
                if max(ax, bx) < c.low[0] - 130 or min(ax, bx) > c.high[0] + 130 or max(ay, by) < c.low[1] - 130 or min(ay, by) > c.high[1] + 130:
                    continue
                if any(c.near(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) < 120 for i in range(n + 1)):
                    return None
        return worst

    def take(parts, x, y, yaw, near):
        a = math.radians(yaw)
        for m, px, py, pz, pa in parts:
            free = m.startswith(("Rug", "WetSign")) or pz > 20
            put("breakout", "Rooms", m, x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a), pz, yaw + pa + (dice.uniform(-5, 5) if m == "StackChair" else 0), None if free else True)
        near += list(boxes(parts, x, y, yaw, 0))

    for name, wishes, x0, y0, x1, y1, doors in rooms:
        near = [p for p in low if p.high[0] > x0 - 30 and p.low[0] < x1 + 30 and p.high[1] > y0 - 30 and p.low[1] < y1 + 30 and not p.name.startswith("Floor")
                and (p.high[0] - p.low[0] < 1500 or p.high[1] - p.low[1] < 60)]
        got, no = [], []
        for w in wishes:
            if w[0] == "?":
                if any(g[0] != "|" for g in got):
                    continue
                w = w[1:]
            best = None
            if w[0] == "|":
                m = w[1:]
                lo, hi = KIT[m]["bounds"]
                for yaw, walls in ((0, "y0"), (180, "y1"), (-90, "x0"), (90, "x1")):        # (its back, -y, to the wall)
                    span = (x0, x1) if walls[0] == "y" else (y0, y1)
                    for s in range(int(span[0]) + 60, int(span[1]) - 59, 20):
                        d = 16 - lo[1]
                        x, y = (s, y0 + d) if walls == "y0" else (s, y1 - d) if walls == "y1" else (x0 + d, s) if walls == "x0" else (x1 - d, s)
                        f = fits([(m, 0, 0, 0, 0)], x, y, yaw, 6, (x0, y0, x1, y1), doors, near, 150.0)
                        if f is not None:
                            corner = min(s - span[0], span[1] - s)
                            q = -corner + dice.uniform(0, 160)
                            if best is None or q > best[0]:
                                best = (q, [(m, 0, 0, 0, 0)], x, y, yaw)
            else:
                parts = ISLANDS[w]
                for yaw in (0, 90, 180, 270):
                    for x in range(int(x0) + 60, int(x1) - 59, 40):
                        for y in range(int(y0) + 60, int(y1) - 59, 40):
                            f = fits(parts, x, y, yaw, 95, (x0, y0, x1, y1), doors, near)
                            if f is not None:
                                q = -math.hypot(x - (x0 + x1) / 2, y - (y0 + y1) / 2) + dice.uniform(0, 60)
                                if best is None or q > best[0]:
                                    best = (q, parts, x, y, yaw + dice.uniform(-2, 2) * (w not in ("hatch", "hatch alone")))
            if best:
                take(*best[1:], near)
                got.append(w)
            else:
                no.append(w)
        print(f"{name}: {', '.join(got) or '-'}" + (f"   (no room for {', '.join(no)})" if no else ""))


def lobby():
    """The staff lobby before the elevator, 16 x 20 m: the guards' desk that everybody had to pass, and two corners to wait in. You run through it from the
    changing room (6900, -5000) to the elevator (6700, -4000), and from its middle into the lockers at the north wall: that stays free."""
    L = lambda *a, **k: put("breakout", "Lobby", *a, **k)
    for x, y, a in ((7010, -3560, 0), (6857, -3490, 90)):  # the desk, an L: one side to the room, one to the elevator (old pieces: as big as 1 m, scaled)
        L("SecurityDesk", x, y, 37.5, a, None, (2.2, .8, .75))
        new["breakout"][1].append({"loc": [x, y, 37.5], "yaw": a, "size": [220, 80, 75], "group": "Lobby"})
    L("StackChair", 7000, -3462, 0, 200, True)
    L("Monitor_A", 6990, -3572, 100, 4, None, (.6, .08, .45))
    L("SM_Radio", 6880, -3480, 75, 100)                     # (papers, telephone and keyboard belong to the desk itself)
    for rug, x, y, a in (("RugRed", 8040, -3560, 90), ("RugBlue", 7960, -4640, 0)):
        t = math.radians(a)
        at = lambda px, py: (x + px * math.cos(t) - py * math.sin(t), y + px * math.sin(t) + py * math.cos(t))
        L(rug, *at(0, 0), 0, a)
        L("CoffeeTable", *at(4, 10), 1.1, a + 2, True)
        L("Couch", *at(0, -76), 0, a, True)
        L("Couch", *at(0, 98), 0, a + 181, True)
        L("SM_Mug", *at(-20, 4), 50, a)
        L("SM_Papers", *at(18, 14), 50, a + 30)
    for x, y, a in ((8225, -3330, 0), (8225, -3790, 70), (8230, -4560, 140), (7720, -4930, 30), (6775, -3080, 200)):
        L("PotPlant", x, y, 0, a, True)
    L("WaterCooler", 8282 - 16, -4420, 0, 90, True)


# ------------------------------------------------------------------------------------------------ Mission 2
def range_():
    Z = -1000.0
    R = lambda *a, **k: put("offshore", "Range", *a, **k)
    R("ShootBench", 870, -1300, Z)                         # (worn by Range_Bench, see write(): the old bench had four places, the targets are five)
    for y in (-1510, -1370, -1230, -1090):                 # five lanes, each 140 cm: where the targets stand up
        R("RangeBooth", 941, y, Z, 0, True)
    for i, y in enumerate((-1580, -1440, -1300, -1160, -1020)):
        R("RangeRail", 227, y, Z + 250)
        R("PaperTarget", 227 - 510, y, Z + 250 - 27)
    for x in (600, 110):
        R("RangeBaffle", x, -1300, Z + 400)
    for (x, y, a), m in zip(((985, -1440, 20), (1000, -1300, 200), (970, -1160, 75), (1010, -1010, 140), (990, -1585, 300)), ("BrassA", "BrassB", "BrassA", "BrassB", "BrassB")):
        R(m, x, y, Z, a)
    R("PartsTable", 1254, -1480, Z, 90, True)
    R("AmmoStand", 1240, -1655, Z, 0, True)
    R("RangeLight", 1125, -889.5, Z + 335, 0)


def deck():
    D = lambda *a, **k: put("offshore", "Deck", *a, **k)
    # south-west: what the last ship brought. A forklift is about to lift the crate (Deck_Crate0)
    D("Forklift", -1268, -1500, 0, 0, True)
    D("NetPile", -1640, -1890, 0, 8, True)
    D("NetPile", -1700, -1500, 0, 97, True)
    for x, y, a in ((-1010, -1990, 3), (-1012, -1850, 91), (-1160, -1985, 1)):
        D("DrumPallet", x, y, 0, a, True)
    D("SM_City_Pallets", -1400, -2090, -2, 5, True)
    # north-west
    for x, y, a in ((-935, 1620, 92), (-930, 1800, 86), (-1075, 1830, 10)):
        D("CableDrum", x, y, 0, a, True)
    for x, y, a in ((-1600, 1790, 2), (-1460, 1795, 93), (-1600, 1930, 88)):
        D("DrumPallet", x, y, 0, a, True)
    D("GasBottles", -839, 1180, 0, 90, True)
    D("SackTruck", -1210, 1660, 0, 200, True)
    D("NetPile", -2250, 1180, 0, 88, True)
    # by the tower
    D("DrumPallet", 980, -690, 0, 2, True)
    D("CableDrum", 1290, -700, 0, 0, True)
    D("ToolTrolley", 1440, -650, 0, 178, True)
    # the training ground
    D("PunchBag", -690, -760, 0, 90, True)
    D("PunchBag", -690, -930, 0, 90, True)
    D("WeightBench", -660, -1180, 0, 90, True)
    D("WeightBench", -660, -1400, 0, 92, True)
    for x in (415, 640):
        D("BrassA", x, -1890, 0, x)
    D("AmmoStand", 525, -1810, 0, 90, True)


def write():
    with open(FILE, encoding="utf-8") as f:
        P = json.load(f)
    for level, (extras, solid) in new.items():
        for k, n in (("extras", extras), ("solid", solid)):
            P[level][k] = [e for e in P[level][k] if e.get("group") not in GROUPS] + n
    P["offshore"]["boxes"].pop("Range_Bench", None)
    if "Range_Bench" not in P["offshore"]["hide"]:
        P["offshore"]["hide"].append("Range_Bench")
    with open(FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(P, f, indent=0)


if __name__ == "__main__":
    write()                 # (the old ones out first: the places are looked for in the level as it is without them)
    breakout()
    lobby()
    range_()
    deck()
    write()
    for level, (extras, solid) in new.items():
        print(level, len(extras), "pieces,", len(solid), "blocks")
