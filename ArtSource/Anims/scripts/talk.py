"""What hands do while somebody talks (A_Talk_*): short gestures for the arms only. The game (GrifinikStoryAnim.cpp) lays them over the
idle animation of whoever speaks; the arm's other side, legs, back and head go on as they are. Body space of the mannequin: +X left, +Y ahead, +Z up (cm).
python talk.py   writes ../talk_anims.json"""
import copy, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from rig import *
# the idle animation (MM_Idle), first picture: how he stands, and where his hands hang
REST = dict(pel=(1.6, -1.2, 91.1), pel_r=(-1.5, -1, 22.5), spine=(-9.5, 0, 0), head=(-12, 0, 6), toe_l=0, toe_r=0,
            foot_l=(20.5, 11.1, 8), foot_r_l=(0, 0, -4), knee_l=(.2, 1, 0), foot_r=(-10.4, -19.8, 8), foot_r_r=(0, 0, -40), knee_r=(-.5, 1, 0),
            clav_l=(0, 0), hand_l=(26.6, 16.5, 86.9), elb_l=(.7, -.9, -.1), fdir_l=(.15, .26, -.95), palm_l=(-.77, -.57, -.28), curl_l=(16, 6, 14),
            clav_r=(0, 0), hand_r=(-25.7, -4.3, 86.9), elb_r=(-.6, -1, -.1), fdir_r=(-.17, .08, -.98), palm_r=(.98, .11, -.16), curl_r=(16, 6, 14))


def K(**k):
    p = {a: (np.asarray(v, float) if not np.isscalar(v) else float(v)) for a, v in REST.items()}
    p.update({a: np.asarray(v, float) for a, v in k.items()}); return p


def R(hand, fdir, palm, curl=(10, 10, 10), elb=(-.55, -.9, -.45), clav=(2, 2)):
    return dict(hand_r=hand, fdir_r=fdir, palm_r=palm, curl_r=curl, elb_r=elb, clav_r=clav)


def L(hand, fdir, palm, curl=(10, 10, 10), elb=(.55, -.9, -.45), clav=(2, 2)):
    return dict(hand_l=hand, fdir_l=fdir, palm_l=palm, curl_l=curl, elb_l=elb, clav_l=clav)


def other(d):       # the same with the other hand (the left shoulder stands 14 cm further ahead)
    out = {}
    for k, v in d.items():
        v = np.array(v, float)
        if k[:4] in ('hand', 'fdir', 'palm', 'elb_'): v[0] = -v[0]
        if k.startswith('hand'): v[1] += 9
        out[k[:-1] + ('l' if k[-1] == 'r' else 'r')] = v
    return out


# one hand opens toward the other: "you see?"
OPEN = [(0, {}), (.42, R((-24, 20, 108), (.05, .95, .15), (.75, .0, .65))), (.72, R((-25, 27, 113), (-.15, .9, .3), (.35, -.1, .95), (4, 16, 6))),
        (.98, R((-27, 28, 108.5), (-.25, .95, .1), (.25, 0, 1), (2, 18, 4))), (1.3, R((-29, 28, 111), (-.32, .92, .18), (.2, -.05, 1), (2, 18, 4))),
        (1.72, R((-28, 25, 109), (-.28, .92, .05), (.3, 0, .95), (8, 14, 8))), (2.5, {})]
# a hand that beats the time: "listen. to. me."
BEAT = [(0, {}), (.4, R((-21, 26, 119), (.25, .75, .6), (.95, -.1, -.3), (22, 4, 20), clav=(4, 3))), (.62, R((-20, 31, 110.5), (.2, .98, -.05), (.97, -.15, -.1), (18, 6, 18))),
        (.88, R((-21, 29, 117), (.22, .85, .42), (.95, -.15, -.25), (20, 5, 18), clav=(3, 3))), (1.1, R((-20, 33, 109), (.18, .98, -.1), (.97, -.15, -.05), (16, 8, 16))),
        (1.45, R((-21, 31, 112), (.2, .95, .1), (.95, -.1, .15), (14, 10, 14))), (1.75, R((-22, 27, 110), (.15, .95, 0), (.9, -.05, .3), (14, 8, 14))), (2.5, {})]
# the hand sweeps aside: "all of this", "nothing"
SWEEP = [(0, {}), (.45, R((-13, 30, 113), (.55, .8, .15), (.3, .2, -.95), (12, 6, 12))), (.7, R((-16, 33, 114), (.35, .93, .1), (.25, .1, -.97), (8, 10, 8))),
         (1.05, R((-38, 29, 111), (-.45, .88, .0), (-.1, -.05, -1), (3, 14, 4), elb=(-.75, -.8, -.3))), (1.4, R((-43, 24, 110), (-.62, .78, -.02), (-.05, .1, -1), (4, 14, 5), elb=(-.8, -.8, -.25))),
         (1.75, R((-41, 20, 105), (-.5, .75, -.35), (.2, .1, -.95), (10, 10, 10), elb=(-.8, -.85, -.2))), (2.5, {})]
# both hands hold something big between them, then open
def both(r, dy=0, **k):
    return {**r, **other(r)}
