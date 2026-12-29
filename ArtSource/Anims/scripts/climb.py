import sys; sys.path.insert(0,'/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad/an')
from fall import *; import seat
# Climbing into the helicopter and sitting down on the seat by the door. Space of the SEAT: mesh origin on the cabin floor under
# the pelvis, +Y out of the door, +X left (the nose), z 0 = cabin floor. The ground is at -55, the sill at y 74, the door x -70..100.
G=-55.; POST=A([101.,88,82])
def rz(h,v): return qr(ax((0,0,1),h),A(v,float))
PTS=('pel','hand_l','hand_r','foot_l','foot_r'); EUL=('pel_r','head','foot_r_l','foot_r_r'); DIR=[a+s for s in 'lr' for a in('elb_','fdir_','palm_','knee_')]
def W(p,x,y,z,h,**over):     # a pose in body space -> standing at x,y,z, turned h to the right; directions stay in body space
    p=copy.deepcopy(p)
    for c in PTS: p[c]=rz(h,p[c])+A([x,y,z])
    for c in EUL: p[c]=p[c]+A([0,0,h])
    for k,v in over.items(): p[k]=A(v,float) if not np.isscalar(v) else float(v)
    return p
SITS=K(seat.BENCH,pel_r=(4,0,0),spine=(-12,0,0),head=(-4,0,0),hand_l=(15.5,24,62),elb_l=(1,-.7,.1),fdir_l=(-.22,.95,-.18),palm_l=(-.1,-.2,-.97),curl_l=(18,4,12),
 hand_r=(-15.5,22,62),elb_r=(-1,-.7,.1),fdir_r=(.22,.95,-.18),palm_r=(.1,-.2,-.97),curl_r=(18,4,12),clav_l=(2,4),clav_r=(2,4))
AIR=K(STAND,hand_l=(26,20,98),elb_l=(1,-.8,0),fdir_l=(-.1,.8,-.5),palm_l=(-.7,-.2,-.6),hand_r=(-26,18,98),elb_r=(-1,-.8,0),fdir_r=(.1,.8,-.5),palm_r=(.7,-.2,-.6),
 foot_l=(12,2,8.4),foot_r_l=(0,0,-8),foot_r=(-12,-2,8.4),foot_r_r=(0,0,8),knee_l=(.25,1,.1),knee_r=(-.25,1,.1))
onpost=dict(hand_r=POST,fdir_r=(-.25,.35,.9),palm_r=(-.10,.95,-.35),elb_r=(-.7,-.4,-1),curl_r=(16,-6,8))
X,Y0=42.,124.
FL=(28.,57,8.4)                 # the left foot on the cabin floor
FR0=(X+11.5,Y0+16,G+8.2)        # the right one on the ground
S0=W(STAND,X,Y0,G,180)
RCH=W(K(AIR,pel_r=(3,2,3),spine=(2,-2,-3),head=(-14,0,4),clav_r=(10,12)),X,Y0-7,G,180,**onpost,foot_l=(27,Y0-6,G+22),foot_r_l=(-22,0,176),foot_r=FR0,foot_r_r=(0,0,196),toe_l=6)
RCH['pel']=A([X+3.5,Y0-9,G+93]); RCH['hand_r']=POST+A([-3,6,1])
FUP=W(K(AIR,pel_r=(8,3,4),spine=(-6,-3,-2),head=(-26,0,0),clav_r=(8,14)),X,Y0-16,G,180,**onpost,foot_l=(28,71,18),foot_r_l=(8,0,175),foot_r=FR0,foot_r_r=(0,0,196),knee_l=(.3,1,.5))
FUP['pel']=A([X+3.5,Y0-18,G+92])
SET=K(FUP,pel=(X+2,99,G+91),pel_r=(-4,2,183),spine=(-20,-2,0),head=(-34,0,178),foot_l=FL,foot_r_l=(0,0,174),foot_r=A(FR0)+A([0,-1,2.2]),foot_r_r=(-12,0,196),toe_r=10,
 hand_l=(25,62,58),fdir_l=(-.25,.9,-.35),palm_l=(-.1,-.35,-.93),elb_l=(1,-.6,.3),curl_l=(16,0,10),clav_l=(6,8))
