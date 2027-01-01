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
def solve(R,pos,feet,aims=()):   # aims: (tentacle, c1, c2, end, weight per bone), places in the body's world
    M=pose(R,pos,feet); D={b:M[i,:3,:3].copy() for i,b in enumerate(BN)}; P={b:M[i,:3,3]+D[b]@P0[b] for i,b in enumerate(BN)}; am={}
    for k,c1,c2,e,w in aims: am.setdefault(k,[]).append((c1,c2,e,w))
    def chain(bs,rad,dirs):
        hp=np.zeros(2)
        for i,b in enumerate(bs):
            p=S[b][0]; off=P0[b]-P0[p]; P[b]=P[p]+D[p]@off; loc=rotm(*R.get(b,(0,0,0))); D[b]=D[p]@loc; r0=np.array(S[b][2],float)-P0[b]; l=np.linalg.norm(r0); c=D[b]@(r0/l); n=c
            for dd,w in dirs:
                wi=float(w[i]); n=slerp(n,dd[i],wi) if wi>1e-4 else n
            lim=(rad[i+1]+1.5-P[b][2])/l; lim=max(min(lim,.9),-1)
            if n[2]<lim+.12:        # soft floor
                z=lim+.12*math.exp((n[2]-lim-.12)/.12) if n[2]>lim-.6 else lim+.12*math.exp(-6); h=n[:2]+hp*min(max(z-n[2],0)*1.2,.8); hl=np.linalg.norm(h); n=np.r_[h/max(hl,1e-6)*math.sqrt(max(1-z*z,0)),z]
            hl=np.linalg.norm(n[:2]); hp=n[:2]/max(hl,1e-6); D[b]=minrot(c,n)@D[b]
    for k in TC: bs=[tb(k,i) for i in range(NTB[k])]; root=P[S[bs[0]][0]]+D[S[bs[0]][0]]@(P0[bs[0]]-P0[S[bs[0]][0]]); chain(bs,RT[k],[(bez(k,c1,c2,e,root),w) for c1,c2,e,w in am.get(k,())])
    chain([f'tail_0{i}' for i in range(1,8)],TR,[])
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
def foot(ph,duty,st,x,H,y0,rot,pits=(34,46,-14)):      # ph 0 = touches down in front
    ph%=1
    if ph<duty: u=ph/duty; y=y0-st/2+st*u; pit=float(K(u,(0,pits[2]),(.16,0),(.55,0),(1,pits[0]))); return ((x,y,8+.0*u),(pit,0,rot)),-pit if pit>0 else 0
    u=(ph-duty)/(1-duty); e=u*u*(3-2*u); m=st*duty and st/duty*(1-duty); y=y0+st/2+m*(u-3*u*u+2*u**3)*.55-st*e; z=8+H*sin(math.pi*u**.85)**1.3; pit=float(K(u,(0,pits[0]),(.4,pits[1]),(1,pits[2]))); return ((x,y,z),(pit,0,rot)),-min(max(pit,0),pits[0])*(1-u)-10*sin(math.pi*u)
def gait(R,ph,duty,st,H,y0,x,rot,pits):
    ft={}
    for s,g,o in(('l',1,0),('r',-1,.5)): t,to=foot(ph+o,duty,st,g*x,H,y0,g*rot,pits); ft[s]=t; add(R,**{'toe_'+s:(to,0,0)})
    return ft
