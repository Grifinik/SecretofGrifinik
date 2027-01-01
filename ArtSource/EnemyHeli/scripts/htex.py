# htex.py [res] : UVs + painted textures of the helicopter -> work/low.npz, final/EnemyHeli_*.png
import sys,time,os,math; t0=time.time(); os.environ.setdefault('NT','4'); from rast import *; import xatlas; from scipy.spatial import cKDTree; from scipy import ndimage as nd; from scipy.interpolate import PchipInterpolator; from sdf import fbm,ss; from PIL import ImageDraw,ImageFont
RES=int(sys.argv[1]) if len(sys.argv)>1 else 2048; tick=lambda s:print(f'[{time.time()-t0:5.1f}] {s}',flush=True); PUR,BLK,MET,GLW,RUB,GLS=range(6)
z=np.load('work/geo.npz'); V,F,N,C,Q,G=z['v'].astype(float),z['f'],z['n'].astype(float),z['c'],z['q'],z['g']; E=z['e']; TAG=z['tag']; tg=TAG[Q]; GN=[str(x) for x in z['gn']]; norm=lambda a:a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-9)
if not os.path.exists('work/uv.npz') or os.path.getmtime('work/uv.npz')<os.path.getmtime('work/geo.npz'):
    sc=np.ones(len(F)); sc[G==GN.index('ROTOR')]=.62; sc[C==RUB]=.7; sc[(C==BLK)&(tg!='rotor')]=.8; sc[(C==MET)]=.75; sc[C==GLS]=.8; sc[np.isin(tg,['can'])&(C==PUR)]=1.0; sc[(tg=='store')]=.8
    a=xatlas.Atlas(); info=[]
    for s_ in np.unique(sc): fi=np.where(sc==s_)[0]; u,inv=np.unique(F[fi],return_inverse=True); a.add_mesh((V[u]*s_).astype(np.float32),inv.reshape(-1,3).astype(np.uint32)); info.append((fi,u))
    co=xatlas.ChartOptions(); co.max_iterations=2; co.normal_deviation_weight=1.0; co.max_cost=3.0; po=xatlas.PackOptions(); po.resolution=4096; po.padding=5; po.bilinear=True; a.generate(co,po); UV=np.zeros((len(F),3,2))
    for k,(fi,u) in enumerate(info): vm,ix,uv=a[k]; assert (np.sort(u[vm[ix]],1)==np.sort(F[fi],1)).all(); UV[fi]=uv[ix]
    print('charts',a.chart_count,'use',round(a.utilization,3),a.width,a.height,'atlases',a.atlas_count); np.savez('work/uv.npz',uv=UV)
