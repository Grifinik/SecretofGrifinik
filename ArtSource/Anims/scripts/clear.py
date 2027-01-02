"""Lays hands onto the real clothes. The poses are made on the thin mannequin; on somebody in a coat or in armour the same hand lies inside
the thigh. This looks at the character who plays the animation, moves the hand out (wrist, turn of the hand, every finger, elbow) until it
lies on the surface, and lets that come and go softly. Changes the files in ArtSource/Anims. Run again: nothing is left to do, nothing changes.
    /opt/bpyenv/bin/python ArtSource/Anims/scripts/clear.py A_FP_GetUp A_Pilot      (no name: everything in JOBS)
    --look      only says how deep the hands lie, writes nothing
Then Scripts/check_models.py for who plays it."""
import fcntl, math, os, pickle, sys, json, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path[:0] = [HERE, os.path.join(ROOT, 'Scripts')]
import check_models as cm
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation as R_
from mathutils.bvhtree import BVHTree
# animation -> (hand, from, to in seconds (None: to the end), more): more: 'elbow': nothing is looked for, the elbow turns by so
# many degrees (a pistol lies in the hand, so the hand must stay); 'on': what the hand lies on (the beginnings of the bones' names); 'out': which way is out (else: away from
# the leg, and up); 'way': (seconds, x, y, z in cm) where the hand goes first, when it sticks so deep that the nearest way out is no help
# 'also': what it must not go through either; 'stiff': the hand keeps its turn and its fingers; 'both': the other hand goes the same way (the sword lies in both); 'gun': the pistol in this hand
# belongs to another animation and goes along
LEGS = ('thigh', 'calf'); HANDS = ('hand', 'thumb', 'index', 'middle', 'ring', 'pinky', 'lowerarm'); TRUNK = ('pelvis', 'spine', 'clavicle'); CHEST = {'on': TRUNK, 'out': 'chest', 'when': (.9, 2.2)}
JOBS = {
    'A_FP_GetUp': [('l', 0, None, {}), ('r', 1.5, None, {})],
    'A_FP_HeliSeat': [('l', 0, None, {}), ('r', 0, None, {})],
    'A_FP_ClimbIn': [('l', 0, None, {'way': [(.3, 0, 0, 0), (.68, -10, 2, 5), (.84, -11, 6, 15), (1.0, -4, 6, 14), (1.3, -8, 2, 7), (1.65, -9, 0, 3), (2.1, 0, 0, 0)], 'also': [CHEST]}), ('r', 1.75, None, {})],      # (before that the right hand holds the door frame)
    'A_FP_TakePistol': [('l', .5, 2.2, {}), ('l', 7.9, None, {})],                         # (the pistol hangs on the right hand, and before that in both)
    'A_ClimbIn': [('l', 0, None, {'way': [(.3, 0, 0, 0), (.68, 10, -2, 5), (.84, 11, -6, 15), (1.0, 4, -6, 14), (1.3, 6, -2, 2), (1.65, 7, 0, 0), (2.1, 0, 0, 0)], 'also': [CHEST]})],
    'A_Pilot': [('l', 0, None, {})],
    'A_Copilot': [('l', 0, None, {}), ('r', 0, None, {})],
    'A_Guard_Slumped': [('l', 0, None, {'elbow': 30})],
    'A_Guard_GunTaken': [('l', 0, None, {'elbow': 30, 'way': [(4.6, 0, 0, 0), (5.05, 0, 0, 4.6)]})],      # (the pistol lies in this hand until 4.4 s)
    'A_Sit_Rest': [('l', 0, None, {'on': HANDS, 'out': (.25, .1, 1)})],
    'A_GrifSoldier_Cuts': [('l', 0, None, {'on': TRUNK, 'out': 'chest', 'stiff': True, 'both': True})],
    'A_GrifSoldier_Rescue': [('l', 0, None, {'on': TRUNK, 'out': 'chest', 'stiff': True, 'both': True})],
    'A_GrifSoldier_Vanish': [('l', 0, None, {'on': TRUNK + LEGS, 'out': (1, .3, 0)})],
    'A_Guard_TakeGun': [('l', 2.9, 4.3, {'on': TRUNK + LEGS, 'out': (1, 0, 0), 'stiff': True, 'gun': 'A_FP_HandOver'})],
    'A_Dead_Wound': [('r', 0, None, {'on': TRUNK, 'out': (0, 0, 1)})],
    'A_Dead_Wound_M': [('l', 0, None, {'on': TRUNK, 'out': (0, 0, 1)})],
}
LAST = {'A_FP_ClimbIn': 'A_FP_HeliSeat'}      # the last picture of the one is the first of the other
FING = ('index', 'middle', 'ring', 'pinky', 'thumb'); NP = 12      # way 3, turn 3, elbow 1, fingers 5
SCALE = np.array([1, 1, 1, 9, 9, 9, 7, 4, 4, 4, 4, 5.])      # what a centimetre of way costs, a radian costs that much more
STIFF = [3, 4, 5, 7, 8, 9, 10, 11]; MARGIN = .15; FAR = 13.


