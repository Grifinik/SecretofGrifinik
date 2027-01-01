# The Watchers' soldier (Mission 3)

The Watchers are the purple and yellow enemy faction; "Enemy" in the file names means them.

Mostly purple with yellow details (Alex's choice): hood, gas mask with slanted yellow eyes, plates, long coat, two air
bottles on his back, and a rifle of his own. Alex said yes to his look on 2026-12-31.

| File | What |
|---|---|
| `v2/SKM_Enemy_v2.fbx` | the body on the mannequin's skeleton (88 bones, body scale 1), 54,000 triangles, one material |
| `v2/Enemy_*.png` | his textures (BaseColor and Normal 4096, the others 2048; Normal is OpenGL like the others) |
| `v2/SM_Enemy_Rifle.fbx` | the rifle, 8,500 triangles, a material of its own; origin and direction (muzzle +X) are the same as `SM_Rifle_Faction`, so it fits every pose and socket that holds the old rifle |
| `v2/EnemyRifle_*.png` | the rifle's textures (2048) |
| `v2/Enemy_v2.blend` | both together |

The rifle: round magazine with a yellow window, an air bottle as the stock, an electric fork under the barrel that keeps
their monsters away. The coat hangs on the pelvis and the thighs, so it follows every mannequin animation without cloth.

On the PC: `run_build.ps1 import_characters` with `-Phase Enemy -WithRHI -Offscreen`. Imported into Unreal 5.9 on
2027-01-01 without errors, this repaired version too.

`scripts/` (start them inside a folder with a `work/` folder in it): `insp.py Guard` reads the old guard's body, `mk.py`
builds the detailed plates, hood, mask and coat (`design.py`), `look.py` paints and draws them, `elow.py` makes the game
mesh, `easm.py` puts it on the bones, `etex.py` makes the textures, `eexp.py` writes everything, `gview.py` draws the game
version in a pose. `rifle/`: `rgeo.py` the shape, `rtex.py` the textures, `rlook.py` the pictures.

The same scripts make the elite (`../EnemyElite`): start them with `ELITE=1`. `rifle_big/` is his gun (`mkgeo.py` writes the
other three from `rifle/`).

Fixed on 1 January 2027 after the first look in Unreal: while he aims, holes showed at the armpits, the waist and the collar (triangles
that are hidden while he stands had been left out), and the sleeve's folds at the elbow turned into steps. Now everything stays in, there
is a cloth tube under the vest and the sleeve is smooth at the elbow. `Enemy/scripts/elbow.py` draws that place. Import him again.