def walk(f,N=40,v=150.):       # slow and heavy, head low and still, looking at you
    ph=f/N; R={}; duty=.62; st=v*N/30*duty; ft=gait(R,ph,duty,st,20,6,27,5,(34,46,-12)); a=TAU*(ph-.06); sw=cos(a)   # sw 1: left foot in front
    add(R,pelvis=(10,-3*sin(a),-8*sw),spine_01=(4,1.5*sin(a),4*sw),spine_02=(4,1*sin(a),5*sw),spine_03=(3,0,4*sw),spine_04=(3+1*cos(2*a),0,3*sw),neck_01=(-5,0,-2*sw),neck_02=(-6-1.5*cos(2*a),0,-2.5*sw),neck_03=(-6,0,-2*sw),head=(-5+1.5*cos(2*a+.6),0,-1.5*sw))
    for s,g in(('l',1),('r',-1)): q=g*cos(a-.25); add(R,**{'clavicle_'+s:(0,0,g*3*q),'upperarm_'+s:(-8+20*q,-g*4,0),'lowerarm_'+s:(-22+9*q,0,0),'hand_'+s:(10+8*g*cos(a-.9),0,0)})
    fingers(R,12+5*sin(a)); wave(R,ph,5,.6,cyc=(1,1,1,1)); tail(R,ph,5,1,2); return solve(R,(-5*sin(a),-2,-13+3.2*cos(2*a+.5)),ft)
def run(f,N=20,v=600.):        # the chase: long leaps, chest low, long tentacles reach for you
    ph=f/N; R={}; duty=.36; st=v*N/30*duty; ft=gait(R,ph,duty,st,46,2,22,3,(48,82,-16)); a=TAU*(ph-.10); sw=cos(a); b2=cos(2*a+.9)
    add(R,pelvis=(25+3*b2,-4*sin(a),-11*sw),spine_01=(8-3*b2,2*sin(a),6*sw),spine_02=(7-2*b2,1*sin(a),6*sw),spine_03=(6,0,6*sw),spine_04=(5,0,5*sw),neck_01=(-11+b2,0,-3*sw),neck_02=(-13+2*b2,0,-4*sw),neck_03=(-13+2*b2,0,-3*sw),head=(-14+2*b2,0,-2*sw))
    for s,g in(('l',1),('r',-1)): q=g*cos(a-.15); add(R,**{'clavicle_'+s:(0,0,g*6*q),'upperarm_'+s:(-34+38*q,-g*10,0),'lowerarm_'+s:(-52+16*q,0,0),'hand_'+s:(16+14*g*cos(a-.9),0,0)})
    fingers(R,16); wave(R,ph,7,.62,cyc=1,only=['A_r','B_l','C_r','D_l','D_r']); wave(R,ph,4.5,.5,only=['A_l','B_r','C_l']); tail(R,ph,7,1,7); z=-22+9*b2
    w=lambda k,m:[m*ss(0,.25,i/(NTB[k]-1)) for i in range(NTB[k])]; g1,g2,g3=[.5+.5*cos(a+q) for q in(0,2.1,4.2)]
    aims=[('A_l',(70,10,420),(60,-260,400),(20,-430-50*g1,230-40*g1),w('A_l',.72)),('B_r',(-170,20,300),(-190,-200,260),(-70,-370-40*g2,150+40*g2),w('B_r',.72)),('C_l',(190,90,210),(260,-120,110),(110,-340-60*g3,90+50*g3),w('C_l',.72)),
          ('A_r',(-50,110,360),(-110,230,380),(-120,320,300),w('A_r',.6)),('B_l',(110,130,290),(170,240,290),(190,330,230),w('B_l',.6)),('C_r',(-110,120,230),(-170,210,190),(-200,300,170),w('C_r',.6)),('D_l',(60,140,190),(110,230,150),(150,330,130),w('D_l',.6)),('D_r',(-50,110,180),(-80,170,150),(-110,220,130),w('D_r',.6))]
    return solve(R,(-3*sin(a),-10,z),ft,aims)
def whip(k,f,keys,lag):        # weight per bone; the tip follows later than the root
    return [float(K(f-lag*i,*keys)) for i in range(NTB[k])]
