# Player scientist: the white lab coat. Fitted part = a copy of the mannequin (torso + sleeves, keeps its skin
# weights) pushed out over the shirt; open V front. Below CUT_Z a hanging skirt is lofted down to the hem around both
# legs (it gets its own pelvis/thigh weights in the rig). Lapels, collar, pockets, buttons, pen and ID badge on top.
exec(bpy.data.texts['sci_lib.py'].as_string(), globals())
sci_materials()
for n in [o.name for o in D.objects if o.name.startswith("Coat_")]:
    remove(n)
# base: a clean, watertight remesh of the smoothed body (the mannequin itself is 45 separate panels)
bsm = body_smooth()
me = bsm.data.copy()
me.transform(bsm.matrix_world)
o = D.objects.new("Coat_Body", me)
coll(GEAR).objects.link(o)
rm = o.modifiers.new("remesh", 'REMESH')
rm.mode = 'VOXEL'
rm.voxel_size = 1.4
apply_mods(o)
me = o.data
me.materials.clear()
me.materials.append(mat("M_Sci_Coat"))
ARM = {s: (bone_pos(f"upperarm_{s}"), bone_pos(f"lowerarm_{s}"), bone_pos(f"hand_{s}")) for s in "lr"}
LEG = {s: (bone_pos(f"thigh_{s}"), bone_pos(f"calf_{s}")) for s in "lr"}
NECK_Z = 151.5


def gap(z):   # half-width of the open front
    return 5.0 if z < 118.0 else lerp(5.0, 9.5, (z - 118.0) / (NECK_Z + 1.0 - 118.0))


def cuff_plane(s):
    ua, el, ha = ARM[s]
    L = (ha - el).length
    return el + (ha - el) * (1.0 - 3.5 / L), (ha - el).normalized()


bm = bmesh.new()
bm.from_mesh(me)


def cut(plane_co, plane_no, sel):
    faces = [f for f in bm.faces if sel(f.calc_center_median())]
    geom = faces + list({e for f in faces for e in f.edges}) + list({v for f in faces for v in f.verts})
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-4, plane_co=plane_co, plane_no=plane_no)


Z = Vector((0.0, 0.0, 1.0))
cut(Vector((0, 0, CUT_Z)), Z, lambda c: abs(c.z - CUT_Z) < 2.5)
cut(Vector((0, 0, 152.5)), Z, lambda c: abs(c.z - 152.5) < 2.5 and Vector((c.x, c.y - 1.6, 0.0)).length < 15.0)
for s_ in "lr":
    pc, pn = cuff_plane(s_)
    cut(pc, pn, lambda c: abs((c - pc).dot(pn)) < 2.5 and ((c - pc) - pn * (c - pc).dot(pn)).length < 9.0)
for sg in (1.0, -1.0):
    a, b = Vector((sg * gap(118.0), 0, 118.0)), Vector((sg * gap(NECK_Z + 1.0), 0, NECK_Z + 1.0))
    n = (b - a).cross(Vector((0, 1, 0))).normalized()
    cut(a, n, lambda c: c.y < -2.0 and 116.0 < c.z < NECK_Z + 3 and abs(abs(c.x) - gap(c.z)) < 2.5)
    cut(Vector((sg * gap(100.0), 0, 0)), Vector((1, 0, 0)), lambda c: c.y < -2.0 and CUT_Z - 1 < c.z < 120.0 and abs(abs(c.x) - 5.0) < 2.5)


YN = 1.6
RC = 9.0      # neck hole radius (measured on the smoothed body, before the coat is pushed out)


def keep(c):
    if c.z < CUT_Z or c.z > 160.0:
        return False
    if abs(c.x) > 22.0:
        pc, pn = cuff_plane("l" if c.x > 0 else "r")
        if (c - pc).dot(pn) > 0.0:
            return False
    if c.z > 143.0 and Vector((c.x, c.y - YN, 0.0)).length < RC:
        return False
    if c.z > 152.5 and Vector((c.x, c.y - YN, 0.0)).length < 15.0:
        return False
    if c.y < -2.0 and abs(c.x) < gap(c.z) and c.z < 162.0:
        return False
    return True


bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.calc_center_median())], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
# keep only the biggest connected piece (drops stray bits of the neck / hands)
bm.verts.ensure_lookup_table()
seen, best = set(), []
for v0 in bm.verts:
    if v0.index in seen:
        continue
    stack, comp = [v0], []
    seen.add(v0.index)
    while stack:
        v = stack.pop()
        comp.append(v)
        for e in v.link_edges:
            w = e.other_vert(v)
            if w.index not in seen:
                seen.add(w.index)
                stack.append(w)
    if len(comp) > len(best):
        best = comp
bs = set(v.index for v in best)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in bs], context='VERTS')
bm.verts.ensure_lookup_table()
bm.verts.index_update()
ORIG = [v.co.copy() for v in bm.verts]

# drape: push out along the normal (the base already is the smoothed body), then relax
bm.normal_update()
for v in bm.verts:
    p = ORIG[v.index]
    if abs(p.x) > 21.0 and p.z > 100.0:
        ua, el, ha = ARM["l" if p.x > 0 else "r"]
        t = max(0.0, min(1.0, (p - ua).dot((ha - ua).normalized()) / (ha - ua).length))
        d = 2.5 + 0.7 * t + 0.25 * math.sin(t * 9.0 + 2.0 * mnoise.noise(p * 0.1))
    else:
        d = 2.7 + 0.25 * mnoise.noise(p * 0.08)
    v.co += v.normal * d
# straighten the open edges (V front, cuffs, the CUT_Z ring): 1D smoothing along each boundary loop
bnd = [v for v in bm.verts if v.is_boundary]
bnb = {v.index: [e.other_vert(v) for e in v.link_edges if e.is_boundary] for v in bnd}
for _k in range(8):
    newp = {}
    for v in bnd:
        nb = bnb[v.index]
        if len(nb) == 2:
            avg = (nb[0].co + nb[1].co) / 2.0
            if abs(ORIG[v.index].z - CUT_Z) < 0.05:
                avg.z = v.co.z
            newp[v.index] = v.co.lerp(avg, 0.5)
    for v in bnd:
        if v.index in newp:
            v.co = newp[v.index]
inner = [v for v in bm.verts if not v.is_boundary]
for _k in range(4):
    bmesh.ops.smooth_laplacian_vert(bm, verts=inner, lambda_factor=0.5, lambda_border=0.0, use_x=True, use_y=True,
                                    use_z=True, preserve_volume=True)
sbvh = bvh_of(body_smooth())

# ---------------------------------------------------------------- hanging skirt from the CUT_Z ring down to the hem
ring = [v for v in bm.verts if v.is_boundary and abs(ORIG[v.index].z - CUT_Z) < 0.05]
yc = sum(v.co.y for v in ring) / len(ring)
C0 = Vector((0.0, yc, 0.0))


def phi(p):
    a = math.degrees(math.atan2(p.x, -(p.y - yc)))
    return a % 360.0


ring.sort(key=lambda v: phi(v.co))
NR = 26
cols = [[v] for v in ring]
for i, v0 in enumerate(ring):
    b = v0.co.copy()
    rv = Vector((b.x, b.y - yc, 0.0))
    r0 = rv.length
    dr = rv.normalized()
    ph = math.radians(phi(b))
    for k in range(1, NR + 1):
        t = k / NR
        z = lerp(b.z, HEM_Z, t)
        r = r0 * (1.0 + 0.07 * t) + 0.9 * t * math.sin(ph * 7.0 + 1.5 * mnoise.noise(Vector((b.x * 0.05, b.y * 0.05, 0.3))))
        o_ = Vector((0.0, yc, z))
        hit, _n, _i, _d = sbvh.ray_cast(o_ + dr * 34.0, -dr, 34.0)
        if hit is not None:
            r = max(r, (Vector((hit.x, hit.y - yc, 0.0))).length + 2.6 * smoothstep(0.0, 0.25, t) + 0.4)
        cols[i].append(bm.verts.new(o_ + dr * r))
