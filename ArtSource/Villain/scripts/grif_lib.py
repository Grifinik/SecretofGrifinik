# Grifinik armour: shared Blender helpers (units: 1 BU = 1 cm, front of the character = -Y, up = +Z)
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

C = bpy.context
D = bpy.data


def coll(name):
    return D.collections[name]


def mat(name):
    return D.materials[name]


def remove(name):
    o = D.objects.get(name)
    if o:
        me = o.data if o.type == 'MESH' else None
        D.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            D.meshes.remove(me)


def new_obj(name, bm_or_mesh, collection="WIP", materials=()):
    remove(name)
    if isinstance(bm_or_mesh, bmesh.types.BMesh):
        me = D.meshes.new(name)
        bm_or_mesh.to_mesh(me)
        bm_or_mesh.free()
    else:
        me = bm_or_mesh
    o = D.objects.new(name, me)
    coll(collection).objects.link(o)
    for m in materials:
        me.materials.append(mat(m))
    return o


def move_to(o, collection):
    for c in list(o.users_collection):
        c.objects.unlink(o)
    coll(collection).objects.link(o)


def select_only(o):
    bpy.context.view_layer.update()
    for x in list(bpy.context.view_layer.objects):
        if x is not None:
            try:
                x.select_set(False)
            except Exception:
                pass
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def apply_mods(o):
    temp = o.name not in bpy.context.view_layer.objects
    if temp:
        bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.update()
    try:
        return _apply_mods(o)
    finally:
        if temp:
            bpy.context.scene.collection.objects.unlink(o)


def _apply_mods(o):
    dg = C.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = D.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    old = o.data
    o.modifiers.clear()
    o.data = me
    if old.users == 0:
        D.meshes.remove(old)
    return o


def add_mod(o, kind, **kw):
    m = o.modifiers.new(kind.lower(), kind)
    for k, v in kw.items():
        setattr(m, k, v)
    return m


def boolean(o, cutter, op='DIFFERENCE', apply=True, delete_cutter=True):
    m = o.modifiers.new("bool", 'BOOLEAN')
    m.operation = op
    m.solver = 'EXACT'
    m.object = cutter
    try:
        cutter.hide_set(True)
    except RuntimeError:
        pass
    if apply:
        apply_mods(o)
        if delete_cutter:
            remove(cutter.name)
    return o


def smooth(o, angle=35.0):
    o.data.shade_smooth()
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o], selected_editable_objects=[o]):
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle), keep_sharp_edges=True)
    return o


def bvh_of(o):
    dg = C.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    bm = bmesh.new()
    bm.from_mesh(ev.to_mesh())
    bm.transform(o.matrix_world)
    ev.to_mesh_clear()
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


def project(bvh, center, direction, far=80.0):
    """Point on the surface hit from outside, coming in along -direction towards center."""
    d = Vector(direction).normalized()
    origin = Vector(center) + d * far
    hit, nrm, _i, _dist = bvh.ray_cast(origin, -d, far * 2)
    if hit is None:
        return None, None
    if nrm.dot(d) < 0:
        nrm = -nrm
    return hit, nrm


def strip_bm(pts, nrms, width, up=0.3, down=0.3, closed=False, ups=None, widths=None):
    """A rectangular-section strip along pts lying on a surface with normals nrms.
    width: across the surface; up/down: above/below the surface (along the normal)."""
    bm = bmesh.new()
    n = len(pts)
    rings = []
    for i in range(n):
        p, nr = Vector(pts[i]), Vector(nrms[i]).normalized()
        a = Vector(pts[(i - 1) % n] if closed else pts[max(i - 1, 0)])
        b = Vector(pts[(i + 1) % n] if closed else pts[min(i + 1, n - 1)])
        t = (b - a).normalized()
        side = nr.cross(t).normalized()
        w = (widths[i] if widths else width) / 2
        u = ups[i] if ups else up
        ring = [bm.verts.new(p + side * w + nr * u), bm.verts.new(p - side * w + nr * u),
                bm.verts.new(p - side * w - nr * down), bm.verts.new(p + side * w - nr * down)]
        rings.append(ring)
    segs = n if closed else n - 1
    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % n]
        for k in range(4):
            bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
    if not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def surface_path(bvh, center, dirs):
    pts, nrms = [], []
    for d in dirs:
        p, n = project(bvh, center, d)
        if p is not None:
            pts.append(p)
            nrms.append(n)
    return pts, nrms


def sph(az_deg, el_deg):
    """Direction from azimuth (0 = front -Y, +90 = character's left +X) and elevation (deg)."""
    az, el = math.radians(az_deg), math.radians(el_deg)
    return Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))


