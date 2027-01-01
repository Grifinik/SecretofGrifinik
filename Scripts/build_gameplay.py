"""Builds all gameplay assets for Mission 1 "The Breakout" under /Game/Breakout.

Run it with Scripts/run_build.ps1 (it starts the editor headless and runs this file), after build_fx.
It REBUILDS /Game/Breakout/Blueprints, /Input and /Materials from scratch every time,
so make hand edits to copies (or stop using this script) once you start polishing.
(/Game/Breakout/FX and /Audio are made by build_fx.py and are not touched here.)

What it makes:
  Input      IA_Interact (E), IA_Crouch (Left Ctrl / C), IA_Ignore (Q), IA_Choice1-3 (1 2 3), IMC_Breakout
  Materials  graybox colours, M_Glass, MI_Soldier (the grey-and-red uniform of the unknown soldiers)
  Blueprints BP_BreakoutHUD          subtitles, objective, prompt, crosshair, cutscene bars (HUD canvas)
             BP_BreakoutPlayer       first-person player (child of the template's Horror character:
                                     walk, look, jump, sprint+stamina) + crouch, interact (E), keycards,
                                     "frozen" (body locked, free look) and "lying on the floor"; when fear
                                     takes over it runs on its own into the nearest hiding spot (StartRun)
             BP_Interactable         base class for things you can use with E
             BP_TalkPoint            invisible box: talk to the girl / look at things in her room
             BP_Keycard, BP_Door
             BP_StoryTrigger         invisible box that fires a story beat once
             BP_HidingSpot           locker you can hide in
             BP_CoverSpot            an invisible place to crouch behind cover (crates, desks, pillars, a door)
             BP_StoryActor           placeholder character (girl, Grifinik, guards, soldiers) that walks routes,
                                     leads the player, wanders around, has the army aura; Grifinik collects the
                                     dead: the body glows, vanishes, and its glow drifts to him (Collect, Absorb)
             BP_SCP682               the big placeholder monster that chases you
             BP_Grifinik             Grifinik: a story actor with armour and a helmet whose visor slit glows
                                     green (calm) or red (hostile): SetVisor
             BP_Guard, BP_Soldier,   story actors with graybox gear on their bones (gear_parts): the guards'
             BP_Girl                 helmets and vests, the soldiers' grey kit with red stripes, the girl's hair
             BP_StoryDirector        runs the whole mission script
             BP_BreakoutSave         what the game remembers between playthroughs (you heard the girl's talk)
             BP_ExplosionShake       camera shake
             BP_BreakoutGameMode
"""

import math
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bo_lib as L  # noqa: E402
from bo_lib import BT, AT, OT, color, vec, log, err  # noqa: E402
import env_art  # noqa: E402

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
DIRECTOR_EVENTS = ("Intro", "DebugSkip", "DebugRoom", "Beat1", "Shove", "Chase", "Ride",
                   "EscortAtSecurityDoor", "EscortGoObservation", "EscortAtObservation",
                   "TalkGirl", "TalkOpen", "GirlAnswer", "AfterAnswer", "SkipTalk",
                   "LookDrawings", "LookBed", "LookWindow",
                   "GuardsArrive", "Revival", "GetUp", "PhoneRing", "AnswerCall", "IgnoreCall", "AfterCall",
                   "RideTalkAnswer", "RideTalkIgnore", "RideArrive", "EndingAnswer", "EndingIgnore", "MissionEnd",
                   "Free682", "Lost", "Overwhelm", "NearMiss", "TakePistol", "Board", "AfterCollapse", "PistolSceneEnd", "WalkedOut")
SHAKE_C = L.bp_class_path("BP_ExplosionShake")
SAVE_C = L.bp_class_path("BP_BreakoutSave")
SAVE_SLOT = "Breakout"       # the save file (Saved/SaveGames/Breakout.sav)
FEAR_SHAKE_C = L.bp_class_path("BP_FearShake")      # slow, subtle camera sway while you are scared
FLINCH_SHAKE_C = L.bp_class_path("BP_FlinchShake")  # a quick jolt at loud noises
AURA = f"{L.FX_DIR}/NS_ArmyAura.NS_ArmyAura"

# The story characters are the First Person template's mannequins (Manny / Quinn) with its animations.
MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"
QUINN = "/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple.SKM_Quinn_Simple"


def anim(rel):
    return f"/Game/Characters/Mannequins/Anims/{rel}.{rel.split('/')[-1]}"


A_IDLE, A_WALK, A_JOG = anim("Unarmed/MM_Idle"), anim("Unarmed/Walk/MF_Unarmed_Walk_Fwd"), anim("Unarmed/Jog/MF_Unarmed_Jog_Fwd")
A_RIFLE_IDLE = anim("Rifle/MF_Rifle_Idle_ADS")
A_RIFLE_LOW, A_RIFLE_LOW_WALK = (f"/Game/Characters/Anims/{n}.{n}" for n in ("A_Rifle_Calm_Idle", "A_Rifle_Calm_Walk"))
A_RIFLE_WALK, A_RIFLE_JOG = anim("Rifle/Walk/MF_Rifle_Walk_Fwd"), anim("Rifle/Jog/MF_Rifle_Jog_Fwd")
A_DEATH = [anim("Death/MM_Death_Front_01"), anim("Death/MM_Death_Back_01"), anim("Death/MM_Death_Left_01"),
           anim("Death/MM_Death_Right_01")]

# The rifle in their hands: plain black boxes that hang on the right hand (hand_r), so it goes along when they aim,
# walk and jog. Everything here is in cm in the body's mesh space (+Y forward, +X his left, z up from the feet, not
# scaled). RIFLE_HAND is hand_r (location, quaternion x y z w) in MF_Rifle_Idle_ADS, read from an elite soldier in the
# running game; rifle_hold() turns the places below into places on that hand. The places come from the gloves in the
# same pose: the right fist closes around x -15, y 15 to 20, z 136 to 145, the left hand is a cradle around x -15,
# y 45 to 55 with its palm at z 142.5, the front of the shoulder is at y 8. He looks straight ahead, so the barrel is
# level. The first part is the Gun component, the others hang on it.
RIFLE_HAND = ((-17.71, 8.46, 139.81), (0.0414, -0.1712, 0.6348, -0.7523))
RIFLE_PARTS = [("Gun", (-15.2, 22.5, 148.3), (31.0, 4.6, 6.5)),          # name, centre, size (length, width, height)
               ("RifleGuard", (-15.2, 49.0, 145.8), (22.0, 5.0, 6.0)),   # lies in the left hand
               ("RifleBarrel", (-15.2, 67.0, 147.0), (14.0, 2.4, 2.4)),
               ("RifleGrip", (-15.2, 17.2, 140.0), (5.2, 3.2, 11.0)),    # in the right fist
               ("RifleMag", (-15.2, 29.0, 138.5), (6.0, 3.0, 14.0))]
# With the imported weapons (import_env.py) the Gun component is the whole rifle and the other parts are only marks
# without a mesh (the tests measure the hands with them). Your own weapons sit a bit closer to the camera then.
# SCP-682's model and animations (import_characters.py -Phase SCP682), else None: the gray box
BEAST_DIR = "/Game/Characters/SCP682"
BEAST_ONCE = {"Sniff": (1, 3.0), "Lunge": (2, 1.2), "Roar": (3, 2.5), "Smash": (4, 1.0), "TailSwing": (5, 1.5),
              "Hurt": (6, 0.6)}   # PlayOnce's number and the length in seconds (ArtSource/SCP682/anims.json)
BEAST = env_art.asset(f"{BEAST_DIR}/SKM_SCP682")
if BEAST and not all(env_art.asset(f"{BEAST_DIR}/A_SCP682_{a}") for a in ("Idle", "Walk", "Run", *BEAST_ONCE)):
    BEAST = None
REAL_GUNS = env_art.art_mesh("SM_Rifle_Faction") is not None
PISTOL_AT = (44.0, 5.0, -8.0) if REAL_GUNS else (38.0, 14.0, -14.0)
RIFLE_AT = (31.0, 8.0, -9.5) if REAL_GUNS else (46.0, 15.0, -19.0)


def snd(name):
    return f"{L.AUDIO_DIR}/{name}.{name}"


# Player movement (cm/s). The template's horror character: walk 250, sprint 600, tired 150.
WALK_SPEED = 170.0
TIRED_WALK_SPEED = 120.0     # while the stamina bar refills
CROUCH_SPEED = 110.0
CROUCH_CAMERA_DROP = 55.0    # how far the camera goes down when crouching
LIE_CAMERA_DROP = 125.0      # how far the camera goes down when you lie on the floor
COWER_CAMERA_DROP = 60.0     # how far the camera goes down when you cower behind cover (682 scene)
GETUP_SPEED = 0.6            # how fast you get back up (smaller = slower; you are a scared scientist)
GETUP_SECONDS = 6.0          # body locked this long while you struggle to your feet
ESCORT_SPEED = 150.0         # the guard who walks you to Observation B (a bit slower than you)
LEAD_SPEED = 115.0           # Grifinik and the girl walking through the facility (slowly). They never visibly
                             # wait for you, but they don't walk off for ever either (see HOLD_NEAR below).

# The girl's room: the soldiers come a few seconds after your conversation with her is over (but not before
# ROOM_MIN seconds), or after ROOM_MAX seconds if you never talk to her (never in the middle of it).
ROOM_MIN = 45.0
ROOM_MAX = 115.0
ROOM_SOLDIER_STEP = 20.0     # the soldiers in her room only shift about one small step from where they stop

# Following (spying on) Grifinik and the girl
WALK_TALK_RANGE = 1100.0     # you only hear them while you are this close (cm)
ECHO_RANGE = 2600.0          # a bit further away you hear her voice echo, but not the words
ECHO_EVERY = 22.0            # seconds between those echo hints
# You can't outrun them: come closer than SPY_TOO_CLOSE to Grifinik or the girl, or get ahead of them on
# their route and let them come within SPY_AHEAD_RANGE, and fear takes over (heartbeat, breathing, a jolt of
# the camera): your legs carry you into the nearest hiding spot (you run there, RUN_SPEED; no teleport) and you
# stay there, crouched, until they have walked on past you (both further than HIDE_RELEASE, and you are
# behind them again).
SPY_TOO_CLOSE = 700.0        # (and you never run into a spot in front of them: patch_blueprints.py, hiding())
SPY_AHEAD_RANGE = 1200.0
HIDE_RELEASE = 1100.0
HIDE_MIN = 3.0               # seconds you stay hidden at least...
HIDE_MAX = 60.0              # ...and at most (if they are still close then, fear takes over again)
HIDE_SKIP = 450.0            # never a hiding spot this close to them
RUN_SPEED = 650.0            # how fast fear carries you into the hiding spot (cm/s): about a second
# When you stop following them, they walk on only until they are out of your sight (and further away than
# HOLD_NEAR) for HOLD_AFTER seconds - just around the next corner - and then stand there, out of view, until
# you come closer again or could see them. So you are always tailing them, and they never visibly wait.
HOLD_NEAR = 1400.0
HOLD_AFTER = 2.5
LOST_DISTANCE = 2800.0       # further away than this for LOST_SECONDS = you lost them: you hear the girl's
LOST_SECONDS = 20.0          # voice echo from where they are (ahead of you / left / right / behind you)
COLLECT_RANGE = 750.0        # the escort guard: Grifinik takes him when he passes closer than this
DRIFT_SECONDS = 1.6          # a collected body's glow drifting over to Grifinik (longer from far away, up to 4 s)
# Every other dead guard in the level: once you have SEEN him (near the middle of your view, nothing in between,
# at any distance up to SIGHT_RANGE), a few seconds later (SEEN_DELAY) his body starts to glow, is gone, and its
# glow drifts away to Grifinik.
SIGHT_COS = 0.85
SIGHT_RANGE = 6000.0
SEEN_DELAY = (2.1, 2.5)        # + 1.2 s of glowing: the body is gone about 3.5 s after you saw it
GIRL_SIDE = -70.0            # the girl walks right beside Grifinik: 70 cm to his left (his route is 35 cm right
                             # of the corridor's middle, so the two of them walk down the middle together)
GATE_NEAR = 260.0            # while you follow them, come this close to the way into another section and you
                             # think "I don't think they went this way" (an invisible wall stops you there)
SPY_RANGE = 3200.0           # when they reach SCP-682's chamber and you are this close, you are told to sneak up
SPY_SPOT_RANGE = 380.0       # ...walk up to the corner (SpySpot, behind the crate) yourself and the 682 scene starts
SPY_HINT = "Sneak up to the end of the corridor - stay behind the crate"
PISTOL_GRAB_RANGE = 190.0    # walk up to the slumped guard and you kneel and take his pistol (no key)
SPRINT_SECONDS = 9.0         # how long you can sprint before you have to catch your breath (the template: 3)
WALK_OUT = [(4150.0, -7200.0), (4720.0, -7230.0)]   # the end: you walk out of the elevator
WALK_OUT_SPEED = 190.0
# ...and you back away to SpySpot (the west end of the chamber) on your own legs, if you are in the corridor in
# front of the chamber (row 20 of build_breakout.py's grid) or in the corridor that leads to it (column 15).
# Anywhere else (you wandered off) the screen fades and you are put there.
ROW20_Y, ROW20_X0 = -4000.0, 8350.0
COL15_X, COL15_Y1 = 8900.0, -2580.0

# How scared the player gets (Fear goes from 0 to 1 and fades by FEAR_FADE per second)
FEAR_FADE = 0.04
FEAR_SWAY_AT = 0.25          # above this the camera sways a little
FEAR_BREATH_AT = 0.45        # above this you hear your own heavy breathing

# ---------------------------------------------------------------------------
# Story text you can edit. Each line: (text, colour, seconds on screen).
# "SHAKE" instead of text = camera shake. Rebuild with run_build.ps1 afterwards.
# Grifinik never speaks: lines about him are narration.
# ---------------------------------------------------------------------------

# [E] on the girl ONCE while you are locked in with her: the whole conversation goes on by itself.
# GIRL_OPENING first; then CHOICE_ROUNDS times you pick what to ask (keys 1, 2, 3): you are offered the first
# three questions of GIRL_QUESTIONS you have not asked yet. If you don't pick within CHOICE_SECONDS, you ask
# the first one. After a round, GIRL_BETWEEN (if any) plays; GIRL_CLOSING ends it.
# Heard it before (a later playthrough, the save flag)? Then [E] offers to skip it (GIRL_SKIP_CHOICES).
CHOICE_SECONDS = 15.0
CHOICE_ROUNDS = 3
GIRL_OPENING = [("You: Are you okay? What's happening out there?", YOU, 3.5),
                ("The girl tilts her head, listening to the shots.", W, 3.5),
                ("Girl: They came early. That wasn't supposed to happen tonight.", GIRL, 4.5)]
GIRL_QUESTIONS = [   # (the question you pick, what is said then)
    ("Those men in grey... who are they?",
     [("You: Those men in grey... who are they?", YOU, 3.0),
      ("Girl: The grey ones want me. They always want me.", GIRL, 4.0),
      ("Girl: Don't worry. They won't get me.", GIRL, 3.5)]),
    ("You spoke to me before. In my head. How?",
     [("You: You spoke to me before. In my head. How?", YOU, 3.5),
      ("Girl: You always say goodnight to me. Nobody else does.", GIRL, 4.5)]),
    ("Who are you waiting for?",
     [("You: Who are you waiting for?", YOU, 3.0),
      ("She smiles, just a little, and looks at the shadows in the corner.", W, 4.0),
      ("Girl: You'll see. Don't be scared when you do.", GIRL, 4.0)]),
    ("Aren't you scared?",
     [("You: Aren't you scared?", YOU, 2.5),
      ("Girl: No. I stopped being scared a long time ago.", GIRL, 3.5),
      ("Girl: You are, though. That's okay.", GIRL, 3.0)]),
    ("What did they do to you in here?",
     [("You: What did they do to you in here?", YOU, 3.0),
      ("She looks at the drawings on the wall for a long time.", W, 3.5),
      ("Girl: They asked questions. I gave them drawings.", GIRL, 3.5)]),
    ("What happens to me now?",
     [("You: What happens to me now?", YOU, 3.0),
      ("Girl: You stay close to me. When the grey ones come in, stand still.", GIRL, 4.0)]),
]
GIRL_BETWEEN = {1: [("A burst of shots outside, closer now. The lights flicker.", W, 3.5)],
                2: [("She turns to the door, as if she could see right through it.", W, 3.5)]}
GIRL_CLOSING = [("She takes your sleeve and doesn't let go. She doesn't say anything.", W, 4.0)]
GIRL_AGAIN = [("She holds on to your sleeve and says nothing.", W, 3.0)]
GIRL_SKIP_CHOICES = ("Talk to her", "Skip the conversation (you have heard it before)")
GIRL_SKIPPED = [("You talk for a while. She holds on to your sleeve the whole time.", W, 4.0)]
CHOICE_TITLE = "Ask her (press 1, 2 or 3):"
LOOK_DRAWINGS = [("Pencil drawings cover the wall. The same tall black figure, again and again.", W, 4.0),
                 ("Tiny orange dots float around him. The only colour she uses.", W, 3.5),
                 ("Lower down, faded crayon pictures. She was little when they brought her here.", W, 4.5),
                 ("One of the new ones is you, tired at your desk, behind the glass.", W, 4.0),
                 ("Girl: He doesn't like it when I draw his face.", GIRL, 3.5)]
LOOK_BED = [("A narrow bed. The blanket is folded perfectly, as if nobody ever sleeps in it.", W, 4.5),
            ("Girl: I don't sleep. I wait.", GIRL, 3.0)]
LOOK_WINDOW = [("Through the glass: Observation B, empty. Your coffee is still on the desk.", W, 4.5),
               ("Girl: You looked tired today. You always look tired.", GIRL, 3.5)]

# The soldiers burst in (cutscene, you stand between them and the girl).
SOLDIERS_IN = [
    ("Soldier: NOBODY MOVE! Hands where we can see them!", SOLDIER, 4.0),
    ("Grey uniforms, red stripes. You have never seen these men before.", W, 4.5),
    ("Just men. Ordinary men, breathing hard, fingers on their triggers.", W, 4.5),
]
SOLDIERS_TALK = [
    ("Soldier: Step away from the girl, doctor. She's coming with us.", SOLDIER, 4.5),
    ("You: W-who ARE you? You can't just-", YOU, 3.0),
    ("Soldier: We can. Move, or we move you.", SOLDIER, 3.5),
    ("Your knees are shaking. You step in front of her anyway. She holds on to your sleeve.", W, 4.5),
    ("Girl (in your head): Don't be afraid. He is already here.", WHISPER, 4.5),
    ("Soldier: Last warning! Three... two...", SOLDIER, 3.0),
]

# Spying on Grifinik and the girl. They talk like old friends: the girl talks, Grifinik answers
# with silence or a gesture. They don't wait for you, and a line only plays while you are close
# enough to hear it.
#   (kind, speaker, text, seconds)   kind: "say", "pause" (silence), "halt" (they stop for a moment), "stop"
#   speaker: "girl", "grif", "whisper", "you", "narr"
# Grifinik and the girl stay mysterious: nobody explains anything. The background story (see STORY.md)
# is at most hinted at, e.g. "the other one, the one who glows red".
WALK_TALK = [
    ("pause", "", "", 3.0),
    ("say", "girl", "Girl: You took the nice guard too. Good. He shouldn't stay here alone.", 4.5),
    ("say", "grif", "Grifinik walks on. A few orange sparks drift along behind him.", 4.5),
    ("pause", "", "", 8.0),
    ("say", "narr", "Wherever you look, the dead begin to glow - then they are gone, and their light drifts away after Grifinik.", 5.0),
    ("say", "girl", "Girl: They were brave. Now they can be brave for you.", 4.0),
    ("pause", "", "", 8.0),
    ("say", "girl", "Girl: Do you remember the snow? You promised me snow.", 4.5),
    ("say", "grif", "Grifinik slows down, just for a moment. Then he nods.", 4.0),
    ("say", "girl", "Girl: You never promise anything. That's how I know you mean it.", 4.5),
    ("pause", "", "", 8.0),
    ("say", "girl", "Girl (without turning around): The doctor is still behind us.", 4.0),
    ("say", "grif", "Grifinik doesn't look back. He doesn't need to.", 3.5),
    ("say", "girl", "Girl: Let him. He stood in front of me.", 3.5),
    ("pause", "", "", 8.0),
    ("say", "girl", "Girl: Your hands are always warm. Everybody else's here are cold.", 4.0),
    ("say", "grif", "Grifinik says nothing. Orange sparks drift around him in the dark.", 4.0),
    ("say", "girl", "Girl: I counted the lights in my room every night. Two hundred and twelve. One of them flickers.", 5.0),
    ("say", "grif", "Grifinik tilts his head. She takes that as a question.", 3.5),
    ("say", "girl", "Girl: The third one from the door. I liked that one best.", 3.5),
    ("pause", "", "", 8.0),
    ("halt", "", "", 8.0),
    ("say", "grif", "Grifinik raises a hand. They both stop.", 3.5),
    ("say", "narr", "Far away, something huge breathes behind a wall.", 4.0),
    ("say", "girl", "Girl (whispering): It's awake. It's always awake. It knows we're coming.", 4.5),
    ("say", "grif", "Grifinik lowers his hand and walks on.", 3.5),
    ("pause", "", "", 8.0),
    ("say", "girl", "Girl (quietly): The grey ones came for me because of the other one. The one who glows red.", 5.0),
    ("say", "grif", "Grifinik's hand closes into a fist. The sparks around him flare up, then settle.", 4.5),
    ("say", "girl", "Girl: Sorry. I know. We don't talk about him.", 3.5),
    ("say", "grif", "Grifinik nods, very slowly.", 3.0),
    ("pause", "", "", 8.0),
    ("say", "girl", "Girl: When we're out, can we go and see the sea?", 3.5),
    ("say", "grif", "Grifinik doesn't answer. But he doesn't say no, either.", 4.0),
    ("say", "girl", "Girl (smiling): That means yes.", 3.0),
    ("pause", "", "", 8.0),
    ("say", "whisper", "Girl (in your head): You can come too, if you want. He won't mind.", 5.0),
    ("pause", "", "", 8.0),
    ("say", "girl", "Girl: Are you tired? I'm tired. We walked so far tonight.", 4.0),
    ("say", "grif", "Grifinik rests a hand on her head as they walk. She leans into it.", 4.5),
    ("pause", "", "", 6.0),
    ("say", "girl", "Girl: Almost there. I want to say hello to it first.", 4.0),
    ("stop", "", "", 0.0),
]
ECHO_LINE = "Somewhere ahead, the girl's voice echoes off the walls. Too far away to make out the words."
OVERWHELM_LINE = "Too close. Fear grabs you by the throat - your legs carry you into cover on their own."
HIDDEN_LINE = "Don't move. Don't breathe. Wait until they have passed."
RELEASED_LINE = "They have moved on. Your hands are still shaking."
# where you hear the girl's voice from when you have lost them (as seen from where you are looking)
LOST_LINES = {
    "ahead": "Far ahead of you, the girl's voice echoes through the corridors. They must be that way.",
    "left": "Somewhere off to your left, the girl's voice echoes through the corridors. They must be that way.",
    "right": "Somewhere off to your right, the girl's voice echoes through the corridors. They must be that way.",
    "behind": "Somewhere behind you, the girl's voice echoes through the corridors. They must be that way.",
}
# while you follow them: the way into another part of the facility (an invisible wall stops you there)
WRONG_WAY_LINE = "You (to yourself): I don't think they went this way."
# ---------------------------------------------------------------------------
# The notebook (Tab): what you carry. A scientist on the night shift has a lab coat with a few pockets and
# not much else. Worn things take no pocket; everything else shares POCKET_SLOTS. Story things (the keycards,
# the pistol) always fit somehow; small things you find in the rooms only while there is room left, and you
# can leave them behind again from the notebook (keys 1 2 3 while it is open).
#   (key, name, pockets, kind, note line 1, note line 2, sketch)   kind: worn / story / room
# The sketch is drawn into the notebook with pencil lines: a list of polylines in a 100 x 100 box.
# ---------------------------------------------------------------------------
POCKET_SLOTS = 8
ITEMS = [
    ("coat", "Lab coat", 0, "worn", "Standard issue. Lots of pockets,", "all of them too small.",
     [[(30, 10), (45, 10), (50, 25), (55, 10), (70, 10), (85, 30), (78, 40), (72, 32), (72, 90), (28, 90), (28, 32),
       (22, 40), (15, 30), (30, 10)], [(50, 25), (50, 90)], [(32, 60), (45, 60), (45, 72), (32, 72), (32, 60)]]),
    ("nametag", "Name tag", 0, "worn", "Containment Wing B, night shift.", "The photo is from my first week.",
     [[(15, 30), (85, 30), (85, 75), (15, 75), (15, 30)], [(22, 38), (42, 38), (42, 62), (22, 62), (22, 38)],
      [(50, 42), (78, 42)], [(50, 52), (74, 52)], [(50, 62), (70, 62)], [(45, 30), (45, 20), (55, 20), (55, 30)]]),
    ("pen", "Pen", 1, "story", "It leaks. Still the best tool", "I have tonight.",
     [[(20, 80), (75, 25), (82, 32), (27, 87), (20, 80)], [(20, 80), (14, 92), (27, 87)], [(70, 30), (55, 45)]]),
    ("notebook", "This notebook", 1, "story", "If someone finds it: sorry about", "the handwriting.",
     [[(25, 12), (80, 12), (80, 90), (25, 90), (25, 12)], [(32, 12), (32, 90)], [(22, 25), (35, 25)],
      [(22, 45), (35, 45)], [(22, 65), (35, 65)], [(40, 30), (72, 30)], [(40, 40), (70, 40)], [(40, 50), (66, 50)]]),
    ("card2", "Level 2 keycard", 1, "story", "Mine. I keep leaving it", "on the desk.",
     [[(12, 28), (88, 28), (88, 74), (12, 74), (12, 28)], [(12, 40), (88, 40)],
      [(20, 50), (34, 50), (34, 62), (20, 62), (20, 50)], [(60, 50), (72, 50), (72, 56), (60, 66), (72, 66)]]),
    ("card3", "Level 3 keycard", 1, "story", "A guard's. He shoved me in there", "and saved my life.",
     [[(12, 28), (88, 28), (88, 74), (12, 74), (12, 28)], [(12, 40), (88, 40)],
      [(20, 50), (34, 50), (34, 62), (20, 62), (20, 50)], [(60, 50), (72, 50), (64, 58), (72, 66), (60, 66)]]),
    ("pistol", "Pistol", 2, "story", "One magazine. I have never fired", "one outside the range. Rounds left:",
     [[(10, 35), (85, 35), (85, 48), (45, 48), (42, 52), (40, 85), (25, 85), (28, 48), (10, 48), (10, 35)],
      [(42, 52), (52, 52), (52, 60), (42, 60)], [(10, 41), (85, 41)]]),
    ("memo", "Torn memo", 1, "room", "...do NOT let Subject G draw the", "tall figure... the rest is torn off.",
     [[(20, 15), (80, 15), (80, 60), (70, 70), (62, 60), (52, 75), (40, 62), (30, 78), (20, 68), (20, 15)],
      [(28, 28), (72, 28)], [(28, 38), (70, 38)], [(28, 48), (60, 48)]]),
    ("badge", "ID badge", 1, "room", "Agent R. Kowal. A whole life", "on a plastic card.",
     [[(20, 20), (80, 20), (80, 85), (20, 85), (20, 20)], [(44, 26), (56, 26)],
      [(44, 38), (56, 38), (62, 48), (56, 58), (44, 58), (38, 48), (44, 38)], [(30, 70), (70, 70)], [(34, 77), (66, 77)]]),
    ("photo", "Photograph", 1, "room", "A family at the sea.", "She wanted to see the sea.",
     [[(15, 20), (85, 20), (85, 80), (15, 80), (15, 20)], [(15, 55), (30, 50), (45, 56), (60, 50), (75, 56), (85, 52)],
      [(35, 55), (35, 38)], [(50, 55), (50, 42)], [(66, 30), (74, 30), (74, 36), (66, 36), (66, 30)]]),
    ("lighter", "Lighter", 1, "room", "Almost empty. It still makes", "a small flame. Small comfort.",
     [[(35, 30), (65, 30), (65, 88), (35, 88), (35, 30)], [(35, 30), (35, 20), (55, 20), (55, 30)],
      [(58, 18), (62, 8), (66, 18)]]),
    ("tape", "Cassette tape", 1, "room", "Labelled 'G - session 14'.", "No player anywhere.",
     [[(12, 25), (88, 25), (88, 75), (12, 75), (12, 25)], [(30, 38), (70, 38), (70, 55), (30, 55), (30, 38)],
      [(36, 46), (42, 46)], [(58, 46), (64, 46)], [(25, 75), (30, 65), (70, 65), (75, 75)]]),
    ("key", "Small key", 1, "room", "Tagged 'LOCKER 9'.", "Which locker? Which room?",
     [[(20, 40), (35, 30), (45, 40), (35, 55), (20, 40)], [(45, 42), (88, 42)], [(75, 42), (75, 52)],
      [(82, 42), (82, 50)], [(20, 45), (12, 70)]]),
    # Mission 2 (the offshore platform): the gear the quartermaster hands out. The vest replaces the lab coat
    # and has more pockets (VEST_POCKETS); the pistol and the rifle are theirs (see ApplyItem).
    ("vest", "Field vest", 0, "worn", "Grey, with a red stripe. Pockets", "that actually fit things.",
     [[(25, 10), (40, 10), (50, 22), (60, 10), (75, 10), (80, 25), (80, 90), (20, 90), (20, 25), (25, 10)],
      [(28, 50), (45, 50), (45, 68), (28, 68), (28, 50)], [(55, 50), (72, 50), (72, 68), (55, 68), (55, 50)],
      [(20, 35), (80, 35)]]),
    ("earpiece", "Radio earpiece", 0, "worn", "The squad channel. Kade talks,", "I listen.",
     [[(40, 20), (55, 15), (65, 25), (65, 45), (55, 55), (50, 70)],
      [(35, 40), (45, 35), (52, 42), (48, 52), (38, 52), (33, 46), (35, 40)], [(50, 70), (75, 82)]]),
    ("flashlight", "Flashlight", 1, "story", "[F] on and off. Brighter than", "anything in my old lab.",
     [[(15, 40), (60, 40), (60, 60), (15, 60), (15, 40)], [(60, 35), (80, 28), (80, 72), (60, 65)],
      [(85, 40), (95, 35)], [(85, 50), (97, 50)], [(85, 60), (95, 65)]]),
    ("sidearm", "Pistol", 2, "story", "Theirs. Heavier than the guard's.", "[R] reloads.  X switches guns.",
     [[(12, 35), (82, 35), (82, 47), (48, 47), (46, 52), (44, 84), (28, 84), (30, 47), (12, 47), (12, 35)],
      [(46, 52), (56, 52), (56, 60), (46, 60)], [(70, 35), (70, 30), (76, 30), (76, 35)]]),
    ("magazines", "Spare magazines", 1, "story", "Two, for the pistol. I hope", "I never need them.",
     [[(25, 25), (42, 25), (45, 85), (28, 85), (25, 25)], [(52, 25), (69, 25), (72, 85), (55, 85), (52, 25)],
      [(28, 35), (42, 35)], [(55, 35), (69, 35)]]),
    ("rifle", "Compact rifle", 0, "story", "On a sling. Short bursts, breathe", "out, squeeze. Kade's rules.",
     [[(5, 45), (20, 40), (55, 40), (55, 35), (70, 35), (70, 42), (95, 42), (95, 48), (70, 48), (62, 55), (58, 72),
       (48, 72), (50, 52), (30, 52), (20, 60), (8, 60), (5, 45)], [(40, 32), (55, 32)], [(40, 32), (40, 40)]]),
]
ITEM_ID = {k: i for i, (k, *_r) in enumerate(ITEMS)}
START_ITEMS = ["coat", "nametag", "pen", "notebook"]
NOTEBOOK_FULL_LINE = "You (to yourself): My pockets are full. I'd have to leave something behind first."
NOTEBOOK_TITLE = "NOTEBOOK  -  what I have on me"
NOTEBOOK_HELP = "Click a thing to use it or put it away.  Click 'leave it' (or press 1 2 3) to leave it behind.  TAB or Esc closes."
# Big things in the rooms that you can only look at (BP_Pickup with ItemId -1): the level gives each its line.

