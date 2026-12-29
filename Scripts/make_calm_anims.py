"""Makes the calm rifle animations: standing and walking with the rifle held low (the free Unreal mannequin only has
aiming ones). Every frame of the aiming animation is turned part of the way toward its own "aim straight down" pose, the
head goes back to the normal standing pose, and the left hand is put back exactly where it holds the rifle.

    .\\Scripts\\rebuild_all.ps1 -Only calm
writes /Game/Characters/Anims/A_Rifle_Calm_Idle and A_Rifle_Calm_Walk (used by BP_StoryActor's AnimTick when bCalm is on),
and A_Rifle_Calm_Walk_Left, _Right and _Bwd (stepping aside for you: GrifinikManners.cpp).
"""
import math
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bo_lib as L  # noqa: E402

REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "make_calm_anims_report.txt")
RIFLE = "/Game/Characters/Mannequins/Anims/Rifle"
OUT = "/Game/Characters/Anims"
JOBS = {"A_Rifle_Calm_Idle": f"{RIFLE}/MF_Rifle_Idle_ADS", "A_Rifle_Calm_Walk": f"{RIFLE}/Walk/MF_Rifle_Walk_Fwd",
        **{f"A_Rifle_Calm_Walk_{w}": f"{RIFLE}/Walk/MF_Rifle_Walk_{w}" for w in ("Left", "Right", "Bwd")}}
AHEAD, DOWN = f"{RIFLE}/AIM/MM_Rifle_Idle_ADS_AO_CC", f"{RIFLE}/AIM/MM_Rifle_Idle_ADS_AO_CD"
STAND = "/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle"
ARMS, SPINE = 0.55, 0.12     # how far toward "straight down" the arms and the back go (1 = all the way)
BODY = "Elite"               # whose arms: the hands fit exactly on this body (bo_lib.PEOPLE)
HEAD = 0.85                  # how far the head goes from the sights to the normal standing pose

lines, errors = [], []
APE = unreal.AnimPoseExtensions
AL = unreal.AnimationLibrary


# ---- quaternions as (x, y, z, w), vectors as (x, y, z)
def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def qinv(q):
    return (-q[0], -q[1], -q[2], q[3])


def qnorm(q):
    n = math.sqrt(sum(c * c for c in q))
    return tuple(c / n for c in q)


def rot(q, v):
    x, y, z, _w = qmul(qmul(q, (v[0], v[1], v[2], 0.0)), qinv(q))
    return (x, y, z)


def slerp(a, b, t):
    d = sum(x * y for x, y in zip(a, b))
    if d < 0.0:
        b, d = tuple(-c for c in b), -d
    if d > 0.9995:
        return qnorm(tuple(x + (y - x) * t for x, y in zip(a, b)))
    w = math.acos(d)
    return qnorm(tuple((x * math.sin((1 - t) * w) + y * math.sin(t * w)) / math.sin(w) for x, y in zip(a, b)))


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def length(a):
    return math.sqrt(dot(a, a))


def unit(a):
    n = length(a)
    return tuple(c / n for c in a)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def between(a, b):
    """The shortest turn that brings direction a to direction b."""
    a, b = unit(a), unit(b)
    c = cross(a, b)
    return qnorm((c[0], c[1], c[2], 1.0 + dot(a, b)))


# ---- poses: {bone: (rotation, location)} in the space of the whole body
def options(mesh=None):
    """mesh: the pose as this body shows it (its own arm lengths), else as it was recorded (for a smaller body: Unreal
    fits the lengths when it plays, so the recorded ones have to go back into the new animation)."""
    o = unreal.AnimPoseEvaluationOptions()
    o.set_editor_property("should_retarget", bool(mesh))
    if mesh:
        o.set_editor_property("optional_skeletal_mesh", mesh)
    o.set_editor_property("evaluation_type", unreal.AnimDataEvalType.RAW)
    o.set_editor_property("retrieve_additive_as_full_pose", True)
    o.set_editor_property("evaluate_curves", False)
    return o