for i in range(len(cols) - 1):
    a, b = cols[i], cols[i + 1]
    for k in range(NR):
        try:
            bm.faces.new((a[k], b[k], b[k + 1], a[k + 1]))
        except ValueError:
            pass
skirt = [v for c in cols for v in c[1:]]
for _k in range(3):
    bmesh.ops.smooth_vert(bm, verts=[v for v in skirt if not v.is_boundary], factor=0.5, use_axis_x=True, use_axis_y=True,
                          use_axis_z=False)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.normal_update()
# outward check (a coat's normals must point away from the body)
vote = sum((f.normal.dot(Vector((f.calc_center_median().x, f.calc_center_median().y - yc, 0.0)).normalized())) for f in bm.faces)
if vote < 0:
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
SKIRT_IDX = set()
bm.verts.index_update()
for v in skirt:
    SKIRT_IDX.add(v.index)
# ---------------------------------------------------------------- folded collar on the neck-hole rim
edges = [e for e in bm.edges if e.is_boundary and min(e.verts[0].co.z, e.verts[1].co.z) > 143.0
         and Vector((e.verts[0].co.x, e.verts[0].co.y - YN, 0.0)).length < 18.0]


def ang(p):
    return math.degrees(math.atan2(p.x, -(p.y - YN))) % 360.0


samples = {}
for ai in range(0, 360, 3):
    best = None
    for e in edges:
        p, q = e.verts[0].co, e.verts[1].co
        a1, a2 = ang(p), ang(q)
        d1 = (a1 - ai + 180.0) % 360.0 - 180.0
        d2 = (a2 - ai + 180.0) % 360.0 - 180.0
        if d1 * d2 > 0 or abs(d1 - d2) > 90.0:
            continue
        t_ = 0.0 if abs(d1 - d2) < 1e-6 else d1 / (d1 - d2)
        X = p.lerp(q, t_)
        if best is None or X.z > best.z:
            best = X
    if best is not None and best.z > 147.0:
        samples[ai] = best
run = [180]
while (run[0] - 3) in samples:
    run.insert(0, run[0] - 3)
while (run[-1] + 3) in samples:
    run.append(run[-1] + 3)
rim = [samples[k] for k in run]
for _k in range(4):
    rim = [rim[0]] + [(rim[i - 1] + rim[i] * 2.0 + rim[i + 1]) / 4.0 for i in range(1, len(rim) - 1)] + [rim[-1]]
cb = bmesh.new()
grid = []
for i, P in enumerate(rim):
    d = Vector((P.x, P.y - YN, 0.0)).normalized()
    up = Vector((0.0, 0.0, 1.0))
    t = i / (len(rim) - 1)
    hs = 0.55 + 0.45 * math.sin(math.pi * t)       # lower towards the lapels
    prof = [P - d * 0.3 - up * 0.4, P + up * 4.4 * hs - d * 0.5, P + up * 4.8 * hs + d * 0.3, P + up * 0.5 + d * 1.9 * hs]
    grid.append([cb.verts.new(p) for p in prof])
for i in range(len(grid) - 1):
    for k in range(3):
        cb.faces.new((grid[i][k], grid[i + 1][k], grid[i + 1][k + 1], grid[i][k + 1]))
bmesh.ops.recalc_face_normals(cb, faces=cb.faces)
col = new_obj("Coat_Collar", cb, GEAR, ["M_Sci_Coat"])
add_mod(col, 'SOLIDIFY', thickness=0.35, offset=0.0, use_even_offset=True, use_rim=True)
apply_mods(col)
smooth(col, 50)
bm.to_mesh(me)
bm.free()
o["skirt_from_z"] = CUT_Z
add_mod(o, 'SOLIDIFY', thickness=0.45, offset=-1.0, use_even_offset=True, use_rim=True)
apply_mods(o)
smooth(o, 50)
me = o.data
result = {"rim": len(rim), "rim_deg": [run[0], run[-1]], "verts": len(me.vertices), "tris": sum(len(p.vertices) - 2 for p in me.polygons), "ring": len(ring), "yc": round(yc, 2),
          "vote": round(vote, 1)}
