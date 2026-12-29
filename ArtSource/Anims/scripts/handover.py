import sys; sys.path.insert(0,'/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad/an')
from fall import *; import seat,step,pistol
from pistol import Grip,Place,turn,RG,MESH,FN,handq
# The guard on the deck takes your pistol. Guard's space: his mesh origin, +Y the way he looks, +X his left. You stand 92 cm in front of him, face to face.
YOU=Place(4,92,180); OS=Grip('over_slide','l')
def g2y(g,Q): return YOU.p(g),YOU.Q(Q)
def y2g(g,Q): return A(YOU.o)+qr(YOU.q,A(g,float)),qm(YOU.q,Q)
T=4.8; SHOW=.95; TAKE=2.45; HIDE=3.62
# --- you
POCK=K(STAND,spine=(-3,2,-4),head=(-20,0,-3),hand_r=(-27,-5,93),elb_r=(-.6,-1,.1),fdir_r=(.25,.15,-.95),palm_r=(.9,.3,.2),curl_r=(30,6,20),clav_r=(3,-6))
def gk(base,g,F,U,**k): Q=turn(F,U); w,f,p=RG.hand(A(g,float),Q); return K(base,hand_r=w,fdir_r=f,palm_r=p,**k)
OUT=gk(STAND,(-25,22,99),(.45,.80,-.40),(-.25,.45,.85),spine=(-4,1,0),head=(-24,0,-2),elb_r=(-.8,-1,-.1),clav_r=(3,2))
OFF=gk(STAND,(-5,50,115),(.84,.54,-.03),(-.12,.05,.99),spine=(-5,0,5),head=(-24,0,0),elb_r=(-1,-.5,-.6),clav_r=(4,12),pel=(1,1,93.5))
OFF2=gk(OFF,(-5,51,114),(.84,.54,-.05),(-.10,.05,.99),head=(-23,0,0))
LET=K(OFF2,hand_r=OFF2['hand_r']+A([-4,-4,-2]),curl_r=(6,8,4),fdir_r=OFF2['fdir_r']+A([-.1,0,-.1]),head=(-14,0,0))
DWN=K(STAND,hand_r=(-27,8,95),fdir_r=(0,.5,-.85),palm_r=(.95,.2,.1),elb_r=(-.6,-1,0),curl_r=(14,2,10),spine=(-1,0,4),head=(-4,0,0),clav_r=(2,2))
KEYS=[(0,STAND),(.5,POCK),(.85,POCK),(1.2,OUT),(1.75,OFF),(TAKE+.02,OFF2),(TAKE+.42,LET),(3.4,DWN),(4.2,STAND),(T,STAND)]
VIEW=[(0,0,-2),(.55,-3,-22),(.95,2,-34),(1.4,1,-38),(1.8,0,-42),(2.45,0,-41),(2.85,0,-26),(3.3,-3,-9),(4.2,-1,-5),(T,0,-2)]
# --- the guard: the legs of his calm rifle pose, the rifle low in the right hand
def e_of(q):
    x,y,z,w=q; R=np.stack([qr(q,v) for v in np.eye(3)],1); return A([math.degrees(math.atan2(R[2,1],R[2,2])),math.degrees(math.asin(-R[2,0])),math.degrees(math.atan2(R[1,0],R[0,0]))])
GP=A(step.GUARD['pelvis'][4:]); GR=e_of(qm(qm(SK.W['root'][0],qn(step.GUARD['pelvis'][:4])),qi(SK.W['pelvis'][0]))); print('guard pelvis turned',np.round(GR))
RH=A([-13,15,109]); T1,f1,p1=seat.gun((.60,.40,-.69),(.30,.70,.62)); LHAND=seat.ongun(T1,RH,seat.EW['hand_l'][1]); Dl=qm(qm(T1,seat.EW['hand_l'][0]),qi(SK.W['hand_l'][0]))
tz=-GR[2]
CALM=K(STAND,pel=GP,pel_r=GR,spine=(-4-GR[0],-GR[1],tz*.8),head=(-6,0,0),hand_r=RH,elb_r=(-1,-.5,-.5),fdir_r=f1,palm_r=p1,curl_r=(50,0,30),clav_r=(2,2),
 hand_l=LHAND,elb_l=(1,-.2,-.7),fdir_l=qr(Dl,SK.fing['l'][0]),palm_l=qr(Dl,SK.fing['l'][1]),curl_l=(35,0,20),clav_l=(2,6))
