"""Imports Grifinik's armour model (made in Blender) and makes its materials.

Run it BEFORE build_gameplay:  .\\Scripts\\run_build.ps1 import_grifinik -WithRHI

What it makes (outside /Game/Breakout, so the other build scripts never delete it):
  /Game/Characters/Grifinik/SKM_Grifinik          the skeletal mesh from ArtSource/Grifinik/SKM_Grifinik.fbx, on the
                                                  mannequin's skeleton (SK_Mannequin), so every mannequin animation
                                                  plays on it; it uses SKM_Manny_Simple's physics asset
  /Game/Characters/Grifinik/Materials/M_Grif_*    one plain material per slot of the mesh:
      slot 0 M_Grif_Suit        his dark undersuit (the mannequin body)
      slot 1 M_Grif_Armor       black metal plates
      slot 2 M_Grif_ArmorEdge   lighter metal trims
      slot 3 M_Grif_GlowMood    the curved visor and the chest stripe: glows "MoodColor" (green calm, red hostile;
                                BP_Grifinik.SetVisor changes it while playing)
      slot 4 M_Grif_GlowOrange  side arcs, arm lightning, shoulder and knee orbs: glows "TrimColor", always orange
  The mood colour's parameter name is used by no other material on him, so changing it never touches the orange.

Running it again reimports the mesh over the old one and rebuilds the materials in place (nothing that uses
them loses its reference). It does not touch anything else.
Writes Saved/import_grifinik_report.txt; it should say ERRORS (0).
"""

import os

import unreal

GRIF_DIR = "/Game/Characters/Grifinik"
MAT_DIR = GRIF_DIR + "/Materials"
MESH_NAME = "SKM_Grifinik"
MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"
PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
FBX = os.path.join(PROJ, "ArtSource", "Grifinik", "SKM_Grifinik.fbx")
REPORT = os.path.join(PROJ, "Saved", "import_grifinik_report.txt")

# slot order of the mesh, and each material: lit (base colour, metallic, roughness) or glow (parameter, colour, glow)
MATERIALS = [
    ("M_Grif_Suit", {"base": (0.012, 0.012, 0.014), "metallic": 0.0, "rough": 0.75}),
    ("M_Grif_Armor", {"base": (0.034, 0.035, 0.04), "metallic": 0.85, "rough": 0.35}),
    ("M_Grif_ArmorEdge", {"base": (0.11, 0.11, 0.12), "metallic": 0.95, "rough": 0.25}),
    ("M_Grif_GlowMood", {"param": "MoodColor", "color": (0.02, 1.0, 0.16), "glow": 8.0}),
    ("M_Grif_GlowOrange", {"param": "TrimColor", "color": (1.0, 0.25, 0.02), "glow": 5.0}),
]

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


# --------------------------------------------------------------------------------------------- materials
def make_material(name, spec):
    path = f"{MAT_DIR}/{name}"
    if EAL.does_asset_exist(path):
        m = unreal.load_asset(path)
        MEL.delete_all_material_expressions(m)   # rebuilt in place: whatever uses it keeps its reference
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MAT_DIR, unreal.Material,
                                                                   unreal.MaterialFactoryNew())
    m.set_editor_property("used_with_skeletal_mesh", True)
    if "param" in spec:
        # glow: unlit, emissive = colour parameter x Glow
        m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        col = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -500, 0)
        col.set_editor_property("parameter_name", spec["param"])
        col.set_editor_property("default_value", unreal.LinearColor(*spec["color"], 1.0))
        glow = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -500, 220)
        glow.set_editor_property("parameter_name", "Glow")
        glow.set_editor_property("default_value", spec["glow"])
        mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -250, 100)
        MEL.connect_material_expressions(col, "", mul, "A")
        MEL.connect_material_expressions(glow, "", mul, "B")
        MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
        base = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
        base.set_editor_property("constant", unreal.LinearColor(*spec["base"], 1.0))
        met = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 200)
        met.set_editor_property("r", spec["metallic"])
        rough = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 300)
        rough.set_editor_property("r", spec["rough"])
        MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
        MEL.connect_material_property(met, "", unreal.MaterialProperty.MP_METALLIC)
        MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    log(f"material {name}: {spec}")
    return m


