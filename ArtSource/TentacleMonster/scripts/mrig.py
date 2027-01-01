# mrig.py : the tentacle monster's bones, skin weights as a function of the place, and a small solver to pose it
from body import *
from scipy.sparse import coo_matrix
FN=['index','middle','ring','thumb']; TN_=['t1','t2','t3']; un=lambda q:np.asarray(q,float)/np.linalg.norm(q)
def digits():
    D={}
    for s in(1,-1):
        L='l' if s>0 else 'r'; v=lambda x,y,z:vec(s*x,y,z)
        for n,dx,sp,l1,l2,cl in(('index',-5.6,-.24,19,17,13),('middle',.2,.02,22,19,15),('ring',5.8,.27,19.5,17,13)):
            b=v(66+dx,-41,128); d1=un(vec(s*sp,-.62,-1)); k1=b+d1*l1; d2=un(vec(s*sp*.4,.12,-1)); k2=k1+d2*l2; d3=un(vec(s*sp*.1,.55,-1)); D[n+'_'+L]=(b,k1,k2,k2+d3*cl)
        b=v(60,-30,140); k1=b+vec(s*-.5,-.5,-.85)*14; k2=k1+vec(s*-.12,-.25,-1)*10; D['thumb_'+L]=(b,k1,k2,k2+vec(0,3,-11))
        for n,dx,sp,l1,l2,cl in(('t1',-6.2,-.42,13,9,9.5),('t2',0,.02,17,11,11.5),('t3',6.4,.44,13.5,9,9.5)):
            b=v(32+dx,-8,7.2); d=un(vec(s*sp,-1,0)); k1=b+d*l1; D[n+'_'+L]=(b,k1,k1+d*l2,k1+d*(l2+cl))
    return D
DIG=digits(); TC=tent_curves(); NTB={k:(13 if k in LONG else 10) for k in TC}; TA={}
for k,(q,r,L) in TC.items():      # joints of a tentacle: equal steps from the skin of the back to the tip
    a=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; n=NTB[k]; nd=np.linspace(13.,a[-1],n+1); nd=13+(a[-1]-13)*(np.linspace(0,1,n+1)**.93); TA[k]=(a,nd,np.stack([np.interp(nd,a,q[:,i]) for i in range(3)],1))
TPAR={k:('spine_04' if k[0]=='A' else 'spine_03' if k[0] in'BC' else 'spine_02') for k in TC}; TP=lambda k:'tentacle_'+k[0].lower()+'_'
def tb(k,i): return f'tentacle_{k[0].lower()}{i+1:02d}_{k[2]}'
def skeleton():
    S={}; j=J; ch=['pelvis','spine_01','spine_02','spine_03','spine_04','neck_01','neck_02','neck_03','head']
    for i,b in enumerate(ch): S[b]=(ch[i-1] if i else None,j[b],j[ch[i+1]] if i<8 else j['head_end'])
    tl=[f'tail_0{i}' for i in range(1,8)]
    for i,b in enumerate(tl): S[b]=(tl[i-1] if i else 'pelvis',j[b],j[tl[i+1]] if i<6 else j['tail_end'])
    for L in'lr':
        S['clavicle_'+L]=('spine_04',j['clavicle_'+L],j['upperarm_'+L]); S['upperarm_'+L]=('clavicle_'+L,j['upperarm_'+L],j['lowerarm_'+L]); S['lowerarm_'+L]=('upperarm_'+L,j['lowerarm_'+L],j['hand_'+L]); S['hand_'+L]=('lowerarm_'+L,j['hand_'+L],j['hand_end_'+L])
        for n in FN: b,p1,p2,p3=DIG[n+'_'+L]; S[f'{n}_01_{L}']=('hand_'+L,tuple(b),tuple(p1)); S[f'{n}_02_{L}']=(f'{n}_01_{L}',tuple(p1),tuple(p2)); S[f'{n}_03_{L}']=(f'{n}_02_{L}',tuple(p2),tuple(p3))
        S['thigh_'+L]=('pelvis',j['thigh_'+L],j['calf_'+L]); S['calf_'+L]=('thigh_'+L,j['calf_'+L],j['foot_'+L]); S['foot_'+L]=('calf_'+L,j['foot_'+L],j['toe_'+L]); S['toe_'+L]=('foot_'+L,j['toe_'+L],j['toe_end_'+L])
        for n in TN_: b,p1,p2,p3=DIG[n+'_'+L]; S[f'{n}_{L}']=('toe_'+L,tuple(b),tuple(p2))
    for k in TC:
        nd=TA[k][2]
        for i in range(NTB[k]): S[tb(k,i)]=(tb(k,i-1) if i else TPAR[k],tuple(nd[i]),tuple(nd[i+1]))
    return S
