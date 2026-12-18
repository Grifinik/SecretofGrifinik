# Realistic copies: procedural PBR materials (Cycles) made from each model's own materials, baked onto the game mesh.
# realize(m) copies material m to m.name + "_Real" and adds: colour variation, grime in cavities (AO), fabric weave and
# wrinkles / leather grain / skin pores (bump), worn and scratched edges on hard parts, rough/smooth variation, smudges.
import bpy, math
D = bpy.data


def _kind(name):
    n = name.lower()
    for k, keys in (("glow", ("glow", "light")), ("visor", ("visor",)), ("metal", ("metal",)), ("skin", ("skin",)),
                    ("hair", ("hair",)), ("leather", ("shoe",)),
                    ("hard", ("hard", "armor", "trim", "plastic", "helmet")),
                    ("fabric", ("uniform", "suit", "coat", "shirt", "pants", "tie", "gear", "black", "cloth"))):
        if any(x in n for x in keys):
            return k
    return "fabric"


class NB:
    def __init__(self, nt):
        self.nt = nt
        self.x = -1400

    def n(self, kind, **kw):
        nd = self.nt.nodes.new(kind)
        nd.location = (self.x, 0)
        self.x += 40
        for k, v in kw.items():
            if k.startswith("i_"):
                nd.inputs[k[2:].replace("_", " ")].default_value = v
            else:
                setattr(nd, k, v)
        return nd

    def l(self, a, b):
        self.nt.links.new(a, b)

    def math(self, op, a, b=None, c=None, clamp=False):
        nd = self.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                nd.inputs[i].default_value = v
            else:
                self.l(v, nd.inputs[i])
        return nd.outputs[0]

    def mixc(self, fac, a, b, blend='MIX'):
        nd = self.n("ShaderNodeMix", data_type='RGBA', blend_type=blend)
        for sock, v in ((nd.inputs[0], fac), (nd.inputs[6], a), (nd.inputs[7], b)):
            if isinstance(v, (int, float, tuple)):
                sock.default_value = v
            else:
                self.l(v, sock)
        return nd.outputs[2]

    def noise(self, vec, scale, detail=4.0, rough=0.55, dist=0.0):
        nd = self.n("ShaderNodeTexNoise", i_Scale=scale, i_Detail=detail, i_Roughness=rough, i_Distortion=dist)
        self.l(vec, nd.inputs["Vector"])
        return nd.outputs["Fac"]

    def ramp(self, fac, a, b):
        nd = self.n("ShaderNodeMapRange", clamp=True)
        nd.inputs["From Min"].default_value = a
        nd.inputs["From Max"].default_value = b
        self.l(fac, nd.inputs["Value"])
        return nd.outputs["Result"]


