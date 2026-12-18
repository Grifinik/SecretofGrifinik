# Elite villain guard, part 2: arms and legs. Big faceted hex pauldrons in two layers with a panel, faceted arm plates,
# elbow caps, forearm bracers with a wrist module, thigh front + side plates, hex knee caps, shin guards, armored boots.
exec(bpy.data.texts['elite_lib.py'].as_string(), globals())
elite_materials()
for n in [o.name for o in D.objects if o.name.startswith("EL_")]:
    remove(n)
left = []

# ---------------------------------------------------------------- arms
UA, EL, HA = bone_pos("upperarm_l"), bone_pos("lowerarm_l"), bone_pos("hand_l")
FU = frame(UA, EL)
KVA = (EL - UA).length
pa = hard("EL_PauldronL", FU, oct_outline(90.0, 0.0, 120.0, 0.36, k=6, rot=0.0), 0.096, KVA, res=0.7, offset=5.0, thick=2.0,
          chamfer=0.5, material=A, offset_fn=roof(90.0, 120.0, 0.0, 0.36, hu=1.5, hv=0.7),
          creases=[((90.0, -0.32), (90.0, 0.32)), ((-29.0, 0.0), (209.0, 0.0))])
gl = el_line(pa, FU, line_uv((16.0, 0.08), (22.0, 0.2), 3), "EL_GlowPauldronL", width=0.36)
p, n = on_surface(pa, FU, 112.0, -0.1)
xa = (FU[2] - n * FU[2].dot(n)).normalized()
box_part("EL_PauldronPanelL", p + n * 0.25, xa, n, (6.5, 4.5, 0.6), material=T, chamfer=0.15)
left += [(pa, "EL_PauldronR"), (gl, "EL_GlowPauldronR"), (D.objects["EL_PauldronPanelL"], "EL_PauldronPanelR")]
pl = hard("EL_PauldronLowL", FU, [(2.0, 0.26), (178.0, 0.26), (168.0, 0.58), (12.0, 0.58)], 0.096, KVA, res=0.7, offset=3.9,
          thick=1.5, chamfer=0.4, material=A, offset_fn=roof(90.0, 90.0, hu=0.7), creases=[((90.0, 0.26), (90.0, 0.58))])
gl = el_line(pl, FU, line_uv((60.0, 0.5), (74.0, 0.5), 3), "EL_GlowArmL", width=0.34)
left += [(pl, "EL_PauldronLowR"), (gl, "EL_GlowArmR")]
left.append((hard("EL_BicepL", FU, rrect(30.0, 150.0, 0.62, 0.88, 8.0, 0.04), 0.096, KVA, res=0.6, offset=2.4, thick=1.1,
                  chamfer=0.3, material=A, offset_fn=roof(90.0, 60.0, hu=0.4), creases=[((90.0, 0.62), (90.0, 0.88))]), "EL_BicepR"))
tip = ((EL - UA).normalized() - (HA - EL).normalized())
tip = tip.normalized() if tip.length > 1e-3 else Vector((0.0, 1.0, 0.0))
FE = frame(EL, HA, front=tip)
KVF = (HA - EL).length
left.append((hard("EL_ElbowL", FE, oct_outline(0.0, -0.02, 60.0, 0.19, k=6, rot=0.0), 0.085, KVF, res=0.5, offset=3.3, thick=1.4,
                  chamfer=0.4, material=A, offset_fn=roof(0.0, 60.0, -0.02, 0.19, hu=0.5, hv=0.5),
                  creases=[((0.0, -0.2), (0.0, 0.16)), ((-60.0, -0.02), (60.0, -0.02))]), "EL_ElbowR"))
FL = frame(EL, HA)
br = hard("EL_BracerL", FL, rrect(-155.0, 155.0, 0.17, 0.88, 12.0, 0.04), 0.085, KVF, res=0.6, offset=2.6, thick=1.3, chamfer=0.4,
          material=A, offset_fn=roof(90.0, 65.0, hu=0.6), creases=[((90.0, 0.17), (90.0, 0.88))])
gl = el_line(br, FL, line_uv((62.0, 0.26), (62.0, 0.38), 3), "EL_GlowBracerL", width=0.34)
p, n = on_surface(br, FL, 90.0, 0.62)
xa = (FL[2] - n * FL[2].dot(n)).normalized()
box_part("EL_WristModL", p + n * 0.8, n.cross(xa).normalized(), n, (4.6, 6.5, 1.6), material=T, chamfer=0.35)
box_part("EL_WristLightL", p + n * 1.65 + xa * 2.2, n.cross(xa).normalized(), n, (2.6, 0.45, 0.3), material=R, chamfer=0.06)
left += [(br, "EL_BracerR"), (gl, "EL_GlowBracerR"), (D.objects["EL_WristModL"], "EL_WristModR"),
         (D.objects["EL_WristLightL"], "EL_WristLightR")]
KN = bone_pos("middle_01_l")
FH = frame(HA, KN)
left.append((hard("EL_HandPlateL", FH, rrect(50.0, 130.0, 0.18, 0.55, 10.0, 0.05), 0.07, (KN - HA).length, res=0.4, offset=1.1,
                  thick=0.7, chamfer=0.2, material=A), "EL_HandPlateR"))
