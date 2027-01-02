# The tentacle monster (Mission 3, "monster A")

Tall, a little reptile-like, no mouth (only skin), eight tentacles on its back, three of them longer, old battle marks.
Alex said yes to its look on 2026-12-30. On 2027-01-01 he asked for more muscle on the legs ("like skinny toothpicks") and
for the chase on all fours: both are in here. This is the light version for the game.

| File | What |
|---|---|
| `SKM_TentacleMonster.fbx` | the body on a skeleton of its own (151 bones), 61,300 triangles, one material `M_TentacleMonster` |
| `TentacleMonster_*.png` | textures (BaseColor and Normal 4096, Normal is OpenGL like the others; Emissive = the red eyes) |
| `A_TentacleMonster_*.fbx`, `anims.json` | the animations, 30 frames per second; lengths, speeds and hit frames are in the json |
| `TentacleMonster.blend` | mesh, skeleton, material and the animations together |
| `check_poses.jpg` | standing, dropping, running, attacking: made with these files |
| `scripts/` | how it was made; the detailed meshes are in the project folder `mission3/monster/scripts` |

It stands 327 cm high at the top of the head and 383 cm with the highest tentacle; 420 cm wide and 616 cm long with everything.
Origin on the floor between the feet; in Blender it looks to -Y, in Unreal to +Y, like the other characters.

Bones: `pelvis`, `spine_01`..`04`, `neck_01`..`03`, `head`, `tail_01`..`07`, arms and hands with the mannequin's names
(four fingers: `thumb`, `index`, `middle`, `ring`), `thigh`, `calf`, `foot`, `toe`, toes `t1`..`t3`. Tentacles:
`tentacle_<a to d><number>_<l or r>`, a at the top; `a_l`, `c_l` and `b_r` are the long ones with 13 bones, the others have 10.

On the PC: `.\Scripts\run_build.ps1 import_characters -Phase TentacleMonster` (makes `/Game/Characters/TentacleMonster`).
Imported into Unreal 5.9 on 2027-01-01 without errors; the wider Run, Drop and Threat too, later
that day. It has no physics asset, so it can't fall down by itself.

| Animation | Frames | What |
|---|---|---|
| Idle | 120, loop | standing, breathing, a slow wave runs along every tentacle |
| Walk | 40, loop, 150 cm/s | heavy steps, head still |
| Drop | 16 | from standing down onto all fours; play it before Run (version A) |
| Run | 18, loop, 700 cm/s | version A, only a spare: a gallop on all fours: head low, the three long tentacles reach forward; hind feet wide (114 cm apart), hands close (68 cm) |
| **DropB** | 16 | the drop for RunB; play it before RunB |
| **RunB** | 18, loop, 700 cm/s | **the chase** (Alex picked it on 1 January 2027): the same gallop with hands wide (122 cm apart), elbows out, hind feet close (57 cm) |
| RunIn | 18, loop, 700 cm/s | RunB with the tentacles along the back (285 cm high, 250 cm wide): for corridors and stairs. Same steps at the same time, so it can change with RunB at any moment (`PlayInStep`) |
| Strike | 50 | three long tentacles whip forward; they hit at frame 19 (0.63 s), 4.5 to 5 m in front of it |
| Threat | 84 | stands up straight, arms and tentacles spread (frames 26 to 58); needs 7.5 m of height, so outside only |
| Hurt | 42 | the grenade: thrown back at frame 5, arm and tentacles in front of its face |
| Land | 84 | through the ceiling: falls with its arms wide, all four on the floor at frame 24, then it stands up |
| Slain | 150 | at the hiding room's door: it leans in and reaches for you; loses its long tentacles' tips (frame 100), its right hand (124), and is cut through at 148 |

Every one-shot starts and ends in the first frame of Idle (Land and Slain only end or start near it); only Drop ends in the first frame of Run and DropB in the
first frame of RunB. Use RunB and DropB in the game; no arm or leg touches another one in either. To stop, blend from
RunB to Idle (about 0.4 s). Play rate = speed in the game / speed in the table. `scripts/manim.py`
makes them, `scripts/mchk.py` measures them (feet don't slide, nothing goes under the floor, loops close), `scripts/mpen.py "" Run`
lists every frame in which arms and legs go through each other, `scripts/msearch.py` looks for widths where they don't.

## The scene in the school (`school/`)

Grifinik's soldier cuts it to pieces (`Source/SecretOfGrifinik/GrifinikRescue.cpp`, placed by `Scripts/school_scene.py`).
On the PC: `-Phase School`, after `-Phase TentacleMonster`.

| File | What |
|---|---|
| `SKM_TentacleMonster_Slain.fbx` | the same body on the same skeleton, with the seams of the first two cuts. Slots: `M_TentacleMonster`, `Tips`, `Hand` (what comes off) and `Cut_Tips`, `Cut_Hand` (the stumps, hidden until then) |
| `SKM_TentacleMonster_Pieces.fbx`, `A_TentacleMonster_Pieces.fbx` | 9 pieces, a bone for each; the animation's frame 0 is frame 99 of Slain, so both lie on each other until the cut |

`scripts/school/` made them (`MONSTER_WORK` = a folder with the detailed monster): `ranim.py` the two animations, `walls.py`
keeps its tentacles out of the walls, the windows and the ceiling (they come into the room only through the door), `wallchk.py` measures it, `hits.py`
where the soldier's sword goes through, `pieces.py` cuts the mesh and closes the cuts, `fall.py` lets the pieces fall
on a heap in the corridor (some of it sinks a little into the floor), `exp.py` writes the files. `scripts/reexp.py Hurt Strike ...` writes single movements again without `work/`
(only a pose changed; the `.blend` keeps the older movement). His own animation is `ArtSource/GrifSoldier/scripts/rescue.py`.
