# export5.py : SKM_GrifSoldier_v2.fbx, SM_GrifSoldier_Sword.fbx, GrifSoldier_v2.blend, soldier_anims.json -> final/
import os,json,pickle,numpy as np,bpy; from soldier import *; OUT=os.path.abspath('final'); bpy.ops.wm.open_mainfile(filepath=os.path.abspath('work/stage.blend')); D=bpy.data; C=bpy.context; Ar=D.objects['root']; G=D.objects['SKM_GrifSoldier']; Sw=D.objects['SM_GrifSoldier_Sword']; G.name=G.data.name='SKM_GrifSoldier_v2'
M=D.materials['M_GrifSoldier']; M.name='M_GrifSoldier_v2'; nt=M.node_tree; b=nt.nodes['Principled BSDF']
def tex(n,col): x=nt.nodes.new('ShaderNodeTexImage'); x.image=D.images.load(f'{OUT}/GrifSoldier_{n}.png',check_existing=True); x.image.colorspace_settings.name='sRGB' if col else 'Non-Color'; x.label=n; return x
for n,i,c in(('BaseColor','Base Color',1),('Roughness','Roughness',0),('Metallic','Metallic',0),('Emissive','Emission Color',1)): nt.links.new(tex(n,c).outputs[0],b.inputs[i])
nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex('Normal',0).outputs[0],nm.inputs['Color']); nt.links.new(nm.outputs[0],b.inputs['Normal']); b.inputs['Emission Strength'].default_value=1.5
for i,x in enumerate(n for n in nt.nodes if n.type=='TEX_IMAGE'): x.location=(-700,500-i*280)
FBX=dict(apply_unit_scale=True,global_scale=1.0,apply_scale_options='FBX_SCALE_NONE',axis_forward='-Z',axis_up='Y',add_leaf_bones=False,primary_bone_axis='Y',secondary_bone_axis='X',armature_nodetype='NULL',use_armature_deform_only=False,use_mesh_modifiers=False,path_mode='STRIP')
def sel(a,*o):
    for x in D.objects: x.select_set(False)
    for x in(a,)+o: x.hide_set(False); x.select_set(True)
    C.view_layer.objects.active=a
bad=sum(1 for v in G.data.vertices if abs(sum(g.weight for g in v.groups)-1)>.02); mx=max(len(v.groups) for v in G.data.vertices); print('bad weights',bad,'most bones',mx,'missing',[g.name for g in G.vertex_groups if g.name not in Ar.data.bones])
sel(Ar,G); bpy.ops.export_scene.fbx(filepath=f'{OUT}/SKM_GrifSoldier_v2.fbx',use_selection=True,object_types={'ARMATURE','MESH'},mesh_smooth_type='FACE',bake_anim=False,**FBX)
sel(Sw); bpy.ops.export_scene.fbx(filepath=f'{OUT}/SM_GrifSoldier_Sword.fbx',use_selection=True,object_types={'MESH'},mesh_smooth_type='FACE',bake_anim=False,**FBX)
bb=np.array([v.co[:] for v in Sw.data.vertices]); print('sword from',bb.min(0).round(1),'to',bb.max(0).round(1))
# he holds the sword in the file, so one look is enough to see that everything fits
Wq,Wp=SK.W['hand_r']; s0,e0,c0=GP['r']; e0=un(e0-s0*(e0@s0)); q_=m2q(np.stack([e0,-s0,np.cross(s0,e0)],1)); loc=qr(qi(Wq),c0); rot=qm(qi(Wq),q_)
Sw.data=Sw.data; from mathutils import Matrix; X=np.eye(4); f=A([1,-1,1.]); X[:3,0]=e0*f; X[:3,1]=s0*f; X[:3,2]=np.cross(X[:3,0],X[:3,1]); X[:3,3]=(Wp+c0)*f; Sw.matrix_world=Matrix(X.tolist())
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/GrifSoldier_v2.blend',compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
if os.path.exists(f'{OUT}/GrifSoldier_v2.blend1'): os.remove(f'{OUT}/GrifSoldier_v2.blend1')
# ---- animations: the same form as story_anims.json
R=pickle.load(open('work/anims.pkl','rb')); idle='/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle.MM_Idle'; LOOP=('A_GrifSoldier_Guard','A_GrifSoldier_Walk')
NOTE={'A_GrifSoldier_Guard':dict(what='he stands in front of you, the sword in both hands, breathing'),
 'A_GrifSoldier_Walk':dict(what='forward with the sword up',speed_cm_s=round(72/.6/1.1,1)),
 'A_GrifSoldier_Cuts':dict(what='three cuts with three steps forward: down from his right shoulder, back across from left to right, down from above; then the guard again',light_of_the_blade_s=[[.44,.78],[1.12,1.46],[2.0,2.32]],hits_s=[.60,1.28,2.18]),
 'A_GrifSoldier_Vanish':dict(what='lowers the sword, stands up straight, looks to his left (where you stand) with a small nod, looks ahead again and dissolves',looks_at_you_s=[1.6,2.5],nod_s=2.05,dissolve_s=[2.35,3.9])}
