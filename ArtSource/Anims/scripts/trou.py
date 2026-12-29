# trousers under the coat: pushed in where they come through it when he sits, kneels or bends (only the first-person body)
import sys,bpy,pickle,numpy as np; S='/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad'; sys.path.insert(0,S+'/an'); from rig import *
from scipy.spatial import cKDTree
src=sys.argv[1]; dst=sys.argv[2]; bpy.ops.wm.open_mainfile(filepath=src); G=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('SKM_Scientist_v2')][0]; me=G.data; n=len(me.vertices)
V=np.empty(n*3); me.vertices.foreach_get('co',V); V=V.reshape(-1,3); V0=V.copy(); Q=V*[1,-1,1]   # to Unreal's space
par=np.arange(n); E=np.empty(len(me.edges)*2,int); me.edges.foreach_get('vertices',E); E=E.reshape(-1,2)
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
_,lab=connected_components(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),(n,n)))
sz=np.bincount(lab); big=np.argsort(-sz); coat=lab==big[0]; trou=lab==big[1]; front=np.isin(lab,big[5:7]); print('coat',coat.sum(),'trousers',trou.sum(),V[trou].min(0),V[trou].max(0))
names=[g.name for g in G.vertex_groups]; Wt=np.zeros((n,len(names)))
for v in me.vertices:
    for g in v.groups: Wt[v.index,g.group]=g.weight
R=pickle.load(open(S+'/an/fall.pkl','rb')); poses=[]
for a,ts in (('A_FP_Fall',(.27,.4,.56,.74,1.05,1.6)),('A_FP_GetUp',(.4,.7,1.0,1.35,1.7,2.0,2.8,3.45,4.0,4.6,5.2))):
    for t in ts: poses.append(min(R[a],key=lambda r:abs(r['t']-t)))
def skin(P,r):
    out=np.zeros_like(P)
    for j,b in enumerate(names):
        w=Wt[:,j]; ix=w>0
        if not ix.any() or b not in SK.W: continue
        q=qn(qm(r['rot'][b],qi(SK.W[b][0]))); x,y,z,s=q; M=A([[1-2*(y*y+z*z),2*(x*y-z*s),2*(x*z+y*s)],[2*(x*y+z*s),1-2*(x*x+z*z),2*(y*z-x*s)],[2*(x*z-y*s),2*(y*z+x*s),1-2*(x*x+y*y)]])
        out[ix]+=w[ix,None]*((P[ix]-SK.W[b][1])@M.T+r['pos'][b])
    return out
F=np.array([p.vertices[:] if len(p.vertices)==3 else (0,0,0) for p in me.polygons]); cf=F[(coat|front)[F[:,0]]&(F[:,0]!=F[:,1])]; tf=F[trou[F[:,0]]]
bar=np.array([(1/3,1/3,1/3),(.6,.2,.2),(.2,.6,.2),(.2,.2,.6),(1,0,0),(0,1,0),(0,0,1)])
def nrm(P,f): a=np.cross(P[f[:,1]]-P[f[:,0]],P[f[:,2]]-P[f[:,0]]); return a/np.maximum(1e-9,np.linalg.norm(a,axis=1))[:,None]
ti=np.nonzero(trou)[0]; ti=ti[(V[ti,2]>48)&(V[ti,2]<99)]
vn=np.zeros((n,3)); fnn=nrm(Q,tf); 
for c in range(3): np.add.at(vn,tf[:,c],fnn)
vn/=np.maximum(1e-9,np.linalg.norm(vn,axis=1))[:,None]
from mathutils.bvhtree import BVHTree
cfl=[tuple(int(x) for x in f) for f in cf]
def posed_n(p):
    v=np.zeros((n,3)); q=nrm(p,tf)
    for c in range(3): np.add.at(v,tf[:,c],q)
    return v/np.maximum(1e-9,np.linalg.norm(v,axis=1))[:,None]
def rays(p,ix,sg,far):
    T=BVHTree.FromPolygons(p.tolist(),cfl); N=posed_n(p); out=np.full(n,np.inf)
    for i in ix:
        h=T.ray_cast(p[i],N[i]*sg,far)
        if h[0] is not None: out[i]=h[3]
    return out
sg0=1 if (posed_n(Q)[ti]*np.c_[Q[ti][:,0]-np.sign(Q[ti][:,0])*11,Q[ti][:,1]-2.5,0*ti]).sum(1).mean()>0 else -1; print('outside sign',sg0)
rest=rays(Q,ti,sg0,9); cov=ti[np.isfinite(rest[ti])]; print('covered by the coat when standing',len(cov))
def inside_need(P):
    need=np.zeros(n)
    for r in poses:
        p=skin(P,r); o=rays(p,cov,sg0,9); bad=cov[~np.isfinite(o[cov])]; i=rays(p,bad,-sg0,6.5); g=bad[np.isfinite(i[bad])]; need[g]=np.maximum(need[g],i[g]+.6)
    return need
vn*=sg0
push=np.zeros(n); adj=coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(n,n)).tocsr(); deg=np.maximum(1,np.asarray(adj.sum(1)).ravel())
for it in range(4):
    P=Q-vn*push[:,None]; nd=inside_need(P); print(it,'verts through the coat',int((nd>0).sum()),'worst %.1f cm'%nd.max()); push=np.where(trou,np.minimum(5,push+nd),0)
    if it<3: 
        for _ in range(2): push=np.where(trou,np.maximum(push,np.asarray(adj@push).ravel()/deg*.97),0)
fade=np.clip((V[:,2]-50)/7,0,1)*np.clip((101-V[:,2])/4,0,1); push*=fade; Q2=Q-vn*push[:,None]; print('left',int((inside_need(Q2)>0).sum()),'pushed',int((push>.1).sum()),'mean %.1f max %.1f'%(push[push>.1].mean(),push.max()))
V=Q2*[1,-1,1]; me.vertices.foreach_set('co',V.ravel()); me.update(); bpy.ops.wm.save_as_mainfile(filepath=dst,copy=True)
