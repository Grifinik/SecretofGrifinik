# SCP guard helmet: high-cut ballistic shell fitted around the balaclava, rim trim, side rails, a front mount,
# and a full orange tinted face visor on side pivots (refs 1 and 3). Everything here is rigid to the head bone.
exec(bpy.data.texts['guard_lib.py'].as_string(), globals())
for n in [o.name for o in D.objects if o.name.startswith(("Helmet_", "Visor_"))]:
    remove(n)

uni = D.objects["Guard_Uniform"]
ubvh = bvh_of(uni)
HC = Vector((0.0, -1.2, 170.0))            # roughly the centre of the cranium


def hdir(az, el):
    return sph(az, el)


def dist_to(bvh, c, d, far=40.0):
    hit, _n, _i, dd = bvh.ray_cast(c + d * far, -d, far)
    if hit is None:
        return None
    return (hit - c).length


def keyed(az, keys):
    a = abs(((az + 180.0) % 360.0) - 180.0)
    for (a0, e0), (a1, e1) in zip(keys, keys[1:]):
        if a0 <= a <= a1:
            t = (a - a0) / (a1 - a0)
            t = 0.5 - 0.5 * math.cos(math.pi * t)
            return lerp(e0, e1, t)
    return keys[-1][1]


CUT = [(0.0, 17.0), (40.0, 12.0), (65.0, 12.0), (85.0, 16.0), (105.0, 14.0), (125.0, -6.0), (150.0, -20.0), (180.0, -24.0)]


def el_cut(az):
    return keyed(az, CUT)


def radial_grid(center, az_list, el_fn, nv, r_fn, smooth_n=8, wrap=True, top=None):
    """Grid of points center + dir(az, el) * r. el_fn(az, t) gives the elevation for row t (0..1); r_fn(az, el) the
    radius. Radii are smoothed over the grid so the shell comes out clean."""
    nu = len(az_list)
    els = [[el_fn(az, j / nv) for j in range(nv + 1)] for az in az_list]
    R = [[r_fn(az_list[i], els[i][j]) for j in range(nv + 1)] for i in range(nu)]
    for _k in range(smooth_n):
        new = [row[:] for row in R]
        for i in range(nu):
            for j in range(nv + 1):
                nb = []
                for di in (-1, 1):
                    ii = i + di
                    if wrap:
                        ii %= nu
                    if 0 <= ii < nu:
                        nb.append(R[ii][j])
                for dj in (-1, 1):
                    if 0 <= j + dj <= nv:
                        nb.append(R[i][j + dj])
                new[i][j] = 0.5 * R[i][j] + 0.5 * sum(nb) / len(nb)
        R = new
    P = [[center + hdir(az_list[i], els[i][j]) * R[i][j] for j in range(nv + 1)] for i in range(nu)]
    return P, els, R


def grid_bm(P, wrap=True, cap_center=None):
    bm = bmesh.new()
    nu, nv1 = len(P), len(P[0])
    vs = [[bm.verts.new(p) for p in col] for col in P]
    for i in range(nu if wrap else nu - 1):
        i2 = (i + 1) % nu
        for j in range(nv1 - 1):
            bm.faces.new((vs[i][j], vs[i2][j], vs[i2][j + 1], vs[i][j + 1]))
    if cap_center is not None:
        c = bm.verts.new(cap_center)
        for i in range(nu):
            bm.faces.new((vs[i][-1], vs[(i + 1) % nu][-1], c))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# ---------------------------------------------------------------- shell
OFF = 1.9
AZ = [-180.0 + 360.0 * i / 96 for i in range(96)]


def shell_r(az, el):
    d = dist_to(ubvh, HC, hdir(az, el))
    return (d if d is not None else 11.0) + OFF


P, ELS, RS = radial_grid(HC, AZ, lambda az, t: lerp(el_cut(az), 86.0, t), 22, shell_r, smooth_n=10)
top_r = sum(RS[i][-1] for i in range(len(AZ))) / len(AZ)
bm = grid_bm(P, cap_center=HC + Vector((0.0, 0.0, top_r)))
shell_o = new_obj("Helmet_Shell", bm, GEAR, ["M_Guard_Hard"])
bm = bmesh.new()
bm.from_mesh(shell_o.data)
bm.normal_update()
vote = sum(f.calc_area() * (1.0 if f.normal.dot(f.calc_center_median() - HC) > 0 else -1.0) for f in bm.faces)
if vote < 0:
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
bm.to_mesh(shell_o.data)
bm.free()
add_mod(shell_o, 'SOLIDIFY', thickness=1.1, offset=-1.0, use_even_offset=True, use_rim=True)
b = add_mod(shell_o, 'BEVEL', width=0.35, segments=2, limit_method='ANGLE')
b.angle_limit = math.radians(40.0)
apply_mods(shell_o)
smooth(shell_o, 50)
hbvh = bvh_of(shell_o)

# rim trim (rubber edge) along the bottom rim, on the outer surface
rim_pts = [P[i][0] for i in range(len(AZ))] + [P[0][0]]
rim_n = [(P[i][0] - HC).normalized() for i in range(len(AZ))] + [(P[0][0] - HC).normalized()]
rim_pts = [p + n * 0.05 for p, n in zip(rim_pts, rim_n)]
piece("Helmet_Trim", profile_strip(rim_pts, rim_n, BAND, 1.3, hscale=[0.35] * len(rim_pts), closed=False), collection=GEAR,
      material="M_Guard_Gear", bevel=0.1, segments=1, shade=50.0)

