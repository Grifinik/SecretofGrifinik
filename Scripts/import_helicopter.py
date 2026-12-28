"""Imports the helicopter made in Blender (ArtSource/Helicopter/Real) and makes its materials.

Run it BEFORE build_gameplay and build_offshore:  .\\Scripts\\run_build.ps1 import_helicopter

What it makes (outside /Game/Breakout and /Game/Offshore, so the other build scripts never delete it):
  /Game/Vehicles/Helicopter/SM_Heli_Body        the hull with the cabin, cockpit, glass and outside parts; its
                                                collision is the 16 UCX boxes from the FBX (cabin floor, walls that
                                                leave the right door open, cockpit, nose, boom, pylon, wheels)
  /Game/Vehicles/Helicopter/SM_Heli_Door        the sliding door (closed position; open = 172 cm further back, -X)
  /Game/Vehicles/Helicopter/SM_Heli_MainRotor   the main rotor, its pivot on the rotation axis: put it at (0, 0, 320)
  /Game/Vehicles/Helicopter/SM_Heli_TailRotor   the tail rotor, pivot on its axis: put it at (-880, 22, 330), it
                                                spins around Y (pitch)
  /Game/Vehicles/Helicopter/T_Heli_*            the 4K textures baked in Blender (BaseColor, Normal, Roughness,
                                                Metallic, Emissive), shared by all four meshes
  /Game/Vehicles/Helicopter/M_Heli_Real         slot 0 of every mesh: the textured paint (and everything else)
  /Game/Vehicles/Helicopter/M_Heli_Glass        slot 1: dark tinted glass
  /Game/Vehicles/Helicopter/T_Heli_Hull_*       the painted outside has a 4K sheet of its own (3.4 pixels per cm): BaseColor,
                                                Normal, ORM (red = occlusion, green = roughness, blue = metal)
  /Game/Vehicles/Helicopter/M_Heli_Hull         slot 2 of the body and the door: that paint (panel lines, rivets, hatches,
                                                dirt, chipped edges, markings; made by scripts/hull_paint.py)
The helicopter's nose points to +X, its open door is on its right (+Y), the wheels stand on z 0 (cm).

Running it again reimports the meshes and textures over the old ones and rebuilds the materials in place (nothing
that uses them loses its reference). It does not touch anything else.
Writes Saved/import_helicopter_report.txt; it should say ERRORS (0).
"""

import os

import unreal

HELI_DIR = "/Game/Vehicles/Helicopter"
PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC = os.path.join(PROJ, "ArtSource", "Helicopter", "Real")
REPORT = os.path.join(PROJ, "Saved", "import_helicopter_report.txt")

# asset name -> FBX file in ArtSource/Helicopter/Real
MESHES = [("SM_Heli_Body", "SM_Heli_Body_Real.fbx"), ("SM_Heli_Door", "SM_Heli_Door_Real.fbx"),
          ("SM_Heli_MainRotor", "SM_Heli_MainRotor_Real.fbx"), ("SM_Heli_TailRotor", "SM_Heli_TailRotor_Real.fbx")]
# texture -> (PNG, kind): colour (sRGB), normal (OpenGL normal map from Blender: green flipped), mask (linear)
TEXTURES = [("T_Heli_BaseColor", "Heli_BaseColor.png", "colour"), ("T_Heli_Normal", "Heli_Normal.png", "normal"),
            ("T_Heli_Roughness", "Heli_Roughness.png", "mask"), ("T_Heli_Metallic", "Heli_Metallic.png", "mask"),
            ("T_Heli_Emissive", "Heli_Emissive.png", "colour"),
            ("T_Heli_Hull_BaseColor", "Heli_Hull_BaseColor.png", "colour"),
            ("T_Heli_Hull_Normal", "Heli_Hull_Normal.png", "normal"), ("T_Heli_Hull_ORM", "Heli_Hull_ORM.png", "mask")]
# what each mesh should measure (cm, min / max corners, with some slack), and how many UCX boxes it brings
EXPECT = {"SM_Heli_Body": {"min": (-930.0, None, 0.0), "max": (520.0, None, 440.0), "ucx": 16},
          "SM_Heli_Door": {"ucx": 1}, "SM_Heli_MainRotor": {"ucx": 0}, "SM_Heli_TailRotor": {"ucx": 0}}
