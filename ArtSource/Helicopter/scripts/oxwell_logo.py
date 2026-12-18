
# Oxwell Corporation logo (Alex's sketch, cleaned up), rendered in Blender: flat shapes in a separate scene "Logo",
# orthographic Workbench render (1 BU = 1 px, canvas 1024 x 1024, y down = -Y). Pass 1 = white fill + inner marks
# (clipped to the emblem by a mask), pass 2 = outline + wordmark. Writes ArtSource/Logo/T_Oxwell_Logo(.png|_Dark.png).
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector
D = bpy.data
OUTDIR = os.path.join(os.path.dirname(os.path.dirname(D.filepath)), "Logo")
os.makedirs(OUTDIR, exist_ok=True)
RES = 1024
SX0, SY0, K, CX, CY = 497.0, 236.0, 2.75, 512.0, 380.0


def P(x, y):
    return (CX + (x - SX0) * K, CY + (y - SY0) * K)


def lin(c):
    return tuple(((v / 255.0) / 12.92) if v / 255.0 <= 0.04045 else (((v / 255.0) + 0.055) / 1.055) ** 2.4 for v in c)


BLACK, WHITE, DARK, RED, LIGHT = lin((14, 14, 16)), lin((236, 236, 232)), lin((62, 62, 66)), lin((214, 32, 38)), lin((228, 228, 224))
scn = D.scenes.get("Logo") or D.scenes.new("Logo")
for o in list(scn.collection.objects):
    D.objects.remove(o, do_unlink=True)
scn.render.engine = 'BLENDER_WORKBENCH'
scn.display.shading.light = 'FLAT'
scn.display.shading.color_type = 'OBJECT'
scn.display.render_aa = '32'
scn.view_settings.view_transform = 'Standard'
scn.render.film_transparent = True
scn.render.resolution_x = scn.render.resolution_y = RES
scn.render.resolution_percentage = 100
scn.render.image_settings.file_format = 'PNG'
scn.render.image_settings.color_mode = 'RGBA'
cam = D.objects.get("LogoCam")
if cam is None:
    cam = D.objects.new("LogoCam", D.cameras.new("LogoCam"))
scn.collection.objects.link(cam)
cam.data.type = 'ORTHO'
cam.data.ortho_scale = RES
cam.location = (RES / 2, -RES / 2, 100.0)
cam.rotation_euler = (0, 0, 0)
scn.camera = cam


def obj_from(bm, name, color, z):
    me = D.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = D.objects.new(name, me)
    scn.collection.objects.link(o)
    o.color = (*color, 1.0)
    o.location.z = z
    return o


def egg(t):
    a = math.radians(t)
    x, y = math.cos(a) * 151.0, math.sin(a) * 128.0
    if y > 0:
        x *= 1.0 - 0.10 * (y / 128.0) ** 2
    return (SX0 + x, SY0 + y)


def poly_fill(name, pts, color, z):
    bm = bmesh.new()
    vs = [bm.verts.new((x, -y, 0)) for x, y in pts]
    bm.faces.new(vs)
    return obj_from(bm, name, color, z)


def annulus(name, pts_out, pts_in, color, z):
    bm = bmesh.new()
    a = [bm.verts.new((x, -y, 0)) for x, y in pts_out]
    b = [bm.verts.new((x, -y, 0)) for x, y in pts_in]
    n = len(a)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    return obj_from(bm, name, color, z)


def ring(name, x, y, rx, ry, w, color, z):
    n = 96
    out = [P(x + math.cos(2 * math.pi * i / n) * (rx + w / 2), y + math.sin(2 * math.pi * i / n) * (ry + w / 2)) for i in range(n)]
    inn = [P(x + math.cos(2 * math.pi * i / n) * (rx - w / 2), y + math.sin(2 * math.pi * i / n) * (ry - w / 2)) for i in range(n)]
    return annulus(name, out, inn, color, z)


def stroke(name, pts, w, color, z):
    q = [Vector(P(*p)) for p in pts]
    hw = w * K / 2.0
    L, R = [], []
    for i, p in enumerate(q):
        ds = []
        if i > 0:
            ds.append((p - q[i - 1]).normalized())
        if i < len(q) - 1:
            ds.append((q[i + 1] - p).normalized())
        t = sum(ds, Vector((0, 0))).normalized()
        n = Vector((-t.y, t.x))
        s = 1.0
        if len(ds) == 2:
            s = 1.0 / max(0.3, n.dot(Vector((-ds[0].y, ds[0].x))))
        L.append(p + n * hw * s)
        R.append(p - n * hw * s)
    bm = bmesh.new()
    lv = [bm.verts.new((v.x, -v.y, 0)) for v in L]
    rv = [bm.verts.new((v.x, -v.y, 0)) for v in R]
    for i in range(len(q) - 1):
        bm.faces.new((lv[i], lv[i + 1], rv[i + 1], rv[i]))
    return obj_from(bm, name, color, z)


def block(name, x, y, s, ang, color, z):
    c, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return poly_fill(name, [P(x + u * c - v * s_, y + u * s_ + v * c) for u, v in ((-s, -s), (s, -s), (s, s), (-s, s))], color, z)