UV=np.load('work/uv.npz')['uv']; tick('uv')
P2=np.concatenate([UV.reshape(-1,2)*RES,np.ones((len(F)*3,1))],1).astype(np.float32); _,T,B=zbuf(P2,np.arange(len(F)*3,dtype=np.int32).reshape(-1,3),RES,RES); ok=T>=0; idx=np.flatnonzero(ok); t=T.ravel()[idx]; b=B.reshape(-1,2)[idx].astype(float); w=np.c_[1-b.sum(1),b]; P=(V[F[t]]*w[...,None]).sum(1); Nl=norm((N[t]*w[...,None]).sum(1)); c=C[t]; q=Q[t]; T_=tg[t]; tick(f'texels {len(t)/1e6:.1f}M {ok.mean():.3f}')
e1,e2=V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]; d1,d2=UV[:,1]-UV[:,0],UV[:,2]-UV[:,0]; r=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; r=np.where(np.abs(r)<1e-14,1e-14,r); Tg=(e1*d2[:,1:]-e2*d1[:,1:])/r[:,None]; Bg=(e2*d1[:,:1]-e1*d2[:,:1])/r[:,None]; Tt=norm(Tg[t]); Tt=norm(Tt-Nl*(Tt*Nl).sum(1,keepdims=True)); Bt=np.cross(Nl,Tt); Bt*=np.sign((Bt*Bg[t]).sum(1,keepdims=True)); cm=float(np.median(np.sqrt(np.linalg.norm(np.cross(e1,e2),axis=1)/np.maximum(np.abs(r),1e-14)))/RES); tick(f'cm per texel {cm:.3f}')
X,Y,Z=P.T; nx,ny,nz=Nl.T; ax,ay,az=np.abs(Nl).T; is_=lambda *a:np.isin(T_,a)
line=lambda d,w_:1-ss(w_*.5,w_*.5+cm*.9,np.abs(d))
# ------------------------------------------------ the hull's own lines, they follow its corners
src=open('heli.py').read(); i=src.index('HULL=hull(')+10; R=np.array(eval(src[i:src.index("],'PUR'",i)+1]),float); R=R[np.argsort(R[:,0])]; pf=PchipInterpolator(R[:,0],R[:,1:],axis=0)
hx=np.clip(X,R[0,0],R[-1,0]); H=pf(hx); zb,ym,zm,ys,zs,yt,zt=H[:,1],H[:,2],H[:,3],H[:,4],H[:,5],H[:,6],H[:,7]
pan=np.zeros(len(X)); riv=np.zeros(len(X)); body=is_('hull')&(c==PUR)
ST=np.array([552,498,442,388,330,268,206,140,74,8,-58,-124,-186,-240,-296,-352,-420,-492,-566,-640,-706]); 
def rivets(d,al,off,sp,rr): u=np.abs(((al/sp)%1)-.5)*sp; return 1-ss(rr-cm*.6,rr+cm*.5,np.hypot(np.abs(d)-off,u))
def stations(m,ST,al,wd=.55):
    k=np.flatnonzero(m); d=np.min(np.abs(X[k][:,None]-ST[None]),1) if len(k)<4e6 else np.minimum.reduce([np.abs(X[k]-s_) for s_ in ST]); pan[k]=np.maximum(pan[k],line(d,wd)); riv[k]=np.maximum(riv[k],rivets(d,al[k],2.0,3.6,.5))
