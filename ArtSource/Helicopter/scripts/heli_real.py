
# Realistic copy of the helicopter: the four game meshes are joined (each face tagged with its part), unwrapped into
# one 4K atlas, given *_Real procedural materials (real_lib + panel lines, rivets, rain streaks, exhaust soot,
# tread plate floor, the Oxwell Corporation logo on both sides and on the tail), baked (BaseColor, Roughness, Metallic, Normal, Emissive), then split back into the four meshes
# with one textured material M_Heli_Real (+ the glass slot) and exported to ArtSource/Helicopter/Real.
exec(bpy.data.texts['heli_lib.py'].as_string(), globals())
exec(bpy.data.texts['real_lib.py'].as_string(), globals())
import os
_kind0 = _kind
HK = {"M_Heli_Paint": "hard", "M_Heli_Interior": "hard", "M_Heli_Floor": "metal", "M_Heli_Dark": "visor",
      "M_Heli_Metal": "metal", "M_Heli_Seat": "fabric", "M_Heli_Tip": "hard", "M_Heli_Glass": "visor",
      "M_Heli_Red": "hard", "M_Heli_Gun": "metal", "M_Heli_Screen": "glow", "M_Heli_GlowRed": "glow", "M_Heli_GlowGreen": "glow",
      "M_Heli_GlowWhite": "glow"}


def _kind(name):
    return HK.get(name, _kind0(name))


RES = globals().get("RES", 4096)
OUT = os.path.join(os.path.dirname(D.filepath), "Real")
MAPS = [("BaseColor", True), ("Roughness", False), ("Metallic", False), ("Normal", False), ("Emissive", True)]
PARTS = ["SM_Heli_Body", "SM_Heli_Door", "SM_Heli_MainRotor", "SM_Heli_TailRotor"]
HUBS = {"SM_Heli_MainRotor": Vector((0.0, 0.0, 320.0)), "SM_Heli_TailRotor": Vector((-880.0, -22.0, 330.0))}
TMP = "HeliRealTmp"


def panels(m, sx, sz, soot=False, streaks=True, tread=False):
    nt = m.node_tree
    b = NB(nt)
    b.x = -2600
    bsdf = next(nd for nd in nt.nodes if nd.type == 'BSDF_PRINCIPLED')
    tc = b.n("ShaderNodeTexCoord")
    sep = b.n("ShaderNodeSeparateXYZ")
    b.l(tc.outputs["Object"], sep.inputs[0])
    X, Y, Z = sep.outputs[0], sep.outputs[1], sep.outputs[2]

    def dline(coord, s):
        f = b.math('FRACT', b.math('DIVIDE', coord, s))
        return b.math('MULTIPLY', b.math('MINIMUM', f, b.math('SUBTRACT', 1.0, f)), s)

    bc = bsdf.inputs["Base Color"]
    col = bc.links[0].from_socket if bc.is_linked else None
    if col is None:
        rgb = b.n("ShaderNodeRGB")
        rgb.outputs[0].default_value = tuple(bc.default_value)
        col = rgb.outputs[0]
    height = None
    if tread:
        U = b.math('MULTIPLY', b.math('ADD', X, Y), 0.7071)
        V = b.math('MULTIPLY', b.math('SUBTRACT', X, Y), 0.7071)
        b1 = b.math('MULTIPLY', b.ramp(dline(U, 3.2), 0.45, 0.25), b.ramp(dline(V, 6.4), 1.9, 1.4))
        U2 = b.math('ADD', U, 1.6)
        V2 = b.math('ADD', V, 3.2)
        b2 = b.math('MULTIPLY', b.ramp(dline(V2, 3.2), 0.45, 0.25), b.ramp(dline(U2, 6.4), 1.9, 1.4))
        height = b.math('MAXIMUM', b1, b2)
        col = b.mixc(b.math('MULTIPLY', height, 0.25), col, (0.16, 0.16, 0.16, 1.0))
    else:
        dx, dz = dline(X, sx), dline(Z, sz)
        line = b.math('MAXIMUM', b.ramp(dx, 0.22, 0.07), b.ramp(dz, 0.22, 0.07))
        dzr, dxr = dline(Z, 4.0), dline(X, 4.0)
        dxo = b.math('ABSOLUTE', b.math('SUBTRACT', dx, 1.1))
        dzo = b.math('ABSOLUTE', b.math('SUBTRACT', dz, 1.1))
        r1 = b.math('SQRT', b.math('ADD', b.math('MULTIPLY', dxo, dxo), b.math('MULTIPLY', dzr, dzr)))
        r2 = b.math('SQRT', b.math('ADD', b.math('MULTIPLY', dzo, dzo), b.math('MULTIPLY', dxr, dxr)))
        rivet = b.math('MAXIMUM', b.ramp(r1, 0.36, 0.2), b.ramp(r2, 0.36, 0.2))
        col = b.mixc(b.math('MULTIPLY', line, 0.65), col, (0.008, 0.009, 0.008, 1.0))
        col = b.mixc(b.math('MULTIPLY', rivet, 0.18), col, (0.35, 0.36, 0.34, 1.0))
        height = b.math('ADD', b.math('MULTIPLY', line, -1.0), b.math('MULTIPLY', rivet, 0.6))
    if streaks:
        mp = b.n("ShaderNodeMapping", vector_type='POINT')
        mp.inputs["Scale"].default_value = (0.3, 0.3, 0.018)
        b.l(tc.outputs["Object"], mp.inputs["Vector"])
        st = b.ramp(b.noise(mp.outputs[0], 1.0, 4.0, 0.6), 0.52, 0.72)
        col = b.mixc(b.math('MULTIPLY', st, 0.35), col, (0.03, 0.034, 0.028, 1.0))
    if soot:
        s1 = b.math('MULTIPLY', b.ramp(Z, 232.0, 275.0), b.ramp(X, -175.0, -270.0))
        s1 = b.math('MULTIPLY', s1, b.ramp(b.math('ABSOLUTE', Y), 125.0, 45.0))
        s1 = b.math('MULTIPLY', s1, b.ramp(X, -620.0, -430.0))
        s1 = b.math('MULTIPLY', s1, b.ramp(b.noise(tc.outputs["Object"], 0.05, 3.0), 0.3, 0.7))
        col = b.mixc(b.math('MULTIPLY', s1, 0.75), col, (0.006, 0.006, 0.006, 1.0))
    b.l(col, bc)
    nrm_in = bsdf.inputs["Normal"]
    prev = nrm_in.links[0].from_socket if nrm_in.is_linked else None
    bp = b.n("ShaderNodeBump", i_Strength=0.45, i_Distance=0.12)
    b.l(height, bp.inputs["Height"])
    if prev is not None:
        b.l(prev, bp.inputs["Normal"])
    b.l(bp.outputs["Normal"], nrm_in)


