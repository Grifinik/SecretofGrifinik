# scene.py mesh.npz out.png which(size|city|front|...) : pictures for Alex, with our squad soldier for the size and the city props
import bpy,sys,math,os,random; from look import *
A='/home/user/SecretofGrifinik/ArtSource/'; which=sys.argv[3]; RX=int(sys.argv[4]); RY=int(sys.argv[5]); z=np.load(sys.argv[1]); spp=int(os.environ.get('SPP',48))
def app(path,names):
    with bpy.data.libraries.load(path) as (s,d): ns=[n for n in names if n in s.objects]; d.objects=list(ns)
    for i in D.images:
        if i.filepath and not i.packed_file and not os.path.exists(bpy.path.abspath(i.filepath)): 
            p=os.path.join(os.path.dirname(path),os.path.basename(i.filepath)); i.filepath=p if os.path.exists(p) else i.filepath
    for o in d.objects: S.collection.objects.link(o)
    return dict(zip(ns,d.objects))
def cam_(p,t,lens): c=D.objects.new('C',D.cameras.new('C')); S.collection.objects.link(c); S.camera=c; c.location=p; c.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler(); c.data.lens=lens; c.data.clip_end=30000; c.data.clip_start=2; return c
S.render.engine='CYCLES'; S.cycles.samples=spp; S.cycles.use_denoising=True; S.cycles.max_bounces=4; S.cycles.volume_step_rate=4; S.cycles.volume_max_steps=64; S.render.threads_mode='FIXED'; S.render.threads=4; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; w=D.worlds.new('W'); S.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']
mo=body(z)
def soldier(loc,rz,pose=None):
    o=app(A+'Squad/v2/Squad_v2.blend',['root','SKM_Squad_v2','Manny_Body']); r=o['root']; r.location=loc; r.rotation_euler=(0,0,math.radians(rz)); bpy.context.view_layer.update(); b=r.pose.bones
    if b.get('upperarm_l'):      # arms down out of the A pose
        for s,q in(('l',1),('r',-1)):
            pb=b['upperarm_'+s]; M=pb.matrix.copy(); import mathutils as mu; h=M.translation.copy(); R=mu.Matrix.Translation(h)@mu.Matrix.Rotation(math.radians(33*q),4,'Y')@mu.Matrix.Translation(-h); pb.matrix=R@M
    return r
if which!='city':
    g=mesh('g',np.array([[-3000,-3000,0],[3000,-3000,0],[3000,3000,0],[-3000,3000,0.]]),np.array([[0,1,2],[0,2,3]])); g.data.materials.append(mat('gm',(.085,.088,.095),.75)); bg.inputs[0].default_value=(.36,.40,.46,1); bg.inputs[1].default_value=.5; S.view_settings.exposure=.45
    if which=='size': soldier((-292,-40,0),14)
    V_={'size':((-52,10,186),1500,-4,4,72),'front':((8,0,190),1500,0,3,92),'side':((0,24,176),1500,-90,3,76),'back':((-4,20,186),1500,155,10,80),'q':((0,20,188),1500,-35,6,92),'face':((0,-126,292),300,-24,-3,62),'hand':((78,-30,120),230,38,6,60),'tent':((-60,60,250),420,-160,18,60)}[which]
    c_,d,az,el,ln=V_; c_=Vector(c_); sp=lambda a,e:Vector((math.sin(math.radians(a))*math.cos(math.radians(e)),-math.cos(math.radians(a))*math.cos(math.radians(e)),math.sin(math.radians(e)))); cam_(c_+sp(az,el)*d,c_,ln)
    for a,e_,dd,pw,co in((az-48,44,820,1.0e7,(1,.97,.93)),(az+140,34,820,1.2e7,(.78,.88,1)),(az-150,16,820,5e6,(.9,.95,1))): light(c_+sp(a,e_)*dd,c_,240,pw,co)
