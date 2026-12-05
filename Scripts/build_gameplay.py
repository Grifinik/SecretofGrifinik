"""Builds all gameplay assets for Mission 1 "The Breakout" under /Game/Breakout.

Run it with Scripts/run_build.ps1 (it starts the editor headless and runs this file).
It REBUILDS /Game/Breakout/Blueprints, /Input and /Materials from scratch every time,
so make hand edits to copies (or stop using this script) once you start polishing.

What it makes:
  Input      IA_Interact (E), IA_Crouch (Left Ctrl / C), IA_Ignore (Q), IMC_Breakout
  Materials  graybox colours + M_Glass
  Blueprints BP_BreakoutHUD          subtitles, objective, prompt, crosshair (drawn with the HUD canvas)
             BP_BreakoutPlayer       first-person player (child of the template's Horror character:
                                     walk, look, jump, sprint+stamina) + crouch, interact (E), keycards
             BP_Interactable         base class for things you can use with E
             BP_Keycard, BP_Door, BP_Phone
             BP_StoryTrigger         invisible box that fires a story beat once
             BP_HidingSpot           locker; 682 gives up if you are inside
             BP_StoryActor           placeholder character (girl, Grifinik, guards, escort) that walks routes A/B/C
             BP_SCP682               the big placeholder monster that chases you
             BP_StoryDirector        runs the whole mission script: escort, beats 1-6, the guards' cutscene
             BP_ExplosionShake       camera shake
             BP_BreakoutGameMode
"""

import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bo_lib as L  # noqa: E402
from bo_lib import BT, AT, OT, color, vec, log, err  # noqa: E402

PHASE = os.environ.get("BREAKOUT_PHASE", "all")   # all | assets | graphs
REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "build_gameplay_report.txt")

# Subtitle colours
W = color(0.95, 0.95, 0.95)
WHISPER = color(0.55, 0.85, 1.0)
GIRL = color(0.85, 0.9, 1.0)
ALARM = color(1.0, 0.25, 0.2)
GRIF = color(0.8, 0.5, 1.0)
GUARD = color(0.5, 0.65, 1.0)
RADIO = color(0.6, 1.0, 0.6)
PHONE = color(1.0, 0.85, 0.4)
GOOD = color(0.6, 1.0, 0.6)
YOU = color(0.95, 0.9, 0.75)

DIRECTOR_C = L.bp_class_path("BP_StoryDirector")
DIRECTOR_EVENTS = ("Beat1", "Beat2", "Beat3", "Beat4", "Beat5", "Beat6", "StartEscape", "AnswerCall", "IgnoreCall", "AfterCall",
                   "EscortAtSecurityDoor", "EscortGoObservation", "EscortAtObservation", "GuardsArrive")
SHAKE_C = L.bp_class_path("BP_ExplosionShake")

# Player movement (cm/s). The template's horror character: walk 250, sprint 600, tired 150.
WALK_SPEED = 170.0
TIRED_WALK_SPEED = 120.0     # while the stamina bar refills
CROUCH_SPEED = 110.0
CROUCH_CAMERA_DROP = 55.0    # how far the camera goes down when crouching
ESCORT_SPEED = 150.0         # the guard who walks you to Observation B (a bit slower than you)

# ---------------------------------------------------------------------------
# Story text you can edit. Each line: (text, colour, seconds on screen).
# "SHAKE" instead of text = camera shake. Rebuild with run_build.ps1 afterwards.
# ---------------------------------------------------------------------------

# Locked in the girl's room after the alarm, before the guards arrive (about one minute).
GIRL_ROOM_TALK = [
    ("You: Hey... it's okay. It's probably just a drill.", YOU, 4.0),
    ("The girl doesn't answer. She watches the red light on the ceiling.", W, 5.0),
    ("You: Are you scared?", YOU, 3.0),
    ("Girl: No. Not for me.", GIRL, 4.0),
    ("SHAKE", W, 0.0),
    ("Somewhere far away, something heavy hits a wall. The floor shakes.", W, 4.5),
    ("Girl (in your head): You can hear me without my voice. Don't be afraid of that.", WHISPER, 5.5),
    ("You: How... how are you doing that?", YOU, 3.5),
    ("Girl: You always say goodnight to me. Nobody else does.", GIRL, 5.0),
    ("Radio (outside): All units to Wing B. Subject G is priority one. Lethal force authorized.", RADIO, 6.0),
    ("You: Lethal...? She's just a kid!", YOU, 3.5),
    ("Girl: They are coming now. It's alright. Stay close to me.", GIRL, 5.0),
    ("Footsteps. Many of them, running down the corridor toward the door.", W, 4.5),
]

# The four guards burst in (cutscene, the player stands between them and the girl).
GUARDS_TALK = [
    ("Guard: NOBODY MOVE! Hands where we can see them!", GUARD, 4.0),
    ("You step in front of the girl. She holds on to your sleeve.", W, 4.5),
    ("Guard: Step away from the subject, doctor. Orders from the top.", GUARD, 4.5),
    ("You: She's a child! What are you doing?!", YOU, 3.5),
    ("Guard: Subject G is to be terminated. Tonight. MOVE!", GUARD, 4.0),
    ("You: No. You'll have to go through me.", YOU, 3.5),
    ("Girl (in your head): Thank you... Don't be afraid. He is already here.", WHISPER, 5.0),
    ("Guard: Last warning! Three... two...", GUARD, 3.0),
]


def talk(lines, gap=0.4):
    """DSL for a list of subtitle lines, each followed by a pause."""
    out = []
    for text, col, secs in lines:
        if text == "SHAKE":
            out.append("(@Shake)")
            continue
        assert '"' not in text and "@" not in text, text
        out.append(f'(@SayLine "{text}" "{col}" {secs})')
        out.append(f"(Utilities|FlowControl|Delay {secs + gap})")
    return "\n  ".join(out)

# ---------------------------------------------------------------------------
# Input
# ---------------------------------------------------------------------------

def build_input():
    L.ensure_dir(L.INPUT_DIR)
    at = L.asset_tools()
    actions = {}
    for name in ("IA_Interact", "IA_Crouch", "IA_Ignore"):
        actions[name] = at.create_asset(name, L.INPUT_DIR, unreal.InputAction, None)
    imc = at.create_asset("IMC_Breakout", L.INPUT_DIR, unreal.InputMappingContext, unreal.InputMappingContext_Factory())
    mapped = []
    for ia, key in (("IA_Interact", "E"), ("IA_Crouch", "LeftControl"), ("IA_Crouch", "C"), ("IA_Ignore", "Q")):
        k = unreal.Key()
        k.import_text(key)
        imc.map_key(actions[ia], k)
        mapped.append(f"{ia}={k.export_text()}")
    log(f"IMC_Breakout mappings: {mapped}")
    L.save_dir(L.INPUT_DIR)

# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def make_mi(name, parent_path, vectors):
    at = L.asset_tools()
    mi = at.create_asset(name, L.MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", unreal.load_asset(parent_path))
    for p, (r, g, b) in vectors.items():
        unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(mi, p, unreal.LinearColor(r, g, b, 1.0))
    unreal.MaterialEditingLibrary.update_material_instance(mi)
    return mi


def build_materials():
    L.ensure_dir(L.MAT_DIR)
    grid = "/Game/LevelPrototyping/Materials/M_PrototypeGrid"
    flat = "/Game/LevelPrototyping/Materials/M_FlatCol"
    make_mi("MI_Wall", grid, {"SurfaceColor": (0.30, 0.31, 0.33), "TopSurfaceColor": (0.30, 0.31, 0.33)})
    make_mi("MI_Floor", grid, {"SurfaceColor": (0.10, 0.10, 0.11), "TopSurfaceColor": (0.12, 0.12, 0.13)})
    make_mi("MI_Ceiling", flat, {"Base Color": (0.06, 0.06, 0.07)})
    colours = {
        "MI_Girl": (0.85, 0.85, 0.9), "MI_Grifinik": (0.03, 0.0, 0.05), "MI_Guard": (0.04, 0.07, 0.2),
        "MI_Monster": (0.12, 0.17, 0.05), "MI_Keycard": (1.0, 0.75, 0.05), "MI_Door": (0.22, 0.27, 0.32),
        "MI_SecurityDoor": (0.65, 0.3, 0.03), "MI_ExitDoor": (0.03, 0.4, 0.1), "MI_Locker": (0.18, 0.21, 0.19),
        "MI_Desk": (0.28, 0.16, 0.07), "MI_Phone": (0.02, 0.02, 0.02), "MI_Hazard": (0.75, 0.55, 0.0),
        "MI_Skin": (0.75, 0.6, 0.5), "MI_Blood": (0.12, 0.0, 0.0),
    }
    for n, c in colours.items():
        make_mi(n, flat, {"Base Color": c})
    # Glass: simple translucent material
    at = L.asset_tools()
    m = at.create_asset("M_Glass", L.MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    mel = unreal.MaterialEditingLibrary
    base = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
    base.set_editor_property("constant", unreal.LinearColor(0.55, 0.75, 0.85, 1.0))
    op = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 200)
    op.set_editor_property("r", 0.18)
    rough = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 300)
    rough.set_editor_property("r", 0.05)
    mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    L.save_dir(L.MAT_DIR)


