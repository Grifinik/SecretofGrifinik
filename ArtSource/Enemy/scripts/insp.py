import bpy,sys,numpy as np; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
who=sys.argv[1]; bpy.ops.wm.open_mainfile(filepath=f'/home/user/SecretofGrifinik/ArtSource/{who}/v2/{who}_v2.blend'); D=bpy.data
print([(o.name,o.type,o.scale[:]) for o in D.objects]); o=[x for x in D.objects if x.type=='MESH' and x.name.startswith('SKM_')][0]; me=o.data; v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); M=np.array(o.matrix_world); v=v@M[:3,:3].T+M[:3,3]; me.calc_loop_triangles(); f=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',f); f=f.reshape(-1,3); l=np.empty(len(f)*3,np.int32); me.loop_triangles.foreach_get('loops',l); uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers['UVMap'].data.foreach_get('uv',uv); uv=uv.reshape(-1,2)[l].reshape(-1,3,2)
names=[g.name for g in o.vertex_groups]; W=np.zeros((len(v),len(names)),np.float32)
for i,x in enumerate(me.vertices):
    for g in x.groups: W[i,g.group]=g.weight
# pieces, welded by place
_,w=np.unique(np.round(v,2),axis=0,return_inverse=True); w=w.ravel(); e=np.concatenate([f[:,[0,1]],f[:,[1,2]]]); k,c=connected_components(coo_matrix((np.ones(len(e)),(w[e[:,0]],w[e[:,1]])),shape=(w.max()+1,)*2),directed=False); c=c[w]; cnt=np.bincount(c[f[:,0]],minlength=k)
np.savez(f'work/{who}.npz',v=v,f=f,uv=uv,w=W,bones=np.array(names),c=c); print(len(v),len(f),'z',v[:,2].min(),v[:,2].max())
for i in np.argsort(-cnt)[:70]:
    q=v[c==i]; print(i,cnt[i],q.min(0).round(0).tolist(),q.max(0).round(0).tolist(),names[int(W[c==i].sum(0).argmax())],end=' | ')
