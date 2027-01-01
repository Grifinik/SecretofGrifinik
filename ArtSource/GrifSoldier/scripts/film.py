# film.py first last [step] : frames of a short film of the game model (stand, walk, three cuts, disappear) -> work/film/####.png  (24 pictures a second)
import bpy,sys,math,os,pickle,numpy as np; from view import *; from rig_ import SK; from sdf import fbm; from scipy.ndimage import gaussian_filter1d
F0,F1=int(sys.argv[1]),int(sys.argv[2]); ST=int(sys.argv[3]) if len(sys.argv)>3 else 1; K=1.055; FPS=24; RX,RY=[int(x) for x in os.environ.get('RES','960x720').split('x')]; rng=np.random.default_rng(5)
z=np.load('work/low.npz'); V,F,W,UV,p,B=z['v']/K,z['f'],z['w'],z['uv'],z['p'],[str(b) for b in z['bones']]; M=np.array([1,-1,1.]); Vm=V*M; R_=pickle.load(open('work/anims.pkl','rb')); R_={k.split('_')[-1]:v for k,v in R_.items()}; use=[(i,b) for i,b in enumerate(B) if W[:,i].max()>0]
def rm(q): x,y,z_,w=q; return np.array([[1-2*(y*y+z_*z_),2*(x*y-z_*w),2*(x*z_+y*w)],[2*(x*y+z_*w),1-2*(x*x+z_*z_),2*(y*z_-x*w)],[2*(x*z_-y*w),2*(y*z_+x*w),1-2*(x*x+y*y)]])
qs=p==3; V3=V[qs]
def pose(r):
    o=np.zeros_like(V); fw=np.array([0,r['fwd'],0])
    for i,b in use: R=rm(r['rot'][b])@rm(SK.W[b][0]).T; o+=W[:,i:i+1]*((Vm-SK.W[b][1])@R.T+r['pos'][b]+fw)
    c,s,e=r['sword']; e=e-s*(e@s); e/=np.linalg.norm(e); o[qs]=V3@np.stack([e,s,np.cross(e,s)],1).T+c+fw; return o,np.stack([c+fw+s*25,c+fw+s*103])
C_={}
def key(an,i):
    if (an,i) not in C_: C_[an,i]=pose(R_[an][i])
    return C_[an,i]
def at(an,t):      # any moment of an animation
    n=len(R_[an])-1; x=min(max(t*30,0),n); i=int(x); f=x-i; a=key(an,i)
    if f<1e-4: return a
    b=key(an,min(i+1,n)); return a[0]*(1-f)+b[0]*f,a[1]*(1-f)+b[1]*f
SPEED=72/.6/1.1; T1,T2,T3,T4=.7,2.9,6.9,7.1; END=T4+3.9; D1=SPEED*(T2-T1); D2=D1+222
def scene(t):
    t=max(t,0); sh=lambda a,d:(a[0]+np.array([0,d,0]),a[1]+np.array([0,d,0]))
    if t<T1: return at('Guard',t)
    if t<T2:
        a=sh(at('Walk',(t-T1)%1.1),SPEED*(t-T1)); w0=np.clip((t-T1)/.3,0,1); w1=np.clip((T2-t)/.3,0,1); w=min(w0,w1); w=w*w*(3-2*w)
        if w<1: g=sh(at('Guard',(T1 if w0<w1 else 0)),SPEED*(t-T1)); a=(a[0]*w+g[0]*(1-w),a[1]*w+g[1]*(1-w))
        return a
    if t<T3: return sh(at('Cuts',t-T2),D1)
    if t<T4: return sh(at('Guard',t-T3),D2)
    g=sh(at('Vanish',t-T4),D2); w=np.clip((t-T4)/.25,0,1); 
    if w<1: h=sh(at('Guard',.4*(1-w)),D2); g=(g[0]*w+h[0]*(1-w),g[1]*w+h[1]*(1-w))
    return g
SC={}
def S_(t):
    k=round(t*120)
    if k not in SC: SC[k]=scene(k/120)
    return SC[k]