def mat(name):
    return f"{L.MAT_DIR}/{name}.{name}"

# ---------------------------------------------------------------------------
# Phase 1: Blueprint assets, variables, components, function signatures
# ---------------------------------------------------------------------------

def assets_phase():
    L.open_blank_map()
    L.wipe_dir(L.BP_DIR)
    L.wipe_dir(L.INPUT_DIR)
    L.wipe_dir(L.MAT_DIR)
    L.ensure_dir(L.BP_DIR)
    build_input()
    build_materials()

    Actor = unreal.Actor.static_class()
    LC = unreal.LinearColor

    # ---- HUD
    hud = L.create_bp("BP_BreakoutHUD", unreal.HUD.static_class())
    for n, t in (("SubtitleText", "string"), ("SubtitleColor", "LinearColor"), ("SubtitleEnd", "float"),
                 ("PromptText", "string"), ("ObjectiveText", "string"), ("BigText", "string"), ("BigTextEnd", "float"),
                 ("bCinematic", "bool")):
        L.add_var(hud, n, t)
    L.add_fn(hud, "ShowSubtitle", [("Text", "string"), ("Color", "LinearColor"), ("Duration", "float")])
    L.add_fn(hud, "SetPrompt", [("Text", "string")])
    L.add_fn(hud, "SetObjective", [("Text", "string")])
    L.add_fn(hud, "ShowBigText", [("Text", "string"), ("Duration", "float")])
    L.add_fn(hud, "SetLetterbox", [("On", "bool")])
    L.compile_bp(hud)

    # ---- Interactable base (no components; children add their meshes)
    inter = L.create_bp("BP_Interactable", Actor)
    L.add_var(inter, "Prompt", "string", editable=True)
    L.add_fn(inter, "Interact", [("Player", Actor)], [("Handled", "bool")])  # has an output so children override it as a function
    L.add_fn(inter, "SayLine", [("Text", "string"), ("Color", "LinearColor"), ("Duration", "float")])
    L.add_comp(inter, unreal.SceneComponent, "Root")
    L.compile_bp(inter)
    inter_c = inter.generated_class()

    # ---- Player (child of the template's horror character: sprint + stamina bar)
    horror = unreal.load_asset("/Game/Variant_Horror/Blueprints/BP_HorrorCharacter")
    pl = L.create_bp("BP_BreakoutPlayer", horror.generated_class())
    L.add_var(pl, "Keycards", "name", array=True)
    L.add_var(pl, "FocusActor", Actor)
    L.add_var(pl, "bInHidingSpot", "bool")
    L.add_var(pl, "CamRig", unreal.SceneComponent.static_class())   # the arms mesh the camera hangs on
    L.add_var(pl, "CrouchOffset", "float")
    L.add_var(pl, "CrouchDrop", "float", editable=True)
    L.add_fn(pl, "FindCamRig")
    L.add_fn(pl, "CrouchCameraTick", [("DeltaSeconds", "float")])
    L.add_fn(pl, "AddKeycard", [("Card", "name")])
    L.add_fn(pl, "HasKeycard", [("Card", "name")], [("Has", "bool")])
    L.add_fn(pl, "SayLine", [("Text", "string"), ("Color", "LinearColor"), ("Duration", "float")])
    L.add_fn(pl, "SetHUDPrompt", [("Text", "string")])
    L.add_fn(pl, "UpdateFocus")
    L.add_fn(pl, "DoInteract")
    L.add_fn(pl, "StartCrouch")
    L.add_fn(pl, "StopCrouch")
    L.add_fn(pl, "DoIgnore")
    L.add_fn(pl, "RespawnAt", [("Location", "Vector")])
    L.compile_bp(pl)
    # allow crouching + a calmer walking speed (sprint speed and stamina stay as in the template)
    try:
        cdo = BT.get_default_object(pl)
        cm = cdo.get_editor_property("character_movement")
        nav = cm.get_editor_property("nav_agent_props")
        nav.set_editor_property("can_crouch", True)
        cm.set_editor_property("nav_agent_props", nav)
        cm.set_editor_property("max_walk_speed", WALK_SPEED)
        cm.set_editor_property("max_walk_speed_crouched", CROUCH_SPEED)
        cdo.set_editor_property("Walk Speed", WALK_SPEED)                   # template variables (sprint logic)
        cdo.set_editor_property("Recovering Walk Speed", TIRED_WALK_SPEED)
        log(f"crouch enabled: {cm.get_editor_property('nav_agent_props').get_editor_property('can_crouch')}, "
            f"walk {cdo.get_editor_property('Walk Speed')}, sprint {cdo.get_editor_property('Sprint Speed')}")
    except Exception as e:
        err(f"movement setup: {e}")
    L.set_defaults(pl, {"CrouchDrop": CROUCH_CAMERA_DROP})

    # ---- Keycard
    key = L.create_bp("BP_Keycard", inter_c)
    L.add_var(key, "CardName", "name", editable=True)
    L.add_var(key, "CardLabel", "string", editable=True)
    L.add_fn(key, "Interact")  # override
    L.mesh_comp(key, "CardMesh", L.CUBE, loc=(0, 0, 1), scale=(0.3, 0.2, 0.02), material=mat("MI_Keycard"))
    glow = L.add_comp(key, unreal.PointLightComponent, "Glow")
    L.set_props(glow, intensity=60.0, attenuation_radius=120.0, light_color=unreal.Color(80, 200, 255, 255),
                relative_location=vec(0, 0, 20))
    L.set_defaults(key, {"Prompt": "[E] Pick up keycard", "CardName": "Level2", "CardLabel": "Level 2 keycard"})

    # ---- Door (the door panel slides up into the wall)
    door = L.create_bp("BP_Door", inter_c)
    for n, t, ed in (("bRequiresCard", "bool", True), ("RequiredCard", "name", True), ("CardLabel", "string", True),
                     ("bLocked", "bool", True), ("LockedMessage", "string", True), ("bOpen", "bool", False),
                     ("OpenOffset", "float", False), ("OpenHeight", "float", True)):
        L.add_var(door, n, t, editable=ed)
    L.add_fn(door, "Interact")
    L.add_fn(door, "OpenDoor")
    L.add_fn(door, "CloseDoor")
    L.add_fn(door, "SetLockState", [("Locked", "bool"), ("Message", "string")])
    L.mesh_comp(door, "DoorMesh", L.CUBE, loc=(0, 0, 150), scale=(2.0, 0.1, 3.0), material=mat("MI_Door"))
    L.set_defaults(door, {"Prompt": "[E] Open door", "OpenHeight": 300.0, "LockedMessage": "It's locked.",
                          "CardLabel": "a keycard"})

    # ---- Phone
    ph = L.create_bp("BP_Phone", inter_c)
    L.add_var(ph, "bRinging", "bool")
    L.add_fn(ph, "Interact")
    L.add_fn(ph, "StartRinging")
    L.add_fn(ph, "StopRinging")
    L.mesh_comp(ph, "PhoneMesh", L.CUBE, loc=(0, 0, 5), scale=(0.25, 0.18, 0.1), material=mat("MI_Phone"))
    rl = L.add_comp(ph, unreal.PointLightComponent, "RingLight")
    L.set_props(rl, intensity=400.0, attenuation_radius=300.0, light_color=unreal.Color(80, 255, 120, 255),
                relative_location=vec(0, 0, 30))
    if not L.try_set(rl, "visible", False):
        rl.set_visibility(False)
    L.set_defaults(ph, {"Prompt": "[E] Answer phone"})

    # ---- Story trigger
    trig = L.create_bp("BP_StoryTrigger", Actor)
    L.add_var(trig, "BeatId", "int", editable=True)
    L.add_var(trig, "bFired", "bool")
    L.add_var(trig, "bPlayerInside", "bool")
    L.add_fn(trig, "Rearm")
    box = L.add_comp(trig, unreal.BoxComponent, "Box")
    L.set_props(box, box_extent=vec(100, 100, 100), relative_location=vec(0, 0, 100))
    L.compile_bp(trig)

    # ---- Hiding spot (locker, open at -Y)
    hide = L.create_bp("BP_HidingSpot", Actor)
    hb = L.add_comp(hide, unreal.BoxComponent, "Box")
    L.set_props(hb, box_extent=vec(45, 45, 90), relative_location=vec(0, 0, 95))
    L.mesh_comp(hide, "Back", L.CUBE, loc=(0, 60, 110), scale=(1.3, 0.1, 2.2), material=mat("MI_Locker"))
    L.mesh_comp(hide, "Left", L.CUBE, loc=(-60, 0, 110), scale=(0.1, 1.3, 2.2), material=mat("MI_Locker"))
    L.mesh_comp(hide, "Right", L.CUBE, loc=(60, 0, 110), scale=(0.1, 1.3, 2.2), material=mat("MI_Locker"))
    L.mesh_comp(hide, "Top", L.CUBE, loc=(0, 0, 225), scale=(1.3, 1.3, 0.1), material=mat("MI_Locker"))
    L.compile_bp(hide)

    # ---- Story actor (placeholder character). Root = static mesh so sweeps work.
    sa = L.create_bp("BP_StoryActor", unreal.StaticMeshActor.static_class())
    for n, t, ed in (("RouteA", "Vector", True), ("RouteB", "Vector", True), ("RouteC", "Vector", True)):
        L.add_var(sa, n, t, array=True, editable=ed)
    for n, t, ed in (("Waypoints", "Vector", False),):
        L.add_var(sa, n, t, array=True, editable=ed)
    for n, t, ed in (("WpIndex", "int", False), ("MoveSpeed", "float", True), ("bMoving", "bool", False),
                     ("bPaused", "bool", False),
                     ("bHideAtEnd", "bool", False), ("bSweepRoute", "bool", True), ("DisplayName", "string", True),
                     ("HomeLocation", "Vector", False)):
        L.add_var(sa, n, t, editable=ed)
    L.add_fn(sa, "StartRoute", [("Route", "int"), ("Speed", "float"), ("HideAtEnd", "bool")])
    L.add_fn(sa, "Appear")
    L.add_fn(sa, "Vanish")
    L.add_fn(sa, "Fall")
    L.add_fn(sa, "StandUp")
    L.add_fn(sa, "FaceActor", [("Target", Actor)])
    L.add_fn(sa, "StepTo", [("Target", "Vector"), ("DeltaSeconds", "float"), ("Speed", "float"), ("Sweep", "bool")],
             [("Reached", "bool")])
    L.add_fn(sa, "MoveTick", [("DeltaSeconds", "float")])
    L.add_fn(sa, "CustomTick", [("DeltaSeconds", "float")], [("Done", "bool")])  # output -> overridable function
    head = L.add_comp(sa, unreal.StaticMeshComponent, "Head")
    L.set_props(head, static_mesh=unreal.load_asset(L.SPHERE), relative_location=vec(0, 0, 62),
                absolute_scale=True, relative_scale3d=vec(0.42, 0.42, 0.42))
    head.set_material(0, unreal.load_asset(mat("MI_Skin")))
    L.compile_bp(sa)
    try:
        cdo = BT.get_default_object(sa)
        smc = cdo.get_editor_property("static_mesh_component")
        L.set_props(smc, mobility=unreal.ComponentMobility.MOVABLE, static_mesh=unreal.load_asset(L.CYLINDER))
    except Exception as e:
        err(f"story actor root: {e}")
    L.set_defaults(sa, {"MoveSpeed": 220.0, "DisplayName": "Someone"})
    sa_c = sa.generated_class()

    # ---- SCP-682 placeholder
    mon = L.create_bp("BP_SCP682", sa_c)
    for n, t, ed in (("bChasing", "bool", False), ("ChaseSpeed", "float", True), ("ChaseEnd", "float", False)):
        L.add_var(mon, n, t, editable=ed)
    L.add_fn(mon, "CustomTick")  # override
    L.add_fn(mon, "StartChase", [("Duration", "float")])
    L.add_fn(mon, "GiveUp")
    L.add_fn(mon, "CatchPlayer")
    L.add_fn(mon, "ReturnHome")
    L.set_defaults(mon, {"ChaseSpeed": 430.0, "DisplayName": "SCP-682"})

    # ---- Camera shake
    shake = L.create_bp("BP_ExplosionShake", unreal.LegacyCameraShake.static_class())
    L.compile_bp(shake)
    try:
        scdo = BT.get_default_object(shake)
        scdo.set_editor_property("oscillation_duration", 1.2)
        scdo.set_editor_property("oscillation_blend_out_time", 0.6)
        ro = scdo.get_editor_property("rot_oscillation")
        for axis, amp, freq in (("pitch", 4.0, 28.0), ("yaw", 3.0, 22.0), ("roll", 3.0, 18.0)):
            o = ro.get_editor_property(axis)
            o.set_editor_property("amplitude", amp)
            o.set_editor_property("frequency", freq)
            ro.set_editor_property(axis, o)
        scdo.set_editor_property("rot_oscillation", ro)
        lo = scdo.get_editor_property("loc_oscillation")
        oz = lo.get_editor_property("z")
        oz.set_editor_property("amplitude", 6.0)
        oz.set_editor_property("frequency", 35.0)
        lo.set_editor_property("z", oz)
        scdo.set_editor_property("loc_oscillation", lo)
    except Exception as e:
        err(f"shake setup: {e}")
    L.compile_bp(shake)

    # ---- Director
    d = L.create_bp("BP_StoryDirector", Actor)
    door_c = door.generated_class()
    for n, t in (("Girl", sa_c), ("Grifinik", sa_c), ("Monster", mon.generated_class()), ("GirlDoor", door_c),
                 ("WingDoor", door_c), ("ExitDoor", door_c), ("Phone", ph.generated_class()), ("GuardCard", key.generated_class()),
                 ("ChaseTrigger", trig.generated_class()), ("Checkpoint", Actor), ("ChamberGlass", Actor),
                 ("Escort", sa_c), ("SecurityDoor", door_c), ("ObsDoor", door_c), ("PlayerSpot", Actor), ("GirlSpot", Actor)):
        L.add_var(d, n, t, editable=True)
    L.add_var(d, "Guards", sa_c, array=True, editable=True)
    L.add_var(d, "BloodPools", Actor, array=True, editable=True)
    L.add_var(d, "MainLights", Actor, array=True, editable=True)
    L.add_var(d, "AlarmLights", Actor, array=True, editable=True)
    L.add_var(d, "bPhoneAwaiting", "bool")
    L.add_var(d, "bMonsterOut", "bool")
    L.add_var(d, "bCinematic", "bool")
    L.add_var(d, "LookTarget", Actor)
    L.add_var(d, "UnlockedBeat", "int")   # story triggers above this number are ignored (no skipping ahead)
    L.add_var(d, "EscortStage", "int")    # 1 walk to security door, 2 wait for you to open it, 3 walk to Observation B, 4 done
    L.add_fn(d, "SayLine", [("Text", "string"), ("Color", "LinearColor"), ("Duration", "float")])
    L.add_fn(d, "Objective", [("Text", "string")])
    L.add_fn(d, "BigText", [("Text", "string"), ("Duration", "float")])
    L.add_fn(d, "SetLights", [("Alarm", "bool")])
    L.add_fn(d, "Shake")
    L.add_fn(d, "CanFire", [("BeatId", "int")], [("Ok", "bool")])
    L.add_fn(d, "GiveCard", [("Card", "name")])
    L.add_fn(d, "Cinematic", [("On", "bool")])
    L.add_fn(d, "Fade", [("FromAlpha", "float"), ("ToAlpha", "float"), ("Duration", "float")])
    L.add_fn(d, "PlacePlayer")
    L.add_fn(d, "FallGuard", [("Index", "int")])
    L.add_fn(d, "EscortTick")
    L.add_fn(d, "CinematicLookTick", [("DeltaSeconds", "float")])
    L.add_fn(d, "TriggerBeat", [("BeatId", "int")])
    L.add_fn(d, "PhoneChoice", [("Answer", "bool")])
    L.add_fn(d, "OnMonsterGaveUp")
    L.add_fn(d, "OnPlayerCaught")
    for ev in DIRECTOR_EVENTS:
        L.add_event(d, ev)
    L.add_comp(d, unreal.BillboardComponent, "Icon")
    L.compile_bp(d)

    # ---- Game mode
    gm = L.create_bp("BP_BreakoutGameMode", unreal.GameModeBase.static_class())
    L.compile_bp(gm)
    gcdo = BT.get_default_object(gm)
    gcdo.set_editor_property("default_pawn_class", pl.generated_class())
    gcdo.set_editor_property("hud_class", hud.generated_class())
    gcdo.set_editor_property("player_controller_class",
                             unreal.load_asset("/Game/Variant_Horror/Blueprints/BP_HorrorPlayerController").generated_class())
    L.compile_bp(gm)

    L.save_dir(L.ROOT)
    log("assets phase done")

