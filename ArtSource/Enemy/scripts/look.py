# look.py mesh.npz out.jpg views [WxH] : the enemy soldier in colour. views: front,back,head,... ; env POSE=pickle of bone transforms
import bpy,sys,math,os; from view import *; from PIL import Image; from scipy.spatial import cKDTree; from sdf import fbm,ss; from rast import vnormals
z=np.load(sys.argv[1]); out=sys.argv[2]; views=sys.argv[3].split(','); RW,RH=[int(x) for x in (sys.argv[4] if len(sys.argv)>4 else '600x860').split('x')]; spp=int(os.environ.get('SPP',12))
V=z['v'].astype(float); Fc=z['f']; p=z['p']; sc=float(z['sc']); N=np.asarray(vnormals(V,Fc),float); cur=[str(c) for c in z['cur']]; g=np.array(cur)[z['near'].argmin(1)]; n=len(V)
cv=np.zeros(n)
for q in range(5):
    I=np.where(p==q)[0]; st=max(1,int(round(4*(1.0/sc)**2))); U=V[I]; T=cKDTree(U[::st]); _,J=T.query(U,k=30,workers=3); cv[I]=((U-U[::st][J].mean(1))*N[I]).sum(1)
PUR,CLO,DRK,YEL=[np.array(c) for c in((.105,.026,.235),(.046,.013,.100),(.013,.011,.018),(.86,.46,.012))]
nz=fbm(V,.10,4,3); nf=fbm(V,.7,3,4); col=np.empty((n,3)); ro=np.full(n,.45); me_=np.zeros(n); gl=np.zeros(n); cl=np.zeros(n)
def put(m,c,r,mt=0.,k=0.): col[m]=c; ro[m]=r; me_[m]=mt; cl[m]=k
put(p==0,DRK*2.2,.32,.35); put(p==1,DRK*1.2,.5); put(p==2,CLO,.85,0,1); put(p==3,PUR,.36,.55); put(p==4,CLO,.85,0,1); put((p==3)&((g=='belt')|(g=='tank')),DRK*1.5,.5,.2); put((p==3)&(g=='collar'),PUR*.62,.42,.45)
b=(g=='tank')&(p==3)&(V[:,1]>19.4)&(np.abs(V[:,0])<9.3); put(b,PUR*.9,.33,.5)
EL=os.environ.get('ELITE'); GOLD=np.array([.70,.36,.045])
if EL: put(p==0,GOLD,.30,.95); put((p==1),DRK*1.2,.5); k_=(p==3)&np.isin(g,['chest','arm','leg','guard','thigh','collar']); col[k_]=np.array([.036,.0095,.088]); ro[k_]=.30; me_[k_]=.45; col[(p==3)&(g=='collar')]=np.array([.020,.007,.045]); col[p==2]=CLO*.62; col[p==4]=CLO*.62
m=(p==3)&(g=='chest')&(V[:,2]<127.8); lowp=m
if not EL: col[m]=PUR*.55
sc_=ss(.30,.46,fbm(V*np.array([1,1,.16]),1.7,3,31))*ss(-.1,.25,nz); ed=np.clip(ss(.22,.50,cv)*np.clip(.40+1.7*nf,0,1)+.22*sc_*(p==3),0,1)*((p==0)|(p==3))*(1-.75*((p==3)&(g=='guard'))); W=np.array([.42,.36,.46]); col=col*(1-.55*ed[:,None])+W*.55*ed[:,None]; ro=ro-.06*ed
ro=np.clip(ro+.16*nf+.14*nz,.2,1); col*=(1+(.38-.20*(p==0)*bool(EL))*nz+.22*nf)[:,None]; dirt=ss(70,8,V[:,2]+20*nz)*.35; col=col*(1-dirt[:,None])+np.array([.035,.03,.03])*dirt[:,None]
sm=ss(.16,.03,z['seam']); col*=(1-.85*sm)[:,None]; vn=ss(.16,.0,z['vent']); col*=(1-.9*vn)[:,None]
ln=ss(.10,.0,z['line'])*(p!=0); ln0=ss(.10,.0,z['line'])*(p==0); rimh=(p==2)*ss(.62,.40,z['aux'])*(z['aux']<3); hem=(p==4)*ss(.95,.70,z['aux']); lens=ss(.10,.0,z['lens']); rimg=((p==3)&(g=='guard')&(V[:,2]>150))*ss(1.45,1.2,164.0-V[:,2]) if EL else 0.; y=np.clip(ln+rimh+hem+rimg,0,1); col=col*(1-y[:,None])+YEL*(1+.35*nz[:,None]-.35*ss(.1,.5,nf)[:,None])*y[:,None]; ro=ro*(1-y)+.45*y; me_*=1-y; gl=lens*1.0+.25*ln0+.0*ln
if EL:
    tr=ss(.13,.03,z['trim'])*(p==3)
    def poly(u,v,pts):
        d=np.full(len(u),1e9); s=np.ones(len(u)); P_=np.c_[u,v]
        for a_,b_ in zip(pts,pts[1:]+pts[:1]):
            a_,b_=np.array(a_,float),np.array(b_,float); e_=b_-a_; w_=P_-a_; q_=w_-np.clip((w_@e_)/(e_@e_),0,1)[:,None]*e_; d=np.minimum(d,(q_**2).sum(1)); c1=P_[:,1]>=a_[1]; c2=P_[:,1]<b_[1]; c3=e_[0]*w_[:,1]>e_[1]*w_[:,0]; fl=(c1&c2&c3)|(~c1&~c2&~c3); s=np.where(fl,-s,s)
        return np.sqrt(d)*s
    ban=(p==4)&(V[:,1]<-14)&(np.abs(V[:,0])<11); i_=np.flatnonzero(ban); S_=5.2; u_=np.abs(V[i_,0])/S_; v_=(V[i_,2]-72)/S_; dy=poly(u_,v_,[(.10,-.20),(.30,-.22),(.62,.02),(1.0,.42),(.52,.24),(.22,.06)])*S_; ds=np.abs(poly(u_,v_,[(-.1,-1.25),(0,-1.25),(1.35,-.35),(1.35,.95),(0,.62),(-.1,.62)])*S_)
    ds=np.where((u_<.08)&(v_>-1.1)&(v_<.5),9,ds); g_=np.maximum(ss(.10,-.05,dy),ss(.40,.28,ds)); g_=np.maximum(g_,ss(.22,.12,np.abs(z['aux'][i_]-1.75))); tr[i_]=np.maximum(tr[i_],g_*.92)
    GO=np.array([.72,.37,.05]); ck=(p==4)*.45; col=col*(1-tr[:,None])+GO*(1+.30*nz-.35*ss(.15,.5,nf))[:,None]*tr[:,None]*(1-.15*ck[:,None]); ro=ro*(1-tr)+(.30+.12*nf+.35*ck)*tr; me_=me_*(1-tr)+(1-ck)*tr*.95
