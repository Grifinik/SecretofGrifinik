# Player scientist (Mission 1 + start of Mission 2): white lab coat over a pale blue shirt and tie, dark trousers,
# black shoes, ID badge. Same helpers as the guard (guard_lib -> grif_lib + grif_hard). 1 BU = 1 cm, faces -Y.
exec(bpy.data.texts['guard_lib.py'].as_string(), globals())
ROOT = "Scientist"
SMATS = ["M_Sci_Coat", "M_Sci_Shirt", "M_Sci_Pants", "M_Sci_Shoe", "M_Sci_Skin", "M_Sci_Hair", "M_Sci_Tie",
         "M_Sci_Plastic", "M_Sci_Metal"]
SHOE_TOP = 10.5
BELT_Z = 100.0
HEM_Z = 56.0     # coat hem, just above the knee
CUT_Z = 99.0     # the coat's fitted part ends here; the hanging skirt starts below
TA, TB = Vector((0.0, -2.5, 92.0)), Vector((0.0, 0.5, 158.0))
FR = frame(TA, TB)
KV = TB.z - TA.z
KU = 0.27


def zv(z):
    return (z - TA.z) / KV


def _pbr(name, color, metal, rough, sheen=0.0, sss=0.0):
    m = D.materials.get(name) or D.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    for k, val in (("Sheen Weight", sheen), ("Subsurface Weight", sss)):
        try:
            b.inputs[k].default_value = val
        except Exception:
            pass
    m.diffuse_color = (*color, 1.0)
    return m


def sci_materials():
    _pbr("M_Sci_Coat", (0.70, 0.71, 0.70), 0.0, 0.82, sheen=0.25)
    _pbr("M_Sci_Shirt", (0.33, 0.42, 0.52), 0.0, 0.78, sheen=0.15)
    _pbr("M_Sci_Pants", (0.035, 0.037, 0.042), 0.0, 0.8, sheen=0.1)
    _pbr("M_Sci_Shoe", (0.012, 0.010, 0.009), 0.0, 0.32)
    _pbr("M_Sci_Skin", (0.56, 0.38, 0.29), 0.0, 0.5, sss=0.15)
    _pbr("M_Sci_Hair", (0.035, 0.024, 0.016), 0.0, 0.6)
    _pbr("M_Sci_Tie", (0.02, 0.03, 0.065), 0.0, 0.55, sheen=0.2)
    _pbr("M_Sci_Plastic", (0.8, 0.81, 0.82), 0.0, 0.35)
    _pbr("M_Sci_Metal", (0.5, 0.5, 0.52), 1.0, 0.3)
