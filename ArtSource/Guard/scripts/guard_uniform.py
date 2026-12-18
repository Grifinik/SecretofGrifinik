# SCP guard uniform: light gray fatigues (shirt, sleeves, pants), black balaclava and gloves, made from a copy of the
# mannequin. It keeps the mannequin's own skin weights. The part inside the boots stays thin (the boots cover it).
exec(bpy.data.texts['guard_lib.py'].as_string(), globals())
remove("Guard_Uniform")
src = D.objects["Manny_Body"]
me = src.data.copy()
me.transform(src.matrix_world)
o = D.objects.new("Guard_Uniform", me)
coll(GEAR).objects.link(o)
for g in src.vertex_groups:
    o.vertex_groups.new(name=g.name)
me.materials.clear()
for m in ("M_Guard_Uniform", "M_Guard_Gear"):
    me.materials.append(mat(m))

CATS = [("hand", ("hand_", "thumb_", "index_", "middle_", "ring_", "pinky_")),
        ("arm", ("upperarm_", "lowerarm_")),
        ("foot", ("foot_", "ball_")),
        ("leg", ("thigh_", "calf_")),
        ("head", ("head", "neck_02")),
        ("neck", ("neck_01",))]


def cat_of(name):
    for c, pre in CATS:
        if name.startswith(pre):
            return c
    return "torso"


gcat = [cat_of(g.name) for g in src.vertex_groups]
NECK = bone_pos("neck_01")
COLLAR_Z = NECK.z + 2.0
ARM = {s: (bone_pos(f"upperarm_{s}"), bone_pos(f"lowerarm_{s}"), bone_pos(f"hand_{s}")) for s in "lr"}
LEG = {s: (bone_pos(f"thigh_{s}"), bone_pos(f"calf_{s}"), bone_pos(f"foot_{s}")) for s in "lr"}


def seg_t(p, a, b):
    ab = b - a
    return (p - a).dot(ab) / ab.length_squared


bm = bmesh.new()
bm.from_mesh(me)
dl = bm.verts.layers.deform.verify()
# clean cut lines for the glove cuffs and the balaclava collar (the mesh is triangulated, so a per-vertex split would
# leave a saw-tooth edge)
def cut(plane_co, plane_no, sel):
    faces = [f for f in bm.faces if sel(f.calc_center_median())]
    geom = faces + list({e for f in faces for e in f.edges}) + list({v for f in faces for v in f.verts})
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-4, plane_co=plane_co, plane_no=plane_no)


def wrist_plane(s):
    ua, el, ha = ARM[s]
    L = (ha - el).length
    return el + (ha - el) * (1.0 - 1.2 / L), (ha - el).normalized()


for s_ in "lr":
    pc, pn = wrist_plane(s_)
    cut(pc, pn, lambda c: abs((c - pc).dot(pn)) < 2.5 and ((c - pc) - pn * (c - pc).dot(pn)).length < 9.0)
cut(Vector((0.0, 0.0, COLLAR_Z)), Vector((0.0, 0.0, 1.0)), lambda c: abs(c.z - COLLAR_Z) < 2.5 and abs(c.x) < 11.0)
bm.verts.ensure_lookup_table()
bm.verts.index_update()
bm.normal_update()
region, disp = [], []
for v in bm.verts:
    acc = {}
    for gi, w in v[dl].items():
        if gi < len(gcat):
            acc[gcat[gi]] = acc.get(gcat[gi], 0.0) + w
    chain = max(acc.items(), key=lambda kv: kv[1])[0] if acc else "torso"
    p = v.co
    s = "l" if p.x > 0 else "r"
    if chain in ("head", "neck"):
        r = "bala" if p.z > COLLAR_Z - 1e-3 else "shirt"
    elif chain in ("arm", "hand"):
        ua, el, ha = ARM[s]
        pc, pn = wrist_plane(s)
        r = "glove" if (p - pc).dot(pn) > -1e-3 else "sleeve"
    elif chain in ("leg", "foot"):
        r = "boot" if p.z < BOOT_TOP - 1.0 else ("pants" if p.z < BELT_Z else "shirt")
    else:
        r = "bala" if (p.z > COLLAR_Z - 1e-3 and abs(p.x) < 9.0) else ("shirt" if p.z > BELT_Z else "pants")
    region.append(r)
    if r == "bala":
        d = 0.25
    elif r == "glove":
        d = 0.3
    elif r == "boot":
        d = 0.15
    elif r == "shirt":
        d = 0.8
    elif r == "sleeve":
        ua, el, ha = ARM[s]
        L1, L2 = (el - ua).length, (ha - el).length
        t = seg_t(p, ua, el)
        sa = (t * L1) / (L1 + L2) if t < 1.0 else (L1 + seg_t(p, el, ha) * L2) / (L1 + L2)
        sa = max(0.0, min(1.0, sa))
        d = 0.85 + 0.55 * math.sin(math.pi * sa)
    else:  # pants: baggy thighs, a bit tighter at the knee, bloused over the boot tops
        th, ca, fo = LEG[s]
        d = 1.35 + 0.45 * smoothstep(ca.z + 4.0, th.z - 6.0, p.z) * (1.0 - smoothstep(th.z - 2.0, th.z + 8.0, p.z))
        d += 0.75 * (1.0 - smoothstep(BOOT_TOP + 2.0, BOOT_TOP + 8.0, p.z))
    disp.append(d)

