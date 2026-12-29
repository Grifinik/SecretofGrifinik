# scene.py OUT WxH "[(t,view),...]" : guard, you and the pistol. view: ('eye',yaw,pitch) or ('cam',az,el,dist,(x,y,z)) in your body space
import json,sys,bpy,math,pickle,os; from mathutils import Vector,Matrix,Quaternion; import numpy as np
S='/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad'; sys.path.insert(0,S+'/an'); from rig import *
out,wh,views=sys.argv[1:4]; out=os.path.abspath(out); views=eval(views); W,H=[int(x) for x in wh.split('x')]; P=pickle.load(open(S+'/an/handover.pkl','rb')); RP='/home/user/SecretofGrifinik/ArtSource'
bpy.ops.wm.open_mainfile(filepath=RP+'/Villain/v2/Villain_v2.blend'); D=bpy.data; g=[o for o in D.objects if o.type=='MESH' and o.name.startswith('SKM_Villain_v2')][0]; ag=D.objects['root']
for o in list(D.objects):
    if o not in (g,ag): D.objects.remove(o)
g.name='G'; ag.name='AG'
with D.libraries.load(S+'/ch/fpt_Scientist.blend') as (a,b): b.objects=[n for n in a.objects if n=='root' or n.startswith('SKM_Scientist')]
p=[o for o in b.objects if o.type=='MESH'][0]; ap=[o for o in b.objects if o.type=='ARMATURE'][0]; s=bpy.context.scene
for o in (p,ap): s.collection.objects.link(o)
for m in p.modifiers:
    if m.type=='ARMATURE': m.object=ap
for i in D.images:
    if not os.path.isfile(bpy.path.abspath(i.filepath)) and 'Scientist' in i.filepath: i.filepath=RP+'/Scientist/v2/'+os.path.basename(i.filepath.replace('\\','/'))
bpy.ops.import_scene.fbx(filepath=RP+'/Items/SM_Pistol_Guard.fbx'); gun=[o for o in D.objects if o.name.startswith('SM_Pistol')][0]; gun.rotation_mode='QUATERNION'
Sg=Matrix.Diagonal((1,-1,1,1))
def mu(p,q): return Matrix.Translation([float(x) for x in p])@Quaternion((float(q[3]),float(q[0]),float(q[1]),float(q[2]))).normalized().to_matrix().to_4x4()
def pose(ARM,r):
    ARM.data.pose_position='POSE'; AW=ARM['w0'] if 'w0' in ARM else None; AW=Matrix([AW[i*4:i*4+4] for i in range(4)]) if AW else ARM.matrix_world.copy(); ARM['w0']=[x for q in AW for x in q]; M={}; k=1 if (AW@ARM.data.bones['head'].head_local).z>10 else .01; order=[n for n in SK.order if n in ARM.data.bones]
    for b in order:
        d=Sg@(mu(r['pos'][b],r['rot'][b])@mu(SK.W[b][1],SK.W[b][0]).inverted())@Sg; d.translation*=k; M[b]=AW.inverted()@d@AW@ARM.data.bones[b].matrix_local
    for b in order:
        pb=ARM.pose.bones[b]; q=pb.parent; rest=ARM.data.bones[b].matrix_local
        pb.matrix_basis=(q.bone.matrix_local.inverted()@rest).inverted()@M[q.name].inverted()@M[b] if q and q.name in M else rest.inverted()@M[b]
    return k
o_,q_=P['place']; X0=mu(o_,q_).inverted()
def put(k,o,m,X):
    base=o.get('b0'); base=Matrix([base[i*4:i*4+4] for i in range(4)]) if base else o.matrix_world.copy(); o['b0']=[x for q in base for x in q]; o.matrix_world=X@base
kg=pose(ag,P['guard'][0]); kp=pose(ap,P['you'][0]); XG=Sg@X0@Matrix.Scale(1/kg,4)@Sg
for o in ([ag] if g.parent==ag else [ag,g]): put(kg,o,g,XG)
if kp!=1:
    for o in ([ap] if p.parent==ap else [ap,p]): put(kp,o,p,Matrix.Scale(1/kp,4))
