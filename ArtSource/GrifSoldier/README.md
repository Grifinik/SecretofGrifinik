# Grifinik's soldier (Mission 3)

Black plates with orange lines, the closed helmet with sharp edges and feathers (Alex's choice), only his eyes glow blue.
His body scale in the game is **1.055**.

| File | What |
|---|---|
| `v2/SKM_GrifSoldier_v2.fbx` | the body on the mannequin's skeleton, 34,800 triangles, one material |
| `v2/SM_GrifSoldier_Sword.fbx` | the long sword, 3,200 triangles, same material; the grip is at 0, the blade points to -Y in Unreal |
| `v2/GrifSoldier_*.png` | the textures (4096; the game uses 2048), Normal is OpenGL like the others |
| `../Anims/soldier_anims.json` | the animations and the place of the sword in the hand |

| Animation | Length | What |
|---|---|---|
| A_GrifSoldier_Guard | 4 s, repeats | he stands with the sword up, breathing |
| A_GrifSoldier_Walk | 1.1 s, repeats | forward with the sword up, 109 cm/s (115 with his body scale) |
| A_GrifSoldier_Cuts | 4 s | three cuts with three steps, he moves 222 cm forward (`forward_cm`, for every frame; move the actor by it, times 1.055) |
| A_GrifSoldier_Vanish | 4 s | lowers the sword, looks at you, nods, dissolves (2.35 to 3.9 s) |

On the PC: `run_build.ps1 import_characters` with `-Phase GrifSoldier`, `make_dissolve`, then `make_story_anims` with
`-Phase A_GrifSoldier_Guard,A_GrifSoldier_Walk,A_GrifSoldier_Cuts,A_GrifSoldier_Vanish`. Imported into Unreal 5.9
on 2027-01-01 without errors, but in daylight he looked like copper instead of black. Since then the plates are much darker and
only the lines, edges and eyes glow (`scripts/tune_black.py`, runs after `bake5.py`): import him again. He can't fall with physics yet.
The light behind the blade: `light_of_the_blade_s` in the JSON says from when to when.

`scripts/`: `mk5.py` builds the detailed surface (`body5.py`, `helm4.py`), `low5.py` + `wts.py` the game mesh and the weights,
`asm5.py` puts it on the bones, `bake5.py` makes the textures, `../Anims/scripts/soldier.py` the animations, `export5.py`
writes everything, `strip.py` and `film.py` draw the check pictures and the film.
