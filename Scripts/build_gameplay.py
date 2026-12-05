"""Builds all gameplay assets for Mission 1 "The Breakout" under /Game/Breakout.

Run it with Scripts/run_build.ps1 (it starts the editor headless and runs this file), after build_fx.
It REBUILDS /Game/Breakout/Blueprints, /Input and /Materials from scratch every time,
so make hand edits to copies (or stop using this script) once you start polishing.
(/Game/Breakout/FX and /Audio are made by build_fx.py and are not touched here.)

What it makes:
  Input      IA_Interact (E), IA_Crouch (Left Ctrl / C), IA_Ignore (Q), IMC_Breakout
  Materials  graybox colours, M_Glass, MI_Soldier (the grey-and-red uniform of the unknown soldiers)
  Blueprints BP_BreakoutHUD          subtitles, objective, prompt, crosshair, cutscene bars (HUD canvas)
             BP_BreakoutPlayer       first-person player (child of the template's Horror character:
                                     walk, look, jump, sprint+stamina) + crouch, interact (E), keycards,
                                     "frozen" (body locked, free look) and "lying on the floor"
             BP_Interactable         base class for things you can use with E
             BP_TalkPoint            invisible box: talk to the girl / look at things in her room
             BP_Keycard, BP_Door
             BP_StoryTrigger         invisible box that fires a story beat once
             BP_HidingSpot           locker; 682 gives up if you are inside
             BP_StoryActor           placeholder character (girl, Grifinik, guards, soldiers) that walks routes,
                                     leads the player, wanders around, has the army aura, sinks into a shadow
             BP_SCP682               the big placeholder monster that chases you
             BP_StoryDirector        runs the whole mission script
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
GRIF = color(0.8, 0.5, 1.0)        # used for narration about Grifinik: he never speaks
GUARD = color(0.5, 0.65, 1.0)      # Foundation guards
SOLDIER = color(1.0, 0.55, 0.45)   # the unknown soldiers in grey and red
PHONE = color(1.0, 0.85, 0.4)
GOOD = color(0.6, 1.0, 0.6)
YOU = color(0.95, 0.9, 0.75)

DIRECTOR_C = L.bp_class_path("BP_StoryDirector")
DIRECTOR_EVENTS = ("Intro", "DebugSkip", "Beat1", "Shove", "Chase", "Ride",
                   "EscortAtSecurityDoor", "EscortGoObservation", "EscortAtObservation",
                   "TalkGirl", "LookDrawings", "LookBed", "LookWindow",
                   "GuardsArrive", "Revival", "GetUp", "PhoneRing", "AnswerCall", "IgnoreCall", "AfterCall",
                   "RideTalkAnswer", "RideTalkIgnore", "RideArrive", "EndingAnswer", "EndingIgnore", "MissionEnd")
SHAKE_C = L.bp_class_path("BP_ExplosionShake")
AURA = f"{L.FX_DIR}/NS_ArmyAura.NS_ArmyAura"


def snd(name):
    return f"{L.AUDIO_DIR}/{name}.{name}"


# Player movement (cm/s). The template's horror character: walk 250, sprint 600, tired 150.
WALK_SPEED = 170.0
TIRED_WALK_SPEED = 120.0     # while the stamina bar refills
CROUCH_SPEED = 110.0
CROUCH_CAMERA_DROP = 55.0    # how far the camera goes down when crouching
LIE_CAMERA_DROP = 125.0      # how far the camera goes down when you lie on the floor
ESCORT_SPEED = 150.0         # the guard who walks you to Observation B (a bit slower than you)
LEAD_SPEED = 110.0           # Grifinik and the girl walking ahead of you through the facility

# The girl's room: the soldiers come after at least ROOM_MIN seconds once you have done ROOM_TALKS
# things (talked to her / looked at something), and after ROOM_MAX seconds at the latest.
ROOM_MIN = 60.0
ROOM_MAX = 115.0
ROOM_TALKS = 4
WALK_TALK_RANGE = 800.0      # the girl only talks while you walk this close behind her (cm)

# ---------------------------------------------------------------------------
# Story text you can edit. Each line: (text, colour, seconds on screen).
# "SHAKE" instead of text = camera shake. Rebuild with run_build.ps1 afterwards.
# Grifinik never speaks: lines about him are narration.
# ---------------------------------------------------------------------------

# [E] on the girl while you are locked in with her. One exchange per press; the last one repeats.
GIRL_TALKS = [
    [("You: Are you okay? What's happening out there?", YOU, 3.5),
     ("The girl tilts her head, listening to the shots.", W, 3.5),
     ("Girl: They came early. That wasn't supposed to happen tonight.", GIRL, 4.5)],
    [("You: Those men in grey... who are they?", YOU, 3.0),
     ("Girl: The grey ones want me. They always want me.", GIRL, 4.0),
     ("Girl: Don't worry. They won't get me.", GIRL, 3.5)],
    [("You: You spoke to me before. In my head. How?", YOU, 3.5),
     ("Girl: You always say goodnight to me. Nobody else does.", GIRL, 4.5)],
    [("You: Who are you waiting for?", YOU, 3.0),
     ("She smiles, just a little, and looks at the shadows in the corner.", W, 4.0),
     ("Girl: You'll see. Don't be scared when you do.", GIRL, 4.0)],
    [("She takes your sleeve and doesn't let go. She doesn't say anything.", W, 4.0)],
]
LOOK_DRAWINGS = [("Crayon drawings cover the wall. The same tall black figure in every one.", W, 4.5),
                 ("Tiny orange dots float around him. Dozens of them.", W, 3.5),
                 ("Girl: He doesn't like it when I draw his face.", GIRL, 3.5)]
LOOK_BED = [("A narrow bed. The blanket is folded perfectly, as if nobody ever sleeps in it.", W, 4.5),
            ("Girl: I don't sleep. I wait.", GIRL, 3.0)]
LOOK_WINDOW = [("Through the glass: Observation B, empty. Your coffee is still on the desk.", W, 4.5),
               ("Girl: You looked tired today. You always look tired.", GIRL, 3.5)]

# The soldiers burst in (cutscene, you stand between them and the girl).
SOLDIERS_IN = [
    ("Soldier: NOBODY MOVE! Hands where we can see them!", SOLDIER, 4.0),
    ("Grey uniforms, red stripes. You have never seen these men before.", W, 4.5),
]
SOLDIERS_TALK = [
    ("Soldier: Step away from the girl, doctor. She's coming with us.", SOLDIER, 4.5),
    ("You: Who ARE you? You can't just-", YOU, 3.0),
    ("Soldier: We can. Move, or we move you.", SOLDIER, 3.5),
    ("You step in front of her. She holds on to your sleeve.", W, 4.0),
    ("Girl (in your head): Don't be afraid. He is already here.", WHISPER, 4.5),
    ("Soldier: Last warning! Three... two...", SOLDIER, 3.0),
]

# Walking behind Grifinik and the girl. They talk like old friends: the girl talks, Grifinik answers
# with silence or a gesture. A line only plays while you walk close behind them.
#   (kind, speaker, text, seconds)   kind: "say", "pause" (silence), "halt" (they stop and wait), "stop"
#   speaker: "girl", "grif", "whisper", "you", "narr"
WALK_TALK = [
    ("pause", "", "", 3.0),
    ("say", "narr", "In the corridor lies the guard who walked you here. He doesn't move.", 4.5),
    ("say", "girl", "Girl: He was nice to you. I'm sorry.", 3.5),
    ("pause", "", "", 14.0),
    ("say", "girl", "Girl: He doesn't talk much. He never did.", 4.0),
    ("say", "grif", "Grifinik keeps walking. His shadow is darker than it should be.", 4.5),
    ("pause", "", "", 18.0),
    ("say", "girl", "Girl: Do you remember the snow? You promised me snow.", 4.5),
    ("say", "grif", "Grifinik slows down, just for a moment. Then he nods.", 4.0),
    ("say", "girl", "Girl: You never promise anything. That's how I know you mean it.", 4.5),
    ("pause", "", "", 18.0),
    ("say", "narr", "Another Foundation guard on the floor. The girl doesn't look at him.", 4.5),
    ("say", "girl", "Girl: That wasn't him. The grey ones did this.", 4.0),
    ("pause", "", "", 14.0),
    ("halt", "", "", 8.0),
    ("say", "grif", "Grifinik raises a hand. Everyone stops.", 3.5),
    ("say", "narr", "Far away, something huge breathes behind a wall.", 4.0),
    ("say", "girl", "Girl (whispering): It's awake. It's always awake.", 4.0),
    ("say", "grif", "Grifinik lowers his hand and walks on.", 3.5),
    ("pause", "", "", 18.0),
    ("say", "girl", "Girl: When we're out, can we go and see the sea?", 3.5),
    ("say", "grif", "Grifinik doesn't answer. But he doesn't say no, either.", 4.0),
    ("say", "girl", "Girl (smiling): That means yes.", 3.0),
    ("pause", "", "", 18.0),
    ("say", "whisper", "Girl (in your head): You can come too, if you want. He won't mind.", 5.0),
    ("say", "grif", "Grifinik glances back at you over his shoulder. Then forward again.", 4.5),
    ("pause", "", "", 18.0),
    ("say", "girl", "Girl: Are you tired? I'm tired. We walked so far tonight.", 4.0),
    ("say", "grif", "Grifinik rests a hand on her head as they walk. She leans into it.", 4.5),
    ("pause", "", "", 18.0),
    ("say", "girl", "Girl: Almost there. Stay close to us now.", 3.5),
    ("stop", "", "", 0.0),
]
WALK_KIND = {"say": 0, "pause": 1, "halt": 2, "stop": 3}
WALK_SPEAKER = {"": 0, "narr": 0, "girl": 1, "grif": 2, "whisper": 3, "you": 4}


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


def say(text, col, secs):
    assert '"' not in text and "@" not in text, text
    return f'(@SayLine "{text}" "{col}" {secs})'


def wait(secs):
    return f"(Utilities|FlowControl|Delay {secs})"


def sfx(name, volume=1.0):
    return f'(Audio|PlaySound2D :Sound "{snd(name)}" :VolumeMultiplier {volume})'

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

def make_mi(name, parent_path, vectors, scalars=None):
    at = L.asset_tools()
    mi = at.create_asset(name, L.MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", unreal.load_asset(parent_path))
    mel = unreal.MaterialEditingLibrary
    for p, (r, g, b) in vectors.items():
        mel.set_material_instance_vector_parameter_value(mi, p, unreal.LinearColor(r, g, b, 1.0))
    for p, v in (scalars or {}).items():
        mel.set_material_instance_scalar_parameter_value(mi, p, v)
    mel.update_material_instance(mi)
    return mi


def build_materials():
    L.ensure_dir(L.MAT_DIR)
    grid = "/Game/LevelPrototyping/Materials/M_PrototypeGrid"
    flat = "/Game/LevelPrototyping/Materials/M_FlatCol"
    make_mi("MI_Wall", grid, {"SurfaceColor": (0.30, 0.31, 0.33), "TopSurfaceColor": (0.30, 0.31, 0.33)})
    make_mi("MI_Floor", grid, {"SurfaceColor": (0.10, 0.10, 0.11), "TopSurfaceColor": (0.12, 0.12, 0.13)})
    make_mi("MI_Ceiling", flat, {"Base Color": (0.06, 0.06, 0.07)})
    # The unknown soldiers: charcoal uniform with a crimson grid pattern (Foundation guards are plain navy blue)
    dark, red = (0.035, 0.035, 0.04), (0.55, 0.02, 0.015)
    make_mi("MI_Soldier", grid, {"SurfaceColor": dark, "TopSurfaceColor": dark, "GridColor": red, "TopGridColor": red,
                                 "SubGridColor": (0.18, 0.01, 0.01), "TopSubGridGridColor": (0.18, 0.01, 0.01)},
            {"Grid Size": 30.0})
    colours = {
        "MI_Girl": (0.85, 0.85, 0.9), "MI_Grifinik": (0.03, 0.0, 0.05), "MI_Guard": (0.04, 0.07, 0.2),
        "MI_Monster": (0.12, 0.17, 0.05), "MI_Keycard": (1.0, 0.75, 0.05), "MI_Door": (0.22, 0.27, 0.32),
        "MI_SecurityDoor": (0.65, 0.3, 0.03), "MI_ExitDoor": (0.03, 0.4, 0.1), "MI_Locker": (0.18, 0.21, 0.19),
        "MI_Desk": (0.28, 0.16, 0.07), "MI_Phone": (0.02, 0.02, 0.02), "MI_Hazard": (0.75, 0.55, 0.0),
        "MI_Skin": (0.75, 0.6, 0.5), "MI_Blood": (0.12, 0.0, 0.0), "MI_Helmet": (0.03, 0.03, 0.035),
        "MI_Shadow": (0.0, 0.0, 0.0), "MI_Paper": (0.85, 0.83, 0.75), "MI_Crayon": (0.02, 0.02, 0.02),
        "MI_CrayonOrange": (1.0, 0.45, 0.05), "MI_Lift": (0.35, 0.36, 0.38),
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
    if not L.EAL.does_asset_exist(f"{L.FX_DIR}/NS_ArmyAura"):
        err("NS_ArmyAura is missing: run build_fx first")

    Actor = unreal.Actor.static_class()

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
    L.add_var(pl, "bFrozen", "bool")          # body locked (cutscenes, lying on the floor); looking around still works
    L.add_var(pl, "LieOffset", "float")
    L.add_var(pl, "LieTarget", "float")
    L.add_var(pl, "LieSpeed", "float")
    L.add_fn(pl, "FindCamRig")
    L.add_fn(pl, "CrouchCameraTick", [("DeltaSeconds", "float")])
    L.add_fn(pl, "AddKeycard", [("Card", "name")])
    L.add_fn(pl, "HasKeycard", [("Card", "name")], [("Has", "bool")])
    L.add_fn(pl, "SayLine", [("Text", "string"), ("Color", "LinearColor"), ("Duration", "float")])
    L.add_fn(pl, "SetHUDPrompt", [("Text", "string")])
    L.add_fn(pl, "UpdateFocus")
    L.add_fn(pl, "DoInteract")
    L.add_fn(pl, "InteractFocus")
    L.add_fn(pl, "StartCrouch")
    L.add_fn(pl, "StopCrouch")
    L.add_fn(pl, "DoIgnore")
    L.add_fn(pl, "RespawnAt", [("Location", "Vector")])
    L.add_fn(pl, "Freeze", [("On", "bool")])
    L.add_fn(pl, "LieDown", [("On", "bool")])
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
    L.set_defaults(pl, {"CrouchDrop": CROUCH_CAMERA_DROP, "LieSpeed": 5.0})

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

    # ---- Talk point: invisible box you can look at and use (it only blocks the "look at" trace)
    tp = L.create_bp("BP_TalkPoint", inter_c)
    L.add_var(tp, "Topic", "int", editable=True)   # 0 girl, 1 drawings, 2 bed, 3 window
    L.add_fn(tp, "Interact")  # override
    tb = L.add_comp(tp, unreal.BoxComponent, "Box")
    L.set_props(tb, box_extent=vec(50, 50, 50))
    tb.set_collision_profile_name("UI")
    L.set_defaults(tp, {"Prompt": "[E] Look"})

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
    L.add_var(sa, "Waypoints", "Vector", array=True)
    for n, t, ed in (("WpIndex", "int", False), ("MoveSpeed", "float", True), ("bMoving", "bool", False),
                     ("bPaused", "bool", False),
                     ("bHideAtEnd", "bool", False), ("bSweepRoute", "bool", True), ("DisplayName", "string", True),
                     ("HomeLocation", "Vector", False),
                     # leading the player: stop and wait when the player is further away than LeadDistance
                     ("bLeadPlayer", "bool", False), ("LeadDistance", "float", True), ("HoldUntil", "float", False),
                     # wandering around a spot (soldiers in cutscenes are never frozen in place)
                     ("bWander", "bool", False), ("WanderCenter", "Vector", False), ("WanderRadius", "float", False),
                     ("WanderSpeed", "float", True), ("NextWander", "float", False), ("FaceTarget", Actor, False),
                     ("bHasFaceTarget", "bool", False), ("bAuraOn", "bool", False),
                     # sinking into Grifinik's shadow
                     ("bSinking", "bool", False), ("SinkFrom", "Vector", False), ("SinkTo", "Vector", False),
                     ("SinkScale", "Vector", False), ("SinkT", "float", False), ("SinkDuration", "float", False)):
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
    L.add_fn(sa, "EffectsTick", [("DeltaSeconds", "float")])
    L.add_fn(sa, "CustomTick", [("DeltaSeconds", "float")], [("Done", "bool")])  # output -> overridable function
    L.add_fn(sa, "Wander", [("Center", "Vector"), ("Radius", "float"), ("Face", Actor)])
    L.add_fn(sa, "StopWander")
    L.add_fn(sa, "SetAura", [("On", "bool")])
    L.add_fn(sa, "SetAuraColor", [("Color", "LinearColor")])
    L.add_fn(sa, "SetGlow", [("Level", "float")])
    L.add_fn(sa, "Sink", [("Target", "Vector"), ("Duration", "float")])
    head = L.add_comp(sa, unreal.StaticMeshComponent, "Head")
    L.set_props(head, static_mesh=unreal.load_asset(L.SPHERE), relative_location=vec(0, 0, 62),
                absolute_scale=True, relative_scale3d=vec(0.42, 0.42, 0.42))
    head.set_material(0, unreal.load_asset(mat("MI_Skin")))
    head.set_collision_profile_name("NoCollision")   # scripted characters never block the player
    # Grifinik's army: a particle aura (Niagara, colour parameter "AuraColor") and a glow light
    aura = L.add_comp(sa, unreal.NiagaraComponent, "Aura")
    L.set_props(aura, asset=unreal.load_asset(AURA), auto_activate=False, absolute_scale=True)
    al = L.add_comp(sa, unreal.PointLightComponent, "AuraLight")
    L.set_props(al, intensity=0.0, attenuation_radius=450.0, light_color=unreal.Color(255, 140, 30, 255),
                cast_shadows=False, visible=False)
    L.compile_bp(sa)
    try:
        cdo = BT.get_default_object(sa)
        smc = cdo.get_editor_property("static_mesh_component")
        L.set_props(smc, mobility=unreal.ComponentMobility.MOVABLE, static_mesh=unreal.load_asset(L.CYLINDER))
    except Exception as e:
        err(f"story actor root: {e}")
    L.set_defaults(sa, {"MoveSpeed": 220.0, "DisplayName": "Someone", "LeadDistance": 650.0, "WanderSpeed": 70.0})
    sa_c = sa.generated_class()

    # ---- SCP-682 placeholder
    mon = L.create_bp("BP_SCP682", sa_c)
    for n, t, ed in (("bChasing", "bool", False), ("ChaseSpeed", "float", True), ("ChaseEnd", "float", False),
                     ("bExiting", "bool", False)):   # first leaves its chamber through RouteB[0], then chases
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
                 ("WingDoor", door_c), ("GuardCard", key.generated_class()),
                 ("ChaseTrigger", trig.generated_class()), ("Checkpoint", Actor), ("ChamberGlass", Actor),
                 ("Escort", sa_c), ("SecurityDoor", door_c), ("ObsDoor", door_c), ("PlayerSpot", Actor), ("GirlSpot", Actor),
                 ("ShoveSpot", Actor), ("ShadowDisc", Actor), ("FallenEscort", Actor), ("FallenEscortBlood", Actor),
                 ("GirlTalkPoint", Actor),
                 ("LiftDoor", door_c), ("LiftTopDoor", door_c), ("LiftBottom", Actor), ("LiftTop", Actor),
                 ("DebugStart", "int")):
        L.add_var(d, n, t, editable=True)
    for n in ("Soldiers", "LiftSoldiers", "EndSoldiers"):
        L.add_var(d, n, sa_c, array=True, editable=True)
    L.add_var(d, "BloodPools", Actor, array=True, editable=True)
    L.add_var(d, "MainLights", Actor, array=True, editable=True)
    L.add_var(d, "AlarmLights", Actor, array=True, editable=True)
    for n, t in (("bPhoneAwaiting", "bool"), ("bMonsterOut", "bool"), ("bCinematic", "bool"), ("bAnswered", "bool"),
                 ("bLeadersGone", "bool"), ("UnlockedBeat", "int"), ("EscortStage", "int"),
                 ("bShoving", "bool"), ("ShoveFrom", "Vector"), ("ShoveTo", "Vector"), ("ShoveT", "float"),
                 ("bInRoom", "bool"), ("bRoomBusy", "bool"), ("bHinted", "bool"), ("RoomStart", "float"),
                 ("RoomTalks", "int"), ("GirlTalkIndex", "int"), ("NextShot", "float"), ("bWaitCard", "bool"),
                 ("bWalkTalk", "bool"), ("WalkIndex", "int"), ("NextWalkLine", "float"), ("WalkTalkRange", "float"),
                 ("AlarmAudio", unreal.AudioComponent.static_class()), ("RingAudio", unreal.AudioComponent.static_class())):
        L.add_var(d, n, t)
    for n, t in (("WalkKinds", "int"), ("WalkSpeakers", "int"), ("WalkTexts", "string"), ("WalkDurs", "float")):
        L.add_var(d, n, t, array=True)
    L.add_fn(d, "SayLine", [("Text", "string"), ("Color", "LinearColor"), ("Duration", "float")])
    L.add_fn(d, "Objective", [("Text", "string")])
    L.add_fn(d, "BigText", [("Text", "string"), ("Duration", "float")])
    L.add_fn(d, "SetLights", [("Alarm", "bool")])
    L.add_fn(d, "Shake")
    L.add_fn(d, "CanFire", [("BeatId", "int")], [("Ok", "bool")])
    L.add_fn(d, "GiveCard", [("Card", "name")])
    L.add_fn(d, "Cinematic", [("On", "bool")])
    L.add_fn(d, "PlayerFreeze", [("On", "bool")])
    L.add_fn(d, "PlayerLie", [("On", "bool")])
    L.add_fn(d, "Fade", [("FromAlpha", "float"), ("ToAlpha", "float"), ("Duration", "float")])
    L.add_fn(d, "PlacePlayer")
    L.add_fn(d, "FallGuard", [("Index", "int")])
    L.add_fn(d, "SinkSoldier", [("Index", "int"), ("Duration", "float")])
    L.add_fn(d, "SoldiersSpread")
    L.add_fn(d, "SoldiersFace", [("Target", Actor)])
    L.add_fn(d, "EscortTick")
    L.add_fn(d, "StartShove")
    L.add_fn(d, "ShoveTick", [("DeltaSeconds", "float")])
    L.add_fn(d, "StartRoom")
    L.add_fn(d, "RoomTick")
    L.add_fn(d, "RoomInteract", [("Topic", "int")])
    L.add_fn(d, "RoomTalkDone")
    L.add_fn(d, "CardTick")
    L.add_fn(d, "StartLeading")
    L.add_fn(d, "HoldLeaders", [("Duration", "float")])
    L.add_fn(d, "WalkTalkTick")
    L.add_fn(d, "StopAlarmSound")
    L.add_fn(d, "TeleportLift")
    L.add_fn(d, "TriggerBeat", [("BeatId", "int")])
    L.add_fn(d, "PhoneChoice", [("Answer", "bool")])
    L.add_fn(d, "OnMonsterGaveUp")
    L.add_fn(d, "OnPlayerCaught")
    for ev in DIRECTOR_EVENTS:
        L.add_event(d, ev)
    L.add_comp(d, unreal.BillboardComponent, "Icon")
    L.compile_bp(d)
    L.set_defaults(d, {
        "WalkTalkRange": WALK_TALK_RANGE,
        "WalkKinds": [WALK_KIND[k] for k, _s, _t, _d in WALK_TALK],
        "WalkSpeakers": [WALK_SPEAKER[s] for _k, s, _t, _d in WALK_TALK],
        "WalkTexts": [t for _k, _s, t, _d in WALK_TALK],
        "WalkDurs": [float(x) for _k, _s, _t, x in WALK_TALK],
    })
    try:
        got = len(BT.get_default_object(d).get_editor_property("WalkTexts"))
        if got != len(WALK_TALK):
            err(f"walking talk lines: {got} stored, expected {len(WALK_TALK)}")
        else:
            log(f"walking talk: {got} entries")
    except Exception as e:
        err(f"walking talk check: {e}")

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
PLAYER = "(Game|GetPlayerCharacter 0)"
NOW = "(Utilities|Time|GetGameTimeinSeconds)"


def lines_then(lines, tail):
    """Subtitle lines followed by tail statements (all in one block)."""
    return talk(lines) + "\n  " + tail


def graphs_phase():
    L.refresh_node_cache()
    bp = {n: L.load_bp(n) for n in ("BP_BreakoutHUD", "BP_Interactable", "BP_BreakoutPlayer", "BP_Keycard",
                                     "BP_TalkPoint", "BP_Door", "BP_StoryTrigger", "BP_HidingSpot", "BP_StoryActor",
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
  (if (@GetbFrozen)
    (@SetFocusActor)
    (@SetHUDPrompt "")
    (else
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
          (@SetHUDPrompt ""))))))""")
    L.write_graph(p, "InteractFocus", """(fn InteractFocus ()
  (bind ia2 (Utilities|Casting|CastToBP_Interactable (@GetFocusActor))
    (:then (@BP_Interactable.Interact :self ia2 :Player self))
    (:CastFailed)))""")
    # E answers your phone while it rings; otherwise it uses what you look at
    L.write_graph(p, "DoInteract", f"""(fn DoInteract ()
  (if (not (@GetbFrozen))
    (bind dir6 {DIRECTOR}
      (:then
        (if (@BP_StoryDirector.GetbPhoneAwaiting :self dir6)
          (@BP_StoryDirector.PhoneChoice :self dir6 :Answer true)
          (else (@InteractFocus))))
      (:CastFailed (@InteractFocus)))))""")
    L.write_graph(p, "StartCrouch", "(fn StartCrouch () (Character|Crouch))")
    L.write_graph(p, "StopCrouch", "(fn StopCrouch () (Character|UnCrouch))")
    # The template's camera sits on the arms mesh, which Unreal keeps at standing height while crouched,
    # so we lower that mesh (and with it the camera) ourselves, smoothly. The same offset lays you on the floor.
    L.write_graph(p, "FindCamRig", """(fn FindCamRig ()
  (bind camc (Utilities|Casting|CastToCameraComponent (Actor|GetComponentbyClass self "/Script/Engine.CameraComponent"))
    (:then (@SetCamRig (Transformation|GetAttachParent camc)))
    (:CastFailed)))""")
    L.write_graph(p, "CrouchCameraTick", """(fn CrouchCameraTick (DeltaSeconds)
  (@SetCrouchOffset (Math|Interpolation|FInterpTo (@GetCrouchOffset) (select (Variables|Character|GetIsCrouched) (- 0.0 (@GetCrouchDrop)) 0.0) DeltaSeconds 10.0))
  (@SetLieOffset (Math|Interpolation|FInterpTo (@GetLieOffset) (@GetLieTarget) DeltaSeconds (@GetLieSpeed)))
  (Transformation|SetRelativeLocation (@GetCamRig) (Math|Vector|MakeVector 0.0 0.0 (+ (@GetCrouchOffset) (@GetLieOffset)))))""")
    # Freeze = body locked (no walking, jumping or using things) but the mouse still looks around
    L.write_graph(p, "Freeze", """(fn Freeze (On)
  (@SetbFrozen On)
  (if On
    (Pawn|Components|CharacterMovement|DisableMovement (Variables|Character|GetCharacterMovement))
    (else
      (Pawn|Components|CharacterMovement|SetMovementMode (Variables|Character|GetCharacterMovement) "MOVE_Walking"))))""")
    L.write_graph(p, "LieDown", f"""(fn LieDown (On)
  (@SetLieTarget (select On (- 0.0 {LIE_CAMERA_DROP}) 0.0))
  (@SetLieSpeed (select On 5.0 0.8)))""")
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

    # ---------------- Talk point
    tpb = bp["BP_TalkPoint"]
    L.write_graph(tpb, "Interact", f"""(fn Interact (Player)
  (bind dt {DIRECTOR}
    (:then (@BP_StoryDirector.RoomInteract :self dt :Topic (@GetTopic)))
    (:CastFailed)))""")
    L.compile_bp(tpb)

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
    L.write_graph(s, "Vanish", """(fn Vanish ()
  (Rendering|SetActorHiddenInGame self true)
  (Collision|SetActorEnableCollision self false)
  (@SetAura false))""")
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
  (@SetbWander false)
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
    L.write_graph(s, "Wander", f"""(fn Wander (Center Radius Face)
  (@SetWanderCenter Center)
  (@SetWanderRadius Radius)
  (@SetFaceTarget Face)
  (@SetbHasFaceTarget true)
  (@SetNextWander (+ {NOW} (Math|Random|RandomFloatinRange 0.3 2.0)))
  (@SetbWander true))""")
    L.write_graph(s, "StopWander", "(fn StopWander () (@SetbWander false) (@SetbMoving false))")
    # Lead: wait for the player when he falls behind (and look back at him). Hold: a scripted stop.
    # Wander: walk to a random spot near WanderCenter every few seconds, then turn to FaceTarget.
    L.write_graph(s, "MoveTick", f"""(fn MoveTick (DeltaSeconds)
  (bind now {NOW})
  (if (@GetbLeadPlayer)
    (bind plc {PLAYER})
    (bind far (> (Math|Vector|Distance(Vector) (Transformation|GetActorLocation) (Transformation|GetActorLocation plc)) (@GetLeadDistance)))
    (@SetbPaused (or far (< now (@GetHoldUntil))))
    (if (and far (@GetbMoving))
      (@FaceActor plc)))
  (if (and (@GetbMoving) (not (@GetbPaused)))
    (if (< (@GetWpIndex) (Utilities|Array|Length (@GetWaypoints)))
      (bind wp (Utilities|Array|Get(acopy) (@GetWaypoints) (@GetWpIndex)))
      (bind reached (@StepTo wp DeltaSeconds (@GetMoveSpeed) (@GetbSweepRoute)))
      (if reached
        (@SetWpIndex (+ (@GetWpIndex) 1)))
      (else
        (@SetbMoving false)
        (if (@GetbHideAtEnd)
          (@Vanish)))))
  (if (and (@GetbWander) (not (@GetbMoving)))
    (if (> now (@GetNextWander))
      (bind wc (@GetWanderCenter))
      (bind wr (@GetWanderRadius))
      (Utilities|Array|Clear (@GetWaypoints))
      (Utilities|Array|Add (@GetWaypoints) (Math|Vector|MakeVector (+ (.x wc) (Math|Random|RandomFloatinRange (- 0.0 wr) wr)) (+ (.y wc) (Math|Random|RandomFloatinRange (- 0.0 wr) wr)) (.z wc)))
      (@SetWpIndex 0)
      (@SetMoveSpeed (@GetWanderSpeed))
      (@SetbHideAtEnd false)
      (@SetbMoving true)
      (@SetNextWander (+ now (Math|Random|RandomFloatinRange 2.0 5.0)))
      (else
        (if (@GetbHasFaceTarget)
          (@FaceActor (@GetFaceTarget)))))))""")
    L.write_graph(s, "SetAura", """(fn SetAura (On)
  (@SetbAuraOn On)
  (if On
    (Components|Activation|Activate (@GetAura) true)
    (else
      (Components|Activation|Deactivate (@GetAura)))))""")
    L.write_graph(s, "SetAuraColor", '(fn SetAuraColor (Color) (Niagara|SetNiagaraVariable(LinearColor) (@GetAura) "AuraColor" Color))')
    L.write_graph(s, "SetGlow", """(fn SetGlow (Level)
  (Rendering|Components|Light|SetIntensity (@GetAuraLight) (* Level 9000.0))
  (Rendering|SetVisibility (@GetAuraLight) (> Level 0.01)))""")
    L.write_graph(s, "Sink", """(fn Sink (Target Duration)
  (bind l2 (Transformation|GetActorLocation))
  (@SetSinkFrom l2)
  (@SetSinkTo (Math|Vector|MakeVector (.x Target) (.y Target) (- (.z l2) 75.0)))
  (@SetSinkScale (Transformation|GetActorScale3D))
  (@SetSinkT 0.0)
  (@SetSinkDuration Duration)
  (@SetbWander false)
  (@SetbMoving false)
  (@SetbSinking true))""")
    L.write_graph(s, "EffectsTick", """(fn EffectsTick (DeltaSeconds)
  (if (@GetbSinking)
    (@SetSinkT (+ (@GetSinkT) (/ DeltaSeconds (@GetSinkDuration))))
    (bind a (select (> (@GetSinkT) 1.0) 1.0 (@GetSinkT)))
    (bind s0 (@GetSinkFrom))
    (bind s1 (@GetSinkTo))
    (Transformation|SetActorLocation :NewLocation (Math|Vector|MakeVector (Math|Float|Lerp (.x s0) (.x s1) a) (Math|Float|Lerp (.y s0) (.y s1) a) (Math|Float|Lerp (.z s0) (.z s1) a)) :bTeleport true)
    (bind sc (@GetSinkScale))
    (bind kk (- 1.0 (* a 0.85)))
    (Transformation|SetActorScale3D :NewScale3D (Math|Vector|MakeVector (* (.x sc) kk) (* (.y sc) kk) (* (.z sc) kk)))
    (Transformation|SetWorldScale3D (@GetHead) (Math|Vector|MakeVector (* 0.42 kk) (* 0.42 kk) (* 0.42 kk)))
    (if (>= a 1.0)
      (@SetbSinking false)
      (@Vanish))))""")
    L.write_graph(s, "CustomTick", "(fn CustomTick (DeltaSeconds) (return false))")
    L.write_graph(s, "EventGraph", """(event EventBeginPlay
  (@SetHomeLocation (Transformation|GetActorLocation)))
(event EventTick (DeltaSeconds)
  (@CustomTick DeltaSeconds)
  (@MoveTick DeltaSeconds)
  (@EffectsTick DeltaSeconds))""")
    L.compile_bp(s)

    # ---------------- 682
    m = bp["BP_SCP682"]
    L.write_graph(m, "StartChase", """(fn StartChase (Duration)
  (@SetbMoving false)
  (@SetbExiting (> (Utilities|Array|Length (@GetRouteB)) 0))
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
    (if (@GetbExiting)
      (bind out (@StepTo (Utilities|Array|Get(acopy) (@GetRouteB) 0) DeltaSeconds (@GetChaseSpeed) false))
      (if out
        (@SetbExiting false))
      (else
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
          (:CastFailed))))))""")
    L.compile_bp(m)

    build_director(bp["BP_StoryDirector"])

    for b in bp.values():
        L.compile_bp(b)
    L.save_dir(L.ROOT)
    log("graphs phase done")