def render(path):
    bpy.ops.render.render(write_still=False, scene=scn.name)
    D.images["Render Result"].save_render(filepath=path, scene=scn)
    im = D.images.load(path, check_existing=False)
    a = np.empty(RES * RES * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    D.images.remove(im)
    return a.reshape(RES, RES, 4)      # rows bottom-up


# ---- pass 1: fill + inner marks
fill = poly_fill("L_Fill", [P(*egg(t)) for t in range(360)], WHITE, 0.0)
inner = []
for i, seg in enumerate(([(340, 229), (435, 208), (405, 139)], [(578, 128), (549, 206)], [(554, 208), (652, 275)],
                         [(502, 245), (502, 370)])):
    inner.append(stroke(f"L_Red{i}", seg, 4.2, RED, 1.0))
for i, (x, y, rx, ry) in enumerate(((393, 188, 15, 16), (466, 190, 19, 33), (536, 190, 12, 30), (610, 196, 16, 17))):
    inner.append(ring(f"L_Ring{i}", x, y, rx, ry, 3.2, BLACK, 2.0))
inner.append(poly_fill("L_Bar", [P(486, 100), P(513, 100), P(513, 236), P(486, 236)], DARK, 3.0))
inner.append(stroke("L_Band", [(392, 303), (428, 268), (455, 247), (480, 233), (505, 229), (530, 234), (556, 252),
                               (582, 276), (604, 300), (630, 340)], 25.0, DARK, 3.0))
inner.append(block("L_Block0", 410, 285, 12, -42, BLACK, 4.0))
inner.append(block("L_Block1", 505, 231, 11, 0, BLACK, 4.0))
p1 = render(os.path.join(OUTDIR, "_pass1.png"))
# egg mask (pixel centres; image rows are bottom-up)
ys, xs = np.mgrid[0:RES, 0:RES].astype(np.float32)
Yc = (RES - 1 - ys) + 0.5
Xc = xs + 0.5
sx = SX0 + (Xc - CX) / K
sy = SY0 + (Yc - CY) / K
dx, dy = sx - SX0, sy - SY0
rxe = np.where(dy > 0, 151.0 * (1.0 - 0.10 * (dy / 128.0) ** 2), 151.0)
rr = np.sqrt((dx / rxe) ** 2 + (dy / 128.0) ** 2)
mask = np.clip((1.0 - rr) * 128.0 * K + 0.5, 0.0, 1.0)     # ~1 px soft edge
p1[..., 3] *= mask
for o in [fill] + inner:
    D.objects.remove(o, do_unlink=True)
# ---- pass 2: outline + wordmark (black or light text)
annulus("L_Outline", [P(*egg(t)) for t in range(360)], [P(*egg(t)) for t in range(360)], BLACK, 0.0)
D.objects.remove(D.objects["L_Outline"], do_unlink=True)
out_pts, in_pts = [], []
for t in range(360):
    x, y = egg(t)
    nx, ny = x - SX0, y - SY0
    l = math.hypot(nx, ny)
    out_pts.append(P(x + nx / l * 2.75, y + ny / l * 2.75))
    in_pts.append(P(x - nx / l * 2.75, y - ny / l * 2.75))
annulus("L_Outline", out_pts, in_pts, BLACK, 5.0)
font = None
for f in (r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf"):
    if os.path.exists(f):
        font = D.fonts.load(f, check_existing=True)
        break
fontr = None
for f in (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf"):
    if os.path.exists(f):
        fontr = D.fonts.load(f, check_existing=True)
        break


def text(name, body, size, y_base, color, spacing, fnt):
    cu = D.curves.new(name, 'FONT')
    cu.body = body
    if fnt:
        cu.font = fnt
    cu.size = size
    cu.align_x = 'CENTER'
    cu.space_character = spacing
    o = D.objects.new(name, cu)
    scn.collection.objects.link(o)
    o.location = (RES / 2, -y_base, 6.0)
    o.color = (*color, 1.0)
    return o


t_red = text("L_Corp", "CORPORATION", 50.0, 958.0, RED, 1.35, fontr)
results = {}
for nm, col in (("T_Oxwell_Logo.png", BLACK), ("T_Oxwell_Logo_Dark.png", LIGHT)):
    t_ox = text("L_Ox", "OXWELL", 128.0, 880.0, col, 1.08, font)
    p2 = render(os.path.join(OUTDIR, "_pass2.png"))
    D.objects.remove(t_ox, do_unlink=True)
    a2 = p2[..., 3:4]
    rgb = p2[..., :3] * a2 + p1[..., :3] * p1[..., 3:4] * (1.0 - a2)
    alpha = a2 + p1[..., 3:4] * (1.0 - a2)
    rgb = np.where(alpha > 1e-4, rgb / np.maximum(alpha, 1e-4), 0.0)
    final = np.concatenate([rgb, alpha], axis=2).astype(np.float32)
    im = D.images.get(nm) or D.images.new(nm, RES, RES, alpha=True)
    im.scale(RES, RES)
    im.pixels.foreach_set(final.ravel())
    im.filepath_raw = os.path.join(OUTDIR, nm)
    im.file_format = 'PNG'
    im.alpha_mode = 'STRAIGHT'
    im.save()
    results[nm] = float(alpha.mean())
for f in ("_pass1.png", "_pass2.png"):
    try:
        os.remove(os.path.join(OUTDIR, f))
    except Exception:
        pass
result = {"out": OUTDIR, "alpha_mean": results, "font": font.name if font else None}