EMISSIVE_STRENGTH = 4.0

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
ERRORS, NOTES = [], []


def log(msg):
    unreal.log(f"[Breakout] {msg}")
    NOTES.append(str(msg))


def err(msg):
    unreal.log_error(f"[Breakout] error: {msg}")
    ERRORS.append(str(msg))


def ensure_dir(path):
    if not EAL.does_directory_exist(path):
        EAL.make_directory(path)


def run_task(filename, name, options=None):
    task = unreal.AssetImportTask()
    for k, v in (("filename", filename), ("destination_path", HELI_DIR), ("destination_name", name),
                 ("automated", True), ("replace_existing", True), ("save", True)):
        task.set_editor_property(k, v)
    if options is not None:
        task.set_editor_property("options", options)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return [str(p) for p in task.get_editor_property("imported_object_paths")]


# --------------------------------------------------------------------------------------------- textures
def import_textures():
    out = {}
    for name, png, kind in TEXTURES:
        path = os.path.join(SRC, png)
        if not os.path.isfile(path):
            err(f"no texture file {path}")
            continue
        run_task(path, name)
        t = unreal.load_asset(f"{HELI_DIR}/{name}")
        if not isinstance(t, unreal.Texture2D):
            err(f"texture import failed: {name} is {t}")
            continue
        if kind == "normal":
            t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            t.set_editor_property("srgb", False)
            t.set_editor_property("flip_green_channel", True)   # Blender bakes OpenGL (+Y), Unreal wants DirectX
            t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
        elif kind == "mask":
            t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
            t.set_editor_property("srgb", False)
            t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
        else:
            t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
            t.set_editor_property("srgb", True)
            t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
        EAL.save_loaded_asset(t, only_if_is_dirty=False)
        log(f"texture {name}: {t.blueprint_get_size_x()} x {t.blueprint_get_size_y()}, {kind}, "
            f"sRGB {t.get_editor_property('srgb')}, {t.get_editor_property('compression_settings')}")
        out[name] = t
    return out


# --------------------------------------------------------------------------------------------- materials
def material(name):
    path = f"{HELI_DIR}/{name}"
    if EAL.does_asset_exist(path):
        m = unreal.load_asset(path)
        MEL.delete_all_material_expressions(m)   # rebuilt in place: whatever uses it keeps its reference
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, HELI_DIR, unreal.Material,
                                                                   unreal.MaterialFactoryNew())
    return m


def sample(m, tex, sampler, x, y):
    s = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, x, y)
    s.set_editor_property("texture", tex)
    s.set_editor_property("sampler_type", sampler)
    return s


