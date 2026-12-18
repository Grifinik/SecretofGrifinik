
# Helicopter (Mission 2 offshore + Mission 1 yard): shared helpers. 1 BU = 1 cm. Nose toward +X, up +Z.
# Unreal mapping on FBX import: Blender (x, y, z) -> Unreal (x, -y, z). So Unreal's right side (+y, the open
# cabin door in BP_OffshoreHeli) is Blender -Y. Sizes follow the gray box in Scripts/build_offshore.py.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import mathutils.noise as mnoise
D = bpy.data
C = bpy.context


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(a, b, x):
    if b == a:
        return 1.0 if x >= b else 0.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def coll(name):
    return D.collections[name]


def remove(name):
    o = D.objects.get(name)
    if o is None:
        return
    me = o.data if o.type == 'MESH' else None
    D.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        D.meshes.remove(me)


def remove_prefix(*prefixes):
    for n in [o.name for o in D.objects if o.name.startswith(prefixes)]:
        remove(n)


def pbr(name, color, metal=0.0, rough=0.5, emit=None, strength=0.0, transmission=0.0, alpha=1.0):
    m = D.materials.get(name) or D.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1.0)
        b.inputs["Emission Strength"].default_value = strength
    if transmission > 0.0:
        b.inputs["Transmission Weight"].default_value = transmission
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    m.diffuse_color = (*(emit if emit is not None else color), 1.0)
    return m


def heli_materials():
    pbr("M_Heli_Paint", (0.045, 0.048, 0.052), 0.0, 0.5)         # dark gunship gray (Oxwell Corporation)
    pbr("M_Heli_Interior", (0.10, 0.105, 0.11), 0.0, 0.7)
    pbr("M_Heli_Floor", (0.045, 0.045, 0.047), 0.6, 0.5)
    pbr("M_Heli_Dark", (0.018, 0.018, 0.02), 0.0, 0.6)            # rubber, black plastic, grilles
    pbr("M_Heli_Metal", (0.42, 0.42, 0.44), 1.0, 0.35)
    pbr("M_Heli_Seat", (0.11, 0.115, 0.095), 0.0, 0.9)            # seat webbing / cushions
    pbr("M_Heli_Tip", (0.42, 0.42, 0.41), 0.0, 0.45)             # rotor blade tip caps
    pbr("M_Heli_Gun", (0.025, 0.025, 0.027), 0.7, 0.4)           # door guns
    pbr("M_Heli_Glass", (0.05, 0.06, 0.065), 0.0, 0.05, transmission=1.0, alpha=0.35)
    pbr("M_Heli_GlowRed", (0.3, 0.0, 0.0), 0.0, 0.3, emit=(1.0, 0.05, 0.03), strength=6.0)
    pbr("M_Heli_GlowGreen", (0.0, 0.3, 0.0), 0.0, 0.3, emit=(0.05, 1.0, 0.2), strength=6.0)
    pbr("M_Heli_GlowWhite", (0.8, 0.8, 0.8), 0.0, 0.3, emit=(1.0, 0.95, 0.85), strength=6.0)
    pbr("M_Heli_Screen", (0.01, 0.02, 0.01), 0.0, 0.2, emit=(0.25, 0.7, 0.35), strength=1.5)


def mat(name):
    return D.materials[name]


def new_obj(name, bm, collection, mats, shade=35.0):
    remove(name)
    me = D.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = D.objects.new(name, me)
    coll(collection).objects.link(o)
    for m in mats:
        me.materials.append(mat(m))
    if shade:
        smooth(o, shade)
    return o


def smooth(o, angle=35.0):
    me = o.data
    me.shade_smooth()
    try:
        me.set_sharp_from_angle(angle=math.radians(angle))
    except Exception:
        pass


def add_mod(o, kind, **kw):
    m = o.modifiers.new(kind.lower(), kind)
    for k, v in kw.items():
        setattr(m, k, v)
    return m


def apply_mods(o):
    dg = C.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    old = o.data
    o.modifiers.clear()
    o.data = me
    nm = old.name
    if old.users == 0:
        D.meshes.remove(old)
    me.name = nm
    return o


