# Build scripts – Mission 1 "The Breakout", Mission 2 "The Assignment" and the main menu

These Python scripts build the missions and the main menu (the map) inside the Unreal Editor. They are only for **building**.
The game itself is plain Blueprints and C++ plus the levels, so you don't need the scripts to play or to edit by hand.

| Script | What it builds |
|---|---|
| `build_fx.py` | `Content/Breakout/FX/NS_ArmyAura` (the particle aura of Grifinik's army, with the colour parameter `AuraColor`) and the placeholder sounds in `Content/Breakout/Audio`. It never deletes anything: it only adds what is missing (so real sounds you imported over a placeholder are kept), and the other scripts never touch these two folders |
| `import_env.py` | The art of the levels made in Blender (`ArtSource/Env`, `ArtSource/Items`) into `Content/Art/Env`: surfaces for walls and floors, furniture, doors, lamps, pipes, the platform, the city, weapons and small items. Run it once before the build scripts. Parts of it: `-Phase textures`, `materials`, `props` or `items` |
| `env_art.py` | Not run by itself: `build_breakout`, `build_offshore` and `build_gameplay` use it to put that art onto the gray boxes (what goes where is in `ArtSource/Env/placement.json`, see `ArtSource/Env/IMPORT.md`). The boxes keep their place and collision; without the imported art everything stays the gray box |
| `mood.py` | The look of Missions 1 and 2 (January 2027): fog that catches the light, wet floors with puddles, storm sky, rain that splashes, dust, turning alarm lamps, glow and colours. `-Phase materials -WithRHI` makes its materials (once); `build_breakout` and `build_offshore` put it on at their end, and `-Phase breakout,offshore` puts it onto the saved levels without building them again. All numbers are in `LOOK` at its top. Mission 3 has no rain and is not touched |
| `import_characters.py` | The realistic characters made in Blender (`ArtSource/<Name>/v2`) into `Content/Characters/People`: the meshes on the mannequin's skeleton, their textures, materials and levels of detail; and SCP-682 with its own skeleton and animations into `Content/Characters/SCP682` (`-Phase SCP682` for only that). Run it before `build_gameplay`, and again only when the models change. Which group of characters wears which body: `PEOPLE` in `bo_lib.py`. Without the imported bodies the missions show the tinted mannequins again |
| `build_gameplay.py` | Everything in `Content/Breakout/Blueprints`, `Content/Breakout/Input` and `Content/Breakout/Materials`: the player, HUD/subtitles, doors, keycards, talk points, lockers and cover spots (hiding places), story triggers, the story characters, SCP-682 and the Story Director |
| `build_breakout.py` | The graybox level `Content/Breakout/Maps/L_Breakout`: the west part, the big facility (built from a grid of 400 cm cells; around the route a maze of corridors and 63 more rooms with graybox furniture, signs and doors; it checks that every room can be reached), lights, signs, the route of Grifinik and the girl with about 35 dead guards along it, the hiding spots along that route (it checks that there is always one within 7.5 m), 17 more dead guards out in the rest of the facility, the invisible walls that close the other sections while you follow them (`build_gates`: the north ring, the east wing, the lower level; it checks that none is near the route), all gameplay actors and the Director wiring |
| `test_breakout.py` | Automatic play test: starts Play-In-Editor and plays the mission three times with a "robot player" (once answering the phone, once ignoring it, once as a later playthrough that skips the girl's conversation). It deletes the save file first, talks to the girl once and picks her questions (and once lets the time run out). It sneaks after Grifinik and the girl on the girl's trail, looking around for the dead (checking that each body glows about 2 s after it was seen and is gone about 3.5 s after, that the girl walks beside Grifinik and that they never stand waiting where you could see them), walks into an invisible wall, comes too close once and gets ahead of them once (and runs into cover, without a teleport), gets lost once (and hears from which side the girl's voice comes), tries four doors of the new rooms, walks up to the slumped guard and takes his pistol, opens the notebook, picks up a thing in a room and fills its pockets, sneaks up to the corner for the 682 scene, refuses to shoot the girl and shoots 682 once, runs through the holding cells while 682 smashes the walls, grabs the backup keycard, checks the near miss, the cave-in (both ways out of the lobby blocked), the walk out of the elevator and the helicopter outside, and checks the animations and the colours of Grifinik's armour. Writes PASS/FAIL to `Saved/test_breakout_report.txt` |
| `build_offshore.py` | Mission 2 under `Content/Offshore`: its Blueprints (`BP_OffshoreDirector` the mission script, `BP_OffshoreHeli` a helicopter with an open cabin, `BP_RangeTarget` pop-up targets, `BP_Rain`), its materials (the elite soldiers', the General's and the squad's colours) and the level `Content/Offshore/Maps/L_Offshore`: the platform at night in a storm (helipad, deck with containers, a fenced training area, the tower with the elevator, the hangar), and inside it the corridor, the command hall with its big window onto the sea, the armory and the firing range. Also the cliffhanger after Mission 2, the small level `Content/Offshore/Maps/L_CityTeaser` (`BP_CityTeaser`): the edge of the abandoned city in daylight, the helicopter landed, the squad jumping out, an explosion far up the street, rifles up at something in the dust, cut to black, TO BE CONTINUED, back to the map. It uses Mission 1's player, HUD, doors, pickups, talk points, soldiers and sounds. Four phases: `assets`, `graphs`, `level`, `teaser` |
| `test_offshore.py` | Automatic play test of Mission 2 in its own window: the whole mission once as if you answered the phone in Mission 1 (the landing, the escort across the deck and down the elevator, the command hall and the conversation with two picked questions and one left to the timer, the hand on your shoulder and the red glow, the armory and that you can't leave it half-dressed, the gear in the notebook, the firing range, the hangar and meeting all six of the squad (each with a rifle slung on the back), the squad walking ahead of you to the helicopter and waiting there, boarding, the end card and the map), once as if you refused (read from the save: the colder soldiers, the rifle behind you), and from each Debug Start. Writes `Saved/test_offshore_report.txt` and screenshots to `Saved/Screenshots/Mission2` |
| `build_menu.py` | The main menu: the materials of the map in `Content/Menu/Materials` (land with contour lines and a grid, sea, fog, markers, the dotted line) and the level `Content/Menu/Maps/L_MainMenu` (the map actor, a low evening sun, the post process look, the menu's game mode). It also adds the mouse sensitivity / invert Y modifier to the look actions in `Content/Input/Actions`. The map itself (its shape, the fog, the camera flights, the menu) is C++, see `Source/SecretOfGrifinik` |
| `test_menu.py` | Automatic play test of the menu: starts Play-In-Editor in a big window (1920 x 1080 asked) and plays a first start, New Game, Settings (also that motion blur goes off and on at once, everywhere, and is remembered), the pause menu and Back to the map, Continue from each checkpoint (Esc and skipping the card), the end of Mission 1 (the map shows the flight to the offshore platform and stays there until you choose; Main menu, Esc, or Continue, which opens Mission 2; Back to the map from Mission 2, Continue from its armory), the end of Mission 2 (the flight to the abandoned city, the dive into the teaser there and everything in it, back to the map with To be continued, Continue plays it again) and New Game over a save, and checks that places you have not been to never show on the map. After every level opened from the map it checks that the keyboard and the mouse are the game's again, and that holding W walks. Writes PASS/FAIL to `Saved/test_menu_report.txt` and screenshots to `Saved/Screenshots/Menu`. Your own save files are put aside while it runs and brought back afterwards. Leave the PC alone while it runs (about 18 minutes): the game window takes the keyboard and mouse |
| `test_people.py` | Short play test (about a minute per part): a robot player runs into every kind of person from three sides, walks through doorways where somebody stands, stands in people's way, and goes to the helicopter with the squad: walking, running ahead, standing in the hangar's big door, and leaving as the last one (nobody may walk into a wall). `aim1` and `aim2` measure how much the gun moves while you aim (scared in Mission 1, calm in Mission 2). `line` walks the whole way between the two soldiers in Mission 2 and tries to run off to every side (`line_refused`: you did not pick up the phone; about four minutes each). `-Phase mission1`, `mission2`, `squad`, `line`, `line_refused`, `aim1`, `aim2` or `no_pistol` (you left the dead guard's pistol in Mission 1: nobody takes one from you) |
| `city_plan.py` | Mission 3's abandoned city as plain numbers: every gray box, light and the robots' ways, made from the approved map (`Docs/Mission3/city.json`): the floor plans of the ten buildings stand wherever the map puts them, the houses between are closed shells, and the things in the way of the chase place themselves until it takes about three minutes. Runs without Unreal in a second (`python Scripts/city_plan.py`): a pretend player walks every way and says where they would get stuck |
| `build_city.py` | Places those boxes in `Content/City/Maps/L_City` (gray, only collision: no story, no enemies, no art yet). `BP_CityBarrier` closes the avenue and two streets when you have been on floor 2 of the school: then the way leads through the hospital. The first time it needs `-WithRHI -Offscreen` for its material |
| `test_city.py` | Robots walk the gray city: about 45 at the same time through every street, room and stair, then the real player runs the chase and its time is measured, goes up in the school and walks through the hospital to the square (`-Phase all`, about 7 minutes; or `chase`, `school`, `houses`, `streets`, several with commas) |
| `test_city_crowd.py` | Measures the pictures per second in the gray city with 30 soldiers (`-WithRHI -Offscreen`); the level is not changed |
| `play_city.ps1` | Starts the gray city as the game, to walk through it on your own (Shift sprints without a limit) |
| `patch_blueprints.py` | Brings the saved Blueprints up to date without deleting them: the real weapons, the key card, the walk-in locker, SCP-682's model and animations, Grifinik's real armour (the graphs it changes: `patch_blueprints_graphs.md`) |
| `preview_levels.py` | Takes pictures of every area of both missions and the city from fixed spots, without a window, into `Saved/Screenshots/Levels` (`-Phase breakout`, `alarm`, `offshore` or `teaser` for only one group) |
| `bo_lib.py` | Shared helpers |
| `check.py` | Looks for the mistakes that came back again and again: swapped colours, clashing C++ names, missing files, furniture without its models, things in the way, throwaway files, models nobody measured. Runs without Unreal in ten seconds, by itself before every commit and on GitHub (`--list` explains every check; `check_accepted.json` holds what is meant to be so; `check_imports.py` and `git_hook.sh` belong to it) |
| `check_level.py` | Part of `check.py`: builds both missions, the teaser and the city without Unreal and finds things and guns that hang in the air, people who stand in a wall and people who walk through one. `check_shapes.json` has the measured size of every model (`--sizes` after a model changed) |
| `watchman.py` | Looks at everybody in the level during every play test: nobody sticks in a wall, walks through one, hangs in the air or sinks into the floor, and every gun is in a hand or on a back. `test_watchman.py` tries him out with mistakes made on purpose |
| `check_models.py` | Measures the characters and monsters while they move: clothes through clothes, holes, limbs through each other, hair through clothes. A model may not get worse than its numbers in `check_models.json`. Needs Blender as a Python module (not the PC's Unreal) |
| `check_pc.ps1` | Is the PC ready? Game or editor open, too little memory, placeholders, commits that nobody uploaded. `run_build.ps1` asks it before every step; `-Build` before compiling the C++ code |
| `fbx_info.py` | Used by `import_env`: reads from an FBX file how big its mesh really is (some of them carry an extra scale of 100, which the import takes out again) |
| `rebuild_all.ps1` | Builds everything below in the right order, checks each step's report and stops at the first problem (`-From <step>` goes on from there, `-Tests` adds the play tests, `-List` shows the steps) |
| `find_engine.ps1` | Finds the Unreal Engine version named in `SecretOfGrifinik.uproject` on this PC, for the two scripts that start it (or give them the folder with `-Engine`) |
| `run_build.ps1` | Starts the editor without a window, runs one script, then closes the editor (`-WithRHI` lets it draw: the menu test needs that for its window and screenshots) |

## How to rebuild

**Close the Unreal Editor first.** The level scripts delete the old levels and make them again.

**Unreal 5.9:** the Blueprints of both missions were made by `build_gameplay` and the first two phases of `build_offshore`
in Unreal 5.8. Those steps delete the Blueprints and write every graph as text, and 5.9 has another text language for graphs, so
they refuse to run there. The saved Blueprints in Git work in 5.9; change them in the editor or with `patch_blueprints`.

Everything at once (on a new PC, or after bigger changes; see also [Docs/NEW_PC.md](../Docs/NEW_PC.md)):

```powershell
cd "$HOME\Documents\Unreal Projects\SecretOfGrifinik"
.\Scripts\rebuild_all.ps1
```

Or step by step:

```powershell
.\Scripts\run_build.ps1 import_env -TimeoutSec 7200          # only when the art of the levels changed
.\Scripts\run_build.ps1 import_characters -TimeoutSec 7200   # only when the character models changed
.\Scripts\run_build.ps1 patch_blueprints
.\Scripts\run_build.ps1 build_offshore -Phase rain
.\Scripts\run_build.ps1 build_breakout
.\Scripts\run_build.ps1 test_breakout -TimeoutSec 7200       # optional: plays the mission three times and checks every story beat
.\Scripts\run_build.ps1 build_offshore -Phase level
.\Scripts\run_build.ps1 build_offshore -Phase teaser
.\Scripts\run_build.ps1 test_offshore -WithRHI -Offscreen -TimeoutSec 7200   # optional: plays Mission 2
.\Scripts\run_build.ps1 build_menu -WithRHI -Offscreen
.\Scripts\run_build.ps1 test_menu -WithRHI -Offscreen -TimeoutSec 7200       # optional: plays the menu
.\Scripts\run_build.ps1 test_people -Phase mission1 -TimeoutSec 400       # optional: nobody can be walked through, nobody blocks you (also mission2, squad, line, line_refused, hand_over, hand_over_refused, climb, aim1, aim2, no_pistol)
.\Scripts\run_build.ps1 preview_levels -WithRHI -Offscreen -TimeoutSec 7200  # optional: pictures of every area
```

`build_menu` does not touch `Content/Breakout`, so it can run on its own any time (it only needs the C++ to be built).

`build_fx` only needs to run once (and again only if you delete the aura or the sounds, or when a new placeholder sound is added).
To make it overwrite the existing placeholder sounds too, set `$env:BREAKOUT_FX_REIMPORT = "1"` before running it. It needs the
**NiagaraToolsets** plugin, which is switched on in `SecretOfGrifinik.uproject` (it ships with the engine, editor only).

If PowerShell says *"running scripts is disabled on this system"*, start each line with
`powershell -ExecutionPolicy Bypass -File` instead of `.\`, for example:

```powershell
powershell -ExecutionPolicy Bypass -File .\Scripts\run_build.ps1 build_breakout
```

Always run them in this order. The levels use the Blueprints, so whenever you update the Blueprints, rebuild the levels afterwards too.
Each script writes a report to `Saved/patch_blueprints_report.txt`, `Saved/build_breakout_report.txt`, `Saved/build_offshore_report.txt` or `Saved/build_menu_report.txt`. It should say `ERRORS (0)`.
The play tests write `Saved/test_breakout_report.txt`, `Saved/test_offshore_report.txt` and `Saved/test_menu_report.txt`. They should say `PASSED n / n` (the mission test also lists every subtitle with the game time it appeared).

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

### Mission 2

Mission 2's lines, the villain's title (`VILLAIN`, now "General": he never says his real name), his questions
(`QUESTIONS`), the squad (`SQUAD_PEOPLE`), the gear on the armory counter (`GEAR`), the teaser's lines and layout
(`TEASER_...`) and the layout numbers are at the top of `build_offshore.py`. Select **OffshoreDirector** in `L_Offshore` to try parts
of it: **Debug Start** 1 starts at the command hall's door, 2 at the armory, 3 outside the hangar with your gear, 4 on the
flight deck with your squad ahead of you. **Phone Override** 1 plays it as if you answered the phone in Mission 1, 2 as if
you refused (0 uses what Mission 1 saved). Set both back to 0 before you save the level. Its checkpoints are the helipad,
the command hall, the armory, the hangar and the flight deck.

The teaser is not a checkpoint and changes no progress: the map opens it after the flight to the abandoned city (and
Continue opens it again while the story ends there; the mission data's `EndTeaserMap` in `GrifinikWorldData.cpp`).
Open `L_CityTeaser` and press Play to watch it on its own (it goes to the map at the end).

The gameplay script runs as two separate editor starts, `assets` and then `graphs`. The second start can then see the Blueprints the first one created.

## Important: hand edits get overwritten

Rebuilding replaces everything in `Content/Breakout` except `FX` and `Audio` (and `build_offshore` everything in `Content/Offshore`). When you start polishing by hand (real meshes, sounds, lighting), stop running the scripts for the part you edit, or copy the asset to another folder first.

## How the graphs are written

The Blueprint logic is written with Epic's **EditorToolset** plugin (it ships with the engine since UE 5.8, under Experimental). It turns a small text language into real Blueprint nodes, so you can open every Blueprint and read or change its graphs like any other Blueprint.
