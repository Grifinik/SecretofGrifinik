# cdec.py body.npz SHARD PARTS : light versions of the commander's clothes, part by part -> game/work/dec_SHARD.npz
import sys,time; t0=time.time(); import numpy as np,bpy; z=np.load(sys.argv[1]); V,F,p=z['v'],z['f'],z['p']; bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data
BUD={0:10500,1:1300,2:1500,3:3400,5:6800,6:1000,7:5400,8:5600,9:1300,10:2600,11:9600,12:1200,13:3400,14:2600,15:2000,16:3200,17:1300}; o_={}
def dec(v,f,n):
    me=D.meshes.new('m'); me.vertices.add(len(v)); me.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,len(f)*3,3,dtype=np.int32)); me.update(calc_edges=True); o=D.objects.new('m',me); bpy.context.scene.collection.objects.link(o); md=o.modifiers.new('d','DECIMATE'); md.ratio=n/len(f); md.use_collapse_triangulate=True
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); ev.calc_loop_triangles(); a=np.empty(len(ev.vertices)*3,np.float32); ev.vertices.foreach_get('co',a); b=np.empty(len(ev.loop_triangles)*3,np.int32); ev.loop_triangles.foreach_get('vertices',b); D.objects.remove(o); D.meshes.remove(me); return a.reshape(-1,3),b.reshape(-1,3)
for q in [int(x) for x in sys.argv[3].split(',')]:
    I=np.where(p==q)[0]; mp=np.full(len(V),-1,np.int32); mp[I]=np.arange(len(I)); f=mp[F[p[F[:,0]]==q]]; v=V[I]
    if q==7:      # trousers: only the outside, the inside never shows
        a=v[f]; g=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]); C=a.mean(1); cx=np.sign(C[:,0])*np.interp(C[:,2],[8,50,80,90],[14.1,12.3,10.5,0]); f=f[(g*np.stack([C[:,0]-cx,C[:,1]-.8,0*cx],1)).sum(1)>0]
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; k,l=connected_components(coo_matrix((np.ones(len(f)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),shape=(len(v),)*2),directed=False); cnt=np.bincount(l); f=f[l[f[:,0]]==cnt.argmax()]; u,i=np.unique(f,return_inverse=True); v=v[u]; f=i.reshape(-1,3); print('trousers outside',len(f),'pieces',(cnt>3000).sum())
    v,f=dec(v,f,BUD[q]); o_[f'v{q}']=v; o_[f'f{q}']=f; print(f'[{time.time()-t0:5.1f}] part {q}: {len(f)} triangles',flush=True)
np.savez(f'game/work/dec_{sys.argv[2]}.npz',**o_)
