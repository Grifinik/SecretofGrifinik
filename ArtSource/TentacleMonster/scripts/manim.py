# manim.py : the tentacle monster's animations, 30 frames per second. frames(name) -> matrices per frame (mrig order)
from mpose import *
TAU=2*math.pi; sin,cos=math.sin,math.cos; LN=list(TC); TEN=[tb(k,i) for k in TC for i in range(NTB[k])]; TIX=set(TEN)
RT={k:np.interp(TA[k][1],TA[k][0],TC[k][1]) for k in TC}; TR=[16,14,11.5,9,7,5.5,4,2.5]
def K(t,*k):            # eased keys (frame, value)
    if t<=k[0][0]: return np.array(k[0][1],float)
    for (a,x),(b,y) in zip(k,k[1:]):
        if t<=b: u=(t-a)/(b-a); u=u*u*u*(u*(6*u-15)+10); return np.array(x,float)*(1-u)+np.array(y,float)*u
    return np.array(k[-1][1],float)
def minrot(a,b):        # smallest turn from direction a to b
    v=np.cross(a,b); c=float(a@b); X=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+X+X@X/max(1+c,1e-6)
def slerp(a,b,w): t=math.acos(max(-1,min(1,float(a@b)))); q=math.sin(t); return un(a*math.sin((1-w)*t)+b*math.sin(w*t)) if q>1e-3 else un(a*(1-w)+b*w)
def bez(k,c1,c2,e,root):  # directions of a tentacle's bones along a curve from its root
    t=np.linspace(0,1,80)[:,None]; q=(1-t)**3*root+3*(1-t)**2*t*np.array(c1,float)+3*(1-t)*t*t*np.array(c2,float)+t**3*np.array(e,float); a=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; nd=TA[k][1]; s=(nd-nd[0])/(nd[-1]-nd[0])*a[-1]; p=np.stack([np.interp(s,a,q[:,i]) for i in range(3)],1); d=np.diff(p,axis=0); return d/np.linalg.norm(d,axis=1,keepdims=True)
def floor(n,lim,hp,soft=.12):      # soft floor: turns a bone up when its end would go below it
    lim=max(min(lim,.9),-1-soft)
    if n[2]>=lim+soft: return n
    z=lim+soft*math.exp((n[2]-lim-soft)/soft) if n[2]>lim-.6 else lim+soft*math.exp(-6); h=n[:2]+hp*min(max(z-n[2],0)*1.2,.8); hl=np.linalg.norm(h); return np.r_[h/max(hl,1e-6)*math.sqrt(max(1-z*z,0)),z]
def solve(R,pos,feet,aims=(),hands=None,grip=None):   # aims: (tentacle, c1, c2, end, weight per bone[, 1 = counted from its root]); grip: how flat the fingers lie on the floor
    M=pose(R,pos,feet,hands); D={b:M[i,:3,:3].copy() for i,b in enumerate(BN)}; P={b:M[i,:3,3]+D[b]@P0[b] for i,b in enumerate(BN)}; am={}
    for k,c1,c2,e,w,*rl in aims: am.setdefault(k,[]).append((c1,c2,e,w,bool(rl)))
    def chain(bs,rad,dirs):
        hp=np.zeros(2)
        for i,b in enumerate(bs):
            p=S[b][0]; off=P0[b]-P0[p]; P[b]=P[p]+D[p]@off; loc=rotm(*R.get(b,(0,0,0))); D[b]=D[p]@loc; r0=np.array(S[b][2],float)-P0[b]; l=np.linalg.norm(r0); c=D[b]@(r0/l); n=c
            for dd,w in dirs:
                wi=float(w[i]); n=slerp(n,dd[i],wi) if wi>1e-4 else n
            n=floor(n,(rad[i+1]+1.5-P[b][2])/l,hp)
            hl=np.linalg.norm(n[:2]); hp=n[:2]/max(hl,1e-6); D[b]=minrot(c,n)@D[b]
    for k in TC: bs=[tb(k,i) for i in range(NTB[k])]; root=P[S[bs[0]][0]]+D[S[bs[0]][0]]@(P0[bs[0]]-P0[S[bs[0]][0]]); chain(bs,RT[k],[(bez(k,*[np.array(q,float)+(root if rl else 0) for q in(c1,c2,e)],root),w) for c1,c2,e,w,rl in am.get(k,())])
    chain([f'tail_0{i}' for i in range(1,8)],TR,[])
    for L,w in(grip or {}).items():
        g=1 if L=='l' else -1
        for q,sp in(('index',-.30),('middle',.0),('ring',.32),('thumb',-.9)):
            for j,dz in enumerate((-.03,-.05,-.22) if q!='thumb' else (-.95,-.75,-.25)):
                b=f'{q}_0{j+1}_{L}'; p=S[b][0]; P[b]=P[p]+D[p]@(P0[b]-P0[p]); D[b]=D[p]@rotm(*R.get(b,(0,0,0))); r0=np.array(S[b][2],float)-P0[b]; l=np.linalg.norm(r0); c=D[b]@(r0/l); D[b]=minrot(c,floor(slerp(c,un(np.array((g*sp,-1. if q!='thumb' else -.45,dz))),w),((3.4,2.8,.9)[j]-P[b][2])/l,np.array((g*sp*.5,-1.)),.06))@D[b]
    for i,b in enumerate(BN): M[i,:3,:3]=D[b]; M[i,:3,3]=P[b]-D[b]@P0[b]
    return M
