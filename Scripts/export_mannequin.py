"""Exports Unreal's mannequin so Grifinik's armour can be modelled on it in Blender.

Run it with:  .\\Scripts\\run_build.ps1 export_mannequin -WithRHI -TimeoutSec 600
(-WithRHI is needed: without a renderer the FBX exporter crashes the editor, "Assertion failed: MeshObject".
It only reads assets and writes files outside Content, so the editor may stay open.)

What it writes (inside the project folder):
  ArtSource/Reference/SKM_Manny_Simple.fbx    the mesh /Game/Characters/Mannequins/Meshes/SKM_Manny_Simple with its
                                             skeleton, in the reference pose, LOD0 only, no animation
  ArtSource/Reference/manny_ref_pose.json    every bone of the skeleton's reference pose (161; the mesh and the FBX
                                             have 89 of them, see "in_mesh"): name, parent and its
                                             WORLD (mesh space) transform in cm, rotation as a quaternion (xyzw)
                                             and as roll/pitch/yaw, plus its LOCAL transform and the mesh bounds

Mesh space of the mannequin: +Z up, +X is his left; the script works out which way he faces (it should be +Y)
and writes it into the JSON as "facing".

It does not change, save or delete any asset.
"""

import json
import os

import unreal

MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"
OUT_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ArtSource", "Reference"))
FBX_PATH = os.path.join(OUT_DIR, "SKM_Manny_Simple.fbx")
JSON_PATH = os.path.join(OUT_DIR, "manny_ref_pose.json")

errors = []


def log(msg):
    unreal.log(f"[Breakout] {msg}")


def err(msg):
    errors.append(msg)
    unreal.log_error(f"[Breakout] error: {msg}")


def set_opt(obj, name, value):
    """Sets an editor property if this engine version has it (and says so in the log if not)."""
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception as e:  # noqa: BLE001
        log(f"  (option {name} not set: {e})")
        return False


def r3(v):
    return [round(v.x, 4), round(v.y, 4), round(v.z, 4)]


def transform_dict(t):
    q = t.rotation
    r = q.rotator()
    return {
        "translation_cm": r3(t.translation),
        "rotation_quat_xyzw": [round(q.x, 6), round(q.y, 6), round(q.z, 6), round(q.w, 6)],
        "rotation_deg": {"roll": round(r.roll, 4), "pitch": round(r.pitch, 4), "yaw": round(r.yaw, 4)},
        "scale": r3(t.scale3d),
    }


# --------------------------------------------------------------------------------------------- FBX export
def export_fbx(sk):
    os.makedirs(OUT_DIR, exist_ok=True)
    opts = unreal.FbxExportOption()
    set_opt(opts, "ascii", False)
    set_opt(opts, "force_front_x_axis", False)      # keep Unreal's own axes; Blender's FBX importer converts
    set_opt(opts, "level_of_detail", False)         # LOD0 only
    set_opt(opts, "collision", False)
    set_opt(opts, "vertex_color", True)
    set_opt(opts, "export_morph_targets", True)
    set_opt(opts, "export_preview_mesh", False)
    set_opt(opts, "map_skeletal_motion_to_root", False)
    set_opt(opts, "export_local_time", False)
    # smoothing: the FBX exporter writes the mesh normals and smoothing groups by default; set it explicitly
    # where this engine version offers a switch for it
    for name in ("smoothing_groups", "export_smoothing_groups", "smoothing"):
        try:
            opts.get_editor_property(name)
        except Exception:  # noqa: BLE001
            continue
        set_opt(opts, name, True)

    def run(exporter):
        task = unreal.AssetExportTask()
        task.set_editor_property("object", sk)
        task.set_editor_property("filename", FBX_PATH)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_identical", True)
        task.set_editor_property("prompt", False)
        task.set_editor_property("selected", False)
        task.set_editor_property("options", opts)
        if exporter is not None:
            task.set_editor_property("exporter", exporter)
        ok = unreal.Exporter.run_asset_export_task(task)
        errs = list(task.get_editor_property("errors") or [])
        return ok, errs

    ok, errs = run(None)
    if not ok or not os.path.isfile(FBX_PATH):
        log(f"auto-picked exporter failed ({errs}); trying SkeletalMeshExporterFBX")
        try:
            ok, errs = run(unreal.SkeletalMeshExporterFBX())
        except Exception as e:  # noqa: BLE001
            ok, errs = False, [str(e)]
    if ok and os.path.isfile(FBX_PATH) and os.path.getsize(FBX_PATH) > 0:
        log(f"FBX written: {FBX_PATH} ({os.path.getsize(FBX_PATH)} bytes)")
    else:
        err(f"FBX export failed: {errs}")


