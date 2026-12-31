# soldier.py : animations of Grifinik's soldier (long sword in both hands) for the mannequin's bones. Rig space: +Y forward, +X his left, Z up, cm.
import sys; S='/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad'; sys.path[:0]=[S+'/an']
from rig import *; from rig import A; import copy
from body5 import HAND,K as SC
fl=lambda v:A([v[0],-v[1],v[2]],float)
GAP=12.6/SC; GP={}
for q in 'lr': g,h,_=HAND[q]; GP[q]=(fl(g),fl(h),fl(HAND['c_'+q])/SC-SK.W['hand_'+q][1])          # blade side, knuckles, middle of the grip seen from the wrist
def fist(q,G,s,e): D=fq(GP[q][0],GP[q][1],s,e); return A(G,float)-qr(D,GP[q][2]),qr(D,SK.fing[q][0]),qr(D,SK.fing[q][1])
def K_(base=None,**k): p=copy.deepcopy(base) if base else {}; p.update({a:(np.asarray(v,float) if not np.isscalar(v) else float(v)) for a,v in k.items()}); return p
BL={q:SK.W['ball_'+q][1]-SK.W['foot_'+q][1] for q in 'lr'}; FZ={q:SK.W['foot_'+q][1][2] for q in 'lr'}
YAW0={q:math.degrees(math.atan2(-BL[q][0],BL[q][1])) for q in 'lr'}
def foot(q,x,y,out=0,heel=0,lift=0,toe=None):
    """x,y: the ankle's place when the foot is flat; out: turned outwards; heel: heel raised (+) round the ball / toes raised (-) round the heel"""
    k=1 if q=='l' else -1; r=(-heel,0,-out*k-YAW0[q]*0); q0=eul((0,0,r[2])); q1=eul(r); a=A([x,y,FZ[q]+lift])
    if heel>0: a=a+qr(q0,BL[q])-qr(q1,BL[q])
    elif heel<0: h=A([0,-5.,-FZ[q]]); a=a+qr(q0,h)-qr(q1,h)
    return {'foot_'+q:a,'foot_r_'+q:A(r,float),'toe_'+q:float(max(heel,0) if toe is None else toe)}
CH=['pel','pel_r','spine','head','clav_l','clav_r','elb_l','elb_r','knee_l','knee_r','grip','s','e','lx','ly','lo','lh','lz','rx','ry','ro','rh','rz','fwd','free']      # l?/r?: the feet
def ready(P):       # hands from the sword, feet from the numbers
    P=dict(P); s=un(P['s']); e=un(P['e']-s*(P['e']@s)); n_=np.cross(s,e); ra,la=(math.radians(x) for x in P.get('roll',(0,0))); er=e*math.cos(ra)+n_*math.sin(ra); el=e*math.cos(la)+n_*math.sin(la); P['hand_r'],P['fdir_r'],P['palm_r']=fist('r',P['grip'],s,er); w=float(np.ravel(P.get('free',0))[0])
    hl,fdl,pl=fist('l',P['grip']-s*GAP,s,el)
    if w>0: hl=hl*(1-w)+A([24.,4,92])*w; fdl=un(fdl*(1-w)+A([.12,.18,-1])*w); pl=un(pl*(1-w)+A([-1,-.1,0])*w)
    P['hand_l'],P['fdir_l'],P['palm_l']=hl,fdl,pl; P['curl_l']=P['curl_r']=A([60.,0,40]); f=float(np.ravel(P['fwd'])[0])
    for q in 'lr': v=lambda n:float(np.ravel(P[q+n])[0]); P.update(foot(q,v('x'),v('y')-f,v('o'),v('h'),v('z')))
    P['pel']=P['pel']-A([0,f,0]); P['grip_g']=P['grip']; P['sw']=(s,e); return P
