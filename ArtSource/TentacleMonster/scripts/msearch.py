import sys,itertools; import manim as A,mrig; from manim import *; from scipy.spatial import cKDTree; from multiprocessing import Pool
z=np.load('work/low.npz'); V=z['v'].astype(float); W=z['w'].astype(float); F=z['f']
mb=W.argmax(1); grp=lambda L,w:np.flatnonzero(np.isin(mb,[IX[b] for b in BN if b.endswith('_'+L) and any(b.startswith(p) for p in w)]))
LEG=('thigh_','calf_','foot_','toe_')+tuple(t+'_' for t in TN_); ARM=('upperarm_','lowerarm_','hand_')+tuple(n+'_0' for n in FN); G={'leg_l':grp('l',LEG),'leg_r':grp('r',LEG),'arm_l':grp('l',ARM),'arm_r':grp('r',ARM)}
PR=(('leg_l','leg_r'),('arm_l','arm_r'),('leg_l','arm_l'),('leg_r','arm_r'),('leg_l','arm_r'),('leg_r','arm_l')); AN=sys.argv[2] if len(sys.argv)>2 else 'run'; NF=18 if AN=='run' else 17; use=np.zeros(len(V),bool)
for k in G.values(): use[k]=1
F=F[use[F].all(1)]; idx=np.flatnonzero(use); mp=-np.ones(len(V),int); mp[idx]=np.arange(len(idx)); F=mp[F]; G={k:mp[i] for k,i in G.items()}; V=V[idx]; W=W[idx]
def score(P):
    for k,v in P.items(): setattr(A,k,v)
    mrig.REACH.clear(); nf=NF; D=np.zeros(nf); S_=0; gap=99.
    for f in range(nf):
        q=skin(V,W,getattr(A,AN)(f)); fn=np.cross(q[F[:,1]]-q[F[:,0]],q[F[:,2]]-q[F[:,0]]); N=np.zeros_like(q)
        for i in range(3): np.add.at(N,F[:,i],fn)
        N/=np.linalg.norm(N,axis=1)[:,None]+1e-9
        for a,b in PR:
            ia,ib=G[a],G[b]; d,j=cKDTree(q[ib]).query(q[ia],distance_upper_bound=14); k=d<14
            if (a,b)==('leg_l','leg_r'): gap=min(gap,d.min())
            if k.any(): s=-((q[ia[k]]-q[ib[j[k]]])*N[ib[j[k]]]).sum(1); D[f]=max(D[f],s.max()); S_+=np.clip(s,0,None).sum()/1000
    return P,D,S_,max(mrig.REACH+[0]),gap
OBJ=lambda r:r[1].max()+.5*r[2]+3*max(r[3],0)+1.5*max(0,3.5-r[4])+.15*np.sort(r[1])[-6:].sum()
def show(r): P,D,s,h,g=r; print(f'{OBJ(r):5.2f} deepest {D.max():4.1f} sum {s:5.2f} arm short {h:3.1f} legs apart {g:4.1f} |',' '.join(f'{v:.0f}' for v in D),'|',','.join(f'{k}={v:.4g}' for k,v in P.items()),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='random':      # msearch.py random run "start values" "step sizes" rounds
        P0_=eval(f'dict({sys.argv[3]})'); ST=eval(f'dict({sys.argv[4]})'); rg=np.random.default_rng(1)
        with Pool(4) as P:
            best=score(P0_); show(best)
            for k in range(int(sys.argv[5])):
                Q=[{a:float(v+rg.normal()*ST.get(a,0)*(.85**k)*(rg.random()<.6)) for a,v in best[0].items()} for _ in range(40)]
                best=min([best]+list(P.imap_unordered(score,Q)),key=OBJ); show(best)
    else:
        G_=eval(sys.argv[1]); Q=[dict(zip(G_,v)) for v in itertools.product(*G_.values())]
        with Pool(4) as P: R=sorted(P.imap_unordered(score,Q),key=OBJ)
        for r in R[:10]: show(r)