def along(m,d,wd=.55,rv=True,sp=3.6): k=np.flatnonzero(m); pan[k]=np.maximum(pan[k],line(d[k],wd)); riv[k]=np.maximum(riv[k],rivets(d[k],X[k],2.0,sp,.5)) if rv else riv[k]
stations(body&(ax<.8),ST,np.where(ay>.5,Z,Y))
f1=(Z-zm)/np.maximum(zs-zm,1); f0=(Z-zb)/np.maximum(zm-zb,1); f2=(Z-zs)/np.maximum(zt-zs,1); side=ay>.45
along(body&side&(X<440),(f1-.52)*(zs-zm)); along(body&(Z<zm)&(X<500),(f0-.45)*(zm-zb)); along(body&(Z>zs)&(X<-190),(f2-.55)*(zt-zs)); along(body&(nz>.6)&(X<-200),np.abs(Y)-.0,rv=False)
dk=is_('deck')&(c==PUR); stations(dk,np.array([60,14,-46,-104,-160,-214,-270]),np.where(ay>.5,Z,Y)); along(dk&side,Z-268)
en=is_('eng')&(c==PUR); stations(en&(ax<.7),np.array([44,-4,-58,-112]),np.where(ay>.5,Z,Y)); along(en&(nz>.6),np.abs(Y)-80)
wg=is_('wing')&(c==PUR)&(az>.5); k=np.flatnonzero(wg)
for y_ in(66,98,146,172,214): d=np.abs(Y[k])-y_; pan[k]=np.maximum(pan[k],line(d,.5)); riv[k]=np.maximum(riv[k],rivets(d,X[k],1.8,3.4,.48))
xl=np.interp(np.abs(Y),[70,236],[64,26]); xt=np.interp(np.abs(Y),[70,236],[-62,-52])
for f_ in(.22,.72): d=(X[k]-(xl[k]+(xt[k]-xl[k])*f_)); pan[k]=np.maximum(pan[k],line(d,.5)); riv[k]=np.maximum(riv[k],rivets(d,Y[k],1.8,3.4,.48))
fn=is_('fin')&(c==PUR); k=np.flatnonzero(fn&(ay>.6)&(Z>322))
for z_ in(334,366,402,436): d=Z[k]-z_; pan[k]=np.maximum(pan[k],line(d,.5)); riv[k]=np.maximum(riv[k],rivets(d,X[k],1.8,3.4,.48))
rg=is_('ring')&(c==PUR); rr=np.hypot(X+812,Z-268); an=np.degrees(np.arctan2(Z-268,X+812)); k=np.flatnonzero(rg)
for a_ in range(0,360,45): d=((an[k]-a_-22+180)%360-180)*np.pi/180*rr[k]; pan[k]=np.maximum(pan[k],line(d,.5)); riv[k]=np.maximum(riv[k],rivets(d,rr[k],1.8,3.4,.48))
tick('panels')
# ------------------------------------------------ noise, edges
nz1=fbm(P,.012,3,7); g=fbm(P,.06,3,6); g2=fbm(P,.35,3,5); st=fbm(P*np.array([1,1,.045]),.22,3,9); sr=fbm(P*np.array([.10,1,1.6]),.55,2,11); tick('noise')
de=np.full(len(P),30.)
for k_ in range(6): m=c==k_; ek=E[E[:,3]==k_][:,:3]; de[m]=cKDTree(ek).query(P[m],distance_upper_bound=12.,workers=4)[0] if len(ek) and m.any() else 30.
de=np.minimum(de,30); tick('edges')
import bpy
AR=2048
if not os.path.exists('work/ao.npy') or os.path.getmtime('work/ao.npy')<os.path.getmtime('work/uv.npz'):
    bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; me=bpy.data.meshes.new('r'); me.from_pydata(V.tolist(),[],F.tolist()); u=me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv',UV.astype(np.float32).ravel()); o=bpy.data.objects.new('r',me); S.collection.objects.link(o); me.shade_smooth(); me.normals_split_custom_set([tuple(x) for x in N.reshape(-1,3)]); mt=bpy.data.materials.new('m'); mt.use_nodes=True; im=bpy.data.images.new('ao',AR,AR,float_buffer=True); nn=mt.node_tree.nodes.new('ShaderNodeTexImage'); nn.image=im; mt.node_tree.nodes.active=nn; me.materials.append(mt); S.world=bpy.data.worlds.new('W'); S.world.light_settings.distance=60; S.render.engine='CYCLES'; S.cycles.samples=20; S.render.bake.margin=6; o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.bake(type='AO'); a=np.array(im.pixels[:],np.float32).reshape(AR,AR,4)[...,0]; np.save('work/ao.npy',nd.gaussian_filter(a,1.1))
