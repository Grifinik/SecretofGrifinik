# Player scientist: base body from a copy of the mannequin (keeps its skin weights): tucked shirt, straight trousers,
# socks (inside the shoes), bare head and hands. The coat, shoes, hair, tie and badge are separate parts.
exec(bpy.data.texts['sci_lib.py'].as_string(), globals())
sci_materials()
remove("Sci_Body")
src = D.objects["Manny_Body"]
me = src.data.copy()
me.transform(src.matrix_world)
o = D.objects.new("Sci_Body", me)
coll(GEAR).objects.link(o)
for g in src.vertex_groups:
    o.vertex_groups.new(name=g.name)
me.materials.clear()
for m in ("M_Sci_Shirt", "M_Sci_Skin", "M_Sci_Pants"):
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
COLLAR_Z = NECK.z + 1.5
ARM = {s: (bone_pos(f"upperarm_{s}"), bone_pos(f"lowerarm_{s}"), bone_pos(f"hand_{s}")) for s in "lr"}
LEG = {s: (bone_pos(f"thigh_{s}"), bone_pos(f"calf_{s}"), bone_pos(f"foot_{s}")) for s in "lr"}


def seg_t(p, a, b):
    ab = b - a
    return (p - a).dot(ab) / ab.length_squared


bm = bmesh.new()
bm.from_mesh(me)
dl = bm.verts.layers.deform.verify()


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
cut(Vector((0.0, 0.0, SHOE_TOP - 1.0)), Vector((0.0, 0.0, 1.0)), lambda c: abs(c.z - SHOE_TOP + 1.0) < 2.5)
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
        r = "skin" if p.z > COLLAR_Z - 1e-3 else "shirt"
    elif chain in ("arm", "hand"):
        pc, pn = wrist_plane(s)
        r = "hand" if (p - pc).dot(pn) > -1e-3 else "sleeve"
    elif chain in ("leg", "foot"):
        r = "sock" if p.z < SHOE_TOP - 1.0 + 1e-3 else ("pants" if p.z < BELT_Z else "shirt")
    else:
        r = "skin" if (p.z > COLLAR_Z - 1e-3 and abs(p.x) < 9.0) else ("shirt" if p.z > BELT_Z else "pants")
    region.append(r)
    if r in ("skin", "hand"):
        d = 0.0
    elif r == "sock":
        d = 0.1
    elif r == "shirt":
        d = 0.6
    elif r == "sleeve":
        d = 0.7
    else:  # trousers: a straight leg from the knee down, covering the top of the shoe
        th, ca, fo = LEG[s]
        d = 1.0 + 1.8 * (1.0 - smoothstep(SHOE_TOP, ca.z - 2.0, p.z))
    disp.append(d)

ZONE = {"shirt": 0, "sleeve": 0, "pants": 0, "skin": 1, "hand": 2, "sock": 3}
zone = [ZONE[r] for r in region]
for _k in range(6):
    new = disp[:]
    for v in bm.verts:
        r = zone[v.index]
        nb = [e.other_vert(v).index for e in v.link_edges if zone[e.other_vert(v).index] == r]
        if nb:
            new[v.index] = 0.5 * disp[v.index] + 0.5 * sum(disp[i] for i in nb) / len(nb)
    disp = new

sbvh = bvh_of(body_smooth())
snap = []
snorm = {}
for v in bm.verts:
    if region[v.index] not in ("skin", "hand"):
        loc, nrm, _i, dist = sbvh.find_nearest(v.co)
        if loc is not None and dist < 3.0:
            v.co = loc
            snap.append(v)
            snorm[v.index] = nrm.normalized()
            disp[v.index] += 0.3
cloth = [v for v in snap if region[v.index] != "sock"]
for _k in range(5):   # cloth hides the mannequin's muscle grooves
    bmesh.ops.smooth_laplacian_vert(bm, verts=cloth, lambda_factor=0.6, lambda_border=0.0, use_x=True, use_y=True,
                                    use_z=True, preserve_volume=True)
bm.normal_update()
for v in bm.verts:
    r = region[v.index]
    if r in ("sleeve", "pants"):
        p = v.co
        if r == "sleeve":
            ua, el, ha = ARM["l" if p.x > 0 else "r"]
            ax = (p - ua).dot((ha - ua).normalized())
        else:
            ax = p.z
        disp[v.index] += 0.14 * math.sin(ax * 0.7 + 2.2 * mnoise.noise(p * 0.12)) + 0.1 * mnoise.noise(p * 0.3)
for v in bm.verts:
    if v.index in snorm:
        v.co += snorm[v.index] * disp[v.index]
    elif not v.is_boundary:
        v.co += v.normal * disp[v.index]
# trouser legs hang straight from the knee: push the lower leg out onto a tapered tube around the shin axis
for v in bm.verts:
    if region[v.index] != "pants":
        continue
    p = v.co
    th, ca, fo = LEG["l" if p.x > 0 else "r"]
    if p.z > ca.z + 6.0:
        continue
    t_ = max(0.0, min(1.0, seg_t(p, ca, fo)))
    a = ca.lerp(fo, t_)
    ax = (fo - ca).normalized()
    rv = (p - a) - ax * (p - a).dot(ax)
    if rv.length < 1e-4:
        continue
    R = lerp(8.0, 7.0, t_)
    k = 1.0 - smoothstep(ca.z - 2.0, ca.z + 6.0, p.z)
    tgt = a + rv.normalized() * max(rv.length, R)
    v.co = p.lerp(tgt, k)
# the head itself is a separate, clean part (Sci_Head in sci_parts.py): drop the mannequin's mask head here
MI = {"shirt": 0, "sleeve": 0, "skin": 1, "hand": 1, "pants": 2, "sock": 2}
for f in bm.faces:
    rs = [MI[region[v.index]] for v in f.verts]
    f.material_index = max(set(rs), key=rs.count)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(region[v.index] == "skin" for v in f.verts)
                           and f.calc_center_median().z > COLLAR_Z + 0.5], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.to_mesh(me)
bm.free()
smooth(o, 60)

# belt (black leather) and a small buckle
remove("Sci_Belt")
belt = band("Sci_Belt", FR, zv(BELT_Z - 1.6), zv(BELT_Z + 2.2), 1.75, 0.45, material="M_Sci_Shoe", nu=64)
remove("Sci_Buckle")
p, n = on_surface(belt, FR, 0.0, zv(BELT_Z + 0.3))
box_part("Sci_Buckle", p + n * 0.25, (1, 0, 0), n, (4.6, 3.6, 0.5), material="M_Sci_Metal", collection=GEAR, chamfer=0.15)
from collections import Counter
result = {"tris": sum(len(p.vertices) - 2 for p in me.polygons), "regions": dict(Counter(region)), "collar_z": round(COLLAR_Z, 1)}
