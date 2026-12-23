"""Takes pictures of the imported characters in the game's animations, without opening a window.

Run it after import_characters:  .\\Scripts\\run_build.ps1 preview_characters -WithRHI -Offscreen

An empty level with three lamps (it is never saved), the characters standing, walking, aiming and lying dead, your
own body from your own eyes (looking ahead, a bit down, straight down), and SCP-682 in some of its animations. The pictures go to
Saved/Screenshots/Characters. Writes Saved/preview_characters_report.txt; it should say ERRORS (0).
"""

import os
import time
import traceback

import unreal

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(PROJ, "Saved", "Screenshots", "Characters")
REPORT = os.path.join(PROJ, "Saved", "preview_characters_report.txt")
PEOPLE_DIR = "/Game/Characters/People"
BEAST_DIR = "/Game/Characters/SCP682"
ANIMS = "/Game/Characters/Mannequins/Anims"
IDLE, WALK = f"{ANIMS}/Unarmed/MM_Idle", f"{ANIMS}/Unarmed/Walk/MF_Unarmed_Walk_Fwd"
AIM, DEAD = f"{ANIMS}/Rifle/MF_Rifle_Idle_ADS", f"{ANIMS}/Death/MM_Death_Back_01"
NAMES = ("Scientist", "Guard", "Squad", "Villain", "Elite", "Grifinik", "General", "Girl")
SIZE = (1600, 900)
HEAD_OFFSET = (5.9, 2.8)   # the player's camera: this far in front of and above the head bone (the template's)

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ERRORS, NOTES, ctx = [], [], {"i": 0, "t": time.time(), "actors": [], "handle": None}
KEEP_EDITOR_OPEN = True   # run_build.ps1: this script quits the editor itself


def log(msg):
    unreal.log(f"[Breakout] {msg}")
    NOTES.append(str(msg))


def err(msg):
    unreal.log_error(f"[Breakout] error: {msg}")
    ERRORS.append(str(msg))