# smooth the offsets inside each zone: all the cloth is one zone, so steps stay only at the cuffs, collar and boot tops
ZONE = {"shirt": 0, "sleeve": 0, "pants": 0, "glove": 1, "bala": 2, "boot": 3}
zone = [ZONE[r] for r in region]
for _k in range(6):
    new = disp[:]
    for v in bm.verts:
        r = zone[v.index]
        nb = [e.other_vert(v).index for e in v.link_edges if zone[e.other_vert(v).index] == r]
        if nb:
            new[v.index] = 0.5 * disp[v.index] + 0.5 * sum(disp[i] for i in nb) / len(nb)
    disp = new

ORIG0 = {v.index: v.co.copy() for v in bm.verts}
# cloth hides the mannequin's sculpted panel lines: snap everything but the gloves onto the smoothed body copy,
# relax it a little, then push it out (a bit more, since the smoothed copy is slightly smaller)
# The mannequin is built from 45 separate panels; their open rims have sideways normals, so every snapped vertex is
# pushed along the smoothed body's normal instead (no spikes at the wrists, waist, neck and ankles).
sbvh = bvh_of(body_smooth())
snap = []
snorm = {}
for v in bm.verts:
    if region[v.index] != "glove":
        loc, nrm, _i, dist = sbvh.find_nearest(v.co)
        if loc is not None and dist < 3.0:
            v.co = loc
            snap.append(v)
            snorm[v.index] = nrm.normalized()
            disp[v.index] += 0.3
bmesh.ops.smooth_laplacian_vert(bm, verts=snap, lambda_factor=0.5, lambda_border=0.0, use_x=True, use_y=True, use_z=True,
                                preserve_volume=True)
bm.normal_update()

# soft cloth folds on sleeves and pants (subtle, so the low-poly body doesn't look lumpy)
for v in bm.verts:
    r = region[v.index]
    if r in ("sleeve", "pants"):
        p = v.co
        if r == "sleeve":
            ua, el, ha = ARM["l" if p.x > 0 else "r"]
            ax = (p - ua).dot((ha - ua).normalized())
        else:
            ax = p.z
        fold = 0.16 * math.sin(ax * 0.75 + 2.2 * mnoise.noise(p * 0.12)) + 0.12 * mnoise.noise(p * 0.3)
        disp[v.index] += fold
for v in bm.verts:
    if v.index in snorm:
        v.co += snorm[v.index] * disp[v.index]
    elif not v.is_boundary:
        v.co += v.normal * disp[v.index]
GEARR = {"bala", "glove", "boot"}
ORIG = ORIG0


def region_c_glove(f):
    # side of the wrist plane, judged on the face's original (pre-offset) centre
    c = sum((ORIG[v.index] for v in f.verts), Vector()) / len(f.verts)
    pc, pn = wrist_plane("l" if c.x > 0 else "r")
    return (c - pc).dot(pn) > 0.0


def face_above_collar(f):
    c = sum((ORIG[v.index] for v in f.verts), Vector()) / len(f.verts)
    return c.z > COLLAR_Z
for f in bm.faces:
    rs = [region[v.index] for v in f.verts]
    c = f.calc_center_median()
    if all(r in GEARR for r in rs):
        f.material_index = 1
    elif any(r in ("glove", "sleeve") for r in rs) and any(r == "glove" for r in rs):
        pc, pn = wrist_plane("l" if c.x > 0 else "r")
        f.material_index = 1 if region_c_glove(f) else 0
    elif any(r == "bala" for r in rs):
        f.material_index = 1 if face_above_collar(f) else 0
    else:
        g = sum(1 for r in rs if r in GEARR)
        f.material_index = 1 if g * 2 > len(rs) else 0
bm.to_mesh(me)
bm.free()
smooth(o, 60)
from collections import Counter
result = {"verts": len(me.vertices), "tris": sum(len(p.vertices) - 2 for p in me.polygons), "regions": dict(Counter(region)),
          "collar_z": round(COLLAR_Z, 1)}
