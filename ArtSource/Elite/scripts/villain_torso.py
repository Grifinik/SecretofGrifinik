# Villain soldier armor, part 1: torso. Tactical carrier (soft), crisp faceted hard plates on top, red light strips,
# shoulder straps, side pouches and the belt. Offsets are measured from the smoothed mannequin (BodySmooth).
exec(bpy.data.texts['villain_lib.py'].as_string(), globals())
vil_materials()
for n in [o.name for o in D.objects if o.name.startswith("VT_")]:
    remove(n)
UP = Vector((0.0, 0.0, 1.0))
G, A, T, R = "M_Vil_Gear", "M_Vil_Armor", "M_Vil_Trim", "M_Vil_Glow"
left = []


def zs(pts):
    return [(u, zv(z)) for u, z in pts]


# ---------------------------------------------------------------- carrier (soft) and straps
car_f = soft_plate("VT_CarrierFront", FR, sym([(0.0, 103.0), (46.0, 103.0), (54.0, 106.0), (58.0, 116.0), (58.0, 130.0),
                                               (55.0, 137.0), (44.0, 144.0), (30.0, 149.0), (16.0, 149.5), (10.0, 145.5),
                                               (0.0, 144.5)]), KU, KV, res=1.2, offset=2.8, thick=1.6, rnd=0.5, material=G)
car_b = soft_plate("VT_CarrierBack", FR, sym([(0.0, 103.0), (46.0, 103.0), (54.0, 106.0), (60.0, 116.0), (60.0, 130.0),
                                              (56.0, 139.0), (44.0, 146.0), (28.0, 150.5), (12.0, 151.5), (0.0, 151.0)], du=180.0),
                   KU, KV, res=1.2, offset=2.8, thick=1.6, rnd=0.5, material=G)
side = soft_plate("VT_SideL", FR, rrect(50.0, 132.0, zv(104.0), zv(127.0), 5.0, zv(95.0) - zv(92.0)), KU, KV, res=1.2,
                  offset=2.5, thick=1.2, rnd=0.4, material=G)
left.append((side, "VT_SideR"))
body = body_bvh()
for sname, sx in (("L", 1.0), ("R", -1.0)):
    Cc = Vector((sx * 13.5, -1.0, 140.0))
    ts, pts, nrms = path_on(body, Cc, lambda t: Vector((0.0, -math.cos(math.radians(lerp(36, 144, t))),
                                                         math.sin(math.radians(lerp(36, 144, t))))), 49, far=40.0)
    for _k in range(6):
        pts = [pts[0]] + [(pts[i - 1] + 2.0 * pts[i] + pts[i + 1]) / 4.0 for i in range(1, len(pts) - 1)] + [pts[-1]]
    piece(f"VT_Strap{sname}", profile_strip(pts, nrms, BAND, 5.5, hscale=[1.0] * len(ts), lift=[2.4] * len(ts)),
          collection=GEAR, material=G, bevel=0.2, segments=2, shade=45.0)
    # buckle on the front of each strap
    p, n = on_surface(car_f, FR, sx * 23.0, zv(146.0))
    if p is not None:
        box_part(f"VT_StrapBuckle{sname}", p + n * 1.2, Vector((1.0, 0.0, 0.0)), n, (4.2, 3.0, 1.0), material=T, chamfer=0.25)

# ---------------------------------------------------------------- chest: faceted pec plates + sternum ridge
ZP = 133.0
pec = hard("VT_ChestL", FR, zs([(3.0, 120.0), (36.0, 120.0), (46.0, 123.5), (49.0, 130.0), (45.0, 139.0), (31.0, 145.5),
                                (13.0, 146.5), (3.0, 143.5)]), KU, KV, offset=4.5, thick=1.5, chamfer=0.4,
           offset_fn=lambda u, v: 0.8 * max(0.0, 1.0 - abs(v - zv(ZP)) / (zv(146.0) - zv(ZP))),
           creases=[((3.0, zv(ZP)), (48.0, zv(ZP)))])
gl = red_line(pec, FR, line_uv((40.0, zv(124.5)), (45.5, zv(132.0)), 6), "VT_GlowChestL", width=0.55)
left += [(pec, "VT_ChestR"), (gl, "VT_GlowChestR")]
hard("VT_Sternum", FR, zs([(-3.2, 119.5), (3.2, 119.5), (3.2, 139.5), (0.0, 141.5), (-3.2, 139.5)]), KU, KV, offset=4.9,
     thick=1.6, chamfer=0.3, offset_fn=lambda u, v: 0.45 * max(0.0, 1.0 - abs(u) / 3.4), creases=[((0.0, zv(119.5)), (0.0, zv(141.5)))])