def play(keys,dur,fps=30,anchor='both',extra=None):
    ts=A([k[0] for k in keys],float); I={c:PchipInterpolator(ts,np.stack([np.atleast_1d(np.asarray(k[1][c],float)) for k in keys]),axis=0) for c in CH}; out=[]
    Ps=[]; n=int(round(dur*fps))+1
    for i in range(n):
        t=i/fps; P={c:I[c](min(t,ts[-1])) for c in CH}; Ps.append((t,extra(t,P) if extra else P))
    rolls=roll(Ps,anchor)
    for (t,P),rl in zip(Ps,rolls):
        f=float(np.ravel(P['fwd'])[0]); P=ready(dict(P,roll=rl)); loc,pel,pos,rot=solve(P); far=P.get('_far',[]); d=wr(P,pos); q=rot_w(rot,'hand_r')
        out.append(dict(loc=loc,pel=pel,pos=pos,rot=rot,t=t,fwd=f,far=far,wrist=d,roll=rl,sword=(pos['hand_r']+qr(q,GP['r'][2]),qr(q,GP['r'][0]),qr(q,GP['r'][1]))))
    return out
def wr(P,pos): return {q:(round(math.degrees(math.acos(np.clip(un(pos['hand_'+q]-pos['lowerarm_'+q])@P['fdir_'+q],-1,1)))),round(P['_tw_'+q])) for q in 'lr'}
RG_=np.arange(-180,180,12.)
def roll(Ps,anchor):     # turn of each fist round the handle, frame by frame: soft wrists, the edge of the blade close to where it cuts, no jumps
    n=len(Ps); stp=1 if n<140 else 2; C=np.zeros((2,n,len(RG_)))
    for i,(t,P) in enumerate(Ps):
        fr=float(np.ravel(P['free'])[0])
        for j,r in enumerate(RG_):
            Q=ready(dict(P,roll=(r,r))); pos=solve(Q)[2]; w=wr(Q,pos); dv=abs((r+90)%180-90)
            for k,q in enumerate('rl'): b,tw=w[q]; C[k,i,j]=(max(0,b-48)/12)**2+(max(0,abs(tw)-62)/20)**2+(.45*(dv/30)**2 if q=='r' else .10*(min(abs(r),360-abs(r))/40)**2)*(1-.9*fr)
    out=[]
    for k in(0,1):
        c=C[k]
        if anchor is not None:
            for i in([0,n-1] if anchor=='both' else [0]): c[i]=c[i]+((((RG_-GR_[k]+180)%360)-180)/3)**2
        D_=np.abs(((RG_[:,None]-RG_[None]+180)%360)-180); T_=(D_/13)**2+np.where(D_>40,50,0); best=c[0].copy(); bk=[]
        for i in range(1,n): m=best[:,None]+T_; bk.append(m.argmin(0)); best=m.min(0)+c[i]
        j=int(best.argmin()); p=[j]
        for b in reversed(bk): j=int(b[j]); p.append(j)
        a=np.unwrap(np.radians(RG_[p[::-1]])); a=np.degrees(a); from scipy.ndimage import gaussian_filter1d as g1
        if anchor is not None: a=a-(a[0]-GR_[k])*np.exp(-np.arange(n)/4.)
        if anchor=='both': e_=GR_[k]+360*round((a[-1]-GR_[k])/360); a=a-(a[-1]-e_)*np.exp(-np.arange(n)[::-1]/4.)
        pad=9; aa=np.concatenate([np.full(pad,a[0]),a,np.full(pad,a[-1])]); out.append(g1(aa,2.2)[pad:-pad])
    return list(zip(*out))
GR_=(-12.,12.)
def rot_w(rot,b): return qm(rot[b],qi(SK.W[b][0]))
# ---- poses. The sword is held in front of the body: grip = middle of the right fist
GUARD=K_(pel=(0,-1,88.),pel_r=(-3,0,16),spine=(-5,0,-8),head=(-4,0,0),clav_l=(1,8),clav_r=(1,6),elb_l=(.95,-.15,-.75),elb_r=(-.95,-.15,-.75),knee_l=(.22,1,0),knee_r=(-.35,1,0),
 grip=(1.5,32,108),s=(.16,.52,.83),e=(-.05,.83,-.52),lx=12.8,ly=13,lo=6,lh=0,lz=0,rx=-13.5,ry=-20,ro=32,rh=0,rz=0,fwd=0,free=0)
