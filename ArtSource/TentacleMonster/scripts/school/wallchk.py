# wallchk.py [from to step] : where the skin crosses the wall of the door (outside the door's hole) and the wall of the windows
import sys,re,collections
from ranim import *
mon=np.load(S_+'/monster/work/low.npz'); Vm,Wm,Fm=mon['v'].astype(float),mon['w'].astype(float),mon['f']
FY=40.; E=np.unique(np.sort(np.vstack([Fm[:,[0,1]],Fm[:,[1,2]],Fm[:,[2,0]]]),1),axis=0); BNs=BN; dom=Wm.argmax(1)
grp=lambda b: re.sub(r'tentacle_([a-d])\d+_(l|r)',r'\1_\2',b)
def scene(M): P=np.einsum('vb,bij,vj->vi',Wm,M,np.c_[Vm,np.ones(len(Vm))])[:,:3]; return np.stack([-150-P[:,1],-P[:,0]+FY,P[:,2]],1)
def cross(P,x):
    a,b=P[E[:,0]],P[E[:,1]]; k=(a[:,0]-x)*(b[:,0]-x)<0; t=(x-a[k,0])/(b[k,0]-a[k,0]); return a[k]+(b[k]-a[k])*t[:,None],dom[E[k,0]]
def report(f,fn=None,M=None):
    P=scene(fn(float(f)) if M is None else M); o=[]
    for nm,x in(('wall',-6.),('wall',6.),('window',-289.)):
        q,d=cross(P,x)
        out=np.maximum(np.maximum(np.abs(q[:,1])-150,q[:,2]-270),0) if nm=='wall' else np.full(len(q),1.)
        r=collections.defaultdict(list)
        for p,b,u in zip(q,d,out):
            if u>0: r[grp(BN[b])].append((u,*p))
        for g,v in r.items():
            v=np.array(v); far=P[dom==0]; m=np.array([grp(BN[i])==g for i in dom]); ext=(P[m,0].max()-7.5) if nm=='wall' else (-289-P[m,0].min())
            if v[:,0].max()>2 or nm=='window': o.append(f"{nm} {g}: {v[:,0].max():.0f} outside, at y {v[:,2].min():.0f}..{v[:,2].max():.0f} z {v[:,3].min():.0f}..{v[:,3].max():.0f}, goes {ext:.0f} beyond")
    return o
if __name__=='__main__':
    a,b,s=(int(x) for x in (sys.argv[1:4] if len(sys.argv)>3 else (0,150,6)))
    for f in range(a,b+1,s):
        o=report(f,slain)
        print(f, ' | '.join(o))