def add(R,**q):
    for b,v in q.items(): R[b]=tuple(np.array(R.get(b,(0,0,0)),float)+np.array(v,float))
def wave(R,ph,amp=4.5,kap=.55,cyc=1,only=LN,grow=.7):   # a slow wave runs along every tentacle
    for a,k in enumerate(only):
        q=LN.index(k); c=cyc if isinstance(cyc,int) else cyc[q%len(cyc)]
        for i in range(NTB[k]): u=i/(NTB[k]-1); g=amp*(.45+grow*u); t=TAU*c*ph-kap*i+q*1.9; add(R,**{tb(k,i):(g*sin(t),g*.5*sin(t*1+1.1+q),g*.8*cos(t+q*.7))})
def tail(R,ph,amp=3.5,cyc=1,lift=0):
    for i in range(1,8): add(R,**{f'tail_0{i}':(lift*(1 if i<5 else .4),0,amp*sin(TAU*cyc*ph-.6*i))})
def fingers(R,c,L='lr'):
    for s in L:
        for q in FN: add(R,**{f'{q}_01_{s}':(-c,0,0),f'{q}_02_{s}':(-.6*c,0,0)})
F0={'l':((33,-20,8),(0,0,4)),'r':((-31,16,8),(0,0,-8))}
def base(ph):           # standing: weight on both feet, breathing
    R={}; b=sin(TAU*ph); add(R,pelvis=(3,0,3),spine_01=(1+.5*b,0,-1),spine_02=(1.5+.9*b,0,-1),spine_03=(1.5+1.1*b,0,-1.5),spine_04=(1+.6*b,0,-1),neck_01=(-1-.8*b,0,1+2*sin(TAU*ph+.6)),neck_02=(-1-.6*b,0,1+2.5*sin(TAU*ph+.3)),neck_03=(-1,0,2.5*sin(TAU*ph)),head=(-1+1.2*sin(TAU*ph+1),2*sin(TAU*ph+.5),3*sin(TAU*ph-.3)))
    for s,g in(('l',1),('r',-1)): add(R,**{'clavicle_'+s:(0,g*1.2*b,0),'upperarm_'+s:(-4+1.5*b,-g*3,0),'lowerarm_'+s:(-10-2*b,0,0),'hand_'+s:(4+2*b,0,0)})
    fingers(R,5+5*sin(TAU*ph+.8)); return R,np.array([1.5*sin(TAU*ph),0,-7-1.6*b])
def idle(f,N=120):
    ph=f/N; R,p=base(ph); wave(R,ph,cyc=(1,1,2,1)); tail(R,ph); return solve(R,p,F0)