left.append((hard("EL_KnuckleL", FH, rrect(45.0, 135.0, 0.62, 0.93, 10.0, 0.05), 0.07, (KN - HA).length, res=0.4, offset=1.0,
                  thick=0.7, chamfer=0.2, material=A), "EL_KnuckleR"))

# ---------------------------------------------------------------- legs
THL, CAL, FO = bone_pos("thigh_l"), bone_pos("calf_l"), bone_pos("foot_l")
FTL = frame(THL, CAL)
KVL = (CAL - THL).length
left.append((hard("EL_ThighL", FTL, [(-42.0, 0.14), (70.0, 0.12), (80.0, 0.3), (70.0, 0.64), (-10.0, 0.68), (-46.0, 0.42)], 0.14,
                  KVL, res=0.8, offset=2.8, thick=1.4, chamfer=0.4, material=A, offset_fn=roof(14.0, 60.0, hu=0.6),
                  creases=[((14.0, 0.13), (14.0, 0.66))]), "EL_ThighR"))
ts = hard("EL_ThighSideL", FTL, [(66.0, 0.1), (124.0, 0.14), (128.0, 0.46), (112.0, 0.6), (70.0, 0.52)], 0.14, KVL, res=0.8,
          offset=3.5, thick=1.3, chamfer=0.4, material=A, offset_fn=roof(97.0, 32.0, hu=0.45), creases=[((97.0, 0.11), (97.0, 0.56))])
gl = el_line(ts, FTL, line_uv((106.0, 0.2), (106.0, 0.31), 3), "EL_GlowThighL", width=0.36)
left += [(ts, "EL_ThighSideR"), (gl, "EL_GlowThighR")]
FC = frame(CAL, FO)
KVC = (FO - CAL).length
left.append((hard("EL_KneeL", FC, oct_outline(0.0, -0.02, 68.0, 0.19, k=6, rot=0.0), 0.11, KVC, res=0.6, offset=3.6, thick=1.5,
                  chamfer=0.45, material=A, offset_fn=roof(0.0, 68.0, -0.02, 0.19, hu=0.6, hv=0.6),
                  creases=[((0.0, -0.2), (0.0, 0.16)), ((-68.0, -0.02), (68.0, -0.02))]), "EL_KneeR"))
sh = hard("EL_ShinL", FC, [(-72.0, 0.18), (72.0, 0.18), (80.0, 0.32), (66.0, 0.8), (0.0, 0.88), (-66.0, 0.8), (-80.0, 0.32)], 0.11,
          KVC, res=0.7, offset=2.9, thick=1.4, chamfer=0.4, material=A, offset_fn=roof(0.0, 72.0, hu=0.8),
          creases=[((0.0, 0.18), (0.0, 0.88))])
gl = el_line(sh, FC, line_uv((46.0, 0.3), (44.0, 0.42), 3), "EL_GlowShinL", width=0.34)
left += [(sh, "EL_ShinR"), (gl, "EL_GlowShinR")]
left.append((hard("EL_CalfL", FC, rrect(130.0, 230.0, 0.24, 0.62, 10.0, 0.04), 0.11, KVC, res=0.7, offset=2.4, thick=1.1, chamfer=0.3,
                  material=A, offset_fn=roof(180.0, 50.0, hu=0.35), creases=[((180.0, 0.24), (180.0, 0.62))]), "EL_CalfR"))

# boots: upper (dark), heavier sole (hard)
bs = body_smooth()
bm = bmesh.new()
bm.from_mesh(bs.data)
bm.transform(bs.matrix_world)
kill = [f for f in bm.faces if not (f.calc_center_median().z < BOOT_TOP and f.calc_center_median().x > 2.0)]
bmesh.ops.delete(bm, geom=kill, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.normal_update()
for v in bm.verts:
    v.co += v.normal * 1.5
foot2d = [Vector((v.co.x, v.co.y)) for v in bm.verts if v.co.z < 3.2]
for v in bm.verts:
    v.co.z = max(v.co.z, 3.0)
boot = new_obj("EL_BootL", bm, GEAR, [G])
add_mod(boot, 'SOLIDIFY', thickness=0.6, offset=-1.0, use_even_offset=True)
add_mod(boot, 'BEVEL', width=0.2, segments=1, limit_method='ANGLE')
apply_mods(boot)
smooth(boot, 45)
left.append((boot, "EL_BootR"))
hull = [foot2d[i] for i in mgeo.convex_hull_2d(foot2d)]
cen = sum(hull, Vector((0.0, 0.0))) / len(hull)
hull = [c + (c - cen).normalized() * 0.7 for c in hull]
bm = bmesh.new()
bot = [bm.verts.new((c.x, c.y, 0.0)) for c in hull]
tops = [bm.verts.new((c.x, c.y, 3.5)) for c in hull]
bm.faces.new(list(reversed(bot)))
bm.faces.new(tops)
for i in range(len(hull)):
    j = (i + 1) % len(hull)
    bm.faces.new((bot[i], bot[j], tops[j], tops[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
left.append((piece("EL_SoleL", bm, collection=GEAR, material=A, bevel=0.45, segments=2, shade=40.0), "EL_SoleR"))

for o, rn in left:
    if o is not None:
        mirror_copy(o, rn)
swap_mats(("EL_",))
el = [o for o in D.objects if o.name.startswith("EL_")]
result = {"n": len(el), "tris": sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in el),
          "empty": [o.name for o in el if len(o.data.vertices) == 0]}
