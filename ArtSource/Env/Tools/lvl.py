# level preview: lvl.py LEVEL view1,view2|all out_prefix [samples] ; uses place.json (what each gray box becomes), tiles.json, props.json and the finished art
import bpy,json,re,sys,os,math,glob
import numpy as np
from mathutils import Matrix,Vector,Euler
S='/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad/env/'
H=S+'lvl/'
LV,VW,OUT=sys.argv[1:4]; SPP=int(sys.argv[4]) if len(sys.argv)>4 else 24
ACT=json.load(open(S+LV+'.json')); PL=json.load(open(H+'place.json')); VIEWS=json.load(open(H+'views.json'))[LV]
PM_=json.load(open(H+'placement.json'))[LV]; BX=PM_['boxes']; HID=set(PM_['hide'])|set(PM_.get('actor_decals',{})); PM_['decals']+=[{**d,'face':'floor','loc':a['loc']} for a in ACT for d in [PM_.get('actor_decals',{}).get(a['label'])] if d]
TM=PM_['tiles']; TBL=PM_['tile_by_label']
AD=[S+'furn/final/',S+'arch/final/',S+'offshore/final/',S+'weapons/final/']
def fnd(pat):
    for d in AD:
        g=glob.glob(d+pat)+glob.glob(d+'*/'+pat)
        if g: return g[0]
TI={}
for f in [S+'tiles/final/tiles.json']:
    if os.path.exists(f): TI.update(json.load(open(f)))
def img(p,cs):
    i=bpy.data.images.load(p,check_existing=True); i.colorspace_settings.name=cs; return i
def mat(name,pre,tint=(1,1,1),flat=None,emit=0,e_tex=None):
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']
    if flat:
        b.inputs['Base Color'].default_value=(*flat[:3],1); b.inputs['Roughness'].default_value=flat[3] if len(flat)>3 else .6; b.inputs['Metallic'].default_value=flat[4] if len(flat)>4 else 0
        if emit: b.inputs['Emission Color'].default_value=(*flat[:3],1); b.inputs['Emission Strength'].default_value=emit
        return m
    def tx(p,cs):
        t=n.new('ShaderNodeTexImage'); t.image=img(p,cs); return t
    c=tx(pre+'_BC.png','sRGB'); mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; mx.inputs[7].default_value=(*tint,1)
    l.new(c.outputs[0],mx.inputs[6]); l.new(mx.outputs[2],b.inputs['Base Color'])
    if os.path.exists(pre+'_ORM.png'):
        o=tx(pre+'_ORM.png','Non-Color'); s=n.new('ShaderNodeSeparateColor'); l.new(o.outputs[0],s.inputs[0]); l.new(s.outputs[1],b.inputs['Roughness']); l.new(s.outputs[2],b.inputs['Metallic'])
    if os.path.exists(pre+'_N.png'):
        o=tx(pre+'_N.png','Non-Color'); nm=n.new('ShaderNodeNormalMap'); l.new(o.outputs[0],nm.inputs[1]); l.new(nm.outputs[0],b.inputs['Normal'])
    if os.path.exists(pre+'_E.png'):
        o=tx(pre+'_E.png','sRGB'); l.new(o.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=4
    return m
CUBE=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)*50
QF=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(3,0,4,7)]
def M(a):
    x,y,z=a['loc']; r,p,w=a['rot']
    # Unreal roll,pitch,yaw -> Blender (mirror Y)
    q=Euler((math.radians(r),math.radians(-p),0),'XYZ').to_matrix().to_4x4()
    return Matrix.Translation((x,-y,z))@Matrix.Rotation(math.radians(-w),4,'Z')@q@Matrix.Diagonal((*a['scale'],1))
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; col=sc.collection
SOL=[]
for a in ACT:
    if a.get('mesh')=='Cube' and re.match(r'W[XY]|Hub_|Cor_|Sec_|Sto_|Obs_|Girl_[NESW]|.*Wall|Hull|Hangar_[NESW]|Hall_[NESW]|Arm_[NESW]|Tower_[NESW]|Range_[NESW]',a['label']): 
        hx,hy,hz=[s*50 for s in a['scale']]; x,y,z=a['loc']; w=round(a['rot'][2])%180
        if w==90: hx,hy=hy,hx
        SOL.append((x-hx,x+hx,y-hy,y+hy,z-hz,z+hz))