def girl_talk_branches():
    """if/elif chain over GirlTalkIndex; every branch ends the interaction itself (no code after latent branches)."""
    done = "(@SetGirlTalkIndex (+ (@GetGirlTalkIndex) 1))\n  (@RoomTalkDone)"
    last = len(GIRL_TALKS) - 1
    code = f"(else\n  {lines_then(GIRL_TALKS[last], done)})"
    for idx in range(last - 1, -1, -1):
        code = f"(elif (== (@GetGirlTalkIndex) {idx})\n  {lines_then(GIRL_TALKS[idx], done)}\n  {code})"
    return code


def build_director(d):
    # Declare the custom events first so functions (and the event graph itself) can call them.
    L.write_graph(d, "EventGraph", " ".join(f"(event Custom|{ev})" for ev in DIRECTOR_EVENTS))
    L.compile_bp(d)
    L.refresh_node_cache()
    girl, grif = "(@GetGirl)", "(@GetGrifinik)"
    L.write_graph(d, "SayLine", SAY_FN)
    L.write_graph(d, "Objective", "(fn Objective (Text)" + hud_call("SetObjective", ":Text Text") + ")")
    L.write_graph(d, "BigText", "(fn BigText (Text Duration)" + hud_call("ShowBigText", ":Text Text :Duration Duration") + ")")
    L.write_graph(d, "SetLights", """(fn SetLights (Alarm)
  (for ml (@GetMainLights)
    (Rendering|SetActorHiddenInGame ml Alarm))
  (for al (@GetAlarmLights)
    (Rendering|SetActorHiddenInGame al (not Alarm))))""")
    L.write_graph(d, "Shake", f"""(fn Shake ()
  (Camera|PlayWorldCameraShake :Shake "{SHAKE_C}" :Epicenter (Transformation|GetActorLocation {PLAYER}) :InnerRadius 0.0 :OuterRadius 50000.0))""")
    L.write_graph(d, "CanFire", "(fn CanFire (BeatId) (return (<= BeatId (@GetUnlockedBeat))))")
    L.write_graph(d, "GiveCard", f"""(fn GiveCard (Card)
  (bind pg (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then (@BP_BreakoutPlayer.AddKeycard :self pg :Card Card))
    (:CastFailed)))""")
    L.write_graph(d, "Fade", """(fn Fade (FromAlpha ToAlpha Duration)
  (CameraFades|StartCameraFade :self (Game|GetPlayerCameraManager 0) :FromAlpha FromAlpha :ToAlpha ToAlpha :Duration Duration :bHoldWhenFinished true))""")
    # cutscene look: black bars. The body is locked separately (PlayerFreeze); the mouse always looks around freely.
    L.write_graph(d, "Cinematic", "(fn Cinematic (On)\n  (@SetbCinematic On)" + hud_call("SetLetterbox", ":On On") + ")")
    L.write_graph(d, "PlayerFreeze", f"""(fn PlayerFreeze (On)
  (bind pf (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then (@BP_BreakoutPlayer.Freeze :self pf :On On))
    (:CastFailed)))""")
    L.write_graph(d, "PlayerLie", f"""(fn PlayerLie (On)
  (bind pli (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then (@BP_BreakoutPlayer.LieDown :self pli :On On))
    (:CastFailed)))""")
    L.write_graph(d, "PlacePlayer", f"""(fn PlacePlayer ()
  (Transformation|SetActorLocation :self {girl} :NewLocation (Transformation|GetActorLocation (@GetGirlSpot)) :bTeleport true)
  (@BP_StoryActor.FaceActor :self {girl} :Target (@GetGirlDoor))
  (Pawn|SetControlRotation (Game|GetPlayerController 0) (Transformation|GetActorRotation (@GetPlayerSpot)))
  (bind pp (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then (@BP_BreakoutPlayer.RespawnAt :self pp :Location (Transformation|GetActorLocation (@GetPlayerSpot))))
    (:CastFailed)))""")
    L.write_graph(d, "FallGuard", """(fn FallGuard (Index)
  (bind sd (Utilities|Array|Get(acopy) (@GetSoldiers) Index))
  (@BP_StoryActor.StopWander :self sd)
  (@BP_StoryActor.Fall :self sd)
  (bind pool (Utilities|Array|Get(acopy) (@GetBloodPools) Index))
  (bind sl (Transformation|GetActorLocation sd))
  (Transformation|SetActorLocation :self pool :NewLocation (Math|Vector|MakeVector (.x sl) (.y sl) 1.0) :bTeleport true)
  (Rendering|SetActorHiddenInGame pool false))""")
    L.write_graph(d, "SinkSoldier", f"""(fn SinkSoldier (Index Duration)
  (@BP_StoryActor.Sink :self (Utilities|Array|Get(acopy) (@GetSoldiers) Index) :Target (Transformation|GetActorLocation {grif}) :Duration Duration))""")
    L.write_graph(d, "SoldiersSpread", f"""(fn SoldiersSpread ()
  (for sp (@GetSoldiers)
    (bind ra (@BP_StoryActor.GetRouteA :self sp))
    (@BP_StoryActor.Wander :self sp :Center (Utilities|Array|Get(acopy) ra (Utilities|Array|LastIndex ra)) :Radius 70.0 :Face {PLAYER})))""")
    L.write_graph(d, "SoldiersFace", """(fn SoldiersFace (Target)
  (for sf (@GetSoldiers)
    (@BP_StoryActor.StopWander :self sf)
    (@BP_StoryActor.FaceActor :self sf :Target Target)))""")
    # The escort guard walks ahead and waits whenever you fall behind.
    L.write_graph(d, "EscortTick", f"""(fn EscortTick ()
  (bind es (@GetEscortStage))
  (if (or (== es 1) (== es 3))
    (bind dd (Math|Vector|Distance(Vector) (Transformation|GetActorLocation (@GetEscort)) (Transformation|GetActorLocation {PLAYER})))
    (@BP_StoryActor.SetbPaused :self (@GetEscort) :bPaused (> dd 420.0))
    (if (> dd 420.0)
      (@BP_StoryActor.FaceActor :self (@GetEscort) :Target {PLAYER})))
  (if (and (== (@GetEscortStage) 1) (not (@BP_StoryActor.GetbMoving :self (@GetEscort))))
    (@SetEscortStage 2)
    (@EscortAtSecurityDoor))
  (if (and (== (@GetEscortStage) 2) (@BP_Door.GetbOpen :self (@GetSecurityDoor)))
    (@SetEscortStage 3)
    (@EscortGoObservation))
  (if (and (== (@GetEscortStage) 3) (not (@BP_StoryActor.GetbMoving :self (@GetEscort))))
    (@SetEscortStage 4)
    (@EscortAtObservation)))""")
    # The guard shoves you through the door: the player slides into the room in half a second.
    L.write_graph(d, "StartShove", f"""(fn StartShove ()
  (@SetShoveFrom (Transformation|GetActorLocation {PLAYER}))
  (@SetShoveTo (Transformation|GetActorLocation (@GetShoveSpot)))
  (@SetShoveT 0.0)
  (@SetbShoving true))""")
    L.write_graph(d, "ShoveTick", f"""(fn ShoveTick (DeltaSeconds)
  (if (@GetbShoving)
    (@SetShoveT (+ (@GetShoveT) (/ DeltaSeconds 0.45)))
    (bind a (select (> (@GetShoveT) 1.0) 1.0 (@GetShoveT)))
    (bind e (* (* a a) (- 3.0 (* 2.0 a))))
    (bind sf (@GetShoveFrom))
    (bind st (@GetShoveTo))
    (Transformation|SetActorLocation :self {PLAYER} :NewLocation (Math|Vector|MakeVector (Math|Float|Lerp (.x sf) (.x st) e) (Math|Float|Lerp (.y sf) (.y st) e) (.z sf)) :bTeleport true)
    (if (>= a 1.0)
      (@SetbShoving false))))""")
    L.write_graph(d, "StartRoom", f"""(fn StartRoom ()
  (@SetRoomStart {NOW})
  (@SetRoomTalks 0)
  (@SetNextShot (+ {NOW} 12.0))
  (@SetbRoomBusy false)
  (@SetbInRoom true))""")
    # Locked in with the girl: muffled shots now and then; the soldiers come after ROOM_MIN seconds once you
    # have talked/looked around ROOM_TALKS times, or after ROOM_MAX seconds at the latest.
    L.write_graph(d, "RoomTick", f"""(fn RoomTick ()
  (if (@GetbInRoom)
    (bind now {NOW})
    (bind el (- now (@GetRoomStart)))
    (if (> now (@GetNextShot))
      (@SetNextShot (+ now (Math|Random|RandomFloatinRange 9.0 18.0)))
      {sfx("S_Gunfire_Muffled", 0.7)})
    (if (and (> el 25.0) (and (== (@GetRoomTalks) 0) (not (@GetbHinted))))
      (@SetbHinted true)
      {say("The girl is watching you, waiting. [E] Talk to her - or look around the room.", W, 5.0)})
    (if (not (@GetbRoomBusy))
      (if (or (> el {ROOM_MAX}) (and (> el {ROOM_MIN}) (>= (@GetRoomTalks) {ROOM_TALKS})))
        (@SetbInRoom false)
        (@GuardsArrive)))))""")
    L.write_graph(d, "RoomInteract", """(fn RoomInteract (Topic)
  (if (not (@GetbRoomBusy))
    (@SetbRoomBusy true)
    (if (== Topic 0)
      (@TalkGirl)
      (elif (== Topic 1)
        (@LookDrawings)
        (elif (== Topic 2)
          (@LookBed)
          (else (@LookWindow)))))))""")
    L.write_graph(d, "RoomTalkDone", """(fn RoomTalkDone ()
  (@SetbRoomBusy false)
  (if (@GetbInRoom)
    (@SetRoomTalks (+ (@GetRoomTalks) 1))))""")
    # After you get up, Grifinik and the girl wait until you have the guard's keycard.
    L.write_graph(d, "CardTick", f"""(fn CardTick ()
  (if (@GetbWaitCard)
    (bind pk (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
      (:then
        (if (@BP_BreakoutPlayer.HasKeycard :self pk :Card "Level3")
          (@SetbWaitCard false)
          (@StartLeading)))
      (:CastFailed))))""")
    L.write_graph(d, "StartLeading", f"""(fn StartLeading ()
  (@BP_Door.SetLockState :self (@GetGirlDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetGirlDoor))
  (@BP_Door.SetLockState :self (@GetWingDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetWingDoor))
  (@BP_StoryActor.StartRoute :self {grif} :Route 0 :Speed {LEAD_SPEED} :HideAtEnd true)
  (@BP_StoryActor.StartRoute :self {girl} :Route 0 :Speed {LEAD_SPEED} :HideAtEnd true)
  (@BP_StoryActor.SetbLeadPlayer :self {grif} :bLeadPlayer true)
  (@BP_StoryActor.SetbLeadPlayer :self {girl} :bLeadPlayer true)
  (@Objective "Follow Grifinik and the girl")
  (@SetWalkIndex 0)
  (@SetNextWalkLine (+ {NOW} 2.0))
  (@SetbWalkTalk true))""")
    L.write_graph(d, "HoldLeaders", f"""(fn HoldLeaders (Duration)
  (@BP_StoryActor.SetHoldUntil :self {grif} :HoldUntil (+ {NOW} Duration))
  (@BP_StoryActor.SetHoldUntil :self {girl} :HoldUntil (+ {NOW} Duration)))""")
    # The walking conversation: the next line only plays while you are close behind the girl.
    L.write_graph(d, "WalkTalkTick", f"""(fn WalkTalkTick ()
  (if (and (@GetbWalkTalk) (> {NOW} (@GetNextWalkLine)))
    (if (< (@GetWalkIndex) (Utilities|Array|Length (@GetWalkKinds)))
      (if (< (Math|Vector|Distance(Vector) (Transformation|GetActorLocation {girl}) (Transformation|GetActorLocation {PLAYER})) (@GetWalkTalkRange))
        (bind wi (@GetWalkIndex))
        (bind kind (Utilities|Array|Get(acopy) (@GetWalkKinds) wi))
        (bind who (Utilities|Array|Get(acopy) (@GetWalkSpeakers) wi))
        (bind txt (Utilities|Array|Get(acopy) (@GetWalkTexts) wi))
        (bind dur (Utilities|Array|Get(acopy) (@GetWalkDurs) wi))
        (@SetWalkIndex (+ wi 1))
        (if (== kind 0)
          (@SetNextWalkLine (+ {NOW} (+ dur 1.2)))
          (if (== who 1)
            (@SayLine txt "{GIRL}" dur)
            (elif (== who 2)
              (@SayLine txt "{GRIF}" dur)
              (elif (== who 3)
                (@SayLine txt "{WHISPER}" dur)
                (elif (== who 4)
                  (@SayLine txt "{YOU}" dur)
                  (else (@SayLine txt "{W}" dur))))))
          (elif (== kind 1)
            (@SetNextWalkLine (+ {NOW} dur))
            (elif (== kind 2)
              (@HoldLeaders dur)
              (@SetNextWalkLine (+ {NOW} 0.3))
              (else (@SetbWalkTalk false))))))
      (else (@SetbWalkTalk false)))))""")
    L.write_graph(d, "StopAlarmSound", """(fn StopAlarmSound ()
  (Audio|Components|Audio|Stop (@GetAlarmAudio)))""")
    # The elevator "ride": everyone in the bottom cabin moves to the top cabin (same spot inside it).
    L.write_graph(d, "TeleportLift", f"""(fn TeleportLift ()
  (bind lb (Transformation|GetActorLocation (@GetLiftBottom)))
  (bind lt (Transformation|GetActorLocation (@GetLiftTop)))
  (bind dx (- (.x lt) (.x lb)))
  (bind dy (- (.y lt) (.y lb)))
  (bind pl0 (Transformation|GetActorLocation {PLAYER}))
  (Transformation|SetActorLocation :self {PLAYER} :NewLocation (Math|Vector|MakeVector (+ (.x pl0) dx) (+ (.y pl0) dy) (.z pl0)) :bTeleport true)
  (for ls (@GetLiftSoldiers)
    (@BP_StoryActor.StopWander :self ls)
    (bind ls0 (Transformation|GetActorLocation ls))
    (Transformation|SetActorLocation :self ls :NewLocation (Math|Vector|MakeVector (+ (.x ls0) dx) (+ (.y ls0) dy) (.z ls0)) :bTeleport true)))""")
    L.write_graph(d, "TriggerBeat", """(fn TriggerBeat (BeatId)
  (if (== BeatId 1)
    (@Beat1)
    (elif (== BeatId 2)
      (@Shove)
      (elif (== BeatId 3)
        (@Chase)
        (elif (== BeatId 4)
          (@Ride))))))""")
    L.write_graph(d, "PhoneChoice", """(fn PhoneChoice (Answer)
  (if (@GetbPhoneAwaiting)
    (@SetbPhoneAwaiting false)
    (Audio|Components|Audio|Stop (@GetRingAudio))
    (if Answer
      (@AnswerCall)
      (else (@IgnoreCall)))))""")
    L.write_graph(d, "OnMonsterGaveUp", "(fn OnMonsterGaveUp () (@PhoneRing))")
    L.write_graph(d, "OnPlayerCaught", f"""(fn OnPlayerCaught ()
  (bind cp (Transformation|GetActorLocation (@GetCheckpoint)))
  (@BP_SCP682.ReturnHome :self (@GetMonster))
  (@BP_StoryTrigger.Rearm :self (@GetChaseTrigger))
  (@SayLine "It caught you... You come to, back in the corridor. Run - or hide in a locker!" "{ALARM}" 5.0)
  (bind pc2 (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then (@BP_BreakoutPlayer.RespawnAt :self pc2 :Location cp))
    (:CastFailed)))""")

    shots = f"{sfx('S_Gunshot', 0.9)}\n  {wait(0.15)}\n  {sfx('S_Gunshot', 0.8)}\n  {wait(0.2)}\n  {sfx('S_Gunshot', 0.9)}"
    falls = "\n  ".join(f"(@FallGuard {n})\n  {sfx('S_Thud', 0.7)}\n  {wait(0.4)}" for n in range(4))
    sinks = "\n  ".join(f"(@SinkSoldier {n} 8.0)\n  {wait(1.5)}" for n in range(4))

    L.write_graph(d, "EventGraph", f"""(event EventBeginPlay
  (@SetLights false)
  (@SetUnlockedBeat 0)
  (@SetEscortStage 0)
  (@BP_StoryActor.Vanish :self {grif})
  (for g0 (@GetSoldiers)
    (@BP_StoryActor.Vanish :self g0))
  (for g1 (@GetLiftSoldiers)
    (@BP_StoryActor.Vanish :self g1))
  (for g2 (@GetEndSoldiers)
    (@BP_StoryActor.Vanish :self g2))
  (for bp0 (@GetBloodPools)
    (Rendering|SetActorHiddenInGame bp0 true))
  (Rendering|SetActorHiddenInGame (@GetShadowDisc) true)
  (Rendering|SetActorHiddenInGame (@GetFallenEscort) true)
  (Rendering|SetActorHiddenInGame (@GetFallenEscortBlood) true)
  (Rendering|SetActorHiddenInGame (@GetGuardCard) true)
  (Collision|SetActorEnableCollision (@GetGuardCard) false)
  (@BP_Door.SetLockState :self (@GetLiftDoor) :Locked true :Message "The elevator doesn't respond. Lockdown.")
  (@BP_Door.SetLockState :self (@GetLiftTopDoor) :Locked true :Message "")
  (if (== (@GetDebugStart) 1)
    (@DebugSkip)
    (else (@Intro))))
(event EventTick (DeltaSeconds)
  (@EscortTick)
  (@ShoveTick DeltaSeconds)
  (@RoomTick)
  (@WalkTalkTick)
  (@CardTick))
(event Custom|Intro
  {wait(0.5)}
  (@BigText "THE SECRET OF GRIFINIK" 4.0)
  {wait(4.5)}
  (@BigText "Mission 1 - The Breakout" 3.0)
  {wait(3.5)}
  {say("Night shift. Containment Wing B. Everything is quiet... for now.", W, 5.0)}
  {wait(5.0)}
  (@BP_StoryActor.FaceActor :self (@GetEscort) :Target {PLAYER})
  {say("Guard: Evening, doc. Here - your Level 2 card. You left it on the desk again.", GUARD, 5.0)}
  (@GiveCard "Level2")
  {wait(5.0)}
  {say("Guard: The Overseer wants Subject G checked tonight. Follow me, and stay close.", GUARD, 5.0)}
  (@Objective "Follow the guard")
  (@SetEscortStage 1)
  (@BP_StoryActor.StartRoute :self (@GetEscort) :Route 0 :Speed {ESCORT_SPEED} :HideAtEnd false))
(event Custom|DebugSkip
  (@BP_StoryActor.Vanish :self (@GetEscort))
  (@BP_StoryActor.Vanish :self {girl})
  (Collision|SetActorEnableCollision (@GetGirlTalkPoint) false)
  (@GiveCard "Level2")
  (@GiveCard "Level3")
  (@SetUnlockedBeat 3)
  (@SetbMonsterOut true)
  (@SetbLeadersGone true)
  (@BP_StoryTrigger.SetbFired :self (@GetChaseTrigger) :bFired true)
  (Rendering|SetActorHiddenInGame (@GetChamberGlass) true)
  (Collision|SetActorEnableCollision (@GetChamberGlass) false)
  (@SetLights true)
  (bind dbg (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then
      (@BP_BreakoutPlayer.RespawnAt :self dbg :Location (Transformation|GetActorLocation (@GetCheckpoint)))
      (@PhoneRing))
    (:CastFailed)))
(event Custom|EscortAtSecurityDoor
  (@BP_StoryActor.FaceActor :self (@GetEscort) :Target {PLAYER})
  (@BP_Door.SetLockState :self (@GetSecurityDoor) :Locked false :Message "")
  {say("Guard: Security door. Your card opens it - go ahead.", GUARD, 4.5)}
  (@Objective "Open the security door with your Level 2 keycard [E]"))
(event Custom|EscortGoObservation
  (@BP_Door.SetLockState :self (@GetObsDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetObsDoor))
  (@BP_StoryActor.StartRoute :self (@GetEscort) :Route 1 :Speed {ESCORT_SPEED} :HideAtEnd false)
  {say("Guard: Observation B is just down here. Stay close.", GUARD, 4.0)}
  (@Objective "Follow the guard"))
(event Custom|EscortAtObservation
  (@BP_StoryActor.FaceActor :self (@GetEscort) :Target {PLAYER})
  {say("Guard: There she is. Subject G. Go to the glass and take a look.", GUARD, 4.5)}
  (@Objective "Look at Subject G through the observation glass")
  (@SetUnlockedBeat 1))
(event Custom|Beat1
  (@BP_StoryActor.FaceActor :self {girl} :Target {PLAYER})
  {say("Behind the glass sits a girl. She is already looking at you.", W, 4.0)}
  {wait(4.5)}
  {say("Girl (in your head): ...you can hear me... can't you?", WHISPER, 4.0)}
  {wait(4.5)}
  {say("Guard: Something wrong, doc? You look pale.", GUARD, 3.5)}
  {wait(4.0)}
  {say("Guard: Come on, I'll let you in. Protocol says I lock the door behind you.", GUARD, 5.0)}
  (@SetEscortStage 5)
  (@BP_StoryActor.StartRoute :self (@GetEscort) :Route 2 :Speed 200.0 :HideAtEnd false)
  (@SetUnlockedBeat 2)
  (@Objective "Go with the guard to Subject G's door"))
(event Custom|Shove
  (@Objective "")
  (@BP_StoryActor.SetbMoving :self (@GetEscort) :bMoving false)
  (Transformation|SetActorLocation :self (@GetEscort) :NewLocation (Math|Vector|MakeVector 2170.0 60.0 90.0) :bTeleport true)
  (@BP_StoryActor.FaceActor :self (@GetEscort) :Target (@GetWingDoor))
  (@BP_Door.SetLockState :self (@GetWingDoor) :Locked true :Message "Wing C is sealed.")
  (@BP_Door.OpenDoor :self (@GetWingDoor))
  (for sg (@GetSoldiers)
    (@BP_StoryActor.Appear :self sg)
    (@BP_StoryActor.FaceActor :self sg :Target (@GetEscort)))
  {say("Guard: ...wait. Who the hell are THEY?", GUARD, 3.0)}
  {wait(2.2)}
  {say("Down the corridor: four men in grey uniforms with red stripes. Not Foundation. They raise their rifles.", W, 4.0)}
  {wait(2.4)}
  {say("Guard: Doc - GET IN THERE! NOW!", GUARD, 2.5)}
  (@BP_Door.SetLockState :self (@GetGirlDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetGirlDoor))
  (@PlayerFreeze true)
  {wait(1.0)}
  (@StartShove)
  {sfx("S_Thud", 0.9)}
  (@Shake)
  (Rendering|SetActorHiddenInGame (@GetGuardCard) false)
  (Collision|SetActorEnableCollision (@GetGuardCard) true)
  {say("He shoves you hard. You stumble into the room - something small and plastic clatters onto the floor.", W, 4.5)}
  {wait(0.9)}
  (@BP_Door.CloseDoor :self (@GetGirlDoor))
  (@BP_Door.SetLockState :self (@GetGirlDoor) :Locked true :Message "Locked from the outside. It doesn't move.")
  (@BP_StoryActor.Vanish :self (@GetEscort))
  {wait(1.2)}
  (@SetLights true)
  (@SetAlarmAudio (Audio|SpawnSound2D :Sound "{snd('S_Alarm_Muffled')}" :VolumeMultiplier 0.45))
  {sfx("S_Gunfire_Muffled", 1.0)}
  {say("*muffled*  ALARM: CONTAINMENT BREACH. LOCKDOWN.", ALARM, 3.5)}
  (@PlayerFreeze false)
  {wait(4.0)}
  {say("Shots outside - flat and far away through the thick door.", W, 3.5)}
  {wait(4.0)}
  {say("Guard (outside, muffled): Stay down, doc! Don't open for ANY-", GUARD, 3.0)}
  {sfx("S_Gunfire_Muffled", 0.9)}
  {wait(4.0)}
  {say("Then nothing. Only the alarm, somewhere far away.", W, 4.0)}
  {wait(4.5)}
  (@BP_StoryActor.FaceActor :self {girl} :Target {PLAYER})
  (@Objective "You are locked in with Subject G. Talk to her, look around [E]")
  (@StartRoom))
(event Custom|TalkGirl
  (@BP_StoryActor.FaceActor :self {girl} :Target {PLAYER})
  (if (not (@GetbInRoom))
    {lines_then([("Girl: Not now. Stay close to us.", GIRL, 3.0)], "(@RoomTalkDone)")}
    {girl_talk_branches()}))
(event Custom|LookDrawings
  {lines_then(LOOK_DRAWINGS, "(@RoomTalkDone)")})
(event Custom|LookBed
  {lines_then(LOOK_BED, "(@RoomTalkDone)")})
(event Custom|LookWindow
  {lines_then(LOOK_WINDOW, "(@RoomTalkDone)")})
(event Custom|GuardsArrive
  {say("Boots in the corridor. Many of them. They stop right outside the door.", W, 4.0)}
  {wait(4.5)}
  (@Cinematic true)
  (@PlayerFreeze true)
  (@Fade 0.0 1.0 0.8)
  {wait(1.0)}
  (@PlacePlayer)
  (@Fade 1.0 0.0 1.2)
  (@StopAlarmSound)
  {wait(1.0)}
  (@BP_Door.SetLockState :self (@GetGirlDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetGirlDoor))
  (for g3 (@GetSoldiers)
    (@BP_StoryActor.StartRoute :self g3 :Route 0 :Speed 300.0 :HideAtEnd false))
  {wait(0.5)}
  {talk(SOLDIERS_IN)}
  (@SoldiersSpread)
  {talk(SOLDIERS_TALK)}
  {say("Behind them, the air starts to ripple...", GRIF, 3.0)}
  (@BP_StoryActor.Appear :self {grif})
  {wait(0.15)}
  (@BP_StoryActor.Vanish :self {grif})
  {wait(0.25)}
  (@BP_StoryActor.Appear :self {grif})
  {wait(0.1)}
  (@BP_StoryActor.Vanish :self {grif})
  {wait(0.35)}
  (@BP_StoryActor.Appear :self {grif})
  (@BP_StoryActor.FaceActor :self {grif} :Target {PLAYER})
  {say("...and a tall, dark figure steps out of nothing. GRIFINIK.", GRIF, 4.0)}
  {wait(4.0)}
  (@SoldiersFace {grif})
  {say("Soldier: What the- FIRE! FIRE!", SOLDIER, 2.5)}
  {shots}
  {wait(1.0)}
  {say("Grifinik doesn't flinch. He doesn't say a word. He only lifts one hand.", GRIF, 3.5)}
  {wait(3.5)}
  (@Shake)
  {sfx("S_Shadow", 1.0)}
  {falls}
  {wait(0.6)}
  {say("The air bursts outward and throws you off your feet.", W, 3.5)}
  {sfx("S_Thud", 1.0)}
  (@PlayerLie true)
  (@Shake)
  {wait(4.0)}
  {say("It is over in a heartbeat. Four men in grey lie still.", W, 4.5)}
  {wait(5.0)}
  (@Cinematic false)
  (@Revival))
(event Custom|Revival
  (@Objective "")
  {say("You can't move. You can only watch.", W, 3.5)}
  {wait(4.0)}
  (@BP_StoryActor.StartRoute :self {grif} :Route 1 :Speed 90.0 :HideAtEnd false)
  {say("Grifinik walks slowly between the bodies. He doesn't say a word.", GRIF, 4.5)}
  {wait(5.5)}
  (for a1 (@GetSoldiers)
    (@BP_StoryActor.SetAura :self a1 :On true)
    (@BP_StoryActor.SetGlow :self a1 :Level 0.4))
  {sfx("S_Glow", 0.9)}
  {say("The bodies begin to glow - a warm, orange light, like embers.", W, 4.5)}
  {wait(1.5)}
  (for a2 (@GetSoldiers)
    (@BP_StoryActor.SetGlow :self a2 :Level 0.8))
  {wait(1.5)}
  (for a3 (@GetSoldiers)
    (@BP_StoryActor.SetGlow :self a3 :Level 1.0))
  {wait(3.0)}
  (for a4 (@GetSoldiers)
    (@BP_StoryActor.SetGlow :self a4 :Level 0.5))
  {wait(1.0)}
  (for a5 (@GetSoldiers)
    (@BP_StoryActor.SetGlow :self a5 :Level 0.2))
  {wait(1.0)}
  (for a6 (@GetSoldiers)
    (@BP_StoryActor.SetGlow :self a6 :Level 0.0))
  {say("The light goes out... but a haze of orange sparks stays around them.", W, 5.0)}
  {wait(5.5)}
  (bind gl (Transformation|GetActorLocation {grif}))
  (Transformation|SetActorLocation :self (@GetShadowDisc) :NewLocation (Math|Vector|MakeVector (.x gl) (.y gl) 1.0) :bTeleport true)
  (Rendering|SetActorHiddenInGame (@GetShadowDisc) false)
  {sfx("S_Shadow", 1.0)}
  {say("Grifinik's shadow spreads across the floor. One by one, the bodies sink into it.", GRIF, 5.5)}
  {sinks}
  {wait(8.0)}
  {say("...and they are gone. Only the blood is left.", W, 4.0)}
  (Rendering|SetActorHiddenInGame (@GetShadowDisc) true)
  {wait(4.5)}
  (@BP_StoryActor.StartRoute :self {girl} :Route 1 :Speed 120.0 :HideAtEnd false)
  {wait(2.0)}
  (@BP_StoryActor.FaceActor :self {girl} :Target {PLAYER})
  {say("The girl kneels beside you. Her hand is cold.", W, 4.0)}
  {wait(4.5)}
  {say("Girl: You stood in front of me. Nobody ever did that.", GIRL, 4.5)}
  {wait(5.0)}
  (@BP_StoryActor.FaceActor :self {grif} :Target {PLAYER})
  {say("Grifinik looks down at you for a long moment. Then he nods, once.", GRIF, 4.5)}
  {wait(5.5)}
  (@GetUp))
(event Custom|GetUp
  {say("Slowly, you get back on your feet.", W, 3.5)}
  (@PlayerLie false)
  {wait(4.0)}
  (@PlayerFreeze false)
  (@SetUnlockedBeat 3)
  (Rendering|SetActorHiddenInGame (@GetFallenEscort) false)
  (Rendering|SetActorHiddenInGame (@GetFallenEscortBlood) false)
  (@Objective "Take the guard's keycard - it fell by the door")
  (@SetbWaitCard true))
(event Custom|Chase
  (@SetbWalkTalk false)
  (Collision|SetActorEnableCollision (@GetGirlTalkPoint) false)
  (@BP_StoryActor.SetbLeadPlayer :self {grif} :bLeadPlayer false)
  (@BP_StoryActor.SetbLeadPlayer :self {girl} :bLeadPlayer false)
  (@BP_StoryActor.SetbPaused :self {grif} :bPaused false)
  (@BP_StoryActor.SetbPaused :self {girl} :bPaused false)
  (@BP_StoryActor.SetMoveSpeed :self {grif} :MoveSpeed 450.0)
  (@BP_StoryActor.SetMoveSpeed :self {girl} :MoveSpeed 450.0)
  (@Shake)
  {sfx("S_Glass", 1.0)}
  {sfx("S_Roar", 1.0)}
  (Rendering|SetActorHiddenInGame (@GetChamberGlass) true)
  (Collision|SetActorEnableCollision (@GetChamberGlass) false)
  (if (@GetbMonsterOut)
    {say("It's coming again!", ALARM, 1.5)}
    (else
      (@SetbMonsterOut true)
      {say("*CRASH*  Something HUGE smashes through the containment glass!", ALARM, 2.0)}
      (@Objective "Escape SCP-682: outrun it or hide in a locker")))
  {wait(1.5)}
  (@BP_SCP682.StartChase :self (@GetMonster) :Duration 15.0)
  {say("RUN! Sprint with SHIFT - or hide in a locker (the room behind you)!", ALARM, 4.0)}
  {wait(4.0)}
  (if (not (@GetbLeadersGone))
    (@SetbLeadersGone true)
    {say("Ahead, Grifinik sweeps the girl up and they vanish into the dark. She looks back at you.", GRIF, 4.5)}))
(event Custom|PhoneRing
  {say("...It stops. Slowly, it turns back toward its chamber.", W, 4.0)}
  {wait(4.0)}
  (@SetRingAudio (Audio|SpawnSound2D :Sound "{snd('S_Phone_Ring')}" :VolumeMultiplier 0.6))
  (@SetbPhoneAwaiting true)
  {say("*bzzz... bzzz*  Your phone is ringing. Unknown number.", PHONE, 4.0)}
  (@Objective "[E] Answer your phone   or   [Q] Ignore it"))
(event Custom|AnswerCall
  (@SetbAnswered true)
  {say("Voice: Doctor. You've had a long night. I'm sorry about your colleagues.", PHONE, 5.0)}
  {wait(5.2)}
  {say("Voice: Take the service elevator at the west end. My people are already inside. They will not hurt you.", PHONE, 5.5)}
  {wait(5.7)}
  {say("Voice: Please don't run. It would only make things... harder.", PHONE, 4.5)}
  {wait(4.7)}
  {say("*click*", W, 2.0)}
  (for ls1 (@GetLiftSoldiers)
    (@BP_StoryActor.Appear :self ls1)
    (@BP_StoryActor.Wander :self ls1 :Center (Transformation|GetActorLocation ls1) :Radius 40.0 :Face {PLAYER}))
  (@AfterCall))
(event Custom|IgnoreCall
  {say("You let it ring. It stops. Then it rings again. And stops.", W, 4.5)}
  {wait(4.7)}
  {say("A text message: WE SEE YOU, DOCTOR.", PHONE, 4.5)}
  {wait(4.7)}
  (@AfterCall))
(event Custom|AfterCall
  (for es1 (@GetEndSoldiers)
    (@BP_StoryActor.Appear :self es1))
  (@BP_Door.SetLockState :self (@GetLiftDoor) :Locked false :Message "")
  (@SetUnlockedBeat 4)
  {say("Somewhere a lock clicks open. The service elevator has power again.", W, 3.5)}
  (@Objective "Take the service elevator at the west end (Level 3 keycard)"))
(event Custom|Ride
  (@SetUnlockedBeat 5)
  (@BP_Door.CloseDoor :self (@GetLiftDoor))
  (@BP_Door.SetLockState :self (@GetLiftDoor) :Locked true :Message "The doors are shut.")
  (@Cinematic true)
  (@PlayerFreeze true)
  {sfx("S_Elevator_Hum", 0.8)}
  (if (@GetbAnswered)
    (@RideTalkAnswer)
    (else (@RideTalkIgnore))))
(event Custom|RideTalkAnswer
  {talk([("Soldier: Doctor. Thank you for answering.", SOLDIER, 3.5),
         ("Soldier: Relax. You're safe with us. Mostly.", SOLDIER, 3.5)])}
  (@RideArrive))
(event Custom|RideTalkIgnore
  {talk([("The elevator hums upward. You are alone.", W, 3.5),
         ("Your phone buzzes once more in your pocket. Then the screen goes dark.", PHONE, 4.0)])}
  (@RideArrive))
(event Custom|RideArrive
  (@Shake)
  (@Fade 0.0 1.0 0.6)
  {wait(0.8)}
  (@TeleportLift)
  (@Fade 1.0 0.0 0.8)
  {sfx("S_Elevator_Ding", 0.8)}
  {wait(1.0)}
  (@BP_Door.SetLockState :self (@GetLiftTopDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetLiftTopDoor))
  (if (@GetbAnswered)
    (@EndingAnswer)
    (else (@EndingIgnore))))
(event Custom|EndingAnswer
  (for e1 (@GetEndSoldiers)
    (@BP_StoryActor.Wander :self e1 :Center (Transformation|GetActorLocation e1) :Radius 120.0 :Face {PLAYER}))
  (for e2 (@GetLiftSoldiers)
    (bind e2l (Transformation|GetActorLocation e2))
    (@BP_StoryActor.Wander :self e2 :Center (Math|Vector|MakeVector (+ (.x e2l) 900.0) (.y e2l) (.z e2l)) :Radius 80.0 :Face {PLAYER}))
  {talk([("The doors open onto a hangar full of soldiers in grey, with red stripes.", W, 5.0),
         ("None of them raise their weapons. Some of them nod to you.", W, 4.5),
         ("Soldier: This way, doctor. Someone wants to meet you.", SOLDIER, 4.5),
         ("Soldier: Don't worry. We're the good guys. ...Tonight, anyway.", SOLDIER, 4.5)])}
  (@MissionEnd))
(event Custom|EndingIgnore
  (bind td (Transformation|GetActorLocation (@GetLiftTopDoor)))
  (for e3 (@GetEndSoldiers)
    (@BP_StoryActor.Wander :self e3 :Center (Transformation|GetActorLocation e3) :Radius 50.0 :Face {PLAYER}))
  (bind gun1 (Math|Vector|MakeVector (+ (.x td) 160.0) (- (.y td) 90.0) 90.0))
  (bind gun2 (Math|Vector|MakeVector (+ (.x td) 160.0) (+ (.y td) 90.0) 90.0))
  (Transformation|SetActorLocation :self (Utilities|Array|Get(acopy) (@GetEndSoldiers) 0) :NewLocation gun1 :bTeleport true)
  (Transformation|SetActorLocation :self (Utilities|Array|Get(acopy) (@GetEndSoldiers) 1) :NewLocation gun2 :bTeleport true)
  (@BP_StoryActor.Wander :self (Utilities|Array|Get(acopy) (@GetEndSoldiers) 0) :Center gun1 :Radius 15.0 :Face {PLAYER})
  (@BP_StoryActor.Wander :self (Utilities|Array|Get(acopy) (@GetEndSoldiers) 1) :Center gun2 :Radius 15.0 :Face {PLAYER})
  {talk([("The doors open. Rifles. A dozen red dots crawl over your chest.", W, 4.5),
         ("Soldier: DOWN! ON THE FLOOR! NOW!", SOLDIER, 3.0),
         ("Soldier: He didn't answer the call. Take him.", SOLDIER, 3.5)])}
  (@Shake)
  {sfx("S_Thud", 1.0)}
  {say("Something hits the back of your head.", W, 3.0)}
  (@PlayerLie true)
  {wait(2.0)}
  (@MissionEnd))
(event Custom|MissionEnd
  {wait(1.5)}
  (@Fade 0.0 1.0 2.5)
  {wait(2.5)}
  (@BigText "END OF MISSION 1 - THE BREAKOUT" 30.0)
  {say("To be continued...", W, 30.0)}
  (@Objective ""))""")
    L.compile_bp(d)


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
