"""Imports the Watchers' vehicles of Mission 3 (made in Blender) with their textures and materials.

  .\\Scripts\\run_build.ps1 import_watchers_vehicles                       all three
  .\\Scripts\\run_build.ps1 import_watchers_vehicles -Phase EnemyTruck     only this one (EnemyHeli, EnemyTransport, EnemyTruck)

For each vehicle it makes /Game/Vehicles/<Name>:
  SM_<Name>_<Part>    one static mesh per moving part, its origin on the axis it turns round. The body brings simple
                      collision boxes (UCX) that leave the doors open.
  T_<Name>_*          BaseColor, Normal, Roughness, Metallic, Emissive (shared by all parts)
  M_<Name>            the material, with the number EmissiveStrength for the glowing eyes and lights
Where the parts go: PLACES below (cm, from the body's origin on the ground, nose +X; Unreal's left is -Y).

Running it again brings the files in over the old ones. It touches nothing else.
Writes Saved/import_watchers_vehicles_report.txt; it should say ERRORS (0).
"""

import os

import unreal

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
REPORT = os.path.join(PROJ, "Saved", "import_watchers_vehicles_report.txt")
PHASE = os.environ.get("BREAKOUT_PHASE", "all")
EMISSIVE_STRENGTH = 5.0

# part -> bounds in cm (min corner, max corner) that it must have after the import, and its number of collision boxes
VEHICLES = {
    "EnemyHeli": {
        "Body": ((-922, -273, 0), (596, 273, 460), 7), "MainRotor": ((-599, -634, -52), (614, 534, 26), 0),
        "TailFan": ((-55, -14, -56), (56, -1, 56), 0), "Gun": ((-34, -17, -32), (185, 17, 2), 0)},
    "EnemyTransport": {
        "Body": ((-1260, -193, 0), (688, 193, 606), 11), "MainRotor": ((-860, -844, -72), (860, 844, 32), 0),
        "TailFan": ((-76, -17, -76), (76, -1, 76), 0), "DoorL": ((-134, -156, 103), (50, -128, 284), 0),
        "DoorR": ((-134, 128, 103), (50, 156, 284), 0), "Rope": (None, None, 0)},
    "EnemyTruck": {
        "Body": ((-431, -181, 37), (508, 181, 491), 14), "Wheel": ((-64, -27, -64), (64, 23, 64), 0),
        "DoorL": ((-6, -2, -70), (5, 83, 71), 0), "DoorR": ((-6, -83, -70), (5, 2, 71), 0),
        "Turret": ((-62, -62, 0), (58, 64, 64), 0), "Gun": ((-40, -25, -16), (212, 25, 22), 0)},
}
# where to put them: part -> [(x, y, z, yaw)], and how they move
PLACES = {
    "EnemyHeli": {"MainRotor": [(0, 0, 398, 0)], "TailFan": [(-812, 0, 268, 0)], "Gun": [(372, 0, 64, 0)]},
    "EnemyTransport": {"MainRotor": [(-20, 0, 496, 0)], "TailFan": [(-1106, 0, 346, 0)], "DoorL": [(0, 0, 0, 0)],
                       "DoorR": [(0, 0, 0, 0)], "Rope": [(x, y, 318, 0) for x in (104, 210) for y in (-191.5, 191.5)]},
    "EnemyTruck": {"Wheel": [(x, s * 124, 64, 0 if s < 0 else 180) for x in (285, -152, -306) for s in (-1, 1)],
                   "DoorL": [(-409.5, -84, 226, 0)], "DoorR": [(-409.5, 84, 226, 0)],     # open: yaw +115 / -115
                   "Turret": [(-72, 0, 330.5, 0)], "Gun": [(-68, 0, 368, 0)]},            # the gun belongs on the turret
}

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
ERRORS, NOTES = [], []


def log(msg):
    unreal.log(f"[Watchers] {msg}")
    NOTES.append(str(msg))


def err(msg):
    unreal.log_error(f"[Watchers] error: {msg}")
    ERRORS.append(str(msg))


def run_task(filename, folder, name, options=None):
    task = unreal.AssetImportTask()
    for k, v in (("filename", filename), ("destination_path", folder), ("destination_name", name),
                 ("automated", True), ("replace_existing", True), ("save", True)):
        task.set_editor_property(k, v)
    if options is not None:
        task.set_editor_property("options", options)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return unreal.load_asset(f"{folder}/{name}")


def import_texture(veh, src, folder, key):
    t = run_task(os.path.join(src, f"{veh}_{key}.png"), folder, f"T_{veh}_{key}")
    if not isinstance(t, unreal.Texture2D):
        err(f"texture import failed: T_{veh}_{key} is {t}")
        return None
    comp, srgb, group = {
        "Normal": (unreal.TextureCompressionSettings.TC_NORMALMAP, False,
                   unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP),
        "Roughness": (unreal.TextureCompressionSettings.TC_MASKS, False, unreal.TextureGroup.TEXTUREGROUP_WORLD),
        "Metallic": (unreal.TextureCompressionSettings.TC_MASKS, False, unreal.TextureGroup.TEXTUREGROUP_WORLD),
    }.get(key, (unreal.TextureCompressionSettings.TC_DEFAULT, True, unreal.TextureGroup.TEXTUREGROUP_WORLD))
    t.set_editor_property("compression_settings", comp)
    t.set_editor_property("srgb", srgb)
    t.set_editor_property("lod_group", group)
    if key == "Normal":
        t.set_editor_property("flip_green_channel", True)   # Blender's normal maps are OpenGL (+Y), Unreal wants DirectX
    EAL.save_loaded_asset(t, only_if_is_dirty=False)
    log(f"texture T_{veh}_{key}: {t.blueprint_get_size_x()} x {t.blueprint_get_size_y()}")
    return t