def strike(f,N=50):            # pulls three long tentacles back, whips them forward, they hit at frame 19
    ph=f/N; R,p=base(ph); wave(R,ph,cyc=1); tail(R,ph); x=lambda a,b:K(f,(0,(0,0,0)),(11,a),(18,b),(25,b),(N,(0,0,0)))
    add(R,pelvis=x((-9,0,4),(15,0,-3)),spine_01=x((-4,0,2),(7,0,-2)),spine_02=x((-4,0,2),(7,0,-2)),spine_03=x((-4,0,2),(7,0,0)),spine_04=x((-3,0,0),(6,0,0)),neck_01=x((4,0,-2),(-7,0,2)),neck_02=x((5,0,-3),(-9,0,2)),neck_03=x((6,0,-3),(-9,0,2)),head=x((7,0,-2),(-11,0,1)))
    for s,g in(('l',1),('r',-1)): add(R,**{'clavicle_'+s:x((6,0,g*4),(-8,0,-g*6)),'upperarm_'+s:x((26,-g*16,0),(-50,-g*16,0)),'lowerarm_'+s:x((-34,0,0),(-16,0,0)),'hand_'+s:x((-8,0,0),(28,0,0))}); fingers(R,float(K(f,(0,0),(11,-4),(18,20),(25,24),(N,0))),s)
    for i in range(1,8): add(R,**{f'tail_0{i}':x((-3 if i<4 else 1,0,2),(5 if i<4 else 1,0,-4))})
    ft={'l':(tuple(np.array(F0['l'][0])+K(f,(0,(0,0,0)),(9,(0,0,0)),(13,(2,-22,16)),(18,(3,-44,0)),(34,(3,-44,0)),(40,(1,-22,12)),(N-3,(0,0,0)))),F0['l'][1]),'r':(F0['r'][0],tuple(np.array(F0['r'][1])+K(f,(0,(0,0,0)),(11,(0,0,0)),(18,(22,0,0)),(28,(20,0,0)),(N-4,(0,0,0)))))}
    add(R,toe_r=tuple(-K(f,(0,(0,0,0)),(11,(0,0,0)),(18,(22,0,0)),(28,(20,0,0)),(N-4,(0,0,0)))))
    bk=[(0,0),(9,.85),(11,.85),(19,0)]; fw=[(8,0),(17,1),(24,1),(N-9,0)]; aims=[]
    for k,c1,c2,e,d1,d2,d3 in(('A_l',(60,90,430),(130,210,470),(60,110,540),(30,-60,380),(20,-280,270),(8,-520,118)),('B_r',(-150,110,330),(-300,200,340),(-330,40,470),(-90,-60,290),(-70,-240,200),(-30,-430,135)),('C_l',(150,120,260),(330,190,250),(390,20,360),(110,-40,210),(110,-280,120),(45,-500,70))):
        aims+=[(k,c1,c2,e,whip(k,f,bk,.18)),(k,d1,d2,d3,whip(k,f,fw,.25))]
    return solve(R,p+x((0,14,4),(0,-26,-20)),ft,aims)
def threat(f,N=84):            # stands up straight, arms and tentacles spread out, they shiver; then back down
    ph=f/N; R,p=base(ph); wave(R,ph,cyc=2); tail(R,ph,3.5,2); w=float(K(f,(0,0),(8,-.18),(26,1),(58,1),(N,0))); sh=max(w,0)*.9
    for b,v in dict(pelvis=(-14,0,-3),spine_01=(-6,0,0),spine_02=(-6,0,0),spine_03=(-6,0,0),spine_04=(-5,0,0),neck_01=(8,0,0),neck_02=(10,0,0),neck_03=(12,0,0),head=(18,0,0)).items(): add(R,**{b:np.array(v)*w+sh*np.array((.12*sin(f*1.3),0,.16*sin(f*1.5+1)))})
    for s,g in(('l',1),('r',-1)): add(R,**{'upperarm_'+s:np.array((-16,-g*36,0))*w,'lowerarm_'+s:np.array((-36,0,0))*w+sh*np.array((.5*sin(f*1.4+g),0,0)),'hand_'+s:np.array((8,0,0))*w}); fingers(R,-8*w+1.5*sh*sin(f*1.1+g),s)
    aims=[]
    for a,k in enumerate(LN):
        g=1 if k[2]=='l' else -1; L=TA[k][1][-1]; an=math.radians({'A':66,'B':30,'C':2,'D':-22}[k[0]]); r=P0[tb(k,0)]; o=np.array((g*cos(an),.12,sin(an))); up=np.array((-g*sin(an)*.8,-.15,cos(an)*.8)); aims.append((k,r+o*L*.3+(0,26,0),r+o*L*.66-up*L*.12,r+o*L*.82+up*L*.30,[.86*float(K(f-.5*i,(4,0),(27,1),(56,1),(N-8,0))) for i in range(NTB[k])]))
        for i in range(NTB[k]): add(R,**{tb(k,i):sh*np.array((1.7*sin(f*.95-i*.8+a),0,1.5*sin(f*.85-i*.7+2*a)))})
    for i in range(1,8): add(R,**{f'tail_0{i}':(4*w,0,-4*w)})
    return solve(R,p+np.array((0,8,5))*w,F0,aims)
