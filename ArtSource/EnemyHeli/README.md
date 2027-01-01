# The Watchers' attack helicopter (Mission 3)

The Watchers are the purple and yellow enemy faction; "Enemy" in the file names means them.

Two seats, golden glass, slanted light "eyes" on the nose, a gun that turns, rockets, missiles, a fan in a ring at the
tail, the enemies' badge (a shield with two slanted eyes). Alex said yes to its look on 2026-12-31.

| File in `v1/` | Triangles | Where it goes (Unreal, cm, from the body's origin) |
|---|---|---|
| `SM_EnemyHeli_Body.fbx` | 42,212 | the origin is on the ground under the rotor, nose +X; brings 7 simple collision boxes |
| `SM_EnemyHeli_MainRotor.fbx` | 3,370 | (0, 0, 398), turns round Z |
| `SM_EnemyHeli_TailFan.fbx` | 398 | (-812, 0, 268), turns round Y |
| `SM_EnemyHeli_Gun.fbx` | 1,856 | (372, 0, 64), turns round Z towards its target |
| `EnemyHeli_*.png` | | one set for all four parts, BaseColor, Normal (OpenGL: flip green), Roughness, Metallic, Emissive, AO |
| `EnemyHeli.blend` | | everything in place |

Slot 0 of every part is `M_EnemyHeli`; the glass of the body is a slot of its own (`M_EnemyHeli_Glass`) with the same
textures, so it can get its own shine later.

`scripts/` makes this one and the transport (`../EnemyTransport`): `kit.py` the building tools, `heli.py` / `trans.py`
the shapes, `htex.py` / `ttex.py` the textures, `hlook.py` / `tlook.py` the pictures, `ropepose.py` a soldier hanging on
the rope, `vexp.py heli|trans FOLDER` these files. Imported into Unreal 5.9 on 2027-01-01 without errors. Import: `.\Scripts\run_build.ps1 import_watchers_vehicles`.
