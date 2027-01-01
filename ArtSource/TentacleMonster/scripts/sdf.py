# sdf.py : small signed-distance-field modeller (numba). Primitives in a list, evaluated block-wise on a voxel grid.
import os,sys,math; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE+'/pylib'); os.environ.setdefault('NUMBA_CACHE_DIR',HERE+'/work/nbc')
import numpy as np, numba as nb
nb.set_num_threads(int(os.environ.get('NT',3)))
CONE,ELL,LOFT,SPIKE=0,1,2,3; ADD,SUB=0,1
def frame(yaxis,up=(0,0,1)):
    y=np.asarray(yaxis,float); y=y/np.linalg.norm(y); u=np.asarray(up,float); x=np.cross(y,u)
    if np.linalg.norm(x)<1e-4: x=np.cross(y,(1,0,0))
    x/=np.linalg.norm(x); z=np.cross(x,y); return np.stack([x,y,z])     # rows: world->local
def rotm(rx=0,ry=0,rz=0):
    a,b,c=[math.radians(v) for v in(rx,ry,rz)]
    X=np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]]); Y=np.array([[math.cos(b),0,math.sin(b)],[0,1,0],[-math.sin(b),0,math.cos(b)]]); Z=np.array([[math.cos(c),-math.sin(c),0],[math.sin(c),math.cos(c),0],[0,0,1]]); return Z@Y@X
class Model:
    def __init__(s): s.T=[];s.O=[];s.K=[];s.M=[];s.P=[];s.tag=[];s.lofts=[];s.X=None;s.cur=''
    def _add(s,t,op,k,R,o,P,tag=None):
        o=np.asarray(o,float); A=np.zeros((3,4)); A[:,:3]=R; A[:,3]=-R@o
        if s.X is not None:   # extra rigid transform (4x4, local->world) e.g. the opened jaw
            I=np.linalg.inv(s.X); B=np.eye(4); B[:3]=A; A=(B@I)[:3]
        s.T.append(t);s.O.append(op);s.K.append(float(k));s.M.append(A);s.P.append(list(P)+[0]*(8-len(P)));s.tag.append(tag or s.cur)
    def cone(s,a,b,ra,rb,k=6,op=ADD,flat=1.0,up=(0,0,1),tag=None):
        a=np.asarray(a,float);b=np.asarray(b,float); s._add(CONE,op,k,frame(b-a,up),a,[np.linalg.norm(b-a),ra,rb,flat],tag)   # flat: scale of the local z half axis
    def ell(s,c,r,rot=(0,0,0),k=6,op=ADD,tag=None): s._add(ELL,op,k,rotm(*rot).T,c,list(r),tag)
    def ellax(s,c,r,yaxis,up=(0,0,1),k=6,op=ADD,tag=None): s._add(ELL,op,k,frame(yaxis,up),c,list(r),tag)
    def spike(s,c,yaxis,L,w,t,up=(0,0,1),k=2,op=ADD,tag=None,bend=0.):   # flat pointed blade along yaxis: half width w (local x), half thickness t (local z)
        s._add(SPIKE,op,k,frame(yaxis,up),c,[L,w,t,bend],tag)
    def loft(s,rows,k=6,op=ADD,tag=None,n=2.2):    # rows: y,top,bot,hw,zc,(nTop),(nBot),(cx)
        from scipy.interpolate import PchipInterpolator
        R=np.array([[r[0],r[1],r[2],r[3],r[4],r[5] if len(r)>5 else n,r[6] if len(r)>6 else n,r[7] if len(r)>7 else 0.] for r in rows],float); R=R[np.argsort(R[:,0])]
        y0,y1=R[0,0],R[-1,0]; ys=np.linspace(y0,y1,257); tb=PchipInterpolator(R[:,0],R[:,1:],axis=0)(ys); s.lofts.append(tb); s._add(LOFT,op,k,np.eye(3),(0,0,0),[y0,y1,len(s.lofts)-1],tag); return ys,tb
    def sub(s,skip):   # packed copy without some tags
        k=[i for i,t in enumerate(s.tag) if t not in skip]; P=s.pack(); return (P[0][k],P[1][k],P[2][k],P[3][k],P[4][k],P[5])
    def pack(s): return (np.array(s.T,np.int32),np.array(s.O,np.int32),np.array(s.K),np.array(s.M),np.array(s.P,float),np.array(s.lofts) if s.lofts else np.zeros((1,257,7)))
