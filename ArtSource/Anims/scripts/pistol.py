import sys; sys.path.insert(0,'/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad/an')
from fall import *
import pickle,os
# Taking the pistol: the guard sits against the wall, the pistol in his left hand on his left thigh. You kneel at his left side.
# Guard's space: his mesh origin (floor, below his pelvis), +Y the way he faces, +X his left. The wall is at y = -22.
HERE=os.path.dirname(os.path.abspath(__file__)); GR=pickle.load(open(HERE+'/grips.pkl','rb')); SW=A([[0,1,0],[1,0,0],[0,0,1.]])
FN=lambda sd:[f'{g}_0{j}_{sd}' for g in('thumb','index','middle','ring','pinky') for j in(1,2,3)]
class Grip:      # a hand on the pistol; the pistol's turn Q takes muzzle/left/up from +Y/+X/+Z
    def __init__(s,n,sd):
        g=GR[n]; s.sd=sd; s.R=m2q(SW@g['R']@SW); s.p=SW@g['p']; s.F={b:m2q(SW@g['F'][b]@SW) for b in FN(sd)}
        d={b:s.F[b] for b in FN(sd)}; h='hand_'+sd; s.loc={}
        for b in FN(sd):
            p=SK.par[b]; dp=d.get(p,s.R); s.loc[b]=qn(qm(qi(qm(dp,SK.W[p][0])),qm(d[b],SK.W[b][0])))
    def hand(s,g,Q): D=qm(Q,s.R); f,n=SK.fing[s.sd]; return g+qr(Q,s.p),qr(D,f),qr(D,n)      # wrist, fingers, palm
    def gun(s,w,D): Q=qm(D,qi(s.R)); return w-qr(Q,s.p),Q
def turn(F,U): F=un(F); U=un(A(U)-F*(A(U)@F)); return m2q(np.stack([np.cross(F,U),F,U],1))      # x = left
RG,GG,GO,LS=Grip('r_grip','r'),Grip('guard','l'),Grip('guard_open','l'),Grip('l_support','l')
MESH=ax((0,0,1),90)           # the pistol's mesh: x muzzle, y right, z up
class Place:
    def __init__(s,x,y,yaw): s.o=A([x,y,0.]); s.q=ax((0,0,1),yaw); s.yaw=yaw
    def p(s,v): return qr(qi(s.q),A(v,float)-s.o)
    def d(s,v): return qr(qi(s.q),A(v,float))
    def Q(s,q): return qm(qi(s.q),q)
YOU=Place(80,43,97)
# --- the guard
GUN=A([17.,33,45.]); GQ=turn((.10,.93,.30),(.95,-.05,-.12))
hw,hf,hp=GG.hand(GUN,GQ)
SLUMP=K(STAND,pel=(0,0,12.5),pel_r=(20,0,0),spine=(-34,-7,4),head=(-46,-16,8),
 hand_l=hw,elb_l=(1,-.5,-.2),fdir_l=hf,palm_l=hp,curl_l=(20,0,10),clav_l=(-4,4),clav_r=(-6,0),
 hand_r=(-14,24,21),elb_r=(-1,-.4,.0),fdir_r=(.55,.8,-.1),palm_r=(.3,-.1,.9),curl_r=(26,6,16),
 foot_l=(17,61,8.3),foot_r_l=(0,0,-16),knee_l=(.45,.2,1),toe_l=0,foot_r=(-30,66,9),foot_r_r=(38,-34,34),knee_r=(-1,.1,.45),toe_r=-10)
T=10.2; OPEN={'pinky':(2.55,2.85),'ring':(2.9,3.2),'middle':(3.25,3.55),'index':(3.6,3.85),'thumb':(3.7,4.0)}; TAKE=4.4
def guard(t):
    p=copy.deepcopy(SLUMP); p['t']=t
    pull=sm((t-TAKE)/.22)*(1-sm((t-TAKE-.24)/.3)); drop=sm((t-TAKE-.2)/.42); nudge=sum(.35*sm((t-a)/.12)*(1-sm((t-b)/.2)) for a,b in OPEN.values())
    p['hand_l']=p['hand_l']+A([.8,.2,2.2])*pull+A([1.0,1.0,-3.6])*drop+A([0,.4,.5])*nudge
    p['spine']=p['spine']+A([0,.6,.5])*pull; p['head']=p['head']+A([-1.2,.8,0])*sm((t-TAKE-.05)/.3)*(1-.5*sm((t-TAKE-.5)/.8))
    loc,pel,pos,rot=solve(p)
    for b in FN('l'):
        a,e=OPEN[b.split('_')[0]]; w=sm((t-a)/(e-a)); loc[b]=slerp(GG.loc[b],GO.loc[b],w*(1-.35*drop))
    pos,rot=SK.from_local(loc,pel); return dict(t=t,loc=loc,pel=pel,pos=pos,rot=rot,far=p.get('_far'),tw=[p['_tw_l'],p['_tw_r'],p['_utw_l'],p['_utw_r'],p['_ctw_l'],p['_ctw_r'],p['_ttw_l'],p['_ttw_r']])
