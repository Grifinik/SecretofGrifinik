# Player + squad soldier (same model): built from the SCP guard. Dark urban camo, black gloves / boots / balaclava,
# black visor, small cyan lights. Own materials (M_Squad_*). Same namespace helpers as guard_lib.py.
exec(bpy.data.texts['guard_lib.py'].as_string(), globals())
ROOT = "Squad"
SMATS = ["M_Squad_Uniform", "M_Squad_Gear", "M_Squad_Hard", "M_Squad_Visor", "M_Squad_Metal", "M_Squad_Black", "M_Squad_Light"]


def _pbr(name, color, metal, rough, emit=None, strength=0.0):
    m = D.materials.get(name) or D.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Sheen Weight"].default_value = 0.0
    except Exception:
        pass
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1.0)
        b.inputs["Emission Strength"].default_value = strength
    m.diffuse_color = (*(emit or color), 1.0)
    return m


def _camo(m, cols, scale):
    """Blotchy urban camo for the Blender preview (Unreal gets the flat base color)."""
    nt = m.node_tree
    if "Camo" in nt.nodes:
        return
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.name = "Camo"
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 3.0
    nz.inputs["Roughness"].default_value = 0.55
    nz.inputs["Distortion"].default_value = 0.6
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = 'CONSTANT'
    while len(cr.elements) < len(cols):
        cr.elements.new(0.5)
    for e, (pos, c) in zip(cr.elements, cols):
        e.position = pos
        e.color = (*c, 1.0)
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])


def squad_materials():
    u = _pbr("M_Squad_Uniform", (0.04, 0.041, 0.043), 0.0, 0.85)
    _camo(u, [(0.0, (0.028, 0.029, 0.031)), (0.42, (0.05, 0.051, 0.053)), (0.55, (0.012, 0.012, 0.013)), (0.66, (0.075, 0.075, 0.077))], 0.09)
    g = _pbr("M_Squad_Gear", (0.03, 0.031, 0.033), 0.0, 0.82)
    _camo(g, [(0.0, (0.018, 0.018, 0.02)), (0.45, (0.032, 0.033, 0.035)), (0.6, (0.009, 0.009, 0.01)), (0.7, (0.05, 0.05, 0.052))], 0.11)
    _pbr("M_Squad_Hard", (0.03, 0.032, 0.034), 0.1, 0.45)
    _pbr("M_Squad_Visor", (0.004, 0.005, 0.006), 0.9, 0.05)
    _pbr("M_Squad_Metal", (0.2, 0.2, 0.21), 1.0, 0.35)
    _pbr("M_Squad_Black", (0.012, 0.012, 0.013), 0.0, 0.75)
    _pbr("M_Squad_Light", (0.2, 0.7, 1.0), 0.0, 0.4, emit=(0.25, 0.75, 1.0), strength=3.0)


SWAPS = {"M_Guard_Uniform": "M_Squad_Uniform", "M_Guard_Gear": "M_Squad_Gear", "M_Guard_Hard": "M_Squad_Hard",
         "M_Guard_Visor": "M_Squad_Visor", "M_Guard_Metal": "M_Squad_Metal"}
BLACK_GEAR = ("Guard_Uniform", "Gear_BootL", "Gear_BootR", "Gear_Knuckle")


def squad_swap():
    for o in coll(GEAR).objects:
        if o.type != 'MESH':
            continue
        for i, m in enumerate(o.data.materials):
            if not m:
                continue
            if m.name == "M_Guard_Gear" and o.name.startswith(BLACK_GEAR):
                o.data.materials[i] = mat("M_Squad_Black")
            elif m.name in SWAPS:
                o.data.materials[i] = mat(SWAPS[m.name])
