# The Watchers' armoured truck (Mission 3)

The Watchers are the purple and yellow enemy faction; "Enemy" in the file names means them.

Six wheels, slanted light "eyes", a ram with spikes for pushing cars away, a turret with two guns, a back that opens and
an inside with two benches. It closes the avenue after the school. First shown to Alex on 2026-12-31.

| File in `v1/` | Triangles | Where it goes (Unreal, cm, from the body's origin) |
|---|---|---|
| `SM_EnemyTruck_Body.fbx` | 49,084 | the origin is on the ground, nose +X; brings 14 simple collision boxes that leave the back open |
| `SM_EnemyTruck_Wheel.fbx` | 7,512 | one wheel for six places: X 285, -152 or -306, Z 64, left Y -124, right Y 124 with yaw 180; radius 64; the front ones steer |
| `SM_EnemyTruck_DoorL.fbx`, `_DoorR.fbx` | 928 each | (-409.5, -84, 226) and (-409.5, 84, 226); open = yaw 115 and -115 |
| `SM_EnemyTruck_Turret.fbx` | 2,960 | (-72, 0, 330.5), turns round Z |
| `SM_EnemyTruck_Gun.fbx` | 3,348 | (-68, 0, 368) on the turret, goes up and down round Y |
| `EnemyTruck_*.png` | | one set for all parts, BaseColor, Normal (OpenGL: flip green), Roughness, Metallic, Emissive, AO |
| `EnemyTruck.blend` | | everything in place (one wheel) |

The floor inside is at Z 164, the ceiling at 302: people sit or stoop there. The scripts are in `../EnemyHeli/scripts`:
`truck.py` the shape, `ktex.py` the paint, `klook.py` the pictures, `vexp.py truck FOLDER` these files.

Import for all three vehicles: `.\Scripts\run_build.ps1 import_watchers_vehicles -WithRHI -Offscreen`. This one was imported into
Unreal 5.9 on 2027-01-01 without errors (`/Game/Vehicles/EnemyTruck`); it stands in no level yet.
