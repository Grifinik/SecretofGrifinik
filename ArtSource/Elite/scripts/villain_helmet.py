# Villain soldier helmet: closed armored helmet with a top ridge, an angular faceplate with a recessed black visor band,
# a red eye line, mouth vents, ear pods with red lights and a rear light. Everything here is rigid to the head bone.
exec(bpy.data.texts['villain_lib.py'].as_string(), globals())
vil_materials()
gh = bpy.data.texts['guard_helmet.py'].as_string()
exec(gh[gh.index("def hdir"):gh.index("# ---------------------------------------------------------------- shell")], globals())
for n in [o.name for o in D.objects if o.name.startswith("VH_")]:
    remove(n)
G, A, T, R, V = "M_Vil_Gear", "M_Vil_Armor", "M_Vil_Trim", "M_Vil_Glow", "M_Vil_Visor"
uni = D.objects["Vil_Suit"]
ubvh = bvh_of(uni)
HC = Vector((0.0, -1.2, 170.0))


def orient_out(o, c):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    vote = sum(f.calc_area() * (1.0 if f.normal.dot(f.calc_center_median() - c) > 0 else -1.0) for f in bm.faces)
    if vote < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()


def on_obj(bvh, c, az, el):
    d = hdir(az, el)
    hit, nrm, _i, _dd = bvh.ray_cast(c + d * 40.0, -d, 40.0)
    return hit, d


def path_pts(bvh, c, azel):
    pts, nrms = [], []
    for az, el in azel:
        p, d = on_obj(bvh, c, az, el)
        if p is not None:
            pts.append(p)
            nrms.append(d)
    return pts, nrms


def cut_line(target, bvh, c, azel, width, name, material, depth, collection=GEAR):
    pts, nrms = path_pts(bvh, c, azel)
    return glow_line(target, pts, nrms, width, name, material, depth=depth, collection=collection)


# ---------------------------------------------------------------- shell
CUT = [(0.0, 14.0), (40.0, 12.0), (52.0, -10.0), (64.0, -34.0), (110.0, -37.0), (150.0, -41.0), (180.0, -43.0)]
AZ = [-180.0 + 360.0 * i / 96 for i in range(96)]


def shell_r(az, el):
    d = dist_to(ubvh, HC, hdir(az, el))
    return (d if d is not None else 11.0) + 2.1


P, ELS, RS = radial_grid(HC, AZ, lambda az, t: lerp(keyed(az, CUT), 86.0, t), 24, shell_r, smooth_n=12)
top_r = sum(RS[i][-1] for i in range(len(AZ))) / len(AZ)
sh = new_obj("VH_Shell", grid_bm(P, cap_center=HC + Vector((0.0, 0.0, top_r))), GEAR, [A])
orient_out(sh, HC)
add_mod(sh, 'SOLIDIFY', thickness=1.2, offset=-1.0, use_even_offset=True, use_rim=True)
b = add_mod(sh, 'BEVEL', width=0.35, segments=2, limit_method='ANGLE')
b.angle_limit = math.radians(40.0)
apply_mods(sh)
smooth(sh, 50)
hbvh = bvh_of(sh)
# top ridge, front to back
azel = [(0.0, lerp(16.0, 89.0, k / 24)) for k in range(25)] + [(180.0, lerp(89.0, -10.0, k / 30)) for k in range(1, 31)]
pts, nrms = path_pts(hbvh, HC, azel)
piece("VH_Ridge", profile_strip(pts, nrms, RIDGE, 3.4, hscale=[0.55] * len(pts)), collection=GEAR, material=A, bevel=0.1,
      segments=1, shade=40.0)

# ---------------------------------------------------------------- faceplate
VC = HC + Vector((0.0, 0.0, -1.0))
FTOP = [(0.0, 17.0), (40.0, 15.0), (62.0, 6.0)]
FBOT = [(0.0, -52.0), (30.0, -46.0), (62.0, -30.0)]
FAZ = [lerp(-62.0, 62.0, i / 56) for i in range(57)]


