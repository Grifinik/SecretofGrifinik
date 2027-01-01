# mk.py h out.npz : voxel body -> mesh
import sys,time; t0=time.time()
from body import *
from skimage.measure import marching_cubes
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
h=float(sys.argv[1]); m=build(); n=tuple(int(v) for v in np.ceil((HI-LO)/h)+1); V=grid(*m.pack(),LO,h,n,12); print(f'[{time.time()-t0:.1f}] grid {n} prims {len(m.T)}',flush=True)
v,f,_,_=marching_cubes(V,0.0,spacing=(h,h,h)); v=v+LO; g=coo_matrix((np.ones(len(f)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),shape=(len(v),)*2); k,l=connected_components(g,directed=False); cnt=np.bincount(l); print('pieces',k,cnt[np.argsort(-cnt)[:8]]); keep=l==cnt.argmax(); ix=np.cumsum(keep)-1; f=ix[f[keep[f[:,0]]]]; v=v[keep]
np.savez(sys.argv[2],v=v.astype(np.float32),f=f.astype(np.int32)); print(f'[{time.time()-t0:.1f}] {len(v)} verts {len(f)} tris box {v.min(0).round()} {v.max(0).round()}')
