"""Measures the character models while they move: clothes through clothes, holes, limbs through each other, hair in clothes, and hands
and arms that go through the own body.

    python Scripts/check_models.py Enemy Girl           these characters (the folder names in ArtSource)
    python Scripts/check_models.py TentacleMonster      a monster: its arms and legs in every animation
    python Scripts/check_models.py --all                every one of them (about two minutes)
    python Scripts/check_models.py Girl --pictures DIR  draws every hand or arm that goes too deep into the own body, from three sides
    python Scripts/check_models.py Enemy --accept "the coat is meant to cut into the boots, Alex saw it"

Why: a model looks right while it stands with its arms out, and only when it moves the shirt comes through the coat, the
armpits tear open or the legs run through each other. That came back more often than any other mistake.

How: the mesh is put into real poses of the game (standing, aiming, sitting, getting up, walking ...) and measured by
body part. A model may never get worse than its last accepted numbers in Scripts/check_models.json. A new one may not be
worse than the worst character that Alex approved. When all is well, its numbers and the fingerprint of its files are
written there: commit that file together with the model. Without it the commit hook stops.
Hands and arms are looked for in every animation of ArtSource/Anims/*.json that the character plays (PLAYS below: a new animation needs
a line there), because a pose that suits the thin mannequin can put the arm of somebody in a coat right through the chest (the girl who
held her arm, 2 Jan 2027). So a changed pose has to be measured like a changed model.
The numbers do not replace a look: always make pictures of the poses too, and look at them in the game's light.

It needs Blender as a Python module (in the cloud it takes ten seconds to get):
    uv venv -p 3.13 /opt/bpyenv && uv pip install -p /opt/bpyenv/bin/python bpy==5.2.6 numpy scipy
    /opt/bpyenv/bin/python Scripts/check_models.py Enemy
"""

import argparse
import contextlib
import glob
import hashlib
import json
import math
import multiprocessing
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ART = os.path.join(ROOT, "ArtSource")
RECORD = os.path.join(ROOT, "Scripts", "check_models.json")
try:
    import bpy
    import numpy as np
    from mathutils.bvhtree import BVHTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
except ImportError as e:
    raise SystemExit(f"{e}. This check needs Blender as a Python module:\n" + "\n".join(__doc__.splitlines()[-4:-1]))

# body part -> how its bones begin
PARTS = {"head": ("head",), "neck": ("neck",), "shoulders": ("clavicle", "upperarm"), "forearms": ("lowerarm",),
         "hands": ("hand", "thumb", "index", "middle", "ring", "pinky"), "chest": ("spine",), "hips": ("pelvis", "root"),
         "thighs": ("thigh",), "shins": ("calf",), "feet": ("foot", "ball", "toe", "t1_", "t2_", "t3_")}
LIMBS = {"leg": PARTS["thighs"] + PARTS["shins"] + PARTS["feet"], "arm": ("upperarm",) + PARTS["forearms"] + PARTS["hands"]}
PAIRS = (("leg_l", "leg_r"), ("arm_l", "arm_r"), ("leg_l", "arm_l"), ("leg_r", "arm_r"), ("leg_l", "arm_r"), ("leg_r", "arm_l"))
# measure -> (may grow by this factor, and by this much, unit, what it is)
RULES = {"through": (1.2, 6.0, "cm2", "of a lower layer come out through the clothes over them"),
         "holes": (1.2, 0.3, "m", "of open edges show that are hidden while it stands still (a hole or a torn seam)"),
         "hair": (1.2, 4.0, "strands", "of hair go through the clothes"),
         "limbs": (1.0, 0.8, "cm", "deep go two limbs into each other"),
         "self": (1.0, 0.0, "cm", "deep goes into the own body"),
         "bones": (1.0, 0.0, "cm", "of its bones lie inside the own body: it goes through, or ends in there"),
         "head_weight": (1.0, 0.0, "points", "follow the bone \"head\" (the game hides that bone in the first person body)")}
# So deep may they press into the own clothes (cm): a thick sleeve against the coat, a hand on the thigh. Deeper looks like an arm that goes
# through the body (the girl who held her arm, 2 Jan 2027: her forearm 9.7 cm inside her own chest). Chosen by looking at 27 such places.
SELF_AREA = 3.0                     # ...and it has to be a spot of at least this size (cm2)
OWN = {"self": {"hand": 3.0, "forearm": 5.0}, "bones": {"hand": 1.5, "forearm": 1.5}}
NEVER_AIM = ("Girl", "General", "Scientist", "Grifinik")
# who plays which animation of ArtSource/Anims/*.json (the first line that fits counts). A new animation needs a line here.
TALKERS = ("Squad", "Mira", "Ash", "Guard", "Villain", "EnemyCommander")
PLAYS = ((r"A_Girl_", ("Girl",)), (r"A_General_|A_Talk_Hand$", ("General",)), (r"A_GrifSoldier_", ("GrifSoldier",)), (r"A_Bronn_|A_Work_|A_ClimbIn$", ("Squad",)),
         (r"A_Guard_", ("Guard",)), (r"A_FP_", ("Scientist",)), (r"A_Talk_", TALKERS + ("General",)), (r"A_Dead_", ("Guard", "Scientist")),
         (r"A_(?:Sit_|Pilot|Copilot|Step|Rifle_)", ("Squad", "Guard")))