o=mesh('k',V,F); me=o.data; uv=me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv',UV.astype(np.float32).ravel()); m=D.materials.new('k'); m.use_nodes=True; nt=m.node_tree; nd=nt.nodes.new; b=nt.nodes['Principled BSDF']; me.materials.append(m); L=nt.links.new
def tex(f,c): n=nd('ShaderNodeTexImage'); n.image=D.images.load(os.path.abspath(f'final/GrifSoldier_{f}.png')); n.image.colorspace_settings.name='sRGB' if c else 'Non-Color'; return n.outputs[0]
for f,i,c in(('BaseColor','Base Color',1),('Roughness','Roughness',0),('Metallic','Metallic',0)): L(tex(f,c),b.inputs[i])
nm=nd('ShaderNodeNormalMap'); nm.uv_map='UVMap'; L(tex('Normal',0),nm.inputs['Color']); L(nm.outputs[0],b.inputs['Normal'])
# he dissolves from the feet up: every point has its own moment
hz=V[:,2].copy(); hz[qs]=60+V3[:,1]*.5; OUT=T4+2.35+1.15*np.clip(hz/185,0,1)+.30*fbm(V,.10,3,9)+.12*fbm(V,.5,2,10); at_=me.attributes.new('Gl','FLOAT','POINT'); aa_=me.attributes.new('Al','FLOAT','POINT')
ag=nd('ShaderNodeAttribute'); ag.attribute_name='Gl'; al=nd('ShaderNodeAttribute'); al.attribute_name='Al'; em=nd('ShaderNodeEmission'); em.inputs[0].default_value=(1,.22,.02,1); mu=nd('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=3.6; L(ag.outputs['Fac'],mu.inputs[0]); L(mu.outputs[0],em.inputs[1]); e2=nd('ShaderNodeEmission'); L(tex('Emissive',1),e2.inputs[0]); e2.inputs[1].default_value=1.7; ad=nd('ShaderNodeAddShader'); a2=nd('ShaderNodeAddShader'); L(b.outputs[0],ad.inputs[0]); L(em.outputs[0],ad.inputs[1]); L(ad.outputs[0],a2.inputs[0]); L(e2.outputs[0],a2.inputs[1])
gt=nd('ShaderNodeMath'); gt.operation='GREATER_THAN'; gt.inputs[1].default_value=.5; L(al.outputs['Fac'],gt.inputs[0]); tr=nd('ShaderNodeBsdfTransparent'); mx=nd('ShaderNodeMixShader'); L(gt.outputs[0],mx.inputs[0]); L(tr.outputs[0],mx.inputs[1]); L(a2.outputs[0],mx.inputs[2]); L(mx.outputs[0],nt.nodes['Material Output'].inputs[0])
# particles: born on the glowing places, left behind in the air, rising
from PIL import Image
EI=np.asarray(Image.open('final/GrifSoldier_Emissive.png').convert('RGB').resize((1024,1024),Image.BOX)).astype(float)/255; uc=UV.mean(1); g_=EI[np.clip(((1-uc[:,1])*1024).astype(int),0,1023),np.clip((uc[:,0]*1024).astype(int),0,1023)]; g_=g_[:,0]*(g_[:,2]<.6); ar=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1); hd=p[F[:,0]]; wt=ar*(.04+g_)*np.where(hd==1,.05,np.where(hd==3,1.5,1))
def pts(n,w): f=rng.choice(len(F),n,p=w/w.sum()); u=rng.random((n,2)); u=np.where(u.sum(1)[:,None]>1,1-u,u); return F[f],np.concatenate([1-u.sum(1,keepdims=True),u],1)
NP=5200; pf,pb=pts(NP,wt); LIFE=rng.uniform(.35,1.25,NP); PH=rng.random(NP); JT=rng.normal(size=(NP,3)); RD=rng.uniform(.10,.34,NP)
NQ=15000; qf,qb=pts(NQ,ar); QT=(OUT[qf]*qb).sum(1); QL=rng.uniform(.5,1.6,NQ); QJ=rng.normal(size=(NQ,3)); QR=rng.uniform(.12,.45,NQ)
def on(t,f,b_):
    P=np.empty((len(f),3)); q=np.round(t*60).astype(int)
    for k in np.unique(q): i=q==k; v=S_(k/60)[0]; P[i]=(v[f[i]]*b_[i][...,None]).sum(1)
    return P
