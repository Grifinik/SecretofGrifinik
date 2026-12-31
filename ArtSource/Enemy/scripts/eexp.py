# eexp.py : SKM_Enemy_v2.fbx, SM_Enemy_Rifle.fbx, Enemy_v2.blend -> game/final/ ; then reads them again and compares with the guard's body and the old rifle
import os; EL_=bool(os.environ.get('ELITE')); GD='game_elite' if EL_ else 'game'; NM='EnemyElite' if EL_ else 'Enemy'; RD='rifle_big' if EL_ else 'rifle'
import os,numpy as np,bpy; R='/home/user/SecretofGrifinik/ArtSource/'; OUT=os.path.abspath(GD+'/final'); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(GD+'/work/stage.blend')); D=bpy.data; C=bpy.context; A=D.objects['root']; G=D.objects[f'SKM_{NM}_v2']; Q=D.objects[f'SM_{NM}_Rifle']; import shutil
for n in('BaseColor','Normal','Roughness','Metallic','AO','Emissive'): shutil.copy(f"{RD}/final/{'EliteGun' if EL_ else 'EnemyRifle'}_{n}.png",f'{OUT}/{NM}Rifle_{n}.png')
def dress(mn,pre):
    nt=D.materials[mn].node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Emission Strength'].default_value=1.05
    def tex(n,col): x=nt.nodes.new('ShaderNodeTexImage'); x.image=D.images.load(f'{OUT}/{pre}_{n}.png',check_existing=True); x.image.colorspace_settings.name='sRGB' if col else 'Non-Color'; x.label=n; return x
    for n,i,c in(('BaseColor','Base Color',1),('Roughness','Roughness',0),('Metallic','Metallic',0),('Emissive','Emission Color',1)): nt.links.new(tex(n,c).outputs[0],b.inputs[i])
    nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex('Normal',0).outputs[0],nm.inputs['Color']); nt.links.new(nm.outputs[0],b.inputs['Normal'])
    for i,x in enumerate(n for n in nt.nodes if n.type=='TEX_IMAGE'): x.location=(-700,500-i*280)
dress(f'M_{NM}_v2',NM); dress(f'M_{NM}_Rifle',NM+'Rifle')
FBX=dict(apply_unit_scale=True,global_scale=1.0,apply_scale_options='FBX_SCALE_NONE',axis_forward='-Z',axis_up='Y',add_leaf_bones=False,primary_bone_axis='Y',secondary_bone_axis='X',armature_nodetype='NULL',use_armature_deform_only=False,use_mesh_modifiers=False,path_mode='STRIP')
def sel(a,*o):
    for x in D.objects: x.select_set(False)
    for x in(a,)+o: x.hide_set(False); x.select_set(True)
    C.view_layer.objects.active=a
print('bad weights',sum(1 for v in G.data.vertices if abs(sum(g.weight for g in v.groups)-1)>.02),'most bones',max(len(v.groups) for v in G.data.vertices))
sel(A,G); bpy.ops.export_scene.fbx(filepath=f'{OUT}/SKM_{NM}_v2.fbx',use_selection=True,object_types={'ARMATURE','MESH'},mesh_smooth_type='FACE',bake_anim=False,**FBX)
sel(Q); bpy.ops.export_scene.fbx(filepath=f'{OUT}/SM_{NM}_Rifle.fbx',use_selection=True,object_types={'MESH'},mesh_smooth_type='FACE',bake_anim=False,**FBX)
Q.location=(75,0,120)     # beside him in the file, so both can be seen
for im in D.images:
    if im.filepath: im.filepath='//'+os.path.basename(im.filepath)
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/{NM}_v2.blend',compress=True,relative_remap=False)
def read(f):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f); o=[x for x in bpy.data.objects if x.type=='MESH'][0]; v=np.array([(o.matrix_world@q.co)[:] for q in o.data.vertices]); a=[x for x in bpy.data.objects if x.type=='ARMATURE']; b={q.name:np.array((a[0].matrix_world@q.matrix_local))[:3] for q in a[0].data.bones} if a else {}; return v,b,[m.name for m in o.data.materials],len(o.data.polygons),o.matrix_world.to_scale()[:],len(o.data.uv_layers)
v,b,m,n,s,u=read(f'{OUT}/SKM_{NM}_v2.fbx'); v2,b2,m2,n2,s2,u2=read(R+'Guard/v2/SKM_Guard_v2.fbx'); print('enemy',v.min(0).round(2),v.max(0).round(2),m,n,s,'bones',len(b)); print('guard',v2.min(0).round(2),v2.max(0).round(2),m2,n2,s2,'bones',len(b2)); print('same bones',set(b)==set(b2),'biggest difference',max(np.abs(b[k]-b2[k]).max() for k in b2))
v,b,m,n,s,u=read(f'{OUT}/SM_{NM}_Rifle.fbx'); print('rifle',v.min(0).round(3),v.max(0).round(3),m,n,s); v,b,m,n,s,u=read(R+'Items/SM_Rifle_Faction.fbx'); print('old rifle',v.min(0).round(3),v.max(0).round(3),m,n,s)