PULL=K(SET,pel=(X-1,82,52-8),pel_r=(-22,1,180),spine=(-32,0,2),head=(-34,0,178),foot_r=(X+11,Y0+7,G+20),foot_r_r=(-44,0,190),toe_r=30,knee_r=(-.2,1,.1),
 hand_l=(25,58,62),clav_r=(6,4),fdir_r=(-.75,-.1,.6),palm_r=(.15,.9,.35),elb_r=(-.5,-.9,-.7))
UPP=K(PULL,pel=(X-5,66,68),pel_r=(-20,0,178),spine=(-30,0,2),head=(-26,0,176),foot_r=(X+10,96,4),foot_r_r=(-38,0,184),toe_r=6,knee_r=(-.25,1,.2),hand_r=(72,52,88),fdir_r=(-.05,.85,-.2),palm_r=(.35,-.3,-.85),elb_r=(-.55,-1,-.45),curl_r=(16,6,10),hand_l=(22,48,72),fdir_l=(-.1,.8,-.55),palm_l=(-.4,-.3,-.8))
INN=K(UPP,pel=(X-6,55,79),pel_r=(-16,0,176),spine=(-24,0,0),head=(-16,0,170),foot_r=(X+10,60,16),foot_r_r=(-6,0,182),toe_r=0,hand_r=(63,34,94),elb_r=(-.8,-1,-.2),fdir_r=(.05,.8,-.35),palm_r=(.5,-.3,-.8),hand_l=(14,40,84),fdir_l=(-.05,.75,-.6),palm_l=(-.6,-.3,-.7))
STO=K(INN,pel=(X-5,51,83),pel_r=(-14,0,168),spine=(-20,0,-6),head=(-14,0,146),foot_r=(X+8,45,8.4),foot_r_r=(0,0,176),knee_r=(-.25,1,.1),hand_l=(8,44,88),hand_r=(56,31,92),elb_r=(-1,-.8,0),fdir_r=(.1,.75,-.5),palm_r=(.6,-.2,-.7),clav_r=(4,2))
DUCK=K(AIR,pel=(0,-1,85),pel_r=(-12,0,0),spine=(-20,0,0),head=(-14,0,0),hand_l=(24,20,84),hand_r=(-25,18,84),fdir_l=(-.1,.75,-.6),fdir_r=(.1,.75,-.6),clav_l=(4,2),clav_r=(4,2))
TU1=W(K(DUCK,spine=(-20,0,-8),head=(-13,0,-22)),30,50,0,132,foot_l=(24,62,13),foot_r_l=(-6,0,128),foot_r=(X+7,45,8.4),foot_r_r=(0,0,160))
TU2=W(K(DUCK,spine=(-20,0,-6),head=(-13,0,-20)),18,49,0,90,foot_l=(20,62,8.4),foot_r_l=(0,0,84),foot_r=(24,38,15),foot_r_r=(-10,0,104))
TU3=W(K(DUCK,spine=(-20,0,-4),head=(-13,0,-14)),7,45,0,48,foot_l=(20,60,9),foot_r_l=(-4,0,58),foot_r=(-9,38,8.4),foot_r_r=(0,0,48))
TU4=W(K(DUCK,pel=(0,-4,82),spine=(-24,0,-2),head=(-16,0,-4)),1,40,0,12,foot_l=(17,46,11),foot_r_l=(-4,0,6),foot_r=(-13,42,8.4),foot_r_r=(0,0,30))
LOW=K(SITS,pel=(0,20,70),pel_r=(-20,0,2),spine=(-34,0,0),head=(-20,0,0),hand_l=(20,36,64),hand_r=(-20,36,63),foot_l=(16.5,42,8.4),foot_r_l=(0,0,-8),foot_r=(-16,44,10),foot_r_r=(0,0,10),clav_l=(4,6),clav_r=(4,6))
SAT=K(SITS,pel=(0,3,51),pel_r=(-8,0,0),spine=(-26,0,0),head=(-14,0,0))
SAG=K(SITS,pel=(0,0,49.2),pel_r=(6,0,0),spine=(-15,0,0),head=(-7,0,0))
KEYS=[(0,S0),(.42,RCH),(.78,FUP),(1.08,SET),(1.55,PULL),(1.95,UPP),(2.28,INN),(2.6,STO),(3.0,TU1),(3.32,TU2),(3.62,TU3),(3.95,TU4),(4.4,LOW),(4.8,SAT),(5.1,SAG),(5.6,SITS),(5.8,SITS)]
T=5.8; IN_AT=2.6
VIEW=[(0,180,0),(.42,205,-14),(.8,196,-34),(1.12,184,-44),(1.55,180,-30),(1.95,177,-18),(2.28,172,-10),(2.6,152,-8),(3.0,112,-10),(3.32,70,-14),(3.62,34,-20),(3.95,10,-30),(4.4,0,-44),(4.85,0,-34),(5.2,0,-8),(5.8,0,-4)]
def seatloop(): return seat.seat(SITS,7.2,[(0,0,0,0),(2.4,-2,0,3),(3.6,2,0,-3),(5.4,1,0,1)],0,br=1.1)
def turned(h,o):       # the game's standing pose, at o and turned
    pos,rot=SK.from_local(IL,IP); loc=dict(IL); loc['pelvis']=qn(qm(qi(rot['root']),qm(ax((0,0,1),h),rot['pelvis']))); return loc,rz(h,IP)+A(o,float)
