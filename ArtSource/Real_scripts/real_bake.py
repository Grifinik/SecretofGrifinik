# Realistic copies: SKM_<Name>_Real = the game mesh with new UVs. Its materials are swapped for the *_Real procedural
# ones (real_lib.realize), baked straight onto it (no high-to-low ray casting, which froze Blender), then replaced by one
# textured material M_<Name>_Real. Exports SKM_<Name>_Real.fbx + 4K PNGs (BaseColor, Roughness, Metallic, Normal,
# Emissive) into ArtSource/<Name>/Real.
exec(bpy.data.texts['real_lib.py'].as_string(), globals())
import os
C = bpy.context
NAME = [c for c in D.collections if c.name in ("Guard", "Villain", "Elite", "Squad", "Scientist")][0].name
RES = globals().get("RES", 4096)
OUT = os.path.join(os.path.dirname(D.filepath), "Real")
ARM = D.objects["root"]
MAPS = [("BaseColor", True), ("Roughness", False), ("Metallic", False), ("Normal", False), ("Emissive", True)]


def lr():
    return D.objects["SKM_" + NAME + "_Real"]


def view3d():
    for win in C.window_manager.windows:
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                reg = next(r for r in area.regions if r.type == 'WINDOW')
                return win, area, reg


def setup():
    lo = D.objects["SKM_" + NAME + "_Game"]
    real = D.collections.get("Real")
    if real is None:
        real = D.collections.new("Real")
        D.collections[NAME].children.link(real)
    C.view_layer.layer_collection.children[NAME].children["Real"].exclude = False
    for nm in ("SKM_" + NAME + "_HiReal", "SKM_" + NAME + "_Real"):
        o = D.objects.get(nm)
        if o:
            me = o.data
            D.objects.remove(o, do_unlink=True)
            if me.users == 0:
                D.meshes.remove(me)
    o = D.objects.new("SKM_" + NAME + "_Real", lo.data.copy())
    real.objects.link(o)
    o.matrix_world = lo.matrix_world.copy()
    for vg in lo.vertex_groups:
        o.vertex_groups.new(name=vg.name)
    me = o.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name="UVMap")
    for i, m in enumerate(me.materials):
        if m is not None:
            me.materials[i] = realize(m)
    # unwrap
    win, area, reg = view3d()
    for x in C.view_layer.objects:
        x.select_set(False)
    o.select_set(True)
    C.view_layer.objects.active = o
    with C.temp_override(window=win, area=area, region=reg, active_object=o, object=o, selected_objects=[o],
                         selected_editable_objects=[o]):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.0015, area_weight=0.0,
                                 correct_aspect=True, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
    # bake target images + a target node in every material
    for k, color in MAPS:
        nm = NAME + "_" + k
        im = D.images.get(nm)
        if im:
            D.images.remove(im)
        im = D.images.new(nm, RES, RES, alpha=False, float_buffer=False)
        im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
    for m in me.materials:
        nd = m.node_tree.nodes.new("ShaderNodeTexImage")
        nd.name = "BakeTarget"
        nd.location = (400, -500)
    return {"mats": [m.name for m in me.materials], "tris": sum(len(p.vertices) - 2 for p in me.polygons)}


def bake(kind):
    o = lr()
    scn = C.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.device = 'GPU'
    scn.cycles.samples = {"BaseColor": 8, "Roughness": 8, "Normal": 4, "Metallic": 1, "Emissive": 1}[kind]
    scn.cycles.use_denoising = False
    im = D.images[NAME + "_" + kind]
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
    o = lr()
    me = o.data
    M = D.materials.get("M_" + NAME + "_Real") or D.materials.new("M_" + NAME + "_Real")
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
        im = D.images[NAME + "_" + k]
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
    me.materials.clear()
    me.materials.append(M)
    me.polygons.foreach_set("material_index", [0] * len(me.polygons))
    me.update()
    o.parent = ARM
    o.matrix_parent_inverse = ARM.matrix_world.inverted()
    if not any(m.type == 'ARMATURE' for m in o.modifiers):
        am = o.modifiers.new("Armature", 'ARMATURE')
        am.object = ARM
    path = os.path.join(OUT, o.name + ".fbx")
    for x in C.view_layer.objects:
        x.select_set(False)
    with C.temp_override(selected_objects=[ARM, o], active_object=ARM):
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'ARMATURE', 'MESH'}, apply_unit_scale=True,
                                 global_scale=1.0, apply_scale_options='FBX_SCALE_NONE', axis_forward='-Z', axis_up='Y',
                                 add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X',
                                 armature_nodetype='NULL', use_armature_deform_only=False, mesh_smooth_type='FACE',
                                 bake_anim=False, use_mesh_modifiers=False, path_mode='RELATIVE')
    return {"fbx": path, "mb": round(os.path.getsize(path) / 1e6, 2)}
