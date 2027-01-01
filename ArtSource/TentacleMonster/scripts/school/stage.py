# (the actors stand 40 cm further north here than in the game, GrifinikRescue.cpp ResDoorY: so the building is moved by 40)
# stage.py out views move frame[,frame..] : pictures of the school scene. Scene space (as in Unreal): X east (into the room), Y south, Z up; 0 = floor in the middle of the door. Rendered with Y turned round
import bpy,sys,math,os,pickle,importlib.util,numpy as np
S_=os.environ['MONSTER_WORK']; sys.path[:0]=[S_+'/rescue']; from ranim import *
CX=float(os.environ.get('CX',-120)); YS=float(os.environ.get('YS',195)); MX,MY=-150.,0.
mon=np.load(S_+'/monster/work/low.npz'); Vm,Wm,Fm,UVm=mon['v'].astype(float),mon['w'].astype(float),mon['f'],mon['uv']
def put_m(v,y0=0.,turn=0.): return np.stack([MX-v[:,1],v[:,0]-y0,v[:,2]],1)     # render space
# the soldier
G_=S_+'/knight/game'; sys.path.insert(0,S_+'/an'); sys.path.insert(0,G_); sys.modules.pop('sdf',None); sys.modules.pop('view',None); sys.modules.pop('body',None); from rig_ import SK
K_=1.055; z=np.load(G_+'/work/low.npz'); Vk,Fk,Wk,UVk,pk=z['v']/K_,z['f'],z['w'],z['uv'],z['p']; Bk=[str(b) for b in z['bones']]; Mk=np.array([1,-1,1.]); Vk_=Vk*Mk; AN={k.split('_')[-1]:v for k,v in pickle.load(open(G_+'/work/anims.pkl','rb')).items()}
if os.path.exists(S_+'/rescue/anims2.pkl'): AN.update({k.split('_')[-1]:v for k,v in pickle.load(open(S_+'/rescue/anims2.pkl','rb')).items()})
use=[(i,b) for i,b in enumerate(Bk) if Wk[:,i].max()>0]; qs=pk==3; V3=Vk[qs]
def rq(q): x,y,z_,w=q; return np.array([[1-2*(y*y+z_*z_),2*(x*y-z_*w),2*(x*z_+y*w)],[2*(x*y+z_*w),1-2*(x*x+z_*z_),2*(y*z_-x*w)],[2*(x*z_-y*w),2*(y*z_+x*w),1-2*(x*x+y*y)]])
def knight(an,i,x0,y0):      # x0,y0: where he stood at the start of this move (scene space), he looks to -Y
    r=AN[an][i]; o=np.zeros_like(Vk); fw=np.array([0,r['fwd'],0])
    for j,b in use: R=rq(r['rot'][b])@rq(SK.W[b][0]).T; o+=Wk[:,j:j+1]*((Vk_-SK.W[b][1])@R.T+r['pos'][b]+fw)
    c,s,e=r['sword']; e=e-s*(e@s); e/=np.linalg.norm(e); o[qs]=V3@np.stack([e,s,np.cross(e,s)],1).T+c+fw; o=o*K_; bl=np.stack([c+fw+s*25,c+fw+s*103])*K_
    f=lambda q:np.stack([x0-q[:,0],q[:,1]-y0,q[:,2]],1); return f(o),f(bl)
def blade(i): # scene render space, base and tip, frame of Cuts
    r=AN['Cuts'][i]; c,s,e=r['sword']; fw=np.array([0,r['fwd'],0]); q=np.stack([c+fw+s*18,c+fw+s*103])*K_; return np.stack([CX-q[:,0],q[:,1]-YS,q[:,2]],1)