# --------------------------------------------------------------------------------------------- reference pose
def mesh_bone_names(sk):
    """The bones the mesh itself has (and so the FBX): the skeleton asset has more (correctives, IK bones)."""
    try:
        mod = unreal.SkeletonModifier()   # read only here: nothing is ever committed back to the mesh
        mod.set_skeletal_mesh(sk)
        return {str(n) for n in mod.get_all_bone_names()}
    except Exception as e:  # noqa: BLE001
        log(f"  (SkeletonModifier not usable: {e})")
        return None


def anim_of(skel):
    """Any AnimSequence of this skeleton (find_bone_path_to_root needs one to read the skeleton's hierarchy)."""
    a = unreal.load_asset("/Game/Characters/Mannequins/Anims/Death/MM_Death_Back_01")
    if isinstance(a, unreal.AnimSequence) and a.get_editor_property("skeleton") == skel:
        return a
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    for ad in ar.get_assets_by_path("/Game/Characters/Mannequins", recursive=True):
        if str(ad.asset_class_path.asset_name) == "AnimSequence":
            a = ad.get_asset()
            if a and a.get_editor_property("skeleton") == skel:
                return a
    return None


def parent_names(skel, names, world, local):
    """Parent of each bone of the skeleton, from AnimationLibrary.find_bone_path_to_root (reads the skeleton's
    own hierarchy). If that is not possible: the earlier bone whose world transform is inverse(local) * world
    (ambiguous where several bones sit on the same spot, e.g. root / ik_hand_root / ik_foot_root)."""
    anim = anim_of(skel)
    if anim:
        parents = {}
        for n in names:
            path = [str(x) for x in unreal.AnimationLibrary.find_bone_path_to_root(anim, n)]
            parents[n] = path[1] if len(path) > 1 else None
        if sum(1 for v in parents.values() if v is None) == 1:
            return parents, f"AnimationLibrary.find_bone_path_to_root ({anim.get_path_name()})"
        log("  (find_bone_path_to_root gave several roots; working parents out from the transforms)")
    else:
        log("  (no AnimSequence of this skeleton found; working parents out from the transforms)")
    parents = {}
    for n in names:
        lt, wt = local[n], world[n]
        # parent_world = inverse(local) * world  (Unreal composes child-first: world = local * parent_world)
        pw = unreal.MathLibrary.compose_transforms(unreal.MathLibrary.invert_transform(lt), wt)
        best, best_d = None, 1e9
        for m in names[:names.index(n)]:   # a parent always comes before its children
            d = (world[m].translation - pw.translation).length()
            if d < best_d:
                best, best_d = m, d
        # the root has an identity-ish parent transform that matches no other bone
        parents[n] = best if best_d < 0.01 and n != names[0] else None
    return parents, "transforms"


def facing_axis(world):
    """Which mesh-space axis the mannequin faces: the toes (ball) are in front of the ankle (foot)."""
    votes = [0.0, 0.0, 0.0]
    for s in ("l", "r"):
        f, b = world.get(f"foot_{s}"), world.get(f"ball_{s}")
        if f and b:
            d = b.translation - f.translation
            votes[0] += d.x
            votes[1] += d.y
    ax = 0 if abs(votes[0]) > abs(votes[1]) else 1
    sign = "+" if votes[ax] > 0 else "-"
    return f"{sign}{'XY'[ax]}", votes


