"""Takes pictures of both missions and the city from fixed spots, without opening a window.

Run it after the levels are built:  .\\Scripts\\run_build.ps1 preview_levels -WithRHI -Offscreen -TimeoutSec 7200
One group only:                     ... -Phase breakout | alarm | offshore | teaser   (default: all of them)

The levels are opened, never saved. For the alarm pictures the ordinary lamps are switched off and the red ones on, as
the game does it. The pictures go to Saved/Screenshots/Levels, always under the same names, so two runs can be compared.
Writes Saved/preview_levels_report.txt; it should say ERRORS (0).
"""

import os
import time
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.abspath(os.path.join(HERE, ".."))
OUT = os.path.join(PROJ, "Saved", "Screenshots", "Levels")
REPORT = os.path.join(PROJ, "Saved", "preview_levels_report.txt")
SIZE = (1280, 720)
FRAMES = 70      # pictures drawn one after the other before the one that is kept: light and eyes settle
EYE = 165.0
B, O, C = "/Game/Breakout/Maps/L_Breakout", "/Game/Offshore/Maps/L_Offshore", "/Game/Offshore/Maps/L_CityTeaser"
HALL = -1000.0   # the floor of the platform's inside

# group: (level, alarm, [(name, x, y, z, yaw, pitch, field of view)])
GROUPS = {
    "breakout": (B, False, [
        ("01_start_hall", 300, 0, EYE, 0, 0, 90), ("02_start_back", 200, 0, EYE, 215, 0, 90),
        ("03_girls_room", 2560, 250, EYE, 115, 0, 90), ("04_corridor", 6100, 5200, EYE, 0, 0, 90),
        ("05_offices", 5350, 360, EYE, 135, 0, 90), ("06_armory", 4950, -500, EYE, -30, 0, 90),
        ("07_lab", 8000, 3650, EYE, -25, 0, 90), ("08_servers", 12850, 1200, EYE, -15, 0, 90),
        ("09_cafeteria", 13300, -700, EYE, -20, 0, 90), ("10_medical", 13250, -3400, EYE, 10, 0, 90),
        ("11_dorms", 10200, -1700, EYE, -20, 0, 90), ("12_chamber", 10950, -4000, EYE, -20, 0, 90),
        ("13_lobby", 6900, -4430, EYE, -90, 0, 90), ("14_reactor", 18400, 4000, EYE, 20, 0, 90),
        ("15_generators", 12100, 5540, EYE, 35, 0, 90), ("16_quarters", 4100, 3600, EYE, 70, 0, 90),
        ("17_yard", 4700, -7000, EYE, -50, 0, 90), ("18_helicopter", 5300, -8300, EYE, -30, 0, 80),
        ("30_girl_close", 2070, 500, 140, 0, -8, 45), ("31_grifinik_close", 2300, 470, 160, -90, 0, 50),
        ("32_hiding_locker", 6500, -60, 150, 90, -5, 70), ("33_hiding_desk", 5700, 100, 150, -90, -12, 70),
        ("34_lab_table", 8500, 3450, 150, 90, -12, 70)]),
    "alarm": (B, True, [
        ("20_alarm_corridor", 10900, -4000, EYE, 180, 0, 90), ("21_alarm_chamber", 10950, -4000, EYE, -20, 0, 90),
        ("22_alarm_lobby", 6900, -4430, EYE, -90, 0, 90), ("23_alarm_cafeteria", 13300, -700, EYE, -20, 0, 90),
        ("24_alarm_start", 300, 0, EYE, 0, 0, 90)]),
    "offshore": (O, False, [
        ("40_deck", -2300, 1100, 175, -22, 0, 90), ("41_deck_walk", -700, 250, 175, -14, 0, 90),
        ("42_corridor", 1300, 0, HALL + EYE, 180, 0, 90), ("43_hall", -560, 120, HALL + EYE, 184, 0, 90),
        ("44_hall_side", -1000, -800, HALL + EYE, 150, 0, 90), ("45_general", -2000, 30, HALL + 160, 180, 0, 55),
        ("46_general_face", -2130, 25, HALL + 180, 190, 0, 40), ("47_armory", 500, -420, HALL + EYE, -35, 0, 90),
        ("48_range", 780, -1200, HALL + EYE, 190, 0, 90), ("49_hangar", 1200, 900, EYE, 140, 0, 90)]),
    "teaser": (C, False, [
        ("60_street", -1500, -150, 170, 4, 0, 90), ("61_ruin", 1300, -300, 170, 25, 0, 90)]),
}

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
KEEP_EDITOR_OPEN = True   # run_build.ps1: this script quits the editor itself
ERRORS, NOTES = [], []
ctx = {"i": 0, "n": 0, "level": None, "handle": None, "start": time.time()}

phase = os.environ.get("BREAKOUT_PHASE", "all")
SHOTS = [(g, s) for g in GROUPS if phase == "all" or g in phase.split(",") for s in GROUPS[g][2]]


