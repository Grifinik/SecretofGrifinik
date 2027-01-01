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
def liner(v,f,W):   # the old guard has no cloth under his vest: a simple tube closes the gaps at the waist and under the arms
    zs=np.linspace(103,127,6); NA=28; q=[]
    for z_ in zs: m=(np.abs(v[:,2]-z_)<5)&(np.abs(v[:,0])<17.5); c=v[m]; y0,y1=np.percentile(c[:,1],[3,97]); x1=np.percentile(np.abs(c[:,0]),96); a=np.linspace(0,2*np.pi,NA,endpoint=False); q.append(np.stack([(x1-1.)*np.cos(a),(y0+y1)/2+((y1-y0)/2-1.)*np.sin(a),np.full(NA,z_)],1)); print('liner',round(z_),round(x1,1),round(y0,1),round(y1,1))
    q=np.concatenate(q); g_=[]
    for i in range(len(zs)-1):
        for j in range(NA): a_,b_,c_,d_=i*NA+j,i*NA+(j+1)%NA,(i+1)*NA+(j+1)%NA,(i+1)*NA+j; g_+=[(a_,b_,c_),(a_,c_,d_)]
    t=np.abs(v[:,0])<17.5; d,j=cKDTree(v[t]).query(q,k=6); w=1/(d+.5)**2; w/=w.sum(1,keepdims=True); wq=(W[t][j]*w[...,None]).sum(1); arm_=np.array([x.startswith(('upperarm','lowerarm','hand','clavicle')) for x in nm]); wq[:,arm_]=0; wq/=wq.sum(1,keepdims=True); return np.concatenate([v,q]),np.concatenate([f,np.array(g_)+len(v)]),np.concatenate([W,wq])
def calm(v,f):      # the jacket's deep folds round the elbows turn into steps when he aims: smooth them there (the bake keeps the folds as light and shade)
    from scipy.sparse import coo_matrix; e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1),axis=0); n=len(v); A=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr(); dg=np.maximum(np.asarray(A.sum(1)).ravel(),1)[:,None]; v=v.copy(); a=np.zeros(n)
    for sd in'lr': el=SK.W['lowerarm_'+sd][1]*M_; up=SK.W['upperarm_'+sd][1]*M_; ha=SK.W['hand_'+sd][1]*M_; ax=(ha-up)/np.linalg.norm(ha-up); t=(v-el)@ax; dst=np.linalg.norm(v-el-t[:,None]*ax,axis=1); a=np.maximum(a,ss(17,9,np.abs(t))*ss(17,13,dst))
    v0=v.copy()
    for i in range(14):
        for l in(.6,-.62 if i%2 else -.5): v=v+(a*l)[:,None]*(A@v/dg-v)
    print('sleeve moved',round(float(np.linalg.norm(v-v0,axis=1).max()),2),'cm, corners',int((a>.01).sum())); return v
grp=lambda i: i if i in(8,22) else 'hand' if bn[bw[i]].startswith(pre[:6]) else 'foot' if bn[bw[i]].startswith(('foot','ball')) else 'leg'
for k in(8,22,'hand','foot','leg'):
    ids=[i for i in np.where(keep)[0] if grp(i)==k]; f=b['f'][np.isin(c[b['f'][:,0]],ids)]; u,inv=np.unique(np.round(b['v'][f.ravel()],3),axis=0,return_inverse=True); f=inv.reshape(-1,3); f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]; r=R.get(k,{'hand':.62,'foot':.34,'leg':.62}[k] if k not in(8,22) else 1); v,f=dec(u,f,int(len(f)*r)); pv=np.isin(c,ids); d,j=cKDTree(b['v'][pv]).query(v,k=4,workers=4); w=1/(d+1e-3)**2; w/=w.sum(1,keepdims=True); W=(W0[pv][j]*w[...,None]).sum(1)
    if k in(8,22): v=calm(v,f)
    if k==8: v,f,W=liner(v,f,W)
    B.append([v,f,W,np.full(len(v),5),np.full(len(v),str(k)+'_',dtype='<U8')])
