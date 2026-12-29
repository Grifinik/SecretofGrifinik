# prev.py PKL ANIM NAME(Scientist|Girl|Guard..) MODE(third|fp|both) t,t,t.. OUT [az,el,dist,tz] : contact strips of an animation
import sys,bpy,math,pickle,json,os; from mathutils import Vector,Matrix,Quaternion; import numpy as np
S='/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad'; sys.path.insert(0,S+'/an'); sys.path.insert(0,S+'/ch')
from rig import SK
pk,an,who,mode,ts,out=sys.argv[1:7]; ts=[float(x) for x in ts.split(',')]; view=[float(x) for x in (sys.argv[7] if len(sys.argv)>7 else '-60,12,420,70').split(',')]; W,H=[int(x) for x in (sys.argv[8] if len(sys.argv)>8 else '360x360').split('x')]
rows=pickle.load(open(pk,'rb'))[an]
f={'fp':os.environ.get('FPB',f'{S}/ch/fpt_{who}.blend')}.get(mode, f'/home/user/SecretofGrifinik/ArtSource/{who}/v2/{who}_v2.blend'); bpy.ops.wm.open_mainfile(filepath=f); D=bpy.data
G=[o for o in D.objects if o.type=='MESH' and o.name.startswith(f'SKM_{who}_v2')][0]; ARM=D.objects['root']; ARM.data.pose_position='POSE'
for o in list(D.objects):
    if o not in (G,ARM): D.objects.remove(o)
Sg=Matrix.Diagonal((1,-1,1,1)); AW=ARM.matrix_world.copy(); k=1 if (AW@ARM.data.bones['head'].head_local).z>10 else .01
def mu(p,q): return Matrix.Translation([float(x) for x in p])@Quaternion((float(q[3]),float(q[0]),float(q[1]),float(q[2]))).normalized().to_matrix().to_4x4()
order=[n for n in SK.order if n in ARM.data.bones]
def pose(r):
    M={}
    for b in order:
        d=Sg@(mu(r['pos'][b],r['rot'][b])@mu(SK.W[b][1],SK.W[b][0]).inverted())@Sg; d.translation*=k; M[b]=AW.inverted()@d@AW@ARM.data.bones[b].matrix_local
    for b in order:
        pb=ARM.pose.bones[b]; p=pb.parent
        rest=ARM.data.bones[b].matrix_local
        if p: pb.matrix_basis=(p.bone.matrix_local.inverted()@rest).inverted()@M[p.name].inverted()@M[b] if p.name in M else rest.inverted()@M[b]
        else: pb.matrix_basis=rest.inverted()@M[b]
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=6; s.cycles.use_denoising=True; s.cycles.max_bounces=3; s.render.use_persistent_data=True; s.render.resolution_x,s.render.resolution_y=W,H; s.render.resolution_percentage=100; s.render.threads_mode='FIXED'; s.render.threads=int(os.environ.get('TH','4'))
w=D.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.6,.68,1); w.node_tree.nodes['Background'].inputs[1].default_value=.7
def box(loc,size,col):
    bpy.ops.mesh.primitive_cube_add(size=1,location=[x*k for x in loc]); o=bpy.context.object; o.scale=[x*k for x in size]; m=D.materials.new('m'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*col,1); o.data.materials.append(m); return o
FZ_=float(os.environ.get('FLOORZ','0')); fl=box((0,0,-1+FZ_),(900,900,2),(.32,.32,.33))
for x in range(-300,301,50): box((x,0,.02+FZ_),(1,600,.1),(.2,.2,.2)); box((0,x,.02+FZ_),(600,1,.1),(.2,.2,.2))
if mode=='fp' and not os.environ.get('FLOORZ'): box((0,-260,95),(50,40,190),(.05,.05,.06)); box((120,-300,90),(45,40,180),(.3,.3,.32)); box((0,-420,150),(900,10,300),(.5,.5,.48))   # Grifinik, a soldier, the wall
for b_ in eval(os.environ.get('BOXES','[]')): box(*b_)
GUN=None
if os.environ.get('GUN'):
    GUN=[box((0,0,0),(4,77,6),(.03,.03,.03)),box((0,0,0),(3,5,12),(.1,.1,.1))]; EW=json.load(open('/mnt/project-files/realistic/scripts_v2/pose_elite.json'))['bones']['hand_r']
l=D.lights.new('a','AREA'); l.energy=9e5*k*k; l.size=200*k; o=D.objects.new('a',l); o.location=(150*k,-150*k,330*k); o.rotation_euler=(Vector((0,0,60*k))-o.location).to_track_quat('-Z','Y').to_euler(); s.collection.objects.link(o)
cam=D.cameras.new('c'); co=D.objects.new('c',cam); s.collection.objects.link(co); s.camera=co; cam.clip_start=3*k; cam.clip_end=5000*k
def cor(p): return Vector((float(p[0]),-float(p[1]),float(p[2])))*k
from PIL import Image,ImageDraw; ims=[]
exec(open(S+'/an/look.txt').read()) if os.path.exists(S+'/an/look.txt') else None
for t in ts:
    r=min(rows,key=lambda r:abs(r['t']-t)); pose(r); bpy.context.view_layer.update()
    if GUN:
        X=mu(r['pos']['hand_r'],r['rot']['hand_r'])@mu(EW[:3],EW[3:]).inverted()
        for g_,c_ in zip(GUN,((-15.2,35.5,147),(-15.2,17.2,140))): g_.matrix_world=Matrix.Scale(k,4)@Sg@X@Matrix.Translation(c_)@Sg@Matrix.Diagonal((*[a_ for a_ in ((4,77,6) if g_ is GUN[0] else (3,5,12))],1))
    if mode=='fp':
        from rig import qr
        import numpy as np
        hq=r['rot']['head']; h=r['pos']['head']; yaw,pit=LOOK(an,r['t']) if 'LOOK' in globals() else (0,-25)
        a,b=math.radians(yaw),math.radians(pit); d=np.array([-math.sin(a)*math.cos(b),math.cos(a)*math.cos(b),math.sin(b)]); fl_=np.array([d[0],d[1],0])/max(1e-6,math.hypot(d[0],d[1]))
        eye=h+np.array([0,0,1.])*7+d*9; co.location=cor(eye); dv=cor(eye+d)-cor(eye); co.rotation_euler=dv.to_track_quat('-Z','Y').to_euler(); cam.lens_unit='FOV'; cam.angle=math.radians(90)
    else:
        az,el,dist,tz=view; c=cor((float(os.environ.get('CX','0')),float(os.environ.get('CY','-20')),tz)); a,b=math.radians(az),math.radians(el); co.location=c+Vector((math.cos(a)*math.cos(b),math.sin(a)*math.cos(b),math.sin(b)))*dist*k; co.rotation_euler=(c-co.location).to_track_quat('-Z','Y').to_euler(); cam.lens_unit='FOV'; cam.angle=math.radians(32)
    fn=f'{out}_{t:.2f}.png'; s.render.filepath=fn; s.render.image_settings.file_format='PNG'; bpy.ops.render.render(write_still=True); im=Image.open(fn).convert('RGB'); ImageDraw.Draw(im).text((6,4),f'{an} {t:.2f}',fill=(255,60,0)); ims.append(im); os.remove(fn)
c=min(len(ims),6 if W<420 else 4); R=(len(ims)+c-1)//c; sh=Image.new('RGB',(W*c,H*R))
for i,im in enumerate(ims): sh.paste(im,((i%c)*W,(i//c)*H))
sh.save(out+'.jpg',quality=88)
