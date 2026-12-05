# The Secret of Grifinik

A first-person, story-driven game made in Unreal Engine 5.8.

## Mission 1 – The Breakout (graybox)

You are a scared scientist on the night shift in an SCP facility. Soldiers in grey and red uniforms attack, Grifinik appears to take a mysterious girl (Subject G) away, and you sneak after the two of them through the whole facility. Grifinik breaks SCP-682 out of its chamber, and at the end soldiers are waiting for you at the top of the service elevator.

Grifinik never speaks: what he does is told in the subtitles. The girl talks to him like an old friend; he answers with gestures or silence.

Grifinik and the girl stay mysterious: the game never explains who they are. The background story (the villain, Grifinik's army and commanders, later missions) is written down in `STORY.md`; in the game it is only hinted at.

### How to open and play

1. Double-click **`SecretOfGrifinik.uproject`**. The editor opens the level **`Content/Breakout/Maps/L_Breakout`** by itself.
2. Press **Play** (the green ▶ button, or Alt+P).

### Controls

| Key | Action |
|---|---|
| W A S D | Move |
| Mouse | Look |
| Space | Jump |
| Left Shift | Sprint (uses stamina) |
| Left Ctrl or C | Crouch (hold) |
| E | Interact: talk, look at things, pick up keycards, open doors. Answers your phone while it rings |
| Q | Ignore the phone while it rings |

In cutscenes your body is locked but you can always look around with the mouse.

You are not a soldier. When something scary or loud happens, the camera jolts (a flinch), it sways a little while you are frightened, and you hear yourself breathing hard. After you are knocked down you get up slowly. This calms down again when things are quiet.

### Walkthrough (about 15–20 minutes)

1. **Hub**: a Foundation guard gives you your **Level 2 keycard**. Follow him. He waits if you fall behind, and doors that aren't on the way stay locked.
2. At the orange **security door**, use your card (**E**).
3. The guard takes you to **Observation B**. Go to the glass and look at the girl.
4. Follow the guard to her door. He sees something down the Wing C corridor, **shoves you into her room** and locks the door. His keycard falls on the floor by the door. The alarm starts; the shots outside sound muffled.
5. You are locked in with the girl for **1–2 minutes**. Press **E** on her to talk, or on the drawings, the bed and the window.
6. Four soldiers in **grey and red** (not Foundation) burst in. Cutscene: you stand between them and the girl. They hold their places (a small shift, a turn of the head). Grifinik appears and they fall. You are knocked to the floor.
7. You lie there for **about a minute** and watch: the bodies glow orange, the glow stops, and they slowly sink into Grifinik's shadow. They are now part of his army (it can summon them later).
8. **Grifinik and the girl leave without you** while you are still on the floor. You get up slowly. Take the guard's **Level 3 keycard** from the floor by the door. The Wing C door has shut behind them; the card opens it.
9. **Sneak after them** through the facility: offices, armory, research lab, server room, cafeteria, medical bay, dormitory. It takes about **5 minutes**. They walk a bit slower than you but **never wait**. Wherever Grifinik passes, the dead guards (about 35 of them) glow and slide into his shadow; he steps into the rooms to collect them. The glowing bodies and the girl's voice echoing ahead show you the way. You only hear the words when you are close behind them (about 8 m). Come too close and Grifinik stops and turns his head toward you. If you lose them for too long, the screen fades and you pick up their trail again.
10. They stop at the glass wall of the **SCP-682** chamber, and you hide at the end of the corridor and watch. Grifinik lays his hand on the glass and it shatters. SCP-682 crawls out, the girl greets it like an old friend, and then the two of them vanish. SCP-682 sniffs the air, comes over and sniffs you... and the chase starts. Sprint back down the corridor, or hide in a locker in the **staff lobby**. If it catches you, you wake up further back in the corridor and it comes for you again.
11. When it gives up, **your phone rings**. **E** = answer, **Q** = ignore.
    - **Answer**: a calm voice says soldiers are waiting in the service elevator. They are, and they are polite.
    - **Ignore**: you ride up alone, and at the top soldiers point their guns at you and take you by force.
12. Open the green **service elevator** (behind the staff lobby) with the Level 3 keycard and step in. The ending is a cutscene in the hangar at the top.

### Changing the story text or the speeds

All the dialogue lines (the girl's room, the soldiers, the walking conversation) and the walk, crouch, escort and lead speeds are at the top of `Scripts/build_gameplay.py`. So are the spying distances (how close you must be to hear them, when Grifinik notices you, when you count as lost) and the fear settings. Edit them, then rebuild (see `Scripts/README.md`).

### Grifinik's army aura

The orange particle aura is the Niagara system `Content/Breakout/FX/NS_ArmyAura`. Its colour is the user parameter **`AuraColor`**. For the villain's army, use the same system and set the colour to red: in Blueprints call **Set Aura Color** on a story actor (`BP_StoryActor`), or **Set Niagara Variable (LinearColor)** with the name `AuraColor` on any Niagara component that uses the system.

### Placeholder sounds

All sounds in `Content/Breakout/Audio` are **placeholders** generated by a script (simple beeps and noise), meant to be replaced by real sounds later: `S_Alarm_Muffled`, `S_Gunfire_Muffled`, `S_Gunshot`, `S_Phone_Ring`, `S_Glow`, `S_Shadow`, `S_Thud`, `S_Roar`, `S_Glass`, `S_Elevator_Hum`, `S_Elevator_Ding`, `S_Breath_Scared` (your heavy breathing), `S_Sniff` (SCP-682 sniffing). To replace one, import a real sound over it with the same name. The sound script no longer overwrites sounds that already exist, so your real sounds are safe when you rebuild.

The characters are placeholders too (cylinders with a sphere for a head).

## Project layout

| Folder | What's inside |
|---|---|
| `Content/Breakout` | Everything for Mission 1: Blueprints, input, materials, the level |
| `Content/FirstPerson`, `Content/Variant_Horror`, … | Epic's First Person template. The player builds on its Horror character (sprint and stamina) |
| `Scripts` | Python scripts that build Mission 1 and test it automatically (see `Scripts/README.md`) |
| `Source/SecretOfGrifinik` | The game's C++ module (empty for now; Mission 1 gameplay is in Blueprints) |

## C++

This is a C++ project, so Unreal needs Visual Studio 2022 to build it.

- To work on the code, open **`SecretOfGrifinik.sln`** in Visual Studio. If the file is missing, right-click `SecretOfGrifinik.uproject` and choose **Generate Visual Studio project files**.
- The compiled files (`Binaries/`) are not stored in Git. After a fresh `git clone`, Unreal says some modules are missing and asks whether to rebuild them. Click **Yes**; it takes about a minute.
- To build from PowerShell without opening Visual Studio, run this in the project folder:

  ```powershell
  & "C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\Build.bat" SecretOfGrifinikEditor Win64 Development "-Project=$PWD\SecretOfGrifinik.uproject" -WaitMutex
  ```

Big files (.uasset, .umap, images, sounds, models) are stored with **Git LFS**.

See `CREDITS.md` for SCP Foundation licensing: SCP-682 is by Dr Gears and Epic Phail Spy, CC BY-SA 3.0.