S=skeleton(); BN=list(S); IX={b:i for i,b in enumerate(BN)}
def poly_arc(P,Q):      # nearest place on a line of points: arc length, distance, total
    best=np.full(len(P),1e9); a_=np.zeros(len(P)); acc=0
    for a,b in zip(Q[:-1],Q[1:]):
        d=b-a; l=np.linalg.norm(d); d=d/l; t=np.clip((P-a)@d,0,l); e=np.linalg.norm(P-a-t[:,None]*d,axis=1); u=e<best; best[u]=e[u]; a_[u]=acc+t[u]; acc+=l
    return a_,best,acc
def chainw(a,joints,hw):    # a: arc length; joints between the bones; -> weights per bone
    st=[ss(j-h,j+h,a) for j,h in zip(joints,hw)]; w=np.ones((len(a),len(joints)+1))
    for i in range(len(joints)+1): w[:,i]=(st[i-1] if i else 1)*(1-(st[i] if i<len(joints) else 0))
    return w/w.sum(1,keepdims=True)
def tentw(P,k):
    a,nd,_=TA[k]; q=TC[k][0]; s,_,_=poly_arc(P,q); hw=[(nd[i+1]-nd[i])*.46 for i in range(NTB[k]-1)]; return chainw(s,nd[1:-1],hw),s
TAGS=['trunk','tail','head']+[q+L for q in('arm_','leg_') for L in'lr']+['ten_'+k for k in TC]
def rawdist(P):
    m=build(); mp={t:i for i,t in enumerate(TAGS)}; al={'eye':'head','horn':'head','nostril':'head','ridge':'x','claw':'x'}; ti=np.array([mp.get(al.get(t,t),-1) for t in m.tag],np.int32); return nearest(*m.pack(),P.astype(float),ti,len(TAGS))
def weights(P,D=None):
    P=P.astype(float); D=rawdist(P) if D is None else D; n=len(P); W=np.zeros((n,len(BN))); Jv=lambda b:np.array(J[b],float); g=lambda t:D[:,TAGS.index(t)]
    ch=['pelvis','spine_01','spine_02','spine_03','spine_04','neck_01','neck_02','neck_03','head']; q=[Jv(b) for b in ch]+[Jv('head_end')]; a,_,_=poly_arc(P,q); jl=np.cumsum([np.linalg.norm(q[i+1]-q[i]) for i in range(8)]); cw=chainw(a,jl,[8,9,10,9,9,8,8,7]); hd=ss(4,-6,((P-headX()[:3,3])@headX()[:3,:3])[:,1])*(P[:,2]>262)*(P[:,1]<-70); cw*=(1-hd)[:,None]; cw[:,8]+=hd
    for i,b in enumerate(ch): W[:,IX[b]]=cw[:,i]
    core=np.minimum(g('trunk'),g('head')); tl=[f'tail_0{i}' for i in range(1,8)]; q=[Jv('pelvis')]+[Jv(b) for b in tl]+[Jv('tail_end')]; a,_,_=poly_arc(P,q); jl=np.cumsum([np.linalg.norm(q[i+1]-q[i]) for i in range(7)]); tw=chainw(a,jl,[9,11,13,14,14,14,14]); al=np.clip((core-g('tail'))/9+.45,0,1)*(P[:,1]>16); X=np.zeros_like(W); X[:,IX['pelvis']]=tw[:,0]
    for i,b in enumerate(tl): X[:,IX[b]]=tw[:,i+1]
    W=W*(1-al[:,None])+X*al[:,None]; body=np.minimum(core,g('tail'))
    for L,sd in(('l',1),('r',-1)):
        own=P[:,0]*sd>0
        for leg in(0,1):
            d=g(('leg_' if leg else 'arm_')+L); a=np.clip((body-d)/(10 if leg else 8)+.42,0,1)*own; X=np.zeros_like(W)
            if not leg:
                c0,u0,e,h,t=[Jv(b+'_'+L) for b in('clavicle','upperarm','lowerarm','hand','hand_end')]; u1,u2,u3=un(e-u0),un(h-e),un(t-h); s0=ss(-13,11,(P-u0)@un(un(u0-c0)+u1)); s1=ss(-7,7,(P-e)@un(u1+u2)); s1=np.where(P[:,2]<e[2]-34,1,s1); s2=ss(-5,5,(P-h)@un(u2+u3))*(P[:,2]<h[2]+16)
                X[:,IX['clavicle_'+L]]=1-s0; X[:,IX['upperarm_'+L]]=s0*(1-s1); X[:,IX['lowerarm_'+L]]=s0*s1*(1-s2); X[:,IX['hand_'+L]]=s0*s1*s2; base='hand_'+L; names=FN
            else:
                hp,kn,an,to=[Jv(b+'_'+L) for b in('thigh','calf','foot','toe')]; u1,u2,u3=un(kn-hp),un(an-kn),un(to-an); s0=ss(-22,8,(P-hp)@u1); s1=ss(-9,9,(P-kn)@un(u1+u2)); s1=np.where((P[:,2]<72)|(np.linalg.norm(P-an,axis=1)<22),1,s1); s2=ss(-6,6,(P-an)@un(u2+u3))*(P[:,2]<66); s2=np.where(P[:,2]<30,1,s2); s3=ss(5,-5,P[:,1]-to[1])*(P[:,2]<24)
                X[:,IX['pelvis']]=1-s0; X[:,IX['thigh_'+L]]=s0*(1-s1); X[:,IX['calf_'+L]]=s0*s1*(1-s2); X[:,IX['foot_'+L]]=s0*s1*s2*(1-s3); X[:,IX['toe_'+L]]=s0*s1*s2*s3; base='toe_'+L; names=TN_
            dd=[]; aa=[]
            for q_ in names: s_,d_,_=poly_arc(P,list(DIG[q_+'_'+L])); dd.append(d_); aa.append(s_)
            near=np.argmin(np.stack(dd,1),1)
            for qi,q_ in enumerate(names):
                Q=DIG[q_+'_'+L]; f=(near==qi)&(a>.3)&((P[:,2]<Q[0][2]+6) if not leg else (P[:,2]<20)); s=ss(-3,3,(P-Q[0])@un(Q[1]-Q[0]))*f; mv=X[:,IX[base]]*s; X[:,IX[base]]-=mv
                if leg: X[:,IX[f'{q_}_{L}']]+=mv
                else:
                    l1=np.linalg.norm(Q[1]-Q[0]); l2=np.linalg.norm(Q[2]-Q[1]); cw=chainw(aa[qi],[l1,l1+l2],[2.6,2.2])
                    for i in range(3): X[:,IX[f'{q_}_0{i+1}_{L}']]+=mv*cw[:,i]
            W=W*(1-a[:,None])+X*a[:,None]; body=np.minimum(body,d)
    allb=np.min(D[:,:7],1); td=D[:,7:]; tn=np.argmin(td,1); free=np.zeros(n)
    for i,k in enumerate(TC):
        o=np.where((tn==i)&(td[:,i]<allb+6))[0]
        if not len(o): continue
        cw,s=tentw(P[o],k); a=ss(4,30,s)*np.clip((allb[o]-td[o,i])/6+.6,0,1); a=np.maximum(a,ss(22,35,s)); X=np.zeros((len(o),len(BN)))
        for b in range(NTB[k]): X[:,IX[tb(k,b)]]=cw[:,b]
        W[o]=W[o]*(1-a[:,None])+X*a[:,None]; free[o]=a
    return W/np.maximum(W.sum(1,keepdims=True),1e-9),free