LOGO_IMG = os.path.join(os.path.dirname(os.path.dirname(D.filepath)), "Logo", "T_Oxwell_Logo_Dark.png")
# (x centre, z centre, width, height, side (+1 = left / +Y, -1 = right / -Y), min |y|) in Blender cm
LOGOS = [(-330.0, 182.0, 90.0, 90.0, 1.0, 40.0), (-330.0, 182.0, 90.0, 90.0, -1.0, 40.0),
         (-900.0, 340.0, 64.0, 64.0, 1.0, 2.0)]


def logo(m):
    # Oxwell Corporation logo projected onto the paint from the side (object space), clipped outside its square
    img = D.images.load(LOGO_IMG, check_existing=True)
    img.colorspace_settings.name = 'sRGB'
    nt = m.node_tree
    b = NB(nt)
    b.x = -3400
    bsdf = next(nd for nd in nt.nodes if nd.type == 'BSDF_PRINCIPLED')
    tc = b.n("ShaderNodeTexCoord")
    sep = b.n("ShaderNodeSeparateXYZ")
    b.l(tc.outputs["Object"], sep.inputs[0])
    X, Y, Z = sep.outputs[0], sep.outputs[1], sep.outputs[2]
    geo = b.n("ShaderNodeNewGeometry")
    ns = b.n("ShaderNodeSeparateXYZ")
    b.l(geo.outputs["Normal"], ns.inputs[0])
    bc = bsdf.inputs["Base Color"]
    col = bc.links[0].from_socket
    for x0, z0, w, h, sg, ymin in LOGOS:
        u = b.math('ADD', b.math('DIVIDE', b.math('MULTIPLY', b.math('SUBTRACT', X, x0), -sg), w), 0.5)
        v = b.math('ADD', b.math('DIVIDE', b.math('SUBTRACT', Z, z0), h), 0.5)
        cmb = b.n("ShaderNodeCombineXYZ")
        b.l(u, cmb.inputs[0])
        b.l(v, cmb.inputs[1])
        tex = b.n("ShaderNodeTexImage", extension='CLIP', interpolation='Cubic')
        tex.image = img
        b.l(cmb.outputs[0], tex.inputs["Vector"])
        mask = b.math('MULTIPLY', b.ramp(b.math('MULTIPLY', ns.outputs[1], sg), 0.2, 0.45),
                      b.ramp(b.math('MULTIPLY', Y, sg), ymin - 3.0, ymin))
        fac = b.math('MULTIPLY', b.math('MULTIPLY', tex.outputs["Alpha"], mask), 0.94)
        col = b.mixc(fac, col, b.mixc(1.0, tex.outputs["Color"], (0.86, 0.86, 0.86, 1.0), 'MULTIPLY'))
    b.l(col, bc)



