"""Makes the story animations of Mission 1 from ArtSource/Anims/story_anims.json: you fall on your butt, sit on the floor
and get up (A_FP_*), the girl holds your sleeve and kneels beside you (A_Girl_*), small steps for turning round on the
spot (A_Step, A_Rifle_Calm_Step, A_Rifle_Step), taking the pistol out of the guard's hand (A_FP_TakePistol, A_Guard_*;
the pistol itself hangs on the bone ik_hand_gun of A_FP_TakePistol), and the people sitting in the helicopter of Mission 2
(A_Sit_*, A_Pilot, A_Copilot), handing your pistol to the soldier (A_FP_HandOver, A_Guard_TakeGun) and climbing into the
helicopter (A_FP_ClimbIn, A_FP_HeliSeat, A_ClimbIn). soldier_anims.json has the ones of Grifinik's soldier with the long
sword (A_GrifSoldier_*, Mission 3), talk_anims.json the gestures of whoever talks (A_Talk_*), work_anims.json the people at work in the hangar
(A_Work_*), dead_anims.json how the dead lie (A_Dead_*), stand_anims.json how the girl and the
General stand (A_Girl_Idle, A_General_Idle). All of them are for the mannequin's skeleton.

    .\\Scripts\\run_build.ps1 make_story_anims        (-Phase A_ClimbIn,A_FP_ClimbIn: only these)
writes /Game/Characters/Anims/<name>. The JSON is written by ArtSource/Anims/scripts/export.py (poses in fall.py, girl.py,
step.py, pistol.py and seat.py). Run make_calm_anims first (A_Rifle_Calm_Step stands on A_Rifle_Calm_Idle).
"""
import json
import math
import os
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = [os.path.join(HERE, "..", "ArtSource", "Anims", f) for f in ("story_anims.json", "soldier_anims.json", "talk_anims.json", "work_anims.json",
                                                                       "dead_anims.json", "stand_anims.json")]
REPORT = os.path.join(HERE, "..", "Saved", "make_story_anims_report.txt")
OUT = "/Game/Characters/Anims"
lines, errors = [], []
APE, AL = unreal.AnimPoseExtensions, unreal.AnimationLibrary


def raw_options():
    o = unreal.AnimPoseEvaluationOptions()
    o.set_editor_property("should_retarget", False)
    o.set_editor_property("evaluation_type", unreal.AnimDataEvalType.RAW)
    o.set_editor_property("retrieve_additive_as_full_pose", True)
    o.set_editor_property("evaluate_curves", False)
    return o


def local(pose, bone):
    t = APE.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.LOCAL)
    return t.translation, t.rotation, t.scale3d


def make(name, d, fps):
    base = unreal.load_asset(d["base"])
    if base is None:
        raise RuntimeError(f"{d['base']} is missing")
    path = f"{OUT}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)      # (another length: easier to start from the base again)
    first = APE.get_anim_pose_at_frame(base, 0, raw_options())
    rest = {str(n): local(first, n) for n in APE.get_bone_names(first)}
    have = {str(n) for n in AL.get_animation_track_names(base)}
    anim = unreal.EditorAssetLibrary.duplicate_asset(d["base"].split(".")[0], path)
    n = d["frames"]
    c = unreal.new_object(unreal.AnimSequencerController if hasattr(unreal, "AnimSequencerController")
                          else unreal.AnimDataController, anim)
    c.set_model(anim.get_editor_property("data_model_interface"))
    c.open_bracket("story animation", False)
    c.set_frame_rate(unreal.FrameRate(fps, 1), False)
    c.set_number_of_frames(unreal.FrameNumber(n - 1), False)
    for bone in sorted(have | set(d["rot"])):
        if bone not in rest:
            continue
        v, q, s = rest[bone]
        rows = d["rot"].get(bone)
        quats = ([unreal.Quat(*rows[i if len(rows) > 1 else 0]) for i in range(n)] if rows else [q] * n)
        moves = d["pelvis_cm"] if bone == "pelvis" else d.get("places_cm", {}).get(bone)
        places = [unreal.Vector(*p) for p in moves] if moves else [v] * n
        if bone not in have:
            c.add_bone_curve(bone, False)
        if not c.set_bone_track_keys(bone, places, quats, [s] * n, False):
            errors.append(f"{name}: the keys of {bone} were refused")
    c.close_bracket(False)
    unreal.EditorAssetLibrary.save_loaded_asset(anim, False)
    # read it back: length, and the hands and feet of the middle frame
    keys = AL.get_num_keys(anim)
    if keys != n:
        errors.append(f"{name}: {keys} keys instead of {n}")
    mid = APE.get_anim_pose_at_frame(anim, n // 2, raw_options())
    worst = 0.0
    for bone, rows in d["rot"].items():
        q = local(mid, bone)[1]
        w = rows[n // 2 if len(rows) > 1 else 0]
        worst = max(worst, 1.0 - abs(q.x * w[0] + q.y * w[1] + q.z * w[2] + q.w * w[3]))
    if worst > 1e-3:
        errors.append(f"{name}: a bone is {math.degrees(2 * math.acos(max(0.0, 1.0 - worst))):.1f} degrees off")
    lines.append(f"{name}: {keys} frames, {(keys - 1) / fps:.2f} s{', repeats' if d['loop'] else ''}")


try:
    only = set(os.environ.get("BREAKOUT_PHASE", "all").replace(" ", "").split(","))
    for source in SOURCES:
        with open(source, encoding="utf-8") as f:
            data = json.load(f)
        for anim_name, anim_data in data["anims"].items():
            if "all" in only or anim_name in only:
                make(anim_name, anim_data, data["fps"])
except Exception:  # noqa: BLE001
    errors.append(traceback.format_exc())
with open(REPORT, "w", encoding="utf-8") as f:
    f.write(f"ERRORS ({len(errors)})\n" + "\n".join(errors[:20]) + "\n\nNOTES\n" + "\n".join(lines) + "\n")
unreal.log(f"[Story anims] finished with {len(errors)} error(s)")
