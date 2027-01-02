# Story animations

`story_anims.json` holds twenty-three animations for the mannequin's skeleton; `Scripts/make_story_anims.py` turns them into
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
| A_FP_HandOver / A_Guard_TakeGun | 4.8 s | on the deck: he holds out his hand, you take the pistol out of your coat and hold it out, he takes it by the slide (2.45 s) and puts it away at his left hip / the guard's side |
| A_FP_ClimbIn | 5.8 s | from the ground into the helicopter: right hand on the door frame, left foot up, pull, inside, turn round over the left shoulder, sit down on the seat by the door |
| A_FP_HeliSeat | 7.2 s, repeats | you sit there, hands on your thighs (goes on from A_FP_ClimbIn) |
| A_ClimbIn | 2.6 s | the same climb for the squad, seen from where they stand on the ground |
| A_Step, A_Rifle_Calm_Step, A_Rifle_Step | 0.9 s, repeat | small steps on the spot while someone turns round |

- `view_time_yaw_pitch`: where the player's view goes by itself (seconds, degrees to the right, degrees up), added to
  the mouse.
- `stands_at` (A_Girl_Cling, A_Girl_Kneel): where the girl stands, seen from the player's MESH origin (which is 20 cm
  behind the capsule's middle): cm to the left, cm forward, degrees turned to the right from the player's direction.
  Made for the girl's BodyScale 0.865 (157 cm).
- `take_pistol`: where you stand (from the guard's mesh origin), how the pistol lies in his `hand_l`, and the moments. The
  pistol's own way is on the bone `ik_hand_gun` of A_FP_TakePistol (`places_cm`): fasten SM_Pistol_Guard to it without
  an offset from 4.4 s on; until then it is in the same place in his hand.
- `hand_over`: where you stand in front of the guard, and the moments. The pistol stays on `ik_hand_gun` of A_FP_HandOver, also
  in his hand: show it at 0.95 s, hide it at 3.62 s (his hand covers it).
- `climb_in`: the seat and the starting place in the helicopter's space, the moments, and where A_ClimbIn ends. The view
  starts at yaw 180 (you look at the helicopter, the seat looks out of the door): compare angles by the shortest way.
- Seats: the mesh origin is the point of the floor straight below the pelvis, the seat's top 39.5 cm above it (cockpit 46).
- After every change of a pose run `Scripts/check_models.py` with the characters who play it: a hand that lies well on the mannequin can go through the
  coat of somebody else. Who plays what stands in `PLAYS` there.
- `scripts/clear.py` lays the hands onto the real clothes of whoever plays an animation (coat, armour and trousers are thicker than the mannequin the poses are made on):
  after `export.py`, `soldier.py` or `dead.py` run `clear.py <animation ...>` for those that stand in its table `JOBS`, then `Scripts/check_models.py`. `--look` only measures.
- `scripts/`: the poses (`fall.py`, `girl.py`, `step.py`, `pistol.py`, `seat.py`, `climb.py`, `handover.py`) on a small rig (`rig.py`), `export.py` writes the JSON;
  `grips.py` and `grips2.py` close the hands round the pistol; `prev.py`, `prev_climb.py`, `duo.py`, `scene.py` and `scene_handover.py` draw them with Blender. `trou.py` keeps the scientist's trousers under the coat in these poses
  (only in the first-person body).
- `soldier_anims.json` also holds `A_Bronn_Shove` (1 s, `scripts/shove.py`): Bronn throws you into the room with his left palm, the rifle pulled aside. It touches
  your chest at 0.45 s when you stand 94 cm in front of him (he is scaled 1.1 in the game).
- `talk_anims.json` (`scripts/talk.py`): what people do with their hands while they talk, 2.5 to 2.9 s each: `A_Talk_Open`, `A_Talk_Beat`, `A_Talk_Sweep`
  (right hand), `A_Talk_Both`, `A_Talk_Open_L`, `A_Talk_Beat_L` (left hand, also for who holds a rifle low). The game lays them over the arms of whoever says
  a line (`GrifinikStoryAnim.cpp`: `SomebodySays`, called by the HUD for every subtitle). `A_Talk_Hand` is the General's hand on your shoulder (everything above
  the hips; up at 1.0 s, he breathes until 1.5 s, back at 2.7 s).
- `work_anims.json` (`scripts/work.py`): three people at work in the hangar of Mission 2, loops of about 8 s: `A_Work_Kneel` (a mechanic at a wheel, lamp in the
  left hand), `A_Work_Write` (writes on a clipboard, looks up now and then), `A_Work_Wipe` (wipes a rifle on a bench of 93 cm). `held` says what lies in the left
  hand and how; `WORKERS` in `Scripts/build_offshore.py` places them.
- `stand_anims.json` (`scripts/stand.py`): who doesn't stand like everybody. `A_Girl_Idle` (7.2 s: weight on one leg, her left hand holds her right arm) and
  `A_General_Idle` (8 s: feet apart, one hand holds the other behind his back). `GrifinikStoryAnim.cpp` (`OwnWays`) plays them instead of MM_Idle, found by the
  name of the model, and keeps the arms that way while they turn or walk. When the General talks, one hand comes to the front; for the hand on your shoulder he
  changes to MM_Idle first, because `A_Talk_Hand` was made for it.
- `dead_anims.json` (`scripts/dead.py`): how the dead lie, one pose each, `_M` is the mirrored one: `A_Dead_Wide`, `_Wound` and `_Curled`, `_Side` (on the back
  or the side, feet ahead of the actor), `_Crawl`, `_Face` (on the face, head ahead). The chest is at the origin. In the game the body goes limp in the pose after
  0.3 s. `DEAD_POSES` in `Scripts/build_breakout.py` deals them out; `lies` says where head, hands and feet are, for `check_level.py`.
