exec(bpy.data.texts['grif_lib.py'].as_string(), globals())
for n in [o.name for o in D.objects if o.name.startswith(("Arm_", "Leg_", "Glow_Arm", "Glow_Orb", "Glow_Leg"))]:
    remove(n)


def mirror_copy(o, new_name):
    me = o.data.copy()
    me.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
    me.flip_normals()
    m = D.objects.new(new_name, me)
    for c in o.users_collection:
        c.objects.link(m)
    smooth(m, 30)
    return m


def disc_uv(u_rad, v_c, v_rad, u_c=0.0):
    def uv(s, t):
        x, y = 2 * s - 1, 2 * t - 1
        xx = x * math.sqrt(max(0.0, 1 - y * y / 2))
        yy = y * math.sqrt(max(0.0, 1 - x * x / 2))
        return u_c + u_rad * xx, v_c + v_rad * yy
    return uv


def region_uv(u0, u1, vb, vt):
    def uv(s, t):
        u = lerp(u0, u1, s)
        return u, lerp(vb(u), vt(u), t)
    return uv


left = []

UA, EL, HA = bone_pos("upperarm_l"), bone_pos("lowerarm_l"), bone_pos("hand_l")
FU = frame(UA, EL)
p_top = lambda u: -0.34 + 0.16 * (abs(u - 90.0) / 130.0) ** 2
p_bot = lambda u: 0.36 - 0.16 * (abs(u - 90.0) / 130.0) ** 2
paul = shell("Arm_PauldronL", FU, 44, 26, region_uv(-40, 220, p_top, p_bot), offset=2.3, thick=1.1,
             offset_fn=lambda s, t: 0.6 * math.sin(math.pi * t) * math.sin(math.pi * s))
uvs = [(u, 0.05 - 0.0 * u) for u in [lerp(-30, 210, i / 60) for i in range(61)]]
pts, nrms = plate_points(paul, FU, uvs)
ridge = new_obj("Arm_PauldronRidgeL", strip_bm(pts, nrms, 1.1, up=0.45, down=0.3), "Armor", ["M_Grif_ArmorEdge"])
add_mod(ridge, 'BEVEL', width=0.15, segments=2); apply_mods(ridge); smooth(ridge, 40)
pts, nrms = plate_points(paul, FU, [(50.0, 0.04)])
og, ob = orb("Glow_OrbShoulderL", pts[0] + nrms[0] * 0.2, nrms[0], radius=2.6, bezel=0.8)
left += [(paul, "Arm_PauldronR"), (ridge, "Arm_PauldronRidgeR"), (og, "Glow_OrbShoulderR"), (ob, "Glow_OrbShoulderR_Bezel")]
lame = shell("Arm_LameL", FU, 30, 6, region_uv(-10, 190, lambda u: 0.36 - 0.05 * (abs(u - 90) / 100) ** 2,
                                                 lambda u: 0.50 - 0.06 * (abs(u - 90) / 100) ** 2), offset=1.8, thick=0.8)
left.append((lame, "Arm_LameR"))
rere = shell("Arm_UpperL", FU, 30, 20, region_uv(-30, 170, lambda u: 0.54, lambda u: 0.9 - 0.06 * (abs(u - 70) / 100) ** 2),
             offset=1.4, thick=0.8)
pts, nrms = plate_points(rere, FU, zigzag(3, 9.0, 55.0, 0.56, 0.88))
z1 = glow_line(rere, pts, nrms, 1.0, "Glow_ArmUpperL", "M_Grif_GlowOrange", depth=0.35)
smooth(rere, 30)
left += [(rere, "Arm_UpperR"), (z1, "Glow_ArmUpperR")]
tip = ((EL - UA).normalized() - (HA - EL).normalized()).normalized()
FE = frame(EL, HA, front=tip)
elb = shell("Arm_ElbowL", FE, 20, 16, disc_uv(70.0, -0.02, 0.13), offset=1.7, thick=0.9,
            offset_fn=lambda s, t: 0.7 * (1 - ((2 * s - 1) ** 2 + (2 * t - 1) ** 2) / 2))
left.append((elb, "Arm_ElbowR"))
FL = frame(EL, HA)
vam = shell("Arm_ForearmL", FL, 64, 20, lambda s, t: (lerp(-180, 180, s), lerp(0.22, 0.84, t)), offset=1.0, thick=0.7,
            offset_fn=lambda s, t: 0.35 * t * t)
