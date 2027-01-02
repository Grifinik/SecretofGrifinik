# ranim.py : the monster's two moves of the school scene, 30 frames a second. Land: falls through the ceiling, lands, stands up (ends in frame 0 of Idle).
# Slain: bends into the door, pulls back, strikes at you; cut 1 at frame 102, turns to the soldier, cut 2 at 123, rears up, cut 3 at 148, stands still
import sys,os; S_=os.environ['MONSTER_WORK']
sys.path.insert(0,S_+'/monster')
from manim import *; from walls import keep_off
CUT=(100,124,148); START=84          # the soldier's Cuts begin at START
def rootm(yaw,x,y): M=np.eye(4); M[:3,:3]=rotm(0,0,yaw); M[:2,3]=x,y; return M
def inv(M,p): return M[:3,:3].T@(np.array(p,float)-M[:3,3])
def mixR(A_,B_,w): return {b:tuple((1-w)*np.array(A_.get(b,(0,0,0)),float)+w*np.array(B_.get(b,(0,0,0)),float)) for b in set(A_)|set(B_)}
def tailto(R,w,turn,pitch=0):      # the tail bends to one side: turn degrees in all
    for i,q in enumerate((.20,.22,.20,.16,.10,.07,.05),1): add(R,**{f'tail_0{i}':(pitch*(1 if i<4 else -.4)*w,0,turn*q*w)})
def solve_root(root,R,p,feet,aims=(),hands=None,grip=None):
    yaw=root[0]; Mr=rootm(*root); ft={s:(tuple(inv(Mr,q[0])),(q[1][0],q[1][1],q[1][2]-yaw)) for s,q in feet.items()}
    am=[(a[0],)+tuple(inv(Mr,q) for q in a[1:4])+tuple(a[4:]) if len(a)<6 else a for a in aims]
    hd=None
    if hands: hd={s:(tuple(inv(Mr,q[0])),(Mr[:3,:3].T@q[1]) if isinstance(q[1],np.ndarray) else (q[1][0],q[1][1],q[1][2]-yaw),*q[2:]) for s,q in hands.items()}
    M=solve(R,p,ft,am,hd,grip); return np.einsum('ij,njk->nik',Mr,M)
# ---- Slain. World of the move: origin = between its feet at the door, -Y = towards you (through the door), -X = where the soldier comes from
YOU=(0.,-365.,80.)
def steps(f,keys):      # a foot: (frame, x, y, turn); between two keys it is lifted
    for a,b in zip(keys,keys[1:]):
        if a[0]<=f<=b[0]:
            u=(f-a[0])/(b[0]-a[0]); u=u*u*(3-2*u); m=math.hypot(b[1]-a[1],b[2]-a[2]); z=8+min(m*.35,16)*math.sin(math.pi*u); t=a[3]+(b[3]-a[3])*u; return ((a[1]+(b[1]-a[1])*u,a[2]+(b[2]-a[2])*u,z),(18*math.sin(math.pi*u)*(m>3),0,t))
    q=keys[0] if f<keys[0][0] else keys[-1]; return ((q[1],q[2],8.),(0,0,q[3]))