# ------------------------------------------------------------------------------------------------ poses
def turn(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def matrix(q, p):
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = turn(q), p
    return m


def load_json(*path):
    with open(os.path.join(ART, *path), encoding="utf-8") as f:
        return json.load(f)


def file_pose(*path):
    return {n: matrix(v[3:], v[:3]) for n, v in load_json(*path)["bones"].items()}


def anim_pose(ref, a, i):
    """Picture i of an animation in ArtSource/Anims/*.json, as matrices in the character's own space (cm)."""
    out = {}

    def world(n):
        if n not in out:
            turns = a["rot"].get(n)
            q = turns[min(i, len(turns) - 1)] if turns else ref[n]["local"]["rotation_quat_xyzw"]
            p = a["pelvis_cm"][i] if n == "pelvis" else ref[n]["local"]["translation_cm"]
            up = ref[n]["parent"]
            out[n] = world(up) @ matrix(q, p) if up else matrix(q, p)
        return out[n]
    for n in ref:
        world(n)
    return out


def animations():
    """-> name -> (the animation, its fingerprint) of everything in ArtSource/Anims/*.json"""
    out = {}
    for f in sorted(glob.glob(os.path.join(ART, "Anims", "*.json"))):
        for n, a in load_json("Anims", os.path.basename(f)).get("anims", {}).items():
            out[n] = a, anim_print(a)
    return out


def anim_print(a):
    """(check.py has the same one)"""
    return hashlib.sha256(json.dumps([a["rot"], a["pelvis_cm"]], sort_keys=True).encode()).hexdigest()[:12]


def players(anim):
    for how, who in PLAYS:
        if re.match(how, anim):
            return who
    raise SystemExit(f"{anim}: who plays this animation? Write it into PLAYS in Scripts/check_models.py")


def poses(name):
    ref = {b["name"]: b for b in load_json("Reference", "manny_ref_pose.json")["bones"]}
    story, soldier = load_json("Anims", "story_anims.json")["anims"], load_json("Anims", "soldier_anims.json")["anims"]
    walk = soldier["A_GrifSoldier_Walk"]
    out = {"standing": file_pose("Anims", "scripts", "pose_kade.json"), "aiming": file_pose("Anims", "scripts", "pose_elite.json"),
           "sitting": anim_pose(ref, story["A_Sit_Rest"], 30), "getting up": anim_pose(ref, story["A_FP_GetUp"], 80),
           "walking": anim_pose(ref, walk, 0), "walking, other leg": anim_pose(ref, walk, 17)}
    if name == "Girl":
        del out["aiming"]   # (she never does that)
    if name == "GrifSoldier":
        out.update({f"sword {i}": anim_pose(ref, soldier["A_GrifSoldier_Cuts"], i) for i in (20, 40, 60, 80, 100)})
    return {n: matrix(b["world"]["rotation_quat_xyzw"], b["world"]["translation_cm"]) for n, b in ref.items()}, out


# ------------------------------------------------------------------------------------------------ meshes
@contextlib.contextmanager
def quiet():
    """Blender writes a lot of lines while it imports."""
    sys.stdout.flush()
    keep, null = os.dup(1), os.open(os.devnull, os.O_WRONLY)
    os.dup2(null, 1)
    try:
        yield
    finally:
        os.dup2(keep, 1)
        os.close(keep)
        os.close(null)


def real_file(path):
    """The file itself, also in a clone that has only Git LFS placeholders. -> (path to read, its fingerprint)"""
    with open(path, "rb") as f:
        b = f.read()
    if b.startswith(b"version https://git-lfs"):
        b = subprocess.run(["git", "-C", ROOT, "lfs", "smudge"], input=b, capture_output=True, check=True).stdout
        path = os.path.join(tempfile.gettempdir(), hashlib.sha256(b).hexdigest()[:12] + ".fbx")
        with open(path, "wb") as f:
            f.write(b)
    return path, hashlib.sha256(b).hexdigest()[:12]


def import_fbx(path, new=True):
    with quiet():
        if new:
            bpy.ops.wm.read_factory_settings(use_empty=True)
        old = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=path, ignore_leaf_bones=False)
    return [o for o in bpy.data.objects if o not in old]