def foot(ph,duty,st,x,H,y0,rot,pits=(34,46,-14),up=(.85,1.3)):      # ph 0 = touches down in front
    ph%=1
    if ph<duty: u=ph/duty; y=y0-st/2+st*u; pit=float(K(u,(0,pits[2]),(.16,0),(.55,0),(1,pits[0]))); return ((x,y,8+.0*u),(pit,0,rot)),-pit if pit>0 else 0
    u=(ph-duty)/(1-duty); e=u*u*(3-2*u); m=st*duty and st/duty*(1-duty); y=y0+st/2+m*(u-3*u*u+2*u**3)*.55-st*e; z=8+H*sin(math.pi*u**up[0])**up[1]; pit=float(K(u,(0,pits[0]),(.4,pits[1]),(1,pits[2]))); return ((x,y,z),(pit,0,rot)),-min(max(pit,0),pits[0])*(1-u)-10*sin(math.pi*u)
def gait(R,ph,duty,st,H,y0,x,rot,pits):
    ft={}
    for s,g,o in(('l',1,0),('r',-1,.5)): t,to=foot(ph+o,duty,st,g*x,H,y0,g*rot,pits); ft[s]=t; add(R,**{'toe_'+s:(to,0,0)})
    return ft
def walk(f,N=40,v=150.):       # slow and heavy, head low and still, looking at you
    ph=f/N; R={}; duty=.62; st=v*N/30*duty; ft=gait(R,ph,duty,st,20,6,27,5,(34,46,-12)); a=TAU*(ph-.06); sw=cos(a)   # sw 1: left foot in front
    add(R,pelvis=(10,-3*sin(a),-8*sw),spine_01=(4,1.5*sin(a),4*sw),spine_02=(4,1*sin(a),5*sw),spine_03=(3,0,4*sw),spine_04=(3+1*cos(2*a),0,3*sw),neck_01=(-5,0,-2*sw),neck_02=(-6-1.5*cos(2*a),0,-2.5*sw),neck_03=(-6,0,-2*sw),head=(-5+1.5*cos(2*a+.6),0,-1.5*sw))
    for s,g in(('l',1),('r',-1)): q=g*cos(a-.25); add(R,**{'clavicle_'+s:(0,0,g*3*q),'upperarm_'+s:(-8+20*q,-g*4,0),'lowerarm_'+s:(-22+9*q,0,0),'hand_'+s:(10+8*g*cos(a-.9),0,0)})
    fingers(R,12+5*sin(a)); wave(R,ph,5,.6,cyc=(1,1,1,1)); tail(R,ph,5,1,2); return solve(R,(-5*sin(a),-2,-13+3.2*cos(2*a+.5)),ft)
RV,RN,RD,RH=700.,18,.30,.26          # the chase on all fours: speed, frames, how long each foot is down
YH,YA,GA,IN,FC,HH,TW=53.,-108.,.6,13.,.3,62.,24.   # where hind feet and hands stand along the way, how much the back bends; swinging hands: inward, finger curl, height, turn
HF,FY,CL=40.,6.,0.                # height of the swinging hind feet, how far they turn out, shoulders raised
XH,XA,KN,EL=57.,34.,38.,-45.        # how far the hind feet and the hands stand from the middle line, knees out, elbows out (degrees)
def runparts(ph):              # hind feet land at 0 and .11, hands at .43 and .55, then everything is in the air
    R={}; st=RV*RN/30*RD; g=cos(TAU*(ph-.90)); g2=cos(TAU*(ph-.15)); ft={}; hn={}; gr={}   # g 1: gathered, back arched; -1: stretched out
    th=51-12*g+5*cos(TAU*(ph-.70)); sp=np.array((2.5,3.5,3.5,2.5))+GA*np.array((6,7.5,7.5,5))*g; yaw=3*sin(TAU*(ph-.05))
    add(R,pelvis=(th,2*sin(TAU*ph),yaw)); tot=th
    for i,q in enumerate(sp): add(R,**{f'spine_0{i+1}':(q,0,-.6*yaw)}); tot+=q
    hd=6+4*cos(TAU*(ph-.62))
    for n,w in(('neck_01',.33),('neck_02',.33),('neck_03',.22),('head',.12)): add(R,**{n:((hd-tot)*w,0,.35*yaw)})
    for s,g_,o in(('l',1,0),('r',-1,-.11)): t,to=foot(ph+o,RD,st,g_*XH,HF,YH-50.,g_*FY,(52,86,-18)); ft[s]=t; add(R,**{'toe_'+s:(to,0,0),'_knee_'+s:(KN,0,0),'_elbow_'+s:(EL,0,0)})
    for s,g_,o in(('r',-1,-.43),('l',1,-.55)):
        q=(ph+o)%1; (x,y,z),(pt,_,rz)=foot(ph+o,RH,st*RH/RD,g_*XA,HH,YA,-g_*4,(50,66,-16),(.66,1.05))[0]; x-=g_*IN*sin(math.pi*(q-RH)/(1-RH)) if q>RH else 0; rz+=g_*TW*sin(math.pi*(q-RH)/(1-RH)) if q>RH else 0; hn[s]=((x,y,z-3.2),(pt,0,rz)); gr[s]=float(K(q,(0,1),(RH-.05,1),(RH+.16,0),(.74,0),(.97,1))); add(R,**{'clavicle_'+s:(0,-g_*CL,g_*7*cos(TAU*(q-.02)))})
        for n in FN: add(R,**{f'{n}_01_{s}':(-8*FC*(1-gr[s]),0,0),f'{n}_02_{s}':(-12*FC*(1-gr[s]),0,0)})
    for i in range(1,8): add(R,**{f'tail_0{i}':((-.17*(th-22) if i<7 else 0)+2.5*sin(TAU*ph-.7*i),0,-.5*yaw+2.5*sin(TAU*ph-.6*i+1))})
    pos=np.array((0,-8+4*g,-36+6.5*cos(TAU*(ph-.93))+2.5*cos(2*TAU*(ph-.2))))
    return R,pos,ft,hn,gr