def make_real_material(tex):
    m = material("M_Heli_Real")
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    ST = unreal.MaterialSamplerType
    base = sample(m, tex["T_Heli_BaseColor"], ST.SAMPLERTYPE_COLOR, -700, -300)
    rough = sample(m, tex["T_Heli_Roughness"], ST.SAMPLERTYPE_MASKS, -700, 0)
    metal = sample(m, tex["T_Heli_Metallic"], ST.SAMPLERTYPE_MASKS, -700, 250)
    nrm = sample(m, tex["T_Heli_Normal"], ST.SAMPLERTYPE_NORMAL, -700, 500)
    emi = sample(m, tex["T_Heli_Emissive"], ST.SAMPLERTYPE_COLOR, -700, 750)
    k = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 1000)
    k.set_editor_property("parameter_name", "EmissiveStrength")
    k.set_editor_property("default_value", EMISSIVE_STRENGTH)
    mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 800)
    MEL.connect_material_expressions(emi, "RGB", mul, "A")
    MEL.connect_material_expressions(k, "", mul, "B")
    MEL.connect_material_property(base, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(rough, "R", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(metal, "R", unreal.MaterialProperty.MP_METALLIC)
    MEL.connect_material_property(nrm, "RGB", unreal.MaterialProperty.MP_NORMAL)
    MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    log("material M_Heli_Real: BaseColor, Roughness (R), Metallic (R), Normal, Emissive x EmissiveStrength "
        f"{EMISSIVE_STRENGTH}")
    return m


def make_hull_material(tex):
    m = material("M_Heli_Hull")
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    ST = unreal.MaterialSamplerType
    base = sample(m, tex["T_Heli_Hull_BaseColor"], ST.SAMPLERTYPE_COLOR, -700, -300)
    orm = sample(m, tex["T_Heli_Hull_ORM"], ST.SAMPLERTYPE_MASKS, -700, 0)
    nrm = sample(m, tex["T_Heli_Hull_Normal"], ST.SAMPLERTYPE_NORMAL, -700, 300)
    MEL.connect_material_property(base, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(orm, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    MEL.connect_material_property(orm, "G", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(orm, "B", unreal.MaterialProperty.MP_METALLIC)
    MEL.connect_material_property(nrm, "RGB", unreal.MaterialProperty.MP_NORMAL)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    log("material M_Heli_Hull: BaseColor, ORM, Normal")
    return m


def make_glass_material():
    # like M_Glass / M_OffGlass, but dark tinted (a military canopy) and a bit more opaque
    m = material("M_Heli_Glass")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    # lit per pixel ("Surface ForwardShading"), so the canopy shows the lights' highlights
    mode = next((getattr(unreal.TranslucencyLightingMode, n) for n in ("TLM_SURFACE_PER_PIXEL_LIGHTING",
                 "TLM_SURFACE_FORWARD_SHADING") if hasattr(unreal.TranslucencyLightingMode, n)), None)
    try:
        if mode is None:
            raise AttributeError([n for n in dir(unreal.TranslucencyLightingMode) if n.startswith("TLM")])
        m.set_editor_property("translucency_lighting_mode", mode)
    except Exception as e:  # noqa: BLE001
        log(f"  (glass lighting mode not set: {e})")
    base = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
    base.set_editor_property("constant", unreal.LinearColor(0.03, 0.04, 0.045, 1.0))
    op = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 200)
    op.set_editor_property("r", 0.35)
    rough = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 300)
    rough.set_editor_property("r", 0.05)
    spec = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 400)
    spec.set_editor_property("r", 0.6)
    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    log("material M_Heli_Glass: translucent, dark tint, opacity 0.35, roughness 0.05")
    return m


# --------------------------------------------------------------------------------------------- meshes
def mesh_options():
    ui = unreal.FbxImportUI()
    for k, v in (("import_mesh", True), ("import_as_skeletal", False),
                 ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH),
                 ("import_materials", False), ("import_textures", False), ("import_animations", False),
                 ("automated_import_should_detect_type", False)):
        ui.set_editor_property(k, v)
    sd = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("auto_generate_collision", False), ("one_convex_hull_per_ucx", True),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS),
                 ("convert_scene", True), ("force_front_x_axis", False), ("import_uniform_scale", 1.0),
                 ("remove_degenerates", True), ("build_nanite", False), ("generate_lightmap_u_vs", False)):
        try:
            sd.set_editor_property(k, v)
        except Exception as e:  # noqa: BLE001
            log(f"  (import option {k} not set: {e})")
    return ui


def import_meshes():
    # the classic FBX importer (UCX collision and the FbxImportUI options); switched back afterwards
    cvar = "Interchange.FeatureFlags.Import.FBX"
    was = None
    try:
        was = unreal.SystemLibrary.get_console_variable_bool_value(cvar)
        unreal.SystemLibrary.execute_console_command(None, f"{cvar} 0")
    except Exception as e:  # noqa: BLE001
        log(f"  ({cvar} not switched: {e})")
    out = {}
    try:
        for name, fbx in MESHES:
            path = os.path.join(SRC, fbx)
            if not os.path.isfile(path):
                err(f"no model file {path}")
                continue
            paths = run_task(path, name, mesh_options())
            sm = unreal.load_asset(f"{HELI_DIR}/{name}")
            if not isinstance(sm, unreal.StaticMesh):
                err(f"import failed: {name} is {sm} (imported {paths})")
                continue
            out[name] = sm
    finally:
        if was is not None:
            unreal.SystemLibrary.execute_console_command(None, f"{cvar} {1 if was else 0}")
    return out


