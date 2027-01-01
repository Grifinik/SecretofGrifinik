# mk4.py out.npz : body, helmet, crest and sword as four meshes in one file (p = 0 body, 1 helmet, 2 crest, 3 sword)
import sys,time,os; t0=time.time(); SC=float(os.environ.get('SC',1))
from body5 import *
import helm4
from skimage.measure import marching_cubes
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
from rast import vnormals
import numba as nb
from sdf import prim
@nb.njit(parallel=True,fastmath=True)
def dist(T,M,P,L,pts,ids):
    out=np.full(len(pts),1e2)
    for i in nb.prange(len(pts)):
        for q in range(len(ids)):
            p=ids[q]; d=prim(T[p],M[p],P[p],L,pts[i,0],pts[i,1],pts[i,2])
            if d<out[i]: out[i]=d
    return out
def plates(m,lo,h,n):
    K=m.pack(); G=np.empty(n,np.float32); X,Y=np.meshgrid(lo[0]+h*np.arange(n[0]),lo[1]+h*np.arange(n[1]),indexing='ij'); ids=np.array([a for a,t in enumerate(m.tag)],np.int64)
    for c in range(n[2]):
        P=np.stack([X.ravel(),Y.ravel(),np.full(X.size,lo[2]+h*c)],1).astype(np.float32); d=np.minimum(helm4.sd(helm4.SKULL,P),helm4.sd(helm4.FACE,P)); q=np.where(np.abs(d)<1.6)[0]
        if len(q): d[q]=np.maximum(d[q],-dist(K[0],K[3],K[4],K[5],P[q].astype(float),ids))
        G[:,:,c]=d.reshape(X.shape)
    return G
CUR=('under','chest','hip','tasset','collar','arm','hand','leg','foot'); NEAR=None
TG=('open','line','hole','rim','seam'); AT={t:[] for t in TG+('ring','mail')}; HS=vec(0,0,162); VV,FF,PP=[],[],[]; k0=0
for i,(b,lo,hi,h) in enumerate(((build_body,B_LO,B_HI,.36),(helm4.lines,np.array([-12,-16,155.]),np.array([12,15,195.]),.17),(helm4.crest,helm4.C_LO,helm4.C_HI,.18),(build_sword,S_LO,S_HI,.13))):
    h*=SC; m=b(); n=tuple(int(v) for v in np.ceil((hi-lo)/h)+1); G=plates(m,lo,h,n) if i==1 else grid(*m.pack(),lo,h,n,12); v,f,_,_=marching_cubes(G,0.0,spacing=(h,h,h)); v=v+lo; g=coo_matrix((np.ones(len(f)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),shape=(len(v),)*2); k,l=connected_components(g,directed=False); cnt=np.bincount(l); keep=(cnt>200/SC**2)[l]; ix=np.cumsum(keep)-1; f=ix[f[keep[f[:,0]]]]; v=v[keep]
    K=m.pack(); ids=lambda q: np.array([a for a,t in enumerate(m.tag) if q(t)],np.int64)
    for t in TG: j_=ids(lambda u:u==t); AT[t].append((dist(K[0],K[3],K[4],K[5],v,j_) if len(j_) else np.full(len(v),1e2)).astype(np.float32))
    ma=rg=np.zeros(len(v))
    AT['ring'].append(rg.astype(np.float32)); AT['mail'].append(ma.astype(np.float32))
    if i==0: NEAR=np.stack([dist(K[0],K[3],K[4],K[5],v,ids(lambda u:u==c_)) for c_ in CUR],1).astype(np.float32)
    print(f'[{time.time()-t0:.1f}] part {i} {n} pieces {sorted(cnt)[::-1][:5]} verts {len(v)} box {v.min(0).round()} {v.max(0).round()}',flush=True); VV.append(v); FF.append(f+k0); PP.append(np.full(len(v),i)); k0+=len(v)
np.savez(sys.argv[1],near=NEAR,cur=np.array(CUR),v=np.concatenate(VV).astype(np.float32),f=np.concatenate(FF).astype(np.int32),p=np.concatenate(PP).astype(np.int8),sc=np.array(SC),**{t:np.concatenate(q) for t,q in AT.items()})
