
# Oxwell Corporation logo on both shoulders of a realistic character copy (SKM_<Name>_Real): projects
# ArtSource/Logo/T_Oxwell_Logo_Dark.png onto the outer upper arm (PATCH_F of the way from the shoulder joint to the
# elbow, PATCH_W cm wide) in a temporary copy of M_<Name>_Real, bakes that into a new BaseColor (keeps the old one as
# <Name>_BaseColor_noLogo.png) and puts M_<Name>_Real back. Run setup_patch(), look, then bake_patch().
import bpy, os, math, shutil
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D = bpy.data
C = bpy.context
NAME = [c.name for c in D.collections if c.name in ("Guard", "Villain", "Elite", "Squad", "Scientist")][0]
O = D.objects["SKM_" + NAME + "_Real"]
ARM = D.objects["root"]
OUT = os.path.join(os.path.dirname(D.filepath), "Real")
LOGO = os.path.join(os.path.dirname(os.path.dirname(D.filepath)), "Logo", "T_Oxwell_Logo_Dark.png")
PATCH_F = globals().get("PATCH_F", 0.25)
PATCH_W = globals().get("PATCH_W", 9.0)
PATCH_DY = globals().get("PATCH_DY", 0.0)


def frames():
    bvh = BVHTree.FromObject(O, C.evaluated_depsgraph_get())
    out = []
    for s, sg in (("l", 1.0), ("r", -1.0)):
        h0 = ARM.matrix_world @ ARM.pose.bones["upperarm_" + s].head
        h1 = ARM.matrix_world @ ARM.pose.bones["lowerarm_" + s].head
        a = (h1 - h0).normalized()
        n0 = Vector((abs(a.z) * sg, 0.0, abs(a.x))).normalized()
        c0 = h0 + (h1 - h0) * PATCH_F + Vector((0.0, PATCH_DY, 0.0))
        hit, nn, i, d = bvh.ray_cast(c0 + n0 * 40.0, -n0, 60.0)
        n = nn.normalized()
        V = (-a - n * (-a).dot(n)).normalized()
        U = V.cross(n)
        out.append((hit, n, U, V))
    return out


def _vm(nt, op, a, b):
    nd = nt.nodes.new("ShaderNodeVectorMath")
    nd.operation = op
    for sock, v in ((nd.inputs[0], a), (nd.inputs[1], b)):
        if isinstance(v, Vector):
            sock.default_value = v
        else:
            nt.links.new(v, sock)
    return nd.outputs[1] if op == 'DOT_PRODUCT' else nd.outputs[0]


def _m(nt, op, a, b=None, c=None):
    nd = nt.nodes.new("ShaderNodeMath")
    nd.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            nd.inputs[i].default_value = v
        else:
            nt.links.new(v, nd.inputs[i])
    return nd.outputs[0]


def _ramp(nt, v, a, b):
    nd = nt.nodes.new("ShaderNodeMapRange")
    nd.clamp = True
    nd.inputs["From Min"].default_value = a
    nd.inputs["From Max"].default_value = b
    nt.links.new(v, nd.inputs["Value"])
    return nd.outputs["Result"]


def ensure_real_material():
    # M_<Name>_Real as real_bake.finalize() builds it (one textured material from the 5 baked maps)
    M = D.materials.get("M_" + NAME + "_Real")
    if M is not None:
        return M
    M = D.materials.new("M_" + NAME + "_Real")
    M.use_nodes = True
    nt = M.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    tex = {}
    for i, k in enumerate(("BaseColor", "Roughness", "Metallic", "Normal", "Emissive")):
        nd = nt.nodes.new("ShaderNodeTexImage")
        nd.name = k
        im = D.images.get(NAME + "_" + k) or D.images.load(os.path.join(OUT, NAME + "_" + k + ".png"))
        im.colorspace_settings.name = 'sRGB' if k in ("BaseColor", "Emissive") else 'Non-Color'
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
    return M