col=np.clip(col,0,1); GLC=np.array([1,.55,.035]); col=np.where(gl[:,None]>.4,.01,col)
if os.environ.get('LOOKOUT'): np.savez(os.environ['LOOKOUT'],V=V.astype(np.float32),N=N.astype(np.float32),p=p,A=np.concatenate([col,ro[:,None],me_[:,None],gl[:,None],cl[:,None],cv[:,None]],1).astype(np.float32)); sys.exit()
bs=np.load('work/Guard.npz'); bn=[str(x) for x in bs['bones']]; c=bs['c']; bw=np.array([bs['w'][c==i].sum(0).argmax() if (c==i).any() else 0 for i in range(c.max()+1)]); keep=np.array([i in(8,22) or bn[bw[i]].startswith(('hand_','thumb','index','middle','ring','pinky','foot','ball','calf','thigh')) for i in range(c.max()+1)])[c]; bf=bs['f'][keep[bs['f'][:,0]]]; bv=bs['v'].astype(float); buv=bs['uv'][keep[bs['f'][:,0]]]
if os.environ.get('POSE'):
    import pickle; from posing import skin_base,skin_new; Rr=pickle.load(open(os.environ['POSE'],'rb')); V=skin_new(V,p,g,z,Rr); bv=skin_base(bv,bs['w'],bn,Rr)
