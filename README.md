# The Secret of Grifinik

A first-person, story-driven game made in Unreal Engine 5.9.

## Mission 1 – The Breakout (graybox)

You are a scared scientist on the night shift in an SCP facility. Soldiers in grey and red uniforms attack, Grifinik appears to take a mysterious girl (Subject G) away, and you sneak after the two of them through the whole facility. Grifinik breaks SCP-682 out of its chamber, and at the end soldiers are waiting for you at the top of the service elevator.

Grifinik never speaks: what he does is told in the subtitles. The girl talks to him like an old friend; he answers with gestures or silence.

Grifinik and the girl stay mysterious: the game never explains who they are. The background story (the villain, Grifinik's army and commanders, later missions) is written down in `STORY.md`; in the game it is only hinted at.

### How to open and play

On a new PC, set it up first: [Docs/NEW_PC.md](Docs/NEW_PC.md).

1. Double-click **`SecretOfGrifinik.uproject`**. The editor opens the main menu level **`Content/Menu/Maps/L_MainMenu`** (the map) by itself.
2. Press **Play** (the green ▶ button, or Alt+P). The map fades in. Click **New Game** (or **Continue** once you have played).

**To play Mission 1 directly, without the menu:** in the Content Browser open **`Content/Breakout/Maps/L_Breakout`** (double-click it) and press **Play**. The mission starts from the beginning, as before (and **Debug Start** on the StoryDirector still works, see `Scripts/README.md`). Opened this way, the mission still remembers your checkpoints for the map.

### Controls

| Key | Action |
|---|---|
| W A S D | Move |
| Mouse | Look |
| Space | Jump |
| Left Shift | Sprint (about 9 s of stamina, then you have to catch your breath; while SCP-682 chases you, you run faster and your breath lasts about 14 s, just enough for a clean run) |
| Left Ctrl or C | Crouch (hold) |
| E | Interact: talk, look at things, pick up keycards, open doors. Answers your phone while it rings |
| Q | Ignore the phone while it rings |
| 1 2 3 | Pick what to ask the girl when the questions are on screen. With the notebook open: leave a found thing behind |
| Tab (or I) | Open / close your notebook: what you carry, with a pencil sketch and your notes for each thing. **Click a thing** to take it in your hand or put it away (pistol, sidearm, rifle), to switch it on or off (flashlight) or to hear about it; "leave it" leaves a found thing behind. Esc or a click outside closes it too |
| Right mouse (hold) | Raise the pistol (once you have it). Your hands shake |
| Left mouse | Fire. One magazine (8 rounds) and no more anywhere |
| P | Pause menu: Resume, Settings, Back to the map, Quit (in the finished game Esc works too; in the editor Esc stops Play) |

In cutscenes your body is locked but you can always look around with the mouse.

You are not a soldier. When something scary or loud happens, the camera jolts (a flinch), it sways a little while you are frightened, and you hear yourself breathing hard. After you are knocked down you get up slowly. This calms down again when things are quiet.

### Walkthrough (about 15–20 minutes)

1. **Hub**: a Foundation guard gives you your **Level 2 keycard**. Follow him. He waits if you fall behind (he looks back over his shoulder, turns round to you after a moment and calls you now and then), and doors that aren't on the way stay locked.
2. At the orange **security door**, use your card (**E**).
3. The guard takes you to **Observation B**. Go to the glass and look at the girl.
4. Follow the guard to her door. He sees something down the Wing C corridor, **shoves you into her room** and locks the door. His keycard falls on the floor by the door. The alarm starts; the shots outside sound muffled.
5. You are locked in with the girl for **1–2 minutes**. Press **E** on her **once** and the conversation goes on by itself: three times you pick what to ask her (keys **1**, **2**, **3**; if you pick nothing for 15 seconds you ask the first question), and she answers. You can also press **E** on the drawings, the bed and the window. The game remembers that you heard her (a save file, `Saved/SaveGames/Breakout.sav`), so on a later playthrough **E** on her offers to **skip** the conversation (key 2).
6. Four soldiers in **grey and red** (not Foundation) burst in. Cutscene: you stand between them and the girl. They hold their places (a small shift, a turn of the head). The girl holds on to your sleeve and you look back at her. Grifinik appears, his visor burning **red**, and they fall. The red fades back to **green**. The blast throws you on your butt: you see your own legs in front of you.
7. You lie there for **about a minute** and watch: a faint orange glow and a haze of sparks on the bodies, then Grifinik raises his hand and one by one they come apart, slowly (about 4.5 seconds), from the hands and feet inward: skin, cloth and steel turn to sparks. The sparks fly through the air to him and gather around him as a swarm of orange sparks. Only the blood is left. The girl kneels beside you. They are now part of his army (he can summon them later).
8. **Grifinik and the girl leave without you** while you are still on the floor. You get up slowly, on your own hands and knees. The guard's **Level 3 keycard** lies on the floor by the door: take it or leave it (if you leave it, another one turns up later, in the changing room during the chase). The guard who shoved you lies dead in the corridor outside; like the other dead, he glows and is gone a few seconds after you see him. The Wing C door has shut behind them; it opens again without a card.
9. **Sneak after them** through the facility, past the offices, the armory, the server room, the medical bay and the dormitory, and through the research lab and the cafeteria. It takes about **5 minutes** of walking. They walk a bit slower than you, side by side (the girl right beside him, on his left), and stay in the corridors. They **never stand and wait where you can see them**: if you stop or fall behind, they walk on until they are round the next corner or out of sight, and only wait there, out of view, until you come closer again. So it always feels like you are the one following them. The dead guards (about 35 along their way, some lying in the side rooms, and more all over the facility): **about 2 seconds after you have seen one**, however far away he is, his body starts to come apart into sparks. That takes about 4.5 seconds, then he is gone and the sparks fly to Grifinik and join the swarm around him. Only the blood is left. The girl's voice echoing ahead shows you the way. You only hear the words when you are close behind them (about 11 m).
   - **You can't outrun them.** Come closer than about 7 m, or get ahead of them on their route, and **fear takes over**: your heart pounds, you breathe hard, the camera jolts, and your legs carry you into the nearest hiding spot you can see (never one in front of them, and never past them). You run there yourself in a second or two (no teleport, no black screen), the camera following, and crouch. You stay there until they have walked on past you, then you can move again.
   - There are hiding spots all along the way: crouch between crates, carts, desks or filing cabinets against the corridor walls, behind pillars and tables in the lab and the cafeteria, or just inside each side room behind a door left half open or in a locker. You can also step into any of them yourself.
   - **The facility is huge.** Around their route there are more than 60 other rooms (containment cells, archives, quarters, showers, labs, storage, a generator hall, pump rooms, a library, kennels, a morgue, an isolation ward, a reactor control room, a motor pool, and more) and a maze of corridors with crossings, loops and dead ends. A sign hangs where a corridor branches off, and every room has a sign over its doorway. You can explore the part of the facility around their route while you follow them: they wait for you out of sight, and if you wander too far you hear the girl's voice from their direction. Some doors are locked, some cells stand open, the security rooms open with your Level 3 card, and the vault needs a clearance you don't have.
   - **Wander off into a completely different section** (the north ring and everything north of it, the east wing, the lower level) and you think *"I don't think they went this way"*: an invisible wall stops you there. These walls are only there while you follow them.
   - **The slumped guard.** About halfway along their way one guard sits slumped against the wall, and he does *not* glow and vanish when you see him. Just walk up to him: a short scene starts by itself: you kneel at his side, open his fingers one by one, lift his **pistol** out and check the magazine (8 rounds). Only then does he glow and vanish too. The pistol shakes in your hands and kicks hard. SCP-682 barely notices a hit (it flinches and stumbles for a moment). You can't make yourself aim at Grifinik or the girl: the gun goes down by itself and won't fire.
   - **Your notebook (Tab).** You start with what a scientist on night shift has on him: lab coat, name tag, pen and the notebook itself. Each thing has a pencil sketch and a note in the notebook. Pockets are realistic (8 places: the pistol takes two, a card or a small thing one). In the empty rooms there are things to find: an ID badge, a photograph, a lighter, a cassette tape, a small key and a torn memo (and a few things too big to carry, which you can only look at). When your pockets are full, open the notebook and click "leave it" (or press 1, 2 or 3) to leave a found thing behind.
   - If you lose them (about 20 seconds more than 28 m away from them), you hear the girl's voice echo through the corridors from where they are: far ahead of you, off to your left or right, or behind you. They wait for you out of sight.
10. They walk to the glass wall of the **SCP-682** chamber. As soon as you come round the last corner behind them the scene starts by itself: you run behind the crate at the end of the corridor, crouch there and watch over its edge. Grifinik lays his hand on the glass and it shatters. SCP-682 crawls out and the girl greets it like an old friend. Then it sniffs the air and turns toward you. Grifinik and the girl turn your way too; they don't want it to go after you (the girl calls out, Grifinik lifts a hand), but it doesn't listen. It comes over and sniffs you... and the chase starts.
11. **A lockdown shutter slams down** across the corridor west, so you **run through the holding cells**: six narrow cells in a row (zig-zag through their doors), then the maintenance room and the changing room, into the staff lobby. SCP-682 doesn't bother with doors: it snaps at you and then **bursts straight through the walls** between the cells behind you. It stays 3 to 5 m behind you, you feel its steps, and your heart and your breath get louder. On a clean run about a tenth of your breath is left at the lobby; run out of it and you only stagger on, with its jaws right behind you. Keep running and it doesn't get you, even if you bump into a door now and then; walk or stand still and it does. If you left the guard's card, another Level 3 card lies on the changing room floor, right before the end of the chase. Just as you reach the lobby, it lunges and its jaws snap shut right in front of your face. Then it stops, turns around and goes back toward Grifinik and the girl. Its tail smashes into the wall and **the ceiling comes down** in the doorway between you, and in the lobby's east side too, so there is no way back: the elevator is the only way left. (If it catches you before the lobby, you wake up back in its corridor and it comes for you again.)
12. When the dust settles, Grifinik and the girl are gone and **your phone rings**. **E** = answer, **Q** = ignore.
    - **Answer**: a calm voice says soldiers are waiting in the service elevator. They are, and they are polite.
    - **Ignore**: you ride up alone, and at the top soldiers point their guns at you and take you by force.
13. Open the green **service elevator** (behind the staff lobby) with the Level 3 keycard and step in. At the top the doors open and you walk out of the elevator (a short cutscene) **outside**: open ground at night, floodlights, and a **helicopter** waiting on its pad with its rotor turning. If you answered, the soldiers greet you calmly and walk you to it; walk up to it and you climb in. If you ignored the call, they hold you at gunpoint and take you there by force.

### Changing the story text or the speeds

All the dialogue lines (the girl's room, the soldiers, the walking conversation) and the walk, crouch, escort and lead speeds are at the top of `Scripts/build_gameplay.py`. So are the spying distances (how close you must be to hear them, when fear makes you hide and when you come out again, when you count as lost) and the fear settings. The hiding spots are placed by `Scripts/build_breakout.py` (section "Hiding spots"). The rest of the facility (the maze corridors, the rooms, their doors and furniture, the dead guards out there) is the tables `MAZE_CORRIDORS`, `MAZE_ROOMS`, `ROOM_DOORS` and `DEAD_ELSEWHERE` in the same file. Edit them, then rebuild (see `Scripts/README.md`).

### Grifinik's army aura

The orange particle aura is the Niagara system `Content/Breakout/FX/NS_ArmyAura`. Its colour is the user parameter **`AuraColor`**. For the villain's army, use the same system and set the colour to red: in Blueprints call **Set Aura Color** on a story actor (`BP_StoryActor`), or **Set Niagara Variable (LinearColor)** with the name `AuraColor` on any Niagara component that uses the system.

### Placeholder sounds

All sounds in `Content/Breakout/Audio` are **placeholders** generated by a script (simple beeps and noise), meant to be replaced by real sounds later: `S_Alarm_Muffled`, `S_Gunfire_Muffled`, `S_Gunshot`, `S_Phone_Ring`, `S_Glow`, `S_Shadow`, `S_Thud`, `S_Roar`, `S_Glass`, `S_Elevator_Hum`, `S_Elevator_Ding`, `S_Breath_Scared` (your heavy breathing), `S_Heartbeat` (your pounding heart when fear takes over), `S_Sniff` (SCP-682 sniffing). To replace one, import a real sound over it with the same name. The sound script no longer overwrites sounds that already exist, so your real sounds are safe when you rebuild.

### Characters

The characters are the template mannequins that came with the project (Manny, and Quinn for the girl), with the template's idle, walk, jog, rifle and death animations. Each group has its own colour:

- Foundation guards: navy blue, with a navy helmet, a vest with three pouches, a radio on the chest, a belt, a pistol holster on the right thigh and a white patch on the left arm
- the villain's soldiers: dark grey with crimson, and a plain black rifle (simple boxes fixed to the right hand, `RIFLE_PARTS` in `Scripts/build_gameplay.py`). They wear a grey helmet with a red stripe over the top, black goggles and a face mask, a grey plate carrier with a red stripe across the chest, a backpack, red armbands, knee pads and a belt with pouches
- Grifinik: almost black, taller than everyone (x1.22), in black armour (helmet, chest plate, shoulder guards, belt, bracers) with glowing lines from the armour sketch: **green** a curved visor across the helmet (instead of eyes) and the same curve across his chest; **orange** curved brackets down both sides of his body, jagged lightning lines down both arms, and a round orb on each shoulder (with a small green speck in it) and on each knee (see below)
- the girl: pale colours, smaller (x0.83), dark hair down to her shoulders and a white hospital band on her left wrist
- you (the scientist): white, like a lab coat (in first person you don't see your own body)

The colours are the material instances `MI_Body_<Group>_A` / `_B` in `Content/Breakout/Materials`. The gear is simple graybox shapes fixed to the mannequins' bones (like Grifinik's armour), on the Blueprints `BP_Guard`, `BP_Soldier` and `BP_Girl` (all story actors). Its pieces and colours (`MI_Gear*`, `MI_Hair`) are in `gear_parts` in `Scripts/build_gameplay.py`. When Grifinik takes a dead guard, his gear goes with him. When someone dies, the mannequin plays one of the template's death animations and then goes limp (a ragdoll, using the template's physics asset `PA_Mannequin`), so the dead lie flat on the floor with their blood under them. Ragdolls ignore the player, so walking over the dead doesn't push them around. Every character is a `BP_StoryActor` or a child of it (`BP_Grifinik`, `BP_Guard`, `BP_Soldier`, `BP_Girl`). To give a character a real model later, set its **Body Mesh**, **Body Mat A** and **Body Mat B** variables; they are applied when the game starts (the level script sets them in `give_body` in `Scripts/build_breakout.py`). The hidden cylinder under it is only kept for collision.

### Grifinik's armour

The green parts (the visor, the curve across his chest and the specks in his shoulder orbs) use the material `M_Glow` (in `Content/Breakout/Materials`), an unlit glow with a colour parameter **`Color`** and a brightness parameter **`Glow`**. They are **red** when he is hostile (only right before he kills the four soldiers) and **green** the rest of the time. The orange parts (`MI_GrifTrim`) always stay orange. To switch them in a later mission, call **Set Visor** on `BP_Grifinik` (Hostile = true for red, false for green), or **Set Vector Parameter Value on Materials** with the name `Color` on any component that uses `M_Glow`. The armour pieces are simple shapes fixed to his bones (see `armor_parts` in `Scripts/build_gameplay.py`).

## The main menu: the map

The game starts on a **map**: a dark relief map of an invented land seen from high above (mountains, river valleys, a ragged coast with bays and islands, the sea in the east), with contour lines and a faint grid, under a slow drifting **fog**. The menu is on the left: **Continue**, **New Game**, **Settings**, **Quit**. Keys: W / S or the arrow keys to choose, Enter (or Space) to select, Esc to go back; the mouse and a gamepad work too.

The map only shows **where you have been**. Every place you have not reached yet stays hidden under the fog: no marker, no name, no counter, nothing that tells you how much is left. A place you have been to gets an orange ring with a thin beam of light and its name; the last place you were pulses slowly.

- **Continue** (only there once you have played) shows where you are, for example *The Facility · Subject G's room*. Click it: the menu slides away, the camera flies down to that place in one smooth move, the fog parts around it and a card shows the place, the checkpoint and the mission. After a moment the screen fades to black and the mission opens right there. Enter, Space or a click goes on at once; Esc flies back to the menu.
- **New Game** dives down to the facility for the first time: the fog clears around it, the card says *Night shift*, and Mission 1 starts from the beginning. If you already have a save, it asks first (*Start over? Your progress will be lost.*); the old save is only deleted when the mission actually opens.
- After the end of Mission 1 the camera flies from the facility over the sea to the new place, and the map **stays there** for as long as you like: **Continue** starts the next mission, **Main menu** (or Esc) pulls back to the overview. Nothing starts by itself.
- **Settings**: graphics quality (Low / Medium / High / Epic), window mode, resolution, VSync, motion blur (On / Off), mouse sensitivity, invert mouse Y and master volume. A / D (or the arrow keys, or a click) change a value. They are saved and used in every mission.
- **Back to the map** in the pause menu opens the map right above the place where you are and pulls back to the overview.

**Checkpoints.** Mission 1 remembers three places: the start of the night shift, when you are locked in Subject G's room, and the staff lobby after the chase (when your phone rings). Continue starts there. Getting into the helicopter marks the mission as done. The progress is the save file `Saved/SaveGames/Progress.sav` (delete it to see the map as on a first start); the settings are `Saved/SaveGames/Settings.sav` (graphics settings are also in Unreal's own `GameUserSettings.ini`).

