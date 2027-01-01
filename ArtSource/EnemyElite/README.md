# The Watchers' elite soldier (Mission 3)

The commander's guards, four of them. Same family as the soldier (`../Enemy`), but clearly somebody else: a gold mask with
four eyes, a high collar, layered shoulders with spikes, gold lines on every plate, the Watchers' sign (two slanted eyes in
a shield) on the chest, collar, shoulders and thighs, a cloth banner in front, and a bigger gun. Alex said yes to his look on
2026-12-31.

| File | What |
|---|---|
| `v2/SKM_EnemyElite_v2.fbx` | the body on the mannequin's skeleton (88 bones, body scale 1), 65,000 triangles, one material |
| `v2/EnemyElite_*.png` | his textures (BaseColor and Normal 4096, the others 2048; Normal is OpenGL like the others) |
| `v2/SM_EnemyElite_Rifle.fbx` | his gun, 14,600 triangles, a material of its own; origin, direction (muzzle +X) and both hand places are the same as `SM_Enemy_Rifle`, it is only longer (101 cm) |
| `v2/EnemyEliteRifle_*.png` | the gun's textures (2048) |
| `v2/EnemyElite_v2.blend` | both together |

Not the same as `../Elite`, which is the elite of the General's side.

On the PC: `run_build.ps1 import_characters` with `-Phase EnemyElite -WithRHI -Offscreen`. Imported into Unreal 5.9
on 2027-01-01 without errors, this repaired version too. The scripts are in
`../Enemy/scripts` (start them with `ELITE=1`).

Fixed on 1 January 2027 after the first look in Unreal: while he aims, holes showed at the armpits, the waist and the collar (triangles
that are hidden while he stands had been left out), and the sleeve's folds at the elbow turned into steps. Now everything stays in, there
is a cloth tube under the vest and the sleeve is smooth at the elbow. `Enemy/scripts/elbow.py` draws that place. Import him again.
