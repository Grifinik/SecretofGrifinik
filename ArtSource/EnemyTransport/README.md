# The Watchers' transport helicopter (Mission 3)

The Watchers are the purple and yellow enemy faction; "Enemy" in the file names means them.

It brings the soldiers and takes them away again: a cabin with ten seats, a sliding door on each side, four ropes. Same
family as the attack helicopter. Alex said yes to its look on 2026-12-31.

| File in `v1/` | Triangles | Where it goes (Unreal, cm, from the body's origin) |
|---|---|---|
| `SM_EnemyTransport_Body.fbx` | 39,199 | the origin is on the ground, nose +X; brings 11 simple collision boxes that leave the doors open |
| `SM_EnemyTransport_MainRotor.fbx` | 4,010 | (-20, 0, 496), turns round Z |
| `SM_EnemyTransport_TailFan.fbx` | 458 | (-1106, 0, 346), turns round Y |
| `SM_EnemyTransport_DoorL.fbx`, `_DoorR.fbx` | 380 each | (0, 0, 0) is open; move them 196 to +X to close |
| `SM_EnemyTransport_Rope.fbx` | 894 | its top is the origin, 9.6 m long; the four places: X 104 or 210, Y -191.5 or 191.5, Z 318 |
| `EnemyTransport_*.png` | | one set for all parts, BaseColor, Normal (OpenGL: flip green), Roughness, Metallic, Emissive, AO |
| `EnemyTransport.blend` | | everything in place |

The cabin floor is at Z 111.5, the door opening goes from X 62 to 252 and Z 109 to 283. The scripts are in
`../EnemyHeli/scripts`. Imported into Unreal 5.9 on 2027-01-01 without errors.
