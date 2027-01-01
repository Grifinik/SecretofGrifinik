"""Measures the character models while they move: clothes through clothes, holes, limbs through each other, hair in clothes.

    python Scripts/check_models.py Enemy Girl           these characters (the folder names in ArtSource)
    python Scripts/check_models.py TentacleMonster      a monster: its arms and legs in every animation
    python Scripts/check_models.py --all                every one of them (about two minutes)
    python Scripts/check_models.py Enemy --accept "the coat is meant to cut into the boots, Alex saw it"

Why: a model looks right while it stands with its arms out, and only when it moves the shirt comes through the coat, the
armpits tear open or the legs run through each other. That came back more often than any other mistake.

How: the mesh is put into real poses of the game (standing, aiming, sitting, getting up, walking ...) and measured by
body part. A model may never get worse than its last accepted numbers in Scripts/check_models.json. A new one may not be
worse than the worst character that Alex approved. When all is well, its numbers and the fingerprint of its files are
written there: commit that file together with the model. Without it the commit hook stops.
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
         "head_weight": (1.0, 0.0, "points", "follow the bone \"head\" (the game hides that bone in the first person body)")}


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


def part_of(bone):
    return next((p for p, b in PARTS.items() if bone.startswith(b)), "other")


# ------------------------------------------------------------------------------------------------ characters and monsters
def character(name):
    folder = os.path.join(ART, name, "v2")
    files = [p for p in (os.path.join(folder, f"SKM_{name}_{x}.fbx") for x in ("v2", "Head", "v2_FP")) if os.path.isfile(p)]
    if not files:
        raise SystemExit(f"ArtSource/{name}/v2 has no SKM_{name}_v2.fbx")
    prints, objects, result, where = {}, [], {k: {} for k in RULES}, {}
    for i, f in enumerate(files):
        path, prints[os.path.relpath(f, os.path.join(ART, name)).replace("\\", "/")] = real_file(f)
        new = import_fbx(path, new=not i)
        if f.endswith("_FP.fbx"):
            _, _, _, W, names = mesh_data(new)
            result["head_weight"]["first person body"] = int((W[:, names.index("head")] > .01).sum()) if "head" in names else 0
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
    return prints, result, where


def monster(name):
    folder, prints, result, where = os.path.join(ART, name), {}, {"limbs": {}}, {}
    mesh, prints[f"SKM_{name}.fbx"] = real_file(os.path.join(folder, f"SKM_{name}.fbx"))
    objects = import_fbx(mesh)
    V, F, _, W, names = mesh_data(objects)
    if np.ptp(V[:, 1]) < 30:
        scale = 100.0
    else:
        scale = 1.0
    rig = next(o for o in objects if o.type == "ARMATURE")
    rest = {b.name: np.linalg.inv(np.array(rig.matrix_world @ b.matrix_local)) for b in rig.data.bones}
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

    def measure(i):
        anim, frame, move = moves[i]
        return anim, frame, {k: x[0] for k, x in limbs_touch(skin(V, W, names, move) * scale, F, limb).items()}

    for anim, frame, found in run(measure, list(range(len(moves)))):
        for pair, deep in found.items():
            key = f"{anim}: {pair}"
            if deep > result["limbs"].get(key, 0.0):
                result["limbs"][key] = deep
                where["limbs", key] = f"picture {frame}"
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
            if old is not None:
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
    o = ap.parse_args()
    with open(RECORD, encoding="utf-8") as f:
        record = json.load(f)
    names = o.names or (sorted(os.path.basename(os.path.dirname(os.path.dirname(p))) for p in glob.glob(os.path.join(ART, "*", "v2", "SKM_*_v2.fbx")))
                        + [n for n in ("SCP682", "TentacleMonster")] if o.all else [])
    if not names:
        ap.error("which model? (or --all)")
    wrong = 0
    for name in names:
        prints, result, where = (character if os.path.isdir(os.path.join(ART, name, "v2")) else monster)(name)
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
        record[name] = {"files": dict(sorted(prints.items())), "numbers": numbers}
        if bad:
            record[name]["accepted"] = o.accept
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
