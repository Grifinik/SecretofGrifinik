# mexp.py : SKM_TentacleMonster.fbx + TentacleMonster.blend -> final/ ; reads the file again and compares
import os,sys,json,numpy as np,bpy; from manim import *; from mathutils import Matrix
OUT=os.path.abspath('final'); NM='TentacleMonster'; bpy.ops.wm.open_mainfile(filepath=os.path.abspath('work/stage.blend')); D=bpy.data; C=bpy.context; A=D.objects['root']; G=D.objects['SKM_'+NM]; nt=D.materials['M_'+NM].node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Emission Strength'].default_value=6
def tex(n,col): x=nt.nodes.new('ShaderNodeTexImage'); x.image=D.images.load(f'{OUT}/{NM}_{n}.png',check_existing=True); x.image.colorspace_settings.name='sRGB' if col else 'Non-Color'; x.label=n; return x
for n,i,c in(('BaseColor','Base Color',1),('Roughness','Roughness',0),('Metallic','Metallic',0),('Emissive','Emission Color',1)): nt.links.new(tex(n,c).outputs[0],b.inputs[i])
nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex('Normal',0).outputs[0],nm.inputs['Color']); nt.links.new(nm.outputs[0],b.inputs['Normal'])
FBX=dict(apply_unit_scale=True,global_scale=1.0,apply_scale_options='FBX_SCALE_NONE',axis_forward='-Z',axis_up='Y',add_leaf_bones=False,primary_bone_axis='Y',secondary_bone_axis='X',armature_nodetype='NULL',use_armature_deform_only=False,use_mesh_modifiers=False,path_mode='STRIP')
for x in D.objects: x.select_set(x in(A,G))
C.view_layer.objects.active=A; print('bad weights',sum(1 for v in G.data.vertices if abs(sum(g.weight for g in v.groups)-1)>.02),'most bones on one corner',max(len(v.groups) for v in G.data.vertices)); bpy.ops.export_scene.fbx(filepath=f'{OUT}/SKM_{NM}.fbx',use_selection=True,object_types={'ARMATURE','MESH'},mesh_smooth_type='FACE',bake_anim=False,**FBX)
R={q.name:np.array(A.data.bones[q.name].matrix_local) for q in A.pose.bones}; Ri={k:np.linalg.inv(v) for k,v in R.items()}; info=[]; z=np.load('work/low.npz'); V=z['v'].astype(float); W=z['w'].astype(float); G.select_set(False); sc=C.scene
for pb in A.pose.bones: pb.rotation_mode='QUATERNION'
A.animation_data_create()
for n,fn,N,loop,sp,note in LIST:
    act=D.actions.new(f'A_{NM}_{n}'); act.use_fake_user=True; A.animation_data.action=act; prev={}; Ms=frames(n)
    for f,Mx in enumerate(Ms):
        X={bn:Mx[i]@R[bn] for i,bn in enumerate(BN)}
        for bn in BN:
            p=S[bn][0]; B=(Ri[bn]@X[bn]) if p is None else np.linalg.inv(Ri[p]@R[bn])@np.linalg.inv(X[p])@X[bn]; pb=A.pose.bones[bn]; m=Matrix(B.tolist()); q=m.to_quaternion()
            if bn in prev and prev[bn].dot(q)<0: q.negate()
            prev[bn]=q.copy(); pb.rotation_quaternion=q; pb.location=m.to_translation(); pb.keyframe_insert('rotation_quaternion',frame=f)
            if p is None or f==0: pb.keyframe_insert('location',frame=f)
    act.use_frame_range=True; act.frame_start=0; act.frame_end=N; act.use_cyclic=bool(loop); sc.frame_start=0; sc.frame_end=N; f=N//3; sc.frame_set(f); ev=G.evaluated_get(C.evaluated_depsgraph_get()).to_mesh(); q=np.empty(len(ev.vertices)*3,np.float32); ev.vertices.foreach_get('co',q); er=np.abs(q.reshape(-1,3)-skin(V,W,Ms[f])).max()
    bpy.ops.export_scene.fbx(filepath=f'{OUT}/A_{NM}_{n}.fbx',use_selection=True,object_types={'ARMATURE'},bake_anim=True,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_force_startend_keying=True,bake_anim_step=1.0,bake_anim_simplify_factor=0.0,**FBX); info.append(dict(name=n,file=f'A_{NM}_{n}.fbx',frames=N,fps=30,seconds=round(N/30,4),loop=bool(loop),speed=sp,note=note)); print('anim',n,N,'frames, pose error',round(float(er),3),'cm',flush=True)
json.dump(dict(skeleton='root (object) > pelvis ...',forward='Blender -Y = Unreal +Y (turn the mesh component by -90 degrees yaw, like the mannequin)',pivot='floor between the feet',playback='play rate = actor speed / speed (Walk 150 cm/s, Run 700 cm/s)',last_frame='first frame = last frame in loops; every one-shot starts and ends in frame 0 of Idle, only Drop ends in frame 0 of Run, DropB in frame 0 of RunB',animations=info),open(f'{OUT}/anims.json','w'),indent=1)
A.animation_data.action=D.actions[f'A_{NM}_Idle']; sc.frame_start=0; sc.frame_end=120; sc.frame_set(0)
for im in D.images:
    if im.filepath: im.filepath='//'+os.path.basename(im.filepath)
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/{NM}.blend',compress=True,relative_remap=False)
ck={n:fn(N//3) for n,fn,N,*_ in LIST}; bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.unit_settings.system='METRIC'; s.unit_settings.scale_length=.01; bpy.ops.import_scene.fbx(filepath=f'{OUT}/SKM_{NM}.fbx'); o=[x for x in bpy.data.objects if x.type=='MESH'][0]; a=[x for x in bpy.data.objects if x.type=='ARMATURE'][0]; v=np.array([(o.matrix_world@q.co)[:] for q in o.data.vertices]); print('box',v.min(0).round(1),v.max(0).round(1),'triangles',len(o.data.polygons),'bones',len(a.data.bones),set(q.name for q in a.data.bones)==set(BN),'joint error',max(np.abs(np.array(a.matrix_world@q.head_local)-np.array(S[q.name][1])).max() for q in a.data.bones),'slots',[m.name for m in o.data.materials])

for n,fn,N,*_ in LIST:       # every animation file again: length, and the joints of one frame against the numbers
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.unit_settings.system='METRIC'; s.unit_settings.scale_length=.01; s.render.fps=30; bpy.ops.import_scene.fbx(filepath=f'{OUT}/A_{NM}_{n}.fbx'); a=[x for x in bpy.data.objects if x.type=='ARMATURE'][0]; r=a.animation_data.action.frame_range; s.frame_set(int(round(r[0]))+N//3); bpy.context.view_layer.update(); print('read',n,'frames',round(r[1]-r[0],2),'of',N,'joint error',round(max(np.abs(np.array(a.matrix_world@a.pose.bones[b].head)-(ck[n][i]@np.r_[P0[b],1])[:3]).max() for i,b in enumerate(BN)),3),'cm')
