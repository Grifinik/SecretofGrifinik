# fall.py : lets the pieces fall -> w/fall.npz : for every piece its bones and a matrix per frame (monster space, from frame T0 on)
import sys,time; from stage import *; from hits import CH; t0=time.time()
FY=40.; T0=99; END=T0+170; GO={1:99,2:99,3:99,4:124,5:170,6:173,7:173,8:173,9:173}      # when each piece lets go; the body first stands still for 20 frames
HOLD=150; z=np.load('w/cut.npz'); V,W,F,piece,part=z['V'],z['W'],z['F'],z['piece'],z['part']
ARM=('upperarm','lowerarm','hand','index','middle','ring','thumb'); fng=lambda L:[b for b in BN if b.endswith('_'+L) and b.split('_')[0] in FN]; toes=lambda L:['foot_'+L,'toe_'+L]+[t+'_'+L for t in TN_]
HUB={1:[],2:[],3:[],4:['lowerarm_l','hand_l']+fng('l'),5:['neck_01','neck_02','neck_03','head'],6:['spine_01','spine_02','spine_03','spine_04','neck_01','neck_02','clavicle_l','clavicle_r'],7:['spine_01','spine_02','spine_03','spine_04','neck_01','neck_02','clavicle_r','clavicle_l'],8:['pelvis','spine_01','spine_02'],9:['pelvis','spine_01','spine_02']}
CHAIN={1:[['A_l']],2:[['B_r']],3:[['C_l']],4:[],5:[],6:['arm_l','A_l','B_l','C_l','D_l'],7:['arm_r','A_r','B_r','C_r','D_r'],8:['leg_l','tail'],9:['leg_r']}
for p in(1,2,3): CHAIN[p]=CHAIN[p][0]
CH['arm_l']=['upperarm_l','lowerarm_l']; CH['arm_r']=['upperarm_r','lowerarm_r','hand_r']
RIG={'arm_r':('hand_r',fng('r')),'leg_l':('foot_l',toes('l')),'leg_r':('foot_r',toes('r'))}       # fingers and toes go with the hand and the foot
FIRST={}; import pickle; caps,INFO=pickle.load(open('w/caps.pkl','rb'))
for p in(1,2,3): FIRST[p]=CH[INFO[p]['name']].index(INFO[p]['bone'])      # the bone the cut goes through
MC={}
def mats(f):
    if f not in MC: MC[f]=slain(float(f))
    return MC[f]
def jt(M,b): return M[IX[b],:3,:3]@P0[b]+M[IX[b],:3,3]
def en(M,b): return M[IX[b],:3,:3]@np.array(S[b][2],float)+M[IX[b],:3,3]
X=[];R=[];PC=[];KIND=[];edges=[];bends=[];hubs={};chains=[];rng=np.random.default_rng(3); V0=[]
domb=W.argmax(1); M0={p:mats(GO[p] if p<5 else HOLD) for p in HUB}; M1={p:mats((GO[p] if p<5 else HOLD)-1) for p in HUB}
vp={p:np.unique(F[piece==p]) for p in HUB}; Pv={p:skin(V[vp[p]],W[vp[p]],M0[p]) for p in HUB}
def addp(x,r,p,v): X.append(x); R.append(r); PC.append(p); V0.append(v); return len(X)-1
for p in HUB:
    M,Mb=M0[p],M1[p]; hb=set(IX[b] for b in HUB[p]); ix=[]
    if HUB[p]:
        q=Pv[p][[domb[i] in hb for i in vp[p]]]; n=min(26 if p>4 else 10,len(q)); s=[int(np.argmax(((q-q.mean(0))**2).sum(1)))]; d=np.linalg.norm(q-q[s[0]],axis=1)
        while len(s)<n: j=int(d.argmax()); s.append(j); d=np.minimum(d,np.linalg.norm(q-q[j],axis=1))
        c=q.mean(0)
        for j in s: e=q[j]-c; ix.append(addp(q[j]-e/max(np.linalg.norm(e),1)*3.,3.,p,np.zeros(3)))
        for j in s[:10]: ix.append(addp(c*.45+q[j]*.55,7.,p,np.zeros(3)))
    for cn in CHAIN[p]:
        bs=CH[cn]; st=FIRST.get(p,0); 
        if p<4: bs=bs[st:]
        elif cn in('A_l','B_r','C_l'): bs=bs[:{'A_l':FIRST[1],'B_r':FIRST[2],'C_l':FIRST[3]}[cn]+1]
        J_=[jt(M,b) for b in bs]+[en(M,bs[-1])]; Jb=[jt(Mb,b) for b in bs]+[en(Mb,bs[-1])]; rb=[]
        for i,b in enumerate(bs):
            w=Pv[p][domb[vp[p]]==IX[b]]; a_,b_=J_[i],J_[i+1]; u=(b_-a_)/np.linalg.norm(b_-a_)
            rb.append(float(np.median(np.linalg.norm((w-a_)-np.outer((w-a_)@u,u),axis=1))) if len(w)>3 else 3.)
        rb=np.clip(rb,1.,12.); rj=[max(rb[max(i-1,0)],rb[min(i,len(bs)-1)])*.9 for i in range(len(bs)+1)]; vel=[(a_-b_)*30*.55*(p<5) for a_,b_ in zip(J_,Jb)]; id_=[addp(x,r,p,v) for x,r,v in zip(J_,rj,vel)]; ten=cn in TC; st_=.0 
        if ix: ix.append(id_[0]); 
        if cn in('tail','leg_l','leg_r'): pass
        for a_,b_ in zip(id_,id_[1:]): edges.append((a_,b_,np.linalg.norm(X[a_]-X[b_])))
        for a_,b_ in zip(id_,id_[2:]): bends.append((a_,b_,np.linalg.norm(X[a_]-X[b_]),.02 if ten else .035 if cn=='tail' else .06))
        # middle of the long bones, so that legs do not sink into each other
        chains.append((p,cn,bs,id_))
    if ix: hubs[p]=np.array(ix)
