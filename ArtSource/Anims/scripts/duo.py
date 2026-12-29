# duo.py GIRLANIM t PLAYERANIM t OUT : the girl next to the player, from outside and through the player's eyes
import sys,bpy,math,pickle,os; from mathutils import Vector,Matrix,Quaternion; import numpy as np
S='/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad'; sys.path.insert(0,S+'/an'); from rig import *
ga,gt,pa,pt,out=sys.argv[1:6]; gt=float(gt); pt=float(pt); views=eval(sys.argv[6]); R=pickle.load(open(S+'/an/girl.pkl','rb')); F=pickle.load(open(S+'/an/fall.pkl','rb')); pl=R['places'][ga if ga in R['places'] else 'A_Girl_Kneel']
bpy.ops.wm.open_mainfile(filepath='/home/user/SecretofGrifinik/ArtSource/Girl/v2/Girl_v2.blend'); D=bpy.data; g=[o for o in D.objects if o.type=='MESH' and o.name.startswith('SKM_Girl_v2')][0]; ag=D.objects['root']
for o in list(D.objects):
    if o not in (g,ag): D.objects.remove(o)
g.name='G'; ag.name='AG'
with D.libraries.load(S+'/ch/fpt_Scientist.blend') as (a,b): b.objects=[n for n in a.objects if n=='root' or n.startswith('SKM_Scientist')]
p=[o for o in b.objects if o.type=='MESH'][0]; ap=[o for o in b.objects if o.type=='ARMATURE'][0]
s=bpy.context.scene
for o in (p,ap): s.collection.objects.link(o)
for m in p.modifiers:
    if m.type=='ARMATURE': m.object=ap
for i in D.images:
    if not os.path.isfile(bpy.path.abspath(i.filepath)) and 'Scientist' in i.filepath: i.filepath='/home/user/SecretofGrifinik/ArtSource/Scientist/v2/'+os.path.basename(i.filepath.replace('\\','/'))
Sg=Matrix.Diagonal((1,-1,1,1))
def mu(p,q): return Matrix.Translation([float(x) for x in p])@Quaternion((float(q[3]),float(q[0]),float(q[1]),float(q[2]))).normalized().to_matrix().to_4x4()
def pose(ARM,r):
    ARM.data.pose_position='POSE'; AW=ARM.matrix_world.copy(); M={}; k=1 if (AW@ARM.data.bones['head'].head_local).z>10 else .01; order=[n for n in SK.order if n in ARM.data.bones]
    for b in order:
        d=Sg@(mu(r['pos'][b],r['rot'][b])@mu(SK.W[b][1],SK.W[b][0]).inverted())@Sg; d.translation*=k; M[b]=AW.inverted()@d@AW@ARM.data.bones[b].matrix_local
    for b in order:
        pb=ARM.pose.bones[b]; q=pb.parent; rest=ARM.data.bones[b].matrix_local
        pb.matrix_basis=(q.bone.matrix_local.inverted()@rest).inverted()@M[q.name].inverted()@M[b] if q and q.name in M else rest.inverted()@M[b]
    return k
rg=min(R[ga],key=lambda r:abs(r['t']-gt)); rp=min(F[pa],key=lambda r:abs(r['t']-pt)); kg=pose(ag,rg); kp=pose(ap,rp); print('units',kg,kp)
X=Sg@mu(pl['o'],pl['q'])@Matrix.Scale(float(os.environ.get("GS",".865"))/kg,4)@Sg
for o in ([ag] if g.parent==ag else [ag,g]): o.matrix_world=X@o.matrix_world
if kp!=1:
    for o in ([ap] if p.parent==ap else [ap,p]): o.matrix_world=Matrix.Scale(1/kp,4)@o.matrix_world
W,H=480,360; s.render.engine='CYCLES'; s.cycles.samples=8; s.cycles.use_denoising=True; s.cycles.max_bounces=3; s.render.use_persistent_data=True; s.render.resolution_x,s.render.resolution_y=W,H; s.render.resolution_percentage=100; s.render.threads_mode='FIXED'; s.render.threads=int(os.environ.get('TH','2')); s.render.image_settings.file_format='PNG'
w=D.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.6,.68,1); w.node_tree.nodes['Background'].inputs[1].default_value=.7
bpy.ops.mesh.primitive_plane_add(size=1200); l=D.lights.new('a','AREA'); l.energy=9e5; l.size=200; o=D.objects.new('a',l); o.location=(150,-150,330); o.rotation_euler=(Vector((0,0,60))-o.location).to_track_quat('-Z','Y').to_euler(); s.collection.objects.link(o)
cam=D.cameras.new('c'); co=D.objects.new('c',cam); s.collection.objects.link(co); s.camera=co; cam.clip_start=3; cam.clip_end=5000; cam.lens_unit='FOV'
def cor(p): return Vector((float(p[0]),-float(p[1]),float(p[2])))
from PIL import Image; ims=[]
for v in views:
    if v[0]=='eye':
        a,b=math.radians(v[1]),math.radians(v[2]); d=A([-math.sin(a)*math.cos(b),math.cos(a)*math.cos(b),math.sin(b)]); f_=A([d[0],d[1],0])/max(1e-6,math.hypot(d[0],d[1])); eye=rp['pos']['head']+A([0,0,v[4] if len(v)>4 else 7.])+d*(v[3] if len(v)>3 else 9); cam.angle=math.radians(90)
        co.location=cor(eye); co.rotation_euler=(cor(eye+d)-cor(eye)).to_track_quat('-Z','Y').to_euler()
    else:
        az,el,dist,c=v[1:5]; c=cor(c); a,b=math.radians(az),math.radians(el); co.location=c+Vector((math.cos(a)*math.cos(b),math.sin(a)*math.cos(b),math.sin(b)))*dist; co.rotation_euler=(c-co.location).to_track_quat('-Z','Y').to_euler(); cam.angle=math.radians(32)
    fn=out+'_x.png'; s.render.filepath=fn; bpy.ops.render.render(write_still=True); ims.append(Image.open(fn).convert('RGB').copy())
sh=Image.new('RGB',(W*len(ims),H))
for i,im in enumerate(ims): sh.paste(im,(i*W,0))
sh.save(out+'.jpg',quality=88)
