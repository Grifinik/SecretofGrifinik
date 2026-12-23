# Putting the art into the levels: `placement.json`

`placement.json` is the finished answer to "what goes where"; the build scripts only have to follow it. It was worked out
from the levels themselves (`Tools/`), with the same actor labels the build scripts use. No regular expressions, no facing
rules needed any more. `props_*.json` keep the background data (atlas, size, collision, glass, notes).

One block per level: `breakout` (Mission 1), `offshore` (Mission 2), `city` (its teaser).

| key | meaning |
|---|---|
| `tiles` | material slot of the gray box -> `{"tile": T_Tile_ name, "tint"?}`: use an `M_EnvTile` instance (world position) instead of the flat colour |
| `tile_by_label` | the same for single actors, by label (wins over the slot) |
| `boxes` | actor label -> `{"m": mesh (SM_Env_<m>), "yaw": final yaw of the actor, "swap"?: swap its X and Y scale, "tint"?: [r,g,b] linear}`: set this static mesh on the SAME actor; location, Z scale, roll/pitch, collision box, hidden state and movement stay |
| `hide` | actor labels whose mesh is made invisible (collision stays) because another piece shows them |
| `extras` | new pieces without collision: `{"m","loc","rot":[roll,pitch,yaw],"scale","group"}`. Real size in cm. Many are repeats: use one actor per mesh and group with a (hierarchical) instanced static mesh component |
| `decals` | `{"t": T_Decal_ name, "face": floor/wall/ceiling, "loc", "yaw", "size":[w,h]}`: decal projected onto that face; at `wall`, yaw 0 = the wall is on the -Y side and the decal is seen from +Y. Use a fade-out screen size |

- Groups `LampsGlow` (goes off with the main lights: add the actor to the director's MainLights) and `AlarmLampsGlow`
  (shown with the alarm: add it to AlarmLights).
- Door panels: `SM_Env_DoorPanel` replaces the cube of BP_Door's DoorMesh (same scale 2.0, 0.1, 3.0).
- `tint` on the container and the marker: only where the BC texture's alpha is 1 (alpha = paint mask).
- Meshes with collision `round`: simple cylinder collision like before; everything else a plain box, never complex.
- A label that is missing in the level: skip it silently. A box that is not in the list keeps its old look.
- After a change in a level script: run `Tools/mock.py` + `Tools/mockz.py`, then `Tools/placement.py` again.
