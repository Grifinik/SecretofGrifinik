"""How the dead lie (A_Dead_*): poses for the whole body, one frame each. In the game they are the first moment of a body that goes limp 0.3 s later,
so the floor puts right what floats a little. A_Dead_..._M is the same man in the mirror. Body space of the mannequin: +X left, +Y ahead, +Z up (cm); the chest lies at the origin.
python dead.py   writes ../dead_anims.json"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from rig import *

UP, DOWN = (0, 0, 1), (0, 0, -1)
POSE = {
    # on his back, thrown down: the arms wide, the right knee fallen outwards
    'A_Dead_Wide': dict(pel=(0, 25, 20), pel_r=(88, 0, 0), spine=(3, 2, 7), head=(82, 50, 0), clav_l=(4, 0), clav_r=(16, 0), toe_l=0, toe_r=0,
                        hand_l=(62, -8, 6.5), elb_l=(0, 1, .25), fdir_l=(1, .35, .05), palm_l=UP, curl_l=(26, 12, 20), hand_r=(-36, -72, 7.5), elb_r=(-1, .1, .1), fdir_r=(-.15, -1, 0), palm_r=UP, curl_r=(34, 10, 24),
                        foot_l=(20, 108, 12), foot_r_l=(66, 48, 0), knee_l=(.3, 0, 1), foot_r=(-30, 84, 10), foot_r_r=(40, -70, 20), knee_r=(-1, 0, .3)),
    # on his back, the right hand on the wound, the left knee still up
    'A_Dead_Wound': dict(pel=(0, 25, 20), pel_r=(88, 5, 0), spine=(-4, 0, -4), head=(74, -42, 0), clav_l=(0, 0), clav_r=(0, 8), toe_l=0, toe_r=0,
                         hand_l=(40, 22, 6.5), elb_l=(1, 0, .3), fdir_l=(.45, 1, 0), palm_l=(1, 0, -.8), curl_l=(30, 10, 22), hand_r=(4, 8, 37), elb_r=(-1, -.1, -.1), fdir_r=(.9, .3, -.1), palm_r=DOWN, curl_r=(18, 14, 16),
                         foot_l=(20, 74, 11), foot_r_l=(4, 6, -14), knee_l=(.35, .1, 1), foot_r=(-16, 110, 12), foot_r_r=(64, -46, 0), knee_r=(-.3, 0, 1)),
    # rolled up on his left side
    'A_Dead_Curled': dict(pel=(0, 24, 26), pel_r=(90, 78, 0), spine=(-34, 4, 0), head=(104, 84, 0), clav_l=(0, 22), clav_r=(0, 24), toe_l=0, toe_r=0,
                          hand_l=(52, -34, 6.5), elb_l=(.2, 1, 0), fdir_l=(.8, -.6, 0), palm_l=UP, curl_l=(48, 14, 34), hand_r=(44, -2, 8.5), elb_r=(.1, .6, .9), fdir_r=(.7, .6, -.2), palm_r=DOWN, curl_r=(30, 10, 24),
                          foot_l=(26, 74, 10), foot_r_l=(62, 84, -24), knee_l=(1, -.1, 0), foot_r=(36, 88, 13), foot_r_r=(66, 78, -18), knee_r=(1, -.2, .25)),
    # on his face, one arm stretched out: he still tried to get away
    'A_Dead_Crawl': dict(pel=(0, -25, 23), pel_r=(-88, 0, 0), spine=(4, 0, -6), head=(-80, 66, 0), clav_l=(0, 0), clav_r=(24, 4), toe_l=0, toe_r=0,
                         hand_l=(36, -26, 6.5), elb_l=(1, 0, .25), fdir_l=(.25, -1, 0), palm_l=UP, curl_l=(32, 10, 24), hand_r=(-27, 74, 5.5), elb_r=(-1, .1, .1), fdir_r=(.1, 1, 0), palm_r=DOWN, curl_r=(22, 6, 12),
                         foot_l=(16, -110, 12), foot_r_l=(-150, -28, 0), knee_l=(.3, 0, -1), foot_r=(-44, -72, 11), foot_r_r=(-140, 62, 30), knee_r=(-1, .4, -.1)),
    # on his face, fallen like a sack, both hands by the head
    'A_Dead_Face': dict(pel=(0, -25, 24), pel_r=(-90, 8, 0), spine=(-3, 3, 8), head=(-84, -62, 0), clav_l=(10, 2), clav_r=(4, 2), toe_l=0, toe_r=0,
                        hand_l=(34, 52, 5.5), elb_l=(1, -.3, .1), fdir_l=(-.35, 1, 0), palm_l=DOWN, curl_l=(20, 8, 14), hand_r=(-44, 20, 5.5), elb_r=(-.6, -1, .2), fdir_r=(-.3, 1, 0), palm_r=DOWN, curl_r=(36, 8, 24),
                        foot_l=(24, -108, 12), foot_r_l=(-152, -34, 0), knee_l=(.3, 0, -1), foot_r=(-3, -111, 12), foot_r_r=(-150, 30, 0), knee_r=(-.2, 0, -1)),
    # half on his right side, the upper leg and arm fallen over
    'A_Dead_Side': dict(pel=(0, 23, 27), pel_r=(90, -58, 0), spine=(-8, -4, 12), head=(88, -74, 0), clav_l=(0, 20), clav_r=(20, 6), toe_l=0, toe_r=0,
                        hand_l=(-34, -14, 8.5), elb_l=(.1, .8, .8), fdir_l=(-.9, .35, -.25), palm_l=DOWN, curl_l=(28, 10, 20), hand_r=(-34, -66, 6.5), elb_r=(-.7, .6, 0), fdir_r=(-.5, -1, 0), palm_r=UP, curl_r=(40, 12, 28),
                        foot_l=(-40, 82, 11), foot_r_l=(66, -74, 22), knee_l=(-1, -.1, .35), foot_r=(-2, 110, 11), foot_r_r=(62, -66, 0), knee_r=(-.8, 0, .2)),
}


def mirror(p):
    q = {}
    for k, v in p.items():
        k2 = k[:-2] + ('_r' if k.endswith('_l') else '_l') if k[-2:] in ('_l', '_r') and k != 'pel_r' else k
        if isinstance(v, tuple) and len(v) == 3 and not k.startswith('curl'):
            v = (v[0], -v[1], -v[2]) if k in ('pel_r', 'spine', 'head', 'foot_r_l', 'foot_r_r') else (-v[0], v[1], v[2])
        q[k2] = v
    return q


POSE.update({n + '_M': mirror(p) for n, p in list(POSE.items())})


def play(name):
    p = {k: np.asarray(v, float) for k, v in POSE[name].items()}; p['toe_l'], p['toe_r'] = float(p['toe_l']), float(p['toe_r'])
    loc, pel, pos, rot = solve(p)
    return [dict(t=t, loc=loc, pel=pel, pos=pos, rot=rot, far=p.get('_far', []), tw=(p['_tw_l'], p['_tw_r'])) for t in (0.0, 1 / 30)]


if __name__ == '__main__':
    D = {'fps': 30, 'note': 'How the dead lie, one pose each (ArtSource/Anims/scripts/dead.py). Same layout as story_anims.json.', 'anims': {}}
    for n in POSE:
        rows = play(n); r = rows[0]
        D['anims'][n] = {'base': '/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle.MM_Idle', 'frames': 2, 'loop': True, 'pelvis_cm': np.round([r['pel'], r['pel']], 3).tolist(),
                         'lies': {b: np.round(r['pos'][b], 1).tolist() for b in ('head', 'pelvis', 'hand_l', 'hand_r', 'calf_l', 'calf_r', 'ball_l', 'ball_r')},   # for check_level.py
                         'rot': {b: [np.round(r['loc'][b], 5).tolist()] for b in SK.order if b != 'root'}}
        low = sorted((round(float(r['pos'][b][2]), 1), b) for b in SK.order if b != 'root' and 'root' not in b and not b.startswith('ik'))[:3]
        ch = (r['pos']['pelvis'] + r['pos']['spine_05']) / 2
        print(n, 'out of reach', r['far'], '; lowest', low, '; chest', ch.round(), '; head', r['pos']['head'].round(), '; twist', [round(float(x)) for x in r['tw']])
    json.dump(D, open(os.path.join(HERE, '..', 'dead_anims.json'), 'w', newline='\n'), separators=(',', ':'))
