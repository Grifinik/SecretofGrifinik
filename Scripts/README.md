# Build scripts – Mission 1 "The Breakout"

These Python scripts build the mission inside the Unreal Editor. They are only for **building**.
The game itself is plain Blueprints plus one level, so you don't need the scripts to play or to edit by hand.

| Script | What it builds |
|---|---|
| `build_fx.py` | `Content/Breakout/FX/NS_ArmyAura` (the particle aura of Grifinik's army, with the colour parameter `AuraColor`) and the placeholder sounds in `Content/Breakout/Audio`. It never deletes anything: it only adds what is missing (so real sounds you imported over a placeholder are kept), and the other scripts never touch these two folders |
| `build_gameplay.py` | Everything in `Content/Breakout/Blueprints`, `Content/Breakout/Input` and `Content/Breakout/Materials`: the player, HUD/subtitles, doors, keycards, talk points, lockers and cover spots (hiding places), story triggers, the story characters, SCP-682 and the Story Director |
| `build_breakout.py` | The graybox level `Content/Breakout/Maps/L_Breakout`: the west part, the big facility (built from a grid of 400 cm cells; around the route a maze of corridors and 63 more rooms with graybox furniture, signs and doors; it checks that every room can be reached), lights, signs, the route of Grifinik and the girl with about 35 dead guards along it, the hiding spots along that route (it checks that there is always one within 7.5 m), 17 more dead guards out in the rest of the facility, the invisible walls that close the other sections while you follow them (`build_gates`: the north ring, the east wing, the lower level; it checks that none is near the route), all gameplay actors and the Director wiring |
| `test_breakout.py` | Automatic play test: starts Play-In-Editor and plays the mission three times with a "robot player" (once answering the phone, once ignoring it, once as a later playthrough that skips the girl's conversation). It deletes the save file first, talks to the girl once and picks her questions (and once lets the time run out). It sneaks after Grifinik and the girl on the girl's trail, looking around for the dead (checking that each body glows about 2 s after it was seen and is gone about 3.5 s after, that the girl walks beside Grifinik and that they never stand waiting where you could see them), walks into an invisible wall, comes too close once and gets ahead of them once (and runs into cover, without a teleport), gets lost once (and hears from which side the girl's voice comes), tries four doors of the new rooms, walks up to the slumped guard and takes his pistol, opens the notebook, picks up a thing in a room and fills its pockets, sneaks up to the corner for the 682 scene, refuses to shoot the girl and shoots 682 once, runs through the holding cells while 682 smashes the walls, grabs the backup keycard, checks the near miss, the cave-in (both ways out of the lobby blocked), the walk out of the elevator and the helicopter outside, and checks the animations and the colours of Grifinik's armour. Writes PASS/FAIL to `Saved/test_breakout_report.txt` |
| `bo_lib.py` | Shared helpers |
| `run_build.ps1` | Starts the editor without a window, runs one script, then closes the editor |

## How to rebuild

**Close the Unreal Editor first.** The scripts delete the old assets and make them again.

```powershell
cd "$HOME\Documents\Unreal Projects\SecretOfGrifinik"
.\Scripts\run_build.ps1 build_fx
.\Scripts\run_build.ps1 build_gameplay -Phase assets
.\Scripts\run_build.ps1 build_gameplay -Phase graphs
.\Scripts\run_build.ps1 build_breakout
.\Scripts\run_build.ps1 test_breakout -TimeoutSec 1400   # optional: plays the mission three times and checks every story beat
```

`build_fx` only needs to run once (and again only if you delete the aura or the sounds, or when a new placeholder sound is added).
To make it overwrite the existing placeholder sounds too, set `$env:BREAKOUT_FX_REIMPORT = "1"` before running it. It needs the
**NiagaraToolsets** plugin, which is switched on in `SecretOfGrifinik.uproject` (it ships with UE 5.8, editor only).

If PowerShell says *"running scripts is disabled on this system"*, start each line with
`powershell -ExecutionPolicy Bypass -File` instead of `.\`, for example:

```powershell
powershell -ExecutionPolicy Bypass -File .\Scripts\run_build.ps1 build_gameplay -Phase assets
```

Always run them in this order. The level uses the Blueprints, so whenever you rebuild the Blueprints, rebuild the level afterwards too.
Each script writes a report to `Saved/build_gameplay_report.txt` or `Saved/build_breakout_report.txt`. It should say `ERRORS (0)`.
The play test writes `Saved/test_breakout_report.txt`. It should say `PASSED n / n`, and it also lists every subtitle with the game time it appeared.

The story text (dialogue lines), the movement speeds, the spying distances and the fear settings are at the top of `build_gameplay.py`.
The route of Grifinik and the girl is `girl_path()` in `build_breakout.py`; the dead guards are placed along it by `fallen_positions()` (the side rooms' ones from `SIDE_ROOMS`), the hiding spots by `build_hiding_spots()`.
The facility layout (which grid cells are corridors and rooms, where the doors are) is the `ZONES` list in `build_breakout.py`.

To test the end of the mission quickly, select **StoryDirector** in the level and set **Debug Start** to 1: Play then
starts at the phone call after the chase. **Debug Start** 2 starts locked in with the girl (to try her conversation).
Set it back to 0 before you save the level. To hear her conversation as a first playthrough again, delete
`Saved/SaveGames/Breakout.sav`.

The gameplay script runs as two separate editor starts, `assets` and then `graphs`. The second start can then see the Blueprints the first one created.

## Important: hand edits get overwritten

Rebuilding replaces everything in `Content/Breakout` except `FX` and `Audio`. When you start polishing by hand (real meshes, sounds, lighting), stop running the scripts for the part you edit, or copy the asset to another folder first.

## How the graphs are written

The Blueprint logic is written with Epic's **EditorToolset** plugin (it ships with UE 5.8, under Experimental). It turns a small text language into real Blueprint nodes, so you can open every Blueprint and read or change its graphs like any other Blueprint.
