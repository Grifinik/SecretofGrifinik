# studio render harness (Cycles CPU)
import bpy, math, os
from mathutils import Vector
D=bpy.data
def sph(az,el):
    a,e=math.radians(az),math.radians(el)
    return Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
def area(name,loc,target,size,power,color=(1,1,1)):
    l=D.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size=size[0]; l.size_y=size[1]; l.energy=power; l.color=color
    o=D.objects.new(name,l); bpy.context.scene.collection.objects.link(o)
    o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def setup(show, res=(600,1000), samples=48, bg=0.16, exposure=0.0, k=1.0):
    scn=bpy.context.scene
    names=set(o.name for o in show)
    for o in list(D.objects):
        if o.name not in names and o.type!='ARMATURE':
            o.hide_render=True
        if o.type=='LIGHT': o.hide_render=True
    vl=bpy.context.view_layer
    def walk(lc):
        lc.exclude=False if lc.name!='Scene Collection' else lc.exclude
        for c in lc.children: walk(c)
    for c in vl.layer_collection.children: walk(c)
    for c in D.collections: c.hide_render=False
    for o in show: o.hide_render=False
    # backdrop
    me=D.meshes.new('bd'); 
    pts=[]; faces=[]
    prof=[(-900,0),(300,0)]+[(300+250*math.sin(math.radians(a)),250-250*math.cos(math.radians(a))) for a in range(10,91,10)]+[(550,1200)]
    for y,z in prof: pts+= [(-1500,y,z),(1500,y,z)]
    for i in range(len(prof)-1): faces.append((2*i,2*i+1,2*i+3,2*i+2))
    me.from_pydata(pts,[],faces); me.shade_smooth()
    m=D.materials.new('bdm'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(bg,bg,bg*1.03,1); b.inputs['Roughness'].default_value=0.9
    me.materials.append(m); bd=D.objects.new('bd',me); scn.collection.objects.link(bd)
    scn['bd']=1
    w=scn.world or D.worlds.new('W'); scn.world=w; w.use_nodes=True
    n=w.node_tree.nodes.get('Background'); n.inputs[0].default_value=(0.5,0.55,0.62,1); n.inputs[1].default_value=0.25
    scn.render.engine='CYCLES'; scn.cycles.device='CPU'; scn.cycles.samples=samples; scn.cycles.use_denoising=True
    try: scn.cycles.denoiser='OPENIMAGEDENOISE'
    except Exception as e: print(e)
    scn.cycles.max_bounces=5; scn.render.threads_mode='AUTO'
    scn.render.resolution_x,scn.render.resolution_y=res; scn.render.resolution_percentage=100
    scn.render.film_transparent=False
    scn.render.use_persistent_data=True
    scn.view_settings.view_transform='AgX'; scn.view_settings.look='AgX - Medium High Contrast'; scn.view_settings.exposure=exposure
    scn['k']=k
    return bd
def shoot(path, center, dist, az, el=4, lens=70, res=None, lights=True):
    scn=bpy.context.scene; k=scn.get('k',1.0)
    c=Vector(center)
    cam=D.objects.get('SCam')
    if cam is None:
        cam=D.objects.new('SCam',D.cameras.new('SCam')); scn.collection.objects.link(cam)
    cam.data.lens=lens; cam.data.clip_start=1; cam.data.clip_end=10000
    cam.location=c+sph(az,el)*dist; cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler(); scn.camera=cam
    if res: scn.render.resolution_x,scn.render.resolution_y=res
    for o in [o for o in D.objects if o.name.startswith('SL_')]: D.objects.remove(o,do_unlink=True)
    t=Vector((0,0,110))
    # key: big softbox front-left high; rim lights both sides; fill
    area('SL_key',t+sph(az-40,38)*320,t,(150,200),2.6e5*k*1.0,(1,.96,.9))
    area('SL_rimR',t+sph(az+140,22)*320,t,(60,260),2.4e5*k,(.8,.9,1))
    area('SL_rimL',t+sph(az-140,18)*330,t,(50,260),1.4e5*k,(.85,.92,1))
    area('SL_fill',t+sph(az+55,8)*380,t,(240,240),0.6e5*k,(.9,.95,1))
    bd=D.objects.get('bd')
    if bd: bd.rotation_euler=(0,0,math.radians(az))
    scn.render.filepath=path; scn.render.image_settings.file_format='PNG'
    bpy.ops.render.render(write_still=True)
