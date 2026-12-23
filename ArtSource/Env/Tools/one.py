# one.py file.fbx out.jpg [yaw] : quick workbench-like look at one prop
import bpy,sys,math,mathutils
f,o=sys.argv[1:3]; yaw=float(sys.argv[3]) if len(sys.argv)>3 else 25
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f); ob=[x for x in bpy.data.objects if x.type=='MESH'][0]
import re,glob,os
for m in ob.data.materials:
    m.use_nodes=True; nt=m.node_tree; b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]; t='T_Env_'+m.name.replace('M_Env_','').split('.')[0]+'_BC.png'
    if os.path.exists(t): i=nt.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(os.path.abspath(t)); nt.links.new(i.outputs[0],b.inputs['Base Color'])
    else: b.inputs['Alpha'].default_value=.15
sc=bpy.context.scene; bpy.context.view_layer.update(); P=[ob.matrix_world@mathutils.Vector(c) for c in ob.bound_box]; c=sum(P,mathutils.Vector())/8; r=max((p-c).length for p in P)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; d=mathutils.Vector((math.sin(math.radians(yaw)),-math.cos(math.radians(yaw)),.35)).normalized(); cam.location=c+d*r*3.2; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); cam.data.lens=46; cam.data.clip_end=1e5
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.8,.8,.85,1); s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); s.data.energy=2; s.rotation_euler=(.8,.2,.4); sc.collection.objects.link(s)
sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.use_denoising=True; sc.render.resolution_x=sc.render.resolution_y=560; sc.view_settings.view_transform='Standard'; sc.render.image_settings.file_format='JPEG'; sc.render.filepath=os.path.abspath(o); bpy.ops.render.render(write_still=True)