def view3d():
    for win in C.window_manager.windows:
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                reg = next(r for r in area.regions if r.type == 'WINDOW')
                return win, area, reg


def setup():
    real = D.collections.get("Real")
    if real is None:
        real = D.collections.new("Real")
        coll("Helicopter").children.link(real)
    C.view_layer.layer_collection.children["Helicopter"].children["Real"].exclude = False
    for n in [o.name for o in real.objects]:
        remove(n)
    remove(TMP)
    cps = []
    for i, nm in enumerate(PARTS):
        src = D.objects[nm]
        me = src.data.copy()
        if nm in HUBS:
            me.transform(Matrix.Translation(HUBS[nm]))
        o = D.objects.new("R_" + nm, me)
        real.objects.link(o)
        a = me.attributes.new("hpart", 'INT', 'FACE')
        a.data.foreach_set("value", [i] * len(me.polygons))
        cps.append(o)
    o = join_into(TMP, cps, "Real")
    me = o.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name="UVMap")
    done = {}
    for i, m in enumerate(me.materials):
        if m is None:
            continue
        if m.name not in done:
            r = realize(m)
            k = HK.get(m.name)
            if m.name == "M_Heli_Paint":
                panels(r, 62.0, 48.0, soot=True)
                logo(r)
            elif m.name == "M_Heli_Interior":
                panels(r, 80.0, 60.0, streaks=False)
            elif m.name == "M_Heli_Floor":
                panels(r, 0, 0, streaks=False, tread=True)
            done[m.name] = r
        me.materials[i] = done[m.name]
    win, area, reg = view3d()
    for x in C.view_layer.objects:
        x.select_set(False)
    o.select_set(True)
    C.view_layer.objects.active = o
    with C.temp_override(window=win, area=area, region=reg, active_object=o, object=o, selected_objects=[o],
                         selected_editable_objects=[o]):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.002, area_weight=0.0,
                                 correct_aspect=True, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
    for k, color in MAPS:
        nm = "Heli_" + k
        im = D.images.get(nm)
        if im:
            D.images.remove(im)
        im = D.images.new(nm, RES, RES, alpha=False, float_buffer=False)
        im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
    for m in me.materials:
        nd = m.node_tree.nodes.get("BakeTarget") or m.node_tree.nodes.new("ShaderNodeTexImage")
        nd.name = "BakeTarget"
        nd.location = (400, -500)
    return {"mats": [m.name for m in me.materials], "tris": sum(len(p.vertices) - 2 for p in me.polygons)}


def bake(kind):
    o = D.objects[TMP]
    scn = C.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.device = 'GPU'
    scn.cycles.samples = {"BaseColor": 32, "Roughness": 16, "Normal": 4, "Metallic": 1, "Emissive": 1}[kind]
    scn.cycles.use_denoising = False
    im = D.images["Heli_" + kind]
    for m in o.data.materials:
        nd = m.node_tree.nodes["BakeTarget"]
        nd.image = im
        m.node_tree.nodes.active = nd
    for x in C.view_layer.objects:
        x.select_set(False)
    o.hide_set(False)
    o.select_set(True)
    C.view_layer.objects.active = o
    kw = dict(use_selected_to_active=False, margin=8, margin_type='EXTEND', use_clear=True, target='IMAGE_TEXTURES')
    if kind in ("Metallic", "Emissive"):
        swaps = []
        for m in o.data.materials:
            nt = m.node_tree
            out = next(nd for nd in nt.nodes if nd.type == 'OUTPUT_MATERIAL' and nd.is_active_output)
            bsdf = next(nd for nd in nt.nodes if nd.type == 'BSDF_PRINCIPLED')
            em = nt.nodes.new("ShaderNodeEmission")
            src = bsdf.inputs["Metallic" if kind == "Metallic" else "Emission Color"]
            if src.is_linked:
                nt.links.new(src.links[0].from_socket, em.inputs["Color"])
            elif kind == "Metallic":
                v = src.default_value
                em.inputs["Color"].default_value = (v, v, v, 1.0)
            else:
                c = src.default_value
                k = 1.0 if bsdf.inputs["Emission Strength"].default_value > 0.0 else 0.0
                em.inputs["Color"].default_value = (c[0] * k, c[1] * k, c[2] * k, 1.0)
            old = out.inputs["Surface"].links[0].from_socket
            nt.links.new(em.outputs[0], out.inputs["Surface"])
            swaps.append((nt, out, old, em))
        bpy.ops.object.bake(type='EMIT', **kw)
        for nt, out, old, em in swaps:
            nt.links.new(old, out.inputs["Surface"])
            nt.nodes.remove(em)
    elif kind == "BaseColor":
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, **kw)
    elif kind == "Roughness":
        bpy.ops.object.bake(type='ROUGHNESS', **kw)
    elif kind == "Normal":
        bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', **kw)
    os.makedirs(OUT, exist_ok=True)
    im.filepath_raw = os.path.join(OUT, im.name + ".png")
    im.file_format = 'PNG'
    im.save()
    return im.filepath_raw


