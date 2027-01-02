"""The yard with the helicopter, where Mission 1 ends: containers, a trailer, a van, pallets, barrels, crates, weeds along the walls.
Adds them to placement.json (group "Yard") and the invisible blocks that make them solid. Run it again after placement.py:
it first takes its own old entries out. Free stay: the way from the elevator (4300, -7200) to the helicopter (6100, -8800), the pad
(790 cm around it), 1.5 m around every soldier (end_soldiers in build_breakout.py) and the poles."""
import json, math, os, random

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "placement.json")
RED, BLUE, GREEN, GRAY = (.42, .05, .035), (.035, .12, .30), (.05, .20, .10), (.42, .43, .42)
GROUND = 1.0                                     # (Outside_Ground is 1 cm higher than the other floors)
extras, solid = [], []
dice = random.Random(7)


def put(m, x, y, z=0.0, yaw=0.0, scale=(1, 1, 1), tint=None):
    e = {"m": m, "loc": [round(x, 1), round(y, 1), round(GROUND + z, 1)], "rot": [0, 0, yaw], "scale": list(scale), "group": "Yard"}
    if tint:
        e["tint"] = list(tint)
    extras.append(e)


def block(x, y, yaw, size, z=0.0):
    solid.append({"loc": [round(x, 1), round(y, 1), round(z + size[2] / 2.0, 1)], "yaw": yaw, "size": list(size), "group": "Yard"})


def box(m, x, y, yaw, size, z=0.0, tint=None):
    """A model that is fitted to a box (its origin is the middle)."""
    put(m, x, y, z + size[2] / 2.0, yaw, [v / 100.0 for v in size], tint)
    block(x, y, yaw, size, z)


def barrels(x, y, n, turn=0.0):
    for i in range(n):
        a = math.radians(turn + 60 * i)
        r = 0 if i == 0 else 63
        put("SM_City_Barrel", x + r * math.cos(a), y + r * math.sin(a), 0, dice.randrange(360))
        block(x + r * math.cos(a), y + r * math.sin(a), 0, (54, 54, 90))


def pallets(x, y, yaw, high=1):
    for i in range(high):
        put("SM_City_Pallets", x + dice.uniform(-4, 4) * (i > 0), y + dice.uniform(-4, 4) * (i > 0), 39.0 * i - 2.0, yaw + dice.uniform(-5, 5) * (i > 0))
    block(x, y, yaw, (130, 94, 39 * high))


BOX = (606, 244, 259)
# along the east wall: two containers and a third on top of them
box("Container", 7333, -6610, 90, BOX, 0, BLUE)
box("Container", 7336, -7236, 90, BOX, 0, GRAY)
box("Container", 7331, -6930, 91.5, BOX, 259, RED)
# the north side (the painted LOADING YARD from x 5570 to 6220 stays readable)
box("Container", 5232, -5532, 0, BOX, 0, GREEN)
pallets(5625, -5500, 84, 3)
pallets(5750, -5510, 92, 1)
barrels(6330, -5490, 4, 180)
# the trailer at the south wall, and the van in the corner
put("SM_City_Trailer", 5905, -10015, -1, 0)
block(5905, -10015, 0, (1036, 290, 330))
box("Van", 4490, -9640, 90, (500, 220, 220))
pallets(5230, -10090, 3, 2)
barrels(5090, -10110, 3, 130)
put("SM_City_Tyres", 6560, -10080, 2, 15)
# what came with the helicopter: rifles and ammunition, ready to be carried in
pallets(6770, -7640, 4, 1)
put("RifleCrate", 6770, -7640, 37, 4)
box("DeckCrate", 6935, -7600, 12, (110, 110, 100))
box("DeckCrate", 6930, -7606, -6, (80, 80, 70), 100)
box("DeckCrate", 6900, -7745, 48, (110, 110, 100))
put("RopeCoil", 6690, -7745, 0, 30)
# nobody drives into the pad from the back
for y in (-8330, -8665):
    put("SM_City_Jersey", 7010, y, 0, 90 + dice.uniform(-4, 4))
    block(7010, y, 90, (300, 56, 90))
put("SM_City_Dumpster", 4388, -5640, 0, 90)
block(4388, -5640, 90, (184, 106, 142))
# it grows where nobody walks: along the walls and around what stands there for years
for x, y in ((4325, -6050), (4330, -6480), (4322, -7900), (4335, -8350), (4328, -8800), (4840, -5430), (5160, -5425), (5800, -5440), (6450, -5430), (6700, -5440), (7380, -5430), (7470, -6270),
             (7480, -7590), (7470, -8100), (7475, -8480), (7470, -9100), (7476, -9560), (7460, -10120), (4650, -10170), (4980, -10175), (5330, -10170), (6480, -10165), (6640, -10175), (7170, -10170)):
    m = dice.choice(("SM_City_GrassLow", "SM_City_Grass", "SM_City_Grass", "SM_City_Weeds"))
    k = dice.uniform(.55, .95) * (.75 if m == "SM_City_Weeds" else 1)
    put(m, x, y, 0, dice.randrange(360), (k, k, k))

# the staff lobby before the elevator was a bare hall: machines and plants along its walls (the chase needs the middle)
GROUND = 0.0
for x in (8085, 8188):
    put("Vending", x, -3058, 0, 180)
block(8136, -3058, 0, (190, 84, 190))
put("TrashBin", 8005, -3037, 0, 180)
put("TrashBin", 7500, -3700, 0, 20)
for x, y in ((7060, -3050), (6750, -3430), (8246, -3130)):
    put("DeadPlant", x, y, 0, dice.randrange(360))

if __name__ == "__main__":
    with open(FILE, encoding="utf-8") as f:
        P = json.load(f)
    o = P["breakout"]
    for k, new in (("extras", extras), ("solid", solid)):
        o[k] = [e for e in o[k] if e.get("group") != "Yard"] + new
    with open(FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(P, f, indent=0)
    print(len(extras), "pieces,", len(solid), "blocks")
