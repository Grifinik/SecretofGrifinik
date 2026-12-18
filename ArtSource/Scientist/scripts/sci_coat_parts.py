# Player scientist: lab coat details. Lapels, folded collar, patch pockets, pen, ID badge (plain, no logo),
# buttons and a back half-belt. Parts are projected straight onto the coat (front or back view rays).
exec(bpy.data.texts['sci_lib.py'].as_string(), globals())
for n in [o.name for o in D.objects if o.name.startswith("CoatX_")]:
    remove(n)
COAT = D.objects["Coat_Body"]
CB = bvh_of(COAT)
YN = 1.6


def hit_coat(x, z, side=-1.0):
    """Outer coat surface seen from the front (side=-1) or the back (side=+1)."""
    hit, n, _i, _d = CB.ray_cast(Vector((x, side * 80.0, z)), Vector((0.0, -side, 0.0)), 160.0)
    if hit is None:
        return None, None
    n = n.normalized()
    if n.y * side < 0:
        n = -n
    return hit, n


def edge_x(z):
    """x of the left front edge of the open coat at height z."""
    x = 0.0
    while x < 25.0:
        h, n = hit_coat(x, z)
        if h is not None and h.y < -2.0:
            return x
        x += 0.2
    return None


def proj_plate(name, outline, res=0.6, offset=0.3, thick=0.35, material="M_Sci_Coat", side=-1.0, bevel=0.1, relax=1):
    P2 = [Vector((x, z, 0.0)) for x, z in outline]
    poly = [(p.x, p.y) for p in P2]
    xs, ys = [p.x for p in P2], [p.y for p in P2]
    x0, x1, y0, y1 = min(xs) - res, max(xs) + res, min(ys) - res, max(ys) + res
    nx, ny = max(2, int(math.ceil((x1 - x0) / res))), max(2, int(math.ceil((y1 - y0) / res)))
    bm = bmesh.new()
    vs = [[bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, 0.0)) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    for a, b in zip(P2, P2[1:] + P2[:1]):
        d = b - a
        nrm = Vector((d.y, -d.x, 0.0)).normalized()
        near = [f for f in bm.faces if _dseg(f.calc_center_median(), a, b) < 1.5 * res]
        geom = near + list({e for f in near for e in f.edges}) + list({v for f in near for v in f.verts})
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=a, plane_no=nrm)
    out = [f for f in bm.faces if not _pip(f.calc_center_median().x, f.calc_center_median().y, poly)]
    bmesh.ops.delete(bm, geom=out, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
    miss = []
    for v in bm.verts:
        h, n = hit_coat(v.co.x, v.co.y, side)
        if h is None or (side < 0 and h.y > 3.0) or (side > 0 and h.y < -3.0):
            miss.append(v)
            continue
        v.co = h + n * offset
    bmesh.ops.delete(bm, geom=miss, context='VERTS')
    for _k in range(relax):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if not v.is_boundary], factor=0.5, use_axis_x=True,
                              use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    if sum(f.normal.y * side for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    o = new_obj(name, bm, GEAR, [material])
    if thick > 0:
        add_mod(o, 'SOLIDIFY', thickness=thick, offset=-1.0, use_even_offset=True, use_rim=True)
    if bevel > 0:
        bb = add_mod(o, 'BEVEL', width=bevel, segments=1, limit_method='ANGLE')
        bb.angle_limit = math.radians(40.0)
    apply_mods(o)
    smooth(o, 40)
    return o


def disc(name, p, n, r=0.75, h=0.35, material="M_Sci_Plastic", seg=12):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r * 0.92, depth=h)
    M = Matrix.Translation(p + n * (h / 2.0)) @ Vector((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    return piece(name, bm, collection=GEAR, material=material, bevel=0.08, segments=1, shade=35.0)


XE = {z: edge_x(z) for z in (117, 118, 122, 126, 130, 134, 138, 142, 146, 148)}
def xe(z):
    ks = sorted(XE)
    for a, b in zip(ks, ks[1:]):
        if a <= z <= b:
            return lerp(XE[a], XE[b], (z - a) / (b - a))
    return XE[ks[0]] if z < ks[0] else XE[ks[-1]]


# ---------------------------------------------------------------- lapels (notched), both sides
for sg, nm in ((1.0, "CoatX_LapelL"), (-1.0, "CoatX_LapelR")):
    inner = [(xe(z) + 0.25, z) for z in (117.5, 122, 126, 130, 134, 138, 142, 146, 148.6)]
    outl = inner + [(xe(148) + 3.6, 148.8), (xe(145.5) + 2.8, 145.6), (xe(144.5) + 7.4, 144.2), (xe(118) + 1.2, 117.2)]
    proj_plate(nm, [(sg * x, z) for x, z in outl], res=0.5, offset=0.22, thick=0.35, bevel=0.1)

# ---------------------------------------------------------------- patch pockets: two at the hips, one on the left chest
for sg, nm in ((1.0, "CoatX_PocketL"), (-1.0, "CoatX_PocketR")):
    outl = [(7.8, 76.0), (16.6, 76.0), (16.8, 92.0), (7.5, 92.5)]
    proj_plate(nm, [(sg * x, z) for x, z in outl], res=0.6, offset=0.12, thick=0.3, bevel=0.1)
proj_plate("CoatX_PocketChest", [(11.8, 116.0), (17.6, 116.0), (17.7, 127.0), (11.8, 127.2)], res=0.5, offset=0.12,
           thick=0.3, bevel=0.1)

# ---------------------------------------------------------------- pen in the chest pocket
h, n = hit_coat(15.9, 125.0)
up = (Vector((0, 0, 1)) - n * n.z).normalized()
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.45, radius2=0.45, depth=6.5)
M = Matrix.Translation(h + n * 0.75 + up * 2.2) @ Vector((0, 0, 1)).rotation_difference(up).to_matrix().to_4x4()
bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
piece("CoatX_Pen", bm, collection=GEAR, material="M_Sci_Tie", bevel=0.1, segments=1, shade=35.0)
box_part("CoatX_PenClip", h + n * 1.35 + up * 3.6, (1, 0, 0), n, (0.35, 2.6, 0.18), material="M_Sci_Metal",
         collection=GEAR, chamfer=0.05)

# ---------------------------------------------------------------- ID badge clipped on the right chest (plain card)
h, n = hit_coat(-12.6, 124.0)
x_ax = Vector((1, 0, 0))
up = n.cross(x_ax).normalized() * -1.0
if up.z < 0:
    up = -up
c = h + n * 0.7
box_part("CoatX_Badge", c, x_ax, n, (5.4, 8.6, 0.16), material="M_Sci_Plastic", collection=GEAR, chamfer=0.25)
box_part("CoatX_BadgePhoto", c + up * 1.9 - x_ax * 1.2 + n * 0.09, x_ax, n, (2.0, 2.5, 0.05), material="M_Sci_Skin",
         collection=GEAR, chamfer=0.0)
box_part("CoatX_BadgeStripe", c - up * 3.1 + n * 0.09, x_ax, n, (5.4, 1.3, 0.05), material="M_Sci_Tie", collection=GEAR,
         chamfer=0.0)
box_part("CoatX_BadgeClip", c + up * 4.6, x_ax, n, (1.3, 2.0, 0.35), material="M_Sci_Metal", collection=GEAR, chamfer=0.1)

# ---------------------------------------------------------------- buttons on the right front panel, back half-belt
for i, z in enumerate((124.0, 111.0, 98.0, 85.0, 72.0)):
    x = -((xe(z) if z >= 117 else xe(117)) + 2.0)
    h, n = hit_coat(x, z)
    if h is not None:
        disc(f"CoatX_Button{i}", h, n)
proj_plate("CoatX_BackBelt", [(-13.0, 99.0), (13.0, 99.0), (13.0, 103.5), (-13.0, 103.5)], res=0.6, offset=0.15,
           thick=0.35, side=1.0, bevel=0.12)
for i, x in enumerate((-10.5, 10.5)):
    h, n = hit_coat(x, 101.25, side=1.0)
    disc(f"CoatX_BackButton{i}", h + n * 0.5, n, r=0.85)
parts = [o for o in D.objects if o.name.startswith("CoatX_")]
result = {"n": len(parts), "xe": {k: (round(v, 1) if v is not None else None) for k, v in XE.items()},
          "tris": sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts),
          "empty": [o.name for o in parts if len(o.data.vertices) == 0]}