def runaims(ph,m=1.):
    a=TAU*ph; q1,q2,q3=[.5+.5*cos(a+q) for q in(0,2.1,4.2)]; w=lambda k,v:[m*v*ss(0,.25,i/(NTB[k]-1)) for i in range(NTB[k])]
    return [('A_l',(85,0,150),(165,-220,165),(150,-415-50*q1,10-40*q1),w('A_l',.8),1),('B_r',(-140,30,70),(-250,-150,70),(-190,-370-40*q2,-50+40*q2),w('B_r',.8),1),('C_l',(160,70,30),(270,-100,-10),(190,-330-60*q3,-70+50*q3),w('C_l',.8),1),
      ('A_r',(-50,90,110),(-110,220,130),(-130,320,70),w('A_r',.75),1),('B_l',(100,90,60),(170,210,50),(190,310,0),w('B_l',.75),1),('C_r',(-100,90,20),(-170,190,0),(-200,290,-30),w('C_r',.75),1),('D_l',(60,110,0),(120,210,-20),(165,310,-50),w('D_l',.75),1),('D_r',(-50,80,-10),(-90,140,-30),(-120,190,-60),w('D_r',.75),1)]
def runwave(R,ph,m=1.): wave(R,ph,6*m,.62,cyc=1,only=['A_r','B_l','C_r','D_l','D_r']); wave(R,ph,4*m,.5,only=['A_l','B_r','C_l'])
def run(f,N=RN):
    ph=f/N; R,p,ft,hn,gr=runparts(ph); runwave(R,ph); return solve(R,p,ft,runaims(ph),hn,gr)