def assign_materials(sm, real, glass, hull):
    slots = list(sm.get_editor_property("static_materials"))
    names = [str(s.get_editor_property("material_slot_name")) for s in slots]
    for i, n in enumerate(names):
        want = (hull if "hull" in n.lower() else
                glass if ("glass" in n.lower() or (i == 1 and "real" not in n.lower())) else real)
        sm.set_material(i, want)
    EAL.save_loaded_asset(sm, only_if_is_dirty=False)
    got = [(str(s.get_editor_property("material_slot_name")),
            s.get_editor_property("material_interface").get_name() if s.get_editor_property("material_interface") else None)
           for s in sm.get_editor_property("static_materials")]
    log(f"  slots {got}")
    if not got or got[0][1] != "M_Heli_Real":
        err(f"{sm.get_name()}: slot 0 is not M_Heli_Real: {got}")
    if sm.get_name() in ("SM_Heli_Body", "SM_Heli_Door") and [g[1] for g in got].count("M_Heli_Hull") != 1:
        err(f"{sm.get_name()}: no slot with the hull paint: {got}")
    return got


def check_mesh(sm):
    name = sm.get_name()
    box = sm.get_bounding_box()
    lo, hi = box.min, box.max
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    ucx = sub.get_convex_collision_count(sm)
    simple = sub.get_simple_collision_count(sm)
    verts = sub.get_number_verts(sm, 0)
    log(f"{name}: bounds min ({lo.x:.0f}, {lo.y:.0f}, {lo.z:.0f}) max ({hi.x:.0f}, {hi.y:.0f}, {hi.z:.0f}) cm, "
        f"{verts} verts, {ucx} convex collision boxes ({simple} simple shapes)")
    want = EXPECT.get(name, {})
    if "ucx" in want and ucx != want["ucx"]:
        err(f"{name}: {ucx} convex collision boxes, want {want['ucx']}")
    for corner, have, tol in (("min", lo, 40.0), ("max", hi, 40.0)):
        for axis, w in zip("xyz", want.get(corner, (None, None, None))):
            if w is not None and abs(getattr(have, axis) - w) > tol:
                err(f"{name}: bounds {corner}.{axis} {getattr(have, axis):.0f}, expected about {w:.0f} "
                    "(turned or mirrored on import?)")
    return lo, hi


def main():
    ensure_dir("/Game/Vehicles")
    ensure_dir(HELI_DIR)
    tex = import_textures()
    real = glass = hull = None
    if len(tex) == len(TEXTURES):
        try:
            real = make_real_material(tex)
            hull = make_hull_material(tex)
        except Exception as e:  # noqa: BLE001
            err(f"material M_Heli_Real / M_Heli_Hull: {e}")
    try:
        glass = make_glass_material()
    except Exception as e:  # noqa: BLE001
        err(f"material M_Heli_Glass: {e}")
    meshes = {}
    try:
        meshes = import_meshes()
    except Exception as e:  # noqa: BLE001
        import traceback
        err(f"import: {e!r}\n{traceback.format_exc()}")
    bounds = {}
    for name, sm in meshes.items():
        if real and glass and hull:
            assign_materials(sm, real, glass, hull)
        bounds[name] = check_mesh(sm)
    # the door's open position must not overlap the door gap (x -110..60 when closed, 172 cm further back when open)
    if "SM_Heli_Door" in bounds:
        lo, hi = bounds["SM_Heli_Door"]
        log(f"door closed x {lo.x:.0f}..{hi.x:.0f}, y {lo.y:.0f}..{hi.y:.0f}; open x {lo.x - 172:.0f}..{hi.x - 172:.0f}")
        if lo.y < 0:
            err(f"the door is on the left (y {lo.y:.0f}..{hi.y:.0f}), it should be on the right (+Y): mirrored?")
    EAL.save_directory(HELI_DIR, only_if_is_dirty=True, recursive=True)
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("ERRORS (%d)\n%s\n\nNOTES\n%s\n" % (len(ERRORS), "\n".join(ERRORS), "\n".join(NOTES)))
    log(f"import_helicopter finished, errors: {len(ERRORS)}, see {REPORT}")


main()
