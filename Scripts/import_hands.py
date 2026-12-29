"""Imports the player's own arms, already posed round the pistol and the compact rifle (ArtSource/Scientist/v2 and
ArtSource/Squad/v2, SM_<Name>_Hands_Pistol / _Rifle.fbx), as static meshes in the weapon's own space.

    .\\Scripts\\run_build.ps1 import_hands -WithRHI

They wear the same material as the first-person body (SKM_<Name>_v2_FP), so run import_characters first. No collision and
no levels of detail: only the player sees them, half a metre away. patch_blueprints.py hangs them on the weapons.
Writes Saved/import_hands_report.txt; it should say ERRORS (0).
"""

import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bo_lib as L  # noqa: E402
import fbx_info  # noqa: E402
from bo_lib import err, log  # noqa: E402

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
REPORT = os.path.join(PROJ, "Saved", "import_hands_report.txt")
CLASSIC = "Interchange.FeatureFlags.Import.FBX"      # 0: the classic FBX importer


def options(scale):
    ui = unreal.FbxImportUI()
    L.set_props(ui, import_mesh=True, import_as_skeletal=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH,
                import_materials=False, import_textures=False, import_animations=False,
                automated_import_should_detect_type=False)
    L.set_props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, auto_generate_collision=False,
                normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, convert_scene=True,
                force_front_x_axis=False, import_uniform_scale=scale, remove_degenerates=True, build_nanite=False,
                generate_lightmap_u_vs=False)
    return ui


def hands(who, weapon):
    name, dest = f"SM_{who}_Hands_{weapon}", f"{L.PEOPLE_DIR}/{who}"
    f = os.path.join(PROJ, "ArtSource", who, "v2", name + ".fbx")
    node, want = fbx_info.read(f)
    t = unreal.AssetImportTask()
    L.set_props(t, filename=f, destination_path=dest, destination_name=name, automated=True, replace_existing=True, save=False,
                options=options(1.0 / node))
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    sm = unreal.load_asset(f"{dest}/{name}")
    if not isinstance(sm, unreal.StaticMesh):
        err(f"import failed: {name} is {sm}")
        return
    b = sm.get_bounding_box()
    size = [getattr(b.max, a) - getattr(b.min, a) for a in "xyz"]
    if abs(max(size) / want[-1] - 1.0) > 0.05 or size[0] != max(size):
        err(f"{name}: {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} cm, it should be {want[-1]:.1f} long along X")
    slots = sm.get_editor_property("static_materials")
    body = unreal.load_asset(f"{dest}/SKM_{who}_v2_FP").get_editor_property("materials")[0].get_editor_property("material_interface")
    if len(slots) != 1 or body is None:
        err(f"{name}: {len(slots)} material slots, the body's material is {body}")
        return
    sm.set_material(0, body)
    unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).remove_collisions(sm)
    L.EAL.save_loaded_asset(sm, only_if_is_dirty=False)
    log(f"{name}: {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} cm, x {b.min.x:.1f} .. {b.max.x:.1f}, y {b.min.y:.1f} .. "
        f"{b.max.y:.1f}, z {b.min.z:.1f} .. {b.max.z:.1f}, {body.get_name()}")


def main():
    was = unreal.SystemLibrary.get_console_variable_bool_value(CLASSIC)
    unreal.SystemLibrary.execute_console_command(None, f"{CLASSIC} 0")
    try:
        for who in ("Scientist", "Squad"):
            for weapon in ("Pistol", "Rifle"):
                hands(who, weapon)
    except Exception:  # noqa: BLE001
        err("FATAL: " + traceback.format_exc())
    finally:
        unreal.SystemLibrary.execute_console_command(None, f"{CLASSIC} {int(was)}")
    L.report(REPORT)


main()
