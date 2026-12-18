# Villain soldier armor, part 2: arms and legs. Layered angular pauldrons, arm plates, elbow caps, forearm bracers,
# knuckles, thigh plates, knee caps, shin guards, boots and a right thigh holster, with red light strips.
exec(bpy.data.texts['villain_lib.py'].as_string(), globals())
vil_materials()
for n in [o.name for o in D.objects if o.name.startswith("VL_")]:
    remove(n)
G, A, T, R = "M_Vil_Gear", "M_Vil_Armor", "M_Vil_Trim", "M_Vil_Glow"
left = []

# ---------------------------------------------------------------- arms
UA, EL, HA = bone_pos("upperarm_l"), bone_pos("lowerarm_l"), bone_pos("hand_l")
FU = frame(UA, EL)
KVA = (EL - UA).length
pa = hard("VL_PauldronL", FU, [(-34.0, -0.04), (-16.0, -0.26), (20.0, -0.34), (160.0, -0.34), (196.0, -0.26), (214.0, -0.04),
                              (192.0, 0.3), (120.0, 0.36), (60.0, 0.36), (-12.0, 0.3)], 0.096, KVA, res=0.7, offset=4.4,
          thick=1.8, chamfer=0.45, offset_fn=lambda u, v: 1.3 * max(0.0, 1.0 - abs(u - 90.0) / 75.0),
          creases=[((90.0, -0.34), (90.0, 0.36))])
gl = red_line(pa, FU, line_uv((22.0, -0.12), (30.0, 0.22), 6), "VL_GlowPauldronL", width=0.5)
left += [(pa, "VL_PauldronR"), (gl, "VL_GlowPauldronR")]
pl = hard("VL_PauldronLowL", FU, [(8.0, 0.24), (172.0, 0.24), (162.0, 0.54), (18.0, 0.54)], 0.096, KVA, res=0.7, offset=3.3,
          thick=1.3, chamfer=0.35, offset_fn=lambda u, v: 0.6 * max(0.0, 1.0 - abs(u - 90.0) / 80.0))
gl = red_line(pl, FU, line_uv((58.0, 0.45), (122.0, 0.45), 10), "VL_GlowArmL", width=0.45)
left += [(pl, "VL_PauldronLowR"), (gl, "VL_GlowArmR")]
left.append((hard("VL_BicepL", FU, rrect(40.0, 140.0, 0.6, 0.86, 8.0, 0.04), 0.096, KVA, res=0.6, offset=2.1, thick=1.0,
                  chamfer=0.3), "VL_BicepR"))
tip = ((EL - UA).normalized() - (HA - EL).normalized())
tip = tip.normalized() if tip.length > 1e-3 else Vector((0.0, 1.0, 0.0))
FE = frame(EL, HA, front=tip)
KVF = (HA - EL).length
left.append((hard("VL_ElbowL", FE, oct_outline(0.0, -0.02, 54.0, 0.17, k=6, rot=0.0), 0.085, KVF, res=0.5, offset=3.0, thick=1.3,
                  chamfer=0.35, offset_fn=lambda u, v: 0.7 * max(0.0, 1.0 - (u / 54.0) ** 2 - ((v + 0.02) / 0.17) ** 2)),
             "VL_ElbowR"))
FL = frame(EL, HA)
br = hard("VL_BracerL", FL, rrect(-150.0, 150.0, 0.2, 0.86, 12.0, 0.04), 0.085, KVF, res=0.6, offset=2.2, thick=1.1,
          chamfer=0.35, offset_fn=lambda u, v: 0.5 * max(0.0, 1.0 - abs(u - 90.0) / 60.0), creases=[((90.0, 0.2), (90.0, 0.86))])
gl = red_line(br, FL, line_uv((70.0, 0.32), (70.0, 0.76), 8), "VL_GlowBracerL", width=0.45)
left += [(br, "VL_BracerR"), (gl, "VL_GlowBracerR")]
KN = bone_pos("middle_01_l")
FH = frame(HA, KN)
left.append((hard("VL_HandPlateL", FH, rrect(50.0, 130.0, 0.18, 0.55, 10.0, 0.05), 0.07, (KN - HA).length, res=0.4, offset=1.1,
                  thick=0.7, chamfer=0.2), "VL_HandPlateR"))
left.append((hard("VL_KnuckleL", FH, rrect(45.0, 135.0, 0.62, 0.93, 10.0, 0.05), 0.07, (KN - HA).length, res=0.4, offset=1.0,
                  thick=0.7, chamfer=0.2), "VL_KnuckleR"))

# ---------------------------------------------------------------- legs
THL, CAL, FO = bone_pos("thigh_l"), bone_pos("calf_l"), bone_pos("foot_l")
FTL = frame(THL, CAL)
KVL = (CAL - THL).length
th = hard("VL_ThighL", FTL, [(-36.0, 0.14), (100.0, 0.12), (112.0, 0.3), (98.0, 0.62), (-6.0, 0.66), (-40.0, 0.42)], 0.14, KVL,
          res=0.8, offset=2.5, thick=1.2, chamfer=0.35, offset_fn=lambda u, v: 0.6 * max(0.0, 1.0 - abs(u - 35.0) / 70.0),
          creases=[((35.0, 0.13), (35.0, 0.64))])