def ring_pts(hw, zb, zt, zc, n_top, n_bot, seg):
    # superellipse cross-section (y, z); starts at the bottom (y=0, z=zb) and goes round through +y
    pts = []
    for k in range(seg):
        a = 2.0 * math.pi * k / seg - math.pi / 2.0
        c, s = math.cos(a), math.sin(a)
        n = n_top if s > 0 else n_bot
        y = hw * math.copysign(abs(c) ** (2.0 / n), c)
        z = zc + (zt - zc if s > 0 else zc - zb) * math.copysign(abs(s) ** (2.0 / n), s)
        pts.append((y, z))
    return pts


def catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def interp_sections(keys, xs):
    # keys: list of (x, params tuple); smooth Catmull-Rom between them (clamped ends); returns params at each x
    out = []
    K = len(keys)
    for x in xs:
        i = 0
        while i < K - 2 and x > keys[i + 1][0]:
            i += 1
        x0, x1 = keys[i][0], keys[i + 1][0]
        t = 0.0 if x1 == x0 else max(0.0, min(1.0, (x - x0) / (x1 - x0)))
        a = keys[max(i - 1, 0)][1]
        b = keys[i][1]
        c = keys[i + 1][1]
        d = keys[min(i + 2, K - 1)][1]
        out.append(tuple(catmull(a[j], b[j], c[j], d[j], t) for j in range(len(b))))
    return out


def loft(xs, params, seg, cap_front=True, cap_back=True, y0=0.0):
    # params per x: (hw, zb, zt, zc, n_top, n_bot)
    bm = bmesh.new()
    rings = []
    for x, p in zip(xs, params):
        tp = p[6] if len(p) > 6 else 0.0
        rp = ring_pts(p[0], p[1], p[2], p[3], p[4], p[5], seg)
        rp = [(y * (1.0 - tp * max(0.0, (z - p[3]) / max(1e-6, p[2] - p[3]))), z) for y, z in rp]
        rings.append([bm.verts.new((x, y0 + y, z)) for y, z in rp])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(seg):
            k2 = (k + 1) % seg
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    if cap_back:
        bm.faces.new(list(reversed(rings[0])))
    if cap_front:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm, rings


def cut(bm, plane_co, plane_no, sel=None):
    faces = [f for f in bm.faces if sel is None or sel(f.calc_center_median())]
    geom = faces + list({e for f in faces for e in f.edges}) + list({v for f in faces for v in f.verts})
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-4, plane_co=plane_co, plane_no=plane_no)


def box_bm(bm, center, size, rot=None):
    g = bmesh.ops.create_cube(bm, size=1.0)
    M = Matrix.Translation(center) @ (rot.to_4x4() if rot is not None else Matrix.Identity(4)) @ Matrix.Diagonal((*size, 1.0))
    bmesh.ops.transform(bm, matrix=M, verts=g['verts'])
    return g['verts']


def box(name, center, size, material, collection="Body", bevel=0.0, rot=None, segs=1):
    bm = bmesh.new()
    box_bm(bm, Vector(center), size, rot)
    o = new_obj(name, bm, collection, [material], shade=30.0)
    if bevel > 0:
        add_mod(o, 'BEVEL', width=bevel, segments=segs, limit_method='ANGLE')
        apply_mods(o)
        smooth(o, 30.0)
    return o


def cyl_bm(bm, p0, p1, r0, r1=None, seg=16, caps=True):
    p0, p1 = Vector(p0), Vector(p1)
    r1 = r0 if r1 is None else r1
    ax = p1 - p0
    L = ax.length
    g = bmesh.ops.create_cone(bm, cap_ends=caps, segments=seg, radius1=r0, radius2=r1, depth=L)
    M = Matrix.Translation((p0 + p1) / 2.0) @ Vector((0, 0, 1)).rotation_difference(ax.normalized()).to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=M, verts=g['verts'])
    return g['verts']


def cyl(name, p0, p1, r0, material, collection="Body", r1=None, seg=16, shade=40.0):
    bm = bmesh.new()
    cyl_bm(bm, p0, p1, r0, r1, seg)
    return new_obj(name, bm, collection, [material], shade=shade)


