# Player scientist: dress shoes, short hair, shirt collar and tie.
exec(bpy.data.texts['sci_lib.py'].as_string(), globals())
for n in [o.name for o in D.objects if o.name.startswith(("Sci_Shoe", "Sci_Sole", "Sci_Hair", "Sci_Collar", "Sci_Tie", "Sci_Glasses", "Sci_Ears", "Sci_Head", "Sci_Eyes", "Sci_Iris"))]:
    remove(n)
left = []

# ---------------------------------------------------------------- dress shoes: leather upper + sole with a heel
bs = body_smooth()
bm = bmesh.new()
bm.from_mesh(bs.data)
bm.transform(bs.matrix_world)
kill = [f for f in bm.faces if not (f.calc_center_median().z < SHOE_TOP and f.calc_center_median().x > 2.0)]
bmesh.ops.delete(bm, geom=kill, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.normal_update()
FO = bone_pos("foot_l")
for v in bm.verts:
    v.co += v.normal * 0.85
foot2d = [Vector((v.co.x, v.co.y)) for v in bm.verts if v.co.z < 3.2]
for v in bm.verts:
    v.co.z = max(v.co.z, 1.4)
    # a slightly longer, lower toe like a dress shoe
    if v.co.y < FO.y - 12.0:
        v.co.y -= 0.6 * smoothstep(FO.y - 12.0, FO.y - 20.0, v.co.y)
shoe = new_obj("Sci_ShoeL", bm, GEAR, ["M_Sci_Shoe"])
add_mod(shoe, 'SOLIDIFY', thickness=0.4, offset=-1.0, use_even_offset=True)
b = add_mod(shoe, 'BEVEL', width=0.15, segments=1, limit_method='ANGLE')
apply_mods(shoe)
smooth(shoe, 45)
left.append((shoe, "Sci_ShoeR"))
hull = [foot2d[i] for i in mgeo.convex_hull_2d(foot2d)]
cen = sum(hull, Vector((0.0, 0.0))) / len(hull)
hull = [c + (c - cen).normalized() * 0.35 for c in hull]
bm = bmesh.new()
bot = [bm.verts.new((c.x, c.y, 0.0)) for c in hull]
tops = [bm.verts.new((c.x, c.y, 1.6)) for c in hull]
bm.faces.new(list(reversed(bot)))
bm.faces.new(tops)
for i in range(len(hull)):
    j = (i + 1) % len(hull)
    bm.faces.new((bot[i], bot[j], tops[j], tops[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
left.append((piece("Sci_SoleL", bm, collection=GEAR, material="M_Sci_Shoe", bevel=0.25, segments=2, shade=40.0), "Sci_SoleR"))

# ---------------------------------------------------------------- short hair: a cap over the scalp
HC = Vector((0.0, -2.7, 169.0))
HAIRLINE = [(0.0, 175.0), (30.0, 174.5), (60.0, 172.5), (85.0, 171.0), (105.0, 169.5), (125.0, 165.0), (150.0, 161.5), (180.0, 160.5)]


def hairline_z(yaw):
    yaw = abs(yaw)
    for (a0, z0), (a1, z1) in zip(HAIRLINE, HAIRLINE[1:]):
        if yaw <= a1:
            return lerp(z0, z1, (yaw - a0) / (a1 - a0))
    return HAIRLINE[-1][1]


src = body_smooth()
bm = bmesh.new()
bm.from_mesh(src.data)
bm.transform(src.matrix_world)
def is_hair(c):
    d = c - HC
    if c.z < 158.0 or abs(c.x) > 12.0 or c.y < -16.0:
        return False
    yaw = math.degrees(math.atan2(d.x, -d.y))
    return c.z > hairline_z(yaw)
kill = [f for f in bm.faces if not is_hair(f.calc_center_median())]
bmesh.ops.delete(bm, geom=kill, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bnd = [v for v in bm.verts if v.is_boundary]
bnb = {v.index: [e.other_vert(v) for e in v.link_edges if e.is_boundary] for v in bnd}
for _k in range(6):
    newp = {v.index: v.co.lerp((bnb[v.index][0].co + bnb[v.index][1].co) / 2.0, 0.5) for v in bnd if len(bnb[v.index]) == 2}
    for v in bnd:
        if v.index in newp:
            v.co = newp[v.index]
bm.normal_update()
for v in bm.verts:
    d = v.co - HC
    top = smoothstep(166.0, 178.0, v.co.z)
    edge = min(1.0, (v.co.z - hairline_z(math.degrees(math.atan2(d.x, -d.y)))) / 2.5) if v.co.z > 150 else 1.0
    off = 0.2 + (0.45 + 0.7 * top) * max(0.0, edge) + 0.1 * mnoise.noise(v.co * 0.9)
    v.co += v.normal * off
# drop stray bits (small islands near the hairline)
bm.verts.ensure_lookup_table()
seen, comps = set(), []
for v0 in bm.verts:
    if v0.index in seen:
        continue
    st, comp = [v0], []
    seen.add(v0.index)
    while st:
        v = st.pop()
        comp.append(v)
        for e in v.link_edges:
            w = e.other_vert(v)
            if w.index not in seen:
                seen.add(w.index)
                st.append(w)
    comps.append(comp)
big = max(len(c) for c in comps)
bmesh.ops.delete(bm, geom=[v for c in comps if len(c) < big * 0.2 for v in c], context='VERTS')
hair = new_obj("Sci_Hair", bm, GEAR, ["M_Sci_Hair"])
add_mod(hair, 'SOLIDIFY', thickness=0.35, offset=-1.0, use_even_offset=True)
apply_mods(hair)
smooth(hair, 60)

# ---------------------------------------------------------------- shirt collar (open at the front for the tie knot)
NA, NB = Vector((0.0, 2.0, 146.0)), Vector((0.0, -1.0, 161.0))
FN = frame(NA, NB)
def nzv(z):
    return (z - NA.z) / (NB.z - NA.z)
collar = band("Sci_Collar", FN, nzv(150.5), nzv(156.0), 1.0, 0.35, material="M_Sci_Shirt", nu=40, u0=16.0, u1=344.0,
              bevel=0.12)
for sgn, nm in ((1, "Sci_CollarPtL"), (-1, "Sci_CollarPtR")):
    soft_plate(nm, FR, [(sgn * 3.0, zv(151.5)), (sgn * 24.0, zv(152.5)), (sgn * 14.0, zv(146.0))], KU, KV, res=0.6,
               offset=1.35, thick=0.3, rnd=0.1, segs=1, material="M_Sci_Shirt")

# ---------------------------------------------------------------- tie: knot + blade down the shirt front
zs = [148.0 - k * 1.5 for k in range(31)]
pts, nrms, ws = [], [], []
for z in zs:
    hit, n, P = body_point(FR, 0.0, zv(z), inside_out=False)
    if hit is None:
        continue
    d = ray_dir(FR, 0.0)
    pts.append(hit + d * 1.25)
    nrms.append(d)
    t = (148.0 - z) / (148.0 - zs[-1])
    ws.append(lerp(3.6, 8.2, smoothstep(0.0, 0.9, t)) * (1.0 - smoothstep(0.92, 1.0, t) * 0.92))
bm = profile_strip(pts, nrms, [(-0.5, -0.12), (-0.5, 0.2), (0.0, 0.28), (0.5, 0.2), (0.5, -0.12)], ws, smooth_n=3)
piece("Sci_Tie", bm, collection=GEAR, material="M_Sci_Tie", bevel=0.05, segments=1, shade=40.0)
p, n = on_surface(D.objects["Sci_Body"], FR, 0.0, zv(150.0))
box_part("Sci_TieKnot", p + n * 1.4, (1, 0, 0), n, (3.8, 3.4, 1.6), material="M_Sci_Tie", collection=GEAR, chamfer=0.6)

# ---------------------------------------------------------------- head: a clean, neutral placeholder
# (the mannequin's head is a sculpted mask). Smoothed hard, then a few soft features. A MetaHuman head is the way to a
# photoreal face in Unreal; this one keeps the proportions and the head bone.
NECK = bone_pos("neck_01")
NZ = NECK.z + 0.5
bm = bmesh.new()
bm.from_mesh(body_smooth().data)
bm.transform(body_smooth().matrix_world)
def is_head(c):
    return c.z > NZ and (c.z > 158.0 or abs(c.x) < 9.0) and abs(c.x) < 14.0 and c.y > -18.0
bmesh.ops.delete(bm, geom=[f for f in bm.faces if not is_head(f.calc_center_median())], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.verts.ensure_lookup_table()
seen, comps = set(), []
for v0 in bm.verts:
    if v0.index in seen:
        continue
    st, comp = [v0], []
    seen.add(v0.index)
    while st:
        v = st.pop()
        comp.append(v)
        for e in v.link_edges:
            w = e.other_vert(v)
            if w.index not in seen:
                seen.add(w.index)
                st.append(w)
    comps.append(comp)
big = max(comps, key=len)
bmesh.ops.delete(bm, geom=[v for c in comps if c is not big for v in c], context='VERTS')
face = [v for v in bm.verts if not v.is_boundary and v.co.z > NZ + 2.0]
for _k in range(14):
    bmesh.ops.smooth_laplacian_vert(bm, verts=face, lambda_factor=0.8, lambda_border=0.0, use_x=True, use_y=True,
                                    use_z=True, preserve_volume=True)
bm.normal_update()


def gauss(p, c, sx, sz):
    return math.exp(-(((p.x - c[0]) / sx) ** 2 + ((p.z - c[1]) / sz) ** 2))


for v in bm.verts:
    p = v.co
    h = 0.2
    if p.y < -8.0 and p.z > 158.0:
        h += 1.6 * gauss(p, (0.0, 167.4), 0.95, 2.4) + 0.55 * gauss(p, (0.0, 165.6), 1.7, 0.7)
        h += 0.5 * gauss(p, (3.0, 172.3), 2.1, 0.6) + 0.5 * gauss(p, (-3.0, 172.3), 2.1, 0.6)
        h -= 0.6 * gauss(p, (3.2, 170.2), 1.3, 0.9) + 0.6 * gauss(p, (-3.2, 170.2), 1.3, 0.9)
        h += 0.35 * gauss(p, (0.0, 163.8), 2.0, 0.45) - 0.2 * gauss(p, (0.0, 163.25), 2.3, 0.14)
        h += 0.4 * gauss(p, (0.0, 160.4), 2.1, 1.0)
        h += 0.3 * gauss(p, (5.0, 166.8), 1.7, 1.4) + 0.3 * gauss(p, (-5.0, 166.8), 1.7, 1.4)
    if not v.is_boundary:
        v.co += v.normal * h
head = new_obj("Sci_Head", bm, GEAR, ["M_Sci_Skin"])
smooth(head, 60)

# ---------------------------------------------------------------- ears (simple, neutral)
bm = bmesh.new()
for sg in (1.0, -1.0):
    g = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1.0)
    for v in g['verts']:
        x, y, z = v.co
        cup = 0.35 * max(0.0, 1.0 - (y * y + z * z)) if sg * x > 0 else 0.0
        v.co = Vector((sg * (x * 0.55 - cup), y * 1.6, z * 2.9))
    M = Matrix.Translation((sg * 8.75, 0.8, 167.4)) @ Matrix.Rotation(math.radians(-12.0 * sg), 4, 'Z') @ Matrix.Rotation(math.radians(-10.0), 4, 'X')
    bmesh.ops.transform(bm, matrix=M, verts=g['verts'])
piece("Sci_Ears", bm, collection=GEAR, material="M_Sci_Skin", bevel=0.0, shade=60.0)

# ---------------------------------------------------------------- eyes: white ball + dark iris
hb = bvh_of(D.objects["Sci_Head"])
bm = bmesh.new()
for sg in (1.0, -1.0):
    h, _n, _i, _d = hb.ray_cast(Vector((sg * 3.2, -40.0, 170.1)), Vector((0.0, 1.0, 0.0)), 80.0)
    yc_ = (h.y if h else -12.8) + 0.85
    g = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=1.15)
    bmesh.ops.translate(bm, vec=(sg * 3.2, yc_, 170.1), verts=g['verts'])
piece("Sci_Eyes", bm, collection=GEAR, material="M_Sci_Plastic", bevel=0.0, shade=60.0)
bm = bmesh.new()
for sg in (1.0, -1.0):
    h, _n, _i, _d = hb.ray_cast(Vector((sg * 3.2, -40.0, 170.1)), Vector((0.0, 1.0, 0.0)), 80.0)
    yc_ = (h.y if h else -12.8) + 0.85
    g = bmesh.ops.create_circle(bm, cap_ends=True, segments=16, radius=0.6)
    bmesh.ops.rotate(bm, verts=g['verts'], cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90.0), 3, 'X'))
    bmesh.ops.translate(bm, vec=(sg * 3.2, yc_ - 1.03, 170.1), verts=g['verts'])
piece("Sci_Iris", bm, collection=GEAR, material="M_Sci_Hair", bevel=0.0, shade=60.0)

# ---------------------------------------------------------------- glasses: thin black frames (no lenses)
src_bvh = bvh_of(D.objects["Sci_Head"])
def face_y(x, z):
    h, _n, _i, _d = src_bvh.ray_cast(Vector((x, -40.0, z)), Vector((0.0, 1.0, 0.0)), 80.0)
    return h.y if h else -13.5
EZ = 170.0
bm = bmesh.new()
for sg in (1.0, -1.0):
    cx = sg * 3.4
    y0 = min(face_y(cx, EZ), face_y(cx, EZ + 1.5)) - 1.1
    pts = []
    for k in range(24):
        a = 2.0 * math.pi * k / 24
        x = cx + 2.35 * math.copysign(abs(math.cos(a)) ** 0.6, math.cos(a))
        z = EZ + 1.55 * math.copysign(abs(math.sin(a)) ** 0.6, math.sin(a))
        pts.append(Vector((x, y0 + 0.25 * abs(x - cx) / 2.35, z)))
    nr = [Vector((0, -1, 0))] * len(pts)
    piece_bm = profile_strip(pts, nr, [(-0.5, -0.15), (-0.5, 0.15), (0.5, 0.15), (0.5, -0.15)], 0.32, closed=True,
                             smooth_n=0)
    me_ = D.meshes.new("tmp")
    piece_bm.to_mesh(me_)
    piece_bm.free()
    bm.from_mesh(me_)
    D.meshes.remove(me_)
    # temple arm back to the ear
    ex = sg * 5.9
    tb = bmesh.new()
    arm_pts = [Vector((ex, y0 + 0.4, EZ + 0.9)), Vector((sg * 7.6, y0 + 3.0, EZ + 0.8)), Vector((sg * 8.0, -2.0, EZ + 0.3)),
               Vector((sg * 7.8, 2.5, EZ - 1.5))]
    tb = profile_strip(arm_pts, [Vector((sg, 0, 0))] * 4, [(-0.5, -0.12), (-0.5, 0.12), (0.5, 0.12), (0.5, -0.12)], 0.4,
                       smooth_n=0)
    me_ = D.meshes.new("tmp")
    tb.to_mesh(me_)
    tb.free()
    bm.from_mesh(me_)
    D.meshes.remove(me_)
yb = min(face_y(0.0, EZ + 0.3), -13.0) - 0.9
bridge = profile_strip([Vector((-1.1, yb, EZ + 0.6)), Vector((0.0, yb - 0.2, EZ + 1.0)), Vector((1.1, yb, EZ + 0.6))],
                       [Vector((0, -1, 0))] * 3, [(-0.5, -0.12), (-0.5, 0.12), (0.5, 0.12), (0.5, -0.12)], 0.3, smooth_n=0)
me_ = D.meshes.new("tmp")
bridge.to_mesh(me_)
bridge.free()
bm.from_mesh(me_)
D.meshes.remove(me_)
piece("Sci_Glasses", bm, collection=GEAR, material="M_Sci_Shoe", bevel=0.0, shade=40.0)

for o, rn in left:
    mirror_copy(o, rn)
parts = [o for o in D.objects if o.name.startswith(("Sci_Shoe", "Sci_Sole", "Sci_Hair", "Sci_Collar", "Sci_Tie"))]
result = {"n": len(parts), "empty": [o.name for o in parts if len(o.data.vertices) == 0],
          "tris": sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)}