# side rails above the ears
for side, sx in (("L", 1.0), ("R", -1.0)):
    azs = [sx * lerp(52.0, 128.0, k / 24) for k in range(25)]
    pts, nrms = [], []
    for az in azs:
        d = hdir(az, el_cut(az) + 7.5)
        hit, nrm, _i, _dd = hbvh.ray_cast(HC + d * 40.0, -d, 40.0)
        if hit is not None:
            pts.append(hit)
            nrms.append(d)
    piece(f"Helmet_Rail{side}", profile_strip(pts, nrms, BAND, 1.7, hscale=[0.75] * len(pts)), collection=GEAR,
          material="M_Guard_Gear", bevel=0.12, segments=1, shade=40.0)


def on_helmet(az, el):
    d = hdir(az, el)
    hit, nrm, _i, _dd = hbvh.ray_cast(HC + d * 40.0, -d, 40.0)
    return hit, d


# front mount (night-vision shroud) and a small strobe pouch at the back
p, d = on_helmet(0.0, 36.0)
box_part("Helmet_Mount", p + d * 0.5, Vector((1.0, 0.0, 0.0)), d, (5.2, 3.8, 1.0), material="M_Guard_Metal", chamfer=0.3)
box_part("Helmet_MountArm", p + d * 1.3 + Vector((0.0, -0.6, -0.4)), Vector((1.0, 0.0, 0.0)), d, (2.2, 2.4, 1.2),
         material="M_Guard_Hard", chamfer=0.25)
p, d = on_helmet(180.0, 28.0)
box_part("Helmet_Strobe", p + d * 0.7, Vector((1.0, 0.0, 0.0)), d, (2.8, 3.4, 1.4), material="M_Guard_Gear", chamfer=0.4)

# ---------------------------------------------------------------- visor: clears the face and sits on the helmet front
VC = HC + Vector((0.0, 0.5, -1.5))
VTOP = [(0.0, 24.0), (60.0, 21.0), (96.0, 12.0)]
VBOT = [(0.0, -40.0), (55.0, -34.0), (96.0, -12.0)]
VAZ = [lerp(-96.0, 96.0, i / 64) for i in range(65)]


def visor_r(az, el):
    d = hdir(az, el)
    ex, ey, ez = 12.8, 15.0, 22.0
    r = 1.0 / math.sqrt((d.x / ex) ** 2 + (d.y / ey) ** 2 + (d.z / ez) ** 2)
    df = dist_to(ubvh, VC, d)
    if df is not None:
        r = max(r, df + 1.5)
    dh = dist_to(hbvh, VC, d)
    if dh is not None:
        r = max(r, dh + 0.35)
    return r


VP, VELS, VR = radial_grid(VC, VAZ, lambda az, t: lerp(keyed(az, VBOT), keyed(az, VTOP), t), 30, visor_r, smooth_n=6,
                           wrap=False)
# re-apply the clearance after smoothing so nothing pokes through the visor
for i, az in enumerate(VAZ):
    for j in range(len(VP[i])):
        d = hdir(az, VELS[i][j])
        need = visor_r(az, VELS[i][j])
        if VR[i][j] < need:
            VP[i][j] = VC + d * need
vis = new_obj("Visor_Shield", grid_bm(VP, wrap=False), GEAR, ["M_Guard_Visor"])
bm = bmesh.new()
bm.from_mesh(vis.data)
bm.normal_update()
vote = sum(f.calc_area() * (1.0 if f.normal.dot(f.calc_center_median() - VC) > 0 else -1.0) for f in bm.faces)
if vote < 0:
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
bm.to_mesh(vis.data)
bm.free()
add_mod(vis, 'SOLIDIFY', thickness=0.4, offset=1.0, use_even_offset=True, use_rim=True)
b = add_mod(vis, 'BEVEL', width=0.12, segments=1, limit_method='ANGLE')
b.angle_limit = math.radians(40.0)
apply_mods(vis)
smooth(vis, 60)
vbvh = bvh_of(vis)
for side, sx in (("L", 1.0), ("R", -1.0)):
    d = hdir(sx * 92.0, 9.0)
    hit, nrm, _i, _dd = vbvh.ray_cast(VC + d * 40.0, -d, 40.0)
    if hit is None:
        continue
    rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    for nm, r, h, m, z0 in ((f"Visor_Pivot{side}", 1.9, 0.7, "M_Guard_Hard", 0.3), (f"Visor_Bolt{side}", 0.7, 0.5, "M_Guard_Metal", 0.8)):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r, radius2=r * 0.92, depth=h)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(hit + d * z0) @ rot, verts=bm.verts)
        o = new_obj(nm, bm, GEAR, [m])
        b = add_mod(o, 'BEVEL', width=0.1, segments=1, limit_method='ANGLE')
        apply_mods(o)
        smooth(o, 40)

hel = [o for o in D.objects if o.name.startswith(("Helmet_", "Visor_"))]
result = {"n": len(hel), "tris": sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in hel), "top_r": round(top_r, 1)}