**Adding a place or a mission later.** The places on the map, the missions and their checkpoints are one list in C++: `Source/SecretOfGrifinik/GrifinikWorldData.cpp`. A place has a position on the map (north and east, from -1 to 1) and a name; a checkpoint has a title, a place and a start code that the mission's StoryDirector understands. A new place stays hidden until a mission reaches a checkpoint there. In a mission's Blueprints, call **Reach Checkpoint** (category Grifinik) when the player gets to a checkpoint and **Mark Mission Complete** at the end; **Get Requested Start** tells the mission where Continue wants it to start (0 when it was opened directly).

## Project layout

| Folder | What's inside |
|---|---|
| `Content/Breakout` | Everything for Mission 1: Blueprints, input, materials, the level |
| `Content/Menu` | The main menu: the map level `L_MainMenu` and its materials (made by `Scripts/build_menu.py`) |
| `Content/FirstPerson`, `Content/Variant_Horror`, … | Epic's First Person template. The player builds on its Horror character (sprint and stamina) |
| `Scripts` | Python scripts that build Mission 1 and the menu and test them automatically (see `Scripts/README.md`) |
| `Source/SecretOfGrifinik` | The game's C++ module: the map menu, the pause menu, Settings and the progress save (Mission 1 gameplay is in Blueprints) |

