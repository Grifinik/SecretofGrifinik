# vexp.py heli|trans|truck OUTDIR : the finished helicopter as FBX files, one per moving part (pivot on its axis), textures beside them, a .blend with everything in place
import bpy,sys,os,shutil,json,numpy as np; from mathutils import Matrix
K=sys.argv[1]; OUT=os.path.abspath(sys.argv[2]); os.makedirs(OUT,exist_ok=True); NAME=dict(heli='EnemyHeli',trans='EnemyTransport',truck='EnemyTruck')[K]; z=np.load(dict(heli='work/low.npz',trans='work/low_t.npz',truck='work/low_k.npz')[K])
D=bpy.data; bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; S.unit_settings.system='METRIC'; S.unit_settings.scale_length=.01; C=bpy.context
v,f,n,uv,c,g=z['v'].astype(float),z['f'],z['n'],z['uv'],z['c'],z['g']; gn=[str(a) for a in z['gn']]; GLS=5
PIV=dict(heli=dict(BODY=(0,0,0),FAN=(-812,0,268),GUN=(372,0,64),ROTOR=(0,0,398)),trans=dict(BODY=(0,0,0),DOOR=(0,0,0),FAN=(-1106,0,346),ROTOR=(-20,0,496),ROPE=(0,0,0)),truck=dict(BODY=(0,0,0),WHEEL=(285,124,64),DOOR_L=(-409.5,84,226),DOOR_R=(-409.5,-84,226),TURRET=(-72,0,330.5),GUN=(-68,0,368)))[K]; LAB=dict(BODY='Body',FAN='TailFan',GUN='Gun',ROTOR='MainRotor',DOOR='Door',ROPE='Rope',WHEEL='Wheel',DOOR_L='DoorL',DOOR_R='DoorR',TURRET='Turret')
for k in('BaseColor','Normal','Roughness','Metallic','Emissive','AO'): shutil.copyfile(f'final/{NAME}_{k}.png',f'{OUT}/{NAME}_{k}.png')
def mat(name):
    m=D.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; L=nt.links.new
    def tex(k,cs):
        q=nt.nodes.new('ShaderNodeTexImage'); p=f'{OUT}/{NAME}_{k}.png'; q.image=D.images.get(os.path.basename(p)) or D.images.load(p); q.image.colorspace_settings.name='sRGB' if cs else 'Non-Color'; return q.outputs[0]
    L(tex('BaseColor',1),b.inputs['Base Color']); L(tex('Roughness',0),b.inputs['Roughness']); L(tex('Metallic',0),b.inputs['Metallic']); L(tex('Emissive',1),b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=2.2; nm=nt.nodes.new('ShaderNodeNormalMap'); L(tex('Normal',0),nm.inputs['Color']); L(nm.outputs[0],b.inputs['Normal']); return m
MS=[mat('M_'+NAME),mat(f'M_{NAME}_Glass')]
def part(name,sel,piv):
    F=f[sel]; u,inv=np.unique(F,return_inverse=True); inv=inv.reshape(-1,3); me=D.meshes.new(name); me.from_pydata((v[u]-np.array(piv,float)).tolist(),[],inv.tolist()); me.uv_layers.new(name='UVMap').data.foreach_set('uv',uv[sel].astype(np.float32).ravel()); [me.materials.append(m) for m in MS]; me.polygons.foreach_set('material_index',(c[sel]==GLS).astype(np.int32)); me.shade_smooth(); me.normals_split_custom_set(n[sel].reshape(-1,3).tolist()); me.update()
    if not (c[sel]==GLS).any(): me.materials.pop(index=1)
    o=D.objects.new(name,me); S.collection.objects.link(o); return o
UCX=dict(heli=[((60,0,128),(620,150,130)),((420,0,110),(300,110,110)),((-60,0,262),(420,250,130)),((-560,0,268),(520,80,90)),((-812,0,268),(130,40,150)),((60,0,150),(150,540,26)),((-800,0,400),(150,30,120))],
 trans=[((40,0,103),(640,300,17)),((40,0,302),(640,300,34)),((-160,150,200),(410,12,180)),((-160,-150,200),(410,12,180)),((300,150,200),(90,12,180)),((300,-150,200),(90,12,180)),((-370,0,205),(20,300,200)),((470,0,190),(290,250,190)),((-20,0,380),(520,220,120)),((-760,0,300),(700,110,130)),((40,0,60),(640,220,60))],
 truck=[((-155,0,155),(490,250,14)),((-155,0,310),(490,215,18)),((-150,132,232),(500,18,150)),((-150,-132,232),(500,18,150)),((-394,107,230),(20,64,150)),((-394,-107,230),(20,64,150)),((125,0,235),(82,270,170)),((205,0,200),(90,270,110)),((340,0,165),(180,250,70)),((470,0,76),(70,300,72)),((0,0,115),(800,180,70)),((3,126,115),(110,42,64)),((3,-126,115),(110,42,64)),((-332,0,337),(80,180,26))])[K]
FBX=dict(apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',axis_forward='-Z',axis_up='Y',add_leaf_bones=False,global_scale=1.0,use_mesh_modifiers=False,path_mode='STRIP')
OB=[];info={}
for i,G in enumerate(gn):
    nm=f'SM_{NAME}_{LAB[G]}'; sel=g==i; p=PIV[G]
    if G=='ROPE':     # one rope, its top at the origin; four places
        q=np.array([v[f[j]].mean(0) for j in np.flatnonzero(sel)]); s0=np.zeros(len(f),bool); s0[np.flatnonzero(sel)[(q[:,0]>157)&(q[:,1]>0)]]=True; p=(210,191.5,318); sel=s0
    if G=='DOOR':     # the left one and the right one
        q=v[f].mean(1)[:,1]; 
        for sd,w in(('L',1),('R',-1)): OB.append((part(nm+sd,sel&(q*w>0),(0,0,0)),(0,0,0))); info[nm+sd]=int((sel&(q*w>0)).sum())
        continue
    o=part(nm,sel,p); OB.append((o,p)); info[nm]=int(sel.sum())
def box(nm,cen,siz): x,y,z_=[a/2 for a in siz]; P=[(cen[0]+a*x,cen[1]+b*y,cen[2]+d*z_) for a in(-1,1) for b in(-1,1) for d in(-1,1)]; me=D.meshes.new(nm); me.from_pydata(P,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); o=D.objects.new(nm,me); S.collection.objects.link(o); return o
CX=[box(f'UCX_SM_{NAME}_Body_{i+1:02d}',a,b) for i,(a,b) in enumerate(UCX)]
for o,p in OB:
    for x in D.objects: x.select_set(False)
    o.select_set(True); C.view_layer.objects.active=o
    if o.name.endswith('_Body'): [x.select_set(True) for x in CX]
    bpy.ops.export_scene.fbx(filepath=f'{OUT}/{o.name}.fbx',use_selection=True,object_types={'MESH'},mesh_smooth_type='FACE',bake_anim=False,**FBX)
for o,p in OB: o.location=p
for x in CX: x.hide_render=True; x.hide_set(True)
for im in D.images:
    if im.filepath: im.filepath='//'+os.path.basename(im.filepath)
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/{NAME}.blend',compress=True,relative_remap=False)
# read the files back and compare
for nm,k in info.items():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f'{OUT}/{nm}.fbx'); o=[x for x in bpy.data.objects if x.name.startswith('SM_')][0]; me=o.data; me.calc_loop_triangles(); W=np.array([(o.matrix_world@q.co)[:] for q in me.vertices]); print(nm,'triangles',len(me.loop_triangles),'of',k,'OK' if len(me.loop_triangles)==k else 'DIFFERENT','box',W.min(0).round(1),W.max(0).round(1),'slots',[m.name for m in me.materials],'ucx',sum(x.name.startswith('UCX_') for x in bpy.data.objects))
