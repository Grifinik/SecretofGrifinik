# numpy helpers: noise, strokes on surfaces, mesh smoothing
import numpy as np
from scipy.spatial import cKDTree
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def lerp(a,b,t): return a+(b-a)*t
_rng=np.random.default_rng(7); _perm=_rng.permutation(4096).astype(np.int32); _grad=_rng.normal(size=(4096,3)); _grad/=np.linalg.norm(_grad,axis=1,keepdims=True); _grad=_grad.astype(np.float32); _val=_rng.random(4096).astype(np.float32); _off=_rng.random((4096,3)).astype(np.float32)
def _h(i,j,k): return _perm[(_perm[(_perm[i&4095]+j)&4095]+k)&4095]
def noise(p,f=1.0,oct=1,gain=.5,seed=0):
    """gradient noise, about -0.7..0.7"""
    p=np.asarray(p,np.float32)*f+seed*17.31; r=np.zeros(len(p),np.float32); a=1.0
    for o in range(oct):
        i=np.floor(p).astype(np.int32); d=p-i; u=d*d*d*(d*(d*6-15)+10); s=0
        for c in range(8):
            q=((c>>0)&1,(c>>1)&1,(c>>2)&1); g=_grad[_h(i[:,0]+q[0],i[:,1]+q[1],i[:,2]+q[2])]; w=np.ones(len(p),np.float32); dt=np.zeros(len(p),np.float32)
            for k in range(3): w*=u[:,k] if q[k] else 1-u[:,k]; dt+=g[:,k]*(d[:,k]-q[k])
            s=s+w*dt
        r+=a*s; a*=gain; p=p*2.03+11.7
    return r*1.6
def worley(p,f=1.0,seed=0,two=False):
    """distance to the nearest (and second) jittered cell point, in cell units"""
    p=np.asarray(p,np.float32)*f+seed*9.7; i=np.floor(p).astype(np.int32); d1=np.full(len(p),9.,np.float32); d2=d1.copy()
    for a in(-1,0,1):
        for b in(-1,0,1):
            for c in(-1,0,1):
                q=i+np.array([a,b,c],np.int32); o=_off[_h(q[:,0],q[:,1],q[:,2])]; d=((q+o-p)**2).sum(1); m=d<d1; d2=np.where(m,d1,np.minimum(d2,d)); d1=np.where(m,d,d1)
    return (np.sqrt(d1),np.sqrt(d2)) if two else np.sqrt(d1)
def smooth_line(P,n=60,it=2):
    """Catmull-Rom through points -> n points"""
    P=np.asarray(P,float); k=len(P); t=np.linspace(0,k-1-1e-6,n); i=t.astype(int); f=(t-i)[:,None]; g=lambda j:P[np.clip(j,0,k-1)]; a,b,c,d=g(i-1),g(i),g(i+1),g(i+2)
    return .5*((2*b)+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3)
class Strokes:
    """grooves and ridges along lines on a surface; add() many, then apply()"""
    def __init__(s,co): s.co=co; s.h=np.zeros(len(co)); s.dark=np.zeros(len(co)); s.t=cKDTree(co)
    def add(s,line,w,d,ridge=.35,taper=(.25,.25),side=None,wob=0,dark=1.0,seed=0,fall=2.2,flat=0):
        """line: (n,3) on the surface; w: half width cm; d: depth (negative = ridge); side: vector, the side which bulges"""
        L=np.asarray(line,float); seg=np.linalg.norm(np.diff(L,axis=0),axis=1); T=np.r_[0,np.cumsum(seg)]; tot=T[-1]; n=max(8,int(tot/max(w*.4,.012))); t=np.linspace(0,tot,n); Q=np.stack([np.interp(t,T,L[:,k]) for k in range(3)],1)
        if wob: Q+=np.stack([noise(np.stack([t*1.3,t*0+k*5.1+seed,t*0],1),1.0,2) for k in range(3)],1)*wob
        u=t/tot; k=ss(0,taper[0],u) if taper[0] else np.ones(n); k=k*(ss(0,taper[1],1-u) if taper[1] else 1); R=w*5
        r=cKDTree(Q); c=Q.mean(0); rad=np.linalg.norm(Q-c,axis=1).max()+R; I=np.array(s.t.query_ball_point(c,rad)); 
        if len(I)==0: return
        dd,j=r.query(s.co[I],distance_upper_bound=R); m=np.isfinite(dd); I=I[m]; dd=dd[m]; j=j[m]; kk=k[j]; x=dd/w
        g=-d*np.exp(-x**2) if not flat else -d*(1-ss(.7,1.3,x)); b=ridge*d*np.exp(-((x-fall)/(.62*fall))**2)
        if side is not None: sg=((s.co[I]-Q[j])@np.asarray(side,float)); sg=ss(-.5*w,.5*w,sg); b=b*(sg*1.7+.1)
        s.h[I]+=(g+b)*kk; s.dark[I]=np.maximum(s.dark[I],dark*np.exp(-(x*1.1)**2)*kk*min(1,abs(d)/.05)) if d>0 else s.dark[I]
def adj(e,n): return np.maximum(np.bincount(np.asarray(e).ravel(),minlength=n),1)
def blur(x,e,n,it=1,k=.6):
    dg=adj(e,n); dg=dg[:,None] if x.ndim>1 else dg
    for _ in range(it):
        if x.ndim>1: a=np.stack([np.bincount(e[:,0],x[e[:,1],c],n)+np.bincount(e[:,1],x[e[:,0],c],n) for c in range(x.shape[1])],1)
        else: a=np.bincount(e[:,0],x[e[:,1]],n)+np.bincount(e[:,1],x[e[:,0]],n)
        x=(1-k)*x+k*a/dg
    return x
def srgb2lin(c): return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def lin2srgb(c): return np.where(c<.0031308,c*12.92,1.055*np.clip(c,1e-9,None)**(1/2.4)-.055)
