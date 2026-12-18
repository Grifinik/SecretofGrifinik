
# Helicopter body v2 (military transport): one lofted skin with tumblehome sides (nose, cockpit, cabin, rear
# fuselage, tail boom). Openings: the cabin door on the right side (Blender -Y, Unreal +y; x -110..60), two cabin
# windows on the left, gunner windows on both sides, cockpit door windows, a 3-pane windshield and chin windows.
# The cut-out door becomes the sliding door (Heli_Door); window faces become Heli_Glass; the nose tip is a dark radome.
exec(bpy.data.texts['heli_lib.py'].as_string(), globals())
heli_materials()
for n in ("Heli_Skin", "Heli_Glass", "Heli_Door", "Heli_Radome"):
    remove(n)
# (x, (half width, z bottom, z top, z centre, superellipse top, bottom, tumblehome))
CAB = (116.0, 40.0, 271.0, 145.0, 6.0, 6.0, 0.15)
KEYS = [(-862.0, (9.0, 238.0, 258.0, 248.0, 2.2, 2.2, 0.0)),
        (-845.0, (12.0, 233.0, 262.0, 248.0, 2.2, 2.2, 0.0)),
        (-760.0, (18.0, 225.0, 264.0, 245.0, 2.3, 2.3, 0.1)),
        (-650.0, (23.0, 214.0, 265.0, 239.0, 2.4, 2.4, 0.1)),
        (-560.0, (32.0, 196.0, 266.0, 230.0, 2.7, 2.6, 0.12)),
        (-480.0, (56.0, 158.0, 267.0, 212.0, 3.2, 2.8, 0.13)),
        (-400.0, (86.0, 108.0, 269.0, 188.0, 4.0, 3.4, 0.14)),
        (-330.0, (110.0, 60.0, 270.0, 160.0, 5.0, 4.6, 0.15)),
        (-300.0, (115.0, 44.0, 271.0, 148.0, 5.8, 5.6, 0.15)),
        (-285.0, CAB),
        (225.0, CAB),
        (262.0, (114.0, 42.0, 270.0, 145.0, 5.6, 5.6, 0.17)),
        (300.0, (110.0, 46.0, 262.0, 140.0, 5.0, 5.0, 0.2)),
        (336.0, (104.0, 52.0, 246.0, 136.0, 4.6, 4.6, 0.24)),
        (370.0, (96.0, 58.0, 212.0, 130.0, 4.2, 4.2, 0.28)),
        (400.0, (86.0, 64.0, 182.0, 124.0, 3.8, 3.8, 0.28)),
        (432.0, (72.0, 70.0, 166.0, 118.0, 3.4, 3.4, 0.24)),
        (460.0, (56.0, 78.0, 154.0, 116.0, 3.0, 3.0, 0.2)),
        (480.0, (38.0, 88.0, 142.0, 115.0, 2.6, 2.6, 0.12)),
        (492.0, (12.0, 104.0, 126.0, 115.0, 2.0, 2.0, 0.0))]
SEG = 96
xs = sorted(set([float(x) for x in range(-860, -285, 10)] + [float(x) for x in range(-285, 226, 25)] +
                [float(x) for x in range(225, 493, 5)] + [k[0] for k in KEYS]))


def section(x):
    for (xa, pa), (xb, pb) in zip(KEYS, KEYS[1:]):
        if xa <= x <= xb and pa == pb:
            return pa
    return interp_sections(KEYS, [x])[0]


params = [section(x) for x in xs]
bm, rings = loft(xs, params, SEG)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
# door (right side = -Y)
for x in (-110.0, 60.0):
    cut(bm, Vector((x, 0, 0)), X, lambda c: c.y < -50 and abs(c.x - x) < 30 and 40 < c.z < 270)
for z in (58.0, 250.0):
    cut(bm, Vector((0, 0, z)), Z, lambda c: c.y < -50 and -140 < c.x < 90 and abs(c.z - z) < 45)
# left cabin windows
for x in (-160.0, -20.0, 10.0, 120.0):
    cut(bm, Vector((x, 0, 0)), X, lambda c: c.y > 50 and abs(c.x - x) < 30 and 140 < c.z < 245)
for z in (160.0, 225.0):
    cut(bm, Vector((0, 0, z)), Z, lambda c: c.y > 50 and -190 < c.x < 135 and abs(c.z - z) < 45)
# gunner windows, both sides
for x in (150.0, 215.0):
    cut(bm, Vector((x, 0, 0)), X, lambda c: abs(c.y) > 50 and abs(c.x - x) < 20 and 130 < c.z < 235)
for z in (150.0, 215.0):
    cut(bm, Vector((0, 0, z)), Z, lambda c: abs(c.y) > 50 and 135 < c.x < 230 and abs(c.z - z) < 45)
# cockpit door windows
for x in (262.0, 330.0):
    cut(bm, Vector((x, 0, 0)), X, lambda c: abs(c.x - x) < 10 and c.z > 140 and abs(c.y) > 40)
