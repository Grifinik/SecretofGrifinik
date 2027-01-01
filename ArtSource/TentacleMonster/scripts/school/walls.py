# walls.py : keeps the tentacles and the tail out of the walls of the school's corridor (ranim.py puts Slain through keep_off()).
# A joint may go from the corridor into the room only through the door; otherwise the tentacle bends along the wall. Lengths stay as they are.
from manim import *
FY=40.; WALL=(-7.5,7.5); HALF=150.; TOP=270.; GLASS=-287.; CEIL=348.; HOLE=(-748.,-452.)       # scene space: x into the room, y south, z up
CHAINS={k:[tb(k,i) for i in range(NTB[k])] for k in TC}; CHAINS['tail']=[f'tail_0{i}' for i in range(1,8)]
def scene(p): p=np.asarray(p,float); return np.stack([-150-p[...,1],-p[...,0]+FY,p[...,2]],-1)
def back(q): return np.stack([FY-q[...,1],-150-q[...,0],q[...,2]],-1)
RAD={}
for k_ in TC: n_=NTB[k_]; RAD[k_]=np.interp(np.arange(n_+1)/n_,(0,.08,.25,.5,1),(19,14,10.5,7.5,5)) if n_>10 else np.interp(np.arange(n_+1)/n_,(0,.1,.3,.6,1),(16,11.5,8.5,6,4.5))
RAD['tail']=np.array(TR,float)
def push(p,r,side):      # one place on a tentacle -> where it may be, and on which side of the wall it is then
    q=p.copy(); lo,hi=WALL[0]-r,WALL[1]+r; oy=max(abs(q[1])-(HALF-r),0); oz=max(q[2]-(TOP-r),0); out=math.hypot(oy,oz)
    if side!='R':
        if q[0]>lo:
            deep=q[0]-lo
            if out>0:
                if side=='D' and out<60 or out<min(.6*deep,45): q[1]-=math.copysign(oy,q[1]); q[2]-=oz; side='D'
                else: q[0]=lo
            else: side='D'
        if q[0]>hi and side=='D': side='R'
        if q[0]<=lo: side='C'
    elif q[0]<hi:
        if out>0 and q[0]>lo and out<hi-q[0]: q[1]-=math.copysign(oy,q[1]); q[2]-=oz
        elif out>0: q[0]=hi
        if q[0]<=lo: side='C'
    if q[0]<0: q[0]=max(q[0],GLASS+r)
    if not(q[0]<0 and HOLE[0]<q[1]<HOLE[1]): q[2]=min(q[2],CEIL-r)
    q[2]=max(q[2],min(r,p[2])); return q,side
def relax(Q,L,r,n,k0=1):
    Q=Q.copy(); m=len(L); T=np.linspace(0,1,5)[1:]
    for it in range(n):
        D_=np.zeros_like(Q); w=np.zeros(len(Q)); side='C'
        for i in range(m):
            for t in T:
                p=Q[i]*(1-t)+Q[i+1]*t; q,side=push(p,r[i]*(1-t)+r[i+1]*t,side); d=q-p
                if d@d>1e-6: a,b=(1-t)*(i>=k0),t; s=a*a+b*b; D_[i]+=d*a/max(s,1e-6)*a; w[i]+=a; D_[i+1]+=d*b/max(s,1e-6)*b; w[i+1]+=b
        Q+=D_/np.maximum(w,1.)[:,None]
        for i in range(m):        # lengths, from the root outwards
            d=Q[i+1]-Q[i]; l=np.linalg.norm(d); c=d*(1-L[i]/max(l,1e-6)); 
            if i<k0: Q[i+1]-=c
            else: Q[i]+=c*.35; Q[i+1]-=c*.65
        for i in range(1,m-1):    # no sharp kinks: a joint comes a little towards the middle of its neighbours
            e=(Q[i-1]+Q[i+1])/2-Q[i]; h=np.linalg.norm(e); lim=.30*min(L[i-1],L[i])
            if h>lim and i>=k0: Q[i]+=e*(1-lim/h)*.3
    for i in range(m): d=Q[i+1]-Q[i]; Q[i+1]=Q[i]+d/np.linalg.norm(d)*L[i]
    return Q
def joints(M,bs):
    P=[M[IX[b],:3,:3]@P0[b]+M[IX[b],:3,3] for b in bs]; b=bs[-1]; P.append(M[IX[b],:3,:3]@np.array(S[b][2],float)+M[IX[b],:3,3]); return np.array(P)
def keep_off(fn,N,sigma=1.6,names=None):
    """fn(f) -> the matrices of frame f. Gives the same function with the tentacles out of the walls."""
    store={}
    def work():
        raw=[fn(float(f)) for f in range(N+1)]
        for k,bs in CHAINS.items():
            r=RAD[k]; q=np.stack([scene(joints(M,bs)) for M in raw]); L=np.linalg.norm(np.diff(q[0],axis=0),axis=1); o=np.stack([relax(x,L,r,40) for x in q]); d=o-q
            for sg,n in((sigma*1.6,14),(sigma,8),(sigma,0)):       # the way round the wall changes slowly, not from one frame to the next
                g=np.exp(-.5*(np.arange(-8,9)/sg)**2); g/=g.sum(); e=np.pad(d,((8,8),(0,0),(0,0)),'edge'); d=np.stack([np.tensordot(g,e[f:f+17],1) for f in range(N+1)]); d=np.stack([relax(x+y,L,r,n) for x,y in zip(q,d)])-q
            o=q+d; store[k]=back(o)-back(q)
    def fixed(f,N_=N):
        if not store: work()
        M=fn(f); i=min(max(f,0),N); a=int(i); b=min(a+1,N); u=i-a
        for k,bs in CHAINS.items():
            off=store[k][a]*(1-u)+store[k][b]*u; J=joints(M,bs); T=J+off; p=J[0]
            for j,bn in enumerate(bs):
                l=np.linalg.norm(J[j+1]-J[j]); n=un(T[j+1]-p); R_=minrot(un(J[j+1]-J[j]),n)@M[IX[bn],:3,:3]; M[IX[bn],:3,:3]=R_; M[IX[bn],:3,3]=p-R_@P0[bn]; p=p+n*l
        return M
    fixed.store=store; return fixed
