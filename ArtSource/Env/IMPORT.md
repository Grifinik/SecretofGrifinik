# Putting the art into the levels: `placement.json`

`placement.json` is the finished answer to "what goes where"; the build scripts only have to follow it. It was worked out
from the levels themselves (`Tools/`), with the same actor labels the build scripts use. No regular expressions, no facing
rules needed any more. `props_*.json` keep the background data (atlas, size, collision, glass, notes).

**The scripts are written:** `Scripts/import_env.py` imports everything (run it first, once), `Scripts/env_art.py` dresses a
finished level (`build_breakout.py` and `build_offshore.py` call it before saving) and puts the real weapons and items on
their components (`build_gameplay.py`). They were only tried on a stand-in editor in the cloud, never in Unreal: read the
reports, look at the pictures, fix there what is wrong. Without the imported art everything stays the gray box.

One block per level: `breakout` (Mission 1), `offshore` (Mission 2), `city` (its teaser).

| key | meaning |
|---|---|
| `tiles` | material slot of the gray box -> `{"tile": T_Tile_ name, "tint"?}`: use an `M_EnvTile` instance (world position) instead of the flat colour |
| `tile_by_label` | the same for single actors, by label (wins over the slot) |
| `boxes` | actor label -> `{"m": mesh (SM_Env_<m>), "yaw": final yaw of the actor, "swap"?: swap its X and Y scale, "tint"?: [r,g,b] linear}`: set this static mesh on the SAME actor; location, Z scale, roll/pitch, collision box, hidden state and movement stay |
| `hide` | actor labels whose mesh is made invisible (collision stays) because another piece shows them |
| `extras` | new pieces without collision: `{"m","loc","rot":[roll,pitch,yaw],"scale","group"}`. Real size in cm. Many are repeats: use one actor per mesh and group with a (hierarchical) instanced static mesh component |
| `solid` | invisible boxes that only block, for furniture without a gameplay box: `{"loc": middle, "yaw", "size": [x,y,z] in cm}` |
| `decals` | `{"t": T_Decal_ name, "face": floor/wall/ceiling, "loc", "yaw", "size":[w,h]}`: decal projected onto that face; at `wall`, yaw 0 = the wall is on the -Y side and the decal is seen from +Y. Use a fade-out screen size |

- `actor_decals`: actor label -> `{"t","yaw","size"}`: the flat blood boxes become floor decals on the SAME actor, because the
  game moves them under the body and shows them later.
- Decals are drawn as instanced thin quads (`SM_DecalQuad`) with a decal material (mesh decals). If they do not show up
  that way, use decal actors instead.
