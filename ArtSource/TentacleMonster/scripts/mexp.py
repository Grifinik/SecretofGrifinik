# mexp.py : SKM_TentacleMonster.fbx + TentacleMonster.blend -> final/ ; reads the file again and compares
import os,sys,numpy as np,bpy; from mrig import S,BN
OUT=os.path.abspath('final'); NM='TentacleMonster'; bpy.ops.wm.open_mainfile(filepath=os.path.abspath('work/stage.blend')); D=bpy.data; C=bpy.context; A=D.objects['root']; G=D.objects['SKM_'+NM]; nt=D.materials['M_'+NM].node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Emission Strength'].default_value=6
def tex(n,col): x=nt.nodes.new('ShaderNodeTexImage'); x.image=D.images.load(f'{OUT}/{NM}_{n}.png',check_existing=True); x.image.colorspace_settings.name='sRGB' if col else 'Non-Color'; x.label=n; return x
for n,i,c in(('BaseColor','Base Color',1),('Roughness','Roughness',0),('Metallic','Metallic',0),('Emissive','Emission Color',1)): nt.links.new(tex(n,c).outputs[0],b.inputs[i])
nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex('Normal',0).outputs[0],nm.inputs['Color']); nt.links.new(nm.outputs[0],b.inputs['Normal'])
FBX=dict(apply_unit_scale=True,global_scale=1.0,apply_scale_options='FBX_SCALE_NONE',axis_forward='-Z',axis_up='Y',add_leaf_bones=False,primary_bone_axis='Y',secondary_bone_axis='X',armature_nodetype='NULL',use_armature_deform_only=False,use_mesh_modifiers=False,path_mode='STRIP')
for x in D.objects: x.select_set(x in(A,G))
C.view_layer.objects.active=A; print('bad weights',sum(1 for v in G.data.vertices if abs(sum(g.weight for g in v.groups)-1)>.02),'most bones on one corner',max(len(v.groups) for v in G.data.vertices)); bpy.ops.export_scene.fbx(filepath=f'{OUT}/SKM_{NM}.fbx',use_selection=True,object_types={'ARMATURE','MESH'},mesh_smooth_type='FACE',bake_anim=False,**FBX)
for im in D.images:
    if im.filepath: im.filepath='//'+os.path.basename(im.filepath)
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/{NM}.blend',compress=True,relative_remap=False)
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.unit_settings.system='METRIC'; s.unit_settings.scale_length=.01; bpy.ops.import_scene.fbx(filepath=f'{OUT}/SKM_{NM}.fbx'); o=[x for x in bpy.data.objects if x.type=='MESH'][0]; a=[x for x in bpy.data.objects if x.type=='ARMATURE'][0]; v=np.array([(o.matrix_world@q.co)[:] for q in o.data.vertices]); print('box',v.min(0).round(1),v.max(0).round(1),'triangles',len(o.data.polygons),'bones',len(a.data.bones),set(q.name for q in a.data.bones)==set(BN),'joint error',max(np.abs(np.array(a.matrix_world@q.head_local)-np.array(S[q.name][1])).max() for q in a.data.bones),'slots',[m.name for m in o.data.materials])