def mesh_data(objects):
    """-> points, triangles, the slot name of each triangle, weights, bone names. In Blender's world space."""
    meshes = [o for o in objects if o.type == "MESH"]
    names = list(dict.fromkeys(g.name for o in meshes for g in o.vertex_groups))
    at = {n: i for i, n in enumerate(names)}
    V, F, S, W, first = [], [], [], [], 0
    for o in meshes:
        me = o.data
        me.calc_loop_triangles()
        v, f, s = np.empty(len(me.vertices) * 3), np.empty(len(me.loop_triangles) * 3, int), np.empty(len(me.loop_triangles), int)
        me.vertices.foreach_get("co", v)
        me.loop_triangles.foreach_get("vertices", f)
        me.loop_triangles.foreach_get("material_index", s)
        m, w = np.array(o.matrix_world), np.zeros((len(me.vertices), len(names)), np.float32)
        here = [at[g.name] for g in o.vertex_groups]
        for i, x in enumerate(me.vertices):
            for g in x.groups:
                w[i, here[g.group]] = g.weight
        slots = [x.name if x else "" for x in me.materials] or [""]
        V.append(v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        F.append(f.reshape(-1, 3) + first)
        S += [slots[i] for i in s]
        W.append(w)
        first += len(me.vertices)
    return np.concatenate(V), np.concatenate(F), np.array(S), np.concatenate(W), names


def skin(V, W, names, move):
    """move: bone -> matrix from the rest pose to the new one"""
    out, total = np.zeros_like(V), np.zeros(len(V))
    H = np.c_[V, np.ones(len(V))]
    for i, n in enumerate(names):
        k = W[:, i] > 0
        if n in move and k.any():
            out[k] += W[k, i:i + 1] * (H[k] @ move[n].T)[:, :3]
            total[k] += W[k, i]
    return out / np.maximum(total, 1e-6)[:, None]


def faces(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    size = np.linalg.norm(n, axis=1)
    return V[F].mean(1), n / np.maximum(size, 1e-9)[:, None], size / 2


def cast(tree, O, D, far):
    hit, dist, ray = np.full(len(O), -1), np.full(len(O), np.inf), tree.ray_cast
    for i, (o, d) in enumerate(zip(O.tolist(), D.tolist())):
        r = ray(o, d, far)
        if r[0] is not None:
            hit[i], dist[i] = r[2], r[3]
    return hit, dist


def tree_of(V, F):
    return BVHTree.FromPolygons(V.tolist(), F.tolist())


def pieces(V, F):
    """Which connected piece every point belongs to (points at the same place count as one)."""
    _, same = np.unique(np.round(V, 2), axis=0, return_inverse=True)
    same = same.ravel()
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]])
    return connected_components(coo_matrix((np.ones(len(e)), (same[e[:, 0]], same[e[:, 1]])), shape=(same.max() + 1,) * 2), directed=False)[1][same]


# ------------------------------------------------------------------------------------------------ what is measured
AROUND = [(math.cos(t) * math.sqrt(1 - z * z), math.sin(t) * math.sqrt(1 - z * z), z)
          for z, k in ((-.25, 8), (.15, 8), (.6, 4)) for t in (a * 2 * math.pi / k + z for a in range(k))]


def cover(V, F, piece, far=4.0):
    """In the rest pose: for every triangle the other piece that lies over it, closer than `far` cm (-1: nothing)."""
    c, n, _ = faces(V, F)
    hit, _ = cast(tree_of(V, F), c + n * .05, n, far)
    over = np.where(hit >= 0, piece[F[hit, 0]], -1)
    over[over == piece[F[:, 0]]] = -1
    return over


def came_through(V, F, piece, over):
    """In a pose: which of the covered triangles lie in the open, with the piece that covered them right behind."""
    k, tree = np.flatnonzero(over >= 0), tree_of(V, F)
    c, n, area = faces(V, F)
    hit, _ = cast(tree, c[k] + n[k] * .02, n[k], 60.0)
    k = k[hit < 0]
    hit, dist = cast(tree, c[k] - n[k] * .02, -n[k], 3.0)
    k = k[(hit >= 0) & (dist > .1) & (piece[F[hit, 0]] == over[k])]
    return k, area[k]


def open_edges(V, F):
    """Edges with a triangle on one side only. -> their two points, their triangle"""
    _, same = np.unique(np.round(V, 2), axis=0, return_inverse=True)
    same = same.ravel()
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    k = np.sort(same[E], 1)
    _, back, count = np.unique(k, axis=0, return_inverse=True, return_counts=True)
    m = (k[:, 0] != k[:, 1]) & (count[back.ravel()] == 1)
    return E[m], np.tile(np.arange(len(F)), 3)[m]