swirl=lambda P,t:np.stack([fbm(P+np.array([0,0,-20*t]),.045,2,s) for s in(21,22,23)],1)
pm=D.materials.new('pt'); pm.use_nodes=True; t_=pm.node_tree; t_.nodes.clear(); e=t_.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(1,.24,.03,1); e.inputs[1].default_value=9; q=t_.nodes.new('ShaderNodeOutputMaterial'); t_.links.new(e.outputs[0],q.inputs[0])
def cloud(P,R):
    for x in [x for x in D.objects if x.name.startswith('pc')]: d=x.data; D.objects.remove(x); D.pointclouds.remove(d)
    pc=D.pointclouds.new('pc'); pc.resize(len(P)); pc.attributes['position'].data.foreach_set('vector',(P*M).astype(np.float32).ravel()); r=pc.attributes.get('radius') or pc.attributes.new('radius','FLOAT','POINT'); r.data.foreach_set('value',R.astype(np.float32)); pc.materials.append(pm); S.collection.objects.link(D.objects.new('pc',pc))
# the light the blade leaves behind
NR=30; rf=[[i,i+1,i+NR+1] for i in range(NR-1)]+[[i,i+NR+1,i+NR] for i in range(NR-1)]; rb=mesh('rib',np.zeros((NR*2,3)),np.array(rf)); ra=rb.data.attributes.new('Tr','FLOAT','POINT'); rmt=D.materials.new('rib'); rmt.use_nodes=True; t_=rmt.node_tree; t_.nodes.clear(); x=t_.nodes.new; a=x('ShaderNodeAttribute'); a.attribute_name='Tr'; e=x('ShaderNodeEmission'); e.inputs[0].default_value=(1,.27,.035,1); e.inputs[1].default_value=2.6; tb=x('ShaderNodeBsdfTransparent'); mm=x('ShaderNodeMixShader'); ou=x('ShaderNodeOutputMaterial'); t_.links.new(a.outputs['Fac'],mm.inputs[0]); t_.links.new(tb.outputs[0],mm.inputs[1]); t_.links.new(e.outputs[0],mm.inputs[2]); t_.links.new(mm.outputs[0],ou.inputs[0]); rb.data.materials.append(rmt); rb.visible_shadow=False
BLT=np.arange(0,int(END*30)+2)/30; BLP=gaussian_filter1d(np.stack([scene(x)[1] for x in BLT]),.55,axis=0); from scipy.interpolate import CubicSpline; BLC=CubicSpline(BLT,BLP,axis=0); bl=lambda x:BLC(min(x,END))
def ribbon(t):
    ts=[max(0,t-k/150) for k in range(NR)]; E=np.stack([bl(x) for x in ts]); sp_=np.array([np.linalg.norm(bl(x)[1]-bl(max(0,x-1/60))[1])*60 for x in ts]); k=np.clip((sp_-420)/900,0,1)*(t<T3); fd=(1-np.arange(NR)/(NR-1))**1.7*k; k=k.max(); rb.data.vertices.foreach_set('co',(np.concatenate([E[:,0]*.45+E[:,1]*.55,E[:,1]])*M).astype(np.float32).ravel()); ra.data.foreach_set('value',np.concatenate([fd*0,fd*.50]).astype(np.float32)); rb.data.update(); rb.hide_render=bool(k<=0)
