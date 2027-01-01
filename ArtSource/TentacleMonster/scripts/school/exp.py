# exp.py : everything of the school scene for Unreal -> out/ ; reads every file again and compares
import os,sys,json,numpy as np; import bpy; from ranim import *; from mathutils import Matrix
OUT=os.path.abspath('out'); os.makedirs(OUT,exist_ok=True); NM='TentacleMonster'; D=bpy.data; C=bpy.context
FBX=dict(apply_unit_scale=True,global_scale=1.0,apply_scale_options='FBX_SCALE_NONE',axis_forward='-Z',axis_up='Y',add_leaf_bones=False,primary_bone_axis='Y',secondary_bone_axis='X',armature_nodetype='NULL',use_armature_deform_only=False,use_mesh_modifiers=False,path_mode='STRIP')
ANI=dict(object_types={'ARMATURE'},bake_anim=True,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_force_startend_keying=True,bake_anim_step=1.0,bake_anim_simplify_factor=0.0)
def sel(*o):
    for x in D.objects: x.select_set(x in o)
    C.view_layer.objects.active=o[0]
def top4(W): o=np.argsort(-W,1)[:,4:]; W=W.copy(); np.put_along_axis(W,o,0,1); W[W<.012]=0; return W/W.sum(1,keepdims=True)
def mesh(name,A_,slots,bones,arm):
    V,F,UV,N,S_=A_['V'],A_['F'],A_['UV'],A_['N'],A_['S']; W=top4(A_['W']); me=D.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co',V.astype(np.float32).ravel()); me.loops.add(len(F)*3); me.loops.foreach_set('vertex_index',F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,len(F)*3,3,dtype=np.int32)); me.update(calc_edges=True); me.uv_layers.new(name='UVMap').data.foreach_set('uv',UV.astype(np.float32).ravel())
    for n in slots: me.materials.append(D.materials.get(n) or D.materials.new(n))
    me.polygons.foreach_set('material_index',S_.astype(np.int32)); me.shade_smooth(); me.normals_split_custom_set_from_vertices((N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)).tolist()); o=D.objects.new(name,me); C.scene.collection.objects.link(o)
    for j,b in enumerate(bones):
        g=o.vertex_groups.new(name=b); w=W[:,j]; ix=np.where(w>0)[0]
        for i in ix: g.add([int(i)],float(w[i]),'REPLACE')
    o.parent=arm; m=o.modifiers.new('Armature','ARMATURE'); m.object=arm; return o,W
def keys(A,order,parent,R,get,N,name):       # get(f) -> skin matrices in the order of `order`
    act=D.actions.new(name); act.use_fake_user=True; A.animation_data.action=act; prev={}; Ri={k:np.linalg.inv(v) for k,v in R.items()}; co={}
    for f in range(N+1):
        Mx=get(f); X={b:Mx[i]@R[b] for i,b in enumerate(order)}
        for b in order:
            p=parent(b); B=(Ri[b]@X[b]) if p is None else np.linalg.inv(Ri[p]@R[b])@np.linalg.inv(X[p])@X[b]; m=Matrix(B.tolist()); q=m.to_quaternion()
            if b in prev and prev[b].dot(q)<0: q.negate()
            prev[b]=q.copy(); co.setdefault(b,[]).append((tuple(m.to_translation()),tuple(q)))
    for b,v in co.items():
        pb=A.pose.bones[b]; pb.rotation_mode='QUATERNION'
        for f,(l,q) in enumerate(v):
            pb.location=l; pb.rotation_quaternion=q; pb.keyframe_insert('rotation_quaternion',frame=f)
            if parent(b) is None or f==0: pb.keyframe_insert('location',frame=f)
    act.use_frame_range=True; act.frame_start=0; act.frame_end=N; C.scene.frame_start=0; C.scene.frame_end=N; C.scene.render.fps=30
def again(f,want=None,N=None,fr=0,names=None):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.unit_settings.system='METRIC'; s.unit_settings.scale_length=.01; s.render.fps=30; bpy.ops.import_scene.fbx(filepath=f'{OUT}/{f}'); a=[x for x in bpy.data.objects if x.type=='ARMATURE'][0]; m=[x for x in bpy.data.objects if x.type=='MESH']
    if m: o=m[0]; v=np.array([(o.matrix_world@q.co)[:] for q in o.data.vertices]); print(f,'box',v.min(0).round(1),v.max(0).round(1),'triangles',len(o.data.polygons),'bones',len(a.data.bones),'slots',[x.name for x in o.data.materials])
    if want is not None: r=a.animation_data.action.frame_range; s.frame_set(int(round(r[0]))+fr); bpy.context.view_layer.update(); print(f,'frames',round(r[1]-r[0],2),'of',N,'joint error',round(max(np.abs(np.array(a.matrix_world@a.pose.bones[b].head)-want[b]).max() for b in names),3),'cm')
