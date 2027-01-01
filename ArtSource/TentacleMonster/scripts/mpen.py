# mpen.py XH,XA,KN,EL,YH,YA,GA : how deep arms and legs go into each other, frame by frame, and with which bones
import sys; import manim as A; from manim import *; from scipy.spatial import cKDTree
z=np.load('work/low.npz'); V=z['v'].astype(float); W=z['w'].astype(float); F=z['f'] if 'f' in z.files else z['t']; F=F[:,:3] if F.shape[1]==3 else np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]])
if len(sys.argv)>1: [setattr(A,k,v) for k,v in eval('dict('+sys.argv[1]+')').items()]
mb=W.argmax(1); grp=lambda L,w:np.isin(mb,[IX[b] for b in BN if b.endswith('_'+L) and any(b.startswith(p) for p in w)])
LEG=('thigh_','calf_','foot_','toe_')+tuple(t+'_' for t in TN_); ARM=('upperarm_','lowerarm_','hand_')+tuple(n+'_0' for n in FN); G={'leg_l':grp('l',LEG),'leg_r':grp('r',LEG),'arm_l':grp('l',ARM),'arm_r':grp('r',ARM)}
AN=sys.argv[2] if len(sys.argv)>2 else "Run"; MM=frames(AN)
for f in range(len(MM)):
    q=skin(V,W,MM[f]); fn=np.cross(q[F[:,1]]-q[F[:,0]],q[F[:,2]]-q[F[:,0]]); N=np.zeros_like(q)
    for i in range(3): np.add.at(N,F[:,i],fn)
    N/=np.linalg.norm(N,axis=1)[:,None]+1e-9; out=[]
    for a,b in(('leg_l','leg_r'),('arm_l','arm_r'),('leg_l','arm_l'),('leg_r','arm_r'),('leg_l','arm_r'),('leg_r','arm_l')):
        ia,ib=np.flatnonzero(G[a]),np.flatnonzero(G[b]); d,j=cKDTree(q[ib]).query(q[ia]); s=((q[ia]-q[ib[j]])*N[ib[j]]).sum(1); ins=(s<0)&(d<14)
        if ins.any(): k=np.argmax(np.where(ins,-s,-1)); out.append(f'{a}-{b} {-s[k]:.1f} deep ({ins.sum()} points, {BN[mb[ia[k]]]} in {BN[mb[ib[j[k]]]]})')
        elif d.min()<3: k=d.argmin(); out.append(f'{a}-{b} gap {d.min():.1f} ({BN[mb[ia[k]]]}, {BN[mb[ib[j[k]]]]})')
    print(f'{f:3}',' | '.join(out) or 'free')