def world(M,b): i=IX[b]; return M[i,:3,:3]@P0[b]+M[i,:3,3],M[i,:3,:3].copy()
DX,DY,DZ,DU,DK=0.,85.,25.,1.,5.      # path of the hands while dropping: outward, forward, up, timing; when knees and elbows turn
def drop(f,N=16):              # from standing down onto all fours; the last frame is the first frame of Run
    R0,p0=base(0); wave(R0,0,cyc=1); tail(R0,0); R1,p1,f1,h1,g1=runparts(0); runwave(R1,0); w=float(K(f,(0,0),(4,-.06),(N,1))); wf=max(w,0); R={b:tuple((1-w)*np.array(R0.get(b,(0,0,0)),float)+w*np.array(R1.get(b,(0,0,0)),float)) for b in set(R0)|set(R1)}
    kw=float(K(f,(DK,0),(DK+7,1))); R.update({q+s:(v*kw,0,0) for q,v in(('_knee_',KN),('_elbow_',EL)) for s in'lr'}); M0=pose(R0,p0,F0); u=float(K(f,(3,0),(N,1)))**DU; ft={}; hn={}; gr={}
    for s in'lr':
        a,b=F0[s],f1[s]; uu=float(K(f,(2,0),(11,1)) if s=='r' else K(f,(6,0),(N,1))); ft[s]=(tuple(np.array(a[0])*(1-uu)+np.array(b[0])*uu+np.array((0,0,18*sin(math.pi*uu)))),tuple(np.array(a[1],float)*(1-uu)+np.array(b[1],float)*uu))
        q,_=world(M0,'middle_01_'+s); _,H=world(M0,'hand_'+s); hn[s]=(q*(1-u)+np.array(h1[s][0])*u+np.array(((1 if s=='l' else -1)*DX*sin(math.pi*u),-DY*sin(math.pi*u),DZ*sin(math.pi*u))),matslerp(H,rotm(*h1[s][1]),u),float(K(f,(0,0),(8,1)))); gr[s]=g1[s]*u+1e-6
    return solve(R,p0*(1-w)+p1*w,ft,runaims(0,wf),hn,gr)
VARB=dict(XH=28.52,XA=61.,KN=2.11,EL=71.06,YH=58.27,YA=-112.,GA=.351,IN=-16.14,FC=-.289,TW=-34.41,HH=54.74,HF=47.62,FY=10.35,CL=-1.8,DX=0.,DY=34.,DZ=10.,DU=1.,DK=5.)   # run B: hands wide, hind feet close (run A is the numbers above)
def runb(f,fn=run):
    G=globals(); old={k:G[k] for k in VARB}; G.update(VARB)
    try: return fn(f)
    finally: G.update(old)
def dropb(f): return runb(f,drop)
def inaims(ph,m=1.):       # indoors: every tentacle pressed along the back, it trails behind
    a=TAU*ph; q1,q2,q3=[sin(a+q) for q in(0,2.1,4.2)]; w=lambda k,v:[m*v*ss(0,.16,i/(NTB[k]-1)) for i in range(NTB[k])]
    return [('A_l',(12,70,25),(30,230,-5+8*q1),(38+10*q2,420,-45+14*q1),w('A_l',.95),1),('B_r',(-30,70,15),(-42,230,-20+8*q2),(-40+10*q3,400,-70+14*q2),w('B_r',.95),1),('C_l',(34,70,5),(40,230,-25+8*q3),(30+10*q1,400,-75+14*q3),w('C_l',.95),1),
      ('A_r',(-12,70,20),(-26,190,0+8*q2),(-36+8*q1,330,-35+12*q2),w('A_r',.95),1),('B_l',(28,70,10),(40,190,-15+8*q3),(38+8*q2,320,-55+12*q3),w('B_l',.95),1),('C_r',(-32,70,0),(-40,190,-25+8*q1),(-34+8*q3,310,-65+12*q1),w('C_r',.95),1),('D_l',(24,80,-10),(34,180,-40+8*q2),(34+8*q1,280,-80+12*q2),w('D_l',.95),1),('D_r',(-24,80,-10),(-34,170,-40+8*q3),(-34+8*q2,250,-75+12*q3),w('D_r',.95),1)]
def runin(f):              # RunB for corridors and stairs: same arms and legs, same rhythm, so the two can change at any moment
    G=globals(); o=G['runaims'],G['runwave']; G['runaims']=inaims; G['runwave']=lambda R,ph,m=1.: wave(R,ph,2*m,.5,cyc=1)
    try: return runb(f)
    finally: G['runaims'],G['runwave']=o
def whip(k,f,keys,lag):        # weight per bone; the tip follows later than the root
    return [float(K(f-lag*i,*keys)) for i in range(NTB[k])]
