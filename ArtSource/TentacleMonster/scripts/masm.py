# masm.py : light mesh + armature -> work/stage.blend, tangents -> work/tan.npz
from mrig import *; import bpy,os; from mathutils import Vector
z=np.load('work/low.npz'); bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data; C=bpy.context; sc=C.scene; NM='SKM_TentacleMonster'
sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=.01; sc.unit_settings.length_unit='CENTIMETERS'; sc.render.fps=30
arm=D.armatures.new('root'); A=D.objects.new('root',arm); sc.collection.objects.link(A); C.view_layer.objects.active=A; A.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
for b,(p,h,t) in S.items():
    e=arm.edit_bones.new(b); e.head=h; e.tail=t; e.align_roll(Vector((0,0,1)) if abs((e.tail-e.head).normalized().z)<.9 else Vector((0,-1,0)))
    if p: e.parent=arm.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')
v,f,uv,W=z['v'],z['f'],z['uv'],z['w']; me=D.meshes.new(NM); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index',f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,len(f)*3,3,dtype=np.int32)); me.update(calc_edges=True); bad=me.validate(); print('validate changed',bad); assert len(me.polygons)==len(f),(len(me.polygons),len(f))
me.uv_layers.new(name='UVMap').data.foreach_set('uv',uv.astype(np.float32).ravel()); me.shade_smooth(); o=D.objects.new(NM,me); sc.collection.objects.link(o)
for i,b in enumerate(z['bones']):
    g=o.vertex_groups.new(name=str(b)); w=W[:,i]; ix=np.where(w>0)[0]
    for x,y in zip(ix.tolist(),np.round(w[ix],4).tolist()): g.add([x],y,'REPLACE')
o.parent=A; o.modifiers.new('Armature','ARMATURE').object=A
me.calc_tangents(uvmap='UVMap'); n=len(me.loops); N=np.empty(n*3,np.float32); T=np.empty(n*3,np.float32); s=np.empty(n,np.float32); me.loops.foreach_get('normal',N); me.loops.foreach_get('tangent',T); me.loops.foreach_get('bitangent_sign',s); np.savez('work/tan.npz',N=N.reshape(-1,3,3),T=np.concatenate([T.reshape(-1,3),s[:,None]],1).reshape(-1,3,4)); me.free_tangents()
m=D.materials.new('M_TentacleMonster'); m.use_nodes=True; me.materials.append(m); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('work/stage.blend')); print('bones',len(arm.bones),'corners',len(v),'triangles',len(f),'bones that move nothing',[str(b) for i,b in enumerate(z['bones']) if W[:,i].max()<.05])