def export_ref_pose(sk):
    skel = sk.get_editor_property("skeleton")
    pose = unreal.AnimPoseExtensions.get_reference_pose(skel)
    names = [str(n) for n in unreal.AnimPoseExtensions.get_bone_names(pose)]
    world = {n: unreal.AnimPoseExtensions.get_bone_pose(pose, n, unreal.AnimPoseSpaces.WORLD) for n in names}
    local = {n: unreal.AnimPoseExtensions.get_bone_pose(pose, n, unreal.AnimPoseSpaces.LOCAL) for n in names}
    parents, how = parent_names(skel, names, world, local)
    in_mesh = mesh_bone_names(sk)
    facing, votes = facing_axis(world)

    bounds = sk.get_bounds()
    data = {
        "mesh": MANNY,
        "skeleton": skel.get_path_name(),
        "units": "cm",
        "space": "Unreal mesh (component) space: +Z up, +X = the mannequin's left, left-handed",
        "facing": facing,
        "facing_note": "worked out from foot_* -> ball_* (toes point forward); sums of that vector "
                       f"x={votes[0]:.2f} y={votes[1]:.2f}",
        "parents_from": how,
        "in_mesh_note": "in_mesh = the bone is in SKM_Manny_Simple itself, so also in the FBX armature; "
                        "the others (correctives, IK bones) exist only in the skeleton asset",
        "mesh_bone_count": len(in_mesh) if in_mesh is not None else None,
        "bounds": {
            "origin_cm": r3(bounds.origin),
            "box_extent_cm": r3(bounds.box_extent),
            "min_cm": r3(bounds.origin - bounds.box_extent),
            "max_cm": r3(bounds.origin + bounds.box_extent),
            "sphere_radius_cm": round(bounds.sphere_radius, 4),
        },
        "bone_count": len(names),
        "bones": [],
    }
    try:
        ib = sk.get_imported_bounds()
        data["imported_bounds"] = {"origin_cm": r3(ib.origin), "box_extent_cm": r3(ib.box_extent),
                                   "sphere_radius_cm": round(ib.sphere_radius, 4)}
    except Exception:  # noqa: BLE001
        pass
    for i, n in enumerate(names):
        data["bones"].append({"index": i, "name": n, "parent": parents.get(n),
                              "in_mesh": (n in in_mesh) if in_mesh is not None else None,
                              "world": transform_dict(world[n]), "local": transform_dict(local[n])})

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(JSON_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=1)
        f.write("\n")
    log(f"reference pose written: {JSON_PATH} ({len(names)} bones, parents from {how}, facing {facing})")
    for n in ("pelvis", "spine_03", "spine_05", "neck_01", "head", "clavicle_l", "upperarm_l", "lowerarm_l",
              "hand_l", "thigh_l", "calf_l", "foot_l", "ball_l"):
        if n in world:
            t = world[n].translation
            log(f"  {n:12s} ({t.x:8.2f}, {t.y:8.2f}, {t.z:8.2f})")
        else:
            err(f"bone {n} is missing")


def main():
    sk = unreal.load_asset(MANNY)
    if not sk:
        err(f"cannot load {MANNY}")
    else:
        # the JSON first: it needs no renderer, the FBX exporter does
        try:
            export_ref_pose(sk)
        except Exception as e:  # noqa: BLE001
            import traceback
            err(f"reference pose export raised {e!r}\n{traceback.format_exc()}")
        try:
            export_fbx(sk)
        except Exception as e:  # noqa: BLE001
            err(f"FBX export raised {e!r}")
    log(f"export_mannequin finished, errors: {len(errors)}")


main()