else:
    # ---- the street: the monster comes out of the smoke, the squad in front of it
    random.seed(4); C_=app(A+'Env/Props/Env_City.blend',['SM_Env_'+n for n in('CarWreck_A','CarWreck_B','Facade_Window','Facade_Broken','Facade_Shop','Facade_Balcony','Rubble_A','Rubble_B','Rubble_C','StreetLamp','Bus','Barrier')]); 
    def put(n,loc,rz=0,sc=1): o=C_['SM_Env_'+n].copy(); S.collection.objects.link(o); o.location=loc; o.rotation_euler=(0,0,math.radians(rz)); o.scale=(sc,)*3; return o
    for o in C_.values(): o.location=(0,0,-9000)
    for sx in(-1,1):
        for i in range(11):
            for fl in range(4):
                n='Facade_Shop' if fl==0 and random.random()<.4 else random.choice(['Facade_Window','Facade_Window','Facade_Broken','Facade_Balcony' if fl else 'Facade_Broken']); put(n,(sx*640,-900+i*380,fl*340),-90*sx if True else 0)
    put('CarWreck_A',(-300,-190,0),62); put('CarWreck_B',(455,215,0),-24); put('Bus',(-330,900,0),84); put('CarWreck_A',(250,760,0),140); put('Rubble_A',(190,-260,0),20,1.2); put('Rubble_B',(-420,140,0),80,1.6); put('Rubble_C',(430,-240,0),10,1.5); put('Rubble_B',(60,340,0),200,1.3); put('StreetLamp',(-500,260,0),90); put('StreetLamp',(500,900,0),-90); put('Barrier',(260,-420,0),12)
    g=mesh('g',np.array([[-4000,-4000,0],[4000,-4000,0],[4000,9000,0],[-4000,9000,0.]]),np.array([[0,1,2],[0,2,3]])); m=mat('gm',(.05,.05,.052),.6); g.data.materials.append(m); nt=m.node_tree; b=nt.nodes['Principled BSDF']; tc=nt.nodes.new('ShaderNodeTexCoord'); t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=.006; t.inputs['Detail'].default_value=9; nt.links.new(tc.outputs['Object'],t.inputs['Vector']); r=nt.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value=.42; r.inputs[2].default_value=.6; r.inputs[3].default_value=.12; r.inputs[4].default_value=.8; nt.links.new(t.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Roughness']); t2=nt.nodes.new('ShaderNodeTexNoise'); t2.inputs['Scale'].default_value=.12; t2.inputs['Detail'].default_value=8; nt.links.new(tc.outputs['Object'],t2.inputs['Vector']); bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value=2.5; bp.inputs['Strength'].default_value=.5; nt.links.new(t2.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],b.inputs['Normal'])
    mo.rotation_euler=(0,0,math.radians(7)); bg.inputs[0].default_value=(.52,.56,.60,1); bg.inputs[1].default_value=.42
    # smoke: distance haze + a bank of smoke behind and round the monster
    me=D.meshes.new('v'); X,Y0,Y1,Z=1500,-640,3400,1500; vv=[(x,y,q) for x in(-X,X) for y in(Y0,Y1) for q in(-5,Z)]; me.from_pydata(vv,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); vo=D.objects.new('v',me); S.collection.objects.link(vo); vm=D.materials.new('v'); vm.use_nodes=True; nt=vm.node_tree; nt.nodes.clear(); out=nt.nodes.new('ShaderNodeOutputMaterial'); sc=nt.nodes.new('ShaderNodeVolumePrincipled'); sc.inputs['Color'].default_value=(.80,.80,.79,1); sc.inputs['Anisotropy'].default_value=.35; nt.links.new(sc.outputs[0],out.inputs['Volume']); tc=nt.nodes.new('ShaderNodeTexCoord'); t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=.0042; t.inputs['Detail'].default_value=5; nt.links.new(tc.outputs['Object'],t.inputs['Vector']); r=nt.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value=.44; r.inputs[2].default_value=.72; r.inputs[3].default_value=.00022; r.inputs[4].default_value=.0042; nt.links.new(t.outputs[0],r.inputs[0]); sx_=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'],sx_.inputs[0]); h=nt.nodes.new('ShaderNodeMapRange'); h.inputs[1].default_value=-250; h.inputs[2].default_value=420; h.inputs[3].default_value=.16; h.inputs[4].default_value=1; nt.links.new(sx_.outputs[1],h.inputs[0]); mu_=nt.nodes.new('ShaderNodeMath'); mu_.operation='MULTIPLY'; nt.links.new(r.outputs[0],mu_.inputs[0]); nt.links.new(h.outputs[0],mu_.inputs[1]); nt.links.new(mu_.outputs[0],sc.inputs['Density']); me.materials.append(vm)
    # light: gray day from above/behind, a fire on the left, the red of the eyes
    light((250,1500,1300),(0,0,150),700,1.5e8,(.86,.93,1)); light((-900,-700,900),(0,0,160),500,1.5e7,(.9,.95,1)); fire=light((-400,-60,110),(0,-20,170),80,1.1e6,(1,.42,.12)); fire.visible_camera=False; fire.visible_volume_scatter=True
    front=light((60,-1250,520),(0,0,200),420,9e6,(.92,.96,1)); front.visible_camera=False
    soldier((-168,-560,0),176); soldier((196,-610,0),188)
    c=cam_((20,-960,120),(6,-60,204),32); c.data.dof.use_dof=False; S.view_settings.exposure=.35
S.render.resolution_x=RX; S.render.resolution_y=RY; S.render.filepath=os.path.abspath(sys.argv[2]); bpy.ops.render.render(write_still=True)