@nb.njit(cache=True,fastmath=True)
def prim(t,M,P,L,x,y,z):
    a=M[0,0]*x+M[0,1]*y+M[0,2]*z+M[0,3]; b=M[1,0]*x+M[1,1]*y+M[1,2]*z+M[1,3]; c=M[2,0]*x+M[2,1]*y+M[2,2]*z+M[2,3]
    if t==0:
        h=P[0];r1=P[1];r2=P[2];f=P[3]; c=c/f; q=math.sqrt(a*a+c*c); bb=(r1-r2)/h if h>1e-6 else 0.
        if bb>.999: bb=.999
        if bb<-.999: bb=-.999
        aa=math.sqrt(1-bb*bb); k=-bb*q+aa*b
        if k<0: d=math.sqrt(q*q+b*b)-r1
        elif k>aa*h: d=math.sqrt(q*q+(b-h)**2)-r2
        else: d=q*aa+b*bb-r1
        return d*min(f,1.)
    if t==1:
        k0=math.sqrt((a/P[0])**2+(b/P[1])**2+(c/P[2])**2); k1=math.sqrt((a/P[0]**2)**2+(b/P[1]**2)**2+(c/P[2]**2)**2)
        if k1<1e-9: return -min(P[0],min(P[1],P[2]))
        return k0*(k0-1)/k1
    if t==3:
        h=P[0]; u=b/h; uc=min(max(u,-.35),1.); c=c-P[3]*uc*uc*h; w=1-uc if uc>0 else 1.
        ww=P[1]*w**.75; tt=P[2]*w**.7; e=abs(a)/max(P[1],1e-6); 
        # diamond section
        g=math.sqrt(1/(P[1]*P[1])+1/(P[2]*P[2])); d=(abs(a)/P[1]+abs(c)/P[2]-w**.85)/g
        dy=max(b-h,-.35*h-b); return max(d,dy)
    if t==2:
        y0=P[0];y1=P[1];l=int(P[2]); u=(b-y0)/(y1-y0); dy=0.
        if u<0: dy=y0-b; u=0.
        if u>1: dy=b-y1; u=1.
        f=u*256; i=min(int(f),255); f-=i; T=L[l]
        top=T[i,0]*(1-f)+T[i+1,0]*f; bot=T[i,1]*(1-f)+T[i+1,1]*f; hw=T[i,2]*(1-f)+T[i+1,2]*f; zc=T[i,3]*(1-f)+T[i+1,3]*f; nt=T[i,4]*(1-f)+T[i+1,4]*f; nbt=T[i,5]*(1-f)+T[i+1,5]*f; cx=T[i,6]*(1-f)+T[i+1,6]*f
        X=abs(a-cx); dz=c-zc
        if dz>0: hh=max(top-zc,.05); n=nt
        else: hh=max(zc-bot,.05); n=nbt; dz=-dz
        hw=max(hw,.05); px=X/hw; pz=dz/hh; s=px**n+pz**n
        if s<1e-9: return -min(hw,hh)
        rho=s**(1/n); gx=(px/rho)**(n-1)/hw; gz=(pz/rho)**(n-1)/hh; g=math.sqrt(gx*gx+gz*gz); d=(rho-1)/max(g,1e-6)
        m=min(hw,hh)
        if d<-m: d=-m
        if dy>0: d=math.sqrt(max(d,0.)**2+dy*dy) if d>0 else max(d,dy) if False else math.sqrt(dy*dy+max(d+0.,0.)**2)
        return d*.92
    return 1e3
@nb.njit(cache=True,fastmath=True)
def fold(d,e,op,k):
    if op==0:
        h=max(k-abs(d-e),0.)/k if k>0 else 0.; return min(d,e)-h*h*k*.25
    e=-e; h=max(k-abs(d-e),0.)/k if k>0 else 0.; return max(d,e)+h*h*k*.25