ao=np.load('work/ao.npy'); uvp=(UV[t]*w[...,None]).sum(1)*AR-.5; ao=np.clip(nd.map_coordinates(ao,[uvp[:,1],uvp[:,0]],order=1,mode='nearest'),0,1); rot=is_('rotor'); ao=np.where(rot,.5+.5*ao,ao); tick('ao')
# ------------------------------------------------ colours
BASE=np.array([(.062,.018,.135),(.016,.0145,.019),(.10,.098,.105),(1,.45,.02),(.013,.0125,.014),(.40,.20,.030)]); RO=np.array([.44,.55,.36,.30,.86,.09]); ME=np.array([.0,.0,.92,0,0,1.0]); ROT=1; YEL=np.array([.80,.40,.010])
col=BASE[c]*(1+.26*nz1+.16*g+.10*g2)[:,None]; ro=RO[c]+.10*g+.08*g2+.20*(is_('rotor')&(c==BLK)); me=ME[c].copy()
# the belly is darker, with a sharp slanted border; a yellow line runs above it
cut=np.interp(X,[-742,-420,-250,-60,120,330,470,580],[214,206,186,128,112,112,124,136]); dark=(body|(is_('plate')&(c==PUR)))*ss(.4,-.4,Z-cut)
col=col*(1-dark[:,None])+np.array([.017,.010,.030])*dark[:,None]*(1+.3*nz1[:,None])
yl=np.zeros(len(X)); bp=body|(is_('plate')&(c==PUR)); m=bp&(X>-700)&(X<455); yl[m]=np.maximum(yl[m],line(Z[m]-cut[m]-1.6,2.2))
sl=X+(Z-228)*.55; m=body&(X<-480); yl[m]=np.maximum(yl[m],np.maximum(line(sl[m]+588,12),line(sl[m]+612,4.5)))          # rings round the boom
m=is_('eng')&(c==PUR); sx=X+(Z-262)*.5; yl[m]=np.maximum(yl[m],line(sx[m]-66,4.6)); m=m&(ay>.8); yl[m]=np.maximum(yl[m],line(sx[m]+96,3.0))
m=wg; yl[m]=np.maximum(yl[m],np.maximum(line(np.abs(Y[m])-226,9),line(np.abs(Y[m])-216,2.2))); m=is_('wing')&(c==PUR)&(nx>.6)&(np.abs(Y)>70); 
m=fn&(Z>322); yl[m]=np.maximum(yl[m],np.maximum(ss(436.4,437,Z[m]+(X[m]+870)*.18),line(Z[m]+(X[m]+870)*.18-429,2.6))); m=is_('fin')&(c==PUR)&(Z<300)&(np.abs(Y)>60)&(ay>.7); yl[m]=np.maximum(yl[m],ss(262,262.6,Z[m]))
m=is_('fin')&(c==PUR)&(Z<300)&(np.abs(Y)<104)&(az>.6); yl[m]=np.maximum(yl[m],line(np.abs(Y[m])-92,7))
hz=((an/12)%1); m=rg&(ay>.35)&(rr<70); yl[m]=np.maximum(yl[m],ss(0,.05,hz[m]-.5)*ss(1,.95,hz[m]))                           # danger stripes round the fan
m=is_('store')&(c==PUR); yl[m]=np.maximum(yl[m],np.maximum(line(X[m]-54,3.0),line(X[m]-48,1.2)))
r3=np.hypot(X,Y); m=rot&(c==BLK); yl[m]=np.maximum(yl[m],np.maximum(line(r3[m]-606,26),line(r3[m]-560,7)))
m=is_('can')&(c==PUR); 
# the sign of their people: two slanted eyes
def poly(u,v,pts):
    d=np.full(len(u),1e9); s=np.ones(len(u)); p=np.c_[u,v]
    for a_,b_ in zip(pts,pts[1:]+pts[:1]):
        a_,b_=np.array(a_,float),np.array(b_,float); e_=b_-a_; w_=p-a_; q_=w_-np.clip((w_@e_)/(e_@e_),0,1)[:,None]*e_; d=np.minimum(d,(q_**2).sum(1)); c1=p[:,1]>=a_[1]; c2=p[:,1]<b_[1]; c3=e_[0]*w_[:,1]>e_[1]*w_[:,0]; fl=(c1&c2&c3)|(~c1&~c2&~c3); s=np.where(fl,-s,s)
    return np.sqrt(d)*s
EYE=[(.10,-.20),(.30,-.22),(.62,.02),(1.0,.42),(.52,.24),(.22,.06)]
def badge(m,cx,cz,size,ring=True):
    k=np.flatnonzero(m&(np.abs(X-cx)<size*1.6)&(np.abs(Z-cz)<size*1.6))
    if not len(k): print('badge misses',cx,cz); return
    u=(X[k]-cx)/size; v_=(Z[k]-cz)/size; d=poly(np.abs(u),v_,EYE)*size; yl[k]=np.maximum(yl[k],1-ss(-cm*.5,cm*.5,d))
    if ring: hx2=poly(np.abs(u),v_,[(-.1,-1.25),(0,-1.25),(1.35,-.35),(1.35,.95),(0,.62),(-.1,.62)])*size; yl[k]=np.maximum(yl[k],line(hx2,size*.085)*(np.abs(u)>=0)*(hx2>-size*.2)*~((np.abs(u)<.02)&(hx2<-size*.12)))