SOL=np.array(SOL) if SOL else np.zeros((0,6))
PM={}
def prop(name,tint=None):
    if tint:
        k=name+str(tint)
        if k in PM: return PM[k]
        b=prop(name)
        if not b: return b
        o=[]
        for me in b:
            me=me.copy(); mt=me.materials[0].copy(); me.materials[0]=mt; o.append(me)
            mx=[n for n in mt.node_tree.nodes if n.type=='MIX'][0]; mx.inputs[7].default_value=(*tint,1); c=[n for n in mt.node_tree.nodes if n.type=='TEX_IMAGE'][0]; mt.node_tree.links.new(c.outputs[1],mx.inputs[0])
        PM[k]=o; return o
    if name in PM: return PM[name]
    f=fnd((name if name.startswith('SM_') else 'SM_Env_'+name)+'.fbx')
    if not f: PM[name]=None; return None
    before=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f,use_custom_normals=True)
    new=[o for o in bpy.data.objects if o not in before]; ms=[o for o in new if o.type=='MESH' and not o.name.startswith('UCX')]
    out=[]
    for o in ms:
        me=o.data; me.transform(o.matrix_world)
        co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); ext=np.abs(co.reshape(-1,3)[:,0]).max()
        if ext<8 and not name.startswith('SM_'): me.transform(Matrix.Scale(100,4))
        for i,s in enumerate(o.material_slots):
            nm=(s.material.name if s.material else 'x').split('.')[0]; at=nm.replace('M_Env_','')
            d=os.path.dirname(f)
            if 'Glass' in nm:
                g=bpy.data.materials.get('_glass') or bpy.data.materials.new('_glass'); g.use_nodes=True; b=g.node_tree.nodes['Principled BSDF']; b.inputs['Alpha'].default_value=.2; b.inputs['Roughness'].default_value=.05; me.materials[i]=g
            else:
                p=fnd('T_Env_%s_BC.png'%at)
                me.materials[i]=mat('P_'+at,p[:-7]) if p else mat('P_x','',flat=(.3,.3,.3))
        out.append(me)
    for o in new: bpy.data.objects.remove(o)
    PM[name]=out; return out
def build(cam,rad):
    tiles={}; nprop=0; miss=set()
    for a in ACT:
        if a.get('mesh') not in('Cube','Cylinder','Sphere'): continue
        l=a['label']; c=a['loc']; hs=[s*50 for s in a['scale']]
        if max(abs(c[0]-cam[0])-max(hs[:2]),abs(c[1]-cam[1])-max(hs[:2]))>rad: continue
        if l in HID or re.search(r'_Block$|^Block_',l): continue
        d=BX.get(l)
        if d:
            ms=prop(d['m'],d.get('tint'))
            if ms:
                sc_=a['scale']; sc_=[sc_[1],sc_[0],sc_[2]] if d.get('swap') else sc_
                m=M({'loc':a['loc'],'rot':[a['rot'][0],a['rot'][1],d['yaw']],'scale':sc_})
                for me in ms:
                    o=bpy.data.objects.new(l,me); o.matrix_world=Matrix.Scale(.01,4)@m; col.objects.link(o)
                nprop+=1; continue
            miss.add(d['m'])
        mm=a.get('mat') or 'x'; mm=('@'+TBL[l]) if l in TBL else mm; tiles.setdefault((mm,a['mesh']),[]).append(a)
    for (mm,sh),L in tiles.items():
        t={'tile':mm[1:]} if mm[0]=='@' else TM.get(mm); T=None
        if t and t.get('tile') and os.path.exists(S+'tiles/final/T_Tile_%s_BC.png'%t['tile']):
            sz=TI.get(t['tile'],{}).get('size_cm',[400,400]); oz=TI.get(t['tile'],{}).get('offset_z',0); T=mat('T_'+t['tile']+str(t.get('tint','')),S+'tiles/final/T_Tile_'+t['tile'],tint=t.get('tint',(1,1,1)))
        else:
            sz,oz=[400,400],0; fl=(t or {}).get('flat') or PL['flat'].get(mm,[.35,.35,.35,.7]); T=mat('F_'+mm,'',flat=fl,emit=(t or {}).get('emit',PL['emit'].get(mm,0)))
        if sh=='Cube':
            V=[];F=[];UV=[]
            for a in L:
                m=np.array(M(a)); w=(np.c_[CUBE,np.ones(8)]@m.T)[:,:3]; b=len(V); V.extend(w)
                for q in QF:
                    F.append([b+i for i in q]); p=w[list(q)]; nn=np.abs(np.cross(p[1]-p[0],p[2]-p[1])); ax=nn.argmax()
                    for v in p: UV.append({0:(v[1]/sz[0],(v[2]-oz)/sz[1]),1:(v[0]/sz[0],(v[2]-oz)/sz[1]),2:(v[0]/sz[0],v[1]/sz[1])}[ax])
            me=bpy.data.meshes.new(mm); me.from_pydata([tuple(v) for v in V],[],F); u=me.uv_layers.new(); u.data.foreach_set('uv',np.array(UV).ravel()); me.materials.append(T); me.transform(Matrix.Scale(.01,4)); col.objects.link(bpy.data.objects.new(mm,me))
        else:
            for a in L:
                (bpy.ops.mesh.primitive_cylinder_add if sh=='Cylinder' else bpy.ops.mesh.primitive_uv_sphere_add)(radius=50,**({'depth':100} if sh=='Cylinder' else {})); o=bpy.context.object; o.matrix_world=Matrix.Scale(.01,4)@M(a); o.data.materials.append(T)
    return nprop,miss
