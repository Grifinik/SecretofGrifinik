"""Builds Mission 2 "The Assignment" under /Game/Offshore (its Blueprints, materials and the L_Offshore level).

Run it with Scripts/run_build.ps1 AFTER build_fx and build_gameplay (it uses Mission 1's player, HUD, doors,
pickups, talk points and story actors from /Game/Breakout/Blueprints, and Mission 1's sounds):

    .\\Scripts\\run_build.ps1 build_offshore -Phase assets     # Blueprints + materials (wipes /Game/Offshore/Blueprints, /Materials)
    .\\Scripts\\run_build.ps1 build_offshore -Phase graphs     # the Blueprint graphs (the mission script)
    .\\Scripts\\run_build.ps1 build_offshore -Phase level      # the L_Offshore level

build_gameplay rebuilds /Game/Breakout/Blueprints from scratch, so run all three phases again after it.

The story: the scared Foundation scientist (you) is flown to the faction's offshore platform at night, in a storm.
Two soldiers walk you across the deck (soldiers training in the rain), down an elevator, to the command hall where
the faction's head waits with his elite soldiers. He talks (you pick the questions, keys 1 2 3), gives you six of
his best soldiers and sends you to the armory (vest, earpiece, flashlight, pistol, magazines, rifle; a firing range
with pop-up targets). On the deck one of the soldiers takes the pistol you brought from Mission 1. In the hangar, between
armoured cars and gun racks, you meet your squad; they walk ahead of you to the helicopter and climb in, and you last: the end.

What it makes:
  Blueprints BP_OffshoreDirector  the mission script (reads the player's PendingChoice / PendingTopic mailbox)
             BP_OffshoreHeli      a helicopter with an open cabin door you can see into (rotor, searchlight)
             BP_RangeTarget       a pop-up target: falls when shot, stands up again after 3 s
             BP_Rain              cheap rain: a block of falling streaks around the player, hidden indoors
  Materials  deck, hull, sea, rain, glass, the elite soldiers' and the squad's mannequin colours
  Level      /Game/Offshore/Maps/L_Offshore

Debug Start (BP_OffshoreDirector "OffshoreDirector" in the level, Details panel):
  DebugStart     0 normal (the menu's checkpoint, or the landing)   1 the command hall   2 the armory
                 3 outside the hangar (with your gear)               4 on the flight deck with your squad
  PhoneOverride  0 what Mission 1 saved   1 you answered the phone   2 you refused it
"""

import json
import math
import random
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bo_lib as L  # noqa: E402
import env_art  # noqa: E402
import mood  # noqa: E402
from bo_lib import BT, color, vec, log, err  # noqa: E402

PHASE = os.environ.get("BREAKOUT_PHASE", "all")   # all | assets | graphs | level | teaser | rain
REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "build_offshore_report.txt")

# Mission 1's shared things (made by build_gameplay.py / build_fx.py)
BO_BP = "/Game/Breakout/Blueprints"
BO_AUDIO = "/Game/Breakout/Audio"
# this mission's own folders (bo_lib's helpers create Blueprints / materials / the map here)
L.ROOT = "/Game/Offshore"
L.BP_DIR = L.ROOT + "/Blueprints"
L.MAT_DIR = L.ROOT + "/Materials"
L.MAP_DIR = L.ROOT + "/Maps"
MAP = L.MAP_DIR + "/L_Offshore"

# ---------------------------------------------------------------------------
# The villain's title. He never says his real name (it comes out at the end of the game: "Doctor ...").
# Every line he speaks starts with it and everybody calls him by it - change it here and only here.
VILLAIN = "General"
# ---------------------------------------------------------------------------

# Subtitle colours (the same as Mission 1 where the speaker is the same kind of person)
W = color(0.95, 0.95, 0.95)        # narration
YOU = color(0.95, 0.9, 0.75)       # you (thinking / talking to yourself)
SOLDIER = color(1.0, 0.55, 0.45)   # the faction's soldiers
BOSS = color(1.0, 0.32, 0.26)      # the villain
SQUAD = color(0.95, 0.78, 0.5)     # your squad
PILOT = color(0.75, 0.85, 1.0)
GOOD = color(0.6, 1.0, 0.6)

PLAYER = "(Game|GetPlayerCharacter 0)"
PL = "(@GetPl)"                     # the director keeps the player (BP_BreakoutPlayer) here
NOW = "(Utilities|Time|GetGameTimeinSeconds)"

# ---------------------------------------------------------------------------
# The layout (cm). The deck is at z 0; the inside of the platform (corridor, command hall, armory, range) is
# DZ below it. Story actors stand with their middle FZ above the floor.
# ---------------------------------------------------------------------------
DZ = -1000.0
FZ = 90.0
SEA_Z = -1700.0
HP = (-1500.0, 0.0)                # the helipad
HELI_YAW = -90.0                   # the helicopter on the pad: nose south, its open door (right side) faces east
LIFT = (1650.0, 0.0)               # the elevator cabin (the same spot at the top and at the bottom)
LAND_SECONDS = 25.0
ESCORT_SPEED = 150.0
GUIDE_WAIT = 480.0                 # the soldier leading you waits when you are further behind than this
SQUAD_SPEED = 175.0
SEAT_LOCAL = (-40.0, 40.0, 152.0)  # your place in the helicopter's cabin, by its open door


def heli_world(lx, ly, z):
    """A point of the helicopter on the pad (its local x forward, y right) in the world."""
    c, s = math.cos(math.radians(HELI_YAW)), math.sin(math.radians(HELI_YAW))
    return (HP[0] + lx * c - ly * s, HP[1] + lx * s + ly * c, z)


DOOR_OUT = heli_world(-25.0, 250.0, FZ)          # just outside its door
DOOR_IN = heli_world(-25.0, 95.0, 55.0 + FZ)     # in the doorway
KADE_SEAT = heli_world(-170.0, 62.0, 55.0 + FZ)  # behind the door
PLAYER_SEAT = heli_world(SEAT_LOCAL[0], SEAT_LOCAL[1], SEAT_LOCAL[2])

# rectangles (x0, y0, x1, y1)
ARMORY = (100.0, -900.0, 1300.0, -170.0)
RANGE = (-350.0, -1700.0, 1300.0, -900.0)
HALL = (-2600.0, -1000.0, -400.0, 1000.0)
TOWER = (900.0, -600.0, 2000.0, 600.0)
HANGAR = (-800.0, 700.0, 1400.0, 2200.0)

# ---------------------------------------------------------------------------
# The script: lines (text, colour, seconds)
# ---------------------------------------------------------------------------
INTRO_FLIGHT = [
    ("Night. Rain hammers the helicopter. Below you there is nothing but black water.", W, 5.0),
    ("Then lights: a platform, standing alone in the storm.", W, 4.0),
    ("Pilot: Coming in. Hold on to something, doc - it's going to bump.", PILOT, 4.0),
]
LANDED = [("The skids slam onto the deck. Wind and rain roar in through the open door.", W, 4.0),
          ("Pilot: Out you go, doc. I can't sit here long in this wind.", PILOT, 3.5)]
PILOT_HURRY = "Pilot: Doc! Out! I have to take off!"
GREET_ANSWERED = [("Soldier: Doctor! Welcome to the platform. Careful - the deck is slippery as hell.", SOLDIER, 4.5),
                  (f"Soldier: Stay between us, please. The {VILLAIN} is expecting you.", SOLDIER, 4.0)]
GREET_REFUSED = [("Soldier: That's him. The one who didn't pick up the phone.", SOLDIER, 3.5),
                 ("Soldier: Walk. I'm right behind you - and so is my rifle.", SOLDIER, 4.0),
                 ("The soldier behind you never lowers his rifle.", W, 3.5)]
TRAINING = [("Instructor: AGAIN! You think the storm cares that you're tired?!", SOLDIER, 3.5),
            ("Behind a fence, soldiers run drills in the pouring rain. Nobody even looks up.", W, 4.0)]
TRAINING_ANSWERED = [("Soldier: Don't mind them. They train in any weather. Especially this one.", SOLDIER, 4.0)]
TRAINING_REFUSED = [("Soldier: Eyes front. Keep walking.", SOLDIER, 3.0)]
TOWER_LINE = ("Soldier: Elevator's inside. We're going down.", SOLDIER, 3.5)
RIDE_DOWN_ANSWERED = ("Soldier: You did the right thing tonight, doctor. Answering that call.", SOLDIER, 3.5)
RIDE_DOWN_REFUSED = ("Soldier: Next time somebody calls you, you pick up.", SOLDIER, 3.5)
RIDE_UP = ("Soldier: Your squad is waiting in the hangar. Top deck, north side.", SOLDIER, 3.5)
CORRIDOR_LINE_ANSWERED = ("Soldier: Command hall's at the end. Relax - he doesn't bite. Usually.", SOLDIER, 4.0)
CORRIDOR_LINE_REFUSED = ("Soldier: Command hall. Don't speak until he speaks to you.", SOLDIER, 3.5)
AT_HALL_DOOR = (f"Soldier: {VILLAIN}. The scientist is here.", SOLDIER, 3.0)

HALL_GREET = [(f"{VILLAIN}: Thank you, Sergeant.", BOSS, 2.5),
              ("At the far end, a tall man in black turns away from the huge window.", W, 4.0)]
HALL_GREET_ANSWERED = [(f"{VILLAIN}: Doctor. You answered when we called. Thank you. Please - come closer.", BOSS, 5.0),
                       (f"{VILLAIN}: Nobody in this room will hurt you.", BOSS, 3.0)]
HALL_GREET_REFUSED = [(f"{VILLAIN}: Doctor. You didn't answer your phone. My men had to... improvise.", BOSS, 5.0),
                      (f"{VILLAIN}: I apologise for the floor. Come closer.", BOSS, 3.5)]
TALK_OPENING = [
    (f"{VILLAIN}: You've had a long night. Gunfire, alarms, a monster in the basement... and him.", BOSS, 5.0),
    (f"{VILLAIN}: You saw him up close, didn't you. Grifinik.", BOSS, 4.0),
    ("He says the name like something sour in his mouth.", W, 3.5),
    (f"{VILLAIN}: And still you're breathing. He spared you. That almost never happens.", BOSS, 4.5),
    (f"{VILLAIN}: Ask. I can see the questions crawling all over your face.", BOSS, 4.0),
]
CHOICE_TITLE = "Ask him (press 1, 2 or 3):"
CHOICE_SECONDS = 15.0
CHOICE_ROUNDS = 3
# 3 rounds of 3 questions: the first round shows the first three
QUESTIONS = [
    ("Who are you?", [
        (f"{VILLAIN}: Names are dangerous things, Doctor. Here, I am simply the {VILLAIN}.", BOSS, 4.5),
        (f"{VILLAIN}: My people clean up the messes nobody else will touch. The Foundation keeps monsters in cages - we make sure the cages hold.", BOSS, 6.0),
        ("He never tells you his real name. You get the feeling nobody on this platform knows it.", W, 4.0)]),
    ("Where are we?", [
        (f"{VILLAIN}: In the middle of the sea. Hundreds of kilometres from the nearest coast.", BOSS, 4.0),
        (f"{VILLAIN}: One of our facilities. We have a few like it. Out here, nobody asks questions and nobody comes knocking.", BOSS, 5.5),
        ("Outside the window, the storm throws waves against the platform's legs.", W, 3.5)]),
    ("Why am I here?", [
        (f"{VILLAIN}: Because she trusts you.", BOSS, 2.5),
        (f"{VILLAIN}: You were kind to her. Coffee, pencils, the small things. You think nobody noticed? She noticed.", BOSS, 5.0),
        (f"{VILLAIN}: In all those years, she reached out to one person. When we find her, she will run from us... not from you.", BOSS, 5.5)]),
    ("Who was the man in armor?", [
        (f"{VILLAIN}: Grifinik. He calls himself a protector. Of what, he has never said.", BOSS, 4.5),
        (f"{VILLAIN}: We were friends, once. A long time ago.", BOSS, 3.5),
        (f"{VILLAIN}: He is strong. Stronger than me... for now.", BOSS, 3.5),
        ("He smiles. It doesn't reach his eyes.", W, 3.0)]),
    ("What will happen to her?", [
        (f"{VILLAIN}: Nothing bad. Not while I'm alive.", BOSS, 3.0),
        (f"{VILLAIN}: Grifinik took her. We take her back. Simple.", BOSS, 3.5),
        ("He says it softly. Kindly. You want to believe him.", W, 3.5)]),
]
BETWEEN = {1: [("Lightning. For a second the whole sea outside is white.", W, 3.5)],
           2: [(f"{VILLAIN}: Go on. One more.", BOSS, 2.5)]}
CLOSING_A = [
    (f"{VILLAIN}: Good. Then we understand each other.", BOSS, 3.0),
    (f"{VILLAIN}: We will bring the girl home, Doctor. Back to the Foundation, where she belongs. You have my word.", BOSS, 5.5),
    ("You want to believe him. ...You do.", YOU, 3.5),
    ("He walks around the table and rests a heavy hand on your shoulder.", W, 4.0),
]
CLOSING_GLOW = ("You (thinking): ...did his hand just glow?", YOU, 3.5)
CLOSING_B = [
    (f"{VILLAIN}: She trusts you. That's why you.", BOSS, 3.5),
    (f"{VILLAIN}: Money, protection, whatever you need - it is yours. And you won't go alone.", BOSS, 4.5),
    (f"{VILLAIN}: I'm giving you six of my best. Kade leads them. Listen to him.", BOSS, 4.5),
    (f"{VILLAIN}: But first, the armory. You can't walk into the dark in a lab coat.", BOSS, 4.0),
    (f"{VILLAIN}: Sergeant - take the doctor down to the armory.", BOSS, 3.0),
    (f"Soldier: Yes, {VILLAIN}. Doctor - with me.", SOLDIER, 3.0),
]
AT_ARMORY = ("Soldier: Armory. The quartermaster will sort you out. I'll wait here.", SOLDIER, 4.0)
QM_GREET = [(f"Quartermaster: So you're the {VILLAIN}'s new scientist. Arms out.", SOLDIER, 3.5),
            ("Quartermaster: Everything on the counter is yours. Take all of it - I'm not running after you with the rest.", SOLDIER, 5.0)]
QM_STOP = "Quartermaster: Not so fast. Nobody leaves my armory half-dressed. Take everything on the counter."
QM_DONE = [("Quartermaster: There. Now you look like you might survive a week.", SOLDIER, 3.5),
           ("Quartermaster: Range is through there if you want to get a feel for them. Your squad is waiting in the hangar.", SOLDIER, 5.0)]
QM_RANGE = "Quartermaster: Targets stand back up by themselves. Shoot all you like - it's not my money."
QM_AGAIN_EARLY = "Quartermaster: Everything on the counter. All of it."
QM_AGAIN_DONE = "Quartermaster: Bring it all back in one piece. You too, preferably."
ARMORY_EXIT = ("Soldier: All set? Good. Hangar's up top - follow me.", SOLDIER, 3.5)
AT_HANGAR = ("Soldier: Your squad is inside. Good luck, doctor - I mean it.", SOLDIER, 3.5)
NOFIRE = "You (to yourself): Not here. Not with all of them watching."
SQUAD_NOFIRE = "You (to yourself): Not here. Save it for the real thing."

KADE_GREET_ANSWERED = (f"Kade: So you're the doctor. The {VILLAIN} says you're precious cargo.", SQUAD, 4.0)
KADE_GREET_REFUSED = (f"Kade: So you're the one who didn't pick up the phone. The {VILLAIN} still wants you. Lucky you.", SQUAD, 5.0)
KADE_MEET = ("Kade: These are your people now. Meet them - make it quick, the weather's getting worse.", SQUAD, 4.5)
# your squad: name, role (the prompt when you look at them), how they introduce themselves, what they say after
SQUAD_PEOPLE = [
    ("Kade", "squad leader",
     "Kade: Kade. I lead this circus. You do what I say, when I say it, and you go home breathing.",
     "Kade: Eyes front, doc. Questions later."),
    ("Mira", "medic",
     "Mira: Mira. Medic. If you get hurt, you come to me - not to the internet, not to God. Me.",
     "Mira: Drink some water. You look like you saw a ghost."),
    ("Bronn", "heavy gunner",
     "Bronn: Bronn. I carry the big gun. You carry the notebook. Fair trade.",
     "Bronn: Rain's good. Nobody hears you coming."),
    ("Teo", "radio and tech",
     "Teo: Teo - radio, drones, anything with a battery. That earpiece of yours? Mine. Say something nice into it.",
     "Teo: Channel's clear. Mostly static and Bronn singing."),
    ("Ash", "scout and sniper",
     "Ash: ...Ash. (She looks at you for a long second, then goes back to cleaning her scope.)",
     "Ash: ..."),
    ("Lukas", "rifleman",
     "Lukas: Lukas! Don't mind them, doc. First week's always the worst. Stick with me, I'll show you the ropes.",
     "Lukas: Want some gum? Helps with the flying."),
]
SQUAD_READY = [("Kade: Right. That's everyone. The chopper's on the pad.", SQUAD, 3.5),
               ("Kade: Squad - we take the lead. Wait for the doctor. Move.", SQUAD, 4.0)]
SHUTTER_LINE = ("With a groan, the big hangar door rolls up into the rain.", W, 3.5)
BANTER1 = [("Lukas: First flight with us in this weather? Don't look down. Or do - the view's great.", SQUAD, 4.5)]
BANTER2 = [("Bronn: Rain's good. Nobody hears you coming.", SQUAD, 3.5)]
BOARD_SQUAD = ("Kade: Mount up!", SQUAD, 2.5)
BOARD_INVITE = ("Kade: In you get, doc. Mind your head.", SQUAD, 3.5)
BOARDED = [("Kade drags the door shut, and the deck drops away into the rain.", W, 4.5),
           ("Lukas: Welcome to the family, doc.", SQUAD, 3.0)]
HELI_START = ("Kade: The chopper's on the pad, doc. We'll take the lead.", SQUAD, 4.5)

# ---------------------------------------------------------------------------
# The cliffhanger. After the map's flight to the abandoned city the camera dives down into a short teaser, its own
# small level: the helicopter has landed at the edge of the city, the squad jumps out, something explodes far up
# the street, the squad raises their rifles at something in the dust... cut to black, TO BE CONTINUED, back to the
# map. Continue on the map plays it again. You can look around, but not walk.
# ---------------------------------------------------------------------------
TEASER_MAP = L.MAP_DIR + "/L_CityTeaser"
TEASER_OUT = ("Kade: Out, out! Spread out - eyes on the street.", SQUAD, 2.8)
TEASER_QUIET = [("Bronn: Smells like nobody's lived here in twenty years.", SQUAD, 3.2),
                ("Mira: No birds. Not a single one.", SQUAD, 2.6)]
TEASER_BOOM = ("Far up the street a fireball rolls into the sky. The ground shakes under your boots.", W, 3.8)
TEASER_TEO = ("Teo: That was no gas line.", SQUAD, 2.3)
TEASER_CONTACT = ("Kade: Contact. Stay behind me, doc.", SQUAD, 3.0)
TEASER_ASH = ("Ash: ...Movement. Twelve o'clock.", SQUAD, 2.4)
TEASER_END = "TO BE CONTINUED"
TEASER_HELI = (150.0, -650.0)            # the helicopter, landed on an empty lot by the street (nose +x, door +y)
TEASER_PLAYER = (-450.0, -100.0)         # you, just out of it
TEASER_LOOK_YAW = -20.0                  # looking up the street, the helicopter on your left
TEASER_BLAST = (8300.0, -300.0, 0.0)     # far up the street, in the square at its end
TEASER_THREAT = (2600.0, -150.0, 100.0)  # in the dust: what the squad aims at
# where the squad runs to after jumping out (in front of you, Kade closest; the same order as SQUAD_PEOPLE)
TEASER_SPOTS = [(-150.0, -70.0), (-250.0, 300.0), (200.0, -330.0), (120.0, 160.0), (480.0, 320.0), (380.0, -120.0)]
SMOKE_PUFFS = 10                         # the smoke column after the explosion
DUST_PUFFS = 11                          # the dust rolling down the street
FIRE_LUMENS = 2500000.0
# the fireball's glow by day: with more than this it is only a white hole in the picture
FIRES = (("MI_Fire", (1.0, 0.33, 0.05), 4.0), ("MI_FireCore", (1.0, 0.7, 0.3), 6.0))
EYE_LUMENS = 1500.0

# the six squad members: following offsets (cm to the right, cm behind the player)
FOLLOW = [(-80.0, 170.0), (-125.0, 330.0), (-60.0, 480.0), (125.0, 330.0), (110.0, 520.0), (90.0, 190.0)]
SQUAD_TOPIC = 20      # BP_TalkPoint topics: 20..25 the squad, 30 the helicopter door, 40 the quartermaster
HELI_TOPIC = 30
QM_TOPIC = 40

# armory items (build_gameplay.py ITEMS ids) and what you think when you take them
GEAR_MESHES = {   # ArtSource/Items: mesh, place, rotation (roll, pitch, yaw); the guns lie on their side
    "vest": ("SM_Vest", (0, 0, -0.5)), "earpiece": ("SM_Earpiece", (0, 0, -0.5)),
    "flashlight": ("SM_Flashlight", (0, 0, -0.5)), "magazines": ("SM_Magazine_Pistol", (0, 0, -0.5)),
    "sidearm": ("SM_Pistol_Faction", (0, 0, 1.2), (90, 0, 0)), "rifle": ("SM_Rifle_Compact", (0, 0, 1.6), (90, 0, 0))}
GEAR = [
    (13, "vest", "You: A field vest, grey with a red stripe. Your lab coat goes on a hook. So many pockets.",
     (52, 36, 8), "MI_GearKit", "cube"),
    (14, "earpiece", "You: A radio earpiece. It hisses quietly in your ear, like the sea outside.",
     (6, 4, 4), "MI_Black", "sphere"),
    (15, "flashlight", "You: A heavy flashlight. [F] turns it on and off.",
     (26, 6, 6), "MI_Black", "cylinder"),
    (16, "sidearm", "You: A pistol, heavier than the guard's. Right mouse aims, left fires, [R] reloads.",
     (22, 4, 13), "MI_Black", "cube"),
    (17, "magazines", "You: Two spare magazines for the pistol.",
     (11, 8, 4), "MI_Black", "cube"),
    (18, "rifle", "You: A compact rifle. [X] or the mouse wheel switches between the guns.",
     (72, 6, 11), "MI_Black", "cube"),
]

EVENTS = ("Begin", "Intro", "Landed", "GreetEscorts", "TrainingBark", "TowerLine", "LiftRide", "GuideArrived", "HallEnter",
          "StartTalk", "Answer", "AfterAnswer", "Closing", "ArmoryEnter", "ArmoryDone", "ArmoryExit", "HangarIntro",
          "SquadReady", "BoardSquad", "Board", "Lightning", "StartHall", "StartArmory", "StartSquad", "StartHeli",
          "QMTalk", "Banter1", "Banter2", "PilotHurry")


def snd(name):
    return f"{BO_AUDIO}/{name}.{name}"


def say(text, col, secs):
    assert '"' not in text and "@" not in text, text
    return f'(@SayLine "{text}" "{col}" {secs})'


def wait(secs):
    return f"(Utilities|FlowControl|Delay {secs})"


def talk(lines, gap=0.4):
    out = []
    for text, col, secs in lines:
        out.append(say(text, col, secs))
        out.append(wait(secs + gap))
    return "\n  ".join(out)


def sfx(name, volume=1.0):
    return f'(Audio|PlaySound2D :Sound "{snd(name)}" :VolumeMultiplier {volume})'


def hud_call(fn, args):
    return f"""
  (bind hud (Utilities|Casting|CastToBP_BreakoutHUD (HUD|GetHUD (Game|GetPlayerController 0)))
    (:then
      (@BP_BreakoutHUD.{fn} :self hud {args}))
    (:CastFailed))"""


def V(x, y, z):
    return vec(x, y, z)


def mat_path(name):
    return f"{L.MAT_DIR}/{name}.{name}"


def bo_bp(name):
    return unreal.load_asset(f"{BO_BP}/{name}")


def bo_class(name):
    b = bo_bp(name)
    if not b:
        raise RuntimeError(f"{BO_BP}/{name} is missing: run build_gameplay first")
    return b.generated_class()

# ---------------------------------------------------------------------------
# Phase 1: materials and Blueprint assets
# ---------------------------------------------------------------------------

def make_mi(name, parent, vectors, scalars=None):
    """A material instance; one that is there already only gets the new values (and is saved)."""
    there = L.EAL.does_asset_exist(f"{L.MAT_DIR}/{name}")
    mi = (unreal.load_asset(f"{L.MAT_DIR}/{name}") if there else
          L.asset_tools().create_asset(name, L.MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()))
    mi.set_editor_property("parent", unreal.load_asset(parent) if isinstance(parent, str) else parent)
    mel = unreal.MaterialEditingLibrary
    for p, (r, g, b) in vectors.items():
        mel.set_material_instance_vector_parameter_value(mi, p, unreal.LinearColor(r, g, b, 1.0))
    for p, v in (scalars or {}).items():
        mel.set_material_instance_scalar_parameter_value(mi, p, v)
    mel.update_material_instance(mi)
    if there:
        L.EAL.save_loaded_asset(mi, only_if_is_dirty=False)
    return mi