def strike(f,N=50):            # pulls three long tentacles back, whips them forward, they hit at frame 19
    ph=f/N; R,p=base(ph); wave(R,ph,cyc=1); tail(R,ph); x=lambda a,b:K(f,(0,(0,0,0)),(11,a),(18,b),(25,b),(N,(0,0,0)))
    add(R,pelvis=x((-9,0,4),(15,0,-3)),spine_01=x((-4,0,2),(7,0,-2)),spine_02=x((-4,0,2),(7,0,-2)),spine_03=x((-4,0,2),(7,0,0)),spine_04=x((-3,0,0),(6,0,0)),neck_01=x((4,0,-2),(-7,0,2)),neck_02=x((5,0,-3),(-9,0,2)),neck_03=x((6,0,-3),(-9,0,2)),head=x((7,0,-2),(-11,0,1)))
    for s,g in(('l',1),('r',-1)): add(R,**{'clavicle_'+s:x((6,0,g*4),(-8,0,-g*6)),'upperarm_'+s:x((7,-g*5,-g*3),(-50,-g*16,0)),'lowerarm_'+s:x((-34,0,0),(-16,0,0)),'hand_'+s:x((-8,0,0),(28,0,0))}); fingers(R,float(K(f,(0,0),(11,-4),(18,20),(25,24),(N,0))),s)
    for i in range(1,8): add(R,**{f'tail_0{i}':x((-3 if i<4 else 1,0,2),(5 if i<4 else 1,0,-4))})
    ft={'l':(tuple(np.array(F0['l'][0])+K(f,(0,(0,0,0)),(9,(0,0,0)),(13,(2,-22,16)),(18,(3,-44,0)),(34,(3,-44,0)),(40,(1,-22,12)),(N-3,(0,0,0)))),F0['l'][1]),'r':(F0['r'][0],tuple(np.array(F0['r'][1])+K(f,(0,(0,0,0)),(11,(0,0,0)),(18,(22,0,0)),(28,(20,0,0)),(N-4,(0,0,0)))))}
    add(R,toe_r=tuple(-K(f,(0,(0,0,0)),(11,(0,0,0)),(18,(22,0,0)),(28,(20,0,0)),(N-4,(0,0,0)))))
    bk=[(0,0),(9,.85),(11,.85),(19,0)]; fw=[(8,0),(17,1),(24,1),(N-9,0)]; aims=[]
    for k,c1,c2,e,d1,d2,d3 in(('A_l',(60,90,430),(130,210,470),(60,110,540),(30,-60,380),(20,-280,270),(8,-520,118)),('B_r',(-150,110,330),(-300,200,340),(-330,40,470),(-90,-60,290),(-70,-240,200),(-30,-430,135)),('C_l',(143,152,313),(342,178,225),(390,20,360),(110,-40,210),(110,-280,120),(45,-500,70))):
        aims+=[(k,c1,c2,e,whip(k,f,bk,.18)),(k,d1,d2,d3,whip(k,f,fw,.25))]
    return solve(R,p+x((0,14,4),(0,-26,-20)),ft,aims)
def threat(f,N=84):            # stands up straight, arms and tentacles spread out, they shiver; then back down
    ph=f/N; R,p=base(ph); wave(R,ph,cyc=2); tail(R,ph,3.5,2); w=float(K(f,(0,0),(8,-.18),(26,1),(58,1),(N,0))); sh=max(w,0)*.9
    for b,v in dict(pelvis=(-14,0,-3),spine_01=(-6,0,0),spine_02=(-6,0,0),spine_03=(-6,0,0),spine_04=(-5,0,0),neck_01=(8,0,0),neck_02=(10,0,0),neck_03=(12,0,0),head=(18,0,0)).items(): add(R,**{b:np.array(v)*w+sh*np.array((.12*sin(f*1.3),0,.16*sin(f*1.5+1)))})
    for s,g in(('l',1),('r',-1)): add(R,**{'upperarm_'+s:np.array((-16*w,-g*36*w*w/(abs(w)+.05),0)),'lowerarm_'+s:np.array((-36,0,0))*w+sh*np.array((.5*sin(f*1.4+g),0,0)),'hand_'+s:np.array((8,0,0))*w}); fingers(R,-8*w+1.5*sh*sin(f*1.1+g),s)
    aims=[]
    for a,k in enumerate(LN):
        g=1 if k[2]=='l' else -1; L=TA[k][1][-1]; an=math.radians({'A':66,'B':30,'C':2,'D':-22}[k[0]]); r=P0[tb(k,0)]; o=np.array((g*cos(an),.12,sin(an))); up=np.array((-g*sin(an)*.8,-.15,cos(an)*.8)); aims.append((k,r+o*L*.3+(0,26,0),r+o*L*.66-up*L*.12,r+o*L*.82+up*L*.30,[.86*float(K(f-.5*i,(4,0),(27,1),(56,1),(N-8,0))) for i in range(NTB[k])]))
        for i in range(NTB[k]): add(R,**{tb(k,i):sh*np.array((1.7*sin(f*.95-i*.8+a),0,1.5*sin(f*.85-i*.7+2*a)))})
    for i in range(1,8): add(R,**{f'tail_0{i}':(4*w,0,-4*w)})
    return solve(R,p+np.array((0,8,5))*w,F0,aims)