ASK=K(CALM,hand_l=(13,43,112),elb_l=(.8,-.6,-.6),fdir_l=(-.12,.97,.02),palm_l=(-.18,-.08,.98),curl_l=(16,14,12),head=(-13,2,0),spine=(-7-GR[0],-GR[1],tz*.8-4),clav_l=(3,12))
ASK2=K(ASK,hand_l=(14,42,112),curl_l=(24,12,18),head=(-12,3,0))
MID=K(ASK,hand_l=(18,33,119),fdir_l=(-.30,.95,-.02),palm_l=(-.95,-.30,.05),elb_l=(1,-.5,-.4),curl_l=(6,8,6),head=(-17,1,0))
go,gQ=y2g((-5,51,114),turn((.84,.54,-.05),(-.10,.05,.99)))
def on(base,g,Q,**k): w,f,p=OS.hand(g,Q); return K(base,hand_l=w,fdir_l=f,palm_l=p,**k)
NEAR=on(ASK,go+A([1,-5,7]),gQ,elb_l=(1,-.4,-.3),head=(-20,0,0),spine=(-10-GR[0],-GR[1],tz*.8-6),clav_l=(6,14)); NEAR['curl_l']=A([-6.,6,2])
GRIP_=on(NEAR,go,gQ,clav_l=(4,16),head=(-21,0,0)); GRIP_['curl_l']=A([34.,4,20])
def gq(F,U): return turn(F,U)
MINE=on(GRIP_,(11,35,112),gq((-.55,-.55,.35),(.45,-.25,.85)),elb_l=(1,-.7,-.2),head=(-16,0,2),spine=(-5-GR[0],-GR[1],tz*.8),clav_l=(4,6))
SIDE=on(MINE,(25,24,103),gq((-.05,.55,.80),(.85,-.40,.30)),elb_l=(.8,-1,-.1),head=(-10,-2,8),clav_l=(4,-2))
HIP=on(MINE,(27,6,98),gq((0,.90,.40),(1,-.05,.1)),elb_l=(.6,-1,0),head=(-7,-2,6),clav_l=(4,-8))
BACK=on(HIP,(25,-3,95),gq((0,1,-.10),(1,-.05,.05)),elb_l=(.6,-1,.1),head=(-4,0,0),clav_l=(4,-12),spine=(-4-GR[0],-GR[1],tz*.8+4))
BACK2=K(BACK,hand_l=BACK['hand_l']+A([5,1,3]),curl_l=(10,8,8)); FRE=K(CALM,hand_l=(29,14,97),elb_l=(1,-1,0),fdir_l=(-.1,.6,-.8),palm_l=(-.9,-.1,-.1),curl_l=(16,0,10),head=(-4,0,0))
GKEYS=[(0,CALM),(.25,CALM),(.8,ASK),(1.3,ASK2),(1.66,MID),(2.02,NEAR),(2.28,GRIP_),(TAKE,GRIP_),(2.85,MINE),(3.12,SIDE),(3.36,HIP),(3.6,BACK),(3.78,BACK2),(4.05,FRE),(4.55,CALM),(T,CALM)]
def wl_(t): return sm((t-2.08)/.2)*(1-sm((t-3.62)/.16))       # his fingers on the pistol
def wr_(t): return (1-sm((t-.25)/.15))+sm((t-4.35)/.18)        # his left fingers on the rifle
def play(fps=30):
    N=int(round(T*fps))+1; you=[]; gd=[]; gun=[]
    for P in animate(GKEYS,T,fps,delay={'head':.04}):
        t=P['t']; b=math.sin(t*2*math.pi*.3); P['spine']=P['spine']+A([.7*b,0,0]); P['head']=P['head']+A([-.5*b,0,0]); loc,pel,pos,rot=solve(P)
        for k in step.LEG: loc[k]=qn(step.GUARD[k][:4]) if k in step.GUARD else loc[k]
        for f in FN('r'): loc[f]=seat.EL[f]
        for f in FN('l'): loc[f]=slerp(slerp(loc[f],OS.loc[f],wl_(t)),seat.EL[f],min(1,wr_(t)))
        pos,rot=SK.from_local(loc,pel); gd.append(dict(t=t,loc=loc,pel=pel,pos=pos,rot=rot,far=P.get('_far'),tw=[P['_tw_l'],P['_tw_r'],P['_utw_l'],P['_utw_r']]))
    for i,P in enumerate(animate(KEYS,T,fps,delay={'head':.05})):
        t=P['t']; s=(math.sin(t*2*math.pi*7.3)+math.sin(t*2*math.pi*9.1+1))*.5; s2=(math.sin(t*2*math.pi*6.1+2)+math.sin(t*2*math.pi*8.7))*.5; e=sm((t-.9)/.4)*(1-sm((t-2.1)/.3))
        P['hand_r']=P['hand_r']+A([.25*s,.15*s2,.30*s2])*e; P=floor(P); loc,pel,pos,rot=solve(P); w=sm((t-.55)/.25)*(1-sm((t-TAKE)/.18))
        for f in FN('r'): loc[f]=slerp(loc[f],RG.loc[f],w)
        a=1-sm(t/.2)*(1-sm((t-4.3)/.45))
        if a>0: loc={n:slerp(loc[n],IL[n],a) for n in SK.order}; pel=pel+(IP-pel)*a
        pos,rot=SK.from_local(loc,pel); you.append(dict(t=t,loc=loc,pel=pel,pos=pos,rot=rot,far=P.get('_far'),tw=[P['_tw_l'],P['_tw_r'],P['_utw_l'],P['_utw_r']]))
        if t<TAKE: g,Q=RG.gun(pos['hand_r'],qm(rot['hand_r'],qi(SK.W['hand_r'][0])))
        else: r=gd[i]; g,Q=OS.gun(r['pos']['hand_l'],qm(r['rot']['hand_l'],qi(SK.W['hand_l'][0]))); g,Q=g2y(g,Q)
        gun.append((g,qm(Q,MESH)))
    return you,gd,gun