X=np.array(X);R=np.array(R);PC=np.array(PC);Vv=np.array(V0); n=len(X); Xo=X.copy(); E_=np.array([(a,b) for a,b,_ in edges]); El=np.array([l for *_,l in edges]); B_=np.array([(a,b) for a,b,*_ in bends]); Bl=np.array([q[2] for q in bends]); Bk_=np.array([q[3] for q in bends]); print(n,'points',len(edges),'rods')
deg=np.zeros(n); np.add.at(deg,E_.ravel(),1); 
go=np.array([GO[p] for p in PC]); SOL=np.array((-(10.+0)+0,MX-CX))     # the soldier's place in monster space: x = -(his Y), y = MX - his X ; (the whole fight moves together, so FY cancels out)
SOL=np.array((-10.,-30.)); WALL=(MX+8,MX+288)   # y of the door's wall and of the windows
pairs=[(i,j) for i in range(n) for j in range(i+1,n) if PC[i]!=PC[j] and PC[i]>4 and PC[j]>4]; PI=np.array(pairs); l0=np.linalg.norm(X[PI[:,0]]-X[PI[:,1]],axis=1); PR=np.minimum((R[PI[:,0]]+R[PI[:,1]]),l0*.98)      # what touches at the start may keep touching
kick={5:((-60,-15,10),(0,0,0)),6:((45,-70,0),0),7:((60,65,0),0),8:((25,-20,0),0),9:((30,20,0),0)}
Vv[PC==4]+=np.array((15.,-190.,110.))
for p,(k,_) in kick.items():
    m=PC==p; h=(X[m,2]-X[m,2].min())/max(np.ptp(X[m,2]),1); Vv[m]=np.array(k)[None]*(.35+.65*h[:,None])
def match(ix,xn):
    a=Xo[ix]; b=xn[ix]; ca,cb=a.mean(0),b.mean(0); U,_,Vt=np.linalg.svd((a-ca).T@(b-cb)); d=np.sign(np.linalg.det(Vt.T@U.T)); Q=Vt.T@np.diag((1,1,d))@U.T; return Q,cb-Q@ca