def quad_sphere(cuts=10):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=cuts, use_grid_fill=True)
    for v in bm.verts:
        v.co = v.co.normalized()
    return bm


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)



# ---- preview: the main 3D view looks through PreviewCam in rendered mode (Claude screenshots it)
def _sun(name, strength, color, direction, angle=0.35):
    o = D.objects.get(name)
    if o is None or o.type != 'LIGHT' or o.data.type != 'SUN':
        if o is not None:
            D.objects.remove(o, do_unlink=True)
        o = D.objects.new(name, D.lights.new(name, 'SUN'))
        C.scene.collection.objects.link(o)
    o.data.energy = strength
    o.data.color = color
    o.data.angle = angle
    o.rotation_euler = (-Vector(direction)).to_track_quat('-Z', 'Y').to_euler()
    return o


def preview(center, dist, az=25.0, el=8.0, lens=60.0, hide=("Reference", "WIP"), key=1.0, overlays=False):
    scn = C.scene
    center = Vector(center)
    cam = D.objects.get("PreviewCam")
    if cam is None:
        cam = D.objects.new("PreviewCam", D.cameras.new("PreviewCam"))
        scn.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.clip_start = 1.0
    cam.data.clip_end = 10000.0
    cam.location = center + sph(az, el) * dist
    cam.rotation_euler = (center - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scn.camera = cam
    _sun("PrevKey", 4.0 * key, (1.0, 0.95, 0.9), sph(az + 45, el + 35))
    _sun("PrevRim", 7.0, (0.7, 0.82, 1.0), sph(az + 160, el + 25))
    _sun("PrevFill", 0.8, (0.9, 0.9, 1.0), sph(az - 70, el - 5))
    w = scn.world or D.worlds.new("World")
    scn.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.02, 0.021, 0.025, 1)
        bg.inputs[1].default_value = 1.0
    for cname in ("Reference", "WIP", "Armor", "Glow", "Export"):
        lc = C.view_layer.layer_collection.children["Grifinik"].children.get(cname)
        if lc:
            lc.exclude = (cname in hide) or (cname == "Export" and "show_export" not in hide)
    try:
        scn.view_settings.view_transform = 'AgX'
        scn.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    for win in C.window_manager.windows:
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                sp = area.spaces.active
                sp.region_3d.view_perspective = 'CAMERA'
                sp.shading.type = 'RENDERED'
                sp.overlay.show_overlays = overlays
                sp.clip_start = 1.0
                sp.clip_end = 10000.0
                for reg in area.regions:
                    if reg.type == 'WINDOW':
                        with C.temp_override(window=win, area=area, region=reg):
                            bpy.ops.view3d.view_center_camera()
    return {"camera": [round(x, 1) for x in cam.location]}


# ======================================================================================================
# Body armour helpers: plates fitted on the mannequin (a smoothed copy of it: "BodySmooth")
# ======================================================================================================
def body_smooth():
    o = D.objects.get("BodySmooth")
    if o is None:
        src = D.objects["Manny_Body"]
        me = src.data.copy()
        o = D.objects.new("BodySmooth", me)
        coll("WIP").objects.link(o)
        o.matrix_world = src.matrix_world.copy()
        o.vertex_groups.clear()
        r = o.modifiers.new("remesh", 'REMESH')
        r.mode = 'VOXEL'
        r.voxel_size = 0.9
        s = o.modifiers.new("smooth", 'SMOOTH')
        s.factor = 1.0
        s.iterations = 12
        apply_mods(o)
    return o


_BODY_BVH = None


def body_bvh():
    global _BODY_BVH
    if _BODY_BVH is None:
        _BODY_BVH = bvh_of(body_smooth())
    return _BODY_BVH


def frame(A, B, front=(0.0, -1.0, 0.0)):
    A, B = Vector(A), Vector(B)
    w = (B - A).normalized()
    f = Vector(front)
    f = (f - w * f.dot(w)).normalized()
    s = w.cross(f).normalized()
    if s.x < 0:
        s = -s
    return A, B, w, f, s


def ray_dir(fr, u_deg):
    A, B, w, f, s = fr
    u = math.radians(u_deg)
    return (f * math.cos(u) + s * math.sin(u)).normalized()


def body_point(fr, u_deg, v, bvh=None, inside_out=True, far=60.0):
    A, B, w, f, s = fr
    P = A + (B - A) * v
    d = ray_dir(fr, u_deg)
    bvh = bvh or body_bvh()
    if inside_out:
        hit, nrm, _i, dist = bvh.ray_cast(P, d, far)
    else:
        hit, nrm, _i, dist = bvh.ray_cast(P + d * far, -d, far * 2)
    if hit is None:
        return None, d, P
    if nrm.dot(d) < 0:
        nrm = -nrm
    return hit, nrm, P


