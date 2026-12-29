import sys; sys.path.insert(0,'/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad/an')
from rig import *
import copy
IL,IP,IW=load_pose('/mnt/project-files/realistic/scripts_v2/pose_kade.json')
def K(base=None,**k):
    p=copy.deepcopy(base) if base else {}; p.update({a:(np.asarray(v,float) if not np.isscalar(v) else float(v)) for a,v in k.items()}); return p
# standing, close to the game's idle pose (the first and last moments are blended into it exactly)
STAND=K(pel=(1.1,-.9,93.9),pel_r=(-2,0,-8),spine=(2,0,6),head=(-2,0,0),clav_l=(0,0),clav_r=(0,0),
 hand_l=(27,18.7,90.2),elb_l=(.5,-1,0),fdir_l=(.15,.2,-1),palm_l=(-1,-.2,0),curl_l=(12,0,8),
 hand_r=(-26.6,-4.1,89.6),elb_r=(-.5,-1,0),fdir_r=(-.1,.1,-1),palm_r=(1,.1,0),curl_r=(12,0,8),
 foot_l=(20.5,11,8.5),foot_r_l=(0,0,-12),knee_l=(.25,1,0),toe_l=0,foot_r=(-10.4,-19.8,8.2),foot_r_r=(0,0,32),knee_r=(-.4,1,0),toe_r=0)
# --- falling
HIT=K(STAND,pel=(0,-7,92),pel_r=(-6,0,-4),spine=(-6,0,2),head=(-16,0,0),  # the blast folds him: hips back, chin down
 hand_l=(36,30,112),elb_l=(1,-.6,-.2),fdir_l=(.2,.9,.4),palm_l=(-.2,.4,-.9),curl_l=(-10,8,0),
 hand_r=(-36,26,114),elb_r=(-1,-.6,-.2),fdir_r=(-.2,.9,.4),palm_r=(.2,.4,-.9),curl_r=(-10,8,0),clav_l=(8,8),clav_r=(8,8),
 foot_l=(18,13,9),foot_r=(-12,-24,10),foot_r_r=(-10,0,20),toe_r=10)
DROP=K(HIT,pel=(-1,-30,56),pel_r=(20,2,0),spine=(-20,-3,0),head=(-6,-2,0),
 hand_l=(44,8,86),elb_l=(1,-.5,.2),fdir_l=(.6,.2,-.6),palm_l=(0,.3,-1),
 hand_r=(-46,2,84),elb_r=(-1,-.5,.2),fdir_r=(-.6,.2,-.6),palm_r=(0,.3,-1),
 foot_l=(16,30,17),foot_r_l=(24,0,-8),knee_l=(.3,1,.5),foot_r=(-14,20,14),foot_r_r=(16,0,10),knee_r=(-.3,1,.5),toe_r=0)
LAND=K(DROP,pel=(-1,-37,13.5),pel_r=(30,0,0),spine=(-20,0,0),head=(-6,0,0),
 hand_l=(37,-63,12),elb_l=(.9,-.7,.3),fdir_l=(.75,-.65,-.2),palm_l=(0,0,-1),curl_l=(-20,6,-6),
 hand_r=(-38,-60,12),elb_r=(-.9,-.7,.3),fdir_r=(-.75,-.65,-.2),palm_r=(0,0,-1),curl_r=(-20,6,-6),clav_l=(14,-6),clav_r=(14,-6),
 foot_l=(16,28,24),foot_r_l=(34,0,-10),knee_l=(.3,.4,1),foot_r=(-16,34,27),foot_r_r=(38,0,10),knee_r=(-.3,.4,1),toe_l=-8,toe_r=-8)
ROCK=K(LAND,pel=(-1,-39,13),pel_r=(44,0,0),spine=(-16,0,0),head=(4,0,0),
 hand_l=(38,-73,6.5),hand_r=(-39,-71,6.5),fdir_l=(.7,-.7,0),fdir_r=(-.7,-.7,0),clav_l=(20,-10),clav_r=(20,-10),
 foot_l=(17,30,33),foot_r_l=(44,0,-12),foot_r=(-17,38,36),foot_r_r=(50,0,12))
SIT=K(ROCK,pel=(-1,-38,12.5),pel_r=(33,1,-2),spine=(-26,-1,3),head=(-4,0,0),
 hand_l=(35,-74,5.6),hand_r=(-36,-72,5.6),elb_l=(.8,-.8,.2),elb_r=(-.8,-.8,.2),clav_l=(13,-8),clav_r=(15,-8),
 foot_l=(17,23,8.4),foot_r_l=(4,0,-14),knee_l=(.28,.3,1),toe_l=0,foot_r=(-18,43,8.6),foot_r_r=(24,0,20),knee_r=(-.35,.2,1),toe_r=-6)
