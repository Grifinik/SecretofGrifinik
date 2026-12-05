# The Secret of Grifinik

A first-person, story-driven game made in Unreal Engine 5.8.

## Mission 1 – The Breakout (graybox)

You work the night shift in an SCP facility. Grifinik breaks in, frees a mysterious girl (Subject G) and SCP-682, and lets you live.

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
| E | Interact: pick up keycards, open doors, answer the phone |
| Q | Ignore the phone |

### Walkthrough

1. **Hub**: a Foundation guard gives you your **Level 2 keycard**. Follow him. He waits if you fall behind, and doors that aren't on the way stay locked.
2. At the orange **security door**, use your card (**E**).
3. The guard takes you to **Observation B**. Go to the glass and look at the girl.
4. Go into **Subject G**'s room. The guard locks the door behind you, then the alarm goes off. You are locked in with her for about a minute.
5. Four guards burst in. This is a cutscene: you can't move, and you stand between them and the girl. Grifinik appears.
6. Take the dead guard's **Level 3 keycard** and leave. Behind you, the dead guards get up and follow Grifinik.
7. **SCP-682** breaks out. Sprint, or hide in a locker (the room on the left has lockers). If it catches you, you wake up back in the corridor.
8. In the **Exit Hall** the phone rings. Press **E** to answer or **Q** to ignore it.
9. Open the green **exit door** with the Level 3 keycard.

### Changing the story text or the speeds

All the dialogue lines, and the walk, crouch and escort speeds, are at the top of `Scripts/build_gameplay.py`. Edit them, then rebuild (see `Scripts/README.md`).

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

See `CREDITS.md` for SCP Foundation licensing (SCP-682 is CC BY-SA 3.0).
