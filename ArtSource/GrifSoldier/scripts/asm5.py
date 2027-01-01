# asm5.py : soldier on the mannequin's armature + the sword -> work/stage.blend, loop normals and tangents -> work/tan.npz
import bpy,sys,os,json; from body5 import *; from mathutils import Matrix,Vector
bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data;C=bpy.context;sc=C.scene
with D.libraries.load('/home/user/SecretofGrifinik/ArtSource/Squad/v2/Squad_v2.blend') as (s,d): d.objects=['root']
A=D.objects['root']; sc.collection.objects.link(A); sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=.01; sc.render.fps=30
for pb in A.pose.bones: pb.matrix_basis=Matrix()
A.animation_data_clear(); C.view_layer.update(); from body5 import _B
e=max((((A.matrix_world@A.data.bones[b].head_local)-Vector(_B[b]/K)).length,b) for b in _B if b in A.data.bones); print('biggest distance to the reference joints',e, 'armature scale',A.matrix_world.to_scale()[:])
z=np.load('work/low.npz'); tn,tt=[],[]; order=[]
for name,sel in(('SKM_GrifSoldier',z['p'][z['f'][:,0]]<3),('SM_GrifSoldier_Sword',z['p'][z['f'][:,0]]==3)):
    fi=np.where(sel)[0]; u,inv=np.unique(z['f'][fi],return_inverse=True); f=inv.reshape(-1,3); v=z['v'][u]/K; me=D.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.astype(np.float32).ravel()); me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,len(f)*3,3,dtype=np.int32)); me.update(calc_edges=True); assert not me.validate(),name
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',z['uv'][fi].astype(np.float32).ravel()); me.shade_smooth(); o=D.objects.new(name,me); sc.collection.objects.link(o)
    if name.startswith('SKM'):
        W=z['w'][u]
        for i,b in enumerate(z['bones']):
            ix=np.where(W[:,i]>0)[0]
            if len(ix):
                g=o.vertex_groups.new(name=str(b))
                for x,y in zip(ix.tolist(),np.round(W[ix,i],4).tolist()): g.add([x],y,'REPLACE')
        o.parent=A; o.matrix_parent_inverse=A.matrix_world.inverted(); o.modifiers.new('Armature','ARMATURE').object=A; print('bones used',[g.name for g in o.vertex_groups if g.name not in A.data.bones],len(o.vertex_groups))
    me.calc_tangents(uvmap='UVMap'); n=len(me.loops); N=np.empty(n*3,np.float32); T=np.empty(n*3,np.float32); s=np.empty(n,np.float32); me.loops.foreach_get('normal',N); me.loops.foreach_get('tangent',T); me.loops.foreach_get('bitangent_sign',s); tn.append(N.reshape(-1,3,3)); tt.append(np.concatenate([T.reshape(-1,3),s[:,None]],1).reshape(-1,3,4)); order.append(fi); me.free_tangents()
    m=D.materials.get('M_GrifSoldier') or D.materials.new('M_GrifSoldier'); m.use_nodes=True; me.materials.append(m)
o_=np.concatenate(order); N=np.empty((len(o_),3,3),np.float32); T=np.empty((len(o_),3,4),np.float32); N[o_]=np.concatenate(tn); T[o_]=np.concatenate(tt); np.savez('work/tan.npz',N=N,T=T); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('work/stage.blend'),compress=True)