def best_guard():
    P=dict(GUARD); r=[]
    for a in np.arange(-90,91,5.): Q=ready(dict(P,roll=(a,a))); w=wr(Q,solve(Q)[2]); r.append((a,w['r'],w['l']))
    return r
def guard():
    def br(t,P):    # slow breathing, a little weight from foot to foot
        a=2*math.pi*t/4; P=dict(P); s_=math.sin(a); c_=math.cos(a); P['pel']=P['pel']+A([.9*math.sin(a+.6),.4*c_,-.5+.45*s_]); P['spine']=P['spine']+A([.8*s_,.4*c_,0]); P['head']=P['head']+A([-.5*s_,0,1.2*math.sin(a+1.1)]); P['grip']=P['grip']+A([.5*math.sin(a+.6),.3*c_,.8*math.sin(a-.5)]); P['s']=P['s']+A([.012*c_,.02*math.sin(a-.8),0]); P['clav_l']=P['clav_l']+A([.9*s_,0]); P['clav_r']=P['clav_r']+A([.9*s_,0]); return P
    return play([(0,GUARD),(4,GUARD)],4,extra=br)
WALK=1.1; STEP=72.
def walk():
    def w(t,P):
        P=dict(P); u=(t/WALK)%1; a=2*math.pi*u
        for q,o in(('l',0.),('r',.5)):
            v=(u+o)%1; st=.60; k=1 if q=='l' else -1
            if v<st: y=STEP*st*(.5-v/st)*1.0/ (st) *st; y=STEP*(.5-v/st); h=np.interp(v/st,[0,.14,.55,1],[-13,0,0,26]); z=0
            else: x=(v-st)/(1-st); e_=x*x*(3-2*x); y=STEP*(-.5+e_); h=np.interp(x,[0,.22,.6,1],[26,30,2,-13]); z=9*math.sin(math.pi*x)**1.0
            P[q+'x'],P[q+'y'],P[q+'o'],P[q+'h'],P[q+'z']=(A([v_]) for v_ in(9.5*k,y-2,10,h,z))
        P['pel']=A([2.2*math.sin(a+.35)*1.,-1.,87.2+1.4*math.cos(2*a-.9)]); P['pel_r']=A([-4,1.6*math.sin(a+.4),5*math.cos(a)+4]); P['spine']=A([-6,-1.2*math.sin(a+.4),-7*math.cos(a)-2]); P['head']=A([-3,0,0]); P['grip']=P['grip']+A([1.0*math.sin(a+.2),.6*math.cos(2*a),1.1*math.cos(2*a-1.6)]); P['s']=P['s']+A([.02*math.sin(a),.03*math.cos(2*a-1.8),0]); P['clav_l']=P['clav_l']+A([0,3*math.cos(a)]); P['clav_r']=P['clav_r']+A([0,-3*math.cos(a)]); return P
    return play([(0,GUARD),(WALK,GUARD)],WALK,extra=w)
