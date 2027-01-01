"""Bronn's shove (A_Bronn_Shove, Mission 3, the school): he runs in, plants his left foot, his left palm goes into your chest and throws you back; the right hand pulls the rifle aside.
Body space of the mannequin: +X his left, +Y ahead, +Z up (cm); you stand 94 cm in front of him, he is scaled 1.1 in the game (so 85 here)."""
import copy, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from rig import *
RH = (A([-17.71, 8.46, 139.81]), qn([0.0414, -0.1712, 0.6348, -0.7523])); RA = A([-15.2, 22.5, 148.3])       # the rifle in the right hand (school_scene.py: RIFLE_HAND, RIFLE_AT)
QY90 = ax((0, 0, 1), 90)


def K(base=None, **k):
    p = copy.deepcopy(base) if base else {}; p.update({a: (np.asarray(v, float) if not np.isscalar(v) else float(v)) for a, v in k.items()}); return p


T = 1.0
BAR, UPA = A([1., 0, 0]), A([0, 0, 1.])       # the barrel and the top of SM_Rifle_Faction
REL = qn(qm(qi(RH[1]), QY90)); OFF = qr(qi(RH[1]), RA - RH[0])
def hold(grip, along, up):
    """where the right hand is when the rifle lies like this -> hand_r, fdir_r, palm_r"""
    q = fq(BAR, UPA, A(along, float), A(up, float)); h = qn(qm(q, qi(REL))); D = qm(h, qi(SK.W['hand_r'][0])); f0, n0 = SK.fing['r']; return dict(hand_r=A(grip, float), fdir_r=qr(D, f0), palm_r=qr(D, n0))
def fore(grip, along, up, far=30):      # where the left hand holds the rifle
    q = fq(BAR, UPA, A(along, float), A(up, float)); h = qn(qm(q, qi(REL))); return A(grip, float) + qr(h, OFF) + un(along) * far + A([2, 0, -3])
R0 = ((-16, 24, 112), (.45, .8, .1), (0, -.1, 1)); R1 = ((-27, 8, 106), (.0, .75, .62), (0, -.6, .75)); R2 = ((-33, -8, 104), (-.35, .55, .78), (-.1, -.8, .6)); R3 = ((-22, 18, 110), (.35, .85, .2), (0, -.2, 1))
RUN = K(pel=(0, 2, 88), pel_r=(-9, 0, 8), spine=(-12, 0, -10), head=(-4, 0, 0), clav_l=(0, 6), clav_r=(0, 4), **hold(*R0),
        hand_l=fore(*R0), elb_l=(.7, -.5, -.7), fdir_l=(-.5, .7, .35), palm_l=(-.55, -.2, .8), curl_l=(38, 6, 22), curl_r=(52, 6, 30), elb_r=(-.8, -.6, -.5),
        foot_l=(8, 4, 20), foot_r_l=(-38, 0, 0), knee_l=(.1, 1, .1), toe_l=18, foot_r=(-9, -12, 11), foot_r_r=(-12, 0, 6), knee_r=(-.15, 1, 0), toe_r=10)
WIND = K(RUN, pel=(1, 4, 84), pel_r=(-10, 0, -10), spine=(-8, 2, -20), head=(-3, 0, 0), clav_l=(4, -6), **hold(*R1),
         hand_l=(17, 26, 124), elb_l=(.9, -.9, -.35), fdir_l=(-.25, .35, 1), palm_l=(-.1, 1, -.2), curl_l=(2, 10, 2), elb_r=(-.9, -.8, -.2),
         foot_l=(9, 34, 14), foot_r_l=(16, 0, 2), toe_l=-6, foot_r=(-10, -30, 13), foot_r_r=(-34, 0, 10), toe_r=30)
HITS = K(WIND, pel=(0, 14, 82), pel_r=(-12, 0, 4), spine=(-12, 0, 14), head=(-3, 0, 0), clav_l=(4, 16), **hold(*R2),
         hand_l=(5, 62, 127), elb_l=(1, -.5, -.5), fdir_l=(-.2, .28, 1), palm_l=(0, 1, -.15), curl_l=(-6, 14, -4),
         foot_l=(9, 37, 8.3), foot_r_l=(0, 0, 2), toe_l=0, foot_r=(-10, -31, 15), foot_r_r=(-40, 0, 12), toe_r=36)
PUSH = K(HITS, pel=(-1, 25, 81), pel_r=(-17, 0, 14), spine=(-20, -1, 26), head=(-6, 0, 2), clav_l=(3, 24), hand_l=(5, 92, 128), elb_l=(1, -.1, -.9), fdir_l=(-.15, .45, .9), palm_l=(0, .95, -.35),
         foot_r=(-10, -29, 17), foot_r_r=(-48, 0, 12), toe_r=42)
OUT = K(PUSH, pel=(-1, 27, 82), spine=(-19, 0, 24), hand_l=(9, 93, 121), fdir_l=(-.1, .7, .6), palm_l=(0, .7, -.7), curl_l=(6, 12, 6))
BACK = K(RUN, pel=(0, 24, 86), pel_r=(-10, 0, -4), spine=(-12, 0, 6), **hold(*R3), hand_l=fore(*R3), foot_l=(9, 30, 8.3), foot_r_l=(-4, 0, 0), toe_l=2, foot_r=(-9, 8, 22), foot_r_r=(-30, 0, 4), toe_r=14)
KEYS = [(0, RUN), (.26, WIND), (.45, HITS), (.61, PUSH), (.72, OUT), (T, BACK)]
def play():
    out = []
    for p in animate(KEYS, T, delay={'head': .02, 'curl_l': .01}):
        loc, pel, pos, rot = solve(p); out.append(dict(t=p['t'], loc=loc, pel=pel, pos=pos, rot=rot, far=p.get('_far', []), tw=(p['_tw_l'], p['_tw_r'])))
    return out
if __name__ == '__main__':      # writes it into ../soldier_anims.json
    rows = play(); f = os.path.join(HERE, '..', 'soldier_anims.json'); D = json.load(open(f)); tr = {}
    for b in [b for b in SK.order if b != 'root' and not b.startswith('ik_') and b not in ('interaction', 'center_of_mass')]:
        q = np.array([r['loc'][b] for r in rows])
        for i in range(1, len(q)):
            if q[i] @ q[i - 1] < 0: q[i] = -q[i]
        q = np.round(q, 5); tr[b] = [q[0].tolist()] if np.abs(q - q[0]).max() < 2e-5 else q.tolist()
    D['anims']['A_Bronn_Shove'] = {'base': '/Game/Characters/Mannequins/Anims/Rifle/MF_Rifle_Idle_ADS.MF_Rifle_Idle_ADS', 'frames': len(rows), 'loop': False, 'pelvis_cm': np.round([r['pel'] for r in rows], 3).tolist(),
        'what': "Bronn runs in, plants his left foot, throws you back with his left palm (on your chest at 0.45 s, arm straight at 0.61 s) and pulls the rifle aside", 'touches_you_s': .45, 'rot': tr}
    json.dump(D, open(f, 'w'), separators=(',', ':'))
    far = {e: max(x for g in rows for a, x in g['far'] if a == e) for g in rows for e, _ in g['far']}; low = min(float(g['pos'][b][2]) for g in rows for b in ('ball_l', 'ball_r'))
    print(len(rows), 'frames; out of reach', far, '; lowest ball of a foot', round(low, 1), 'cm; biggest step of a hand', round(max(float(np.linalg.norm(a['pos']['hand_' + s] - b['pos']['hand_' + s])) for a, b in zip(rows, rows[1:]) for s in 'lr'), 1), 'cm')