def extras(cam,rad,alarm):
    n=0
    for e in PM_['extras']:
        if e['group']==('LampsGlow' if alarm else 'AlarmLampsGlow'): continue
        x,y,z=e['loc']
        if max(abs(x-cam[0]),abs(y-cam[1]))>rad: continue
        for me in prop(e['m']) or []:
            m=M({'loc':e['loc'],'rot':e['rot'],'scale':e['scale']}); o=bpy.data.objects.new(e['m'],me); o.matrix_world=Matrix.Scale(.01,4)@m; col.objects.link(o); n+=1
    for i,e in enumerate(PM_.get('decals',[])):
        x,y,z=e['loc']
        if max(abs(x-cam[0]),abs(y-cam[1]))>min(rad,2500): continue
        nm='D_'+e['t']; mt=bpy.data.materials.get(nm)
        if not mt:
            mt=mat(nm,'',flat=(0,0,0)); nt=mt.node_tree; b=nt.nodes['Principled BSDF']; DP='/home/user/SecretofGrifinik/ArtSource/Env/Decals/T_Decal_'+e['t']
            t=nt.nodes.new('ShaderNodeTexImage'); t.image=img(DP+'_BC.png','sRGB'); t.extension='CLIP'; nt.links.new(t.outputs[0],b.inputs['Base Color']); nt.links.new(t.outputs[1],b.inputs['Alpha'])
            t=nt.nodes.new('ShaderNodeTexImage'); t.image=img(DP+'_R.png','Non-Color'); nt.links.new(t.outputs[0],b.inputs['Roughness'])
        w,hh=[q/2 for q in e['size']]; me=bpy.data.meshes.new(nm); me.from_pydata([(-w,-hh,0),(w,-hh,0),(w,hh,0),(-w,hh,0)],[],[(0,1,2,3)]); u=me.uv_layers.new(); u.data.foreach_set('uv',[0,0,1,0,1,1,0,1]); me.materials.append(mt); o=bpy.data.objects.new(nm,me); o.visible_shadow=False; col.objects.link(o)
        yw=Matrix.Rotation(math.radians(-e['yaw']),4,'Z'); ep=.3+.02*(i%40)
        m=Matrix.Translation((x,-y,z+(ep if e['face']=='floor' else -ep if e['face']=='ceiling' else 0)))@yw@(Matrix.Translation((0,-ep,0))@Matrix.Rotation(math.pi/2,4,'X') if e['face']=='wall' else Matrix.Rotation(math.pi if e['face']=='ceiling' else 0,4,'X')); o.matrix_world=Matrix.Scale(.01,4)@m
    return n
