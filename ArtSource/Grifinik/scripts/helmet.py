KEEL = 2.0
VIS_AZ = 54.0
VIS_EL0 = -8.5
VIS_RISE = 19.0
VIS_W = 1.25

exec(bpy.data.texts['grif_lib.py'].as_string(), globals())
for n in [o.name for o in D.objects if o.name.startswith("Helmet")]:
    remove(n)

a = mat("M_Grif_Armor").node_tree.nodes["Principled BSDF"]
a.inputs["Base Color"].default_value = (0.034, 0.035, 0.04, 1)
a.inputs["Roughness"].default_value = 0.38
e = mat("M_Grif_ArmorEdge").node_tree.nodes["Principled BSDF"]
e.inputs["Base Color"].default_value = (0.11, 0.11, 0.12, 1)
e.inputs["Roughness"].default_value = 0.28
for n, col in (("M_Grif_GlowMood", (0.02, 1.0, 0.16)), ("M_Grif_GlowOrange", (1.0, 0.30, 0.02)),
               ("M_Grif_GlowMood_Red", (1.0, 0.02, 0.01))):
    b = mat(n).node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (*col, 1)
    b.inputs["Emission Strength"].default_value = 2.5

RX, RYF, RYB, RZT, RZB, P = 11.4, 13.0, 14.2, 13.6, 14.8, 2.8


def dome_shape(d):
    dx, dy, dz = d
    ry = RYF if dy < 0 else RYB
    rz = RZT if dz > 0 else RZB
    front = max(0.0, -dy)
    rx = RX * (1.0 - (0.12 + 0.16 * front) * smoothstep(0.0, -0.95, dz))
    s = (abs(dx / rx) ** P + abs(dy / ry) ** P + abs(dz / rz) ** P) ** (-1.0 / P)
    v = Vector((dx, dy, dz)) * s
    if dy > 0 and dz < -0.2:
        v.y += 1.2 * smoothstep(-0.2, -0.8, dz) * dy
    return v


bm = quad_sphere(12)
for v in bm.verts:
    v.co = dome_shape(v.co.normalized())
dome = new_obj("Helmet", bm, "Armor", ["M_Grif_Armor"])
add_mod(dome, 'SUBSURF', levels=1, render_levels=1)
apply_mods(dome)
full_bvh = bvh_of(dome)
bm = bmesh.new()
bm.from_mesh(dome.data)
pa, pb = Vector((0, -12.0, -13.0)), Vector((0, 14.0, -10.5))
nrm = Vector((1, 0, 0)).cross(pb - pa).normalized()
if nrm.z < 0:
    nrm = -nrm
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=pa, plane_no=nrm, clear_inner=True)
bm.to_mesh(dome.data)
bm.free()
dome_bvh = bvh_of(dome)


def el_top(u):
    return 24.0 - 10.0 * u * u


def el_bot(u):
    return -66.0 + 26.0 * abs(u) ** 1.3


def half_az(el):
    return lerp(24.0, 74.0, smoothstep(-66.0, -5.0, el))


NU, NV = 40, 36
bm = bmesh.new()
grid = []
for j in range(NV + 1):
    row = []
    v = j / NV
    for i in range(NU + 1):
        u = -1.0 + 2.0 * i / NU
        el = lerp(el_bot(u), el_top(u), v)
        az = u * half_az(el)
        p, n = project(full_bvh, (0, 0, 0), sph(az, el))
        keel = KEEL * max(0.0, 1.0 - abs(u) / 0.6) * smoothstep(-70.0, -20.0, el) * (1 - smoothstep(10.0, 24.0, el))
        brow = 0.55 * math.exp(-((el - 15.0) / 6.0) ** 2)
        row.append(bm.verts.new(p + n * (0.45 + keel + brow)))
    grid.append(row)
for j in range(NV):
    for i in range(NU):
        bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
