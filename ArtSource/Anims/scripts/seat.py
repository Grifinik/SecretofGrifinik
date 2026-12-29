import sys; sys.path.insert(0,'/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad/an')
from fall import *
# Sitting in the helicopter. The mesh origin lies on the floor straight below the pelvis; facing +Y.
EL,EP,EW=load_pose('/mnt/project-files/realistic/scripts_v2/pose_elite.json')
def gun(fwd,up):
    """the right hand's directions (fingers, palm) that make the rifle point to fwd with its top to up (it hangs on hand_r)"""
    T=m2q(np.stack([np.cross(un(fwd),un(A(up)-un(fwd)*(A(up)@un(fwd)))),un(fwd),un(A(up)-un(fwd)*(A(up)@un(fwd)))],1)); D=qm(qm(T,EW['hand_r'][0]),qi(SK.W['hand_r'][0])); f0,n0=SK.fing['r']; return T,qr(D,f0),qr(D,n0)
def ongun(T,hand,p):   # a point of the rifle (component space of the aiming pose) when the right hand is at hand
    return A(hand,float)+qr(T,A(p,float)-EW['hand_r'][1])
BENCH=K(STAND,pel=(0,0,50),pel_r=(6,0,0),spine=(-10,0,0),head=(-4,0,0),clav_l=(2,2),clav_r=(2,2),
 foot_l=(16,41,8.3),foot_r_l=(0,0,-10),knee_l=(.35,.4,1),toe_l=0,foot_r=(-17,45,8.3),foot_r_r=(0,0,14),knee_r=(-.4,.4,1),toe_r=0)
# --- the rifle upright between the knees, muzzle down, right hand on the grip, left hand on the guard
RH=(-11,25,77); T1,f1,p1=gun((.16,.30,-1),(.05,1,.30)); LH=ongun(T1,RH,EW['hand_l'][1]-A([0,9,0]))
Dl=qm(qm(T1,EW['hand_l'][0]),qi(SK.W['hand_l'][0]))
RIF=K(BENCH,pel_r=(4,0,0),spine=(-16,0,0),head=(-6,0,0),hand_r=RH,elb_r=(-1,-.7,-.2),fdir_r=f1,palm_r=p1,curl_r=(50,0,30),
 hand_l=LH,elb_l=(1,-.3,.3),fdir_l=qr(Dl,SK.fing['l'][0]),palm_l=qr(Dl,SK.fing['l'][1]),curl_l=(35,0,20),clav_l=(0,8),clav_r=(2,4))
# --- the same, bent forward, left forearm across the left thigh
RB=(-9,30,71); T2,f2,p2=gun((.16,.12,-1),(.0,1,.12)); 
RIB=K(RIF,pel_r=(-4,0,0),spine=(-26,0,0),head=(-14,0,0),hand_r=RB,fdir_r=f2,palm_r=p2,hand_l=(13,37,60),elb_l=(1,-.5,.2),fdir_l=(-.75,.55,-.35),palm_l=(-.25,-.1,-.95),curl_l=(28,0,14),clav_l=(4,8),
 foot_l=(19,47,8.3),foot_r_l=(0,0,-16),foot_r=(-15,38,8.3),foot_r_r=(0,0,10))
# --- without a rifle in the hands: forearms on the thighs, hands loosely together
RST=K(BENCH,pel_r=(-6,0,0),spine=(-30,0,0),head=(-12,0,0),hand_l=(6,40,61),elb_l=(1,-.4,-.2),fdir_l=(-.75,.6,-.3),palm_l=(-.3,-.3,-.9),curl_l=(30,0,14),
 hand_r=(-6,42,57),elb_r=(-1,-.4,-.2),fdir_r=(.75,.6,-.25),palm_r=(.3,-.2,-.9),curl_r=(30,0,14),clav_l=(4,8),clav_r=(4,8))
# --- the pilot (left seat: collective on the outside) and the co-pilot (right seat: left hand on the console)
FLY=K(BENCH,pel=(0,0,56),pel_r=(12,0,0),spine=(-10,0,0),head=(-2,0,0),
 hand_r=(-6,28,66),elb_r=(-1,-.6,-.4),fdir_r=(.42,.9,-.05),palm_r=(.9,-.42,-.05),curl_r=(62,8,40),
 hand_l=(17,21,68.5),elb_l=(1,-.7,-.1),fdir_l=(-.12,.95,-.22),palm_l=(-.05,-.22,-.97),curl_l=(16,4,10),clav_l=(0,2),clav_r=(0,6),
 foot_l=(12,53,10),foot_r_l=(14,0,-6),knee_l=(.4,.4,1),toe_l=0,foot_r=(-12,53,10),foot_r_r=(14,0,6),knee_r=(-.4,.4,1),toe_r=0)
COP=K(FLY,hand_l=(27,17,63),elb_l=(1,-.6,.2),fdir_l=(.10,.95,-.25),palm_l=(0,-.25,-.97),curl_l=(14,4,8),
 hand_r=(-15,24,68),elb_r=(-1,-.6,.1),fdir_r=(.15,.95,-.2),palm_r=(.1,-.2,-.97),curl_r=(16,4,8))
