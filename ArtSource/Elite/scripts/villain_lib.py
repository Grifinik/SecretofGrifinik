# Villain soldier ("the General's" troops): shared helpers on top of guard_lib.py (same namespace).
# 1 BU = 1 cm, the character faces -Y, +X is the character's left, Z is up. Everything exported lives in "Armor".
exec(bpy.data.texts['guard_lib.py'].as_string(), globals())
ROOT = "Villain"
TA, TB = Vector((0.0, -2.5, 92.0)), Vector((0.0, 0.5, 158.0))
FR = frame(TA, TB)
KV = TB.z - TA.z
KU = 0.27


def zv(z):
    return (z - TA.z) / KV


def sym(half, du=0.0):
    a = [(du + u, zv(z)) for u, z in half]
    b = [(du - u, zv(z)) for u, z in reversed(half[1:-1])]
    return a + b


def vil_materials():
    def pbr(name, color, metal, rough, emit=None, strength=0.0, coat=0.0):
        m = D.materials.get(name) or D.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*color, 1.0)
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough
        if emit:
            b.inputs["Emission Color"].default_value = (*emit, 1.0)
            b.inputs["Emission Strength"].default_value = strength
        try:
            b.inputs["Coat Weight"].default_value = coat
            b.inputs["Sheen Weight"].default_value = 0.0
        except Exception:
            pass
        m.diffuse_color = (*(emit or color), 1.0)
        return m
    pbr("M_Vil_Suit", (0.016, 0.016, 0.018), 0.0, 0.6)
    pbr("M_Vil_Gear", (0.012, 0.012, 0.013), 0.0, 0.85)
    pbr("M_Vil_Armor", (0.03, 0.031, 0.034), 0.3, 0.44, coat=0.08)
    pbr("M_Vil_Trim", (0.009, 0.009, 0.01), 0.6, 0.3)
    pbr("M_Vil_Glow", (0.8, 0.02, 0.01), 0.0, 0.4, emit=(1.0, 0.008, 0.004), strength=6.0)
    pbr("M_Vil_Visor", (0.004, 0.004, 0.005), 0.9, 0.06)


VMATS = ["M_Vil_Suit", "M_Vil_Gear", "M_Vil_Armor", "M_Vil_Trim", "M_Vil_Glow", "M_Vil_Visor"]


def hard(name, fr, outline, ku, kv, offset=3.0, thick=1.2, chamfer=0.35, res=1.0, material="M_Vil_Armor", **kw):
    """A crisp moulded armor plate (poly_plate) in the export collection."""
    return poly_plate(name, fr, outline, ku, kv, res=res, offset=offset, thick=thick, chamfer=chamfer, material=material,
                      collection=GEAR, **kw)


def red_line(plate, fr, uvs, name, width=0.5, depth=0.3):
    """A red light strip cut into a plate along (u, v) points of the frame."""
    pts, nrms = plate_points(plate, fr, uvs)
    if len(pts) < 2:
        return None
    return glow_line(plate, pts, nrms, width, name, "M_Vil_Glow", depth=depth, collection=GEAR)