if __name__=='__main__':
    OUT,VIEWS,MOVE,FR=sys.argv[1],sys.argv[2].split(','),sys.argv[3],[int(x) for x in sys.argv[4].split(',')]; RX,RY=[int(x) for x in os.environ.get('RES','480x270').split('x')]
    bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data; S=bpy.context.scene
    def mesh(n,v,f,uv=None,m=None,sm=True):
        me=D.meshes.new(n); me.vertices.add(len(v)); me.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index',np.asarray(f,np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,len(f)*3,3,dtype=np.int32)); me.update(calc_edges=True)
        if uv is not None: me.uv_layers.new(name='UVMap').data.foreach_set('uv',uv.astype(np.float32).ravel())
        if sm: me.shade_smooth()
        if m: me.materials.append(m)
        o=D.objects.new(n,me); S.collection.objects.link(o); return o
    def tmat(n,path,em):
        m=D.materials.new(n); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
        def tex(k,c): q=nt.nodes.new('ShaderNodeTexImage'); q.image=D.images.load(path+f'_{k}.png'); q.image.colorspace_settings.name='sRGB' if c else 'Non-Color'; return q.outputs[0]
        for k,i,c in(('BaseColor','Base Color',1),('Roughness','Roughness',0),('Metallic','Metallic',0),('Emissive','Emission Color',1)): nt.links.new(tex(k,c),b.inputs[i])
        b.inputs['Emission Strength'].default_value=em; nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex('Normal',0),nm.inputs['Color']); nt.links.new(nm.outputs[0],b.inputs['Normal']); return m
    def gm(n,c,r=.8,e=0): m=D.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=e; return m
    wallm=gm('wall',(.42,.43,.42)); floorm=gm('floor',(.20,.20,.19),.55); ceilm=gm('ceil',(.5,.5,.48)); glass=gm('glass',(.75,.85,1.),.5,1.6)
    def box(x0,y0,z0,x1,y1,z1,m):
        v=np.array([(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)],float)*(1,-1,1)+(0,40,0); f=[(0,1,3),(0,3,2),(4,6,7),(4,7,5),(0,4,5),(0,5,1),(2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)]; return mesh('b',v,np.array(f),None,m,False)
    DW,DH=float(os.environ.get('DW',300))/2,float(os.environ.get('DH',270))
    box(-300,-1500,-10,1260,1500,0,floorm); box(-300,-450,350,-8,1500,360,ceilm); box(-300,-1500,350,-8,-750,360,ceilm); box(-300,-1500,640,-8,0,650,ceilm); box(8,-300,350,1260,300,360,ceilm)
    box(-8,-1500,0,8,-DW,350,wallm); box(-8,DW,0,8,1500,350,wallm); box(-8,-DW,DH,8,DW,350,wallm); box(8,-310,0,1260,-300,350,wallm); box(8,300,0,1260,310,350,wallm); box(1260,-300,0,1270,300,350,wallm)
    for y in range(-1500,1500,300): box(-310,y,0,-288,y+300,90,wallm); box(-310,y,290,-288,y+300,350,wallm); box(-310,y,90,-288,y+60,290,wallm); box(-306,y+60,90,-304,y+300,290,glass)
    om=mesh('m',Vm,Fm,UVm,tmat('M',S_+'/monster/final/TentacleMonster',6)); ok=mesh('k',Vk,Fk,UVk,tmat('K',G_+'/final/GrifSoldier',1.5))
    S.world=D.worlds.new('W'); S.world.use_nodes=True; S.world.node_tree.nodes['Background'].inputs[0].default_value=(.5,.58,.7,1); S.world.node_tree.nodes['Background'].inputs[1].default_value=.25
    def area(x,y,z,tx,ty,tz,sx,pw,col):
        from mathutils import Vector
        l=D.lights.new('l','AREA'); l.size=sx; l.energy=pw; l.color=col; o=D.objects.new('l',l); o.location=(x,-y,z); o.rotation_euler=(Vector((tx,-ty,tz))-o.location).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(o)
    for y in(-420,-120,180,480): area(-285,y,190,0,y,90,180,2.6e5,(.8,.88,1))
    area(600,0,345,500,0,0,300,6e5,(1,.95,.86)); area(-148,-320,345,-148,-320,0,120,2e5,(1,.95,.86)); area(-148,330,345,-148,330,0,120,2e5,(1,.95,.86))
    gl=D.lights.new('g','POINT'); gl.color=(1,.34,.07); gl.shadow_soft_size=25; go=D.objects.new('g',gl); S.collection.objects.link(go)
    S.render.engine='CYCLES'; S.cycles.samples=int(os.environ.get('SPP',10)); S.cycles.use_denoising=True; S.cycles.max_bounces=3; S.render.use_persistent_data=True; S.render.threads_mode='FIXED'; S.render.threads=int(os.environ.get('THR',2)); S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.3
    cam=D.objects.new('C',D.cameras.new('C')); S.collection.objects.link(cam); S.camera=cam; cam.data.clip_end=9999
    from mathutils import Vector
    def view(n):
        cam.data.type='PERSP'; cam.data.clip_start=5; S.render.resolution_x,S.render.resolution_y=RX,RY
        if n=='eye': cam.location=(225,40,80); t=Vector((-150,40,150)); cam.data.angle=math.radians(90)
        elif n=='top': cam.data.type='ORTHO'; cam.data.ortho_scale=760; cam.location=(-60,0,900); cam.data.clip_start=900-345; cam.rotation_euler=(0,0,0); return
        elif n=='side': cam.data.type='ORTHO'; cam.data.ortho_scale=760; cam.location=(900,0,180); cam.data.clip_start=900-DH*0-10; cam.data.clip_start=910; t=Vector((-150,0,180))
        elif n=='along': cam.data.type='ORTHO'; cam.data.ortho_scale=620; cam.location=(-100,-900,180); cam.data.clip_start=450; t=Vector((-100,0,180))     # from the south, where the soldier comes from
        elif n=='hall': cam.location=(-120,20,165); t=Vector((-150,600,175)); cam.data.angle=math.radians(90)
        elif n=='hside': cam.data.type='ORTHO'; cam.data.ortho_scale=620; cam.location=(900,600,230); cam.data.clip_start=912; t=Vector((-150,600,230))
        cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    # PIECES: from the last cut on the pieces take over
    pz=np.load(S_+'/rescue/w/pieces_mesh.npz'); pf=np.load(S_+'/rescue/w/fall.npz'); pv,pw,pF,pS=pz['V'],pz['W'],pz['F'],pz['S']; op=mesh('p',pv,pF,pz['UV'],None); T0=int(pf['T0'])
    hot=gm('hot',(1,.28,.05),.5,float(os.environ.get('HEAT',4))); lin=gm('lin',(1,.34,.08),.5,float(os.environ.get('HEAT',4))*2)
    for m_ in(om.data.materials[0],hot,lin): op.data.materials.append(m_)
    op.data.polygons.foreach_set('material_index',np.where(pS<4,0,pS-3).astype(np.int32)); lz=np.load(S_+'/rescue/w/slain_mesh.npz'); lv,lw,lF,lS=lz['V'],lz['W'],lz['F'],lz['S']; ol=mesh('l',lv,lF,lz['UV'],None); [ol.data.materials.append(m_) for m_ in(om.data.materials[0],hot)]; ol.data.polygons.foreach_set('material_index',(lS>2).astype(np.int32)); om.hide_render=True
    fn={q[0]:q[1] for q in NEW}[MOVE]
    for f in FR:
        def upd(o,vv,F_,show): # hidden triangles fall together in one point
            vv=vv.copy(); used=np.zeros(len(vv),bool); used[F_[show].ravel()]=1; vv[~used]=(0,0,-900); o.data.vertices.foreach_set('co',vv.astype(np.float32).ravel()); o.data.update()
        c1,c2,c3=(MOVE=='Slain')*np.array((f>=CUT[0],f>=CUT[1],f>=CUT[2]+2)); mv=skin(lv,lw,fn(float(min(f,150 if MOVE=='Slain' else 999)))); mv=put_m(mv) if MOVE=='Slain' else mv+np.array((-148,600,max(0,330*(1-(f/24.)**2)) if f<24 else 0)); upd(ol,mv,lF,np.isin(lS,[0]+([] if c1 else [1])+([] if c2 else [2])+([3] if c1 else [])+([4] if c2 else []))&(not c3))
        if c1: upd(op,put_m(skin(pv,pw,pf['M'][min(f-T0,len(pf['M'][0])-1)] if 0 else pf['M'][:,min(f-T0,pf['M'].shape[1]-1)])),pF,np.isin(pS,[1]+([2] if c2 else [])+([3,4,5] if c3 else []))|((pS==4)&c1&np.isin(np.arange(len(pS)),np.where(pS==4)[0][:94])))
        op.hide_render=not c1
        i=f-START; 
        if MOVE=='Slain' and i>-60:
            an,j,y0=('Rescue',min(i,258),YS) if i>=0 else ('Walk',(i+66)%33,YS-i*115/30.); v,b=knight(an,j,CX,y0); ok.data.vertices.foreach_set('co',v.astype(np.float32).ravel()); ok.data.update(); ok.hide_render=False; go.location=b.mean(0); gl.energy=6e4
        else: ok.hide_render=True; gl.energy=0
        for n in VIEWS: view(n); S.render.filepath=f'{OUT}_{MOVE}_{f:03d}_{n}.png'; bpy.ops.render.render(write_still=True)
