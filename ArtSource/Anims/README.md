# Story animations

`story_anims.json` holds eighteen animations for the mannequin's skeleton; `Scripts/make_story_anims.py` turns them into
Unreal animations in `/Game/Characters/Anims`.

| Animation | Length | What |
|---|---|---|
| A_FP_Fall | 1.7 s | the blast throws you back, you land on your butt (at 0.56 s), feet up, hands behind you |
| A_FP_Sit | 4 s, repeats | you sit on the floor, legs in front of you, breathing hard |
| A_FP_GetUp | 6 s | forward, over the right hand to one knee, a short rest, up with the hands on the thigh |
| A_Girl_Cling | 4 s, repeats | she holds your left sleeve with both hands and looks up at you |
| A_Girl_Kneel_In / _Kneel / _Kneel_Out | 1.3 / 4 (repeats) / 1.2 s | she kneels at your left side, her right hand on your forearm |
| A_FP_TakePistol | 10.2 s | you kneel beside the dead guard, hold his arm, open his fingers one by one, lift the pistol out (4.4 s), look at it, glance at his face, stand up with it in your right hand |
| A_Guard_Slumped / A_Guard_GunTaken | 1 s, repeats / 10.2 s | he sits against a wall, the pistol in his left hand on his thigh / the same while you take it |
| A_Sit_Rifle, A_Sit_Rifle_B, A_Sit_Rest | 7.2 s, repeat | sitting on the helicopter's bench: rifle upright between the knees (two ways), or hands together without a rifle |
| A_Pilot, A_Copilot | 7.2 s, repeat | right hand on the stick / left hand near the console; they look around and at the instruments |
| A_Step, A_Rifle_Calm_Step, A_Rifle_Step | 0.9 s, repeat | small steps on the spot while someone turns round |

- `view_time_yaw_pitch`: where the player's view goes by itself (seconds, degrees to the right, degrees up), added to
  the mouse.
- `stands_at` (A_Girl_Cling, A_Girl_Kneel): where the girl stands, seen from the player's MESH origin (which is 20 cm
  behind the capsule's middle): cm to the left, cm forward, degrees turned to the right from the player's direction.
  Made for the girl's BodyScale 0.865 (157 cm).
- `take_pistol`: where you stand (from the guard's mesh origin), how the pistol lies in his `hand_l`, and the moments. The
  pistol's own way is on the bone `ik_hand_gun` of A_FP_TakePistol (`places_cm`): fasten SM_Pistol_Guard to it without
  an offset from 4.4 s on; until then it is in the same place in his hand.
- Seats: the mesh origin is the point of the floor straight below the pelvis, the seat's top 39.5 cm above it (cockpit 46).
- `scripts/`: the poses (`fall.py`, `girl.py`, `step.py`, `pistol.py`, `seat.py`) on a small rig (`rig.py`), `export.py` writes the JSON;
  `grips.py` closes the hands round the pistol; `prev.py`, `duo.py` and `scene.py` draw them with Blender. `trou.py` keeps the scientist's trousers under the coat in these poses
  (only in the first-person body).
