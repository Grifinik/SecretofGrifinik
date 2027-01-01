# easm.py : the soldier on the mannequin's armature + his rifle -> game/work/stage.blend, loop normals and tangents -> game/work/tan.npz
import os; EL_=bool(os.environ.get('ELITE')); GD='game_elite' if EL_ else 'game'; NM='EnemyElite' if EL_ else 'Enemy'; RD='rifle_big' if EL_ else 'rifle'
import bpy,os,json,numpy as np; from posing import *; from design import _B; from mathutils import Matrix,Vector
bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data;C=bpy.context;sc=C.scene
with D.libraries.load('/home/user/SecretofGrifinik/ArtSource/Guard/v2/Guard_v2.blend') as (s,d): d.objects=['root']
A=D.objects['root']; sc.collection.objects.link(A); sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=.01; sc.render.fps=30
for pb in A.pose.bones: pb.matrix_basis=Matrix()
A.animation_data_clear(); C.view_layer.update()
print('biggest distance to the reference joints',max((((A.matrix_world@A.data.bones[b].head_local)-Vector(_B[b])).length,b) for b in _B if b in A.data.bones),'bones',len(A.data.bones),'scale',A.matrix_world.to_scale()[:])
def obj(name,v,f,uv,n=None):
    me=D.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.astype(np.float32).ravel()); me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,len(f)*3,3,dtype=np.int32)); me.update(calc_edges=True); assert not me.validate(),name
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',uv.astype(np.float32).ravel()); me.shade_smooth(); o=D.objects.new(name,me); sc.collection.objects.link(o)
    if n is not None: me.normals_split_custom_set([tuple(x) for x in n.reshape(-1,3)])
    return o,me
z=np.load(GD+'/work/low.npz'); o,me=obj(f'SKM_{NM}_v2',z['v'],z['f'],z['uv']); W=z['w']
for i,b in enumerate(z['bones']):
    ix=np.where(W[:,i]>0)[0]
    if len(ix): g=o.vertex_groups.new(name=str(b)); [g.add([x],y,'REPLACE') for x,y in zip(ix.tolist(),np.round(W[ix,i],4).tolist())]
o.parent=A; o.matrix_parent_inverse=A.matrix_world.inverted(); o.modifiers.new('Armature','ARMATURE').object=A; print('groups without a bone',[g.name for g in o.vertex_groups if g.name not in A.data.bones],len(o.vertex_groups))
me.calc_tangents(uvmap='UVMap'); n=len(me.loops); N=np.empty(n*3,np.float32); T=np.empty(n*3,np.float32); s=np.empty(n,np.float32); me.loops.foreach_get('normal',N); me.loops.foreach_get('tangent',T); me.loops.foreach_get('bitangent_sign',s); np.savez(GD+'/work/tan.npz',N=N.reshape(-1,3,3),T=np.concatenate([T.reshape(-1,3),s[:,None]],1).reshape(-1,3,4)); me.free_tangents()
m=D.materials.new(f'M_{NM}_v2'); m.use_nodes=True; me.materials.append(m)
r=np.load(RD+'/work/low.npz'); q,mq=obj(f'SM_{NM}_Rifle',r['v'],r['f'],r['uv'],r['n']); k=D.materials.new(f'M_{NM}_Rifle'); k.use_nodes=True; mq.materials.append(k)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(GD+'/work/stage.blend'),compress=True)
