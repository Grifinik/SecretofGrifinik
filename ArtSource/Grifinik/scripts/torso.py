exec(bpy.data.texts['grif_lib.py'].as_string(), globals())
for n in [o.name for o in D.objects if o.name.startswith(("Torso_", "Glow_Torso", "Glow_Chest", "Glow_Flank"))]:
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


TA, TB = Vector((0.0, -2.5, 92.0)), Vector((0.0, 0.5, 158.0))
FR = frame(TA, TB)


def zv(z):
    return (z - TA.z) / (TB.z - TA.z)


def band(u0, u1, zb, zt):
    def uv(s, t):
        u = lerp(u0, u1, s)
        return u, zv(lerp(zb(u), zt(u), t))
    return uv


cz_top = lambda u: 146.0 + 5.5 * (abs(u) / 62.0) ** 1.6
cz_bot = lambda u: 118.5 + 6.0 * (abs(u) / 62.0) ** 2
chest = shell("Torso_Chest", FR, 48, 30, band(-62, 62, cz_bot, cz_top), offset=1.7, thick=1.0,
              offset_fn=lambda s, t: 0.7 * max(0.0, 1.0 - abs(s - 0.5) / 0.09) * (0.4 + 0.6 * t))
uvs = [(u, zv(141.5 + 3.0 * (u / 50.0) ** 2)) for u in [lerp(-50, 50, i / 60) for i in range(61)]]
pts, nrms = plate_points(chest, FR, uvs)
ws = [lerp(1.35, 0.6, smoothstep(0.8, 1.0, abs(i / 30 - 1))) for i in range(len(pts))]
glow_line(chest, pts, nrms, 1.35, "Glow_ChestStripe", "M_Grif_GlowMood", depth=0.5, widths=ws)
for sx in (1.0, -1.0):
    uvs = [(sx * u, zv(128.0 - 3.0 * math.sin(math.pi * (u - 8) / 44))) for u in [lerp(8, 52, i / 30) for i in range(31)]]
    pts, nrms = plate_points(chest, FR, uvs)
    boolean(chest, new_obj("PanelCut", strip_bm(pts, nrms, 0.3, up=2.0, down=0.3)))
smooth(chest, 30)

for k, (zb, zt, uw) in enumerate(((101.0, 107.4, 44.0), (107.0, 113.6, 48.0), (113.2, 120.0, 52.0))):
    shell(f"Torso_Abs{k + 1}", FR, 36, 8, band(-uw, uw, lambda u, zb=zb, uw=uw: zb + 1.2 * (abs(u) / uw) ** 2,
                                                lambda u, zt=zt: zt), offset=1.25 + 0.12 * k, thick=0.8, bevel=0.3)

fz_bot = lambda u: 103.0 + 3.0 * ((u - 64.0) / 40.0)
fz_top = lambda u: 133.0 - 6.0 * ((u - 64.0) / 40.0) ** 2
flank = shell("Torso_FlankL", FR, 20, 30, band(64, 104, fz_bot, fz_top), offset=1.5, thick=0.9)
uvs = []
for i in range(41):
    t = i / 40
    uvs.append((70.0 + 15.0 * math.sin(math.pi * t), zv(lerp(106.0, 130.0, t))))
pts, nrms = plate_points(flank, FR, uvs)
ws = [lerp(1.3, 0.6, smoothstep(0.8, 1.0, abs(i / 20 - 1))) for i in range(len(pts))]
arc = glow_line(flank, pts, nrms, 1.3, "Glow_FlankArcL", "M_Grif_GlowOrange", depth=0.4, widths=ws)
smooth(flank, 30)
mirror_copy(flank, "Torso_FlankR")
mirror_copy(arc, "Glow_FlankArcR")

bz_top = lambda u: 152.0 - 3.0 * (abs(u - 180.0) / 62.0) ** 2
bz_bot = lambda u: 108.0 + 4.0 * (abs(u - 180.0) / 62.0) ** 2
back = shell("Torso_Back", FR, 48, 34, band(118, 242, bz_bot, bz_top), offset=1.7, thick=1.0,
             offset_fn=lambda s, t: 0.8 * max(0.0, 1.0 - abs(s - 0.5) / 0.07))
for zl in (124.0, 138.0):
    uvs = [(u, zv(zl)) for u in [lerp(130, 230, i / 40) for i in range(41)]]
    pts, nrms = plate_points(back, FR, uvs)
    boolean(back, new_obj("PanelCut", strip_bm(pts, nrms, 0.3, up=2.0, down=0.3)))
smooth(back, 30)


def belt_uv(s, t):
    return lerp(-180.0, 180.0, s), zv(lerp(92.0, 98.5, t))


bm_belt = shell("Torso_Belt", FR, 72, 5, belt_uv, offset=1.9, thick=1.1, bevel=0.3)
bm = bmesh.new(); bm.from_mesh(bm_belt.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.08)
bm.to_mesh(bm_belt.data); bm.free()
smooth(bm_belt, 30)
p, n, _P = body_point(FR, 0.0, zv(95.3))
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
bmesh.ops.scale(bm, vec=(9.0, 2.2, 7.0), verts=bm.verts)
bmesh.ops.translate(bm, vec=p + Vector((0, -1.9 - 0.4, 0)), verts=bm.verts)
buckle = new_obj("Torso_Buckle", bm, "Armor", ["M_Grif_ArmorEdge"])
b = add_mod(buckle, 'BEVEL', width=0.5, segments=3)
apply_mods(buckle)
smooth(buckle, 30)

shell("Torso_Front", FR, 16, 10, band(-22, 22, lambda u: 83.0 + 6.0 * (abs(u) / 22.0) ** 2, lambda u: 92.5),
      offset=1.6, thick=0.9)

bm = bmesh.new()
rings = []
for j, (z, rx, ry, yc) in enumerate(((148.0, 11.0, 10.4, 1.0), (150.2, 10.0, 9.5, 0.9), (152.4, 9.4, 9.0, 0.8))):
    ring = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        ring.append(bm.verts.new((rx * math.sin(a), yc - ry * math.cos(a), z + (1.2 if math.cos(a) < 0 else 0) * (-math.cos(a)) * 1.5)))
    rings.append(ring)
for j in range(len(rings) - 1):
    for i in range(48):
        bm.faces.new((rings[j][i], rings[j][(i + 1) % 48], rings[j + 1][(i + 1) % 48], rings[j + 1][i]))
bm.normal_update()
bm.faces.ensure_lookup_table()
if bm.faces[0].normal.dot(bm.faces[0].calc_center_median() - Vector((0, 1.0, 150.0))) < 0:
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
collar = new_obj("Torso_Collar", bm, "Armor", ["M_Grif_Armor"])
add_mod(collar, 'SOLIDIFY', thickness=0.9, offset=-1.0, use_even_offset=True)
b = add_mod(collar, 'BEVEL', width=0.25, segments=2, limit_method='ANGLE')
add_mod(collar, 'SUBSURF', levels=1)
apply_mods(collar)
smooth(collar, 30)
