# Story animations of Mission 1

`story_anims.json` holds ten animations for the mannequin's skeleton; `Scripts/make_story_anims.py` turns them into
Unreal animations in `/Game/Characters/Anims`.

| Animation | Length | What |
|---|---|---|
| A_FP_Fall | 1.7 s | the blast throws you back, you land on your butt (at 0.56 s), feet up, hands behind you |
| A_FP_Sit | 4 s, repeats | you sit on the floor, legs in front of you, breathing hard |
| A_FP_GetUp | 6 s | forward, over the right hand to one knee, a short rest, up with the hands on the thigh |
| A_Girl_Cling | 4 s, repeats | she holds your left sleeve with both hands and looks up at you |
| A_Girl_Kneel_In / _Kneel / _Kneel_Out | 1.3 / 4 (repeats) / 1.2 s | she kneels at your left side, her right hand on your forearm |
| A_Step, A_Rifle_Calm_Step, A_Rifle_Step | 0.9 s, repeat | small steps on the spot while someone turns round |

- `view_time_yaw_pitch`: where the player's view goes by itself (seconds, degrees to the right, degrees up), added to
  the mouse.
- `stands_at` (A_Girl_Cling, A_Girl_Kneel): where the girl stands, seen from the player's MESH origin (which is 20 cm
  behind the capsule's middle): cm to the left, cm forward, degrees turned to the right from the player's direction.
  Made for the girl's BodyScale 0.74.
- `scripts/`: the poses (`fall.py`, `girl.py`, `step.py`) on a small rig (`rig.py`), `export.py` writes the JSON;
  `prev.py` and `duo.py` draw them with Blender. `trou.py` keeps the scientist's trousers under the coat in these poses
  (only in the first-person body).