# ---------------------------------------------------------------- abdomen: two rows of segmented plates
for k, (z0, z1, off) in enumerate(((111.5, 119.0, 4.3), (104.0, 110.5, 4.1))):
    ab = hard(f"VT_Ab{k}L", FR, zs([(2.8, z0), (29.0, z0), (36.0, z0 + 2.4), (36.0, z1 - 2.4), (29.0, z1), (2.8, z1)]), KU, KV,
              offset=off, thick=1.2, chamfer=0.35, offset_fn=lambda u, v: 0.3 * max(0.0, 1.0 - abs(u - 14.0) / 16.0))
    left.append((ab, f"VT_Ab{k}R"))
    if k == 0:
        gl = red_line(ab, FR, line_uv((24.0, zv(z0 + 3.7)), (31.0, zv(z0 + 3.7)), 4), "VT_GlowAbL", width=0.45)
        left.append((gl, "VT_GlowAbR"))

# ---------------------------------------------------------------- back: big plate with a spine ridge, lower plate
bp = hard("VT_BackPlate", FR, sym([(0.0, 121.5), (30.0, 121.5), (40.0, 127.0), (42.0, 141.0), (33.0, 148.5), (12.0, 150.0),
                                   (0.0, 149.0)], du=180.0), KU, KV, offset=4.5, thick=1.5, chamfer=0.4,
          offset_fn=lambda u, v: 0.7 * max(0.0, 1.0 - abs(u - 180.0) / 40.0), creases=[((180.0, zv(121.5)), (180.0, zv(149.0)))])
for sname, sx in (("L", 1.0), ("R", -1.0)):
    red_line(bp, FR, line_uv((180.0 - sx * 28.0, zv(128.0)), (180.0 - sx * 30.0, zv(141.0)), 6), f"VT_GlowBack{sname}", width=0.5)
hard("VT_BackLow", FR, sym([(0.0, 105.5), (30.0, 105.5), (36.0, 108.5), (36.0, 116.5), (30.0, 119.5), (0.0, 119.5)],
                           du=180.0), KU, KV, offset=4.2, thick=1.2, chamfer=0.35,
     offset_fn=lambda u, v: 0.4 * max(0.0, 1.0 - abs(u - 180.0) / 36.0), creases=[((180.0, zv(105.5)), (180.0, zv(119.5)))])

# ---------------------------------------------------------------- side pouches (vertical, like radios) and belt
p, n = on_surface(side, FR, 58.0, zv(115.0))
pouch("VT_SidePouchL", p, n, UP, 6.0, 12.5, 3.4, flap=2.6, material=G)
box_part("VT_SideRadioL", p + n * 4.0 + UP * 7.6, Vector((1.0, 0.0, 0.0)).cross(n).normalized() if abs(n.x) < 0.9 else Vector((0.0, 1.0, 0.0)),
         n, (2.2, 3.0, 2.2), material=T, chamfer=0.3)
for nm in ("VT_SidePouchL", "VT_SidePouchLFlap", "VT_SidePouchLTab", "VT_SideRadioL"):
    left.append((D.objects[nm], nm[:-1] + "R" if nm.endswith("L") else nm.replace("PouchL", "PouchR")))
belt = shell("VT_Belt", FR, 96, 3, lambda s, t: (lerp(-180.0, 180.0, s), zv(lerp(97.0, 103.0, t))), offset=3.4, thick=1.2,
             material=G, bevel=0.3, collection=GEAR, shade=40.0)
bm = bmesh.new()
bm.from_mesh(belt.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.08)
bm.to_mesh(belt.data)
bm.free()
smooth(belt, 40)
p, n = on_surface(belt, FR, 0.0, zv(100.0))
box_part("VT_Buckle", p + n * 0.6, Vector((1.0, 0.0, 0.0)), n, (7.2, 4.8, 1.2), material=T, chamfer=0.35)
box_part("VT_BuckleLight", p + n * 1.25, Vector((1.0, 0.0, 0.0)), n, (4.6, 0.7, 0.3), material=R, chamfer=0.1)
for nm, u, w, h, d in (("VT_BeltPouchL", 70.0, 7.0, 9.0, 3.6), ("VT_BeltPouchB", 150.0, 8.0, 8.5, 3.6), ("VT_BeltPouchR", -150.0, 6.0, 7.5, 3.0)):
    p, n = on_surface(belt, FR, u, zv(100.0))
    pouch(nm, p - UP * 2.2, n, UP, w, h, d, flap=2.8, material=G)

for o, rn in left:
    mirror_copy(o, rn)
SWAP = {"M_Guard_Gear": G, "M_Guard_Hard": A, "M_Guard_Metal": T, "M_Guard_Uniform": "M_Vil_Suit"}
for o in D.objects:
    if o.name.startswith("VT_") and o.type == 'MESH':
        for i, m in enumerate(o.data.materials):
            if m and m.name in SWAP:
                o.data.materials[i] = mat(SWAP[m.name])
vt = [o for o in D.objects if o.name.startswith("VT_")]
result = {"n": len(vt), "tris": sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in vt),
          "empty": [o.name for o in vt if len(o.data.vertices) == 0]}