def new_material(name):
    return L.asset_tools().create_asset(name, L.MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())


def rain_material():
    """Rain streaks: unlit, faint; the material leaves out every streak under a roof, wherever you stand, and every one
    close to your eyes (gone at 1.5 m, fully there at 3.5 m: near ones looked like white sticks)."""
    mel = unreal.MaterialEditingLibrary
    r = unreal.load_asset(mat_path("M_Rain")) if L.EAL.does_asset_exist(mat_path("M_Rain")) else None
    if r:   # already there: only its nodes are made again
        mel.delete_all_material_expressions(r)
    else:
        r = new_material("M_Rain")
    r.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    r.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    # the streaks are instances of one mesh; without this 5.9 draws them with the plain gray material
    r.set_editor_property("used_with_instanced_static_meshes", True)
    rc = mel.create_material_expression(r, unreal.MaterialExpressionConstant3Vector, -400, 0)
    rc.set_editor_property("constant", unreal.LinearColor(0.5, 0.56, 0.65, 1.0))
    rp = mel.create_material_expression(r, unreal.MaterialExpressionWorldPosition, -700, 200)
    ro = mel.create_material_expression(r, unreal.MaterialExpressionCustom, -400, 200)
    dry = "".join(f"wet *= 1.0 - step({x0 - 10.0}, P.x) * step(P.x, {x1 + 10.0}) * step({y0 - 10.0}, P.y) * step(P.y, {y1 + 10.0}) "
                  f"* step(P.z, {top});\n" for (x0, y0, x1, y1), top in ((TOWER, 520.0), (HANGAR, 620.0)))
    pin = unreal.CustomInput()
    pin.set_editor_property("input_name", "P")
    rd = mel.create_material_expression(r, unreal.MaterialExpressionPixelDepth, -700, 400)
    depth = unreal.CustomInput()
    depth.set_editor_property("input_name", "D")
    for k, v in (("code", f"float wet = 1.0;\n{dry}return 0.2 * wet * smoothstep(150.0, 350.0, D);"),
                 ("description", "Dry under the roofs, none close to the eyes"),
                 ("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1), ("inputs", [pin, depth])):
        ro.set_editor_property(k, v)
    mel.connect_material_expressions(rp, "", ro, "P")
    mel.connect_material_expressions(rd, "", ro, "D")
    mel.connect_material_property(rc, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(ro, "", unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(r)


def build_materials():
    L.ensure_dir(L.MAT_DIR)
    grid = "/Game/LevelPrototyping/Materials/M_PrototypeGrid"
    flat = "/Game/LevelPrototyping/Materials/M_FlatCol"
    mel = unreal.MaterialEditingLibrary
    make_mi("MI_Deck", grid, {"SurfaceColor": (0.075, 0.08, 0.075), "TopSurfaceColor": (0.085, 0.09, 0.085),
                              "GridColor": (0.16, 0.15, 0.08), "TopGridColor": (0.16, 0.15, 0.08)}, {"Grid Size": 200.0})
    make_mi("MI_Hull", grid, {"SurfaceColor": (0.11, 0.07, 0.05), "TopSurfaceColor": (0.11, 0.07, 0.05)}, {"Grid Size": 150.0})
    make_mi("MI_InWall", grid, {"SurfaceColor": (0.24, 0.25, 0.26), "TopSurfaceColor": (0.24, 0.25, 0.26)})
    make_mi("MI_InFloor", grid, {"SurfaceColor": (0.07, 0.07, 0.075), "TopSurfaceColor": (0.08, 0.08, 0.085)})
    make_mi("MI_HallWall", grid, {"SurfaceColor": (0.05, 0.05, 0.055), "TopSurfaceColor": (0.05, 0.05, 0.055),
                                  "GridColor": (0.2, 0.02, 0.02), "TopGridColor": (0.2, 0.02, 0.02)}, {"Grid Size": 100.0})
    make_mi("MI_Shutter", grid, {"SurfaceColor": (0.2, 0.22, 0.2), "TopSurfaceColor": (0.2, 0.22, 0.2)}, {"Grid Size": 40.0})
    make_mi("MI_Concrete", grid, {"SurfaceColor": (0.3, 0.28, 0.25), "TopSurfaceColor": (0.3, 0.28, 0.25),
                                  "GridColor": (0.22, 0.21, 0.19), "TopGridColor": (0.22, 0.21, 0.19)}, {"Grid Size": 400.0})
    make_mi("MI_Asphalt", grid, {"SurfaceColor": (0.055, 0.055, 0.06), "TopSurfaceColor": (0.055, 0.055, 0.06),
                                 "GridColor": (0.07, 0.07, 0.075), "TopGridColor": (0.07, 0.07, 0.075)}, {"Grid Size": 400.0})
    make_mi("MI_RuinWall", grid, {"SurfaceColor": (0.27, 0.26, 0.24), "TopSurfaceColor": (0.27, 0.26, 0.24),
                                  "GridColor": (0.2, 0.19, 0.18), "TopGridColor": (0.2, 0.19, 0.18)}, {"Grid Size": 300.0})
    colours = {
        "MI_Steel": (0.16, 0.17, 0.18), "MI_Rail": (0.7, 0.5, 0.02), "MI_Black": (0.012, 0.012, 0.014),
        "MI_White": (0.8, 0.8, 0.78), "MI_Ceil": (0.05, 0.05, 0.055), "MI_HeliBody": (0.07, 0.085, 0.07),
        "MI_ContRed": (0.25, 0.04, 0.03), "MI_ContBlue": (0.03, 0.08, 0.2), "MI_ContGreen": (0.05, 0.16, 0.08),
        "MI_ContGrey": (0.2, 0.2, 0.21), "MI_Carpet": (0.22, 0.01, 0.015), "MI_Table": (0.08, 0.045, 0.025),
        "MI_Paper": (0.62, 0.6, 0.5), "MI_Crate": (0.22, 0.17, 0.08), "MI_GearKit": (0.16, 0.16, 0.17),
        "MI_Red": (0.5, 0.02, 0.025), "MI_Target": (0.75, 0.72, 0.6), "MI_Sand": (0.3, 0.25, 0.15),
        "MI_Pad": (0.03, 0.035, 0.035), "MI_LiftFloor": (0.3, 0.3, 0.32),
        # the abandoned city (the teaser)
        "MI_Burnt": (0.03, 0.026, 0.022), "MI_Rust": (0.2, 0.075, 0.03), "MI_Rubble": (0.24, 0.22, 0.19),
        "MI_Paint": (0.42, 0.4, 0.34), "MI_RuinDark": (0.045, 0.045, 0.047),
    }
    for n, c in colours.items():
        make_mi(n, flat, {"Base Color": c})
    # glow (unlit, emissive Color x Glow): lamps, helipad lights
    g = new_material("M_OffGlow")
    g.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    col = mel.create_material_expression(g, unreal.MaterialExpressionVectorParameter, -500, 0)
    col.set_editor_property("parameter_name", "Color")
    col.set_editor_property("default_value", unreal.LinearColor(1.0, 0.9, 0.7, 1.0))
    glow = mel.create_material_expression(g, unreal.MaterialExpressionScalarParameter, -500, 200)
    glow.set_editor_property("parameter_name", "Glow")
    glow.set_editor_property("default_value", 6.0)
    mul = mel.create_material_expression(g, unreal.MaterialExpressionMultiply, -250, 100)
    mel.connect_material_expressions(col, "", mul, "A")
    mel.connect_material_expressions(glow, "", mul, "B")
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(g)
    for n, c, k in (("MI_LampWarm", (1.0, 0.8, 0.55), 6.0), ("MI_LampCold", (0.75, 0.85, 1.0), 6.0),
                    ("MI_LampGreen", (0.1, 1.0, 0.25), 8.0), ("MI_LampRed", (1.0, 0.08, 0.05), 8.0),
                    *FIRES,
                    ("MI_EyeRed", (1.0, 0.04, 0.02), 90.0)):
        make_mi(n, mat_path("M_OffGlow"), {"Color": c}, {"Glow": k})
    # smoke and dust: translucent, lit, the edges fade out (so a ball of it doesn't look like a ball)
    for n, c, op in (("M_Smoke", (0.04, 0.037, 0.035), 0.9), ("M_Dust", (0.2, 0.17, 0.14), 0.88)):
        m = new_material(n)
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        base = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, 0)
        base.set_editor_property("constant", unreal.LinearColor(c[0], c[1], c[2], 1.0))
        fres = mel.create_material_expression(m, unreal.MaterialExpressionFresnel, -700, 250)
        fres.set_editor_property("exponent", 1.6)
        inv = mel.create_material_expression(m, unreal.MaterialExpressionOneMinus, -500, 250)
        k = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 400)
        k.set_editor_property("r", op)
        mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 300)
        mel.connect_material_expressions(fres, "", inv, "")
        mel.connect_material_expressions(inv, "", mul, "A")
        mel.connect_material_expressions(k, "", mul, "B")
        mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_OPACITY)
        mel.recompile_material(m)
    # glass: translucent, a little blue
    m = new_material("M_OffGlass")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    base = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
    base.set_editor_property("constant", unreal.LinearColor(0.35, 0.45, 0.55, 1.0))
    op = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 200)
    op.set_editor_property("r", 0.14)
    rough = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 300)
    rough.set_editor_property("r", 0.05)
    mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    # the sea: near-black water that shines when the lights (and the lightning) hit it
    s = new_material("M_Sea")
    sb = mel.create_material_expression(s, unreal.MaterialExpressionConstant3Vector, -400, 0)
    sb.set_editor_property("constant", unreal.LinearColor(0.004, 0.009, 0.014, 1.0))
    sr = mel.create_material_expression(s, unreal.MaterialExpressionConstant, -400, 200)
    sr.set_editor_property("r", 0.12)
    ss = mel.create_material_expression(s, unreal.MaterialExpressionConstant, -400, 300)
    ss.set_editor_property("r", 0.9)
    mel.connect_material_property(sb, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(sr, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(ss, "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(s)
    rain_material()
    # the people: the template mannequins, tinted. Elite guard: black with a gold spark. The villain: black and
    # deep red. The squad: the faction's charcoal and crimson with small differences each (and their own logo colour).
    mm = "/Game/Characters/Mannequins/Materials/Manny"
    bodies = {
        "Elite": ((0.012, 0.012, 0.014), (0.03, 0.028, 0.03), (1.0, 0.7, 0.15)),
        "Villain": ((0.008, 0.007, 0.008), (0.09, 0.004, 0.008), (1.0, 0.05, 0.03)),
        "Kade": ((0.04, 0.04, 0.045), (0.2, 0.03, 0.02), (1.0, 0.45, 0.05)),
        "Mira": ((0.05, 0.05, 0.055), (0.24, 0.02, 0.03), (0.9, 0.95, 0.9)),
        "Bronn": ((0.05, 0.04, 0.03), (0.3, 0.015, 0.015), (1.0, 0.1, 0.05)),
        "Teo": ((0.035, 0.04, 0.05), (0.2, 0.02, 0.04), (0.2, 0.8, 1.0)),
        "Ash": ((0.035, 0.045, 0.035), (0.14, 0.02, 0.02), (0.3, 1.0, 0.3)),
        "Lukas": ((0.06, 0.055, 0.045), (0.26, 0.03, 0.02), (1.0, 0.85, 0.2)),
        "Squaddie": ((0.04, 0.04, 0.045), (0.28, 0.012, 0.02), (0.9, 0.05, 0.03)),
    }
    for grp, (c1, c2, logo) in bodies.items():
        make_mi(f"MI_Body_{grp}_A", f"{mm}/MI_Manny_01_New", {"Paint Tint": c1, "LogoTint": logo})
        make_mi(f"MI_Body_{grp}_B", f"{mm}/MI_Manny_02_New", {"Paint Tint": c2, "LogoTint": logo})
    L.save_dir(L.MAT_DIR)


def build_teaser_assets(sa_c, pl_c, heli_c):
    """BP_CityTeaser: the cliffhanger's director, with the explosion (fireballs, a flash, a smoke column) and the
    dust rolling down the street (and what hides in it) as its own components."""
    Actor = unreal.Actor.static_class()
    t = L.create_bp("BP_CityTeaser", Actor)
    L.add_comp(t, unreal.SceneComponent, "Root")
    L.add_comp(t, unreal.BillboardComponent, "Icon")
    tiny = (1, 1, 1)   # (the puffs start invisible; the script sizes them)
    blast = L.add_comp(t, unreal.SceneComponent, "Blast")
    for n, m in (("Fire0", "MI_FireCore"), ("Fire1", "MI_Fire"), ("Fire2", "MI_Fire")):
        cube_comp(t, n, (0, 0, 0), tiny, m, parent=blast, shape=L.SPHERE, collision="NoCollision")
    fl = L.add_comp(blast, unreal.PointLightComponent, "FireLight")
    L.set_props(fl, intensity_units=unreal.LightUnits.LUMENS)
    L.set_props(fl, relative_location=vec(0, 0, 500), intensity=0.0, attenuation_radius=30000.0, cast_shadows=False,
                light_color=unreal.Color(r=255, g=140, b=50, a=255))
    for i in range(SMOKE_PUFFS):
        cube_comp(t, f"Smoke{i}", (0, 0, 0), tiny, "M_Smoke", parent=blast, shape=L.SPHERE, collision="NoCollision")
    dust = L.add_comp(t, unreal.SceneComponent, "DustRoot")
    for j in range(DUST_PUFFS):
        cube_comp(t, f"Dust{j}", (0, 0, 0), tiny, "M_Dust", parent=dust, shape=L.SPHERE, collision="NoCollision")
    # two red points, low in the dust, for a second
    for n, y in (("EyeL", -14.0), ("EyeR", 14.0)):
        e = cube_comp(t, n, (0, y, 70), (12, 12, 9), "MI_EyeRed", parent=dust, shape=L.SPHERE, collision="NoCollision")
        L.set_props(e, visible=False)
    el = L.add_comp(dust, unreal.PointLightComponent, "EyeLight")
    L.set_props(el, intensity_units=unreal.LightUnits.LUMENS)
    L.set_props(el, relative_location=vec(-30, 0, 70), intensity=0.0, attenuation_radius=260.0, cast_shadows=False,
                light_color=unreal.Color(r=255, g=20, b=10, a=255))
    for n, ty in (("Heli", heli_c), ("Threat", Actor), ("BlastSpot", Actor)):
        L.add_var(t, n, ty, editable=True)
    L.add_var(t, "Squad", sa_c, array=True, editable=True)
    L.add_var(t, "Slung", Actor, array=True, editable=True)
    for n, ty in (("Pl", pl_c), ("bReady", "bool"), ("T0", "float"), ("bBoom", "bool"), ("BoomAt", "float"),
                  ("bDust", "bool"), ("DustAt", "float"), ("bTurn", "bool"), ("bEyes", "bool"), ("EyesAt", "float"),
                  ("bCut", "bool"), ("WindAudio", unreal.AudioComponent.static_class()),
                  ("RotorAudio", unreal.AudioComponent.static_class())):
        L.add_var(t, n, ty)
    for n, ins in (("SayLine", [("Text", "string"), ("Color", "LinearColor"), ("Duration", "float")]),
                   ("BigText", [("Text", "string"), ("Duration", "float")]),
                   ("Fade", [("FromAlpha", "float"), ("ToAlpha", "float"), ("Duration", "float")]),
                   ("Cinematic", [("On", "bool")]), ("PlayerFreeze", [("On", "bool")]),
                   ("Boom", []), ("Raise", []), ("FxTick", [("DeltaSeconds", "float")])):
        L.add_fn(t, n, ins, [])
    L.add_event(t, "Begin")
    L.compile_bp(t)


# the rings of a target: name, how far in front of the board's middle, diameter, colour
TARGET_RINGS = (("Ring", 2.0, 50, "MI_Red"), ("Ring2", 2.4, 36, "MI_Target"), ("Ring3", 2.8, 22, "MI_Red"),
                ("Ring4", 3.2, 8, "MI_Target"))


def cube_comp(owner, name, loc, size, material, parent=None, shape=L.CUBE, rot=(0, 0, 0), collision=None):
    """A static mesh part of a Blueprint, size in cm (basic shapes are 100 cm)."""
    if parent is None:
        c = L.mesh_comp(owner, name, shape, loc=loc, scale=(size[0] / 100, size[1] / 100, size[2] / 100), rot=rot,
                        material=mat_path(material) if material else None, collision=collision)
        return c
    c = L.add_comp(parent, unreal.StaticMeshComponent, name)
    L.set_props(c, static_mesh=unreal.load_asset(shape), relative_location=vec(*loc),
                relative_scale3d=vec(size[0] / 100, size[1] / 100, size[2] / 100),
                relative_rotation=unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    if material:
        c.set_material(0, unreal.load_asset(mat_path(material)))
    if collision:
        c.set_collision_profile_name(collision)
    return c


def assets_phase():
    L.open_blank_map()
    L.wipe_dir(L.BP_DIR)
    L.wipe_dir(L.MAT_DIR)
    L.ensure_dir(L.BP_DIR)
    build_materials()
    Actor = unreal.Actor.static_class()
    sa_c = bo_class("BP_StoryActor")
    inter_c = bo_class("BP_Interactable")
    door_c = bo_class("BP_Door")
    tp_c = bo_class("BP_TalkPoint")
    pl_c = bo_class("BP_BreakoutPlayer")

    # ---- the helicopter: the model made in Blender (import_helicopter.py): a cabin you can see into (its door slid
    # open on the right side), benches, rotors, nav lights in its texture. Without the imported meshes: the gray box
    # (cabin, nose, tail, skids, rotors), with the same cabin floor, walls and door gap.
    h = L.create_bp("BP_OffshoreHeli", Actor)
    L.add_comp(h, unreal.SceneComponent, "Root")
    if not L.real_heli_parts(h, door_open=True):
        body, glass = "MI_HeliBody", "M_OffGlass"
        for n, loc, size in (("Floor", (0, 0, 50), (460, 220, 10)), ("Roof", (0, 0, 265), (460, 220, 10)),
                             ("WallL", (0, -110, 157), (460, 8, 210)), ("WallRFront", (145, 110, 157), (170, 8, 210)),
                             ("WallRBack", (-170, 110, 157), (120, 8, 210)), ("WallBack", (-230, 0, 157), (8, 220, 210)),
                             ("Nose", (320, 0, 110), (180, 210, 110)), ("Tail", (-560, 0, 220), (660, 45, 50)),
                             ("Fin", (-860, 0, 330), (80, 12, 160)), ("Mast", (0, 0, 290), (30, 30, 50)),
                             ("SkidL", (0, -130, 10), (480, 12, 12)), ("SkidR", (0, 130, 10), (480, 12, 12)),
                             ("StrutLF", (120, -125, 32), (12, 12, 45)), ("StrutLB", (-120, -125, 32), (12, 12, 45)),
                             ("StrutRF", (120, 125, 32), (12, 12, 45)), ("StrutRB", (-120, 125, 32), (12, 12, 45)),
                             ("BenchL", (-20, -78, 90), (360, 44, 10)), ("BenchR", (-170, 78, 90), (110, 44, 10))):
            cube_comp(h, n, loc, size, "MI_Black" if n.startswith(("Skid", "Strut", "Bench", "Mast")) else body)
        cube_comp(h, "Windshield", (320, 0, 215), (170, 200, 100), glass, collision="NoCollision")
        cube_comp(h, "WindowL", (0, -114, 190), (300, 4, 70), glass, collision="NoCollision")
        rotor = L.add_comp(h, unreal.SceneComponent, "Rotor")
        L.set_props(rotor, relative_location=vec(*L.HELI_ROTOR_AT))
        for n, yaw in (("BladeA", 0.0), ("BladeB", 90.0)):
            cube_comp(h, n, (0, 0, 0), (1100, 30, 4), "MI_Black", parent=rotor, rot=(0, 0, yaw), collision="NoCollision")
        tail_rotor = L.add_comp(h, unreal.SceneComponent, "TailRotor")
        L.set_props(tail_rotor, relative_location=vec(*L.HELI_TAIL_ROTOR_AT))
        cube_comp(h, "TailBlade", (0, 0, 0), (160, 4, 15), "MI_Black", parent=tail_rotor, collision="NoCollision")
        for n, loc, m in (("NavRed", (240, -110, 150), "MI_LampRed"), ("NavGreen", (240, 110, 150), "MI_LampGreen")):
            cube_comp(h, n, loc, (8, 8, 8), m, shape=L.SPHERE, collision="NoCollision")
    lamp = L.add_comp(h, unreal.SpotLightComponent, "Searchlight")
    L.set_props(lamp, relative_location=vec(*L.HELI_SEARCHLIGHT_AT), relative_rotation=unreal.Rotator(roll=0.0, pitch=-35.0, yaw=0.0),
                intensity_units=unreal.LightUnits.LUMENS)
    L.set_props(lamp, intensity=60000.0, attenuation_radius=4000.0, outer_cone_angle=26.0,
                light_color=unreal.Color(r=255, g=245, b=225, a=255))
    cab = L.add_comp(h, unreal.PointLightComponent, "CabinLight")
    L.set_props(cab, relative_location=vec(0, 0, 240), intensity_units=unreal.LightUnits.LUMENS)
    L.set_props(cab, intensity=700.0, attenuation_radius=420.0, light_color=unreal.Color(r=255, g=70, b=50, a=255),
                cast_shadows=False)
    L.add_var(h, "RotorSpeed", "float", editable=True)
    L.compile_bp(h)
    L.set_defaults(h, {"RotorSpeed": 260.0})
    heli_c = h.generated_class()

    # ---- pop-up target for the firing range (falls back when shot, stands up again)
    t = L.create_bp("BP_RangeTarget", inter_c)
    for n, ty in (("bDown", "bool"), ("DownAt", "float"), ("Tilt", "float"), ("Hits", "int")):
        L.add_var(t, n, ty)
    L.add_fn(t, "OnShot")   # override
    cube_comp(t, "Post", (0, 0, 35), (8, 8, 70), "MI_Black")   # (up to the board)
    pivot = L.add_comp(t, unreal.SceneComponent, "Pivot")
    L.set_props(pivot, relative_location=vec(0, 0, 60))
    cube_comp(t, "Board", (0, 0, 55), (4, 60, 90), "MI_Target", parent=pivot)
    for n, x, size, m in TARGET_RINGS:   # thin round plates, one on the other
        cube_comp(t, n, (x, 0, 62), (size, size, 1), m, parent=pivot, shape=L.CYLINDER, rot=(0, 90, 0),
                  collision="NoCollision")
    L.compile_bp(t)
    L.set_defaults(t, {"Prompt": ""})

    # ---- rain: streaks in a block around the player (3 x 3 tiles, two layers so the fall loops seamlessly)
    r = L.create_bp("BP_Rain", Actor)
    L.add_comp(r, unreal.SceneComponent, "Root")
    drops = L.add_comp(r, unreal.InstancedStaticMeshComponent, "Drops")
    L.set_props(drops, static_mesh=unreal.load_asset(L.CUBE), cast_shadow=False)
    drops.set_material(0, unreal.load_asset(mat_path("M_Rain")))
    drops.set_collision_profile_name("NoCollision")
    for n, ty in (("TileSize", "float"), ("Period", "float"), ("PerTile", "int"), ("Fall", "float"),
                  ("FallSpeed", "float"), ("DryBelowZ", "float"), ("bDry", "bool")):
        L.add_var(r, n, ty, editable=True)
    for n in ("DryMin", "DryMax", "Seeds"):
        L.add_var(r, n, "Vector", array=True, editable=True)
    L.compile_bp(r)
    L.set_defaults(r, {"TileSize": 700.0, "Period": 600.0, "PerTile": 210, "FallSpeed": 1500.0, "DryBelowZ": -500.0})

    build_teaser_assets(sa_c, pl_c, heli_c)

    # ---- the director
    d = L.create_bp("BP_OffshoreDirector", Actor)
    for n, ty in (("Heli", heli_c), ("HeliDoorPoint", Actor), ("EscortA", sa_c), ("EscortB", sa_c), ("Villain", sa_c),
                  ("Instructor", sa_c), ("Quartermaster", sa_c), ("ShootTarget", Actor), ("HallFace", Actor),
                  ("HallDoor", door_c), ("ArmoryDoor", door_c), ("HangarDoor", door_c), ("ArmoryBlock", Actor),
                  ("Shutter", Actor), ("Sea", Actor), ("DebugStart", "int"), ("PhoneOverride", "int"),
                  ("HeliPad", "Vector"), ("HeliFrom", "Vector"), ("HeliFromYaw", "float"), ("HeliExit", "Vector"),
                  ("HeliExitYaw", "float"), ("SeatLocal", "Vector"), ("PlayerSeat", "Vector"), ("KadeSeat", "Vector"),
                  ("TrainCenter", "Vector"), ("SeaFlashSpot", "Vector"), ("DeckFlashSpot", "Vector"),
                  ("ArmoryMin", "Vector"), ("ArmoryMax", "Vector"), ("RangeMin", "Vector"), ("RangeMax", "Vector"),
                  ("HallMin", "Vector"), ("HallMax", "Vector"), ("TowerMin", "Vector"), ("TowerMax", "Vector"),
                  ("HangarMin", "Vector"), ("HangarMax", "Vector"), ("EscortBPost", "Vector"), ("HallAsideSpot", "Vector"),
                  ("ArmorySpot", "Vector"), ("HangarAsideSpot", "Vector")):
        L.add_var(d, n, ty, editable=True)
    for n, ty in (("Elites", sa_c), ("Trainees", sa_c), ("Shooters", sa_c), ("Squad", sa_c), ("ArmoryItems", Actor)):
        L.add_var(d, n, ty, array=True, editable=True)
    for n in ("RouteDeck", "RouteCorridor", "HallAside", "RouteArmory", "RouteToLift", "RouteHangar", "HangarAside",
              "StartSpots", "SquadHeliSpots", "VillainBack", "TmpRoute"):
        L.add_var(d, n, "Vector", array=True, editable=True)
    L.add_var(d, "StartYaws", "float", array=True, editable=True)
    for n in ("QuestionTexts", "SquadIntro", "SquadAgain"):
        L.add_var(d, n, "string", array=True, editable=True)
    for n in ("SquadIntroDur", "FollowSide", "FollowBack"):
        L.add_var(d, n, "float", array=True, editable=True)
    for n in ("ChoiceSlots", "Asked", "ChoiceLog", "Met"):
        L.add_var(d, n, "int", array=True)
    for n, ty in (("Pl", pl_c), ("bReady", "bool"), ("Stage", "int"), ("bRefused", "bool"), ("bLanding", "bool"),
                  ("LandT", "float"), ("bLanded", "bool"), ("LandedAt", "float"), ("bPilotHurried", "bool"),
                  ("bHeliLeaving", "bool"), ("LeaveT", "float"), ("bRotorOn", "bool"), ("bGuiding", "bool"),
                  ("bDeckLine1", "bool"), ("bDeckLine2", "bool"), ("bLiftWaiting", "bool"), ("LiftDZ", "float"),
                  ("bRiderB", "bool"), ("bLine", "bool"), ("bLineB", "bool"), ("bToldLine", "bool"), ("Rides", "int"), ("bInHall", "bool"), ("bGreetDone", "bool"),
                  ("bChoosing", "bool"), ("ChoiceDeadline", "float"), ("ChoiceRound", "int"), ("LastQuestion", "int"),
                  ("ChoiceA", "string"), ("ChoiceB", "string"), ("ChoiceC", "string"), ("bTalkDone", "bool"),
                  ("bArmoryEntered", "bool"), ("bBlockOn", "bool"), ("bArmoryDone", "bool"), ("NextQMLine", "float"),
                  ("bRangeSaid", "bool"), ("BusyUntil", "float"), ("bSquadFollowing", "bool"), ("CatchUps", "int"),
                  ("bBanter1", "bool"), ("bBanter2", "bool"), ("bCanBoard", "bool"), ("bShutterOpening", "bool"),
                  ("NextThunder", "float"), ("Flashes", "int"), ("NextShot", "float"), ("SeaZ", "float"),
                  ("QMStops", "int"), ("ShutterT", "float"),
                  ("RainAudio", unreal.AudioComponent.static_class()), ("WindAudio", unreal.AudioComponent.static_class()),
                  ("SeaAudio", unreal.AudioComponent.static_class()), ("RotorAudio", unreal.AudioComponent.static_class()),
                  ("HumAudio", unreal.AudioComponent.static_class())):
        L.add_var(d, n, ty)
    fns = [("SayLine", [("Text", "string"), ("Color", "LinearColor"), ("Duration", "float")], []),
           ("Objective", [("Text", "string")], []), ("BigText", [("Text", "string"), ("Duration", "float")], []),
           ("Fade", [("FromAlpha", "float"), ("ToAlpha", "float"), ("Duration", "float")], []),
           ("Cinematic", [("On", "bool")], []), ("PlayerFreeze", [("On", "bool")], []), ("Flinch", [], []),
           ("Shake", [], []), ("SetupWorld", [], []), ("EscortStyle", [], []),
           ("PlacePlayer", [("Loc", "Vector"), ("Yaw", "float")], []),
           ("GuideGo", [("Route", ("array", "Vector")), ("Speed", "float")], []), ("ShiftLift", [], []),
           ("LineGo", [("Route", ("array", "Vector")), ("Both", "bool")], []), ("LineEnd", [], []), ("LineTick", [], []),
           ("AfterLift", [], []), ("HeliOnPad", [("On", "bool")], []), ("GiveGear", [], []),
           ("InRect", [("P", "Vector"), ("Min", "Vector"), ("Max", "Vector")], [("In", "bool")]),
           ("AllGear", [], [("All", "bool")]),
           ("PickChoice", [("N", "int")], []), ("ShowChoices", [], []), ("ClearChoices", [], []),
           ("MeetMember", [("I", "int")], []), ("SquadFollow", [], []), ("OpenShutterNow", [], []),
           ("LandTick", [("DeltaSeconds", "float")], []), ("HeliLeaveTick", [("DeltaSeconds", "float")], []),
           ("GuideTick", [], []), ("OutTick", [], []), ("DeckTick", [], []), ("LiftTick", [], []),
           ("HallTick", [], []), ("ArmoryTick", [], []), ("RangeTick", [], []), ("HangarTick", [], []),
           ("ChoiceTick", [], []), ("TopicTick", [], []), ("SquadTick", [], []), ("CatchUpTick", [], []),
           ("WeatherTick", [("DeltaSeconds", "float")], []), ("ShutterTick", [("DeltaSeconds", "float")], []),
           ("TrainTick", [], [])]
    for n, ins, outs in fns:
        L.add_fn(d, n, ins, outs)
    for ev in EVENTS:
        L.add_event(d, ev)
    L.add_comp(d, unreal.BillboardComponent, "Icon")
    # lightning: one big light out at sea (seen through the hall's window too) and one over the deck
    for n, radius in (("SeaFlash", 30000.0), ("DeckFlash", 9000.0), ("VillainGlow", 320.0)):
        lc = L.add_comp(d, unreal.PointLightComponent, n)
        L.set_props(lc, intensity_units=unreal.LightUnits.LUMENS)
        L.set_props(lc, intensity=0.0, attenuation_radius=radius, cast_shadows=False,
                    light_color=unreal.Color(r=255, g=30, b=20, a=255) if n == "VillainGlow" else unreal.Color(r=200, g=215, b=255, a=255))
    L.compile_bp(d)
    L.set_defaults(d, {
        "QuestionTexts": [q for q, _l in QUESTIONS],
        "SquadIntro": [p[2] for p in SQUAD_PEOPLE], "SquadAgain": [p[3] for p in SQUAD_PEOPLE],
        "SquadIntroDur": [max(3.0, min(6.0, len(p[2]) / 17.0)) for p in SQUAD_PEOPLE],
        "FollowSide": [f[0] for f in FOLLOW], "FollowBack": [f[1] for f in FOLLOW],
    })
    L.save_dir(L.ROOT)
    log("assets phase done")

# ---------------------------------------------------------------------------
# Phase 2: graphs
# ---------------------------------------------------------------------------

def answer_branches():
    """if/elif chain over LastQuestion: his answer, then AfterAnswer."""
    last = len(QUESTIONS) - 1
    code = f"(else\n  {talk(QUESTIONS[last][1])}\n  (@AfterAnswer))"
    for idx in range(last - 1, 0, -1):
        code = f"(elif (== (@GetLastQuestion) {idx})\n  {talk(QUESTIONS[idx][1])}\n  (@AfterAnswer)\n  {code})"
    return f"(if (== (@GetLastQuestion) 0)\n  {talk(QUESTIONS[0][1])}\n  (@AfterAnswer)\n  {code})"


def sa(fn, actor, args=""):
    """Call a BP_StoryActor function on an actor."""
    return f"(@BP_StoryActor.{fn} :self {actor}{(' ' + args) if args else ''})"


def graphs_phase():
    L.refresh_node_cache()
    for n in ("BP_BreakoutHUD", "BP_Interactable", "BP_BreakoutPlayer", "BP_StoryActor", "BP_Door", "BP_TalkPoint",
              "BP_Pickup", "BP_Soldier"):
        if not bo_bp(n):
            raise RuntimeError(f"{n} is missing: run build_gameplay first")
    heli = L.load_bp("BP_OffshoreHeli")
    tgt = L.load_bp("BP_RangeTarget")
    rain = L.load_bp("BP_Rain")
    d = L.load_bp("BP_OffshoreDirector")
    tz = L.load_bp("BP_CityTeaser")
    for b in (heli, tgt, rain, d, tz):
        L.clear_event_graph(b)

    # ---------------- helicopter: the rotors keep turning (the tail rotor 5x as fast, around its own axis)
    L.write_graph(heli, "EventGraph", """(event EventTick (DeltaSeconds)
  (Transformation|AddLocalRotation (@GetRotor) (Math|Rotator|MakeRotator 0.0 0.0 (* (@GetRotorSpeed) DeltaSeconds)))
  (Transformation|AddLocalRotation (@GetTailRotor) (Math|Rotator|MakeRotator 0.0 (* (@GetRotorSpeed) (* DeltaSeconds 5.0)) 0.0)))""")
    L.compile_bp(heli)

    # ---------------- range target
    L.write_graph(tgt, "OnShot", f"""(fn OnShot (Player)
  (if (not (@GetbDown))
    (@SetbDown true)
    (@SetDownAt {NOW})
    (@SetHits (+ (@GetHits) 1))
    (Audio|PlaySound2D :Sound "{snd('S_Target')}" :VolumeMultiplier 0.8)
    (bind rtp (Utilities|Casting|CastToBP_BreakoutPlayer Player)
      (:then (@BP_BreakoutPlayer.SetTargetHits :self rtp :TargetHits (+ (@BP_BreakoutPlayer.GetTargetHits :self rtp) 1)))
      (:CastFailed)))
  (return true))""")
    L.write_graph(tgt, "EventGraph", f"""(event EventTick (DeltaSeconds)
  (if (and (@GetbDown) (> {NOW} (+ (@GetDownAt) 3.0)))
    (@SetbDown false))
  (@SetTilt (Math|Interpolation|FInterpTo (@GetTilt) (select (@GetbDown) 85.0 0.0) DeltaSeconds 10.0))
  (Transformation|SetRelativeRotation (@GetPivot) (Math|Rotator|MakeRotator 0.0 (@GetTilt) 0.0)))""")
    L.compile_bp(tgt)

    # ---------------- rain: random streaks in one tile, repeated 3 x 3 x 2; the block follows the player in whole
    # tiles and falls down one Period at a time (so it loops without a jump); hidden indoors
    L.write_graph(rain, "EventGraph", f"""(event EventBeginPlay
  (bind ts (@GetTileSize))
  (bind per (@GetPeriod))
  (for si (range (@GetPerTile))
    (Utilities|Array|Add (@GetSeeds) (Math|Vector|MakeVector (Math|Random|RandomFloatinRange 0.0 ts) (Math|Random|RandomFloatinRange 0.0 ts) (Math|Random|RandomFloatinRange 0.0 per))))
  (for tx (range 3)
    (for ty (range 3)
      (for tz (range 2)
        (for sd (@GetSeeds)
          (Components|InstancedStaticMesh|AddInstance :self (@GetDrops) :InstanceTransform (Math|Transform|MakeTransform :Location (Math|Vector|MakeVector (+ (.x sd) (* tx ts)) (+ (.y sd) (* ty ts)) (+ (.z sd) (* tz per))) :Rotation (Math|Rotator|MakeRotator 0.0 10.0 0.0) :Scale (Math|Vector|MakeVector 0.0046 0.0046 0.5))))))))
(event EventTick (DeltaSeconds)
  (bind rp (Transformation|GetActorLocation {PLAYER}))
  (bind ts2 (@GetTileSize))
  (bind per2 (@GetPeriod))
  (@SetFall (+ (@GetFall) (* (@GetFallSpeed) DeltaSeconds)))
  (if (> (@GetFall) per2)
    (@SetFall (- (@GetFall) per2)))
  (bind mx (Math|Float|%(Float) (.x rp) ts2))
  (bind my (Math|Float|%(Float) (.y rp) ts2))
  (bind bx (- (- (.x rp) (select (< mx 0.0) (+ mx ts2) mx)) ts2))
  (bind by (- (- (.y rp) (select (< my 0.0) (+ my ts2) my)) ts2))
  (Transformation|SetActorLocation :NewLocation (Math|Vector|MakeVector bx by (- (- (.z rp) 500.0) (@GetFall))) :bTeleport true)
  (@SetbDry (< (.z rp) (@GetDryBelowZ)))
  (for di (range (Utilities|Array|Length (@GetDryMin)))
    (bind dmin (Utilities|Array|Get(acopy) (@GetDryMin) di))
    (bind dmax (Utilities|Array|Get(acopy) (@GetDryMax) di))
    (if (and (and (> (.x rp) (.x dmin)) (< (.x rp) (.x dmax))) (and (and (> (.y rp) (.y dmin)) (< (.y rp) (.y dmax))) (and (> (.z rp) (.z dmin)) (< (.z rp) (.z dmax)))))
      (@SetbDry true)))
  (Rendering|SetActorHiddenInGame self (@GetbDry)))""")
    L.compile_bp(rain)

    build_director(d)
    build_teaser_director(tz)
    L.save_dir(L.BP_DIR)
    log("graphs phase done")


def clamp01(x):
    return f"(Math|Float|Clamp(Float) {x} 0.0 1.0)"


def build_teaser_director(t):
    L.write_graph(t, "EventGraph", "(event Custom|Begin)")
    L.compile_bp(t)
    L.refresh_node_cache()

    def g(n):
        return f"(@BP_BreakoutPlayer.{n} :self {PL}"

    L.write_graph(t, "SayLine", "(fn SayLine (Text Color Duration)" + hud_call("ShowSubtitle", ":Text Text :Color Color :Duration Duration") + ")")
    L.write_graph(t, "BigText", "(fn BigText (Text Duration)" + hud_call("ShowBigText", ":Text Text :Duration Duration") + ")")
    L.write_graph(t, "Cinematic", "(fn Cinematic (On)" + hud_call("SetLetterbox", ":On On") + ")")
    L.write_graph(t, "Fade", """(fn Fade (FromAlpha ToAlpha Duration)
  (CameraFades|StartCameraFade :self (Game|GetPlayerCameraManager 0) :FromAlpha FromAlpha :ToAlpha ToAlpha :Duration Duration :bHoldWhenFinished true))""")
    L.write_graph(t, "PlayerFreeze", f"(fn PlayerFreeze (On) {g('Freeze')} :On On))")
    L.write_graph(t, "Boom", f"""(fn Boom ()
  (@SetbBoom true)
  (@SetBoomAt {NOW})
  {sfx('S_Explosion', 1.0)}
  (Camera|PlayWorldCameraShake :Shake "{BO_BP}/BP_FlinchShake.BP_FlinchShake_C" :Epicenter (Transformation|GetActorLocation {PLAYER}) :InnerRadius 0.0 :OuterRadius 50000.0)
  (for sq (@GetSquad)
    {sa('FaceActor', 'sq', ':Target (@GetBlastSpot)')}))""")
    # rifles up: the slung ones go, the ones in their hands come out (AnimSet 1: the aiming pose)
    L.write_graph(t, "Raise", f"""(fn Raise ()
  (for sl (@GetSlung)
    (Rendering|SetActorHiddenInGame sl true))
  (for sr (@GetSquad)
    {sa('SetAnimSet', 'sr', ':AnimSet 1')}
    {sa('StandUp', 'sr')}
    {sa('FaceActor', 'sr', ':Target (@GetThreat)')})
  {sfx('S_Reload', 0.7)})""")
    fire = []
    # name, delay, biggest size (x 100 cm), rise (cm/s), offset x, offset y, shrinking from / gone at (s)
    for n, dl, mx, rise, ox, oy, s0, s1 in (("Fire0", 0.0, 11.0, 260.0, 0.0, 0.0, 1.6, 3.6),
                                            ("Fire1", 0.12, 16.0, 320.0, 260.0, -200.0, 2.2, 4.6),
                                            ("Fire2", 0.3, 13.0, 420.0, -220.0, 240.0, 2.6, 5.0)):
        k = n.lower()
        fire.append(f"""(bind {k}a (- bt {dl}))
    (bind {k}p {clamp01(f'(/ {k}a 0.8)')})
    (bind {k}s (Math|Float|Max(Float) 0.01 (* (* {mx} (- 1.0 (* (- 1.0 {k}p) (- 1.0 {k}p)))) {clamp01(f'(/ (- {s1} {k}a) {round(s1 - s0, 2)})')})))
    (Transformation|SetRelativeLocation (@Get{n}) (Math|Vector|MakeVector {ox} {oy} (+ 150.0 (* (Math|Float|Max(Float) {k}a 0.0) {rise}))))
    (Transformation|SetWorldScale3D (@Get{n}) (Math|Vector|MakeVector {k}s {k}s (* {k}s 0.85)))""")
    smoke = []
    for i in range(SMOKE_PUFFS):
        st, top, size = 0.35 + 0.28 * i, 600.0 + i * 520.0, 5.0 + i * 1.1
        smoke.append(f"""(bind s{i}a (- bt {st:.2f}))
    (bind s{i}p {clamp01(f'(/ s{i}a 3.2)')})
    (bind s{i}e (- 1.0 (* (- 1.0 s{i}p) (- 1.0 s{i}p))))
    (bind s{i}l (Math|Float|Max(Float) (- s{i}a 3.2) 0.0))
    (bind s{i}s (select (> s{i}a 0.0) (+ (+ 0.8 (* s{i}e {size:.2f})) (* s{i}l 0.12)) 0.01))
    (Transformation|SetRelativeLocation (@GetSmoke{i}) (Math|Vector|MakeVector (* s{i}e {i * 20.0}) (+ (* s{i}e {i * 55.0}) (* s{i}l {i * 14.0})) (+ (+ 250.0 (* s{i}e {top})) (* s{i}l 40.0))))
    (Transformation|SetWorldScale3D (@GetSmoke{i}) (Math|Vector|MakeVector s{i}s s{i}s (* s{i}s 0.8)))""")
    dust = []
    for j in range(DUST_PUFFS):
        x0, x1 = 1500.0 + j * 140.0, -300.0 + (j % 4) * 140.0
        y, z, size = ((j * 137) % 800) - 400.0, 60.0 + (j % 3) * 90.0, 4.5 + (j % 4) * 0.8
        dust.append(f"""(bind d{j}s (+ 0.01 (* de {size:.2f})))
    (Transformation|SetRelativeLocation (@GetDust{j}) (Math|Vector|MakeVector (Math|Float|Lerp {x0} {x1} de) {y} {z}))
    (Transformation|SetWorldScale3D (@GetDust{j}) (Math|Vector|MakeVector d{j}s d{j}s (* d{j}s 0.6)))""")
    nl = "\n    "
    L.write_graph(t, "FxTick", f"""(fn FxTick (DeltaSeconds)
  (bind ft (- {NOW} (@GetT0)))
  (bind spin {clamp01('(/ ft 18.0)')})
  (@BP_OffshoreHeli.SetRotorSpeed :self (@GetHeli) :RotorSpeed (Math|Float|Lerp 260.0 25.0 spin))
  (Class|AudioComponent|SetVolumeMultiplier :self (@GetRotorAudio) :VolumeMultiplier (select (@GetbCut) 0.0 (Math|Float|Lerp 0.6 0.06 spin)))
  (if (@GetbBoom)
    (bind bt (- {NOW} (@GetBoomAt)))
    {nl.join(fire)}
    (bind flk {clamp01('(- 1.0 (/ bt 2.8))')})
    (Rendering|Components|Light|SetIntensity (@GetFireLight) (* {FIRE_LUMENS} (* flk flk)))
    {nl.join(smoke)})
  (if (@GetbDust)
    (bind dt0 (- {NOW} (@GetDustAt)))
    (bind dp {clamp01('(/ dt0 6.5)')})
    (bind de (- 1.0 (* (- 1.0 dp) (- 1.0 dp))))
    {nl.join(dust)})
  (if (@GetbEyes)
    (bind et (- {NOW} (@GetEyesAt)))
    (bind eon (and (not (@GetbCut)) (or (< et 0.6) (and (> et 0.85) (< et 1.7)))))
    (Rendering|SetVisibility (@GetEyeL) eon)
    (Rendering|SetVisibility (@GetEyeR) eon)
    (Rendering|Components|Light|SetIntensity (@GetEyeLight) (select eon {EYE_LUMENS} 0.0)))
  (if (and (@GetbTurn) (not (@GetbCut)))
    (bind thr (Transformation|GetActorLocation (@GetThreat)))
    (bind tgt (Math|Rotator|FindLookatRotation (Camera|GetCameraLocation (Game|GetPlayerCameraManager 0)) (Math|Vector|MakeVector (.x thr) (.y thr) (+ (.z thr) 60.0))))
    (Pawn|SetControlRotation (Game|GetPlayerController 0) (Math|Interpolation|RInterpTo (Pawn|GetControlRotation (Game|GetPlayerController 0)) tgt DeltaSeconds 2.4))))""")
    jump = []
    for i in range(len(SQUAD_PEOPLE)):
        jump.append(sa('StartRoute', f"(Utilities|Array|Get(acopy) (@GetSquad) {i})", ':Route 0 :Speed 270.0 :HideAtEnd false'))
        jump.append(wait(0.25))
    L.write_graph(t, "EventGraph", f"""(event EventBeginPlay
  {wait(0.1)}
  (bind bpl (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then (@SetPl bpl) (@Begin))
    (:CastFailed)))
(event Custom|Begin
  (@SetT0 {NOW})
  (@PlayerFreeze true)
  (@Cinematic true)
  (Pawn|SetControlRotation (Game|GetPlayerController 0) (Math|Rotator|MakeRotator 0.0 -4.0 {TEASER_LOOK_YAW}))
  (Transformation|SetWorldLocation :self (@GetBlast) :NewLocation (Transformation|GetActorLocation (@GetBlastSpot)))
  (Transformation|SetWorldLocation :self (@GetDustRoot) :NewLocation (Transformation|GetActorLocation (@GetThreat)))
  (@SetWindAudio (Audio|SpawnSound2D :Sound "{snd('S_Wind')}" :VolumeMultiplier 0.45))
  (@SetRotorAudio (Audio|SpawnSound2D :Sound "{snd('S_Rotor')}" :VolumeMultiplier 0.6))
  (@SetbReady true)
  {wait(0.6)}
  {say(*TEASER_OUT)}
  {nl.join(jump)}
  {wait(round(TEASER_OUT[2] + 0.4 - 0.25 * len(SQUAD_PEOPLE), 2))}
  {talk(TEASER_QUIET)}
  {wait(0.3)}
  (@Boom)
  {wait(0.8)}
  {say(*TEASER_BOOM)}
  {wait(0.7)}
  (@SetbDust true)
  (@SetDustAt {NOW})
  {wait(round(TEASER_BOOM[2] - 0.3, 2))}
  {say(*TEASER_TEO)}
  {wait(0.7)}
  (@Raise)
  {wait(round(TEASER_TEO[2] - 0.3, 2))}
  {say(*TEASER_CONTACT)}
  {wait(0.3)}
  (@SetbTurn true)
  {wait(round(TEASER_CONTACT[2] - 0.2, 2))}
  (@SetbEyes true)
  (@SetEyesAt {NOW})
  {sfx('S_Heartbeat', 0.8)}
  {wait(0.3)}
  {say(*TEASER_ASH)}
  {wait(round(TEASER_ASH[2] + 0.2, 2))}
  (@SetbCut true)
  (@Fade 0.0 1.0 0.12)
  (Audio|Components|Audio|Stop (@GetWindAudio))
  (Audio|Components|Audio|Stop (@GetRotorAudio))
  {wait(0.9)}
  (@BigText "{TEASER_END}" 30.0)
  {wait(4.2)}
  (Grifinik|OpenWorldMap))
(event EventTick (DeltaSeconds)
  (if (@GetbReady)
    (@FxTick DeltaSeconds)))""")
    L.compile_bp(t)


def build_director(d):
    L.write_graph(d, "EventGraph", " ".join(f"(event Custom|{ev})" for ev in EVENTS))
    L.compile_bp(d)
    L.refresh_node_cache()
    ea, eb, vil = "(@GetEscortA)", "(@GetEscortB)", "(@GetVillain)"
    kade = "(Utilities|Array|Get(acopy) (@GetSquad) 0)"

    def g(n):
        return f"(@BP_BreakoutPlayer.{n} :self {PL}"

    L.write_graph(d, "SayLine", "(fn SayLine (Text Color Duration)" + hud_call("ShowSubtitle", ":Text Text :Color Color :Duration Duration") + ")")
    L.write_graph(d, "Objective", "(fn Objective (Text)" + hud_call("SetObjective", ":Text Text") + ")")
    L.write_graph(d, "BigText", "(fn BigText (Text Duration)" + hud_call("ShowBigText", ":Text Text :Duration Duration") + ")")
    L.write_graph(d, "Cinematic", "(fn Cinematic (On)" + hud_call("SetLetterbox", ":On On") + ")")
    L.write_graph(d, "Fade", """(fn Fade (FromAlpha ToAlpha Duration)
  (CameraFades|StartCameraFade :self (Game|GetPlayerCameraManager 0) :FromAlpha FromAlpha :ToAlpha ToAlpha :Duration Duration :bHoldWhenFinished true))""")
    L.write_graph(d, "PlayerFreeze", f"(fn PlayerFreeze (On) {g('Freeze')} :On On))")
    L.write_graph(d, "Flinch", f"(fn Flinch () {g('Flinch')}))")
    L.write_graph(d, "Shake", f"""(fn Shake ()
  (Camera|PlayWorldCameraShake :Shake "{BO_BP}/BP_FlinchShake.BP_FlinchShake_C" :Epicenter (Transformation|GetActorLocation {PLAYER}) :InnerRadius 0.0 :OuterRadius 50000.0))""")
    L.write_graph(d, "InRect", """(fn InRect (P Min Max)
  (return (and (and (and (> (.x P) (.x Min)) (< (.x P) (.x Max))) (and (> (.y P) (.y Min)) (< (.y P) (.y Max)))) (and (> (.z P) (.z Min)) (< (.z P) (.z Max))))))""")
    # (HasItem is a call with an exec pin: bind each one first, a return alone would skip them)
    binds = "\n  ".join(f"(bind h{i} {g('HasItem')} :Id {i}))" for i, *_r in GEAR)
    L.write_graph(d, "AllGear", f"""(fn AllGear ()
  {binds}
  (return (and (and (and h13 h14) (and h15 h16)) (and h17 h18))))""")
    L.write_graph(d, "PlacePlayer", f"""(fn PlacePlayer (Loc Yaw)
  {g('RespawnAt')} :Location Loc)
  (Pawn|SetControlRotation (Game|GetPlayerController 0) (Math|Rotator|MakeRotator 0.0 0.0 Yaw)))""")
    L.write_graph(d, "GuideGo", f"""(fn GuideGo (Route Speed)
  {sa('SetRouteA', ea, ':RouteA Route')}
  {sa('StopWander', ea)}
  {sa('StartRoute', ea, ':Route 0 :Speed Speed :HideAtEnd false')}
  (@SetbGuiding true))""")
    # the polite escorts sling their rifles (unarmed walk, no gun); after the refused call one keeps his on you
    L.write_graph(d, "EscortStyle", f"""(fn EscortStyle ()
  (if (not (@GetbRefused))
    {sa('SetAnimSet', ea, ':AnimSet 0')}
    {sa('StandUp', ea)}
    {sa('SetAnimSet', eb, ':AnimSet 0')}
    {sa('StandUp', eb)}))""")
    L.write_graph(d, "HeliOnPad", f"""(fn HeliOnPad (On)
  (Transformation|SetActorLocationAndRotation :self (@GetHeli) :NewLocation (@GetHeliPad) :NewRotation (Math|Rotator|MakeRotator 0.0 0.0 {HELI_YAW}) :bTeleport true)
  (Rendering|SetActorHiddenInGame (@GetHeli) false)
  (@BP_OffshoreHeli.SetRotorSpeed :self (@GetHeli) :RotorSpeed (select On 260.0 0.0))
  (@SetbRotorOn On))""")
    L.write_graph(d, "GiveGear", "(fn GiveGear ()\n  " + "\n  ".join(f"{g('AddItem')} :Id {i})" for i, *_r in GEAR) + """
  (for gi (@GetArmoryItems)
    (Actor|DestroyActor :self gi)))""")
    L.write_graph(d, "SetupWorld", f"""(fn SetupWorld ()
  (for el (@GetElites)
    {sa('Wander', 'el', ':Center (Transformation|GetActorLocation el) :Radius 2.0 :Face (@GetHallFace)')})
  (for tr (@GetTrainees)
    {sa('SetWanderSpeed', 'tr', ':WanderSpeed 300.0')}
    {sa('Wander', 'tr', ':Center (@GetTrainCenter) :Radius 420.0 :Face (@GetInstructor)')})
  {sa('Wander', '(@GetInstructor)', ':Center (Transformation|GetActorLocation (@GetInstructor)) :Radius 60.0 :Face (Utilities|Array|Get(acopy) (@GetTrainees) 0)')}
  (for so (@GetShooters)
    {sa('Wander', 'so', ':Center (Transformation|GetActorLocation so) :Radius 1.0 :Face (@GetShootTarget)')})
  {sa('Wander', '(@GetQuartermaster)', f':Center (Transformation|GetActorLocation (@GetQuartermaster)) :Radius 25.0 :Face {PLAYER}')}
  (for sq (@GetSquad)
    {sa('Wander', 'sq', f':Center (Transformation|GetActorLocation sq) :Radius 3.0 :Face {PLAYER}')})
  (Collision|SetActorEnableCollision (@GetArmoryBlock) false)
  (Collision|SetActorEnableCollision (@GetHeliDoorPoint) false)
  (@BP_Door.SetLockState :self (@GetHallDoor) :Locked true :Message "The command hall. Wait for your escort.")
  (@BP_Door.SetLockState :self (@GetArmoryDoor) :Locked true :Message "Armory. Not yet.")
  (@BP_Door.SetLockState :self (@GetHangarDoor) :Locked true :Message "Hangar 1. Locked.")
  (@SetNextThunder (+ {NOW} 9.0))
  (@SetNextShot (+ {NOW} 2.0))
  (@SetSeaZ (.z (Transformation|GetActorLocation (@GetSea))))
  {g('SetNoFireLine')} :NoFireLine "{NOFIRE}"))""")

    # ---- the landing: the helicopter flies in over the sea and sets down on the pad, you inside at the door
    L.write_graph(d, "LandTick", f"""(fn LandTick (DeltaSeconds)
  (if (@GetbLanding)
    (bind lt (Math|Float|Min(Float) 1.0 (+ (@GetLandT) (/ DeltaSeconds {LAND_SECONDS}))))
    (@SetLandT lt)
    (bind le (* (* lt lt) (- 3.0 (* 2.0 lt))))
    (bind lz0 (Math|Float|Clamp(Float) (/ (- lt 0.3) 0.7) 0.0 1.0))
    (bind lz (* (* lz0 lz0) (- 3.0 (* 2.0 lz0))))
    (bind hf (@GetHeliFrom))
    (bind hp (@GetHeliPad))
    (bind hloc (Math|Vector|MakeVector (Math|Float|Lerp (.x hf) (.x hp) le) (Math|Float|Lerp (.y hf) (.y hp) le) (Math|Float|Lerp (.z hf) (.z hp) lz)))
    (bind hrot (Math|Rotator|MakeRotator 0.0 (* -7.0 (- 1.0 le)) (Math|Float|Lerp (@GetHeliFromYaw) {HELI_YAW} le)))
    (Transformation|SetActorLocationAndRotation :self (@GetHeli) :NewLocation hloc :NewRotation hrot :bTeleport true)
    (bind seat (Math|Vector|RotateVector (@GetSeatLocal) hrot))
    (Transformation|SetActorLocation :self {PLAYER} :NewLocation (Math|Vector|MakeVector (+ (.x hloc) (.x seat)) (+ (.y hloc) (.y seat)) (+ (.z hloc) (.z seat))) :bTeleport true)
    (if (>= lt 1.0)
      (@SetbLanding false)
      (@Landed))))""")
    L.write_graph(d, "HeliLeaveTick", f"""(fn HeliLeaveTick (DeltaSeconds)
  (if (@GetbHeliLeaving)
    (bind xt (Math|Float|Min(Float) 1.0 (+ (@GetLeaveT) (/ DeltaSeconds 14.0))))
    (@SetLeaveT xt)
    (bind xe (* xt xt))
    (bind xz0 (Math|Float|Min(Float) 1.0 (* xt 2.0)))
    (bind xz (* (* xz0 xz0) (- 3.0 (* 2.0 xz0))))
    (bind xp (@GetHeliPad))
    (bind xx (@GetHeliExit))
    (bind xyaw (Math|Float|Lerp {HELI_YAW} (@GetHeliExitYaw) (Math|Float|Min(Float) 1.0 (* xt 1.6))))
    (Transformation|SetActorLocationAndRotation :self (@GetHeli) :NewLocation (Math|Vector|MakeVector (Math|Float|Lerp (.x xp) (.x xx) xe) (Math|Float|Lerp (.y xp) (.y xx) xe) (Math|Float|Lerp (.z xp) (.z xx) xz)) :NewRotation (Math|Rotator|MakeRotator 0.0 (* -9.0 (Math|Float|Min(Float) 1.0 (* xt 3.0))) xyaw) :bTeleport true)
    (if (>= xt 1.0)
      (@SetbHeliLeaving false)
      (@SetbRotorOn false)
      (Rendering|SetActorHiddenInGame (@GetHeli) true))))""")
    # ---- the soldier leading you: waits (facing you) while you are far behind, not when you are ahead of him
    # (since 29 Dec the soldiers and you walk in one line: LineGo, LineTick and LineEnd, this function, ShiftLift and the calls
    # of GuideGo for the five walks are written by patch_blueprints.py, line())
    L.write_graph(d, "GuideTick", f"""(fn GuideTick ()
  (if (@GetbGuiding)
    (bind gp (Transformation|GetActorLocation {PLAYER}))
    (bind gl (Transformation|GetActorLocation {ea}))
    (bind wps {sa('GetWaypoints', ea)})
    (bind wend (Utilities|Array|Get(acopy) wps (Utilities|Array|LastIndex wps)))
    (bind ahead (< (Math|Vector|Distance(Vector) gp wend) (Math|Vector|Distance(Vector) gl wend)))
    (bind gfar (and (> (Math|Vector|Distance(Vector) gp gl) {GUIDE_WAIT}) (not ahead)))
    {sa('SetbPaused', ea, ':bPaused gfar')}
    (if gfar
      {sa('FaceActor', ea, f':Target {PLAYER}')})
    (if (not {sa('GetbMoving', ea)})
      (@SetbGuiding false)
      (@GuideArrived))))""")
    L.write_graph(d, "OutTick", f"""(fn OutTick ()
  (if (and (== (@GetStage) 0) (@GetbLanded))
    (if (> (Math|Vector|Distance(Vector) (Transformation|GetActorLocation {PLAYER}) (Transformation|GetActorLocation (@GetHeli))) 270.0)
      (@SetStage 1)
      (@GreetEscorts)
      (elif (and (not (@GetbPilotHurried)) (> {NOW} (+ (@GetLandedAt) 22.0)))
        (@SetbPilotHurried true)
        (@PilotHurry)))))""")
    L.write_graph(d, "DeckTick", f"""(fn DeckTick ()
  (if (== (@GetStage) 1)
    (bind dx (.x (Transformation|GetActorLocation {PLAYER})))
    (if (and (and (> dx -650.0) (not (@GetbDeckLine1))) (> {NOW} (@GetBusyUntil)))
      (@SetbDeckLine1 true)
      (@TrainingBark))
    (if (and (and (> dx 450.0) (not (@GetbDeckLine2))) (> {NOW} (@GetBusyUntil)))
      (@SetbDeckLine2 true)
      (@TowerLine))))""")
    L.write_graph(d, "LiftTick", f"""(fn LiftTick ()
  (if (@GetbLiftWaiting)
    (bind lp (Transformation|GetActorLocation {PLAYER}))
    (bind lx (- (.x lp) {LIFT[0]}))
    (bind ly (- (.y lp) {LIFT[1]}))
    (if (and (< (+ (* lx lx) (* ly ly)) 26000.0) (select (< (@GetLiftDZ) 0.0) (> (.z lp) -500.0) (< (.z lp) -500.0)))
      (@SetbLiftWaiting false)
      (@LiftRide))))""")
    L.write_graph(d, "ShiftLift", f"""(fn ShiftLift ()
  (bind dz (@GetLiftDZ))
  (@SetRides (+ (@GetRides) 1))
  (bind sp (Transformation|GetActorLocation {PLAYER}))
  (@PlacePlayer (Math|Vector|MakeVector {LIFT[0] + 5} 0.0 (+ (.z sp) dz)) 180.0)
  (bind fz (select (> dz 0.0) {FZ} {DZ + FZ}))
  {sa('SetbMoving', ea, ':bMoving false')}
  (Transformation|SetActorLocation :self {ea} :NewLocation (Math|Vector|MakeVector {LIFT[0] - 105} 0.0 fz) :bTeleport true)
  (if (@GetbRiderB)
    (Transformation|SetActorLocation :self {eb} :NewLocation (Math|Vector|MakeVector {LIFT[0] + 108} 0.0 fz) :bTeleport true)))""")
    L.write_graph(d, "AfterLift", f"""(fn AfterLift ()
  (if (< (@GetLiftDZ) 0.0)
    (@SetStage 3)
    (@Objective "Follow the soldiers, stay in line")
    (@LineGo (@GetRouteCorridor) true)
    (if (@GetbRefused)
      {say(*CORRIDOR_LINE_REFUSED)}
      (else {say(*CORRIDOR_LINE_ANSWERED)}))
    (else
      (@SetStage 10)
      (@HeliOnPad true)
      (@Objective "Follow the soldier to the hangar")
      (@LineGo (@GetRouteHangar) false))))""")
    L.write_graph(d, "HallTick", f"""(fn HallTick ()
  (bind hp (Transformation|GetActorLocation {PLAYER}))
  (if (and (and (>= (@GetStage) 3) (not (@GetbInHall))) (@InRect hp (@GetHallMin) (@GetHallMax)))
    (@SetbInHall true)
    (@HallEnter))
  (if (and (== (@GetStage) 4) (@GetbGreetDone))
    (if (< (Math|Vector|Distance(Vector) hp (Transformation|GetActorLocation {vil})) 460.0)
      (@SetStage 5)
      (@StartTalk))))""")
    L.write_graph(d, "ArmoryTick", f"""(fn ArmoryTick ()
  (if (== (@GetStage) 7)
    (bind ap (Transformation|GetActorLocation {PLAYER}))
    (bind inArm (@InRect ap (@GetArmoryMin) (@GetArmoryMax)))
    (if (and inArm (not (@GetbArmoryEntered)))
      (@SetbArmoryEntered true)
      (@ArmoryEnter))
    (if (not (@GetbArmoryDone))
      (if (and (and inArm (< (.y ap) -330.0)) (not (@GetbBlockOn)))
        (@SetbBlockOn true)
        (Collision|SetActorEnableCollision (@GetArmoryBlock) true))
      (if (and (and (@GetbBlockOn) (> (.y ap) -300.0)) (and inArm (> {NOW} (@GetNextQMLine))))
        (@SetNextQMLine (+ {NOW} 8.0))
        (@SetQMStops (+ (@GetQMStops) 1))
        {say(QM_STOP, SOLDIER, 4.5)})
      (if (@AllGear)
        (@SetbArmoryDone true)
        (Collision|SetActorEnableCollision (@GetArmoryBlock) false)
        (@ArmoryDone))
      (else
        (if (and (and (> (.y ap) -150.0) (< (.z ap) -500.0)) (and (> (.x ap) 300.0) (< (.x ap) 1100.0)))
          (@SetStage 8)
          (@ArmoryExit))))))""")
    L.write_graph(d, "RangeTick", f"""(fn RangeTick ()
  (if (>= (@GetStage) 7)
    (bind rp (Transformation|GetActorLocation {PLAYER}))
    (bind inR (@InRect rp (@GetRangeMin) (@GetRangeMax)))
    {g('SetNoFireLine')} :NoFireLine (select inR "" (select (>= (@GetStage) 12) "{SQUAD_NOFIRE}" "{NOFIRE}")))
    (if (and (and inR (@GetbArmoryDone)) (not (@GetbRangeSaid)))
      (@SetbRangeSaid true)
      {say(QM_RANGE, SOLDIER, 4.5)})))""")
    L.write_graph(d, "HangarTick", f"""(fn HangarTick ()
  (if (== (@GetStage) 11)
    (bind hg (Transformation|GetActorLocation {PLAYER}))
    (if (@InRect hg (@GetHangarMin) (@GetHangarMax))
      (@SetStage 12)
      (@HangarIntro))))""")
    # ---- the conversation: three times you pick a question (keys 1 2 3); after 15 s you ask the first one
    L.write_graph(d, "ClearChoices", "(fn ClearChoices ()" + hud_call("SetChoices", ':Title "" :A "" :B "" :C ""') + ")")
    L.write_graph(d, "ShowChoices", f"""(fn ShowChoices ()
  (@SetChoiceRound (+ (@GetChoiceRound) 1))
  (Utilities|Array|Clear (@GetChoiceSlots))
  (for qi (range {len(QUESTIONS)})
    (if (and (< (Utilities|Array|Length (@GetChoiceSlots)) 3) (not (Utilities|Array|ContainsItem (@GetAsked) qi)))
      (Utilities|Array|Add (@GetChoiceSlots) qi)))
  (@SetChoiceA "")
  (@SetChoiceB "")
  (@SetChoiceC "")
  (for ck (range (Utilities|Array|Length (@GetChoiceSlots)))
    (bind qt (Utilities|Array|Get(acopy) (@GetQuestionTexts) (Utilities|Array|Get(acopy) (@GetChoiceSlots) ck)))
    (if (== ck 0)
      (@SetChoiceA (Utilities|String|Append "[1]  " qt))
      (elif (== ck 1)
        (@SetChoiceB (Utilities|String|Append "[2]  " qt))
        (else (@SetChoiceC (Utilities|String|Append "[3]  " qt))))))
  (@SetChoiceDeadline (+ {NOW} {CHOICE_SECONDS}))
  (@SetbChoosing true)""" + hud_call("SetChoices", f':Title "{CHOICE_TITLE}" :A (@GetChoiceA) :B (@GetChoiceB) :C (@GetChoiceC)') + ")")
    L.write_graph(d, "PickChoice", """(fn PickChoice (N)
  (if (and (@GetbChoosing) (<= N (Utilities|Array|Length (@GetChoiceSlots))))
    (@SetbChoosing false)
    (@ClearChoices)
    (@SetLastQuestion (Utilities|Array|Get(acopy) (@GetChoiceSlots) (- N 1)))
    (Utilities|Array|Add (@GetAsked) (@GetLastQuestion))
    (Utilities|Array|Add (@GetChoiceLog) N)
    (@Answer)))""")
    # (a bind of a getter is read again every time it is used: so use the key first, then clear it)
    L.write_graph(d, "ChoiceTick", f"""(fn ChoiceTick ()
  (bind pc {g('GetPendingChoice')}))
  (if (> pc 0)
    (@PickChoice pc)
    {g('SetPendingChoice')} :PendingChoice 0))
  (if (and (@GetbChoosing) (> {NOW} (@GetChoiceDeadline)))
    (@PickChoice 1)))""")
    # ---- talk points: the squad (20-25), the helicopter's door (30), the quartermaster (40)
    L.write_graph(d, "TopicTick", f"""(fn TopicTick ()
  (bind tp {g('GetPendingTopic')}))
  (if (>= tp 0)
    (if (and (>= tp {SQUAD_TOPIC}) (<= tp {SQUAD_TOPIC + 5}))
      (if (>= (@GetStage) 12)
        (@MeetMember (- tp {SQUAD_TOPIC})))
      (elif (== tp {HELI_TOPIC})
        (if (and (@GetbCanBoard) (== (@GetStage) 14))
          (@SetStage 15)
          (@Board))
        (elif (== tp {QM_TOPIC})
          (@QMTalk))))
    {g('SetPendingTopic')} :PendingTopic -1)))""")
    L.write_graph(d, "MeetMember", f"""(fn MeetMember (I)
  (if (> {NOW} (@GetBusyUntil))
    (bind mm (Utilities|Array|Get(acopy) (@GetSquad) I))
    (if (not (@GetbSquadFollowing))
      {sa('FaceActor', 'mm', f':Target {PLAYER}')})
    (bind first (not (Utilities|Array|ContainsItem (@GetMet) I)))
    (bind dur (select first (Utilities|Array|Get(acopy) (@GetSquadIntroDur) I) 3.0))
    (@SayLine (select first (Utilities|Array|Get(acopy) (@GetSquadIntro) I) (Utilities|Array|Get(acopy) (@GetSquadAgain) I)) "{SQUAD}" dur)
    (@SetBusyUntil (+ {NOW} (+ dur 0.3)))
    (if (and first (== (@GetStage) 12))
      (Utilities|Array|Add (@GetMet) I)
      (@Objective (Utilities|String|Append (Utilities|String|Append "Meet your squad - look at each of them, [E] to talk  (" (Utilities|String|ToString(Integer) (Utilities|Array|Length (@GetMet)))) " of 6)")))))""")
    L.write_graph(d, "SquadFollow", f"""(fn SquadFollow ()
  (@SetbSquadFollowing true)
  (for fi (range (Utilities|Array|Length (@GetSquad)))
    (bind fm (Utilities|Array|Get(acopy) (@GetSquad) fi))
    {sa('StopWander', 'fm')}
    {sa('StartFollowBehind', 'fm', f':Leader {PLAYER} :Side (Utilities|Array|Get(acopy) (@GetFollowSide) fi) :Back (Utilities|Array|Get(acopy) (@GetFollowBack) fi) :Speed {SQUAD_SPEED}')}))""")
    # (your squad boards when you are BOARD_FROM from the pad, one after the other: patch_blueprints.py, aboard(), BoardTick)
    L.write_graph(d, "SquadTick", f"""(fn SquadTick ()
  (bind qp (Transformation|GetActorLocation {PLAYER}))
  (if (== (@GetStage) 12)
    (for si (range (Utilities|Array|Length (@GetSquad)))
      (if (and (not (Utilities|Array|ContainsItem (@GetMet) si)) (< (Math|Vector|Distance(Vector) qp (Transformation|GetActorLocation (Utilities|Array|Get(acopy) (@GetSquad) si))) 190.0))
        (@MeetMember si)))
    (if (and (== (Utilities|Array|Length (@GetMet)) 6) (> {NOW} (@GetBusyUntil)))
      (@SetStage 13)
      (@SquadReady)))
  (if (== (@GetStage) 13)
    (@CatchUpTick)
    (if (and (< (.x qp) 150.0) (not (@GetbBanter1)))
      (@SetbBanter1 true)
      (@Banter1))
    (if (and (< (.x qp) -900.0) (not (@GetbBanter2)))
      (@SetbBanter2 true)
      (@Banter2))
    (if (< (Math|Vector|Distance(Vector) qp (@GetHeliPad)) 760.0)
      (@SetStage 14)
      (@BoardSquad))))""")
    # far behind (more than 15 m) and out of your sight: a squad member catches up behind you
    L.write_graph(d, "CatchUpTick", f"""(fn CatchUpTick ()
  (bind cp (Transformation|GetActorLocation {PLAYER}))
  (bind cf (Math|Vector|GetForwardVector (Camera|GetCameraRotation (Game|GetPlayerCameraManager 0))))
  (for ci (range (Utilities|Array|Length (@GetSquad)))
    (bind cm (Utilities|Array|Get(acopy) (@GetSquad) ci))
    (bind cl (Transformation|GetActorLocation cm))
    (bind cd (Math|Vector|Distance(Vector) cp cl))
    (if (> cd 1500.0)
      (if (< (/ (+ (* (.x cf) (- (.x cl) (.x cp))) (* (.y cf) (- (.y cl) (.y cp)))) cd) 0.25)
        (@SetCatchUps (+ (@GetCatchUps) 1))
        (Transformation|SetActorLocation :self cm :NewLocation (Math|Vector|MakeVector (- (.x cp) (* (.x cf) 450.0)) (- (.y cp) (* (.y cf) 450.0)) (.z cl)) :bTeleport true)))))""")
    L.write_graph(d, "OpenShutterNow", """(fn OpenShutterNow ()
  (@SetShutterT 0.999)
  (@SetbShutterOpening true))""")
    L.write_graph(d, "ShutterTick", """(fn ShutterTick (DeltaSeconds)
  (if (@GetbShutterOpening)
    (@SetShutterT (Math|Float|Min(Float) 1.0 (+ (@GetShutterT) (/ DeltaSeconds 3.5))))
    (bind sl (Transformation|GetActorLocation (@GetShutter)))
    (bind sh (* 600.0 (- 1.0 (* (@GetShutterT) 0.93))))
    (Transformation|SetActorScale3D :self (@GetShutter) :NewScale3D (Math|Vector|MakeVector 10.0 0.3 (/ sh 100.0)))
    (Transformation|SetActorLocation :self (@GetShutter) :NewLocation (Math|Vector|MakeVector (.x sl) (.y sl) (- 600.0 (/ sh 2.0))) :bTeleport true)
    (if (>= (@GetShutterT) 0.6)
      (Collision|SetActorEnableCollision (@GetShutter) false))
    (if (>= (@GetShutterT) 1.0)
      (@SetbShutterOpening false))))""")
    # ---- the storm: rain, wind and the sea louder outside and muffled inside; the rotor by distance; lightning
    # (no IsValid guard around the sound calls: "Utilities|IsValid" is the macro with two exec outputs and the code
    #  after it would stop when a sound is missing - which only happens in the tests, run with -NoSound)
    L.write_graph(d, "WeatherTick", f"""(fn WeatherTick (DeltaSeconds)
  (bind wp (Transformation|GetActorLocation {PLAYER}))
  (bind inside (< (.z wp) -500.0))
  (bind hall (@InRect wp (@GetHallMin) (@GetHallMax)))
  (bind roof (or (@InRect wp (@GetTowerMin) (@GetTowerMax)) (@InRect wp (@GetHangarMin) (@GetHangarMax))))
  (Class|AudioComponent|SetVolumeMultiplier :self (@GetRainAudio) :VolumeMultiplier (select inside (select hall 0.2 0.05) (select roof 0.4 0.85)))
  (Class|AudioComponent|SetVolumeMultiplier :self (@GetWindAudio) :VolumeMultiplier (select inside 0.04 (select roof 0.25 0.7)))
  (Class|AudioComponent|SetVolumeMultiplier :self (@GetSeaAudio) :VolumeMultiplier (select inside (select hall 0.35 0.05) (select roof 0.3 0.55)))
  (bind hd (Math|Vector|Distance(Vector) wp (Transformation|GetActorLocation (@GetHeli))))
  (Class|AudioComponent|SetVolumeMultiplier :self (@GetRotorAudio) :VolumeMultiplier (select (@GetbRotorOn) (* (select inside 0.1 1.0) (Math|Float|Clamp(Float) (- 1.15 (/ hd 3500.0)) 0.03 1.0)) 0.02))
  (if (> {NOW} (@GetNextThunder))
    (@SetNextThunder (+ {NOW} (Math|Random|RandomFloatinRange 16.0 32.0)))
    (@Lightning))
  (bind sea (Transformation|GetActorLocation (@GetSea)))
  (Transformation|SetActorLocation :self (@GetSea) :NewLocation (Math|Vector|MakeVector (.x sea) (.y sea) (+ (@GetSeaZ) (* 30.0 (Math|Trig|Sin(Degrees) (* {NOW} 17.0))))) :bTeleport true))""")
    L.write_graph(d, "TrainTick", f"""(fn TrainTick ()
  (bind tp2 (Transformation|GetActorLocation {PLAYER}))
  (if (and (> {NOW} (@GetNextShot)) (> (.z tp2) -500.0))
    (@SetNextShot (+ {NOW} (Math|Random|RandomFloatinRange 0.7 2.6)))
    (bind sh (Utilities|Array|Get(acopy) (@GetShooters) (Math|Random|RandomIntegerinRange 0 (- (Utilities|Array|Length (@GetShooters)) 1))))
    (bind shd (Math|Vector|Distance(Vector) tp2 (Transformation|GetActorLocation sh)))
    (Audio|PlaySound2D :Sound "{snd('S_Gunshot')}" :VolumeMultiplier (* 0.55 (Math|Float|Clamp(Float) (- 1.0 (/ shd 4500.0)) 0.05 1.0)))))""")

    # ---------------- the events
    hall_spots = "(Utilities|Array|Get(acopy) (@GetStartSpots) {0})"
    hall_yaw = "(Utilities|Array|Get(acopy) (@GetStartYaws) {0})"

    def start_at(i):
        return f"(@PlacePlayer {hall_spots.format(i)} {hall_yaw.format(i)})"

    vglow = f"(Rendering|Components|Light|SetIntensity (@GetVillainGlow) {{0}})"
    # (since 29 Dec patch_blueprints.py writes these three events again: GreetEscorts, the soldier takes your pistol, in
    # house_rules(); BoardSquad and Board, everybody climbs into the helicopter, in aboard())
    L.write_graph(d, "EventGraph", f"""(event EventBeginPlay
  {wait(0.1)}
  (bind bpl (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then (@SetPl bpl) (@Begin))
    (:CastFailed)))
(event Custom|Begin
  (@SetbRefused (select (== (@GetPhoneOverride) 0) (Grifinik|HasStoryFlag :Flag "phone_refused") (== (@GetPhoneOverride) 2)))
  (@SetupWorld)
  (@EscortStyle)
  (Transformation|SetWorldLocation :self (@GetSeaFlash) :NewLocation (@GetSeaFlashSpot))
  (Transformation|SetWorldLocation :self (@GetDeckFlash) :NewLocation (@GetDeckFlashSpot))
  (@SetRainAudio (Audio|SpawnSound2D :Sound "{snd('S_Rain')}" :VolumeMultiplier 0.8))
  (@SetWindAudio (Audio|SpawnSound2D :Sound "{snd('S_Wind')}" :VolumeMultiplier 0.6))
  (@SetSeaAudio (Audio|SpawnSound2D :Sound "{snd('S_Sea')}" :VolumeMultiplier 0.5))
  (@SetRotorAudio (Audio|SpawnSound2D :Sound "{snd('S_Rotor')}" :VolumeMultiplier 0.05))
  (bind rs (Grifinik|GetRequestedStart))
  (bind sc (select (> (@GetDebugStart) 0) (@GetDebugStart) rs))
  (@SetbReady true)
  (if (== sc 1)
    (@StartHall)
    (elif (== sc 2)
      (@StartArmory)
      (elif (== sc 3)
        (@StartSquad)
        (elif (== sc 4)
          (@StartHeli)
          (else (@Intro)))))))
(event EventTick (DeltaSeconds)
  (if (@GetbReady)
    (@LandTick DeltaSeconds)
    (@HeliLeaveTick DeltaSeconds)
    (@GuideTick)
    (@OutTick)
    (@DeckTick)
    (@LiftTick)
    (@HallTick)
    (@ArmoryTick)
    (@RangeTick)
    (@HangarTick)
    (@ChoiceTick)
    (@TopicTick)
    (@SquadTick)
    (@WeatherTick DeltaSeconds)
    (@ShutterTick DeltaSeconds)
    (@TrainTick)))
(event Custom|Intro
  (Grifinik|ReachCheckpoint :Mission "offshore" :Checkpoint "arrival")
  (@SetStage 0)
  (Transformation|SetActorLocationAndRotation :self (@GetHeli) :NewLocation (@GetHeliFrom) :NewRotation (Math|Rotator|MakeRotator 0.0 -7.0 (@GetHeliFromYaw)) :bTeleport true)
  (@BP_OffshoreHeli.SetRotorSpeed :self (@GetHeli) :RotorSpeed 300.0)
  (@SetbRotorOn true)
  (@PlayerFreeze true)
  (Pawn|SetControlRotation (Game|GetPlayerController 0) (Math|Rotator|MakeRotator 0.0 -10.0 (+ (@GetHeliFromYaw) 28.0)))
  (@SetLandT 0.0)
  (@SetbLanding true)
  (@Cinematic true)
  (@Fade 1.0 0.0 3.0)
  {wait(1.0)}
  (@BigText "MISSION 2 - THE ASSIGNMENT" 4.0)
  {wait(4.8)}
  {talk(INTRO_FLIGHT)})
(event Custom|Landed
  (@SetbLanded true)
  (@SetLandedAt {NOW})
  {sfx('S_Thud', 0.9)}
  (@Shake)
  (@Flinch)
  (@Cinematic false)
  (@PlayerFreeze false)
  (@BP_OffshoreHeli.SetRotorSpeed :self (@GetHeli) :RotorSpeed 260.0)
  (@Objective "Climb out of the helicopter")
  {talk(LANDED)})
(event Custom|PilotHurry
  {say(PILOT_HURRY, PILOT, 3.0)})
(event Custom|GreetEscorts
  (@Objective "")
  (@SetBusyUntil (+ {NOW} (select bool (@GetbRefused) :false 9.6 :true 12.4)))
  {sa('StopWander', ea)}
  {sa('FaceActor', ea, f':Target {PLAYER}')}
  {sa('FaceActor', eb, f':Target {PLAYER}')}
  (if (@GetbRefused)
    {talk(GREET_REFUSED[:1])}
    (else {talk(GREET_ANSWERED[:1])}))
  (@LineGo (@GetRouteDeck) true)
  (@Objective "Follow the soldiers, stay in line")
  (if (@GetbRefused)
    {talk(GREET_REFUSED[1:])}
    (else {talk(GREET_ANSWERED[1:])}))
  (@SetbHeliLeaving true)
  (@SetLeaveT 0.0))
(event Custom|TrainingBark
  (@SetBusyUntil (+ {NOW} 12.0))
  {talk(TRAINING)}
  (if (@GetbRefused)
    {talk(TRAINING_REFUSED)}
    (else {talk(TRAINING_ANSWERED)})))
(event Custom|TowerLine
  {say(*TOWER_LINE)})
(event Custom|LiftRide
  (@Objective "")
  (@PlayerFreeze true)
  {sfx('S_Elevator_Ding', 0.7)}
  (@Fade 0.0 1.0 0.7)
  {wait(0.8)}
  (@SetHumAudio (Audio|SpawnSound2D :Sound "{snd('S_Elevator_Hum')}" :VolumeMultiplier 0.7))
  (@ShiftLift)
  (if (> (@GetLiftDZ) 0.0)
    {say(*RIDE_UP)}
    (elif (@GetbRefused)
      {say(*RIDE_DOWN_REFUSED)}
      (else {say(*RIDE_DOWN_ANSWERED)})))
  {wait(3.6)}
  (Audio|Components|Audio|Stop (@GetHumAudio))
  {sfx('S_Elevator_Ding', 0.7)}
  (@Fade 1.0 0.0 0.8)
  (@PlayerFreeze false)
  (@AfterLift))
(event Custom|GuideArrived
  (bind gs (@GetStage))
  (if (== gs 1)
    (@SetStage 2)
    (if (not (@GetbDeckLine2))
      (@SetbDeckLine2 true)
      (@TowerLine))
    (@SetLiftDZ {DZ})
    (@SetbRiderB true)
    (@SetbLiftWaiting true)
    {sa('FaceActor', ea, f':Target {PLAYER}')}
    (@Objective "Step into the elevator")
    (elif (== gs 3)
      (@BP_Door.SetLockState :self (@GetHallDoor) :Locked false :Message "")
      (@BP_Door.OpenDoor :self (@GetHallDoor))
      {say(*AT_HALL_DOOR)}
      (@SetStage 4)
      (Grifinik|FrontLeaves {PLAYER})
      (@GuideGo (@GetHallAside) 120.0)
      (elif (or (== gs 4) (== gs 5))
        {sa('FaceActor', ea, f':Target {vil}')}
        (elif (== gs 6)
          (@BP_Door.SetLockState :self (@GetArmoryDoor) :Locked false :Message "")
          (@BP_Door.OpenDoor :self (@GetArmoryDoor))
          {sa('FaceActor', ea, f':Target {PLAYER}')}
          (Grifinik|ReachCheckpoint :Mission "offshore" :Checkpoint "armory")
          (@SetStage 7)
          (@LineEnd)
          (@Objective "Go into the armory")
          {say(*AT_ARMORY)}
          (elif (== gs 8)
            (@SetStage 9)
            (@SetLiftDZ {-DZ})
            (@SetbRiderB false)
            (@SetbLiftWaiting true)
            {sa('FaceActor', ea, f':Target {PLAYER}')}
            (@Objective "Step into the elevator")
            (elif (== gs 10)
              (@BP_Door.SetLockState :self (@GetHangarDoor) :Locked false :Message "")
              (@BP_Door.OpenDoor :self (@GetHangarDoor))
              (@SetStage 11)
              (@LineEnd)
              (@Objective "Go into the hangar")
              {say(*AT_HANGAR)}
              (@GuideGo (@GetHangarAside) 130.0)
              (elif (>= gs 11)
                {sa('FaceActor', ea, f':Target {PLAYER}')}))))))))
(event Custom|HallEnter
  (Grifinik|ReachCheckpoint :Mission "offshore" :Checkpoint "villain_room")
  (@LineEnd)
  {sa('StopFollow', eb)}
  (Utilities|Array|Clear (@GetTmpRoute))
  (Utilities|Array|Add (@GetTmpRoute) (@GetEscortBPost))
  {sa('SetRouteA', eb, ':RouteA (@GetTmpRoute)')}
  {sa('StartRoute', eb, ':Route 0 :Speed 140.0 :HideAtEnd false')}
  {wait(1.5)}
  {talk(HALL_GREET[:1])}
  {sa('FaceActor', vil, f':Target {PLAYER}')}
  {talk(HALL_GREET[1:])}
  (if (@GetbRefused)
    {talk(HALL_GREET_REFUSED)}
    (else {talk(HALL_GREET_ANSWERED)}))
  (@SetbGreetDone true)
  (@Objective "Walk up to the {VILLAIN}"))
(event Custom|StartTalk
  (@Objective "")
  (@PlayerFreeze true)
  {sa('FaceActor', vil, f':Target {PLAYER}')}
  (bind tvl (Transformation|GetActorLocation {vil}))
  (bind tpl (Transformation|GetActorLocation {PLAYER}))
  (Pawn|SetControlRotation (Game|GetPlayerController 0) (Math|Rotator|MakeRotator 0.0 -3.0 (.yaw (Math|Rotator|FindLookatRotation tpl tvl))))
  {talk(TALK_OPENING)}
  (@ShowChoices))
(event Custom|Answer
  {answer_branches()})
(event Custom|AfterAnswer
  (if (< (@GetChoiceRound) {CHOICE_ROUNDS})
    (if (== (@GetChoiceRound) 1)
      (@Lightning)
      {talk(BETWEEN[1])}
      (@ShowChoices)
      (else
        {talk(BETWEEN[2])}
        (@ShowChoices)))
    (else (@Closing))))
(event Custom|Closing
  {talk(CLOSING_A[:3])}
  (bind cpv (Transformation|GetActorLocation {PLAYER}))
  (bind cvl (Transformation|GetActorLocation {vil}))
  (bind cdd (Math|Float|Max(Float) 1.0 (Math|Vector|Distance(Vector) cpv cvl)))
  (bind cka (/ 80.0 cdd))
  (Utilities|Array|Clear (@GetTmpRoute))
  (Utilities|Array|Add (@GetTmpRoute) (Math|Vector|MakeVector (+ (.x cpv) (* (- (.x cvl) (.x cpv)) cka)) (+ (.y cpv) (* (- (.y cvl) (.y cpv)) cka)) (.z cvl)))
  {sa('SetRouteB', vil, ':RouteB (@GetTmpRoute)')}
  {sa('StopWander', vil)}
  {sa('StartRoute', vil, ':Route 1 :Speed 110.0 :HideAtEnd false')}
  {talk(CLOSING_A[3:])}
  {sa('FaceActor', vil, f':Target {PLAYER}')}
  (bind gvl (Transformation|GetActorLocation {vil}))
  (bind gpl (Transformation|GetActorLocation {PLAYER}))
  (Transformation|SetWorldLocation :self (@GetVillainGlow) :NewLocation (Math|Vector|MakeVector (/ (+ (.x gvl) (.x gpl)) 2.0) (/ (+ (.y gvl) (.y gpl)) 2.0) (+ (.z gvl) 55.0)))
  {vglow.format(320.0)}
  {sfx('S_Glow', 0.25)}
  {wait(0.09)}
  {vglow.format(0.0)}
  {wait(0.14)}
  {vglow.format(620.0)}
  {wait(0.12)}
  {vglow.format(110.0)}
  {wait(0.1)}
  {vglow.format(0.0)}
  {wait(0.6)}
  {talk([CLOSING_GLOW])}
  {talk(CLOSING_B[:4])}
  {sa('SetRouteB', vil, ':RouteB (@GetVillainBack)')}
  {sa('StartRoute', vil, ':Route 1 :Speed 110.0 :HideAtEnd false')}
  {talk(CLOSING_B[4:])}
  (@SetbTalkDone true)
  (@PlayerFreeze false)
  (@SetStage 6)
  (@LineGo (@GetRouteArmory) false)
  (@Objective "Follow the soldier to the armory"))
(event Custom|ArmoryEnter
  (@Objective "Take your gear from the counter [E]   (Tab: notebook)")
  {talk(QM_GREET)})
(event Custom|ArmoryDone
  (@Objective "Go back to the soldier - he takes you to the hangar   (or try the firing range)")
  {talk(QM_DONE)})
(event Custom|ArmoryExit
  {sa('FaceActor', ea, f':Target {PLAYER}')}
  {say(*ARMORY_EXIT)}
  (@Objective "Follow the soldier")
  (@LineGo (@GetRouteToLift) false))
(event Custom|QMTalk
  {sa('FaceActor', '(@GetQuartermaster)', f':Target {PLAYER}')}
  (if (@GetbArmoryDone)
    {say(QM_AGAIN_DONE, SOLDIER, 3.5)}
    (else {say(QM_AGAIN_EARLY, SOLDIER, 3.0)})))
(event Custom|HangarIntro
  (Grifinik|ReachCheckpoint :Mission "offshore" :Checkpoint "squad")
  {sa('StopWander', kade)}
  {sa('FaceActor', kade, f':Target {PLAYER}')}
  (@SetBusyUntil (+ {NOW} 10.0))
  (if (@GetbRefused)
    {talk([KADE_GREET_REFUSED])}
    (else {talk([KADE_GREET_ANSWERED])}))
  {talk([KADE_MEET])}
  (@SetBusyUntil 0.0)
  (@Objective "Meet your squad - look at each of them, [E] to talk  (0 of 6)"))
(event Custom|SquadReady
  (Grifinik|ReachCheckpoint :Mission "offshore" :Checkpoint "helicopter")
  (@Objective "")
  {talk(SQUAD_READY[:1])}
  (@SetbShutterOpening true)
  {sfx('S_Elevator_Hum', 0.5)}
  {say(*SHUTTER_LINE)}
  {wait(3.0)}
  {talk(SQUAD_READY[1:])}
  (@SquadFollow)
  (@Objective "Follow your squad to the helicopter on the helipad"))
(event Custom|Banter1
  {talk(BANTER1)})
(event Custom|Banter2
  {talk(BANTER2)})
(event Custom|BoardSquad
  (@Objective "")
  (@SetbSquadFollowing false)
  {say(*BOARD_SQUAD)}
  (for bm (@GetSquad)
    {sa('StopFollow', 'bm')}
    {sa('StartRoute', 'bm', ':Route 0 :Speed 200.0 :HideAtEnd false')})
  {wait(5.5)}
  {sa('FaceActor', kade, f':Target {PLAYER}')}
  {say(*BOARD_INVITE)}
  (Collision|SetActorEnableCollision (@GetHeliDoorPoint) true)
  (@SetbCanBoard true)
  (@Objective "Climb into the helicopter [E]"))
(event Custom|Board
  (@Objective "")
  (@SetbCanBoard false)
  (Grifinik|MarkMissionComplete :Mission "offshore")
  (@PlayerFreeze true)
  (Collision|SetActorEnableCollision (@GetHeliDoorPoint) false)
  (@PlacePlayer (@GetPlayerSeat) 0.0)
  {sa('StopWander', kade)}
  (Transformation|SetActorLocation :self {kade} :NewLocation (@GetKadeSeat) :bTeleport true)
  (@BP_OffshoreHeli.SetRotorSpeed :self (@GetHeli) :RotorSpeed 340.0)
  {talk(BOARDED[:1])}
  (@Fade 0.0 1.0 2.5)
  {talk(BOARDED[1:])}
  (@Objective "")
  (@BigText "END OF MISSION 2 - THE ASSIGNMENT" 30.0)
  {wait(6.5)}
  (Grifinik|OpenWorldMap))
(event Custom|Lightning
  (@SetFlashes (+ (@GetFlashes) 1))
  (Rendering|Components|Light|SetIntensity (@GetSeaFlash) 4000000.0)
  (Rendering|Material|SetScalarParameterValue "/Game/Art/Env/Materials/MPC_Weather.MPC_Weather" "SeaFlash" 1.0)
  (Rendering|Components|Light|SetIntensity (@GetDeckFlash) 500000.0)
  {wait(0.07)}
  (Rendering|Components|Light|SetIntensity (@GetSeaFlash) 0.0)
  (Rendering|Material|SetScalarParameterValue "/Game/Art/Env/Materials/MPC_Weather.MPC_Weather" "SeaFlash" 0.0)
  (Rendering|Components|Light|SetIntensity (@GetDeckFlash) 0.0)
  {wait(0.12)}
  (Rendering|Components|Light|SetIntensity (@GetSeaFlash) 2500000.0)
  (Rendering|Material|SetScalarParameterValue "/Game/Art/Env/Materials/MPC_Weather.MPC_Weather" "SeaFlash" 0.6)
  (Rendering|Components|Light|SetIntensity (@GetDeckFlash) 300000.0)
  {wait(0.05)}
  (Rendering|Components|Light|SetIntensity (@GetSeaFlash) 0.0)
  (Rendering|Material|SetScalarParameterValue "/Game/Art/Env/Materials/MPC_Weather.MPC_Weather" "SeaFlash" 0.0)
  (Rendering|Components|Light|SetIntensity (@GetDeckFlash) 0.0)
  {wait(1.2)}
  (Audio|PlaySound2D :Sound "{snd('S_Thunder')}" :VolumeMultiplier (select (< (.z (Transformation|GetActorLocation {PLAYER})) -500.0) 0.35 0.9)))
(event Custom|StartHall
  (Rendering|SetActorHiddenInGame (@GetHeli) true)
  (@SetbRotorOn false)
  (@BP_Door.SetLockState :self (@GetHallDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetHallDoor))
  (Transformation|SetActorLocation :self {ea} :NewLocation (@GetHallAsideSpot) :bTeleport true)
  {sa('FaceActor', ea, f':Target {vil}')}
  (Transformation|SetActorLocation :self {eb} :NewLocation (@GetEscortBPost) :bTeleport true)
  (@SetStage 4)
  {start_at(1)}
  (@Fade 1.0 0.0 2.0))
(event Custom|StartArmory
  (Rendering|SetActorHiddenInGame (@GetHeli) true)
  (@SetbRotorOn false)
  (@BP_Door.SetLockState :self (@GetHallDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetHallDoor))
  (@SetbInHall true)
  (@SetbTalkDone true)
  (Transformation|SetActorLocation :self {eb} :NewLocation (@GetEscortBPost) :bTeleport true)
  (Transformation|SetActorLocation :self {ea} :NewLocation (@GetArmorySpot) :bTeleport true)
  {start_at(2)}
  (@SetStage 6)
  (@Fade 1.0 0.0 2.0)
  (@GuideArrived))
(event Custom|StartSquad
  (@HeliOnPad true)
  (@SetbInHall true)
  (@SetbTalkDone true)
  (@SetbArmoryDone true)
  (@GiveGear)
  (Transformation|SetActorLocation :self {eb} :NewLocation (@GetEscortBPost) :bTeleport true)
  (Transformation|SetActorLocation :self {ea} :NewLocation (@GetHangarAsideSpot) :bTeleport true)
  (@BP_Door.SetLockState :self (@GetHangarDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetHangarDoor))
  {start_at(3)}
  (@SetStage 11)
  (@Objective "Go into the hangar")
  (@Fade 1.0 0.0 2.0))
(event Custom|StartHeli
  (Grifinik|ReachCheckpoint :Mission "offshore" :Checkpoint "helicopter")
  (@HeliOnPad true)
  (@SetbInHall true)
  (@SetbTalkDone true)
  (@SetbArmoryDone true)
  (@GiveGear)
  (@OpenShutterNow)
  (Transformation|SetActorLocation :self {eb} :NewLocation (@GetEscortBPost) :bTeleport true)
  (Transformation|SetActorLocation :self {ea} :NewLocation (@GetHangarAsideSpot) :bTeleport true)
  (@BP_Door.SetLockState :self (@GetHangarDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetHangarDoor))
  (for hi (range 6)
    (Utilities|Array|Add (@GetMet) hi)
    (Transformation|SetActorLocation :self (Utilities|Array|Get(acopy) (@GetSquad) hi) :NewLocation (Utilities|Array|Get(acopy) (@GetSquadHeliSpots) hi) :bTeleport true))
  {start_at(4)}
  (@SetStage 13)
  (@SquadFollow)
  (@Fade 1.0 0.0 2.0)
  (@Objective "Follow your squad to the helicopter on the helipad")
  {wait(1.0)}
  {say(*HELI_START)})""")
    L.compile_bp(d)

# ---------------------------------------------------------------------------
# Phase 3: the level
# ---------------------------------------------------------------------------

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
SOLIDS = []      # (x0, y0, x1, y1, z0, z1, label) of what blocks walking (for the route checks)
_count = {"n": 0}
_meshes = {}


def mat(name):
    return unreal.load_asset(mat_path(name))


def mesh(path):
    if path not in _meshes:
        _meshes[path] = unreal.load_asset(path)
    return _meshes[path]


def rot(yaw=0.0, pitch=0.0, roll=0.0):
    return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)


def spawn(cls, loc, yaw=0.0, label=None, folder=None):
    a = EAS.spawn_actor_from_class(cls, vec(*loc), rot(yaw))
    if not a:
        raise RuntimeError(f"could not spawn {cls} at {loc}")
    if label:
        a.set_actor_label(label)
    if folder:
        a.set_folder_path(folder)
    return a


def spawn_bo(name, loc, yaw=0.0, label=None, folder=None):
    return spawn(bo_class(name), loc, yaw, label or name, folder)


def spawn_own(name, loc, yaw=0.0, label=None, folder=None):
    return spawn(L.bp_class(name), loc, yaw, label or name, folder)


def setp(obj, **props):
    for k, v in props.items():
        L.try_set(obj, k, v)


def box(label, center, size, material, folder="Geometry", shape=L.CUBE, yaw=0.0, pitch=0.0, roll=0.0,
        collision=None, solid=True, movable=False):
    """Box (or another basic shape), size in cm."""
    if min(size) <= 0.5:
        return None
    _count["n"] += 1
    a = spawn(unreal.StaticMeshActor, center, yaw, label, folder)
    if pitch or roll:
        a.set_actor_rotation(rot(yaw, pitch, roll), False)
    smc = a.static_mesh_component
    if movable:
        smc.set_mobility(unreal.ComponentMobility.MOVABLE)
    smc.set_static_mesh(mesh(shape))
    if material is not None:
        smc.set_material(0, material)
    if collision:
        smc.set_collision_profile_name(collision)
    a.set_actor_scale3d(vec(size[0] / 100.0, size[1] / 100.0, size[2] / 100.0))
    if solid and collision in (None, "BlockAll", "InvisibleWall") and not pitch and not roll and yaw in (0.0, 90.0, -90.0, 180.0):
        sx, sy = (size[0], size[1]) if yaw in (0.0, 180.0) else (size[1], size[0])
        SOLIDS.append((center[0] - sx / 2, center[1] - sy / 2, center[0] + sx / 2, center[1] + sy / 2,
                       center[2] - size[2] / 2, center[2] + size[2] / 2, label))
    return a


def blocker(label, center, size):
    """An invisible wall: stops you (and only you - shots and the look-at trace go through)."""
    a = box(label, center, size, mat("MI_Steel"), "Geometry/Blockers", collision="InvisibleWall")
    a.set_actor_hidden_in_game(True)
    return a


def wall(label, a, b, z0, z1, material, t=20.0, gaps=(), folder="Geometry/Walls"):
    """A wall from a to b (axis-aligned), from z0 to z1. Gaps: (from, to, gap bottom, gap top) along the wall."""
    horizontal = abs(a[1] - b[1]) < 1e-6
    lo, hi = (min(a[0], b[0]), max(a[0], b[0])) if horizontal else (min(a[1], b[1]), max(a[1], b[1]))
    fixed = a[1] if horizontal else a[0]
    cur, i = lo, 0
    pieces = []
    for g0, g1, gz0, gz1 in sorted(gaps):
        if g0 > cur:
            pieces.append((cur, g0, z0, z1))
        if gz0 > z0:
            pieces.append((g0, g1, z0, gz0))
        if gz1 < z1:
            pieces.append((g0, g1, gz1, z1))
        cur = max(cur, g1)
    if cur < hi:
        pieces.append((cur, hi, z0, z1))
    for p0, p1, pz0, pz1 in pieces:
        i += 1
        c = (p0 + p1) / 2
        if horizontal:
            box(f"{label}_{i}", (c, fixed, (pz0 + pz1) / 2), (p1 - p0, t, pz1 - pz0), material, folder)
        else:
            box(f"{label}_{i}", (fixed, c, (pz0 + pz1) / 2), (t, p1 - p0, pz1 - pz0), material, folder)


def point_light(label, loc, lumens, radius, rgb, shadows=False, folder="Lights"):
    a = spawn(unreal.PointLight, loc, 0.0, label, folder)
    c = a.get_component_by_class(unreal.PointLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    setp(c, intensity_units=unreal.LightUnits.LUMENS)
    setp(c, intensity=float(lumens), attenuation_radius=float(radius),
         light_color=unreal.Color(r=rgb[0], g=rgb[1], b=rgb[2], a=255), cast_shadows=shadows)
    return a


def spot_light(label, loc, target, lumens, radius, cone, rgb, shadows=False, folder="Lights"):
    a = spawn(unreal.SpotLight, loc, 0.0, label, folder)
    a.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(vec(*loc), vec(*target)), False)
    c = a.get_component_by_class(unreal.SpotLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    setp(c, intensity_units=unreal.LightUnits.LUMENS)
    setp(c, intensity=float(lumens), attenuation_radius=float(radius), outer_cone_angle=float(cone),
         light_color=unreal.Color(r=rgb[0], g=rgb[1], b=rgb[2], a=255), cast_shadows=shadows)
    return a


def lamp(label, loc, lumens, radius, rgb, glow="MI_LampCold", size=(30, 30, 12), folder="Lights", light_at=None,
         shadows=False):
    """A light with a small glowing fitting you can see. light_at: where the light is, for a lamp on a wall (right at the
    wall it would burn a white spot into it). Without it the light hangs 95 cm under the lamp: 25 cm under a ceiling it
    burnt a white spot into that too."""
    box(label + "_Fitting", loc, size, mat(glow), folder, collision="NoCollision", solid=False)
    return point_light(label, light_at or (loc[0], loc[1], loc[2] - 95), lumens, radius, rgb, shadows, folder)


def sign(text, loc, yaw, size=40.0, rgb=(255, 220, 120), plate=True):
    """Text facing +X of its yaw, on a dark plate (so you can read it next to a lamp too)."""
    a = spawn(unreal.TextRenderActor, loc, yaw, "Sign_" + text.replace(" ", "_")[:24], "Signs")
    c = a.get_component_by_class(unreal.TextRenderComponent)
    try:
        c.set_text(unreal.Text(text))
    except Exception:
        setp(c, text=unreal.Text(text))
    setp(c, world_size=size, text_render_color=unreal.Color(r=rgb[0], g=rgb[1], b=rgb[2], a=255))
    try:
        c.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
    except Exception:
        setp(c, horizontal_alignment=unreal.HorizTextAligment.EHTA_CENTER)
    if plate:
        at, size = L.plate_behind(a)
        box("SignPlate_" + text.replace(" ", "_")[:24], at, size, mat("MI_Black"), "Signs", collision="NoCollision", solid=False)
    return a


def door(label, loc, yaw, material, **props):
    dr = spawn_bo("BP_Door", loc, yaw, label, "Gameplay/Doors")
    m = [c for c in dr.get_components_by_class(unreal.StaticMeshComponent) if c.get_name().startswith("DoorMesh")]
    if m and not env_art.door_look(m[0], material):
        m[0].set_material(0, material)
    setp(dr, **props)
    return dr


MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"
QUINN = "/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple.SKM_Quinn_Simple"


_slung = []   # the slung rifles' parts made by person() (the teaser hides them when the squad raises their rifles)


def sling_rifle(body, label, folder, real=False):
    """A rifle slung across the back (behind the soldier's backpack), and its strap across the chest: plain boxes
    placed by the body (its mesh space: +Y forward, -X right, z up from the feet; the backpack: y -25 to -14,
    z 120 to 150; the vest's front: y +15) and attached to the soldier's root, so they go where it goes. (Not to the
    body itself: the Blueprint makes the body anew when the level loads, and things attached to it lose their place.)
    real: a realistic body: no backpack, no strap over its full chest, the rifle has a stock instead. It lies on the
    vest, steeper so that its ends stay near the body (measured on Squad_v2.blend in the squad's idle pose, MM_Idle,
    from the game: the vest's back is at y -17, the pack on it, z 114 to 132, at y -20; so the rifle's flat side at
    y -18.5 lies almost on the vest and is pressed a little into the soft pack)."""
    pitch = -58.0 if real else -38.0
    c, s_ = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    root = body.get_owner().root_component
    bw = body.get_world_transform()
    parts = []
    if real and env_art.art_mesh("SM_Rifle_Slung"):
        # the real rifle and its strap (fitted on the squad's idle pose), both at the same place in the mesh space
        want = unreal.Transform(vec(-0.7, -24.0, 117.5), rot(180.0, 58.0, 0.0), vec(1, 1, 1))
        for n, m in (("Rifle", "SM_Rifle_Slung"), ("Strap", "SM_Rifle_Sling")):
            part = box(f"{label}_{n}", (0.0, 0.0, 0.0), (100.0, 100.0, 100.0), None, f"{folder}/Rifles",
                       collision="NoCollision", solid=False, movable=True)
            env_art.wear(part.static_mesh_component, env_art.art_mesh(m))
            part.set_actor_transform(unreal.MathLibrary.compose_transforms(want, bw), False, True)
            part.attach_to_component(root, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                                     unreal.AttachmentRule.KEEP_WORLD, False)
            parts.append(part)
        _slung.extend(parts)
        return parts
    # name, centre (mesh space), offset along the rifle / up from it, size
    at = (-6.0, -21.5, 126.0) if real else (0.0, -30.0, 128.0)
    pieces = [("Rifle", at, (0.0, 0.0), (52.0 if real else 74.0, 6.0, 8.0 if real else 11.0)),
              ("Barrel", at, (-36.0 if real else -47.0, 2.0), (22.0, 3.0, 3.0)),
              ("Mag", at, (-4.0 if real else 8.0, -9.0), (6.0, 4.0, 12.0)),
              ("Stock", at, (35.0, -1.5), (20.0, 4.0, 11.0)) if real else
              ("Strap", (0.0, 16.5, 128.0), (0.0, 0.0), (62.0, 1.5, 4.0))]
    for n, centre, (lx, lz), size in pieces:
        part = box(f"{label}_{n}", (0.0, 0.0, 0.0), size, mat("MI_Black"), f"{folder}/Rifles", collision="NoCollision",
                   solid=False, movable=True)
        want = unreal.Transform(vec(centre[0] + lx * c - lz * s_, centre[1], centre[2] + lx * s_ + lz * c),
                                rot(0.0, pitch, 0.0), vec(size[0] / 100.0, size[1] / 100.0, size[2] / 100.0))
        part.set_actor_transform(unreal.MathLibrary.compose_transforms(want, bw), False, True)
        part.attach_to_component(root, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                                 unreal.AttachmentRule.KEEP_WORLD, False)
        parts.append(part)
    _slung.extend(parts)
    return parts


def person(label, loc, yaw, group, name, scale=1.0, rifle=True, quinn=False, folder="People", slung=False, **props):
    """A faction soldier (BP_Soldier) in the group's realistic body (import_characters.py, bo_lib.PEOPLE), or as a
    tinted mannequin in the grey kit with red stripes (the General; everyone when the bodies are not imported).
    rifle: in their hands, ready (the aiming pose; with bCalm=True they hold it low); slung: on their back (and they
    stand and walk relaxed)."""
    a = spawn_bo("BP_Soldier", (loc[0], loc[1], loc[2]), yaw, label, folder)
    a.set_actor_scale3d(vec(0.55, 0.55, 1.8))
    smc = a.static_mesh_component
    smc.set_material(0, mat("MI_Black"))
    smc.set_collision_profile_name("OverlapAllDynamic")   # (solid for you in the game: GrifinikManners.cpp)
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        if c.get_name().startswith("Head"):
            c.set_collision_profile_name("NoCollision")
            c.set_visibility(False)
    real = L.real_body(group)
    if real:
        m, ma = real
        mb = L.second_material(group)
    else:
        m = mesh(QUINN if quinn else MANNY)
        ma, mb = mat(f"MI_Body_{group}_A"), mat(f"MI_Body_{group}_B")
    setp(a, bUseBody=True, BodyScale=float(scale), AnimSet=1 if rifle else 0, BodyMesh=m, BodyMatA=ma, BodyMatB=mb,
         bRealBody=bool(real), DisplayName=name, MoveSpeed=150.0, bSweepRoute=False, **props)
    sk = [c for c in a.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name().startswith("Body")]
    if sk:   # only for the editor view: the Blueprint applies these at BeginPlay
        try:
            sk[0].set_skeletal_mesh_asset(m)
        except Exception:
            L.try_set(sk[0], "skeletal_mesh_asset", m)
        sk[0].set_material(0, ma)
        sk[0].set_material(1, mb)
        sk[0].set_relative_scale3d(vec(scale, scale, scale))
        sk[0].set_visibility(True)
        if slung:
            sling_rifle(sk[0], label, folder, real=bool(real))
    smc.set_visibility(False)
    return a


def talk_point(label, loc, scale, topic, prompt, attach_to=None):
    t = spawn_bo("BP_TalkPoint", loc, 0.0, label, "Gameplay/TalkPoints")
    t.set_actor_scale3d(vec(*scale))
    setp(t, Topic=topic, Prompt=prompt)
    if attach_to:
        t.attach_to_actor(attach_to, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                          unreal.AttachmentRule.KEEP_WORLD, False)
    return t


def railing(label, a, b, z=0.0):
    """A deck railing from a to b (posts, two rails) with an invisible wall behind it."""
    horizontal = abs(a[1] - b[1]) < 1e-6
    length = abs(b[0] - a[0]) if horizontal else abs(b[1] - a[1])
    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    n = max(1, int(length // 300))
    rail = mat("MI_Rail")
    for i in range(n + 1):
        t = i / n
        px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        box(f"{label}_Post{i}", (px, py, z + 55), (8, 8, 110), rail, "Deck/Railing", shape=L.CYLINDER, solid=False)
    for k, hz in enumerate((60.0, 108.0)):
        sz = (length, 6, 6) if horizontal else (6, length, 6)
        box(f"{label}_Rail{k}", (cx, cy, z + hz), sz, rail, "Deck/Railing", collision="NoCollision", solid=False)
    bsz = (length, 20, 400) if horizontal else (20, length, 400)
    blocker(f"{label}_Block", (cx, cy, z + 200), bsz)


def fence(label, a, b):
    """A low steel fence (you see over it) with an invisible wall."""
    horizontal = abs(a[1] - b[1]) < 1e-6
    length = abs(b[0] - a[0]) if horizontal else abs(b[1] - a[1])
    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    n = max(1, int(length // 250))
    st = mat("MI_Steel")
    for i in range(n + 1):
        t = i / n
        px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        box(f"{label}_Post{i}", (px, py, 90), (8, 8, 180), st, "Deck/Fence", shape=L.CYLINDER, solid=False)
    for k, hz in enumerate((40.0, 110.0, 175.0)):
        sz = (length, 4, 4) if horizontal else (4, length, 4)
        box(f"{label}_Rail{k}", (cx, cy, hz), sz, st, "Deck/Fence", collision="NoCollision", solid=False)
    bsz = (length, 20, 400) if horizontal else (20, length, 400)
    blocker(f"{label}_Block", (cx, cy, 200), bsz)


def container(label, center, yaw, colour, stack=1):
    for k in range(stack):
        size = (600, 240, 255)
        box(f"{label}_{k}", (center[0], center[1], 128 + 258 * k), size, mat(colour), "Deck/Containers", yaw=yaw)
        # ribs so it reads as a container
        for j in range(5):
            off = -240 + 120 * j
            dx, dy = (off, 0) if yaw in (0.0, 180.0) else (0, off)
            rs = (8, 248, 250) if yaw in (0.0, 180.0) else (248, 8, 250)
            box(f"{label}_{k}_Rib{j}", (center[0] + dx, center[1] + dy, 128 + 258 * k), rs, mat("MI_Steel"),
                "Deck/Containers", collision="NoCollision", solid=False)


def build_deck():
    deck, hull = mat("MI_Deck"), mat("MI_Hull")
    D = "Deck"
    box("Deck_Slab", (0, 0, -20), (5200, 4400, 40), deck, D, solid=False)
    # the helipad: a dark disc with a yellow ring and a white H, little green lights around it
    hx, hy = HP
    box("Helipad", (hx, hy, 1.0), (1400, 1400, 2), mat("MI_Pad"), D, shape=L.CYLINDER, collision="NoCollision", solid=False)
    box("Helipad_Ring", (hx, hy, 0.6), (1480, 1480, 2), mat("MI_Rail"), D, shape=L.CYLINDER, collision="NoCollision", solid=False)
    for n, dx, dy, sx, sy in (("H_L", -170, 0, 50, 400), ("H_R", 170, 0, 50, 400), ("H_M", 0, 0, 340, 50)):
        box(f"Helipad_{n}", (hx + dx, hy + dy, 2.5), (sx, sy, 2), mat("MI_White"), D, collision="NoCollision", solid=False)
    for i in range(12):
        a = math.radians(i * 30)
        box(f"Helipad_Light{i}", (hx + math.cos(a) * 760, hy + math.sin(a) * 760, 5), (14, 14, 10), mat("MI_LampGreen"),
            D, shape=L.SPHERE, collision="NoCollision", solid=False)
    point_light("Light_Pad_Green1", (hx, hy + 760, 60), 350, 700, (60, 255, 90), folder="Lights/Deck")
    point_light("Light_Pad_Green2", (hx, hy - 760, 60), 350, 700, (60, 255, 90), folder="Lights/Deck")
    # painted on the deck beside the way to the pad; you read it from there (its top points to the training area)
    sign("HELIDECK", (hx + 870, hy - 330, 1.5), 90.0, 70.0, (200, 200, 190), plate=False).set_actor_rotation(
        unreal.Rotator(roll=0.0, pitch=90.0, yaw=90.0), False)

    # the deck's edges: railings; the helipad area is open to the sea on three sides
    railing("Rail_West", (-2600, -2200), (-2600, 2200))
    railing("Rail_North", (-2600, 2200), (-800, 2200))
    railing("Rail_South", (-2600, -2200), (-800, -2200))
    railing("Rail_NorthEast", (1400, 2200), (2600, 2200))
    railing("Rail_SouthEast", (900, -2200), (2600, -2200))
    railing("Rail_East", (2600, -2200), (2600, 2200))
    railing("Rail_SouthTrain", (-800, -2200), (900, -2200))
    # the walkway from the helipad to the tower: the hangar wall on the north, a fence (training area) on the south
    fence("Fence_Walk", (-800, -500), (900, -500))
    fence("Fence_West", (-800, -2200), (-800, -500))
    blocker("Block_FenceTower", (900, -550, 200), (20, 140, 400))
    blocker("Block_TowerEastS", (2300, -600, 200), (620, 20, 400))
    blocker("Block_TowerEastN", (2300, 600, 200), (620, 20, 400))
    # containers east of the hangar and behind the tower (closing the walkway off)
    container("Cont_E1", (1700, 830), 0.0, "MI_ContBlue", 2)
    container("Cont_E2", (2300, 830), 0.0, "MI_ContRed", 1)
    container("Cont_E3", (1900, 1500), 90.0, "MI_ContGreen", 2)
    container("Cont_E4", (2350, 1700), 90.0, "MI_ContGrey", 1)
    blocker("Block_EastGap", (2000, 650, 200), (1200, 20, 400))
    container("Cont_S1", (1500, -1200), 0.0, "MI_ContRed", 2)
    container("Cont_S2", (2200, -1700), 90.0, "MI_ContBlue", 1)
    container("Cont_W1", (-2000, 1800), 0.0, "MI_ContGrey", 1)
    container("Cont_W2", (-2150, -1750), 90.0, "MI_ContGreen", 1)
    for i, (x, y) in enumerate(((-1100, -1500), (-1300, 1500), (-1950, 1350), (300, 400), (-500, 450))):
        box(f"Deck_Crate{i}", (x, y, 50), (110, 110, 100), mat("MI_Crate"), D)
    # a crane on the east side
    box("Crane_Base", (2250, -400, 300), (260, 260, 600), mat("MI_Rail"), D)
    box("Crane_Cab", (2250, -400, 680), (300, 220, 160), mat("MI_Steel"), D)
    box("Crane_Boom", (1700, -400, 1050), (1600, 50, 60), mat("MI_Rail"), D, pitch=20.0, solid=False)
    # pipes along the edges
    for i, (a, b) in enumerate((((-2550, -2150), (-2550, 2150)), ((1000, -2150), (2550, -2150)))):
        horizontal = abs(a[1] - b[1]) < 1
        ln = abs(b[0] - a[0]) if horizontal else abs(b[1] - a[1])
        box(f"Deck_Pipe{i}", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 22), (ln, 22, 22) if horizontal else (22, ln, 22),
            mat("MI_Steel"), D, solid=False)

    # the hull: walls from the deck down to the bottom of the platform (the command hall's window in the west one)
    z0, z1 = -1500.0, -40.0
    wall("Hull_West", (-2610, -2200), (-2610, 2200), z0, z1, hull, gaps=[(-850, 850, -940, -500)], folder="Hull")
    wall("Hull_East", (2610, -2200), (2610, 2200), z0, z1, hull, folder="Hull")
    wall("Hull_North", (-2600, 2210), (2600, 2210), z0, z1, hull, folder="Hull")
    wall("Hull_South", (-2600, -2210), (2600, -2210), z0, z1, hull, folder="Hull")
    box("Hull_Bottom", (0, 0, -1520), (5240, 4440, 40), hull, "Hull", solid=False)
    for i, (x, y) in enumerate(((-2200, -1800), (-2200, 1800), (2200, -1800), (2200, 1800))):
        box(f"Leg{i}", (x, y, -2400), (450, 450, 1800), hull, "Hull", shape=L.CYLINDER, solid=False)
    box("Brace_W", (-2200, 0, -2200), (120, 3600, 120), hull, "Hull", solid=False)
    box("Brace_E", (2200, 0, -2200), (120, 3600, 120), hull, "Hull", solid=False)
    box("Brace_N", (0, 1800, -2300), (4400, 120, 120), hull, "Hull", solid=False)
    box("Brace_S", (0, -1800, -2300), (4400, 120, 120), hull, "Hull", solid=False)
    # the sea: a huge dark plane that rises and falls a little (the director moves it)
    box("Sea", (0, 0, SEA_Z - 5), (90000, 90000, 10), unreal.load_asset(mat_path("M_Sea")), "Sea",
        collision="NoCollision", solid=False, movable=True)

    # the training area behind the fence (you only see it)
    box("Train_Mat", (0, -1350, 1), (1500, 1500, 2), mat("MI_Pad"), "Deck/Training", collision="NoCollision", solid=False)
    for i, x in enumerate((-400, 0, 400)):
        box(f"Train_Bar{i}_L", (x - 80, -1000, 120), (10, 10, 240), mat("MI_Steel"), "Deck/Training", solid=False)
        box(f"Train_Bar{i}_R", (x + 80, -1000, 120), (10, 10, 240), mat("MI_Steel"), "Deck/Training", solid=False)
        box(f"Train_Bar{i}_T", (x, -1000, 235), (170, 8, 8), mat("MI_Steel"), "Deck/Training", solid=False)
    for i, x in enumerate((300, 520, 740)):
        box(f"Train_Target{i}", (x, -2120, 110), (60, 6, 90), mat("MI_Target"), "Deck/Training", solid=False)
    sign("TRAINING AREA", (0, -520, 230), 90.0, 45.0, plate=False)

    # the tower: the elevator down into the platform
    T = "Tower"
    tx0, ty0, tx1, ty1 = TOWER
    wall("Tower_W", (tx0, ty0), (tx0, ty1), 0, 500, mat("MI_Steel"), gaps=[(-110, 110, 0, 300)], folder=T)
    wall("Tower_E", (tx1, ty0), (tx1, ty1), 0, 500, mat("MI_Steel"), folder=T)
    wall("Tower_N", (tx0, ty1), (tx1, ty1), 0, 500, mat("MI_Steel"), folder=T)
    wall("Tower_S", (tx0, ty0), (tx1, ty0), 0, 500, mat("MI_Steel"), folder=T)
    box("Tower_Roof", ((tx0 + tx1) / 2, (ty0 + ty1) / 2, 510), (tx1 - tx0 + 20, ty1 - ty0 + 20, 20), mat("MI_Steel"), T, solid=False)
    sign("A-1  COMMAND", (tx0 - 12, 0, 360), 180.0, 45.0)
    lamp("Light_TowerDoor", (tx0 - 30, 0, 330), 1200, 900, (255, 225, 180), "MI_LampWarm", light_at=(tx0 - 140, 0, 300))
    lamp("Light_TowerIn", (1200, 0, 494), 3000, 900, (220, 230, 255))
    box("Tower_Lockers", (1300, 560, 110), (400, 60, 220), mat("MI_Steel"), T)
    box("Tower_Desk", (1150, -480, 45), (250, 100, 90), mat("MI_Table"), T)
    build_cabin(0.0, "LiftTop")

    # the hangar on the north side (its personnel door is locked until your squad waits inside)
    H = "Hangar"
    hx0, hy0, hx1, hy1 = HANGAR
    sh = mat("MI_Shutter")
    wall("Hangar_S", (hx0, hy0), (hx1, hy0), 0, 600, mat("MI_Steel"), gaps=[(-600, 400, 0, 600), (700, 900, 0, 300)], folder=H)
    wall("Hangar_W", (hx0, hy0), (hx0, hy1), 0, 600, mat("MI_Steel"), folder=H)
    wall("Hangar_E", (hx1, hy0), (hx1, hy1), 0, 600, mat("MI_Steel"), folder=H)
    wall("Hangar_N", (hx0, hy1), (hx1, hy1), 0, 600, mat("MI_Steel"), folder=H)
    box("Hangar_Roof", ((hx0 + hx1) / 2, (hy0 + hy1) / 2, 610), (hx1 - hx0 + 20, hy1 - hy0 + 20, 20), mat("MI_Steel"), H, solid=False)
    sign("HANGAR 1", (800, hy0 - 12, 420), -90.0, 60.0)
    lamp("Light_HangarDoor", (800, hy0 - 30, 340), 1200, 900, (255, 225, 180), "MI_LampWarm",
         light_at=(800, hy0 - 140, 300))
    for i, y in enumerate((1180, 1720)):        # over the painted sign and the cable drums: this side of the deck was black
        lamp(f"Light_HangarSide{i}", (hx0 - 25, y, 540), 1600, 1000, (255, 225, 180), "MI_LampWarm", light_at=(hx0 - 150, y, 470))
    for i, (x, y) in enumerate(((-300, 1100), (-300, 1800), (700, 1100), (700, 1800), (1150, 1450))):
        # the two at the back are strong and cast shadows (or the squad and the helicopter seem to float); all five with
        # shadows would cost twice as much
        back = y == 1800
        if back:       # (a lamp with a shade: it shines down only, or half of its light burns a hole into the roof)
            box(f"Light_Hangar{i}_Fitting", (x, y, 594), (60, 60, 12), mat("MI_LampCold"), "Lights", collision="NoCollision", solid=False)
            spot_light(f"Light_Hangar{i}", (x, y, 570), (x, y, 0), 4900, 1500, 78, (235, 240, 255), True)
        else:
            lamp(f"Light_Hangar{i}", (x, y, 594), 2000, 1500, (235, 240, 255))
    for i, (x, y, sx, sy, sz) in enumerate(((1250, 2050, 220, 180, 200), (1000, 2080, 160, 120, 120),
                                            (-650, 2050, 200, 160, 160), (-650, 1750, 160, 160, 110))):
        box(f"Hangar_Crate{i}", (x, y, sz / 2), (sx, sy, sz), mat("MI_Crate"), H)
    box("Hangar_Bench", (1320, 1400, 43), (120, 500, 100), mat("MI_Table"), H)      # (7 cm in the floor: its model's feet are that short)
    return box("Hangar_Shutter", (-100, hy0, 300), (1000, 30, 600), sh, H, movable=True, solid=False)


def build_cabin(z, label):
    """The elevator cabin at LIFT (open to the west), at floor height z."""
    lx, ly = LIFT
    m = mat("MI_Steel")
    box(f"{label}_Floor", (lx, ly, z + 2), (300, 320, 4), mat("MI_LiftFloor"), "Lift", collision="NoCollision", solid=False)
    wall(f"{label}_N", (lx - 150, ly + 170), (lx + 160, ly + 170), z, z + 400, m, folder="Lift")
    wall(f"{label}_S", (lx - 150, ly - 170), (lx + 160, ly - 170), z, z + 400, m, folder="Lift")
    wall(f"{label}_E", (lx + 160, ly - 170), (lx + 160, ly + 170), z, z + 400, m, folder="Lift")
    box(f"{label}_Header", (lx - 150, ly, z + 350), (20, 340, 100), m, "Lift")
    box(f"{label}_Ceiling", (lx, ly, z + 405), (320, 340, 10), mat("MI_Ceil"), "Lift", solid=False)
    lamp(f"Light_{label}", (lx, ly, z + 395), 2500, 600, (230, 235, 255))
    sign("ELEVATOR", (lx - 165, ly, z + 330), 180.0, 30.0)


def room_exposure(name, room, z0, z1, darkest, folder, blend=200.0):
    """The eyes don't get used to the dark below this in one room (EV100; higher = the room looks darker)."""
    x0, y0, x1, y1 = room
    v = spawn(unreal.PostProcessVolume, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), 0.0, name, folder)
    o, e = v.get_actor_bounds(False)
    if min(e.x, e.y, e.z) < 1.0:
        err(f"{name} has no size")
    else:
        v.set_actor_scale3d(vec((x1 - x0) / 2 / e.x, (y1 - y0) / 2 / e.y, (z1 - z0) / 2 / e.z))
    s = v.get_editor_property("settings")
    s.set_editor_property("override_auto_exposure_min_brightness", True)
    s.set_editor_property("auto_exposure_min_brightness", darkest)
    setp(v, unbound=False, priority=1.0, blend_radius=blend, settings=s)


def build_interior():
    z0 = DZ
    wallm, floor, ceil, hallw = mat("MI_InWall"), mat("MI_InFloor"), mat("MI_Ceil"), mat("MI_HallWall")
    I = "Inside"
    box("In_Floor", (-400, -350, z0 - 20), (4400, 2700, 40), floor, I, solid=False)
    # corridor (y -160..160) from the command hall (x -400) to the elevator (x 1800)
    wall("Cor_N", (-400, 170), (1500, 170), z0, z0 + 400, wallm, folder=I)
    wall("Cor_S", (-400, -170), (1500, -170), z0, z0 + 400, wallm, gaps=[(600, 800, z0, z0 + 300)], folder=I)
    box("Cor_Ceiling", (550, 0, z0 + 410), (1900, 360, 20), ceil, I, solid=False)
    for i, x in enumerate(range(-200, 1500, 400)):
        lamp(f"Light_Cor{i}", (x, 0, z0 + 395), 2200, 700, (225, 232, 255))
    build_cabin(z0, "LiftBottom")
    # locked doors along the corridor (flush on the wall: you never see behind them)
    for lbl, x, msg, sgn in (("Door_Quarters", 300, "Crew quarters. Locked.", "CREW QUARTERS"),
                             ("Door_Mess", 1100, "The mess hall. Locked - it smells of burnt coffee.", "MESS"),
                             ("Door_Comms", -150, "Comms room. Authorized personnel only.", "COMMS")):
        door(lbl, (x, 153, z0), 0.0, mat("MI_Steel"), bLocked=True, LockedMessage=msg)
        sign(sgn, (x, 158, z0 + 330), -90.0, 26.0)
    sign("COMMAND HALL", (-380, 0, z0 + 340), 0.0, 28.0)
    sign("ARMORY", (700, -158, z0 + 330), 90.0, 30.0)

    # the command hall: dark, tall, a huge window onto the storm, a long map table, red banners
    hx0, hy0, hx1, hy1 = HALL
    H = "Hall"
    hz1 = z0 + 550
    wall("Hall_E", (hx1, hy0), (hx1, hy1), z0, hz1, hallw, gaps=[(-110, 110, z0, z0 + 300)], folder=H)
    wall("Hall_N", (hx0, hy1 + 10), (hx1, hy1 + 10), z0, hz1, hallw, folder=H)
    wall("Hall_S", (hx0, hy0 - 10), (hx1, hy0 - 10), z0, hz1, hallw, folder=H)
    box("Hall_Ceiling", ((hx0 + hx1) / 2, 0, hz1 + 10), (hx1 - hx0, hy1 - hy0 + 40, 20), ceil, H, solid=False)
    # the window (in the hull): glass and steel frames
    box("Hall_Window", (hx0 - 10, 0, z0 + 280), (4, 1700, 440), unreal.load_asset(mat_path("M_OffGlass")), H,
        collision="BlockAll", solid=False)
    for i, y in enumerate((-850, -425, 0, 425, 850)):
        box(f"Hall_Mullion{i}", (hx0 - 6, y, z0 + 280), (16, 16, 440), mat("MI_Black"), H, solid=False)
    box("Hall_Transom", (hx0 - 6, 0, z0 + 280), (16, 1700, 14), mat("MI_Black"), H, solid=False)
    box("Hall_Sill", (hx0 + 20, 0, z0 + 55), (60, 1720, 10), mat("MI_Black"), H)
    box("Hall_Carpet", (-1450, 0, z0 + 1), (2000, 220, 2), mat("MI_Carpet"), H, collision="NoCollision", solid=False)
    box("Hall_MapTable", (-1450, 0, z0 + 45), (900, 360, 90), mat("MI_Table"), H)
    box("Hall_Map", (-1450, 0, z0 + 91), (860, 320, 2), mat("MI_Paper"), H, collision="NoCollision", solid=False)
    for i, (x, y, m) in enumerate(((-1700, 60, "MI_Red"), (-1550, -90, "MI_Red"), (-1300, 40, "MI_Black"),
                                   (-1150, -60, "MI_Red"), (-1250, 110, "MI_Black"))):
        box(f"Hall_Marker{i}", (x, y, z0 + 97), (10, 10, 12), mat(m), H, shape=L.CYLINDER, collision="NoCollision", solid=False)
    lamp("Light_MapTable", (-1450, 0, z0 + 380), 900, 700, (255, 210, 160), "MI_LampWarm", (60, 20, 10))
    box("Hall_MapLampRod", (-1450, 0, (z0 + 385 + hz1) / 2), (4, 4, hz1 - z0 - 385), mat("MI_Black"), H, collision="NoCollision", solid=False)
    for i, x in enumerate((-2000, -1550, -1100, -650)):
        for side, y in (("N", hy1 - 5), ("S", hy0 + 5)):
            box(f"Hall_Banner{side}{i}", (x + 225, y, z0 + 300), (60, 6, 420), mat("MI_Carpet"), H, collision="NoCollision", solid=False)
    # warm light along both walls, a little red in the corners, the storm's cold light through the window, and one
    # lamp on the General: still a dark hall, but you see the walls, the banners and his face
    for i, (x, y) in enumerate(((-2150, 680), (-2150, -680), (-800, 680), (-800, -680), (-1475, 680), (-1475, -680))):
        point_light(f"Light_Hall{i}", (x, y, z0 + 430), 3000, 1200, (255, 206, 158), folder="Lights/Hall")
    point_light("Light_HallRed1", (-2450, 900, z0 + 300), 900, 700, (255, 60, 40), folder="Lights/Hall")
    point_light("Light_HallRed2", (-2450, -900, z0 + 300), 900, 700, (255, 60, 40), folder="Lights/Hall")
    point_light("Light_HallDoor", (-550, 0, z0 + 380), 2200, 700, (255, 210, 170), folder="Lights/Hall")
    for i, y in enumerate((-450, 450)):
        point_light(f"Light_HallWindow{i}", (-2520, y, z0 + 330), 1300, 900, (150, 180, 255), folder="Lights/Hall")
    spot_light("Light_HallGeneral", (-1800, -260, z0 + 530), (-2280, 0, z0 + 130), 450, 1100, 26, (255, 226, 196), True,
               "Lights/Hall")
    # the eyes must not get used to the dark in here: it would turn the General's black coat gray and his face white
    room_exposure("PostProcess_Hall", (hx0, hy0, hx1, hy1), z0, hz1, 2.8, "Lights/Hall")

    # the armory (counter with your gear, racks) and the firing range next to it
    ax0, ay0, ax1, ay1 = ARMORY
    # white walls close to the lamps: with the platform's exposure they went almost white and your dark sleeves pale grey
    # (measured on the screen: walls 118 -> 200, sleeve 66 -> 150 of 255); at least one stop darker
    for name, room, darkest in (("PostProcess_Armory", ARMORY, 3.0), ("PostProcess_Range", RANGE, 2.2)):
        room_exposure(name, room, z0, z0 + 400, darkest, "Lights/Armory", blend=100.0)
    A = "Armory"
    wall("Arm_W", (ax0, ay0), (ax0, ay1), z0, z0 + 400, wallm, folder=A)
    wall("Arm_E", (ax1, RANGE[1]), (ax1, ay1), z0, z0 + 400, wallm, folder=A)
    wall("Arm_S", (RANGE[0], ay0), (ax1, ay0), z0, z0 + 400, wallm, gaps=[(1000, 1250, z0, z0 + 300)], folder=A)
    box("Arm_Ceiling", ((RANGE[0] + ax1) / 2, (RANGE[1] + ay1) / 2, z0 + 410), (ax1 - RANGE[0], ay1 - RANGE[1], 20), ceil, A, solid=False)
    box("Arm_Counter", (650, -660, z0 + 47), (800, 70, 95), mat("MI_Table"), A)
    for i, x in enumerate((250, 450, 650, 850, 1050)):
        box(f"Arm_RackE{i}", (ax1 - 24.5, -300 - i * 110, z0 + 140), (30, 90, 220), mat("MI_Steel"), A)
        box(f"Arm_RackGun{i}", (ax1 - 44.5, -300 - i * 110, z0 + 150), (6, 10, 90), mat("MI_Black"), A, collision="NoCollision", solid=False)
        box(f"Arm_Ammo{i}", (ax0 + 50, -300 - i * 110, z0 + 30), (60, 90, 60), mat("MI_ContGreen"), A)
    for i, (x, y) in enumerate(((450, -450), (950, -450), (700, -800))):
        lamp(f"Light_Armory{i}", (x, y, z0 + 395), 3500, 800, (240, 240, 255))
    rx0, ry0, rx1, ry1 = RANGE
    R = "Range"
    wall("Range_W", (rx0, ry0), (rx0, ry1), z0, z0 + 400, wallm, folder=R)
    wall("Range_S", (rx0, ry0), (rx1, ry0), z0, z0 + 400, wallm, folder=R)
    box("Range_Bench", (870, -1300, z0 + 45), (50, 700, 100), mat("MI_Table"), R)
    blocker("Range_Line", (845, -1300, z0 + 200), (20, 800, 400))
    box("Range_Backstop", (rx0 + 25, -1300, z0 + 150), (30, 800, 300), mat("MI_Sand"), R, solid=False)
    sign("FIRING RANGE - EARS ON", (1290, -1300, z0 + 300), 180.0, 28.0)
    for i, (x, y) in enumerate(((800, -1100), (300, -1300), (-150, -1300), (800, -1500))):
        lamp(f"Light_Range{i}", (x, y, z0 + 395), 3000, 900, (240, 240, 255))
    targets = []
    for i, (x, y) in enumerate(((-150, -1580), (-60, -1440), (-200, -1300), (-90, -1160), (-30, -1020))):
        targets.append(spawn_own("BP_RangeTarget", (x, y, z0), 0.0, f"RangeTarget{i}", "Gameplay/Range"))
    return targets


def build_lights():
    # the deck at night: floodlights on poles, a faint moon behind the storm
    for i, (x, y, tx, ty) in enumerate(((-2450, 1950, -1500, 0), (-2450, -1950, -1500, 0), (-850, 1350, -1500, 0),
                                        (-850, -1350, -1500, 0), (850, -2050, 0, -1350), (-750, -2050, 0, -1350))):
        box(f"Flood{i}_Pole", (x, y, 400), (20, 20, 800), mat("MI_Steel"), "Deck/Floodlights", solid=False)
        box(f"Flood{i}_Lamp", (x, y, 800), (60, 60, 40), mat("MI_LampCold"), "Deck/Floodlights", collision="NoCollision", solid=False)
        if i < 4:
            spot_light(f"Light_Flood{i}", (x, y, 780), (tx, ty, 0), 4500, 4500, 65, (205, 220, 255), i < 2, "Lights/Deck")
        else:          # the training ground: warm and bright, an island of light in the night
            spot_light(f"Light_Flood{i}", (x, y, 780), (tx, ty, 0), 12000, 4500, 55, (255, 214, 160), i == 4, "Lights/Deck")
    for i, x in enumerate((-600, 0, 600)):
        lamp(f"Light_Walk{i}", (x, 680, 420), 1500, 1000, (255, 225, 180), "MI_LampWarm", light_at=(x, 580, 390))
    moon = spawn(unreal.DirectionalLight, (0, 0, 3000), 0.0, "Moon", "Lights")
    moon.set_actor_rotation(rot(130.0, -38.0), False)
    mc = moon.get_component_by_class(unreal.DirectionalLightComponent)
    mc.set_mobility(unreal.ComponentMobility.MOVABLE)
    setp(mc, intensity=0.12, light_color=unreal.Color(r=130, g=150, b=200, a=255), cast_shadows=False)
    fog = spawn(unreal.ExponentialHeightFog, (0, 0, SEA_Z), 0.0, "StormFog", "Lights")
    fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
    for k, v in (("fog_density", 0.03), ("fog_height_falloff", 0.05),
                 ("fog_inscattering_luminance", unreal.LinearColor(0.012, 0.016, 0.024, 1.0)),
                 ("start_distance", 1500.0)):
        try:
            fc.set_editor_property(k, v)
        except Exception as e:
            err(f"fog {k}: {e}")
    ppv = spawn(unreal.PostProcessVolume, (0, 0, 200), 0.0, "PostProcess", "Lights")
    setp(ppv, unbound=True)
    s = ppv.get_editor_property("settings")
    for k, v in (("override_auto_exposure_min_brightness", True), ("auto_exposure_min_brightness", 1.0),
                 ("override_auto_exposure_max_brightness", True), ("auto_exposure_max_brightness", 12.0),
                 ("override_vignette_intensity", True), ("vignette_intensity", 0.6)):
        try:
            s.set_editor_property(k, v)
        except Exception as e:
            err(f"post process {k}: {e}")
    setp(ppv, settings=s)


def find_actor(label):
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == label:
            return a
    raise RuntimeError("no actor " + label)


def route(pts, z):
    return [V(x, y, z) for x, y in pts]


def check_route(name, pts, margin=25.0):
    """Every leg of a walking route must be clear of the walls and props (2D, at body height)."""
    for (ax, ay, az), (bx, by, bz) in zip(pts, pts[1:]):
        zz = min(az, bz)
        for x0, y0, x1, y1, z0, z1, label in SOLIDS:
            if z1 < zz - 60 or z0 > zz + 80:
                continue
            # sample along the leg
            n = max(2, int(math.dist((ax, ay), (bx, by)) // 20))
            for k in range(n + 1):
                t = k / n
                px, py = ax + (bx - ax) * t, ay + (by - ay) * t
                if x0 - margin < px < x1 + margin and y0 - margin < py < y1 + margin:
                    err(f"route {name}: the leg ({ax:.0f},{ay:.0f}) -> ({bx:.0f},{by:.0f}) runs into {label}")
                    break
            else:
                continue
            break


# who works in the hangar while you meet your squad: animation, place, yaw (ArtSource/Anims/scripts/work.py). They stay at
# their work, nobody talks to them: a body and a loop, no Blueprint.
WORKERS = (("Mechanic", "A_Work_Kneel", (345.0, 1722.0), 180.0),       # at the left rear wheel of the armoured car (150, 1550)
           ("Foreman", "A_Work_Write", (455.0, 1850.0), -140.0),       # he writes down what is missing
           ("Armourer", "A_Work_Wipe", (1222.0, 1610.0), 0.0))         # at the bench, with a rifle


def worker(label, anim, at, yaw, held):
    """held: (mesh, bone, place, turn) of what lies in the hand, from work_anims.json"""
    seq = unreal.load_asset(f"/Game/Characters/Anims/{anim}") if L.EAL.does_asset_exist(f"/Game/Characters/Anims/{anim}") else None
    real = L.real_body("Squaddie")
    if seq is None or not real:
        err(f"{label}: {anim} or the soldier's body is missing (run make_story_anims -Phase {anim})")
        return None
    # the mesh looks along its own +Y
    a = spawn(unreal.SkeletalMeshActor, (at[0], at[1], 0.0), yaw - 90.0, f"Worker_{label}", "People/Hangar")
    c = a.skeletal_mesh_component
    c.set_skeletal_mesh_asset(real[0])
    c.set_material(0, real[1])
    c.set_material(1, L.second_material("Squaddie"))
    c.set_collision_profile_name("NoCollision")
    c.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    c.set_editor_property("animation_data", unreal.SingleAnimationPlayData(anim_to_play=seq, saved_looping=True, saved_playing=True))
    blocker(f"Worker_{label}_Block", (at[0], at[1], 90.0), (60.0, 60.0, 180.0))
    if held:
        mesh_, bone, place, q = held
        part = box(f"Worker_{label}_{mesh_[3:]}", (at[0], at[1], 120.0), (100.0, 100.0, 100.0), None, "People/Hangar",
                   collision="NoCollision", solid=False, movable=True)
        env_art.wear(part.static_mesh_component, env_art.art_mesh(mesh_))
        part.attach_to_component(c, bone, unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.KEEP_WORLD, False)
        part.set_actor_relative_transform(unreal.Transform(vec(*place), unreal.Quat(*q).rotator(), vec(1, 1, 1)), False, True)
        if mesh_ == "SM_Flashlight":         # its glass is at +X
            lamp_ = spot_light(f"Worker_{label}_Lamp", (at[0], at[1], 120.0), (at[0], at[1] + 100.0, 120.0), 260.0, 420.0, 24.0, (255, 240, 214), folder="People/Hangar")
            lamp_.attach_to_component(part.static_mesh_component, "", unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.KEEP_WORLD, False)
            lamp_.set_actor_relative_transform(unreal.Transform(vec(14.5, 0, 2.9), rot(0, 0, 0), vec(1, 1, 1)), False, True)
    return a


def build_workers():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ArtSource", "Anims", "work_anims.json"), encoding="utf-8") as f:
        held = {n: d["held"] for n, d in json.load(f)["anims"].items()}
    made = [worker(n, anim, at, yaw, held[anim]) for n, anim, at, yaw in WORKERS]
    log(f"people at work in the hangar: {sum(a is not None for a in made)} of {len(WORKERS)}")


def build_people_and_gameplay(targets, shutter):
    zi = DZ + FZ
    P = "People"
    # the helicopter (lands with you, flies off, comes back for the squad)
    heli = spawn_own("BP_OffshoreHeli", (HP[0], HP[1], 0), HELI_YAW, "Helicopter", "Gameplay")
    # (in the hangar stand two armoured cars, gun racks and rifle crates: ArtSource/Env/Tools/hangar.py. Nobody's way may
    # go through them)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ArtSource", "Env", "placement.json"), encoding="utf-8") as f:
        for b in json.load(f)["offshore"]["solid"]:
            (x, y, z), (sx, sy, sz) = b["loc"], b["size"] if round(b["yaw"] / 90.0) % 2 == 0 else (b["size"][1], b["size"][0], b["size"][2])
            SOLIDS.append((x - sx / 2, y - sy / 2, x + sx / 2, y + sy / 2, z - sz / 2, z + sz / 2, f"{b['group']} box at ({x:.0f}, {y:.0f})"))
    door_point = talk_point("Talk_HeliDoor", (DOOR_IN[0] + 20, DOOR_IN[1], 140), (1.4, 1.9, 2.2), HELI_TOPIC,
                            "[E] Climb into the helicopter")
    build_workers()                          # (nobody's way may go through them either)
    # your two escorts: they fly in with you, get out first and wait for you by the helipad (patch_blueprints.py, crew())
    # (only seen with rifles if you refused the phone: the front one is calm, the one behind you aims at you)
    def way_out(seat_x, spot):
        return [V(*heli_world(seat_x, -30.0, 55.0 + FZ)), V(*heli_world(24.0, 0.0, 55.0 + FZ)), V(*heli_world(24.0, 112.0, 55.0 + FZ)),
                V(*heli_world(24.0, 190.0, FZ)), V(*spot, FZ)]
    esc_a = person("Escort_Front", (-1100, -150, FZ), 180.0, "Squaddie", "Soldier", bCalm=True, RouteB=way_out(55.0, (-1100, -150)))
    esc_b = person("Escort_Back", (-1100, 200, FZ), 180.0, "Squaddie", "Soldier", RouteB=way_out(130.0, (-1100, 200)))
    # soldiers training behind the fence, an instructor, two at the target line
    trainees = [person(f"Trainee{i}", (x, y, FZ), -90.0, "Squaddie", "Soldier", rifle=False, folder="People/Training")
                for i, (x, y) in enumerate(((-300, -1300), (100, -1500), (300, -1250), (-100, -1700)))]
    instructor = person("Instructor", (0, -880, FZ), -90.0, "Elite", "Instructor", rifle=False, folder="People/Training")
    shooters = [person(f"Shooter{i}", (x, -1900, FZ), -90.0, "Squaddie", "Soldier", folder="People/Training")
                for i, x in enumerate((400, 650))]
    shoot_target = box("ShootTarget", (520, -2120, 110), (40, 6, 90), mat("MI_Target"), "Deck/Training", solid=False)
    # the command hall: the villain at the window (his back to you), eight elite soldiers along the walls
    villain = person("Villain", (-2280, 0, zi), 180.0, "Villain", VILLAIN, scale=1.1, rifle=False, folder="People/Hall")
    elites = []
    for i, x in enumerate((-2200, -1750, -1300, -850)):
        elites.append(person(f"Elite_N{i}", (x, 880, zi), -90.0, "Elite", "Elite guard", scale=1.04, folder="People/Hall",
                             bCalm=True))
        elites.append(person(f"Elite_S{i}", (x, -880, zi), 90.0, "Elite", "Elite guard", scale=1.04, folder="People/Hall",
                             bCalm=True))
    qm = person("Quartermaster", (700, -790, zi), 90.0, "Squaddie", "Quartermaster", scale=1.02, rifle=False, folder="People/Armory")
    talk_point("Talk_Quartermaster", (700, -790, zi), (0.7, 0.7, 1.8), QM_TOPIC, "QUARTERMASTER   [E] Talk", attach_to=qm)
    # your squad, lined up in the hangar (Kade a step in front)
    line = {0: (780, 1130), 1: (600, 1320), 2: (420, 1320), 3: (960, 1320), 4: (1140, 1320), 5: (780, 1320)}
    scales = {0: 1.03, 1: 0.97, 2: 1.1, 3: 1.0, 4: 0.96, 5: 1.0}
    # they all walk ahead of you to the helicopter (patch_blueprints.py, squad()), in two loose columns: through the big door
    # (x -600 to 400), over the deck, and to a place of their own in a half circle at the helicopter's door, where they wait
    # for you; your way to the door (from the hangar, over (-700, 150)) stays free
    ahead = {i: [V(x, y, FZ) for x, y in pts] for i, pts in {
        2: ((-130, 610), (-640, 575), (-1010, 420)),       # Bronn (round the crate at (-500, 450))
        5: ((-60, 610), (-470, 330), (-1170, 330)),        # Lukas
        4: ((-90, 610), (-430, 300), (-1030, 235)),        # Ash
        1: ((110, 610), (-300, 170), (-820, -110), (-1200, -330)),    # Mira
        3: ((60, 610), (-340, 120), (-780, -60), (-1080, -250)),      # Teo
        0: ((90, 610), (-330, 200), (-800, 10), (-1020, -110))}.items()}   # Kade
    squad = []
    for i, (name, role, _intro, _again) in enumerate(SQUAD_PEOPLE):
        x, y = line[i]
        # (straight to the ground in front of the helicopter's door, where they climb in: GrifinikBoarding.cpp)
        board = [V(*heli_world(2.0, 300.0, FZ)), V(*heli_world(2.0, 160.0, FZ))]
        # (relaxed, rifles slung on their backs: they are your squad, they don't aim at you while they say hello)
        m = person(f"Squad_{name}", (x, y, FZ), -90.0, name, name, scale=scales[i], quinn=name in ("Mira", "Ash"),
                   rifle=False, slung=True, folder="People/Squad", RouteA=board, RouteB=ahead.get(i, []))
        talk_point(f"Talk_{name}", (x, y, FZ), (0.7, 0.7, 1.8), SQUAD_TOPIC + i,
                   f"{name.upper()} - {role}   [E] Talk", attach_to=m)
        squad.append(m)
    # doors
    hall_door = door("Door_Hall", (HALL[2], 0, DZ), 90.0, mat("MI_Red"), bLocked=True)
    armory_door = door("Door_Armory", (700, -170, DZ), 0.0, mat("MI_Steel"), bLocked=True)
    hangar_door = door("Door_Hangar", (800, HANGAR[1], 0), 0.0, mat("MI_Steel"), bLocked=True)
    arm_block = blocker("Armory_Block", (700, -200, DZ + 200), (220, 20, 400))
    # your gear on the armory counter
    items = []
    for k, (iid, key, text, size, m, shape) in enumerate(GEAR):
        x = 330 + k * 130
        it = spawn_bo("BP_Pickup", (x, -655, DZ + 95), 20.0 if k % 2 else -15.0, f"Gear_{key}", "Gameplay/Gear")
        setp(it, ItemId=iid, ExamineText=text, Prompt=f"[E] Take the {key}" if key != "magazines" else "[E] Take the magazines")
        im = [c for c in it.get_components_by_class(unreal.StaticMeshComponent) if c.get_name().startswith("ItemMesh")]
        if im and not env_art.item_look(im[0], *GEAR_MESHES[key]):
            im[0].set_static_mesh(mesh({"cube": L.CUBE, "sphere": L.SPHERE, "cylinder": L.CYLINDER}[shape]))
            im[0].set_material(0, mat(m))
            if shape == "cylinder":   # lying on its side along x
                setp(im[0], relative_rotation=rot(0.0, 90.0), relative_location=vec(0, 0, size[2] / 2),
                     relative_scale3d=vec(size[2] / 100, size[1] / 100, size[0] / 100))
            else:
                setp(im[0], relative_location=vec(0, 0, size[2] / 2),
                     relative_scale3d=vec(size[0] / 100, size[1] / 100, size[2] / 100))
        items.append(it)
    # no DryMin / DryMax boxes: M_Rain is dry under the tower's and the hangar's roof by itself, so from inside you
    # still see the rain through an open door
    spawn_own("BP_Rain", (0, 0, 0), 0.0, "Rain", "Gameplay")
    sea = find_actor("Sea")

    # the routes
    deck_route = route([(-800, -60), (-200, 120), (400, 80), (850, 0), (1250, 0), (LIFT[0] + 50, 60)], FZ)
    corridor = route([(1350, 0), (200, 0), (-250, 0)], zi)
    hall_aside = route([(-560, 0), (-640, 300)], zi)
    armory_route = route([(-560, 0), (-250, 0), (540, -20)], zi)
    to_lift = route([(1000, 0), (1350, 0), (LIFT[0] + 50, 60)], zi)
    to_hangar = route([(1250, 0), (850, 0), (650, 250), (760, 590)], FZ)
    hangar_aside = route([(800, 850), (1020, 960)], FZ)
    for name, pts in (("deck", deck_route), ("corridor", corridor), ("hall", hall_aside), ("armory", armory_route),
                      ("to lift", to_lift), ("to hangar", to_hangar), ("hangar", hangar_aside)):
        check_route(name, [(p.x, p.y, p.z) for p in pts])
    for m in squad:
        pts = m.get_editor_property("RouteA")
        check_route(m.get_actor_label() + " boarding", [(p.x, p.y, p.z) for p in pts[:1]] + [(p.x, p.y, FZ) for p in pts[:1]])
        way = m.get_editor_property("RouteB")
        if way:
            at = m.get_actor_location()
            check_route(m.get_actor_label() + " ahead of you", [(at.x, at.y, at.z)] + [(p.x, p.y, p.z) for p in way])

    starts = [V(-1450, 40, 152), V(-580, 0, DZ + 100), V(480, 60, DZ + 100), V(800, 520, 100), V(650, 420, 100)]
    start_yaws = [0.0, 180.0, -50.0, 90.0, 180.0]
    # (going on from the save: they stand before you, on their way to the helicopter; you: starts[4]. Two of them stood inside the
    # tower here and walked out through its wall until 2 Jan 2027; check_level.py looks at these places now)
    heli_spots = [V(420, 200, FZ), V(60, 110, FZ), V(120, 570, FZ), V(240, 40, FZ), V(160, 255, FZ), V(20, 345, FZ)]
    d = spawn_own("BP_OffshoreDirector", (0, 0, 300), 0.0, "OffshoreDirector", "Gameplay")
    hf = (-6500.0, 2600.0, 1500.0)
    setp(d, Heli=heli, HeliDoorPoint=door_point, EscortA=esc_a, EscortB=esc_b, Villain=villain, Instructor=instructor,
         Quartermaster=qm, ShootTarget=shoot_target, HallDoor=hall_door, ArmoryDoor=armory_door, HangarDoor=hangar_door,
         ArmoryBlock=arm_block, Shutter=shutter, Sea=sea, HallFace=find_actor("Hall_MapTable"),
         HeliPad=V(HP[0], HP[1], 0), HeliFrom=V(*hf),
         HeliFromYaw=math.degrees(math.atan2(HP[1] - hf[1], HP[0] - hf[0])),
         HeliExit=V(-9500, -3500, 2600), HeliExitYaw=-160.0, SeatLocal=V(*SEAT_LOCAL),
         PlayerSeat=V(*PLAYER_SEAT), KadeSeat=V(*KADE_SEAT), TrainCenter=V(0, -1450, FZ),
         SeaFlashSpot=V(-7000, 0, -400), DeckFlashSpot=V(0, 0, 3500),
         ArmoryMin=V(ARMORY[0], ARMORY[1], DZ - 100), ArmoryMax=V(ARMORY[2], ARMORY[3], DZ + 500),
         RangeMin=V(RANGE[0], RANGE[1], DZ - 100), RangeMax=V(RANGE[2], RANGE[3], DZ + 500),
         HallMin=V(HALL[0], HALL[1], DZ - 100), HallMax=V(HALL[2] - 60, HALL[3], DZ + 700),
         TowerMin=V(TOWER[0], TOWER[1], -100), TowerMax=V(TOWER[2], TOWER[3], 600),
         HangarMin=V(HANGAR[0], HANGAR[1] + 40, -100), HangarMax=V(HANGAR[2], HANGAR[3], 700),
         EscortBPost=V(-640, -300, zi), HallAsideSpot=V(-640, 300, zi), ArmorySpot=V(540, -20, zi),
         HangarAsideSpot=V(1020, 960, FZ),
         Elites=elites, Trainees=trainees, Shooters=shooters, Squad=squad, ArmoryItems=items,
         RouteDeck=deck_route, RouteCorridor=corridor, HallAside=hall_aside, RouteArmory=armory_route,
         RouteToLift=to_lift, RouteHangar=to_hangar, HangarAside=hangar_aside,
         StartSpots=starts, StartYaws=start_yaws, SquadHeliSpots=heli_spots,
         VillainBack=[V(-2280, 0, zi)])
    log(f"people: {len(elites)} elite guards, {len(squad)} in the squad, {len(trainees) + len(shooters) + 1} training; "
        f"{len(items)} things on the counter, {len(targets)} range targets")
    return d


def new_level(path=MAP):
    if L.EAL.does_asset_exist(path):
        if not LES.load_level(path):
            raise RuntimeError("could not load " + path)
        keep = (unreal.WorldSettings,)
        actors = [a for a in EAS.get_all_level_actors() if not isinstance(a, keep)]
        EAS.destroy_actors(actors)
        log(f"cleared {len(actors)} old actors")
        return
    L.open_blank_map()
    L.ensure_dir(L.MAP_DIR)
    ok = False
    try:
        ok = LES.new_level(path, False)
    except TypeError:
        ok = LES.new_level(path)
    if not ok:
        raise RuntimeError("new_level failed")


def level_phase():
    for n in ("BP_OffshoreDirector", "BP_OffshoreHeli", "BP_RangeTarget", "BP_Rain"):
        if not L.EAL.does_asset_exist(L.bp_path(n)):
            raise RuntimeError(f"{n} is missing: run the assets and graphs phases first")
    new_level()
    shutter = build_deck()
    targets = build_interior()
    build_lights()
    spawn(unreal.PlayerStart, (-1450, 40, 160), 0.0, "PlayerStart", "Gameplay")
    build_people_and_gameplay(targets, shutter)
    env_art.dress("offshore")
    mood.apply("offshore")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    setp(world.get_world_settings(), default_game_mode=bo_class("BP_BreakoutGameMode"))
    if not LES.save_current_level():
        err("save_current_level returned False")
    log(f"level built: {_count['n']} boxes")


# ---------------------------------------------------------------------------
# The teaser level: the edge of the abandoned city, in daylight
# ---------------------------------------------------------------------------

def ruin(label, x0, x1, side, height, depth, rng, folder="City/Ruins"):
    """A ruined block on one side of the street (side +1: y > 0): a concrete frame - columns and floor slabs, some of
    them broken or gone - in front of its dark, burnt-out core, and rubble at its feet."""
    yf = side * 820.0                    # the facade line
    w, cx = x1 - x0, (x0 + x1) / 2
    core_h = height * rng.uniform(0.7, 0.95)
    box(f"{label}_Core", (cx, side * (820.0 + 230.0 + (depth - 230.0) / 2), core_h / 2), (w - 60, depth - 230, core_h),
        mat("MI_RuinDark"), folder)
    ncol = max(2, int(round(w / 380.0)) + 1)
    for c in range(ncol):
        x = x0 + 25 + (w - 50) * c / (ncol - 1)
        h = height if rng.random() > 0.3 else height * rng.uniform(0.35, 0.8)
        box(f"{label}_Col{c}", (x, yf + side * 25, h / 2), (45, 45, h), mat("MI_RuinWall"), folder)
    for k in range(1, int(height // 340) + 1):
        z = k * 340.0
        if z > height - 60:
            break
        r = rng.random()
        if r < 0.15 and k > 1:
            continue                     # this floor is gone
        if r < 0.5:
            # broken off: only a part of it is left, now and then hanging down
            cut = rng.uniform(0.3, 0.7)
            a, b = (x0, x0 + w * cut) if rng.random() < 0.5 else (x0 + w * cut, x1)
            sag = rng.uniform(5, 14) if rng.random() < 0.4 else 0.0
            box(f"{label}_Slab{k}", ((a + b) / 2, yf + side * 115, z), (b - a, 230, 28), mat("MI_RuinWall"), folder,
                pitch=sag if a == x0 else -sag)
        else:
            box(f"{label}_Slab{k}", (cx, yf + side * 115, z), (w, 230, 28), mat("MI_RuinWall"), folder)
    for i in range(rng.randint(3, 6)):
        rubble_stone(f"{label}_Rubble{i}", rng.uniform(x0, x1), yf - side * rng.uniform(30, 250), rng, folder)


def rubble_stone(label, x, y, rng, folder="City/Rubble", big=170.0):
    sz = rng.uniform(45, big)
    box(label, (x, y, sz * 0.25), (sz, sz * rng.uniform(0.6, 1.2), sz * 0.6), mat("MI_Rubble"), folder,
        yaw=rng.uniform(0, 90), pitch=rng.uniform(-25, 25), roll=rng.uniform(-25, 25), solid=False)


def rubble_pile(label, x, y, rng, n=7, radius=200.0):
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0, radius)
        rubble_stone(f"{label}_{i}", x + r * math.cos(a), y + r * math.sin(a), rng, "City/Rubble", 200.0)


def wreck(label, x, y, yaw, rng, folder="City/Wrecks"):
    """A burnt-out car."""
    m = mat("MI_Burnt") if rng.random() < 0.6 else mat("MI_Rust")
    c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    box(f"{label}_Body", (x, y, 55), (420, 180, 60), m, folder, yaw=yaw, solid=False)
    off = rng.uniform(-40, 10)
    box(f"{label}_Cabin", (x + off * c, y + off * s_, 108), (210, 160, 48), m, folder, yaw=yaw, solid=False)
    for k, d in (("WheelsF", 130.0), ("WheelsB", -130.0)):
        box(f"{label}_{k}", (x + d * c, y + d * s_, 20), (60, 190, 40), mat("MI_Black"), folder, yaw=yaw, solid=False)


def street_lamp(label, x, side, folder="City/Lamps"):
    y = side * 720.0
    box(f"{label}_Pole", (x, y, 330), (14, 14, 660), mat("MI_Steel"), folder, solid=False)
    box(f"{label}_Arm", (x, y - side * 90, 650), (12, 180, 10), mat("MI_Steel"), folder, solid=False)


def smoke_column(label, x, y, rng, n=7):
    """A thin column of smoke far away (fires that have been burning for a while)."""
    for i in range(n):
        sz = 500 + i * 160
        box(f"{label}_{i}", (x + i * 60 + rng.uniform(-40, 40), y + i * 90, 300 + i * 520), (sz, sz, sz * 0.8),
            unreal.load_asset(mat_path("M_Smoke")), "City/Smoke", shape=L.SPHERE, collision="NoCollision", solid=False)


def build_city():
    rng = random.Random(23)
    box("Ground", (3000, 0, -10), (44000, 44000, 20), mat("MI_Concrete"), "City/Street")
    box("Road", (3500, 0, 1), (16000, 1300, 2), mat("MI_Asphalt"), "City/Street")
    for side in (-1, 1):
        box(f"Curb{side}", (3500, side * 660, 7), (16000, 22, 14), mat("MI_RuinWall"), "City/Street", solid=False)
    for i, x in enumerate(range(-4200, 11400, 600)):
        if rng.random() < 0.75:   # the centre line, faded and broken
            box(f"Line{i}", (x, 0, 2.6), (300, 16, 1.2), mat("MI_Paint"), "City/Street", collision="NoCollision", solid=False)
    for i in range(12):           # cracks and burnt patches
        box(f"Patch{i}", (rng.uniform(-2000, 9000), rng.uniform(-600, 600), 2.3),
            (rng.uniform(80, 260), rng.uniform(60, 200), 1.0), mat("MI_Burnt"), "City/Street", yaw=rng.uniform(0, 180),
            collision="NoCollision", solid=False)
    # the street: ruined blocks on both sides (on the left an empty lot first, where the helicopter landed)
    for side, start in ((1, -1500.0), (-1, 1500.0)):
        x, n = start, 0
        while x < 7100:
            w = rng.uniform(900, 1500)
            ruin(f"Ruin{'R' if side > 0 else 'L'}{n}", x, min(x + w, 7300), side, rng.uniform(900, 3100),
                 rng.uniform(900, 1400), rng)
            x += w + rng.uniform(150, 420)
            n += 1
    # behind you: more of the same, lower
    ruin("RuinBackL", -4200, -2000, -1, 1200, 1200, rng)
    ruin("RuinBackR", -4200, -2300, 1, 1700, 1000, rng)
    # the empty lot: a collapsed building, pushed aside
    for i in range(6):
        box(f"Lot_Slab{i}", (rng.uniform(-1400, 1200), rng.uniform(-2600, -1700), 80),
            (rng.uniform(500, 900), rng.uniform(300, 500), 30), mat("MI_RuinWall"), "City/Lot",
            yaw=rng.uniform(0, 180), pitch=rng.uniform(-18, 18), roll=rng.uniform(-12, 12), solid=False)
    rubble_pile("Lot_Pile0", -900, -2000, rng, 10, 350.0)
    rubble_pile("Lot_Pile1", 700, -2300, rng, 9, 300.0)
    for i, x in enumerate((-1300, -1050, 1250)):
        box(f"Barrier{i}", (x, -760, 40), (200, 60, 80), mat("MI_RuinWall"), "City/Lot", yaw=rng.uniform(-10, 10))
    # the far end: a square, and the block that will go up
    ruin("RuinEnd", 7600, 9200, -1, 1800, 1200, rng)
    ruin("RuinEnd2", 8000, 9800, 1, 2600, 1400, rng)
    box("EndWall", (10200, 0, 900), (300, 3000, 1800), mat("MI_RuinDark"), "City/Ruins")
    # the skyline far behind it, in the haze
    for i in range(12):
        hgt = rng.uniform(3000, 9000)
        box(f"Tower{i}", (rng.uniform(11500, 17000), rng.uniform(-7000, 7000), hgt / 2),
            (rng.uniform(1200, 2400), rng.uniform(1200, 2400), hgt), mat("MI_RuinDark"), "City/Skyline", solid=False)
    for i in range(8):
        hgt = rng.uniform(2500, 6000)
        box(f"TowerSide{i}", (rng.uniform(-3000, 10000), rng.choice((-1, 1)) * rng.uniform(4500, 8000), hgt / 2),
            (rng.uniform(1200, 2000), rng.uniform(1200, 2000), hgt), mat("MI_RuinDark"), "City/Skyline", solid=False)
    # in the street
    for i, (x, y, yaw) in enumerate(((1900, 380, 12.0), (3300, -420, 170.0), (4600, 250, 70.0), (5900, -320, -15.0),
                                     (-900, 430, 5.0))):
        wreck(f"Car{i}", x, y, yaw, rng)
    box("Bus", (2600, 520, 125), (1100, 280, 250), mat("MI_Rust"), "City/Wrecks", yaw=3.0, solid=False)
    for i, (x, y) in enumerate(((2100, -520), (4200, 470), (5200, -120), (6500, 330))):
        rubble_pile(f"Pile{i}", x, y, rng)
    for i, (x, side) in enumerate(((0, 1), (1500, -1), (3000, 1), (4500, -1), (6000, 1), (-1500, -1))):
        street_lamp(f"Lamp{i}", x, side)
    box("Lamp_Fallen", (3900, 150, 22), (660, 14, 14), mat("MI_Steel"), "City/Lamps", yaw=70.0, solid=False)
    smoke_column("FarSmoke0", 13500, 4200, rng)
    smoke_column("FarSmoke1", 9000, -6500, rng, 6)


def build_city_lights():
    """Late morning: the sun stands high enough to reach the street and the squad, and the shadows stay readable."""
    sun = spawn(unreal.DirectionalLight, (0, 0, 2000), 0.0, "Sun", "Lights")
    sun.set_actor_rotation(rot(-24.0, -50.0), False)
    sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    sc.set_mobility(unreal.ComponentMobility.MOVABLE)
    setp(sc, intensity=8.0, light_color=unreal.Color(r=255, g=228, b=196, a=255), atmosphere_sun_light=True)
    spawn(unreal.SkyAtmosphere, (0, 0, 0), 0.0, "Sky", "Lights")
    sky = spawn(unreal.SkyLight, (0, 0, 600), 0.0, "SkyLight", "Lights")
    slc = sky.get_component_by_class(unreal.SkyLightComponent)
    slc.set_mobility(unreal.ComponentMobility.MOVABLE)
    setp(slc, real_time_capture=True, intensity=2.2)
    fog = spawn(unreal.ExponentialHeightFog, (0, 0, 0), 0.0, "Haze", "Lights")
    fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
    for k, v in (("fog_density", 0.025), ("fog_height_falloff", 0.12), ("start_distance", 800.0)):
        try:
            fc.set_editor_property(k, v)
        except Exception as e:
            err(f"haze {k}: {e}")
    ppv = spawn(unreal.PostProcessVolume, (0, 0, 200), 0.0, "PostProcess", "Lights")
    setp(ppv, unbound=True)
    st = ppv.get_editor_property("settings")
    for k, v in (("override_vignette_intensity", True), ("vignette_intensity", 0.5),
                 ("override_auto_exposure_bias", True), ("auto_exposure_bias", -1.1),
                 ("override_local_exposure_shadow_contrast_scale", True), ("local_exposure_shadow_contrast_scale", 0.65),
                 ("override_local_exposure_highlight_contrast_scale", True),
                 ("local_exposure_highlight_contrast_scale", 0.8)):
        try:
            st.set_editor_property(k, v)
        except Exception as e:
            err(f"post process {k}: {e}")
    setp(ppv, settings=st)


def light_of(actor_, name):
    return next(c for c in actor_.get_components_by_class(unreal.PointLightComponent) if c.get_name() == name)


def teaser_phase():
    for n in ("BP_CityTeaser", "BP_OffshoreHeli"):
        if not L.EAL.does_asset_exist(L.bp_path(n)):
            raise RuntimeError(f"{n} is missing: run the assets and graphs phases first")
    new_level(TEASER_MAP)
    _slung.clear()
    build_city()
    build_city_lights()
    hx, hy = TEASER_HELI
    heli = spawn_own("BP_OffshoreHeli", (hx, hy, 0), 0.0, "Heli", "Teaser")
    # by day the cabin's red lamp is weaker, and it doesn't shine through the roof onto the rotor
    lamp = light_of(heli, "CabinLight")
    lamp.set_cast_shadows(True)
    setp(lamp, intensity=220.0)
    if not lamp.get_editor_property("cast_shadows"):
        err("the cabin lamp still shines through the roof (teaser)")

    def hw(lx, ly, z):   # a point of the helicopter (nose +x, its open door on the right, +y)
        return V(hx + lx, hy + ly, z)

    squad = []
    scales = {0: 1.03, 1: 0.97, 2: 1.1, 3: 1.0, 4: 0.96, 5: 1.0}
    for i, (name, _role, _intro, _again) in enumerate(SQUAD_PEOPLE):
        lx = -170.0 + i * 68.0
        sx, sy = TEASER_SPOTS[i]
        jump = [hw(-25.0, 95.0, 55.0 + FZ), hw(-25.0 + (i - 2.5) * 30.0, 260.0, FZ), V(sx, sy, FZ)]
        m = person(f"Squad_{name}", (hx + lx, hy + 10.0, 55.0 + FZ), 90.0, name, name, scale=scales[i],
                   quinn=name in ("Mira", "Ash"), rifle=False, slung=True, folder="Teaser/Squad", RouteA=jump)
        squad.append(m)
    threat = spawn(unreal.TargetPoint, TEASER_THREAT, 180.0, "Teaser_Threat", "Teaser")
    blast = spawn(unreal.TargetPoint, TEASER_BLAST, 0.0, "Teaser_Blast", "Teaser")
    d = spawn_own("BP_CityTeaser", (0, 0, 400), 0.0, "CityTeaser", "Teaser")
    setp(d, Squad=squad, Slung=list(_slung), Heli=heli, Threat=threat, BlastSpot=blast)
    # the blast lights the far end of the street, not all of it
    setp(light_of(d, "FireLight"), attenuation_radius=9500.0)
    for n, c, k in FIRES:
        make_mi(n, mat_path("M_OffGlow"), {"Color": c}, {"Glow": k})
    spawn(unreal.PlayerStart, (TEASER_PLAYER[0], TEASER_PLAYER[1], 100), TEASER_LOOK_YAW, "PlayerStart", "Teaser")
    env_art.dress("city")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    setp(world.get_world_settings(), default_game_mode=bo_class("BP_BreakoutGameMode"))
    if not LES.save_current_level():
        err("save_current_level returned False (teaser)")
    log(f"teaser level built: {_count['n']} boxes, {len(_slung)} slung rifle parts")


def main():
    try:
        with L.tool_raising_exceptions():
            if PHASE in ("all", "assets", "graphs") and not unreal.SystemLibrary.get_engine_version().startswith("5.8"):
                # these two steps delete the Blueprints and write their graphs in the text language of 5.8
                raise RuntimeError("the assets and graphs steps only work in Unreal 5.8; use patch_blueprints.py")
            if PHASE in ("all", "assets"):
                assets_phase()
            if PHASE in ("all", "graphs"):
                graphs_phase()
            if PHASE == "rain":     # only the rain's material, on top of the saved assets
                rain_material()
                L.EAL.save_asset(mat_path("M_Rain"), only_if_is_dirty=False)
            if PHASE in ("all", "level"):
                level_phase()
            if PHASE in ("all", "teaser"):
                teaser_phase()
    except Exception:
        import traceback
        err("FATAL: " + traceback.format_exc())
    L.report(REPORT)


if __name__ == "__main__":
    main()
