# SCP guard gear: plate carrier (front / back panels, cummerbund, shoulder straps, pouches, radio, patch), battle belt,
# right thigh holster, left cargo pocket, shoulder / elbow / knee pads, knuckle guards and combat boots.
# Offsets are measured from the smoothed mannequin (BodySmooth); the uniform sits about 1-2.5 cm above it.
exec(bpy.data.texts['guard_lib.py'].as_string(), globals())
for n in [o.name for o in D.objects if o.name.startswith(("Gear_", "Test_"))]:
    remove(n)

TA, TB = Vector((0.0, -2.5, 92.0)), Vector((0.0, 0.5, 158.0))
FR = frame(TA, TB)
KV = TB.z - TA.z
KU = 0.27


def zv(z):
    return (z - TA.z) / KV


def sym(half, du=0.0):
    a = [(du + u, zv(z)) for u, z in half]
    b = [(du - u, zv(z)) for u, z in reversed(half[1:-1])]
    return a + b


UP = Vector((0.0, 0.0, 1.0))
left = []

# ---------------------------------------------------------------- plate carrier
vest_f = soft_plate("Gear_VestFront", FR, sym([(0.0, 106.0), (44.0, 106.0), (52.0, 108.0), (56.0, 116.0), (57.0, 128.0),
                                               (54.0, 136.0), (42.0, 143.0), (30.0, 148.0), (16.0, 148.5), (10.0, 144.0), (0.0, 142.5)]),
                    KU, KV, res=1.2, offset=3.6, thick=2.2, rnd=0.7)
vest_b = soft_plate("Gear_VestBack", FR, sym([(0.0, 104.0), (46.0, 104.0), (54.0, 106.0), (58.0, 116.0), (58.0, 130.0),
                                              (54.0, 139.0), (42.0, 146.0), (28.0, 150.0), (12.0, 151.0), (0.0, 150.5)], du=180.0),
                    KU, KV, res=1.2, offset=3.6, thick=2.2, rnd=0.7)
cum = soft_plate("Gear_CummerbundL", FR, rrect(48.0, 132.0, zv(104.0), zv(124.0), 6.0, zv(96.0) - zv(92.0)), KU, KV, res=1.2,
                 offset=3.0, thick=1.5, rnd=0.45)
left.append((cum, "Gear_CummerbundR"))


def webbing(name, plate, rows, u0, u1, width=2.4):
    """MOLLE-style webbing rows stitched onto a panel."""
    bm = bmesh.new()
    for z in rows:
        pts, nrms = plate_points(plate, FR, line_uv((u0, zv(z)), (u1, zv(z)), 30))
        if len(pts) > 1:
            sb = strip_bm(pts, nrms, width, up=0.3, down=0.2)
            tmp = D.meshes.new("tmp_web")
            sb.to_mesh(tmp)
            sb.free()
            bm.from_mesh(tmp)
            D.meshes.remove(tmp)
    return piece(name, bm, collection=GEAR, material="M_Guard_Gear", bevel=0.08, segments=1, shade=40.0)


left.append((webbing("Gear_MolleL", cum, (108.5, 112.5, 116.5, 120.5), 54.0, 126.0), "Gear_MolleR"))
body = body_bvh()
for side, sx in (("L", 1.0), ("R", -1.0)):
    Cc = Vector((sx * 13.5, -1.0, 140.0))
    ts, pts, nrms = path_on(body, Cc, lambda t: Vector((0.0, -math.cos(math.radians(lerp(36, 144, t))),
                                                         math.sin(math.radians(lerp(36, 144, t))))), 49, far=40.0)
    for _k in range(6):
        pts = [pts[0]] + [(pts[i - 1] + 2.0 * pts[i] + pts[i + 1]) / 4.0 for i in range(1, len(pts) - 1)] + [pts[-1]]
    piece(f"Gear_Strap{side}", profile_strip(pts, nrms, BAND, 6.0, hscale=[1.0] * len(ts), lift=[1.5] * len(ts)),
          collection=GEAR, material="M_Guard_Gear", bevel=0.2, segments=2, shade=45.0)

# pouches on the front: three magazine pouches, an admin pouch with a round unit patch, a radio and a small pouch
for k, u in enumerate((-26.0, 0.0, 26.0)):
    p, n = on_surface(vest_f, FR, u, zv(112.5))
    pouch(f"Gear_MagPouch{k}", p, n, UP, 7.0, 11.0, 3.2)