@nb.njit(parallel=True,cache=True,fastmath=True)
def grid(T,O,K,M,P,L,o,h,n,B):
    nx,ny,nz=n; V=np.full((nx,ny,nz),50.,np.float32); bx,by,bz=(nx+B-1)//B,(ny+B-1)//B,(nz+B-1)//B; R=h*B*.5*1.7320508; N=len(T)
    for q in nb.prange(bx*by*bz):
        i0=(q//(by*bz))*B; j0=((q//bz)%by)*B; k0=(q%bz)*B
        cx=o[0]+(i0+B*.5-.5)*h; cy=o[1]+(j0+B*.5-.5)*h; cz=o[2]+(k0+B*.5-.5)*h
        idx=np.empty(N,np.int32); m=0; anyadd=False
        for p in range(N):
            dd=prim(T[p],M[p],P[p],L,cx,cy,cz)
            if dd<R*1.35+K[p]+2*h: idx[m]=p; m+=1; anyadd|=(O[p]==0)
        if not anyadd: continue
        for i in range(i0,min(i0+B,nx)):
            x=o[0]+i*h
            for j in range(j0,min(j0+B,ny)):
                y=o[1]+j*h
                for k in range(k0,min(k0+B,nz)):
                    z=o[2]+k*h; d=50.
                    for q2 in range(m):
                        p=idx[q2]; d=fold(d,prim(T[p],M[p],P[p],L,x,y,z),O[p],K[p])
                    V[i,j,k]=d
    return V
@nb.njit(parallel=True,cache=True,fastmath=True)
def at(T,O,K,M,P,L,pts):
    out=np.empty(len(pts),np.float32)
    for i in nb.prange(len(pts)):
        d=50.
        for p in range(len(T)): d=fold(d,prim(T[p],M[p],P[p],L,pts[i,0],pts[i,1],pts[i,2]),O[p],K[p])
        out[i]=d
    return out
@nb.njit(parallel=True,cache=True,fastmath=True)
def nearest(T,O,K,M,P,L,pts,tag,ntag):   # per point: smallest distance to any ADD primitive of each tag
    out=np.full((len(pts),ntag),1e3,np.float32)
    for i in nb.prange(len(pts)):
        for p in range(len(T)):
            if O[p]==0 and tag[p]>=0:
                d=prim(T[p],M[p],P[p],L,pts[i,0],pts[i,1],pts[i,2])
                if d<out[i,tag[p]]: out[i,tag[p]]=d
    return out
# ---- noise
@nb.njit(cache=True)
def hsh(i,j,k,s):
    n=(i*374761393+j*668265263+k*2147483647+s*1274126177)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; n=((n^(n>>16))*2246822519)&0xffffffff; return ((n^(n>>13))&0xffffff)/16777215.
@nb.njit(cache=True)
def n3(x,y,z,s):
    i=math.floor(x);j=math.floor(y);k=math.floor(z); u=x-i;v=y-j;w=z-k; u=u*u*u*(u*(u*6-15)+10);v=v*v*v*(v*(v*6-15)+10);w=w*w*w*(w*(w*6-15)+10); i=int(i);j=int(j);k=int(k); r=0.
    for a in range(2):
        for b in range(2):
            for c in range(2): r+=(u if a else 1-u)*(v if b else 1-v)*(w if c else 1-w)*hsh(i+a,j+b,k+c,s)
    return r*2-1
@nb.njit(parallel=True,cache=True)
def fbm(p,f,oct,s,gain=.5,ridge=False):
    out=np.empty(len(p),np.float32)
    for i in nb.prange(len(p)):
        a=1.;g=f;r=0.;t=0.
        for o in range(oct):
            v=n3(p[i,0]*g+17.3*o,p[i,1]*g-9.1*o,p[i,2]*g+3.7*o,s+o); v=(1-2*abs(v)) if ridge else v; r+=a*v; t+=a; a*=gain; g*=2.03
        out[i]=r/t
    return out
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