out={'fps':30,'note':'Grifinik\'s soldier with the long sword, for the mannequin\'s skeleton; the same form as story_anims.json (Scripts/make_story_anims.py reads both). forward_cm: how far he has gone after every frame. The animation itself stays on the spot, so move the actor by it (times his body scale).','body_scale':1.055,
 'sword':{'mesh':'SM_GrifSoldier_Sword','bone':'hand_r','place_cm':np.round(loc,3).tolist(),'turn_xyzw':np.round(rot,5).tolist(),'note':'fasten it to the bone hand_r with this place and turn; in the mesh the grip is at 0, the blade points to -Y (tip at -%.0f cm), the edges to X.'%bb.max(0)[1]},'anims':{}}
for n,rows in R.items():
    tr={}
    for bn in [b for b in SK.order if b!='root' and not b.startswith('ik_') and b not in('interaction','center_of_mass')]:
        q=np.array([r['loc'][bn] for r in rows])
        for i in range(1,len(q)):
            if q[i]@q[i-1]<0: q[i]=-q[i]
        q=np.round(q,5); tr[bn]=[q[0].tolist()] if np.abs(q-q[0]).max()<2e-5 else q.tolist()
    d={'base':idle,'frames':len(rows),'loop':n in LOOP,'pelvis_cm':np.round([r['pel'] for r in rows],3).tolist(),**NOTE[n],'rot':tr}
    if rows[-1]['fwd']>1: d['forward_cm']=[round(float(r['fwd']),1) for r in rows]
    if d['loop']: e=max(np.abs(np.array(v[0])-np.array(v[-1])).max() for v in tr.values()); print(n,'loop gap',round(float(e),5)); assert e<.004
    out['anims'][n]=d
e=lambda a,i,b,j:max(np.abs(np.array(R[a][i]['loc'][x])*np.sign(np.array(R[a][i]['loc'][x])@np.array(R[b][j]['loc'][x]))-np.array(R[b][j]['loc'][x])).max() for x in SK.names if x!='root'); print('Cuts starts/ends in the guard, Vanish starts in it:',round(e('A_GrifSoldier_Cuts',0,'A_GrifSoldier_Guard',0),3),round(e('A_GrifSoldier_Cuts',-1,'A_GrifSoldier_Guard',0),3),round(e('A_GrifSoldier_Vanish',0,'A_GrifSoldier_Guard',0),3))
json.dump(out,open(f'{OUT}/soldier_anims.json','w'),separators=(',',':')); print({f:round(os.path.getsize(f'{OUT}/{f}')/1e6,2) for f in sorted(os.listdir(OUT))}); print(out['sword'])
