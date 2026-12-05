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

1. **Security Office** (north side of the starting hub): take your **Level 2 keycard**.
2. Open the orange **security door** and go to **Observation B**. Look at the girl through the glass.
3. Go into **Subject G**'s room. The alarm goes off, the guards come in, and Grifinik appears.
4. Take the guard's **Level 3 keycard** and follow them east through **Wing C**. Don't look back.
5. **SCP-682** breaks out. Sprint, or hide in a locker (the room on the left has lockers). If it catches you, you wake up back in the corridor.
6. In the **Exit Hall** the phone rings. Press **E** to answer or **Q** to ignore it.
7. Open the green **exit door** with the Level 3 keycard.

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