## C++

This is a C++ project, so Unreal needs Visual Studio 2022 to build it.

- To work on the code, open **`SecretOfGrifinik.sln`** in Visual Studio. If the file is missing, right-click `SecretOfGrifinik.uproject` and choose **Generate Visual Studio project files**.
- The compiled files (`Binaries/`) are not stored in Git. After a fresh `git clone`, Unreal says some modules are missing and asks whether to rebuild them. Click **Yes**; it takes about a minute.
- To build from PowerShell without opening Visual Studio, run this in the project folder:

  ```powershell
  & "$(.\Scripts\find_engine.ps1)\Engine\Build\BatchFiles\Build.bat" SecretOfGrifinikEditor Win64 Development "-Project=$PWD\SecretOfGrifinik.uproject" -WaitMutex
  ```

What the C++ does (all in `Source/SecretOfGrifinik`):

| Files | What it is |
|---|---|
| `GrifinikWorldData` | The list of places on the map, missions and checkpoints |
| `GrifinikProgress` | The progress save (`Progress.sav`) and the Blueprint nodes Reach Checkpoint, Mark Mission Complete, Get Requested Start |
| `GrifinikWorldMap` | The map actor: makes the land, the sea, the fog of war and the markers when the menu starts (no models or textures) |
| `GrifinikMenuGameMode` | The menu level's game mode: the camera above the map, the flights for Continue and New Game, the location card |
| `GrifinikMenuWidget` | The menu on the left, the Settings page and the "Are you sure?" questions (also used for the pause menu) |
| `GrifinikSettings` | Settings (`Settings.sav`), and the look modifier that applies mouse sensitivity and invert Y |
| `GrifinikEscort` | Mission 2: the soldiers and you walk in one line (how far you can step out of it, and how the two keep their distance) |
| `GrifinikBoarding` | Mission 2: your squad climbs into the helicopter, one after the other, and sits down |
| `GrifinikPause` | The pause menu in every mission (P), and the fade in when a mission opens from the map |
| `GrifinikTestLibrary` | Helpers for the automatic play tests |

Big files (.uasset, .umap, images, sounds, models) are stored with **Git LFS**.

See `CREDITS.md` for SCP Foundation licensing: SCP-682 is by Dr Gears and Epic Phail Spy, CC BY-SA 3.0.