def setup_patch():
    src_m = ensure_real_material()
    src_m.use_fake_user = True
    old = D.materials.get("M_" + NAME + "_Patch")
    if old:
        D.materials.remove(old)
    m = src_m.copy()
    m.name = "M_" + NAME + "_Patch"
    nt = m.node_tree
    bsdf = next(nd for nd in nt.nodes if nd.type == 'BSDF_PRINCIPLED')
    base = nt.nodes["BaseColor"]
    base.interpolation = 'Closest'
    img = D.images.load(LOGO, check_existing=True)
    img.colorspace_settings.name = 'sRGB'
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    col = base.outputs["Color"]
    info = []
    for c, n, U, V in frames():
        d = _vm(nt, 'SUBTRACT', geo.outputs["Position"], c)
        u = _m(nt, 'MULTIPLY_ADD', _vm(nt, 'DOT_PRODUCT', d, U), 1.0 / PATCH_W, 0.5)
        v = _m(nt, 'MULTIPLY_ADD', _vm(nt, 'DOT_PRODUCT', d, V), 1.0 / PATCH_W, 0.5)
        dn = _m(nt, 'ABSOLUTE', _vm(nt, 'DOT_PRODUCT', d, n))
        mk = _m(nt, 'MULTIPLY', _ramp(nt, dn, 3.5, 2.0), _ramp(nt, _vm(nt, 'DOT_PRODUCT', geo.outputs["Normal"], n), 0.45, 0.7))
        cmb = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(u, cmb.inputs[0])
        nt.links.new(v, cmb.inputs[1])
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.extension = 'CLIP'
        tex.interpolation = 'Cubic'
        nt.links.new(cmb.outputs[0], tex.inputs["Vector"])
        fac = _m(nt, 'MULTIPLY', _m(nt, 'MULTIPLY', tex.outputs["Alpha"], mk), 0.95)
        dim = nt.nodes.new("ShaderNodeMix")
        dim.data_type = 'RGBA'
        dim.blend_type = 'MULTIPLY'
        dim.inputs[0].default_value = 1.0
        nt.links.new(tex.outputs["Color"], dim.inputs[6])
        dim.inputs[7].default_value = (0.82, 0.82, 0.82, 1.0)
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = 'RGBA'
        nt.links.new(fac, mix.inputs[0])
        nt.links.new(col, mix.inputs[6])
        nt.links.new(dim.outputs[2], mix.inputs[7])
        col = mix.outputs[2]
        info.append([[round(x, 1) for x in c], [round(x, 2) for x in n]])
    nt.links.new(col, bsdf.inputs["Base Color"])
    O.data.materials[0] = m
    return info


def bake_patch(samples=4):
    m = O.data.materials[0]
    assert m.name.endswith("_Patch")
    prefs = C.preferences.addons["cycles"].preferences
    prefs.compute_device_type = 'OPTIX'
    for dv in prefs.devices:
        dv.use = (dv.type == 'OPTIX')
    scn = C.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.device = 'GPU'
    scn.cycles.samples = samples
    scn.cycles.use_denoising = False
    old_im = D.images[NAME + "_BaseColor"]
    nm = NAME + "_BaseColorP"
    im = D.images.get(nm)
    if im:
        D.images.remove(im)
    im = D.images.new(nm, old_im.size[0], old_im.size[1], alpha=False, float_buffer=False)
    im.colorspace_settings.name = 'sRGB'
    nt = m.node_tree
    tgt = nt.nodes.new("ShaderNodeTexImage")
    tgt.image = im
    nt.nodes.active = tgt
    for x in C.view_layer.objects:
        x.select_set(False)
    O.hide_set(False)
    O.select_set(True)
    C.view_layer.objects.active = O
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, use_selected_to_active=False, margin=8,
                        margin_type='EXTEND', use_clear=True, target='IMAGE_TEXTURES')
    path = os.path.join(OUT, NAME + "_BaseColor.png")
    keep = os.path.join(OUT, NAME + "_BaseColor_noLogo.png")
    if not os.path.exists(keep):
        shutil.copyfile(path, keep)
    im.filepath_raw = path
    im.file_format = 'PNG'
    im.save()
    O.data.materials[0] = ensure_real_material()
    D.images.remove(im)
    old_im.reload()
    D.materials.remove(m)
    return path