def cuts():
    G=GUARD
    W1=K_(G,pel=(-3,-7,88),pel_r=(-1,0,30),spine=(2,2,12),head=(-4,0,-4),grip=(-13,20,142),s=(-.24,-.22,.94),e=(.18,.94,.27),clav_l=(8,14),clav_r=(12,4),elb_l=(.7,.4,-.8),elb_r=(-1,-.2,-.5),lh=0)
    C1=K_(G,pel=(3,42,84),pel_r=(-6,0,-12),spine=(-12,0,-14),head=(-6,0,4),grip=(2,92,118),s=(.22,.93,.28),e=(.42,.22,-.88),clav_l=(3,10),clav_r=(5,18),rx=-10,ry=62,ro=14,rh=-8,rz=1,lx=12.8,ly=13,lo=20,lh=14,fwd=40)
    F1=K_(C1,pel=(4,50,81),pel_r=(-8,0,-24),spine=(-16,3,-22),head=(-6,0,6),grip=(17,80,86),s=(.66,.50,-.55),e=(.45,-.3,-.75),rh=0,rz=0,lh=24,fwd=50,elb_l=(1,-.4,-.4),elb_r=(-.6,.2,-.9),clav_r=(0,24),clav_l=(0,-4))
    W2=K_(F1,pel=(3,54,83),pel_r=(-5,0,-34),spine=(-8,2,-28),head=(-5,0,2),grip=(24,72,112),s=(.86,-.10,.50),e=(-.10,-.98,0),fwd=56,elb_l=(1,-.6,-.2),elb_r=(-.3,.9,-.6),clav_r=(4,26),clav_l=(4,-10),lh=30,ly=16)
    M2=K_(W2,pel=(1,88,83),pel_r=(-6,0,-10),spine=(-10,0,-8),head=(-5,0,0),grip=(16,126,114),s=(.90,.42,.08),e=(.42,-.90,0),lx=11,ly=80,lz=8,lh=5,lo=8,fwd=88,elb_r=(-.8,.2,-.7),clav_l=(4,2),clav_r=(3,18))
    C2=K_(M2,pel=(-1,106,82),pel_r=(-7,0,12),spine=(-12,0,10),grip=(-3,146,112),s=(.08,1,.04),e=(1,-.08,.0),lx=12,ly=128,lz=0,lh=-6,lo=8,fwd=106,rh=18,ro=26,clav_l=(3,16),clav_r=(3,8),elb_l=(.8,.1,-.7),elb_r=(-1,-.2,-.6))
    F2=K_(C2,pel=(-3,112,82),pel_r=(-5,0,30),spine=(-6,-2,26),head=(-5,0,-6),grip=(-24,130,112),s=(-.88,.46,.12),e=(.46,.88,0),lh=0,rh=26,fwd=112,clav_l=(3,26),clav_r=(3,-6),elb_l=(.5,.6,-.7),elb_r=(-.9,-.8,-.3))
    W3=K_(F2,pel=(0,116,88),pel_r=(-1,0,16),spine=(5,0,6),head=(-2,0,0),grip=(-1,134,166),s=(-.05,-.70,.72),e=(0,.72,.70),rh=22,fwd=116,clav_l=(22,10),clav_r=(22,8),elb_l=(.9,.55,-.1),elb_r=(-.9,.55,-.1))
    M3=K_(W3,pel=(0,148,86),pel_r=(-6,0,2),spine=(-6,0,0),grip=(-1,184,152),s=(0,.35,.94),e=(0,.94,-.35),rx=-11,ry=150,rz=9,rh=6,ro=10,fwd=148,clav_l=(14,16),clav_r=(14,16),elb_l=(.9,.1,-.5),elb_r=(-.9,.1,-.5))
    C3=K_(M3,pel=(0,170,79),pel_r=(-10,0,-10),spine=(-20,0,2),head=(-10,0,0),grip=(0,211,108),s=(.02,.99,.06),e=(0,.06,-1),rx=-11,ry=202,rz=0,rh=-6,lo=22,lh=20,fwd=170,clav_l=(4,20),clav_r=(4,20),elb_l=(.8,-.1,-.7),elb_r=(-.8,-.1,-.7))
    F3=K_(C3,pel=(0,176,74),pel_r=(-13,0,-14),spine=(-26,0,4),head=(-16,0,0),grip=(1,210,78),s=(.04,.90,-.42),e=(0,-.42,-.90),rh=0,lh=34,fwd=176)
    H3=K_(F3,pel=(0,177,73.5),grip=(1,210,76.5))
    R3=K_(G,pel=(1,190,86),pel_r=(-5,0,4),spine=(-9,0,-2),grip=(1,226,100),s=(.10,.72,.62),e=(0,.62,-.72),rx=-12,ry=202,ro=20,rh=4,lx=12.8,ly=206,lz=7,lh=8,lo=8,fwd=196)
    G2=K_(G,pel=(0,221,88),grip=(1.5,254,108),ly=235,ry=202,fwd=222,rh=0)
    # the hands are written in the place where he stands: grip y counts from the start as well
    keys=[(0,G),(.40,W1),(.60,C1),(.74,F1),(1.06,W2),(1.20,M2),(1.30,C2),(1.44,F2),(1.92,W3),(2.06,M3),(2.17,C3),(2.29,F3),(2.85,H3),(3.35,R3),(3.8,G2),(4.0,G2)]
    def sub(t,P): P=dict(P); P['grip']=P['grip']-A([0,float(np.ravel(P['fwd'])[0]),0]); return P
    return play(keys,4.0,extra=sub)
