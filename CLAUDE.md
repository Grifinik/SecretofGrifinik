# Working on this game

**Before the first change in a new clone** run `python3 Scripts/check.py` once. It takes about ten seconds, and from then on
git starts it before every commit. It looks for the mistakes that came back again and again here (`--list` says which, and
what happened). It says STOP: mend it, don't go round it (no `--no-verify`, no check left out). What is meant to be so goes
into `Scripts/check_accepted.json` with its reason. GitHub runs the same checks after every upload.

- **A character, a monster or a pose changed (`ArtSource/Anims/*.json`)?** `check_models.py` measures it while it moves (clothes
  through clothes, holes, legs through legs, hair through clothes, hands and arms through the own body). Its first lines say how to
  get Blender for it; `--pictures` draws what it found. Commit `Scripts/check_models.json` with the model or the pose.
- **Something placed in a level, or a model changed?** `check_level.py` (part of `check.py`) builds every level without Unreal
  and finds what hangs in the air, who stands in a wall and who walks through one. A new or changed `SM_` model: `--sizes`
  (its text says how). In the game `watchman.py` looks at everybody during every play test: the lines "watchman: ..." in its report.
  A new play test needs his two lines too.
- **On the PC** `run_build.ps1` asks `check_pc.ps1` first (game open, memory, placeholders, work that nobody uploaded).
  Before compiling the C++ code: `.\Scripts\check_pc.ps1 -Build`.
- **A mistake came back that no check found?** Add a check for it in the same commit as the repair, and try it on the broken version.

## What no script can check

- **The test robots play too well.** Play like a person too: run backwards, walk in circles, stop in the middle, hide at the
  wrong moment, leave things lying, start the mission from the menu. Most mistakes that were found by playing came from there.
- **Look at a model in the game's light,** not only in Blender: there gloves turned pale, black armour looked like copper, hair
  shone and a face was too bright. And look at it while it moves, from the sides and from behind.
- **Say what you saw, not what should be.** "Works" means: played or measured after the last change.
- **The saved Blueprints are the source** (5.9 can't run `build_gameplay.py`). A correction in that script changes nothing in
  the game: it also needs a step in `patch_blueprints.py`.
- **Upload the work the same day** to a `claude/` branch. `main` only when the owner says so.