what=sys.argv[1]
if what=='moves':
    bpy.ops.wm.open_mainfile(filepath=S_+'/monster/work/stage.blend'); D=bpy.data; C=bpy.context; A=D.objects['root']; A.animation_data_create(); R={q.name:np.array(A.data.bones[q.name].matrix_local) for q in A.pose.bones}; W_={}
    for n,fn,N in NEW:
        ms=[fn(float(f)) for f in range(N+1)]; keys(A,BN,lambda b:S[b][0],R,lambda f:ms[f],N,f'A_{NM}_{n}'); sel(A); bpy.ops.export_scene.fbx(filepath=f'{OUT}/A_{NM}_{n}.fbx',use_selection=True,**ANI,**FBX); W_[n]=(N,{b:ms[N//3][i,:3,:3]@P0[b]+ms[N//3][i,:3,3] for i,b in enumerate(BN)})
    for n,(N,w) in W_.items(): again(f'A_{NM}_{n}.fbx',w,N,N//3,BN)
if what=='slain':
    bpy.ops.wm.open_mainfile(filepath=S_+'/monster/work/stage.blend'); D=bpy.data; C=bpy.context; A=D.objects['root']; G=D.objects['SKM_'+NM]; G.select_set(False); z=dict(np.load('w/slain_mesh.npz')); o,_=mesh(f'SKM_{NM}_Slain',z,['M_TentacleMonster','Tips','Hand','Cut_Tips','Cut_Hand'],BN,A); sel(A,o); bpy.ops.export_scene.fbx(filepath=f'{OUT}/SKM_{NM}_Slain.fbx',use_selection=True,object_types={'ARMATURE','MESH'},mesh_smooth_type='FACE',bake_anim=False,**FBX); again(f'SKM_{NM}_Slain.fbx')
if what=='pieces':
    bpy.ops.wm.open_mainfile(filepath=S_+'/monster/work/stage.blend'); D=bpy.data; C=bpy.context; A0=D.objects['root']; R0={q.name:A0.data.bones[q.name].matrix_local.copy() for q in A0.pose.bones}; LEN={q.name:A0.data.bones[q.name].length for q in A0.pose.bones}
    for x in list(D.objects): D.objects.remove(x)
    f_=np.load('w/fall.npz'); nm=[tuple(x.split(':')) for x in f_['names']]; nn=[f'p{a}_{b}' for a,b in nm]; ad=D.armatures.new('root'); A=D.objects.new('root',ad); C.scene.collection.objects.link(A); sel(A); bpy.ops.object.mode_set(mode='EDIT'); hub=ad.edit_bones.new('pieces'); hub.head=(0,0,0); hub.tail=(0,0,20)
    for (a,b),n in zip(nm,nn): e=ad.edit_bones.new(n); e.head=(0,0,0); e.tail=(0,LEN[b],0); e.matrix=R0[b]; e.length=max(LEN[b],1.); e.parent=hub
    bpy.ops.object.mode_set(mode='OBJECT'); z=dict(np.load('w/pieces_mesh.npz')); z['S']=z['S']-1; o,_=mesh(f'SKM_{NM}_Pieces',z,['Tips','Hand','M_TentacleMonster','Cut','Line'],nn,A); sel(A,o); bpy.ops.export_scene.fbx(filepath=f'{OUT}/SKM_{NM}_Pieces.fbx',use_selection=True,object_types={'ARMATURE','MESH'},mesh_smooth_type='FACE',bake_anim=False,**FBX)
    A.animation_data_create(); R={q.name:np.array(A.data.bones[q.name].matrix_local) for q in A.pose.bones}; M=f_['M'].astype(float); N=M.shape[1]-1; order=['pieces']+nn; I=np.eye(4)[None]; keys(A,order,lambda b:None,{**R},lambda f:np.concatenate([I,M[:,f]]),N,f'A_{NM}_Pieces'); sel(A); bpy.ops.export_scene.fbx(filepath=f'{OUT}/A_{NM}_Pieces.fbx',use_selection=True,**ANI,**FBX); fr=95
    w={n:(M[i,fr]@np.r_[P0[b],1])[:3] for i,((a,b),n) in enumerate(zip(nm,nn))}; again(f'SKM_{NM}_Pieces.fbx'); again(f'A_{NM}_Pieces.fbx',w,N,fr,nn)
