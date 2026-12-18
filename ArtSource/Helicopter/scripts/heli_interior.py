
# Helicopter interior: floor, rear bulkhead, troop benches (left bench for the squad, short bench behind the door,
# the player's jump seat by the door on a grab pole), ceiling ribs, grab rails, red cabin lights, cockpit (2 seats,
# instrument panel with screens, glare shield, center console, sticks, overhead console), fire extinguisher.
# Seat spots follow build_offshore.py (Blender y = -Unreal y): SEATS x -170..130 on the left bench (+Y),
# KADE_SEAT (-170, -62), the player's seat (-40, -40), eye height 152.
exec(bpy.data.texts['heli_lib.py'].as_string(), globals())
heli_materials()
pbr("M_Heli_Red", (0.45, 0.03, 0.02), 0.0, 0.45)
remove_prefix("Int_")
SK = bvh_of(D.objects["Heli_Skin"])
FLOOR = 55.0


def inner_hit(o, d, maxd=400.0):
    h, n, i, dist = SK.ray_cast(Vector(o), Vector(d).normalized(), maxd)
    return h


def section_inner(x, zc=155.0, n=72, zmin=FLOOR, inset=0.5):
    pts = []
    for k in range(n + 1):
        a = -math.pi / 2.0 + 2.0 * math.pi * k / n
        d = Vector((0.0, math.cos(a), math.sin(a)))
        o = Vector((x, 0.0, zc))
        h = inner_hit(o, d)
        if h is None:
            continue
        p = h - d * inset
        if p.z < zmin:
            if d.z >= -1e-6:
                continue
            p = o + d * ((zmin - zc) / d.z)
        pts.append(p)
    return pts


# ---- floor plate
half = []
for x in range(-228, 366, 6):
    h = inner_hit((x, 0.0, FLOOR + 1.5), (0, 1, 0))
    if h is not None and h.y > 20.0:
        half.append((float(x), h.y - 0.6))
outline = [(x, y) for x, y in half] + [(x, -y) for x, y in reversed(half)]
bm = bmesh.new()
extrude_profile_bm(bm, outline, 5.0, 'Z', offset=FLOOR - 2.5)
new_obj("Int_Floor", bm, "Interior", ["M_Heli_Floor"], shade=30)
# ---- rear bulkhead at x -228
pts = section_inner(-228.0)
pts = [p for p in pts if p.z >= FLOOR - 0.01]
bm = bmesh.new()
vs = [bm.verts.new(p) for p in pts]
f = bm.faces.new(vs)
bmesh.ops.recalc_face_normals(bm, faces=[f])
o = new_obj("Int_Bulkhead", bm, "Interior", ["M_Heli_Interior"], shade=30)
add_mod(o, 'SOLIDIFY', thickness=3.0, offset=0.0)
apply_mods(o)
# ---- left troop bench (+Y): 5 seats, canvas pans and backs, tube frame, harness straps
SEATX = [-170.0, -95.0, -20.0, 55.0, 130.0]
parts = []
bm = bmesh.new()
for x in SEATX:
    box_bm(bm, Vector((x, 78.0, 92.5)), (66.0, 42.0, 4.0))
    box_bm(bm, Vector((x, 103.0, 138.0)), (62.0, 3.0, 62.0))
o = new_obj("Int_BenchL_Canvas", bm, "Interior", ["M_Heli_Seat"], shade=30)
add_mod(o, 'BEVEL', width=1.2, segments=2, limit_method='ANGLE')
apply_mods(o)
bm = bmesh.new()
tube_bm(bm, [(-207, 57, 90), (167, 57, 90)], 1.8, 10)
tube_bm(bm, [(-207, 100, 92), (167, 100, 92)], 1.8, 10)
tube_bm(bm, [(-207, 105, 170), (167, 105, 170)], 1.6, 10)
for xb in (-207.5, -132.5, -57.5, 17.5, 92.5, 167.5):
    tube_bm(bm, [(xb, 58, 90), (xb, 62, FLOOR)], 1.6, 8)
    tube_bm(bm, [(xb, 102, 92), (xb, 105, 170)], 1.4, 8)
o = new_obj("Int_BenchL_Frame", bm, "Interior", ["M_Heli_Metal"], shade=40)
bm = bmesh.new()
for x in SEATX:
    for dx in (-13.0, 13.0):
        box_bm(bm, Vector((x + dx, 101.0, 140.0)), (4.0, 0.8, 58.0))
    box_bm(bm, Vector((x, 70.0, 95.6)), (5.0, 4.0, 1.2))
