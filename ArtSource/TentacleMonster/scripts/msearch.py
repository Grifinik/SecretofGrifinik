import sys,itertools; import manim as A,mrig; from manim import *; from scipy.spatial import cKDTree; from multiprocessing import Pool
z=np.load('work/low.npz'); V=z['v'].astype(float); W=z['w'].astype(float); F=z['f']
mb=W.argmax(1); grp=lambda L,w:np.flatnonzero(np.isin(mb,[IX[b] for b in BN if b.endswith('_'+L) and any(b.startswith(p) for p in w)]))
LEG=('thigh_','calf_','foot_','toe_')+tuple(t+'_' for t in TN_); ARM=('upperarm_','lowerarm_','hand_')+tuple(n+'_0' for n in FN); G={'leg_l':grp('l',LEG),'leg_r':grp('r',LEG),'arm_l':grp('l',ARM),'arm_r':grp('r',ARM)}
PR=(('leg_l','leg_r'),('arm_l','arm_r'),('leg_l','arm_l'),('leg_r','arm_r'),('leg_l','arm_r'),('leg_r','arm_l')); AN=sys.argv[2] if len(sys.argv)>2 else 'run'; NF=18 if AN=='run' else 17; use=np.zeros(len(V),bool)
for k in G.values(): use[k]=1
F=F[use[F].all(1)]; idx=np.flatnonzero(use); mp=-np.ones(len(V),int); mp[idx]=np.arange(len(idx)); F=mp[F]; G={k:mp[i] for k,i in G.items()}; V=V[idx]; W=W[idx]
def score(P):
    for k,v in P.items(): setattr(A,k,v)
    mrig.REACH.clear(); nf=NF; D=np.zeros(nf); S_=0
    for f in range(nf):
        q=skin(V,W,getattr(A,AN)(f)); fn=np.cross(q[F[:,1]]-q[F[:,0]],q[F[:,2]]-q[F[:,0]]); N=np.zeros_like(q)
        for i in range(3): np.add.at(N,F[:,i],fn)
        N/=np.linalg.norm(N,axis=1)[:,None]+1e-9
        for a,b in PR:
            ia,ib=G[a][::2],G[b]; d,j=cKDTree(q[ib]).query(q[ia],distance_upper_bound=14); k=d<14
            if k.any(): s=-((q[ia[k]]-q[ib[j[k]]])*N[ib[j[k]]]).sum(1); D[f]=max(D[f],s.max()); S_+=np.clip(s,0,None).sum()/1000
    return P,D,S_,max(mrig.REACH+[0])
if __name__=='__main__':
    G_=eval(sys.argv[1]); Q=[dict(zip(G_,v)) for v in itertools.product(*G_.values())]; R=[]
    with Pool(4) as P:
        for r in P.imap_unordered(score,Q): R.append(r)
    R.sort(key=lambda r:r[1].max()+.5*r[2]+3*max(r[3],0))
    for P,D,s,h in R[:10]+R[-1:]: print(f'deepest {D.max():4.1f} sum {s:6.2f} arm short {h:4.1f}',{k:v for k,v in P.items()},' '.join(f'{v:.0f}' for v in D))