def lights(cam,rad,alarm,key):
    for a in ACT:
        for k,v in (a.get('lights') or {}).items():
            if not isinstance(v,dict) or 'intensity' not in v: continue
            c=a['loc']
            if 'Alarm' in a['label'] and not alarm: continue
            if 'Main' in a['label'] and alarm: continue
            if 'Directional' in k:
                L=bpy.data.lights.new('s','SUN'); L.energy=3.2; L.angle=.02
            elif 'Point' in k or 'Spot' in k:
                if math.hypot(c[0]-cam[0],c[1]-cam[1])>rad: continue
                L=bpy.data.lights.new('p','SPOT' if 'Spot' in k else 'POINT'); L.energy=v['intensity']*PL['light']*key; L.shadow_soft_size=.25
                if L.type=='SPOT': L.spot_size=math.radians(2*min(80,float(v.get('outer_cone_angle',40) if isinstance(v.get('outer_cone_angle',40),(int,float)) else 40)))
            else: continue
            lc=v.get('light_color'); 
            if isinstance(lc,list): L.color=[(x/255)**2.2 for x in lc[:3]]
            o=bpy.data.objects.new('L',L); col.objects.link(o); r,p,w=a['rot']; d=Vector((math.cos(math.radians(p))*math.cos(math.radians(w)),-math.cos(math.radians(p))*math.sin(math.radians(w)),math.sin(math.radians(p))))
            o.location=Vector((c[0],-c[1],c[2]))*.01; o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
sc.render.engine='CYCLES'; sc.cycles.samples=SPP; sc.cycles.use_denoising=True; sc.cycles.max_bounces=4; sc.cycles.device='CPU'; sc.render.threads_mode='FIXED'; sc.render.threads=3
sc.view_settings.view_transform='AgX'
sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=88
W=bpy.data.worlds.new('w'); sc.world=W; W.use_nodes=True
for vn in (VIEWS if VW=='all' else VW.split(',')):
    v=VIEWS[vn]
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    cam=v['cam']; rad=v.get('rad',3500)
    n,miss=build(cam,rad); n+=extras(cam,rad,v.get('alarm',False)); lights(cam,rad,v.get('alarm',False),v.get('key',1))
    bg=W.node_tree.nodes['Background']; bg.inputs[0].default_value=(*v.get('sky',[.05,.06,.08]),1); bg.inputs[1].default_value=v.get('amb',.15)
    C=bpy.data.cameras.new('c'); C.angle=math.radians(v.get('fov',90)); o=bpy.data.objects.new('c',C); col.objects.link(o); sc.camera=o; C.clip_end=2000
    y,p=math.radians(v['yaw']),math.radians(v.get('pitch',-3)); d=Vector((math.cos(p)*math.cos(y),-math.cos(p)*math.sin(y),math.sin(p)))
    o.location=Vector((cam[0],-cam[1],cam[2]))*.01; o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    if os.environ.get('RAY'):   # RAY="px,py px,py" : names what is at those pixels
        bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); rx,ry=v.get('res',[960,540]); tw=math.tan(C.angle/2); R=o.matrix_world.to_3x3()
        for q in os.environ['RAY'].split():
            px,py=map(float,q.split(',')); dd=(R@Vector(((px/rx*2-1)*tw,-(py/ry*2-1)*tw*ry/rx,-1))).normalized(); h=sc.ray_cast(dg,o.matrix_world.translation,dd); print('RAY',q,h[0],[round(c*100) for c in h[1]],h[4] and (h[4].name,[round(x,2) for x in h[4].dimensions],[m.name for m in h[4].data.materials][:3]),flush=True)
        continue
    sc.view_settings.exposure=v.get('exp',0); sc.render.resolution_x,sc.render.resolution_y=v.get('res',[960,540]); sc.render.filepath=OUT+vn+'.jpg'; bpy.ops.render.render(write_still=True)
    print('VIEW',vn,'props',n,'missing',sorted(miss),flush=True)