def per(keys,dur):   # head turns that repeat: [(time, forward/back, tilt, turn)]
    from scipy.interpolate import CubicSpline
    k=sorted(keys); t=[x[0] for x in k]; Y=[x[1:] for x in k]; t=[t[-1]-dur]+t+[t[0]+dur]; Y=[Y[-1]]+Y+[Y[0]]; return PchipInterpolator(A(t,float),A(Y,float),axis=0)
def seat(P,dur,look,gunhand=False,stick=False,br=1.0,ph=0.,fps=30):
    N=int(round(dur*fps))+1; out=[]; tau=2*math.pi; H=per(look,dur); n=round(dur/3.6)
    for i in range(N):
        t=i/fps; u=(i%(N-1))/(N-1); p=copy.deepcopy(P); b=math.sin(tau*n*u+ph); b2=math.sin(tau*n*u+ph-.6); j=.5*math.sin(tau*round(dur*6.3)*u)+.5*math.sin(tau*round(dur*8.1)*u+1); sw=math.sin(tau*u+ph)
        h=H(u*dur); q=A([.9*br*b,.7*sw,.0]); q=q+A([0,.10*j,0]); p['spine']=p['spine']+q+A([0,0,h[2]*.12]); p['head']=p['head']+h+A([.12*j,.1*j,0]); p['clav_l']=p['clav_l']+A([.9*br*b2,0]); p['clav_r']=p['clav_r']+A([.9*br*b2,0])
        p['pel']=p['pel']+A([.25*sw,0,.05*j])
        if stick: d=A([.7*math.sin(tau*2*u),.9*math.sin(tau*3*u+.8),0]); p['hand_r']=p['hand_r']+d; p['hand_l']=p['hand_l']+A([0,.2,.8])*math.sin(tau*u+1); p['foot_l']=p['foot_l']+A([0,.7*math.sin(tau*2*u),0]); p['foot_r']=p['foot_r']-A([0,.7*math.sin(tau*2*u),0])
        p['t']=t; out.append(p)
    rows=[]
    for p in out:
        loc,pel,pos,rot=solve(p)
        if gunhand:      # the fingers of the aiming pose: they close round the grip (and the guard)
            for b in SK.order:
                if b.endswith('_r') and b.split('_')[0] in('thumb','index','middle','ring','pinky'): loc[b]=EL[b]
                if gunhand==2 and b.endswith('_l') and b.split('_')[0] in('thumb','index','middle','ring','pinky'): loc[b]=EL[b]
            pos,rot=SK.from_local(loc,pel)
        rows.append(dict(t=p['t'],loc=loc,pel=pel,pos=pos,rot=rot,far=p.get('_far'),tw=[p['_tw_l'],p['_tw_r'],p['_utw_l'],p['_utw_r'],p['_ctw_l'],p['_ctw_r'],p['_ttw_l'],p['_ttw_r']]))
    return rows
def seats():
    return {'A_Sit_Rifle':seat(RIF,7.2,[(0,0,0,0),(1.6,2,0,4),(2.6,4,0,38),(4.2,3,0,36),(5.4,-2,0,-6)],2),
            'A_Sit_Rifle_B':seat(RIB,7.2,[(0,0,0,0),(2.2,0,2,-4),(3.2,10,0,-34),(4.6,8,0,-30),(5.8,0,0,0)],1,ph=1.7),
            'A_Sit_Rest':seat(RST,7.2,[(0,0,0,0),(2.4,-3,0,3),(3.4,14,0,22),(4.8,12,0,18),(6.0,0,0,0)],0,ph=3.1),
            'A_Pilot':seat(FLY,7.2,[(0,0,0,0),(1.2,-1,0,0),(2.0,-3,0,28),(2.9,-2,0,26),(3.9,-12,0,-8),(4.8,-12,0,-6),(5.9,0,0,0)],0,True,br=.7),
            'A_Copilot':seat(COP,7.2,[(0,-14,0,-18),(1.5,-14,0,-16),(2.6,0,0,0),(4.2,0,0,24),(5.4,-2,0,20),(6.4,-13,0,-14)],0,False,br=.7,ph=2.)}
if __name__=='__main__':
    import pickle; R=seats(); pickle.dump(R,open('seat.pkl','wb'))
    for n,rows in R.items(): print(n,len(rows),'far',sorted({(f[0],float(f[1])) for r in rows for f in (r['far'] or [])})[-4:],'twist',np.round(np.abs(A([r['tw'] for r in rows])).max(0)),'head',np.round(rows[0]['pos']['head']),'loop',round(max(float(np.abs(rows[0]['pos'][b]-rows[-1]['pos'][b]).max()) for b in SK.order),3))
    r=R['A_Sit_Rifle'][0]; T=qm(r['rot']['hand_r'],qi(EW['hand_r'][0])); print('rifle: muzzle',np.round(ongun(T,r['pos']['hand_r'],(-15.2,74,147)),1),'butt',np.round(ongun(T,r['pos']['hand_r'],(-15.2,-3,146)),1))
