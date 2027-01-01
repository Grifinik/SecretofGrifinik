"""Simulates fire and black smoke (a burning car; a tall column of smoke) and paints them as picture books for Unreal:
python fire_sim.py car|column [size 0..1]   ->  ../Tiles/T_CityFire_BC.png or T_CitySmoke_BC.png (8 x 6 pictures that loop, colour times cover, and cover in the alpha).
Blender's own fire does not run in the bpy module of the cloud, so this is a small solver of its own (grid, x right, y away from you, z up)."""
import sys, time, os
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.fft import dctn, idctn
from PIL import Image
from where import TILES
kind = sys.argv[1]; K = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
COLS, ROWS, FADE = 8, 6, 12
N = COLS * ROWS
if kind == "car":       # 6 x 3.6 x 9 m
    nx, ny, nz = (int(v * K) for v in (72, 44, 108)); cell, dt, per, warm = 6.0 / nx, 1 / 45, 3, 190
    up_heat, up_smoke, cool, soot, thin, curl, wind = 17.0, 1.6, .9, 1.25, .34, 8.0, .4
else:                   # 16 x 12 x 36 m
    nx, ny, nz = (int(v * K) for v in (72, 54, 162)); cell, dt, per, warm = 16.0 / nx, 1 / 12, 2, 130
    up_heat, up_smoke, cool, soot, thin, curl, wind = 5.2, .9, .42, .6, .03, 9.0, .3
rng = np.random.default_rng(7 if kind == "car" else 9)
shape = (nx, ny, nz)
I = np.stack(np.meshgrid(*[np.arange(n, dtype=np.float32) for n in shape], indexing="ij"))
U = np.zeros((3, *shape), np.float32); T = np.zeros(shape, np.float32); S = np.zeros(shape, np.float32)
X, Y, Z = (I[0] + .5) * cell - nx * cell / 2, (I[1] + .5) * cell - ny * cell / 2, (I[2] + .5) * cell
lam = sum(np.cos(np.pi * np.arange(n) / n).reshape([-1 if i == a else 1 for i in range(3)]) * 2 - 2 for a, n in enumerate(shape)).astype(np.float32); lam[0, 0, 0] = 1
# where it burns: (middle, half size, strength)
SRC = [((1.15, 0, .45), (.62, .6, .22), 1.0), ((-.35, 0, .62), (.85, .55, .26), 1.25), ((-1.5, .1, .35), (.4, .5, .18), .7)] if kind == "car" else [((0, 0, .9), (1.7, 1.5, .8), 1.0)]
noise_seed = rng.uniform(0, 100, (len(SRC), 6))


def wobble(t, s):
    return sum(np.sin(t * f + p) for f, p in zip((1.3, 2.9, 4.7), s[:3])) / 3


def sample(f, p, order=1):
    return map_coordinates(f, p, order=order, mode="constant", cval=0.0, prefilter=False)


def advect_sharp(f, p):
    """there and back again (MacCormack): keeps the small curls"""
    a = sample(f, p); b = sample(a, 2 * I - p); c = a + .5 * (f - b)
    return np.clip(c, 0, np.minimum(a * 1.15 + .01, 2.5))


def step(t):
    global U, T, S
    for (at, s, k), ns in zip(SRC, noise_seed):
        w = wobble(t, ns)
        d = ((X - at[0] - .25 * s[0] * np.sin(t * 1.7 + ns[3])) / s[0]) ** 2 + ((Y - at[1]) / s[1]) ** 2 + ((Z - at[2]) / s[2]) ** 2
        lick = .5 + .5 * np.sin(X * 5.1 / s[0] + t * 5.3 + ns[4]) * np.sin(Y * 4.3 / s[1] - t * 4.1 + ns[5])
        m = np.clip(1.25 - d, 0, 1) * (.55 + .45 * lick) * k * (.8 + .35 * w)
        T = np.maximum(T, np.clip(m * 1.5, 0, 1.6)); S = np.maximum(S, m * (.25 if kind == "car" else .9))
    U[2] += dt * (up_heat * T + up_smoke * np.minimum(S, 1)); U[0] += dt * wind * np.clip(Z / 3, 0, 1)
    # curls: what the grid swallows is given back
    gu = [np.gradient(U[a], cell) for a in range(3)]
    W = np.stack([gu[2][1] - gu[1][2], gu[0][2] - gu[2][0], gu[1][0] - gu[0][1]]); L = np.sqrt((W ** 2).sum(0)) + 1e-5
    G = np.stack(np.gradient(L, cell)); G /= np.sqrt((G ** 2).sum(0)) + 1e-5
    U += (dt * curl * cell * np.cross(G, W, axis=0)).astype(np.float32)
    # no gaps, no pile-ups (pressure); the floor is closed
    U[2][:, :, 0] = np.maximum(U[2][:, :, 0], 0)
    div = np.gradient(U[0], axis=0) + np.gradient(U[1], axis=1) + np.gradient(U[2], axis=2)
    P = idctn(dctn(div, type=2, workers=2) / lam, type=2, workers=2)
    for a in range(3): U[a] -= np.gradient(P, axis=a)
    edge = np.clip(np.minimum(np.minimum(I[0], nx - 1 - I[0]), np.minimum(I[1], ny - 1 - I[1])) / 4, 0, 1)
    top = np.clip((nz - 1 - I[2]) / 6, .0, 1)
    U *= (.995 * (.35 + .65 * edge)).astype(np.float32)
    p = I - U * (dt / cell)
    U = np.stack([sample(U[a], p) for a in range(3)])
    T = advect_sharp(T, p); S = advect_sharp(S, p)
    S += dt * soot * T * (T > .05); S *= np.exp(-dt * thin * (1 + .5 * (1 - edge) * 8)).astype(np.float32) * (1 - (1 - top) * .12)
    T = np.maximum(T - dt * cool * (.35 + T * 1.5) * (1 if kind == "car" else .6), 0)