def slain_(f,N=150):
    ph=f/120; R,p=base(ph); k=lambda *q:K(f,*q)
    # how much of each part: lean into the door, pull back, strike, thrown back, turned to him, swing, rear up
    lean=float(k((0,0),(38,1),(74,1),(88,0))); back=float(k((74,0),(90,1),(94,1),(101,0))); hit=float(k((92,0),(101,1),(103,1),(109,0))); hurt=float(k((102,0),(107,1),(113,.8),(121,0)))
    swb=float(k((108,0),(117,1),(118,1),(123,0))); sw=float(k((117,0),(123,1),(126,1),(133,0))); hurt2=float(k((123,0),(128,1),(132,.8),(140,0))); rear=float(k((131,0),(146,1)))
    live=1-float(k((146,0),(149,1)))
    yaw=float(k((104,0),(122,-78),(138,-92))); x=float(k((90,0),(101,34),(115,98),(128,100),(144,126))); y=float(k((88,0),(100,10),(106,18),(124,-4),(140,-30))); root=(yaw,x,y)
    add(R,pelvis=(13*lean-13*back+9*hit-13*hurt+4*sw-12*hurt2-11*rear,-2*lean,3*math.sin(f/17)*lean+10*hurt+14*swb-16*sw),
        spine_01=(7*lean-5*back+3*hit-5*hurt-3*hurt2-5*rear,0,5*hurt+7*swb-9*sw),spine_02=(8*lean-5*back+3*hit-4*hurt-3*hurt2-5*rear,0,6*hurt+8*swb-9*sw),spine_03=(8*lean-5*back+2*hit-2*hurt-3*hurt2-5*rear,0,6*hurt+8*swb-8*sw),spine_04=(7*lean-4*back+2*hit+2*hurt-2*hurt2-4*rear,0,5*hurt+6*swb-7*sw),
        neck_01=(-6*lean+5*back-3*hit+5*hurt+2*hurt2+7*rear,0,-14*hurt-5*swb+8*sw),neck_02=(-9*lean+6*back-4*hit+5*hurt+3*hurt2+9*rear,0,-16*hurt-6*swb+9*sw),neck_03=(-11*lean+7*back-4*hit+4*hurt+3*hurt2+10*rear,0,-14*hurt-6*swb+8*sw),head=(-9*lean+8*back-5*hit+6*hurt+6*hurt2+14*rear,9*math.sin(f/13)*lean,-10*hurt+5*math.sin(f/9)*lean-4*swb+6*sw))
    first=1-float(k((4,0),(22,1)))      # (at first a little further back: its head must come under the top of the door)
    p=p+np.array((0,26*first-26*lean+10*back-6*hit,-36*lean+3*back-9*hit-12*hurt-10*sw-9*hurt2+5*rear-22*first)); wave(R,ph,4*live,cyc=1); tail(R,ph,2.5*live)
    tailto(R,1,-150+35*rear,2)         # the tail lies along the corridor, behind to its left
    # right arm: reaches for you, the first cut takes it; left arm: on the floor while it leans, then the swing
    for s,g in(('l',1),('r',-1)): add(R,**{'upperarm_'+s:(-38*lean-10*rear,-g*10*lean-g*30*rear,0),'lowerarm_'+s:(-16*lean-30*rear,0,0),'hand_'+s:(20*lean+6*rear,0,0),'clavicle_'+s:(-5*lean,0,0)})
    add(R,upperarm_r=(26*back-66*hit,14*back-4*hit,0),lowerarm_r=(-40*back-18*hit,0,0),hand_r=(26*hit,0,0)); add(R,upperarm_l=(20*hurt+34*swb-52*sw,-14*hurt-46*swb-30*sw,0),lowerarm_l=(-42*hurt-36*swb-10*sw,0,0),hand_l=(18*sw,0,-10*sw))
    fingers(R,-9*lean+16*hit-8*swb+14*sw-10*rear)
    for s in'lr': add(R,**{'_knee_'+s:(0,0,0)})
    fl=steps(f,[(0,33,-20,4),(20,33,-20,4),(32,36,-52,4),(84,36,-52,4),(95,66,-20,4),(102,66,-20,4),(109,118,-18,-34),(112,118,-18,-34),(119,112,-50,-70),(133,112,-50,-70),(143,128,-62,-92)]); fr=steps(f,[(0,-31,16,-8),(84,-31,16,-8),(92,2,18,-8),(103,2,18,-8),(109,44,30,-20),(110,44,30,-20),(116,78,14,-70),(127,78,14,-70),(137,126,4,-98)])
    W=lambda k_,ks,lag=.25:[float(K(f-lag*i,*ks)) for i in range(NTB[k_])]; A=[]
    s1,s2=math.sin(f/11),math.sin(f/14+1)
    # leaning: two creep round the frame of the door, one comes low over the floor
    ln=[(6,0),(44,.92),(72,.92),(84,0)]
    A+=[('A_l',(86,-50,280),(116,-130,226),(112+5*s2,-240,140+9*s1),W('A_l',ln,.5)),('B_r',(-66,-60,262),(-60,-150,236),(-84+5*s1,-250,95+9*s2),W('B_r',ln,.5)),('C_l',(90,-40,190),(80,-190,10),(24+14*s1,-318,16+7*s2),W('C_l',ln,.5))]
    bk=[(74,0),(89,.9),(92,.9),(100,0)]; fw=[(90,0),(99,1),(103,1),(112,0)]
    for k_,c1,c2,e,d1,d2,d3 in(('A_l',(40,80,420),(90,190,430),(20,70,335),(-70,26,300),(-100,-46,150),(6,-262,100)),('B_r',(-90,90,330),(-130,190,320),(-60,60,330),(-90,26,270),(-96,-50,140),(-14,-240,68)),('C_l',(60,110,330),(110,200,300),(60,60,300),(-60,30,300),(-92,-44,150),(26,-246,58))):
        A+=[(k_,c1,c2,e,W(k_,bk,.15)),(k_,d1,d2,d3,W(k_,fw,.12))]
    inn=[(0,0),(12,.9),(126,.9),(140,0)]
    for k_,c1,c2,e in(('A_r',(-60,55,320),(-130,40,340),(-195,10,318)),('B_l',(80,75,275),(160,70,310),(225,20,290)),('C_r',(-70,95,225),(-110,105,160),(-118,80,80)),('D_l',(60,100,190),(125,105,110),(195,80,40)),('D_r',(-45,95,190),(-75,100,130),(-88,95,70))):
        kk=inn if k_[2]=='l' or k_=='A_r' else [(0,0),(12,.9),(84,.9),(100,.9),(140,0)]; m_=(4*math.sin(f/15+c1[0]),0,6*math.sin(f/12+c2[0])); A.append((k_,c1,np.array(c2)+m_,np.array(e)+m_,W(k_,kk,.1),0,1))
    # the short ones: spread while it strikes, towards him when it turns, all up at the end
    Mr=rootm(*root); up=[(130,0),(146,1)]
    for a,k_ in enumerate(LN):
        g=1 if k_[2]=='l' else -1; L=min(TA[k_][1][-1],340); an=math.radians({'A':74,'B':44,'C':18,'D':-8}[k_[0]]); r=P0[tb(k_,0)]; o=np.array((g*math.cos(an),.25,math.sin(an))); upv=np.array((-g*math.sin(an)*.7,-.2,math.cos(an)*.7))
        sh=live*np.array((3*math.sin(f*.9+a),0,3*math.sin(f*.8+2*a)))
        A.append((k_,r+o*L*.28+(0,14,0),r+o*L*.52-upv*L*.08,np.minimum(r+o*L*.60+upv*L*.26+sh,(200,400,320)),[.9*q for q in W(k_,up,.3)],0,1))
    q=[]
    for a in A:
        if len(a)==7: q.append((a[0],)+tuple((Mr@np.r_[c,1])[:3] for c in a[1:4])+(a[4],))      # written in its own space
        else: q.append(a)
    hw=float(k((112,0),(118,1),(127,1),(136,0))); hp=k((112,(118,-112,215)),(118,(122,-118,232)),(121,(70,-122,170)),(124,(16,-74,120)),(127,(6,-6,104)),(134,(40,-30,120)))
    hands={'l':(tuple(hp),(-62,-30*swb,yaw+35-50*sw),hw)} if hw>1e-3 else None
    return solve_root(root,R,p,{'l':fl,'r':fr},q,hands)