# The pistol: one magazine, nothing more anywhere. Hold the right mouse button to raise it, left mouse to fire.
# Your hands shake (the aim wanders), it kicks hard. SCP-682 barely notices (a flinch, a short stumble). You
# can't make yourself aim at Grifinik or the girl: the gun goes down by itself and won't fire.
PISTOL_AMMO = 8
PISTOL_RANGE = 5000.0
PISTOL_SHAKE = 0.35         # how hard the aim wanders while raised (degrees per frame, about)
PISTOL_KICK = 3.5           # degrees the barrel jumps up with each shot
NO_SHOOT_COS = 0.97         # aiming this close at Grifinik or the girl: you lower the gun
HIT_682_SLOW = 1.0          # seconds it stumbles when hit
NO_SHOOT_LINE = "You (to yourself): No. Not them. Your arm won't do it."
CLICK_LINE = "*click*  Empty. That was the only magazine."
HIT_682_LINE = "It barely flinches. The bullet might as well be a pebble."
# Mission 2's guns (the faction's): a pistol with SIDEARM_MAGS spare magazines and a compact rifle with RIFLE_MAGS.
# Weapon: 0 none, 1 the guard's pistol (Mission 1), 2 their pistol, 3 the rifle. X / the mouse wheel switches,
# R reloads. While NoFireLine is set (Mission 2, everywhere but the firing range) you won't pull the trigger.
VEST_POCKETS = 14
SIDEARM_AMMO, SIDEARM_MAGS = 12, 2
RIFLE_AMMO, RIFLE_MAGS = 30, 3
RIFLE_KICK = 1.4
EMPTY_LINE = "*click*  Empty. [R] to reload."
NO_MAGS_LINE = "You (to yourself): No magazines left for this one."
RELOAD_LINE = "You fumble the magazine out, push a new one in. It clicks."
PISTOL_GUARD = [   # the slumped guard about halfway along their route: walk up to him and you take his pistol
    ("You kneel beside him and open his fingers, one by one, from the grip of his pistol.", W, 3.5),
    ("You: Sorry. I need this more than you now.", YOU, 2.5),
    ("One magazine. Eight rounds.", W, 2.5),
]
PISTOL_GUARD_AFTER = [("As you stand up, his body begins to glow - and then he is gone, too.", W, 4.0),
                      ("Hold the RIGHT mouse button to raise the pistol, LEFT to fire. TAB: your notebook.", GOOD, 5.0)]

# The chase through the rooms south of the 682 corridor: a lockdown shutter cuts off the corridor west, so you
# run through six narrow cells and the maintenance room (zig-zag through their doors) while SCP-682 smashes
# straight through the walls between them (build_breakout.py: CHASE_CELLS, SmashWalls).
CHASE_FAST = 820.0          # 682 far behind you: it catches up quickly
CHASE_MID = 430.0
CHASE_CREEP = 300.0         # right behind you (now 360 when you walk or stand, 560 / 60 while you run, and it never cuts you off in the cells: patch_blueprints.py, fear_legs)
CHASE_FAR, CHASE_NEAR = 1100.0, 650.0
CATCH_RANGE = 230.0
SMASH_RANGE = 320.0         # 682 this close to a scripted wall: it bursts
HOME_IN_RANGE = 430.0       # this close (in the same room) it comes straight at you
SHUTTER_LINE = "Behind you, a lockdown shutter slams down across the corridor. The only way is through the cells!"
CHASE_LINE = "RUN! Through the cells - sprint with SHIFT! Fear drives your legs faster than ever."
BACKUP_CARD_LINE = "On the floor between the lockers: another Level 3 keycard! Someone dropped it running."

# The ending, outside: the service elevator comes up into a yard behind the facility. Open ground, cold night
# air, floodlights - and a helicopter with its rotors turning.
OUTSIDE_LINES = [("The doors open. Cold night air. Open ground, floodlights - you are OUTSIDE.", W, 4.5),
                 ("A helicopter waits on the pad, its rotors turning slowly.", W, 4.0)]
ENDING_ANSWER = [("Soldiers in grey, with red stripes. None of them raise their weapons. Some of them nod to you.", W, 5.0),
                 ("Soldier: This way, doctor. Someone wants to meet you.", SOLDIER, 4.5),
                 ("Soldier: Don't worry. We're the good guys. ...Tonight, anyway.", SOLDIER, 4.5)]
ENDING_BOARD = [("You climb in. The doors slide shut, and the ground drops away beneath you.", W, 4.5)]
ENDING_IGNORE = [("Rifles. A dozen red dots crawl over your chest.", W, 4.0),
                 ("Soldier: DOWN! ON THE FLOOR! NOW!", SOLDIER, 3.0),
                 ("Soldier: He didn't answer the call. Take him to the chopper.", SOLDIER, 3.5)]
ENDING_IGNORE_AFTER = [("Hands drag you across the cold ground. The roar of rotors. Then nothing.", W, 4.5)]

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


def beast(anim):
    """In the director's scenes: SCP-682 plays one of BEAST_ONCE's animations."""
    return f"(@BP_SCP682.PlayOnce :self (@GetMonster) :Which {BEAST_ONCE[anim][0]})"


def sfx(name, volume=1.0):
    return f'(Audio|PlaySound2D :Sound "{snd(name)}" :VolumeMultiplier {volume})'

# ---------------------------------------------------------------------------
# Input
# ---------------------------------------------------------------------------

def build_input():
    L.ensure_dir(L.INPUT_DIR)
    at = L.asset_tools()
    def make(name, cls, factory):
        # normally wiped and created new; if the wipe could not remove one (it happens after an interrupted
        # build), reuse it instead of failing
        a = at.create_asset(name, L.INPUT_DIR, cls, factory)
        if a is None:
            a = unreal.load_asset(f"{L.INPUT_DIR}/{name}.{name}")
            log(f"{name}: reusing the existing asset")
        return a
    actions = {}
    for name in ("IA_Interact", "IA_Crouch", "IA_Ignore", "IA_Choice1", "IA_Choice2", "IA_Choice3",
                 "IA_Notebook", "IA_Fire", "IA_Aim", "IA_Flashlight", "IA_Reload", "IA_Weapon"):
        actions[name] = make(name, unreal.InputAction, None)
    imc = make("IMC_Breakout", unreal.InputMappingContext, unreal.InputMappingContext_Factory())
    imc.unmap_all()
    mapped = []
    for ia, key in (("IA_Interact", "E"), ("IA_Crouch", "LeftControl"), ("IA_Crouch", "C"), ("IA_Ignore", "Q"),
                    ("IA_Choice1", "One"), ("IA_Choice1", "NumPadOne"), ("IA_Choice2", "Two"),
                    ("IA_Choice2", "NumPadTwo"), ("IA_Choice3", "Three"), ("IA_Choice3", "NumPadThree"),
                    ("IA_Notebook", "Tab"), ("IA_Notebook", "I"), ("IA_Fire", "LeftMouseButton"),
                    ("IA_Aim", "RightMouseButton"), ("IA_Flashlight", "F"), ("IA_Reload", "R"),
                    ("IA_Weapon", "X"), ("IA_Weapon", "MouseScrollUp"), ("IA_Weapon", "MouseScrollDown")):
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
        # the characters' gear (gear_parts): Foundation guards' navy kit, the soldiers' grey kit with red stripes
        "MI_GearGuard": (0.02, 0.028, 0.05), "MI_GearSoldier": (0.16, 0.16, 0.17), "MI_GearRed": (0.5, 0.02, 0.025),
        "MI_GearBlack": (0.012, 0.012, 0.014), "MI_GearWhite": (0.8, 0.8, 0.78), "MI_Hair": (0.05, 0.032, 0.02),
    }
    for n, c in colours.items():
        make_mi(n, flat, {"Base Color": c})
    # The mannequins, tinted per group. Manny/Quinn have two material slots (head+legs, torso); the torso
    # material has a small glowing logo (LogoTint).
    mm = "/Game/Characters/Mannequins/Materials"
    bodies = {   # group: (head and legs, torso, logo)
        "Guard": ((0.03, 0.045, 0.1), (0.07, 0.1, 0.18), (0.6, 0.7, 0.9)),          # Foundation: navy blue
        "Soldier": ((0.04, 0.04, 0.045), (0.28, 0.012, 0.02), (0.9, 0.05, 0.03)),   # villain: charcoal and crimson
        "Grifinik": ((0.01, 0.008, 0.012), (0.018, 0.012, 0.012), (1.0, 0.4, 0.05)),  # black, orange spark
        "Scientist": ((0.8, 0.8, 0.8), (0.72, 0.76, 0.8), (0.3, 0.6, 1.0)),         # you: white lab coat
    }
    for g, (c1, c2, logo) in bodies.items():
        make_mi(f"MI_Body_{g}_A", f"{mm}/Manny/MI_Manny_01_New", {"Paint Tint": c1, "LogoTint": logo})
        make_mi(f"MI_Body_{g}_B", f"{mm}/Manny/MI_Manny_02_New", {"Paint Tint": c2, "LogoTint": logo})
    make_mi("MI_Body_Girl_A", f"{mm}/Quinn/MI_Quinn_01", {"Paint Tint": (0.85, 0.86, 0.9)})   # pale patient clothes
    make_mi("MI_Body_Girl_B", f"{mm}/Quinn/MI_Quinn_02", {"Paint Tint": (0.62, 0.68, 0.8)})
    # Glow: unlit, emissive Color x Glow. Grifinik's visor slit (green calm / red hostile, set at runtime with
    # "Set Vector Parameter Value on Materials", parameter Color) and the orange trim of his armour.
    at = L.asset_tools()
    mel = unreal.MaterialEditingLibrary
    g = at.create_asset("M_Glow", L.MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    g.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    col = mel.create_material_expression(g, unreal.MaterialExpressionVectorParameter, -500, 0)
    col.set_editor_property("parameter_name", "Color")
    col.set_editor_property("default_value", unreal.LinearColor(0.05, 1.0, 0.25, 1.0))
    glow = mel.create_material_expression(g, unreal.MaterialExpressionScalarParameter, -500, 200)
    glow.set_editor_property("parameter_name", "Glow")
    glow.set_editor_property("default_value", 8.0)
    mul = mel.create_material_expression(g, unreal.MaterialExpressionMultiply, -250, 100)
    mel.connect_material_expressions(col, "", mul, "A")
    mel.connect_material_expressions(glow, "", mul, "B")
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(g)
    make_mi("MI_GrifTrim", mat("M_Glow"), {"Color": (1.0, 0.33, 0.04)}, {"Glow": 4.0})
    make_mi("MI_GrifArmor", flat, {"Base Color": (0.022, 0.02, 0.026)})
    # Glass: simple translucent material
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


def part_tools():
    """Helpers to lay pieces out on the mannequin in its reference pose (mesh space: +Y forward, +Z up, +X his
    left). Each piece is stored relative to the bone it is attached to:
    (component name, shape, material, bone, transform relative to the bone)."""
    sk = unreal.load_asset(MANNY)
    pose = unreal.AnimPoseExtensions.get_reference_pose(sk.get_editor_property("skeleton"))

    def bone(b):
        return unreal.AnimPoseExtensions.get_bone_pose(pose, b, unreal.AnimPoseSpaces.WORLD)

    parts = []

    def add(name, shape, material, b, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
        want = unreal.Transform(vec(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]), vec(*scale))
        parts.append((name, shape, material, b, unreal.MathLibrary.make_relative_transform(want, bone(b))))

    def strip(prefix, pts, material, b, width, depth=1.0, normal=None, center=None):
        """A thin glowing line along pts (mesh space): one flat box per stretch, lying on the surface (its
        normal is `normal`, or points away from `center`)."""
        for i, (p, q) in enumerate(zip(pts, pts[1:])):
            d = unreal.Vector(q[0] - p[0], q[1] - p[1], q[2] - p[2])
            ln = math.dist(p, q)
            m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2)
            n = normal or (m[0] - center[0], m[1] - center[1], m[2] - center[2])
            r = unreal.MathLibrary.make_rot_from_xy(d, unreal.Vector(*n))
            add(f"{prefix}{i + 1}", L.CUBE, material, b, m, (r.roll, r.pitch, r.yaw),
                ((ln + 0.6) / 100.0, depth / 100.0, width / 100.0))

    def along(b0, b1, t):
        """The point t of the way from bone b0 to bone b1, and the direction from b0 to b1."""
        a, c = bone(b0).translation, bone(b1).translation
        d = unreal.Vector(c.x - a.x, c.y - a.y, c.z - a.z)
        return (a.x + t * d.x, a.y + t * d.y, a.z + t * d.z), d

    def band(name, material, b0, b1, t, radius, length):
        """A ring (a short cylinder) around a limb, t of the way from bone b0 to b1."""
        p, d = along(b0, b1, t)
        r = unreal.MathLibrary.make_rot_from_z(d)
        add(name, L.CYLINDER, material, b0, p, (r.roll, r.pitch, r.yaw), (radius / 50.0, radius / 50.0, length / 100.0))

    def on_limb(name, shape, material, b0, b1, t, out, size, side):
        """A piece lying on the outer side of a limb (side +1 left, -1 right), t of the way from b0 to b1,
        `out` cm off the bone line; size = (thickness, width, length along the limb) in cm."""
        p, d = along(b0, b1, t)
        ln = math.sqrt(d.x * d.x + d.y * d.y + d.z * d.z)
        dn = (d.x / ln, d.y / ln, d.z / ln)
        w = (side * 1.0, 0.25, 0.0)
        k = sum(a * b for a, b in zip(w, dn))
        n = tuple(a - k * b for a, b in zip(w, dn))
        nl = math.sqrt(sum(a * a for a in n))
        n = tuple(a / nl for a in n)
        r = unreal.MathLibrary.make_rot_from_xz(unreal.Vector(*n), unreal.Vector(*dn))
        add(name, shape, material, b0, (p[0] + n[0] * out, p[1] + n[1] * out, p[2] + n[2] * out),
            (r.roll, r.pitch, r.yaw), (size[0] / 100.0, size[1] / 100.0, size[2] / 100.0))

    return parts, bone, add, strip, band, on_limb


def rifle_hold():
    """Where the Gun component sits on hand_r (location, rotation), from RIFLE_HAND and RIFLE_PARTS."""
    loc, q = RIFLE_HAND
    hand = unreal.Transform(vec(*loc), unreal.Quat(*q).rotator(), vec(1, 1, 1))
    want = unreal.Transform(vec(*RIFLE_PARTS[0][1]), unreal.Rotator(roll=0.0, pitch=0.0, yaw=90.0), vec(1, 1, 1))
    rel = unreal.MathLibrary.make_relative_transform(want, hand)
    return rel.translation, rel.rotation.rotator()


def armor_parts():
    """Grifinik's armour (see part_tools)."""
    parts, bone, add, strip, _band, _on_limb = part_tools()

    def unit(v):
        ln = math.sqrt(sum(c * c for c in v))
        return tuple(c / ln for c in v)

    def cross(a, b):
        return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

    armour, trim, green = mat("MI_GrifArmor"), mat("MI_GrifTrim"), mat("M_Glow")
    # Alex's sketch (front view): a GREEN curved visor across the helmet (a U, like a smile) and the same green
    # curve across the upper chest; ORANGE: curved brackets down both sides of the torso, jagged lightning lines
    # down both arms from shoulder to wrist, a round glowing orb on each shoulder (a green speck in it) and on
    # each knee. The green parts turn red when he is hostile (SetVisor); the orange ones never change.
    add("Helmet", L.SPHERE, armour, "head", (0, 1.5, 171), scale=(0.25, 0.28, 0.27))
    hc, hr = (0.0, 1.5, 171.0), (12.5, 14.0, 13.5)
    visor = []
    for x in (-7.5, -5.0, -2.5, 0.0, 2.5, 5.0, 7.5):
        z = 170.4 + 0.045 * x * x
        k = max(0.0, 1.0 - (x / hr[0]) ** 2 - ((z - hc[2]) / hr[2]) ** 2)
        visor.append((x, hc[1] + hr[1] * math.sqrt(k) + 0.3, z))
    strip("VisorArc", visor, green, "head", 2.2, 1.4, center=hc)
    add("ChestPlate", L.CUBE, armour, "spine_05", (0, 12.5, 138), scale=(0.30, 0.05, 0.24))
    chest = [(x, 15.4, 143.0 + 0.03 * x * x) for x in (-11.0, -7.33, -3.67, 0.0, 3.67, 7.33, 11.0)]
    strip("ChestArc", chest, green, "spine_05", 1.8, 0.8, normal=(0.0, 1.0, 0.0))
    for side, sx in (("L", 1.0), ("R", -1.0)):
        # the brackets ( ) down the sides of the torso, bowing outward in the middle
        fl = [(sx * (15.5 + 2.5 * math.sin(math.pi * i / 6.0) - 1.5 * i / 6.0), 8.0, 147.0 - i * 34.0 / 6.0)
              for i in range(7)]
        strip(f"Flank{side}", fl[:4], trim, "spine_05", 1.6, 1.0, normal=(sx, 0.5, 0.0))
        strip(f"FlankLow{side}", fl[3:], trim, "spine_03", 1.6, 1.0, normal=(sx, 0.5, 0.0))
        # lightning down the arm: zigzag on its front-outer side, shoulder to elbow, elbow to wrist
        s = side.lower()
        joints = [bone(f"upperarm_{s}").translation, bone(f"lowerarm_{s}").translation, bone(f"hand_{s}").translation]
        for part, (a, b, rad, bn) in (("U", (joints[0], joints[1], 5.4, f"upperarm_{s}")),
                                      ("F", (joints[1], joints[2], 6.0, f"lowerarm_{s}"))):
            d = unit((b.x - a.x, b.y - a.y, b.z - a.z))
            want = (0.6 * sx, 1.0, 0.0)   # front and outward
            dd = sum(w * c for w, c in zip(want, d))
            n = unit(tuple(w - dd * c for w, c in zip(want, d)))
            lat = unit(cross(d, n))
            zig = []
            for i in range(7):
                t = 0.08 + 0.85 * i / 6.0
                o = 1.6 if i % 2 else -1.6
                zig.append(tuple(pa + (pb - pa) * t + n_ * rad + l_ * o
                                 for pa, pb, n_, l_ in zip((a.x, a.y, a.z), (b.x, b.y, b.z), n, lat)))
            strip(f"Arm{part}{side}", zig, trim, bn, 1.3, 1.0, normal=n)
        # glowing orbs: on the shoulder (with a small green speck) and on the knee
        add(f"OrbShoulder{side}", L.SPHERE, trim, f"clavicle_{s}", (sx * 18.0, 4.5, 154.0), scale=(0.065, 0.065, 0.065))
        add(f"Speck{side}", L.SPHERE, green, f"clavicle_{s}", (sx * 18.0, 7.6, 154.3), scale=(0.02, 0.02, 0.02))
        kn = bone(f"calf_{s}").translation
        add(f"OrbKnee{side}", L.SPHERE, trim, f"calf_{s}", (kn.x, kn.y + 7.0, kn.z + 1.0), scale=(0.06, 0.06, 0.06))
    # shoulder guards
    add("ShoulderL", L.SPHERE, armour, "clavicle_l", (18, -1.5, 151), (0, -25, 0), (0.17, 0.2, 0.09))
    add("ShoulderR", L.SPHERE, armour, "clavicle_r", (-18, -1.5, 151), (0, 25, 0), (0.17, 0.2, 0.09))
    add("Belt", L.CYLINDER, armour, "pelvis", (0, 2.5, 101), scale=(0.35, 0.27, 0.05))
    # bracers on the forearms (along the forearm, 60% of the way to the wrist)
    for side, sx in (("l", 1.0), ("r", -1.0)):
        e = bone(f"lowerarm_{side}").translation
        h = bone(f"hand_{side}").translation
        d = unreal.Vector(h.x - e.x, h.y - e.y, h.z - e.z)
        r = unreal.MathLibrary.make_rot_from_z(d)
        add(f"Bracer{side.upper()}", L.CYLINDER, armour, f"lowerarm_{side}",
            (e.x + 0.6 * d.x, e.y + 0.6 * d.y, e.z + 0.6 * d.z), (r.roll, r.pitch, r.yaw), (0.11, 0.11, 0.13))
    return parts

GEAR_BPS = {"Guard": "BP_Guard", "Soldier": "BP_Soldier", "Girl": "BP_Girl"}   # the story actors with gear