def in_sight(V, F, E, tri):
    """Which open edges somebody can see from any side."""
    tree, mid = tree_of(V, F), V[E].mean(1)
    mid = mid + (V[F[tri]].mean(1) - mid) * .06
    seen = np.zeros(len(E), bool)
    for d in np.array(AROUND):
        k = np.flatnonzero(~seen)
        hit, _ = cast(tree, mid[k] + d * .15, np.broadcast_to(d, (len(k), 3)), 1e4)
        seen[k[hit < 0]] = True
    return seen


def hair_edges(V, hair):
    """-> the two points of every edge of the hair, and the strand it belongs to"""
    E = np.unique(np.sort(np.concatenate([hair[:, [0, 1]], hair[:, [1, 2]], hair[:, [2, 0]]]), 1), axis=0)
    return E, pieces(V, hair)[E[:, 0]]


def hair_through(V, E, strand, cloth):
    """How many strands of hair go through the surface of the clothes."""
    ray, hit = tree_of(V, cloth).ray_cast, set()
    d = V[E[:, 1]] - V[E[:, 0]]
    size = np.linalg.norm(d, axis=1)
    k = np.flatnonzero(size > 1e-4)
    for s, o, n, far in zip(strand[k].tolist(), V[E[k, 0]].tolist(), (d[k] / size[k, None]).tolist(), size[k].tolist()):
        if s not in hit and ray(o, n, far)[0] is not None:
            hit.add(s)
    return len(hit)


def limb_points(W, names):
    main = W.argmax(1)
    return {f"{k}_{side}": np.flatnonzero(np.isin(main, [i for i, n in enumerate(names) if n.endswith("_" + side) and n.startswith(b)]))
            for k, b in LIMBS.items() for side in "lr"}


def limbs_touch(V, F, limb):
    """How deep (cm) arms and legs go into each other. -> {pair: (depth, the point that is deepest)}"""
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for i in range(3):
        np.add.at(N, F[:, i], n)
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
    out = {}
    for a, b in PAIRS:
        ia, ib = limb[a], limb[b]
        if len(ia) and len(ib):
            d, j = cKDTree(V[ib]).query(V[ia], distance_upper_bound=14.0)
            ok = np.isfinite(d)
            ia, j = ia[ok], ib[j[ok]]
            deep = -((V[ia] - V[j]) * N[j]).sum(1)
            if len(ia) and deep.max() > 0:
                out[f"{a} {b}"] = (float(deep.max()), int(ia[deep.argmax()]))
    return out


ROUND = [(x / n, y / n, z / n) for x, y, z in ((.07, 1, 1.62), (.05, 1, -1.62), (-.06, -1, 1.62), (.04, -1, -1.62), (1, 1.62, .07), (1, -1.62, .05), (-1, 1.62, -.06),
         (-1, -1.62, .04), (1.62, .07, 1), (-1.62, .05, 1), (1.62, -.06, -1), (-1.62, .04, -1)) for n in [math.sqrt(x * x + y * y + z * z)]]


def lies_in(tree, p):
    """Is this point inside? Clothes are layers with open ends, so it asks twelve directions how often they go out more often than in."""
    total = 0
    for d in ROUND:
        o, far = p, 400.0
        for _ in range(30):
            at, n, _, dist = tree.ray_cast(o, d, far)
            if at is None:
                break
            total += 1 if d[0] * n[0] + d[1] * n[1] + d[2] * n[2] > 0 else -1
            o = (at[0] + d[0] * .01, at[1] + d[1] * .01, at[2] + d[2] * .01)
    return total > len(ROUND) / 2


def own_arms(V, F, W, names, over):
    """-> side: the triangles of the forearm with the hand, those of the rest of the body (without the same upper arm), and the outermost of both"""
    main, out = W.argmax(1), {}
    for side in "lr":
        low = np.isin(main, [i for i, n in enumerate(names) if n.endswith("_" + side) and n.startswith(PARTS["forearms"] + PARTS["hands"])])
        arm = low | np.isin(main, [i for i, n in enumerate(names) if n.endswith("_" + side) and n.startswith(PARTS["shoulders"])])
        a, b = low[F].all(1), ~arm[F].any(1)
        if a.any() and b.any():
            out[side] = F[a], F[b], F[a & (over < 0)], F[b & (over < 0)], F[~a & ~b]
    return out