SUB=10; dt=1/30/SUB; out=np.zeros((END-T0+1,n,3)); out[0]=X; hub_=[{p:(np.eye(3),np.zeros(3)) for p in hubs}]
for f in range(T0,END):
    act=go<=f
    for _ in range(SUB):
        v=Vv.copy(); v[:,2]-=981*dt; v*=.9975 if f<END-60 else .965; xn=np.where(act[:,None],X+v*dt,X)
        for it in range(5):
            a,b=E_.T; d=xn[b]-xn[a]; l=np.linalg.norm(d,axis=1); c=d*((l-El)/np.maximum(l,1e-6)*.5)[:,None]; q=np.zeros_like(xn); np.add.at(q,a,c); np.add.at(q,b,-c); xn+=q*act[:,None]/np.maximum(deg,1)[:,None]*1.3
            a,b=B_.T; d=xn[b]-xn[a]; l=np.linalg.norm(d,axis=1); c=d*((l-Bl)/np.maximum(l,1e-6)*.5*Bk_)[:,None]; q=np.zeros_like(xn); np.add.at(q,a,c); np.add.at(q,b,-c); xn+=q*act[:,None]
            a,b=PI.T; d=xn[b]-xn[a]; l=np.linalg.norm(d,axis=1); h=l<PR
            if h.any(): c=d[h]*((l[h]-PR[h])/np.maximum(l[h],1e-6)*.25)[:,None]; q=np.zeros_like(xn); np.add.at(q,a[h],c); np.add.at(q,b[h],-c); xn+=np.clip(q,-1.5,1.5)*act[:,None]
            for p,ix in hubs.items():
                if GO[p]<=f: Q,t=match(ix,xn); xn[ix]+=.9*(Xo[ix]@Q.T+t-xn[ix])
            lo=R; c=xn[:,2]<lo; 
            if c.any(): xn[c,2]=lo[c]; fr=.35; xn[c,:2]-=(xn[c,:2]-X[c,:2])*fr*act[c,None]
            m=act&(xn[:,1]>WALL[1]-R-2); xn[m,1]=WALL[1]-R[m]-2
            m=act&(xn[:,1]<WALL[0]+R+2)&(xn[:,1]>WALL[0]-30)&(np.abs(-xn[:,0]+FY)>150-R); xn[m,1]=WALL[0]+R[m]+2
            e=xn[:,:2]-SOL; l=np.linalg.norm(e,axis=1); m=act&(l<40+R)&(xn[:,2]<185)&(PC>4); xn[m,:2]+=(e[m]/l[m,None])*np.minimum(40+R[m]-l[m],1.2)[:,None]
        Vv=np.where(act[:,None],(xn-X)/dt,Vv); s=np.linalg.norm(Vv,axis=1); m=act&(s>900); Vv[m]*=(900/s[m])[:,None]; slow=act&(xn[:,2]<R+1.5)&(s<14); Vv[slow]*=.8; X=xn
    out[f-T0+1]=X; hub_.append({p:match(ix,X) for p,ix in hubs.items()})
print('simulated in',round(time.time()-t0,1),'s; speed at the end',np.linalg.norm(Vv,axis=1).max().round(1),'cm/s')
# ---- bones: every piece has its own copies
def mr(a,b): a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); return minrot(a,b) if a@b>-.9999 else np.diag((-1,-1,1.))
names=[];M_=[]; nf=END-T0+1
for p in HUB:
    G_={}; 
    for b in HUB[p]: G_[b]=np.stack([np.block([[hub_[f][p][0],hub_[f][p][1][:,None]],[np.zeros((1,3)),np.ones((1,1))]]) for f in range(nf)])
    for (q,cn,bs,id_) in chains:
        if q!=p: continue
        prev=np.stack([hub_[f][p][0] for f in range(nf)]) if p in hubs else np.stack([np.eye(3)]*nf)
        for i,b in enumerate(bs):
            D_=np.zeros((nf,4,4)); D_[:,3,3]=1; d0=Xo[id_[i+1]]-Xo[id_[i]]
            for f in range(nf): Q=mr(prev[f]@d0,out[f,id_[i+1]]-out[f,id_[i]])@prev[f]; D_[f,:3,:3]=Q; D_[f,:3,3]=out[f,id_[i]]-Q@Xo[id_[i]]
            G_[b]=D_; prev=D_[:,:3,:3]
        if cn in RIG: 
            for b in RIG[cn][1]: G_[b]=G_[RIG[cn][0]]
    for b,D_ in G_.items():
        A_=np.einsum('fij,jk->fik',D_,M0[p][IX[b]]); 
        for f in range(nf):
            if T0+f<(GO[p] if p<5 else HOLD): A_[f]=mats(T0+f)[IX[b]]
        names.append((p,b)); M_.append(A_)
M_=np.array(M_); print(len(names),'bones')
# weights of every corner of a piece: bones the piece does not have go to the nearest one it has
k={nb:i for i,nb in enumerate(names)}; np.savez('w/fall.npz',M=M_.astype(np.float32),names=np.array([f'{p}:{b}' for p,b in names]),pts=out.astype(np.float32),pc=PC,R=R,T0=T0,GO=np.array([GO[p] for p in sorted(GO)]))
miss={}
for p in HUB:
    w=W[vp[p]].sum(0); miss[p]={BN[i]:round(float(w[i]),1) for i in np.argsort(-w) if w[i]>.5 and (p,BN[i]) not in k}
print('weights without a bone',miss); last=out[-1]
for p in HUB: q=last[PC==p]; print(p,'rests x',q[:,0].min().round(),q[:,0].max().round(),'y',q[:,1].min().round(),q[:,1].max().round(),'top',q[:,2].max().round())
