"""Preview in Blender (Cycles) with the same material rules as in Unreal."""
import bpy,json,numpy as np,math,sys; from where import *; from mb import *
TS=json.load(open(TILES+'tiles_city.json')); ENVT=ENV+'Tiles/'
def img(p,data=False):
    i=bpy.data.images.load(p,check_existing=True); i.colorspace_settings.name='Non-Color' if data else 'sRGB'; i.alpha_mode='CHANNEL_PACKED'; return i
_M={}
class N:
    def __init__(s,name): s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear(); s.o=s.n('OutputMaterial'); s.b=s.n('BsdfPrincipled'); s.l(s.b.outputs[0],s.o.inputs[0])
    def n(s,k,**p):
        x=s.t.nodes.new('ShaderNode'+k); [setattr(x,a,b) for a,b in p.items()]; return x
    def l(s,a,b): s.t.links.new(a,b)
    def math(s,op,a,b=None,c=None):
        x=s.n('Math',operation=op); [(s.l(q,x.inputs[i]) if hasattr(q,'links') else setattr(x.inputs[i],'default_value',q)) for i,q in enumerate((a,b,c)) if q is not None]; return x.outputs[0]
    def vm(s,op,a,b=None,sc=None):
        x=s.n('VectorMath',operation=op); [(s.l(q,x.inputs[i]) if hasattr(q,'links') else setattr(x.inputs[i],'default_value',q)) for i,q in enumerate((a,b)) if q is not None]; (s.l(sc,x.inputs['Scale']) if sc is not None else None); return x.outputs[0]
    def mix(s,f,a,b,t='RGBA',mode='MIX'):
        x=s.n('Mix',data_type=t,blend_type=mode) if t=='RGBA' else s.n('Mix',data_type=t); I=[q for q in x.inputs if q.enabled]; [(s.l(q,I[i]) if hasattr(q,'links') else setattr(I[i],'default_value',q)) for i,q in enumerate((f,a,b))]; return [q for q in x.outputs if q.enabled][0]
def attr(k,name): x=k.n('Attribute',attribute_type='OBJECT',attribute_name=name); return x
def tile_mat(name,tint=True,oz=0,sy=None,grime=True):
    key=(name,tint,oz,sy)
    if key in _M: return _M[key]
    k=N('W_'+name); import os; own=name in TS; d=TS[name] if own else json.load(open(ENVT+'tiles.json'))[name]; base=(TILES if own else ENVT)+f'T_Tile_{name}_'; sx,sy_=d['size_cm']; sy_=sy or sy_
    g=k.n('NewGeometry'); P=k.n('SeparateXYZ'); k.l(g.outputs['Position'],P.inputs[0]); Nn=k.n('SeparateXYZ'); k.l(g.outputs['True Normal'],Nn.inputs[0]); ax,ay,az=[k.math('ABSOLUTE',Nn.outputs[i]) for i in range(3)]
    up=k.math('GREATER_THAN',az,.7); sd=k.math('GREATER_THAN',ax,ay); y=k.math('MULTIPLY',P.outputs[1],-1); z=k.math('SUBTRACT',P.outputs[2],oz)
    u=k.mix(up,k.mix(sd,P.outputs[0],y,'FLOAT'),P.outputs[0],'FLOAT'); v=k.mix(up,z,P.outputs[1],'FLOAT'); uv=k.n('CombineXYZ'); k.l(k.math('DIVIDE',u,sx),uv.inputs[0]); k.l(k.math('DIVIDE',v,sy_),uv.inputs[1])
    T={}
    for s in ('BC','N','ORM'): t=k.n('TexImage',image=img(base+s+'.png',s!='BC')); k.l(uv.outputs[0],t.inputs[0]); T[s]=t
    c=T['BC'].outputs[0]
    if tint: a=attr(k,'tint'); c=k.mix(1.0,c,k.mix(T['BC'].outputs[1],(1,1,1,1),a.outputs['Color']),mode='MULTIPLY')
    no=k.n('TexNoise'); no.inputs['Scale'].default_value=.0016; no.inputs['Detail'].default_value=3; k.l(g.outputs['Position'],no.inputs['Vector']); mv=k.math('MULTIPLY_ADD',no.outputs[0],.9,.55); cc=k.n('CombineXYZ'); [k.l(mv,cc.inputs[i]) for i in range(3)]; c=k.mix(1.0,c,cc.outputs[0],mode='MULTIPLY')
    k.l(c,k.b.inputs['Base Color']); o=k.n('SeparateColor'); k.l(T['ORM'].outputs[0],o.inputs[0]); k.l(o.outputs[1],k.b.inputs['Roughness'])
    nt=k.n('SeparateColor'); k.l(T['N'].outputs[0],nt.inputs[0]); tx,ty,tz=[k.math('MULTIPLY_ADD',nt.outputs[i],2,-1) for i in range(3)]
    Ux=k.n('CombineXYZ'); k.l(k.math('MAXIMUM',up,k.math('SUBTRACT',1,sd)),Ux.inputs[0]); k.l(k.math('MULTIPLY',k.math('MULTIPLY',sd,k.math('SUBTRACT',1,up)),-1),Ux.inputs[1]); Vx=k.n('CombineXYZ'); k.l(up,Vx.inputs[1]); k.l(k.math('SUBTRACT',1,up),Vx.inputs[2])
    w=k.vm('ADD',k.vm('ADD',k.vm('SCALE',Ux.outputs[0],None,tx),k.vm('SCALE',Vx.outputs[0],None,ty)),k.vm('SCALE',g.outputs['True Normal'],None,tz)); k.l(k.vm('NORMALIZE',w),k.b.inputs['Normal']); _M[key]=k.m; return k.m
