# The Watchers' commander (Mission 3)

A woman between 20 and 30: purple coat with yellow edges and a red lining, worn over the shoulders with empty sleeves, white
shirt, black straps, gold chain, red tie, waistcoat, long gloves, high boots with gold tips, a pistol on the belt she never
uses. The Watchers' eyes are on her buckle. Alex said yes to the outfit on 2026-12-31 (with the tie changed to red).

**Her head** is a second mesh on the same 88 bones, `v2/SKM_EnemyCommander_Head.fbx`. Alex on 2027-01-01: "make her look rested
please other than that its good"; this is the rested version. In the game it is a second skeletal mesh component under the body's,
with the body as its leader pose. The body itself ends inside the shirt collar (z 160).

| File | What |
|---|---|
| `v2/SKM_EnemyCommander_v2.fbx` | clothes and gloves on the mannequin's skeleton (88 bones, body scale 1), 64,318 triangles, one material |
| `v2/EnemyCommander_*.png` | textures (BaseColor and Normal 4096, the others 2048; Normal is OpenGL like the others; nothing glows, Emissive is black) |
| `v2/EnemyCommander_v2.blend` | the same, on the bones |
| `v2/SKM_EnemyCommander_Head.fbx`, `v2/EnemyCommander_Head.blend` | head, neck, eyes, earrings (slot `Head`, 33,944 triangles), hair and lashes (slot `Hair`, 49,660) |
| `v2/EnemyCommander_Head_*.png` | BaseColor and Normal (OpenGL) 4096, Roughness, Metallic, Skin = where light goes into the skin |
| `v2/EnemyCommander_Hair.png` | 4096 x 2048, colour and alpha: masked, two-sided |

The coat hangs from the shoulders and hips and follows the legs a little, so it needs no cloth. The arms are free under it: in
her animations keep the elbows close to the body or in front of it, an arm lifted to the side goes through the coat.

On the PC: `.\Scripts\run_build.ps1 import_characters -Phase EnemyCommander` (body and head; `-Phase head_EnemyCommander` = only
the head). She has no animations of her own yet and is in no level.

How the head is made: project files, `mission3/commander/head_v3` (README and scripts there).

`scripts/`: `mk2.py` and `mk2l.py` write `body2.py` (the detailed clothes) and `look2.py` (colours and pictures) from `v1/`;
`cdec.py` makes the pieces light, `clow.py` joins them with bone weights and UVs (`low.npz`, keep a copy as
`low_before_shoulder.npz`), `cfix.py` keeps the white shirt under the coat on the shoulders and closes the coat around the
collar (`cpoke.py` measures it pose by pose), `casm.py`, `ctex.py`, `cexp.py` make the skeleton, textures and files, `cgview.py` draws the game version in a pose. They need two bigger files that are not in the
repository: `w/base.pkl` and `w/human.pkl` (project files, `mission3/commander/head_kit/w`), and the soldier's scripts
(`../Enemy/scripts`) in the folder above.
