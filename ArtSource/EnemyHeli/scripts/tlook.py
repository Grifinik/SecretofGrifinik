# hlook.py out.jpg views [WxH] : picture of the helicopter. TEX=1 uses the painted textures, else flat class colours. AIR=1 flying over nothing with turning rotor
import bpy,sys,math,os,numpy as np; from mathutils import Vector; from PIL import Image
D=bpy.data; bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; out=sys.argv[1]; views=sys.argv[2].split(','); W,H=[int(v) for v in (sys.argv[3] if len(sys.argv)>3 else '900x600').split('x')]; TEX=os.environ.get('TEX'); AIR=os.environ.get('AIR'); NAME=os.environ.get('NAME','EnemyTransport')
z=np.load('work/low_t.npz' if TEX else 'work/geo_t.npz'); v,f,n,c,g=z['v'],z['f'],z['n'],z['c'],z['g']; gn=[str(x) for x in z['gn']]
k_=np.ones(len(f),bool)
if os.environ.get('ROPES')!='1': k_=g!=gn.index('ROPE')
f,n,c,g=f[k_],n[k_],c[k_],g[k_]; me=D.meshes.new('h'); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.astype(np.float32).ravel()); me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,len(f)*3,3,dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth(); me.normals_split_custom_set(n.reshape(-1,3).tolist()); ob=D.objects.new('h',me); S.collection.objects.link(ob)
def mt(name,col,ro,me_,em=0):
    m=D.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=ro; b.inputs['Metallic'].default_value=me_
    if em: b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=em
    return m