HURT=dict(r=dict(clavicle=(-8,0,10),upperarm=(-71,17,18),lowerarm=(0,0,-12),hand=(10,0,0)),l=dict(upperarm=(-46,-2,-8),lowerarm=(19,0,19),hand=(-9,0,0)))
def hurt(f,N=42):              # the grenade: thrown back, one arm over the face, tentacles close in front of it
    ph=f/N; R,p=base(ph); wave(R,ph,cyc=1); tail(R,ph); w=float(K(f,(0,0),(5,1),(16,.92),(N,0))); w2=float(K(f,(0,0),(9,1),(20,1),(N-2,0)))
    for b,v in dict(pelvis=(-15,0,16),spine_01=(-5,0,7),spine_02=(-4,0,8),spine_03=(3,0,8),spine_04=(6,0,8),neck_01=(7,0,10),neck_02=(7,0,12),neck_03=(6,0,12),head=(10,8,12)).items(): add(R,**{b:np.array(v)*w})
    for s,v in(('r',w2),('l',w)): add(R,**{q+'_'+s:np.array(a)*v for q,a in HURT[s].items()})     # the arms go round the head, not through it (Scripts/check_models.py)
    fingers(R,16*w)
    ft={'l':(tuple(np.array(F0['l'][0])),tuple(np.array(F0['l'][1])+(-7*w,0,0))),'r':(tuple(np.array(F0['r'][0])+K(f,(0,(0,0,0)),(2,(0,4,6)),(5,(-3,24,14)),(9,(-5,46,0)),(27,(-5,46,0)),(32,(-3,24,12)),(38,(0,0,0)))),F0['r'][1])}
    aims=[('A_l',(60,0,400),(90,-170,360),(-60,-210,190),whip('A_l',f,[(1,0),(10,.85),(20,.85),(N-8,0)],.3)),('B_r',(-130,10,300),(-150,-160,290),(50,-190,240),whip('B_r',f,[(0,0),(13,.85),(20,.85),(N-10,0)],.3)),('C_l',(150,34,261),(262,-112,224),(-20,-200,130),whip('C_l',f,[(2,0),(13,.8),(20,.8),(N-14,0)],.3))]
    return solve(R,p+np.array((0,24,-12))*w,ft,aims)
LIST=[('Idle',idle,120,1,None,'standing, breathing, a slow wave runs along every tentacle'),('Walk',walk,40,1,150,'heavy steps, head still'),('Drop',drop,16,0,None,'from standing down onto all fours; its last frame is the first frame of Run'),('Run',run,RN,1,RV,'the chase on all fours, hind feet wide, hands close; the three long tentacles reach forward'),('DropB',dropb,16,0,None,'the same drop for RunB'),('RunB',runb,RN,1,RV,'the chase on all fours, hands wide, hind feet close'),('RunIn',runin,RN,1,RV,'RunB with the tentacles along the back, for corridors and stairs; same feet at the same time'),
      ('Strike',strike,50,0,None,'three long tentacles whip forward; they hit at frame 19 (0.63 s), about 4.5 m in front of it'),('Threat',threat,84,0,None,'stands up straight, arms and tentacles spread from frame 26 to 58'),('Hurt',hurt,42,0,None,'the grenade: thrown back at frame 5, arm and tentacles in front of the face until frame 20')]
def frames(n): fn,N=[(q[1],q[2]) for q in LIST if q[0]==n][0]; return [fn(f) for f in range(N+1)]