# --- you (own body space)
G0=YOU.p(GUN); Q0=YOU.Q(GQ); rw,rf,rp=RG.hand(G0,Q0)
KD=K(STAND,pel=(0,8,76),pel_r=(-22,0,2),spine=(-26,0,0),head=(-34,0,0),hand_l=(24,38,74),elb_l=(1,-.7,.1),fdir_l=(-.1,.85,-.5),palm_l=(-.5,-.3,-.8),
 hand_r=(-24,22,74),elb_r=(-1,-.7,.1),fdir_r=(.1,.7,-.7),palm_r=(.6,-.3,-.7),foot_l=(17,39,8.4),foot_r_l=(0,0,-8),knee_l=(.2,1,.2),foot_r=(-11,-24,14),foot_r_r=(-34,0,18),knee_r=(-.2,1,.1),toe_r=26,clav_l=(6,4),clav_r=(6,4))
KN=K(KD,pel=(-3,2,48),pel_r=(-12,-2,2),spine=(-24,-2,0),head=(-34,-1,0),hand_l=(17,39,60),elb_l=(1,-.7,.3),fdir_l=(-.35,.85,-.35),palm_l=(-.1,-.35,-.9),curl_l=(16,0,10),
 hand_r=(-20,30,62),elb_r=(-1,-.6,.0),fdir_r=(.3,.85,-.35),palm_r=(.3,-.2,-.9),curl_r=(18,4,10),foot_l=(18,40,8.2),foot_r_l=(0,0,-10),knee_l=(.2,1,.4),foot_r=(-13,-34,13),foot_r_r=(-68,0,8),knee_r=(-.12,1,-.3),toe_r=52)
LEAN=K(KN,pel=(-3,6,49),pel_r=(-20,-2,0),spine=(-34,3,0),head=(-44,2,0),clav_l=(6,14),clav_r=(6,14),hand_l=(17,50,66),hand_r=(-15,50,66))
# first your right hand lies on his forearm and holds it still
_g=guard(0.); _m=YOU.p(_g['pos']['lowerarm_l']*.42+_g['pos']['hand_l']*.58); _f=un(A([.22,.93,-.22]))
HOLD=K(LEAN,hand_r=_m+A([0,0,7.2])-_f*7.5,fdir_r=_f,palm_r=(.12,-.2,-1),elb_r=(-1,-.5,.1),curl_r=(30,10,18))
OVER=K(LEAN,hand_r=rw+A([-3,-3,8]),fdir_r=rf+A([-.1,.35,-.1]),palm_r=rp,elb_r=(-1,-.4,.3),curl_r=(8,10,4),pel_r=(-22,-2,0))
GRAB=K(OVER,pel_r=(-23,-2,0),hand_r=rw,fdir_r=rf,palm_r=rp,curl_r=(40,6,24))
def gunkey(base,g,F,U,**k): Q=turn(F,U); w,f,p=RG.hand(A(g,float),Q); q=K(base,hand_r=w,fdir_r=f,palm_r=p,**k); q['_g']=A(g,float); q['_Q']=Q; return q
LIFT=gunkey(GRAB,G0+A([-1,-7,9]),(.80,.55,.22),(-.55,-.55,.62),pel_r=(-20,-2,0),spine=(-34,0,0),head=(-40,0,0),hand_l=G0+A([14,-1,4]),fdir_l=(-.8,.5,-.3),palm_l=(-.3,-.1,-.95),curl_l=(12,4,6),elb_l=(1,-.6,.1))
CHEST=gunkey(LIFT,(-1,45,78),(.48,.84,.26),(-.42,-.10,.90),pel=(-3,1,49),pel_r=(-10,-1,0),spine=(-20,0,0),head=(-30,0,0),clav_l=(4,10),clav_r=(4,10),elb_r=(-1,-.6,-.5),elb_l=(1,-.6,-.5))
CHEST2=gunkey(CHEST,(-1,44,79),(.60,.77,.20),(-.56,-.02,.83),head=(-31,0,-2),spine=(-21,0,1))
LOOK_=gunkey(CHEST,(-4,42,70),(.30,.90,-.18),(-.22,.12,.95),head=(-18,0,4),spine=(-20,0,0))
LOWR=K(LOOK_,pel=(-1,4,62),pel_r=(-24,-2,0),spine=(-24,0,0),head=(-30,0,0),hand_l=(18,38,62),fdir_l=(-.35,.85,-.35),palm_l=(-.1,-.35,-.9),curl_l=(16,0,10),elb_l=(1,-.8,.3),
 hand_r=(-25,20,62),fdir_r=(-.05,.75,-.65),palm_r=(.97,.1,.1),elb_r=(-1,-.9,.1),foot_l=(18,38,8.3),foot_r=(-12,-30,16),foot_r_r=(-46,0,14),toe_r=30,knee_r=(-.15,1,.1),clav_l=(8,4),clav_r=(4,4))