tick('uniform '+str([len(q[1]) for q in B])); P+=B
v=[];f=[];W=[];lp=[];lg=[];lr=[];n0=0
for r,q in enumerate(P): v.append(q[0]); f.append(q[1]+n0); W.append(q[2]); lp.append(q[3]); lg.append(q[4].astype('<U8')); lr.append(np.full(len(q[1]),r)); n0+=len(q[0])
v,f,W,lp,lg,lr=[np.concatenate(q) for q in(v,f,W,lp,lg,lr)]
# leave out what sits tightly under something else and never shows (body and belt only; arms and legs move)
# (checked standing AND in the other poses; then everything that touches a visible triangle stays too, two rows deep)
dom=np.array(nm)[W[f[:,0]].argmax(1)]; body=np.array([x.startswith(('spine','pelvis','neck')) for x in dom])&(lp[f[:,0]]!=4); hid=body.copy(); rng=np.random.default_rng(1); dr=rng.normal(size=(26,3)); dr/=np.linalg.norm(dr,axis=1,keepdims=True); import pickle; a=v[f]; ar=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)
for pn in(None,'aim','lunge','walk1','walk2','rope'):
    q=v if pn is None else skin(v,W,nm,pickle.load(open(f'work/{pn}.pkl','rb'))); T=BVHTree.FromPolygons(q.tolist(),f.tolist()); a=q[f]; C=a.mean(1); n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]); n/=np.maximum(np.linalg.norm(n,axis=1),1e-12)[:,None]
    for i in np.where(hid)[0]:
        for d in dr:
            d=d if d@n[i]>0 else -d
            if d@n[i]<.12: d=d+n[i]*.3; d/=np.linalg.norm(d)
            if T.ray_cast(Vector(C[i]+n[i]*.06),Vector(d),9.)[0] is None: hid[i]=False; break
    tick(f'{pn}: hidden {hid.sum()}')
for _ in range(2): sv=np.zeros(len(v),bool); sv[f[~hid&(lp[f[:,0]]==5)]]=True; pv_=np.zeros(len(v),bool); pv_[f[~hid]]=True; hid&=~pv_[f].any(1)
_,one=np.unique(np.sort(f,1),axis=0,return_index=True); dbl=np.ones(len(f),bool); dbl[one]=False; print('double triangles',dbl.sum()); hid|=dbl; f=f[~hid]; lr=lr[~hid]; ar=ar[~hid]; f=f[ar>1e-7]; lr=lr[ar>1e-7]; u,inv=np.unique(f,return_inverse=True); f=inv.reshape(-1,3); v,W,lp,lg=v[u],W[u],lp[u],lg[u]; tick(f'hidden {hid.sum()}, left {len(f)} per piece {np.bincount(lr).tolist()}')
W[W<.02]=0; k=np.argsort(-W,1)[:,4:]; np.put_along_axis(W,k,0,1); W/=W.sum(1,keepdims=True)
SCL=[1.9,1.15,.95,1.0,.80,.78,.78,.95,.80,.80]; at_=xatlas.Atlas(); info=[]
for r in range(len(P)): fi=np.where(lr==r)[0]; u,inv=np.unique(f[fi],return_inverse=True); at_.add_mesh((v[u]*SCL[r]).astype(np.float32),inv.reshape(-1,3).astype(np.uint32)); info.append(fi)
co=xatlas.ChartOptions(); co.max_cost=5.0; co.normal_deviation_weight=1.4; co.max_iterations=2; po=xatlas.PackOptions(); po.resolution=4096; po.padding=6; po.bilinear=True; po.create_image=False; at_.generate(co,po); tick(f'atlas {at_.width}x{at_.height} charts {at_.chart_count} use {at_.utilization} pages {at_.atlas_count}')
UV=np.zeros((len(f),3,2),np.float32)
for r,fi in enumerate(info): _,ix,uv=at_[r]; UV[fi]=uv[ix]
np.savez(GD+'/work/low.npz',v=v,f=f,p=lp,g=lg,r=lr,uv=UV,w=W.astype(np.float32),bones=np.array(nm)); print(len(f),'triangles',len(v),'corners; no weight',int((W.sum(1)<.99).sum()),'box',v.min(0).round(1),v.max(0).round(1))
