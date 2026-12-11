# Build scripts – Mission 1 "The Breakout" and the main menu

These Python scripts build the mission and the main menu (the map) inside the Unreal Editor. They are only for **building**.
The game itself is plain Blueprints and C++ plus the levels, so you don't need the scripts to play or to edit by hand.

| Script | What it builds |
|---|---|
| `build_fx.py` | `Content/Breakout/FX/NS_ArmyAura` (the particle aura of Grifinik's army, with the colour parameter `AuraColor`) and the placeholder sounds in `Content/Breakout/Audio`. It never deletes anything: it only adds what is missing (so real sounds you imported over a placeholder are kept), and the other scripts never touch these two folders |
| `build_gameplay.py` | Everything in `Content/Breakout/Blueprints`, `Content/Breakout/Input` and `Content/Breakout/Materials`: the player, HUD/subtitles, doors, keycards, talk points, lockers and cover spots (hiding places), story triggers, the story characters, SCP-682 and the Story Director |
| `build_breakout.py` | The graybox level `Content/Breakout/Maps/L_Breakout`: the west part, the big facility (built from a grid of 400 cm cells; around the route a maze of corridors and 63 more rooms with graybox furniture, signs and doors; it checks that every room can be reached), lights, signs, the route of Grifinik and the girl with about 35 dead guards along it, the hiding spots along that route (it checks that there is always one within 7.5 m), 17 more dead guards out in the rest of the facility, the invisible walls that close the other sections while you follow them (`build_gates`: the north ring, the east wing, the lower level; it checks that none is near the route), all gameplay actors and the Director wiring |
| `test_breakout.py` | Automatic play test: starts Play-In-Editor and plays the mission three times with a "robot player" (once answering the phone, once ignoring it, once as a later playthrough that skips the girl's conversation). It deletes the save file first, talks to the girl once and picks her questions (and once lets the time run out). It sneaks after Grifinik and the girl on the girl's trail, looking around for the dead (checking that each body glows about 2 s after it was seen and is gone about 3.5 s after, that the girl walks beside Grifinik and that they never stand waiting where you could see them), walks into an invisible wall, comes too close once and gets ahead of them once (and runs into cover, without a teleport), gets lost once (and hears from which side the girl's voice comes), tries four doors of the new rooms, walks up to the slumped guard and takes his pistol, opens the notebook, picks up a thing in a room and fills its pockets, sneaks up to the corner for the 682 scene, refuses to shoot the girl and shoots 682 once, runs through the holding cells while 682 smashes the walls, grabs the backup keycard, checks the near miss, the cave-in (both ways out of the lobby blocked), the walk out of the elevator and the helicopter outside, and checks the animations and the colours of Grifinik's armour. Writes PASS/FAIL to `Saved/test_breakout_report.txt` |
| `build_menu.py` | The main menu: the materials of the map in `Content/Menu/Materials` (land with contour lines and a grid, sea, fog, markers, the dotted line) and the level `Content/Menu/Maps/L_MainMenu` (the map actor, a low evening sun, the post process look, the menu's game mode). It also adds the mouse sensitivity / invert Y modifier to the look actions in `Content/Input/Actions`. The map itself (its shape, the fog, the camera flights, the menu) is C++, see `Source/SecretOfGrifinik` |
| `test_menu.py` | Automatic play test of the menu: starts Play-In-Editor in a big window (1920 x 1080 asked) and plays a first start, New Game, Settings, the pause menu and Back to the map, Continue from each checkpoint (Esc and skipping the card), the end of the mission (To be continued) and New Game over a save, and checks that places you have not been to never show on the map. Writes PASS/FAIL to `Saved/test_menu_report.txt` and screenshots to `Saved/Screenshots/Menu`. Your own save files are put aside while it runs and brought back afterwards. Leave the PC alone while it runs (about 12 minutes): the game window takes the keyboard and mouse |
| `bo_lib.py` | Shared helpers |
| `run_build.ps1` | Starts the editor without a window, runs one script, then closes the editor (`-WithRHI` lets it draw: the menu test needs that for its window and screenshots) |

## How to rebuild

**Close the Unreal Editor first.** The scripts delete the old assets and make them again.

```powershell
cd "$HOME\Documents\Unreal Projects\SecretOfGrifinik"
.\Scripts\run_build.ps1 build_fx
.\Scripts\run_build.ps1 build_gameplay -Phase assets
.\Scripts\run_build.ps1 build_gameplay -Phase graphs
.\Scripts\run_build.ps1 build_breakout
.\Scripts\run_build.ps1 test_breakout -TimeoutSec 1400   # optional: plays the mission three times and checks every story beat
.\Scripts\run_build.ps1 build_menu -WithRHI
.\Scripts\run_build.ps1 test_menu -WithRHI -TimeoutSec 1500   # optional: plays the menu (a window opens for a few minutes)
```

`build_menu` does not touch `Content/Breakout`, so it can run on its own any time (it only needs the C++ to be built).

`build_fx` only needs to run once (and again only if you delete the aura or the sounds, or when a new placeholder sound is added).
To make it overwrite the existing placeholder sounds too, set `$env:BREAKOUT_FX_REIMPORT = "1"` before running it. It needs the
**NiagaraToolsets** plugin, which is switched on in `SecretOfGrifinik.uproject` (it ships with UE 5.8, editor only).

If PowerShell says *"running scripts is disabled on this system"*, start each line with
`powershell -ExecutionPolicy Bypass -File` instead of `.\`, for example:

```powershell
powershell -ExecutionPolicy Bypass -File .\Scripts\run_build.ps1 build_gameplay -Phase assets
```

Always run them in this order. The level uses the Blueprints, so whenever you rebuild the Blueprints, rebuild the level afterwards too.
Each script writes a report to `Saved/build_gameplay_report.txt`, `Saved/build_breakout_report.txt` or `Saved/build_menu_report.txt`. It should say `ERRORS (0)`.
The play tests write `Saved/test_breakout_report.txt` and `Saved/test_menu_report.txt`. They should say `PASSED n / n` (the mission test also lists every subtitle with the game time it appeared).

The story text (dialogue lines), the movement speeds, the spying distances and the fear settings are at the top of `build_gameplay.py`.
The route of Grifinik and the girl is `girl_path()` in `build_breakout.py`; the dead guards are placed along it by `fallen_positions()` (the side rooms' ones from `SIDE_ROOMS`), the hiding spots by `build_hiding_spots()`.
The facility layout (which grid cells are corridors and rooms, where the doors are) is the `ZONES` list in `build_breakout.py`.

To test the end of the mission quickly, select **StoryDirector** in the level and set **Debug Start** to 1: Play then
starts at the phone call after the chase. **Debug Start** 2 starts locked in with the girl (to try her conversation).
Set it back to 0 before you save the level. To hear her conversation as a first playthrough again, delete
`Saved/SaveGames/Breakout.sav`.

The mission's checkpoints for the map are in `build_gameplay.py` too (search for `ReachCheckpoint`): the Director calls
**Reach Checkpoint** at the start of the night shift, when you are locked in the girl's room and when the phone rings after
the chase, and **Mark Mission Complete** at the end. When Play starts, the Director uses **Debug Start** if it is not 0,
otherwise **Get Requested Start** (where Continue on the map wants the mission to start; 0 when you open the level directly).

The gameplay script runs as two separate editor starts, `assets` and then `graphs`. The second start can then see the Blueprints the first one created.

## Important: hand edits get overwritten

Rebuilding replaces everything in `Content/Breakout` except `FX` and `Audio`. When you start polishing by hand (real meshes, sounds, lighting), stop running the scripts for the part you edit, or copy the asset to another folder first.

## How the graphs are written

The Blueprint logic is written with Epic's **EditorToolset** plugin (it ships with UE 5.8, under Experimental). It turns a small text language into real Blueprint nodes, so you can open every Blueprint and read or change its graphs like any other Blueprint.