p, n = on_surface(vest_f, FR, 0.0, zv(133.0))
pouch("Gear_AdminPouch", p, n, UP, 16.0, 8.5, 2.4, flap=2.6)
up_v = (UP - n * UP.dot(n)).normalized()
sd = up_v.cross(n).normalized()
pc = p + n * 2.5 - up_v * 1.0
box_part("Gear_Patch", pc + n * 0.15, sd, n, (5.6, 5.6, 0.3), material="M_Guard_Uniform", chamfer=0.1)
for nm, r, h, m in (("Gear_PatchRing", 2.1, 0.42, "M_Guard_Hard"), ("Gear_PatchCore", 1.55, 0.55, "M_Guard_Uniform")):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=r, radius2=r, depth=h)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(pc + n * (h / 2.0)) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4(),
                        verts=bm.verts)
    smooth(new_obj(nm, bm, GEAR, [m]), 40)
p, n = on_surface(vest_f, FR, 30.0, zv(127.0))
pouch("Gear_RadioPouch", p, n, UP, 5.5, 12.0, 4.0, flap=2.5)
top = p + n * 2.2 + UP * 6.3
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.5, radius2=0.3, depth=11.0)
tilt = (UP + n * 0.15 + Vector((0.12, 0.0, 0.0))).normalized()
bmesh.ops.transform(bm, matrix=Matrix.Translation(top + tilt * 5.5) @ tilt.to_track_quat('Z', 'Y').to_matrix().to_4x4(), verts=bm.verts)
smooth(new_obj("Gear_RadioAntenna", bm, GEAR, ["M_Guard_Hard"]), 40)
p, n = on_surface(vest_f, FR, -30.0, zv(126.0))
pouch("Gear_SmallPouch", p, n, UP, 5.0, 9.0, 3.0, flap=2.4)
# back: webbing, big utility pouch and a grab handle
webbing("Gear_MolleBack", vest_b, (108.5, 112.5), 132.0, 228.0)
p, n = on_surface(vest_b, FR, 180.0, zv(124.0))
pouch("Gear_BackPouch", p, n, UP, 20.0, 15.0, 4.5, flap=3.6)
p, n = on_surface(vest_b, FR, 180.0, zv(145.0))
box_part("Gear_GrabHandle", p + n * 0.9, Vector((1.0, 0.0, 0.0)), n, (9.0, 2.2, 1.6), material="M_Guard_Gear", chamfer=0.5)

# ---------------------------------------------------------------- battle belt with buckle and pouches
belt = shell("Gear_Belt", FR, 96, 3, lambda s, t: (lerp(-180.0, 180.0, s), zv(lerp(97.0, 103.0, t))), offset=3.6, thick=1.2,
             material="M_Guard_Gear", bevel=0.3, collection=GEAR, shade=40.0)
bm = bmesh.new()
bm.from_mesh(belt.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.08)
bm.to_mesh(belt.data)
bm.free()
smooth(belt, 40)
p, n = on_surface(belt, FR, 0.0, zv(100.0))
box_part("Gear_Buckle", p + n * 0.55, Vector((1.0, 0.0, 0.0)), n, (6.8, 4.8, 1.1), material="M_Guard_Metal", chamfer=0.3)
box_part("Gear_BuckleCore", p + n * 1.15, Vector((1.0, 0.0, 0.0)), n, (4.2, 2.6, 0.4), material="M_Guard_Hard", chamfer=0.15)
for nm, u, w, h, d in (("Gear_BeltPouchL", 62.0, 8.0, 9.5, 4.0), ("Gear_BeltPouchB", 150.0, 7.0, 8.0, 3.4),
                       ("Gear_CuffPouch", -150.0, 6.0, 7.0, 3.0)):
    p, n = on_surface(belt, FR, u, zv(100.0))
    pouch(nm, p - UP * 2.0, n, UP, w, h, d, flap=2.8)

# ---------------------------------------------------------------- right thigh holster (drop-leg platform + two straps)
THR, CAR = bone_pos("thigh_r"), bone_pos("calf_r")
FTR = frame(THR, CAR)
KVT = (CAR - THR).length
plat = soft_plate("Gear_HolsterPlatform", FTR, rrect(-116.0, -64.0, 0.14, 0.5, 8.0, 0.04), 0.14, KVT, res=0.8, offset=3.6,
                  thick=0.9, rnd=0.3)