badge(fn&(ay>.6),-850,384,21); badge(is_('eng')&(c==PUR)&(ay>.8),-20,264,0.1,False) if 0 else None
FB='/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf'; FB=FB if os.path.exists(FB) else '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
wh=np.zeros(len(X))
def text(tx,cx,cz,wd,m,to,horiz=False):
    f=ImageFont.truetype(FB,160); L_=tx.split('|'); w_=int(max(f.getlength(q_) for q_ in L_))+20; im=Image.new('L',(w_,150*len(L_)+10)); d=ImageDraw.Draw(im); [d.text((w_/2,80+150*j),q_,font=f,fill=255,anchor='mm') for j,q_ in enumerate(L_)]; A_=np.array(im,np.float32)/255; hh=wd*A_.shape[0]/A_.shape[1]; vv=Y if horiz else Z
    k=np.flatnonzero(m&(np.abs(X-cx)<wd/2)&(np.abs(vv-cz)<hh/2))
    if not len(k): print('text misses',tx); return
    sg=np.where(Y[k]>0,-1,1) if not horiz else 1; u=(X[k]-cx)/wd*sg+.5; v_=.5-(vv[k]-cz)/hh; to[k]=np.maximum(to[k],nd.map_coordinates(A_,[v_*(A_.shape[0]-1),u*(A_.shape[1]-1)],order=1))
sd=body&(ay>.4); text('E 04',-536,223,40,sd,yl); text('RESCUE',178,214,0.1,sd,wh) if 0 else None
text('DANGER|TAIL FAN',-690,227,26,sd,wh); text('NO STEP',-4,120,28,wg&(nz>.5),wh,True); text('NO STEP',-4,-120,28,wg&(nz>.5),wh,True); text('FUEL',-104,196,14,is_('plate')&(ay>.4),wh); text('GROUND|HERE',116,140,14,sd,wh); text('BATTERY',355,171,18,is_('plate')&(ay>.4),wh); text('HOT',-124,286,12,is_('eng')&(ay>.7),wh)
tick('paint')
chn=fbm(P,.42,4,15); wk=np.array([1,.5,.7,0,0,0])[c]; e_=np.clip((1.9-de)/1.9,0,1); chip=np.clip(e_*ss(.02,.26,chn+.35*g)*.9+.8*ss(.60,.66,chn+.10*g),0,1)*wk; scr=ss(.46,.56,sr)*ss(.0,.3,nz1+.4*g)*np.array([.6,.35,.4,0,0,0])[c]
yl=np.clip(yl,0,1)*(1-.85*ss(.34,.48,g2+.5*g))*(1-.9*chip); col=col*(1-yl[:,None])+YEL*(1+.25*nz1+.15*g)[:,None]*yl[:,None]; me*=1-yl; ro=ro*(1-yl)+.48*yl; wh=wh*(1-.7*ss(.25,.45,g2+.4*g))*.75; col=col*(1-wh[:,None])+np.array([.46,.45,.44])*wh[:,None]
pr=ss(.10,.45,chip+.5*scr); mt_=ss(.62,.9,chip); PRI=np.array([(.105,.080,.15),(.07,.068,.075),(.40,.40,.41),(1,.45,.02),(.03,.03,.03),(.4,.2,.03)])[c]; col=col*(1-pr[:,None]*.85)+PRI*pr[:,None]*.85; mm=mt_*(c<=1); col=col*(1-mm[:,None])+np.array([.26,.25,.27])*mm[:,None]; me=np.maximum(me,mm*.95); ro=ro*(1-mm)+.36*mm
kp=(c!=GLW)&(c!=GLS); oc=np.clip(1-ao,0,1); grime=np.clip(ss(.30,.90,oc)*(.6+.9*g),0,1)*kp; col*=(1-.55*grime)[:,None]; ro+=.14*grime
near=np.zeros(len(X)); strk=ss(.12,.42,st)*(1-ss(.35,.8,az))*np.clip(.55+1.4*nz1,0,1)*kp; col*=(1-.34*strk)[:,None]; ro-=.06*strk
dust=ss(.35,.9,nz)*np.clip(.35+.9*nz1,0,1)*(c!=GLS); col=col*(1-.16*dust[:,None])+np.array([.13,.12,.115])*.16*dust[:,None]; ro+=.10*dust; m=c==GLS; ro=np.where(m,np.clip(.07+.10*ss(.0,.5,nz1+.4*g)+.25*ss(3.2,.2,de)*np.clip(.5+g,0,1),.05,.5),ro); col=np.where(m[:,None],np.array([.50,.26,.040])*(1-.35*ss(3,.2,de))[:,None],col)
mud=(1-ss(52,104,Z+22*g))*ss(-.05,.35,nz1+.5*g)*(X>-600)*(~rot); col=col*(1-.5*mud[:,None])+np.array([.075,.064,.052])*.5*mud[:,None]; ro=ro*(1-mud)+.84*mud
so=ss(-150,-215,X)*ss(-720,-320,X)*ss(190,236,Z+8*g)*ss(4,24,np.abs(Y))*np.clip(.55+1.5*fbm(P*np.array([.3,1,1]),.03,3,14),0,1)*np.isin(T_,['hull','plate','fin','deck']); col=col*(1-.8*so[:,None])+np.array([.010,.0095,.0095])*.8*so[:,None]; ro=ro*(1-so)+.8*so
m=is_('eng')&(c==MET); hot=m*ss(-150,-206,X); col=col*(1-.55*hot[:,None])+np.array([.075,.045,.032])*.55*hot[:,None]; ro+=.12*hot
pk=pan*(c==PUR); col*=(1-.78*pk)[:,None]; col*=(1+.16*riv)[:,None]; sm=np.clip(nd.gaussian_filter(0*np.zeros((2,2)),1).sum(),0,1); col*=(.62+.38*ao)[:,None]**np.where(kp,1,0)[:,None]
tick('dirt')
# ------------------------------------------------ small heights -> normal map
h=-pan*.17+riv*.085-.03*pr*(c<=1); hx_=np.zeros((RES,RES),np.float32); hx_.ravel()[idx]=h; Pm=np.zeros((RES,RES,3),np.float32); Pm.reshape(-1,3)[idx]=P; ql=np.full(RES*RES,-1,np.int32); ql[idx]=q; ql=ql.reshape(RES,RES)
def dif(axis):
    o_=np.zeros((RES,RES),np.float32); n_=np.zeros((RES,RES),np.float32)
    for s_ in(1,-1): Hq=np.roll(hx_,-s_,axis); d=np.linalg.norm(np.roll(Pm,-s_,axis)-Pm,axis=2); m_=(np.roll(ql,-s_,axis)==ql)&(ql>=0)&(d<cm*4)&(d>1e-4); o_+=np.where(m_,s_*(Hq-hx_)/np.maximum(d,1e-4),0); n_+=m_
    return (o_/np.maximum(n_,1)).ravel()[idx]