cut(bm, Vector((0, 0, 242.0)), Z, lambda c: 250 < c.x < 340 and abs(c.z - 242) < 45)
for y in (50.0, -50.0):
    cut(bm, Vector((0, y, 0)), Y, lambda c: 250 < c.x < 340 and c.z > 140 and abs(c.y - y) < 40)
# windshield, 3 panes
for x in (336.0, 400.0):
    cut(bm, Vector((x, 0, 0)), X, lambda c: abs(c.x - x) < 10 and c.z > 140)
cut(bm, Vector((0, 0, 150.0)), Z, lambda c: 250 < c.x < 410 and abs(c.z - 150) < 45)
cut(bm, Vector((0, 0, 158.0)), Z, lambda c: 325 < c.x < 410 and abs(c.z - 158) < 45)
for y in (28.0, 32.0, -28.0, -32.0):
    cut(bm, Vector((0, y, 0)), Y, lambda c: 325 < c.x < 410 and c.z > 150 and abs(c.y - y) < 40)
# chin windows
for x in (340.0, 398.0):
    cut(bm, Vector((x, 0, 0)), X, lambda c: abs(c.x - x) < 10 and c.z < 140)
for z in (75.0, 128.0):
    cut(bm, Vector((0, 0, z)), Z, lambda c: 330 < c.x < 410 and abs(c.z - z) < 45)
for y in (35.0, -35.0):
    cut(bm, Vector((0, y, 0)), Y, lambda c: 330 < c.x < 410 and c.z < 140 and abs(c.y - y) < 40)
# radome seam
cut(bm, Vector((470.0, 0, 0)), X, lambda c: abs(c.x - 470.0) < 8)


def classify(c):
    x, y, z = c.x, c.y, c.z
    if x > 470:
        return 3
    if y < -55 and -110 < x < 60 and 58 < z < 250:
        return 2
    if y > 55 and 160 < z < 225 and (-160 < x < -20 or 10 < x < 120):
        return 1
    if abs(y) > 55 and 150 < x < 215 and 150 < z < 215:
        return 1
    if 262 < x < 330 and 150 < z < 242 and abs(y) > 50:
        return 1
    if 336 < x < 400 and 158 < z and (abs(y) < 28 or abs(y) > 32):
        return 1
    if 340 < x < 398 and 75 < z < 128 and abs(y) > 35:
        return 1
    return 0


bm.normal_update()
for f in bm.faces:
    f.material_index = classify(f.calc_center_median())
from collections import Counter
cnt = Counter(f.material_index for f in bm.faces)
me = D.meshes.new("Heli_All")
bm.to_mesh(me)
bm.free()


def part(name, keep, mats, coll_name="Body"):
    m2 = me.copy()
    m2.name = name
    b = bmesh.new()
    b.from_mesh(m2)
    bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index != keep], context='FACES')
    bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
    for f in b.faces:
        f.material_index = 0
    return new_obj(name, b, coll_name, mats, shade=0)


skin = part("Heli_Skin", 0, ["M_Heli_Paint", "M_Heli_Interior"])
glass = part("Heli_Glass", 1, ["M_Heli_Glass"])
door = part("Heli_Door", 2, ["M_Heli_Paint", "M_Heli_Interior", "M_Heli_Glass"])
radome = part("Heli_Radome", 3, ["M_Heli_Dark"])
D.meshes.remove(me)
s = add_mod(skin, 'SOLIDIFY', thickness=4.0, offset=-1.0, use_even_offset=True, use_rim=True, material_offset=1,
            material_offset_rim=1)
apply_mods(skin)
smooth(skin, 35.0)
smooth(radome, 50.0)
for v in glass.data.vertices:
    v.co += v.normal * -1.5
smooth(glass, 35.0)
# door: a window, pushed 2 cm out, then slid back 172 cm (open); Unreal can slide it forward to close it
b = bmesh.new()
b.from_mesh(door.data)
for x in (-80.0, 20.0):
    cut(b, Vector((x, 0, 0)), X)
for z in (160.0, 225.0):
    cut(b, Vector((0, 0, z)), Z)
b.normal_update()
for f in b.faces:
    c = f.calc_center_median()
    f.material_index = 2 if (-80 < c.x < 20 and 160 < c.z < 225) else 0
for v in b.verts:
    v.co += v.normal * 2.0
b.to_mesh(door.data)
b.free()
add_mod(door, 'SOLIDIFY', thickness=3.5, offset=-1.0, use_even_offset=True, use_rim=True, material_offset=1,
        material_offset_rim=1)
apply_mods(door)
dm = door.data
for p in dm.polygons:
    if p.material_index == 3:
        p.material_index = 2
while len(dm.materials) > 3:
    dm.materials.pop()
door["closed_offset_x"] = 172.0
door.location.x = -172.0
smooth(door, 35.0)
result = {"faces": dict(cnt), "skin_tris": sum(len(p.vertices) - 2 for p in skin.data.polygons),
          "glass": len(glass.data.polygons), "door": len(door.data.polygons), "rings": len(xs)}