def vanish():
    G=GUARD; L1=K_(G,pel=(-1,-3,90.5),pel_r=(-2,0,10),spine=(-1,0,-4),grip=(-8,33,96),s=(.05,.93,.36),e=(.1,.36,-.93),head=(-6,0,0),elb_r=(-.9,-.6,-.4),lh=6,ly=6)
    L2=K_(L1,pel=(0,-6,93),pel_r=(-1,0,4),spine=(1,0,-1),grip=(-24,16,90),s=(-.16,.86,-.48),e=(0,-.48,-.86),free=1.,clav_l=(0,0),clav_r=(0,0),head=(-3,0,0),elb_l=(.6,-1,0),elb_r=(-.5,-1,0),ly=-6,lz=3,lh=4,lx=10.5,rx=-11.5,ry=-13,ro=20,rh=0)
    L3=K_(L2,pel=(0,-7,93.6),pel_r=(-1,0,2),spine=(2,0,0),grip=(-26,9,87),s=(-.13,.76,-.64),e=(0,-.64,-.76),ly=-9,lz=0,lh=0,head=(0,0,0))
    L4=K_(L3,spine=(2,0,-7),head=(-1,2,-42)); L5=K_(L4,head=(-9,2,-44)); L6=K_(L3,spine=(4,0,-2),head=(5,0,-6),pel=(0,-7,94))
    return play([(0,G),(.45,L1),(.95,L2),(1.3,L3),(1.75,L4),(2.05,L5),(2.35,L4),(2.95,L6),(4.0,L6)],4.0,anchor='start')
ALL={'A_GrifSoldier_Guard':guard,'A_GrifSoldier_Walk':walk,'A_GrifSoldier_Cuts':cuts,'A_GrifSoldier_Vanish':vanish}
def one(n):
    r=ALL[n](); far={}; [far.__setitem__(e,max(far.get(e,0),float(x))) for f in r for e,x in f['far']]; return n,r,f"{n} {len(r)} too far {far} wrist bend {({q:max((f['wrist'][q][0],round(f['t'],2)) for f in r) for q in 'lr'})} turn {({q:max((abs(f['wrist'][q][1]),round(f['t'],2)) for f in r) for q in 'lr'})} biggest step { {b:round(float(max(np.linalg.norm(a['pos'][b]-c['pos'][b]) for a,c in zip(r,r[1:]))),1) for b in('hand_r','hand_l','calf_l','calf_r')} }"
if __name__=='__main__':
    import pickle; from multiprocessing import Pool; W=sys.argv[1:] or list(ALL); old=pickle.load(open('work/anims.pkl','rb')) if len(sys.argv)>1 else {}
    with Pool(4) as p:
        for n,r,t in p.imap(one,['A_GrifSoldier_'+x if not x.startswith('A_') else x for x in W]): old[n]=r; print(t,flush=True)
    pickle.dump(old,open('work/anims.pkl','wb'))