def sunk(V, A, B, skin_of_b, kind):
    """How deep the triangles A lie inside B. kind(a, b) names a place by a point of A and a point of B.
    -> name: (cm: a spot of SELF_AREA lies deeper than that, a point of A there, a point of B there)"""
    c, _, area = faces(V, A)
    lo, hi = V[B].reshape(-1, 3).min(0), V[B].reshape(-1, 3).max(0)
    near, found = tree_of(V, skin_of_b).find_nearest, []
    for i in np.flatnonzero(((c > lo) & (c < hi)).all(1)).tolist():
        p = c[i]
        at, n, k, d = near(p.tolist(), 20.0)
        if at is not None and d > .5 and (p[0] - at[0]) * n[0] + (p[1] - at[1]) * n[1] + (p[2] - at[2]) * n[2] < 0:
            found.append((d, i, k))
    found.sort(reverse=True)
    tree, got, out = tree_of(V, B), {}, {}
    for d, i, k in found:
        a, b = int(A[i, 0]), int(skin_of_b[k, 0])
        what = kind(a, b)
        if what not in out and lies_in(tree, c[i].tolist()):
            got[what] = got.get(what, 0.0) + area[i]
            if got[what] >= SELF_AREA:
                out[what] = d, a, b
    return out


def bone_lines(at, side):
    """The bones of the forearm and of every finger as points, half a centimetre apart. at: bone -> where it begins"""
    def dots(*joints):
        return [a + (b - a) * (k / n) for a, b in zip(joints, joints[1:]) for n in [max(1, round(float(np.linalg.norm(b - a)) / .5))] for k in range(n)]
    hand, out = at.get("hand_" + side), {"forearm": [], "hand": []}
    if hand is not None:
        if "lowerarm_" + side in at:
            out["forearm"].append(dots(at["lowerarm_" + side], hand))
        for finger in PARTS["hands"][1:]:
            line = [hand] + [at[n] for n in (f"{finger}_{x}_{side}" for x in ("metacarpal", "01", "02", "03")) if n in at]
            if len(line) > 2:
                out["hand"].append(dots(*line, line[-1] + (line[-1] - line[-2]) * .7))     # (the last bone begins at the last joint)
    return out


def into_itself(V, arms, part, at):
    """Two ways to see it. "self": how deep the flesh goes in. That finds an arm in the chest, but not the fingers that go in on one side of a
    sleeve and come out on the other, never deeper than half a centimetre (the girl again, 2 Jan 2027). So "bones": how much of the bones
    lies inside. Who only leans a hand on something never gets that far.
    -> (kind, side, "hand" or "forearm"): (cm, into what)"""
    out = {}
    for side, (arm, rest, arm_skin, rest_skin, _) in arms.items():
        if not tree_of(V, arm).overlap(tree_of(V, rest)):
            continue
        for what, (d, _, k) in sunk(V, arm, rest, rest_skin, lambda a, b: part[a]).items():
            out["self", side, what[:-1]] = d, str(part[k])
        for what, (d, j, _) in sunk(V, rest, arm, arm_skin, lambda a, b: part[b]).items():      # (a belt or the edge of a coat that cuts into the arm)
            if d > out.get(("self", side, what[:-1]), (0.0,))[0]:
                out["self", side, what[:-1]] = d, str(part[j])
        tree, near = tree_of(V, rest), tree_of(V, rest_skin).find_nearest
        for what, lines in bone_lines(at, side).items():
            inside = []
            for p in (p.tolist() for line in lines for p in line):
                _, _, k, d = near(p, 20.0)
                if d is not None and d > .2 and lies_in(tree, p):
                    inside.append((d, k))
            if inside:
                out["bones", side, what] = len(inside) * .5, str(part[rest_skin[max(inside)[1], 0]])
    return out


def keep_deepest(result, where, worst, i, anim, frame, found):
    for (kind, side, what), (x, into) in found.items():
        key = f"{anim}: {'left' if side == 'l' else 'right'} {what}"
        if x > result[kind].get(key, 0.0):
            result[kind][key], worst[kind, key] = float(x), (i, side)
            where[kind, key] = ("" if frame is None else f"picture {frame}, ") + f"into the {into}"


def allowed(kind, key, where):
    """A monster is bigger than a person, and so is what may press together."""
    return OWN[kind][key.split()[-1]] * where.get("size", 1.0)


def draw_deepest(folder, name, result, where, worst, put, wide=90.0):
    """--pictures: what goes in too far, each at its worst moment. put(i) -> the points, the arms"""
    done = set()
    for (kind, key), (i, side) in worst.items() if folder else ():
        if result[kind][key] > allowed(kind, key, where) and (i, side) not in done:
            done.add((i, side))
            os.makedirs(folder, exist_ok=True)
            picture(os.path.join(os.path.abspath(folder), f"{name}_{key.replace(': ', '_').replace(' ', '_')}.png"), *put(i)[:2], side, wide)