def smooth(W,F,free,it=10):
    n=len(W); q=np.r_[F[:,0],F[:,1],F[:,2],F[:,1],F[:,2],F[:,0]]; r=np.r_[F[:,1],F[:,2],F[:,0],F[:,0],F[:,1],F[:,2]]; A=coo_matrix((np.ones(len(q)),(q,r)),shape=(n,n)).tocsr(); A.data[:]=1; dg=np.maximum(np.asarray(A.sum(1)).ravel(),1)[:,None]; fine=(.55*(1-ss(.75,1,free)))[:,None]
    for _ in range(it): W=W*(1-fine)+fine*(A@W)/dg
    return W
def four(W):
    o=np.argsort(-W,1)[:,4:]; W=W.copy(); np.put_along_axis(W,o,0,1); W[W<.012]=0; return W/W.sum(1,keepdims=True)
# ---- poses: rotations per bone (degrees round the world axes of its parent's frame), pelvis moved; legs by planted feet
P0={b:np.array(S[b][1],float) for b in BN}; REACH=[]
def matslerp(A,B,w):
    d=A.T@B; t=math.acos(max(-1,min(1,(np.trace(d)-1)/2)))
    if t<1e-5 or w<=0: return A
    x=np.array((d[2,1]-d[1,2],d[0,2]-d[2,0],d[1,0]-d[0,1])); x=x/np.linalg.norm(x); k=np.array([[0,-x[2],x[1]],[x[2],0,-x[0]],[-x[1],x[0],0]]); h=w*t; return A@(np.eye(3)+math.sin(h)*k+(1-math.cos(h))*k@k)
def outward(pl,u,deg,L):          # turns the knee or elbow away from the body (deg below 0: towards it) round the line from hip to foot
    if not deg: return pl
    q=np.cross(u,pl); q=q if q[0]*(1 if L=='l' else -1)>=0 else -q; w=math.radians(deg); return pl*math.cos(w)+q*math.sin(w)