def sheet_mat(kind='T',base=TILES+'T_CityTrim_'):
    if (kind,base) in _M: return _M[(kind,base)]
    k=N('M_'+kind); uv=k.n('UVMap'); u=uv.outputs[0]
    if kind=='G': a=attr(k,'variant'); cx=k.n('CombineXYZ'); k.l(k.math('MULTIPLY',k.math('FLOOR',a.outputs['Fac']),.125),cx.inputs[0]); u=k.vm('ADD',u,cx.outputs[0])
    if kind=='S': a=attr(k,'variant'); f=k.math('FLOOR',a.outputs['Fac']); cx=k.n('CombineXYZ'); k.l(k.math('MULTIPLY',k.math('MODULO',f,4),.25),cx.inputs[0]); k.l(k.math('MULTIPLY',k.math('FLOOR',k.math('DIVIDE',f,4)),-46/1024),cx.inputs[1]); u=k.vm('ADD',u,cx.outputs[0])
    if kind=='L': a=attr(k,'variant'); f=k.math('FLOOR',a.outputs['Fac']); cx=k.n('CombineXYZ'); k.l(k.math('MULTIPLY',k.math('MODULO',f,2),.5),cx.inputs[0]); k.l(k.math('MULTIPLY',k.math('FLOOR',k.math('DIVIDE',f,2)),-.125),cx.inputs[1]); u=k.vm('ADD',u,cx.outputs[0])
    if kind=='I': a=attr(k,'variant'); cx=k.n('CombineXYZ'); k.l(k.math('MULTIPLY',k.math('FLOOR',a.outputs['Fac']),96/1024),cx.inputs[0]); u=k.vm('ADD',u,cx.outputs[0])
    T={s:k.n('TexImage',image=img(base+s+'.png',s!='BC')) for s in ('BC','N','ORM')}; [k.l(u,t.inputs[0]) for t in T.values()]; c=T['BC'].outputs[0]
    if kind not in 'GLU': a=attr(k,'paint'); c=k.mix(1.0,c,k.mix(T['BC'].outputs[1],(1,1,1,1),a.outputs['Color']),mode='MULTIPLY')
    k.l(c,k.b.inputs['Base Color']); o=k.n('SeparateColor'); k.l(T['ORM'].outputs[0],o.inputs[0]); k.l(o.outputs[1],k.b.inputs['Roughness']); k.l(o.outputs[2],k.b.inputs['Metallic']); nm=k.n('NormalMap'); k.l(T['N'].outputs[0],nm.inputs['Color']); k.l(nm.outputs[0],k.b.inputs['Normal']); _M[(kind,base)]=k.m; return k.m
_mesh={}
def mesh(name,m,wall): 
    if (name,wall) not in _mesh: _mesh[(name,wall)]=to_blender(m,name,lambda s:tile_mat(wall) if s=='W' else tile_mat('CityBrick',False) if s=='E' else tile_mat(s[2:]) if s.startswith('W:') else sheet_mat('U',TILES+'T_Tile_CityRoofTile_') if s.startswith('U:') else sheet_mat('L',TILES+'T_CityNames_') if s=='L' else sheet_mat(s if s in 'TGSI' else 'T')).data
    return _mesh[(name,wall)]
def inst(name,m,wall,at,yaw=0,scale=(1,1,1),tint=(1,1,1),paint=(1,1,1),variant=0):
    o=bpy.data.objects.new(name,mesh(name,m,wall)); o.location=(at[0],-at[1],at[2]); o.rotation_euler=(0,0,-math.radians(yaw)); o.scale=scale; o['tint']=[*map(float,tint)]; o['paint']=[*map(float,paint)]; o['variant']=float(variant)+.01; bpy.context.scene.collection.objects.link(o); return o
def start():
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.use_denoising=True; s.cycles.max_bounces=5; s.cycles.diffuse_bounces=2; s.cycles.glossy_bounces=2; s.render.threads=4; s.view_settings.view_transform='AgX'; s.view_settings.exposure=.8; s.unit_settings.scale_length=.01
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; t=w.node_tree; b=t.nodes['Background']; g=t.nodes.new('ShaderNodeTexGradient'); c=t.nodes.new('ShaderNodeTexCoord'); se=t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(c.outputs['Generated'],se.inputs[0]); r=t.nodes.new('ShaderNodeValToRGB'); t.links.new(se.outputs[2],r.inputs[0]); e=r.color_ramp.elements; e[0].position=.0; e[0].color=(.62,.60,.56,1); e[1].position=.5; e[1].color=(.34,.40,.47,1); t.links.new(r.outputs[0],b.inputs[0]); b.inputs[1].default_value=1.0
    L=bpy.data.lights.new('sun','SUN'); L.energy=2.6; L.angle=.03; L.color=(1,.86,.70); o=bpy.data.objects.new('sun',L); o.rotation_euler=(math.radians(55),0,math.radians(-50)); s.collection.objects.link(o); return s
def shot(path,at,yaw,pitch,fov=90,wh=(1280,720),spp=48,far=60000):
    """at, yaw, pitch as in Unreal"""
    s=bpy.context.scene; cam=s.camera or bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); 
    if not s.camera: s.collection.objects.link(cam); s.camera=cam
    cam.data.sensor_width=36; cam.data.lens=18/math.tan(math.radians(fov/2)); cam.data.clip_start=3; cam.data.clip_end=far; cam.location=(at[0],-at[1],at[2]); cam.rotation_euler=(math.radians(90+pitch),0,-math.radians(yaw)-math.pi/2); s.render.resolution_x,s.render.resolution_y=wh; s.cycles.samples=spp; s.render.image_settings.file_format='JPEG'; s.render.image_settings.quality=90; s.render.filepath=path; bpy.ops.render.render(write_still=True)
