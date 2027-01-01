"""Paints the tall columns of black smoke behind the houses: python smoke_column.py  ->  ../Tiles/T_CitySmoke_BC.png
(8 x 6 pictures that loop, colour times cover, and cover in the alpha; fire_sim.py makes the burning cars.) Not simulated: a plume that widens, made of puffs
that grow while they rise (distances to scattered points, three sizes), lit from above and from the left. It repeats exactly, because the puffs do."""
import sys, time
from multiprocessing import Pool
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.spatial import cKDTree
from PIL import Image
from where import TILES
COLS, ROWS, N, CW, CH = 8, 6, 48, 256, 342
D, G = 6.0, 120                                                      # the puffs repeat every 6 units
nx, ny, nz = 144, 72, 324; W, H = 16.0, 36.0


def puffs(n, seed):
    r = np.random.default_rng(seed); p = r.uniform(0, D, (n, 3)); g = (np.arange(G) + .5) * D / G
    q = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3); d = cKDTree(p, boxsize=D).query(q, workers=-1)[0].reshape(G, G, G)
    return (1 - d / (D / n ** (1 / 3) * .95)).astype(np.float32)        # 1 in the middle of a puff, 0 between them


def frame(i):
    t = i / N; x = (np.arange(nx) + .5) / nx * W - W / 2; y = (np.arange(ny) + .5) / ny * W - W / 2; z = (np.arange(nz) + .5) / nz * H
    X, Y, Z = np.meshgrid(x, y, z, indexing="ij"); X = X + 1.6 - 3.4 * (Z / H) ** 1.4 - .35 * np.sin(Z * .33 - 2 * np.pi * t); k = .118; R = 1.25 + k * Z
    a, b, c = X / R, Y / R, np.log(1 + k * Z / 1.25) / k
    def look(v, s, up, turn=0.0):
        co, si = np.cos(turn), np.sin(turn); return map_coordinates(v, [((a * co - b * si) * s % D) * G / D, ((a * si + b * co) * s % D) * G / D, ((c * s - up * D * t) % D) * G / D], order=1, mode="grid-wrap")
    big = look(P[0], 1, 1); mid = look(P[1], 1, 1, .7); small = look(P[2], 2, 2, .3)
    r = np.sqrt(a * a + b * b); d = 1.16 - r + .95 * (big - .42) + .42 * (mid - .4) + .2 * (small - .4)
    d = np.clip(d * 3.4, 0, 1) * (1 - .55 * Z / H) * np.clip((H * (.9 + .1 * big) - Z) / (H * .3), 0, 1) ** 1.3; cell = W / nx
    s = gaussian_filter(d, .5); al = 1 - np.exp(-s * W / ny * 1.25); dens = s * cell * .85
    lz = np.exp(-.8 * (np.cumsum(dens[:, :, ::-1], 2)[:, :, ::-1] - dens)); lx = np.exp(-(np.cumsum(dens, 0) - dens)); soft = np.exp(-gaussian_filter(s, 5) * 2.2)
    old = (Z / H)[:, :1]; light = (.012 + .016 * old) + (.05 + .045 * old) * lz + (.085 + .07 * old) * lx + .05 * soft
    out, tr = np.zeros((nx, nz)), np.ones((nx, nz))
    for j in range(ny): out += tr * light[:, j] * al[:, j]; tr *= 1 - al[:, j]
    f = np.stack([out, out * .985, out * .98, 1 - tr], 0).transpose(2, 1, 0)[::-1]; hh, ww = f.shape[:2]; yy, xx = np.mgrid[0:hh, 0:ww]
    e = np.clip(np.minimum(xx, ww - 1 - xx) / (ww * .07), 0, 1) * np.clip(yy / (hh * .12), 0, 1) * np.clip((hh - 1 - yy) / (hh * .012), 0, 1); f = f * (e * e * (3 - 2 * e))[..., None]
    return np.stack([np.asarray(Image.fromarray(f[..., q].astype(np.float32)).resize((CW, CH), Image.BICUBIC)) for q in range(4)], -1)


if __name__ == "__main__":
    t0 = time.time(); P = [puffs(260, 1), puffs(1900, 2), puffs(1900, 3)]; want = range(N) if len(sys.argv) < 2 else range(0, N, 12)
    with Pool(4) as pool: shots = pool.map(frame, want, chunksize=1)
    print(len(shots), "pictures", round(time.time() - t0), "s")
    bg = np.full((544, 1024, 3), (128, 134, 140), float) / 255
    for q in range(4):
        f = np.clip(shots[q * len(shots) // 4], 0, 1); f = np.stack([np.asarray(Image.fromarray(f[..., k]).resize((256, 544))) for k in range(4)], -1); b = bg[:, q * 256:(q + 1) * 256]
        b[:] = np.clip(f[..., :3] + b ** 2.2 * (1 - f[..., 3:]), 0, 1) ** (1 / 2.2)
    Image.fromarray((bg * 255).astype(np.uint8)).save("/tmp/fire/look_column.png")
    if len(shots) == N:
        sheet = np.zeros((ROWS * CH, COLS * CW, 4), np.float32)
        for i, f in enumerate(shots): r, c = divmod(i, COLS); sheet[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW] = np.clip(f, 0, 1)
        rgb = np.where(sheet[..., :3] <= .0031308, sheet[..., :3] * 12.92, 1.055 * np.power(np.maximum(sheet[..., :3], 1e-8), 1 / 2.4) - .055)
        Image.fromarray((np.concatenate([rgb, sheet[..., 3:]], -1) * 255 + .5).astype(np.uint8), "RGBA").resize((2048, 2048), Image.LANCZOS).save(TILES + "T_CitySmoke_BC.png")