slain=keep_off(slain_,150)      # (the tentacles stay out of the walls)
# ---- Land: starts hanging in the hole (the actor itself falls), lands at frame 24, stands at frame 78
LANDED=24
def land(f,N=84):
    ph=f/N; R0,p0=base(0); wave(R0,0,cyc=1); tail(R0,0); R,p=base(ph); wave(R,ph,cyc=1); tail(R,ph); k=lambda *q:K(f,*q)
    fall=1-float(k((20,0),(26,1))); sq=float(k((21,0),(29,1),(36,1),(70,0))); w0=float(k((50,0),(N,1))); R=mixR(R,R0,w0); p=p*(1-w0)+p0*w0
    add(R,pelvis=(6*fall+34*sq,0,0),spine_01=(4*fall+6*sq,0,0),spine_02=(4*fall+6*sq,0,0),spine_03=(4*fall+5*sq,0,0),spine_04=(3*fall+4*sq,0,0),neck_01=(-6*fall-9*sq,0,0),neck_02=(-8*fall-13*sq,0,0),neck_03=(-8*fall-14*sq,0,0),head=(-8*fall-15*sq,0,4*math.sin(f/5)*sq))
    for s,g in(('l',1),('r',-1)): add(R,**{'upperarm_'+s:(-51*fall,-g*43*fall,g*2*fall),'lowerarm_'+s:(-50*fall,0,0),'hand_'+s:(20*fall,0,0)})
    fingers(R,-10*fall); tailto(R,1-w0,0,10*fall+8*sq)
    up=float(k((34,0),(43,1),(49,1),(60,0))); add(R,tentacle_a01_l=(0,0,3*up),tentacle_a02_l=(0,0,3*up),tentacle_a03_l=(0,0,3*up))     # out of the way of the hand that leaves the floor
    z=float(k((0,40),(18,26),(24,8))); ft={}
    for s,g in(('l',1),('r',-1)):
        x,y,t=F0[s][0][0],F0[s][0][1],F0[s][1][2]; o=float(k((20,1),(26,1),(44,1),(66,0))); ft[s]=((x+g*20*o,y+(30 if s=='l' else 4)*o,z+(7*math.sin(math.pi*o) if f>40 else 0)),(30*fall,0,t+g*10*o))
    hw=float(k((20,0),(26,1),(40,1),(56,0))); hn={}; gr={}
    for s,g in(('l',1),('r',-1)): hn[s]=((g*84,-124,6.),(0,0,-g*6),hw); gr[s]=hw+1e-6
    p=p+np.array((0,6*fall+14*sq,-20*fall-58*sq)); A=[]
    for a,k_ in enumerate(LN):       # in the air the tentacles stream upwards, then they slap down and lift again
        g=1 if k_[2]=='l' else -1; L=min(TA[k_][1][-1],360); r=P0[tb(k_,0)]; d=np.array((g*(.10+.10*'ABCD'.index(k_[0])),.16,1.)); W=[float(K(f-.5*i,(0,.92),(20,.92),(32,0))) for i in range(NTB[k_])]; A.append((k_,r+d*L*.3,r+d*L*.55+(g*10,8,0),r+d*L*.8+(g*14*math.sin(f/4+a),10,0),W))
    return solve(R,p,ft,A,hn if hw>0 else None,gr if hw>0 else None)
NEW=[('Land',land,84),('Slain',slain,150)]
