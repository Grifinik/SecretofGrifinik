"""Gives a face eyes that live: six shapes (morph targets) in the finished model, nothing else of it changes.

    /opt/bpyenv/bin/python ArtSource/Faces/eyes.py Girl General        writes SKM_<Name>_v2.fbx and <Name>_v2.blend again

BlinkHalf, Blink   the lids half and wholly shut (half way is a shape of its own: a straight line from open to shut would lead through the eyeball)
LookLeft, LookRight, LookUp, LookDown   the eyes turn 15 degrees to their own left or right, 10 degrees up, 12 down; the lids follow
How: the opening of the eye is measured with rays (where the eyeball can be seen), and the skin slides over the ball along circles round the axis from
corner to corner. GrifinikEyes.cpp plays them. Needs Blender as a Python module (Scripts/check_models.py says how to get it)."""
import json, math, os, sys
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ART = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SHUT = .90                            # the upper lid comes down so much of the way, the lower one comes up the rest
SPAN_UP, SPAN_LOW = 26.0, 24.0        # so far from its edge (degrees round the eyeball) the skin of a lid still moves
SIDE, UP, DOWN = math.radians(15), math.radians(10), math.radians(12)
FOLDS = ("Girl",)                     # whose closing lids slide under the fold below the brow (the General's brow hangs low: his lids come down with it)
FBX = dict(apply_unit_scale=True, global_scale=1.0, apply_scale_options='FBX_SCALE_NONE', axis_forward='-Z', axis_up='Y', add_leaf_bones=False,
           primary_bone_axis='Y', secondary_bone_axis='X', armature_nodetype='NULL', use_armature_deform_only=False, use_mesh_modifiers=False)


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def parts(me):
    """Every piece of the mesh that hangs together (the file splits the points at seams), by size."""
    n = len(me.vertices)
    co = np.zeros(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    e = np.zeros(len(me.edges) * 2, int); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2)
    q = np.unique(np.round(co, 4), axis=0, return_inverse=True)[1].ravel()
    k, lab = connected_components(coo_matrix((np.ones(len(e)), (q[e[:, 0]], q[e[:, 1]])), (q.max() + 1,) * 2))
    return co, lab[q]


def ball_fit(p):
    """Middle and radius of an eyeball (the cornea stands out a little: the farthest points don't count)."""
    use = np.ones(len(p), bool)
    for _ in range(6):
        A = np.c_[2 * p[use], np.ones(use.sum())]
        s = np.linalg.lstsq(A, (p[use] ** 2).sum(1), rcond=None)[0]
        c, r = s[:3], math.sqrt(s[3] + s[:3] @ s[:3])
        use = np.abs(np.linalg.norm(p - c, axis=1) - r) < .02
        if use.sum() < 40:
            use = np.abs(np.linalg.norm(p - c, axis=1) - r) < .06
    return c, r


def faces(me, mask):
    return [tuple(f.vertices) for f in me.polygons if mask[f.vertices[0]]]


