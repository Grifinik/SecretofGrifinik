import bpy
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=.01
me=bpy.data.meshes.new('SM_DecalQuad'); me.from_pydata([(-50,0,-50),(50,0,-50),(50,0,50),(-50,0,50)],[],[(0,1,2,3)]); uv=me.uv_layers.new(name='UVMap')
for l,c in zip(uv.data,[(0,0),(1,0),(1,1),(0,1)]): l.uv=c
me.materials.append(bpy.data.materials.new('M_EnvDecal')); o=bpy.data.objects.new('SM_DecalQuad',me); sc.collection.objects.link(o); o.select_set(True); bpy.context.view_layer.objects.active=o; me.update(); print(me.polygons[0].normal[:])
bpy.ops.export_scene.fbx(filepath='/home/user/SecretofGrifinik/ArtSource/Env/Decals/SM_DecalQuad.fbx',use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',axis_forward='-Z',axis_up='Y',mesh_smooth_type='FACE',use_tspace=True,add_leaf_bones=False,bake_anim=False)