# --------------------------------------------------------------------------------------------- mesh
def import_mesh(manny):
    skel = manny.get_editor_property("skeleton")
    phys = manny.get_editor_property("physics_asset")
    # the classic FBX importer (its options are the well-known FbxImportUI ones); switched back afterwards
    cvar = "Interchange.FeatureFlags.Import.FBX"
    was = None
    try:
        was = unreal.SystemLibrary.get_console_variable_bool_value(cvar)
        unreal.SystemLibrary.execute_console_command(None, f"{cvar} 0")
    except Exception as e:  # noqa: BLE001
        log(f"  ({cvar} not switched: {e})")
    ui = unreal.FbxImportUI()
    for k, v in (("import_mesh", True), ("import_as_skeletal", True),
                 ("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH), ("skeleton", skel),
                 ("import_materials", False), ("import_textures", False), ("import_animations", False),
                 ("create_physics_asset", False), ("physics_asset", phys),
                 ("automated_import_should_detect_type", False)):
        ui.set_editor_property(k, v)
    sd = ui.get_editor_property("skeletal_mesh_import_data")
    for k, v in (("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS),
                 ("import_morph_targets", False), ("convert_scene", True), ("use_t0_as_ref_pose", False),
                 ("update_skeleton_reference_pose", False), ("import_meshes_in_bone_hierarchy", True)):
        try:
            sd.set_editor_property(k, v)
        except Exception as e:  # noqa: BLE001
            log(f"  (import option {k} not set: {e})")
    task = unreal.AssetImportTask()
    for k, v in (("filename", FBX), ("destination_path", GRIF_DIR), ("destination_name", MESH_NAME),
                 ("automated", True), ("replace_existing", True), ("save", True), ("options", ui)):
        task.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    if was is not None:
        unreal.SystemLibrary.execute_console_command(None, f"{cvar} {1 if was else 0}")
    paths = [str(p) for p in task.get_editor_property("imported_object_paths")]
    log(f"imported: {paths}")
    sk = unreal.load_asset(f"{GRIF_DIR}/{MESH_NAME}")
    if not isinstance(sk, unreal.SkeletalMesh):
        err(f"import failed: {GRIF_DIR}/{MESH_NAME} is {sk}")
        return None
    if phys and sk.get_editor_property("physics_asset") != phys:
        sk.set_editor_property("physics_asset", phys)
    return sk


def assign_materials(sk, mats):
    slots = list(sk.get_editor_property("materials"))
    names = [str(s.get_editor_property("material_slot_name")) for s in slots]
    log(f"material slots of the mesh: {names}")
    new = []
    for i, s in enumerate(slots):
        n = names[i]
        m = mats.get(n)
        if m is None:
            err(f"slot {i} '{n}': no material of that name")
        else:
            s.set_editor_property("material_interface", m)
        new.append(s)
    sk.set_editor_property("materials", new)
    EAL.save_loaded_asset(sk, only_if_is_dirty=False)


# --------------------------------------------------------------------------------------------- checks
def check(sk, manny):
    skel = sk.get_editor_property("skeleton")
    want_skel = manny.get_editor_property("skeleton")
    if skel != want_skel:
        err(f"skeleton is {skel.get_path_name() if skel else None}, not {want_skel.get_path_name()}")
    else:
        log(f"skeleton: {skel.get_path_name()}")
    try:
        mod = unreal.SkeletonModifier()   # read only: nothing is committed back
        mod.set_skeletal_mesh(sk)
        bones = [str(b) for b in mod.get_all_bone_names()]
        mod_m = unreal.SkeletonModifier()
        mod_m.set_skeletal_mesh(manny)
        manny_bones = [str(b) for b in mod_m.get_all_bone_names()]
        log(f"bones: {len(bones)} (SKM_Manny_Simple has {len(manny_bones)}), first '{bones[0]}', "
            f"pelvis' parent '{mod.get_parent_name('pelvis')}'")
        if bones != manny_bones:
            extra = [b for b in bones if b not in manny_bones]
            missing = [b for b in manny_bones if b not in bones]
            err(f"bones differ from SKM_Manny_Simple: extra {extra[:10]}, missing {missing[:10]}")
    except Exception as e:  # noqa: BLE001
        err(f"bone check: {e}")
    slots = [(str(s.get_editor_property("material_slot_name")),
              s.get_editor_property("material_interface").get_name() if s.get_editor_property("material_interface")
              else None) for s in sk.get_editor_property("materials")]
    want = [(n, n) for n, _ in MATERIALS]
    if slots != want:
        err(f"material slots {slots}, want {want}")
    else:
        log(f"material slots: {[n for n, _ in slots]}")
    b = sk.get_bounds()
    lo, hi = b.origin - b.box_extent, b.origin + b.box_extent
    log(f"bounds: min ({lo.x:.1f}, {lo.y:.1f}, {lo.z:.1f}) max ({hi.x:.1f}, {hi.y:.1f}, {hi.z:.1f}) cm")
    height = hi.z - max(lo.z, 0.0)
    if not (170.0 < hi.z < 200.0 and -5.0 < lo.z < 5.0):
        err(f"not about 1.8 m tall standing on z=0: z {lo.z:.1f} .. {hi.z:.1f}")
    else:
        log(f"height {height:.1f} cm")
    phys = sk.get_editor_property("physics_asset")
    log(f"physics asset: {phys.get_path_name() if phys else None}")
    if not phys:
        err("no physics asset")


def main():
    if not os.path.isfile(FBX):
        err(f"no model file {FBX}")
    else:
        manny = unreal.load_asset(MANNY)
        ensure_dir(GRIF_DIR)
        ensure_dir(MAT_DIR)
        mats = {}
        for name, spec in MATERIALS:
            try:
                mats[name] = make_material(name, spec)
            except Exception as e:  # noqa: BLE001
                err(f"material {name}: {e}")
        sk = None
        try:
            sk = import_mesh(manny)
        except Exception as e:  # noqa: BLE001
            import traceback
            err(f"import: {e!r}\n{traceback.format_exc()}")
        if sk:
            assign_materials(sk, mats)
            check(sk, manny)
        EAL.save_directory(GRIF_DIR, only_if_is_dirty=True, recursive=True)
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("ERRORS (%d)\n%s\n\nNOTES\n%s\n" % (len(ERRORS), "\n".join(ERRORS), "\n".join(NOTES)))
    log(f"import_grifinik finished, errors: {len(ERRORS)}, see {REPORT}")


main()