new_obj("Int_BenchL_Straps", bm, "Interior", ["M_Heli_Dark"], shade=30)
# ---- short bench behind the door (-Y), Kade's seat at x -170
bm = bmesh.new()
box_bm(bm, Vector((-172.0, -78.0, 92.5)), (100.0, 42.0, 4.0))
box_bm(bm, Vector((-172.0, -103.0, 138.0)), (96.0, 3.0, 62.0))
o = new_obj("Int_BenchR_Canvas", bm, "Interior", ["M_Heli_Seat"], shade=30)
add_mod(o, 'BEVEL', width=1.2, segments=2, limit_method='ANGLE')
apply_mods(o)
bm = bmesh.new()
tube_bm(bm, [(-224, -57, 90), (-120, -57, 90)], 1.8, 10)
tube_bm(bm, [(-224, -100, 92), (-120, -100, 92)], 1.8, 10)
tube_bm(bm, [(-224, -105, 170), (-120, -105, 170)], 1.6, 10)
for xb in (-222.0, -122.0):
    tube_bm(bm, [(xb, -58, 90), (xb, -62, FLOOR)], 1.6, 8)
    tube_bm(bm, [(xb, -102, 92), (xb, -105, 170)], 1.4, 8)
new_obj("Int_BenchR_Frame", bm, "Interior", ["M_Heli_Metal"], shade=40)
# ---- the player's jump seat by the open door: faces the door (-Y), hung on a floor-to-roof grab pole
roof0 = inner_hit((-40.0, -12.0, 150.0), (0, 0, 1))
rz = roof0.z if roof0 is not None else 266.0
cyl("Int_Pole", (-40.0, -11.0, FLOOR), (-40.0, -11.0, rz), 2.5, "M_Heli_Metal", collection="Interior", seg=16)
bm = bmesh.new()
box_bm(bm, Vector((-40.0, -36.0, 92.5)), (58.0, 40.0, 4.0))
box_bm(bm, Vector((-40.0, -15.0, 135.0)), (56.0, 3.0, 56.0))
o = new_obj("Int_JumpSeat_Canvas", bm, "Interior", ["M_Heli_Seat"], shade=30)
add_mod(o, 'BEVEL', width=1.2, segments=2, limit_method='ANGLE')
apply_mods(o)
bm = bmesh.new()
tube_bm(bm, [(-69, -14, 92), (-69, -56, 91), (-11, -56, 91), (-11, -14, 92)], 1.6, 8, caps=True)
for xb in (-67.0, -13.0):
    tube_bm(bm, [(xb, -54, 90), (xb, -50, FLOOR)], 1.5, 8)
    tube_bm(bm, [(xb, -13, 92), (xb, -13, 164)], 1.4, 8)
tube_bm(bm, [(-67, -13, 164), (-13, -13, 164)], 1.4, 8)
new_obj("Int_JumpSeat_Frame", bm, "Interior", ["M_Heli_Metal"], shade=40)
# ---- ceiling ribs, grab rails, red cabin lights
bm = bmesh.new()
for x in (-200.0, -140.0, -80.0, -20.0, 40.0, 100.0, 160.0, 220.0):
    arc = [p for p in section_inner(x, inset=1.8) if p.z > 238.0]
    arc.sort(key=lambda p: -p.y)
    if len(arc) > 2:
        tube_bm(bm, arc, 2.2, 6)
new_obj("Int_Ribs", bm, "Interior", ["M_Heli_Interior"], shade=40)
bm = bmesh.new()
for sg in (1.0, -1.0):
    h = inner_hit((0.0, sg * 45.0, 150.0), (0, 0, 1))
    z = (h.z if h is not None else 264.0) - 9.0
    tube_bm(bm, [(-205, sg * 45, z), (205, sg * 45, z)], 1.4, 10)
    for x in (-200.0, -100.0, 0.0, 100.0, 200.0):
        tube_bm(bm, [(x, sg * 45, z), (x, sg * 45, z + 9.5)], 1.0, 8)
new_obj("Int_GrabRails", bm, "Interior", ["M_Heli_Metal"], shade=40)
for i, x in enumerate((-120.0, 0.0, 120.0)):
    h = inner_hit((x, 0.0, 150.0), (0, 0, 1))
    z = h.z if h is not None else 266.0
    box(f"Int_LampHousing{i}", (x, 0.0, z - 2.0), (30.0, 14.0, 4.0), "M_Heli_Dark", collection="Interior", bevel=0.8)
    box(f"Int_LampLens{i}", (x, 0.0, z - 4.2), (24.0, 9.0, 1.0), "M_Heli_GlowRed", collection="Interior")