fl=mesh('g',np.array([[-3000,-3000,0],[3000,-3000,0],[3000,3000,0],[-3000,3000,0.]]),np.array([[0,1,2],[0,2,3]])); fl.data.materials.append(mat('gm',(.045,.047,.052),.42)); lm=mat('lm',(.012,.012,.013),.8)
for i in range(-22,8): q=mesh('l',np.array([[-900,i*60-.7,.1],[900,i*60-.7,.1],[900,i*60+.7,.1],[-900,i*60+.7,.1]]),np.array([[0,1,2],[0,2,3]])); q.data.materials.append(lm)
wl=mesh('w',np.array([[-260,-2500,-1],[-260,1500,-1],[-260,1500,600],[-260,-2500,600.]]),np.array([[0,1,2],[0,2,3]])); wl.data.materials.append(mat('wm',(.075,.080,.088),.7))
w=D.worlds.new('W'); S.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(.35,.42,.55,1); bg.inputs[1].default_value=.16
S.render.engine='CYCLES'; S.cycles.samples=int(os.environ.get('SPP',9)); S.cycles.use_denoising=True; S.cycles.max_bounces=2; S.cycles.transparent_max_bounces=10; S.render.use_persistent_data=True; S.render.threads_mode='FIXED'; S.render.threads=int(os.environ.get('THR',2)); S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.render.resolution_x,S.render.resolution_y=RX,RY; S.cycles.seed=3
cam=D.objects.new('C',D.cameras.new('C')); S.collection.objects.link(cam); S.camera=cam; cam.data.lens=56; cam.data.clip_end=9999
def lamp(size,pw,col): l=D.lights.new('L','AREA'); l.size=size; l.energy=pw; l.color=col; x=D.objects.new('L',l); S.collection.objects.link(x); return x
k1,k2=lamp(260,9.0e5,(.78,.87,1)),lamp(160,6.0e5,(.7,.82,1)); gl=D.lights.new('g','POINT'); gl.color=(1,.34,.07); gl.shadow_soft_size=30; go=D.objects.new('g',gl); S.collection.objects.link(go); go.visible_camera=False
n=int(END*FPS)+1; cy=np.array([S_(i/FPS)[0][~qs][:,1].mean() for i in range(0,n,4)]) if False else None
def track(t): return np.interp(t,[0,T1,T2,T2+.4,T2+1.3,T2+2.3,T2+3.6,END],[0,0,D1,D1+4,D1+108,D1+178,D2,D2])
xs=np.arange(-60,n+60)/FPS; cyv=gaussian_filter1d(np.array([track(x) for x in xs]),9)
os.makedirs('work/film',exist_ok=True)
for f in range(F0,min(F1,n),ST):
    if os.path.exists(f'work/film/{f:04d}.png'): continue
    t=f/FPS; v,_=S_(t); me.vertices.foreach_set('co',(v*M).astype(np.float32).ravel()); me.update(); aa_.data.foreach_set('value',np.clip((OUT-t)*8+.5,0,1).astype(np.float32)); at_.data.foreach_set('value',np.exp(-np.clip(OUT-t,0,9)/.055).astype(np.float32)*(t>T4+1)); o.hide_render=bool(t>OUT.max()+.05)
    age=((t/LIFE+PH)%1); bt=t-age*LIFE; P0=on(np.maximum(bt,0),pf,pb); ok=(bt<(OUT[pf]*pb).sum(1)); s_=(age*LIFE)[:,None]; P=P0+np.array([0,-3,16.])*s_+JT*3.0*s_+swirl(P0,t)*26*s_; R=RD*np.sin(np.pi*np.clip(age*.92+.08,0,1))**.6*ok
    q_=(t>=QT)&(t<QT+QL)
    if q_.any(): s2=(t-QT[q_])[:,None]; Q0=on(QT[q_],qf[q_],qb[q_]); Q=Q0+np.array([0,0,55.])*s2+QJ[q_]*7*s2+swirl(Q0,t)*70*s2; P=np.concatenate([P,Q]); R=np.concatenate([R,QR[q_]*(1-s2[:,0]/QL[q_])**.7])
    k_=R>.02; cloud(P[k_],R[k_]); ribbon(t); y=-cyv[f+60]; c=Vector((0,y-14,98)); cam.location=c+Vector((400,-370,30)); cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
    for l,a in((k1,(480,-420,330)),(k2,(-150,380,360))): l.location=c+Vector(a); l.rotation_euler=(-Vector(a)).to_track_quat('-Z','Y').to_euler()
    lf=float(np.clip((OUT>t).mean()+.6*q_.mean(),0,1)); gl.energy=2.2e4*lf; go.location=(30,y-46,105); S.render.filepath=os.path.abspath(f'work/film/{f:04d}.png'); bpy.ops.render.render(write_still=True)
