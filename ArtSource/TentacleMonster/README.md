# The tentacle monster (Mission 3, "monster A")

Tall, a little reptile-like, no mouth (only skin), eight tentacles on its back, three of them longer, old battle marks.
Alex said yes to its look on 2026-12-30. This is the light version for the game.

| File | What |
|---|---|
| `SKM_TentacleMonster.fbx` | the body on a skeleton of its own (151 bones), 61,300 triangles, one material `M_TentacleMonster` |
| `TentacleMonster_*.png` | textures (BaseColor and Normal 4096, Normal is OpenGL like the others; Emissive = the red eyes) |
| `TentacleMonster.blend` | mesh, skeleton and material together |
| `check_poses.jpg` | standing, attacking, standing up straight: made with these files |
| `scripts/` | how it was made; the detailed meshes are in the project folder `mission3/monster/scripts` |

It stands 327 cm high at the top of the head and 383 cm with the highest tentacle; 420 cm wide and 616 cm long with everything.
Origin on the floor between the feet; in Blender it looks to -Y, in Unreal to +Y, like the other characters.

Bones: `pelvis`, `spine_01`..`04`, `neck_01`..`03`, `head`, `tail_01`..`07`, arms and hands with the mannequin's names
(four fingers: `thumb`, `index`, `middle`, `ring`), `thigh`, `calf`, `foot`, `toe`, toes `t1`..`t3`. Tentacles:
`tentacle_<a to d><number>_<l or r>`, a at the top; `a_l`, `c_l` and `b_r` are the long ones with 13 bones, the others have 10.

On the PC: `.\Scripts\run_build.ps1 import_characters -Phase TentacleMonster` (makes `/Game/Characters/TentacleMonster`).
It has not run in Unreal yet.

No animations yet. The story needs: standing, walking, running (the chase), an attack with the tentacles, running away from
the grenade, coming through the ceiling, and being cut into pieces by Grifinik's soldier.