def shell(name, fr, nu, nv, uv, offset=1.5, thick=0.8, material="M_Grif_Armor", bevel=0.25, bevel_angle=40.0,
          smooth_iter=3, collection="Armor", radial_offset=True, inside_out=True, offset_fn=None, shade=30.0):
    A, B, w, f, s = fr
    pos = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            si, tj = i / nu, j / nv
            u, v = uv(si, tj)
            hit, n, P = body_point(fr, u, v, inside_out=inside_out)
            d = ray_dir(fr, u)
            if hit is None:
                hit = P + d * 10.0
            off = offset + (offset_fn(si, tj) if offset_fn else 0.0)
            row.append(hit + (d if radial_offset else n) * off)
        pos.append(row)
    for _k in range(smooth_iter):
        new = [[p.copy() for p in row] for row in pos]
        for j in range(1, nv):
            for i in range(1, nu):
                avg = (pos[j][i - 1] + pos[j][i + 1] + pos[j - 1][i] + pos[j + 1][i]) / 4.0
                new[j][i] = pos[j][i].lerp(avg, 0.5)
        pos = new
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in row] for row in pos]
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    fc = bm.faces[len(bm.faces) // 2]
    u, v = uv(0.5, 0.5)
    if fc.normal.dot(ray_dir(fr, u)) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    o = new_obj(name, bm, collection, [material])
    if thick > 0:
        add_mod(o, 'SOLIDIFY', thickness=thick, offset=-1.0, use_even_offset=True, use_rim=True)
    if bevel > 0:
        b = add_mod(o, 'BEVEL', width=bevel, segments=2, limit_method='ANGLE')
        b.angle_limit = math.radians(bevel_angle)
    apply_mods(o)
    smooth(o, shade)
    return o


def plate_points(plate, fr, uvs, far=40.0):
    bvh = bvh_of(plate)
    A, B, w, f, s = fr
    pts, nrms = [], []
    for u, v in uvs:
        P = A + (B - A) * v
        d = ray_dir(fr, u)
        hit, nrm, _i, _dd = bvh.ray_cast(P + d * far, -d, far * 2)
        if hit is None:
            continue
        if nrm.dot(d) < 0:
            nrm = -nrm
        pts.append(hit)
        nrms.append(nrm)
    return pts, nrms


def glow_line(plate, pts, nrms, width, name, material, depth=0.35, collection="Glow", widths=None, rim=0.0):
    cw = [w + rim for w in widths] if widths else None
    boolean(plate, new_obj(name + "_cut", strip_bm(pts, nrms, width + rim, up=3.0, down=depth, widths=cw)))
    gw = [w - 0.06 for w in widths] if widths else None
    g = new_obj(name, strip_bm(pts, nrms, width - 0.06, up=-0.06, down=depth - 0.01, widths=gw), collection,
                [material])
    smooth(g, 60)
    return g


def orb(name, center, normal, radius=2.2, bezel=0.7, material="M_Grif_GlowOrange"):
    n = Vector(normal).normalized()
    rot = n.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=radius)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center) + n * (radius * 0.15)) @ rot, verts=bm.verts)
    g = new_obj(name, bm, "Glow", [material])
    smooth(g, 80)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=radius + bezel, radius2=radius + bezel * 0.6,
                          depth=radius * 0.9)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center) + n * (radius * 0.05)) @ rot, verts=bm.verts)
    ring = new_obj(name + "_Bezel", bm, "Armor", ["M_Grif_ArmorEdge"])
    hole = bmesh.new()
    bmesh.ops.create_cone(hole, cap_ends=True, segments=40, radius1=radius * 0.98, radius2=radius * 0.98,
                          depth=radius * 3)
    bmesh.ops.transform(hole, matrix=Matrix.Translation(Vector(center)) @ rot, verts=hole.verts)
    boolean(ring, new_obj(name + "_hole", hole))
    b = add_mod(ring, 'BEVEL', width=0.15, segments=2, limit_method='ANGLE')
    apply_mods(ring)
    smooth(ring, 40)
    return g, ring