HEEL=K(SIT,pel=(-1,-38,13),pel_r=(30,0,0),spine=(-24,0,1),head=(-9,0,0),foot_l=(17,25,11),foot_r_l=(14,0,-13),foot_r=(-18,42,10),foot_r_r=(30,0,16))
FALL=[(0,STAND),(.13,HIT),(.36,DROP),(.56,LAND),(.74,ROCK),(1.05,HEEL),(1.6,SIT),(1.7,SIT)]
FALL_T=1.7
# --- sitting: breathing hard, shaking a little (4 s, repeats)
def sit(dur=4.0,fps=30):
    out=[]; N=int(dur*fps)+1; tau=2*math.pi
    for i in range(N):
        t=i/fps; p=copy.deepcopy(SIT); u=t/dur; br=math.sin(tau*2*u); br2=math.sin(tau*2*u-.6); sh=math.sin(tau*23*u)*.5+math.sin(tau*31*u+1)*.5
        p['spine']=p['spine']+A([1.6*br,.5*math.sin(tau*u),.4*math.sin(tau*u+1)]); p['pel_r']=p['pel_r']+A([-.4*br,0,0]); p['head']=p['head']+A([-.8*br2+.25*sh,.5*math.sin(tau*u+2),.2*sh])
        p['clav_l']=p['clav_l']+A([1.8*br2,0]); p['clav_r']=p['clav_r']+A([1.8*br2,0]); p['curl_l']=p['curl_l']+A([1.2*sh,0,0]); p['curl_r']=p['curl_r']+A([-1.2*sh,0,0])
        p['foot_r']=p['foot_r']+A([0,-.8*(1-math.cos(tau*u)),0]); p['foot_r_r']=p['foot_r_r']+A([2.5*(math.sin(tau*u+.4)-math.sin(.4)),0,0]); p['knee_l']=p['knee_l']+A([.015*sh,0,0]); p['t']=t; out.append(p)
    return out
# --- getting up: gather, roll over the right hip and hand to one knee, rest there, push up with the hands on the thigh
GATHER=K(SIT,pel=(-1,-35,13),pel_r=(14,2,4),spine=(-46,0,6),head=(-22,0,4),
 hand_l=(26,2,40),elb_l=(1,-.6,.1),fdir_l=(-.2,.9,-.3),palm_l=(-.5,-.2,-.8),curl_l=(14,0,6),
 hand_r=(-38,-52,5.6),elb_r=(-1,-.5,.3),fdir_r=(-.8,-.5,0),clav_l=(4,8),clav_r=(14,-4),
 foot_l=(15,14,8.2),foot_r_l=(0,0,-14),knee_l=(.3,.3,1),foot_r=(-14,22,8.6),foot_r_r=(6,0,24),knee_r=(-.8,.2,.8),toe_r=0)
ROLL=K(GATHER,pel=(-6,-28,25),pel_r=(-16,-14,14),spine=(-36,-8,8),head=(-30,-6,6),
 hand_l=(19,12,53),fdir_l=(-.5,.8,-.2),palm_l=(-.2,-.1,-1),
 hand_r=(-44,-30,5.6),elb_r=(-1,-.4,.3),fdir_r=(-.85,.5,0),clav_r=(18,0),
 foot_l=(16,13,8.2),knee_l=(.35,1,.5),foot_r=(-10,-22,9),foot_r_r=(-46,0,40),knee_r=(-1,.6,.0),toe_r=18)
KNEE=K(ROLL,pel=(-3,-24,48.5),pel_r=(-8,-3,2),spine=(-24,-2,0),head=(-30,-2,0),
 hand_l=(17,13,57),elb_l=(1,-.7,.3),fdir_l=(-.35,.85,-.35),palm_l=(-.1,-.35,-.9),curl_l=(16,0,10),
 hand_r=(-9,17,59),elb_r=(-1,-.6,.2),fdir_r=(.75,.6,-.2),palm_r=(.1,-.25,-.95),curl_r=(16,0,10),clav_l=(10,4),clav_r=(8,6),
 foot_l=(18,14,8.2),foot_r_l=(0,0,-12),knee_l=(.15,1,.4),foot_r=(-13,-60,13),foot_r_r=(-68,0,8),knee_r=(-.12,1,-.3),toe_r=52)
KNEE2=K(KNEE,pel=(-3,-23,48),spine=(-28,-1,-1),head=(-32,1,-2),clav_l=(12,2))
PUSH=K(KNEE,pel=(2,-13,65),pel_r=(-26,-2,0),spine=(-24,0,0),head=(-36,0,0),
 hand_l=(18,14,58),elb_l=(1,-.8,.3),hand_r=(-6,17,60),fdir_r=(.7,.6,-.3),palm_r=(.1,-.3,-.95),elb_r=(-1,-.8,.3),clav_l=(16,4),clav_r=(10,4),
 foot_l=(20,12,8.4),knee_l=(.2,1,.2),foot_r=(-13,-42,19),foot_r_r=(-46,0,14),knee_r=(-.15,1,.1),toe_r=30)