def pose_of(anim, frame, mesh=None):
    p = APE.get_anim_pose_at_frame(anim, frame, options(mesh))
    out = {}
    for n in APE.get_bone_names(p):
        t = APE.get_bone_pose(p, n, unreal.AnimPoseSpaces.LOCAL)
        q, v, s = t.rotation, t.translation, t.scale3d
        out[str(n)] = (qnorm((q.x, q.y, q.z, q.w)), (v.x, v.y, v.z), (s.x, s.y, s.z))
    return out


def body_space(local, order, parent):
    out = {}
    for n in order:
        q, v = local[n][0], local[n][1]
        p = parent[n]
        if p in out:
            out[n] = (qnorm(qmul(out[p][0], q)), add(out[p][1], rot(out[p][0], v)))
        else:
            out[n] = (q, v)
    return out


def under(n, top, parent):
    while n:
        if n == top:
            return True
        n = parent.get(n)
    return False


def grip(b):
    """The left hand as the right one sees it."""
    qr, vr = b["hand_r"]
    ql, vl = b["hand_l"]
    return qmul(qinv(qr), ql), rot(qinv(qr), sub(vl, vr))


def main():
    first = unreal.load_asset(JOBS["A_Rifle_Calm_Idle"])
    skel = first.get_editor_property("skeleton") if hasattr(first, "get_editor_property") else None
    mesh = (L.real_body(BODY) or [unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")])[0]
    p0 = APE.get_anim_pose_at_frame(first, 0, options(mesh))
    order = [str(n) for n in APE.get_bone_names(p0)]
    comp = unreal.new_object(unreal.SkeletalMeshComponent)
    comp.set_editor_property("skeletal_mesh_asset", mesh)
    parent = {}
    for n in order:
        q = str(comp.get_parent_bone(n))
        parent[n] = q if q in order else None
    # the helper bones that this mesh does not have only follow their parents: they stay as they are
    order = [n for n in order if parent[n] or n == "root"]
    lines.append(f"skeleton {skel.get_name() if skel else '?'}, {len(order)} bones of {mesh.get_name()}")
    ahead = body_space(pose_of(unreal.load_asset(AHEAD), 0, mesh), order, parent)
    down = body_space(pose_of(unreal.load_asset(DOWN), 0, mesh), order, parent)
    stand = body_space(pose_of(unreal.load_asset(STAND), 0, mesh), order, parent)

    weight = {}
    for n in order:
        arm = under(n, "clavicle_l", parent) or under(n, "clavicle_r", parent)
        weight[n] = ARMS if arm else SPINE if n.startswith("spine") else 0.0
    turn = {n: qnorm(qmul(down[n][0], qinv(ahead[n][0]))) for n in order}
    still = (0.0, 0.0, 0.0, 1.0)

    only = os.environ.get("BREAKOUT_PHASE", "all").split(",")      # -Phase A_Rifle_Calm_Walk_Left: only this one
    for name, src in [j for j in JOBS.items() if "all" in only or j[0] in only]:
        source = unreal.load_asset(src)
        path = f"{OUT}/{name}"
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            anim = unreal.load_asset(path)
        else:
            anim = unreal.EditorAssetLibrary.duplicate_asset(src, path)
        keys = AL.get_num_keys(source)
        have = {str(n).lower() for n in AL.get_animation_track_names(source)}
        tracks = [n for n in order if n.lower() in have and (weight[n] or under(n, "neck_01", parent) or
                                                             under(n, "clavicle_l", parent) or parent[n] == "spine_05")]
        new = {n: ([], [], []) for n in tracks}
        worst, stretch, pitch = 0.0, 0.0, []
        for k in range(keys):
            raw, local = pose_of(source, k), pose_of(source, k, mesh)
            base = body_space(local, order, parent)
            hold = grip(base)
            now = {}
            for n in order:
                q, v = base[n][0], local[n][1]
                if n != "hand_r" and under(n, "hand_r", parent):   # the fingers keep their grip
                    q = qmul(now[parent[n]][0], local[n][0])
                elif weight[n]:
                    q = qnorm(qmul(slerp(still, turn[n], weight[n]), q))
                elif under(n, "neck_01", parent):
                    q = slerp(q, stand[n][0], HEAD)
                p = parent[n]
                now[n] = (q, add(now[p][1], rot(now[p][0], v)) if p else v)
            # the left arm: shoulder, elbow and wrist, so that the hand is where it holds the rifle
            want_q = qnorm(qmul(now["hand_r"][0], hold[0]))
            want_v = add(now["hand_r"][1], rot(now["hand_r"][0], hold[1]))
            worst = max(worst, length(sub(want_v, now["hand_l"][1])))
            s, e, h = (now[n][1] for n in ("upperarm_l", "lowerarm_l", "hand_l"))
            a, b = length(sub(e, s)), length(sub(h, e))
            d = min(length(sub(want_v, s)), (a + b) * 0.999)
            stretch = max(stretch, length(sub(want_v, s)) / (a + b))
            axis = unit(sub(want_v, s))
            bend = sub(e, s)
            bend = unit(sub(bend, tuple(c * dot(bend, axis) for c in axis)))     # the elbow keeps its side
            along = (a * a + d * d - b * b) / (2.0 * d)
            out = math.sqrt(max(0.0, a * a - along * along))
            elbow = add(s, add(tuple(c * along for c in axis), tuple(c * out for c in bend)))
            wrist = add(s, tuple(c * d for c in axis))
            t1, t2 = between(sub(e, s), sub(elbow, s)), between(sub(h, e), sub(wrist, elbow))
            for n in order:                       # (the helper bones of each part turn with it)
                if under(n, "hand_l", parent):
                    if n == "hand_l":
                        now[n] = (want_q, wrist)
                    else:
                        p = parent[n]
                        now[n] = (qnorm(qmul(now[p][0], local[n][0])), add(now[p][1], rot(now[p][0], local[n][1])))
                elif under(n, "upperarm_l", parent):
                    t = t2 if under(n, "lowerarm_l", parent) else t1
                    p = parent[n]
                    now[n] = (qnorm(qmul(t, now[n][0])), now[n][1] if n == "upperarm_l" else add(now[p][1], rot(now[p][0], local[n][1])))
            back = grip(now)
            worst_after = length(sub(back[1], hold[1]))
            if worst_after > 0.5:
                errors.append(f"{name}: frame {k}: the left hand is {worst_after:.1f} cm off the rifle")
            aim = sub(now["hand_l"][1], now["hand_r"][1])
            pitch.append(math.degrees(math.asin(unit(aim)[2])))
            for n in tracks:
                p = parent.get(n)
                q = qmul(qinv(now[p][0]), now[n][0]) if p else now[n][0]
                new[n][0].append(unreal.Vector(*raw[n][1]))
                new[n][1].append(unreal.Quat(*qnorm(q)))
                new[n][2].append(unreal.Vector(*raw[n][2]))
        c = unreal.new_object(unreal.AnimSequencerController if hasattr(unreal, "AnimSequencerController")
                              else unreal.AnimDataController, anim)
        c.set_model(anim.get_editor_property("data_model_interface"))
        c.open_bracket("calm rifle", False)
        for n, (ps, qs, ss) in new.items():
            if not c.set_bone_track_keys(n, ps, qs, ss, False):
                errors.append(f"{name}: the keys of {n} were refused")
        c.close_bracket(False)
        unreal.EditorAssetLibrary.save_loaded_asset(anim, False)
        lines.append(f"{name}: {keys} frames, {len(tracks)} bones; hands' line {min(pitch):.0f}..{max(pitch):.0f} degrees; the "
                     f"left hand had been up to {worst:.1f} cm off, the arm is stretched to {100 * stretch:.0f} %")


try:
    main()
except Exception:  # noqa: BLE001
    errors.append(traceback.format_exc())
with open(REPORT, "w", encoding="utf-8") as f:
    f.write(f"ERRORS ({len(errors)})\n" + "\n".join(errors[:20]) + "\n\nNOTES\n" + "\n".join(lines) + "\n")
unreal.log(f"[Calm] finished with {len(errors)} error(s)")