def log(msg):
    unreal.log(f"[Breakout] {msg}")
    NOTES.append(str(msg))


def err(msg):
    unreal.log_error(f"[Breakout] error: {msg}")
    ERRORS.append(str(msg))


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def show(actors, on):
    """Lights and lamp glow on or off, the way the game's SetLights leaves them."""
    for a in actors:
        if a:
            a.set_actor_hidden_in_game(not on)
            for c in a.get_components_by_class(unreal.SceneComponent):
                c.set_visibility(on)


def set_up(group):
    level, alarm, _ = GROUPS[group]
    if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(level):
        raise RuntimeError(f"could not open {level}")
    everyone = EAS.get_all_level_actors()
    if level == B:
        d = next((a for a in everyone if a.get_actor_label() == "StoryDirector"), None)
        if d is None:
            raise RuntimeError("no StoryDirector in the level")
        main, red = list(d.get_editor_property("MainLights")), list(d.get_editor_property("AlarmLights"))
        show(main, not alarm)
        show(red, alarm)
        log(f"{group}: {len(main)} ordinary lights, {len(red)} alarm lights")
    for a in everyone:   # people stand in their idle pose, not with their arms spread
        if a.get_actor_label() == "Villain":   # he looks out of the window until you come in: turn him to you
            a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False)
        for c in a.get_components_by_class(unreal.SkeletalMeshComponent):
            c.set_update_animation_in_editor(True)
    cam = EAS.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(0, 0, 150), unreal.Rotator(0, 0, 0))
    c = cam.capture_component2d
    rt = unreal.RenderingLibrary.create_render_target2d(world(), SIZE[0], SIZE[1],
                                                        unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
    for k, v in (("texture_target", rt), ("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR),
                 ("capture_every_frame", False), ("capture_on_movement", False), ("always_persist_rendering_state", True)):
        c.set_editor_property(k, v)
    # a capture leaves the bounced light out unless it is asked for; the eyes adapt at once
    pp = c.get_editor_property("post_process_settings")
    for k, v in (("dynamic_global_illumination_method", unreal.DynamicGlobalIlluminationMethod.LUMEN),
                 ("reflection_method", unreal.ReflectionMethod.LUMEN), ("motion_blur_amount", 0.0),
                 ("auto_exposure_speed_up", 50.0), ("auto_exposure_speed_down", 50.0)):
        pp.set_editor_property("override_" + k, True)
        pp.set_editor_property(k, v)
    c.set_editor_property("post_process_settings", pp)
    ctx.update(cam=cam, cap=c, rt=rt, level=group)


def save(name):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".png")
    if os.path.exists(path):
        os.remove(path)
    unreal.RenderingLibrary.export_render_target(world(), ctx["rt"], OUT, name + ".png")
    if os.path.exists(path):
        log(f"picture {name}.png ({os.path.getsize(path) // 1024} KB)")
    else:
        err(f"no picture {path}")


def finish():
    ctx["done"] = True
    unreal.unregister_slate_post_tick_callback(ctx["handle"])
    log(f"{ctx['i']} of {len(SHOTS)} pictures in {(time.time() - ctx['start']) / 60:.1f} minutes, in {OUT}")
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("ERRORS (%d)\n%s\n\nNOTES\n%s\n" % (len(ERRORS), "\n".join(ERRORS), "\n".join(NOTES)))
    log(f"preview_levels finished, errors: {len(ERRORS)}, see {REPORT}")
    unreal.SystemLibrary.quit_editor()


def step():
    """One drawing per editor tick; after FRAMES of them the picture is kept."""
    try:
        if ctx["i"] >= len(SHOTS):
            finish()
            return
        group, (name, x, y, z, yaw, pitch, fov) = SHOTS[ctx["i"]]
        if ctx["level"] != group:
            set_up(group)
            return
        if ctx["n"] == 0:
            ctx["cam"].set_actor_location_and_rotation(unreal.Vector(x, y, z),
                                                       unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw), False, True)
            ctx["cap"].set_editor_property("fov_angle", float(fov))
        if ctx["n"] in (0, FRAMES // 2):
            unreal.AutomationLibrary.finish_loading_before_screenshot()
        ctx["cap"].capture_scene()
        ctx["n"] += 1
        if ctx["n"] >= FRAMES:
            save(name)
            ctx["i"], ctx["n"] = ctx["i"] + 1, 0
    except Exception:  # noqa: BLE001
        err(traceback.format_exc())
        finish()


def tick(_dt):
    # loading a level pumps Slate, which calls this again before it returns: never run it inside itself
    if ctx.get("busy") or ctx.get("done"):
        return
    ctx["busy"] = True
    try:
        step()
    finally:
        ctx["busy"] = False


if not SHOTS:
    KEEP_EDITOR_OPEN = False
    err(f"unknown group '{phase}': use {', '.join(GROUPS)} or all")
else:
    ctx["handle"] = unreal.register_slate_post_tick_callback(tick)