def realize(m):
    name = m.name + "_Real"
    old = D.materials.get(name)
    if old:
        D.materials.remove(old)
    r = m.copy()
    r.name = name
    nt = r.node_tree
    bsdf = next(nd for nd in nt.nodes if nd.type == 'BSDF_PRINCIPLED')
    kind = _kind(m.name)
    if kind == "glow":
        return r
    b = NB(nt)
    tc = b.n("ShaderNodeTexCoord")
    obj = tc.outputs["Object"]
    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        col = bc.links[0].from_socket
    else:
        rgb = b.n("ShaderNodeRGB")
        rgb.outputs[0].default_value = tuple(bc.default_value)
        col = rgb.outputs[0]
    rough0 = bsdf.inputs["Roughness"].default_value
    var = b.ramp(b.noise(obj, 0.06, 3.0), 0.3, 0.7)
    var = b.math('MULTIPLY_ADD', var, 0.14, 0.93)
    col = b.mixc(1.0, col, b.math('ADD', var, 0.0), 'MULTIPLY')
    ao = b.n("ShaderNodeAmbientOcclusion", samples=8, only_local=True, i_Distance=4.0)
    grime = b.math('SUBTRACT', 1.0, ao.outputs["AO"], clamp=True)
    grime = b.math('MULTIPLY', grime, b.ramp(b.noise(obj, 0.35, 5.0), 0.25, 0.75))
    gk = {"fabric": 0.55, "hard": 0.5, "metal": 0.45, "leather": 0.4, "skin": 0.25, "hair": 0.0, "visor": 0.2}[kind]
    col = b.mixc(b.math('MULTIPLY', grime, gk), col, (0.05, 0.045, 0.04, 1.0))
    rough = b.math('ADD', rough0, b.math('MULTIPLY', b.math('SUBTRACT', b.noise(obj, 0.5, 6.0), 0.5), 0.16))
    rough = b.math('ADD', rough, b.math('MULTIPLY', grime, 0.15))
    height = None
    pre_normal = None
    bump_str, bump_dist = 0.3, 0.05
    if kind == "fabric":
        weave = 3.2 if any(k in m.name.lower() for k in ("gear", "black")) else 5.0
        w1 = b.n("ShaderNodeTexWave", wave_type='BANDS', bands_direction='X', i_Scale=weave, i_Distortion=0.6, i_Detail=1.0)
        w2 = b.n("ShaderNodeTexWave", wave_type='BANDS', bands_direction='Z', i_Scale=weave, i_Distortion=0.6, i_Detail=1.0)
        b.l(obj, w1.inputs["Vector"])
        b.l(obj, w2.inputs["Vector"])
        h = b.math('MULTIPLY', w1.outputs["Fac"], w2.outputs["Fac"])
        wr = b.noise(obj, 0.085, 5.0, 0.6, 1.1)
        bp1 = b.n("ShaderNodeBump", i_Strength=0.55, i_Distance=0.6)
        b.l(wr, bp1.inputs["Height"])
        pre_normal = bp1.outputs["Normal"]
        height = h
        bump_str, bump_dist = 0.35, 0.02
        col = b.mixc(b.math('MULTIPLY', h, 0.06), col, (0.0, 0.0, 0.0, 1.0))
        col = b.mixc(b.math('MULTIPLY', b.ramp(wr, 0.55, 0.9), 0.06), col, (0.0, 0.0, 0.0, 1.0))
    elif kind in ("hard", "metal"):
        bev = b.n("ShaderNodeBevel", samples=8, i_Radius=0.25)
        geo = b.n("ShaderNodeNewGeometry")
        dot = b.n("ShaderNodeVectorMath", operation='DOT_PRODUCT')
        b.l(bev.outputs["Normal"], dot.inputs[0])
        b.l(geo.outputs["Normal"], dot.inputs[1])
        edge = b.ramp(b.math('SUBTRACT', 1.0, dot.outputs["Value"]), 0.004, 0.05)
        chip = b.ramp(b.noise(obj, 1.6, 8.0, 0.7), 0.42, 0.58)
        wear = b.math('MULTIPLY', edge, chip, clamp=True)
        mp = b.n("ShaderNodeMapping", vector_type='POINT')
        mp.inputs["Scale"].default_value = (22.0, 0.6, 0.6)
        mp.inputs["Rotation"].default_value = (0.3, 0.9, 0.5)
        b.l(obj, mp.inputs["Vector"])
        scr = b.ramp(b.noise(mp.outputs[0], 1.2, 2.0, 0.5), 0.62, 0.66)
        scr = b.math('MULTIPLY', scr, b.ramp(b.noise(obj, 0.25, 2.0), 0.45, 0.65))
        wc = (0.38, 0.38, 0.38, 1.0) if kind == "hard" else (0.75, 0.74, 0.72, 1.0)
        col = b.mixc(b.math('MULTIPLY', b.math('ADD', wear, b.math('MULTIPLY', scr, 0.6)), 0.55 if kind == "hard" else 0.35),
                     col, wc)
        rough = b.math('ADD', rough, b.math('MULTIPLY', scr, 0.18 if kind == "hard" else -0.12))
        height = b.math('ADD', b.math('MULTIPLY', b.noise(obj, 6.0, 2.0), 0.15), b.math('MULTIPLY', scr, -0.5))
        bump_str, bump_dist = 0.2, 0.03
    elif kind == "leather":
        vo = b.n("ShaderNodeTexVoronoi", feature='DISTANCE_TO_EDGE', i_Scale=7.0)
        b.l(obj, vo.inputs["Vector"])
        height = b.math('ADD', b.ramp(vo.outputs["Distance"], 0.0, 0.08), b.math('MULTIPLY', b.noise(obj, 0.8, 4.0), 0.6))
        bump_str, bump_dist = 0.25, 0.03
    elif kind == "skin":
        vo = b.n("ShaderNodeTexVoronoi", i_Scale=24.0)
        b.l(obj, vo.inputs["Vector"])
        height = b.math('ADD', b.math('MULTIPLY', vo.outputs["Distance"], 0.4), b.math('MULTIPLY', b.noise(obj, 2.0, 4.0), 0.4))
        red = b.ramp(b.noise(obj, 0.4, 3.0), 0.45, 0.7)
        col = b.mixc(b.math('MULTIPLY', red, 0.18), col, (0.55, 0.22, 0.18, 1.0))
        bump_str, bump_dist = 0.12, 0.02
        try:
            bsdf.inputs["Subsurface Weight"].default_value = 0.25
            bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
            bsdf.inputs["Subsurface Scale"].default_value = 0.4
        except Exception:
            pass
    elif kind == "hair":
        mp = b.n("ShaderNodeMapping", vector_type='POINT')
        mp.inputs["Scale"].default_value = (10.0, 10.0, 0.8)
        b.l(obj, mp.inputs["Vector"])
        st = b.noise(mp.outputs[0], 4.0, 3.0, 0.6)
        height = st
        col = b.mixc(b.math('MULTIPLY', st, 0.35), col, (0.0, 0.0, 0.0, 1.0))
        bump_str, bump_dist = 0.35, 0.05
    elif kind == "visor":
        sm = b.ramp(b.noise(obj, 0.9, 6.0, 0.65), 0.5, 0.75)
        rough = b.math('ADD', rough0, b.math('MULTIPLY', sm, 0.12))
    b.l(col, bc)
    rr = b.n("ShaderNodeClamp")
    b.l(rough, rr.inputs["Value"])
    b.l(rr.outputs[0], bsdf.inputs["Roughness"])
    if height is not None:
        bp = b.n("ShaderNodeBump", i_Strength=bump_str, i_Distance=bump_dist)
        b.l(height, bp.inputs["Height"])
        if pre_normal is not None:
            b.l(pre_normal, bp.inputs["Normal"])
        b.l(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return r