bm = bmesh.new(); bm.from_mesh(vam.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.08)
bm.to_mesh(vam.data); bm.free()
pts, nrms = plate_points(vam, FL, zigzag(3, 10.0, 60.0, 0.24, 0.82))
z2 = glow_line(vam, pts, nrms, 1.0, "Glow_ArmForeL", "M_Grif_GlowOrange", depth=0.35)
smooth(vam, 30)
left += [(vam, "Arm_ForearmR"), (z2, "Glow_ArmForeR")]
KN = bone_pos("middle_01_l")
FH = frame(HA, KN)
hand = shell("Arm_HandL", FH, 16, 12, region_uv(35, 145, lambda u: 0.05, lambda u: 0.95), offset=0.9, thick=0.6,
             bevel=0.2, offset_fn=lambda s, t: 0.5 * smoothstep(0.75, 1.0, t))
left.append((hand, "Arm_HandR"))

TH, CA, FO, BA = bone_pos("thigh_l"), bone_pos("calf_l"), bone_pos("foot_l"), bone_pos("ball_l")
FT = frame(TH, CA)
cuis = shell("Leg_ThighL", FT, 36, 30, region_uv(-48, 100, lambda u: 0.30 - 0.12 * (u + 48) / 148, lambda u: 0.76),
             offset=1.5, thick=0.9, offset_fn=lambda s, t: 0.4 * math.sin(math.pi * s))
for vl in (0.5, 0.66):
    pts, nrms = plate_points(cuis, FT, [(u, vl) for u in [lerp(-45, 110, i / 30) for i in range(31)]])
    boolean(cuis, new_obj("PanelCut", strip_bm(pts, nrms, 0.3, up=2.0, down=0.3)))
smooth(cuis, 30)
left.append((cuis, "Leg_ThighR"))
FC = frame(CA, FO)
knee = shell("Leg_KneeL", FC, 22, 18, disc_uv(72.0, -0.02, 0.12), offset=1.9, thick=1.0,
             offset_fn=lambda s, t: 0.9 * (1 - ((2 * s - 1) ** 2 + (2 * t - 1) ** 2) / 2))
pts, nrms = plate_points(knee, FC, [(0.0, -0.02)])
kg, kb = orb("Glow_OrbKneeL", pts[0] + nrms[0] * 0.15, nrms[0], radius=2.3, bezel=0.75)
left += [(knee, "Leg_KneeR"), (kg, "Glow_OrbKneeR"), (kb, "Glow_OrbKneeR_Bezel")]
grv = shell("Leg_ShinL", FC, 30, 28, region_uv(-85, 85, lambda u: 0.15 + 0.03 * (abs(u) / 85) ** 2, lambda u: 0.82),
            offset=1.4, thick=0.9, offset_fn=lambda s, t: 0.8 * max(0.0, 1 - abs(s - 0.5) / 0.12))
left.append((grv, "Leg_ShinR"))
calfb = shell("Leg_CalfL", FC, 24, 20, region_uv(115, 245, lambda u: 0.2, lambda u: 0.62), offset=1.3, thick=0.8)
left.append((calfb, "Leg_CalfR"))

bs = body_smooth()
bm = bmesh.new(); bm.from_mesh(bs.data)
bm.transform(bs.matrix_world)
kill = [f for f in bm.faces if not (f.calc_center_median().z < 15.5 and f.calc_center_median().x > 2.0)]
bmesh.ops.delete(bm, geom=kill, context='FACES')
bm.normal_update()
for v in bm.verts:
    v.co += v.normal * 1.0
boot = new_obj("Leg_BootL", bm, "Armor", ["M_Grif_Armor"])
add_mod(boot, 'SOLIDIFY', thickness=0.7, offset=-1.0, use_even_offset=True)
b = add_mod(boot, 'BEVEL', width=0.2, segments=2, limit_method='ANGLE')
apply_mods(boot)
smooth(boot, 40)
left.append((boot, "Leg_BootR"))
FF = frame(FO, Vector((BA.x + 0.6, BA.y - 7.0, 2.8)), front=(0, 0, 1))

for o, rn in left:
    mirror_copy(o, rn)