def hurt(f,N=42):              # the grenade: thrown back, one arm over the face, tentacles close in front of it
    ph=f/N; R,p=base(ph); wave(R,ph,cyc=1); tail(R,ph); w=float(K(f,(0,0),(5,1),(16,.92),(N,0))); w2=float(K(f,(0,0),(9,1),(20,1),(N-2,0)))
    for b,v in dict(pelvis=(-15,0,16),spine_01=(-5,0,7),spine_02=(-4,0,8),spine_03=(3,0,8),spine_04=(6,0,8),neck_01=(7,0,10),neck_02=(7,0,12),neck_03=(6,0,12),head=(10,8,12)).items(): add(R,**{b:np.array(v)*w})
    add(R,upperarm_r=np.array((-74,24,20))*w2,lowerarm_r=np.array((-62,0,26))*w2,upperarm_l=np.array((-34,-26,0))*w,lowerarm_l=np.array((-50,0,0))*w,clavicle_r=np.array((-8,0,10))*w2); fingers(R,16*w)
    ft={'l':(tuple(np.array(F0['l'][0])),tuple(np.array(F0['l'][1])+(-7*w,0,0))),'r':(tuple(np.array(F0['r'][0])+K(f,(0,(0,0,0)),(2,(0,4,6)),(5,(-3,24,14)),(9,(-5,46,0)),(27,(-5,46,0)),(32,(-3,24,12)),(38,(0,0,0)))),F0['r'][1])}
    aims=[('A_l',(60,0,400),(90,-170,360),(-60,-210,190),whip('A_l',f,[(0,0),(13,.85),(20,.85),(N-10,0)],.3)),('B_r',(-130,10,300),(-150,-160,290),(50,-190,240),whip('B_r',f,[(0,0),(13,.85),(20,.85),(N-10,0)],.3)),('C_l',(150,60,220),(210,-120,190),(-20,-200,130),whip('C_l',f,[(0,0),(13,.8),(20,.8),(N-12,0)],.3))]
    return solve(R,p+np.array((0,24,-12))*w,ft,aims)
LIST=[('Idle',idle,120,1,None,'standing, breathing, a slow wave runs along every tentacle'),('Walk',walk,40,1,150,'heavy steps, head still'),('Run',run,20,1,600,'the chase: long leaps, the three long tentacles reach forward'),
      ('Strike',strike,50,0,None,'three long tentacles whip forward; they hit at frame 19 (0.63 s), about 4.5 m in front of it'),('Threat',threat,84,0,None,'stands up straight, arms and tentacles spread from frame 26 to 58'),('Hurt',hurt,42,0,None,'the grenade: thrown back at frame 5, arm and tentacles in front of the face until frame 20')]
def frames(n): fn,N=[(q[1],q[2]) for q in LIST if q[0]==n][0]; return [fn(f) for f in range(N+1)]