def gear_parts(group):
    """Graybox gear for the other characters, fixed to their bones like Grifinik's armour (see part_tools).
    Guard: the Foundation guards (navy helmet, vest with pouches, radio, belt, holster, white arm patch).
    Soldier: the soldiers in grey with red stripes (helmet with a red stripe, goggles, face mask, grey plate
    carrier with a red stripe, backpack, red armbands, knee pads, belt with pouches).
    Girl: Subject G (dark hair down to her shoulders, a white hospital band on her wrist)."""
    parts, bone, add, strip, band, on_limb = part_tools()
    black, white, red = mat("MI_GearBlack"), mat("MI_GearWhite"), mat("MI_GearRed")
    if group == "Guard":
        kit = mat("MI_GearGuard")
        add("GearHelmet", L.SPHERE, kit, "head", (0, -0.5, 174), scale=(0.24, 0.27, 0.2))
        add("GearVestF", L.CUBE, kit, "spine_05", (0, 12.0, 134), scale=(0.31, 0.055, 0.27))
        add("GearVestB", L.CUBE, kit, "spine_05", (0, -11.5, 134), scale=(0.30, 0.05, 0.27))
        for i, x in enumerate((-8.0, 0.0, 8.0)):
            add(f"GearPouch{i + 1}", L.CUBE, black, "spine_03", (x, 16.0, 125), scale=(0.07, 0.035, 0.075))
        add("GearRadio", L.CUBE, black, "spine_05", (9, 15.5, 145), scale=(0.05, 0.035, 0.08))
        add("GearAntenna", L.CYLINDER, black, "spine_05", (10.5, 15.5, 153), scale=(0.012, 0.012, 0.08))
        add("GearBelt", L.CYLINDER, black, "pelvis", (0, 2, 100), scale=(0.34, 0.26, 0.045))
        on_limb("GearHolster", L.CUBE, black, "thigh_r", "calf_r", 0.22, 9.0, (5.0, 8.0, 17.0), -1)
        on_limb("GearPatch", L.CUBE, white, "upperarm_l", "lowerarm_l", 0.3, 5.5, (0.8, 5.5, 7.0), 1)
    elif group == "Soldier":
        kit = mat("MI_GearSoldier")
        hc, hr = (0.0, -0.5, 174.0), (12.5, 14.0, 10.5)
        add("GearHelmet", L.SPHERE, kit, "head", hc, scale=(0.25, 0.28, 0.21))
        top = [(0.0, hc[1] + (hr[1] + 0.3) * math.cos(math.radians(a)), hc[2] + (hr[2] + 0.3) * math.sin(math.radians(a)))
               for a in (25, 50, 75, 100, 125, 150)]
        strip("GearStripe", top, red, "head", 2.6, 0.8, center=hc)
        add("GearGoggles", L.CUBE, black, "head", (0, 11.0, 168.5), scale=(0.17, 0.035, 0.05))
        add("GearMask", L.CUBE, black, "head", (0, 9.0, 160.5), scale=(0.14, 0.05, 0.08))
        add("GearVestF", L.CUBE, kit, "spine_05", (0, 12.5, 133), scale=(0.33, 0.06, 0.29))
        add("GearVestB", L.CUBE, kit, "spine_05", (0, -12.0, 133), scale=(0.32, 0.055, 0.29))
        add("GearVestStripe", L.CUBE, red, "spine_05", (0, 15.6, 139), scale=(0.335, 0.008, 0.03))
        add("GearPack", L.CUBE, kit, "spine_05", (0, -20.0, 135), scale=(0.26, 0.11, 0.3))
        add("GearBelt", L.CYLINDER, black, "pelvis", (0, 2, 100), scale=(0.35, 0.27, 0.05))
        for side, sx in (("L", 1.0), ("R", -1.0)):
            s_ = side.lower()
            band(f"GearArmband{side}", red, f"upperarm_{s_}", f"lowerarm_{s_}", 0.45, 6.3, 5.0)
            kn = bone(f"calf_{s_}").translation
            add(f"GearKnee{side}", L.SPHERE, kit, f"calf_{s_}", (kn.x, kn.y + 6.5, kn.z + 1.0), scale=(0.075, 0.06, 0.085))
            add(f"GearBeltPouch{side}", L.CUBE, kit, "pelvis", (sx * 15.5, 5.0, 97), scale=(0.05, 0.08, 0.08))
    elif group == "Girl":
        hair = mat("MI_Hair")
        add("GearHair", L.SPHERE, hair, "head", (0, -2.0, 171.5), scale=(0.2, 0.22, 0.19))
        add("GearHairBack", L.CUBE, hair, "head", (0, -8.5, 159), scale=(0.17, 0.05, 0.2))
        band("GearWristband", white, "lowerarm_l", "hand_l", 0.86, 4.2, 2.5)
    else:
        err(f"gear_parts: unknown group {group}")
    return parts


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
                 ("bCinematic", "bool"), ("ChoiceTitle", "string"), ("ChoiceA", "string"), ("ChoiceB", "string"),
                 ("ChoiceC", "string"), ("bNotebook", "bool"), ("DropCount", "int")):
        L.add_var(hud, n, t)
    # the notebook's pages: each item's name, two lines of notes, its kind (0 worn, 1 story, 2 room) and its
    # pencil sketch (segments SegFirst..SegLast-1 of the Seg* arrays, in a 100 x 100 box)
    for n, t in (("ItemNames", "string"), ("ItemNote1", "string"), ("ItemNote2", "string"), ("ItemKinds", "int"),
                 ("SegFirst", "int"), ("SegLast", "int"), ("SegX1", "float"), ("SegY1", "float"), ("SegX2", "float"),
                 ("SegY2", "float")):
        L.add_var(hud, n, t, array=True)
    L.add_fn(hud, "ShowSubtitle", [("Text", "string"), ("Color", "LinearColor"), ("Duration", "float")])
    L.add_fn(hud, "SetPrompt", [("Text", "string")])
    L.add_fn(hud, "SetObjective", [("Text", "string")])
    L.add_fn(hud, "ShowBigText", [("Text", "string"), ("Duration", "float")])
    L.add_fn(hud, "SetLetterbox", [("On", "bool")])
    L.add_fn(hud, "SetChoices", [("Title", "string"), ("A", "string"), ("B", "string"), ("C", "string")])
    L.add_fn(hud, "ShowNotebook", [("On", "bool")])   # not SetNotebook: that is bNotebook's setter
    L.add_fn(hud, "DrawNotebook", [("SizeX", "int"), ("SizeY", "int")])
    L.compile_bp(hud)
    sx1, sy1, sx2, sy2, first, last = [], [], [], [], [], []
    for _k, _n, _sl, _kind, _a, _b, sketch in ITEMS:
        first.append(len(sx1))
        for poly in sketch:
            for (x1, y1), (x2, y2) in zip(poly, poly[1:]):
                sx1.append(float(x1)); sy1.append(float(y1)); sx2.append(float(x2)); sy2.append(float(y2))
        last.append(len(sx1))
    L.set_defaults(hud, {"ItemNames": [it[1] for it in ITEMS], "ItemNote1": [it[4] for it in ITEMS],
                         "ItemNote2": [it[5] for it in ITEMS],
                         "ItemKinds": [{"worn": 0, "story": 1, "room": 2}[it[3]] for it in ITEMS],
                         "SegFirst": first, "SegLast": last, "SegX1": sx1, "SegY1": sy1, "SegX2": sx2, "SegY2": sy2})

    # ---- Interactable base (no components; children add their meshes)
    inter = L.create_bp("BP_Interactable", Actor)
    L.add_var(inter, "Prompt", "string", editable=True)
    L.add_fn(inter, "Interact", [("Player", Actor)], [("Handled", "bool")])  # has an output so children override it as a function
    L.add_fn(inter, "SayLine", [("Text", "string"), ("Color", "LinearColor"), ("Duration", "float")])
    # hit by one of your shots (Mission 2's range targets override it)
    L.add_fn(inter, "OnShot", [("Player", Actor)], [("Handled", "bool")])
    L.add_comp(inter, unreal.SceneComponent, "Root")
    L.compile_bp(inter)
    inter_c = inter.generated_class()

    # ---- Player (child of the template's horror character: sprint + stamina bar)
    horror = unreal.load_asset("/Game/Variant_Horror/Blueprints/BP_HorrorCharacter")
    pl = L.create_bp("BP_BreakoutPlayer", horror.generated_class())
    L.add_var(pl, "Keycards", "name", array=True, editable=True)
    L.add_var(pl, "FocusActor", Actor)
    L.add_var(pl, "bInHidingSpot", "bool")
    L.add_var(pl, "CamRig", unreal.SceneComponent.static_class())   # the arms mesh the camera hangs on
    L.add_var(pl, "CrouchOffset", "float")
    L.add_var(pl, "CrouchDrop", "float", editable=True)
    L.add_var(pl, "bFrozen", "bool")          # body locked (cutscenes, lying on the floor); looking around still works
    L.add_var(pl, "LieOffset", "float")
    L.add_var(pl, "LieTarget", "float")
    L.add_var(pl, "LieSpeed", "float")
    # a scared scientist: Fear 0..1 (camera sway, heavy breathing), flinches at loud noises
    for n, t in (("Fear", "float"), ("NextFearShake", "float"), ("NextBreath", "float"),
                 ("FearShakes", "int"), ("Flinches", "int"), ("Breaths", "int")):
        L.add_var(pl, n, t)
    # fear carries you into a hiding spot: you run along RunPath (the last point is the spot), looking where
    # you run and, on the last stretch, toward RunLook (Grifinik); Runs counts them
    L.add_var(pl, "RunPath", "Vector", array=True)
    for n, t in (("RunIndex", "int"), ("bRunning", "bool"), ("RunLook", "Vector"), ("Runs", "int"),
                 ("RunSpeed", "float"), ("bRunNoCower", "bool")):   # walking out of the elevator: slower, standing
        L.add_var(pl, n, t)
    L.add_fn(pl, "FindCamRig")
    L.add_fn(pl, "WearBody", [("Vest", "bool")])   # your own body: the lab coat, or the squad's gear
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
    L.add_fn(pl, "Cower", [("On", "bool")])
    L.add_fn(pl, "Scare", [("Amount", "float")])
    L.add_fn(pl, "Flinch")
    L.add_fn(pl, "FearTick", [("DeltaSeconds", "float")])
    L.add_fn(pl, "StartRun", [("Path", ("array", "Vector")), ("Look", "Vector")])
    L.add_fn(pl, "RunTick", [("DeltaSeconds", "float")])
    L.add_fn(pl, "LevelCamera")        # the camera never stays tilted sideways (roll)
    for n in ("Choose1", "Choose2", "Choose3"):   # keys 1 2 3: pick a question in the girl's conversation
        L.add_fn(pl, n)
    # what you carry (item ids, see ITEMS), the notebook (Tab) and the pistol (right mouse raises it, left fires)
    L.add_var(pl, "Items", "int", array=True, editable=True)
    L.add_var(pl, "ItemSlots", "int", array=True)    # pockets each item takes (by id)
    L.add_var(pl, "ItemKinds", "int", array=True)    # 0 worn, 1 story, 2 found in a room (by id)
    L.add_var(pl, "SlotCount", "int")
    L.add_var(pl, "DropTmp", "int")
    for n, t in (("Ammo", "int"), ("bAiming", "bool"), ("bNoShoot", "bool"), ("bNotebookOpen", "bool"),
                 ("Shots", "int"), ("Hits682", "int"), ("Refusals", "int"), ("CamComp", unreal.SceneComponent.static_class())):
        L.add_var(pl, n, t)
    L.add_fn(pl, "HasItem", [("Id", "int")], [("Has", "bool")])
    L.add_fn(pl, "UsedSlots", [], [("Used", "int")])
    L.add_fn(pl, "AddItem", [("Id", "int")], [("Ok", "bool")])
    L.add_fn(pl, "DropRoomItem", [("N", "int")])
    L.add_fn(pl, "ToggleNotebook")
    L.add_fn(pl, "AimStart")
    L.add_fn(pl, "AimStop")
    L.add_fn(pl, "Fire")
    L.add_fn(pl, "AimTick", [("DeltaSeconds", "float")])
    L.add_fn(pl, "GivePistol")
    L.add_fn(pl, "AimedAt", [("Eye", "Vector"), ("Fwd", "Vector"), ("At", "Vector")], [("Yes", "bool")])
    # Mission 2: more pockets (the vest), the flashlight (F), the faction's pistol and rifle (Weapon, X switches,
    # R reloads), a line instead of a shot where you mustn't fire (NoFireLine), and a mailbox for the level's own
    # director (a Mission 2 director is no BP_StoryDirector): PendingChoice = key 1 2 3 pressed, PendingTopic = a
    # talk point used (-1 none). The director reads them and puts them back to 0 / -1.
    for n, t in (("PocketSlots", "int"), ("PendingChoice", "int"), ("PendingTopic", "int"), ("bFlashlightOn", "bool"),
                 ("Weapon", "int"), ("SideAmmo", "int"), ("SideMags", "int"), ("RifleAmmo", "int"), ("RifleMags", "int"),
                 ("NoFireLine", "string"), ("Reloads", "int"), ("Switches", "int"), ("TargetHits", "int")):
        L.add_var(pl, n, t)
    L.add_fn(pl, "ApplyItem", [("Id", "int")])
    L.add_fn(pl, "ToggleFlashlight")
    L.add_fn(pl, "Reload")
    L.add_fn(pl, "SwitchWeapon")
    L.add_fn(pl, "ShowGun")
    L.add_fn(pl, "GunAmmo", [], [("Rounds", "int")])
    L.add_fn(pl, "UseRound")
    pistol = L.mesh_comp(pl, "PistolMesh", L.CUBE, loc=(0, 0, 0), scale=(0.28, 0.05, 0.07), material=mat("MI_Helmet"),
                         collision="NoCollision")
    L.set_props(pistol, visible=False, cast_shadow=False)
    grip = L.add_comp(pistol, unreal.StaticMeshComponent, "PistolGrip")
    L.set_props(grip, static_mesh=unreal.load_asset(L.CUBE), relative_location=vec(-30, 0, -90),
                relative_scale3d=vec(0.3, 1.0, 1.6), visible=False, cast_shadow=False)
    grip.set_material(0, unreal.load_asset(mat("MI_Helmet")))
    grip.set_collision_profile_name("NoCollision")
    if env_art.item_look(pistol, "SM_Pistol_Guard"):
        grip.set_static_mesh(None)
    # the compact rifle (Mission 2): a longer black box with a magazine and a stock, held lower and further out
    rifle = L.mesh_comp(pl, "RifleMesh", L.CUBE, loc=(0, 0, 0), scale=(0.62, 0.06, 0.08), material=mat("MI_Helmet"),
                        collision="NoCollision")
    L.set_props(rifle, visible=False, cast_shadow=False)
    for n, loc, sc in (("RifleMag", (8, 0, -110), (0.12, 0.8, 1.6)), ("RifleStock", (-62, 0, -40), (0.25, 0.9, 1.6))):
        c = L.add_comp(rifle, unreal.StaticMeshComponent, n)
        L.set_props(c, static_mesh=unreal.load_asset(L.CUBE), relative_location=vec(*loc), relative_scale3d=vec(*sc),
                    visible=False, cast_shadow=False)
        c.set_material(0, unreal.load_asset(mat("MI_Helmet")))
        c.set_collision_profile_name("NoCollision")
        if REAL_GUNS:
            c.set_static_mesh(None)
    env_art.item_look(rifle, "SM_Rifle_Compact")
    # the flashlight: a spot light on the camera (attached in FindCamRig), off until you have one and press F
    fl = L.add_comp(pl, unreal.SpotLightComponent, "Flashlight")
    L.set_props(fl, intensity=9000.0, attenuation_radius=2600.0, outer_cone_angle=22.0, inner_cone_angle=12.0,
                light_color=unreal.Color(r=255, g=244, b=222, a=255), visible=False, cast_shadows=True)
    L.compile_bp(pl)
    L.set_defaults(pl, {"Items": [ITEM_ID[k] for k in START_ITEMS], "ItemSlots": [it[2] for it in ITEMS],
                        "ItemKinds": [{"worn": 0, "story": 1, "room": 2}[it[3]] for it in ITEMS],
                        "PocketSlots": POCKET_SLOTS, "PendingTopic": -1})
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
        cdo.set_editor_property("Sprint Time", SPRINT_SECONDS)                # a longer sprint (the chase)
        cdo.set_editor_property("Sprint Meter", SPRINT_SECONDS)
        log(f"crouch enabled: {cm.get_editor_property('nav_agent_props').get_editor_property('can_crouch')}, "
            f"walk {cdo.get_editor_property('Walk Speed')}, sprint {cdo.get_editor_property('Sprint Speed')}")
    except Exception as e:
        err(f"movement setup: {e}")
    L.set_defaults(pl, {"CrouchDrop": CROUCH_CAMERA_DROP, "LieSpeed": 5.0, "RunSpeed": RUN_SPEED})
    try:   # your own body (only seen by others, e.g. its shadow): the scientist in the white lab coat (WearBody)
        pm = BT.get_default_object(pl).get_editor_property("mesh")
        me = L.real_body("Scientist")
        if me:
            pm.set_skeletal_mesh_asset(me[0])
        else:
            pm.set_material(0, unreal.load_asset(mat("MI_Body_Scientist_A")))
            pm.set_material(1, unreal.load_asset(mat("MI_Body_Scientist_B")))
    except Exception as e:
        err(f"player body materials: {e}")

    # ---- Keycard
    key = L.create_bp("BP_Keycard", inter_c)
    L.add_var(key, "CardName", "name", editable=True)
    L.add_var(key, "CardLabel", "string", editable=True)
    L.add_fn(key, "Interact")  # override
    card = L.mesh_comp(key, "CardMesh", L.CUBE, loc=(0, 0, 1), scale=(0.3, 0.2, 0.02), material=mat("MI_Keycard"))
    env_art.item_look(card, "SM_Keycard", (0, 0, -1), scale=0.7)    # (the placed cards are scaled by 1.8)
    kb = L.add_comp(key, unreal.BoxComponent, "Box")   # (the real card has no collision: this stops the "look at" trace)
    L.set_props(kb, box_extent=vec(15, 10, 5))
    kb.set_collision_profile_name("UI")
    glow = L.add_comp(key, unreal.PointLightComponent, "Glow")
    L.set_props(glow, intensity=60.0, attenuation_radius=120.0, light_color=unreal.Color(r=80, g=200, b=255, a=255),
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

    # ---- Pickup: a small thing in a room. ItemId >= 0: [E] puts it in your pocket (if there is room) and
    # says ExamineText; ItemId -1: something too big to take, [E] only looks at it.
    pu = L.create_bp("BP_Pickup", inter_c)
    L.add_var(pu, "ItemId", "int", editable=True)
    L.add_var(pu, "ExamineText", "string", editable=True)
    L.add_fn(pu, "Interact")  # override
    L.mesh_comp(pu, "ItemMesh", L.CUBE, loc=(0, 0, 2), scale=(0.22, 0.16, 0.04), material=mat("MI_Paper"))
    pb = L.add_comp(pu, unreal.BoxComponent, "Box")
    L.set_props(pb, box_extent=vec(30, 30, 20))
    pb.set_collision_profile_name("UI")
    L.set_defaults(pu, {"Prompt": "[E] Take it", "ItemId": -1})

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
    boards = [L.mesh_comp(hide, n, L.CUBE, loc=at, scale=size, material=mat("MI_Locker")) for n, at, size in (
        ("Back", (0, 60, 110), (1.3, 0.1, 2.2)), ("Left", (-60, 0, 110), (0.1, 1.3, 2.2)),
        ("Right", (60, 0, 110), (0.1, 1.3, 2.2)), ("Top", (0, 0, 225), (1.3, 1.3, 0.1)))]
    look = env_art.art_mesh("HideLocker")
    if look:      # the real locker with open doors; the four boards stay as its invisible collision
        c = L.mesh_comp(hide, "Art", L.CUBE, collision="NoCollision")
        env_art.wear(c, look)
        for w in boards:
            L.set_props(w, visible=False, cast_shadow=False)
    L.compile_bp(hide)
    # ---- Cover spot: an invisible place to crouch behind cover (the level puts crates, desks, pillars around it)
    cov = L.create_bp("BP_CoverSpot", Actor)
    cvb = L.add_comp(cov, unreal.BoxComponent, "Box")
    L.set_props(cvb, box_extent=vec(45, 45, 90), relative_location=vec(0, 0, 95))
    L.compile_bp(cov)

    # ---- Story actor (placeholder character). Root = static mesh so sweeps work.
    sa = L.create_bp("BP_StoryActor", unreal.StaticMeshActor.static_class())
    for n, t, ed in (("RouteA", "Vector", True), ("RouteB", "Vector", True), ("RouteC", "Vector", True)):
        L.add_var(sa, n, t, array=True, editable=ed)
    L.add_var(sa, "Waypoints", "Vector", array=True)
    for n, t, ed in (("WpIndex", "int", False), ("MoveSpeed", "float", True), ("bMoving", "bool", False),
                     ("bPaused", "bool", False),
                     ("bHideAtEnd", "bool", False), ("bSweepRoute", "bool", True), ("DisplayName", "string", True),
                     ("HomeLocation", "Vector", False),
                     # Grifinik and the girl walking through the facility: they never wait for the player,
                     # they only stop for a moment when the story says so (HoldUntil)
                     ("bLeading", "bool", False), ("HoldUntil", "float", False),
                     # ...or when the player has stopped following and they are out of his sight (the director)
                     ("bHeldBack", "bool", False),
                     # wandering around a spot (soldiers in cutscenes are never frozen in place):
                     # now and then a small step, or a turn of the head (FaceJitter)
                     ("bWander", "bool", False), ("WanderCenter", "Vector", False), ("WanderRadius", "float", False),
                     ("WanderSpeed", "float", True), ("NextWander", "float", False), ("FaceTarget", Actor, False),
                     ("bHasFaceTarget", "bool", False), ("FaceJitter", "float", False), ("bAuraOn", "bool", False),
                     # sinking into Grifinik's shadow (SinkActor: follow him while sinking)
                     ("bSinking", "bool", False), ("SinkFrom", "Vector", False), ("SinkTo", "Vector", False),
                     ("SinkScale", "Vector", False), ("SinkT", "float", False), ("SinkDuration", "float", False),
                     ("bSinkFollow", "bool", False), ("SinkActor", Actor, False),
                     # collected by Grifinik on his way: 1 glow up, 2 the body is gone and its glow drifts to him,
                     # 3 the glow has reached him, 4 his own sparks flared up for it (see the director's PulseTick)
                     ("CollectStage", "int", False), ("CollectT", "float", False), ("CollectBy", Actor, False),
                     # ...then the body is gone and its glow drifts over to him (DriftFrom: where it starts).
                     # Grifinik: each glow that reaches him makes his own sparks flare up (PulseT counts down)
                     ("DriftFrom", "Vector", False), ("PulseT", "float", False), ("Pulses", "int", False),
                     # the mannequin body (set up per character by the level script). AnimSet 0 unarmed, 1 rifle;
                     # DeathAnim 0-3 front/back/left/right; CurAnim 1 idle, 2 walk, 3 jog, 9 dead;
                     # DeathOffset: where the chest ends up after the death animation (x forward, y right, cm)
                     ("bUseBody", "bool", True), ("BodyScale", "float", True), ("AnimSet", "int", True),
                     ("DeathAnim", "int", True), ("bStartDead", "bool", True), ("bDead", "bool", False),
                     ("DeathOffset", "Vector", True),
                     # the template death animations end half-fallen: a moment later the body goes limp (ragdoll)
                     ("bRagdoll", "bool", False), ("RagdollAt", "float", False), ("SinkBodyOff", "Vector", False),
                     # his blood: moved under his chest once the body has settled (bBloodAppears: and shown then)
                     ("Blood", Actor, True), ("bHasBlood", "bool", True), ("bBloodAppears", "bool", True),
                     ("bBloodPlaced", "bool", False),
                     ("CurAnim", "int", False),
                     # a calm guard holds his rifle low; bCalmNow: how the running animation was chosen
                     ("bCalm", "bool", True), ("bCalmNow", "bool", False),
                     # walking right beside someone (the girl beside Grifinik): FollowSide cm to his right (minus =
                     # left); bStepping: actually moving this frame (for the walk animation)
                     ("LeaderActor", Actor, False), ("FollowSide", "float", False), ("bFollowLeader", "bool", False),
                     ("bStepping", "bool", False), ("LastLeaderLoc", "Vector", False),
                     # ...or behind him (Mission 2's squad behind the player): FollowBack cm behind the way he
                     # walks (FollowYaw, smoothed), CurSpeed: how fast it walks this frame (for the animation)
                     ("FollowBack", "float", False), ("FollowYaw", "float", False), ("CurSpeed", "float", False),
                     # how long a collected body's glow takes to drift over to Grifinik; when you first saw the
                     # body (SeenAt) and when it starts to glow because of that (CollectAt)
                     ("DriftDur", "float", False), ("SeenAt", "float", False), ("CollectAt", "float", False)):
        L.add_var(sa, n, t, editable=ed)
    # which mannequin and colours (applied at BeginPlay: edits to the Body component of a placed actor are not kept)
    for n, c in (("BodyMesh", unreal.SkeletalMesh.static_class()), ("BodyMatA", unreal.MaterialInterface.static_class()),
                 ("BodyMatB", unreal.MaterialInterface.static_class())):
        L.add_var(sa, n, c, editable=True)
    # a realistic body (import_characters.py) wears its own gear: no graybox gear on it (ExtraSetup)
    L.add_var(sa, "bRealBody", "bool", editable=True)
    L.add_fn(sa, "StartRoute", [("Route", "int"), ("Speed", "float"), ("HideAtEnd", "bool")])
    L.add_fn(sa, "StartFollow", [("Leader", Actor), ("Side", "float"), ("Speed", "float")])
    L.add_fn(sa, "StartFollowBehind", [("Leader", Actor), ("Side", "float"), ("Back", "float"), ("Speed", "float")])
    L.add_fn(sa, "StopFollow")
    L.add_fn(sa, "SideTick", [("DeltaSeconds", "float")])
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
    L.add_fn(sa, "SinkInto", [("Target", Actor), ("Duration", "float")])
    L.add_fn(sa, "Collect", [("By", Actor)])
    L.add_fn(sa, "Absorb", [("By", Actor)])
    L.add_fn(sa, "Pulse")
    L.add_fn(sa, "AnimTick")
    L.add_fn(sa, "PlayDeath", [("Instant", "bool")])
    L.add_fn(sa, "Ragdoll")
    L.add_fn(sa, "PlaceBlood")
    # for child Blueprints (BP_Grifinik): extra setup at BeginPlay, and the visor
    L.add_fn(sa, "ExtraSetup", [], [("Done", "bool")])
    L.add_fn(sa, "SetVisor", [("Hostile", "bool")], [("Done", "bool")])
    head = L.add_comp(sa, unreal.StaticMeshComponent, "Head")
    L.set_props(head, static_mesh=unreal.load_asset(L.SPHERE), relative_location=vec(0, 0, 62),
                absolute_scale=True, relative_scale3d=vec(0.42, 0.42, 0.42))
    head.set_material(0, unreal.load_asset(mat("MI_Skin")))
    head.set_collision_profile_name("NoCollision")   # (their cylinder is what blocks you: GrifinikManners.cpp)
    # The body: a template mannequin, shown instead of the cylinder when bUseBody is set (the level script picks
    # Manny or Quinn, the group's tinted materials and the size). Feet at the bottom of the cylinder, facing +X.
    body = L.add_comp(sa, unreal.SkeletalMeshComponent, "Body")
    L.set_props(body, skeletal_mesh_asset=unreal.load_asset(MANNY), relative_location=vec(0, 0, -50),
                relative_rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0), absolute_scale=True, visible=False,
                animation_mode=unreal.AnimationMode.ANIMATION_SINGLE_NODE,
                visibility_based_anim_tick_option=unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    body.set_collision_profile_name("NoCollision")
    # a plain black rifle (RIFLE_PARTS), for the rifle poses. Here it lies where the aiming pose holds it (the editor
    # view); BeginPlay puts it into the right hand
    gun, (_n, g0, gs) = body, RIFLE_PARTS[0]
    if REAL_GUNS:
        gs = (100.0, 100.0, 100.0)
    for n, at, size in RIFLE_PARTS:
        size = gs if REAL_GUNS else size
        c = L.add_comp(gun, unreal.StaticMeshComponent, n)
        if n == "Gun":
            gun = c
            L.set_props(c, relative_location=vec(*at), relative_rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=90.0),
                        relative_scale3d=vec(*(v / 100.0 for v in size)))
        else:   # (inside the Gun's box, which is not a cube: its scale is taken out again; its X points forward)
            L.set_props(c, relative_location=vec(*(d * 100.0 / v for d, v in zip((at[1] - g0[1], g0[0] - at[0], at[2] - g0[2]), gs))),
                        relative_scale3d=vec(*(v / w for v, w in zip(size, gs))))
        if not REAL_GUNS:
            L.set_props(c, static_mesh=unreal.load_asset(L.CUBE))
            c.set_material(0, unreal.load_asset(mat("MI_Helmet")))
        elif n == "Gun":
            env_art.wear(c, env_art.art_mesh("SM_Rifle_Faction"))
        L.set_props(c, visible=False)
        c.set_collision_profile_name("NoCollision")
    # Grifinik's army: a particle aura (Niagara, colour parameter "AuraColor") and a glow light
    aura = L.add_comp(sa, unreal.NiagaraComponent, "Aura")
    L.set_props(aura, asset=unreal.load_asset(AURA), auto_activate=False, absolute_scale=True)
    al = L.add_comp(sa, unreal.PointLightComponent, "AuraLight")
    L.set_props(al, intensity=0.0, attenuation_radius=450.0, light_color=unreal.Color(r=255, g=140, b=30, a=255),
                cast_shadows=False, visible=False)
    L.compile_bp(sa)
    try:
        cdo = BT.get_default_object(sa)
        smc = cdo.get_editor_property("static_mesh_component")
        L.set_props(smc, mobility=unreal.ComponentMobility.MOVABLE, static_mesh=unreal.load_asset(L.CYLINDER))
    except Exception as e:
        err(f"story actor root: {e}")
    L.set_defaults(sa, {"MoveSpeed": 220.0, "DisplayName": "Someone", "WanderSpeed": 70.0, "BodyScale": 1.0})
    try:
        BT.get_default_object(sa).set_editor_property("BodyMesh", unreal.load_asset(MANNY))
    except Exception as e:
        err(f"story actor BodyMesh default: {e}")
    sa_c = sa.generated_class()

    # ---- SCP-682 placeholder
    mon = L.create_bp("BP_SCP682", sa_c)
    for n, t, ed in (("bChasing", "bool", False), ("ChaseSpeed", "float", True), ("ChaseEnd", "float", False),
                     ("bExiting", "bool", False),   # first leaves its chamber through RouteB[0], then chases
                     ("NearMissX", "float", True),    # once you run west of this line (and north of NearMissY)
                     ("NearMissY", "float", True),    # it nearly gets you, then stops
                     ("ChaseIndex", "int", False), ("StumbleUntil", "float", False), ("Smashed", "int", False),
                     ("Hits", "int", False),
                     ("bCameThrough", "bool", False)):   # you have been south of NearMissY (in the cells) this chase
        L.add_var(mon, n, t, editable=ed)
    # the chase through the cells: it follows ChasePath and bursts through the SmashWalls on the way (showing
    # the matching SmashDebris)
    L.add_var(mon, "ChasePath", "Vector", array=True, editable=True)
    L.add_var(mon, "SmashWalls", Actor, array=True, editable=True)
    L.add_var(mon, "SmashDebris", Actor, array=True, editable=True)
    L.add_fn(mon, "SmashTick")
    L.add_fn(mon, "Hurt")
    L.add_fn(mon, "CustomTick")  # override
    L.add_fn(mon, "StartChase", [("Duration", "float"), ("Exit", "bool")])   # Exit: first leave the chamber
    L.add_fn(mon, "NearMiss")
    L.add_fn(mon, "CatchPlayer")
    L.add_fn(mon, "ReturnHome")
    # the model (Beast), shown instead of the box: BeastTick picks idle, walk or run from how fast it really moves,
    # turns it smoothly and leaves PlayOnce's animations alone until they are over
    for n, t in (("BeastAnim", "int"), ("BeastSpeed", "float"), ("BeastLast", "Vector"), ("BeastYaw", "float"),
                 ("BeastUntil", "float"), ("BackLeft", "float")):   # BackLeft: how far it still steps back (cm)
        L.add_var(mon, n, t)
    L.add_fn(mon, "BeastTick", [("DeltaSeconds", "float")])
    L.add_fn(mon, "PlayOnce", [("Which", "int")])   # BEAST_ONCE
    if BEAST:   # (its pivot is on the floor under the body's middle, the box is 120 high; the box's scale is 1.2)
        c = L.add_comp(mon, unreal.SkeletalMeshComponent, "Beast")
        L.set_props(c, skeletal_mesh_asset=BEAST, relative_location=vec(0, 0, -50), absolute_scale=True,
                    relative_rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0), bounds_scale=1.6,
                    animation_mode=unreal.AnimationMode.ANIMATION_SINGLE_NODE,
                    visibility_based_anim_tick_option=unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
        c.set_collision_profile_name("NoCollision")   # (the box still stops your bullets)
    L.set_defaults(mon, {"ChaseSpeed": 430.0, "DisplayName": "SCP-682", "NearMissY": -1000000.0})

    # ---- Helicopter: the model made in Blender (import_helicopter.py; its door open), the rotors keep turning.
    # Without the imported meshes: the graybox (a body, a tail and a rotor).
    heli = L.create_bp("BP_Helicopter", Actor)
    L.add_comp(heli, unreal.SceneComponent, "Root")
    if not L.real_heli_parts(heli, door_open=True):
        hm = mat("MI_Helmet")
        for n, loc, sc in (("Cabin", (0, 0, 170), (5.2, 2.4, 2.2)), ("Nose", (300, 0, 150), (1.4, 1.9, 1.5)),
                           ("Tail", (-520, 0, 230), (6.0, 0.45, 0.5)), ("Fin", (-800, 0, 320), (0.8, 0.12, 1.6)),
                           ("SkidL", (0, 120, 15), (4.6, 0.12, 0.12)), ("SkidR", (0, -120, 15), (4.6, 0.12, 0.12)),
                           ("StrutL", (0, 110, 50), (0.15, 0.15, 0.8)), ("StrutR", (0, -110, 50), (0.15, 0.15, 0.8)),
                           ("Mast", (0, 0, 300), (0.3, 0.3, 0.4))):
            L.mesh_comp(heli, n, L.CUBE, loc=loc, scale=sc, material=hm)
        L.mesh_comp(heli, "Window", L.CUBE, loc=(330, 0, 190), scale=(1.0, 1.7, 0.7), material=mat("M_Glass"),
                    collision="NoCollision")
        rotor = L.add_comp(heli, unreal.SceneComponent, "Rotor")
        L.set_props(rotor, relative_location=vec(0, 0, 325))
        for n, yaw in (("BladeA", 0.0), ("BladeB", 90.0)):
            b = L.add_comp(rotor, unreal.StaticMeshComponent, n)
            L.set_props(b, static_mesh=unreal.load_asset(L.CUBE), relative_scale3d=vec(11.0, 0.3, 0.04),
                        relative_rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
            b.set_material(0, unreal.load_asset(hm))
            b.set_collision_profile_name("NoCollision")
        tail_rotor = L.add_comp(heli, unreal.SceneComponent, "TailRotor")   # (empty: the graph turns it too)
        L.set_props(tail_rotor, relative_location=vec(-800, 0, 320))
    lamp = L.add_comp(heli, unreal.SpotLightComponent, "Searchlight")
    L.set_props(lamp, relative_location=vec(*L.HELI_SEARCHLIGHT_AT), relative_rotation=unreal.Rotator(roll=0.0, pitch=-35.0, yaw=0.0),
                intensity=60000.0, attenuation_radius=3500.0, outer_cone_angle=28.0,
                light_color=unreal.Color(r=255, g=245, b=225, a=255))
    L.add_var(heli, "RotorSpeed", "float", editable=True)
    L.compile_bp(heli)
    L.set_defaults(heli, {"RotorSpeed": 260.0})

    # ---- Grifinik: armour and a helmet with a glowing visor slit instead of eyes
    grf = L.create_bp("BP_Grifinik", sa_c)
    L.add_var(grf, "bHostile", "bool")
    L.add_fn(grf, "ExtraSetup")   # override: attach the armour to the mannequin's bones
    L.add_fn(grf, "SetVisor")     # override: green (calm) or red (hostile)
    for name, shape, material, bone, rel in armor_parts():
        r = rel.rotation.rotator()
        c = L.mesh_comp(grf, name, shape, loc=(rel.translation.x, rel.translation.y, rel.translation.z),
                        scale=(rel.scale3d.x, rel.scale3d.y, rel.scale3d.z), rot=(r.roll, r.pitch, r.yaw),
                        material=material, collision="NoCollision")
        L.set_props(c, visible=False, cast_shadow=True)
    L.compile_bp(grf)

    # ---- The guards, the soldiers and the girl: story actors with graybox gear on their bones (gear_parts)
    for group, bp_name in GEAR_BPS.items():
        gbp = L.create_bp(bp_name, sa_c)
        L.add_fn(gbp, "ExtraSetup")   # override: attach the gear to the mannequin's bones
        for name, shape, material, bone_name, rel in gear_parts(group):
            r = rel.rotation.rotator()
            c = L.mesh_comp(gbp, name, shape, loc=(rel.translation.x, rel.translation.y, rel.translation.z),
                            scale=(rel.scale3d.x, rel.scale3d.y, rel.scale3d.z), rot=(r.roll, r.pitch, r.yaw),
                            material=material, collision="NoCollision")
            L.set_props(c, visible=False, cast_shadow=True)
        L.compile_bp(gbp)

    # ---- Camera shakes: explosions, the scared sway, the flinch at loud noises
    def make_shake(name, duration, blend_in, blend_out, rot, loc_z):
        shake = L.create_bp(name, unreal.LegacyCameraShake.static_class())
        L.compile_bp(shake)
        try:
            scdo = BT.get_default_object(shake)
            scdo.set_editor_property("oscillation_duration", duration)
            scdo.set_editor_property("oscillation_blend_in_time", blend_in)
            scdo.set_editor_property("oscillation_blend_out_time", blend_out)
            ro = scdo.get_editor_property("rot_oscillation")
            for axis, (amp, freq) in zip(("pitch", "yaw", "roll"), rot):
                o = ro.get_editor_property(axis)
                o.set_editor_property("amplitude", amp)
                o.set_editor_property("frequency", freq)
                ro.set_editor_property(axis, o)
            scdo.set_editor_property("rot_oscillation", ro)
            lo = scdo.get_editor_property("loc_oscillation")
            oz = lo.get_editor_property("z")
            oz.set_editor_property("amplitude", loc_z[0])
            oz.set_editor_property("frequency", loc_z[1])
            lo.set_editor_property("z", oz)
            scdo.set_editor_property("loc_oscillation", lo)
        except Exception as e:
            err(f"{name} setup: {e}")
        L.compile_bp(shake)

    make_shake("BP_ExplosionShake", 1.2, 0.1, 0.6, ((4.0, 28.0), (3.0, 22.0), (3.0, 18.0)), (6.0, 35.0))
    make_shake("BP_FearShake", 3.0, 0.8, 1.0, ((0.35, 1.1), (0.25, 0.8), (0.4, 0.9)), (0.6, 1.3))   # subtle sway
    make_shake("BP_FlinchShake", 0.35, 0.02, 0.25, ((2.0, 14.0), (0.8, 9.0), (0.6, 11.0)), (2.5, 18.0))

    # ---- Save game: what the game remembers between playthroughs
    sv = L.create_bp("BP_BreakoutSave", unreal.SaveGame.static_class())
    L.add_var(sv, "bTalkHeard", "bool")   # you have heard the girl's whole conversation once
    L.compile_bp(sv)

    # ---- Director
    d = L.create_bp("BP_StoryDirector", Actor)
    door_c = door.generated_class()
    for n, t in (("Girl", sa_c), ("Grifinik", sa_c), ("Monster", mon.generated_class()), ("GirlDoor", door_c),
                 ("WingDoor", door_c), ("GuardCard", key.generated_class()),
                 ("ChaseTrigger", trig.generated_class()), ("Checkpoint", Actor), ("ChamberGlass", Actor),
                 ("Escort", sa_c), ("SecurityDoor", door_c), ("ObsDoor", door_c), ("PlayerSpot", Actor), ("GirlSpot", Actor),
                 ("ShoveSpot", Actor), ("FallenEscort", Actor), ("FallenEscortBlood", Actor),
                 ("GirlTalkPoint", Actor), ("SpySpot", Actor), ("LobbySpot", Actor),
                 ("LiftDoor", door_c), ("LiftTopDoor", door_c), ("LiftBottom", Actor), ("LiftTop", Actor),
                 ("DebugStart", "int"),
                 # v8: the slumped guard with the pistol, the lockdown shutter before the chase, the backup keycard
                 # (only if you left the guard's card by the door), the helicopter outside
                 ("PistolGuard", sa_c), ("PistolPoint", Actor), ("Shutter", Actor), ("BackupCard", key.generated_class()),
                 ("Helicopter", Actor), ("HeliTrigger", trig.generated_class())):
        L.add_var(d, n, t, editable=True)
    for n in ("Soldiers", "LiftSoldiers", "EndSoldiers", "Fallen"):   # Fallen: the dead guards Grifinik collects
        L.add_var(d, n, sa_c, array=True, editable=True)
    L.add_var(d, "BloodPools", Actor, array=True, editable=True)
    L.add_var(d, "HideSpots", Actor, array=True, editable=True)   # lockers + cover spots along the spying route
    # how you run into each hiding spot (same order as HideSpots): A (in the corridor, must be in a straight
    # line from you), then B and C, then the spot itself. The level script works them out.
    for n in ("HideRunA", "HideRunB", "HideRunC"):
        L.add_var(d, n, "Vector", array=True, editable=True)
    L.add_var(d, "RunTmp", "Vector", array=True)
    L.add_var(d, "Rubble", Actor, array=True, editable=True)   # the ceiling that falls in front of the staff lobby
    L.add_var(d, "MainLights", Actor, array=True, editable=True)
    L.add_var(d, "AlarmLights", Actor, array=True, editable=True)
    for n, t in (("bPhoneAwaiting", "bool"), ("bMonsterOut", "bool"), ("bCinematic", "bool"), ("bAnswered", "bool"),
                 ("bLeadersGone", "bool"), ("UnlockedBeat", "int"), ("EscortStage", "int"),
                 ("bShoving", "bool"), ("ShoveFrom", "Vector"), ("ShoveTo", "Vector"), ("ShoveT", "float"),
                 ("bInRoom", "bool"), ("bRoomBusy", "bool"), ("bHinted", "bool"), ("RoomStart", "float"),
                 ("RoomTalks", "int"), ("NextShot", "float"), ("bCardDone", "bool"),
                 # the girl's conversation: picking questions (keys 1 2 3), skipping it on a later playthrough
                 ("bTalkStarted", "bool"), ("bTalkDone", "bool"), ("TalkDoneAt", "float"), ("bTalkHeardBefore", "bool"),
                 ("bChoosing", "bool"), ("bSkipOffer", "bool"), ("ChoiceDeadline", "float"), ("ChoiceRound", "int"),
                 ("LastQuestion", "int"), ("ChoiceA", "string"), ("ChoiceB", "string"), ("ChoiceC", "string"),
                 # the dead guards you see; the ways into other sections while you follow them
                 ("bSeeFlag", "bool"), ("NextWrongWay", "float"), ("WrongWays", "int"),
                 ("bWalkTalk", "bool"), ("WalkIndex", "int"), ("NextWalkLine", "float"), ("WalkTalkRange", "float"),
                 # spying on Grifinik and the girl
                 ("bFollowing", "bool"), ("bCollecting", "bool"), ("bWingClosed", "bool"), ("bFreed", "bool"),
                 ("LastNear", "float"), ("NextEcho", "float"), ("Collected", "int"), ("LostCount", "int"),
                 ("bCollapsed", "bool"),
                 # they wait out of your sight when you stop following (HoldTick)
                 ("HiddenSince", "float"), ("bHeldBack", "bool"), ("HeldCount", "int"), ("Fades", "int"),
                 # fear takes over when you come too close: hiding until they have passed
                 ("bHiding", "bool"), ("HideMin", "float"), ("HideUntil", "float"), ("NextOverwhelm", "float"),
                 ("Overwhelms", "int"), ("Releases", "int"), ("BestSpot", Actor), ("BestScore", "float"),
                 ("BestIndex", "int"),
                 ("bHasBest", "bool"), ("bSpyFlag", "bool"), ("bAheadFlag", "bool"), ("HideFrom", "Vector"),
                 ("SpyFadeAlpha", "float"), ("bPistolTaken", "bool"), ("bBackupShown", "bool"), ("bBackupSaid", "bool"), ("bSpyHinted", "bool"),
                 ("AlarmAudio", unreal.AudioComponent.static_class()), ("RingAudio", unreal.AudioComponent.static_class())):
        L.add_var(d, n, t)
    for n, t in (("WalkKinds", "int"), ("WalkSpeakers", "int"), ("WalkTexts", "string"), ("WalkDurs", "float"),
                 ("QuestionTexts", "string"), ("ChoiceSlots", "int"), ("Asked", "int"), ("ChoiceLog", "int")):
        L.add_var(d, n, t, array=True)
    L.add_var(d, "Gates", Actor, array=True, editable=True)   # invisible walls into the other sections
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
    L.add_fn(d, "AbsorbSoldier", [("Index", "int")])
    L.add_fn(d, "SoldiersHold")
    L.add_fn(d, "Scare", [("Amount", "float")])
    L.add_fn(d, "Flinch")
    L.add_fn(d, "Startle")
    L.add_fn(d, "PlayerCower", [("On", "bool")])
    L.add_fn(d, "PlaceSpy")
    L.add_fn(d, "SpyRun", [], [("Secs", "float")])
    L.add_fn(d, "CollectTick")
    L.add_fn(d, "SeesBody", [("Eye", "Vector"), ("Fwd", "Vector"), ("At", "Vector")], [("Seen", "bool")])
    L.add_fn(d, "GateTick")
    L.add_fn(d, "SetGates", [("On", "bool")])
    L.add_fn(d, "PickChoice", [("N", "int")])
    L.add_fn(d, "ShowChoices")
    L.add_fn(d, "OfferSkip")
    L.add_fn(d, "ShowChoiceHUD")
    L.add_fn(d, "ClearChoices")
    L.add_fn(d, "SaveTalkHeard")
    L.add_fn(d, "LoadTalkHeard")
    L.add_fn(d, "FollowTick")
    L.add_fn(d, "PulseTick")
    L.add_fn(d, "CheckTooClose", [("Loc", "Vector")])
    L.add_fn(d, "CheckRelease", [("Loc", "Vector")])
    L.add_fn(d, "PlayerAhead", [("Loc", "Vector")], [("Ahead", "bool")])
    L.add_fn(d, "NearLeg", [("P", "Vector"), ("A", "Vector"), ("B", "Vector"), ("MinAlong", "float")],
             [("Near", "bool")])
    L.add_fn(d, "SeenFrom", [("From", "Vector"), ("To", "Vector")], [("Seen", "bool")])
    L.add_fn(d, "ClearLine", [("From", "Vector"), ("To", "Vector")], [("Clear", "bool")])
    L.add_fn(d, "HoldTick", [("Loc", "Vector"), ("Dist", "float")])
    L.add_fn(d, "HideAtNearest")
    L.add_fn(d, "ReleaseHide")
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
    L.add_fn(d, "OnNearMiss")
    L.add_fn(d, "OnPlayerCaught")
    L.add_fn(d, "BackupTick")
    L.add_fn(d, "PistolTick")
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
        "QuestionTexts": [q for q, _lines in GIRL_QUESTIONS],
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
                                     "BP_TalkPoint", "BP_Door", "BP_StoryTrigger", "BP_HidingSpot", "BP_CoverSpot",
                                     "BP_StoryActor",
                                     "BP_SCP682", "BP_Grifinik", "BP_StoryDirector", "BP_BreakoutSave",
                                     "BP_Pickup", "BP_Helicopter", *GEAR_BPS.values())}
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
    L.write_graph(h, "SetChoices", """(fn SetChoices (Title A B C)
  (@SetChoiceTitle Title)
  (@SetChoiceA A)
  (@SetChoiceB B)
  (@SetChoiceC C))""")
    L.write_graph(h, "ShowNotebook", "(fn ShowNotebook (On) (@SetbNotebook On))")
    # The notebook: a page of ruled paper; for every thing you carry its pencil sketch, its name and two lines
    # of notes. Top right: your pockets (a filled box per pocket in use). The pistol's rounds are tally marks.
    paper, rule, margin = color(0.86, 0.83, 0.72, 0.97), color(0.35, 0.5, 0.8, 0.35), color(0.75, 0.15, 0.15, 0.7)
    ink, pencil, empty = color(0.06, 0.08, 0.22), color(0.22, 0.22, 0.25), color(0.7, 0.67, 0.58)
    def seg(arr):
        return f"(Utilities|Array|Get(acopy) (@Get{arr}) si)"
    L.write_graph(h, "DrawNotebook", f"""(fn DrawNotebook (SizeX SizeY)
  (bind nx (- (/ SizeX 2) 470))
  (bind ny (- (/ SizeY 2) 330))
  (HUD|DrawRect :RectColor "{paper}" :ScreenX nx :ScreenY ny :ScreenW 940.0 :ScreenH 660.0)
  (for rl (range 1 20)
    (HUD|DrawLine :StartScreenX nx :StartScreenY (+ ny (* rl 33)) :EndScreenX (+ nx 940) :EndScreenY (+ ny (* rl 33)) :LineColor "{rule}" :LineThickness 1.0))
  (HUD|DrawLine :StartScreenX (+ nx 64) :StartScreenY ny :EndScreenX (+ nx 64) :EndScreenY (+ ny 660) :LineColor "{margin}" :LineThickness 1.5)
  (HUD|DrawText :Text "{NOTEBOOK_TITLE}" :TextColor "{ink}" :ScreenX (+ nx 80) :ScreenY (+ ny 10) :Scale 1.5)
  (HUD|DrawText :Text "{NOTEBOOK_HELP}" :TextColor "{pencil}" :ScreenX (+ nx 80) :ScreenY (+ ny 630) :Scale 1.0)
  (bind npl (Utilities|Casting|CastToBP_BreakoutPlayer (Game|GetPlayerCharacter 0))
    (:then
      (bind its (@BP_BreakoutPlayer.GetItems :self npl))
      (bind used (@BP_BreakoutPlayer.UsedSlots :self npl))
      (bind slots (@BP_BreakoutPlayer.GetPocketSlots :self npl))
      (bind pstep (select (> slots 8) 16.0 26.0))
      (bind psize (select (> slots 8) 12.0 18.0))
      (HUD|DrawText :Text "Pockets:" :TextColor "{pencil}" :ScreenX (+ nx 620) :ScreenY (+ ny 16) :Scale 1.1)
      (for ps (range slots)
        (if (< ps used)
          (HUD|DrawRect :RectColor "{ink}" :ScreenX (+ (+ nx 710) (* ps pstep)) :ScreenY (+ ny 20) :ScreenW psize :ScreenH psize)
          (else
            (HUD|DrawRect :RectColor "{empty}" :ScreenX (+ (+ nx 710) (* ps pstep)) :ScreenY (+ ny 20) :ScreenW psize :ScreenH psize))))
      (@SetDropCount 0)
      (for ni (range (Utilities|Array|Length its))
        (bind iid (Utilities|Array|Get(acopy) its ni))
        (bind ncol (select (>= ni 6) 1 0))
        (bind ex (+ (+ nx 80) (* ncol 440)))
        (bind ey (+ (+ ny 64) (* (- ni (* ncol 6)) 92)))
        (for si (range (Utilities|Array|Get(acopy) (@GetSegFirst) iid) (Utilities|Array|Get(acopy) (@GetSegLast) iid))
          (HUD|DrawLine :StartScreenX (+ ex (* {seg('SegX1')} 0.8)) :StartScreenY (+ ey (* {seg('SegY1')} 0.8)) :EndScreenX (+ ex (* {seg('SegX2')} 0.8)) :EndScreenY (+ ey (* {seg('SegY2')} 0.8)) :LineColor "{pencil}" :LineThickness 2.0))
        (HUD|DrawText :Text (Utilities|Array|Get(acopy) (@GetItemNames) iid) :TextColor "{ink}" :ScreenX (+ ex 92) :ScreenY (+ ey 2) :Scale 1.2)
        (HUD|DrawText :Text (Utilities|Array|Get(acopy) (@GetItemNote1) iid) :TextColor "{pencil}" :ScreenX (+ ex 92) :ScreenY (+ ey 28) :Scale 0.95)
        (HUD|DrawText :Text (Utilities|Array|Get(acopy) (@GetItemNote2) iid) :TextColor "{pencil}" :ScreenX (+ ex 92) :ScreenY (+ ey 48) :Scale 0.95)
        (if (== iid {ITEM_ID['pistol']})
          (for ai (range (@BP_BreakoutPlayer.GetAmmo :self npl))
            (HUD|DrawLine :StartScreenX (+ (+ ex 96) (* ai 10)) :StartScreenY (+ ey 70) :EndScreenX (+ (+ ex 96) (* ai 10)) :EndScreenY (+ ey 86) :LineColor "{ink}" :LineThickness 2.0)))
        (if (== iid {ITEM_ID['sidearm']})
          (HUD|DrawText :Text (Utilities|String|Append (Utilities|String|Append "Rounds: " (Utilities|String|ToString(Integer) (@BP_BreakoutPlayer.GetSideAmmo :self npl))) (Utilities|String|Append "     spare magazines: " (Utilities|String|ToString(Integer) (@BP_BreakoutPlayer.GetSideMags :self npl)))) :TextColor "{ink}" :ScreenX (+ ex 96) :ScreenY (+ ey 68) :Scale 0.95))
        (if (== iid {ITEM_ID['rifle']})
          (HUD|DrawText :Text (Utilities|String|Append (Utilities|String|Append "Rounds: " (Utilities|String|ToString(Integer) (@BP_BreakoutPlayer.GetRifleAmmo :self npl))) (Utilities|String|Append "     spare magazines: " (Utilities|String|ToString(Integer) (@BP_BreakoutPlayer.GetRifleMags :self npl)))) :TextColor "{ink}" :ScreenX (+ ex 96) :ScreenY (+ ey 68) :Scale 0.95))
        (if (== (Utilities|Array|Get(acopy) (@GetItemKinds) iid) 2)
          (@SetDropCount (+ (@GetDropCount) 1))
          (if (<= (@GetDropCount) 3)
            (HUD|DrawText :Text (select (== (@GetDropCount) 1) "[1] leave it" (select (== (@GetDropCount) 2) "[2] leave it" "[3] leave it")) :TextColor "{margin}" :ScreenX (+ ex 330) :ScreenY (+ ey 4) :Scale 1.0)))))
    (:CastFailed)))""")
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
  (if (> (Utilities|String|Len (@GetChoiceA)) 0)
    (bind qx (- (/ SizeX 2) 360))
    (bind qy (/ (* SizeY 11) 20))
    (HUD|DrawRect :RectColor "{color(0, 0, 0, 0.6)}" :ScreenX (- qx 24) :ScreenY (- qy 16) :ScreenW 760.0 :ScreenH 178.0)
    (HUD|DrawText :Text (@GetChoiceTitle) :TextColor "{color(0.7, 0.7, 0.7)}" :ScreenX qx :ScreenY qy :Scale 1.3)
    (HUD|DrawText :Text (@GetChoiceA) :TextColor "{YOU}" :ScreenX qx :ScreenY (+ qy 40) :Scale 1.45)
    (HUD|DrawText :Text (@GetChoiceB) :TextColor "{YOU}" :ScreenX qx :ScreenY (+ qy 80) :Scale 1.45)
    (HUD|DrawText :Text (@GetChoiceC) :TextColor "{YOU}" :ScreenX qx :ScreenY (+ qy 120) :Scale 1.45))
  (if (< (Utilities|Time|GetGameTimeinSeconds) (@GetSubtitleEnd))
    (bind (sw sh) (HUD|GetTextSize :Text (@GetSubtitleText) :Scale 1.6))
    (HUD|DrawText :Text (@GetSubtitleText) :TextColor (@GetSubtitleColor) :ScreenX (/ (- SizeX sw) 2) :ScreenY (select (@GetbNotebook) (select (> SizeY 736) (+ (/ SizeY 2) 338) (- SizeY 30)) (/ (* SizeY 4) 5)) :Scale 1.6))
  (if (< (Utilities|Time|GetGameTimeinSeconds) (@GetBigTextEnd))
    (bind (bw bh) (HUD|GetTextSize :Text (@GetBigText) :Scale 3.0))
    (HUD|DrawText :Text (@GetBigText) :TextColor "{color(1, 1, 1)}" :ScreenX (/ (- SizeX bw) 2) :ScreenY (/ (* SizeY 2) 5) :Scale 3.0))
  (if (@GetbNotebook)
    (@DrawNotebook SizeX SizeY)))""")
    L.compile_bp(h)

    # ---------------- Interactable base
    i = bp["BP_Interactable"]
    L.write_graph(i, "Interact", "(fn Interact (Player) (return false))")
    L.write_graph(i, "OnShot", "(fn OnShot (Player) (return false))")
    L.write_graph(i, "SayLine", SAY_FN)
    L.compile_bp(i)

    # ---------------- Player
    p = bp["BP_BreakoutPlayer"]
    L.write_graph(p, "AddKeycard", f"""(fn AddKeycard (Card)
  (Utilities|Array|AddUnique (@GetKeycards) Card)
  (if (== Card "Level2")
    (@AddItem {ITEM_ID['card2']}))
  (if (== Card "Level3")
    (@AddItem {ITEM_ID['card3']})))""")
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
    L.write_graph(p, "FindCamRig", f"""(fn FindCamRig ()
  (bind camc (Utilities|Casting|CastToCameraComponent (Actor|GetComponentbyClass self "/Script/Engine.CameraComponent"))
    (:then
      (@SetCamRig (Transformation|GetAttachParent camc))
      (@SetCamComp camc)
      (Transformation|AttachComponentToComponent :self (@GetPistolMesh) :Parent camc)
      (Transformation|SetRelativeLocation (@GetPistolMesh) (Math|Vector|MakeVector {PISTOL_AT[0]} {PISTOL_AT[1]} {PISTOL_AT[2]}))
      (Transformation|SetRelativeRotation (@GetPistolMesh) (Math|Rotator|MakeRotator 0.0 0.0 0.0))
      (Transformation|AttachComponentToComponent :self (@GetRifleMesh) :Parent camc)
      (Transformation|SetRelativeLocation (@GetRifleMesh) (Math|Vector|MakeVector {RIFLE_AT[0]} {RIFLE_AT[1]} {RIFLE_AT[2]}))
      (Transformation|SetRelativeRotation (@GetRifleMesh) (Math|Rotator|MakeRotator 0.0 0.0 0.0))
      (Transformation|AttachComponentToComponent :self (@GetFlashlight) :Parent camc)
      (Transformation|SetRelativeLocation (@GetFlashlight) (Math|Vector|MakeVector 10.0 -16.0 -12.0))
      (Transformation|SetRelativeRotation (@GetFlashlight) (Math|Rotator|MakeRotator 0.0 0.0 0.0))
      (@WearBody (@HasItem %d)))
    (:CastFailed)))""" % ITEM_ID["vest"])
    # Your own body, in two copies on the same skeleton: the character's mesh (you don't see it, it casts your shadow)
    # and the camera's parent, the first-person mesh only you see (it copies the pose; without a head, see
    # import_characters.py). First the scientist in the lab coat, with the vest on the squad's gear. Without the
    # imported bodies WearBody stays empty (it does nothing): you keep the mannequin set up in the assets phase.
    looks = [(L.real_body(g), L.real_body(g, first_person=True)) for g in ("Kade", "Scientist")]
    if all(b and f for b, f in looks):
        def wear(b, f):
            return (f'(Components|SkeletalMesh|SetSkeletalMeshAsset :self (Variables|Character|GetMesh) :NewMesh "{b[0].get_path_name()}")\n'
                    f'      (Components|SkeletalMesh|SetSkeletalMeshAsset :self fpm :NewMesh "{f[0].get_path_name()}")')
        L.write_graph(p, "WearBody", f"""(fn WearBody (Vest)
  (bind fpm (Utilities|Casting|CastToSkeletalMeshComponent (@GetCamRig))
    (:then
      (if Vest
      {wear(*looks[0])}
      (else
      {wear(*looks[1])})))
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
  (@SetLieSpeed (select On 5.0 {GETUP_SPEED})))""")
    L.write_graph(p, "Cower", f"""(fn Cower (On)
  (@SetLieTarget (select On (- 0.0 {COWER_CAMERA_DROP}) 0.0))
  (@SetLieSpeed 3.0))""")
    # Fear: loud or scary things raise it; it fades slowly. While scared the camera sways a little and
    # you hear yourself breathing hard. A flinch is a quick jolt of the camera.
    L.write_graph(p, "Scare", """(fn Scare (Amount)
  (bind f1 (+ (@GetFear) Amount))
  (@SetFear (select (> f1 1.0) 1.0 f1)))""")
    L.write_graph(p, "Flinch", f"""(fn Flinch ()
  (@SetFlinches (+ (@GetFlinches) 1))
  (Camera|PlayWorldCameraShake :Shake "{FLINCH_SHAKE_C}" :Epicenter (Transformation|GetActorLocation) :InnerRadius 0.0 :OuterRadius 50000.0)
  (@Scare 0.6))""")
    L.write_graph(p, "FearTick", f"""(fn FearTick (DeltaSeconds)
  (bind now {NOW})
  (bind f0 (- (@GetFear) (* DeltaSeconds {FEAR_FADE})))
  (bind fear (@SetFear (select (< f0 0.0) 0.0 f0)))
  (if (and (> fear {FEAR_SWAY_AT}) (> now (@GetNextFearShake)))
    (@SetNextFearShake (+ now 2.6))
    (@SetFearShakes (+ (@GetFearShakes) 1))
    (Camera|PlayWorldCameraShake :Shake "{FEAR_SHAKE_C}" :Epicenter (Transformation|GetActorLocation) :InnerRadius 0.0 :OuterRadius 50000.0))
  (if (and (> fear {FEAR_BREATH_AT}) (> now (@GetNextBreath)))
    (@SetNextBreath (+ now 3.4))
    (@SetBreaths (+ (@GetBreaths) 1))
    (Audio|PlaySound2D :Sound "{snd('S_Breath_Scared')}" :VolumeMultiplier (+ 0.2 (* fear 0.5)))))""")
    L.write_graph(p, "DoIgnore", f"""(fn DoIgnore ()
  (bind dir1 {DIRECTOR}
    (:then (@BP_StoryDirector.PhoneChoice :self dir1 :Answer false))
    (:CastFailed)))""")
    L.write_graph(p, "RespawnAt", "(fn RespawnAt (Location) (Transformation|SetActorLocation :NewLocation Location :bTeleport true))")
    # Fear carries you into cover: no teleport. You run along Path (the body is locked, the camera turns where
    # you run and, on the last stretch, toward Look), then crouch down there (Cower).
    L.write_graph(p, "StartRun", """(fn StartRun (Path Look)
  (@SetRunPath Path)
  (@SetRunIndex 0)
  (@SetRunLook Look)
  (@SetRuns (+ (@GetRuns) 1))
  (@SetbRunning true))""")
    L.write_graph(p, "RunTick", f"""(fn RunTick (DeltaSeconds)
  (if (@GetbRunning)
    (bind rn (Utilities|Array|Length (@GetRunPath)))
    (if (< (@GetRunIndex) rn)
      (bind here (Transformation|GetActorLocation))
      (bind rw (Utilities|Array|Get(acopy) (@GetRunPath) (@GetRunIndex)))
      (bind rt (Math|Vector|MakeVector (.x rw) (.y rw) (.z here)))
      (Transformation|SetActorLocation :NewLocation (Math|Interpolation|VInterptoConstant here rt DeltaSeconds (@GetRunSpeed)) :bSweep false :bTeleport false)
      (bind rlast (>= (@GetRunIndex) (- rn 1)))
      (bind ry (select rlast (.yaw (Math|Rotator|FindLookatRotation rt (@GetRunLook))) (.yaw (Math|Rotator|FindLookatRotation here rt))))
      (if (or rlast (> (Math|Vector|Distance(Vector) here rt) 20.0))
        (bind crot (Pawn|GetControlRotation (Game|GetPlayerController 0)))
        (bind nrot (Math|Interpolation|RInterpTo crot (Math|Rotator|MakeRotator 0.0 0.0 ry) DeltaSeconds 9.0))
        (Pawn|SetControlRotation (Game|GetPlayerController 0) (Math|Rotator|MakeRotator 0.0 (.pitch nrot) (.yaw nrot))))
      (if (< (Math|Vector|Distance(Vector) (Transformation|GetActorLocation) rt) 5.0)
        (@SetRunIndex (+ (@GetRunIndex) 1)))
      (else
        (@SetbRunning false)
        (if (not (@GetbRunNoCower))
          (@Cower true))))))""")
    # The camera is never left tilted sideways (it used to be, sometimes, after fear carried you into cover:
    # the run turned the view from the camera's rotation, which includes the scared sway, and kept its roll).
    L.write_graph(p, "LevelCamera", """(fn LevelCamera ()
  (bind lc (Pawn|GetControlRotation (Game|GetPlayerController 0)))
  (if (or (> (.roll lc) 0.01) (< (.roll lc) -0.01))
    (Pawn|SetControlRotation (Game|GetPlayerController 0) (Math|Rotator|MakeRotator 0.0 (.pitch lc) (.yaw lc)))))""")
    for k in (1, 2, 3):   # keys 1 2 3: a question for the girl, or (notebook open) leave a found thing behind
        L.write_graph(p, f"Choose{k}", f"""(fn Choose{k} ()
  (if (@GetbNotebookOpen)
    (@DropRoomItem {k})
    (else
      (bind dch{k} {DIRECTOR}
        (:then (@BP_StoryDirector.PickChoice :self dch{k} :N {k}))
        (:CastFailed (@SetPendingChoice {k}))))))""")
    # ---- what you carry
    L.write_graph(p, "HasItem", "(fn HasItem (Id) (return (Utilities|Array|ContainsItem (@GetItems) Id)))")
    L.write_graph(p, "UsedSlots", """(fn UsedSlots ()
  (@SetSlotCount 0)
  (for ui (@GetItems)
    (@SetSlotCount (+ (@GetSlotCount) (Utilities|Array|Get(acopy) (@GetItemSlots) ui))))
  (return (@GetSlotCount)))""")
    L.write_graph(p, "AddItem", f"""(fn AddItem (Id)
  (bind had (@HasItem Id))
  (bind full (and (not had) (and (== (Utilities|Array|Get(acopy) (@GetItemKinds) Id) 2) (> (+ (@UsedSlots) (Utilities|Array|Get(acopy) (@GetItemSlots) Id)) (@GetPocketSlots)))))
  (if (not full)
    (Utilities|Array|AddUnique (@GetItems) Id)
    (if (not had)
      (@ApplyItem Id)))
  (return (not full)))""")
    # what a new thing changes: the vest replaces the lab coat (more pockets), the guns come loaded
    I = ITEM_ID
    L.write_graph(p, "ApplyItem", f"""(fn ApplyItem (Id)
  (if (== Id {I['pistol']})
    (@SetWeapon 1))
  (if (== Id {I['vest']})
    (Utilities|Array|RemoveItem (@GetItems) {I['coat']})
    (@SetPocketSlots {VEST_POCKETS})
    (@WearBody true))
  (if (== Id {I['sidearm']})
    (@SetSideAmmo {SIDEARM_AMMO})
    (if (< (@GetWeapon) 2)
      (@SetWeapon 2)))
  (if (== Id {I['magazines']})
    (@SetSideMags {SIDEARM_MAGS}))
  (if (== Id {I['rifle']})
    (@SetRifleAmmo {RIFLE_AMMO})
    (@SetRifleMags {RIFLE_MAGS})
    (@SetWeapon 3)))""")
    L.write_graph(p, "ToggleFlashlight", f"""(fn ToggleFlashlight ()
  (if (@HasItem {I['flashlight']})
    (@SetbFlashlightOn (not (@GetbFlashlightOn)))
    (Rendering|SetVisibility (@GetFlashlight) (@GetbFlashlightOn))
    (Audio|PlaySound2D :Sound "{snd('S_Click')}" :VolumeMultiplier 0.6)))""")
    def reload_branch(w, ammo, mags, full):
        return f"""(if (and (not (@GetbFrozen)) (== (@GetWeapon) {w}))
    (if (and (> (@Get{mags}) 0) (< (@Get{ammo}) {full}))
      (@Set{mags} (- (@Get{mags}) 1))
      (@Set{ammo} {full})
      (@SetReloads (+ (@GetReloads) 1))
      (Audio|PlaySound2D :Sound "{snd('S_Reload')}" :VolumeMultiplier 0.8)
      (@SayLine "{RELOAD_LINE}" "{YOU}" 2.5)
      (elif (<= (@Get{mags}) 0)
        (@SayLine "{NO_MAGS_LINE}" "{YOU}" 2.5))))"""
    L.write_graph(p, "Reload", f"""(fn Reload ()
  {reload_branch(2, "SideAmmo", "SideMags", SIDEARM_AMMO)}
  {reload_branch(3, "RifleAmmo", "RifleMags", RIFLE_AMMO)})""")
    L.write_graph(p, "SwitchWeapon", f"""(fn SwitchWeapon ()
  (if (and (@HasItem {I['sidearm']}) (@HasItem {I['rifle']}))
    (@SetWeapon (select (== (@GetWeapon) 3) 2 3))
    (@SetSwitches (+ (@GetSwitches) 1))
    (@ShowGun)
    (@SayLine (select (== (@GetWeapon) 3) "You sling the pistol and take the rifle." "You let the rifle hang and draw the pistol.") "{YOU}" 2.0)))""")
    # (your own hands on the weapons and the hidden arms of your body: patch_blueprints.py, hands())
    L.write_graph(p, "ShowGun", """(fn ShowGun ()
  (Rendering|SetVisibility (@GetPistolMesh) (and (@GetbAiming) (< (@GetWeapon) 3)) true)
  (Rendering|SetVisibility (@GetRifleMesh) (and (@GetbAiming) (== (@GetWeapon) 3)) true))""")
    L.write_graph(p, "GunAmmo", """(fn GunAmmo ()
  (return (select (== (@GetWeapon) 3) (@GetRifleAmmo) (select (== (@GetWeapon) 2) (@GetSideAmmo) (@GetAmmo)))))""")
    L.write_graph(p, "UseRound", """(fn UseRound ()
  (if (== (@GetWeapon) 3)
    (@SetRifleAmmo (- (@GetRifleAmmo) 1))
    (elif (== (@GetWeapon) 2)
      (@SetSideAmmo (- (@GetSideAmmo) 1))
      (else (@SetAmmo (- (@GetAmmo) 1))))))""")
    L.write_graph(p, "DropRoomItem", f"""(fn DropRoomItem (N)
  (@SetDropTmp 0)
  (@SetSlotCount -1)
  (for di (@GetItems)
    (if (== (Utilities|Array|Get(acopy) (@GetItemKinds) di) 2)
      (@SetDropTmp (+ (@GetDropTmp) 1))
      (if (== (@GetDropTmp) N)
        (@SetSlotCount di))))
  (if (>= (@GetSlotCount) 0)
    (Utilities|Array|RemoveItem (@GetItems) (@GetSlotCount))
    (@SayLine "You leave it behind. There is room in your pockets again." "{YOU}" 3.0)))""")
    L.write_graph(p, "ToggleNotebook", f"""(fn ToggleNotebook ()
  (@SetbNotebookOpen (not (@GetbNotebookOpen)))
  (bind nhud (Utilities|Casting|CastToBP_BreakoutHUD (HUD|GetHUD (Game|GetPlayerController 0)))
    (:then (@BP_BreakoutHUD.ShowNotebook :self nhud :On (@GetbNotebookOpen)))
    (:CastFailed)))""")
    # ---- the pistol: right mouse raises it (your hands shake), left mouse fires (it kicks). Never at the
    # girl or Grifinik: aiming at them, the gun goes down by itself (bNoShoot) and won't fire.
    L.write_graph(p, "GivePistol", f"""(fn GivePistol ()
  (@AddItem {ITEM_ID['pistol']})
  (@SetAmmo {PISTOL_AMMO}))""")
    L.write_graph(p, "AimStart", f"""(fn AimStart ()
  (if (and (> (@GetWeapon) 0) (not (@GetbFrozen)))
    (@SetbAiming true)
    (@ShowGun)))""")
    L.write_graph(p, "AimStop", """(fn AimStop ()
  (@SetbAiming false)
  (@SetbNoShoot false)
  (@ShowGun))""")
    L.write_graph(p, "AimedAt", f"""(fn AimedAt (Eye Fwd At)
  (bind ax (- (.x At) (.x Eye)))
  (bind ay (- (.y At) (.y Eye)))
  (bind az (- (.z At) (.z Eye)))
  (bind al (Math|Vector|Distance(Vector) Eye At))
  (return (and (< al 4000.0) (> (+ (+ (* (.x Fwd) ax) (* (.y Fwd) ay)) (* (.z Fwd) az)) (* al {NO_SHOOT_COS})))))""")
    L.write_graph(p, "AimTick", f"""(fn AimTick (DeltaSeconds)
  (if (@GetbAiming)
    (if (@GetbFrozen)
      (@AimStop)
      (else
        (bind acr (Pawn|GetControlRotation (Game|GetPlayerController 0)))
        (bind ash (* (* {PISTOL_SHAKE} (+ 0.4 (@GetFear))) (select (== (@GetWeapon) 3) 0.45 1.0)))
        (Pawn|SetControlRotation (Game|GetPlayerController 0) (Math|Rotator|MakeRotator 0.0 (+ (.pitch acr) (Math|Random|RandomFloatinRange (- 0.0 ash) ash)) (+ (.yaw acr) (Math|Random|RandomFloatinRange (- 0.0 ash) ash))))
        (bind acam (Game|GetPlayerCameraManager 0))
        (bind ace (Camera|GetCameraLocation acam))
        (bind acf (Math|Vector|GetForwardVector (Camera|GetCameraRotation acam)))
        (bind ad {DIRECTOR}
          (:then
            (@SetbNoShoot (or (@AimedAt ace acf (Transformation|GetActorLocation (@BP_StoryDirector.GetGirl :self ad))) (@AimedAt ace acf (Transformation|GetActorLocation (@BP_StoryDirector.GetGrifinik :self ad)))))
            (Transformation|SetRelativeLocation (@GetPistolMesh) (Math|Vector|MakeVector {PISTOL_AT[0]} {PISTOL_AT[1]} (select (@GetbNoShoot) -45.0 {PISTOL_AT[2]}))))
          (:CastFailed))))))""")
    L.write_graph(p, "Fire", f"""(fn Fire ()
  (if (and (@GetbAiming) (not (@GetbFrozen)))
    (if (@GetbNoShoot)
      (@SetRefusals (+ (@GetRefusals) 1))
      (@SayLine "{NO_SHOOT_LINE}" "{YOU}" 3.0)
      (elif (> (Utilities|String|Len (@GetNoFireLine)) 0)
        (@SetRefusals (+ (@GetRefusals) 1))
        (@SayLine (@GetNoFireLine) "{YOU}" 3.0)
        (elif (<= (@GunAmmo) 0)
          (@SayLine (select (== (@GetWeapon) 1) "{CLICK_LINE}" "{EMPTY_LINE}") "{ALARM}" 3.0)
          (Audio|PlaySound2D :Sound "{snd('S_Click')}" :VolumeMultiplier 0.7)
          (else
            (@UseRound)
            (@SetShots (+ (@GetShots) 1))
            (Audio|PlaySound2D :Sound "{snd('S_Gunshot')}" :VolumeMultiplier 1.0)
            (if (== (@GetWeapon) 3)
              (@Scare 0.12)
              (else (@Flinch)))
            (bind kr (Pawn|GetControlRotation (Game|GetPlayerController 0)))
            (Pawn|SetControlRotation (Game|GetPlayerController 0) (Math|Rotator|MakeRotator 0.0 (+ (.pitch kr) (select (== (@GetWeapon) 3) {RIFLE_KICK} {PISTOL_KICK})) (+ (.yaw kr) (Math|Random|RandomFloatinRange -1.0 1.0))))
            (bind fcam (Game|GetPlayerCameraManager 0))
            (bind fs (Camera|GetCameraLocation fcam))
            (bind ff (Math|Vector|GetForwardVector (Camera|GetCameraRotation fcam)))
            (bind fe (Math|Vector|MakeVector (+ (.x fs) (* (.x ff) {PISTOL_RANGE})) (+ (.y fs) (* (.y ff) {PISTOL_RANGE})) (+ (.z fs) (* (.z ff) {PISTOL_RANGE}))))
            (bind (fhit fok) (Collision|LineTraceByChannel :Start fs :End fe :TraceChannel "TraceTypeQuery1" :bIgnoreSelf true))
            (if fok
              (bind (c1 c2 c3 c4 c5 c6 c7 c8 c9 fact) (Collision|BreakHitResult fhit))
              (bind m682 (Utilities|Casting|CastToBP_SCP682 fact)
                (:then
                  (@SetHits682 (+ (@GetHits682) 1))
                  (@BP_SCP682.Hurt :self m682)
                  (if (== (@GetHits682) 1)
                    (@SayLine "{HIT_682_LINE}" "{W}" 3.0)))
                (:CastFailed
                  (bind shot (Utilities|Casting|CastToBP_Interactable fact)
                    (:then (@BP_Interactable.OnShot :self shot :Player self))
                    (:CastFailed)))))))))))""")
    L.write_graph(p, "EventGraph", """(event EventTick (DeltaSeconds)
  (@UpdateFocus)
  (@CrouchCameraTick DeltaSeconds)
  (@RunTick DeltaSeconds)
  (@LevelCamera)
  (@AimTick DeltaSeconds)
  (@FearTick DeltaSeconds))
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
    for k in (1, 2, 3):
        L.wire_input(p, f"IA_Choice{k}", "Started", f"Choose{k}", (0, 1200 + 300 * k))
    L.wire_input(p, "IA_Notebook", "Started", "ToggleNotebook", (0, 2400))
    L.wire_input(p, "IA_Aim", "Started", "AimStart", (0, 2700))
    L.wire_input(p, "IA_Aim", "Completed", "AimStop", (0, 2700))
    L.wire_input(p, "IA_Fire", "Started", "Fire", (0, 3000))
    L.wire_input(p, "IA_Flashlight", "Started", "ToggleFlashlight", (0, 3300))
    L.wire_input(p, "IA_Reload", "Started", "Reload", (0, 3600))
    L.wire_input(p, "IA_Weapon", "Started", "SwitchWeapon", (0, 3900))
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
    # Mission 1: the director's RoomInteract. Elsewhere (no BP_StoryDirector): the topic goes into the player's
    # PendingTopic for that level's own director.
    L.write_graph(tpb, "Interact", f"""(fn Interact (Player)
  (bind dt {DIRECTOR}
    (:then (@BP_StoryDirector.RoomInteract :self dt :Topic (@GetTopic)))
    (:CastFailed
      (bind tpl (Utilities|Casting|CastToBP_BreakoutPlayer Player)
        (:then (@BP_BreakoutPlayer.SetPendingTopic :self tpl :PendingTopic (@GetTopic)))
        (:CastFailed)))))""")
    L.compile_bp(tpb)

    # ---------------- Pickup
    pk = bp["BP_Pickup"]
    L.write_graph(pk, "Interact", f"""(fn Interact (Player)
  (if (< (@GetItemId) 0)
    (@SayLine (@GetExamineText) "{W}" 4.0)
    (else
      (bind pp (Utilities|Casting|CastToBP_BreakoutPlayer Player)
        (:then
          (if (@BP_BreakoutPlayer.AddItem :self pp :Id (@GetItemId))
            (@SayLine (@GetExamineText) "{YOU}" 4.5)
            (Actor|DestroyActor)
            (else (@SayLine "{NOTEBOOK_FULL_LINE}" "{YOU}" 3.5))))
        (:CastFailed)))))""")
    L.compile_bp(pk)

    # ---------------- Helicopter: the rotors keep turning (the tail rotor 5x as fast, around its own axis)
    hc = bp["BP_Helicopter"]
    L.write_graph(hc, "EventGraph", """(event EventTick (DeltaSeconds)
  (Transformation|AddLocalRotation (@GetRotor) (Math|Rotator|MakeRotator 0.0 0.0 (* (@GetRotorSpeed) DeltaSeconds)))
  (Transformation|AddLocalRotation (@GetTailRotor) (Math|Rotator|MakeRotator 0.0 (* (@GetRotorSpeed) (* DeltaSeconds 5.0)) 0.0)))""")
    L.compile_bp(hc)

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
    cs = bp["BP_CoverSpot"]
    L.write_graph(cs, "EventGraph", f"""(event Collision|EventActorBeginOverlap (OtherActor)
  (bind pc1 (Utilities|Casting|CastToBP_BreakoutPlayer OtherActor)
    (:then
      (@BP_BreakoutPlayer.SetbInHidingSpot :self pc1 :bInHidingSpot true)
      (@BP_BreakoutPlayer.SayLine :self pc1 :Text "You crouch down out of sight..." :Color "{WHISPER}" :Duration 3.0))
    (:CastFailed)))
(event Collision|EventActorEndOverlap (OtherActor)
  (bind pc2 (Utilities|Casting|CastToBP_BreakoutPlayer OtherActor)
    (:then (@BP_BreakoutPlayer.SetbInHidingSpot :self pc2 :bInHidingSpot false))
    (:CastFailed)))""")
    L.compile_bp(cs)

    # ---------------- Story actor
    s = bp["BP_StoryActor"]
    L.write_graph(s, "Appear", "(fn Appear () (Rendering|SetActorHiddenInGame self false) (Collision|SetActorEnableCollision self true))")
    L.write_graph(s, "Vanish", """(fn Vanish ()
  (Rendering|SetActorHiddenInGame self true)
  (Collision|SetActorEnableCollision self false)
  (if (@GetbRagdoll)
    (Physics|SetSimulatePhysics :self (@GetBody) :bSimulate false))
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
    # Walking right beside the leader (the girl beside Grifinik): she keeps to a spot Side cm to his right
    # (minus = left), a little faster than him while she catches up, and faces where he faces.
    L.write_graph(s, "StartFollow", """(fn StartFollow (Leader Side Speed)
  (@SetLeaderActor Leader)
  (@SetFollowSide Side)
  (@SetMoveSpeed Speed)
  (@SetLastLeaderLoc (Transformation|GetActorLocation Leader))
  (@SetbWander false)
  (@SetbPaused false)
  (@SetbFollowLeader true)
  (@SetbMoving true)
  (@Appear))""")
    L.write_graph(s, "StopFollow", "(fn StopFollow () (@SetbFollowLeader false) (@SetbMoving false) (@SetbStepping false))")
    # Behind someone (Mission 2's squad behind the player): a spot Back cm behind him and Side cm to the right of
    # the way he WALKS (FollowYaw turns slowly toward where he goes, not where he looks, so looking around does
    # not send the squad running around him). Far behind (more than 7 m) they jog to catch up.
    L.write_graph(s, "StartFollowBehind", """(fn StartFollowBehind (Leader Side Back Speed)
  (@SetFollowBack Back)
  (@SetFollowYaw (.yaw (Transformation|GetActorRotation Leader)))
  (@StartFollow Leader Side Speed))""")
    L.write_graph(s, "SideTick", """(fn SideTick (DeltaSeconds)
  (if (@GetbFollowLeader)
    (bind fl (@GetLeaderActor))
    (bind ll (Transformation|GetActorLocation fl))
    (bind back (@GetFollowBack))
    (bind moved (Math|Vector|Distance(Vector) ll (@GetLastLeaderLoc)))
    (if (and (> back 0.0) (> moved (* DeltaSeconds 40.0)))
      (bind myaw (.yaw (Math|Rotator|FindLookatRotation (@GetLastLeaderLoc) ll)))
      (@SetFollowYaw (.yaw (Math|Interpolation|RInterpTo (Math|Rotator|MakeRotator 0.0 0.0 (@GetFollowYaw)) (Math|Rotator|MakeRotator 0.0 0.0 myaw) DeltaSeconds 2.5))))
    (bind lrot (select (> back 0.0) (Math|Rotator|MakeRotator 0.0 0.0 (@GetFollowYaw)) (Transformation|GetActorRotation fl)))
    (bind fv (Math|Vector|GetForwardVector lrot))
    (bind rv (Math|Vector|GetRightVector lrot))
    (bind here (Transformation|GetActorLocation))
    (bind tgt (Math|Vector|MakeVector (- (+ (.x ll) (* (.x rv) (@GetFollowSide))) (* (.x fv) back)) (- (+ (.y ll) (* (.y rv) (@GetFollowSide))) (* (.y fv) back)) (.z here)))
    (bind gap (Math|Vector|Distance(Vector) here tgt))
    (bind spd (select (and (> back 0.0) (> gap 700.0)) (* (@GetMoveSpeed) 3.2) (select (> gap 90.0) (* (@GetMoveSpeed) 1.8) (* (@GetMoveSpeed) 1.15))))
    (bind nxt (Math|Interpolation|VInterptoConstant here tgt DeltaSeconds spd))
    (bind fy (select (> gap 45.0) (.yaw (Math|Rotator|FindLookatRotation here tgt)) (.yaw lrot)))
    (bind cur (Transformation|GetActorRotation))
    (Transformation|SetActorLocationAndRotation :NewLocation nxt :NewRotation (Math|Interpolation|RInterpTo cur (Math|Rotator|MakeRotator 0.0 0.0 fy) DeltaSeconds 8.0))
    (@SetbStepping (or (> gap 15.0) (> moved 0.3)))
    (@SetCurSpeed (select (> gap 15.0) spd (@GetMoveSpeed)))
    (@SetLastLeaderLoc ll)))""")
    # Fall: a mannequin plays a death animation (and drops its rifle); a plain cylinder tips over.
    L.write_graph(s, "Fall", """(fn Fall ()
  (bind r0 (Transformation|GetActorRotation))
  (bind l0 (Transformation|GetActorLocation))
  (if (@GetbUseBody)
    (@SetbDead true)
    (@SetCurAnim 9)
    (Rendering|SetVisibility (@GetGun) false true)
    (@PlayDeath false)
    (else
      (Transformation|SetActorLocationAndRotation :NewLocation (Math|Vector|MakeVector (.x l0) (.y l0) (- (.z l0) 50.0)) :NewRotation (Math|Rotator|MakeRotator 85.0 0.0 (.yaw r0))))))""")
    L.write_graph(s, "StandUp", """(fn StandUp ()
  (bind r1 (Transformation|GetActorRotation))
  (bind l1 (Transformation|GetActorLocation))
  (if (@GetbUseBody)
    (@SetbDead false)
    (@SetCurAnim 0)
    (Rendering|SetVisibility (@GetGun) (== (@GetAnimSet) 1) true)
    (else
      (Transformation|SetActorLocationAndRotation :NewLocation (Math|Vector|MakeVector (.x l1) (.y l1) (+ (.z l1) 50.0)) :NewRotation (Math|Rotator|MakeRotator 0.0 0.0 (.yaw r1))))))""")
    # Death animation (DeathAnim picks one of four). Instant: jump to the end (bodies already lying there).
    L.write_graph(s, "PlayDeath", f"""(fn PlayDeath (Instant)
  (bind da (@GetDeathAnim))
  (if (== da 1)
    (Components|Animation|PlayAnimation :self (@GetBody) :NewAnimToPlay "{A_DEATH[1]}" :bLooping false)
    (elif (== da 2)
      (Components|Animation|PlayAnimation :self (@GetBody) :NewAnimToPlay "{A_DEATH[2]}" :bLooping false)
      (elif (== da 3)
        (Components|Animation|PlayAnimation :self (@GetBody) :NewAnimToPlay "{A_DEATH[3]}" :bLooping false)
        (else (Components|Animation|PlayAnimation :self (@GetBody) :NewAnimToPlay "{A_DEATH[0]}" :bLooping false)))))
  (if Instant
    (Components|Animation|SetPosition :self (@GetBody) :InPos 10.0 :bFireNotifies false))
  (@SetRagdollAt (+ {NOW} (select Instant 0.3 1.0))))""")
    # The body goes limp and drops to the floor (physics, the mannequin's physics asset). Ragdolls ignore
    # the player, so you can walk over the dead without pushing them around.
    L.write_graph(s, "Ragdoll", """(fn Ragdoll ()
  (@SetbRagdoll true)
  (Collision|SetCollisionProfileName :self (@GetBody) :InCollisionProfileName "Ragdoll")
  (Physics|SetSimulatePhysics :self (@GetBody) :bSimulate true))""")
    L.write_graph(s, "PlaceBlood", """(fn PlaceBlood ()
  (@SetbBloodPlaced true)
  (if (@GetbHasBlood)
    (bind p0 (Transformation|GetSocketLocation :self (@GetBody) :InSocketName "pelvis"))
    (bind p1 (Transformation|GetSocketLocation :self (@GetBody) :InSocketName "spine_05"))
    (bind bl (@GetBlood))
    (Transformation|SetActorLocation :self bl :NewLocation (Math|Vector|MakeVector (/ (+ (.x p0) (.x p1)) 2.0) (/ (+ (.y p0) (.y p1)) 2.0) (.z (Transformation|GetActorLocation bl))) :bTeleport true)
    (if (@GetbBloodAppears)
      (Rendering|SetActorHiddenInGame bl false))))""")
    # Idle / walk / jog (unarmed or with the rifle), switched only when it changes; the walk is slowed down
    # or sped up to match the speed (and the size of the body). Faster than 250 cm/s (for a normal-sized body) jogs.
    # A calm guard (bCalm) holds the rifle low, and raises it as soon as bCalm changes.
    def play(a_unarmed, a_rifle, a_low=None):
        go = '(Components|Animation|PlayAnimation :self (@GetBody) :NewAnimToPlay "%s" :bLooping true)'
        armed = f"(if (@GetbCalm) {go % a_low} (else {go % a_rifle}))" if a_low else go % a_rifle
        return (f'(if rifle {armed} '
                f'(else (Components|Animation|PlayAnimation :self (@GetBody) :NewAnimToPlay "{a_unarmed}" :bLooping true)))')
    L.write_graph(s, "AnimTick", f"""(fn AnimTick ()
  (if (and (@GetbUseBody) (not (@GetbDead)))
    (bind mv (select (@GetbFollowLeader) (and (@GetbStepping) (not (@GetbPaused))) (and (@GetbMoving) (not (@GetbPaused)))))
    (bind spdv (select (@GetbFollowLeader) (@GetCurSpeed) (@GetMoveSpeed)))
    (bind want (select mv (select (> spdv (* 250.0 (@GetBodyScale))) 3 2) 1))
    (if (or (not (== want (@GetCurAnim))) (!= (@GetbCalm) (@GetbCalmNow)))
      (@SetbCalmNow (@GetbCalm))
      (@SetCurAnim want)
      (bind rifle (== (@GetAnimSet) 1))
      (if (== want 1)
        {play(A_IDLE, A_RIFLE_IDLE, A_RIFLE_LOW)}
        (elif (== want 2)
          {play(A_WALK, A_RIFLE_WALK, A_RIFLE_LOW_WALK)}
          (else {play(A_JOG, A_RIFLE_JOG)}))))
    (bind stride (* (select (== want 3) 380.0 160.0) (@GetBodyScale)))
    (Components|Animation|SetPlayRate :self (@GetBody) :Rate (select (== want 1) 1.0 (/ spdv stride)))
    (elif (and (@GetbDead) (and (not (@GetbRagdoll)) (> {NOW} (@GetRagdollAt))))
      (@Ragdoll)
      (elif (and (@GetbRagdoll) (and (not (@GetbBloodPlaced)) (> {NOW} (+ (@GetRagdollAt) 2.0))))
        (@PlaceBlood)))))""")
    L.write_graph(s, "FaceActor", """(fn FaceActor (Target)
  (bind lr (Math|Rotator|FindLookatRotation (Transformation|GetActorLocation) (Transformation|GetActorLocation Target)))
  (Transformation|SetActorRotation :NewRotation (Math|Rotator|MakeRotator 0.0 0.0 (+ (.yaw lr) (@GetFaceJitter)))))""")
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
  (@SetFaceJitter 0.0)
  (@SetNextWander (+ {NOW} (Math|Random|RandomFloatinRange 0.3 2.0)))
  (@SetbWander true))""")
    L.write_graph(s, "StopWander", "(fn StopWander () (@SetbWander false) (@SetbMoving false) (@SetFaceJitter 0.0))")
    # Leading: Grifinik and the girl never visibly wait for the player; they only stop when the story holds
    # them, or out of his sight when he has stopped following (bHeldBack, see the director's HoldTick).
    # Wander: every few seconds either a small step to a random spot near WanderCenter, or a turn of the
    # head (a few degrees away from FaceTarget).
    L.write_graph(s, "MoveTick", f"""(fn MoveTick (DeltaSeconds)
  (bind now {NOW})
  (if (@GetbLeading)
    (@SetbPaused (or (< now (@GetHoldUntil)) (@GetbHeldBack))))
  (if (and (and (@GetbMoving) (not (@GetbPaused))) (not (@GetbFollowLeader)))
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
      (@SetNextWander (+ now (Math|Random|RandomFloatinRange 2.0 5.0)))
      (if (< (Math|Random|RandomFloatinRange 0.0 1.0) 0.5)
        (@SetFaceJitter (Math|Random|RandomFloatinRange (- 0.0 25.0) 25.0))
        (else
          (bind wc (@GetWanderCenter))
          (bind wr (@GetWanderRadius))
          (Utilities|Array|Clear (@GetWaypoints))
          (Utilities|Array|Add (@GetWaypoints) (Math|Vector|MakeVector (+ (.x wc) (Math|Random|RandomFloatinRange (- 0.0 wr) wr)) (+ (.y wc) (Math|Random|RandomFloatinRange (- 0.0 wr) wr)) (.z wc)))
          (@SetWpIndex 0)
          (@SetMoveSpeed (@GetWanderSpeed))
          (@SetbHideAtEnd false)
          (@SetbMoving true)))
      (else
        (if (@GetbHasFaceTarget)
          (@FaceActor (@GetFaceTarget)))))))""")
    L.write_graph(s, "SetAura", """(fn SetAura (On)
  (@SetbAuraOn On)
  (if On
    (if (@GetbDead)
      (bind ch (Transformation|GetSocketLocation :self (@GetBody) :InSocketName "spine_03"))
      (Transformation|SetWorldLocation :self (@GetAura) :NewLocation ch)
      (Transformation|SetWorldLocation :self (@GetAuraLight) :NewLocation (Math|Vector|MakeVector (.x ch) (.y ch) (+ (.z ch) 40.0))))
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
  (if (@GetbRagdoll)
    (Physics|SetEnableGravity :self (@GetBody) :bGravityEnabled false)
    (Collision|SetCollisionResponsetoAllChannels :self (@GetBody) :NewResponse "ECR_Ignore")
    (bind pv (Transformation|GetSocketLocation :self (@GetBody) :InSocketName "pelvis"))
    (@SetSinkBodyOff (Math|Vector|MakeVector (- (.x pv) (.x l2)) (- (.y pv) (.y l2)) (- (.z pv) (.z l2)))))
  (@SetbSinking true))""")
    L.write_graph(s, "SinkInto", """(fn SinkInto (Target Duration)
  (@SetSinkActor Target)
  (@SetbSinkFollow true)
  (@Sink (Transformation|GetActorLocation Target) Duration))""")
    L.write_graph(s, "Collect", """(fn Collect (By)
  (@SetCollectBy By)
  (@SetCollectT 0.0)
  (@SetCollectStage 1)
  (@SetAura true)
  (@SetGlow 0.1))""")
    L.write_graph(s, "Absorb", """(fn Absorb (By)
  (@SetCollectBy By)
  (@SetCollectT 0.0)
  (@SetCollectStage 2)
  (@SetAura true)
  (@SetGlow 1.0)
  (@SetDriftFrom (Transformation|GetSocketLocation :self (@GetBody) :InSocketName "spine_03"))
  (bind dd1 (* (Math|Vector|Distance(Vector) (@GetDriftFrom) (Transformation|GetActorLocation By)) 0.00111111))
  (@SetDriftDur (select (> dd1 4.0) 4.0 (select (< dd1 1.6) 1.6 dd1)))
  (if (@GetbRagdoll)
    (Physics|SetSimulatePhysics :self (@GetBody) :bSimulate false))
  (Rendering|SetVisibility (@GetBody) false true)
  (Rendering|SetVisibility (@GetGun) false true)
  (Rendering|SetVisibility (@GetHead) false))""")
    L.write_graph(s, "Pulse", """(fn Pulse ()
  (@SetPulses (+ (@GetPulses) 1))
  (@SetPulseT 2.0)
  (@SetAura true)
  (@SetGlow 0.8))""")
    # Collected by Grifinik: the body glows up (stage 1), then it is gone and its glow drifts through the air
    # to him (stage 2, Absorb); when it reaches him the body's actor vanishes (stage 3) and the director makes
    # his own sparks flare up (Pulse, see BP_StoryDirector.PulseTick). The blood stays.
    L.write_graph(s, "EffectsTick", f"""(fn EffectsTick (DeltaSeconds)
  (if (> (@GetCollectStage) 0)
    (bind ct (@SetCollectT (+ (@GetCollectT) DeltaSeconds)))
    (if (== (@GetCollectStage) 1)
      (@SetGlow (select (> ct 1.0) 1.0 ct))
      (if (> ct 1.2)
        (@Absorb (@GetCollectBy)))
      (elif (== (@GetCollectStage) 2)
        (bind k (select (> ct (@GetDriftDur)) 1.0 (/ ct (@GetDriftDur))))
        (bind df (@GetDriftFrom))
        (bind gt (Transformation|GetActorLocation (@GetCollectBy)))
        (bind dp (Math|Vector|MakeVector (Math|Float|Lerp (.x df) (.x gt) k) (Math|Float|Lerp (.y df) (.y gt) k) (Math|Float|Lerp (.z df) (+ (.z gt) 30.0) k)))
        (Transformation|SetWorldLocation :self (@GetAura) :NewLocation dp)
        (Transformation|SetWorldLocation :self (@GetAuraLight) :NewLocation dp)
        (@SetGlow (- 1.0 (* 0.6 k)))
        (if (> ct (+ (@GetDriftDur) 0.1))
          (@SetCollectStage 3)
          (@Vanish)))))
  (if (> (@GetPulseT) 0.0)
    (bind pt (@SetPulseT (- (@GetPulseT) DeltaSeconds)))
    (@SetGlow (select (> pt 0.0) (* 0.4 pt) 0.0)))
  (if (@GetbSinking)
    (if (@GetbSinkFollow)
      (bind ta (Transformation|GetActorLocation (@GetSinkActor)))
      (@SetSinkTo (Math|Vector|MakeVector (.x ta) (.y ta) (.z (@GetSinkTo)))))
    (@SetSinkT (+ (@GetSinkT) (/ DeltaSeconds (@GetSinkDuration))))
    (bind a (select (> (@GetSinkT) 1.0) 1.0 (@GetSinkT)))
    (bind s0 (@GetSinkFrom))
    (bind s1 (@GetSinkTo))
    (Transformation|SetActorLocation :NewLocation (Math|Vector|MakeVector (Math|Float|Lerp (.x s0) (.x s1) a) (Math|Float|Lerp (.y s0) (.y s1) a) (Math|Float|Lerp (.z s0) (.z s1) a)) :bTeleport true)
    (bind sc (@GetSinkScale))
    (bind kk (- 1.0 (* a 0.85)))
    (Transformation|SetActorScale3D :NewScale3D (Math|Vector|MakeVector (* (.x sc) kk) (* (.y sc) kk) (* (.z sc) kk)))
    (Transformation|SetWorldScale3D (@GetHead) (Math|Vector|MakeVector (* 0.42 kk) (* 0.42 kk) (* 0.42 kk)))
    (bind bk (* (@GetBodyScale) kk))
    (if (@GetbRagdoll)
      (bind al (Transformation|GetActorLocation))
      (bind so (@GetSinkBodyOff))
      (bind pc (Transformation|GetSocketLocation :self (@GetBody) :InSocketName "pelvis"))
      (bind inv (/ 1.0 (select (> DeltaSeconds 0.001) DeltaSeconds 0.001)))
      (Physics|SetAllPhysicsLinearVelocity :self (@GetBody) :NewVel (Math|Vector|MakeVector (* (- (+ (.x al) (.x so)) (.x pc)) inv) (* (- (+ (.y al) (.y so)) (.y pc)) inv) (* (- (+ (.z al) (.z so)) (.z pc)) inv)) :bAddToCurrent false)
      (else (Transformation|SetWorldScale3D (@GetBody) (Math|Vector|MakeVector bk bk bk))))
    (if (>= a 1.0)
      (@SetbSinking false)
      (@Vanish))))""")
    L.write_graph(s, "CustomTick", "(fn CustomTick (DeltaSeconds) (return false))")
    L.write_graph(s, "ExtraSetup", "(fn ExtraSetup () (return false))")
    L.write_graph(s, "SetVisor", "(fn SetVisor (Hostile) (return false))")
    hl, hr = rifle_hold()
    L.write_graph(s, "EventGraph", f"""(event EventBeginPlay
  (@SetHomeLocation (Transformation|GetActorLocation))
  (bind bs (@GetBodyScale))
  (Transformation|SetWorldScale3D (@GetBody) (Math|Vector|MakeVector bs bs bs))
  (if (@GetbUseBody)
    (Components|SkeletalMesh|SetSkeletalMeshAsset :self (@GetBody) :NewMesh (@GetBodyMesh))
    (Rendering|Material|SetMaterial :self (@GetBody) :ElementIndex 0 :Material (@GetBodyMatA))
    (Rendering|Material|SetMaterial :self (@GetBody) :ElementIndex 1 :Material (@GetBodyMatB))
    (Rendering|SetVisibility (@GetHead) false)
    (Rendering|SetVisibility (@GetBody) true)
    (Transformation|AttachComponentToComponent :self (@GetGun) :Parent (@GetBody) :SocketName "hand_r")
    (Transformation|SetRelativeLocation (@GetGun) (Math|Vector|MakeVector {hl.x:.3f} {hl.y:.3f} {hl.z:.3f}))
    (Transformation|SetRelativeRotation (@GetGun) (Math|Rotator|MakeRotator {hr.roll:.3f} {hr.pitch:.3f} {hr.yaw:.3f}))
    (Rendering|SetVisibility (@GetGun) (== (@GetAnimSet) 1) true)
    (if (@GetbStartDead)
      (@SetbDead true)
      (@SetCurAnim 9)
      (@PlayDeath true)))
  (@ExtraSetup))
(event EventTick (DeltaSeconds)
  (@CustomTick DeltaSeconds)
  (@SideTick DeltaSeconds)
  (@MoveTick DeltaSeconds)
  (@EffectsTick DeltaSeconds)
  (@AnimTick))""")
    L.compile_bp(s)

    # ---------------- 682
    m = bp["BP_SCP682"]
    L.write_graph(m, "StartChase", """(fn StartChase (Duration Exit)
  (@SetbMoving false)
  (@SetbExiting (and Exit (> (Utilities|Array|Length (@GetRouteB)) 0)))
  (@SetbChasing true)
  (@SetbCameThrough false)
  (@SetBeastUntil 0.0)
  (@SetChaseIndex 0)
  (@SetChaseEnd (+ (Utilities|Time|GetGameTimeinSeconds) Duration))
  (@Appear))""")
    L.write_graph(m, "NearMiss", f"""(fn NearMiss ()
  (@SetbChasing false)
  (bind dir4 {DIRECTOR}
    (:then (@BP_StoryDirector.OnNearMiss :self dir4))
    (:CastFailed)))""")
    L.write_graph(m, "CatchPlayer", f"""(fn CatchPlayer ()
  (@SetbChasing false)
  (@PlayOnce {BEAST_ONCE["Lunge"][0]})
  (bind dir5 {DIRECTOR}
    (:then (@BP_StoryDirector.OnPlayerCaught :self dir5))
    (:CastFailed)))""")
    L.write_graph(m, "ReturnHome", """(fn ReturnHome ()
  (@SetbChasing false)
  (@SetbMoving false)
  (Transformation|SetActorLocation :NewLocation (@GetHomeLocation) :bTeleport true))""")
    if BEAST:
        def beast_play(a, loop):
            return (f'(Components|Animation|PlayAnimation :self (@GetBeast) '
                    f':NewAnimToPlay "{env_art.asset(f"{BEAST_DIR}/A_SCP682_{a}").get_path_name()}" :bLooping {loop})')
        L.write_graph(m, "BeastTick", f"""(fn BeastTick (DeltaSeconds)
  (bind bdt (select (> DeltaSeconds 0.001) DeltaSeconds 0.001))
  (bind raw (/ (Math|Vector|Distance(Vector) (Transformation|GetActorLocation) (@GetBeastLast)) bdt))
  (@SetBeastSpeed (Math|Interpolation|FInterpTo (@GetBeastSpeed) (select (> raw 900.0) 900.0 raw) DeltaSeconds 8.0))
  (@SetBeastLast (Transformation|GetActorLocation))
  (@SetBeastYaw (.yaw (Math|Interpolation|RInterpTo (Math|Rotator|MakeRotator 0.0 0.0 (@GetBeastYaw)) (Math|Rotator|MakeRotator 0.0 0.0 (.yaw (Transformation|GetActorRotation))) DeltaSeconds 5.0)))
  (Transformation|SetRelativeRotation (@GetBeast) (Math|Rotator|MakeRotator 0.0 0.0 (- (- (@GetBeastYaw) (.yaw (Transformation|GetActorRotation))) 90.0)))
  (if (>= {NOW} (@GetBeastUntil))
    (bind bs (@GetBeastSpeed))
    (bind want (select (< bs 25.0) 1 (select (< bs 230.0) 2 3)))
    (if (not (== want (@GetBeastAnim)))
      (@SetBeastAnim want)
      (if (== want 1)
        {beast_play("Idle", "true")}
        (elif (== want 2)
          {beast_play("Walk", "true")}
          (else {beast_play("Run", "true")}))))
    (bind pace (/ bs (select (== want 2) 120.0 430.0)))
    (Components|Animation|SetPlayRate :self (@GetBeast) :Rate (* (select (> (@GetBackLeft) 0.0) -1.0 1.0) (select (== want 1) 1.0 (select (< pace 0.5) 0.5 (select (> pace 1.9) 1.9 pace)))))))""")
        once = "\n    (el".join(f"""if (== Which {i})
      {beast_play(a, "false")}
      (@SetBeastUntil (+ {NOW} {t}))""" for a, (i, t) in BEAST_ONCE.items())
        L.write_graph(m, "PlayOnce", f"""(fn PlayOnce (Which)
  (@SetBeastYaw (.yaw (Transformation|GetActorRotation)))
  (@SetBeastAnim (+ 10 Which))
  ({once}{")" * len(BEAST_ONCE)}
  (Components|Animation|SetPlayRate :self (@GetBeast) :Rate 1.0))""")
    else:
        L.write_graph(m, "BeastTick", "(fn BeastTick (DeltaSeconds) (@SetBeastUntil 0.0))")
        L.write_graph(m, "PlayOnce", "(fn PlayOnce (Which) (@SetBeastAnim (+ 10 Which)))")
    # The chase: it never falls far behind you (it speeds up when you get away). Caught before you reach the
    # staff lobby: you come to at the checkpoint. Reach it: it nearly gets you, then stops (the director's NearMiss).
    # The chase through the cells: it follows ChasePath (straight through the SmashWalls, which burst as it
    # comes), but in the same room as you it comes straight at you. It is fast when far behind and slower
    # than your sprint when right behind you. Caught: you come to at the checkpoint. Reach the staff lobby
    # (west of NearMissX, north of NearMissY): it nearly gets you, then stops (the director's NearMiss).
    L.write_graph(m, "CustomTick", f"""(fn CustomTick (DeltaSeconds)
  (if (> (@GetBackLeft) 0.0)
    (Transformation|AddActorLocalOffset :DeltaLocation (Math|Vector|MakeVector (* (Math|Float|Min(Float) (@GetBackLeft) (* DeltaSeconds 170.0)) -1.0) 0.0 0.0) :bTeleport true)
    (@SetBackLeft (Math|Float|Max(Float) (- (@GetBackLeft) (* DeltaSeconds 170.0)) 0.0)))
  (@BeastTick DeltaSeconds)
  (if (@GetbChasing)
    (if (@GetbExiting)
      (bind out (@StepTo (Utilities|Array|Get(acopy) (@GetRouteB) 0) DeltaSeconds (@GetChaseSpeed) false))
      (if out
        (@SetbExiting false))
      (else
        (bind ploc (Transformation|GetActorLocation {PLAYER}))
        (bind myloc (Transformation|GetActorLocation))
        (bind goal (Math|Vector|MakeVector (.x ploc) (.y ploc) (.z myloc)))
        (bind gap (Math|Vector|Distance(Vector) myloc goal))
        (bind spd0 (select (> gap {CHASE_FAR}) {CHASE_FAST} (select (> gap {CHASE_NEAR}) {CHASE_MID} {CHASE_CREEP})))
        (bind spd (select (> (@GetStumbleUntil) {NOW}) (* spd0 0.25) spd0))
        (bind ci (@GetChaseIndex))
        (if (or (< gap {HOME_IN_RANGE}) (>= ci (Utilities|Array|Length (@GetChasePath))))
          (@StepTo goal DeltaSeconds spd false)
          (else
            (bind wp (Utilities|Array|Get(acopy) (@GetChasePath) ci))
            (if (@StepTo (Math|Vector|MakeVector (.x wp) (.y wp) (.z myloc)) DeltaSeconds spd false)
              (@SetChaseIndex (+ ci 1)))))
        (@SmashTick)
        (if (< (.y ploc) (- (@GetNearMissY) 100.0))
          (@SetbCameThrough true))
        (if (and (@GetbCameThrough) (and (< (.x ploc) (@GetNearMissX)) (> (.y ploc) (@GetNearMissY))))
          (@NearMiss)
          (elif (< gap {CATCH_RANGE})
            (@CatchPlayer)))))))""")
    L.write_graph(m, "SmashTick", f"""(fn SmashTick ()
  (bind sml (Transformation|GetActorLocation))
  (for wi (range (Utilities|Array|Length (@GetSmashWalls)))
    (bind sw (Utilities|Array|Get(acopy) (@GetSmashWalls) wi))
    (bind swl (Transformation|GetActorLocation sw))
    (if (and (> (.z swl) -1000.0) (< (Math|Vector|Distance(Vector) (Math|Vector|MakeVector (.x sml) (.y sml) (.z swl)) swl) {SMASH_RANGE}))
      (Rendering|SetActorHiddenInGame sw true)
      (Collision|SetActorEnableCollision sw false)
      (Transformation|SetActorLocation :self sw :NewLocation (Math|Vector|MakeVector (.x swl) (.y swl) -5000.0) :bTeleport true)
      (for dj (range 3)
        (bind dk (+ (* wi 3) dj))
        (if (< dk (Utilities|Array|Length (@GetSmashDebris)))
          (Rendering|SetActorHiddenInGame (Utilities|Array|Get(acopy) (@GetSmashDebris) dk) false)))
      (@SetSmashed (+ (@GetSmashed) 1))
      (Audio|PlaySoundatLocation :Sound "{snd('S_Thud')}" :Location swl :VolumeMultiplier 1.0)
      (Audio|PlaySoundatLocation :Sound "{snd('S_Glass')}" :Location swl :VolumeMultiplier 0.4)
      (Camera|PlayWorldCameraShake :Shake "{SHAKE_C}" :Epicenter swl :InnerRadius 400.0 :OuterRadius 3000.0))))""")
    L.write_graph(m, "Hurt", f"""(fn Hurt ()
  (@SetHits (+ (@GetHits) 1))
  (@PlayOnce {BEAST_ONCE["Hurt"][0]})
  (@SetStumbleUntil (+ {NOW} {HIT_682_SLOW}))
  (Audio|PlaySoundatLocation :Sound "{snd('S_Roar')}" :Location (Transformation|GetActorLocation) :VolumeMultiplier 0.45))""")
    L.compile_bp(m)

    gb = bp["BP_Grifinik"]
    parts = armor_parts()
    attach = "\n  ".join(f'(Transformation|AttachComponentToComponent :self (@Get{n}) :Parent (@GetBody) :SocketName "{b}")'
                         for n, _s, _m, b, _r in parts)
    show = "\n  ".join(f"(Rendering|SetVisibility (@Get{n}) true)" for n, _s, _m, _b, _r in parts)
    L.write_graph(gb, "ExtraSetup", f"""(fn ExtraSetup ()
  (if (not (@GetbRealBody))
  {attach}
  {show})
  (@SetVisor false)
  (return true))""")
    greens = [n for n, _s, m_, _b, _r in parts if m_ == mat("M_Glow")]

    def paint(rgb):   # his real body: the visor and the chest line are one material, with the parameter MoodColor
        mood = f"""(Rendering|Material|SetVectorParameterValueonMaterials :self (@GetBody) :ParameterName "MoodColor" :ParameterValue (Math|Vector|MakeVector {rgb}))
      """
        return mood + "\n      ".join(f'(Rendering|Material|SetVectorParameterValueonMaterials :self (@Get{n}) :ParameterName "Color" '
                                 f':ParameterValue (Math|Vector|MakeVector {rgb}))' for n in greens)
    L.write_graph(gb, "SetVisor", f"""(fn SetVisor (Hostile)
  (@SetbHostile Hostile)
  (if Hostile
      {paint("1.0 0.03 0.02")}
    (else
      {paint("0.05 1.0 0.25")}))
  (return true))""")
    L.compile_bp(gb)

    for group, bp_name in GEAR_BPS.items():
        gp = gear_parts(group)
        attach = "\n  ".join(f'(Transformation|AttachComponentToComponent :self (@Get{n}) :Parent (@GetBody) :SocketName "{b}")'
                             for n, _s, _m, b, _r in gp)
        show = "\n  ".join(f"(Rendering|SetVisibility (@Get{n}) true)" for n, _s, _m, _b, _r in gp)
        L.write_graph(bp[bp_name], "ExtraSetup", f"""(fn ExtraSetup ()
  (if (not (@GetbRealBody))
  {attach}
  {show})
  (return true))""")
        L.compile_bp(bp[bp_name])

    build_director(bp["BP_StoryDirector"])

    for b in bp.values():
        L.compile_bp(b)
    L.save_dir(L.ROOT)
    log("graphs phase done")


TALK_DONE = f"(@SetbTalkDone true)\n  (@SetTalkDoneAt {NOW})\n  (@SaveTalkHeard)\n  (@RoomTalkDone)"


def girl_answer_branches():
    """if/elif chain over LastQuestion: what is said, then AfterAnswer (every branch ends with it; no code
    after latent branches)."""
    last = len(GIRL_QUESTIONS) - 1
    code = f"(else\n  {lines_then(GIRL_QUESTIONS[last][1], '(@AfterAnswer)')})"
    for idx in range(last - 1, 0, -1):
        code = f"(elif (== (@GetLastQuestion) {idx})\n  {lines_then(GIRL_QUESTIONS[idx][1], '(@AfterAnswer)')}\n  {code})"
    return f"(if (== (@GetLastQuestion) 0)\n  {lines_then(GIRL_QUESTIONS[0][1], '(@AfterAnswer)')}\n  {code})"


def after_answer():
    """After her answer: what happens between the rounds, then the next questions - or, after the last round,
    the end of the conversation."""
    return f"""(if (< (@GetChoiceRound) {CHOICE_ROUNDS})
    (if (== (@GetChoiceRound) 1)
      (@Scare 0.3)
      {sfx("S_Gunfire_Muffled", 0.8)}
      {lines_then(GIRL_BETWEEN[1], "(@ShowChoices)")}
      (elif (== (@GetChoiceRound) 2)
        {lines_then(GIRL_BETWEEN[2], "(@ShowChoices)")}
        (else (@ShowChoices))))
    (else
      {lines_then(GIRL_CLOSING, TALK_DONE)}))"""


def write_save_graphs(d):
    """Heard her whole conversation once: remembered in the save file, so a later playthrough can skip it."""
    L.write_graph(d, "SaveTalkHeard", f"""(fn SaveTalkHeard ()
  (bind so (SaveGame|CreateSaveGameObject "{SAVE_C}"))
  (bind psv (Utilities|Casting|CastToBP_BreakoutSave so)
    (:then
      (@BP_BreakoutSave.SetbTalkHeard :self psv :bTalkHeard true)
      (SaveGame|SaveGameToSlot psv "{SAVE_SLOT}" 0))
    (:CastFailed)))""")
    L.write_graph(d, "LoadTalkHeard", f"""(fn LoadTalkHeard ()
  (@SetbTalkHeardBefore false)
  (if (SaveGame|DoesSaveGameExist "{SAVE_SLOT}" 0)
    (bind lsv (Utilities|Casting|CastToBP_BreakoutSave (SaveGame|LoadGameFromSlot "{SAVE_SLOT}" 0))
      (:then (@SetbTalkHeardBefore (@BP_BreakoutSave.GetbTalkHeard :self lsv)))
      (:CastFailed))))""")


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
  (@SetFades (+ (@GetFades) 1))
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
    L.write_graph(d, "PlayerCower", f"""(fn PlayerCower (On)
  (bind pco (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then (@BP_BreakoutPlayer.Cower :self pco :On On))
    (:CastFailed)))""")
    # The player is a scared scientist: Scare raises his fear, Flinch jolts the camera, Startle = explosion
    # shake + flinch for really loud moments.
    L.write_graph(d, "Scare", f"""(fn Scare (Amount)
  (bind psc (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then (@BP_BreakoutPlayer.Scare :self psc :Amount Amount))
    (:CastFailed)))""")
    L.write_graph(d, "Flinch", f"""(fn Flinch ()
  (bind pfl (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then (@BP_BreakoutPlayer.Flinch :self pfl))
    (:CastFailed)))""")
    L.write_graph(d, "Startle", "(fn Startle () (@Shake) (@Flinch))")
    # 682 scene: you press yourself against the wall at SpySpot, looking at the chamber
    L.write_graph(d, "SpyRun", f"""(fn SpyRun ()
  (bind fp (Transformation|GetActorLocation {PLAYER}))
  (bind fs (Transformation|GetActorLocation (@GetSpySpot)))
  (Utilities|Array|Clear (@GetRunTmp))
  (@SetSpyFadeAlpha 0.0)
  (bind onrow (and (and (< (.y fp) {ROW20_Y + 220.0}) (> (.y fp) {ROW20_Y - 220.0})) (> (.x fp) {ROW20_X0})))
  (bind oncol (and (and (< (.x fp) {COL15_X + 220.0}) (> (.x fp) {COL15_X - 220.0})) (and (> (.y fp) {ROW20_Y + 150.0}) (< (.y fp) {COL15_Y1}))))
  (if oncol
    (Utilities|Array|Add (@GetRunTmp) (Math|Vector|MakeVector {COL15_X} {ROW20_Y} (.z fp))))
  (Utilities|Array|Add (@GetRunTmp) fs)
  (bind rfirst (Utilities|Array|Get(acopy) (@GetRunTmp) 0))
  (bind rlen (+ (Math|Vector|Distance(Vector) fp rfirst) (Math|Vector|Distance(Vector) rfirst fs)))
  (bind canrun (or onrow oncol))
  (if canrun
    (bind psr (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
      (:then (@BP_BreakoutPlayer.StartRun :self psr :Path (@GetRunTmp) :Look (Math|Vector|MakeVector (+ (.x fs) 1000.0) (.y fs) (.z fs))))
      (:CastFailed))
    (else
      (@SetSpyFadeAlpha 1.0)
      (@Fade 0.0 1.0 0.6)))
  (return (select canrun (+ 0.5 (* rlen {1.0 / RUN_SPEED})) 0.8)))""")
    L.write_graph(d, "PlaceSpy", f"""(fn PlaceSpy ()
  (Pawn|SetControlRotation (Game|GetPlayerController 0) (Transformation|GetActorRotation (@GetSpySpot)))
  (bind psp (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then
      (@BP_BreakoutPlayer.SetbRunning :self psp :bRunning false)
      (@BP_BreakoutPlayer.RespawnAt :self psp :Location (Transformation|GetActorLocation (@GetSpySpot)))
      (@BP_BreakoutPlayer.Cower :self psp :On true))
    (:CastFailed)))""")
    # The dead guards: a few seconds after you have SEEN one (SeesBody: any distance, near the middle of your view,
    # nothing in between) his body glows, is gone, and its glow drifts away to Grifinik and joins the sparks
    # around him (BP_StoryActor.Collect). The escort guard who shoved you too: he lies there until you see him.
    L.write_graph(d, "CollectTick", f"""(fn CollectTick ()
  (if (@GetbCollecting)
    (bind cam (Game|GetPlayerCameraManager 0))
    (bind eye (Camera|GetCameraLocation cam))
    (bind fwd (Math|Vector|GetForwardVector (Camera|GetCameraRotation cam)))
    (for fg (@GetFallen)
      (if (== (@BP_StoryActor.GetCollectStage :self fg) 0)
        (if (> (@BP_StoryActor.GetCollectAt :self fg) 0.0)
          (if (> {NOW} (@BP_StoryActor.GetCollectAt :self fg))
            (@BP_StoryActor.Collect :self fg :By {grif})
            (@SetCollected (+ (@GetCollected) 1)))
          (elif (@SeesBody eye fwd (Transformation|GetActorLocation fg))
            (@BP_StoryActor.SetSeenAt :self fg :SeenAt {NOW})
            (@BP_StoryActor.SetCollectAt :self fg :CollectAt (+ {NOW} (Math|Random|RandomFloatinRange {SEEN_DELAY[0]} {SEEN_DELAY[1]})))))))))""")
    L.write_graph(d, "SeesBody", f"""(fn SeesBody (Eye Fwd At)
  (@SetbSeeFlag false)
  (bind tx (- (.x At) (.x Eye)))
  (bind ty (- (.y At) (.y Eye)))
  (bind tz (- 30.0 (.z Eye)))
  (bind td2 (+ (+ (* tx tx) (* ty ty)) (* tz tz)))
  (bind tdot (+ (+ (* (.x Fwd) tx) (* (.y Fwd) ty)) (* (.z Fwd) tz)))
  (if (and (and (> tdot 0.0) (< td2 {SIGHT_RANGE * SIGHT_RANGE})) (> (* tdot tdot) (* td2 {SIGHT_COS * SIGHT_COS})))
    (@SetbSeeFlag (@ClearLine Eye (Math|Vector|MakeVector (.x At) (.y At) 30.0))))
  (return (@GetbSeeFlag)))""")
    # While you follow them, the ways into the other sections of the facility (the north ring, the east wing)
    # are invisible walls (Gates); come close to one and you think you are going the wrong way.
    L.write_graph(d, "SetGates", """(fn SetGates (On)
  (for gt (@GetGates)
    (Collision|SetActorEnableCollision gt On)))""")
    L.write_graph(d, "GateTick", f"""(fn GateTick ()
  (if (and (@GetbFollowing) (> {NOW} (@GetNextWrongWay)))
    (bind gpl (Transformation|GetActorLocation {PLAYER}))
    (for gt (@GetGates)
      (bind gtl (Transformation|GetActorLocation gt))
      (if (< (Math|Vector|Distance(Vector) gtl (Math|Vector|MakeVector (.x gpl) (.y gpl) (.z gtl))) {GATE_NEAR})
        (@SetNextWrongWay (+ {NOW} 8.0))
        (@SetWrongWays (+ (@GetWrongWays) 1))
        {say(WRONG_WAY_LINE, YOU, 3.5)}))))""")
    # Spying on them: they never visibly wait, but out of your sight they wait for you to catch up (HoldTick).
    # Notices when you are lost (LOST_SECONDS further than LOST_DISTANCE: you hear where they are, see Lost),
    # makes fear take over when you come too close or get ahead of them (you hide until they have passed, see
    # Overwhelm), closes the Wing C door behind them (the guard's Level 3 card opens it) and starts the 682
    # scene when they reach its chamber and you are near.
    L.write_graph(d, "FollowTick", f"""(fn FollowTick ()
  (if (@GetbFollowing)
    (bind now {NOW})
    (bind gl (Transformation|GetActorLocation {girl}))
    (bind pl (Transformation|GetActorLocation {PLAYER}))
    (bind dg (Math|Vector|Distance(Vector) gl pl))
    (if (and (not (@GetbWingClosed)) (and (> (.x gl) 3100.0) (> (.x (Transformation|GetActorLocation {grif})) 3100.0)))
      (@SetbWingClosed true)
      (@BP_Door.CloseDoor :self (@GetWingDoor)))
    (@HoldTick pl dg)
    (if (or (< dg {LOST_DISTANCE}) (< (.x pl) 2750.0))
      (@SetLastNear now)
      (elif (> (- now (@GetLastNear)) {LOST_SECONDS})
        (@SetLastNear now)
        (@Lost)))
    (if (@GetbHiding)
      (@CheckRelease pl)
      (if (@GetbSpyFlag)
        (@ReleaseHide))
      (elif (and (> now (@GetNextOverwhelm)) (not (@GetbSpyHinted)))
        (@CheckTooClose pl)
        (if (@GetbSpyFlag)
          (@SetNextOverwhelm (+ now 1.0))
          (@Overwhelm))))
    (bind spyd (Math|Vector|Distance(Vector) pl (Transformation|GetActorLocation (@GetSpySpot))))
    (if (and (and (not (@BP_StoryActor.GetbMoving :self {grif})) (< dg {SPY_RANGE})) (not (@GetbSpyHinted)))
      (@SetbSpyHinted true)
      (@Objective "{SPY_HINT}"))
    (if (and (and (not (@BP_StoryActor.GetbMoving :self {grif})) (< spyd {SPY_SPOT_RANGE}))
             (not (@GetbHiding)))
      (@SetbFollowing false)
      (@SetbHeldBack false)
      (@BP_StoryActor.SetbHeldBack :self {girl} :bHeldBack false)
      (@BP_StoryActor.SetbHeldBack :self {grif} :bHeldBack false)
      (@Free682))))""")
    # You stopped following: once both of them have been out of your sight (and further than HOLD_NEAR) for
    # HOLD_AFTER seconds, they stand still there until you come closer or could see them again. Never while
    # you are hiding from them.
    L.write_graph(d, "HoldTick", f"""(fn HoldTick (Loc Dist)
  (bind eye (Math|Vector|MakeVector (.x Loc) (.y Loc) (+ (.z Loc) 60.0)))
  (bind hgl (Transformation|GetActorLocation {girl}))
  (bind hgr (Transformation|GetActorLocation {grif}))
  (bind sg (@ClearLine eye (Math|Vector|MakeVector (.x hgl) (.y hgl) 120.0)))
  (bind sr (@ClearLine eye (Math|Vector|MakeVector (.x hgr) (.y hgr) 160.0)))
  (if (or (or sg sr) (or (< Dist {HOLD_NEAR}) (@GetbHiding)))
    (@SetHiddenSince {NOW}))
  (bind held (> (- {NOW} (@GetHiddenSince)) {HOLD_AFTER}))
  (if (and held (not (@GetbHeldBack)))
    (@SetHeldCount (+ (@GetHeldCount) 1)))
  (@SetbHeldBack held)
  (@BP_StoryActor.SetbHeldBack :self {girl} :bHeldBack held)
  (@BP_StoryActor.SetbHeldBack :self {grif} :bHeldBack held))""")
    # Nothing solid between From and To? (the line starts and ends 60 cm short of both, so neither the player's
    # nor their own bodies count)
    L.write_graph(d, "ClearLine", """(fn ClearLine (From To)
  (bind cd (Math|Vector|Distance(Vector) From To))
  (bind ck (/ 60.0 (select (> cd 120.0) cd 120.0)))
  (bind cvx (* (- (.x To) (.x From)) ck))
  (bind cvy (* (- (.y To) (.y From)) ck))
  (bind cvz (* (- (.z To) (.z From)) ck))
  (bind cs (Math|Vector|MakeVector (+ (.x From) cvx) (+ (.y From) cvy) (+ (.z From) cvz)))
  (bind ce (Math|Vector|MakeVector (- (.x To) cvx) (- (.y To) cvy) (- (.z To) cvz)))
  (bind (chit cok) (Collision|LineTraceByChannel :Start cs :End ce :TraceChannel "TraceTypeQuery1" :bIgnoreSelf true))
  (return (not cok)))""")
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
  (@BP_StoryActor.Fall :self sd))""")
    # A body's glow has reached Grifinik (stage 3): his sparks flare up. Stage 4 = done.
    L.write_graph(d, "PulseTick", f"""(fn PulseTick ()
  (for pf (@GetFallen)
    (if (== (@BP_StoryActor.GetCollectStage :self pf) 3)
      (@BP_StoryActor.SetCollectStage :self pf :CollectStage 4)
      (@BP_StoryActor.Pulse :self {grif})))
  (for ps (@GetSoldiers)
    (if (== (@BP_StoryActor.GetCollectStage :self ps) 3)
      (@BP_StoryActor.SetCollectStage :self ps :CollectStage 4)
      (@BP_StoryActor.Pulse :self {grif}))))""")
    L.write_graph(d, "AbsorbSoldier", f"""(fn AbsorbSoldier (Index)
  (@BP_StoryActor.Absorb :self (Utilities|Array|Get(acopy) (@GetSoldiers) Index) :By {grif}))""")
    # Fear: too close to Grifinik or the girl, or ahead of them on their route and they come near (not while
    # your body is locked, and not while you are already hiding somewhere yourself). Sets bSpyFlag.
    L.write_graph(d, "CheckTooClose", f"""(fn CheckTooClose (Loc)
  (@SetbSpyFlag false)
  (bind ptc (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then
      (if (and (not (@BP_BreakoutPlayer.GetbFrozen :self ptc)) (not (@BP_BreakoutPlayer.GetbInHidingSpot :self ptc)))
        (bind dgr (Math|Vector|Distance(Vector) (Transformation|GetActorLocation {grif}) Loc))
        (if (or (< dgr {SPY_TOO_CLOSE}) (< (Math|Vector|Distance(Vector) (Transformation|GetActorLocation {girl}) Loc) {SPY_TOO_CLOSE}))
          (@SetbSpyFlag true)
          (elif (< dgr {SPY_AHEAD_RANGE})
            (@SetbSpyFlag (@PlayerAhead Loc))))))
    (:CastFailed)))""")
    # Is P in the corridor of the leg A->B (within 3 m of the line, between A and B) and more than MinAlong
    # past A? Squared, so no square root or division is needed (cr = lateral distance * leg length).
    L.write_graph(d, "NearLeg", """(fn NearLeg (P A B MinAlong)
  (bind vx (- (.x B) (.x A)))
  (bind vy (- (.y B) (.y A)))
  (bind px (- (.x P) (.x A)))
  (bind py (- (.y P) (.y A)))
  (bind l2 (+ (* vx vx) (* vy vy)))
  (bind dp (+ (* px vx) (* py vy)))
  (bind cr (- (* px vy) (* py vx)))
  (return (and (and (> dp 0.0) (<= dp l2)) (and (< (* cr cr) (* 90000.0 l2)) (> (* dp dp) (* (* MinAlong MinAlong) l2))))))""")
    # Ahead of them: in the corridor in front of Grifinik, on the leg he is walking (more than 1.5 m ahead of him)
    # or on the leg after the next corner. (Only the corridor counts: where the route doubles back, a player
    # behind them is never "ahead" just because he is near the next corner.)
    L.write_graph(d, "PlayerAhead", f"""(fn PlayerAhead (Loc)
  (@SetbAheadFlag false)
  (bind wps (@BP_StoryActor.GetWaypoints :self {grif}))
  (bind wn (Utilities|Array|Length wps))
  (bind wi (@BP_StoryActor.GetWpIndex :self {grif}))
  (if (< wi wn)
    (bind w0 (Utilities|Array|Get(acopy) wps wi))
    (if (@NearLeg Loc (Transformation|GetActorLocation {grif}) w0 150.0)
      (@SetbAheadFlag true)
      (elif (< (+ wi 1) wn)
        (bind w1 (Utilities|Array|Get(acopy) wps (+ wi 1)))
        (if (@NearLeg Loc w0 w1 0.0)
          (@SetbAheadFlag true)))))
  (return (@GetbAheadFlag)))""")
    # Could Grifinik see someone crouching at To from where he is (From)? (used to pick a hiding spot)
    L.write_graph(d, "SeenFrom", """(fn SeenFrom (From To)
  (bind sd0 (Math|Vector|Distance(Vector) From To))
  (bind sk (/ 80.0 (select (> sd0 100.0) sd0 100.0)))
  (bind ss (Math|Vector|MakeVector (+ (.x From) (* (- (.x To) (.x From)) sk)) (+ (.y From) (* (- (.y To) (.y From)) sk)) (+ (.z From) 60.0)))
  (bind se (Math|Vector|MakeVector (.x To) (.y To) 60.0))
  (bind (lhit lok) (Collision|LineTraceByChannel :Start ss :End se :TraceChannel "TraceTypeQuery1" :bIgnoreSelf true))
  (return (not lok)))""")
    # The nearest hiding spot that is not right next to them (one Grifinik can't see counts as much nearer)
    # and that you can run to: its first run point (A) must be in a straight line from you. You run there
    # (A, B, C, the spot) and crouch, looking toward him. If there is none, you crouch where you are.
    L.write_graph(d, "HideAtNearest", f"""(fn HideAtNearest ()
  (bind hp (Transformation|GetActorLocation {PLAYER}))
  (bind hg (Transformation|GetActorLocation {grif}))
  (bind hgl (Transformation|GetActorLocation {girl}))
  (bind spots (@GetHideSpots))
  (@SetBestScore 10000000.0)
  (@SetbHasBest false)
  (for hi (range (Utilities|Array|Length spots))
    (bind hl (Transformation|GetActorLocation (Utilities|Array|Get(acopy) spots hi)))
    (bind ha (Utilities|Array|Get(acopy) (@GetHideRunA) hi))
    (if (and (> (Math|Vector|Distance(Vector) hl hg) {HIDE_SKIP}) (> (Math|Vector|Distance(Vector) hl hgl) {HIDE_SKIP}))
      (bind sc (+ (+ (Math|Vector|Distance(Vector) hp ha) (Math|Vector|Distance(Vector) ha hl)) (select (@SeenFrom hg hl) 2500.0 0.0)))
      (if (< sc (@GetBestScore))
        (if (@ClearLine hp (Math|Vector|MakeVector (.x ha) (.y ha) (.z hp)))
          (@SetBestScore sc)
          (@SetBestIndex hi)
          (@SetbHasBest true)))))
  (@SetHideFrom hp)
  (if (not (@GetbHasBest))
    (@PlayerCower true)
    (else
      (bind bi (@GetBestIndex))
      (@SetHideFrom (Utilities|Array|Get(acopy) (@GetHideRunA) bi))
      (@SetBestSpot (Utilities|Array|Get(acopy) spots bi))
      (Utilities|Array|Clear (@GetRunTmp))
      (Utilities|Array|Add (@GetRunTmp) (Utilities|Array|Get(acopy) (@GetHideRunA) bi))
      (Utilities|Array|Add (@GetRunTmp) (Utilities|Array|Get(acopy) (@GetHideRunB) bi))
      (Utilities|Array|Add (@GetRunTmp) (Utilities|Array|Get(acopy) (@GetHideRunC) bi))
      (Utilities|Array|Add (@GetRunTmp) (Transformation|GetActorLocation (@GetBestSpot)))
      (bind phs (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
        (:then (@BP_BreakoutPlayer.StartRun :self phs :Path (@GetRunTmp) :Look hg))
        (:CastFailed)))))""")
    # Out again once they have walked on past you (or after HIDE_MAX). Sets bSpyFlag. "Past you" is judged
    # from HideFrom, where you left their route to run into cover.
    L.write_graph(d, "CheckRelease", f"""(fn CheckRelease (Loc)
  (@SetbSpyFlag false)
  (if (> {NOW} (@GetHideMin))
    (if (> {NOW} (@GetHideUntil))
      (@SetbSpyFlag true)
      (elif (and (> (Math|Vector|Distance(Vector) (Transformation|GetActorLocation {grif}) Loc) {HIDE_RELEASE}) (> (Math|Vector|Distance(Vector) (Transformation|GetActorLocation {girl}) Loc) {HIDE_RELEASE}))
        (@SetbSpyFlag (not (@PlayerAhead (@GetHideFrom))))))))""")
    L.write_graph(d, "ReleaseHide", f"""(fn ReleaseHide ()
  (@SetbHiding false)
  (@SetReleases (+ (@GetReleases) 1))
  (@SetNextOverwhelm (+ {NOW} 1.0))
  (@PlayerCower false)
  (@PlayerFreeze false)
  {say(RELEASED_LINE, W, 4.0)}
  (bind prh (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then (@BP_BreakoutPlayer.SetbRunning :self prh :bRunning false))
    (:CastFailed)))""")
    # In the girl's room the soldiers stay where they stopped: now and then a small shift or a turn of the head.
    L.write_graph(d, "SoldiersHold", f"""(fn SoldiersHold ()
  (for sp (@GetSoldiers)
    (bind ra (@BP_StoryActor.GetRouteA :self sp))
    (@BP_StoryActor.Wander :self sp :Center (Utilities|Array|Get(acopy) ra (Utilities|Array|LastIndex ra)) :Radius {ROOM_SOLDIER_STEP} :Face {PLAYER})))""")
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
      (@Scare 0.3)
      {sfx("S_Gunfire_Muffled", 0.7)})
    (if (and (> el 25.0) (and (and (== (@GetRoomTalks) 0) (not (@GetbTalkStarted))) (not (@GetbHinted))))
      (@SetbHinted true)
      {say("The girl is watching you, waiting. [E] Talk to her - or look around the room.", W, 5.0)})
    (if (and (@GetbChoosing) (> now (@GetChoiceDeadline)))
      (@PickChoice 1))
    (if (not (@GetbRoomBusy))
      (if (or (> el {ROOM_MAX}) (and (> el {ROOM_MIN}) (and (@GetbTalkDone) (> now (+ (@GetTalkDoneAt) 4.0)))))
        (@SetbInRoom false)
        (@GuardsArrive)))))""")
    # Her conversation: three times you pick a question (keys 1 2 3; ChoiceSlots: which question each key asks).
    # After CHOICE_SECONDS without a pick you ask the first one.
    L.write_graph(d, "ClearChoices", "(fn ClearChoices ()" + hud_call("SetChoices", ':Title "" :A "" :B "" :C ""') + ")")
    L.write_graph(d, "ShowChoiceHUD", "(fn ShowChoiceHUD ()" + hud_call(
        "SetChoices", f':Title "{CHOICE_TITLE}" :A (@GetChoiceA) :B (@GetChoiceB) :C (@GetChoiceC)') + ")")
    L.write_graph(d, "ShowChoices", f"""(fn ShowChoices ()
  (@SetChoiceRound (+ (@GetChoiceRound) 1))
  (Utilities|Array|Clear (@GetChoiceSlots))
  (for qi (range {len(GIRL_QUESTIONS)})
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
  (@SetbSkipOffer false)
  (@SetChoiceDeadline (+ {NOW} {CHOICE_SECONDS}))
  (@SetbChoosing true)
  (@ShowChoiceHUD))""")
    L.write_graph(d, "OfferSkip", f"""(fn OfferSkip ()
  (@SetChoiceA "[1]  {GIRL_SKIP_CHOICES[0]}")
  (@SetChoiceB "[2]  {GIRL_SKIP_CHOICES[1]}")
  (@SetChoiceC "")
  (@SetbSkipOffer true)
  (@SetChoiceDeadline (+ {NOW} {CHOICE_SECONDS}))
  (@SetbChoosing true)""" + hud_call("SetChoices", ':Title "You have been here before (press 1 or 2):" '
                                     ':A (@GetChoiceA) :B (@GetChoiceB) :C ""') + ")")
    L.write_graph(d, "PickChoice", """(fn PickChoice (N)
  (if (@GetbChoosing)
    (if (@GetbSkipOffer)
      (if (<= N 2)
        (@SetbChoosing false)
        (@SetbSkipOffer false)
        (@ClearChoices)
        (Utilities|Array|Add (@GetChoiceLog) N)
        (if (== N 2)
          (@SkipTalk)
          (else (@TalkOpen))))
      (elif (<= N (Utilities|Array|Length (@GetChoiceSlots)))
        (@SetbChoosing false)
        (@ClearChoices)
        (@SetLastQuestion (Utilities|Array|Get(acopy) (@GetChoiceSlots) (- N 1)))
        (Utilities|Array|Add (@GetAsked) (@GetLastQuestion))
        (Utilities|Array|Add (@GetChoiceLog) N)
        (@GirlAnswer)))))""")
    write_save_graphs(d)
    L.write_graph(d, "RoomInteract", """(fn RoomInteract (Topic)
  (if (== Topic 10)
    (@TakePistol)
    (elif (not (@GetbRoomBusy))
    (@SetbRoomBusy true)
    (if (== Topic 0)
      (@TalkGirl)
      (elif (== Topic 1)
        (@LookDrawings)
        (elif (== Topic 2)
          (@LookBed)
          (else (@LookWindow))))))))""")
    # the backup Level 3 card (only there if you left the guard's card by the girl's door): the first time you
    # come near it, you notice it
    L.write_graph(d, "BackupTick", f"""(fn BackupTick ()
  (if (and (@GetbBackupShown) (not (@GetbBackupSaid)))
    (if (< (Math|Vector|Distance(Vector) (Transformation|GetActorLocation {PLAYER}) (Transformation|GetActorLocation (@GetBackupCard))) 900.0)
      (@SetbBackupSaid true)
      {say(BACKUP_CARD_LINE, GOOD, 3.5)})))""")
    L.write_graph(d, "PistolTick", f"""(fn PistolTick ()
  (if (and (and (@GetbFollowing) (not (@GetbPistolTaken))) (not (@GetbHiding)))
    (if (< (Math|Vector|Distance(Vector) (Transformation|GetActorLocation {PLAYER}) (Transformation|GetActorLocation (@GetPistolGuard))) {PISTOL_GRAB_RANGE})
      (@TakePistol))))""")
    L.write_graph(d, "RoomTalkDone", """(fn RoomTalkDone ()
  (@SetbRoomBusy false)
  (if (@GetbInRoom)
    (@SetRoomTalks (+ (@GetRoomTalks) 1))))""")
    # Once you have the guard's keycard: follow them (they left without you while you were on the floor).
    L.write_graph(d, "CardTick", f"""(fn CardTick ()
  (if (not (@GetbCardDone))
    (bind pk (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
      (:then
        (if (and (@GetbFollowing) (or (@BP_BreakoutPlayer.HasKeycard :self pk :Card "Level3") (> (.x (Transformation|GetActorLocation {PLAYER})) 2750.0)))
          (@SetbCardDone true)
          (@Objective "Follow Grifinik and the girl. Keep your distance - don't let them see you")))
      (:CastFailed))))""")
    # Grifinik and the girl leave the room while you are still on the floor. They never wait for you.
    L.write_graph(d, "StartLeading", f"""(fn StartLeading ()
  (Collision|SetActorEnableCollision (@GetGirlTalkPoint) false)
  (@BP_Door.SetLockState :self (@GetGirlDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetGirlDoor))
  (@BP_Door.SetLockState :self (@GetWingDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetWingDoor))
  (Rendering|SetActorHiddenInGame (@GetFallenEscort) false)
  (Rendering|SetActorHiddenInGame (@GetFallenEscortBlood) false)
  (@BP_StoryActor.StartRoute :self {grif} :Route 0 :Speed {LEAD_SPEED} :HideAtEnd false)
  (@BP_StoryActor.StartFollow :self {girl} :Leader {grif} :Side {GIRL_SIDE} :Speed {LEAD_SPEED})
  (@SetGates true)
  (@BP_StoryActor.SetbLeading :self {grif} :bLeading true)
  (@BP_StoryActor.SetbLeading :self {girl} :bLeading true)
  (@SetbCollecting true)
  (@SetLastNear {NOW})
  (@SetbFollowing true)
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
              (else (@SetbWalkTalk false)))))
        (else
          (if (and (> {NOW} (@GetNextEcho)) (< (Math|Vector|Distance(Vector) (Transformation|GetActorLocation {girl}) (Transformation|GetActorLocation {PLAYER})) {ECHO_RANGE}))
            (@SetNextEcho (+ {NOW} {ECHO_EVERY}))
            (@SayLine "{ECHO_LINE}" "{W}" 4.5))))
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
          (@Ride)
          (elif (== BeatId 6)
            (@Board)))))))""")
    L.write_graph(d, "PhoneChoice", """(fn PhoneChoice (Answer)
  (if (@GetbPhoneAwaiting)
    (@SetbPhoneAwaiting false)
    (Audio|Components|Audio|Stop (@GetRingAudio))
    (if Answer
      (@AnswerCall)
      (else (@IgnoreCall)))))""")
    L.write_graph(d, "OnNearMiss", "(fn OnNearMiss () (@NearMiss))")
    L.write_graph(d, "OnPlayerCaught", f"""(fn OnPlayerCaught ()
  (bind cp (Transformation|GetActorLocation (@GetCheckpoint)))
  (@BP_SCP682.ReturnHome :self (@GetMonster))
  (@BP_StoryTrigger.Rearm :self (@GetChaseTrigger))
  (@Startle)
  (@SayLine "It slams you to the floor... You come to further back, shaking. Run - through the cells!" "{ALARM}" 5.0)
  (bind pc2 (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then (@BP_BreakoutPlayer.RespawnAt :self pc2 :Location cp))
    (:CastFailed)))""")

    shots = f"{sfx('S_Gunshot', 0.9)}\n  {wait(0.15)}\n  {sfx('S_Gunshot', 0.8)}\n  {wait(0.2)}\n  {sfx('S_Gunshot', 0.9)}"
    falls = "\n  ".join(f"(@FallGuard {n})\n  {sfx('S_Thud', 0.7)}\n  {wait(0.4)}" for n in range(4))
    absorbs = "\n  ".join(f"(@AbsorbSoldier {n})\n  {sfx('S_Glow', 0.6)}\n  {wait(1.3)}" for n in range(4))

    L.write_graph(d, "EventGraph", f"""(event EventBeginPlay
  (@LoadTalkHeard)
  (@SetGates false)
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
  (for rb0 (@GetRubble)
    (Rendering|SetActorHiddenInGame rb0 true)
    (Collision|SetActorEnableCollision rb0 false))
  (Rendering|SetActorHiddenInGame (@GetFallenEscort) true)
  (Rendering|SetActorHiddenInGame (@GetFallenEscortBlood) true)
  (Rendering|SetActorHiddenInGame (@GetGuardCard) true)
  (Collision|SetActorEnableCollision (@GetGuardCard) false)
  (Rendering|SetActorHiddenInGame (@GetShutter) true)
  (Collision|SetActorEnableCollision (@GetShutter) false)
  (Rendering|SetActorHiddenInGame (@GetBackupCard) true)
  (Collision|SetActorEnableCollision (@GetBackupCard) false)
  (for sd0 (@BP_SCP682.GetSmashDebris :self (@GetMonster))
    (Rendering|SetActorHiddenInGame sd0 true))
  (@BP_Door.SetLockState :self (@GetLiftDoor) :Locked true :Message "The elevator doesn't respond. Lockdown.")
  (@BP_Door.SetLockState :self (@GetLiftTopDoor) :Locked true :Message "")
  (bind rs (Grifinik|GetRequestedStart))
  (if (== (@GetDebugStart) 1)
    (@DebugSkip)
    (elif (== (@GetDebugStart) 2)
      (@DebugRoom)
      (elif (== rs 1)
        (@DebugSkip)
        (elif (== rs 2)
          (@DebugRoom)
          (else (@Intro)))))))
(event EventTick (DeltaSeconds)
  (@EscortTick)
  (@ShoveTick DeltaSeconds)
  (@RoomTick)
  (@WalkTalkTick)
  (@CardTick)
  (@CollectTick)
  (@PulseTick)
  (@FollowTick)
  (@BackupTick)
  (@PistolTick)
  (@GateTick))
(event Custom|Intro
  (Grifinik|ReachCheckpoint :Mission "breakout" :Checkpoint "night_shift")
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
  (@BP_StoryActor.Vanish :self (@GetMonster))
  (for fd (@GetFallen)
    (@BP_StoryActor.Vanish :self fd))
  (Collision|SetActorEnableCollision (@GetGirlTalkPoint) false)
  (@GiveCard "Level2")
  (@GiveCard "Level3")
  (@SetUnlockedBeat 3)
  (@SetbMonsterOut true)
  (@SetbLeadersGone true)
  (@BP_StoryTrigger.SetbFired :self (@GetChaseTrigger) :bFired true)
  (Rendering|SetActorHiddenInGame (@GetChamberGlass) true)
  (Collision|SetActorEnableCollision (@GetChamberGlass) false)
  (for rb1 (@GetRubble)
    (Rendering|SetActorHiddenInGame rb1 false)
    (Collision|SetActorEnableCollision rb1 true))
  (@SetbCollapsed true)
  (@SetLights true)
  (bind dbg (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then
      (@BP_BreakoutPlayer.RespawnAt :self dbg :Location (Transformation|GetActorLocation (@GetLobbySpot)))
      (@PhoneRing))
    (:CastFailed)))
(event Custom|DebugRoom
  (@BP_StoryActor.Vanish :self (@GetEscort))
  (@GiveCard "Level2")
  (bind dbr (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then
      (@BP_BreakoutPlayer.RespawnAt :self dbr :Location (Math|Vector|MakeVector 2300.0 430.0 100.0))
      (@BP_StoryActor.FaceActor :self {girl} :Target {PLAYER})
      (@Objective "You are locked in with Subject G. Talk to her, look around [E]")
      (@StartRoom))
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
  (@Startle)
  (Rendering|SetActorHiddenInGame (@GetGuardCard) false)
  (Collision|SetActorEnableCollision (@GetGuardCard) true)
  {say("He shoves you hard. You stumble into the room - something small and plastic clatters onto the floor.", W, 4.5)}
  {wait(0.9)}
  (@BP_Door.CloseDoor :self (@GetGirlDoor))
  (@BP_Door.SetLockState :self (@GetGirlDoor) :Locked true :Message "Locked from the outside. It doesn't move.")
  (Grifinik|ReachCheckpoint :Mission "breakout" :Checkpoint "girls_room")
  (@BP_StoryActor.Vanish :self (@GetEscort))
  {wait(1.2)}
  (@SetLights true)
  (@SetAlarmAudio (Audio|SpawnSound2D :Sound "{snd('S_Alarm_Muffled')}" :VolumeMultiplier 0.45))
  {sfx("S_Gunfire_Muffled", 1.0)}
  (@Flinch)
  {say("*muffled*  ALARM: CONTAINMENT BREACH. LOCKDOWN.", ALARM, 3.5)}
  (@PlayerFreeze false)
  {wait(4.0)}
  {say("Shots outside - flat and far away through the thick door.", W, 3.5)}
  {wait(4.0)}
  {say("Guard (outside, muffled): Stay down, doc! Don't open for ANY-", GUARD, 3.0)}
  {sfx("S_Gunfire_Muffled", 0.9)}
  (@Flinch)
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
    (elif (@GetbTalkStarted)
      {lines_then(GIRL_AGAIN, "(@RoomTalkDone)")}
      (else
        (@SetbTalkStarted true)
        (if (@GetbTalkHeardBefore)
          (@OfferSkip)
          (else (@TalkOpen)))))))
(event Custom|TalkOpen
  {lines_then(GIRL_OPENING, "(@ShowChoices)")})
(event Custom|GirlAnswer
  {girl_answer_branches()})
(event Custom|AfterAnswer
  {after_answer()})
(event Custom|SkipTalk
  {lines_then(GIRL_SKIPPED, TALK_DONE)})
(event Custom|LookDrawings
  {lines_then(LOOK_DRAWINGS, "(@RoomTalkDone)")})
(event Custom|LookBed
  {lines_then(LOOK_BED, "(@RoomTalkDone)")})
(event Custom|LookWindow
  {lines_then(LOOK_WINDOW, "(@RoomTalkDone)")})
(event Custom|GuardsArrive
  (@Scare 0.8)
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
  (@Flinch)
  (@SoldiersHold)
  {talk(SOLDIERS_IN)}
  {talk(SOLDIERS_TALK)}
  {say("Behind them, the air starts to ripple...", GRIF, 3.0)}
  (@BP_StoryActor.SetVisor :self {grif} :Hostile true)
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
  {say("...and a tall figure in black armour steps out of nothing. GRIFINIK. The slit of his helmet burns red.", GRIF, 5.0)}
  {wait(5.0)}
  (@SoldiersFace {grif})
  {say("Soldier: What the- FIRE! FIRE!", SOLDIER, 2.5)}
  (@Flinch)
  {shots}
  {wait(1.0)}
  {say("Grifinik doesn't flinch. He doesn't say a word. He only lifts one hand.", GRIF, 3.5)}
  {wait(3.5)}
  (@Startle)
  {sfx("S_Shadow", 1.0)}
  {falls}
  (@BP_StoryActor.SetVisor :self {grif} :Hostile false)
  {wait(0.6)}
  {say("The air bursts outward and throws you off your feet.", W, 3.5)}
  {sfx("S_Thud", 1.0)}
  (@PlayerLie true)
  (@Startle)
  {wait(4.0)}
  {say("It is over in a heartbeat. Four men in grey lie still. The red in his visor fades to a calm green.", W, 5.0)}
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
  (@Scare 0.6)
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
  {say("Grifinik raises his hand. One by one, the bodies flare up... and are gone.", GRIF, 5.0)}
  {wait(1.0)}
  {absorbs}
  {wait(1.5)}
  {say("Their glow drifts through the air to Grifinik and gathers around him: a swarm of orange sparks. Only the blood is left.", W, 6.0)}
  {wait(6.5)}
  (@BP_StoryActor.StartRoute :self {girl} :Route 1 :Speed 120.0 :HideAtEnd false)
  {wait(2.0)}
  (@BP_StoryActor.FaceActor :self {girl} :Target {PLAYER})
  {say("The girl kneels beside you. Her hand is cold.", W, 4.0)}
  {wait(4.5)}
  {say("Girl: You stood in front of me. Nobody ever did that.", GIRL, 4.5)}
  {wait(5.0)}
  (@BP_StoryActor.FaceActor :self {grif} :Target {PLAYER})
  {say("Grifinik looks down at you for a long moment. Then he nods, once.", GRIF, 4.5)}
  {wait(5.0)}
  (@StartLeading)
  {say("Then he turns away. The girl lets go of your hand and follows him out of the room.", GRIF, 4.5)}
  {wait(5.0)}
  {say("Neither of them looks back. Their footsteps fade down the corridor.", W, 4.5)}
  {wait(5.0)}
  (@GetUp))
(event Custom|GetUp
  {say("Your whole body is shaking. It takes you a long time to get back on your feet.", W, 5.0)}
  (@PlayerLie false)
  {wait(GETUP_SECONDS)}
  (@PlayerFreeze false)
  (@Objective "Go after them (the guard's keycard fell by the door - take it if you want)")
  (@SetbCardDone false))
(event Custom|Chase
  (@Startle)
  {sfx("S_Roar", 1.0)}
  {say("It smelled you again - it's coming! RUN!", ALARM, 2.5)}
  {wait(1.0)}
  (@BP_SCP682.StartChase :self (@GetMonster) :Duration 60.0 :Exit true)
  {say(CHASE_LINE, ALARM, 4.0)})
(event Custom|Lost
  (@SetLostCount (+ (@GetLostCount) 1))
  (bind lp (Transformation|GetActorLocation {PLAYER}))
  (bind lg (Transformation|GetActorLocation {girl}))
  (bind lf (Math|Vector|GetForwardVector (Camera|GetCameraRotation (Game|GetPlayerCameraManager 0))))
  (bind ldx (- (.x lg) (.x lp)))
  (bind ldy (- (.y lg) (.y lp)))
  (bind lfa (+ (* (.x lf) ldx) (* (.y lf) ldy)))
  (bind lra (- (* (.x lf) ldy) (* (.y lf) ldx)))
  (bind lab (select (< lra 0.0) (- 0.0 lra) lra))
  (if (> lfa lab)
    {say(LOST_LINES["ahead"], W, 5.0)}
    (elif (> (- 0.0 lfa) lab)
      {say(LOST_LINES["behind"], W, 5.0)}
      (elif (> lra 0.0)
        {say(LOST_LINES["right"], W, 5.0)}
        (else {say(LOST_LINES["left"], W, 5.0)})))))
(event Custom|Overwhelm
  (@SetbHiding true)
  (@SetOverwhelms (+ (@GetOverwhelms) 1))
  (@SetHideMin (+ {NOW} {HIDE_MIN}))
  (@SetHideUntil (+ {NOW} {HIDE_MAX}))
  (@PlayerFreeze true)
  (@Scare 1.0)
  (@Startle)
  {sfx("S_Heartbeat", 1.0)}
  {sfx("S_Breath_Scared", 0.8)}
  (@HideAtNearest)
  {say(OVERWHELM_LINE, ALARM, 4.5)}
  {wait(5.0)}
  (if (@GetbHiding)
    {say(HIDDEN_LINE, WHISPER, 4.0)}))
(event Custom|Free682
  (@SetbWalkTalk false)
  (@BP_StoryActor.StopFollow :self {girl})
  (@SetGates false)
  (@SetbHiding false)
  (@Objective "")
  (@Cinematic true)
  (@PlayerFreeze true)
  (@PlaceSpy)
  (@BP_StoryActor.FaceActor :self {grif} :Target (@GetChamberGlass))
  (@BP_StoryActor.FaceActor :self {girl} :Target (@GetChamberGlass))
  (if (> (@GetSpyFadeAlpha) 0.5)
    (@Fade 1.0 0.0 1.0))
  {say("You press yourself against the wall and hold your breath.", W, 4.0)}
  {wait(4.3)}
  {say("Grifinik and the girl stand at the glass wall of SCP-682's chamber.", GRIF, 4.5)}
  {wait(4.8)}
  {sfx("S_Roar", 0.35)}
  (@Scare 0.6)
  {say("Behind the glass, something enormous shifts in the dark.", W, 4.0)}
  {wait(4.3)}
  (@BP_StoryActor.SetAura :self {grif} :On true)
  (@BP_StoryActor.SetGlow :self {grif} :Level 0.6)
  {say("Grifinik lays one hand flat against the glass. Orange sparks crawl out from under his fingers.", GRIF, 5.0)}
  {wait(5.3)}
  {sfx("S_Glass", 0.45)}
  {say("Cracks spread across the glass like frost.", W, 3.5)}
  {wait(3.8)}
  (@Startle)
  {sfx("S_Glass", 1.0)}
  (Rendering|SetActorHiddenInGame (@GetChamberGlass) true)
  (Collision|SetActorEnableCollision (@GetChamberGlass) false)
  (@BP_StoryActor.SetGlow :self {grif} :Level 0.0)
  {say("*CRASH*  The whole glass wall bursts into pieces.", ALARM, 3.0)}
  {wait(3.0)}
  (@SetbMonsterOut true)
  (@BP_StoryActor.StartRoute :self (@GetMonster) :Route 0 :Speed 110.0 :HideAtEnd false)
  {say("SCP-682 crawls out of the dark. It is bigger than anything you have ever seen.", W, 5.0)}
  {wait(5.5)}
  (@BP_StoryActor.FaceActor :self {girl} :Target (@GetMonster))
  {say("Girl: There you are! Hello, big one.", GIRL, 3.5)}
  {wait(3.8)}
  {say("The girl presses her forehead against its scaly snout. It rumbles, low and deep - almost a purr.", W, 5.0)}
  {wait(5.3)}
  {say("Girl: Did they hurt you? It's okay now. We're leaving. All of us.", GIRL, 4.5)}
  {wait(4.8)}
  {say("Grifinik watches them. For a moment he looks almost... fond.", GRIF, 4.0)}
  {wait(4.3)}
  {sfx("S_Sniff", 0.9)}
  {beast("Sniff")}
  {say("Then SCP-682 lifts its head. Its nostrils flare. It sniffs the air...", W, 4.5)}
  {wait(4.8)}
  (@BP_StoryActor.FaceActor :self (@GetMonster) :Target {PLAYER})
  (@Scare 1.0)
  {say("...and turns toward you.", ALARM, 3.0)}
  (@BP_StoryActor.StartRoute :self (@GetMonster) :Route 2 :Speed 190.0 :HideAtEnd false)
  {wait(1.5)}
  (@BP_StoryActor.FaceActor :self {grif} :Target {PLAYER})
  (@BP_StoryActor.FaceActor :self {girl} :Target {PLAYER})
  {say("Grifinik and the girl turn and look your way too.", GRIF, 3.0)}
  {wait(3.2)}
  {say("Girl: No! Not him. Leave him alone!", GIRL, 3.0)}
  {wait(3.2)}
  {say("Grifinik lifts a hand toward it - a warning. SCP-682 doesn't even look back.", GRIF, 4.5)}
  {wait(4.7)}
  {sfx("S_Sniff", 1.0)}
  {beast("Sniff")}
  (@Scare 1.0)
  {say("It comes closer. Your legs won't move. It sniffs you. Hot breath. It smells of rust and old blood.", W, 5.0)}
  {wait(5.3)}
  {say("Its lips slide back from rows of teeth.", W, 3.0)}
  {wait(2.4)}
  {beast("Roar")}
  {wait(0.6)}
  (@Startle)
  {sfx("S_Roar", 1.0)}
  (@Cinematic false)
  (@PlayerCower false)
  (@PlayerFreeze false)
  (@SetUnlockedBeat 3)
  (@BP_StoryTrigger.SetbFired :self (@GetChaseTrigger) :bFired true)
  (@Objective "Escape SCP-682: run through the cells to the staff lobby")
  (Rendering|SetActorHiddenInGame (@GetShutter) false)
  (Collision|SetActorEnableCollision (@GetShutter) true)
  {sfx("S_Thud", 1.0)}
  {say(SHUTTER_LINE, ALARM, 3.5)}
  {wait(1.3)}
  (@BP_SCP682.StartChase :self (@GetMonster) :Duration 60.0 :Exit false)
  {say(CHASE_LINE, ALARM, 3.5)}
  (bind bcp (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then
      (if (not (@BP_BreakoutPlayer.HasKeycard :self bcp :Card "Level3"))
        (@SetbBackupShown true)
        (Rendering|SetActorHiddenInGame (@GetBackupCard) false)
        (Collision|SetActorEnableCollision (@GetBackupCard) true)))
    (:CastFailed)))
(event Custom|NearMiss
  (@Cinematic true)
  (@PlayerFreeze true)
  (bind pl0 (Transformation|GetActorLocation {PLAYER}))
  (bind mz (.z (Transformation|GetActorLocation (@GetMonster))))
  (bind ny0 (@BP_SCP682.GetNearMissY :self (@GetMonster)))
  (bind door (.x (Transformation|GetActorLocation (Utilities|Array|Get(acopy) (@GetRubble) 0))))
  (bind pl (Math|Vector|MakeVector (+ door 90.0) (+ ny0 370.0) (.z pl0)))
  (Transformation|SetActorLocation :self {PLAYER} :NewLocation pl :bTeleport true)
  (bind mloc (Math|Vector|MakeVector (- (.x pl) 105.0) (- ny0 40.0) mz))
  (Transformation|SetActorLocation :self (@GetMonster) :NewLocation mloc :bTeleport true)
  (@BP_StoryActor.FaceActor :self (@GetMonster) :Target {PLAYER})
  {beast("Lunge")}
  (Pawn|SetControlRotation (Game|GetPlayerController 0) (Math|Rotator|FindLookatRotation (Math|Vector|MakeVector (.x pl) (.y pl) (+ (.z pl) 60.0)) (Math|Vector|MakeVector (.x mloc) (.y mloc) (+ mz 30.0))))
  (@Startle)
  {sfx("S_Roar", 1.0)}
  (@Scare 1.0)
  {say("It lunges. Its jaws snap shut right in front of your face.", ALARM, 3.5)}
  {wait(3.7)}
  {beast("Sniff")}
  {say("Teeth. Hot breath. You can't even scream.", W, 3.0)}
  {wait(3.2)}
  {say("...Then it stops. It lifts its head, as if someone far behind it had called.", W, 4.0)}
  {wait(3.3)}
  (@BP_SCP682.SetBackLeft :self (@GetMonster) :BackLeft 100.0)
  {wait(0.9)}
  (@BP_StoryActor.StartRoute :self (@GetMonster) :Route 1 :Speed 235.0 :HideAtEnd true)
  (@BP_StoryActor.SetWpIndex :self (@GetMonster) :WpIndex 2)
  {say("SCP-682 turns away from you and lumbers back toward Grifinik and the girl.", W, 3.5)}
  {wait(1.5)}
  (@BP_StoryActor.SetbPaused :self (@GetMonster) :bPaused true)
  {beast("TailSwing")}
  {wait(0.7)}
  (@Startle)
  {sfx("S_Thud", 1.0)}
  {say("Its tail swings around and smashes into the wall. *CRACK*", ALARM, 2.5)}
  {wait(0.8)}
  (@BP_StoryActor.SetbPaused :self (@GetMonster) :bPaused false)
  (for rb (@GetRubble)
    (Rendering|SetActorHiddenInGame rb false)
    (Collision|SetActorEnableCollision rb true))
  (@SetbCollapsed true)
  (@Shake)
  {sfx("S_Thud", 1.0)}
  {sfx("S_Glass", 0.5)}
  {say("The ceiling comes down between you in a roar of concrete and dust.", ALARM, 4.0)}
  {wait(4.2)}
  (@BP_StoryActor.Vanish :self {grif})
  (@BP_StoryActor.Vanish :self {girl})
  (@SetbCollecting false)
  (@SetbLeadersGone true)
  (@Cinematic false)
  (@PlayerFreeze false)
  (bind bkp (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then
      (if (and (@GetbBackupShown) (not (@BP_BreakoutPlayer.HasKeycard :self bkp :Card "Level3")))
        (Transformation|SetActorLocation :self (@GetBackupCard) :NewLocation (Math|Vector|MakeVector (.x pl) (+ (.y pl) 200.0) 2.0) :bTeleport true)
        {say("The keycard skidded across the floor in front of you. Take it.", GOOD, 3.5)}
        {wait(3.7)})
      (@AfterCollapse))
    (:CastFailed (@AfterCollapse))))
(event Custom|AfterCollapse
  {say("Silence. The way behind you is gone. The only way left is the service elevator.", W, 4.5)}
  {wait(4.7)}
  (@PhoneRing))
(event Custom|PhoneRing
  (Grifinik|ReachCheckpoint :Mission "breakout" :Checkpoint "after_chase")
  (@SetRingAudio (Audio|SpawnSound2D :Sound "{snd('S_Phone_Ring')}" :VolumeMultiplier 0.6))
  (@Flinch)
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
  {say("Voice: And Doctor - the one you met tonight. We know him. We have known him for a very long time.", PHONE, 5.5)}
  {wait(5.7)}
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
    (@BP_StoryActor.Appear :self es1)
    (@BP_StoryActor.SetbCalm :self es1 (@GetbAnswered)))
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
  (@Startle)
  (@Fade 0.0 1.0 0.6)
  {wait(0.8)}
  (@TeleportLift)
  (@Fade 1.0 0.0 0.8)
  {sfx("S_Elevator_Ding", 0.8)}
  {wait(1.0)}
  (@BP_Door.SetLockState :self (@GetLiftTopDoor) :Locked false :Message "")
  (@BP_Door.OpenDoor :self (@GetLiftTopDoor))
  {wait(0.8)}
  (Utilities|Array|Clear (@GetRunTmp))
  {"  ".join(f"(Utilities|Array|Add (@GetRunTmp) (Math|Vector|MakeVector {x} {y} 100.0)){chr(10)}" for x, y in WALK_OUT)}
  (bind wop (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
    (:then
      (@BP_BreakoutPlayer.SetRunSpeed :self wop :RunSpeed {WALK_OUT_SPEED})
      (@BP_BreakoutPlayer.SetbRunNoCower :self wop :bRunNoCower true)
      (@BP_BreakoutPlayer.StartRun :self wop :Path (@GetRunTmp) :Look (Transformation|GetActorLocation (@GetHelicopter)))
      (@WalkedOut))
    (:CastFailed (@WalkedOut))))
(event Custom|WalkedOut
  {talk(OUTSIDE_LINES)}
  (if (@GetbAnswered)
    (@EndingAnswer)
    (else (@EndingIgnore))))
(event Custom|EndingAnswer
  (for e1 (@GetEndSoldiers)
    (@BP_StoryActor.Wander :self e1 :Center (Transformation|GetActorLocation e1) :Radius 120.0 :Face {PLAYER}))
  (for e2 (@GetLiftSoldiers)
    (bind e2l (Transformation|GetActorLocation e2))
    (@BP_StoryActor.Wander :self e2 :Center (Math|Vector|MakeVector (+ (.x e2l) 900.0) (.y e2l) (.z e2l)) :Radius 80.0 :Face {PLAYER}))
  {talk(ENDING_ANSWER)}
  (@Cinematic false)
  (@PlayerFreeze false)
  (for e4 (@GetLiftSoldiers)
    (@BP_StoryActor.StopWander :self e4)
    (@BP_StoryActor.StartRoute :self e4 :Route 0 :Speed 150.0 :HideAtEnd false))
  (@SetUnlockedBeat 6)
  (@Objective "Walk with them to the helicopter"))
(event Custom|Board
  (@Objective "")
  (@Cinematic true)
  (@PlayerFreeze true)
  (Pawn|SetControlRotation (Game|GetPlayerController 0) (Math|Rotator|FindLookatRotation (Transformation|GetActorLocation {PLAYER}) (Transformation|GetActorLocation (@GetHelicopter))))
  {talk(ENDING_BOARD)}
  (@MissionEnd))
(event Custom|EndingIgnore
  (bind td (Transformation|GetActorLocation (@GetLiftTopDoor)))
  (for e3 (@GetEndSoldiers)
    (@BP_StoryActor.Wander :self e3 :Center (Transformation|GetActorLocation e3) :Radius 50.0 :Face {PLAYER}))
  (bind wo (Transformation|GetActorLocation {PLAYER}))
  (bind gun1 (Math|Vector|MakeVector (+ (.x wo) 230.0) (- (.y wo) 100.0) 90.0))
  (bind gun2 (Math|Vector|MakeVector (+ (.x wo) 230.0) (+ (.y wo) 100.0) 90.0))
  (Transformation|SetActorLocation :self (Utilities|Array|Get(acopy) (@GetEndSoldiers) 0) :NewLocation gun1 :bTeleport true)
  (Transformation|SetActorLocation :self (Utilities|Array|Get(acopy) (@GetEndSoldiers) 1) :NewLocation gun2 :bTeleport true)
  (@BP_StoryActor.Wander :self (Utilities|Array|Get(acopy) (@GetEndSoldiers) 0) :Center gun1 :Radius 15.0 :Face {PLAYER})
  (@BP_StoryActor.Wander :self (Utilities|Array|Get(acopy) (@GetEndSoldiers) 1) :Center gun2 :Radius 15.0 :Face {PLAYER})
  (@Scare 1.0)
  {talk(ENDING_IGNORE)}
  (@Startle)
  {sfx("S_Thud", 1.0)}
  {say("Something hits the back of your head.", W, 3.0)}
  (@PlayerLie true)
  {wait(3.2)}
  {talk(ENDING_IGNORE_AFTER)}
  (@MissionEnd))
(event Custom|TakePistol
  (if (not (@GetbPistolTaken))
    (@SetbPistolTaken true)
    (Collision|SetActorEnableCollision (@GetPistolPoint) false)
    (@Cinematic true)
    (@PlayerFreeze true)
    (@PlayerCower true)
    (bind gpl (Transformation|GetActorLocation (@GetPistolGuard)))
    (Pawn|SetControlRotation (Game|GetPlayerController 0) (Math|Rotator|FindLookatRotation (Camera|GetCameraLocation (Game|GetPlayerCameraManager 0)) (Math|Vector|MakeVector (.x gpl) (.y gpl) 20.0)))
    {talk(PISTOL_GUARD)}
    (bind tpp (Utilities|Casting|CastToBP_BreakoutPlayer {PLAYER})
      (:then
        (@BP_BreakoutPlayer.GivePistol :self tpp)
        (@PistolSceneEnd))
      (:CastFailed (@PistolSceneEnd)))))
(event Custom|PistolSceneEnd
    (@SetLastNear {NOW})
    (@PlayerCower false)
    (@Cinematic false)
    (@PlayerFreeze false)
    (@BP_StoryActor.Collect :self (@GetPistolGuard) :By {grif})
    (@SetCollected (+ (@GetCollected) 1))
    {talk(PISTOL_GUARD_AFTER)})
(event Custom|MissionEnd
  (Grifinik|SetStoryFlag :Flag "phone_answered" :bSet (@GetbAnswered))
  (Grifinik|SetStoryFlag :Flag "phone_refused" :bSet (not (@GetbAnswered)))
  (Grifinik|MarkMissionComplete :Mission "breakout")
  {wait(1.5)}
  (@Fade 0.0 1.0 2.5)
  {wait(2.5)}
  (@Objective "")
  (@BigText "END OF MISSION 1 - THE BREAKOUT" 30.0)
  {wait(6.5)}
  (Grifinik|OpenWorldMap))""")
    L.compile_bp(d)


def main():
    try:
        with L.tool_raising_exceptions():   # make toolset errors raise instead of only logging
            if PHASE in ("all", "assets", "graphs") and not unreal.SystemLibrary.get_engine_version().startswith("5.8"):
                # these two steps delete the Blueprints and write their graphs in the text language of 5.8
                raise RuntimeError("the assets and graphs steps only work in Unreal 5.8; use patch_blueprints.py")
            if PHASE in ("all", "assets"):
                assets_phase()
            if PHASE in ("all", "graphs"):
                graphs_phase()
            if PHASE == "savefix":   # only the director's two save-file functions
                L.refresh_node_cache()
                L.load_bp("BP_BreakoutSave")
                d = L.load_bp("BP_StoryDirector")
                write_save_graphs(d)
                L.compile_bp(d)
                L.save_dir(L.BP_DIR)
    except Exception:
        import traceback
        err("FATAL: " + traceback.format_exc())
    L.report(REPORT)


main()
