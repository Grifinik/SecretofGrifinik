# Mira and Ash without the helmet

For scenes in which the squad's women show their faces; with the helmet on they are `SKM_Squad_v2` like the others. Alex said
yes to both faces on 2027-01-01. Mira, the medic: tanned, brown eyes, red-brown pony tail. Ash, the sniper: 25 to 28, pale,
grey-blue eyes, short blond hair.

`v2/SKM_Mira_v2.fbx` and `../Ash/v2/SKM_Ash_v2.fbx`: the squad's body without helmet, visor, balaclava, hoses and lamps, with the
new head, one mesh on the mannequin's skeleton (88 bones). Mira 154,900 triangles, Ash 147,800.

| Slot | What |
|---|---|
| `M_Squad_v2` | the squad's body; gets `MI_Squad_Mira` / `MI_Squad_Ash`, no textures of its own |
| `M_<Name>_Hair` | hair, brows, lashes: masked, two-sided, `<Name>_Hair.png` |
| `M_<Name>_Head` | head, neck, eyes, the black shirt collar: the engine's skin, `<Name>_Head_*.png` |

On the PC: `.\Scripts\run_build.ps1 import_characters -Phase "Mira,Ash"` (the squad must be imported already). They are in no
level yet: give the skeletal mesh component of the squad member `SKM_Mira_v2` / `SKM_Ash_v2`.

How the heads are made: project files, `mission3/commander/head_v3` (`MIRA` and `ASH` in `chars.py`).
