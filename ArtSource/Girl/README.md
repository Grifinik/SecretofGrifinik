# The girl

16 to 17 years old: a natural young face without make-up, freckles, green eyes, long brown hair; cardigan over a blouse. She is
a minor: keep her modest. Alex said yes to the new face on 2027-01-01 ("girl look good too, just that the girls hair goes throu
her jacked"); the hair lies on the jacket now.

`v2/SKM_Girl_v2.fbx` is one mesh on the mannequin's skeleton (88 bones, unchanged), 157,600 triangles:

| Slot | What | Textures |
|---|---|---|
| `M_Girl_v2` | body and clothes, as before | `Girl_BaseColor`, `_Normal`, `_Roughness`, `_Metallic`, `_AO`, `_Emissive` (the old face is still painted in them, nothing uses it) |
| `M_Girl_HairEyes` | hair, brows, lashes: masked, two-sided | `Girl_Hair_Eyes.png`, 4096 x 2048 (the eyes are no longer in it; the name stayed because the levels use it) |
| `M_Girl_Head` | head, neck, eyes: the engine's skin | `Girl_Head_*.png`; Skin = where light goes into the skin |

The long hair goes with the head at the top and with the clothes where it lies on them, so it stays on the jacket when she turns
her head or moves her arms (checked in Blender: head 40 degrees to both sides, arms hanging and lifted, and the
standing pose of the game). No scalp shows along the parting: short hair lies under the long hair there.

On the PC: `.\Scripts\run_build.ps1 import_characters -Phase Girl`. The levels need no rebuild: slots 0 and 1 kept their names.

How the head is made: project files, `mission3/commander/head_v3` (README and scripts there, `GIRL` in `chars.py`).
