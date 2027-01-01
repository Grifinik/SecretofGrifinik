# clow.py : the light pieces + the gloves -> bone weights, UVs -> game/work/low.npz   (part numbers as in body2.py, 18 = gloves)
import time,pickle; t0=time.time(); import numpy as np,bpy,xatlas,os,sys; from scipy.spatial import cKDTree; from mathutils.bvhtree import BVHTree; from mathutils import Vector; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE]; import skinw; from npx import *
tick=lambda s:print(f'[{time.time()-t0:5.1f}] {s}',flush=True); NB=skinw.NB; GI=skinw.GI; bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data
P={}
for k in 'abcd':
    z=np.load(f'game/work/dec_{k}.npz')
    for n in z.files:
        if n[0]=='v': P[int(n[1:])]=[z[n].astype(float),z['f'+n[1:]]]
ORD=sorted(P); V=np.concatenate([P[q][0] for q in ORD]); p=np.concatenate([np.full(len(P[q][0]),q) for q in ORD]); off=np.cumsum([0]+[len(P[q][0]) for q in ORD]); F=np.concatenate([P[q][1]+off[i] for i,q in enumerate(ORD)]); n=len(V); x,y,zz=V.T
s=open('look2.py').read(); i0=s.index('def weights():'); exec(s[i0:s.index("sys.path.insert(0,HERE)",i0)]); W=weights()
# the coat follows the legs a little below the hips, so that they stay inside when she walks
m=np.isin(p,(0,1,13,14,17)); t=.42*ss(92,58,zz)*m; sd=ss(-9,9,x); W*=(1-t)[:,None]; W[:,GI['thigh_twist_02_l']]+=t*sd; W[:,GI['thigh_twist_02_r']]+=t*(1-sd); tick('weights')
R=pickle.load(open('w/human.pkl','rb')); LAB=np.asarray(R['lab']); gl=[]
for k in(2,3):
    ii=np.where(LAB==k)[0]; Q=[R['f'][i] for i in ii]; us=sorted({i for q in Q for i in q}); ix={i:a for a,i in enumerate(us)}; v=np.array([R['v'][i] for i in us],float); w=np.zeros((len(us),len(NB)))
    for nme,a in R['hw'].items():
        if nme in GI: w[:,GI[nme]]+=np.asarray(a)[us]
    w/=np.maximum(w.sum(1,keepdims=True),1e-9); me=D.meshes.new('g'); me.from_pydata(v.tolist(),[],[[ix[i] for i in q] for q in Q]); o=D.objects.new('g',me); bpy.context.scene.collection.objects.link(o); q=o.modifiers.new('d','DISPLACE'); q.strength=.16; q.mid_level=0; pass
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); ev.calc_loop_triangles(); a=np.empty(len(ev.vertices)*3,np.float32); ev.vertices.foreach_get('co',a); b=np.empty(len(ev.loop_triangles)*3,np.int32); ev.loop_triangles.foreach_get('vertices',b); a=a.reshape(-1,3).astype(float); b=b.reshape(-1,3); d,j=cKDTree(v).query(a,k=4); g=1/(d+1e-3)**2; g/=g.sum(1,keepdims=True); gl.append((a,b,(w[j]*g[...,None]).sum(1)))
for a,b,w in gl: F=np.concatenate([F,b+len(V)]); V=np.concatenate([V,a]); W=np.concatenate([W,w]); p=np.concatenate([p,np.full(len(a),18)])
tick(f'gloves {[len(g[1]) for g in gl]} triangles')
# leave out what sits under something else and never shows: the shirt under the waistcoat and straps, the trousers in the boots
q=p[F[:,0]]; coat=np.isin(q,(0,1,2,13,14,17)); a=V[F]; C=a.mean(1); N=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]); ar=np.linalg.norm(N,axis=1); N/=np.maximum(ar,1e-12)[:,None]; T=BVHTree.FromPolygons(V.tolist(),F[~coat].tolist()); rng=np.random.default_rng(1); dr=rng.normal(size=(26,3)); dr/=np.linalg.norm(dr,axis=1,keepdims=True); hid=np.zeros(len(F),bool); dom=np.array(NB)[W[F[:,0]].argmax(1)]; body=np.array([b.startswith(('spine','pelvis','neck')) for b in dom]); test=(np.isin(q,(3,5,6,7,10,11,16))&body)|((q==7)&(C[:,2]<44))|((q==8)|(q==9))|((q==5)&(np.abs(C[:,0])>30))|((q==15))
def covered(o,n_):
    for d in dr:
        d=d if d@n_>0 else -d
        if d@n_<.12: d=d+n_*.3; d/=np.linalg.norm(d)
        if T.ray_cast(Vector(o),Vector(d),7.)[0] is None: return False
    return True
SM=np.array([[1,1,1],[4,.1,.1],[.1,4,.1],[.1,.1,4],[1,1,.05],[1,.05,1],[.05,1,1]],float); SM/=SM.sum(1,keepdims=True)
for i in np.where(test&~coat)[0]: hid[i]=all(covered(SM[k]@a[i]+N[i]*.05,N[i]) for k in range(7))
print('hidden per part',np.bincount(q[hid],minlength=19).tolist()); hid|=ar<1e-7; _,one=np.unique(np.sort(F,1),axis=0,return_index=True); dbl=np.ones(len(F),bool); dbl[one]=False; dbl|=(F[:,0]==F[:,1])|(F[:,1]==F[:,2])|(F[:,0]==F[:,2]); print('double triangles',dbl.sum()); hid|=dbl; F=F[~hid]; u,i=np.unique(F,return_inverse=True); F=i.reshape(-1,3); V,W,p=V[u],W[u],p[u]; W=np.asarray(W,float); W[W<.02]=0; k=np.argsort(-W,1)[:,4:]; np.put_along_axis(W,k,0,1); W/=W.sum(1,keepdims=True)
SCL={0:.86,1:1.0,2:1.05,3:1.15,5:1.1,6:1.5,7:.75,8:.95,9:.7,10:1.1,11:1.35,12:1.0,13:.85,14:1.1,15:1.05,16:1.1,17:1.0,18:1.0}; at=xatlas.Atlas(); info=[]; q=p[F[:,0]]
for r in sorted(set(q)): fi=np.where(q==r)[0]; u,i=np.unique(F[fi],return_inverse=True); at.add_mesh((V[u]*SCL[r]).astype(np.float32),i.reshape(-1,3).astype(np.uint32)); info.append(fi)
co=xatlas.ChartOptions(); co.max_cost=5.0; co.normal_deviation_weight=1.4; co.max_iterations=2; po=xatlas.PackOptions(); po.resolution=4096; po.padding=6; po.bilinear=True; po.create_image=False; at.generate(co,po); tick(f'atlas {at.width}x{at.height} charts {at.chart_count} use {at.utilization} pages {at.atlas_count}')
UV=np.zeros((len(F),3,2),np.float32)
for r,fi in enumerate(info): _,i,uv=at[r]; UV[fi]=uv[i]
np.savez('game/work/low.npz',v=V,f=F,p=p,r=q,uv=UV,w=W.astype(np.float32),bones=np.array(NB)); print(len(F),'triangles',len(V),'corners; per part',np.bincount(q).tolist(),'no weight',int((W.sum(1)<.99).sum()),'box',V.min(0).round(1),V.max(0).round(1))