BENT=K(PUSH,pel=(1,-10,81),pel_r=(-22,1,-3),spine=(-24,1,2),head=(-32,0,0),
 hand_l=(19,16,66),hand_r=(-20,10,67),fdir_r=(.25,.75,-.6),palm_r=(.1,-.35,-.9),clav_l=(14,2),clav_r=(14,2),
 foot_l=(20.5,11,8.5),foot_r=(-10.5,-16,9),foot_r_r=(-2,0,30),knee_r=(-.35,1,0),toe_r=0)
BENT2=K(BENT,pel=(1,-9,82),spine=(-26,0,1),head=(-26,0,2))
RISE=K(BENT,pel=(1,-3,91),pel_r=(-10,0,-6),spine=(-14,0,4),head=(-10,0,1),
 hand_l=(26,16,82),fdir_l=(0,.5,-.9),palm_l=(-.8,-.4,-.2),hand_r=(-26,3,82),fdir_r=(-.05,.4,-.9),palm_r=(.8,-.3,-.2),clav_l=(6,0),clav_r=(6,0),curl_l=(12,0,8),curl_r=(12,0,8),
 foot_r=(-10.4,-19.8,8.2),foot_r_r=(0,0,32))
UP=[(0,SIT),(.7,GATHER),(1.35,ROLL),(2.0,KNEE),(2.8,KNEE2),(3.45,PUSH),(4.0,BENT),(4.6,BENT2),(5.2,RISE),(5.8,STAND),(6.0,STAND)]
UP_T=6.0
def floor(P):
    for _ in range(3):
        loc,pel,pos,rot=solve(P); up=0
        for sd in 'lr':
            low=min(pos['ball_'+sd][2]-1.0+ (0 if True else 0), pos['foot_'+sd][2]-4.5)
            if low<0: P['foot_'+sd]=P['foot_'+sd]+A([0,0,-low])
            up=max(up,6.0-pos['calf_'+sd][2])
        if up>0: P['pel']=P['pel']+A([0,0,min(6,up*.9)])
    return P
def bake(frames,wfun=None,shake=0):
    rows=[]
    for P in frames:
        P=floor(P); loc,pel,pos,rot=solve(P); w=wfun(P['t']) if wfun else 0
        if w>0:
            loc={n:slerp(loc[n],IL[n],w) for n in SK.order}; pel=pel+(IP-pel)*w; pos,rot=SK.from_local(loc,pel)
        rows.append(dict(t=P['t'],loc=loc,pel=pel,pos=pos,rot=rot,far=P.get('_far'),tw=[P['_tw_l'],P['_tw_r'],P['_utw_l'],P['_utw_r'],P['_ctw_l'],P['_ctw_r'],P['_ttw_l'],P['_ttw_r']]))
    return rows
sm=lambda x:max(0,min(1,x))**2*(3-2*max(0,min(1,x)))
def shakes(fr,amt=1.0):
    for P in fr:
        t=P['t']; s=math.sin(t*2*math.pi*7.3)*.5+math.sin(t*2*math.pi*9.1+1)*.5; e=amt*sm(t/.5)*sm((6.0-t)/.8)
        P['head']=P['head']+A([.5*s,0,.35*s])*e; P['spine']=P['spine']+A([.5*s,.3*s,0])*e; P['pel']=P['pel']+A([.15*s,0,.1*s])*e
    return fr
def all_():
    return {'A_FP_Fall':bake(animate(FALL,FALL_T,delay={'head':.04}),lambda t:1-sm(t/.12)),'A_FP_Sit':bake(sit()),
            'A_FP_GetUp':bake(shakes(animate(UP,UP_T,delay={'head':.06})),lambda t:sm((t-5.0)/.85))}
if __name__=='__main__':
    import pickle; R=all_(); pickle.dump(R,open(__file__.replace('fall.py','fall.pkl'),'wb'))
    for n,rows in R.items():
        print(n,len(rows),'knee min',round(min(float(r['pos'][k][2]) for r in rows for k in ('calf_l','calf_r')),1),'far',sorted({(f[0],round(r['t'],2),f[1]) for r in rows for f in (r['far'] or [])},key=lambda x:x[1])[:12])
        print('  twist max',np.round(np.abs(A([r['tw'] for r in rows])).max(0)))
        for r in rows[::max(1,len(rows)//12)]:
            print('  %.2f head %s pelvis %s lowest %s'%(r['t'],np.round(r['pos']['head'],0),np.round(r['pel'],0),min((round(float(r['pos'][n][2]),1),n) for n in SK.order if n!='root' and not n.startswith('ik') and n not in('interaction','center_of_mass'))))