o=mesh('new',V,Fc); at=o.data
for nme,a in(('Ro',ro),('Me',me_),('Gl',gl),('Cl',cl)): x=at.attributes.new(nme,'FLOAT','POINT'); x.data.foreach_set('value',np.asarray(a,np.float32))
x=at.color_attributes.new('Col','FLOAT_COLOR','POINT'); x.data.foreach_set('color',np.concatenate([col,np.ones((n,1))],1).astype(np.float32).ravel())
mt=D.materials.new('n'); mt.use_nodes=True; nt=mt.node_tree; nd=nt.nodes.new; L=nt.links.new; bd=nt.nodes['Principled BSDF']; A={}
for k in('Col','Ro','Me','Gl','Cl'): a=nd('ShaderNodeAttribute'); a.attribute_name=k; A[k]=a.outputs['Color' if k=='Col' else 'Fac']
L(A['Col'],bd.inputs['Base Color']); L(A['Ro'],bd.inputs['Roughness']); L(A['Me'],bd.inputs['Metallic']); bd.inputs['Emission Color'].default_value=(1,.47,.014,1); mm=nd('ShaderNodeMath'); mm.operation='MULTIPLY'; mm.inputs[1].default_value=1.05; L(A['Gl'],mm.inputs[0]); L(mm.outputs[0],bd.inputs['Emission Strength'])
tc=nd('ShaderNodeTexCoord'); no=nd('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=2.6; no.inputs['Detail'].default_value=6; L(tc.outputs['Object'],no.inputs['Vector']); bu=nd('ShaderNodeBump'); bu.inputs['Distance'].default_value=.25; ms=nd('ShaderNodeMath'); ms.operation='MULTIPLY_ADD'; ms.inputs[1].default_value=.55; ms.inputs[2].default_value=.05; L(A['Cl'],ms.inputs[0]); L(ms.outputs[0],bu.inputs['Strength']); L(no.outputs[0],bu.inputs['Height']); L(bu.outputs[0],bd.inputs['Normal']); o.data.materials.append(mt)
# the uniform, boots and gloves: the guard's textures in purple
G='/home/user/SecretofGrifinik/ArtSource/Guard/v2/Guard_'
if not os.path.exists('work/base_bc.png'):
    im=np.asarray(Image.open(G+'BaseColor.png').convert('RGB').resize((2048,2048),Image.LANCZOS)).astype(np.float32)/255; li=np.where(im<.04045,im/12.92,((im+.055)/1.055)**2.4); lu=li@np.array([.2126,.7152,.0722]); k=ss(.10,.28,lu)[...,None]; c1=CLO*1.35*(lu[...,None]/.45); c2=np.array([.95,.80,1.25])*lu[...,None]*.9; r=c1*k+c2*(1-k); Image.fromarray((np.clip(np.where(r<.0031308,r*12.92,1.055*np.clip(r,1e-6,None)**(1/2.4)-.055),0,1)*255+.5).astype(np.uint8)).save('work/base_bc.png')
u,inv=np.unique(bf,return_inverse=True); ob=mesh('base',bv[u],inv.reshape(-1,3)); uvl=ob.data.uv_layers.new(name='UVMap'); uvl.data.foreach_set('uv',buv.astype(np.float32).ravel()); mb=D.materials.new('b'); mb.use_nodes=True; nt=mb.node_tree; b_=nt.nodes['Principled BSDF']
def tex(f,cs): q=nt.nodes.new('ShaderNodeTexImage'); q.image=D.images.load(os.path.abspath(f)); q.image.colorspace_settings.name='sRGB' if cs else 'Non-Color'; return q.outputs[0]
nt.links.new(tex('work/base_bc.png',1),b_.inputs['Base Color']); nt.links.new(tex(G+'Roughness.png',0),b_.inputs['Roughness']); nt.links.new(tex(G+'Metallic.png',0),b_.inputs['Metallic']); nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex(G+'Normal.png',0),nm.inputs['Color']); nt.links.new(nm.outputs[0],b_.inputs['Normal']); ob.data.materials.append(mb)
if os.environ.get('GUN'): exec(open('gun.py').read())
gr=mesh('g',np.array([[-3000,-3000,0],[3000,-3000,0],[3000,3000,0],[-3000,3000,0.]]),np.array([[0,1,2],[0,2,3]])); gr.data.materials.append(mat('gm',(.10,.10,.115),.55))
w=D.worlds.new('W'); S.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(.42,.46,.56,1); bg.inputs[1].default_value=.32
S.render.engine='CYCLES'; S.cycles.samples=spp; S.cycles.use_denoising=True; S.cycles.max_bounces=4; S.render.use_persistent_data=True; S.render.threads_mode='FIXED'; S.render.threads=int(os.environ.get('THR',4)); S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.render.resolution_x,S.render.resolution_y=RW,RH
VW={'front':((3,0,95),900,-24,4,142),'fr2':((0,0,95),900,34,4,142),'back':((-3,0,95),900,154,6,142),'side':((0,0,96),900,-90,3,112),'head':((2,-2,164),420,-22,2,215),'headf':((0,-2,163),420,-3,0,190),'headb':((0,2,150),420,150,8,150),'chest':((0,-4,130),420,-24,4,150),'three':((0,0,96),900,-28,4,112)}
sp=lambda a,e:Vector((math.sin(math.radians(a))*math.cos(math.radians(e)),-math.cos(math.radians(a))*math.cos(math.radians(e)),math.sin(math.radians(e))))
cam=D.objects.new('C',D.cameras.new('C')); S.collection.objects.link(cam); S.camera=cam; cam.data.clip_end=9999; ims=[]; K_=[light((0,0,1),(0,0,0),s_,1,c_) for s_,c_ in((240,(1,.97,.93)),(170,(.78,.86,1)),(150,(.95,.9,1)))]
for v in views:
    c_,d,az,el,ln=VW[v]; c_=Vector(c_); cam.location=c_+sp(az,el)*d; cam.rotation_euler=(c_-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.lens=ln
    for l,(a,e,pw) in zip(K_,((az-48,42,5.2e6),(az+140,32,5.5e6),(az+70,18,1.3e6))): l.location=c_+sp(a,e)*750; l.rotation_euler=(c_-l.location).to_track_quat('-Z','Y').to_euler(); l.data.energy=pw*.5
    S.render.filepath=os.path.abspath(out+'_t.png'); bpy.ops.render.render(write_still=True); ims.append(Image.open(out+'_t.png').convert('RGB').copy())
sh=Image.new('RGB',(RW*len(ims),RH)); [sh.paste(i,(RW*k,0)) for k,i in enumerate(ims)]; sh.save(out,quality=90)