# ---------------------------------------------------------------------------
# Phase 2: graphs
# ---------------------------------------------------------------------------

def hud_call(fn, args):
    """DSL snippet: cast the player's HUD and call one of its functions."""
    return f"""
  (bind hud (Utilities|Casting|CastToBP_BreakoutHUD (HUD|GetHUD (Game|GetPlayerController 0)))
    (:then
      (@BP_BreakoutHUD.{fn} :self hud {args}))
    (:CastFailed))"""


SAY_FN = "(fn SayLine (Text Color Duration)" + hud_call("ShowSubtitle", ":Text Text :Color Color :Duration Duration") + ")"

DIRECTOR = f"""(Utilities|Casting|CastToBP_StoryDirector (Actor|GetActorOfClass "{DIRECTOR_C}"))"""


def graphs_phase():
    L.refresh_node_cache()
    bp = {n: L.load_bp(n) for n in ("BP_BreakoutHUD", "BP_Interactable", "BP_BreakoutPlayer", "BP_Keycard",
                                     "BP_Door", "BP_Phone", "BP_StoryTrigger", "BP_HidingSpot", "BP_StoryActor",
                                     "BP_SCP682", "BP_StoryDirector")}
    for b in bp.values():
        L.clear_event_graph(b)

    # ---------------- HUD
    h = bp["BP_BreakoutHUD"]
    L.write_graph(h, "ShowSubtitle", """(fn ShowSubtitle (Text Color Duration)
  (@SetSubtitleText Text)
  (@SetSubtitleColor Color)
  (@SetSubtitleEnd (+ (Utilities|Time|GetGameTimeinSeconds) Duration)))""")
    L.write_graph(h, "SetPrompt", "(fn SetPrompt (Text) (@SetPromptText Text))")
    L.write_graph(h, "SetObjective", "(fn SetObjective (Text) (@SetObjectiveText Text))")
    L.write_graph(h, "ShowBigText", """(fn ShowBigText (Text Duration)
  (@SetBigText Text)
  (@SetBigTextEnd (+ (Utilities|Time|GetGameTimeinSeconds) Duration)))""")
    L.write_graph(h, "SetLetterbox", "(fn SetLetterbox (On) (@SetbCinematic On))")
    L.write_graph(h, "EventGraph", f"""(event EventReceiveDrawHUD (SizeX SizeY)
  (if (@GetbCinematic)
    (HUD|DrawRect :RectColor "{color(0, 0, 0, 1)}" :ScreenX 0.0 :ScreenY 0.0 :ScreenW SizeX :ScreenH (/ SizeY 9))
    (HUD|DrawRect :RectColor "{color(0, 0, 0, 1)}" :ScreenX 0.0 :ScreenY (- SizeY (/ SizeY 9)) :ScreenW SizeX :ScreenH (/ SizeY 9))
    (else
      (HUD|DrawRect :RectColor "{color(1, 1, 1, 0.7)}" :ScreenX (- (/ SizeX 2) 2) :ScreenY (- (/ SizeY 2) 2) :ScreenW 4.0 :ScreenH 4.0)
      (if (> (Utilities|String|Len (@GetObjectiveText)) 0)
        (HUD|DrawText :Text (Utilities|String|Append "Objective: " (@GetObjectiveText)) :TextColor "{color(0.85, 0.85, 0.85)}" :ScreenX 40.0 :ScreenY 30.0 :Scale 1.3))
      (if (> (Utilities|String|Len (@GetPromptText)) 0)
        (bind (pw ph) (HUD|GetTextSize :Text (@GetPromptText) :Scale 1.4))
        (HUD|DrawText :Text (@GetPromptText) :TextColor "{color(1, 0.9, 0.5)}" :ScreenX (/ (- SizeX pw) 2) :ScreenY (+ (/ SizeY 2) 40) :Scale 1.4))))
  (if (< (Utilities|Time|GetGameTimeinSeconds) (@GetSubtitleEnd))
    (bind (sw sh) (HUD|GetTextSize :Text (@GetSubtitleText) :Scale 1.6))
    (HUD|DrawText :Text (@GetSubtitleText) :TextColor (@GetSubtitleColor) :ScreenX (/ (- SizeX sw) 2) :ScreenY (/ (* SizeY 4) 5) :Scale 1.6))
  (if (< (Utilities|Time|GetGameTimeinSeconds) (@GetBigTextEnd))
    (bind (bw bh) (HUD|GetTextSize :Text (@GetBigText) :Scale 3.0))
    (HUD|DrawText :Text (@GetBigText) :TextColor "{color(1, 1, 1)}" :ScreenX (/ (- SizeX bw) 2) :ScreenY (/ (* SizeY 2) 5) :Scale 3.0)))""")
    L.compile_bp(h)

    # ---------------- Interactable base
    i = bp["BP_Interactable"]
    L.write_graph(i, "Interact", "(fn Interact (Player) (return false))")
    L.write_graph(i, "SayLine", SAY_FN)
    L.compile_bp(i)

    # ---------------- Player
    p = bp["BP_BreakoutPlayer"]
    L.write_graph(p, "AddKeycard", "(fn AddKeycard (Card) (Utilities|Array|AddUnique (@GetKeycards) Card))")
    L.write_graph(p, "HasKeycard", "(fn HasKeycard (Card) (return (Utilities|Array|ContainsItem (@GetKeycards) Card)))")
    L.write_graph(p, "SayLine", SAY_FN)
    L.write_graph(p, "SetHUDPrompt", "(fn SetHUDPrompt (Text)" + hud_call("SetPrompt", ":Text Text") + ")")
    L.write_graph(p, "UpdateFocus", """(fn UpdateFocus ()
  (bind cam (Game|GetPlayerCameraManager 0))
  (bind start (Camera|GetCameraLocation cam))
  (bind fwd (Math|Vector|GetForwardVector (Camera|GetCameraRotation cam)))
  (bind tend (Math|Vector|MakeVector (+ (.x start) (* (.x fwd) 250.0)) (+ (.y start) (* (.y fwd) 250.0)) (+ (.z start) (* (.z fwd) 250.0))))
  (bind (hit ok) (Collision|LineTraceByChannel :Start start :End tend :TraceChannel "TraceTypeQuery1" :bIgnoreSelf true))
  (if ok
    (bind (b1 b2 b3 b4 b5 b6 b7 b8 b9 hitActor) (Collision|BreakHitResult hit))
    (bind ia (Utilities|Casting|CastToBP_Interactable hitActor)
      (:then
        (@SetFocusActor ia)
        (@SetHUDPrompt (@BP_Interactable.GetPrompt :self ia)))
      (:CastFailed
        (@SetFocusActor)
        (@SetHUDPrompt "")))
    (else
      (@SetFocusActor)
      (@SetHUDPrompt ""))))""")
    L.write_graph(p, "DoInteract", """(fn DoInteract ()
  (bind ia2 (Utilities|Casting|CastToBP_Interactable (@GetFocusActor))
    (:then (@BP_Interactable.Interact :self ia2 :Player self))
    (:CastFailed)))""")
    L.write_graph(p, "StartCrouch", "(fn StartCrouch () (Character|Crouch))")
    L.write_graph(p, "StopCrouch", "(fn StopCrouch () (Character|UnCrouch))")
    # The template's camera sits on the arms mesh, which Unreal keeps at standing height while crouched,
    # so we lower that mesh (and with it the camera) ourselves, smoothly.
    L.write_graph(p, "FindCamRig", """(fn FindCamRig ()
  (bind camc (Utilities|Casting|CastToCameraComponent (Actor|GetComponentbyClass self "/Script/Engine.CameraComponent"))
    (:then (@SetCamRig (Transformation|GetAttachParent camc)))
    (:CastFailed)))""")
    L.write_graph(p, "CrouchCameraTick", """(fn CrouchCameraTick (DeltaSeconds)
  (@SetCrouchOffset (Math|Interpolation|FInterpTo (@GetCrouchOffset) (select (Variables|Character|GetIsCrouched) (- 0.0 (@GetCrouchDrop)) 0.0) DeltaSeconds 10.0))
  (Transformation|SetRelativeLocation (@GetCamRig) (Math|Vector|MakeVector 0.0 0.0 (@GetCrouchOffset))))""")
    L.write_graph(p, "DoIgnore", f"""(fn DoIgnore ()
  (bind dir1 {DIRECTOR}
    (:then (@BP_StoryDirector.PhoneChoice :self dir1 :Answer false))
    (:CastFailed)))""")
    L.write_graph(p, "RespawnAt", "(fn RespawnAt (Location) (Transformation|SetActorLocation :NewLocation Location :bTeleport true))")
    L.write_graph(p, "EventGraph", """(event EventTick (DeltaSeconds)
  (@UpdateFocus)
  (@CrouchCameraTick DeltaSeconds))
(event EventPossessed (NewController)
  (@FindCamRig)
  (bind pc (Utilities|Casting|CastToPlayerController NewController)
    (:then
      (Input|AddMappingContext (PlayerController|LocalPlayerSubsystems|GetEnhancedInputLocalPlayerSubsystem pc) "/Game/Breakout/Input/IMC_Breakout.IMC_Breakout" 1))
    (:CastFailed)))""")
    L.wire_input(p, "IA_Interact", "Started", "DoInteract", (0, 600))
    L.wire_input(p, "IA_Crouch", "Started", "StartCrouch", (0, 900))
    L.wire_input(p, "IA_Crouch", "Completed", "StopCrouch", (0, 900))
    L.wire_input(p, "IA_Ignore", "Started", "DoIgnore", (0, 1200))
    L.compile_bp(p)

    # ---------------- Keycard
    k = bp["BP_Keycard"]
    L.write_graph(k, "Interact", f"""(fn Interact (Player)
  (bind pk (Utilities|Casting|CastToBP_BreakoutPlayer Player)
    (:then
      (@BP_BreakoutPlayer.AddKeycard :self pk :Card (@GetCardName))
      (@SayLine (Utilities|String|Append "Picked up: " (@GetCardLabel)) "{GOOD}" 3.0)
      (Actor|DestroyActor))
    (:CastFailed)))""")
    L.compile_bp(k)

    # ---------------- Door
    dr = bp["BP_Door"]
    L.write_graph(dr, "OpenDoor", "(fn OpenDoor () (@SetbOpen true))")
    L.write_graph(dr, "CloseDoor", "(fn CloseDoor () (@SetbOpen false))")
    L.write_graph(dr, "SetLockState", "(fn SetLockState (Locked Message) (@SetbLocked Locked) (@SetLockedMessage Message))")
    L.write_graph(dr, "Interact", f"""(fn Interact (Player)
  (if (@GetbLocked)
    (@SayLine (@GetLockedMessage) "{ALARM}" 2.5)
    (elif (@GetbOpen)
      (@CloseDoor)
      (else
        (bind pd (Utilities|Casting|CastToBP_BreakoutPlayer Player)
          (:then
            (if (or (not (@GetbRequiresCard)) (@BP_BreakoutPlayer.HasKeycard :self pd :Card (@GetRequiredCard)))
              (@OpenDoor)
              (else
                (@SayLine (Utilities|String|Append "Access denied. You need " (@GetCardLabel)) "{ALARM}" 2.5))))
          (:CastFailed))))))""")
    L.write_graph(dr, "EventGraph", """(event EventTick (DeltaSeconds)
  (bind cur (@SetOpenOffset (Math|Interpolation|FInterptoConstant (@GetOpenOffset) (select (@GetbOpen) (@GetOpenHeight) 0.0) DeltaSeconds 350.0)))
  (Transformation|SetRelativeLocation (@GetDoorMesh) (Math|Vector|MakeVector 0.0 0.0 (+ 150.0 cur))))""")
    L.compile_bp(dr)

    # ---------------- Phone
    ph = bp["BP_Phone"]
    L.write_graph(ph, "StartRinging", "(fn StartRinging () (@SetbRinging true) (Rendering|SetVisibility (@GetRingLight) true))")
    L.write_graph(ph, "StopRinging", "(fn StopRinging () (@SetbRinging false) (Rendering|SetVisibility (@GetRingLight) false))")
    L.write_graph(ph, "Interact", f"""(fn Interact (Player)
  (if (@GetbRinging)
    (bind dir2 {DIRECTOR}
      (:then (@BP_StoryDirector.PhoneChoice :self dir2 :Answer true))
      (:CastFailed))
    (else
      (@SayLine "An old desk phone. The line is dead." "{W}" 2.0))))""")
    L.compile_bp(ph)

    # ---------------- Story trigger
    t = bp["BP_StoryTrigger"]
    L.write_graph(t, "Rearm", "(fn Rearm () (@SetbFired false))")
    # The trigger remembers whether the player stands in it and fires once the director allows its beat,
    # so walking into a later beat's area too early does nothing (and it still fires if you wait inside).
    L.write_graph(t, "EventGraph", f"""(event Collision|EventActorBeginOverlap (OtherActor)
  (bind pt (Utilities|Casting|CastToBP_BreakoutPlayer OtherActor)
    (:then (@SetbPlayerInside true))
    (:CastFailed)))
(event Collision|EventActorEndOverlap (OtherActor)
  (bind pt2 (Utilities|Casting|CastToBP_BreakoutPlayer OtherActor)
    (:then (@SetbPlayerInside false))
    (:CastFailed)))
(event EventTick (DeltaSeconds)
  (if (and (@GetbPlayerInside) (not (@GetbFired)))
    (bind dir3 {DIRECTOR}
      (:then
        (if (@BP_StoryDirector.CanFire :self dir3 :BeatId (@GetBeatId))
          (@SetbFired true)
          (@BP_StoryDirector.TriggerBeat :self dir3 :BeatId (@GetBeatId))))
      (:CastFailed))))""")
    L.compile_bp(t)

    # ---------------- Hiding spot
    hs = bp["BP_HidingSpot"]
    L.write_graph(hs, "EventGraph", f"""(event Collision|EventActorBeginOverlap (OtherActor)
  (bind ph1 (Utilities|Casting|CastToBP_BreakoutPlayer OtherActor)
    (:then
      (@BP_BreakoutPlayer.SetbInHidingSpot :self ph1 :bInHidingSpot true)
      (@BP_BreakoutPlayer.SayLine :self ph1 :Text "You squeeze into the locker and hold your breath..." :Color "{WHISPER}" :Duration 3.0))
    (:CastFailed)))
(event Collision|EventActorEndOverlap (OtherActor)
  (bind ph2 (Utilities|Casting|CastToBP_BreakoutPlayer OtherActor)
    (:then (@BP_BreakoutPlayer.SetbInHidingSpot :self ph2 :bInHidingSpot false))
    (:CastFailed)))""")
    L.compile_bp(hs)

    # ---------------- Story actor
    s = bp["BP_StoryActor"]
    L.write_graph(s, "Appear", "(fn Appear () (Rendering|SetActorHiddenInGame self false) (Collision|SetActorEnableCollision self true))")
    L.write_graph(s, "Vanish", "(fn Vanish () (Rendering|SetActorHiddenInGame self true) (Collision|SetActorEnableCollision self false))")
    L.write_graph(s, "StartRoute", """(fn StartRoute (Route Speed HideAtEnd)
  (if (== Route 0)
    (@SetWaypoints (@GetRouteA))
    (elif (== Route 1)
      (@SetWaypoints (@GetRouteB))
      (else (@SetWaypoints (@GetRouteC)))))
  (@SetWpIndex 0)
  (@SetMoveSpeed Speed)
  (@SetbHideAtEnd HideAtEnd)
  (@SetbPaused false)
  (@SetbMoving true)
  (@Appear))""")
    L.write_graph(s, "Fall", """(fn Fall ()
  (bind r0 (Transformation|GetActorRotation))
  (bind l0 (Transformation|GetActorLocation))
  (Transformation|SetActorLocationAndRotation :NewLocation (Math|Vector|MakeVector (.x l0) (.y l0) (- (.z l0) 50.0)) :NewRotation (Math|Rotator|MakeRotator 85.0 0.0 (.yaw r0))))""")
    L.write_graph(s, "StandUp", """(fn StandUp ()
  (bind r1 (Transformation|GetActorRotation))
  (bind l1 (Transformation|GetActorLocation))
  (Transformation|SetActorLocationAndRotation :NewLocation (Math|Vector|MakeVector (.x l1) (.y l1) (+ (.z l1) 50.0)) :NewRotation (Math|Rotator|MakeRotator 0.0 0.0 (.yaw r1))))""")
    L.write_graph(s, "FaceActor", """(fn FaceActor (Target)
  (bind lr (Math|Rotator|FindLookatRotation (Transformation|GetActorLocation) (Transformation|GetActorLocation Target)))
  (Transformation|SetActorRotation :NewRotation (Math|Rotator|MakeRotator 0.0 0.0 (.yaw lr))))""")
    L.write_graph(s, "StepTo", """(fn StepTo (Target DeltaSeconds Speed Sweep)
  (bind here (Transformation|GetActorLocation))
  (bind nxt (Math|Interpolation|VInterptoConstant here Target DeltaSeconds Speed))
  (bind look (Math|Rotator|FindLookatRotation here Target))
  (Transformation|SetActorLocationAndRotation :NewLocation nxt :NewRotation (Math|Rotator|MakeRotator 0.0 0.0 (.yaw look)) :bSweep Sweep)
  (return (< (Math|Vector|Distance(Vector) (Transformation|GetActorLocation) Target) 8.0)))""")
    L.write_graph(s, "MoveTick", """(fn MoveTick (DeltaSeconds)
  (if (and (@GetbMoving) (not (@GetbPaused)))
    (if (< (@GetWpIndex) (Utilities|Array|Length (@GetWaypoints)))
      (bind wp (Utilities|Array|Get(acopy) (@GetWaypoints) (@GetWpIndex)))
      (bind reached (@StepTo wp DeltaSeconds (@GetMoveSpeed) (@GetbSweepRoute)))
      (if reached
        (@SetWpIndex (+ (@GetWpIndex) 1)))
      (else
        (@SetbMoving false)
        (if (@GetbHideAtEnd)
          (@Vanish))))))""")
    L.write_graph(s, "CustomTick", "(fn CustomTick (DeltaSeconds) (return false))")
    L.write_graph(s, "EventGraph", """(event EventBeginPlay
  (@SetHomeLocation (Transformation|GetActorLocation)))
(event EventTick (DeltaSeconds)
  (@CustomTick DeltaSeconds)
  (@MoveTick DeltaSeconds))""")
    L.compile_bp(s)

    # ---------------- 682
    m = bp["BP_SCP682"]
    L.write_graph(m, "StartChase", """(fn StartChase (Duration)
  (@SetbMoving false)
  (@SetbChasing true)
  (@SetChaseEnd (+ (Utilities|Time|GetGameTimeinSeconds) Duration))
  (@Appear))""")
    L.write_graph(m, "GiveUp", f"""(fn GiveUp ()
  (@SetbChasing false)
  (@StartRoute 1 260.0 false)
  (bind dir4 {DIRECTOR}
    (:then (@BP_StoryDirector.OnMonsterGaveUp :self dir4))
    (:CastFailed)))""")
    L.write_graph(m, "CatchPlayer", f"""(fn CatchPlayer ()
  (@SetbChasing false)
  (bind dir5 {DIRECTOR}
    (:then (@BP_StoryDirector.OnPlayerCaught :self dir5))
    (:CastFailed)))""")
    L.write_graph(m, "ReturnHome", """(fn ReturnHome ()
  (@SetbChasing false)
  (@SetbMoving false)
  (Transformation|SetActorLocation :NewLocation (@GetHomeLocation) :bTeleport true))""")
    L.write_graph(m, "CustomTick", """(fn CustomTick (DeltaSeconds)
  (if (@GetbChasing)
    (bind pm (Utilities|Casting|CastToBP_BreakoutPlayer (Game|GetPlayerCharacter 0))
      (:then
        (if (or (@BP_BreakoutPlayer.GetbInHidingSpot :self pm) (> (Utilities|Time|GetGameTimeinSeconds) (@GetChaseEnd)))
          (@GiveUp)
          (else
            (bind ploc (Transformation|GetActorLocation pm))
            (bind myloc (Transformation|GetActorLocation))
            (bind goal (Math|Vector|MakeVector (.x ploc) (.y ploc) (.z myloc)))
            (@StepTo goal DeltaSeconds (@GetChaseSpeed) true)
            (if (< (Math|Vector|Distance(Vector) (Transformation|GetActorLocation) goal) 260.0)
              (@CatchPlayer)))))
      (:CastFailed))))""")
    L.compile_bp(m)

    # ---------------- Director
    d = bp["BP_StoryDirector"]
    player0 = "(Game|GetPlayerCharacter 0)"
    # Declare the custom events first so functions (and the event graph itself) can call them.
    L.write_graph(d, "EventGraph", " ".join(f"(event Custom|{ev})" for ev in DIRECTOR_EVENTS))
    L.compile_bp(d)
    L.refresh_node_cache()
    L.write_graph(d, "SayLine", SAY_FN)
    L.write_graph(d, "Objective", "(fn Objective (Text)" + hud_call("SetObjective", ":Text Text") + ")")
    L.write_graph(d, "BigText", "(fn BigText (Text Duration)" + hud_call("ShowBigText", ":Text Text :Duration Duration") + ")")
    L.write_graph(d, "SetLights", """(fn SetLights (Alarm)
  (for ml (@GetMainLights)
    (Rendering|SetActorHiddenInGame ml Alarm))
  (for al (@GetAlarmLights)
    (Rendering|SetActorHiddenInGame al (not Alarm))))""")
    L.write_graph(d, "Shake", f"""(fn Shake ()
  (Camera|PlayWorldCameraShake :Shake "{SHAKE_C}" :Epicenter (Transformation|GetActorLocation {player0}) :InnerRadius 0.0 :OuterRadius 50000.0))""")
    L.write_graph(d, "CanFire", "(fn CanFire (BeatId) (return (<= BeatId (@GetUnlockedBeat))))")
    L.write_graph(d, "GiveCard", f"""(fn GiveCard (Card)
  (bind pg (Utilities|Casting|CastToBP_BreakoutPlayer {player0})
    (:then (@BP_BreakoutPlayer.AddKeycard :self pg :Card Card))
    (:CastFailed)))""")
    L.write_graph(d, "Fade", """(fn Fade (FromAlpha ToAlpha Duration)
  (CameraFades|StartCameraFade :self (Game|GetPlayerCameraManager 0) :FromAlpha FromAlpha :ToAlpha ToAlpha :Duration Duration :bHoldWhenFinished true))""")
    # cutscene mode: no player input, black bars, the camera turns to LookTarget by itself
    L.write_graph(d, "Cinematic", f"""(fn Cinematic (On)
  (@SetbCinematic On)
  (if On
    (Input|DisableInput {player0} (Game|GetPlayerController 0))
    (else
      (Input|EnableInput {player0} (Game|GetPlayerController 0))))""" + hud_call("SetLetterbox", ":On On") + ")")
    L.write_graph(d, "CinematicLookTick", """(fn CinematicLookTick (DeltaSeconds)
  (bind cam (Game|GetPlayerCameraManager 0))
  (bind tl (Transformation|GetActorLocation (@GetLookTarget)))
  (bind want (Math|Rotator|FindLookatRotation (Camera|GetCameraLocation cam) (Math|Vector|MakeVector (.x tl) (.y tl) (+ (.z tl) 50.0))))
  (Pawn|SetControlRotation (Game|GetPlayerController 0) (Math|Interpolation|RInterpTo (Camera|GetCameraRotation cam) want DeltaSeconds 2.5)))""")
    L.write_graph(d, "PlacePlayer", f"""(fn PlacePlayer ()
  (Transformation|SetActorLocation :self (@GetGirl) :NewLocation (Transformation|GetActorLocation (@GetGirlSpot)) :bTeleport true)
  (@BP_StoryActor.FaceActor :self (@GetGirl) :Target (@GetGirlDoor))
  (Pawn|SetControlRotation (Game|GetPlayerController 0) (Transformation|GetActorRotation (@GetPlayerSpot)))
  (bind pp (Utilities|Casting|CastToBP_BreakoutPlayer {player0})
    (:then (@BP_BreakoutPlayer.RespawnAt :self pp :Location (Transformation|GetActorLocation (@GetPlayerSpot))))
    (:CastFailed)))""")
    L.write_graph(d, "FallGuard", """(fn FallGuard (Index)
  (@BP_StoryActor.Fall :self (Utilities|Array|Get(acopy) (@GetGuards) Index))
  (Rendering|SetActorHiddenInGame (Utilities|Array|Get(acopy) (@GetBloodPools) Index) false))""")
    # The escort guard walks ahead and waits whenever you fall behind.
    L.write_graph(d, "EscortTick", f"""(fn EscortTick ()
  (bind es (@GetEscortStage))
  (if (or (== es 1) (== es 3))
    (bind dd (Math|Vector|Distance(Vector) (Transformation|GetActorLocation (@GetEscort)) (Transformation|GetActorLocation {player0})))
    (@BP_StoryActor.SetbPaused :self (@GetEscort) :bPaused (> dd 420.0))
    (if (> dd 420.0)
      (@BP_StoryActor.FaceActor :self (@GetEscort) :Target {player0})))
  (if (and (== (@GetEscortStage) 1) (not (@BP_StoryActor.GetbMoving :self (@GetEscort))))
    (@SetEscortStage 2)
    (@EscortAtSecurityDoor))
  (if (and (== (@GetEscortStage) 2) (@BP_Door.GetbOpen :self (@GetSecurityDoor)))
    (@SetEscortStage 3)
    (@EscortGoObservation))
  (if (and (== (@GetEscortStage) 3) (not (@BP_StoryActor.GetbMoving :self (@GetEscort))))
    (@SetEscortStage 4)
    (@EscortAtObservation)))""")
    L.write_graph(d, "TriggerBeat", """(fn TriggerBeat (BeatId)
  (switch int (- BeatId 1)
    (:0 (@Beat1))
    (:1 (@Beat2))
    (:2 (@Beat3))
    (:3 (@Beat4))
    (:4 (@Beat5))
    (:5 (@Beat6))
    (:Default)))""")
    L.write_graph(d, "PhoneChoice", """(fn PhoneChoice (Answer)
  (if (@GetbPhoneAwaiting)
    (@SetbPhoneAwaiting false)
    (@BP_Phone.StopRinging :self (@GetPhone))
    (if Answer
      (@AnswerCall)
      (else (@IgnoreCall)))))""")
    L.write_graph(d, "OnMonsterGaveUp", f"""(fn OnMonsterGaveUp ()
  (@SayLine "...It stops. Slowly it turns back toward its chamber." "{W}" 4.0)
  (@Objective "Find the way out - the exit hall is at the far east end"))""")
    L.write_graph(d, "OnPlayerCaught", f"""(fn OnPlayerCaught ()
  (bind cp (Transformation|GetActorLocation (@GetCheckpoint)))
  (@BP_SCP682.ReturnHome :self (@GetMonster))
  (@BP_StoryTrigger.Rearm :self (@GetChaseTrigger))
  (@SayLine "It caught you... You come to, back in the corridor. Run - or hide in a locker!" "{ALARM}" 5.0)
  (bind pc2 (Utilities|Casting|CastToBP_BreakoutPlayer {player0})
    (:then (@BP_BreakoutPlayer.RespawnAt :self pc2 :Location cp))
    (:CastFailed)))""")

    L.write_graph(d, "EventGraph", f"""(event EventBeginPlay
  (@SetLights false)
  (@SetUnlockedBeat 0)
  (@SetEscortStage 0)
  (@BP_StoryActor.Vanish :self (@GetGrifinik))
  (for g0 (@GetGuards)
    (@BP_StoryActor.Vanish :self g0))
  (for bp0 (@GetBloodPools)
    (Rendering|SetActorHiddenInGame bp0 true))
  (Rendering|SetActorHiddenInGame (@GetGuardCard) true)
  (Collision|SetActorEnableCollision (@GetGuardCard) false)
  (@BP_Door.SetLockState :self (@GetExitDoor) :Locked true :Message "Emergency lock. It won't open... yet.")
  (Utilities|FlowControl|Delay 0.5)
  (@BigText "THE SECRET OF GRIFINIK" 4.0)
  (Utilities|FlowControl|Delay 4.5)
  (@BigText "Mission 1 - The Breakout" 3.0)
  (Utilities|FlowControl|Delay 3.5)
  (@SayLine "Night shift. Containment Wing B. Everything is quiet... for now." "{W}" 5.0)
  (Utilities|FlowControl|Delay 5.0)
  (@BP_StoryActor.FaceActor :self (@GetEscort) :Target {player0})
  (@SayLine "Guard: Evening, doc. Here - your Level 2 card. You left it on the desk again." "{GUARD}" 5.0)
  (@GiveCard "Level2")
  (Utilities|FlowControl|Delay 5.0)
  (@SayLine "Guard: The Overseer wants Subject G checked tonight. Follow me, and stay close." "{GUARD}" 5.0)
  (@Objective "Follow the guard")
  (@SetEscortStage 1)
  (@BP_StoryActor.StartRoute :self (@GetEscort) :Route 0 :Speed {ESCORT_SPEED} :HideAtEnd false))
(event EventTick (DeltaSeconds)
  (@EscortTick)
  (if (@GetbCinematic)
    (@CinematicLookTick DeltaSeconds)))
(event Custom|EscortAtSecurityDoor
  (@BP_StoryActor.FaceActor :self (@GetEscort) :Target {player0})
  (@BP_Door.SetLockState :self (@GetSecurityDoor) :Locked false :Message "")
  (@SayLine "Guard: Security door. Your card opens it - go ahead." "{GUARD}" 4.5)
  (@Objective "Open the security door with your Level 2 keycard [E]"))
(event Custom|EscortGoObservation
  (@BP_Door.SetLockState :self (@GetObsDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetObsDoor))
  (@BP_StoryActor.StartRoute :self (@GetEscort) :Route 1 :Speed {ESCORT_SPEED} :HideAtEnd false)
  (@SayLine "Guard: Observation B is just down here. Stay close." "{GUARD}" 4.0)
  (@Objective "Follow the guard"))
(event Custom|EscortAtObservation
  (@BP_StoryActor.FaceActor :self (@GetEscort) :Target {player0})
  (@SayLine "Guard: There she is. Subject G. Go to the glass and take a look." "{GUARD}" 4.5)
  (@Objective "Look at Subject G through the observation glass")
  (@SetUnlockedBeat 1))
(event Custom|Beat1
  (@BP_StoryActor.FaceActor :self (@GetGirl) :Target {player0})
  (@SayLine "Behind the glass sits a girl. She is already looking at you." "{W}" 4.0)
  (Utilities|FlowControl|Delay 4.5)
  (@SayLine "Girl (in your head): ...you can hear me... can't you?" "{WHISPER}" 4.0)
  (Utilities|FlowControl|Delay 4.5)
  (@SayLine "Guard: Something wrong, doc? You look pale." "{GUARD}" 3.5)
  (Utilities|FlowControl|Delay 4.0)
  (@SayLine "Guard: Go on in and check on her. I lock the door behind you - protocol." "{GUARD}" 5.0)
  (@BP_Door.SetLockState :self (@GetGirlDoor) :Locked false :Message "")
  (@BP_StoryActor.StartRoute :self (@GetEscort) :Route 2 :Speed 200.0 :HideAtEnd false)
  (@SetUnlockedBeat 2)
  (@Objective "Go into Subject G's room (the next door down the corridor)"))
(event Custom|Beat2
  (@BP_Door.CloseDoor :self (@GetGirlDoor))
  (@BP_Door.SetLockState :self (@GetGirlDoor) :Locked true :Message "Locked from the outside.")
  (@SayLine "*click*  Guard (outside): Protocol, doc. Knock when you're done." "{GUARD}" 4.0)
  (@Objective "Check on Subject G")
  (Utilities|FlowControl|Delay 4.5)
  (@SetLights true)
  (@Shake)
  (@SayLine "*BOOM*  ALARM: CONTAINMENT BREACH. LOCKDOWN INITIATED." "{ALARM}" 4.0)
  (@Objective "Stay with her")
  (Utilities|FlowControl|Delay 4.5)
  (@SayLine "Guard (outside): Breach in Wing C! Stay in there, doc - don't open for ANYONE!" "{GUARD}" 4.5)
  (@BP_StoryActor.Vanish :self (@GetEscort))
  (@BP_Door.SetLockState :self (@GetGirlDoor) :Locked true :Message "LOCKDOWN. The door won't move.")
  (Utilities|FlowControl|Delay 5.0)
  {talk(GIRL_ROOM_TALK)}
  (@GuardsArrive))
(event Custom|GuardsArrive
  (@SetLookTarget (@GetGirlDoor))
  (@Cinematic true)
  (@Fade 0.0 1.0 0.8)
  (Utilities|FlowControl|Delay 1.0)
  (@PlacePlayer)
  (@Fade 1.0 0.0 1.2)
  (Utilities|FlowControl|Delay 1.0)
  (@BP_Door.SetLockState :self (@GetGirlDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetGirlDoor))
  (for g1 (@GetGuards)
    (@BP_StoryActor.StartRoute :self g1 :Route 0 :Speed 260.0 :HideAtEnd false))
  (Utilities|FlowControl|Delay 0.5)
  (@SetLookTarget (Utilities|Array|Get(acopy) (@GetGuards) 1))
  {talk(GUARDS_TALK)}
  (@SetLookTarget (@GetGrifinik))
  (@SayLine "Behind the guards, the air starts to ripple..." "{GRIF}" 3.0)
  (@BP_StoryActor.Appear :self (@GetGrifinik))
  (Utilities|FlowControl|Delay 0.15)
  (@BP_StoryActor.Vanish :self (@GetGrifinik))
  (Utilities|FlowControl|Delay 0.25)
  (@BP_StoryActor.Appear :self (@GetGrifinik))
  (Utilities|FlowControl|Delay 0.1)
  (@BP_StoryActor.Vanish :self (@GetGrifinik))
  (Utilities|FlowControl|Delay 0.35)
  (@BP_StoryActor.Appear :self (@GetGrifinik))
  (@BP_StoryActor.FaceActor :self (@GetGrifinik) :Target {player0})
  (@SayLine "...and a tall, dark figure steps out of nothing. GRIFINIK." "{GRIF}" 4.0)
  (Utilities|FlowControl|Delay 4.0)
  (for g5 (@GetGuards)
    (@BP_StoryActor.FaceActor :self g5 :Target (@GetGrifinik)))
  (@SayLine "Guard: What the- FIRE! FIRE!" "{GUARD}" 2.5)
  (Utilities|FlowControl|Delay 2.5)
  (@SayLine "Grifinik: Nobody touches her." "{GRIF}" 3.5)
  (Utilities|FlowControl|Delay 1.0)
  (@Shake)
  (@FallGuard 0)
  (Utilities|FlowControl|Delay 0.4)
  (@FallGuard 1)
  (Utilities|FlowControl|Delay 0.4)
  (@FallGuard 2)
  (Utilities|FlowControl|Delay 0.4)
  (@FallGuard 3)
  (Utilities|FlowControl|Delay 2.5)
  (@SetLookTarget (Utilities|Array|Get(acopy) (@GetGuards) 2))
  (@SayLine "It is over in a heartbeat. Four guards lie still in pools of blood." "{W}" 4.5)
  (Utilities|FlowControl|Delay 5.0)
  (@SetLookTarget (@GetGrifinik))
  (@SayLine "Grifinik: You stood between them and her. I will remember that." "{GRIF}" 5.0)
  (Utilities|FlowControl|Delay 5.5)
  (@SetLookTarget (@GetGirl))
  (@SayLine "Girl: He is my friend. Come with us... please." "{GIRL}" 4.5)
  (Utilities|FlowControl|Delay 4.5)
  (@Cinematic false)
  (@StartEscape))
(event Custom|StartEscape
  (@BP_Door.SetLockState :self (@GetGirlDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetGirlDoor))
  (@BP_Door.SetLockState :self (@GetWingDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetWingDoor))
  (@BP_StoryActor.StartRoute :self (@GetGrifinik) :Route 0 :Speed 230.0 :HideAtEnd true)
  (@BP_StoryActor.StartRoute :self (@GetGirl) :Route 0 :Speed 230.0 :HideAtEnd true)
  (Rendering|SetActorHiddenInGame (@GetGuardCard) false)
  (Collision|SetActorEnableCollision (@GetGuardCard) true)
  (@SetUnlockedBeat 3)
  (@SayLine "Girl: Take the guard's keycard - you will need it." "{GIRL}" 5.0)
  (@Objective "Take the guard's Level 3 keycard and follow them"))
(event Custom|Beat3
  (@SetUnlockedBeat 4)
  (@SayLine "Behind you... a wet sound. The dead guards are getting up." "{ALARM}" 4.5)
  (for g3 (@GetGuards)
    (@BP_StoryActor.StandUp :self g3)
    (@BP_StoryActor.FaceActor :self g3 :Target {player0}))
  (Utilities|FlowControl|Delay 5.0)
  (@SayLine "Their eyes are empty. They turn away from you... toward Grifinik." "{W}" 4.5)
  (Utilities|FlowControl|Delay 3.0)
  (for g4 (@GetGuards)
    (@BP_StoryActor.StartRoute :self g4 :Route 1 :Speed 200.0 :HideAtEnd true))
  (Utilities|FlowControl|Delay 2.0)
  (@SayLine "Girl (in your head): Don't be afraid. They belong to him now." "{WHISPER}" 4.5)
  (@Objective "Follow Grifinik and the girl east"))
(event Custom|Beat4
  (@SetUnlockedBeat 5)
  (@Shake)
  (Rendering|SetActorHiddenInGame (@GetChamberGlass) true)
  (Collision|SetActorEnableCollision (@GetChamberGlass) false)
  (if (@GetbMonsterOut)
    (@SayLine "It's coming again!" "{ALARM}" 1.5)
    (else
      (@SetbMonsterOut true)
      (@SayLine "*CRASH*  Something HUGE smashes through the containment glass!" "{ALARM}" 1.5)
      (@Objective "Escape SCP-682: outrun it or hide in a locker")))
  (Utilities|FlowControl|Delay 1.2)
  (@BP_SCP682.StartChase :self (@GetMonster) :Duration 15.0)
  (@SayLine "RUN! Sprint with SHIFT - or hide inside a locker (room on the left)!" "{ALARM}" 4.0))
(event Custom|Beat5
  (@SetUnlockedBeat 6)
  (@BP_Phone.StartRinging :self (@GetPhone))
  (@SetbPhoneAwaiting true)
  (@SayLine "*RIIING*  A phone on the desk is ringing." "{PHONE}" 4.0)
  (@Objective "[E] Answer the phone   or   [Q] Ignore it"))
(event Custom|AnswerCall
  (@SayLine "Voice: You saw what he did tonight. You saw HER." "{PHONE}" 4.5)
  (Utilities|FlowControl|Delay 4.5)
  (@SayLine "Voice: Walk out that door. And forget the name Grifinik... if you can." "{PHONE}" 5.0)
  (Utilities|FlowControl|Delay 5.0)
  (@SayLine "*click*" "{W}" 2.0)
  (@AfterCall))
(event Custom|IgnoreCall
  (@SayLine "You let it ring. It stops. The silence is worse." "{W}" 4.0)
  (Utilities|FlowControl|Delay 4.0)
  (@AfterCall))
(event Custom|AfterCall
  (@BP_Door.SetLockState :self (@GetExitDoor) :Locked false :Message "")
  (@SayLine "Somewhere a lock clicks open." "{W}" 3.0)
  (@Objective "Use the Level 3 keycard on the exit door"))
(event Custom|Beat6
  (@BigText "END OF MISSION 1 - THE BREAKOUT" 8.0)
  (@SayLine "To be continued..." "{W}" 8.0)
  (@Objective ""))""")
    L.compile_bp(d)

    for b in bp.values():
        L.compile_bp(b)
    L.save_dir(L.ROOT)
    log("graphs phase done")


def main():
    try:
        with L.tool_raising_exceptions():   # make toolset errors raise instead of only logging
            if PHASE in ("all", "assets"):
                assets_phase()
            if PHASE in ("all", "graphs"):
                graphs_phase()
    except Exception:
        import traceback
        err("FATAL: " + traceback.format_exc())
    L.report(REPORT)


main()
