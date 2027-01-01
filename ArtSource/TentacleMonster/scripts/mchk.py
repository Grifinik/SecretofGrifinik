# mchk.py : numbers of every animation: lowest point, feet that slide, jumps between frames, loops closed, how far it reaches
from manim import *; import time,sys
z=np.load('work/low.npz'); V=z['v'].astype(float); W=z['w'].astype(float); sub=np.arange(0,len(V),3); V=V[sub]; W=W[sub]; I0=frames('Idle')[0]; R0=frames('Run')[0]; R1=frames('RunB')[0]
for n,fn,N,loop,sp,_ in [q for q in LIST if len(sys.argv)<2 or q[0] in sys.argv[1:]]:
    t0=time.time(); REACH.clear(); Ms=frames(n); rc=max(REACH) if REACH else 0; Q=np.array([skin(V,W,M) for M in Ms]); v=np.linalg.norm(np.diff(Q,axis=0),axis=2).max(1); ac=np.linalg.norm(np.diff(Q,2,axis=0),axis=2).max(1); J_={b:np.array([(M[IX[b]]@np.r_[P0[b],1])[:3] for M in Ms]) for b in('toe_l','toe_r','calf_l','head','middle_01_l','middle_01_r')}
    e=np.abs(Ms[-1]-(Ms[0] if loop else R0 if n=='Drop' else R1 if n=='DropB' else I0)).max(); e0=0 if loop else np.abs(Ms[0]-I0).max()
    low=[(round(float(q[:,2].min()),1)) for q in Q]; sl=''
    if sp:
        for b in('toe_l','toe_r'): y=J_[b][:,1]; on=J_[b][:,2]<8.6; d=np.diff(y)[on[1:]&on[:-1]]; sl+=f' {b} speed on the floor {d.min()*30:.0f}..{d.max()*30:.0f}'
    if n in('Run','RunB'):
        for b in('middle_01_l','middle_01_r'): y=J_[b][:,1]; on=J_[b][:,2]<5.6; d=np.diff(y)[on[1:]&on[:-1]]; sl+=f' {b} {d.min()*30:.0f}..{d.max()*30:.0f}'
        sl+=f' arm too short by {rc:.1f} cm'
    print(f'{n:7} start {e0:.4f} end {e:.4f} lowest {min(low)} (frame {int(np.argmin(low))}) highest {Q[:,:,2].max():.0f} front {-Q[:,:,1].min():.0f} fastest {v.max():.0f} cm/frame at {int(v.argmax())} jerk {ac.max():.0f} at {int(ac.argmax())} head z {J_["head"][:,2].min():.0f}..{J_["head"][:,2].max():.0f}{sl} [{time.time()-t0:.0f}s]')