p, n = on_surface(plat, FTR, -90.0, 0.33)
wl = FTR[2]
tg = n.cross(wl).normalized()
hb = box_part("Gear_Holster", p + n * 2.4, tg, n, (6.4, 16.0, 4.6), material="M_Guard_Hard", chamfer=0.6)
gc = p + n * 2.6 - wl * 9.6
box_part("Gear_PistolGrip", gc, tg, n, (2.9, 5.4, 3.0), material="M_Guard_Hard", chamfer=0.5)
box_part("Gear_HolsterHood", p + n * 2.6 - wl * 7.6, tg, n, (6.8, 2.4, 5.0), material="M_Guard_Gear", chamfer=0.5)
band("Gear_ThighStrapR0", FTR, 0.2, 0.25, 2.6, 0.4)
band("Gear_ThighStrapR1", FTR, 0.42, 0.47, 2.6, 0.4)
soft_plate("Gear_LegHanger", FTR, rrect(-96.0, -84.0, -0.06, 0.16, 2.0, 0.02), 0.14, KVT, res=0.6, offset=3.4, thick=0.4, rnd=0.15)

# ---------------------------------------------------------------- left thigh cargo pocket (uniform fabric)
THL, CAL = bone_pos("thigh_l"), bone_pos("calf_l")
FTL = frame(THL, CAL)
KVL = (CAL - THL).length
soft_plate("Gear_CargoPocket", FTL, rrect(66.0, 114.0, 0.32, 0.58, 6.0, 0.04), 0.14, KVL, res=0.8, offset=2.9, thick=0.7, rnd=0.35,
           material="M_Guard_Uniform")
soft_plate("Gear_CargoFlap", FTL, rrect(64.0, 116.0, 0.3, 0.39, 5.0, 0.03), 0.14, KVL, res=0.8, offset=3.5, thick=0.5, rnd=0.3,
           material="M_Guard_Uniform")

# ---------------------------------------------------------------- shoulder pads
UA, EL, HA = bone_pos("upperarm_l"), bone_pos("lowerarm_l"), bone_pos("hand_l")
FU = frame(UA, EL)
KVA = (EL - UA).length
sp = soft_plate("Gear_ShoulderPadL", FU, [(-30.0, -0.02), (-12.0, -0.22), (20.0, -0.3), (160.0, -0.3), (192.0, -0.22),
                                          (210.0, -0.02), (185.0, 0.24), (120.0, 0.3), (60.0, 0.3), (-5.0, 0.24)],
                0.096, KVA, res=0.7, offset=3.4, thick=1.6, rnd=0.55,
                offset_fn=lambda u, v: 0.8 * max(0.0, 1.0 - abs(u - 90.0) / 70.0))
left.append((sp, "Gear_ShoulderPadR"))
left.append((band("Gear_ArmStrapL", FU, 0.36, 0.41, 1.9, 0.35), "Gear_ArmStrapR"))

# ---------------------------------------------------------------- elbow pads
tip = ((EL - UA).normalized() - (HA - EL).normalized())
tip = tip.normalized() if tip.length > 1e-3 else Vector((0.0, 1.0, 0.0))
FE = frame(EL, HA, front=tip)
KVF = (HA - EL).length
left.append((soft_plate("Gear_ElbowPadL", FE, oct_outline(0.0, -0.02, 64.0, 0.2), 0.085, KVF, res=0.6, offset=3.4, thick=1.2,
                        rnd=0.45), "Gear_ElbowPadR"))
left.append((soft_plate("Gear_ElbowCapL", FE, oct_outline(0.0, -0.02, 48.0, 0.15), 0.085, KVF, res=0.5, offset=4.3, thick=1.0,
                        rnd=0.35, material="M_Guard_Hard",
                        offset_fn=lambda u, v: 0.6 * max(0.0, 1.0 - (u / 48.0) ** 2 - ((v + 0.02) / 0.15) ** 2)), "Gear_ElbowCapR"))
FL = frame(EL, HA)
left.append((band("Gear_ElbowStrapL", FL, 0.2, 0.25, 1.95, 0.35), "Gear_ElbowStrapR"))

# ---------------------------------------------------------------- knuckle guards on the gloves
KN = bone_pos("middle_01_l")
FH = frame(HA, KN)
left.append((soft_plate("Gear_KnuckleL", FH, rrect(45.0, 135.0, 0.6, 0.93, 10.0, 0.05), 0.07, (KN - HA).length, res=0.4,
                        offset=1.0, thick=0.7, rnd=0.25, material="M_Guard_Hard"), "Gear_KnuckleR"))

