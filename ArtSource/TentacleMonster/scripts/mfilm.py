# mfilm.py part parts [only] : film of the animations, frames -> work/film/
import bpy,sys,math,os; from manim import *; from mathutils import Vector; from PIL import Image
PZ=lambda p:(lambda n,f:[q[1] for q in LIST if q[0]==n][0](float(f)))(*p.split('@')) if '@' in p else POSES(p)
z=np.load('work/low.npz'); W_,H_=848,480; bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data; S_=bpy.context.scene; F=z['f']; me=D.meshes.new('m'); v0=z['v'].astype(float); me.vertices.add(len(v0)); me.vertices.foreach_set('co',z['v'].ravel()); me.loops.add(len(F)*3); me.loops.foreach_set('vertex_index',F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,len(F)*3,3,dtype=np.int32)); me.update(calc_edges=True); me.uv_layers.new(name='UVMap').data.foreach_set('uv',z['uv'].ravel()); me.shade_smooth(); o=D.objects.new('m',me); S_.collection.objects.link(o)
def mt(n,c,r): m=D.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; return m,b
m,b=mt('m',(1,1,1),.5); nt=m.node_tree; L=nt.links.new
if os.environ.get('CLAY')!='1':
    def tex(k,cs): q=nt.nodes.new('ShaderNodeTexImage'); q.image=D.images.load(os.path.abspath(f'final/TentacleMonster_{k}.png')); q.image.colorspace_settings.name='sRGB' if cs else 'Non-Color'; return q.outputs[0]
    L(tex('BaseColor',1),b.inputs['Base Color']); L(tex('Roughness',0),b.inputs['Roughness']); L(tex('Emissive',1),b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=6; nm=nt.nodes.new('ShaderNodeNormalMap'); L(tex('Normal',0),nm.inputs['Color']); L(nm.outputs[0],b.inputs['Normal'])
me.materials.append(m); gm=D.meshes.new('g'); gm.from_pydata([(-4000,-4000,0),(4000,-4000,0),(4000,4000,0),(-4000,4000,0)],[],[(0,1,2,3)]); gm.materials.append(mt('g',(.10,.10,.11),.8)[0]); S_.collection.objects.link(D.objects.new('g',gm))
w=D.worlds.new('W'); S_.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.30,.34,.40,1); w.node_tree.nodes['Background'].inputs[1].default_value=.42; S_.render.engine='CYCLES'; S_.cycles.samples=int(os.environ.get('SPP',12)); S_.cycles.use_denoising=True; S_.cycles.max_bounces=3; S_.render.threads_mode='FIXED'; S_.render.threads=int(os.environ.get('THR',4)); S_.view_settings.view_transform='AgX'; S_.view_settings.look='AgX - Medium High Contrast'; S_.render.use_persistent_data=True; S_.view_settings.exposure=.5

g=D.materials['g'].node_tree; gb=g.nodes['Principled BSDF']; tc=g.nodes.new('ShaderNodeTexCoord'); mp=g.nodes.new('ShaderNodeMapping'); g.links.new(tc.outputs['Object'],mp.inputs[0])      # old road: rough asphalt, cracks, wet spots
def nz(sc,d): q=g.nodes.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=sc; q.inputs['Detail'].default_value=d; g.links.new(mp.outputs[0],q.inputs['Vector']); return q.outputs[0]
def ramp(i,a,b,ca,cb): q=g.nodes.new('ShaderNodeValToRGB'); q.color_ramp.elements[0].position=a; q.color_ramp.elements[1].position=b; q.color_ramp.elements[0].color=(*ca,1); q.color_ramp.elements[1].color=(*cb,1); g.links.new(i,q.inputs[0]); return q.outputs[0]
def mix(f,a,b): q=g.nodes.new('ShaderNodeMix'); q.data_type='RGBA'; q.blend_type='MULTIPLY'; q.inputs[0].default_value=f; g.links.new(a,q.inputs[6]); g.links.new(b,q.inputs[7]); return q.outputs[2]
vo=g.nodes.new('ShaderNodeTexVoronoi'); vo.feature='DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value=.0042; g.links.new(mp.outputs[0],vo.inputs['Vector']); cr=ramp(vo.outputs[0],.002,.009,(.12,.12,.12),(1,1,1)); big=ramp(nz(.006,4),.35,.65,(.014,.0145,.016),(.05,.049,.048)); fine=ramp(nz(.25,2),.3,.7,(.55,.55,.55),(1.25,1.25,1.25)); g.links.new(mix(1,mix(1,big,fine),cr),gb.inputs['Base Color']); g.links.new(ramp(nz(.006,4),.36,.5,(.16,.16,.16),(.8,.8,.8)),gb.inputs['Roughness'])
cam=D.objects.new('C',D.cameras.new('C')); S_.collection.objects.link(cam); S_.camera=cam; cam.data.clip_end=9999
def li(size): l=D.lights.new('l','AREA'); l.size=size; q=D.objects.new('l',l); S_.collection.objects.link(q); return q
LI=[li(260),li(200),li(200)]; sph=lambda a,e:Vector((math.sin(math.radians(a))*math.cos(math.radians(e)),-math.cos(math.radians(a))*math.cos(math.radians(e)),math.sin(math.radians(e))))
# clip: animation, frames, angle from..to, height, distance, lens, middle, ground speed
CL=[('Idle',range(0,60),-48,-30,5,1180,58,(0,0,185),0),('Walk',range(0,80),-28,-62,3,1180,52,(0,0,165),150),('Threat',range(4,80),14,-6,-1,1360,38,(0,0,290),0),('Strike',range(2,50),-58,-58,4,1420,52,(0,-150,190),0),('Hurt',range(0,42),-26,-20,4,1180,55,(0,0,175),0),('Run',range(0,60),-22,-75,2,1250,48,(0,-40,170),600),('Run',range(0,32),8,2,-2,1150,46,(0,-60,170),600)]
fr=[(c,i,n) for c,q in enumerate(CL) for n,i in enumerate(q[1])]; part,parts=int(sys.argv[1]),int(sys.argv[2]); os.makedirs('work/film',exist_ok=True); S_.render.resolution_x=W_; S_.render.resolution_y=H_; only=sys.argv[3].split(',') if len(sys.argv)>3 else None
for j,(c,i,n) in enumerate(fr):
    out=os.path.abspath(f'work/film/{j:04d}.png')
    if (str(j) not in only) if only else (j%parts!=part): continue
    nm_,q,a0,a1,el,d,ln,c_,v=CL[c]; fn,N=[(x[1],x[2]) for x in LIST if x[0]==nm_][0]; vv=skin(v0,z['w'].astype(float),fn(i%N if v or nm_=='Idle' else i)); me.vertices.foreach_set('co',vv.astype(np.float32).ravel()); me.update(); u=n/(len(q)-1); az=a0+(a1-a0)*u; c_=Vector(c_); cam.location=c_+sph(az,el)*d; cam.location.z=max(cam.location.z,45); cam.data.lens=ln; cam.rotation_euler=(c_-cam.location).to_track_quat('-Z','Y').to_euler(); mp.inputs['Location'].default_value=(0,-v*n/30+c*777,0)
    for l,a,e_,pw in((LI[0],a0-50,42,7e6),(LI[1],a0+140,35,1.1e7),(LI[2],a0-150,16,6e6)): l.location=c_+sph(a,e_)*800; l.rotation_euler=(c_-l.location).to_track_quat('-Z','Y').to_euler(); l.data.energy=pw
    S_.render.filepath=out; bpy.ops.render.render(write_still=True)
print('frames',len(fr))
