# elow.py : light game mesh of the enemy soldier: new pieces (0 mask, 1 filters+hose, 2 hood, 3 plates, 4 coat) and the uniform (5) -> game/work/low.npz
import os; EL_=bool(os.environ.get('ELITE')); GD='game_elite' if EL_ else 'game'; NM='EnemyElite' if EL_ else 'Enemy'; RD='rifle_big' if EL_ else 'rifle'
import time; t0=time.time(); from posing import *; import bpy,xatlas; from scipy.spatial import cKDTree; from mathutils.bvhtree import BVHTree; from mathutils import Vector
tick=lambda s:print(f'[{time.time()-t0:5.1f}] {s}',flush=True); bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data
def dec(v,f,n):
    me=D.meshes.new('m'); me.vertices.add(len(v)); me.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,len(f)*3,3,dtype=np.int32)); me.update(calc_edges=True); o=D.objects.new('m',me); bpy.context.scene.collection.objects.link(o)
    if n<len(f): md=o.modifiers.new('d','DECIMATE'); md.ratio=n/len(f); md.use_collapse_triangulate=True
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); ev.calc_loop_triangles(); a=np.empty(len(ev.vertices)*3,np.float32); ev.vertices.foreach_get('co',a); b=np.empty(len(ev.loop_triangles)*3,np.int32); ev.loop_triangles.foreach_get('vertices',b); D.objects.remove(o); return a.reshape(-1,3).astype(float),b.reshape(-1,3)
h=np.load('elite/f2.npz' if EL_ else 'work/hi.npz'); V,F,p=h['v'],h['f'],h['p']; cur=[str(c) for c in h['cur']]; g=np.array(cur)[h['near'].argmin(1)]; BUD=(3600,3300,4000,24000,5200) if EL_ else (2600,3300,4000,15000,4000); P=[]
for i in range(5): I=np.where(p==i)[0]; f=F[p[F[:,0]]==i]-I[0]; v,f=dec(V[I],f,BUD[i]); gl=g[I][cKDTree(V[I]).query(v,workers=4)[1]]; W,nm=weights_new(v,np.full(len(v),i),gl); P.append([v,f,W,np.full(len(v),i),gl])
tick('new pieces '+str([len(q[1]) for q in P]))
b=np.load('work/Guard.npz'); bn=[str(x) for x in b['bones']]; c=b['c']; bw=np.array([b['w'][c==i].sum(0).argmax() if (c==i).any() else 0 for i in range(c.max()+1)]); pre=('hand_','thumb','index','middle','ring','pinky','foot','ball','calf','thigh'); keep=np.array([i in(8,22) or bn[bw[i]].startswith(pre) for i in range(c.max()+1)]); W0=np.zeros((len(c),len(nm))); W0[:,[nm.index(x) for x in bn]]=b['w']; W0/=np.maximum(W0.sum(1,keepdims=True),1e-9)
R={8:.46,22:.42}; B=[]
grp=lambda i: i if i in(8,22) else 'hand' if bn[bw[i]].startswith(pre[:6]) else 'foot' if bn[bw[i]].startswith(('foot','ball')) else 'leg'
for k in(8,22,'hand','foot','leg'):
    ids=[i for i in np.where(keep)[0] if grp(i)==k]; f=b['f'][np.isin(c[b['f'][:,0]],ids)]; u,inv=np.unique(np.round(b['v'][f.ravel()],3),axis=0,return_inverse=True); f=inv.reshape(-1,3); f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]; r=R.get(k,{'hand':.62,'foot':.34,'leg':.62}[k] if k not in(8,22) else 1); v,f=dec(u,f,int(len(f)*r)); pv=np.isin(c,ids); d,j=cKDTree(b['v'][pv]).query(v,k=4,workers=4); w=1/(d+1e-3)**2; w/=w.sum(1,keepdims=True); W=(W0[pv][j]*w[...,None]).sum(1); B.append([v,f,W,np.full(len(v),5),np.full(len(v),str(k)+'_',dtype='<U8')])
tick('uniform '+str([len(q[1]) for q in B])); P+=B
v=[];f=[];W=[];lp=[];lg=[];lr=[];n0=0
for r,q in enumerate(P): v.append(q[0]); f.append(q[1]+n0); W.append(q[2]); lp.append(q[3]); lg.append(q[4].astype('<U8')); lr.append(np.full(len(q[1]),r)); n0+=len(q[0])
v,f,W,lp,lg,lr=[np.concatenate(q) for q in(v,f,W,lp,lg,lr)]
# leave out what sits tightly under something else and never shows (body and belt only; arms and legs move)
T=BVHTree.FromPolygons(v.tolist(),f.tolist()); a=v[f]; C=a.mean(1); n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]); ar=np.linalg.norm(n,axis=1); n/=np.maximum(ar,1e-12)[:,None]; dom=np.array(nm)[W[f[:,0]].argmax(1)]; body=np.array([x.startswith(('spine','pelvis','neck')) for x in dom]); rng=np.random.default_rng(1); dr=rng.normal(size=(26,3)); dr/=np.linalg.norm(dr,axis=1,keepdims=True); hid=np.zeros(len(f),bool)
for i in np.where(body&(lp[f[:,0]]!=4))[0]:
    o=C[i]+n[i]*.06; ok=True
    for d in dr:
        d=d if d@n[i]>0 else -d
        if d@n[i]<.12: d=d+n[i]*.3; d/=np.linalg.norm(d)
        if T.ray_cast(Vector(o),Vector(d),9.)[0] is None: ok=False; break
    hid[i]=ok
_,one=np.unique(np.sort(f,1),axis=0,return_index=True); dbl=np.ones(len(f),bool); dbl[one]=False; print('double triangles',dbl.sum()); hid|=dbl; f=f[~hid]; lr=lr[~hid]; ar=ar[~hid]; f=f[ar>1e-7]; lr=lr[ar>1e-7]; u,inv=np.unique(f,return_inverse=True); f=inv.reshape(-1,3); v,W,lp,lg=v[u],W[u],lp[u],lg[u]; tick(f'hidden {hid.sum()}, left {len(f)} per piece {np.bincount(lr).tolist()}')
W[W<.02]=0; k=np.argsort(-W,1)[:,4:]; np.put_along_axis(W,k,0,1); W/=W.sum(1,keepdims=True)
SCL=[1.9,1.15,.95,1.0,.80,.78,.78,.95,.80,.80]; at_=xatlas.Atlas(); info=[]
for r in range(len(P)): fi=np.where(lr==r)[0]; u,inv=np.unique(f[fi],return_inverse=True); at_.add_mesh((v[u]*SCL[r]).astype(np.float32),inv.reshape(-1,3).astype(np.uint32)); info.append(fi)
co=xatlas.ChartOptions(); co.max_cost=5.0; co.normal_deviation_weight=1.4; co.max_iterations=2; po=xatlas.PackOptions(); po.resolution=4096; po.padding=6; po.bilinear=True; po.create_image=False; at_.generate(co,po); tick(f'atlas {at_.width}x{at_.height} charts {at_.chart_count} use {at_.utilization} pages {at_.atlas_count}')
UV=np.zeros((len(f),3,2),np.float32)
for r,fi in enumerate(info): _,ix,uv=at_[r]; UV[fi]=uv[ix]
np.savez(GD+'/work/low.npz',v=v,f=f,p=lp,g=lg,r=lr,uv=UV,w=W.astype(np.float32),bones=np.array(nm)); print(len(f),'triangles',len(v),'corners; no weight',int((W.sum(1)<.99).sum()),'box',v.min(0).round(1),v.max(0).round(1))