def finalize():
    o = D.objects[TMP]
    M = D.materials.get("M_Heli_Real") or D.materials.new("M_Heli_Real")
    M.use_nodes = True
    nt = M.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    tex = {}
    for i, (k, color) in enumerate(MAPS):
        nd = nt.nodes.new("ShaderNodeTexImage")
        nd.name = k
        im = D.images["Heli_" + k]
        im.filepath = os.path.join(OUT, im.name + ".png")
        nd.image = im
        nd.location = (-700, 300 - 280 * i)
        tex[k] = nd
    nt.links.new(tex["BaseColor"].outputs[0], bsdf.inputs["Base Color"])
    nt.links.new(tex["Roughness"].outputs[0], bsdf.inputs["Roughness"])
    nt.links.new(tex["Metallic"].outputs[0], bsdf.inputs["Metallic"])
    nm_ = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex["Normal"].outputs[0], nm_.inputs["Color"])
    nt.links.new(nm_.outputs[0], bsdf.inputs["Normal"])
    nt.links.new(tex["Emissive"].outputs[0], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 4.0
    me = o.data
    glass_idx = [i for i, m in enumerate(me.materials) if m is not None and m.name.startswith("M_Heli_Glass")]
    mi = [0] * len(me.polygons)
    me.polygons.foreach_get("material_index", mi)
    newi = [1 if i in glass_idx else 0 for i in mi]
    me.materials.clear()
    me.materials.append(M)
    me.materials.append(mat("M_Heli_Glass"))
    me.polygons.foreach_set("material_index", newi)
    me.update()
    hp = [0] * len(me.polygons)
    me.attributes["hpart"].data.foreach_get("value", hp)
    real = coll("Real")
    info = {}
    os.makedirs(OUT, exist_ok=True)
    for i, nm in enumerate(PARTS):
        rn = nm + "_Real"
        remove(rn)
        m2 = me.copy()
        b = bmesh.new()
        b.from_mesh(m2)
        lay = b.faces.layers.int.get("hpart")
        bmesh.ops.delete(b, geom=[f for f in b.faces if f[lay] != i], context='FACES')
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
        if nm in HUBS:
            bmesh.ops.translate(b, vec=-HUBS[nm], verts=b.verts)
        b.to_mesh(m2)
        b.free()
        m2.name = rn
        p = D.objects.new(rn, m2)
        real.objects.link(p)
        if nm in HUBS:
            p.location = HUBS[nm]
        sel = [p]
        for u in [x for x in D.objects if x.name.startswith("UCX_" + nm + "_")]:
            remove("UCX_" + rn + u.name[len("UCX_" + nm):])
            cu = D.objects.new("UCX_" + rn + u.name[len("UCX_" + nm):], u.data.copy())
            real.objects.link(cu)
            cu.display_type = 'WIRE'
            cu.hide_render = True
            sel.append(cu)
        loc = p.location.copy()
        p.location = (0.0, 0.0, 0.0)
        path = os.path.join(OUT, rn + ".fbx")
        for x in C.view_layer.objects:
            x.select_set(False)
        with C.temp_override(selected_objects=sel, active_object=p):
            bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                                     global_scale=1.0, apply_scale_options='FBX_SCALE_NONE', axis_forward='-Z',
                                     axis_up='Y', mesh_smooth_type='FACE', use_mesh_modifiers=True, bake_anim=False,
                                     path_mode='RELATIVE')
        p.location = loc
        info[rn] = {"tris": sum(len(q.vertices) - 2 for q in m2.polygons), "mb": round(os.path.getsize(path) / 1e6, 2)}
    o.hide_set(True)
    return info