def picture():
    """looks along +y: colour times cover, and cover"""
    d = cell * (8.5 if kind == "car" else 1.5)
    s = gaussian_filter(S, .4); a = 1 - np.exp(-np.clip(s, 0, 3) * d)                    # how much one cell covers
    f = np.clip(T, 0, 1.6)
    # light from above and from the left (the sun), swallowed by the smoke in front of it
    dens = np.clip(s, 0, 3) * cell * (1.5 if kind == "car" else .6)
    lz = np.exp(-(np.cumsum(dens[:, :, ::-1], 2)[:, :, ::-1] - dens)); lx = np.exp(-(np.cumsum(dens, 0) - dens))
    light = (.022 + .05 * lz + .09 * lx) if kind == "car" else (.03 + .09 * lz + .14 * lx)
    glow = gaussian_filter(np.clip(f - .1, 0, 2), 3.0)
    col = np.stack([light * .95 + glow * .55, light * .93 + glow * .17, light * .92 + glow * .03])
    hot = np.clip((f - .10) / .9, 0, 1)
    e = np.stack([np.clip(hot * 2.6, 0, None) ** 1.0 * 1.25, hot ** 1.55 * 1.5, hot ** 3.2 * 1.1]) * cell * 9.0 if kind == "car" else np.stack([hot * 1.6, hot ** 2 * .7, hot ** 4 * .2]) * cell * .8
    out = np.zeros((3, nx, nz)); tr = np.ones((nx, nz))
    for j in range(ny):
        out += tr * (col[:, :, j] * a[:, j] + e[:, :, j]); tr *= 1 - a[:, j]
    fire = np.clip(out.max(0), 0, 1)
    alpha = 1 - tr
    alpha = np.maximum(alpha, np.clip(hot.max(1) * .9, 0, .9) * (1 if kind == "car" else 0))
    return np.concatenate([out, alpha[None]]).transpose(2, 1, 0)[::-1]                    # rows from above


t0 = time.time(); t = 0.0; shots = []
for i in range(warm): step(t); t += dt
print("warm", round(time.time() - t0), "s; heat", round(float(T.max()), 2), "smoke", round(float(S.max()), 2), flush=True)
for i in range(N + FADE):
    for _ in range(per): step(t); t += dt
    shots.append(picture().astype(np.float32))
    if i % 12 == 0: print(i, round(time.time() - t0), "s", flush=True)
loop = shots[FADE:FADE + N] if False else [s.copy() for s in shots[:N]]
for i in range(FADE):                                     # the last pictures melt into what was before the first
    k = (i + 1) / (FADE + 1); loop[i] = shots[i] * k + shots[N + i] * (1 - k)
CW, CH = (256, 340) if kind == "car" else (160, 340)
sheet = np.zeros((ROWS * CH, COLS * CW, 4), np.float32)
for i, f in enumerate(loop):
    g = f.copy(); h, w = g.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]; e = np.clip(np.minimum(xx, w - 1 - xx) / (w * .09), 0, 1) * np.clip(yy / (h * (.34 if kind == "car" else .22)), 0, 1) * np.clip((h - 1 - yy) / (h * .012), 0, 1); e = e * e * (3 - 2 * e)
    g *= e[..., None]                                     # nothing is cut off at the edge of the card
    g[..., :3] = np.where(g[..., :3] <= 1, g[..., :3], 1 - 0 * g[..., :3]); r, c = divmod(i, COLS)
    big = np.stack([np.asarray(Image.fromarray(g[..., k]).resize((CW, CH), Image.BICUBIC)) for k in range(4)], -1)
    sheet[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW] = np.clip(big, 0, 1)
rgb = np.where(sheet[..., :3] <= .0031308, sheet[..., :3] * 12.92, 1.055 * np.power(np.maximum(sheet[..., :3], 1e-8), 1 / 2.4) - .055)
im = Image.fromarray((np.concatenate([rgb, sheet[..., 3:]], -1) * 255 + .5).astype(np.uint8), "RGBA")
im = im.resize((2048, 2048), Image.LANCZOS)
name = "T_CityFire_BC.png" if kind == "car" else "T_CitySmoke_BC.png"
im.save(("/tmp/fire/small_" if K < 1 else TILES) + name)
bg = Image.new("RGB", (4 * 256, 340 if kind == "car" else 544), (128, 134, 140))
for q in range(4):
    r, c = divmod(q * 11, COLS); W, H = 2048 / COLS, 2048 / ROWS
    f = im.crop((int(c * W), int(r * H), int((c + 1) * W), int((r + 1) * H))).resize((256, 340 if kind == "car" else 544)); a = np.asarray(f).astype(float) / 255
    b = np.asarray(bg.crop((q * 256, 0, (q + 1) * 256, f.size[1]))).astype(float) / 255
    bg.paste(Image.fromarray((np.clip((a[..., :3] ** 2.2 + b ** 2.2 * (1 - a[..., 3:])), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)), (q * 256, 0))
bg.save(f"/tmp/fire/look_{kind}.png"); print("done", round(time.time() - t0), "s")
