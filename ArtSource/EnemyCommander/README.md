# The Watchers' commander (Mission 3)

A woman between 20 and 30: purple coat with yellow edges and a red lining, worn over the shoulders with empty sleeves, white
shirt, black straps, gold chain, red tie, waistcoat, long gloves, high boots with gold tips, a pistol on the belt she never
uses. The Watchers' eyes are on her buckle. Alex said yes to the outfit on 2026-12-31 (with the tie changed to red).

**Her head is not in here yet.** The new face is made in its own thread and comes as a second mesh on the same skeleton
(`SKM_EnemyCommander_Head`). Until then the body ends at the shirt collar (z 160).

| File | What |
|---|---|
| `v2/SKM_EnemyCommander_v2.fbx` | clothes and gloves on the mannequin's skeleton (88 bones, body scale 1), 64,600 triangles, one material |
| `v2/EnemyCommander_*.png` | textures (BaseColor and Normal 4096, the others 2048; Normal is OpenGL like the others; nothing glows, Emissive is black) |
| `v2/EnemyCommander_v2.blend` | the same, on the bones |

The coat hangs from the shoulders and hips and follows the legs a little, so it needs no cloth. The arms are free under it: in
her animations keep the elbows close to the body or in front of it, an arm lifted to the side goes through the coat.

`Scripts/import_characters.py` doesn't know her yet; add her together with the head.

`scripts/`: `mk2.py` and `mk2l.py` write `body2.py` (the detailed clothes) and `look2.py` (colours and pictures) from `v1/`;
`cdec.py` makes the pieces light, `clow.py` joins them with bone weights and UVs, `casm.py`, `ctex.py`, `cexp.py` make the
skeleton, textures and files, `cgview.py` draws the game version in a pose. They need two bigger files that are not in the
repository: `w/base.pkl` and `w/human.pkl` (project files, `mission3/commander/head_kit/w`), and the soldier's scripts
(`../Enemy/scripts`) in the folder above.
