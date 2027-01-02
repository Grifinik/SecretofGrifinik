"""People at work (A_Work_*), loops for the whole body. Body space of the mannequin: +X left, +Y ahead, +Z up (cm).
python work.py   writes ../work_anims.json"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from rig import *

A_ = lambda *v: np.array(v, float)
TAU = 2 * math.pi
# he kneels on his right knee before a wheel (its middle is 50 cm high, its tyre 62 cm in front of him): the lamp in the left hand, the right hand at the nuts
KNEEL = dict(pel=(-3, 2, 48), pel_r=(-13, -2, 2), spine=(-22, 2, 0), head=(-26, 4, 2), clav_l=(4, 8), clav_r=(6, 12), toe_l=0, toe_r=52,
             foot_l=(18, 38, 8.2), foot_r_l=(0, 0, -10), knee_l=(.2, 1, .4), foot_r=(-13, -34, 13), foot_r_r=(-68, 0, 8), knee_r=(-.12, 1, -.3),
             hand_l=(33, 45, 79), elb_l=(.9, -.3, -.75), fdir_l=(-.3, .72, .62), palm_l=(-.82, -.55, .12), curl_l=(58, 6, 34),
             hand_r=(-10, 49.3, 60), elb_r=(-1, -.6, .1), fdir_r=(.25, .95, -.05), palm_r=(.93, -.25, -.2), curl_r=(44, 8, 30))
# he stands and writes on a clipboard
WRITE = dict(pel=(.8, -1, 91), pel_r=(-1, -1, 6), spine=(-9, 0, -3), head=(-27, 3, 2), clav_l=(1, 4), clav_r=(1, 5), toe_l=0, toe_r=0,
             foot_l=(14, 6, 8), foot_r_l=(0, 0, -14), knee_l=(.3, 1, 0), foot_r=(-13, -6, 8), foot_r_r=(0, 0, 22), knee_r=(-.4, 1, 0),
             hand_l=(11, 25, 107), elb_l=(.62, -.8, -.6), fdir_l=(-.5, .8, .3), palm_l=(-.2, -.45, .87), curl_l=(14, 20, 8),
             hand_r=(-9, 24, 116.5), elb_r=(-.75, -.6, -.55), fdir_r=(.62, .66, -.42), palm_r=(.45, -.15, -.88), curl_r=(46, 24, 34))
# he stands at the bench (its top is 93 cm high) and wipes a rifle that lies before him
WIPE = dict(pel=(0, -2, 92.3), pel_r=(-6, 0, 0), spine=(-19, 0, 0), head=(-36, 0, 0), clav_l=(0, 7), clav_r=(0, 7), toe_l=0, toe_r=0,
            foot_l=(13, 0, 8), foot_r_l=(0, 0, -12), knee_l=(.25, 1, 0), foot_r=(-14, -12, 8), foot_r_r=(0, 0, 16), knee_r=(-.3, 1, 0),
            hand_l=(25, 40, 104), elb_l=(.9, -.7, -.35), fdir_l=(-.42, .85, -.3), palm_l=(-.12, -.3, -.95), curl_l=(30, 8, 18),
            hand_r=(-8, 41, 104.5), elb_r=(-.9, -.7, -.3), fdir_r=(.35, .88, -.3), palm_r=(.12, -.3, -.95), curl_r=(24, 6, 16))


def sm(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)


def pulse(t, a, b, c, d):       # 0 before a, 1 from b to c, 0 after d
    return sm((t - a) / (b - a)) * (1 - sm((t - c) / (d - c)))


def kneel(t, u):
    p = {k: np.asarray(v, float) for k, v in KNEEL.items()}; br = math.sin(TAU * 2 * u)
    # three pulls at a nut, then the hand goes to the next one; the lamp follows
    nxt = pulse(t, 3.4, 4.0, 6.9, 7.6); a = 0.0
    for s in (.5, 1.35, 2.2, 4.2, 5.05, 5.9): a += pulse(t, s, s + .38, s + .42, s + .8)
    hub = A_(-10, 49.3, 60) * (1 - nxt) + A_(-4, 45, 47) * nxt
    p['hand_r'] = hub + A_(-7.5 * a, -1.5 * a, -6.5 * a + .6 * pulse(t, 3.3, 3.5, 3.7, 4.0) * 8)
    p['fdir_r'] = A_(.25 - .1 * a, .95, -.05 - .25 * a); p['palm_r'] = A_(.93, -.25, -.2 + .3 * a)
    p['spine'] = p['spine'] + A_(-.8 * br - 1.6 * a - 3.0 * nxt, -2.5 * nxt, 1.5 * a + 2.0 * nxt); p['head'] = p['head'] + A_(-3 * nxt, 3 * nxt, 4 * nxt) + A_(0, -4, -3) * pulse(t, 2.9, 3.3, 3.5, 4.1)
    p['hand_l'] = p['hand_l'] + A_(-2 * nxt, 2 * nxt, -4 * nxt + .5 * br); p['fdir_l'] = p['fdir_l'] + A_(.05, 0, -.16) * nxt
    p['clav_r'] = p['clav_r'] + A_(.5 * br, 2 * a); p['pel'] = p['pel'] + A_(0, .8 * a, -.4 * a)
    return p


def write(t, u):
    p = {k: np.asarray(v, float) for k, v in WRITE.items()}; br = math.sin(TAU * 2 * u); sw = math.sin(TAU * u)
    # a line, then he looks up at the car, then another line
    up = pulse(t, 2.9, 3.35, 4.9, 5.4); pen = 1 - pulse(t, 2.7, 2.95, 5.3, 5.6)
    row = (t % 1.45) / 1.45; x = 5.5 * sm(min(row / .82, 1)) * (1 - sm((row - .84) / .16))
    p['hand_r'] = p['hand_r'] + pen * A_(x - 3 + .28 * math.sin(TAU * 4.5 * t), .30 * math.sin(TAU * 5.7 * t + 1), .1) + (1 - pen) * A_(-5, 1, 4.5)
    p['head'] = p['head'] + up * A_(25, -2, -7) + A_(.5 * br, 0, .5 * x * pen); p['spine'] = p['spine'] + A_(.7 * br + 2 * up, .5 * sw, -2 * up)
    p['hand_l'] = p['hand_l'] + A_(0, 0, .35 * br - 1.5 * up); p['clav_l'] = p['clav_l'] + A_(.6 * br, 0); p['clav_r'] = p['clav_r'] + A_(.6 * br, 0)
    p['pel'] = p['pel'] + A_(.9 * sw, 0, 0); p['pel_r'] = p['pel_r'] + A_(0, -.6 * sw, 0)
    return p


def wipe(t, u):
    p = {k: np.asarray(v, float) for k, v in WIPE.items()}; br = math.sin(TAU * 2 * u); sw = math.sin(TAU * u)
    # along the barrel and back, then he bends over it and looks, then again
    look = pulse(t, 4.3, 4.9, 6.2, 6.8); go = 1 - look; x = math.sin(TAU * t * 8 / 8.0) if t < 4.5 else math.sin(TAU * (t - 7.2)) if t > 6.2 else 0.0
    x = math.sin(TAU * round(8 * .9) / 8.0 * t) * go
    p['hand_r'] = p['hand_r'] + A_(-9 * x - 5 * look, 1.2 * x, .3 * abs(x)); p['spine'] = p['spine'] + A_(-.6 * br - 7 * look, 1.0 * x, -1.6 * x); p['head'] = p['head'] + A_(-4 * look, 4 * look, -2.0 * x)
    p['hand_l'] = p['hand_l'] + A_(.4 * x, 0, 0); p['clav_r'] = p['clav_r'] + A_(.4 * br, -2 * x); p['pel'] = p['pel'] + A_(.7 * sw, 1.5 * look, -.5 * look)
    return p


WORK = {'A_Work_Kneel': (kneel, 8.0), 'A_Work_Write': (write, 8.7), 'A_Work_Wipe': (wipe, 8.0)}


def play(name, fps=30):
    f, dur = WORK[name]; n = int(round(dur * fps)); out = []
    for i in range(n + 1):
        t = (i % n) / fps; p = f(t, t / dur); p['toe_l'], p['toe_r'] = float(p['toe_l']), float(p['toe_r'])
        loc, pel, pos, rot = solve(p); out.append(dict(t=i / fps, loc=loc, pel=pel, pos=pos, rot=rot, far=p.get('_far', []), tw=(p['_tw_l'], p['_tw_r'])))
    return out


def held(name):
    """What lies in the left hand: (mesh, bone, place in the bone, turn in the bone as a quaternion x, y, z, w). The same in Unreal."""
    mesh, along, x, up = {'A_Work_Kneel': ('SM_Flashlight', 7.5, None, (0, 0, 1)), 'A_Work_Write': ('SM_Clipboard', 12.0, (-.97, -.24, 0), None)}.get(name, (None,) * 4)
    if not mesh: return None
    p = WORK[name][0](0.0, 0.0); loc, pel, pos, rot = solve({**p, 'toe_l': float(p['toe_l']), 'toe_r': float(p['toe_r'])}); f, n = un(p['fdir_l']), un(p['palm_l'])
    at = pos['hand_l'] + f * along + n * (4.2 if x is None else 3.4)
    if x is None:       # the lamp shines on the nuts (its glass is at +X); its pivot is its underside
        x = un(A_(-7, 52, 56) - at); z = un(np.asarray(up, float) - x * (x @ np.asarray(up, float))); at = at - z * 2.8 + x * 2.0
    else:               # the board lies on the hand and looks at his eyes; its clip is away from him
        x = un(x); z = un(pos['head'] + A_(0, 8, 6) - at); z = un(z - x * (x @ z))
    y = np.cross(z, x); q = m2q(np.stack([x, y, z], 1)); h = rot['hand_l']
    return mesh, 'hand_l', qr(qi(h), at - pos['hand_l']).round(3).tolist(), qm(qi(h), q).round(5).tolist()


if __name__ == '__main__':
    D = {'fps': 30, 'note': 'People at work, whole body, loops (ArtSource/Anims/scripts/work.py). Same layout as story_anims.json.', 'anims': {}}
    for n in WORK:
        rows = play(n); tr = {}
        for b in SK.order:
            if b == 'root': continue
            q = np.array([r['loc'][b] for r in rows])
            for i in range(1, len(q)):
                if q[i] @ q[i - 1] < 0: q[i] = -q[i]
            q = np.round(q, 5); tr[b] = [q[0].tolist()] if np.abs(q - q[0]).max() < 2e-5 else q.tolist()
        D['anims'][n] = {'base': '/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle.MM_Idle', 'frames': len(rows), 'loop': True, 'held': held(n), 'pelvis_cm': np.round([r['pel'] for r in rows], 3).tolist(), 'rot': tr}
        far = [(round(g['t'], 2), x) for g in rows for x in g['far']]
        fast = [round(max(float(np.linalg.norm(a['pos']['hand_' + s] - b['pos']['hand_' + s])) * 30 for a, b in zip(rows, rows[1:]))) for s in 'lr']
        print(n, len(rows), 'frames; out of reach', len(far), far[:3], '; fastest hands', fast, 'cm/s; twist of the forearms', [(round(min(g['tw'][i] for g in rows)), round(max(g['tw'][i] for g in rows))) for i in (0, 1)])
    json.dump(D, open(os.path.join(HERE, '..', 'work_anims.json'), 'w'), separators=(',', ':'))