BNT=K(LOWR,pel=(1,2,82),pel_r=(-16,0,-3),spine=(-18,0,2),head=(-20,0,0),hand_l=(22,26,72),fdir_l=(-.1,.7,-.7),palm_l=(-.5,-.35,-.8),hand_r=(-28,8,74),fdir_r=(-.05,.55,-.83),palm_r=(1,.1,.05),
 foot_l=(19.5,20,12),foot_r_l=(-8,0,-11),knee_l=(.25,1,.1),foot_r=(-10.6,-20,8.6),foot_r_r=(-4,0,30),toe_r=2,knee_r=(-.35,1,0))
STG=K(STAND,fdir_r=(-.05,.35,-.93),palm_r=(1,.05,0),hand_r=(-28,-1,88))
VIEW=[(0,0,-8),(.7,-6,-34),(1.5,0,-44),(2.4,-4,-58),(4.4,-4,-60),(5.1,0,-54),(5.8,0,-44),(6.9,-2,-46),(7.35,27,-32),(8.1,27,-32),(8.8,8,-24),(9.7,0,-6),(10.2,0,0)]    # where you look: time, turn (+ right), up
KEYS=[(0,STAND),(.65,KD),(1.3,KN),(1.75,K(KN,spine=(-27,-1,0),head=(-36,1,2))),(2.3,HOLD),(3.6,HOLD),(3.98,OVER),(TAKE-.05,GRAB),(TAKE+.05,GRAB),(5.0,LIFT),(5.75,CHEST),(6.9,CHEST2),(7.35,LOOK_),(8.0,LOOK_),(8.65,LOWR),(9.3,BNT),(9.95,STG),(T,STG)]
def pinch(c):      # where thumb and forefinger of the left hand meet, in the hand's own frame (fingers, palm)
    P=K(STAND,fdir_l=(0,1,0),palm_l=(0,0,-1),curl_l=c,hand_l=(20,20,100)); l,p,pos,rot=solve(P); D=qm(rot['hand_l'],qi(SK.W['hand_l'][0])); tip=lambda g:pos[g+'_03_l']+(pos[g+'_03_l']-pos[g+'_02_l'])*.8; return qr(qi(D),(tip('index')*.6+tip('thumb')*.4)-pos['hand_l']),D
