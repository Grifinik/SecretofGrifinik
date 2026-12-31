# fprev.py out views : head, eyes, hair
import bpy,sys,os,math,numpy as np; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data; sc=bpy.context.scene
from mathutils import Vector; from npx import *; import sculpt,face,studio; from PIL import Image; import time; t0=time.time()
SUB=int(os.environ.get('SUB',3)); H=face.head(SUB); K=face.knot(); exec(open('headparts.py').read()); print('built',round(time.time()-t0,1))
import mats,cards; MS=mats.skinhair(); ME=mats.plain(); CA=cards.build(H,UL); CA.data.materials.append(mats.cards(HERE+'/tex/hair.png'))
H.data.materials.append(MS); [k.data.materials.append(MS) for k in K]; [k.data.materials.append(ME) for k in EYES]
w=D.worlds.new('W'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.42,.46,.56,1); w.node_tree.nodes['Background'].inputs[1].default_value=.30
sc.render.engine='CYCLES'; sc.cycles.samples=int(os.environ.get('SPP',12)); sc.cycles.use_denoising=True; sc.render.resolution_x,sc.render.resolution_y=560,700; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.cycles.max_bounces=4; sc.cycles.transparent_max_bounces=40
t=Vector((0,-5,167)); studio.area('k',t+Vector((-90,-130,90)),t,(60,60),17e4,(1,.95,.88)); studio.area('f',t+Vector((130,-110,10)),t,(120,120),5e4,(.8,.88,1)); studio.area('r',t+Vector((80,120,60)),t,(60,90),7e4,(.85,.92,1))
V={"f":((0,-2,168),88,0,0),"q":((0,-1,168),88,35,2),"s":((0,0,168),88,90,0),"c":((0,-9,166.5),46,-14,-1),"b":((0,0,168),88,155,10),"u":((0,-2,168),90,-28,16),"e":((3.1,-9,167.3),24,10,0)}
ims=[]
for k in sys.argv[2:]:
    c,d,az,el=V[k]; cam=D.objects.get('C') or D.objects.new('C',D.cameras.new('C'))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    cam.data.lens=85; cam.location=Vector(c)+studio.sph(az,el)*d; cam.rotation_euler=(Vector(c)-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.clip_start=1; cam.data.clip_end=2000; sc.camera=cam; p=f'{HERE}/pv/t_{k}.png'; sc.render.filepath=p; bpy.ops.render.render(write_still=True); ims.append(Image.open(p).convert('RGB'))
s=Image.new('RGB',(sum(i.width for i in ims),ims[0].height)); x=0
for i in ims: s.paste(i,(x,0)); x+=i.width
s.save(f'{HERE}/pv/{sys.argv[1]}.jpg',quality=88); print('done',round(time.time()-t0,1))