BOTH = [(0, {}), (.45, both(R((-19, 20, 108), (.2, .96, .2), (.97, -.15, .1), (14, 8, 12), elb=(-.8, -.8, -.4)))), (.75, both(R((-16, 26, 113), (.15, .95, .25), (.96, -.1, .2), (12, 10, 10), elb=(-.8, -.8, -.4)))),
        (1.0, both(R((-17, 27, 107.5), (.12, .99, .05), (.96, -.1, .2), (10, 12, 10), elb=(-.8, -.8, -.4)))), (1.35, both(R((-25, 25, 111), (-.2, .95, .2), (.45, -.1, .9), (3, 16, 5), elb=(-.8, -.8, -.4)))),
        (1.75, both(R((-28, 24, 109), (-.3, .94, .08), (.3, 0, .95), (3, 18, 4), elb=(-.8, -.8, -.4)))), (2.1, both(R((-27, 19, 104), (-.2, .9, -.3), (.5, 0, .8), (10, 12, 10), elb=(-.8, -.8, -.4)))), (2.9, {})]
# the General's hand on your shoulder (Mission 2): he stands 80 cm in front of you and is scaled 1.1. Up at 1.0 s, he breathes until 1.5 s (the game
# stays between the two as long as it wants), then back. Here the back moves too, so this one is for everything above the hips.
# The last few centimetres the game does by itself: it knows where your shoulder is (ReachOut in GrifinikStoryAnim.cpp).
LIES = dict(hand_r=(-17, 65, 139), fdir_r=(.06, .98, -.12), palm_r=(.1, -.15, -1), curl_r=(13, 8, 12), elb_r=(-.75, -.35, -.75), clav_r=(0, 4),
            hand_l=(27, 7, 88), elb_l=(.7, -.9, -.1), spine=(-21, -2, -40), head=(-12, 3, 4))
HAND = [(0, {}), (.45, {**LIES, 'hand_r': (-24, 34, 133), 'fdir_r': (.1, .85, .45), 'palm_r': (.35, .5, -.8), 'curl_r': (8, 10, 8), 'spine': (-13, -1, -20), 'clav_r': (3, 3)}),
        (.8, {**LIES, 'hand_r': (-18, 62, 146), 'fdir_r': (.06, .97, .1), 'curl_r': (3, 12, 4)}), (1.0, LIES), (1.5, {**LIES, 'hand_r': (-17, 65, 138.2), 'spine': (-22, -2, -40.5), 'curl_r': (16, 7, 14)}),
        (1.85, {**LIES, 'hand_r': (-20, 54, 142), 'fdir_r': (.1, .95, .1), 'spine': (-15, -1, -24), 'curl_r': (8, 10, 8)}), (2.7, {})]
GESTURES = {'A_Talk_Hand': (HAND, 'all'), 'A_Talk_Open': (OPEN, 'r'), 'A_Talk_Beat': (BEAT, 'r'), 'A_Talk_Sweep': (SWEEP, 'r'), 'A_Talk_Both': (BOTH, 'lr'),
            'A_Talk_Open_L': ([(t, other(p)) for t, p in OPEN], 'l'), 'A_Talk_Beat_L': ([(t, other(p)) for t, p in BEAT], 'l')}


def play(name):
    keys = [(t, K(**p)) for t, p in GESTURES[name][0]]; out = []
    for p in animate(keys, keys[-1][0], delay={c + s: d for s in 'lr' for c, d in (('fdir_', .05), ('palm_', .03), ('curl_', .07))}):
        loc, pel, pos, rot = solve(p); out.append(dict(t=p['t'], loc=loc, pel=pel, pos=pos, rot=rot, far=p.get('_far', []), tw=(p['_tw_l'], p['_tw_r'])))
    return out


def arm(s):         # the bones of one arm
    return [b for b in SK.order if b.endswith('_' + s) and b.startswith(('clavicle', 'upperarm', 'lowerarm', 'hand_', 'index', 'middle', 'ring', 'pinky', 'thumb')) and not b.startswith('ik_')]


def moved(sides):
    return [b for b in SK.order if b.startswith(('spine', 'neck', 'head'))] + arm('l') + arm('r') if sides == 'all' else [b for s in sides for b in arm(s)]


if __name__ == '__main__':
    D = {'fps': 30, 'note': 'Gestures of whoever talks, for the arms only (ArtSource/Anims/scripts/talk.py). Same layout as story_anims.json.', 'anims': {}}
    for n, (keys, sides) in GESTURES.items():
        rows = play(n); tr = {}
        for b in moved(sides):
            q = np.array([r['loc'][b] for r in rows])
            for i in range(1, len(q)):
                if q[i] @ q[i - 1] < 0: q[i] = -q[i]
            q = np.round(q, 5); tr[b] = [q[0].tolist()] if np.abs(q - q[0]).max() < 2e-5 else q.tolist()
        D['anims'][n] = {'base': '/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle.MM_Idle', 'frames': len(rows), 'loop': False, 'pelvis_cm': np.round([REST['pel']] * len(rows), 3).tolist(), 'hands': sides, 'rot': tr}
        far = [(g['t'], x) for g in rows for x in g['far']]; fast = max(float(np.linalg.norm(a['pos']['hand_' + s] - b['pos']['hand_' + s])) * 30 for a, b in zip(rows, rows[1:]) for s in sides if s in 'lr') if sides != 'all' else 0
        print(n, len(rows), 'frames; out of reach', far[:2], '; fastest hand', round(fast), 'cm/s; twist of the forearm', [round(max(g['tw'][i] for g in rows)) for i in (0, 1)], [round(min(g['tw'][i] for g in rows)) for i in (0, 1)])
    json.dump(D, open(os.path.join(HERE, '..', 'talk_anims.json'), 'w'), separators=(',', ':'))