def body(name, own):
    """points, triangles, weights of a character (own: what you see of yourself), kept in the temporary folder"""
    folder = os.path.join(cm.ART, name, 'v2'); files = [f'SKM_{name}_v2_FP.fbx'] if own else [f'SKM_{name}_v2.fbx', f'SKM_{name}_Head.fbx']
    files = [cm.real_file(os.path.join(folder, f)) for f in files if os.path.isfile(os.path.join(folder, f))]
    keep = os.path.join(tempfile.gettempdir(), 'clear_' + '_'.join(f[1] for f in files) + '.pkl')
    if not os.path.isfile(keep):
        o = []
        for i, f in enumerate(files): o += cm.import_fbx(f[0], new=not i)
        V, F, S, W, names = cm.mesh_data(o); hair = np.char.find(S, 'Hair') >= 0
        V, F = V * ([100, -100, 100] if np.ptp(V[:, 2]) < 12 else [1, -1, 1]), F[~hair][:, ::-1]
        pickle.dump((V, F, W, names, cm.own_arms(V, F, W, names, cm.cover(V, F, cm.pieces(V, F)))), open(keep, 'wb'))
    return pickle.load(open(keep, 'rb'))


class Body:
    def __init__(s, name, own):
        V, F, W, s.names, s.arms = body(name, own); s.V, s.F, s.W = V, F, W; s.name = name
        bind, _ = cm.poses(name); s.un = {n: np.linalg.inv(m) for n, m in bind.items()}; s.use = [n for n in s.names if n in s.un]
        col = [s.names.index(n) for n in s.use]; w = W[:, col]; w = w / np.maximum(w.sum(1), 1e-6)[:, None]
        k = np.argsort(-w, 1)[:, :6]; s.k, s.w = k, np.take_along_axis(w, k, 1); s.w /= np.maximum(s.w.sum(1), 1e-6)[:, None]; s.H = np.c_[V, np.ones(len(V))]
        s.pts = {}
        for sd in 'lr':      # the outermost points of the hand and of most of the forearm
            p = np.unique(s.arms[sd][2]); main = np.array([s.use[i] for i in s.k[p, 0]])
            hand = ~np.char.startswith(main, 'lowerarm'); p = np.concatenate([p[hand][::max(1, hand.sum() // 500)], p[~hand][::max(1, (~hand).sum() // 250)]]); s.pts[sd] = p
    def on(s, what): return np.array([n.startswith(what) for n in s.use])[s.k[:, 0]]
    def put(s, pose, p=None):
        M = np.array([pose[n] @ s.un[n] for n in s.use])[:, :3]; p = slice(None) if p is None else p
        return np.einsum('ij,ijkl,il->ik', s.w[p], M[s.k[p]], s.H[p])


REF = {b['name']: b for b in cm.load_json('Reference', 'manny_ref_pose.json')['bones']}
def under(n, top):
    while n:
        if n == top: return True
        n = REF[n]['parent']
    return False
UNDER = {(sd, t): [n for n in REF if under(n, f'{t}_{sd}')] for sd in 'lr' for t in ('upperarm', 'lowerarm', 'hand')}
def side_axis():      # the axis round which the fingers close, in the space of the hand bone
    out = {}
    for sd in 'lr':
        w = {n: cm.matrix(REF[n]['world']['rotation_quat_xyzw'], REF[n]['world']['translation_cm']) for n in (f'hand_{sd}', f'middle_01_{sd}', f'middle_03_{sd}')}
        h, a, b = (w[f'{x}_{sd}'] for x in ('hand', 'middle_01', 'middle_03')); f = a[:3, 3] - h[:3, 3]; f /= np.linalg.norm(f); c = b[:3, 3] - a[:3, 3]; n = c - f * (c @ f); n /= np.linalg.norm(n)
        out[sd] = h[:3, :3].T @ np.cross(f, n)
    return out
AXIS = side_axis()
un = lambda v: v / max(1e-9, np.linalg.norm(v))
rv = lambda v: R_.from_rotvec(v).as_matrix()
def frame(d, n): d = un(d); n = un(n - d * (n @ d)); return np.stack([d, n, np.cross(d, n)], 1)


def moved(pose, sd, q):
    """the same pose with the hand moved: q = way, turn (round the knuckles), elbow round the line shoulder-hand, fingers up"""
    at = lambda n: pose[f'{n}_{sd}'][:3, 3]; S, E, H, C = at('upperarm'), at('lowerarm'), at('hand'), at('middle_01'); la, lb = np.linalg.norm(E - S), np.linalg.norm(H - E)
    Rh = rv(q[3:6]); H2 = C + q[:3] + Rh @ (H - C); d = H2 - S; L = min(np.linalg.norm(d), (la + lb) * .998); d = un(d); H2 = S + d * L
    o = un(H - S); pole = un((E - S) - o * ((E - S) @ o)); c = np.cross(o, d); p2 = pole if np.linalg.norm(c) < 1e-7 else rv(un(c) * math.atan2(np.linalg.norm(c), o @ d)) @ pole
    p2 = rv(d * q[6]) @ p2; x = (la * la + L * L - lb * lb) / (2 * L); E2 = S + d * x + p2 * math.sqrt(max(0, la * la - x * x))
    Ru = frame(E2 - S, p2) @ frame(E - S, pole).T; Rl = frame(H2 - E2, p2) @ frame(H - E, pole).T; out = dict(pose)
    def go(names, R, a, b):
        for n in names: m = np.eye(4); m[:3, :3] = R @ pose[n][:3, :3]; m[:3, 3] = b + R @ (pose[n][:3, 3] - a); out[n] = m
    hand, low = set(UNDER[sd, 'hand']), set(UNDER[sd, 'lowerarm'])
    go([n for n in UNDER[sd, 'upperarm'] if n not in low], Ru, S, S); go([n for n in low if n not in hand], Rl, E, E2); go(hand, Rh, H, H2)
    ax = un(H2 - E2); t = R_.from_matrix(Rh @ Rl.T).as_quat(); tw = 2 * math.atan2(t[:3] @ ax, t[3]); tw = (tw + math.pi) % (2 * math.pi) - math.pi      # (the forearm turns along with the hand)
    for n, k in (('lowerarm_twist_01', .67), ('lowerarm_twist_02', .33)):
        if f'{n}_{sd}' in out: m = out[f'{n}_{sd}'] = out[f'{n}_{sd}'].copy(); m[:3, :3] = rv(ax * tw * k) @ m[:3, :3]
    a = out[f'hand_{sd}'][:3, :3] @ AXIS[sd]
    for i, f in enumerate(FING):
        if abs(q[7 + i]) > 1e-6:
            for j, k in ((1, 1.), (2, .6), (3, .4)):
                top = f'{f}_0{j}_{sd}'; K = out[top][:3, 3].copy(); R = rv(-a * q[7 + i] * k)
                for n in hand:
                    if under(n, top): m = out[n].copy(); m[:3, :3] = R @ m[:3, :3]; m[:3, 3] = K + R @ (m[:3, 3] - K); out[n] = m
    return out


def outward(pose, sd, more, way=0):
    """away from the leg the hand is at; on a thigh also up, but round the knee just away from it"""
    if more.get('out') == 'chest': return un(pose['spine_04'][:3, :3] @ cm.turn(REF['spine_04']['world']['rotation_quat_xyzw']).T @ np.array([0, 1., 0]))
    if 'out' in more: return un(np.array(more['out'], float))
    C = pose[f'middle_01_{sd}'][:3, 3] + way; best = None
    for x, k in (('thigh_l', 'calf_l'), ('calf_l', 'foot_l'), ('thigh_r', 'calf_r'), ('calf_r', 'foot_r')):
        a, b = pose[x][:3, 3], pose[k][:3, 3]; t = np.clip((C - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); v = C - a - (b - a) * t; L = np.linalg.norm(v)
        if best is None or L < best[0]: best = L, un(v), un(b - a), (.8 * min(1, (1 - t) / .2) if x.startswith('thigh') else 0)
    _, v, along, up = best; z = np.array([0, 0, 1.]); return un(v + up * (z - along * (z @ along)))


class Moment:
    """one picture: how deep do the points of this arm lie under the surface"""
    def __init__(s, pose, sd, bodies, more, way=0, t=0):
        s.pose, s.sd, s.bodies, s.b = pose, sd, bodies, []; C = pose[f'middle_01_{sd}'][:3, 3]
        for B in bodies:
            V = B.put(pose); near = B.arms[sd][1]; near = near[np.linalg.norm(V[near].mean(1) - C, axis=1) < 38]
            for g in [more] + [g for g in more.get('also', []) if g['when'][0] <= t <= g['when'][1]]:
                on = g.get('on', LEGS); F = near[B.on(on)[near[:, 0]]]; s.b.append((B, BVHTree.FromPolygons(V.tolist(), F.tolist()), outward(pose, sd, g, way), 1. if on == LEGS else 3.5))
    def points(s, q): p = moved(s.pose, s.sd, q); P = {B: B.put(p, B.pts[s.sd]) for B in s.bodies}; return [P[b[0]] for b in s.b]
    def deep(s, P):
        """Up from every point: as long as it goes OUT of something the point was inside (also out of the next layer over it). If it comes
        from outside into something, that only hangs over the hand, like the chest over a hand on the knee."""
        out = []
        for (B, tree, way_out, thick), p in zip(s.b, P):
            u = way_out.tolist(); ux, uy, uz = u
            for o in (p - way_out * MARGIN).tolist():
                deep, way, into = -1., 0., None
                while way < FAR:
                    at, n, _, d = tree.ray_cast(o, u, FAR - way)
                    if at is None: break
                    way += d + .002; o = [o[0] + ux * (d + .002), o[1] + uy * (d + .002), o[2] + uz * (d + .002)]
                    if n[0] * ux + n[1] * uy + n[2] * uz > 0:
                        if into is not None and way - into > thick: break      # (something thick: the hand is under it, not in it; armour is a shell)
                        deep, into = way - MARGIN, None
                    elif into is None: into = way
                    else: break
                out.append(deep)
        return np.array(out)
    def free(s, q, stiff=False, rounds=14):
        q = q.copy(); top = np.r_[[14.] * 3, [.6] * 3, .9, [.45] * 5]
        for _ in range(rounds):
            P = s.points(q); r = s.deep(P); on = r > -MARGIN
            if not (r > .1).any(): break
            U = np.concatenate([np.repeat(b[2][None], len(p), 0) for b, p in zip(s.b, P)])[on]; p0 = np.concatenate(P)[on]; J = np.empty((on.sum(), NP))
            for i in range(NP): e = q.copy(); h = .02 if i < 3 else .004; e[i] += h; J[:, i] = ((np.concatenate(s.points(e))[on] - p0) * U).sum(1) / h
            w = np.where(r[on] > 0, 1 + r[on], .3); b = np.maximum(r[on] + MARGIN, 0); J = J / SCALE; J[:, STIFF] *= not stiff; A = (J * w[:, None]).T @ J / w.sum()
            dq = np.linalg.solve(A + .012 * np.eye(NP), J.T @ (w * b) / w.sum() - .0006 * q * SCALE) / SCALE
            dq *= min(1, 2.5 / max(1e-6, np.abs(dq * SCALE).max())); q = np.clip(q + dq, -top, top); q[7:] = np.maximum(q[7:], -.1)
        return q


def work(a, sd, t0, t1, more, bodies, fps=30, step=3):
    N = len(a['pelvis_cm']); loop = bool(a.get('loop')); t1 = (N - 1) / fps if t1 is None else t1
    pick = np.unique(np.r_[np.arange(0, N, step), N - 1]); inside = (pick / fps >= t0) & (pick / fps <= t1)
    def one(x):
        i, q, w = x; m = Moment(cm.anim_pose(REF, a, int(i)), sd, bodies, more, w, i / fps); r0 = float(m.deep(m.points(q)).max()); return m.free(q, more.get('stiff')) if r0 > .1 and not last_look else q, r0
    Q = np.zeros((len(pick), NP)); first = None; W = np.zeros((len(pick), 3))
    if 'way' in more: w = np.array(more['way'], float); W = PchipInterpolator(w[:, 0], w[:, 1:], axis=0)(np.clip(pick / fps, w[0, 0], w[-1, 0])); Q[:, :3] = W
    last_look = False; sig = (3., 2., 1.2) if loop else (1.6, .9, .5)
    if 'elbow' in more: Q[:, 6] = math.radians(more['elbow']); sig = ()
    for sigma in sig + (0,):
        last_look = not sigma; got = cm.run(one, [(i, q, w) for i, q, w, k in zip(pick, Q, W, inside) if k]); r = [g[1] for g in got]
        if first is None: first = r
        if last_look: break
        Q[inside] = [g[0] for g in got]
        if loop: Q[:-1] = gaussian_filter1d(Q[:-1], sigma, axis=0, mode='wrap'); Q[-1] = Q[0]
        else: Q = gaussian_filter1d(Q, sigma, axis=0, mode='nearest')
        Q[~inside] = 0
    return (PchipInterpolator(pick, Q, axis=0)(np.arange(N)) if np.abs(Q).max() > 1e-9 else None), max(first), max(r), pick[inside][int(np.argmax(r))], Q


def write(a, sd, Q, end=None):
    """Q: for every picture how the arm moves -> the turns in the animation"""
    N = len(Q); arm = [n for n in UNDER[sd, 'upperarm'] if n in a['rot']]; new = {n: [] for n in arm}
    for i in range(N):
        pose = cm.anim_pose(REF, a, i); pose = moved(pose, sd, Q[i]) if np.abs(Q[i]).max() > 1e-7 else pose
        for n in arm: new[n].append(R_.from_matrix(pose[REF[n]['parent']][:3, :3].T @ pose[n][:3, :3]).as_quat())
    for n in arm:
        q = np.array(new[n]); old = np.array(a['rot'][n]); old = np.repeat(old, N, 0) if len(old) == 1 else old
        q[(q * old).sum(1) < 0] *= -1; same = np.abs(Q).max(1) < 1e-7; q[same] = old[same]; q = np.round(q, 5); a['rot'][n] = [q[0].tolist()] if np.abs(q - q[0]).max() < 2e-5 else q.tolist()


def gun_along(d, name, Q, fps=30):
    """The pistol that the guard takes lies on a bone of your animation, in your space: turned 180 degrees from his."""
    a, when = d['anims'][name], d['hand_over']; p = np.array(a['places_cm']['ik_hand_gun']); n = min(len(p), len(Q)); k = np.arange(n) / fps > when['pistol_leaves_your_hand_s']
    p[:n][k] += Q[:n, :3][k] * [-1, -1, 1]; a['places_cm']['ik_hand_gun'] = np.round(p, 3).tolist(); save(files[name][0], name, a)


def save(f, n, a):
    """several of these may run side by side: each puts only its own animation into the file"""
    path = os.path.join(ROOT, 'ArtSource', 'Anims', f)
    with open(os.path.join(tempfile.gettempdir(), f + '.lock'), 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX); now = json.load(open(path, encoding='utf-8')); now['anims'][n] = a
        with open(path + '.tmp', 'w', encoding='utf-8') as out: json.dump(now, out, separators=(',', ':'))
        os.replace(path + '.tmp', path)


def join(a, b, seconds=.5, fps=30):
    """the end of a goes over into the first picture of b"""
    N = len(a['pelvis_cm']); n = int(seconds * fps)
    for name, q in a['rot'].items():
        if name not in b['rot']: continue
        end = np.array(b['rot'][name][0]); q = np.array(q); q = np.repeat(q, N, 0) if len(q) == 1 else q
        for i in range(N - n, N):
            w = (i - (N - n) + 1) / n; w = w * w * (3 - 2 * w); e = end if end @ q[i] > 0 else -end; v = q[i] * (1 - w) + e * w; q[i] = v / np.linalg.norm(v)
        q = np.round(q, 5); a['rot'][name] = [q[0].tolist()] if np.abs(q - q[0]).max() < 2e-5 else q.tolist()


if __name__ == '__main__':
    args = [x for x in sys.argv[1:] if not x.startswith('--')]; look = '--look' in sys.argv; files = {}; cache = {}
    for f in sorted(os.listdir(os.path.join(ROOT, 'ArtSource', 'Anims'))):
        if f.endswith('.json'):
            d = json.load(open(os.path.join(ROOT, 'ArtSource', 'Anims', f), encoding='utf-8'))
            for n in d.get('anims', {}): files[n] = f, d
    for n in args or JOBS:
        f, d = files[n]; a = d['anims'][n]; changed = False
        who = [(c, n.startswith('A_FP_')) for c in cm.players(n)]; bodies = [cache.setdefault(w, None) or cache.update({w: Body(*w)}) or cache[w] for w in who]
        for sd, t0, t1, more in JOBS[n]:
            Q, before, after, at, q = work(a, sd, t0, t1, more, bodies)
            print(f"{n} {'left' if sd == 'l' else 'right'}: {before:.1f} cm under the surface -> {after:.1f} (picture {at})" + (f"   way {np.linalg.norm(q[:, :3], axis=1).max():.1f} cm, turn {np.degrees(np.linalg.norm(q[:, 3:6], axis=1).max()):.0f}, elbow {np.degrees(np.abs(q[:, 6]).max()):.0f}, fingers {np.round(np.degrees(q[:, 7:].max(0)))}" if Q is not None else ''), flush=True)
            if Q is not None and before > .5 and not look: 
                write(a, sd, Q); changed = True
                if more.get('both'): way = np.zeros_like(Q); way[:, :3] = Q[:, :3]; write(a, 'r' if sd == 'l' else 'l', way)
                if 'gun' in more: gun_along(files[more['gun']][1], more['gun'], Q)
        if n in LAST and changed: join(a, files[LAST[n]][1]['anims'][LAST[n]])
        if changed: save(f, n, a)
