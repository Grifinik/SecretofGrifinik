# SCP facility guard: shared helpers on top of grif_lib.py + grif_hard.py (same namespace).
# 1 BU = 1 cm, the character faces -Y, +X is the character's left, Z is up. Everything exported lives in "Armor".
exec(bpy.data.texts['grif_lib.py'].as_string(), globals())
exec(bpy.data.texts['grif_hard.py'].as_string(), globals())
import mathutils.noise as mnoise
from mathutils import geometry as mgeo

ROOT = "Guard"
GEAR = "Armor"
BOOT_TOP = 24.0
BELT_Z = 100.0


def preview(center, dist, az=25.0, el=8.0, lens=60.0, hide=("WIP",), key=1.0, overlays=False):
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
    _sun("PrevRim", 6.0, (0.7, 0.82, 1.0), sph(az + 160, el + 25))
    _sun("PrevFill", 1.0, (0.9, 0.9, 1.0), sph(az - 70, el - 5))
    w = scn.world or D.worlds.new("World")
    scn.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.02, 0.021, 0.025, 1)
        bg.inputs[1].default_value = 1.0
    for cname in ("Reference", "WIP", GEAR, "Export"):
        lc = C.view_layer.layer_collection.children[ROOT].children.get(cname)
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


def mirror_copy(o, new_name):
    me = o.data.copy()
    me.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
    me.flip_normals()
    m = D.objects.new(new_name, me)
    for c in o.users_collection:
        c.objects.link(m)
    smooth(m, 40)
    return m


def soft_plate(name, fr, outline, ku, kv, res=1.0, offset=2.0, thick=1.5, rnd=0.6, segs=2, material="M_Guard_Gear",
               shade=50.0, **kw):
    """A padded / moulded piece: like poly_plate, but with a rounded rim instead of a crisp chamfer."""
    o = poly_plate(name, fr, outline, ku, kv, res=res, offset=offset, thick=thick, chamfer=0.0, material=material,
                   collection=GEAR, shade=shade, **kw)
    if rnd > 0:
        b = add_mod(o, 'BEVEL', width=rnd, segments=segs, limit_method='ANGLE')
        b.angle_limit = math.radians(30.0)
        apply_mods(o)
    smooth(o, shade)
    return o


def band(name, fr, v0, v1, offset, thick, material="M_Guard_Gear", nu=48, u0=-180.0, u1=180.0, bevel=0.12):
    """A strap / band around a limb or the torso between v0 and v1 of the frame."""
    o = shell(name, fr, nu, 2, lambda s, t: (lerp(u0, u1, s), lerp(v0, v1, t)), offset=offset, thick=thick,
              material=material, bevel=bevel, collection=GEAR, smooth_iter=1, shade=40.0)
    if abs((u1 - u0) - 360.0) < 1e-3:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.05)
        bm.to_mesh(o.data)
        bm.free()
        smooth(o, 40)
    return o


def line_uv(a, b, n=8):
    return [(lerp(a[0], b[0], i / n), lerp(a[1], b[1], i / n)) for i in range(n + 1)]


def oct_outline(uc, vc, ru, rv, k=8, rot=22.5):
    return [(uc + ru * math.cos(math.radians(rot + 360.0 * i / k)), vc + rv * math.sin(math.radians(rot + 360.0 * i / k)))
            for i in range(k)]


def rrect(u0, u1, v0, v1, cu, cv, n=3):
    """Rounded-rectangle outline in (u, v): corner radii cu (in u units) and cv (in v units)."""
    pts = []
    for (uc, vc, a0) in ((u1 - cu, v0 + cv, -90.0), (u1 - cu, v1 - cv, 0.0), (u0 + cu, v1 - cv, 90.0), (u0 + cu, v0 + cv, 180.0)):
        for i in range(n + 1):
            a = math.radians(a0 + 90.0 * i / n)
            pts.append((uc + cu * math.cos(a), vc + cv * math.sin(a)))
    return pts


def on_surface(obj, fr, u, v):
    """Point + outward normal on an object's surface, hit from outside along the frame's ray at (u, v)."""
    pts, nrms = plate_points(obj, fr, [(u, v)])
    if not pts:
        return None, None
    return pts[0], Vector(nrms[0]).normalized()


def pouch(name, p, n, axis_up, w, h, d, flap=3.2, material="M_Guard_Gear", snap=True):
    """A box pouch standing on a surface point p (normal n) with a flap and a pull tab. Returns the pouch body."""
    n = Vector(n).normalized()
    up = (Vector(axis_up) - n * Vector(axis_up).dot(n)).normalized()
    sd = up.cross(n).normalized()
    c = p + n * (d / 2.0 + 0.05)
    body = box_part(name, c, sd, n, (w, h, d), material=material, chamfer=min(0.7, d * 0.2))
    if flap > 0:
        box_part(name + "Flap", c + up * (h / 2.0 - flap / 2.0 + 0.3) + n * 0.2, sd, n, (w + 0.35, flap, d + 0.45),
                 material=material, chamfer=0.35)
    if snap:
        box_part(name + "Tab", c + up * (h / 2.0 - flap + 0.2) + n * (d / 2.0 + 0.45), sd, n, (1.8, 1.6, 0.35),
                 material="M_Guard_Gear", chamfer=0.1)
    return body


def make_materials():
    def pbr(name, color, metal, rough, sheen=0.0):
        m = D.materials.get(name) or D.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metal
        bsdf.inputs["Roughness"].default_value = rough
        try:
            bsdf.inputs["Sheen Weight"].default_value = sheen
        except Exception:
            pass
        m.diffuse_color = (*color, 1.0)
        return m
    pbr("M_Guard_Uniform", (0.31, 0.32, 0.33), 0.0, 0.88, sheen=0.0)
    pbr("M_Guard_Gear", (0.02, 0.021, 0.023), 0.0, 0.78, sheen=0.0)
    pbr("M_Guard_Hard", (0.035, 0.037, 0.04), 0.1, 0.42)
    pbr("M_Guard_Visor", (0.42, 0.12, 0.012), 0.85, 0.05)
    pbr("M_Guard_Metal", (0.22, 0.22, 0.23), 1.0, 0.35)
    # a little fabric noise on the uniform (Blender preview only; Unreal gets the flat color)
    m = D.materials["M_Guard_Uniform"]
    nt = m.node_tree
    if "Noise" not in nt.nodes:
        bsdf = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.name = "Noise"
        nz.inputs["Scale"].default_value = 0.35
        nz.inputs["Detail"].default_value = 6.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.35
        ramp.color_ramp.elements[0].color = (0.27, 0.28, 0.29, 1)
        ramp.color_ramp.elements[1].position = 0.7
        ramp.color_ramp.elements[1].color = (0.36, 0.37, 0.38, 1)
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