def pose(R,pos=(0,0,0),feet=None,hands=None):   # feet: toe joint and turn of the foot; hands: first joint of the middle finger and turn of the hand
    D={};P={}
    for b in BN:
        p=S[b][0]; r=rotm(*R.get(b,(0,0,0)))
        if p is None: D[b]=r; P[b]=P0[b]+np.array(pos,float)
        else: D[b]=D[p]@r; P[b]=P[p]+D[p]@(P0[b]-P0[p])
        if feet and b[:5]=='thigh' and b[-1] in feet:
            L=b[-1]; T=np.array(feet[L][0],float); hr=rotm(*feet[L][1]); a0,b0,c0=P0['thigh_'+L],P0['calf_'+L],P0['foot_'+L]; an=T+hr@(c0-P0['toe_'+L]); A=P[b]; l1=np.linalg.norm(b0-a0); l2=np.linalg.norm(c0-b0); v=an-A; d=min(np.linalg.norm(v),(l1+l2)*.995); u=un(v); ca=(l1*l1+d*d-l2*l2)/(2*l1*d); sa=math.sqrt(max(0,1-ca*ca)); pl=un(np.cross(D['pelvis']@un(np.cross(un(c0-a0),un(b0-a0))),u)); pl=outward(pl,u,R.get('_knee_'+L,(0,))[0],L); B_=A+u*l1*ca+pl*l1*sa; En=A+u*d
            fr=lambda d_,n_:np.stack([un(d_),un(n_-un(d_)*(n_@un(d_))),np.cross(un(d_),un(n_-un(d_)*(n_@un(d_))))],1); n0=np.cross(un(c0-a0),un(b0-a0)); n1=np.cross(u,un(B_-A)); D[b]=fr(B_-A,n1)@fr(b0-a0,n0).T; D['_calf_'+L]=(fr(En-B_,n1)@fr(c0-b0,n0).T,B_,hr,En)
        if feet and b[:4]=='calf' and '_'+b in D: D[b],P[b]=D['_'+b][0],D['_'+b][1]
        if feet and b[:4]=='foot' and '_calf_'+b[-1] in D: D[b],P[b]=D['_calf_'+b[-1]][2],D['_calf_'+b[-1]][3]
        if hands and b[:8]=='upperarm' and b[-1] in hands:
            L=b[-1]; T=np.array(hands[L][0],float); hr=hands[L][1]; hr=hr if isinstance(hr,np.ndarray) else rotm(*hr); a0,b0,c0=P0['upperarm_'+L],P0['lowerarm_'+L],P0['hand_'+L]; W_=T+hr@(c0-P0['middle_01_'+L]); A=P[b]; l1=np.linalg.norm(b0-a0); l2=np.linalg.norm(c0-b0); v=W_-A; d=min(np.linalg.norm(v),(l1+l2)*.992); u=un(v); ca=(l1*l1+d*d-l2*l2)/(2*l1*d); sa=math.sqrt(max(0,1-ca*ca)); n0=un(np.cross(un(c0-a0),un(b0-a0))); pl=un(np.cross(D[p]@n0,u)); pl=outward(pl,u,R.get('_elbow_'+L,(0,))[0],L); B_=A+u*l1*ca+pl*l1*sa; En=A+u*d; REACH.append(np.linalg.norm(v)-d)
            fr=lambda d_,n_:np.stack([un(d_),un(n_-un(d_)*(n_@un(d_))),np.cross(un(d_),un(n_-un(d_)*(n_@un(d_))))],1); n1=np.cross(u,un(B_-A)); wk=hands[L][2] if len(hands[L])>2 else 1.; D[b]=matslerp(D[b],fr(B_-A,n1)@fr(b0-a0,n0).T,wk); D['_arm_'+L]=(fr(En-B_,n1)@fr(c0-b0,n0).T,hr,wk)
        if hands and b[:8]=='lowerarm' and '_arm_'+b[-1] in D: q_=D['_arm_'+b[-1]]; D[b]=matslerp(D[b],q_[0],q_[2])
        if hands and b[:5]=='hand_' and '_arm_'+b[-1] in D: q_=D['_arm_'+b[-1]]; D[b]=matslerp(D[b],q_[1],q_[2])
    M=np.zeros((len(BN),4,4))
    for i,b in enumerate(BN): M[i,:3,:3]=D[b]; M[i,:3,3]=P[b]-D[b]@P0[b]; M[i,3,3]=1
    return M
def skin(V,W,M): T=np.tensordot(W,M,(1,0)); return np.einsum('nij,nj->ni',T[:,:3,:3],V)+T[:,:3,3]
