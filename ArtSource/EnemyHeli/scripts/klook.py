# hlook.py out.jpg views [WxH] : picture of the helicopter. TEX=1 uses the painted textures, else flat class colours. AIR=1 flying over nothing with turning rotor
import bpy,sys,math,os,numpy as np; from mathutils import Vector; from PIL import Image
D=bpy.data; bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; out=sys.argv[1]; views=sys.argv[2].split(','); W,H=[int(v) for v in (sys.argv[3] if len(sys.argv)>3 else '900x600').split('x')]; TEX=os.environ.get('TEX'); AIR=os.environ.get('AIR'); NAME=os.environ.get('NAME','EnemyTruck')
z=np.load('work/low_k.npz' if TEX else 'work/geo_k.npz'); v,f,n,c,g=z['v'],z['f'],z['n'],z['c'],z['g']; gn=[str(x) for x in z['gn']]
k_=np.ones(len(f),bool); OPEN=float(os.environ.get('OPEN',0)); YAW=float(os.environ.get('YAW',0)); PIT=float(os.environ.get('PIT',0)); STE=float(os.environ.get('STEER',0))
def Rz(d,o): a=math.radians(d); return lambda p:(p-o)@np.array([[math.cos(a),math.sin(a),0],[-math.sin(a),math.cos(a),0],[0,0,1]])+o
def Ry(d,o): a=math.radians(d); return lambda p:(p-o)@np.array([[math.cos(a),0,-math.sin(a)],[0,1,0],[math.sin(a),0,math.cos(a)]])+o
OBS=[]
def add(sel,fns,nm):
    ff,nn,cc=f[sel],n[sel],c[sel]; u,inv=np.unique(ff,return_inverse=True); vv,n2=v[u].copy(),nn.reshape(-1,3).copy()
    for fn in fns: z0=fn(np.zeros((1,3))); vv=fn(vv); n2=fn(n2)-z0
    me=D.meshes.new(nm); me.vertices.add(len(vv)); me.vertices.foreach_set('co',vv.astype(np.float32).ravel()); me.loops.add(len(ff)*3); me.loops.foreach_set('vertex_index',inv.astype(np.int32).ravel()); me.polygons.add(len(ff)); me.polygons.foreach_set('loop_start',np.arange(0,len(ff)*3,3,dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth(); me.normals_split_custom_set(n2.tolist()); ob=D.objects.new(nm,me); S.collection.objects.link(ob); OBS.append((me,sel))
v=v.astype(float); n=n.astype(float); gi=lambda q:g==gn.index(q); T0=np.array([-72.,0,330.5]); G0=np.array([-68.,0,368]); W0=np.array([285.,102,64])
add(gi('BODY'),[],'body'); add(gi('DOOR_L'),[Rz(-OPEN,np.array([-409.5,84,226.]))],'dl'); add(gi('DOOR_R'),[Rz(OPEN,np.array([-409.5,-84,226.]))],'dr'); add(gi('TURRET'),[Rz(YAW,T0)],'tu'); add(gi('GUN'),[Ry(-PIT,G0),Rz(YAW,T0)],'gu')
for i,x_ in enumerate((285,-152,-306)):
    for s_ in(1,-1):
        o_=np.array([x_,s_*102.,64]); st=STE if i==0 else 0; add(gi('WHEEL'),[Ry(37*i+(20 if s_>0 else 5),W0),(lambda p,s_=s_:Rz(0 if s_>0 else 180,W0)(p)),(lambda p,o_=o_:p-W0+o_),Rz(st,np.array([x_,s_*124.,64]))],'w')
def mt(name,col,ro,me_,em=0):
    m=D.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=ro; b.inputs['Metallic'].default_value=me_
    if em: b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=em
    return m
if TEX:
    [me.uv_layers.new(name='UVMap').data.foreach_set('uv',z['uv'][q_].astype(np.float32).ravel()) for me,q_ in OBS]; m=D.materials.new('t'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; L=nt.links.new
    def tex(k,cs): q=nt.nodes.new('ShaderNodeTexImage'); q.image=D.images.load(os.path.abspath(f'final/{NAME}_{k}.png')); q.image.colorspace_settings.name='sRGB' if cs else 'Non-Color'; return q.outputs[0]
    L(tex('BaseColor',1),b.inputs['Base Color']); L(tex('Roughness',0),b.inputs['Roughness']); L(tex('Metallic',0),b.inputs['Metallic']); L(tex('Emissive',1),b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=2.2; nm=nt.nodes.new('ShaderNodeNormalMap'); L(tex('Normal',0),nm.inputs['Color']); L(nm.outputs[0],b.inputs['Normal']); [me.materials.append(m) for me,_ in OBS]
else:
    for a in [('PUR',(.05,.016,.11),.42,.2),('BLK',(.014,.013,.016),.55,0),('MET',(.12,.12,.13),.35,.9),('GLW',(1,.45,.02),.3,0,2),('RUB',(.012,.012,.012),.85,0),('GLS',(.34,.17,.025),.10,1)]: mm_=mt(*a); [me.materials.append(mm_) for me,_ in OBS]
    [me.polygons.foreach_set('material_index',c[q_].astype(np.int32)) for me,q_ in OBS]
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
    sys.path.insert(0,os.path.abspath('..')); os.chdir('..'); from posing import skin,gun_at; import pickle; zz=np.load('game/work/low.npz'); vv=skin(zz['v'].astype(float),zz['w'].astype(float),[str(x) for x in zz['bones']],pickle.load(open('work/calm.pkl','rb'))); os.chdir('air'); m2=D.meshes.new('e'); ff=zz['f']; m2.vertices.add(len(vv)); m2.vertices.foreach_set('co',vv.astype(np.float32).ravel()); m2.loops.add(len(ff)*3); m2.loops.foreach_set('vertex_index',ff.astype(np.int32).ravel()); m2.polygons.add(len(ff)); m2.polygons.foreach_set('loop_start',np.arange(0,len(ff)*3,3,dtype=np.int32)); m2.update(calc_edges=True); m2.shade_smooth(); m2.uv_layers.new(name='UVMap').data.foreach_set('uv',zz['uv'].astype(np.float32).ravel())
    e2=mt('en',(1,1,1),.5,0); nt=e2.node_tree; b=nt.nodes['Principled BSDF']
    for k_,cs,inp in(('BaseColor',1,'Base Color'),('Roughness',0,'Roughness'),('Metallic',0,'Metallic'),('Emissive',1,'Emission Color')): qn=nt.nodes.new('ShaderNodeTexImage'); qn.image=D.images.load(os.path.abspath(f'../game/final/Enemy_{k_}.png')); qn.image.colorspace_settings.name='sRGB' if cs else 'Non-Color'; nt.links.new(qn.outputs[0],b.inputs[inp])
    b.inputs['Emission Strength'].default_value=1.5; m2.materials.append(e2)
    PS={'calm':m2}; rz_=np.load('../rifle/work/low.npz'); RM=mt('rif',(1,1,1),.5,0); nt=RM.node_tree; b=nt.nodes['Principled BSDF']
    for k_,cs,inp in(('BaseColor',1,'Base Color'),('Roughness',0,'Roughness'),('Metallic',0,'Metallic'),('Emissive',1,'Emission Color')): qn=nt.nodes.new('ShaderNodeTexImage'); qn.image=D.images.load(os.path.abspath(f'../rifle/final/EnemyRifle_{k_}.png')); qn.image.colorspace_settings.name='sRGB' if cs else 'Non-Color'; nt.links.new(qn.outputs[0],b.inputs[inp])
    b.inputs['Emission Strength'].default_value=1.2; RS={}
    def rif(p):
        if p not in RS: pl=gun_at(pickle.load(open(f'../work/{p}.pkl','rb'))); m4=D.meshes.new('ri'); m4.from_pydata(pl(rz_['v'].astype(float)).tolist(),[],rz_['f'].tolist()); m4.shade_smooth(); m4.uv_layers.new(name='UVMap').data.foreach_set('uv',rz_['uv'].astype(np.float32).ravel()); m4.normals_split_custom_set((pl(rz_['n'].reshape(-1,3).astype(float))-pl(np.zeros((1,3)))).tolist()); m4.materials.append(RM); RS[p]=m4
        return RS[p]
    def pose(p):
        if p not in PS: os.chdir('..'); w_=skin(zz['v'].astype(float),zz['w'].astype(float),[str(x) for x in zz['bones']],pickle.load(open(f'work/{p}.pkl','rb'))); os.chdir('air'); m3=m2.copy(); m3.vertices.foreach_set('co',w_.astype(np.float32).ravel()); m3.update(); PS[p]=m3
        return PS[p]
    MN=[('calm',330,262,0,95),('calm',-120,275,0,80)] if MEN=='1' else [('calm',-545,92,0,-90),('walk1',-690,-60,0,-80),('aim',-560,-215,0,-70)] if MEN=='2' else [('aim',455,-250,0,70),('walk1',40,330,0,85),('calm',-330,300,0,95)]
    for p,x_,y_,z_,rz in MN:
        o2=D.objects.new('e',pose(p)); r_=math.radians(rz); 
        if p=='rope': x_,y_=x_-(3*math.cos(r_)+31*math.sin(r_)),y_-(3*math.sin(r_)-31*math.cos(r_))
        o2.location=(x_,y_,z_); o2.rotation_euler=(0,0,r_); S.collection.objects.link(o2); o3=D.objects.new('ri',rif(p)); o3.location=o2.location; o3.rotation_euler=o2.rotation_euler; S.collection.objects.link(o3)
for x_ in(-320,-150,10): area((x_,0,298),(x_,0,160),90,5.5e5,(1,.80,.50)) if OPEN else None
K=[area((0,0,1),(0,0,0),s_,1) for s_ in(900,700,900)]
# name: target, distance, azimuth (0 = in front of the nose, + = its left side), height angle, lens
VW={'hero':((62,10,190),2150,36,5,69),'close':((330,0,190),1250,20,3,52),'side':((35,0,195),2700,90,3,90),'back':((-60,0,190),2250,146,10,60),'front':((60,0,190),2050,4,3,62),'face':((420,0,150),1000,24,5,56),'roof':((10,0,240),1900,40,34,64),'rear':((-400,-10,185),1500,163,5,60),'wheel':((250,120,120),900,62,6,54),'tur':((-20,0,360),1000,42,12,58),'low':((60,0,170),1500,28,-2,36)}
ims=[]
for k in views:
    c_,d,az,el,ln=VW[k]; c_=Vector(c_); a,e_=math.radians(az),math.radians(el); di=Vector((math.cos(a)*math.cos(e_),math.sin(a)*math.cos(e_),math.sin(e_))); cam.location=c_+di*d; cam.location.z=max(cam.location.z,GZ+18) if not AIR else cam.location.z; go.hide_render=bool(AIR); cam.data.lens=ln; cam.rotation_euler=(c_-cam.location).to_track_quat('-Z','Y').to_euler()
    for l,(da,de,p,co) in zip(K,((-50,46,7.5e6,(1,.95,.88)),(150,28,2.3e7,(.75,.85,1)),(65,12,7.5e6,(.9,.9,1)))): x,y=a+math.radians(da),math.radians(de); l.location=Vector((c_.x*.3,c_.y,c_.z))+Vector((math.cos(x)*math.cos(y),math.sin(x)*math.cos(y),math.sin(y)))*1500; l.rotation_euler=(Vector((0,0,170))-l.location).to_track_quat('-Z','Y').to_euler(); l.data.energy=p; l.data.color=co
    so_.rotation_euler=(Vector((0,0,0))-Vector((math.cos(a+math.radians(-58))*.75,math.sin(a+math.radians(-58))*.75,.72))).to_track_quat('-Z','Y').to_euler()
    S.render.resolution_x=W; S.render.resolution_y=H; S.render.filepath=out+'_t.png'; bpy.ops.render.render(write_still=True); ims.append(Image.open(out+'_t.png').convert('RGB').copy())
k=min(len(ims),2 if W>H else 3); sh=Image.new('RGB',(W*k,H*((len(ims)+k-1)//k))); [sh.paste(im,(i%k*W,i//k*H)) for i,im in enumerate(ims)]; sh.save(out,quality=92); os.remove(out+'_t.png')