- Groups `LampsGlow` (goes off with the main lights: add the actor to the director's MainLights) and `AlarmLampsGlow`
  (shown with the alarm: add it to AlarmLights).
- Door panels: `SM_Env_DoorPanel` replaces the cube of BP_Door's DoorMesh (same scale 2.0, 0.1, 3.0).
- `tint` on the container and the marker: only where the BC texture's alpha is 1 (alpha = paint mask).
- Meshes with collision `round`: simple cylinder collision like before; everything else a plain box, never complex.
- A label that is missing in the level: skip it silently. A box that is not in the list keeps its old look.
- After a change in a level script: run `Tools/mock.py` + `Tools/mockz.py`, then `Tools/placement.py` again.
- Small details (signs, painted lines, posters, notice boards, clocks, stains): `Tools/ex_detail.py`, called by
  `placement.py`. Its prints are drawn by `Tools/decals2.py`, its things are the atlas `Walls` (`Env_Walls.blend`).
- `materials`: actor label -> a material of its own. The hall's window wears `M_SeaWindow`: the night sea is a picture
  (`Backdrop/T_SeaNight_BC`, drawn by `Tools/seaview.py`) that hangs on the direction you look in, with rain on the glass
  (`T_GlassRain_D`). `Glow` = how bright, `RainBend` = how strong the drops are. `MPC_Weather.SeaFlash` = 1 makes the sea
  white for a flash of lightning.
- An `m` that starts with `SM_` (such as `SM_Mug`) is a full mesh name from `ArtSource/Items`, already real size.
- The hangar of Mission 2 (group `Hangar`): `Tools/hangar.py` puts the armoured cars, gun racks and rifle crates (atlas `Hangar`,
  `Env_Hangar.blend`) and their `solid` boxes into `placement.json`. Run it after `placement.py`. They stand where the parked
  helicopter was.
- The yard where Mission 1 ends (group `Yard`): `Tools/yard.py` puts containers, a trailer, a van, pallets, crates and weeds along its walls, and machines and plants
  into the staff lobby. Run it again after `placement.py`. It also uses pieces of Mission 3's city (`SM_City_...`, so `import_city_art.py` has to have run), and an
  entry may have a `tint` (the containers).
- The big rooms of Mission 1, the shooting range and the deck of Mission 2 (groups `Rooms`, `Range`, `Deck`; atlas `Rooms`): the models are made of numbers in
  `Tools/kit/models.py` (its sheet: `Tools/kit/sheet.py`), `Tools/rooms.py` places them. In Mission 1 it looks for free places by itself (wish lists per room at its
  top). Run it again after `placement.py` and after a change of a level, then `Scripts/check_level.py`.
- The base colour textures use alpha as a mask, never as transparency: keep every prop material opaque (glass slots aside).

# Weapons and small items: `ArtSource/Items`

Real size in cm, component scale 1. `Items/props.json` says for every mesh which box component it replaces, with location
and rotation. Short version:

- `SM_Rifle_Faction` = the `Gun` part in the hands of Elites and Villains (hide RifleGuard/Barrel/Grip/Mag).
- `SM_Rifle_Slung` + `SM_Rifle_Sling` = the slung rifle of the squad: location (-0.7, -24, 117.5), pitch 58, yaw 180, on the
  spine like the boxes before. Hide the strap while a soldier runs or sits.
- First person: `SM_Rifle_Compact` at (34, 8, -10), `SM_Pistol_Guard` (Weapon 1) and `SM_Pistol_Faction` (Weapon 2) at (34, 8, -9).
- Pick-ups: the item meshes by name (keycard, magazines, flashlight, earpiece, vest, phone, notebook, badge, photograph,
  lighter, cassette, key, memo, extinguisher, toolbox). Placed keycards: scale 1.0 to 1.3 instead of 1.8.
- Weapons atlas: cap ORM and E at 2048 on a 4 GB card.

# SCP-682: `ArtSource/SCP682`

- `SKM_SCP682.fbx` with its own skeleton, one slot `M_SCP682`; nine `A_SCP682_*.fbx` (30 fps, in place, `anims.json`).
- Faces Unreal +Y in the file: mesh component yaw -90, Z -60 (the actor's box is centred at Z 60).
- Play rate: Walk = speed / 120, Run = speed / 430 (cap about 1.9). Idle, Walk and Run loop; every other one starts and
  ends in the first Idle frame. Sniff: the snout is 278 cm in front, so stop that far from the player.
- Near miss: put it about 70 cm closer than now, so that the jaws close about 45 cm in front of the camera.
- Hide or darken with the material tint if the hide looks too bright in a lamp.
- Written ahead (never run in Unreal): `import_characters.py -Phase SCP682` imports it to `/Game/Characters/SCP682`;
  `BP_SCP682` then gets the component Beast, `BeastTick` (idle, walk or run by its real speed, turns smoothly) and
  `PlayOnce` (Sniff, Lunge, Roar, Smash, TailSwing, Hurt). The director plays them in the escape scene and the near miss.
  Smash is not used yet. Without the import the gray box stays.

# People: `ArtSource/<Name>/v2`

- `import_characters.py` also knows Grifinik (slot 1 `M_Grifinik_Mood`: visor and chest line, parameter MoodColor), the
  General and the Girl (slot 1 = hair and eyes). `PEOPLE` and `SECOND_SLOT` in `bo_lib.py`. All materials are two-sided.
- Glow strengths (`EmissiveStrength` 4, `MoodStrength` 8) are guesses: check them in the dark corridors.