CP=(34,4,34); PO,_=pinch(CP)
def handq(sd,f,n): f0,n0=SK.fing[sd]; return fq(f0,n0,f,n)
def tips(r,g): v=r['pos'][f'{g}_03_l']+(r['pos'][f'{g}_03_l']-r['pos'][f'{g}_02_l'])*.55; return YOU.p(v)
def play(fps=30):
    N=int(round(T*fps))+1; G=[guard(i/fps) for i in range(N)]; fr=animate(KEYS,T,delay={'head':.05}); rows=[]; gun=[]
    for i,p in enumerate(fr):
        t=p['t']; s=(math.sin(t*2*math.pi*7.3)+math.sin(t*2*math.pi*9.1+1))*.5; s2=(math.sin(t*2*math.pi*6.1+2)+math.sin(t*2*math.pi*8.7))*.5; e=sm((t-.8)/.6)*sm((T-.4-t)/.8); br=math.sin(2*math.pi*t*.55)
        p['spine']=p['spine']+A([1.1*br+.3*s,.2*s2,0])*e; p['head']=p['head']+A([-.7*br+.3*s,.2*s2,.3*s2])*e
        # the left hand opens his fingers, one after the other
        way=[(a-.12,g) for g,(a,b) in OPEN.items() if g!='thumb']; w=sm((t-2.0)/.45)*(1-sm((t-3.95)/.4))
        if w>0:
            q=np.zeros(3); W=0
            for g,(a,b) in OPEN.items():
                if g=='thumb': continue
                k=math.exp(-((t-(a+b)/2)/.17)**2)+1e-9; q=q+k*tips(G[i],g); W+=k
            q=q/W; up=sum(sm((t-a)/(b-a))*(1-sm((t-b)/.14)) for g,(a,b) in OPEN.items() if g!='thumb')
            f=un(A([-.62,.45,-.64])+A([.12,0,.10])*up); n=A([-.35,-.55,-.62]); D=handq('l',f,n); wr=q+A([.4,0,.9])+A([1.2,-.2,1.2])*up-qr(D,PO)
            p['hand_l']=p['hand_l']*(1-w)+wr*w; p['fdir_l']=un(p['fdir_l'])*(1-w)+f*w; p['palm_l']=un(p['palm_l'])*(1-w)+n*w; p['curl_l']=p['curl_l']*(1-w)+A(CP,float)*w; p['elb_l']=p['elb_l']*(1-w)+A([1,-.5,.35])*w
        fre=e*(1-sm((t-TAKE+.35)/.2)*(1-sm((t-TAKE-.3)/.3))); p['hand_r']=p['hand_r']+A([.18*s,.12*s2,.22*s2])*fre
        wl=sm((t-5.7)/.4)*(1-sm((t-7.95)/.35)); gr=sm((t-TAKE+.34)/.3)
        rD=handq('r',p['fdir_r'],p['palm_r']); g,Q=RG.gun(p['hand_r'],rD)
        if wl>0:
            lw,lf,lp=LS.hand(g,Q); p['hand_l']=p['hand_l']*(1-wl)+lw*wl; p['fdir_l']=un(p['fdir_l'])*(1-wl)+lf*wl; p['palm_l']=un(p['palm_l'])*(1-wl)+lp*wl
        p=floor(p); loc,pel,pos,rot=solve(p)
        for b in FN('r'): loc[b]=slerp(loc[b],RG.loc[b],gr)
        for b in FN('l'): loc[b]=slerp(loc[b],LS.loc[b],wl)
        a=1-sm(t/.15)
        if a>0: loc={n_:slerp(loc[n_],IL[n_],a) for n_ in SK.order}; pel=pel+(IP-pel)*a
        pos,rot=SK.from_local(loc,pel)
        if t<TAKE: g,Q=G0,Q0
        else: g,Q=RG.gun(pos['hand_r'],qm(rot['hand_r'],qi(SK.W['hand_r'][0])))
        gun.append((g,qm(Q,MESH)))
        rows.append(dict(t=t,loc=loc,pel=pel,pos=pos,rot=rot,far=p.get('_far'),tw=[p['_tw_l'],p['_tw_r'],p['_utw_l'],p['_utw_r'],p['_ctw_l'],p['_ctw_r'],p['_ttw_l'],p['_ttw_r']]))
    return rows,G,gun
if __name__=='__main__':
    rows,G,gun=play(); pickle.dump(dict(you=rows,guard=G,gun=gun,view=VIEW,place=(YOU.o,YOU.q)),open('pistol.pkl','wb'))
    for n,R in(('you',rows),('guard',G)):
        print(n,len(R),'far',sorted({(f[0],round(r['t'],1),float(f[1])) for r in R for f in (r['far'] or [])},key=lambda x:(x[0],x[1]))[::4],'twist',np.round(np.abs(A([r['tw'] for r in R])).max(0)))
    j=[k for k in range(len(gun)) if rows[k]['t']>=TAKE][0]; print('pistol jump when taken (cm)',np.round(gun[j][0]-gun[j-1][0],2)); r=G[0]; print('guard: knee',np.round(r['pos']['calf_l']),np.round(r['pos']['calf_r']),'foot',np.round(r['pos']['foot_l']),np.round(r['pos']['ball_l']),np.round(r['pos']['ball_r']),'head',np.round(r['pos']['head']),'elbow',np.round(r['pos']['lowerarm_l']),np.round(r['pos']['lowerarm_r']))
    for t in(0,1.3,2.5,3.5,4.4,5,6,7.5,8.6,10.2): r=rows[int(t*30)]; print(t,'head',np.round(r['pos']['head']),'hands',np.round(r['pos']['hand_l']),np.round(r['pos']['hand_r']),'gun',np.round(gun[int(t*30)][0]))
