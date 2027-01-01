# low5.py : game meshes (soldier on the mannequin's bones, sword on its own), one set of UVs for both -> work/low.npz
import sys,time; t0=time.time(); from wts import *; import bpy,xatlas; from scipy.spatial import cKDTree
z=np.load('work/hi.npz'); V,F_,p=z['v'].astype(float),z['f'],z['p']; near,cur=z['near'],z['cur']; BUD=(27000,5200,2600,3200); lv,lf,lp,hi_ix=[],[],[],[]; bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data; n0=0
for i in range(4):
    I=np.where(p==i)[0]; f=F_[p[F_[:,0]]==i]-I[0]; v=V[I]; me=D.meshes.new('m'); me.from_pydata(v.tolist(),[],f.tolist()); o=D.objects.new('m',me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active=o; md=o.modifiers.new('d','DECIMATE'); md.ratio=BUD[i]/len(f); md.use_collapse_triangulate=True
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); ev.calc_loop_triangles(); a=np.empty(len(ev.vertices)*3,np.float32); ev.vertices.foreach_get('co',a); b=np.empty(len(ev.loop_triangles)*3,np.int32); ev.loop_triangles.foreach_get('vertices',b); a=a.reshape(-1,3); b=b.reshape(-1,3); lv.append(a); lf.append(b+n0); lp.append(np.full(len(a),i)); n0+=len(a); D.objects.remove(o); print(f'[{time.time()-t0:.1f}] part {i} {len(b)} triangles',flush=True)
v=np.concatenate(lv); f=np.concatenate(lf); lp=np.concatenate(lp); T=cKDTree(V[p==0]); d,j=T.query(v,workers=4); W,names,g=weights(v.astype(float),near[j],cur,lp); W[lp==3]=0; print('groups',{k:int((g==k).sum()) for k in set(g)},'no weight',int((W[lp<3].sum(1)<.99).sum()))
fp=lp[f[:,0]]; fg=g[f[:,0]]; SCL={0:1.,1:1.7,2:1.0,3:1.15}; at_=xatlas.Atlas(); info=[]; reg=np.where(fp==0,np.where(fg=='hand',4,0),fp); SCL[4]=1.35
for r in(0,1,2,3,4): fi=np.where(reg==r)[0]; u,inv=np.unique(f[fi],return_inverse=True); at_.add_mesh((v[u]*SCL[r]).astype(np.float32),inv.reshape(-1,3).astype(np.uint32)); info.append((fi,u))
co=xatlas.ChartOptions(); co.max_cost=5.0; co.normal_deviation_weight=1.4; co.max_iterations=2; po=xatlas.PackOptions(); po.resolution=4096; po.padding=6; po.bilinear=True; po.create_image=False; at_.generate(co,po); print(f'[{time.time()-t0:.1f}] atlas {at_.width}x{at_.height} charts {at_.chart_count} util {at_.utilization} n {at_.atlas_count}')
UV=np.zeros((len(f),3,2),np.float32)
for r,(fi,u) in enumerate(info): vm,ix,uv=at_[r]; UV[fi]=uv[ix]
np.savez('work/low.npz',v=v,f=f,p=lp,uv=UV,w=W.astype(np.float32),bones=np.array(names)); print(len(f),'triangles',len(v),'verts')
