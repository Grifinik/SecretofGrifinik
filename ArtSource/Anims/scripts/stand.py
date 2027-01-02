"""How somebody stands when he has nothing to do, if it is not like everybody (MM_Idle): loops for the whole body. Body space of the mannequin: +X left,
+Y ahead, +Z up (cm). GrifinikStoryAnim.cpp (OwnWay) plays them for the girl and the General instead of MM_Idle.
python stand.py   writes ../stand_anims.json"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from rig import *

A_ = lambda *v: np.array(v, float)
TAU = 2 * math.pi
# the girl: weight on the right leg, the left hand holds the sleeve of her right arm in front of her; she doesn't know where to put her hands.
# Her cardigan is wide (34 cm, its front at y = 13 to 15): both elbows stay beside and in front of it. A hand that reaches further across pulls the elbow
# through her chest (Alex saw that on 2 Jan 2027: hand_l was at -15, 19, 105 and half of the forearm inside her). The sleeve is 11 to 12 cm thick, no
# hand closes round it: palm and fingers lie ON it, every finger by itself (fing_l, found by a search against the cloth), the thumb on the other side
GIRL = dict(pel=(-2.6, 0, 94), pel_r=(-2, 3.2, 4), spine=(-4, -4.5, -5), head=(-7, 2, 0), clav_l=(2, 11), clav_r=(1, 7), toe_l=0, toe_r=0,
            foot_l=(10, 7, 8), foot_r_l=(0, 0, -14), knee_l=(.12, 1, 0), foot_r=(-8, -3, 8), foot_r_r=(0, 0, 9), knee_r=(-.08, 1, 0),
            hand_l=(-7.88, 24.1, 110.1), elb_l=(.9, .5, -.5), fdir_l=(-.959, .271, -.079), palm_l=(-.175, -.791, -.586), curl_l=(0, 50, 20),
            fing_l={'index': (-5, 16, 10), 'middle': (5, 10, 6), 'ring': (5, 22, 13), 'pinky': (0, 10, 6)},
            hand_r=(-10, 23.4, 97), elb_r=(-1, -.25, -.1), fdir_r=(.32, .14, -.93), palm_r=(.45, -.88, 0), curl_r=(30, 3, 26))
# the General: feet apart, chest out, one hand holds the other behind his back
GENERAL = dict(pel=(0, 1, 92.6), pel_r=(1, 0, 0), spine=(4, 0, 0), head=(-1, 0, 0), clav_l=(0, -9), clav_r=(0, -9), toe_l=0, toe_r=0,
               foot_l=(16, 1, 8), foot_r_l=(0, 0, -20), knee_l=(.3, 1, 0), foot_r=(-16, 1, 8), foot_r_r=(0, 0, 20), knee_r=(-.3, 1, 0),
               hand_l=(5, -24, 92), elb_l=(1, -.55, -.1), fdir_l=(-.8, -.1, -.6), palm_l=(-.1, -1, .1), curl_l=(22, 6, 16),
               hand_r=(-6, -29, 95), elb_r=(-1, -.55, -.1), fdir_r=(.85, -.1, -.45), palm_r=(.05, -1, .1), curl_r=(40, 8, 30))


def girl(t, u):
    p = {k: v if isinstance(v, dict) else np.asarray(v, float) for k, v in GIRL.items()}
    br, sw, s2 = math.sin(TAU * 2 * u), math.sin(TAU * u), math.sin(TAU * u + 1.9)
    _, _, pos0, rot0 = solve(dict(p, toe_l=0., toe_r=0.))
    p['pel'] = p['pel'] + A_(.7 * sw, .3 * s2, .12 * sw); p['pel_r'] = p['pel_r'] + A_(0, -.5 * sw, .8 * s2)
    p['spine'] = p['spine'] + A_(-.9 * br, .6 * sw, .8 * s2); p['clav_l'] = p['clav_l'] + A_(.8 * br, 0); p['clav_r'] = p['clav_r'] + A_(.8 * br, 0)
    p['head'] = p['head'] + A_(.5 * br + .8 * s2, 1.2 * sw, 1.5 * s2)
    # her right hand goes with her chest, and the left one with the sleeve it lies on (or its fingers would slide into the cloth)
    p['hand_r'] = p['hand_r'] + A_(.45 * sw, .3 * br, .4 * br)
    _, _, pos, rot = solve(dict(p, toe_l=0., toe_r=0.)); turn = qm(rot['lowerarm_r'], qi(rot0['lowerarm_r']))
    p['hand_l'] = pos['lowerarm_r'] + qr(turn, p['hand_l'] - pos0['lowerarm_r'])
    for k in ('fdir_l', 'palm_l'): p[k] = qr(turn, p[k])
    return p


def general(t, u):
    p = {k: np.asarray(v, float) for k, v in GENERAL.items()}
    br, sw = math.sin(TAU * 2 * u), math.sin(TAU * u)
    p['pel'] = p['pel'] + A_(.5 * sw, .25 * math.sin(TAU * u + 1), 0); p['spine'] = p['spine'] + A_(.8 * br, .3 * sw, 0)
    p['clav_l'] = p['clav_l'] + A_(.6 * br, 0); p['clav_r'] = p['clav_r'] + A_(.6 * br, 0); p['head'] = p['head'] + A_(-.4 * br, .5 * sw, .8 * sw)
    go = A_(.4 * sw, -.25 * br, .3 * br); p['hand_l'] = p['hand_l'] + go; p['hand_r'] = p['hand_r'] + go
    return p


STAND = {'A_Girl_Idle': (girl, 7.2), 'A_General_Idle': (general, 8.0)}


def play(name, fps=30):
    f, dur = STAND[name]; n = int(round(dur * fps)); out = []
    for i in range(n + 1):
        t = (i % n) / fps; p = f(t, t / dur); p['toe_l'], p['toe_r'] = float(p['toe_l']), float(p['toe_r'])
        loc, pel, pos, rot = solve(p); out.append(dict(t=i / fps, loc=loc, pel=pel, pos=pos, rot=rot, far=p.get('_far', []), tw=(p['_tw_l'], p['_tw_r'])))
    return out


if __name__ == '__main__':
    D = {'fps': 30, 'note': 'Own ways to stand, whole body, loops (ArtSource/Anims/scripts/stand.py). Same layout as story_anims.json.', 'anims': {}}
    for n in STAND:
        rows = play(n); tr = {}
        for b in SK.order:
            if b == 'root': continue
            q = np.array([r['loc'][b] for r in rows])
            for i in range(1, len(q)):
                if q[i] @ q[i - 1] < 0: q[i] = -q[i]
            q = np.round(q, 5); tr[b] = [q[0].tolist()] if np.abs(q - q[0]).max() < 2e-5 else q.tolist()
        D['anims'][n] = {'base': '/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle.MM_Idle', 'frames': len(rows), 'loop': True, 'pelvis_cm': np.round([r['pel'] for r in rows], 3).tolist(), 'rot': tr}
        far = [(round(g['t'], 2), x) for g in rows for x in g['far']]
        print(n, len(rows), 'frames; out of reach', len(far), far[:3], '; twist of the forearms', [(round(min(g['tw'][i] for g in rows)), round(max(g['tw'][i] for g in rows))) for i in (0, 1)])
    json.dump(D, open(os.path.join(HERE, '..', 'stand_anims.json'), 'w', newline='\n'), separators=(',', ':'))