def make_material(veh, folder, tex):
    path = f"{folder}/M_{veh}"
    if EAL.does_asset_exist(path):
        m = unreal.load_asset(path)
        MEL.delete_all_material_expressions(m)   # rebuilt in place: whatever uses it keeps its reference
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(f"M_{veh}", folder, unreal.Material,
                                                                   unreal.MaterialFactoryNew())
    ST, MP = unreal.MaterialSamplerType, unreal.MaterialProperty
    nodes = {}
    for i, (key, st) in enumerate((("BaseColor", ST.SAMPLERTYPE_COLOR), ("Roughness", ST.SAMPLERTYPE_MASKS),
                                   ("Metallic", ST.SAMPLERTYPE_MASKS), ("Normal", ST.SAMPLERTYPE_NORMAL),
                                   ("Emissive", ST.SAMPLERTYPE_COLOR))):
        s = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, -700, -300 + 260 * i)
        s.set_editor_property("texture", tex[key])
        s.set_editor_property("sampler_type", st)
        nodes[key] = s
    k = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 1050)
    k.set_editor_property("parameter_name", "EmissiveStrength")
    k.set_editor_property("default_value", EMISSIVE_STRENGTH)
    mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 850)
    MEL.connect_material_expressions(nodes["Emissive"], "RGB", mul, "A")
    MEL.connect_material_expressions(k, "", mul, "B")
    MEL.connect_material_property(nodes["BaseColor"], "RGB", MP.MP_BASE_COLOR)
    MEL.connect_material_property(nodes["Roughness"], "R", MP.MP_ROUGHNESS)
    MEL.connect_material_property(nodes["Metallic"], "R", MP.MP_METALLIC)
    MEL.connect_material_property(nodes["Normal"], "RGB", MP.MP_NORMAL)
    MEL.connect_material_property(mul, "", MP.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    return m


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


def check_mesh(sm, want):
    lo_want, hi_want, ucx_want = want
    box = sm.get_bounding_box()
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    ucx = sub.get_convex_collision_count(sm)
    lo, hi = [(c.x, c.y, c.z) for c in (box.min, box.max)]
    log(f"{sm.get_name()}: ({lo[0]:.0f}, {lo[1]:.0f}, {lo[2]:.0f}) to ({hi[0]:.0f}, {hi[1]:.0f}, {hi[2]:.0f}) cm, "
        f"{sub.get_number_verts(sm, 0)} verts, {ucx} collision boxes")
    if ucx != ucx_want:
        err(f"{sm.get_name()}: {ucx} collision boxes, want {ucx_want}")
    if lo_want and any(abs(a - b) > 4 for a, b in zip(lo + hi, lo_want + hi_want)):
        err(f"{sm.get_name()}: wrong size or turned: want {lo_want} to {hi_want}")


def import_vehicle(veh):
    src = os.path.join(PROJ, "ArtSource", veh, "v1")
    folder = f"/Game/Vehicles/{veh}"
    if not EAL.does_directory_exist(folder):
        EAL.make_directory(folder)
    tex = {k: import_texture(veh, src, folder, k) for k in ("BaseColor", "Normal", "Roughness", "Metallic", "Emissive")}
    mat = make_material(veh, folder, tex) if all(tex.values()) else None
    for part, want in VEHICLES[veh].items():
        name = f"SM_{veh}_{part}"
        path = os.path.join(src, name + ".fbx")
        if not os.path.isfile(path):
            err(f"no model file {path}")
            continue
        sm = run_task(path, folder, name, mesh_options())
        if not isinstance(sm, unreal.StaticMesh):
            err(f"import failed: {name} is {sm}")
            continue
        if mat:
            for i in range(len(sm.get_editor_property("static_materials"))):
                sm.set_material(i, mat)          # the glass has a slot of its own, for a special glass later
        EAL.save_loaded_asset(sm, only_if_is_dirty=False)
        check_mesh(sm, want)
        for p in PLACES[veh].get(part, []):
            log(f"  place {name} at x {p[0]}, y {p[1]}, z {p[2]}, yaw {p[3]}")


def main():
    todo = [v for v in VEHICLES if PHASE == "all" or v in PHASE.split(",")]
    if not todo:
        err(f"no such vehicle: {PHASE}; there are {', '.join(VEHICLES)}")
    # the classic FBX importer (collision boxes and the FbxImportUI options); switched back afterwards
    cvar = "Interchange.FeatureFlags.Import.FBX"
    was = None
    try:
        was = unreal.SystemLibrary.get_console_variable_bool_value(cvar)
        unreal.SystemLibrary.execute_console_command(None, f"{cvar} 0")
    except Exception as e:  # noqa: BLE001
        log(f"  ({cvar} not switched: {e})")
    try:
        for veh in todo:
            try:
                import_vehicle(veh)
            except Exception as e:  # noqa: BLE001
                import traceback
                err(f"{veh}: {e!r}\n{traceback.format_exc()}")
    finally:
        if was is not None:
            unreal.SystemLibrary.execute_console_command(None, f"{cvar} {1 if was else 0}")
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("ERRORS (%d)\n%s\n\nNOTES\n%s\n" % (len(ERRORS), "\n".join(ERRORS), "\n".join(NOTES)))
    log(f"import_watchers_vehicles finished, errors: {len(ERRORS)}, see {REPORT}")


main()