def tube_bm(bm, pts, radius, seg=12, caps=True, smooth_n=0):
    pts = [Vector(p) for p in pts]
    for _k in range(smooth_n):   # Chaikin corner cutting
        q = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            q += [a.lerp(b, 0.25), a.lerp(b, 0.75)]
        q.append(pts[-1])
        pts = q
    rings = []
    prev_n = None
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - p).normalized()
        elif i == len(pts) - 1:
            t = (p - pts[i - 1]).normalized()
        else:
            t = ((pts[i + 1] - p).normalized() + (p - pts[i - 1]).normalized()).normalized()
        if prev_n is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            n = (ref - t * ref.dot(t)).normalized()
        else:
            n = (prev_n - t * prev_n.dot(t)).normalized()
        prev_n = n
        b = t.cross(n)
        rr = radius(i / (len(pts) - 1)) if callable(radius) else radius
        rings.append([bm.verts.new(p + (n * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * rr)
                      for k in range(seg)])
    for a, c in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], c[(k + 1) % seg], c[k]))
    if caps:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    return rings


def tube(name, pts, radius, material, collection="Body", seg=12, smooth_n=2, shade=40.0):
    bm = bmesh.new()
    tube_bm(bm, pts, radius, seg, True, smooth_n)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm, collection, [material], shade=shade)


def extrude_profile_bm(bm, outline, depth, axis='Y', offset=0.0):
    # outline: closed 2D polygon in the plane normal to axis; extruded symmetrically by depth around offset
    vs0, vs1 = [], []
    for u, v in outline:
        if axis == 'Y':
            a, b = Vector((u, offset - depth / 2, v)), Vector((u, offset + depth / 2, v))
        elif axis == 'Z':
            a, b = Vector((u, v, offset - depth / 2)), Vector((u, v, offset + depth / 2))
        else:
            a, b = Vector((offset - depth / 2, u, v)), Vector((offset + depth / 2, u, v))
        vs0.append(bm.verts.new(a))
        vs1.append(bm.verts.new(b))
    n = len(outline)
    f0 = bm.faces.new(vs0)
    f1 = bm.faces.new(list(reversed(vs1)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vs0[i], vs0[j], vs1[j], vs1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return vs0 + vs1


def bvh_of(o):
    dg = C.evaluated_depsgraph_get()
    return BVHTree.FromObject(o, dg)


def join_into(name, parts, collection):
    remove(name)
    parts = [p for p in parts if p is not None]
    base = parts[0]
    with C.temp_override(active_object=base, selected_editable_objects=parts, selected_objects=parts):
        bpy.ops.object.join()
    base.name = name
    base.data.name = name
    return base


def preview(target=(0, 0, 150), dist=1600.0, az=35.0, el=12.0, lens=35.0, shading='MATERIAL', hide=()):
    cam = D.objects.get("PreviewCam")
    if cam is None:
        cd = D.cameras.new("PreviewCam")
        cam = D.objects.new("PreviewCam", cd)
        C.scene.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.clip_start = 5.0
    cam.data.clip_end = 100000.0
    t = Vector(target)
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
    cam.location = t + d * dist
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    C.scene.camera = cam
    for c in ("Body", "Interior", "Rotors", "Export"):
        lc = C.view_layer.layer_collection.children["Helicopter"].children.get(c)
        if lc:
            lc.hide_viewport = c in hide or (c == "Export" and "show_export" not in hide)
    for w in C.window_manager.windows:
        for ar in w.screen.areas:
            if ar.type == 'VIEW_3D':
                sp = ar.spaces[0]
                sp.region_3d.view_perspective = 'CAMERA'
                sp.overlay.show_overlays = False
                sp.shading.type = shading
                if shading == 'SOLID':
                    sp.shading.color_type = 'MATERIAL'
                    sp.shading.light = 'STUDIO'
                sp.clip_start = 1.0
                sp.clip_end = 100000.0
                ar.tag_redraw()


def clean_view(zoom=30.0):
    for w in C.window_manager.windows:
        for ar in w.screen.areas:
            if ar.type == 'VIEW_3D':
                sp = ar.spaces[0]
                sp.show_region_header = False
                sp.show_region_toolbar = False
                sp.show_region_ui = False
                sp.show_gizmo = False
                sp.region_3d.view_camera_zoom = zoom
                sp.region_3d.view_camera_offset = (0.0, 0.0)
                ar.tag_redraw()