print('units',kg,kp)
s.render.engine='CYCLES'; s.cycles.samples=8; s.cycles.use_denoising=True; s.cycles.max_bounces=3; s.render.use_persistent_data=True; s.render.resolution_x,s.render.resolution_y=W,H; s.render.resolution_percentage=100; s.render.threads_mode='FIXED'; s.render.threads=int(os.environ.get('TH','2')); s.render.image_settings.file_format='PNG'
w=D.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.6,.68,1); w.node_tree.nodes['Background'].inputs[1].default_value=.8
def box(loc,size,col):
    bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.matrix_world=Sg@X0@Matrix.Translation(loc)@Matrix.Diagonal((*size,1))@Sg; m=D.materials.new('m'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*col,1); o.data.materials.append(m)
box((0,50,-1),(900,900,2),(.30,.30,.32)); EW=json.load(open('/mnt/project-files/realistic/scripts_v2/pose_elite.json'))['bones']['hand_r']; RB=[]
for sz,c_ in (((4,77,6),(-15.2,35.5,147)),((3,5,12),(-15.2,17.2,140))):
    bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.rotation_mode='QUATERNION'; m=D.materials.new('r'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.03,.03,.03,1); o.data.materials.append(m); RB.append((o,c_,sz))
l=D.lights.new('a','AREA'); l.energy=7e5; l.size=200; o=D.objects.new('a',l); o.matrix_world=Sg@X0@Matrix.Translation((60,170,290)); s.collection.objects.link(o); c0=Sg@X0@Vector((20,30,40)); o.rotation_euler=(c0-o.matrix_world.translation).to_track_quat('-Z','Y').to_euler()
cam=D.cameras.new('c'); co=D.objects.new('c',cam); s.collection.objects.link(co); s.camera=co; cam.clip_start=3; cam.clip_end=5000; cam.lens_unit='FOV'
def cor(p): return Vector((float(p[0]),-float(p[1]),float(p[2])))
from PIL import Image,ImageDraw; ims=[]
for t,v in views:
    i=min(range(len(P['you'])),key=lambda i:abs(P['you'][i]['t']-t)); r=P['you'][i]; pose(ap,r); pose(ag,P['guard'][i]); gr=P['guard'][i]; XR=mu(gr['pos']['hand_r'],gr['rot']['hand_r'])@mu(EW[:3],EW[3:]).inverted()
    for o,c_,sz in RB: o.matrix_world=Sg@X0@XR@Matrix.Translation(c_)@Matrix.Diagonal((*sz,1))@Sg
    gun.hide_render=not (.95<=t<3.62); gp,gq=P['gun'][i]; gun.matrix_world=Sg@mu(gp,gq)@Sg@Matrix.Identity(4); bpy.context.view_layer.update()
    if v[0]=='eye':
        from scipy.interpolate import PchipInterpolator
        if len(v)<3: V_=A(P['view']); q=PchipInterpolator(V_[:,0],V_[:,1:])(t); v=('eye',q[0],q[1],v[1] if len(v)>1 else 90)
        a,b=math.radians(v[1]),math.radians(v[2]); d=A([-math.sin(a)*math.cos(b),math.cos(a)*math.cos(b),math.sin(b)]); eye=r['pos']['head']+A([0,0,7.])+d*9; cam.angle=math.radians(v[3] if len(v)>3 else 90); co.location=cor(eye); co.rotation_euler=(cor(eye+d)-cor(eye)).to_track_quat('-Z','Y').to_euler()
    else:
        az,el,dist,c=v[1:5]; c=cor(c); a,b=math.radians(az),math.radians(el); co.location=c+Vector((math.cos(a)*math.cos(b),math.sin(a)*math.cos(b),math.sin(b)))*dist; co.rotation_euler=(c-co.location).to_track_quat('-Z','Y').to_euler(); cam.angle=math.radians(32)
    fn=out+'_x.png'; s.render.filepath=fn; bpy.ops.render.render(write_still=True); im=Image.open(fn).convert('RGB').copy(); ImageDraw.Draw(im).text((6,4),f'{t:.2f} {v[0]}',fill=(255,60,0)); ims.append(im)
c=min(4,len(ims)); R=(len(ims)+c-1)//c; sh=Image.new('RGB',(W*c,H*R))
for i,im in enumerate(ims): sh.paste(im,((i%c)*W,(i//c)*H))
sh.save(out+'.jpg',quality=88)