def zigzag(n_teeth, amp, u_center, v0, v1, samples_per_tooth=1):
    pts = []
    total = n_teeth * 2
    for k in range(total + 1):
        t = k / total
        u = u_center + (amp if k % 2 else -amp) * (0.0 if k in (0, total) else 1.0)
        pts.append((u, lerp(v0, v1, t)))
    out = []
    for (ua, va), (ub, vb) in zip(pts, pts[1:]):
        for m in range(6):
            out.append((lerp(ua, ub, m / 6), lerp(va, vb, m / 6)))
    out.append(pts[-1])
    return out


def bone_pos(name, tail=False):
    arm = D.objects["root"]
    b = arm.data.bones[name]
    return arm.matrix_world @ (b.tail_local if tail else b.head_local)


def clean_view(on=True):
    for win in C.window_manager.windows:
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                sp = area.spaces.active
                sp.show_region_toolbar = not on
                sp.show_region_header = not on
                sp.show_region_tool_header = not on
                sp.show_gizmo = not on
                if on:
                    C.scene.render.resolution_x = area.width
                    C.scene.render.resolution_y = area.height
                for reg in area.regions:
                    if reg.type == 'WINDOW':
                        with C.temp_override(window=win, area=area, region=reg):
                            bpy.ops.view3d.view_center_camera()
    try:
        C.scene.view_settings.view_transform = 'Standard' if on else 'AgX'
        C.scene.view_settings.look = 'None'
    except Exception:
        pass


# ======================================================================================================
# v2 helpers: profiled strips (brows, blades, ridges) and BVHs over several objects
# ======================================================================================================
def bvh_multi(objs):
    dg = C.evaluated_depsgraph_get()
    verts, polys = [], []
    for o in objs:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        off = len(verts)
        verts += [o.matrix_world @ v.co for v in me.vertices]
        polys += [[off + i for i in p.vertices] for p in me.polygons]
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


def path_on(bvh, center, dir_fn, n, far=80.0):
    """Sample dir_fn(t), t in [0, 1], project onto bvh from outside. Misses are dropped (ts tells which t)."""
    ts, pts, nrms = [], [], []
    for i in range(n):
        t = i / (n - 1)
        p, nr = project(bvh, center, dir_fn(t), far)
        if p is not None:
            ts.append(t)
            pts.append(p)
            nrms.append(nr)
    return ts, pts, nrms


def profile_strip(pts, nrms, profile, widths, hscale=None, lift=None, closed=False, smooth_n=6):
    """Sweep a closed 2D profile [(s, h)] along pts. s is a fraction of the local width (-0.5..0.5) along
    side = normal x tangent, h is the height in cm along the surface normal (h > 0 is scaled by hscale).
    The surface normals are averaged along the path (smooth_n passes) so faceted surfaces don't make it wobble."""
    bm = bmesh.new()
    n = len(pts)
    nrms = [Vector(x).normalized() for x in nrms]
    for _k in range(smooth_n):
        nrms = [(nrms[max(i - 1, 0)] + 2.0 * nrms[i] + nrms[min(i + 1, n - 1)]).normalized() for i in range(n)]
    rings = []
    for i in range(n):
        p, nr = Vector(pts[i]), Vector(nrms[i]).normalized()
        a = Vector(pts[(i - 1) % n] if closed else pts[max(i - 1, 0)])
        b = Vector(pts[(i + 1) % n] if closed else pts[min(i + 1, n - 1)])
        t = (b - a).normalized()
        side = nr.cross(t).normalized()
        w = widths[i] if isinstance(widths, (list, tuple)) else widths
        hs = hscale[i] if hscale else 1.0
        lf = lift[i] if lift else 0.0
        ring = []
        for s, h in profile:
            hh = h * hs if h > 0 else h
            ring.append(bm.verts.new(p + side * (s * w) + nr * (hh + lf)))
        rings.append(ring)
    m = len(profile)
    segs = n if closed else n - 1
    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % n]
        for k in range(m):
            bm.faces.new((r0[k], r0[(k + 1) % m], r1[(k + 1) % m], r1[k]))
    if not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def piece(name, bm, collection="Armor", material="M_Grif_Armor", bevel=0.15, bevel_angle=40.0, shade=35.0, segments=2):
    o = new_obj(name, bm, collection, [material])
    if bevel > 0:
        b = add_mod(o, 'BEVEL', width=bevel, segments=segments, limit_method='ANGLE')
        b.angle_limit = math.radians(bevel_angle)
        apply_mods(o)
    smooth(o, shade)
    return o


RIDGE = [(-0.5, -0.4), (-0.5, 0.35), (0.0, 1.0), (0.5, 0.35), (0.5, -0.4)]
BAND = [(-0.5, -0.4), (-0.5, 1.0), (0.5, 1.0), (0.5, -0.4)]
