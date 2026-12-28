"""Brings the saved Blueprints (made with Unreal 5.8 on 22 Dec 2026) up to date without deleting and rebuilding them.

    .\\Scripts\\run_build.ps1 patch_blueprints

Why: build_gameplay.py and build_offshore.py write every graph as text, and Unreal 5.9 has another text language for
graphs. The saved Blueprints still load and work in 5.9, and since that build only the parts below changed: the real
weapons, the key card, the walk-in locker, SCP-682's model with its animations, and Grifinik's real armour.
So: never run the assets / graphs steps of those two scripts in 5.9 (they delete the Blueprints first); run this.

It can run again at any time: what is already there is only set again. The changed graphs are listed, in the old text,
in Scripts/patch_blueprints_graphs.md; graphs() below writes them in 5.9's language.
Needs the imported art (import_env.py) and characters (import_characters.py). Writes
Saved/patch_blueprints_report.txt; it should say ERRORS (0).
"""

import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bo_lib as L  # noqa: E402
import env_art  # noqa: E402
from bo_lib import err, log, vec  # noqa: E402

REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "patch_blueprints_report.txt")
BEAST_DIR = "/Game/Characters/SCP682"


def comp(bp, name):
    """The component `name` of a Blueprint (its template), or None."""
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    for h in sub.k2_gather_subobject_data_for_blueprint(bp):
        data = lib.get_data(h)
        if str(lib.get_variable_name(data)) == name:
            return lib.get_object_for_blueprint(data, bp)
    return None


def need(bp, name):
    c = comp(bp, name)
    if c is None:
        raise RuntimeError(f"{bp.get_name()} has no component {name}")
    return c


def art(name):
    m = env_art.art_mesh(name)
    if m is None:
        raise RuntimeError(f"{name} is not imported: run import_env first")
    return m


def weapons():
    """Your own pistol and rifle, and the rifle in other people's hands: one real mesh each, the box parts are empty."""
    p = L.load_bp("BP_BreakoutPlayer")
    env_art.item_look(need(p, "PistolMesh"), "SM_Pistol_Guard")
    env_art.item_look(need(p, "RifleMesh"), "SM_Rifle_Compact")
    for n in ("PistolGrip", "RifleMag", "RifleStock"):
        need(p, n).set_static_mesh(None)
    s = L.load_bp("BP_StoryActor")
    gun = need(s, "Gun")
    env_art.wear(gun, art("SM_Rifle_Faction"))
    L.set_props(gun, relative_scale3d=vec(1, 1, 1))
    # marks without a mesh: the tests measure the hands with them (cm, seen from the gun)
    for n, at in (("RifleBarrel", (44.5, 0.0, -1.3)), ("RifleGrip", (-5.3, 0.0, -8.3)),
                  ("RifleGuard", (26.5, 0.0, -2.5)), ("RifleMag", (6.5, 0.0, -9.8))):
        c = need(s, n)
        c.set_static_mesh(None)
        L.set_props(c, relative_location=vec(*at), relative_scale3d=vec(1, 1, 1))
    return [p, s]


def small_things():
    k = L.load_bp("BP_Keycard")
    env_art.item_look(need(k, "CardMesh"), "SM_Keycard", (0, 0, -1), scale=0.7)
    # the walk-in locker with open doors; the four boards stay as its invisible collision
    h = L.load_bp("BP_HidingSpot")
    c = comp(h, "Art") or L.mesh_comp(h, "Art", L.CUBE, collision="NoCollision")
    env_art.wear(c, art("HideLocker"))
    for n in ("Back", "Left", "Right", "Top"):
        L.set_props(need(h, n), visible=False, cast_shadow=False)
    return [k, h]


def beast():
    """SCP-682's model (Beast), shown instead of the box, with the variables and functions that move it."""
    m = L.load_bp("BP_SCP682")
    mesh = unreal.load_asset(f"{BEAST_DIR}/SKM_SCP682")
    if mesh is None:
        raise RuntimeError("SKM_SCP682 is not imported: run import_characters first")
    if comp(m, "Beast") is None:
        for n, t in (("BeastAnim", "int"), ("BeastSpeed", "float"), ("BeastLast", "Vector"), ("BeastYaw", "float"),
                     ("BeastUntil", "float")):
            L.add_var(m, n, t)
        L.add_fn(m, "BeastTick", [("DeltaSeconds", "float")])
        L.add_fn(m, "PlayOnce", [("Which", "int")])
        L.add_comp(m, unreal.SkeletalMeshComponent, "Beast")
        L.compile_bp(m)
    c = need(m, "Beast")
    L.set_props(c, skeletal_mesh_asset=mesh, relative_location=vec(0, 0, -50), absolute_scale=True,
                relative_rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0), bounds_scale=1.6,
                animation_mode=unreal.AnimationMode.ANIMATION_SINGLE_NODE,
                visibility_based_anim_tick_option=unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    c.set_collision_profile_name("NoCollision")   # (the box still stops your bullets)
    return [m]


def graphs():
    """The changed graphs of patch_blueprints_graphs.md, in 5.9's graph language. Returns the Blueprints it touched."""
    raise RuntimeError("not written yet: see Scripts/patch_blueprints_graphs.md")


def main():
    try:
        with L.tool_raising_exceptions():
            touched = []
            for step in (weapons, small_things, beast, graphs):
                touched += step()
                log(f"{step.__name__} done")
            for bp in dict.fromkeys(touched):
                L.compile_bp(bp)
            L.save_dir(L.BP_DIR)
    except Exception:  # noqa: BLE001
        err("FATAL: " + traceback.format_exc())
    L.report(REPORT)


main()
