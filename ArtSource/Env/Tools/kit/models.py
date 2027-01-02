"""The pieces of the atlas "Rooms" (things for the shooting range, the deck and the big rooms), made of numbers. Every piece stands on
z 0 in the middle of its own floor; x, y, z are Unreal's (see mb.py of the city).
    /opt/bpyenv/bin/python models.py [name ...]     FBX files and ../../Props/props_rooms.json
    /opt/bpyenv/bin/python models.py --look         one picture of all of them (/tmp/rooms_kit.jpg)"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "ArtSource", "City", "Tools"))
import mb  # noqa: E402
mb.TR = json.load(open(os.path.join(HERE, "rooms.json")))
M, TR, PROPS = mb.M, mb.TR, os.path.join(ROOT, "ArtSource", "Env", "Props")
KIT, BLOCK, NOTE = {}, {}, {}


def kit(block=None):
    """block: how big the invisible box is that stops people (x, y, z), None: none"""
    def f(g):
        KIT[g.__name__], BLOCK[g.__name__], NOTE[g.__name__] = g, block, g.__doc__ or ""
        return g
    return f


def big(m, p, name):
    """a face that is higher than its strip: in several rows"""
    p = [np.array(q, float) for q in p]
    h, lu, lv = TR[name][3] - 1, np.linalg.norm(p[1] - p[0]), np.linalg.norm(p[3] - p[0])
    if lv > lu:
        p = [p[1], p[2], p[3], p[0]]
        lu, lv = lv, lu
    n = int(np.ceil(lv / h))
    for i in range(n):
        a, b = i / n, (i + 1) / n
        m.quad([p[0] + (p[3] - p[0]) * a, p[1] + (p[2] - p[1]) * a, p[1] + (p[2] - p[1]) * b, p[0] + (p[3] - p[0]) * b], name)


def slab(m, x0, x1, y0, y1, z0, z1, name, faces="fblrtd"):
    """a box with faces of any size"""
    P = {"f": [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], "b": [(x1, y0, z0), (x0, y0, z0), (x0, y0, z1), (x1, y0, z1)],
         "l": [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], "r": [(x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)],
         "t": [(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)], "d": [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]}
    for k in faces:
        big(m, P[k], name)


def pad(m, x0, x1, y0, y1, z0, z1, name, r=5.0):
    """a cushion: a box whose upper edges are round"""
    slab(m, x0, x1, y0, y1, z0, z1 - r, name, "fblr")
    k = r * .7
    a, b = (x0, x1, y0, y1, z1 - r), (x0 + k, x1 - k, y0 + k, y1 - k, z1)
    c = (x0 + r * .15, x1 - r * .15, y0 + r * .15, y1 - r * .15, z1 - r * .45)
    for u, v in ((a, c), (c, b)):
        big(m, [(u[0], u[3], u[4]), (u[1], u[3], u[4]), (v[1], v[3], v[4]), (v[0], v[3], v[4])], name)
        big(m, [(u[1], u[2], u[4]), (u[0], u[2], u[4]), (v[0], v[2], v[4]), (v[1], v[2], v[4])], name)
        big(m, [(u[0], u[2], u[4]), (u[0], u[3], u[4]), (v[0], v[3], v[4]), (v[0], v[2], v[4])], name)
        big(m, [(u[1], u[3], u[4]), (u[1], u[2], u[4]), (v[1], v[2], v[4]), (v[1], v[3], v[4])], name)
    big(m, [(b[0], b[3], z1), (b[1], b[3], z1), (b[1], b[2], z1), (b[0], b[2], z1)], name)


def pic(m, c, w, h, name, yaw=0.0, lie=False, two=False, part=None):
    """a picture from the sheet: upright (yaw 0: you see it from +y), or lying on its back"""
    a = np.radians(yaw)
    u = np.array([np.cos(a), np.sin(a), 0]) * w / 2
    v = np.array([np.sin(a), -np.cos(a), 0]) * h / 2 if lie else np.array([0, 0, h / 2])
    c = np.array(c, float)
    m.quad([c - u - v, c + u - v, c + u + v, c - u + v], name, part)
    if two:
        m.quad([c + u - v, c - u - v, c - u + v, c + u + v], name, part)


def wheel(m, c, r=6, w=3, along="x"):
    d = np.array([w / 2, 0, 0]) if along == "y" else np.array([0, w / 2, 0])
    m.tube(np.array(c) - d, np.array(c) + d, r, "Rubber", 12, caps=True)


# ------------------------------------------------------------------------------------------------ the shooting range
@kit((92, 8, 228))
def RangeBooth(m):
    """the wall between two shooters: steel frame, foam on both sides; its front end stands on the bench. Pivot: middle of the part behind the bench"""
    slab(m, -46, 46, -1.6, 1.6, 8, 228, "SteelDark", "tdlr")
    slab(m, -94, -46, -1.6, 1.6, 104, 228, "SteelDark", "tdl")
    for s in (1, -1):
        y = s * 1.7
        for x0, x1, z0 in ((-46, 46, 14), (-91, -46, 108)):
            for a, b in ((z0, (z0 + 224) / 2), ((z0 + 224) / 2, 224)):
                p = [(x0, y, a), (x1, y, a), (x1, y, b), (x0, y, b)]
                big(m, p if s > 0 else [p[1], p[0], p[3], p[2]], "Foam")
    for x0, x1, z0, z1 in ((-94, 46, 224, 230), (42, 47, 0, 230), (-95, -90, 104, 230), (-47, 42, 4, 12)):
        slab(m, x0, x1, -3, 3, z0, z1, "SteelDark")
    slab(m, 36, 56, -12, 12, 0, 1.5, "SteelDark")
    slab(m, 46.9, 48, -2.2, 2.2, 60, 200, "Hazard", "rfb")
    for s in (1, -1):                                  # a hook with ear protectors
        m.tube((20, s * 2, 168), (20, s * 7, 170), .5, "Chrome", 6)
        for q in (-1, 1):
            m.tube((20 + q * 8 - 2, s * 6, 150), (20 + q * 8 + 2, s * 6, 150), 4.2, "Red" if s > 0 else "Yellow", 10, caps=True)
        P = [(20 + 8.5 * np.cos(t), s * 6, 156 + 13 * np.sin(t)) for t in np.linspace(0, np.pi, 8)]
        for a, b in zip(P, P[1:]):
            m.tube(a, b, .7, "Dark", 5)


@kit()
def ShootBench(m):
    """the bench of the shooting range for five shooters (each 140 cm along y): steel, rubber mats, numbers of cartridge boxes. It is worn
    by Range_Bench: 50 x 700 cm, its top is at z 95"""
    slab(m, -25, 25, -350, 350, 91, 95, "Ply")
    slab(m, -25.6, 25.6, -350.4, 350.4, 90.4, 94.4, "SteelDark", "fblr")
    for y0 in range(-350, 350, 140):
        slab(m, -17, 17, y0 + 9, y0 + 131, 8, 90.4, "Olive", "lr")
        for z in (30, 62):
            slab(m, 17, 18, y0 + 9, y0 + 131, z, z + 2, "SteelDark", "rtd")
        slab(m, -20, 22, y0 + 20, y0 + 120, 95, 95.9, "Rubber", "fblrt")
    for y in range(-350, 351, 140):
        a, b = (y - 4 if y > -350 else y), (y + 4 if y < 350 else y)
        slab(m, -22, 22, a, b, 0, 90.4, "SteelDark", "fblr")
        slab(m, 22, 23, a, b, 6, 86, "Hazard", "r")
    slab(m, -18, 18, -350, 350, 0, 8, "SteelDark", "lr")
    r = np.random.default_rng(21)
    for i, y in enumerate((-262, -236, -118, 24, 52, 180, 300)):
        b = mb.M()
        slab(b, -5.4, 5.4, -7, 7, 0, 4.8, "Card", "blrt")
        pic(b, (0, 7.05, 2.4), 10.8, 4.8, "AmmoA" if i % 2 else "AmmoB")
        m.addr(b, (-12 + r.uniform(-4, 6), y, 95.9), -90 + r.uniform(-25, 25))
    for y in (-300, -90, 110, 250):
        for _ in range(5):
            x, v = r.uniform(-10, 18), y + r.uniform(-18, 18)
            m.tube((x, v, 95.9), (x, v, 99.8), .55, "Brass", 7, .5, caps=True)


@kit()
def RangeRail(m):
    """a rail under the ceiling that brings the paper target to you: 11.2 m, its carrier hangs at the far end (-x). Hang it at z 250"""
    slab(m, -560, 560, -3, 3, 0, 5, "Steel", "fbtd")
    slab(m, -560, 560, -1, 1, -1.5, 0, "Chrome", "fbd")
    for x in (-540, -270, 0, 270, 540):
        m.tube((x, 0, 5), (x, 0, 152), .9, "SteelDark", 6)
        slab(m, x - 5, x + 5, -5, 5, 149, 150, "SteelDark", "fblrd")
    slab(m, 535, 560, -8, 8, -9, 4, "Blue")
    pic(m, (560.3, 0, -2.5), 10, 7, "Panel", -90)
    slab(m, -520, -500, -5, 5, -8, -1, "SteelDark")
    m.tube((-510, 0, -8), (-510, 0, -24), .6, "Chrome", 6)
    slab(m, -511, -509, -33, 33, -27, -24, "SteelDark")
    for y in (-24, 24):
        slab(m, -512, -508.4, y - 2, y + 2, -32, -26, "Dark")


@kit()
def PaperTarget(m):
    """a paper target (rings, so that nobody takes it for one of the men that fall over), hung on by two clips (its upper edge is at z 0); you see it from +x"""
    w = mb.M()
    n = 5
    for i in range(n):
        a, b = i / n, (i + 1) / n
        for s in (1, -1):
            f = lambda t: 2.4 * np.sin(t * 2.4) * t
            p = [(-30, f(b) + s * .1, -90 * b), (30, f(b) + s * .1, -90 * b), (30, f(a) + s * .1, -90 * a), (-30, f(a) + s * .1, -90 * a)]
            w.quad(p if s > 0 else [p[1], p[0], p[3], p[2]], "TargetB" if s > 0 else "White", (0, 1 - b, 1, 1 - a) if s > 0 else None)
    m.addr(w, (0, 0, 0), -90)


@kit()
def RangeBaffle(m):
    """a slanting board under the ceiling that catches what flies too high: 7.9 m wide (along y), z 0 is the ceiling"""
    w = mb.M()
    slab(w, -2, 2, -395, 395, -38, 38, "Ply", "fbtd")
    for a in range(-395, 395, 158):
        big(w, [(2.1, a + 158, -38), (2.1, a, -38), (2.1, a, 38), (2.1, a + 158, 38)], "Foam")
        big(w, [(-2.1, a, -38), (-2.1, a + 158, -38), (-2.1, a + 158, 38), (-2.1, a, 38)], "SteelDark")
    for a in range(-395, 396, 158):
        slab(w, -4.5, 4, a - 3 if a > -395 else a, a + 3 if a < 395 else a, -38, 38, "SteelDark", "fblrtd")
    slab(w, 2, 5, -395, 395, -40, -34, "Hazard", "rtd")
    m.addr(w, (0, 0, -42), 0, 32)
    for y in (-380, -126, 126, 380):
        m.tube((-20, y, -12), (-20, y, 0), 1, "SteelDark", 6)
        m.tube((18, y, -70), (18, y, 0), 1, "SteelDark", 6)


def case(m, at, yaw, l=3.9, r=.62):
    a = np.radians(yaw)
    d = np.array([np.cos(a), np.sin(a), 0])
    p = np.array([at[0], at[1], at[2] + r])
    m.tube(p - d * l / 2, p + d * l * .28, r, "Brass", 7, caps=True)
    m.tube(p + d * l * .28, p + d * l / 2, r, "Brass", 7, r * .68)
    m.tube(p + d * l * .5, p + d * l * .501, r * .6, "Dark", 7, caps=True)


def scatter(m, n, sx, sy, seed, keep=None):
    r = np.random.default_rng(seed)
    for _ in range(n):
        x, y = r.normal(0, sx), r.normal(0, sy)
        case(m, (x, y, 0), r.uniform(0, 360), *((3.9, .62) if r.random() < .6 else (1.9, .5)))


@kit()
def BrassA(m):
    """empty cases on the floor, where somebody has shot"""
    scatter(m, 46, 24, 30, 1)


@kit()
def BrassB(m):
    """empty cases, fewer and wider"""
    scatter(m, 26, 42, 34, 2)


@kit((70, 48, 92))
def AmmoStand(m):
    """a small steel table with cartridge boxes, a few open, and a bucket for the cases"""
    for x in (-32, 32):
        for y in (-21, 21):
            slab(m, x - 1.5, x + 1.5, y - 1.5, y + 1.5, 0, 88, "SteelDark", "fblr")
    slab(m, -35, 35, -24, 24, 88, 91, "Steel")
    slab(m, -34, 34, -23, 23, 30, 32, "Steel")
    r = np.random.default_rng(3)
    for i in range(5):
        for k in range(3 if i < 3 else 1 + i % 2):
            x, y, z = -26 + i * 12.5, -12 + r.uniform(-1, 1), 91 + k * 5
            slab(m, x - 5.4, x + 5.4, y - 7, y + 7, z, z + 4.8, "Card", "blrt")
            pic(m, (x, y + 7.05, z + 2.4), 10.8, 4.8, "AmmoA" if i % 2 else "AmmoB")
    for i in range(4):
        for k in range(2):
            x, z = -24 + i * 16, 32 + k * 12
            slab(m, x - 7.6, x + 7.6, -15, 12, z, z + 11.6, "Card", "blrt")
            pic(m, (x, 12.05, z + 5.8), 15.2, 11.6, "AmmoC" if i == 2 else "AmmoB")
    slab(m, 12, 26, 8, 17, 91, 94, "Card", "fblr")
    for i in range(6):
        for j in range(3):
            m.tube((14 + i * 2, 10 + j * 2.4, 91.5), (14 + i * 2, 10 + j * 2.4, 95.4), .5, "Brass", 6, caps=True)


# ------------------------------------------------------------------------------------------------ rooms
@kit((240, 90, 76))
def LongTable(m):
    """a table for eight: light top, steel legs"""
    slab(m, -120, 120, -45, 45, 72, 75, "Laminate")
    slab(m, -120.3, 120.3, -45.3, 45.3, 72.5, 74.5, "WoodDark", "fblr")
    for x in (-104, 104):
        for y in (-36, 36):
            m.tube((x, y, 0), (x, y, 72), 2, "SteelDark", 8)
            m.tube((x, y, 0), (x, y, 1.5), 3, "Rubber", 8)
        slab(m, x - 1.5, x + 1.5, -36, 36, 66, 70, "SteelDark", "lrtd")
    slab(m, -104, 104, -1.5, 1.5, 66, 70, "SteelDark", "fbtd")


@kit((48, 50, 84))
def StackChair(m):
    """a plastic chair with steel legs; you sit looking to +y"""
    for x in (-19, 19):
        m.tube((x, 20, 0), (x * .92, 17, 44), 1.1, "Chrome", 7)
        m.tube((x, -21, 0), (x * .92, -15, 44), 1.1, "Chrome", 7)
        m.tube((x * .92, -15, 44), (x * .88, -23, 80), 1.1, "Chrome", 7)
    pad(m, -21, 21, -19, 21, 42, 46, "PlasticBlue", 2)
    slab(m, -21, 21, -19, 21, 41.5, 42, "PlasticBlue", "d")
    b = mb.M()
    pad(b, -20, 20, -15, 15, 0, 3, "PlasticBlue", 2)
    slab(b, -20, 20, -15, 15, -.5, 0, "PlasticBlue", "d")
    m.addr(b, (0, -20.5, 68), 0, 0, -78)


@kit((274, 153, 78))
def PongTable(m):
    """table tennis, with net, two bats and a ball"""
    slab(m, -137, 137, -76.2, 76.2, 73, 75.6, "SteelDark", "fblrd")
    for s in (-1, 1):
        x0, x1 = (-137, 0) if s < 0 else (0, 137)
        m.quad([(x0, 76.2, 75.7), (x1, 76.2, 75.7), (x1, -76.2, 75.7), (x0, -76.2, 75.7)], "Pong", (0, 0, .5, 1) if s < 0 else (.5, 0, 1, 1))
        for x in (40, 112):
            for y in (-55, 55):
                m.tube((s * x, y, 3), (s * x, y, 73), 2, "Steel", 8)
                wheel(m, (s * x, y, 4), 4, 3)
            slab(m, s * x - 1.5, s * x + 1.5, -55, 55, 20, 24, "Steel", "lrtd")
    pic(m, (0, 0, 83.6), 168, 15.2, "Net", 90, two=True)
    for y in (-84, 84):
        m.tube((0, y, 70), (0, y, 92), 1, "Dark", 8, caps=True)
    for x, y, a, c in ((-84, 34, 40, "Red"), (92, -22, 200, "Dark")):
        b = mb.M()
        b.tube((0, 0, 0), (0, 0, 1.3), 7.6, c, 14, caps=True)
        slab(b, 7, 17, -1.4, 1.4, 0, 1.6, "WoodDark")
        m.addr(b, (x, y, 75.8), a)
    for i, (r, z) in enumerate(((1.2, 0), (2, 1), (1.2, 3))):
        if i:
            m.tube((-62, 12, 75.8 + zz), (-62, 12, 75.8 + z), rr, "White", 8, r, caps=True)
        rr, zz = r, z


@kit((206, 92, 80))
def Couch(m):
    """a gray couch for three; you sit looking to +y"""
    slab(m, -100, 100, -42, 38, 10, 24, "FabricGrey")
    for i in range(3):
        pad(m, -79 + i * 53, -27 + i * 53, -24, 42, 24, 43, "FabricGrey", 6)
    for i in range(3):
        b = mb.M()
        pad(b, -26, 26, -21, 21, 0, 17, "FabricGrey", 7)
        m.addr(b, (-53 + i * 53, -26, 60), 0, 0, -76)
    for s in (-1, 1):
        pad(m, *sorted((s * 80, s * 101)), -43, 41, 10, 60, "FabricGrey", 6)
        for y in (-36, 32):
            slab(m, s * 92 - 3, s * 92 + 3, y - 3, y + 3, 0, 10, "WoodDark")
    slab(m, -82, 82, -45, -36, 10, 74, "FabricGrey", "bt")
    b = mb.M()
    pad(b, -21, 21, -21, 21, 0, 12, "FabricBlue", 6)
    m.addr(b, (-62, -4, 58), 8, 12, -58)


@kit((112, 62, 42))
def CoffeeTable(m):
    """a low table with magazines and a game of chess"""
    slab(m, -55, 55, -30, 30, 38, 41, "WoodDark")
    slab(m, -50, 50, -26, 26, 14, 15.5, "WoodDark")
    for x in (-51, 51):
        for y in (-26, 26):
            slab(m, x - 2, x + 2, y - 2, y + 2, 0, 38, "SteelDark", "fblr")
    for i, (x, y, a) in enumerate(((-34, 6, 12), (-31, 9, -20), (-36, -8, 55))):
        b = mb.M()
        slab(b, -10.5, 10.5, -14, 14, 0, .7, "White", "fblr")
        pic(b, (0, 0, .75), 21, 28, "Mags", 0, True, part=(i / 4, 0, (i + 1) / 4, 1))
        m.addr(b, (x, y, 41 + i * .75 * (i < 2)), a)
    slab(m, 8, 44, -18, 18, 41, 42.4, "WoodDark", "fblr")
    pic(m, (26, 0, 42.45), 36, 36, "Chess", 0, True)
    r = np.random.default_rng(5)
    for c, rows in (("White", (0, 1, 3)), ("Dark", (7, 6, 4))):
        for j in rows:
            for i in range(8):
                if (j in (3, 4) and i not in (3, 4, 6)) or (j in (1, 6) and i in (3, 4) and r.random() < .8):
                    continue
                x, y, h = 8 + 36 * (i + .5) / 8, -18 + 36 * (j + .5) / 8, 4.2 if j in (1, 6, 3, 4) else 6.5
                m.tube((x, y, 42.4), (x, y, 42.4 + h * .75), 1.35, c, 7, .7)
                m.tube((x, y, 42.4 + h * .72), (x, y, 42.4 + h), 1.0, c, 7, .5, caps=True)


def rug(m, name):
    m.quad([(-150, 100, 1.1), (150, 100, 1.1), (150, -100, 1.1), (-150, -100, 1.1)], name)
    slab(m, -150, 150, -100, 100, 0, 1.1, "FabricGrey", "fblr")


@kit()
def RugRed(m):
    """a red carpet, 3 x 2 m"""
    rug(m, "RugA")


@kit()
def RugBlue(m):
    """a blue carpet, 3 x 2 m"""
    rug(m, "RugB")


@kit((44, 44, 120))
def PotPlant(m):
    """a green plant in a pot: somebody waters it"""
    m.tube((0, 0, 0), (0, 0, 34), 15, "White", 14, 20)
    m.tube((0, 0, 30), (0, 0, 30.1), 18.6, "WoodDark", 14, caps=True)
    r = np.random.default_rng(8)
    for i in range(22):
        a, l, up = i * 2.399, r.uniform(48, 92), r.uniform(.9, 1.7)
        d = np.array([np.cos(a), np.sin(a), 0])
        s = np.array([-d[1], d[0], 0])
        w0 = r.uniform(5, 8)
        P = []
        for t in np.linspace(0, 1, 5):
            P.append((d * (4 + l * .75 * t ** 1.3) + np.array([0, 0, 30 + l * up * (t - .42 * t * t * (1.9 - .6 * up))]), w0 * np.sin(np.pi * (.12 + .86 * t)) + .3))
        for k, ((p, w), (q, v)) in enumerate(zip(P, P[1:])):
            f = [p - s * w, p + s * w, q + s * v, q - s * v]
            m.quad(f, "Leaf", (0, k / 4, 1, (k + 1) / 4))
            m.quad([f[1], f[0], f[3], f[2]], "Leaf", (0, k / 4, 1, (k + 1) / 4))


@kit((34, 34, 110))
def WaterCooler(m):
    """a water dispenser with a big bottle"""
    slab(m, -16, 16, -16, 16, 2, 98, "White")
    slab(m, -12, 12, 15.8, 16.3, 52, 84, "Dark", "f")
    for x, c in ((-5, "PlasticBlue"), (5, "Red")):
        slab(m, x - 1.5, x + 1.5, 16, 21, 74, 77, c)
    slab(m, -11, 11, 14, 22, 52, 54, "SteelDark")
    m.tube((0, 0, 98), (0, 0, 104), 6, "PlasticBlue", 14, 13)
    m.tube((0, 0, 104), (0, 0, 134), 13, "PlasticBlue", 14)
    m.tube((0, 0, 134), (0, 0, 137), 13, "PlasticBlue", 14, 10, caps=True)


@kit()
def WetSign(m):
    """a yellow sign: wet floor"""
    for s in (1, -1):
        b = mb.M()
        slab(b, -14, 14, -.6, .6, 0, 62, "Yellow", "blrtd")
        pic(b, (0, .65, 31), 28, 62, "Wet")
        m.addr(b, (0, s * 15, 0), 0 if s > 0 else 180, 0, -13)


@kit((62, 40, 90))
def MopBucket(m):
    """a bucket on wheels with a mop in it"""
    m.tube((0, 0, 8), (0, 0, 34), 15, "Yellow", 14, 19)
    m.tube((0, 0, 30), (0, 0, 30.1), 17, "Dark", 14, caps=True)
    slab(m, -12, 12, -19, -8, 26, 44, "SteelDark")
    for a in (45, 135, 225, 315):
        wheel(m, (13 * np.cos(np.radians(a)), 13 * np.sin(np.radians(a)), 4), 4, 3)
    m.tube((2, 4, 26), (22, 12, 150), 1.3, "WoodDark", 7)
    r = np.random.default_rng(9)
    for i in range(16):
        a = i * .39
        m.tube((2, 4, 36), (2 + 11 * np.cos(a), 4 + 11 * np.sin(a), 29 + r.uniform(-1, 3)), 1.3, "Rope", 5)


@kit((130, 80, 130))
def CableDrum(m):
    """a wooden drum with black cable, standing on its edge (it rolls along x)"""
    for s in (-1, 1):
        m.tube((0, s * 34, 65), (0, s * 38, 65), 65, "Ply", 22)
        for y, f in ((s * 38, 1), (s * 34, -1)):
            pts = [(65 * np.cos(t), y, 65 + 65 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 23)[:-1]]
            pts = pts if s * f > 0 else pts[::-1]
            x, y_, w, h = TR["ReelEnd"]
            m.face(pts[::-1], [((x + w * (.5 + .49 * (p[0] / 65))) / 1024, 1 - (y_ + h * (.5 - .49 * ((p[2] - 65) / 65))) / 1024) for p in pts[::-1]], "T")
    x, y_, w, h = TR["Cable"]
    for i in range(20):
        t0, t1 = i * np.pi / 10, (i + 1) * np.pi / 10
        P = [(50 * np.cos(t), y, 65 + 50 * np.sin(t)) for t, y in ((t0, -34), (t0, 34), (t1, 34), (t1, -34))]
        uv = [((x + .5 + (w - 1) * (i % 4 + (k in (2, 3))) / 4) / 1024, 1 - (y_ + .5 + (h - 1) * (k in (1, 2))) / 1024) for k in range(4)]
        m.face(P[::-1], uv[::-1], "T")
    for s in (-1, 1):
        m.obox((s * 30, 0, 6), (16, 84, 12), 0, "Ply")
    P = [(42, 20, 21), (60, 24, 3), (92, 30, 1.6), (118, 12, 1.6)]
    for a, b in zip(P, P[1:]):
        m.tube(a, b, 1.6, "Dark", 7)


@kit((76, 46, 98))
def ToolTrolley(m):
    """a red tool trolley with drawers"""
    slab(m, -36, 36, -22, 22, 12, 92, "Red")
    slab(m, -37, 37, -23, 23, 92, 95, "Rubber")
    for i, (z0, z1) in enumerate(((14, 34), (36, 52), (54, 66), (68, 79), (81, 91))):
        slab(m, -34, 34, 22, 23.2, z0, z1, "Red", "flrtd")
        slab(m, -26, 26, 23.2, 24.6, z1 - 3.2, z1 - 1.6, "Chrome", "flrtd")
    for x in (-30, 30):
        for y in (-17, 17):
            wheel(m, (x, y, 6), 6, 4)
    m.tube((37, -18, 84), (44, -18, 84), 1, "Chrome", 7); m.tube((37, 18, 84), (44, 18, 84), 1, "Chrome", 7); m.tube((44, -18, 84), (44, 18, 84), 1, "Chrome", 7)
    for i, (x, y, a, l) in enumerate(((-20, 2, 20, 24), (-8, -4, 75, 20), (10, 3, -15, 28), (22, -6, 40, 16))):
        b = mb.M()
        slab(b, -l / 2, l / 2, -1, 1, 0, 1.2, "Chrome")
        slab(b, l / 2 - 1, l / 2 + 4, -2.3, 2.3, 0, 1.4, "Chrome")
        m.addr(b, (x, y, 95), a)


@kit((110, 46, 160))
def GasBottles(m):
    """three gas bottles, chained into a stand"""
    slab(m, -55, 55, -22, 22, 0, 4, "SteelDark")
    for x in (-53, 53):
        slab(m, x - 2, x + 2, -22, -18, 4, 120, "SteelDark")
    for z in (60, 110):
        slab(m, -55, 55, -22, -20, z, z + 5, "SteelDark")
    for i, c in enumerate(("Green", "Steel", "Blue")):
        x = -34 + 34 * i
        m.tube((x, 0, 4), (x, 0, 132), 13, c, 16)
        m.tube((x, 0, 132), (x, 0, 143), 13, c, 16, 5)
        m.tube((x, 0, 143), (x, 0, 158), 4.5, "Steel", 10, caps=True)
        slab(m, x - 6, x + 6, -1, 1, 149, 151, "Brass")
        pic(m, (x, 13.2, 96), 15, 9, "Gas")
    P = [(-54, -18, 86), (-48, 8, 83), (-34, 13.8, 82), (-17, 10, 84), (0, 13.8, 82), (17, 10, 84), (34, 13.8, 82), (48, 8, 83), (54, -18, 86)]
    for a, b in zip(P, P[1:]):
        m.tube(a, b, .8, "Chrome", 5)


@kit((120, 120, 105))
def DrumPallet(m):
    """four steel drums on a pallet, tied together"""
    for y in (-52, 0, 52):
        slab(m, -60, 60, y - 6, y + 6, 0, 10, "Ply")
    for i in range(7):
        slab(m, -60 + i * 17.6, -46 + i * 17.6, -60, 60, 10, 12.5, "Ply")
    for i, (x, y) in enumerate(((-29, -29), (29, -29), (-29, 29), (29, 29))):
        c = ("Blue", "Blue", "Olive", "Blue")[i]
        for a, b, r0, r1 in ((12.5, 41, 28, 28), (41, 43, 28, 29), (43, 45, 29, 28), (45, 72, 28, 28), (72, 74, 28, 29), (74, 76, 29, 28), (76, 99, 28, 28), (99, 101, 28, 29)):
            m.tube((x, y, a), (x, y, b), r0, c, 18, r1)
        m.tube((x, y, 99), (x, y, 99.1), 28, c, 18, caps=True)
        m.tube((x + 14, y, 99), (x + 14, y, 101), 3.2, "Chrome", 9, caps=True)
    for a, b in (((-58.5, -29), (-58.5, 29)), ((58.5, 29), (58.5, -29)), ((-29, 58.5), (29, 58.5)), ((29, -58.5), (-29, -58.5)), ((-58.5, 29), (-29, 58.5)), ((29, 58.5), (58.5, 29)), ((58.5, -29), (29, -58.5)), ((-29, -58.5), (-58.5, -29))):
        (x0, y0), (x1, y1) = a, b
        p = [(x1, y1, 56), (x0, y0, 56), (x0, y0, 61), (x1, y1, 61)]
        m.quad(p, "Yellow"); m.quad([p[1], p[0], p[3], p[2]], "Yellow")


@kit((250, 170, 140))
def NetPile(m):
    """crates under a camouflage net"""
    r = np.random.default_rng(12)
    nx, ny = 28, 20
    load = ((-62, -16, 46, 50, 112), (36, 4, 44, 54, 78), (-30, 46, 34, 22, 60), (92, -34, 20, 26, 44))

    def z(x, y):
        h = 0
        for cx, cy, hx, hy, hh in load:
            d = np.hypot(max(abs(x - cx) - hx, 0), max(abs(y - cy) - hy, 0))
            h = max(h, hh + 2 - d * 2.3 if d < 14 else (hh - 30) * np.exp(-(d - 14) / 11))
        return h
    G = [[None] * (ny + 1) for _ in range(nx + 1)]
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = -128 + 256 * i / nx + r.uniform(-2, 2), -88 + 176 * j / ny + r.uniform(-2, 2)
            h = z(x, y)
            G[i][j] = np.array([x, y, max(.6, h + r.uniform(-1.6, .6)) if h > 4 else .6 + r.uniform(0, 1.5)])
    for i in range(nx):
        for j in range(ny):
            u, v = (i % (nx // 2)) / (nx // 2), (j % (ny // 2)) / (ny // 2)
            m.quad([G[i][j + 1], G[i + 1][j + 1], G[i + 1][j], G[i][j]], "Camo", (u, v, u + 2 / nx, v + 2 / ny))
    # what looks out from under it, and the ropes over it
    slab(m, 112, 156, -56, -12, 0, 42, "Olive")
    pic(m, (134, -11.9, 21), 44, 32, "Crate")
    slab(m, 62, 118, 44, 92, 0, 36, "Ply")
    pic(m, (90, 92.1, 18), 40, 26, "AmmoB")
    for x in (-86, -36, 20, 58):
        P = [(x, y, z(x, y) + 2.2 if z(x, y) > 4 else 2.0) for y in np.linspace(-92, 92, 24)]
        for q, w in zip(P, P[1:]):
            m.tube(q, w, 1.1, "Rope", 5)
    for x, y, a in ((-128, -90, 20), (128, 88, -15), (-126, 90, 70), (40, -94, 5)):
        m.obox((x, y, 6), (34, 18, 11), a, "FabricOlive")


@kit((330, 120, 215))
def Forklift(m):
    """a yellow forklift; its fork looks to +x"""
    slab(m, -100, 62, -48, 48, 24, 66, "Yellow")
    slab(m, -108, -62, -50, 50, 30, 104, "Yellow")
    slab(m, -109, -108, -50, 50, 34, 60, "Hazard", "l")
    pic(m, (-108.4, 0, 84), 56, 26, "Crate", 90)
    slab(m, 20, 66, -46, 46, 66, 92, "SteelDark")
    pad(m, -52, -8, -24, 24, 66, 84, "Rubber", 5)
    b = mb.M(); pad(b, -24, 24, -24, 24, 0, 12, "Rubber", 5); m.addr(b, (-52, 0, 110), 90, 0, -80)
    for y in (-44, 44):
        m.tube((-94, y, 104), (-78, y, 208), 3, "Dark", 8); m.tube((52, y, 90), (36, y, 208), 3, "Dark", 8); m.tube((-78, y, 208), (36, y, 208), 3, "Dark", 8)
    for x in (-78, -50, -22, 8, 36):
        m.tube((x, -44, 208), (x, 44, 208), 2.2, "Dark", 7)
    m.tube((26, 0, 92), (10, 0, 116), 2, "Dark", 7)
    b = mb.M()
    P = [(17 * np.cos(t), 17 * np.sin(t), 0) for t in np.linspace(0, 2 * np.pi, 15)]
    for p, q in zip(P, P[1:]):
        b.tube(p, q, 1.3, "Dark", 6)
    m.addr(b, (8, 0, 119), 0, -35)
    for x, r_, w in ((-72, 25, 20), (48, 31, 24)):
        for s in (-1, 1):
            m.tube((x, s * (52 - w / 2), r_), (x, s * (52 + w / 2), r_), r_, "Rubber", 18, caps=True)
            m.tube((x, s * (52 + w / 2), r_), (x, s * (52.6 + w / 2), r_), r_ * .55, "Yellow", 14, caps=True)
    for y in (-30, 30):
        slab(m, 68, 78, y - 5, y + 5, 8, 214, "SteelDark"); slab(m, 78, 84, y - 4, y + 4, 10, 150, "Steel")
    for z in (60, 140, 206):
        slab(m, 69, 77, -30, 30, z, z + 8, "SteelDark", "lrtd")
    slab(m, 84, 88, -44, 44, 14, 54, "SteelDark")
    for y in (-26, 26):
        slab(m, 84, 196, y - 6, y + 6, 8, 11, "Steel"); slab(m, 88, 92, y - 6, y + 6, 11, 54, "Steel")
    m.tube((-20, 0, 210), (-20, 0, 222), 5, "Yellow", 10, caps=True)


@kit((60, 76, 168))
def TrayTrolley(m):
    """a rack on wheels for the used trays"""
    for x in (-27, 27):
        for y in (-34, 34):
            m.tube((x, y, 8), (x, y, 168), 1.4, "Chrome", 7)
            wheel(m, (x, y, 5), 5, 3)
    for z in (12, 164):
        for y in (-34, 34):
            m.tube((-27, y, z), (27, y, z), 1.2, "Chrome", 6)
        for x in (-27, 27):
            m.tube((x, -34, z), (x, 34, z), 1.2, "Chrome", 6)
    r = np.random.default_rng(15)
    for i in range(11):
        z = 24 + i * 12.5
        for x in (-26, 26):
            slab(m, x - 1, x + 1, -33, 33, z - 1, z, "Chrome", "fblrt")
        if i in (3, 7, 8):
            continue
        slab(m, -25, 25, -30 + r.uniform(0, 5), 30, z, z + 1.6, ("Red", "Green", "PlasticBlue")[i % 3])
        if i % 2 == 0:
            x, y = r.uniform(-8, 8), r.uniform(-8, 8)
            m.tube((x, y, z + 1.6), (x, y, z + 3.2), 7, "White", 14, 11.5)
            m.tube((x, y, z + 2), (x, y, z + 2.1), 8.5, "White", 14, caps=True)


@kit((110, 110, 220))
def PunchBag(m):
    """a punching bag on a stand"""
    slab(m, -50, 50, -55, -47, 0, 5, "SteelDark"); slab(m, -50, 50, 47, 55, 0, 5, "SteelDark"); slab(m, -5, 5, -55, 55, 0, 5, "SteelDark")
    slab(m, -5, 5, -55, -46, 5, 215, "SteelDark"); slab(m, -4, 4, -55, 10, 208, 216, "SteelDark")
    m.obox((0, -34, 190), (5, 46, 5), 0, "SteelDark", 48)
    for a in range(4):
        t = a * np.pi / 2 + .6
        m.tube((0, 4, 207), (13 * np.cos(t), 4 + 13 * np.sin(t), 176), .6, "Chrome", 5)
    m.tube((0, 4, 76), (0, 4, 174), 17, "Red", 18); m.tube((0, 4, 174), (0, 4, 177), 17, "Red", 18, 14, caps=True); m.tube((0, 4, 72), (0, 4, 76), 14, "Red", 18, 17, caps=True)
    for z in (84, 124, 164):
        m.tube((0, 4, z), (0, 4, z + 4), 17.3, "Dark", 18)
    for x in (-30, 30):
        m.obox((x, -51, 9), (24, 14, 8), 0, "FabricOlive")


@kit((130, 170, 125))
def WeightBench(m):
    """a bench with a bar and weights; you lie with your head to -y"""
    pad(m, -14, 14, -62, 62, 40, 48, "Rubber", 3); slab(m, -14, 14, -62, 62, 39, 40, "Ply", "d")
    for y in (-46, 50):
        slab(m, -3, 3, y - 3, y + 3, 0, 39, "SteelDark"); slab(m, -24, 24, y - 3, y + 3, 0, 4, "SteelDark")
    slab(m, -3, 3, -46, 50, 30, 36, "SteelDark", "lrtd")
    for x in (-50, 50):
        slab(m, x - 3, x + 3, -60, -54, 0, 104, "SteelDark"); slab(m, x - 3, x + 3, -80, -30, 0, 4, "SteelDark")
        slab(m, x - 2, x + 2, -54, -46, 98, 101, "SteelDark"); slab(m, x - 2, x + 2, -48, -46, 101, 106, "SteelDark")
    m.tube((-98, -51, 103.4), (98, -51, 103.4), 1.4, "Chrome", 8, caps=True)
    for s in (-1, 1):
        for x, r_, w in ((72, 21, 4), (77, 17, 4), (82, 12, 3)):
            m.tube((s * x, -51, 103.4), (s * (x + w), -51, 103.4), r_, "Dark", 20, caps=True)
    for x, y in ((-36, 40), (-36, 58), (38, 52)):
        for q in (-9, 9):
            m.tube((x + q - 3, y, 7), (x + q + 3, y, 7), 7, "Dark", 8, caps=True)
        m.tube((x - 7, y, 7), (x + 7, y, 7), 1.4, "Chrome", 7)


@kit((210, 210, 110))
def FloorHatch(m):
    """a grating over a shaft, with a rail on three sides; the open side looks to +y, where the ladder goes down"""
    m.quad([(-95, 95, 2), (95, 95, 2), (95, -95, 2), (-95, -95, 2)], "Grate")
    for a in ("f", "b"):
        y0, y1 = (95, 103) if a == "f" else (-103, -95)
        slab(m, -103, 103, y0, y1, 0, 4, "Hazard")
    for x0, x1 in ((-103, -95), (95, 103)):
        slab(m, x0, x1, -95, 95, 0, 4, "Hazard")
    Q = [(-99, 99), (-99, 0), (-99, -99), (0, -99), (99, -99), (99, 0), (99, 99)]
    for x, y in Q:
        m.tube((x, y, 0), (x, y, 108), 2, "Yellow", 8, caps=True)
        m.tube((x, y, 4), (x, y, 5.5), 5, "Yellow", 8, caps=True)
    for (x0, y0), (x1, y1) in zip(Q, Q[1:]):
        for z in (55, 106):
            m.tube((x0, y0, z), (x1, y1, z), 1.9, "Yellow", 8)
    for x in (-20, 20):
        m.tube((x, 88, 2), (x, 88, 92), 1.8, "Chrome", 8, caps=True)
    m.tube((-20, 88, 62), (20, 88, 62), 1.4, "Chrome", 7)


@kit((60, 50, 130))
def SackTruck(m):
    """a hand truck with boxes on it"""
    for x in (-16, 16):
        m.tube((x, -18, 12), (x, -24, 126), 1.5, "Blue", 8)
        wheel(m, (x * 1.5, -20, 12), 12, 5, "y")
    for z in (40, 80, 122):
        m.tube((-16, -18 - z * .05, z), (16, -18 - z * .05, z), 1.3, "Blue", 7)
    slab(m, -20, 20, -16, 14, 1, 2.4, "Blue")
    r = np.random.default_rng(18)
    z = 2.4
    for i, h in enumerate((34, 30, 24)):
        b = mb.M()
        w = 21 - i * 1.5
        slab(b, -w, w, -15, 15, 0, h, "Card")
        slab(b, -w - .1, w + .1, -3, 3, h, h + .15, "Ply", "t")
        pic(b, (w * .4, 15.1, h * .5), 18, 11, "AmmoC" if i == 1 else "AmmoA")
        m.addr(b, (r.uniform(-1.5, 1.5), 0, z), r.uniform(-5, 5))
        z += h


@kit((150, 64, 92))
def PartsTable(m):
    """a table with a rubber mat where weapons are cleaned: rods, a rag, oil"""
    slab(m, -75, 75, -32, 32, 86, 90, "Ply")
    for x in (-70, 70):
        for y in (-27, 27):
            slab(m, x - 2.5, x + 2.5, y - 2.5, y + 2.5, 0, 86, "SteelDark", "fblr")
        slab(m, x - 2, x + 2, -27, 27, 16, 20, "SteelDark", "lrtd")
    slab(m, -70, 70, -25, 25, 18, 20, "Ply")
    slab(m, -62, 40, -26, 26, 90, 90.5, "Rubber", "fblrt")
    for i, (x, y, a) in enumerate(((-38, 18, 2), (-36, 21, -3), (-40, 15, 5))):
        m.addr((lambda b: (b.tube((-22, 0, .6), (22, 0, .6), .4, "Brass", 6), b.tube((-30, 0, .9), (-22, 0, .9), 1.1, "WoodDark", 7, caps=True), b)[2])(mb.M()), (x, y, 90.5), a)
    for x, y, r_, h, c in ((56, 14, 4, 15, "Yellow"), (66, 10, 3, 11, "Green"), (60, -10, 5, 10, "Chrome")):
        m.tube((x, y, 90), (x, y, 90 + h), r_, c, 12); m.tube((x, y, 90 + h), (x, y, 91.5 + h), r_, c, 12, r_ * .4, caps=True)
    pad(m, 14, 34, -20, 2, 90.5, 92, "FabricGrey", 1.2)
    for i in range(3):
        slab(m, -50 + i * 32, -24 + i * 32, -18, 14, 20, 38, "Card", "blrt"); pic(m, (-37 + i * 32, 14.1, 29), 26, 18, "AmmoB" if i % 2 else "AmmoA")


@kit()
def RangeLight(m):
    """a box on the wall with letters that glow: range in use (you see it from +y)"""
    slab(m, -62, 62, 0, 9, -16, 16, "Dark")
    pic(m, (0, 9.1, 0), 116, 26, "Hot")


SHARP = {"PaperTarget", "PotPlant", "RugRed", "RugBlue", "NetPile", "BrassA", "BrassB"}        # (no bevel)


def mesh_of(name, mat):
    import bpy, bmesh
    m = M()
    KIT[name](m)
    o = mb.to_blender(m, "SM_Env_" + name, mat)
    me = o.data
    b = bmesh.new()
    b.from_mesh(me)
    if name != "PotPlant" and name != "PaperTarget":
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=.02)
    b.to_mesh(me)
    b.free()
    if name not in SHARP:
        bpy.context.scene.collection.objects.link(o)
        k = o.modifiers.new("b", "BEVEL")
        k.width, k.segments, k.limit_method, k.angle_limit, k.harden_normals = .45, 1, "ANGLE", np.radians(50), False
        k.use_clamp_overlap = True
        dg = bpy.context.evaluated_depsgraph_get()
        new = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        o.modifiers.clear()
        new.name = me.name
        o.data = me = new
        bpy.context.scene.collection.objects.unlink(o)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=np.radians(36))
    return o, m


def export(names):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", .01
    f = os.path.join(PROPS, "props_rooms.json")
    info = {e["name"]: e for e in json.load(open(f))} if os.path.exists(f) else {}
    mat = lambda s: bpy.data.materials.get("M_Env_Rooms") or bpy.data.materials.new("M_Env_Rooms")
    for n in names or KIT:
        o, m = mesh_of(n, mat)
        sc.collection.objects.link(o)
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=os.path.join(PROPS, f"SM_Env_{n}.fbx"), use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
                                 apply_scale_options="FBX_SCALE_NONE", axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", use_tspace=False,
                                 add_leaf_bones=False, bake_anim=False)
        v = np.array([tuple(q.co) for q in o.data.vertices]) * (1, -1, 1)       # (Blender's y is Unreal's y turned round)
        tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
        lo, hi = v.min(0), v.max(0)
        info[n] = dict(name=n, file=f"SM_Env_{n}.fbx", atlas="Rooms", size=[round(float(a), 1) for a in hi - lo], level="both", boxes=[], front="+Y", collision="none",
                       hide=[], variants=[], turn=0, real=True, pivot="on the floor, in the middle", note=" ".join(NOTE[n].split()), tris=tris,
                       bounds=[[round(float(a), 1) for a in lo], [round(float(a), 1) for a in hi]], block=BLOCK[n])
        print(n, tris, info[n]["size"])
        bpy.data.objects.remove(o)
    with open(f, "w", encoding="utf-8", newline="\n") as q:
        json.dump([info[k] for k in KIT if k in info], q, indent=1)


def look(names):
    import bpy, math
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine, s.cycles.device, s.cycles.samples, s.cycles.use_denoising, s.render.threads_mode = "CYCLES", "CPU", 24, True, "AUTO"
    s.view_settings.view_transform = "AgX"; s.view_settings.exposure = .3
    mt = bpy.data.materials.new("r"); mt.use_nodes = True
    t, b = mt.node_tree, mt.node_tree.nodes["Principled BSDF"]
    for k, sock, cs in (("BC", "Base Color", "sRGB"), ("ORM", None, "Non-Color"), ("N", None, "Non-Color"), ("E", "Emission Color", "sRGB")):
        i = t.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(os.path.join(PROPS, f"T_Env_Rooms_{k}.png")); i.image.colorspace_settings.name = cs
        if sock:
            t.links.new(i.outputs[0], b.inputs[sock])
        elif k == "ORM":
            q = t.nodes.new("ShaderNodeSeparateColor"); t.links.new(i.outputs[0], q.inputs[0]); t.links.new(q.outputs[1], b.inputs["Roughness"]); t.links.new(q.outputs[2], b.inputs["Metallic"])
        else:
            q = t.nodes.new("ShaderNodeNormalMap"); t.links.new(i.outputs[0], q.inputs[1]); t.links.new(q.outputs[0], b.inputs["Normal"])
    b.inputs["Emission Strength"].default_value = 4
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.5, .55, .62, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
    L = bpy.data.lights.new("s", "SUN"); L.energy = 2.6; L.angle = .05; o = bpy.data.objects.new("s", L); o.rotation_euler = (math.radians(48), 0, math.radians(28)); s.collection.objects.link(o)
    me = bpy.data.meshes.new("g"); me.from_pydata([(-4e3, -4e3, -.2), (4e3, -4e3, -.2), (4e3, 4e3, -.2), (-4e3, 4e3, -.2)], [], [(0, 1, 2, 3)]); g = bpy.data.materials.new("g"); g.use_nodes = True; g.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.2, .2, .21, 1); me.materials.append(g); s.collection.objects.link(bpy.data.objects.new("g", me))
    x, y, row, W = 0, 0, 0, 1500
    todo = [n for n in (names or KIT) if n not in ("RangeRail", "RangeBaffle")] if not names else names
    for n in todo:
        o, m = mesh_of(n, lambda q: mt)
        v = np.array(m.v); lo, hi = v.min(0), v.max(0)
        if x + hi[0] - lo[0] > W:
            x, y, row = 0, y + row + 70, 0
        o.location = (x - lo[0], y + hi[1] * 0 + (hi[1] - lo[1]) / 2, -lo[2] if lo[2] < -1 else 0)
        x += hi[0] - lo[0] + 55; row = max(row, hi[1] - lo[1])
        s.collection.objects.link(o)
    c = bpy.data.cameras.new("c"); c.clip_end = 1e5; c.lens = 32; o = bpy.data.objects.new("c", c); s.collection.objects.link(o); s.camera = o
    H = y + row
    a = float(os.environ.get("AWAY", "1"))
    o.location = (W * .5 if not names else x * .5, -700 * a, 760 * a); d = (bpy.data.objects["g"].location * 0); import mathutils
    d = mathutils.Vector((o.location.x, H * .42, 30)) - o.location; o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    s.render.resolution_x, s.render.resolution_y = 1500, 1000; s.render.image_settings.file_format = "JPEG"; s.render.filepath = "/tmp/rooms_kit.jpg"
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if "--look" in sys.argv:
        look([a for a in sys.argv[1:] if a[0] != "-"])
    else:
        export(sys.argv[1:])
