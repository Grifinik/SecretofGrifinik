import bpy,os,sys
S=os.path.dirname(os.path.abspath(__file__)); OUT=sys.argv[1]
bpy.ops.wm.open_mainfile(filepath=S+'/hull.blend'); D=bpy.data;C=bpy.context
sc=D.scenes['bk']; C.window.scene=sc; sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=0.01
for rn in('SM_Heli_Body_Real','SM_Heli_Door_Real'):
    p=D.objects[rn]; u=[o for o in D.objects if o.name.startswith('UCX_'+rn+'_')]
    for o in u:
        if o.name not in sc.objects: sc.collection.objects.link(o)
    for o in sc.objects: o.select_set(False)
    p.location=(0,0,0)
    if '_' in p: del p['_']
    with C.temp_override(selected_objects=[p]+u,active_object=p):
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/{rn}.fbx',use_selection=True,object_types={'MESH'},apply_unit_scale=True,global_scale=1.0,apply_scale_options='FBX_SCALE_NONE',axis_forward='-Z',axis_up='Y',mesh_smooth_type='FACE',use_mesh_modifiers=True,bake_anim=False,path_mode='RELATIVE')
    print(rn,len(u),[m.name for m in p.data.materials],sum(len(q.vertices)-2 for q in p.data.polygons),os.path.getsize(f'{OUT}/{rn}.fbx'),sc.unit_settings.scale_length,sc.unit_settings.system)
print('src units',[ (s.name,s.unit_settings.scale_length) for s in D.scenes])
