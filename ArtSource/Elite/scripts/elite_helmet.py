# Elite villain guard helmet: segmented crown with panel grooves and a hex sensor, a big dark visor with a V-shaped
# bottom and a raised frame, an angular jaw guard with a red slit and vents, side modules. Rigid to the head bone.
exec(bpy.data.texts['elite_lib.py'].as_string(), globals())
elite_materials()
gh = bpy.data.texts['guard_helmet.py'].as_string()
exec(gh[gh.index("def hdir"):gh.index("# ---------------------------------------------------------------- shell")], globals())
vh = bpy.data.texts['villain_helmet.py'].as_string()
exec(vh[vh.index("def orient_out"):vh.index("\nCUT = ")], globals())
for n in [o.name for o in D.objects if o.name.startswith("EH_")]:
    remove(n)
uni = D.objects["Vil_Suit"]
ubvh = bvh_of(uni)
HC = Vector((0.0, -1.2, 170.0))


def finish(o, c, thick, off, bev, shade):
    orient_out(o, c)
    add_mod(o, 'SOLIDIFY', thickness=thick, offset=off, use_even_offset=True, use_rim=True)
    b = add_mod(o, 'BEVEL', width=bev, segments=1, limit_method='ANGLE')
    b.angle_limit = math.radians(40.0)
    apply_mods(o)
    smooth(o, shade)


# ---------------------------------------------------------------- crown shell
CUT = [(0.0, 23.0), (40.0, 20.0), (70.0, 8.0), (95.0, -30.0), (130.0, -40.0), (180.0, -44.0)]
AZ = [-180.0 + 360.0 * i / 96 for i in range(96)]
P, ELS, RS = radial_grid(HC, AZ, lambda az, t: lerp(keyed(az, CUT), 86.0, t), 24,
                         lambda az, el: (dist_to(ubvh, HC, hdir(az, el)) or 11.0) + 2.3, smooth_n=12)
top_r = sum(RS[i][-1] for i in range(len(AZ))) / len(AZ)
sh = new_obj("EH_Shell", grid_bm(P, cap_center=HC + Vector((0.0, 0.0, top_r))), GEAR, [A])
finish(sh, HC, 1.3, -1.0, 0.35, 50)
hbvh = bvh_of(sh)
# panel grooves and a hex sensor on the forehead
grooves = [[(0.0, lerp(46.0, 88.0, k / 12)) for k in range(13)] + [(180.0, lerp(88.0, 8.0, k / 20)) for k in range(1, 21)]]
for sx in (1.0, -1.0):
    grooves.append([(sx * lerp(34.0, 60.0, k / 14), lerp(27.0, 72.0, k / 14)) for k in range(15)])
    grooves.append([(sx * lerp(118.0, 150.0, k / 14), lerp(70.0, -10.0, k / 14)) for k in range(15)])
for k, g in enumerate(grooves):
    cut_line(sh, bvh_of(sh), HC, g, 0.45, f"EH_Groove{k}", T, 0.35)
hbvh = bvh_of(sh)
p, d = on_obj(hbvh, HC, 0.0, 38.0)
rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
for nm, r, h, m, z0 in (("EH_Sensor", 2.8, 0.9, T, 0.3), ("EH_SensorCore", 1.7, 0.6, A, 0.8)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r, radius2=r * 0.9, depth=h)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(p + d * z0) @ rot, verts=bm.verts)
    o = new_obj(nm, bm, GEAR, [m])
    add_mod(o, 'BEVEL', width=0.1, segments=1, limit_method='ANGLE')
    apply_mods(o)
    smooth(o, 40)

# ---------------------------------------------------------------- big visor with a V bottom
VC = HC + Vector((0.0, 0.0, -1.5))
VTOP = [(0.0, 23.0), (40.0, 21.0), (70.0, 14.0), (82.0, 9.0)]
VBOT = [(0.0, -40.0), (20.0, -32.0), (45.0, -18.0), (70.0, -4.0), (82.0, 4.0)]
VAZ = [lerp(-82.0, 82.0, i / 64) for i in range(65)]