# ---- cockpit: two seats, instrument panel + screens, glare shield, center console, sticks, overhead console
for sg in (1.0, -1.0):
    y = sg * 45.0
    box(f"Int_PilotBase{'L' if sg > 0 else 'R'}", (300.0, y, 74.0), (40.0, 40.0, 38.0), "M_Heli_Dark", collection="Interior", bevel=1.5)
    box(f"Int_PilotPan{'L' if sg > 0 else 'R'}", (302.0, y, 97.0), (48.0, 48.0, 9.0), "M_Heli_Seat", collection="Interior", bevel=2.5, segs=2)
    box(f"Int_PilotBack{'L' if sg > 0 else 'R'}", (274.0, y, 145.0), (10.0, 50.0, 80.0), "M_Heli_Seat", collection="Interior",
        bevel=2.5, segs=2, rot=Matrix.Rotation(math.radians(-12.0), 3, 'Y'))
    box(f"Int_PilotShell{'L' if sg > 0 else 'R'}", (268.0, y, 140.0), (6.0, 56.0, 96.0), "M_Heli_Dark", collection="Interior",
        bevel=1.5, rot=Matrix.Rotation(math.radians(-12.0), 3, 'Y'))
    box(f"Int_PilotHead{'L' if sg > 0 else 'R'}", (264.0, y, 194.0), (9.0, 30.0, 18.0), "M_Heli_Seat", collection="Interior",
        bevel=2.5, segs=2, rot=Matrix.Rotation(math.radians(-12.0), 3, 'Y'))
    for dy in (-27.0, 27.0):
        box(f"Int_PilotSide{'L' if sg > 0 else 'R'}{'a' if dy > 0 else 'b'}", (295.0, y + dy, 112.0), (52.0, 3.0, 36.0),
            "M_Heli_Dark", collection="Interior", bevel=1.0)
    cyl(f"Int_Cyclic{'L' if sg > 0 else 'R'}", (334.0, y, FLOOR), (340.0, y, 116.0), 1.6, "M_Heli_Dark", collection="Interior", seg=10)
    box(f"Int_CyclicGrip{'L' if sg > 0 else 'R'}", (340.5, y, 121.0), (4.5, 4.5, 11.0), "M_Heli_Dark", collection="Interior", bevel=1.2)
    tube(f"Int_Collective{'L' if sg > 0 else 'R'}", [(270.0, y + sg * 30.0, 82.0), (300.0, y + sg * 30.0, 92.0),
                                                       (318.0, y + sg * 30.0, 94.0)], 1.8, "M_Heli_Dark",
         collection="Interior", seg=8, smooth_n=1)
PX = 373.0
tilt = Matrix.Rotation(math.radians(-15.0), 3, 'Y')
_GLB = bvh_of(D.objects["Heli_Glass"])


def _min_hw(xs_, zs_):
    v = []
    for x_ in xs_:
        for z_ in zs_:
            hs = [b_.ray_cast(Vector((x_, 0.0, z_)), Vector((0, 1, 0)), 400.0)[0] for b_ in (SK, _GLB)]
            v += [h_.y for h_ in hs if h_ is not None]
    return min(v)


PW = min(172.0, 2.0 * (_min_hw((PX - 6.0, PX, PX + 8.0), (120.0, 146.0, 172.0)) - 2.0))
box("Int_Panel", (PX, 0.0, 146.0), (6.0, PW, 52.0), "M_Heli_Dark", collection="Interior", bevel=1.2, rot=tilt)
for i, y in enumerate((-64.0, -32.0, 32.0, 64.0)):
    off = tilt @ Vector((-3.2, 0.0, 2.0))
    box(f"Int_Screen{i}", (PX + off.x, y * PW / 172.0, 146.0 + off.z), (1.0, 24.0 * PW / 172.0, 19.0), "M_Heli_Screen",
        collection="Interior", rot=tilt)
off = tilt @ Vector((-3.2, 0.0, -2.0))
box("Int_ScreenMid", (PX + off.x, 0.0, 146.0 + off.z), (1.0, 18.0, 14.0), "M_Heli_Screen", collection="Interior", rot=tilt)
GW = min(176.0, 2.0 * (_min_hw((PX - 28.0, PX - 12.0, PX + 4.0), (172.0, 178.0)) - 2.0))
box("Int_GlareShield", (PX - 12.0, 0.0, 175.0), (30.0, GW, 4.0), "M_Heli_Dark", collection="Interior", bevel=1.2,
    rot=Matrix.Rotation(math.radians(-8.0), 3, 'Y'))
box("Int_Console", (336.0, 0.0, 84.0), (78.0, 28.0, 58.0), "M_Heli_Dark", collection="Interior", bevel=1.5)
box("Int_ConsoleScreen", (336.0, 0.0, 113.2), (30.0, 18.0, 0.8), "M_Heli_Screen", collection="Interior")
h = inner_hit((300.0, 0.0, 150.0), (0, 0, 1))
box("Int_Overhead", (300.0, 0.0, (h.z if h else 255.0) - 5.0), (60.0, 46.0, 10.0), "M_Heli_Dark", collection="Interior", bevel=1.2)
# ---- fire extinguisher on the bulkhead
cyl("Int_Extinguisher", (-222.0, -82.0, FLOOR + 5.0), (-222.0, -82.0, FLOOR + 50.0), 6.0, "M_Heli_Red", collection="Interior", seg=16)
box("Int_ExtBracket", (-225.0, -82.0, FLOOR + 30.0), (3.0, 14.0, 4.0), "M_Heli_Metal", collection="Interior")
parts = [o for o in D.objects if o.name.startswith("Int_")]
result = {"n": len(parts), "tris": sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts),
          "floor_pts": len(half), "bulkhead_pts": len(pts), "roof_at_pole": round(rz, 1), "panel_w": round(PW, 1), "glare_w": round(GW, 1)}