def picture(path, V, arms, side, wide):
    """The same moment from the front, from the side of this arm and from between: this arm orange, everything else gray. Where the orange ends
    in the gray, it goes in."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene, arm, rest = bpy.context.scene, arms[side][0], arms[side][1]
    upper = arms[side][4]
    colours = []
    for n, c in (("arm", (1, .25, .02, 1)), ("rest", (.55, .58, .62, 1))):
        m = bpy.data.materials.new(n)
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = c
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .8
        colours.append(m)
    F = np.concatenate([arm, upper, rest])
    mid = V[arm].reshape(-1, 3).mean(0)
    for k, turned in enumerate((0, -45, -90) if side == "l" else (0, 45, 90)):       # (the game's space: he looks along +Y, his left is +X)
        t = math.radians(turned)
        v = (V - [0, 0, mid[2]]) @ np.array([[math.cos(t), math.sin(t), 0], [-math.sin(t), math.cos(t), 0], [0, 0, 1]])
        v = np.c_[v[:, 0] + k * wide, -v[:, 1], v[:, 2]] / 100       # (the camera looks along +Y of Blender and sees his face)
        me = bpy.data.meshes.new("m")
        me.from_pydata(v.tolist(), [], F[:, ::-1].tolist())
        me.materials.append(colours[0])
        me.materials.append(colours[1])
        me.polygons.foreach_set("material_index", (np.arange(len(F)) >= len(arm) + len(upper)).astype(int))
        me.shade_smooth()
        scene.collection.objects.link(bpy.data.objects.new("m", me))
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.type, cam.data.ortho_scale, cam.location, cam.rotation_euler = "ORTHO", wide * .03, (wide / 100, -20, 0), (math.pi / 2, 0, 0)
    sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN"))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 3, .3, (.9, .35, .2)
    for o in (cam, sun):
        scene.collection.objects.link(o)
    scene.world = bpy.data.worlds.new("w")
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.75, .78, .82, 1)
    scene.camera, scene.render.engine, scene.cycles.samples, scene.cycles.use_denoising = cam, "CYCLES", 24, False
    scene.render.resolution_x, scene.render.resolution_y, scene.render.filepath = 1080, 440, path
    scene.view_settings.view_transform = "Standard"
    with quiet():
        bpy.ops.render.render(write_still=True)


def part_of(bone):
    return next((p for p, b in PARTS.items() if bone.startswith(b)), "other")


# ------------------------------------------------------------------------------------------------ characters and monsters
def character(name, pictures=None):
    folder = os.path.join(ART, name, "v2")
    files = [p for p in (os.path.join(folder, f"SKM_{name}_{x}.fbx") for x in ("v2", "Head", "v2_FP")) if os.path.isfile(p)]
    if not files:
        raise SystemExit(f"ArtSource/{name}/v2 has no SKM_{name}_v2.fbx")
    prints, objects, result, where, own = {}, [], {k: {} for k in RULES}, {}, None
    for i, f in enumerate(files):
        path, prints[os.path.relpath(f, os.path.join(ART, name)).replace("\\", "/")] = real_file(f)
        new = import_fbx(path, new=not i)
        if f.endswith("_FP.fbx"):
            _, _, _, W, names = mesh_data(new)
            result["head_weight"]["first person body"] = int((W[:, names.index("head")] > .01).sum()) if "head" in names else 0
            own = mesh_data(new)
        else:
            objects += new
    V, F, S, W, names = mesh_data(objects)
    V, F = V * ([100, -100, 100] if np.ptp(V[:, 2]) < 12 else [1, -1, 1]), F[:, ::-1]   # Blender's space -> the game's
    part = np.array([part_of(n) for n in names])[W.argmax(1)]
    is_hair = np.char.find(S, "Hair") >= 0
    body = F[~is_hair & (np.char.find(S, "Head") < 0)]
    hair = F[is_hair]
    strands = hair_edges(V, hair) if len(hair) else None
    piece = pieces(V, body)
    over, (E, tri), limb = cover(V, body, piece), open_edges(V, body), limb_points(W, names)
    length = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1) / 100
    still = in_sight(V, body, E, tri)
    bind, todo = poses(name)
    unbind = {n: np.linalg.inv(m) for n, m in bind.items()}

    def measure(pose):
        q = skin(V, W, names, {n: m @ unbind[n] for n, m in todo[pose].items() if n in unbind})
        found = []
        k, area = came_through(q, body, piece, over)
        found += [("through", p, area[part[body[k, 0]] == p].sum()) for p in set(part[body[k, 0]])]
        new = in_sight(q, body, E, tri) & ~still
        found += [("holes", p, length[new & (part[E[:, 0]] == p)].sum()) for p in set(part[E[new, 0]])]
        if len(hair):
            found.append(("hair", "hair", hair_through(q, *strands, body)))
        found += [("limbs", pair, deep) for pair, (deep, _) in limbs_touch(q, body, limb).items()]
        return pose, [(k, p, float(x)) for k, p, x in found]

    for pose, found in run(measure, list(todo)):
        for kind, p, x in found:
            if x > result[kind].get(p, 0.0):
                result[kind][p] = x
                where[kind, p] = pose

    # ---- hands and arms against the own body, in everything this character plays (and while he stands and aims)
    ref = {b["name"]: b for b in load_json("Reference", "manny_ref_pose.json")["bones"]}
    moves = [(n, None, "body") for n in ("standing", "aiming") if n == "standing" or name not in NEVER_AIM]
    for anim, (a, fingerprint) in animations().items():
        if name in players(anim):
            prints["Anims/" + anim] = fingerprint
            n = len(a["pelvis_cm"])
            moves += [(anim, i, "own" if anim.startswith("A_FP_") and own else "body") for i in range(0, n, 30 if a.get("loop") and n > 60 else 6)]
    shapes = {"body": ready(V, F[~is_hair], W, names)}
    if own:
        v, f, _, w, n = own
        shapes["own"] = ready(v * ([100, -100, 100] if np.ptp(v[:, 2]) < 12 else [1, -1, 1]), f[:, ::-1], w, n)
    anims = animations()

    def put(i):
        anim, frame, shape = moves[i]
        v, arms, w, n, p = shapes[shape]
        pose = todo[anim] if frame is None else anim_pose(ref, anims[anim][0], frame)
        return skin(v, w, n, {b: m @ unbind[b] for b, m in pose.items() if b in unbind}), arms, p, {b: m[:3, 3] for b, m in pose.items()}

    worst = {}
    for i, found in enumerate(run(lambda i: into_itself(*put(i)), list(range(len(moves))))):
        anim, frame, _ = moves[i]
        keep_deepest(result, where, worst, i, anim, frame, found)
    draw_deepest(pictures, name, result, where, worst, put)
    return prints, result, where


def ready(V, F, W, names):
    return V, own_arms(V, F, W, names, cover(V, F, pieces(V, F))), W, names, np.array([part_of(n) for n in names])[W.argmax(1)]


def monster(name, pictures=None):
    folder, prints, result, where = os.path.join(ART, name), {}, {"limbs": {}, "self": {}, "bones": {}}, {}
    mesh, prints[f"SKM_{name}.fbx"] = real_file(os.path.join(folder, f"SKM_{name}.fbx"))
    objects = import_fbx(mesh)
    V, F, _, W, names = mesh_data(objects)
    if np.ptp(V[:, 1]) < 30:
        scale = 100.0
    else:
        scale = 1.0
    where["size"] = max(1.0, np.ptp(V[:, 2]) * scale / 180)
    rig = next(o for o in objects if o.type == "ARMATURE")
    rest = {b.name: np.linalg.inv(np.array(rig.matrix_world @ b.matrix_local)) for b in rig.data.bones}
    begin = {b.name: np.array(rig.matrix_world @ b.head_local.to_4d()) for b in rig.data.bones}
    limb = limb_points(W, names)
    moves = []
    for f in sorted(glob.glob(os.path.join(folder, f"A_{name}_*.fbx"))):
        anim = os.path.basename(f)[len(f"A_{name}_"):-4]
        path, prints[os.path.basename(f)] = real_file(f)
        arm = next(o for o in import_fbx(path, new=False) if o.type == "ARMATURE")
        a, b = (int(round(x)) for x in arm.animation_data.action.frame_range)
        for i in range(a, b + 1, 1 if b - a < 40 else 3):
            bpy.context.scene.frame_set(i)
            moves.append((anim, i - a, {p.name: np.array(arm.matrix_world @ p.matrix) @ rest[p.name] for p in arm.pose.bones if p.name in rest}))
        for o in [arm]:
            bpy.data.objects.remove(o)

    arms, part = own_arms(V, F, W, names, cover(V * scale, F, pieces(V * scale, F))), np.array([part_of(n) for n in names])[W.argmax(1)]

    def measure(i):
        anim, frame, move = moves[i]
        q = skin(V, W, names, move) * scale
        return anim, frame, {k: x[0] for k, x in limbs_touch(q, F, limb).items()}, into_itself(q, arms, part, {n: (m @ begin[n])[:3] * scale for n, m in move.items()})

    worst = {}
    for i, (anim, frame, found, own) in enumerate(run(measure, list(range(len(moves))))):
        keep_deepest(result, where, worst, i, anim, frame, own)
        for pair, deep in found.items():
            key = f"{anim}: {pair}"
            if deep > result["limbs"].get(key, 0.0):
                result["limbs"][key] = deep
                where["limbs", key] = f"picture {frame}"
    mirror = {side: [f[:, ::-1] for f in a] for side, a in arms.items()}
    draw_deepest(pictures, name, result, where, worst, lambda i: (skin(V, W, names, moves[i][2]) * scale * [1, -1, 1], mirror), np.ptp(V[:, 2]) * scale * .8)
    return prints, result, where


def run(f, items):
    """One process per pose where the system can do that (not on Windows)."""
    if "fork" not in multiprocessing.get_all_start_methods() or len(items) < 2:
        return [f(x) for x in items]
    run.f = f
    with multiprocessing.get_context("fork").Pool(min(len(items), os.cpu_count() or 1)) as pool:
        return pool.map(call, items)


def call(x):
    return run.f(x)


def compare(name, result, where, record):
    """-> what got worse, as sentences"""
    old, bad = record.get(name, {}).get("numbers"), []
    for kind, parts in result.items():
        factor, more, unit, what = RULES[kind]
        for p, x in parts.items():
            if kind in OWN:   # (the same for everybody: what was bad before is not allowed either, only what was accepted)
                limit, than = (old or {}).get(kind, {}).get(p, 0.0), "allowed"
                most = allowed(kind, p, where)
                limit = max(most, limit + .3 if limit > most else 0.0)
            elif old is not None:
                limit, than = old.get(kind, {}).get(p, 0.0), "before"
            elif ":" in p:
                limit, than = 0.0, "allowed"
            else:
                limit, than = max([r["numbers"].get(kind, {}).get(p, 0.0) for n, r in record.items() if n != name] or [0.0]), "on the worst approved character"
            if x > limit * factor + more:
                bad.append(f"{p}: {x:.1f} {unit} {what} ({than}: {limit:.1f}), worst while: {where.get((kind, p), 'always')}")
    return bad


def main():
    ap = argparse.ArgumentParser(description="Measures the character models while they move.")
    ap.add_argument("names", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--accept", metavar="REASON", help="take the new numbers although something got worse")
    ap.add_argument("--show", action="store_true", help="all numbers; writes nothing")
    ap.add_argument("--pictures", metavar="FOLDER", help="draws every arm that goes too deep into the own body, from three sides")
    o = ap.parse_args()
    with open(RECORD, encoding="utf-8") as f:
        record = json.load(f)
    names = o.names or (sorted(os.path.basename(os.path.dirname(os.path.dirname(p))) for p in glob.glob(os.path.join(ART, "*", "v2", "SKM_*_v2.fbx")))
                        + [n for n in ("SCP682", "TentacleMonster")] if o.all else [])
    if not names:
        ap.error("which model? (or --all)")
    wrong = 0
    for name in names:
        prints, result, where = (character if os.path.isdir(os.path.join(ART, name, "v2")) else monster)(name, o.pictures)
        bad = compare(name, result, where, record)
        if o.show or bad:
            print(f"{'STOP' if bad else 'ok  '} {name}")
            for b in bad:
                print("       " + b)
        else:
            print(f"ok   {name}")
        if o.show:
            for kind, parts in result.items():
                if parts:
                    print(f"     {kind} ({RULES[kind][2]}): " + ", ".join(f"{p} {x:.1f}" for p, x in sorted(parts.items(), key=lambda a: -a[1])))
            continue
        if bad and not o.accept:
            wrong += 1
            continue
        old = record.get(name, {}).get("numbers", {})
        numbers = {}
        for kind, parts in result.items():
            # (it may only get better: a small step back inside the limit does not move the limit)
            keep = {p: round(x if bad or p not in old.get(kind, {}) else min(x, old[kind][p]), 1) for p, x in parts.items()}
            keep = {p: x for p, x in keep.items() if x > 0}
            if keep:
                numbers[kind] = dict(sorted(keep.items()))
        reason = o.accept if bad else record.get(name, {}).get("accepted")
        still = [f"{p} {x:.1f} {'cm deep' if kind == 'self' else 'cm of its bones'}" for kind in OWN for p, x in result[kind].items() if x > allowed(kind, p, where)]
        record[name] = {"files": dict(sorted(prints.items())), "numbers": numbers}
        if bad or still:
            record[name]["accepted"] = reason
        if still and not bad:
            print(f"     (still too deep in the own body, let through: {', '.join(still)}. Reason: {reason})")
        with open(RECORD + ".tmp", "w", encoding="utf-8", newline="\n") as f:   # (stopped in the middle: the old list stays whole)
            json.dump(dict(sorted(record.items())), f, indent=1, ensure_ascii=False)
            f.write("\n")
        os.replace(RECORD + ".tmp", RECORD)
    if wrong:
        print("\nMend it and measure again. Look at it first: a number alone does not say how bad it looks.\n"
              "Only if it is meant to be so: --accept \"the reason\"")
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
