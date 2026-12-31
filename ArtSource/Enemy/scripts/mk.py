# mk.py out.npz : the pieces as meshes. p: 0 mask 1 filters+hose 2 hood 3 plates 4 coat
import sys,time,os; t0=time.time(); SC=float(os.environ.get('SC',1)); from design import *; from skimage.measure import marching_cubes; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; import numba as nb
from sdf import prim
@nb.njit(parallel=True,fastmath=True)
def dist(T,M,P,L,pts,ids):
    out=np.full(len(pts),1e2)
    for i in nb.prange(len(pts)):
        for q in range(len(ids)):
            p=ids[q]; d=prim(T[p],M[p],P[p],L,pts[i,0],pts[i,1],pts[i,2])
            if d<out[i]: out[i]=d
    return out
TG=('line','seam','vent','lens','in','hose','trim'); CUR=('chest','collar','arm','leg','tank','belt','guard','thigh'); AT={t:[] for t in TG+('aux',)}; NR=[]; VV,FF,PP=[],[],[]; k0=0
def slab(fn,lo,h,n):
    G=np.empty(n,np.float32); X,Y=np.meshgrid(lo[0]+h*np.arange(n[0]),lo[1]+h*np.arange(n[1]),indexing='ij')
    for c in range(n[2]): G[:,:,c]=fn(np.stack([X.ravel(),Y.ravel(),np.full(X.size,lo[2]+h*c)],1).astype(np.float32)).reshape(X.shape)
    return G
def maskf(m):
    K=m.pack(); ids=np.arange(len(m.tag))
    def f(P):
        d=np.maximum(sdh(MASK,P),-(sdh(MASK,P)+1.6)*0-99); q=np.where(np.abs(d)<1.6)[0]
        if len(q): d[q]=np.maximum(d[q],-dist(K[0],K[3],K[4],K[5],P[q].astype(float),ids))
        return d
    return f
JOB=[(mask_cuts,(-10,-16,157),(10,3,184),.16),(filters,(-17,-19,138),(17,21,170),.17),(hood,(-22,-17,146),(22,17,192),.30),(plates,(-68,-26,16),(68,30,164),.36),(None,(-34,-32,30 if EL else 46),(34,33,101),.32)]
for i,(b,lo,hi,h) in enumerate(JOB):
    lo,hi=vec(*lo),vec(*hi); h*=SC; m=b() if b else None; n=tuple(int(v) for v in np.ceil((hi-lo)/h)+1)
    if i==0: G=slab(maskf(m),lo,h,n)
    elif i==4: G=slab(lambda P:coat_sd(P.astype(float))[0],lo,h,n)
    else:
        G=grid(*m.pack(),lo,h,n,12)
        if i==2: G=np.maximum(G,slab(lambda P:-opening(P.astype(float)),lo,h,n))
    G[[0,-1]]=5; G[:,[0,-1]]=5; G[:,:,[0,-1]]=5
    v,f,_,_=marching_cubes(G,0.0,spacing=(h,h,h)); v=v+lo; g=coo_matrix((np.ones(len(f)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),shape=(len(v),)*2); k,l=connected_components(g,directed=False); cnt=np.bincount(l); keep=(cnt>120/SC**2)[l]; ix=np.cumsum(keep)-1; f=ix[f[keep[f[:,0]]]]; v=v[keep]
    K=m.pack() if m else None; ids=lambda q: np.array([a for a,t in enumerate(m.tag) if q(t)],np.int64) if m else []
    for t in TG: j_=ids(lambda u:u==t); AT[t].append((dist(K[0],K[3],K[4],K[5],v,j_) if len(j_) else np.full(len(v),1e2)).astype(np.float32))
    AT['aux'].append((opening(v) if i==2 else np.minimum(np.minimum(np.abs(coat_sd(v)[1]),np.abs(coat_sd(v)[2])),coat_sd(v)[3]) if i==4 else np.full(len(v),1e2)).astype(np.float32))
    NR.append(np.stack([dist(K[0],K[3],K[4],K[5],v,ids(lambda u:u==c_)) for c_ in CUR],1).astype(np.float32) if i==3 else np.full((len(v),len(CUR)),1e2,np.float32))
    if i in(2,4):       # soft cloth edges: smooth the little steps of the grid
        g=coo_matrix((np.ones(len(f)*6),(np.r_[f[:,0],f[:,1],f[:,2],f[:,1],f[:,2],f[:,0]],np.r_[f[:,1],f[:,2],f[:,0],f[:,0],f[:,1],f[:,2]])),shape=(len(v),)*2).tocsr(); dg=np.asarray(g.sum(1)).ravel()[:,None]
        for it in range(12): v=v+(.5 if it%2==0 else -.52)*(g@v/dg-v)
        if i==2:
            for it in range(160): v=v+.6*ss(180,184.5,v[:,2])[:,None]*(g@v/dg-v)        # round top
    if i==2: c_=np.stack([np.zeros(len(v)),np.full(len(v),1.),v[:,2]],1); r_=v-c_; r_/=np.maximum(np.linalg.norm(r_,axis=1,keepdims=True),1e-6); v=v+r_*(hood_folds(v)*1.25*(1-ss(177,184,v[:,2]))+.25*ss(165,150,v[:,2]))[:,None]
    print(f'[{time.time()-t0:.1f}] part {i} {n} pieces {sorted(cnt)[::-1][:6]} verts {len(v)} box {v.min(0).round()} {v.max(0).round()}',flush=True); VV.append(v); FF.append(f+k0); PP.append(np.full(len(v),i)); k0+=len(v)
np.savez(sys.argv[1],near=np.concatenate(NR),cur=np.array(CUR),v=np.concatenate(VV).astype(np.float32),f=np.concatenate(FF).astype(np.int32),p=np.concatenate(PP).astype(np.int8),sc=np.array(SC),**{t:np.concatenate(q) for t,q in AT.items()})