def shapes(o, folds=False):
    me = o.data
    co, lab = parts(me)
    n = len(co)
    head_z = co[:, 2].max()
    size = np.bincount(lab)
    lo, hi = np.full((len(size), 3), 1e9), np.full((len(size), 3), -1e9)
    np.minimum.at(lo, lab, co); np.maximum.at(hi, lab, co)
    face = max((j for j in range(len(size)) if hi[j, 2] > head_z - 8 and hi[j, 0] > 6 and lo[j, 0] < -6 and lo[j, 1] < -12), key=lambda j: size[j])
    out = {k: co.copy() for k in ("BlinkHalf", "Blink", "LookLeft", "LookRight", "LookUp", "LookDown")}
    tree_f = BVHTree.FromPolygons([tuple(v) for v in co], faces(me, lab == face))
    for side in (-1, 1):
        mid = (lo + hi) / 2
        ball = max((j for j in range(len(size)) if j != face and size[j] > 200 and abs(abs(mid[j, 0]) - 3.2) < .8 and mid[j, 0] * side > 0
                    and np.ptp([lo[j, 0], hi[j, 0]]) < 4 and np.ptp([lo[j, 2], hi[j, 2]]) > 2.8 and head_z - 16 < mid[j, 2] < head_z - 8), key=lambda j: size[j])
        B = lab == ball
        c, R = ball_fit(co[B])
        tree_b = BVHTree.FromPolygons([tuple(v) for v in co], faces(me, B))

        def look(x, th, ball=tree_b):
            """From outside toward the axis: how far from the axis the skin and the eyeball are."""
            d = Vector((0, -math.cos(th), math.sin(th))); a = Vector((c[0] + x, c[1], c[2])); far = a + d * (R + 3)
            f, b = tree_f.ray_cast(far, -d, R + 3)[3], ball.ray_cast(far, -d, R + 3)[3]
            return R + 3 - f if f else None, R + 3 - b if b else None
        # the opening: for every x the angles where the ball is in front of the skin
        xs, top, low = [], [], []
        ths = np.radians(np.arange(-50, 50.1, .5))
        for way in (-1, 1):                                          # from the middle to both corners
            for x in np.arange(0 if way < 0 else .04, R, .04) * way:
                r = math.sqrt(R * R - x * x) - .1
                seen = [t for t in ths if (lambda f: f is None or f < r)(look(x, t)[0])]
                if len(seen) < 3 or len(seen) > 120:
                    break
                xs.append(x); top.append(max(seen)); low.append(min(seen))
        order = np.argsort(xs)
        xs, top, low = (np.array(v)[order] for v in (xs, top, low))
        x0, x1 = xs[0], xs[-1]
        k = np.ones(5) / 5
        top, low = (np.convolve(np.pad(v, 2, 'edge'), k, 'valid') for v in (top, low))
        if os.environ.get("SHOW"):
            print([(round(float(x), 2), round(math.degrees(t)), round(math.degrees(l))) for x, t, l in zip(xs[::6], top[::6], low[::6])])
        print(f"  eye {side:+d}: middle {c.round(2)} radius {R:.2f}, open {x1 - x0:.2f} cm wide, {np.degrees((top - low).max()):.0f} degrees high")
        known = {}

        def ball_at(x, th, ball=tree_b):
            key = (round(x / .04), round(th / .02), id(ball))
            if key not in known:
                known[key] = look(key[0] * .04, key[1] * .02, ball)[1] or math.sqrt(max(R * R - x * x, .01))
            return known[key]

        def turned(left, up):
            p = co[B] - c
            a, b = math.cos(left), math.sin(left)
            p = np.c_[p[:, 0] * a - p[:, 1] * b, p[:, 0] * b + p[:, 1] * a, p[:, 2]]
            a, b = math.cos(up), math.sin(up)
            return c + np.c_[p[:, 0], p[:, 1] * a + p[:, 2] * b, -p[:, 1] * b + p[:, 2] * a]
        near = (np.abs(co[:, 0] - c[0]) < R * 1.1) & (np.linalg.norm(co - c, axis=1) < R + 1.5) & (co[:, 1] < c[1] + .2) & ~B
        skin = np.nonzero(near & (lab == face))[0]
        loose = np.nonzero(near & (lab != face) & (hi[lab, 2] - lo[lab, 2] < 3))[0]       # lashes, the wet line, the corner
        line = np.r_[[c + [x, -math.cos(t) * math.sqrt(R * R - x * x), math.sin(t) * math.sqrt(R * R - x * x)] for x, t in [*zip(xs, top), *zip(xs, low)]]]
        far = np.array([np.linalg.norm(line - co[i], axis=1).min() for i in loose])
        here = [j for j in np.unique(lab[loose]) if far[lab[loose] == j].min() < .25]      # (the brows stay where they are)
        loose = loose[np.isin(lab[loose], here)]

        def skin_at(x, th):
            """How far from the axis the open eye's skin is (None: nothing there)."""
            some = sorted(f for f in (look(x + q, th)[0] for q in (-.013, 0, .013)) if f)           # (a ray can slip through a seam)
            return some[len(some) // 2] if some else None

        def lies(x, th, tu, tl, room):
            """Where the skin of a closing lid lies: on the eyeball where the eye was open, above and below that where it always was. Without this the thick
            skin under the brow came down with the lid like a tent, out of the brow's shadow (a bright spot in the game, 2 Jan 2027)."""
            r = (look(x, th)[1] or ball_at(x, th)) + room
            f = skin_at(x, th) if th >= tu or th <= tl else None
            if f is None:
                return r
            k = .11                                                  # (a soft fold where the two meet)
            return .5 * (r + f + math.sqrt((r - f) ** 2 + k * k)) - .5 * k

        def lids(name, part, up=0.0, low_up=0.0, ball=tree_b, room=.05):
            """part: how far shut. up, low_up: the lids go so far up (radians). room: so far they stay away from the eyeball (cm)."""
            new = out[name]
            for group, hard in ((skin, False), (loose, True)):
                for i in group:
                    d = co[i] - c; x = d[0]
                    edge = float(ss(0, .12, min(x - x0, x1 - x)))
                    if not x0 < x < x1:
                        continue
                    th, rho = math.atan2(d[2], -d[1]), math.hypot(d[1], d[2])
                    tu, tl = np.interp(x, xs, top), np.interp(x, xs, low)
                    gap = tu - tl
                    above = th > (tu + tl) / 2
                    w = 1.0 if hard else float(1 - ss(0, math.radians(SPAN_UP if above else SPAN_LOW), (th - tu) if above else (tl - th)))
                    w *= float(1 - ss(.45, 1.15, rho - math.sqrt(max(R * R - x * x, .01)))) if not hard else 1.0
                    go = (-gap * SHUT * part + up * edge) if above else (gap * (1 - SHUT) * part + low_up * edge)
                    t2 = th + go * w
                    if w <= 0:
                        continue
                    b1, b2 = ball_at(x, th), ball_at(x, t2, ball)
                    over = rho - b1
                    r2 = rho + (b2 - b1) * w if over > -.02 else rho          # over the cornea it goes a little farther out
                    if folds and part and over > -.02 and not hard:
                        r2 = rho + (lies(x, t2, tu, tl, room) - lies(x, th, tu, tl, room)) * edge
                        r2 = max(r2, b2 + room * w * edge)
                    elif over > -.02 and not hard:
                        r2 = max(r2, b2 + room * w * edge + max(over, 0) * (1 - w * edge))
                    new[i] = c + np.array([x, -math.cos(t2) * r2, math.sin(t2) * r2])
        lids("BlinkHalf", .5, room=.1)
        lids("Blink", 1.0, room=.08)
        for name, left, up, lid, lower in (("LookLeft", SIDE, 0, 0, 0), ("LookRight", -SIDE, 0, 0, 0), ("LookUp", 0, UP, .5, .2), ("LookDown", 0, -DOWN, .65, .2)):
            new = out[name]
            new[B] = turned(left, up)
            all_of_it = co.copy(); all_of_it[B] = new[B]
            lids(name, 0.0, up * lid, up * lower, BVHTree.FromPolygons([tuple(v) for v in all_of_it], faces(me, B)))
    return co, out


def main(name, where=None):
    d = os.path.join(ART, name, "v2")
    bpy.ops.wm.open_mainfile(filepath=os.path.join(d, f"{name}_v2.blend"))
    D, C = bpy.data, bpy.context
    o, arm = D.objects[f"SKM_{name}_v2"], D.objects["root"]
    print(name)
    if o.data.shape_keys:
        o.shape_key_clear()
    co, new = shapes(o, name in FOLDS)
    o.shape_key_add(name="Basis", from_mix=False)
    for k, v in new.items():
        s = o.shape_key_add(name=k, from_mix=False)
        s.value = 0.0
        s.data.foreach_set("co", v.ravel())
        m = np.linalg.norm(v - co, axis=1)
        print(f"  {k}: {(m > 1e-4).sum()} points move, the farthest {m.max():.2f} cm")
    out = where or d
    for x in D.objects:
        x.select_set(False)
    for x in (arm, o):
        x.hide_set(False); x.hide_viewport = False; x.select_set(True)
    C.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, f"SKM_{name}_v2.fbx"), use_selection=True, object_types={'ARMATURE', 'MESH'}, mesh_smooth_type='FACE',
                             bake_anim=False, **FBX)
    C.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f"{name}_v2.blend"), compress=True, relative_remap=False)


if __name__ == "__main__":
    where = os.environ.get("OUT")
    for who in sys.argv[1:]:
        main(who, where)