gl = red_line(th, FTL, line_uv((88.0, 0.22), (84.0, 0.52), 8), "VL_GlowThighL", width=0.5)
left += [(th, "VL_ThighR"), (gl, "VL_GlowThighR")]
FC = frame(CAL, FO)
KVC = (FO - CAL).length
left.append((hard("VL_KneeL", FC, oct_outline(0.0, -0.02, 62.0, 0.17, k=6, rot=0.0), 0.11, KVC, res=0.6, offset=3.3, thick=1.4,
                  chamfer=0.4, offset_fn=lambda u, v: 0.9 * max(0.0, 1.0 - (u / 62.0) ** 2 - ((v + 0.02) / 0.17) ** 2)),
             "VL_KneeR"))
sh = hard("VL_ShinL", FC, [(-64.0, 0.17), (64.0, 0.17), (72.0, 0.3), (60.0, 0.74), (0.0, 0.8), (-60.0, 0.74), (-72.0, 0.3)], 0.11,
          KVC, res=0.7, offset=2.7, thick=1.3, chamfer=0.4, offset_fn=lambda u, v: 0.7 * max(0.0, 1.0 - abs(u) / 64.0),
          creases=[((0.0, 0.17), (0.0, 0.8))])
gl = red_line(sh, FC, line_uv((50.0, 0.3), (44.0, 0.62), 8), "VL_GlowShinL", width=0.45)
left += [(sh, "VL_ShinR"), (gl, "VL_GlowShinR")]
left.append((band("VL_ShinStrapL", FC, 0.5, 0.54, 2.0, 0.35, material=G), "VL_ShinStrapR"))

# boots: upper (dark), sole (hard)
bs = body_smooth()
bm = bmesh.new()
bm.from_mesh(bs.data)
bm.transform(bs.matrix_world)
kill = [f for f in bm.faces if not (f.calc_center_median().z < BOOT_TOP and f.calc_center_median().x > 2.0)]
bmesh.ops.delete(bm, geom=kill, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.normal_update()
for v in bm.verts:
    v.co += v.normal * 1.4
foot2d = [Vector((v.co.x, v.co.y)) for v in bm.verts if v.co.z < 3.2]
for v in bm.verts:
    v.co.z = max(v.co.z, 2.6)
boot = new_obj("VL_BootL", bm, GEAR, [G])
add_mod(boot, 'SOLIDIFY', thickness=0.6, offset=-1.0, use_even_offset=True)
add_mod(boot, 'BEVEL', width=0.2, segments=1, limit_method='ANGLE')
apply_mods(boot)
smooth(boot, 45)
left.append((boot, "VL_BootR"))
hull = [foot2d[i] for i in mgeo.convex_hull_2d(foot2d)]
cen = sum(hull, Vector((0.0, 0.0))) / len(hull)
hull = [c + (c - cen).normalized() * 0.6 for c in hull]
bm = bmesh.new()
bot = [bm.verts.new((c.x, c.y, 0.0)) for c in hull]
tops = [bm.verts.new((c.x, c.y, 3.1)) for c in hull]
bm.faces.new(list(reversed(bot)))
bm.faces.new(tops)
for i in range(len(hull)):
    j = (i + 1) % len(hull)
    bm.faces.new((bot[i], bot[j], tops[j], tops[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
left.append((piece("VL_SoleL", bm, collection=GEAR, material=A, bevel=0.4, segments=2, shade=40.0), "VL_SoleR"))
# right thigh holster
THR, CAR = bone_pos("thigh_r"), bone_pos("calf_r")
FTR = frame(THR, CAR)
KVT = (CAR - THR).length
plat = soft_plate("VL_HolsterPlatform", FTR, rrect(-118.0, -66.0, 0.3, 0.62, 8.0, 0.04), 0.14, KVT, res=0.8, offset=3.8,
                  thick=0.9, rnd=0.3, material=G)
p, n = on_surface(plat, FTR, -92.0, 0.47)
wl = FTR[2]
tg = n.cross(wl).normalized()
box_part("VL_Holster", p + n * 2.4, tg, n, (6.4, 16.0, 4.6), material=A, chamfer=0.6)
box_part("VL_PistolGrip", p + n * 2.6 - wl * 9.6, tg, n, (2.9, 5.4, 3.0), material=T, chamfer=0.5)
box_part("VL_HolsterLight", p + n * 4.75 + wl * 3.0, tg, n, (0.6, 5.0, 0.3), material=R, chamfer=0.08)
band("VL_ThighStrapR0", FTR, 0.36, 0.41, 3.5, 0.4, material=G)
band("VL_ThighStrapR1", FTR, 0.56, 0.61, 3.5, 0.4, material=G)

for o, rn in left:
    mirror_copy(o, rn)
SWAP = {"M_Guard_Gear": G, "M_Guard_Hard": A, "M_Guard_Metal": T, "M_Guard_Uniform": "M_Vil_Suit"}
for o in D.objects:
    if o.name.startswith("VL_") and o.type == 'MESH':
        for i, m in enumerate(o.data.materials):
            if m and m.name in SWAP:
                o.data.materials[i] = mat(SWAP[m.name])
vl = [o for o in D.objects if o.name.startswith("VL_")]
result = {"n": len(vl), "tris": sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in vl),
          "empty": [o.name for o in vl if len(o.data.vertices) == 0]}