def low(P):            # like floor(): the ground outside, the cabin floor inside
    for _ in range(2):
        loc,pel,pos,rot=solve(P)
        for sd in 'lr':
            z=0. if pos['foot_'+sd][1]<84 else G
            d=min(pos['ball_'+sd][2]-1.,pos['foot_'+sd][2]-4.5)-z
            if d<0: P['foot_'+sd]=P['foot_'+sd]+A([0,0,-d])
    return P
def play(fps=30):
    last=seatloop()[0]; rows=[]; IL2,IP2=turned(180,(X,Y0,G))
    for P in animate(KEYS,T,fps,delay={'head':.05}):
        h=P['pel_r'][2]
        for c in DIR: P[c]=rz(h,P[c])
        t=P['t']; P=low(P); loc,pel,pos,rot=solve(P)
        a,b=1-sm(t/.3),sm((t-5.1)/.6)
        if a>0: loc={n:slerp(loc[n],IL2[n],a) for n in SK.order}; pel=pel+(IP2-pel)*a
        if b>0: loc={n:slerp(loc[n],last['loc'][n],b) for n in SK.order}; pel=pel+(last['pel']-pel)*b
        pos,rot=SK.from_local(loc,pel)
        rows.append(dict(t=t,loc=loc,pel=pel,pos=pos,rot=rot,far=P.get('_far'),tw=[P['_tw_l'],P['_tw_r'],P['_utw_l'],P['_utw_r'],P['_ctw_l'],P['_ctw_r'],P['_ttw_l'],P['_ttw_r']]))
    return rows
def outside(rows):     # the same climb for the squad: seen from the place on the ground where it starts
    out=[]; h=qi(ax((0,0,1),180)); o=A([X,Y0,G])
    for r in rows:
        if r['t']>IN_AT+1e-6: break
        loc=dict(r['loc']); root=r['rot']['root']; loc['pelvis']=qn(qm(qi(root),qm(h,r['rot']['pelvis']))); pel=qr(h,r['pel']-o); pos,rot=SK.from_local(loc,pel); out.append(dict(r,loc=loc,pel=pel,pos=pos,rot=rot))
    return out
def all_(): r=play(); return {'A_FP_ClimbIn':r,'A_FP_HeliSeat':seatloop(),'A_ClimbIn':outside(r)}
if __name__=='__main__':
    import pickle; R=all_(); pickle.dump(R,open('climb.pkl','wb'))
    for n,rows in R.items():
        print(n,len(rows),'far',sorted({(f[0],round(r['t'],1),float(f[1])) for r in rows for f in (r['far'] or [])},key=lambda x:(x[0],x[1]))[:14],'twist',np.round(np.abs(A([r['tw'] for r in rows])).max(0)))
    r=R['A_FP_ClimbIn']; v=A([q['pos']['head'] for q in r]); d=np.linalg.norm(np.diff(v,axis=0),axis=1)*30; print('head speed cm/s',np.round(d[::6]),'highest head',round(float(v[:,2].max()),1))
    for t in (0,.42,.78,1.1,1.55,1.95,2.3,2.6,3,3.3,3.6,3.95,4.4,4.8,5.8): q=r[int(round(t*30))]; print(t,'head',np.round(q['pos']['head']),'pel',np.round(q['pel']),'feet',np.round(q['pos']['foot_l']),np.round(q['pos']['foot_r']),'hand r',np.round(q['pos']['hand_r']))
    q=R['A_ClimbIn'][-1]; print('squad ends at',np.round(q['pel']))