face = new_obj("Helmet_Face", bm, "Armor", ["M_Grif_Armor"])
me = face.data
pm = me.polygons[len(me.polygons) // 2]
if pm.normal.dot(pm.center) < 0:
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
add_mod(face, 'SOLIDIFY', thickness=0.7, offset=-1.0, use_even_offset=True, use_rim=True)
bv = add_mod(face, 'BEVEL', width=0.18, segments=2, limit_method='ANGLE')
bv.angle_limit = math.radians(55)
apply_mods(face)
face_bvh = bvh_of(face)

add_mod(dome, 'SOLIDIFY', thickness=0.9, offset=-1.0, use_even_offset=True, use_rim=True)
bv = add_mod(dome, 'BEVEL', width=0.25, segments=2, limit_method='ANGLE')
bv.angle_limit = math.radians(55)
apply_mods(dome)

N = 61
dirs = [sph(VIS_AZ * t, VIS_EL0 + VIS_RISE * t * t) for t in (-1.0 + 2.0 * i / (N - 1) for i in range(N))]
pts, nrms = surface_path(dome_bvh, (0, 0, 0), dirs)
ws = [lerp(VIS_W, 0.55, smoothstep(0.75, 1.0, abs(-1.0 + 2.0 * i / (N - 1)))) for i in range(N)]
boolean(face, new_obj("VisorCut", strip_bm(pts, nrms, 1.3, up=4.0, down=0.35, widths=ws)))
boolean(dome, new_obj("VisorCut", strip_bm(pts, nrms, 1.3, up=4.0, down=0.35, widths=ws)))
glow = new_obj("Helmet_Visor", strip_bm(pts, nrms, 1.2, up=-0.05, down=0.34, widths=[w - 0.08 for w in ws]), "Glow",
               ["M_Grif_GlowMood"])
smooth(glow, 60)

dirs, widths, ups = [], [], []
M = 41
for i in range(M):
    t = i / (M - 1)
    phi = math.radians(lerp(34.0, 158.0, t))
    dirs.append(Vector((0.0, -math.cos(phi), math.sin(phi))))
    widths.append(lerp(0.9, 2.4, smoothstep(0.0, 0.4, t)) * lerp(1.0, 0.6, smoothstep(0.75, 1.0, t)))
    ups.append(0.08 + 0.5 * smoothstep(0.0, 0.15, t) * (1 - smoothstep(0.85, 1.0, t)))
pts, nrms = surface_path(dome_bvh, (0, 0, 0), dirs)
crest = new_obj("Helmet_Crest", strip_bm(pts, nrms, 2.0, up=0.6, down=0.4, widths=widths, ups=ups), "Armor",
                ["M_Grif_ArmorEdge"])
add_mod(crest, 'BEVEL', width=0.15, segments=2, limit_method='ANGLE')
apply_mods(crest)
smooth(crest, 40)

for side, sx in (("L", 1.0), ("R", -1.0)):
    p, n = project(dome_bvh, (0, 0, 0), sph(sx * 92.0, -8.0))
    rot = n.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=3.3, radius2=2.8, depth=1.2)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(p + n * 0.2) @ rot, verts=bm.verts)
    disc = new_obj(f"Helmet_Ear{side}", bm, "Armor", ["M_Grif_ArmorEdge"])
    add_mod(disc, 'BEVEL', width=0.18, segments=2, limit_method='ANGLE')
    apply_mods(disc)
    ring = bmesh.new()
    bmesh.ops.create_cone(ring, cap_ends=True, segments=40, radius1=2.0, radius2=2.0, depth=1.0)
    bmesh.ops.transform(ring, matrix=Matrix.Translation(p + n * 0.95) @ rot, verts=ring.verts)
    boolean(disc, new_obj("RingCut", ring))
    smooth(disc, 40)

dirs = [sph(lerp(80.0, 280.0, i / 50), 18.0 - 10.0 * math.sin(math.pi * i / 50)) for i in range(51)]
pts, nrms = surface_path(dome_bvh, (0, 0, 0), dirs)
boolean(dome, new_obj("PanelCut", strip_bm(pts, nrms, 0.3, up=2.0, down=0.3)))
smooth(dome, 38)
# cheek vents: three short slots on each side below the ends of the visor
for sx in (1.0, -1.0):
    for k, el in enumerate((-24.0, -30.0, -36.0)):
        a0, a1 = 30.0 + 2.0 * k, 50.0 - 3.0 * k
        dirs = [sph(sx * lerp(a0, a1, i / 10), el + 1.5 * (i / 10)) for i in range(11)]
        pts, nrms = surface_path(face_bvh, (0, 0, 0), dirs)
        boolean(face, new_obj("VentCut", strip_bm(pts, nrms, 0.7, up=2.0, down=0.45)))
smooth(face, 25)