def vec(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


def rot(pitch, yaw):
    return unreal.Rotator(roll=0.0, pitch=float(pitch), yaw=float(yaw))


def body(name, x, y, yaw, anim, at, suffix=""):
    """A character at (x, y) facing yaw, `at` (0..1) into the animation."""
    a = EAS.spawn_actor_from_class(unreal.SkeletalMeshActor, vec(x, y, 0), rot(0, yaw - 90.0))
    c = a.skeletal_mesh_component
    c.set_skeletal_mesh_asset(unreal.load_asset(f"{PEOPLE_DIR}/{name}/SKM_{name}_v2{suffix}"))
    c.set_editor_property("visibility_based_anim_tick_option",
                          unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    c.set_update_animation_in_editor(True)
    an = unreal.load_asset(anim)
    c.override_animation_data(an, True, False, float(at) * an.get_play_length(), 1.0)
    ctx["actors"].append(a)
    return a


def lamp(pitch, yaw, lux, colour):
    a = EAS.spawn_actor_from_class(unreal.DirectionalLight, vec(0, 0, 600), rot(pitch, yaw))
    c = a.light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_intensity(lux)
    c.set_light_color(unreal.LinearColor(*colour, 1.0))
    return a


def scene():
    unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    f = EAS.spawn_actor_from_class(unreal.StaticMeshActor, vec(0, 0, -5), rot(0, 0))
    f.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"))
    f.set_actor_scale3d(vec(60, 60, 0.1))
    f.static_mesh_component.set_material(0, unreal.load_asset("/Engine/EngineMaterials/DefaultMaterial"))
    lamp(-38, 200, 5.0, (1.0, 0.96, 0.9))     # key: from the front left (the characters face +X)
    lamp(-20, 140, 1.6, (0.75, 0.87, 1.0))    # fill
    lamp(-25, 20, 3.0, (0.85, 0.92, 1.0))     # rim
    cam = EAS.spawn_actor_from_class(unreal.SceneCapture2D, vec(0, 0, 150), rot(0, 0))
    c = cam.capture_component2d
    rt = unreal.RenderingLibrary.create_render_target2d(unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world(), SIZE[0], SIZE[1], unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
    c.set_editor_property("texture_target", rt)
    c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    c.set_editor_property("capture_every_frame", False)
    c.set_editor_property("capture_on_movement", False)
    c.set_editor_property("always_persist_rendering_state", True)
    pp = c.get_editor_property("post_process_settings")
    for k, v in (("auto_exposure_min_brightness", 1.0), ("auto_exposure_max_brightness", 1.0),
                 ("motion_blur_amount", 0.0), ("vignette_intensity", 0.0)):
        pp.set_editor_property("override_" + k, True)
        pp.set_editor_property(k, v)
    c.set_editor_property("post_process_settings", pp)
    ctx["cam"], ctx["cap"], ctx["rt"] = cam, c, rt


def clear():
    for a in ctx["actors"]:
        EAS.destroy_actor(a)
    ctx["actors"].clear()


def look(x, y, z, pitch, yaw, fov):
    ctx["cam"].set_actor_location_and_rotation(vec(x, y, z), rot(pitch, yaw), False, True)
    ctx["cap"].set_editor_property("fov_angle", float(fov))


def line_up(anim, at):
    def fn():
        clear()
        for i, n in enumerate(NAMES):
            body(n, 0, (i - (len(NAMES) - 1) / 2) * 105.0, 0.0, anim, at)
        look(870, 0, 105, -1, 180, 56)
    return fn


def close_up(name, anim=IDLE, at=0.2):
    def fn():
        clear()
        body(name, 0, 0, 0.0, anim, at)
        look(150, 45, 150, -5, 197, 50)
    return fn


def beast(anim, at):
    def fn():
        clear()
        a = EAS.spawn_actor_from_class(unreal.SkeletalMeshActor, vec(0, 0, 0), rot(0, -90))
        c = a.skeletal_mesh_component
        c.set_skeletal_mesh_asset(unreal.load_asset(f"{BEAST_DIR}/SKM_SCP682"))
        c.set_update_animation_in_editor(True)
        an = unreal.load_asset(f"{BEAST_DIR}/A_SCP682_{anim}")
        c.override_animation_data(an, True, False, float(at) * an.get_play_length(), 1.0)
        ctx["actors"].append(a)
        look(650, 420, 190, -9, 213, 50)
    return fn


def own_eyes(name, anim, at, pitch):
    """The headless copy seen from where the player's camera is."""
    def fn():
        clear()
        ctx["me"] = body(name, 0, 0, 0.0, anim, at, "_FP")
        ctx["pitch"] = pitch
    return fn


def aim_own_eyes():
    if ctx.get("me") in ctx["actors"]:
        h = ctx["me"].skeletal_mesh_component.get_socket_location("head")
        look(h.x + HEAD_OFFSET[0], h.y, h.z + HEAD_OFFSET[1], ctx["pitch"], 0, 90)


SHOTS = [("01_standing", line_up(IDLE, 0.2)), ("02_walking", line_up(WALK, 0.15)), ("03_aiming", line_up(AIM, 0.1)),
         ("04_dead", line_up(DEAD, 0.98))] + \
        [(f"1{i}_{n.lower()}", close_up(n)) for i, n in enumerate(NAMES)] + \
        [(f"2{i}_eyes_{n.lower()}_{p}", own_eyes(n, WALK, 0.3, -p)) for i, (n, p) in enumerate(
            (n, p) for n in ("Scientist", "Squad") if unreal.EditorAssetLibrary.does_asset_exist(
                f"{PEOPLE_DIR}/{n}/SKM_{n}_v2_FP") for p in (0, 35, 75))] + \
        [(f"3{i}_682_{a.lower()}", beast(a, at)) for i, (a, at) in enumerate(
            (("Idle", 0.2), ("Walk", 0.3), ("Run", 0.4), ("Sniff", 0.4), ("Lunge", 0.36), ("Roar", 0.5), ("TailSwing", 0.5)))
         if unreal.EditorAssetLibrary.does_asset_exist(f"{BEAST_DIR}/A_SCP682_{a}")]


def capture(name):
    try:
        unreal.AutomationLibrary.finish_loading_before_screenshot()
    except Exception as e:  # noqa: BLE001
        log(f"  (finish loading: {e})")
    for _ in range(12):
        ctx["cap"].capture_scene()
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".png")
    if os.path.exists(path):
        os.remove(path)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.RenderingLibrary.export_render_target(w, ctx["rt"], OUT, name + ".png")
    if os.path.exists(path):
        log(f"picture {path} ({os.path.getsize(path) // 1024} KB)")
    else:
        err(f"no picture {path}")


def finish():
    ctx["done"] = True
    unreal.unregister_slate_post_tick_callback(ctx["handle"])
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("ERRORS (%d)\n%s\n\nNOTES\n%s\n" % (len(ERRORS), "\n".join(ERRORS), "\n".join(NOTES)))
    log(f"preview_characters finished, errors: {len(ERRORS)}, see {REPORT}")
    unreal.SystemLibrary.quit_editor()


def tick(_dt):
    # new_blank_map and loading pump Slate, which calls this again before it returns: never run it inside itself
    if ctx.get("busy") or ctx.get("done"):
        return
    ctx["busy"] = True
    try:
        step()
    finally:
        ctx["busy"] = False


def step():
    """One picture: set it up, let the poses and the shaders settle for a moment, take it."""
    try:
        now = time.time()
        if "cam" not in ctx:
            scene()
        elif ctx["i"] >= len(SHOTS):
            finish()
        elif not ctx.get("ready"):
            SHOTS[ctx["i"]][1]()
            ctx["ready"], ctx["t"] = True, now
        elif now - ctx["t"] > 1.5:
            aim_own_eyes()
            capture(SHOTS[ctx["i"]][0])
            ctx["i"], ctx["ready"] = ctx["i"] + 1, False
    except Exception:  # noqa: BLE001
        err(traceback.format_exc())
        finish()


ctx["handle"] = unreal.register_slate_post_tick_callback(tick)
