
# Helicopter exterior v2 (military transport): tall swept tail pylon with the tail rotor gearbox, stabilator,
# roof doghouse with two engine nacelles (intakes, side exhausts), mast, drive shaft cover, wheeled landing gear
# (main gear + tail wheel), door rails and step, door guns at the gunner windows, FLIR turret, searchlight, rescue
# hoist, IR jammer, flare dispensers, wire cutters, antennas, pitot tubes, wipers and lights.
exec(bpy.data.texts['heli_lib.py'].as_string(), globals())
heli_materials()
remove_prefix("Ext_")
SK = bvh_of(D.objects["Heli_Skin"])
GL = bvh_of(D.objects["Heli_Glass"])


def skin_y(x, z, side=-1.0):
    h, n, i, d = SK.ray_cast(Vector((x, side * 300.0, z)), Vector((0.0, -side, 0.0)), 300.0)
    return h.y if h is not None else None


def skin_z_top(x, y=0.0):
    h, n, i, d = SK.ray_cast(Vector((x, y, 600.0)), Vector((0.0, 0.0, -1.0)), 600.0)
    return h.z if h is not None else None


def skin_z_bot(x, y=0.0):
    h, n, i, d = SK.ray_cast(Vector((x, y, -100.0)), Vector((0.0, 0.0, 1.0)), 600.0)
    return h.z if h is not None else None


def side(sg):
    return 'L' if sg > 0 else 'R'


def thick(u):
    u = max(0.0, min(1.0, u))
    return (0.2969 * math.sqrt(u) - 0.1260 * u - 0.3516 * u * u + 0.2843 * u ** 3 - 0.1036 * u ** 4) / 0.06


