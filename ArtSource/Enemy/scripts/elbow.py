# elbow.py out.jpg : left arm close, aim pose, faces seen from behind are see-through (bright green shows through holes)
import os; EL_=bool(os.environ.get('ELITE')); GD='game_elite' if EL_ else 'game'; NM='EnemyElite' if EL_ else 'Enemy'
import bpy,sys,math,pickle; from view import *; from PIL import Image; from posing import skin
z=np.load(os.environ.get('LOW',GD+'/work/low.npz')); Rr=pickle.load(open('work/aim.pkl','rb')); nm_=[str(x) for x in z['bones']]; v=skin(z['v'].astype(float),z['w'].astype(float),nm_,Rr); f=z['f']
o=mesh('enemy',v,f); o.data.uv_layers.new(name='UVMap').data.foreach_set('uv',z['uv'].astype(np.float32).ravel()); m=D.materials.new('m'); m.use_nodes=True; nt=m.node_tree; b_=nt.nodes['Principled BSDF']; L=nt.links.new
q=nt.nodes.new('ShaderNodeTexImage'); q.image=D.images.load(os.path.abspath(f'{GD}/final/{NM}_BaseColor.png')); L(q.outputs[0],b_.inputs['Base Color'])
if os.environ.get('CULL','1')=='1': g=nt.nodes.new('ShaderNodeNewGeometry'); mx=nt.nodes.new('ShaderNodeMixShader'); e=nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(0,1,0,1); L(g.outputs['Backfacing'],mx.inputs[0]); L(b_.outputs[0],mx.inputs[1]); L(e.outputs[0],mx.inputs[2]); L(mx.outputs[0],nt.nodes['Material Output'].inputs[0])
o.data.materials.append(m); el=Rr['lowerarm_l'][2]*np.array([1,-1,1.]); print('elbow',el); ims=[]
S_=S; w=D.worlds.new('W'); S_.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); S_.render.engine='CYCLES'; S_.cycles.use_denoising=True; cam=D.objects.new('C',D.cameras.new('C')); S_.collection.objects.link(cam); S_.camera=cam; cam.data.clip_end=9999; l=D.lights.new('s','SUN'); l.energy=2; lo=D.objects.new('s',l); lo.rotation_euler=(.8,0,1); S_.collection.objects.link(lo)
def sph(az,el): a,e=math.radians(az),math.radians(el); return Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
S_.render.resolution_x=620; S_.render.resolution_y=620; S_.cycles.samples=8; S_.render.threads_mode='FIXED'; S_.render.threads=int(os.environ.get('THR',2))
VS=((60,5),(100,5),(20,20),(60,-40),(140,10),(70,45)) if not os.environ.get('NEAR') else ((60,-10),(100,-30),(60,-70),(140,-25),(0,-45),(-40,-30))
for az,el_ in VS:
    c_=Vector(tuple(el)); cam.location=c_+sph(az,el_)*(170 if not os.environ.get('NEAR') else 90); cam.data.lens=90; cam.rotation_euler=(c_-cam.location).to_track_quat('-Z','Y').to_euler(); S_.render.filepath='/tmp/elb.png' if 0 else os.path.abspath('work/elb_t.png'); bpy.ops.render.render(write_still=True); ims.append(Image.open('work/elb_t.png').convert('RGB'))
W=Image.new('RGB',(1860,1240)); [W.paste(x,(620*(i%3),620*(i//3))) for i,x in enumerate(ims)]; W.save(sys.argv[1],quality=90)