def face_r(az, el):
    d = hdir(az, el)
    ex, ey, ez = 13.2, 15.8, 21.0
    r = 1.0 / math.sqrt((d.x / ex) ** 2 + (d.y / ey) ** 2 + (d.z / ez) ** 2)
    df = dist_to(ubvh, VC, d)
    if df is not None:
        r = max(r, df + 2.3)
    dh = dist_to(hbvh, VC, d)
    if dh is not None:
        r = max(r, dh + 0.3)
    return r


FP, FELS, FR_ = radial_grid(VC, FAZ, lambda az, t: lerp(keyed(az, FBOT), keyed(az, FTOP), t), 36, face_r, smooth_n=6, wrap=False)
for i, az in enumerate(FAZ):
    for j in range(len(FP[i])):
        el = FELS[i][j]
        d = hdir(az, el)
        need = face_r(az, el)
        r = max((FP[i][j] - VC).length, need) + 1.0 * max(0.0, 1.0 - abs(az) / 24.0) * smoothstep(-52.0, -20.0, el)
        FP[i][j] = VC + d * r
face = new_obj("VH_Face", grid_bm(FP, wrap=False), GEAR, [A])
orient_out(face, VC)
add_mod(face, 'SOLIDIFY', thickness=1.0, offset=-1.0, use_even_offset=True, use_rim=True)
b = add_mod(face, 'BEVEL', width=0.3, segments=1, limit_method='ANGLE')
b.angle_limit = math.radians(40.0)
apply_mods(face)
smooth(face, 30)
fbvh = bvh_of(face)
# recessed black visor band and the red eye line inside it
vis = cut_line(face, fbvh, VC, [(lerp(-50.0, 50.0, k / 40), 1.5 - 1.5 * (abs(lerp(-50.0, 50.0, k / 40)) / 50.0) ** 2) for k in range(41)],
               3.3, "VH_Visor", V, 0.6)
vbvh = bvh_of(vis)
cut_line(vis, vbvh, VC, [(lerp(-38.0, 38.0, k / 30), 1.5 - 1.5 * (abs(lerp(-38.0, 38.0, k / 30)) / 50.0) ** 2) for k in range(31)],
         0.5, "VH_Eye", R, 0.25)
# mouth vents
for k, el in enumerate((-25.0, -29.0, -33.0)):
    w = 16.0 - 3.0 * k
    cut_line(face, bvh_of(face), VC, [(lerp(-w, w, q / 10), el) for q in range(11)], 1.1, f"VH_Vent{k}", T, 0.5)

# ---------------------------------------------------------------- ear pods with red lights, rear light
hbvh = bvh_of(sh)
for side, sx in (("L", 1.0), ("R", -1.0)):
    p, d = on_obj(hbvh, HC, sx * 92.0, -14.0)
    if p is None:
        continue
    rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    for nm, r, h, m, z0 in ((f"VH_EarPod{side}", 3.4, 1.8, T, 0.7), (f"VH_EarRing{side}", 1.5, 0.4, R, 1.75), (f"VH_EarCore{side}", 0.9, 0.5, T, 1.85)):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6 if nm.startswith("VH_EarPod") else 24, radius1=r, radius2=r * 0.85, depth=h)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(p + d * z0) @ rot, verts=bm.verts)
        o = new_obj(nm, bm, GEAR, [m])
        add_mod(o, 'BEVEL', width=0.12, segments=1, limit_method='ANGLE')
        apply_mods(o)
        smooth(o, 40)
p, d = on_obj(hbvh, HC, 180.0, 22.0)
box_part("VH_RearUnit", p + d * 0.8, Vector((1.0, 0.0, 0.0)), d, (4.0, 3.0, 1.6), material=T, chamfer=0.4)
box_part("VH_RearLight", p + d * 1.65, Vector((1.0, 0.0, 0.0)), d, (2.6, 0.6, 0.3), material=R, chamfer=0.08)
vh = [o for o in D.objects if o.name.startswith("VH_")]
result = {"n": len(vh), "tris": sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in vh), "top_r": round(top_r, 1),
          "empty": [o.name for o in vh if len(o.data.vertices) == 0]}