def visor_r(az, el):
    d = hdir(az, el)
    r = 1.0 / math.sqrt((d.x / 13.8) ** 2 + (d.y / 16.2) ** 2 + (d.z / 21.5) ** 2)
    df = dist_to(ubvh, VC, d)
    if df is not None:
        r = max(r, df + 2.0)
    dh = dist_to(hbvh, VC, d)
    if dh is not None:
        r = max(r, dh + 0.3)
    return r


VP, VELS, VR = radial_grid(VC, VAZ, lambda az, t: lerp(keyed(az, VBOT), keyed(az, VTOP), t), 30, visor_r, smooth_n=6, wrap=False)
for i, az in enumerate(VAZ):
    for j in range(len(VP[i])):
        need = visor_r(az, VELS[i][j])
        if (VP[i][j] - VC).length < need:
            VP[i][j] = VC + hdir(az, VELS[i][j]) * need
vis = new_obj("EH_Visor", grid_bm(VP, wrap=False), GEAR, [V])
finish(vis, VC, 0.45, 1.0, 0.1, 60)
vbvh = bvh_of(vis)

# ---------------------------------------------------------------- jaw guard under the visor (V chin)
JBOT = [(0.0, -56.0), (30.0, -51.0), (60.0, -41.0), (88.0, -30.0)]
JAZ = [lerp(-88.0, 88.0, i / 60) for i in range(61)]


def jtop(az):
    return keyed(az, VBOT + [(88.0, 6.0)]) + 2.0 if abs(az) <= 82.0 else 6.0 + 2.0


def jaw_r(az, el):
    d = hdir(az, el)
    r = (dist_to(ubvh, VC, d) or 12.0) + 2.4
    dh = dist_to(hbvh, VC, d)
    if dh is not None:
        r = max(r, dh + 0.3)
    dv = dist_to(vbvh, VC, d)
    if dv is not None:
        r = max(r, dv + 0.25)
    return r


JP, JELS, JR = radial_grid(VC, JAZ, lambda az, t: lerp(keyed(az, JBOT), jtop(az), t), 26, jaw_r, smooth_n=6, wrap=False)
for i, az in enumerate(JAZ):
    for j in range(len(JP[i])):
        el = JELS[i][j]
        r = max((JP[i][j] - VC).length, jaw_r(az, el)) + 0.9 * max(0.0, 1.0 - abs(az) / 22.0)
        JP[i][j] = VC + hdir(az, el) * r
jaw = new_obj("EH_Jaw", grid_bm(JP, wrap=False), GEAR, [A])
finish(jaw, VC, 1.1, -1.0, 0.3, 30)
jbvh = bvh_of(jaw)
cut_line(jaw, jbvh, VC, [(lerp(-4.5, 4.5, k / 4), -45.0) for k in range(5)], 0.42, "EH_Eye", R, 0.25)
for sx, sn in ((1.0, "L"), (-1.0, "R")):
    for k, el in enumerate((-36.0, -39.5, -43.0)):
        cut_line(jaw, bvh_of(jaw), VC, [(sx * lerp(40.0, 54.0, q / 5), el + 2.0 * q / 5) for q in range(6)], 0.8, f"EH_Vent{sn}{k}", T, 0.45)

# ---------------------------------------------------------------- side modules
hbvh = bvh_of(sh)
for sx, sn in ((1.0, "L"), (-1.0, "R")):
    p, d = on_obj(hbvh, HC, sx * 96.0, -6.0)
    if p is None:
        continue
    up = Vector((0.0, 0.0, 1.0))
    xa = up.cross(d).normalized()
    box_part(f"EH_Side{sn}", p + d * 1.0, xa, d, (5.0, 7.0, 2.0), material=A, chamfer=0.5)
    box_part(f"EH_SidePanel{sn}", p + d * 2.1, xa, d, (3.2, 4.8, 0.4), material=T, chamfer=0.12)
    box_part(f"EH_SideLight{sn}", p + d * 2.25 - up * 3.0, xa, d, (2.2, 0.4, 0.3), material=R, chamfer=0.05)
swap_mats(("EH_",))
eh = [o for o in D.objects if o.name.startswith("EH_")]
result = {"n": len(eh), "tris": sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in eh), "top_r": round(top_r, 1),
          "empty": [o.name for o in eh if len(o.data.vertices) == 0]}