gx,gy=dif(1),dif(0); wv=.020*(c==PUR)+.006*(c==BLK); eps=1.2
f0_=fbm(P,.05,2,21); gx+=wv*(fbm(P+Tt*eps,.05,2,21)-f0_)/eps*18*.25; gy+=wv*(fbm(P+Bt*eps,.05,2,21)-f0_)/eps*18*.25; nm=norm(np.stack([-gx,-gy,np.ones(len(P))],1)); tick('height')
gl=(c==GLW).astype(float)*(.70+.30*ss(.05,1.2,de)); em=np.array([1,.47,.014])*gl[:,None]; col[c==GLW]*=.25
srgb=lambda x:np.where(x<.0031308,x*12.92,1.055*np.clip(x,1e-6,None)**(1/2.4)-.055); u8=lambda x:(np.clip(x,0,1)*255+.5).astype(np.uint8); jx=nd.distance_transform_edt(~ok,return_distances=False,return_indices=True); far=jx[0]*RES+jx[1]
def save(x,n,q_=1): f=np.zeros((RES*RES,)+x.shape[1:],np.uint8); f[idx]=u8(x); im=Image.fromarray(f[far][::-1]); im=im.resize((RES//q_,)*2,Image.BOX) if q_>1 else im; im.save(f'final/EnemyHeli_{n}.png',compress_level=2)
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(4) as ex: list(ex.map(lambda a:save(*a),[(srgb(col),'BaseColor'),(nm*.5+.5,'Normal'),(np.clip(ro,.05,.95),'Roughness'),(me,'Metallic'),(ao,'AO',2),(srgb(em),'Emissive',2)]))
np.savez('work/low.npz',v=V,f=F,n=N,uv=UV,c=C,g=G,gn=z['gn'],q=Q,tag=TAG); tick('saved')