# ---------------------------------------------------------------- knee pads
FO = bone_pos("foot_l")
FC = frame(CAL, FO)
KVC = (FO - CAL).length
left.append((soft_plate("Gear_KneePadL", FC, oct_outline(0.0, -0.02, 70.0, 0.2), 0.11, KVC, res=0.7, offset=3.7, thick=1.3,
                        rnd=0.5), "Gear_KneePadR"))
left.append((soft_plate("Gear_KneeCapL", FC, oct_outline(0.0, -0.03, 54.0, 0.15), 0.11, KVC, res=0.6, offset=4.7, thick=1.1,
                        rnd=0.4, material="M_Guard_Hard",
                        offset_fn=lambda u, v: 0.8 * max(0.0, 1.0 - (u / 54.0) ** 2 - ((v + 0.03) / 0.15) ** 2)), "Gear_KneeCapR"))
left.append((band("Gear_KneeStrapL0", FTL, 0.8, 0.84, 2.2, 0.35), "Gear_KneeStrapR0"))
left.append((band("Gear_KneeStrapL1", FC, 0.2, 0.24, 2.15, 0.35), "Gear_KneeStrapR1"))

# ---------------------------------------------------------------- combat boots: upper, sole and laces
bs = body_smooth()
bm = bmesh.new()
bm.from_mesh(bs.data)
bm.transform(bs.matrix_world)
kill = [f for f in bm.faces if not (f.calc_center_median().z < BOOT_TOP and f.calc_center_median().x > 2.0)]
bmesh.ops.delete(bm, geom=kill, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.normal_update()
for v in bm.verts:
    v.co += v.normal * 1.3
foot2d = [Vector((v.co.x, v.co.y)) for v in bm.verts if v.co.z < 3.2]
for v in bm.verts:
    v.co.z = max(v.co.z, 2.3)
boot = new_obj("Gear_BootL", bm, GEAR, ["M_Guard_Gear"])
add_mod(boot, 'SOLIDIFY', thickness=0.6, offset=-1.0, use_even_offset=True)
b = add_mod(boot, 'BEVEL', width=0.2, segments=1, limit_method='ANGLE')
apply_mods(boot)
smooth(boot, 45)
left.append((boot, "Gear_BootR"))
hull = [foot2d[i] for i in mgeo.convex_hull_2d(foot2d)]
cen = sum(hull, Vector((0.0, 0.0))) / len(hull)
hull = [c + (c - cen).normalized() * 0.5 for c in hull]
bm = bmesh.new()
bot = [bm.verts.new((c.x, c.y, 0.0)) for c in hull]
tops = [bm.verts.new((c.x, c.y, 2.8)) for c in hull]
bm.faces.new(list(reversed(bot)))
bm.faces.new(tops)
for i in range(len(hull)):
    j = (i + 1) % len(hull)
    bm.faces.new((bot[i], bot[j], tops[j], tops[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
left.append((piece("Gear_SoleL", bm, collection=GEAR, material="M_Guard_Hard", bevel=0.35, segments=2, shade=40.0), "Gear_SoleR"))
bbvh = bvh_of(boot)
bm = bmesh.new()
for k in range(7):
    z = 9.0 + 2.2 * k
    hit, nrm, _i, _d = bbvh.ray_cast(Vector((FO.x, -40.0, z)), Vector((0.0, 1.0, 0.0)), 80.0)
    if hit is None:
        continue
    nrm = nrm.normalized()
    x = Vector((1.0, 0.0, 0.0))
    x = (x - nrm * x.dot(nrm)).normalized()
    y = nrm.cross(x).normalized()
    M = Matrix((x, y, nrm)).transposed().to_4x4()
    g = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(3.4, 0.7, 0.35), verts=g['verts'])
    bmesh.ops.transform(bm, matrix=Matrix.Translation(hit + nrm * 0.15) @ M, verts=g['verts'])
left.append((piece("Gear_LacesL", bm, collection=GEAR, material="M_Guard_Hard", bevel=0.08, segments=1, shade=40.0), "Gear_LacesR"))

for o, rn in left:
    mirror_copy(o, rn)
gear = [o for o in D.objects if o.name.startswith("Gear_")]
result = {"n": len(gear), "tris": sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in gear),
          "empty": [o.name for o in gear if len(o.data.vertices) == 0]}