def airfoil_bm(bm, levels, pos, seg=28):
    # levels: (s, le_x, chord, half_thickness); pos(s, x, t) -> Vector. Closed lofted airfoil with end caps.
    rings = []
    for s_, le, ch, ht in levels:
        ring = []
        for k in range(seg):
            a = 2.0 * math.pi * k / seg
            u = (1.0 - math.cos(a)) / 2.0
            tt = ht * thick(u) * (1.0 if math.sin(a) >= 0 else -1.0)
            ring.append(bm.verts.new(pos(s_, le - u * ch, tt)))
        rings.append(ring)
    for a_, b_ in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((a_[k], a_[(k + 1) % seg], b_[(k + 1) % seg], b_[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def lathe_bm(bm, center, axis, profile, seg=32):
    # profile: closed list of (radius, offset along axis)
    ax = Vector(axis).normalized()
    ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    e1 = ax.cross(ref).normalized()
    e2 = ax.cross(e1)
    rings = []
    for k in range(seg):
        a = 2.0 * math.pi * k / seg
        d = e1 * math.cos(a) + e2 * math.sin(a)
        rings.append([bm.verts.new(Vector(center) + d * r + ax * w) for r, w in profile])
    n = len(profile)
    for k in range(seg):
        a_, b_ = rings[k], rings[(k + 1) % seg]
        for j in range(n):
            bm.faces.new((a_[j], a_[(j + 1) % n], b_[(j + 1) % n], b_[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def tire(name, center, axis, r_out, r_in, w, mat="M_Heli_Dark"):
    prof = []
    rc = min(6.0, (r_out - r_in) * 0.45, w * 0.45)
    corners = [(r_out - rc, w / 2 - rc, 0.0), (r_out - rc, -w / 2 + rc, 270.0)]
    for cr, cw, a0 in corners:
        for i in range(7):
            a = math.radians(a0 + 90.0 * i / 6.0)
            prof.append((cr + rc * math.cos(a), cw + rc * math.sin(a)))
    prof = [(r, wv) for r, wv in prof]
    prof = prof + [(r_in, -w / 2 + 1.0), (r_in, w / 2 - 1.0)]
    # order the closed profile: top corner (sweeping outward), bottom corner, then the inner side
    top = [(r_out - rc + rc * math.cos(math.radians(90 - 90 * i / 6)), w / 2 - rc + rc * math.sin(math.radians(90 - 90 * i / 6))) for i in range(7)]
    bot = [(r_out - rc + rc * math.cos(math.radians(-90 * i / 6)), -w / 2 + rc + rc * math.sin(math.radians(-90 * i / 6))) for i in range(7)]
    prof = [(r_in, w / 2 - 1.0)] + top + bot + [(r_in, -w / 2 + 1.0)]
    bm = bmesh.new()
    lathe_bm(bm, center, axis, prof, seg=36)
    return new_obj(name, bm, "Body", [mat], shade=50)


# ---- tail pylon (swept, thick at the root), tail rotor gearbox, stabilator
bm = bmesh.new()
lv = []
for i in range(9):
    t = i / 8.0
    z = lerp(232.0, 432.0, t)
    lv.append((z, lerp(-814.0, -896.0, t), lerp(102.0, 70.0, t), lerp(13.0, 7.0, t)))
airfoil_bm(bm, lv, lambda s_, x, tt: Vector((x, tt, s_)), seg=32)
py = new_obj("Ext_Pylon", bm, "Body", [("M_Heli_Paint")], shade=40)
bm = bmesh.new()
box_bm(bm, Vector((-882.0, -12.0, 330.0)), (34.0, 12.0, 30.0))
gb = new_obj("Ext_TRGearbox", bm, "Body", ["M_Heli_Paint"], shade=30)
add_mod(gb, 'BEVEL', width=5.0, segments=3, limit_method='ANGLE')
apply_mods(gb)
smooth(gb, 30)
cyl("Ext_TRShaft", (-880, -17, 330), (-880, -20, 330), 4.5, "M_Heli_Metal", seg=16)
cyl("Ext_PylonCap", (-924, 0, 431), (-924, 0, 435), 6.0, "M_Heli_Dark", seg=12)
for sg in (1.0, -1.0):
    bm = bmesh.new()
    lv = []
    for i in range(5):
        t = i / 4.0
        lv.append((sg * lerp(10.0, 132.0, t), lerp(-758.0, -774.0, t), lerp(66.0, 48.0, t), lerp(4.0, 2.8, t)))
    airfoil_bm(bm, lv, lambda s_, x, tt: Vector((x, s_, 240.0 + tt + 0.02 * abs(s_))), seg=24)
    new_obj(f"Ext_Stabilator{side(sg)}", bm, "Body", ["M_Heli_Paint"], shade=40)
    box(f"Ext_StabTip{side(sg)}", (-798, sg * 133.0, 242.7), (48, 2.0, 9), "M_Heli_Paint", bevel=0.8)
# ---- roof: doghouse (transmission fairing), engine nacelles, mast, drive shaft cover
DK = [(-175.0, (14.0, 258.0, 276.0, 264.0, 2.4, 2.0)), (-130.0, (48.0, 258.0, 294.0, 266.0, 3.6, 2.0)),
      (-40.0, (64.0, 258.0, 304.0, 268.0, 4.2, 2.0)), (120.0, (66.0, 258.0, 306.0, 268.0, 4.2, 2.0)),
      (190.0, (48.0, 258.0, 294.0, 266.0, 3.4, 2.0)), (236.0, (14.0, 256.0, 274.0, 262.0, 2.4, 2.0))]
dxs = [float(x) for x in range(-175, 237, 6)]
bm, _r = loft(dxs, interp_sections(DK, dxs), 56)
new_obj("Ext_Doghouse", bm, "Body", ["M_Heli_Paint"], shade=40)
NK = [(-150.0, (20.0, 270.0, 310.0, 290.0, 2.0, 2.0)), (-120.0, (25.0, 265.0, 315.0, 290.0, 2.0, 2.0)),
      (90.0, (26.0, 264.0, 316.0, 290.0, 2.0, 2.0)), (118.0, (23.0, 267.0, 313.0, 290.0, 2.0, 2.0))]
nxs = [float(x) for x in range(-150, 119, 6)] + [118.0]
for sg in (1.0, -1.0):
    bm, _r = loft(nxs, interp_sections(NK, nxs), 40, y0=sg * 60.0)
    new_obj(f"Ext_Nacelle{side(sg)}", bm, "Body", ["M_Heli_Paint"], shade=40)
    bm = bmesh.new()
    lathe_bm(bm, (118.0, sg * 60.0, 290.0), (1, 0, 0),
             [(17.0, -6.0), (17.0, 0.5), (19.5, 3.5), (23.5, 3.0), (24.5, -1.0), (22.0, -3.0)], seg=40)
    new_obj(f"Ext_IntakeLip{side(sg)}", bm, "Body", ["M_Heli_Metal"], shade=50)
    cyl(f"Ext_IntakeCone{side(sg)}", (112.0, sg * 60.0, 290.0), (121.0, sg * 60.0, 290.0), 9.0, "M_Heli_Dark",
        r1=2.0, seg=24)
    cyl(f"Ext_IntakeBack{side(sg)}", (111.0, sg * 60.0, 290.0), (113.0, sg * 60.0, 290.0), 17.5, "M_Heli_Dark", seg=32)
    tube(f"Ext_Exhaust{side(sg)}", [(-140.0, sg * 66.0, 292.0), (-165.0, sg * 84.0, 296.0), (-182.0, sg * 104.0, 302.0)],
         lambda t: 13.0 + 3.0 * t, "M_Heli_Dark", seg=20, smooth_n=3)
    cyl(f"Ext_ExhaustLip{side(sg)}", (-181.0, sg * 103.0, 301.5), (-183.5, sg * 106.0, 302.5), 16.5, "M_Heli_Metal",
        r1=17.0, seg=24)
    for k, x in enumerate((-60.0, 40.0)):
        box(f"Ext_CowlLatch{side(sg)}{k}", (x, sg * 85.5, 292.0), (10.0, 1.2, 3.0), "M_Heli_Metal", bevel=0.4)
cyl("Ext_Mast", (0, 0, 300), (0, 0, 316), 13.5, "M_Heli_Metal", seg=28)
cyl("Ext_Swashplate", (0, 0, 308.0), (0, 0, 314.0), 27.0, "M_Heli_Dark", seg=32)
for k in range(3):
    a = math.radians(30.0 + 120.0 * k)
    cyl(f"Ext_ServoRod{k}", (24.0 * math.cos(a), 24.0 * math.sin(a), 296.0), (24.0 * math.cos(a), 24.0 * math.sin(a), 309.0), 2.2, "M_Heli_Metal", seg=8)
cyl("Ext_MastBase", (0, 0, 300), (0, 0, 309), 22.0, "M_Heli_Dark", r1=16.0, seg=28)
SKK = [(-175.0, (11.0, 258.0, 278.0, 264.0, 2.5, 2.0)), (-450.0, (10.0, 258.0, 276.0, 262.0, 2.5, 2.0)),
       (-845.0, (7.0, 254.0, 270.0, 258.0, 2.5, 2.0))]
sxs = [float(x) for x in range(-845, -174, 15)] + [-175.0]
bm, _r = loft(sxs, interp_sections(SKK, sxs), 24)
new_obj("Ext_ShaftCover", bm, "Body", ["M_Heli_Paint"], shade=40)
for i, x in enumerate((-300.0, -460.0, -620.0, -780.0)):
    box(f"Ext_ShaftHinge{i}", (x, 0, skin_z_top(x) + 12.0 if skin_z_top(x) else 274.0), (4.0, 16.0, 2.0),
        "M_Heli_Metal", bevel=0.5)
# ---- landing gear: main wheels in front of the cabin door, tail wheel under the rear fuselage
for sg in (1.0, -1.0):
    W = Vector((232.0, sg * 130.0, 30.0))
    tire(f"Ext_MainTire{side(sg)}", W, (0, 1, 0), 30.0, 15.5, 20.0)
    cyl(f"Ext_MainHub{side(sg)}", W - Vector((0, 8.5, 0)), W + Vector((0, 8.5, 0)), 15.0, "M_Heli_Metal", seg=28)
    cyl(f"Ext_MainHubCap{side(sg)}", W + Vector((0, sg * 8.5, 0)), W + Vector((0, sg * 11.0, 0)), 7.0, "M_Heli_Dark", seg=20)
    ax_in = Vector((232.0, sg * 112.0, 30.0))
    cyl(f"Ext_MainAxle{side(sg)}", ax_in, W, 4.5, "M_Heli_Metal", seg=14)
    fy = skin_y(250.0, 85.0, sg)
    fair = Vector((250.0, fy if fy else sg * 108.0, 85.0))
    box(f"Ext_GearFairing{side(sg)}", fair + Vector((0, sg * 6.0, 0)), (70.0, 20.0, 46.0), "M_Heli_Paint", bevel=9.0, segs=4)
    cyl(f"Ext_MainOleo{side(sg)}", fair + Vector((0, sg * 10.0, -10.0)), ax_in + Vector((0, 0, 8.0)), 6.5, "M_Heli_Paint", seg=16)
    cyl(f"Ext_MainPiston{side(sg)}", ax_in + Vector((2.0, 0, 26.0)), ax_in, 4.0, "M_Heli_Metal", seg=14)
    by = skin_y(180.0, 58.0, sg)
    cyl(f"Ext_DragBeam{side(sg)}", Vector((180.0, (by if by else sg * 110.0), 58.0)), ax_in + Vector((0, 0, 4.0)), 4.5,
        "M_Heli_Paint", seg=14)
zt = skin_z_bot(-515.0) or 175.0
TW = Vector((-552.0, 0.0, 17.0))
tire("Ext_TailTire", TW, (0, 1, 0), 17.0, 8.0, 12.0)
cyl("Ext_TailHub", TW - Vector((0, 5.5, 0)), TW + Vector((0, 5.5, 0)), 8.5, "M_Heli_Metal", seg=20)
for sg in (1.0, -1.0):
    cyl(f"Ext_TailFork{side(sg)}", TW + Vector((4.0, sg * 9.0, 0)), TW + Vector((10.0, sg * 9.0, 36.0)), 2.6,
        "M_Heli_Metal", seg=12)
box("Ext_TailForkTop", TW + Vector((10.0, 0, 38.0)), (10.0, 22.0, 6.0), "M_Heli_Metal", bevel=1.0)
cyl("Ext_TailOleo", TW + Vector((10.0, 0, 40.0)), Vector((-512.0, 0.0, zt + 6.0)), 6.0, "M_Heli_Paint", seg=16)
cyl("Ext_TailPiston", TW + Vector((10.0, 0, 40.0)), TW + Vector((22.0, 0, 90.0)), 3.8, "M_Heli_Metal", seg=14)
cyl("Ext_TailDrag", TW + Vector((10.0, 0, 40.0)), Vector((-610.0, 0.0, (skin_z_bot(-610.0) or 205.0) + 4.0)), 3.5,
    "M_Heli_Paint", seg=12)
# ---- door rails (right side) and the boarding step under the door
for nm, z in (("Top", 252.0), ("Bottom", 61.0)):
    ys = [skin_y(x, z) for x in (-280.0, -100.0, 60.0)]
    y = min(v for v in ys if v is not None) - 1.0
    box(f"Ext_DoorRail{nm}", (-112, y, z), (350, 3.0, 3.0), "M_Heli_Metal", bevel=0.8)
box("Ext_Step", (-25, -112, 28), (60, 18, 3), "M_Heli_Metal", bevel=0.8)
for k, x in enumerate((-48.0, -2.0)):
    box(f"Ext_StepBracket{k}", (x, -101, 34), (6, 20, 7), "M_Heli_Dark", bevel=1.0)
# ---- door guns on swing arms at the gunner windows (x 150..215)
def door_gun(sg):
    s_ = side(sg)
    wy = skin_y(182.0, 150.0, sg) or sg * 112.0
    root = Vector((182.0, wy, 152.0))
    out = Vector((182.0, wy + sg * 24.0, 152.0))
    cyl(f"Ext_GunArm{s_}", root, out, 3.2, "M_Heli_Metal", seg=12)
    box(f"Ext_GunArmPlate{s_}", root + Vector((0, sg * 1.0, 0)), (16.0, 3.0, 12.0), "M_Heli_Dark", bevel=0.6)
    cyl(f"Ext_GunPintle{s_}", out, out + Vector((0, 0, 16.0)), 2.4, "M_Heli_Metal", seg=12)
    pv = out + Vector((0, 0, 22.0))
    pitch = Matrix.Rotation(math.radians(-6.0), 3, Vector((0, sg, 0)))
    fwd = pitch @ Vector((1, 0, 0))
    up = pitch @ Vector((0, 0, 1))
    lat = Vector((0, 1, 0))
    rot = pitch
    box(f"Ext_GunCradle{s_}", pv - up * 4.0, (22.0, 10.0, 4.0), "M_Heli_Gun", bevel=0.8, rot=rot)
    box(f"Ext_GunBody{s_}", pv + fwd * 2.0, (40.0, 9.0, 11.0), "M_Heli_Gun", bevel=1.2, rot=rot)
    cyl(f"Ext_GunMotor{s_}", pv + fwd * 22.0, pv + fwd * 30.0, 5.5, "M_Heli_Gun", seg=20)
    bm = bmesh.new()
    c0 = pv + fwd * 30.0
    for k in range(6):
        a = 2.0 * math.pi * k / 6.0
        off = lat * (math.cos(a) * 3.0) + up * (math.sin(a) * 3.0)
        cyl_bm(bm, c0 + off, c0 + fwd * 58.0 + off, 1.05, seg=8)
    for d in (8.0, 40.0, 56.0):
        cyl_bm(bm, c0 + fwd * d, c0 + fwd * (d + 2.5), 4.8, seg=16)
    new_obj(f"Ext_GunBarrels{s_}", bm, "Body", ["M_Heli_Gun"], shade=40)
    for k in (-1.0, 1.0):
        cyl(f"Ext_GunGrip{s_}{'a' if k < 0 else 'b'}", pv - fwd * 18.0 + lat * (4.0 * k), pv - fwd * 18.0 + lat * (4.0 * k) + up * 11.0,
            1.6, "M_Heli_Dark", seg=10)
    box(f"Ext_GunGripBar{s_}", pv - fwd * 18.0 + up * 3.0, (3.0, 12.0, 3.0), "M_Heli_Gun", bevel=0.5, rot=rot)
    box(f"Ext_GunAmmo{s_}", out + Vector((-18.0, -sg * 14.0, 6.0)), (26.0, 14.0, 18.0), "M_Heli_Dark", bevel=1.2)
    tube(f"Ext_GunFeed{s_}", [out + Vector((-10.0, -sg * 10.0, 14.0)), pv + Vector((-6.0, -sg * 6.0, 6.0)),
                               pv + Vector((0.0, -sg * 4.0, 2.0))], 2.4, "M_Heli_Dark", seg=10, smooth_n=3)


door_gun(1.0)
door_gun(-1.0)
# ---- lights
def dome(name, p, r, axis, material, flat=0.55):
    bm = bmesh.new()
    g = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=r)
    M = Matrix.Translation(p) @ Vector((0, 0, 1)).rotation_difference(Vector(axis)).to_matrix().to_4x4() @ \
        Matrix.Diagonal((1.0, 1.0, flat, 1.0))
    bmesh.ops.transform(bm, matrix=M, verts=g['verts'])
    return new_obj(name, bm, "Body", [material], shade=60)


yl = skin_y(255.0, 150.0, 1.0)
yr = skin_y(255.0, 150.0, -1.0)
dome("Ext_NavRed", Vector((255.0, yl, 150.0)), 4.0, (0, 1, 0), "M_Heli_GlowRed")
dome("Ext_NavGreen", Vector((255.0, yr, 150.0)), 4.0, (0, -1, 0), "M_Heli_GlowGreen")
_tw = (292.0 - 232.0) / 200.0
dome("Ext_TailWhite", Vector((lerp(-814.0, -896.0, _tw) - lerp(102.0, 70.0, _tw) + 1.0, 0.0, 292.0)), 3.5, (-1, 0, 0), "M_Heli_GlowWhite", flat=0.8)
dome("Ext_BeaconTop", Vector((-150.0, 0.0, skin_z_top(-150.0, 0.0) or 290.0)), 4.5, (0, 0, 1), "M_Heli_GlowRed", flat=0.8)
dome("Ext_BeaconBelly", Vector((60.0, 0.0, 40.0)), 5.0, (0, 0, -1), "M_Heli_GlowRed", flat=0.6)
for sg in (1.0, -1.0):
    dome(f"Ext_Formation{side(sg)}", Vector((-420.0, skin_y(-420.0, 215.0, sg) or sg * 70.0, 215.0)), 3.0,
         (0, sg, 0), "M_Heli_GlowGreen", flat=0.4)
# ---- searchlight under the nose (pitched 35 deg down, like the Unreal spot light) + FLIR turret on the chin
cyl("Ext_SearchMount", (395, 0, 66), (395, 0, 50), 4.0, "M_Heli_Metal", seg=12)
d = Vector((math.cos(math.radians(35.0)), 0.0, -math.sin(math.radians(35.0))))
c0 = Vector((398.0, 0.0, 46.0))
cyl("Ext_SearchHead", c0 - d * 9.0, c0 + d * 7.0, 9.0, "M_Heli_Dark", r1=10.5, seg=24)
cyl("Ext_SearchLens", c0 + d * 7.0, c0 + d * 7.8, 9.0, "M_Heli_GlowWhite", seg=24)
fz = skin_z_bot(458.0) or 78.0
cyl("Ext_FLIRMount", (458.0, 0, fz + 4.0), (458.0, 0, fz - 8.0), 9.0, "M_Heli_Dark", seg=20)
bm = bmesh.new()
g = bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=17.0)
bmesh.ops.translate(bm, vec=(458.0, 0.0, fz - 24.0), verts=g['verts'])
new_obj("Ext_FLIRBall", bm, "Body", ["M_Heli_Paint"], shade=60)
for k, (yy, rr) in enumerate(((-6.0, 5.5), (6.5, 4.0))):
    cyl(f"Ext_FLIRWindow{k}", (472.0, yy, fz - 24.0), (475.6, yy, fz - 24.0), rr, "M_Heli_Glass", seg=20)
box("Ext_FLIRWindowFrame", (472.5, 0, fz - 24.0), (3.0, 26.0, 14.0), "M_Heli_Dark", bevel=1.0)
# ---- rescue hoist above the front of the cabin door (right side)
hy = skin_y(75.0, 262.0, -1.0) or -100.0
box("Ext_HoistBase", (75.0, hy - 2.0, 262.0), (26.0, 6.0, 18.0), "M_Heli_Dark", bevel=1.0)
box("Ext_HoistArm", (75.0, hy - 32.0, 268.0), (12.0, 60.0, 9.0), "M_Heli_Paint", bevel=1.5)
cyl("Ext_HoistDrum", (55.0, hy - 64.0, 260.0), (95.0, hy - 64.0, 260.0), 9.5, "M_Heli_Dark", seg=24)
cyl("Ext_HoistMotor", (95.0, hy - 64.0, 260.0), (104.0, hy - 64.0, 260.0), 7.0, "M_Heli_Metal", seg=20)
cyl("Ext_HoistCable", (75.0, hy - 64.0, 250.5), (75.0, hy - 64.0, 228.0), 0.5, "M_Heli_Metal", seg=6)
box("Ext_HoistHook", (75.0, hy - 64.0, 224.0), (4.0, 3.0, 8.0), "M_Heli_Metal", bevel=0.8)
# ---- IR jammer behind the doghouse, flare dispensers on the rear fuselage
jz = skin_z_top(-215.0) or 270.0
cyl("Ext_IRJamBase", (-215.0, 0, jz - 2.0), (-215.0, 0, jz + 8.0), 12.0, "M_Heli_Dark", r1=9.0, seg=24)
cyl("Ext_IRJamHead", (-215.0, 0, jz + 8.0), (-215.0, 0, jz + 26.0), 13.0, "M_Heli_Glass", seg=10)
cyl("Ext_IRJamCap", (-215.0, 0, jz + 26.0), (-215.0, 0, jz + 30.0), 13.0, "M_Heli_Dark", r1=8.0, seg=10)
for sg in (1.0, -1.0):
    fy = skin_y(-455.0, 190.0, sg) or sg * 64.0
    box(f"Ext_Flares{side(sg)}", (-455.0, fy + sg * 3.0, 190.0), (34.0, 7.0, 16.0), "M_Heli_Dark", bevel=1.0,
        rot=Matrix.Rotation(math.radians(sg * -10.0), 3, 'X'))
# ---- pitot tubes, wipers, wire cutters, antennas, cockpit step
for sg in (1.0, -1.0):
    py_ = skin_y(445.0, 140.0, sg) or sg * 50.0
    cyl(f"Ext_PitotBase{side(sg)}", (440, py_ - sg * 2.0, 140), (450, py_ + sg * 2.0, 140), 2.0, "M_Heli_Metal", seg=10)
    cyl(f"Ext_Pitot{side(sg)}", (450, py_ + sg * 2.0, 140), (474, py_ + sg * 2.0, 140), 0.9, "M_Heli_Metal", seg=8)
    h0 = GL.ray_cast(Vector((600.0, sg * 13.0, 166.0)), Vector((-1, 0, 0)), 400.0)[0]
    h1 = GL.ray_cast(Vector((600.0, sg * 19.0, 205.0)), Vector((-1, 0, 0)), 400.0)[0]
    if h0 is not None and h1 is not None:
        a, b = h0 + Vector((1.2, 0, 0)), h1 + Vector((1.2, 0, 0))
        cyl(f"Ext_Wiper{side(sg)}", a, b, 0.8, "M_Heli_Dark", seg=6)
        cyl(f"Ext_WiperPivot{side(sg)}", a - Vector((1.0, 0, 0)), a + Vector((2.0, 0, 0)), 2.0, "M_Heli_Dark", seg=10)
    sy = skin_y(300.0, 95.0, sg) or sg * 108.0
    box(f"Ext_CockpitStep{side(sg)}", (300.0, sy + sg * 2.0, 95.0), (24.0, 5.0, 3.0), "M_Heli_Metal", bevel=0.6)
wz = skin_z_top(318.0) or 255.0
box("Ext_WireCutterTop", (318.0, 0, wz + 10.0), (36.0, 2.0, 7.0), "M_Heli_Dark", bevel=0.6,
    rot=Matrix.Rotation(math.radians(-32.0), 3, 'Y'))
box("Ext_WireCutterBelly", (300.0, 0, (skin_z_bot(300.0) or 46.0) - 9.0), (34.0, 2.0, 7.0), "M_Heli_Dark", bevel=0.6,
    rot=Matrix.Rotation(math.radians(28.0), 3, 'Y'))
for k, (x, y) in enumerate(((-240.0, 45.0), (-240.0, -45.0))):
    z0 = skin_z_top(x, y) or 268.0
    cyl(f"Ext_WhipBase{k}", (x, y, z0 - 1.0), (x, y, z0 + 4.0), 2.2, "M_Heli_Dark", seg=10)
    cyl(f"Ext_Whip{k}", (x, y, z0 + 4.0), (x - 18.0, y, z0 + 62.0), 0.6, "M_Heli_Dark", seg=6)
box("Ext_BladeAntTop", (-640, 0, (skin_z_top(-640.0) or 266.0) + 12.0), (26, 2.0, 12), "M_Heli_Dark", bevel=0.6,
    rot=Matrix.Rotation(math.radians(20.0), 3, 'Y'))
box("Ext_BladeAntBelly", (-150, 0, 34), (22, 2.0, 10), "M_Heli_Dark", bevel=0.6,
    rot=Matrix.Rotation(math.radians(-20.0), 3, 'Y'))
box("Ext_BladeAntBelly2", (130, 0, 36), (18, 2.0, 8), "M_Heli_Dark", bevel=0.6,
    rot=Matrix.Rotation(math.radians(-20.0), 3, 'Y'))
parts = [o for o in D.objects if o.name.startswith("Ext_")]
result = {"n": len(parts), "tris": sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts),
          "nav_y": [round(yl, 1) if yl else None, round(yr, 1) if yr else None], "fz": fz, "zt": zt, "hy": hy, "jz": jz}