if TEX:
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',z['uv'][k_].astype(np.float32).ravel()); m=D.materials.new('t'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; L=nt.links.new
    def tex(k,cs): q=nt.nodes.new('ShaderNodeTexImage'); q.image=D.images.load(os.path.abspath(f'final/{NAME}_{k}.png')); q.image.colorspace_settings.name='sRGB' if cs else 'Non-Color'; return q.outputs[0]
    L(tex('BaseColor',1),b.inputs['Base Color']); L(tex('Roughness',0),b.inputs['Roughness']); L(tex('Metallic',0),b.inputs['Metallic']); L(tex('Emissive',1),b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=2.2; nm=nt.nodes.new('ShaderNodeNormalMap'); L(tex('Normal',0),nm.inputs['Color']); L(nm.outputs[0],b.inputs['Normal']); me.materials.append(m)
else:
    for a in [('PUR',(.05,.016,.11),.42,.2),('BLK',(.014,.013,.016),.55,0),('MET',(.12,.12,.13),.35,.9),('GLW',(1,.45,.02),.3,0,2),('RUB',(.012,.012,.012),.85,0),('GLS',(.34,.17,.025),.10,1)]: me.materials.append(mt(*a))
    me.polygons.foreach_set('material_index',c.astype(np.int32))
gm=D.meshes.new('g'); gm.from_pydata([(-20000,-20000,0),(20000,-20000,0),(20000,20000,0),(-20000,20000,0)],[],[(0,1,2,3)]); go=D.objects.new('g',gm); S.collection.objects.link(go); gmt=mt('gm',(.10,.10,.105),.88,0); gm.materials.append(gmt); nt=gmt.node_tree; tc=nt.nodes.new('ShaderNodeTexCoord'); ns=[]
for sc_,det in((.0016,6),(.02,8),(.35,4)): nn=nt.nodes.new('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value=sc_; nn.inputs['Detail'].default_value=det; nt.links.new(tc.outputs['Object'],nn.inputs['Vector']); ns.append(nn.outputs[0])
def ma(op,a_,b_): x_=nt.nodes.new('ShaderNodeMath'); x_.operation=op; [nt.links.new(v_,x_.inputs[i_]) if hasattr(v_,'node') else setattr(x_.inputs[i_],'default_value',v_) for i_,v_ in enumerate((a_,b_))]; return x_.outputs[0]
ad=ma('ADD',ma('ADD',ma('MULTIPLY',ns[0],.6),ma('MULTIPLY',ns[1],.35)),ma('MULTIPLY',ns[2],.25)); cr_=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(ad,cr_.inputs[0]); cr_.color_ramp.elements[0].position=.42; cr_.color_ramp.elements[0].color=(.045,.046,.050,1); cr_.color_ramp.elements[1].position=.80; cr_.color_ramp.elements[1].color=(.135,.133,.130,1); nt.links.new(cr_.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
GZ=float(os.environ.get('GZ',0)); go.location.z=GZ
w=D.worlds.new('W'); S.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']; tc=nt.nodes.new('ShaderNodeTexCoord'); sx=nt.nodes.new('ShaderNodeSeparateXYZ'); cr=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'],sx.inputs[0]); nt.links.new(sx.outputs[2],cr.inputs[0]); nt.links.new(cr.outputs[0],bg.inputs[0]); e=cr.color_ramp.elements; e[0].position=0; e[0].color=(.33,.36,.42,1); e[1].position=.55; e[1].color=(.13,.17,.25,1); q=e.new(.12); q.color=(.42,.44,.48,1); bg.inputs[1].default_value=.75
def area(loc,tgt,size,p,col=(1,1,1)): l=D.lights.new('L','AREA'); l.size=size; l.energy=p; l.color=col; o=D.objects.new('L',l); S.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
S.render.engine='CYCLES'; S.cycles.samples=int(os.environ.get('SPP',14)); S.cycles.use_denoising=True; S.cycles.max_bounces=4; S.render.threads_mode='FIXED'; S.render.threads=int(os.environ.get('THR',4)); S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.render.use_persistent_data=True
cam=D.objects.new('C',D.cameras.new('C')); S.collection.objects.link(cam); S.camera=cam; cam.data.clip_end=99999; cam.data.clip_start=5; sun=D.lights.new('S','SUN'); sun.energy=4.2; sun.angle=.05; sun.color=(1,.93,.84); so_=D.objects.new('S',sun); S.collection.objects.link(so_)
MEN=os.environ.get('MEN')
if MEN:
    sys.path.insert(0,os.path.abspath('..')); os.chdir('..'); from posing import skin; import pickle; zz=np.load('game/work/low.npz'); vv=skin(zz['v'].astype(float),zz['w'].astype(float),[str(x) for x in zz['bones']],pickle.load(open('work/calm.pkl','rb'))); os.chdir('air'); m2=D.meshes.new('e'); ff=zz['f']; m2.vertices.add(len(vv)); m2.vertices.foreach_set('co',vv.astype(np.float32).ravel()); m2.loops.add(len(ff)*3); m2.loops.foreach_set('vertex_index',ff.astype(np.int32).ravel()); m2.polygons.add(len(ff)); m2.polygons.foreach_set('loop_start',np.arange(0,len(ff)*3,3,dtype=np.int32)); m2.update(calc_edges=True); m2.shade_smooth(); m2.uv_layers.new(name='UVMap').data.foreach_set('uv',zz['uv'].astype(np.float32).ravel())
    e2=mt('en',(1,1,1),.5,0); nt=e2.node_tree; b=nt.nodes['Principled BSDF']
    for k_,cs,inp in(('BaseColor',1,'Base Color'),('Roughness',0,'Roughness'),('Metallic',0,'Metallic'),('Emissive',1,'Emission Color')): qn=nt.nodes.new('ShaderNodeTexImage'); qn.image=D.images.load(os.path.abspath(f'../game/final/Enemy_{k_}.png')); qn.image.colorspace_settings.name='sRGB' if cs else 'Non-Color'; nt.links.new(qn.outputs[0],b.inputs[inp])
    b.inputs['Emission Strength'].default_value=1.5; m2.materials.append(e2)
    PS={'calm':m2}
    def pose(p):
        if p not in PS: os.chdir('..'); w_=skin(zz['v'].astype(float),zz['w'].astype(float),[str(x) for x in zz['bones']],pickle.load(open(f'work/{p}.pkl','rb'))); os.chdir('air'); m3=m2.copy(); m3.vertices.foreach_set('co',w_.astype(np.float32).ravel()); m3.update(); PS[p]=m3
        return PS[p]
    MN=[('calm',470,265,0,112)] if MEN=='1' else [('rope',104,191.5,-75,0),('rope',210,191.5,-395,8),('rope',104,-191.5,-240,180),('calm',150,88,111.5,175),('calm',330,-60,GZ,75),('calm',20,420,GZ,-20)]
    for p,x_,y_,z_,rz in MN:
        o2=D.objects.new('e',pose(p)); r_=math.radians(rz); 
        if p=='rope': x_,y_=x_-(3*math.cos(r_)+31*math.sin(r_)),y_-(3*math.sin(r_)-31*math.cos(r_))
        o2.location=(x_,y_,z_); o2.rotation_euler=(0,0,r_); S.collection.objects.link(o2)
for y_ in(-40,40): area((60,y_,300),(60,y_*2.2,110),70,9e5,(1,.80,.50)) if not os.environ.get('NOIN') else None
K=[area((0,0,1),(0,0,0),s_,1) for s_ in(900,700,900)]
# name: target, distance, azimuth (0 = in front of the nose, + = its left side), height angle, lens
VW={'rope':((-50,40,5),3150,47,-4,54),'climb':((150,190,-60),1250,62,-10,52),'hero':((-90,0,265),3200,36,4,66),'side':((-270,0,290),4100,90,3,70),'back':((-250,0,280),3600,146,12,62),'front':((60,0,270),3300,3,3,70),'door':((120,60,215),1150,70,5,52),'nose':((520,0,200),1250,36,4,58),'fly':((-60,0,160),3300,34,-8,58),'tail':((-1080,0,370),1350,122,5,60),'top':((-200,0,260),4300,50,58,66)}
ims=[]
for k in views:
    c_,d,az,el,ln=VW[k]; c_=Vector(c_); a,e_=math.radians(az),math.radians(el); di=Vector((math.cos(a)*math.cos(e_),math.sin(a)*math.cos(e_),math.sin(e_))); cam.location=c_+di*d; cam.location.z=max(cam.location.z,GZ+18) if not AIR else cam.location.z; go.hide_render=bool(AIR); cam.data.lens=ln; cam.rotation_euler=(c_-cam.location).to_track_quat('-Z','Y').to_euler()
    for l,(da,de,p,co) in zip(K,((-50,46,1.6e7,(1,.95,.88)),(150,28,5.0e7,(.75,.85,1)),(65,12,1.6e7,(.9,.9,1)))): x,y=a+math.radians(da),math.radians(de); l.location=Vector((c_.x*.3,c_.y,c_.z))+Vector((math.cos(x)*math.cos(y),math.sin(x)*math.cos(y),math.sin(y)))*2200; l.rotation_euler=(Vector((0,0,200))-l.location).to_track_quat('-Z','Y').to_euler(); l.data.energy=p; l.data.color=co
    so_.rotation_euler=(Vector((0,0,0))-Vector((math.cos(a+math.radians(-58))*.75,math.sin(a+math.radians(-58))*.75,.72))).to_track_quat('-Z','Y').to_euler()
    S.render.resolution_x=W; S.render.resolution_y=H; S.render.filepath=out+'_t.png'; bpy.ops.render.render(write_still=True); ims.append(Image.open(out+'_t.png').convert('RGB').copy())
k=min(len(ims),2 if W>H else 3); sh=Image.new('RGB',(W*k,H*((len(ims)+k-1)//k))); [sh.paste(im,(i%k*W,i//k*H)) for i,im in enumerate(ims)]; sh.save(out,quality=92); os.remove(out+'_t.png')
