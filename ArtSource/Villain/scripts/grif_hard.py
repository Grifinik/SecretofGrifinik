# Grifinik v3: hard-surface helpers for the angular tactical look (run after grif_lib.py, same namespace)
# poly_plate: an armor plate with a polygon outline (concave allowed), crisp chamfered rim and sharp crease lines,
# projected onto the body through a frame. reactor: a flat light built into a plate (socket + frame + glow segments).


def _pip(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xi = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if xi > x:
                inside = not inside
    return inside


def _dseg(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
    return (a + ab * t - p).length


def _on_seg(p, a, b, tol=2e-3):
    ab = b - a
    L2 = ab.length_squared
    if L2 < 1e-12:
        return False
    t = (p - a).dot(ab) / L2
    if t < -1e-4 or t > 1 + 1e-4:
        return False
    return (a + ab * t - p).length < tol


def poly_plate(name, fr, outline, ku, kv, res=1.0, offset=2.0, thick=1.0, chamfer=0.3, offset_fn=None, creases=(),
               material="M_Grif_Armor", collection="Armor", shade=28.0, bvh=None, inside_out=True, bevel_angle=35.0,
               relax=2):
    """outline: [(u_deg, v)] polygon in the frame's parameters. ku/kv scale u and v to roughly cm, for the grid.
    creases: [((u0, v0), (u1, v1))] lines that get an exact edge row, marked sharp (pair them with offset_fn ridges)."""
    P2 = [Vector((u * ku, v * kv, 0.0)) for u, v in outline]
    poly = [(p.x, p.y) for p in P2]
    xs = [p.x for p in P2]
    ys = [p.y for p in P2]
    x0, x1, y0, y1 = min(xs) - res, max(xs) + res, min(ys) - res, max(ys) + res
    nx = max(2, int(math.ceil((x1 - x0) / res)))
    ny = max(2, int(math.ceil((y1 - y0) / res)))
    bm = bmesh.new()
    vs = [[bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, 0.0)) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    segs = list(zip(P2, P2[1:] + P2[:1]))
    csegs = [(Vector((a[0] * ku, a[1] * kv, 0.0)), Vector((b[0] * ku, b[1] * kv, 0.0))) for a, b in creases]
    for a, b in segs + csegs:
        d = b - a
        nrm = Vector((d.y, -d.x, 0.0)).normalized()
        near = [f for f in bm.faces if _dseg(f.calc_center_median(), a, b) < 1.5 * res]
        geom = near + list({e for f in near for e in f.edges}) + list({v for f in near for v in f.verts})
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=a, plane_no=nrm)
    out = [f for f in bm.faces if not _pip(f.calc_center_median().x, f.calc_center_median().y, poly)]
    bmesh.ops.delete(bm, geom=out, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
    bm.verts.index_update()
    bm.edges.index_update()
    sharp = set()
    for e in bm.edges:
        p, q = e.verts[0].co, e.verts[1].co
        for a, b in csegs:
            if _on_seg(p, a, b) and _on_seg(q, a, b):
                sharp.add(e.index)
                break
    pinned = set()
    for v in bm.verts:
        if v.is_boundary or any(e.index in sharp for e in v.link_edges):
            pinned.add(v.index)
    bvh = bvh or body_bvh()
    for v in bm.verts:
        u, vv = v.co.x / ku, v.co.y / kv
        hit, _n, P = body_point(fr, u, vv, bvh=bvh, inside_out=inside_out)
        d = ray_dir(fr, u)
        if hit is None:
            hit = P + d * 10.0
        off = offset + (offset_fn(u, vv) if offset_fn else 0.0)
        v.co = hit + d * off
    for _k in range(relax):
        free = [v for v in bm.verts if v.index not in pinned]
        bmesh.ops.smooth_vert(bm, verts=free, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    A_, w_ = fr[0], fr[2]
    vote = 0.0                               # faces must point away from the limb / torso axis
    for f in bm.faces:
        c = f.calc_center_median()
        r = (c - A_) - w_ * (c - A_).dot(w_)
        vote += f.calc_area() * (1.0 if f.normal.dot(r) > 0 else -1.0)
    if vote < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    for e in bm.edges:
        if e.index in sharp:
            e.smooth = False
    o = new_obj(name, bm, collection, [material])
    if thick > 0:
        add_mod(o, 'SOLIDIFY', thickness=thick, offset=-1.0, use_even_offset=True, use_rim=True)
    if chamfer > 0:
        b = add_mod(o, 'BEVEL', width=chamfer, segments=1, limit_method='ANGLE')
        b.angle_limit = math.radians(bevel_angle)
        b.harden_normals = False
    apply_mods(o)
    smooth(o, shade)
    return o


def ridge(c, w, h):
    """Triangular ridge across a parameter: h at c, falling to 0 at c +- w (put creases at c and c +- w)."""
    return lambda x: h * max(0.0, 1.0 - abs(x - c) / w)


def cutter_prism(pts2d, center, n, up_vec, depth_in, height_out):
    """A prism whose cross-section is pts2d (local x along side, y along up) on the plane through center with normal n."""
    n = Vector(n).normalized()
    up = (Vector(up_vec) - n * Vector(up_vec).dot(n)).normalized()
    side = up.cross(n).normalized()
    bm = bmesh.new()
    bot = [bm.verts.new(center + side * x + up * y - n * depth_in) for x, y in pts2d]
    top = [bm.verts.new(center + side * x + up * y + n * height_out) for x, y in pts2d]
    k = len(pts2d)
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(k):
        bm.faces.new((bot[i], bot[(i + 1) % k], top[(i + 1) % k], top[i]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def ring2d(r, seg=40, a0=0.0, a1=360.0):
    return [(r * math.cos(math.radians(lerp(a0, a1, i / seg))), r * math.sin(math.radians(lerp(a0, a1, i / seg)))) for i in range(seg)]


def reactor(name, plate, p, n, R=1.8, up=(0, 0, 1), depth=0.55, segs=6, material="M_Grif_GlowOrange", cut=True):
    """A flush light built into the armor: round socket, dark metal frame level with the surface,
    a glowing core and a ring of glowing segments set just below the frame. Returns (glow, frame)."""
    n = Vector(n).normalized()
    if cut:
        boolean(plate, new_obj(name + "_cut", cutter_prism(ring2d(R + 0.06, 48), p, n, up, depth, 3.0)))
    fr_bm = cutter_prism(ring2d(R, 48), p, n, up, depth, 0.06)
    frame_o = new_obj(name + "_Frame", fr_bm, "Armor", ["M_Grif_ArmorEdge"])
    glow_bm = bmesh.new()
    pockets = []
    core = ring2d(R * 0.36, 32)
    pockets.append(core)
    gap = 360.0 / segs
    for k in range(segs):
        a0, a1 = k * gap + gap * 0.12, (k + 1) * gap - gap * 0.12
        outer = [(R * 0.82 * math.cos(math.radians(lerp(a0, a1, i / 6))), R * 0.82 * math.sin(math.radians(lerp(a0, a1, i / 6))))
                 for i in range(7)]
        inner = [(R * 0.52 * math.cos(math.radians(lerp(a1, a0, i / 6))), R * 0.52 * math.sin(math.radians(lerp(a1, a0, i / 6))))
                 for i in range(7)]
        pockets.append(outer + inner)
    for pk in pockets:
        boolean(frame_o, new_obj(name + "_pk", cutter_prism(pk, p, n, up, 0.3, 1.0)))
        g = cutter_prism(pk, p, n, up, 0.3, -0.12)
        tmp = D.meshes.new("tmp_glow")
        g.to_mesh(tmp)
        g.free()
        glow_bm.from_mesh(tmp)
        D.meshes.remove(tmp)
    glow = new_obj(name, glow_bm, "Glow", [material])
    b = add_mod(frame_o, 'BEVEL', width=0.05, segments=1, limit_method='ANGLE')
    apply_mods(frame_o)
    smooth(frame_o, 30)
    smooth(glow, 30)
    return glow, frame_o


def slit(name, plate, pts, nrms, width=0.45, depth=0.3, material="M_Grif_GlowOrange"):
    """A short glowing slit cut into a plate (straight accent light)."""
    return glow_line(plate, pts, nrms, width, name, material, depth=depth)


def box_part(name, center, x_axis, z_axis, size, material="M_Grif_ArmorEdge", collection="Armor", chamfer=0.2):
    """An oriented box (buckles, clips, pouches) with a crisp chamfer."""
    z = Vector(z_axis).normalized()
    x = (Vector(x_axis) - z * Vector(x_axis).dot(z)).normalized()
    y = z.cross(x).normalized()
    M = Matrix((x, y, z)).transposed().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ M, verts=bm.verts)
    o = new_obj(name, bm, collection, [material])
    if chamfer > 0:
        add_mod(o, 'BEVEL', width=chamfer, segments=1)
        apply_mods(o)
    smooth(o, 30)
    return o



def miter_strip(pts, nrms, width, up, down):
    # strip through corner points only, with mitred joints (no self-overlap at sharp zigzag turns)
    bm = bmesh.new()
    n = len(pts)
    rings = []
    for i in range(n):
        p, nr = Vector(pts[i]), Vector(nrms[i]).normalized()
        if 0 < i < n - 1:
            t1 = (Vector(pts[i]) - Vector(pts[i - 1])).normalized()
            t2 = (Vector(pts[i + 1]) - Vector(pts[i])).normalized()
            t = (t1 + t2).normalized()
            side = nr.cross(t).normalized()
            sc = 1.0 / max(0.35, side.dot(nr.cross(t1).normalized()))
        else:
            t = (Vector(pts[min(i + 1, n - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
            side = nr.cross(t).normalized()
            sc = 1.0
        w = width / 2 * sc
        rings.append([bm.verts.new(p + side * w + nr * up), bm.verts.new(p - side * w + nr * up),
                      bm.verts.new(p - side * w - nr * down), bm.verts.new(p + side * w - nr * down)])
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def zig_glow(plate, fr, n_teeth, amp, u_c, v0, v1, name, width=1.0, depth=0.35):
    # orange zigzag light cut into a plate: one mitred cutter, then a slightly smaller glowing insert
    total = n_teeth * 2
    corners = [(u_c + (amp if k % 2 else -amp) * (0.0 if k in (0, total) else 1.0), lerp(v0, v1, k / total))
               for k in range(total + 1)]
    pts, nrms = plate_points(plate, fr, corners)
    boolean(plate, new_obj(name + "_cut", miter_strip(pts, nrms, width, 3.0, depth)))
    g = new_obj(name, miter_strip(pts, nrms, width - 0.06, -0.06, depth - 0.01), "Glow", ["M_Grif_GlowOrange"])
    smooth(g, 30)
    return g
