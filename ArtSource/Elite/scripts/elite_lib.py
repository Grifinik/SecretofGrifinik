# Elite villain guard: shared helpers on top of villain_lib.py (same namespace). Own materials (M_Elite_*).
exec(bpy.data.texts['villain_lib.py'].as_string(), globals())
ROOT = "Elite"


def elite_materials():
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
    pbr("M_Elite_Suit", (0.014, 0.014, 0.016), 0.0, 0.6)
    pbr("M_Elite_Gear", (0.012, 0.012, 0.013), 0.0, 0.85)
    pbr("M_Elite_Armor", (0.045, 0.047, 0.052), 0.45, 0.38, coat=0.12)
    pbr("M_Elite_Trim", (0.01, 0.01, 0.011), 0.6, 0.3)
    pbr("M_Elite_Glow", (0.8, 0.02, 0.01), 0.0, 0.4, emit=(1.0, 0.008, 0.004), strength=6.0)
    pbr("M_Elite_Visor", (0.006, 0.009, 0.007), 0.9, 0.05)


EMATS = ["M_Elite_Suit", "M_Elite_Gear", "M_Elite_Armor", "M_Elite_Trim", "M_Elite_Glow", "M_Elite_Visor"]
G, A, T, R, V = EMATS[1], EMATS[2], EMATS[3], EMATS[4], EMATS[5]
SWAPE = {"M_Guard_Gear": G, "M_Guard_Hard": A, "M_Guard_Metal": T, "M_Guard_Uniform": EMATS[0], "M_Vil_Suit": EMATS[0],
         "M_Vil_Gear": G, "M_Vil_Armor": A, "M_Vil_Trim": T, "M_Vil_Glow": R, "M_Vil_Visor": V}


def swap_mats(prefixes):
    for o in D.objects:
        if o.type == 'MESH' and o.name.startswith(prefixes):
            for i, m in enumerate(o.data.materials):
                if m and m.name in SWAPE:
                    o.data.materials[i] = mat(SWAPE[m.name])


def el_line(plate, fr, uvs, name, width=0.38, depth=0.25):
    """A short red light slit cut into a plate along (u, v) points of the frame."""
    pts, nrms = plate_points(plate, fr, uvs)
    if len(pts) < 2:
        return None
    return glow_line(plate, pts, nrms, width, name, R, depth=depth, collection=GEAR)


def slots(plate, fr, rows, u0, u1, name, width=0.9, depth=0.5):
    """Dark vent slots cut into a plate: one straight slot per row z."""
    out = []
    for k, z in enumerate(rows):
        pts, nrms = plate_points(plate, fr, line_uv((u0, zv(z)), (u1, zv(z)), 6))
        if len(pts) > 1:
            out.append(glow_line(plate, pts, nrms, width, f"{name}{k}", T, depth=depth, collection=GEAR))
    return out


def roof(u0, au, v0=None, av=None, hu=1.0, hv=0.0):
    """Faceted 'roof' offset: ridge along u = u0 (and v = v0); put creases on those lines."""
    def f(u, v):
        r = hu * max(0.0, 1.0 - abs(u - u0) / au)
        if v0 is not None:
            r += hv * max(0.0, 1.0 - abs(v - v0) / av)
        return r
    return f