if __name__=='__main__':
    import pickle; you,gd,gun=play(); pickle.dump(dict(you=you,guard=gd,gun=gun,view=VIEW,place=(YOU.o,YOU.q)),open('handover.pkl','wb'))
    for n,R in(('you',you),('guard',gd)):
        w=A([r['tw'] for r in R]); print(n,len(R),'far',sorted({(f[0],round(r['t'],1),float(f[1])) for r in R for f in (r['far'] or [])},key=lambda x:(x[0],x[1]))[::3][:12],'twist',np.round(np.abs(w).max(0)),'step',np.round(np.abs(np.diff(w,axis=0)).max(0)))
    j=[k for k in range(len(gun)) if you[k]['t']>=TAKE][0]; print('jump when taken (cm)',np.round(gun[j][0]-gun[j-1][0],2),'turn',round(math.degrees(2*math.acos(min(1,abs(gun[j][1]@gun[j-1][1])))),1))
    for t in(0,.7,1.2,1.8,2.4,2.9,3.3,3.6,4.5): r=you[int(t*30)]; q=gd[int(t*30)]; print(t,'your head',np.round(r['pos']['head']),'hand',np.round(r['pos']['hand_r']),'gun',np.round(gun[int(t*30)][0]),'| guard hand l',np.round(q['pos']['hand_l']),'r',np.round(q['pos']['hand_r']),'head',np.round(q['pos']['head']))
