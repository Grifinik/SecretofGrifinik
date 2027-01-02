"""The sheet of the atlas "Rooms": long strips (they go round for ever to the right) and single pictures, 1024 x 1024 cm on
2048 pixels. Writes ../../Props/T_Env_Rooms_BC/_N/_ORM/_E.png and rooms.json (where each piece of it is).
    /opt/bpyenv/bin/python sheet.py"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "ArtSource", "City", "Tools"))
from texlib import *  # noqa: E402,F403  (noise, mix, C, sm, srgb ...)
from PIL import ImageDraw, ImageFont  # noqa: E402
HERE = os.path.dirname(os.path.abspath(__file__))       # (texlib has a HERE of its own, and "import *" brings it along)

PROPS = os.path.join(ROOT, "ArtSource", "Env", "Props")
S, PX, W = 2048, 2, (1024, 1024)
BC, H_ = np.zeros((S, S, 3), np.float32) + .05, np.zeros((S, S), np.float32)
RO, ME, EM = np.full((S, S), .8, np.float32), np.zeros((S, S), np.float32), np.zeros((S, S, 3), np.float32)
R = {}
fine, mid, big = noise(1.5, 901, .4, W, n=S), noise(18, 902, 1, W, n=S), noise(80, 903, 1.2, W, n=S)
grain, scr = noise(30, 904, .8, W, an=(.05, 3), n=S), noise(20, 905, .7, W, an=(.25, 4), n=S)
FONTS = "/usr/share/fonts/truetype/"
font = lambda px, b=True: ImageFont.truetype(FONTS + ("liberation/LiberationSans-Bold.ttf" if b else "liberation/LiberationSans-Regular.ttf"), px)


def sw(name, x, y, w, h):
    R[name] = [x, y, w, h]
    v, u = np.mgrid[0:h * PX, 0:w * PX].astype(np.float32) / PX + .5 / PX
    return (slice(y * PX, (y + h) * PX), slice(x * PX, (x + w) * PX)), u, v, w, h


def put(s, bc, h=0., ro=.7, me=0., em=None):
    BC[s], H_[s], RO[s], ME[s] = bc, h, ro, me
    if em is not None:
        EM[s] = em


Y = 0


def strip(name, h):
    global Y
    q = sw(name, 0, Y, 1024, h)
    Y += h
    return q


def paint(name, h, rgb, ro=.5, worn=.12, under=(120, 120, 118)):
    """painted steel: scratches down to the metal, a little dirt"""
    s, u, v, w, hh = strip(name, h)
    sc = sm(1 - worn, 1 - worn * .6, .6 * scr[s] + .4 * fine[s])
    bc = C(*rgb) * (.82 + .2 * mid[s][..., None] + .1 * fine[s][..., None])
    bc = mix(bc, C(*under) * .9, sc * .8)
    put(s, mix(bc, C(40, 36, 30), sm(.62, 1, big[s]) * .25), .05 * fine[s] - .12 * sc, mix(ro, .38, sc) + .12 * (mid[s] - .5), sc * .8)


def plain(name, h, rgb, ro, me=0., n=.05, var=.12):
    s, *_ = strip(name, h)
    put(s, C(*rgb) * (1 - var / 2 + var * mid[s][..., None] + .07 * fine[s][..., None]), n * fine[s], ro + .1 * (mid[s] - .5), me)


def wood(name, h, a, b, ro=.55):
    s, u, v, w, hh = strip(name, h)
    put(s, mix(C(*a), C(*b), grain[s]) * (.86 + .2 * fine[s][..., None]), .08 * grain[s], ro + .15 * (grain[s] - .5))


def cloth(name, h, rgb):
    s, u, v, w, hh = strip(name, h)
    wv = .5 + .25 * np.sin(u * 9.0) * np.sin(v * 9.0) + .25 * fine[s]
    put(s, C(*rgb) * (.66 + .34 * wv[..., None] + .22 * (mid[s][..., None] - .5)), .18 * wv + .5 * mid[s], .93)


paint("Steel", 20, (126, 130, 132)); paint("SteelDark", 20, (54, 57, 61)); paint("Olive", 24, (84, 90, 64), .6)
paint("Blue", 20, (42, 68, 104)); paint("Yellow", 24, (204, 156, 34), .5, .16); paint("Red", 20, (158, 36, 30), .42)
paint("Green", 20, (58, 96, 72), .5)
s, u, v, w, h = strip("Hazard", 16)
k = np.mod(u + v, 16) < 8
put(s, mix(C(212, 164, 30), C(26, 26, 26), k) * (.8 + .25 * mid[s][..., None]), .03 * fine[s], .6)
plain("Chrome", 12, (176, 178, 180), .32, 1., .03); plain("Brass", 12, (206, 158, 74), .30, 1., .02)
plain("Rubber", 24, (31, 31, 32), .85, 0, .15); plain("White", 20, (212, 212, 206), .35); plain("Laminate", 44, (200, 198, 190), .38, var=.07)
plain("PlasticBlue", 20, (46, 82, 128), .42); plain("Dark", 16, (17, 18, 20), .5)
wood("Ply", 44, (164, 130, 88), (204, 174, 130)); wood("WoodDark", 30, (62, 42, 29), (108, 76, 50), .45)
cloth("FabricGrey", 50, (106, 108, 112)); cloth("FabricBlue", 40, (50, 64, 92)); cloth("FabricOlive", 40, (92, 94, 70))
s, u, v, w, h = strip("Card", 44)
fl = .5 + .5 * np.sin(u * 7)
put(s, C(168, 132, 90) * (.84 + .16 * mid[s][..., None] + .07 * fl[..., None]), .04 * fl, .88)
s, u, v, w, h = strip("Foam", 60)
pu, pv = np.abs(np.mod(u, 6) / 3 - 1), np.abs(np.mod(v, 6) / 3 - 1)
py = 1 - np.maximum(pu, pv)
put(s, C(58, 61, 66) * (.35 + .8 * py[..., None]) * (.85 + .2 * fine[s][..., None]), 3.2 * py, .95)
s, u, v, w, h = strip("Rope", 10)
t = .5 + .5 * np.sin((u + v * .8) * 2.6)
put(s, C(172, 152, 112) * (.5 + .55 * t[..., None]), .5 * t, .9)
print("strips end at", Y)
TOP = Y + 2


def draw(name, x, y, w, h, f, ro=.7, me=0., n=.04, wear=.18, glow=0.):
    """a picture drawn with PIL at three times the size"""
    s, u, v, w, h = sw(name, x, TOP + y, w, h)
    im = Image.new("RGB", (w * PX * 3, h * PX * 3))
    d = ImageDraw.Draw(im)
    f(d, w * PX * 3, h * PX * 3)
    a = np.asarray(im.resize((w * PX, h * PX), Image.LANCZOS), np.float32) / 255
    a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4).astype(np.float32)
    bc = a * (1 - wear / 2 + wear * mid[s][..., None] + .05 * fine[s][..., None])
    put(s, bc, n * fine[s], ro, me, a * glow if glow else None)
    return s, u, v, w, h


def mid_text(d, x, y, t, f, c):
    b = d.textbbox((0, 0), t, font=f)
    d.text((x - (b[2] + b[0]) / 2, y - (b[3] + b[1]) / 2), t, font=f, fill=c)


PAPER, INK = (214, 206, 186), (30, 30, 32)
rng = np.random.default_rng(7)


def holes(d, w, h, n, cx, cy, sp):
    for _ in range(n):
        x, y = w * cx + rng.normal(0, sp) * w, h * cy + rng.normal(0, sp) * h
        r = w * .011
        d.ellipse((x - 1.7 * r, y - 1.7 * r, x + 1.7 * r, y + 1.7 * r), fill=(150, 142, 124))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(12, 11, 10))


def silhouette(d, w, h):
    d.rectangle((0, 0, w, h), fill=PAPER)
    d.ellipse((w * .37, h * .07, w * .63, h * .30), fill=INK)
    d.polygon([(w * .42, h * .27), (w * .58, h * .27), (w * .61, h * .34), (w * .86, h * .42), (w * .92, h * .95), (w * .08, h * .95), (w * .14, h * .42), (w * .39, h * .34)], fill=INK)
    for k, c in ((.27, (190, 184, 166)), (.18, (190, 184, 166)), (.09, (190, 184, 166))):
        d.ellipse((w * .5 - k * w, h * .58 - k * w, w * .5 + k * w, h * .58 + k * w), outline=c, width=int(w * .012))
    mid_text(d, w * .5, h * .58, "X", font(int(w * .07)), (190, 184, 166))
    mid_text(d, w * .5, h * .975, "B-27  OXWELL RANGE", font(int(w * .04)), INK)
    holes(d, w, h, 13, .5, .56, .09)
    holes(d, w, h, 4, .5, .19, .04)


def rings(d, w, h):
    d.rectangle((0, 0, w, h), fill=PAPER)
    for i in range(9, 0, -1):
        k = i * .052
        d.ellipse((w * .5 - k * w, h * .5 - k * w, w * .5 + k * w, h * .5 + k * w), fill=INK if i < 5 else PAPER, outline=INK if i > 4 else PAPER, width=int(w * .007))
    mid_text(d, w * .5, h * .06, "25 m", font(int(w * .07)), INK)
    holes(d, w, h, 16, .47, .52, .075)


def box_label(a, b, c, band):
    def f(d, w, h):
        d.rectangle((0, 0, w, h), fill=(170, 134, 92))
        d.rectangle((w * .06, h * .1, w * .94, h * .9), fill=(222, 216, 200))
        d.rectangle((w * .06, h * .1, w * .94, h * .34), fill=band)
        mid_text(d, w * .5, h * .22, a, font(int(h * .19)), (236, 232, 220))
        mid_text(d, w * .5, h * .52, b, font(int(h * .2)), INK)
        mid_text(d, w * .5, h * .75, c, font(int(h * .12), False), INK)
    return f


def rug(a, b, c):
    def f(d, w, h):
        d.rectangle((0, 0, w, h), fill=a)
        for k, col in ((.05, b), (.075, a), (.10, c), (.12, a)):
            d.rectangle((h * k, h * k, w - h * k, h - h * k), outline=col, width=int(h * .018))
        for i in range(5):
            x = w * (.2 + .15 * i)
            r = h * (.16 if i % 2 else .22)
            d.polygon([(x, h * .5 - r), (x + r * .8, h * .5), (x, h * .5 + r), (x - r * .8, h * .5)], outline=c, fill=b if i % 2 else a, width=int(h * .016))
    return f


def pong(d, w, h):
    d.rectangle((0, 0, w, h), fill=(26, 74, 92))
    t = int(h * .014)
    d.rectangle((0, 0, w - 1, h - 1), outline=(226, 226, 220), width=t)
    d.line([(0, h / 2), (w, h / 2)], fill=(226, 226, 220), width=max(2, t // 2))


def net(d, w, h):
    d.rectangle((0, 0, w, h), fill=(28, 29, 30))
    n = 40
    for i in range(n * 3):
        d.line([(w * i / (n * 3), 0), (w * i / (n * 3), h)], fill=(74, 76, 78), width=2)
    for i in range(7):
        d.line([(0, h * i / 7), (w, h * i / 7)], fill=(74, 76, 78), width=2)
    d.rectangle((0, 0, w, h * .12), fill=(222, 222, 216))


def wet(d, w, h):
    d.rectangle((0, 0, w, h), fill=(222, 176, 28))
    d.polygon([(w * .5, h * .16), (w * .86, h * .5), (w * .14, h * .5)], outline=INK, width=int(w * .03))
    mid_text(d, w * .5, h * .39, "!", font(int(w * .24)), INK)
    mid_text(d, w * .5, h * .62, "CAUTION", font(int(w * .15)), INK)
    mid_text(d, w * .5, h * .74, "WET FLOOR", font(int(w * .125)), INK)


def leaf(d, w, h):
    d.rectangle((0, 0, w, h), fill=(40, 70, 36))
    d.line([(w / 2, 0), (w / 2, h)], fill=(104, 138, 76), width=int(w * .06))
    for i in range(14):
        y = h * i / 14
        for q in (-1, 1):
            d.line([(w / 2, y + h * .06), (w / 2 + q * w * .5, y - h * .03)], fill=(70, 104, 54), width=int(w * .02))


def reel_end(d, w, h):
    d.rectangle((0, 0, w, h), fill=(178, 146, 102))
    for i in range(9):
        d.line([(0, h * i / 9), (w, h * i / 9)], fill=(104, 78, 50), width=int(h * .012))
    d.ellipse((w * .42, h * .42, w * .58, h * .58), fill=(34, 30, 26))
    for a in range(6):
        x, y = w * (.5 + .3 * np.cos(a * np.pi / 3)), h * (.5 + .3 * np.sin(a * np.pi / 3))
        d.ellipse((x - w * .018, y - w * .018, x + w * .018, y + w * .018), fill=(90, 88, 84))
    mid_text(d, w * .5, h * .2, "OXWELL CABLE", font(int(w * .07)), (70, 44, 26))


def camo(d, w, h):
    d.rectangle((0, 0, w, h), fill=(70, 74, 50))
    for i in range(520):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(w * .012, w * .05)
        c = [(50, 54, 36), (92, 90, 62), (40, 42, 32), (104, 96, 72), (64, 72, 46)][rng.integers(5)]
        p = [(x + r * np.cos(a) * rng.uniform(.5, 1.3), y + r * np.sin(a) * rng.uniform(.5, 1.3)) for a in np.linspace(0, 6.28, 7)[:-1]]
        d.polygon(p, fill=c)


def mags(d, w, h):
    cols = [((150, 40, 34), "TIDE"), ((34, 70, 108), "FIELD"), ((210, 200, 176), "CHESS"), ((40, 44, 46), "MOTOR")]
    for i, (c, t) in enumerate(cols):
        x0, x1 = w * i / 4, w * (i + 1) / 4
        d.rectangle((x0, 0, x1, h), fill=c)
        ink = INK if sum(c) > 400 else (232, 226, 210)
        mid_text(d, (x0 + x1) / 2, h * .14, t, font(int(h * .17)), ink)
        d.rectangle((x0 + w * .03, h * .3, x1 - w * .03, h * .82), fill=tuple(int(v * .6 + 50) for v in c))
        d.ellipse((x0 + w * .07, h * .36, x1 - w * .07, h * .7), fill=tuple(int(v * .4 + 90) for v in c))


def crate(d, w, h):
    d.rectangle((0, 0, w, h), fill=(80, 86, 60))
    d.rectangle((0, 0, w - 1, h - 1), outline=(52, 56, 40), width=int(h * .05))
    mid_text(d, w * .5, h * .34, "OXWELL", font(int(h * .2)), (196, 190, 160))
    mid_text(d, w * .5, h * .6, "7.62  1000 RDS", font(int(h * .13)), (196, 190, 160))
    d.rectangle((w * .1, h * .74, w * .9, h * .8), fill=(178, 132, 30))


def panel(d, w, h):
    d.rectangle((0, 0, w, h), fill=(92, 98, 98))
    for i in range(3):
        for j in range(2):
            x, y, r = w * (.2 + .3 * i), h * (.2 + .28 * j), w * .1
            d.ellipse((x - r, y - r, x + r, y + r), fill=(222, 220, 208), outline=(28, 28, 28), width=int(w * .014))
            a = rng.uniform(-2.3, -.8)
            d.line([(x, y), (x + r * .8 * np.cos(a), y + r * .8 * np.sin(a))], fill=(160, 30, 26), width=int(w * .012))
    for i in range(6):
        c = [(160, 40, 34), (52, 110, 62), (196, 150, 40)][i % 3]
        d.ellipse((w * (.1 + .14 * i), h * .72, w * (.18 + .14 * i), h * .72 + w * .08), fill=c)
    d.rectangle((w * .08, h * .87, w * .92, h * .94), fill=(40, 42, 44))


def grate(d, w, h):
    d.rectangle((0, 0, w, h), fill=(9, 9, 10))
    n = 32
    for i in range(n + 1):
        d.line([(w * i / n, 0), (w * i / n, h)], fill=(122, 124, 124), width=int(w * .006))
    for i in range(9):
        d.line([(0, h * i / 8), (w, h * i / 8)], fill=(96, 98, 98), width=int(w * .008))
    d.rectangle((0, 0, w - 1, h - 1), outline=(150, 132, 40), width=int(w * .025))


def hot(d, w, h):
    d.rectangle((0, 0, w, h), fill=(40, 8, 6))
    mid_text(d, w * .5, h * .5, "RANGE IN USE", font(int(h * .5)), (255, 64, 40))


def chess(d, w, h):
    for i in range(8):
        for j in range(8):
            d.rectangle((w * i / 8, h * j / 8, w * (i + 1) / 8, h * (j + 1) / 8), fill=(206, 180, 136) if (i + j) % 2 else (70, 46, 32))


def cable(d, w, h):
    n = 14
    for i in range(n):
        y = h * i / n
        d.rectangle((0, y, w, y + h / n), fill=(30, 31, 33))
        d.line([(0, y + h / n * .35), (w, y + h / n * .35)], fill=(70, 72, 76), width=int(h / n * .2))


def gas(d, w, h):
    d.rectangle((0, 0, w, h), fill=(70, 82, 92))
    d.rectangle((0, h * .2, w, h * .62), fill=(214, 212, 204))
    mid_text(d, w * .5, h * .34, "ARGON", font(int(h * .17)), INK)
    d.polygon([(w * .5 - h * .09, h * .51), (w * .5, h * .42), (w * .5 + h * .09, h * .51), (w * .5, h * .6)], fill=(52, 120, 64))


draw("Target", 0, 0, 96, 144, silhouette, .9); draw("TargetB", 98, 0, 96, 144, rings, .9)
draw("RugA", 196, 0, 192, 128, rug((96, 38, 34), (44, 34, 44), (196, 168, 116)), .96, n=.5)
draw("RugB", 390, 0, 192, 128, rug((48, 60, 74), (82, 92, 98), (176, 168, 150)), .96, n=.5)
draw("Pong", 584, 0, 180, 100, pong, .3, wear=.1); draw("Net", 584, 102, 180, 20, net, .9); draw("Wet", 766, 0, 62, 122, wet, .4)
draw("Leaf", 830, 0, 32, 122, leaf, .5, n=.1); draw("ReelEnd", 864, 0, 128, 128, reel_end, .85, n=.15)
draw("AmmoA", 0, 146, 64, 40, box_label("OXWELL", "9 x 19 mm", "50 cartridges", (150, 40, 32)), .8)
draw("AmmoB", 66, 146, 64, 40, box_label("OXWELL", "7.62 x 39", "20 cartridges", (40, 66, 96)), .8)
draw("AmmoC", 132, 146, 62, 40, box_label("RANGE", "TARGETS", "100 pcs", (60, 88, 62)), .8)
draw("Camo", 196, 130, 150, 130, camo, .95, n=1.2); draw("Mags", 348, 130, 112, 40, mags, .35)
draw("Crate", 462, 130, 120, 90, crate, .7); draw("Panel", 584, 124, 96, 96, panel, .5); draw("Grate", 682, 124, 128, 128, grate, .5, .5)
draw("Hot", 812, 130, 120, 28, hot, .3, glow=1.6); draw("Chess", 812, 160, 60, 60, chess, .4); draw("Cable", 874, 160, 96, 96, cable, .55, n=.3)
draw("Gas", 348, 172, 112, 60, gas, .45)
assert TOP + 262 <= 1024, TOP
if __name__ == "__main__":
    k = PX
    dx, dy = (np.roll(H_, -1, 1) - np.roll(H_, 1, 1)) * .5 * k, (np.roll(H_, -1, 0) - np.roll(H_, 1, 0)) * .5 * k
    n = np.stack([-dx, dy, np.ones_like(H_)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    AO = np.clip(1 + .4 * np.minimum(H_ - blur(H_, 8), 0), .4, 1)
    out = lambda a, n_: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(PROPS, f"T_Env_Rooms_{n_}.png"))
    out(srgb(BC), "BC"); out(n * .5 + .5, "N"); out(np.stack([AO, RO, ME], -1), "ORM"); out(srgb(EM), "E")
    with open(os.path.join(HERE, "rooms.json"), "w", newline="\n") as f:
        json.dump(R, f)
    print(len(R), "pieces on the sheet, used down to", TOP + 262)
