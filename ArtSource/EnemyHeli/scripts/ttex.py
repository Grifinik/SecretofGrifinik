# htex.py [res] : UVs + painted textures of the helicopter -> work/low_t.npz, final/EnemyTransport_*.png
import sys,time,os,math; t0=time.time(); os.environ.setdefault('NT','4'); from rast import *; import xatlas; from scipy.spatial import cKDTree; from scipy import ndimage as nd; from scipy.interpolate import PchipInterpolator; from sdf import fbm,ss; from PIL import ImageDraw,ImageFont
RES=int(sys.argv[1]) if len(sys.argv)>1 else 2048; tick=lambda s:print(f'[{time.time()-t0:5.1f}] {s}',flush=True); PUR,BLK,MET,GLW,RUB,GLS=range(6)
z=np.load('work/geo_t.npz'); V,F,N,C,Q,G=z['v'].astype(float),z['f'],z['n'].astype(float),z['c'],z['q'],z['g']; E=z['e']; TAG=z['tag']; tg=TAG[Q]; GN=[str(x) for x in z['gn']]; norm=lambda a:a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-9)
if not os.path.exists('work/uv_t.npz') or os.path.getmtime('work/uv_t.npz')<os.path.getmtime('work/geo_t.npz'):
    sc=np.ones(len(F)); sc[G==GN.index('ROTOR')]=.62; sc[C==RUB]=.7; sc[(C==BLK)&(tg!='rotor')]=.8; sc[(C==MET)]=.75; sc[C==GLS]=.8; sc[np.isin(tg,['can'])&(C==PUR)]=1.0; sc[tg=='inside']=.6; sc[tg=='rope']=.35
    rp=tg=='rope'; lo_,hi_=1.2,2.4; UV=None        # the ropes use one small dark spot; the rest is packed as large as fits into one square
    for it in range(7):
        tp=(lo_+hi_)/2 if it else 1.75; a=xatlas.Atlas(); info=[]
        for s_ in np.unique(sc[~rp]): fi=np.where((sc==s_)&~rp)[0]; u,inv=np.unique(F[fi],return_inverse=True); a.add_mesh((V[u]*s_).astype(np.float32),inv.reshape(-1,3).astype(np.uint32)); info.append((fi,u))
        co=xatlas.ChartOptions(); co.max_iterations=2; co.normal_deviation_weight=1.0; co.max_cost=3.0; po=xatlas.PackOptions(); po.resolution=4096; po.padding=5; po.bilinear=True; po.texels_per_unit=tp; a.generate(co,po)
        if a.atlas_count>1 or max(a.width,a.height)>4096: hi_=tp; continue
        lo_=tp; UV=np.zeros((len(F),3,2)); use=a.utilization
        for k,(fi,u) in enumerate(info): vm,ix,uv=a[k]; assert (np.sort(u[vm[ix]],1)==np.sort(F[fi],1)).all(); UV[fi]=uv[ix]*[a.width/4096,a.height/4096]
    free=np.array([4088.,4088.])/4096; UV[rp]=free+np.array([[0,0],[4,0],[0,4]])/4096; print('charts',a.chart_count,'use',use,'texels per cm',lo_); np.savez('work/uv_t.npz',uv=UV)
UV=np.load('work/uv_t.npz')['uv']; tick('uv')
P2=np.concatenate([UV.reshape(-1,2)*RES,np.ones((len(F)*3,1))],1).astype(np.float32); _,T,B=zbuf(P2,np.arange(len(F)*3,dtype=np.int32).reshape(-1,3),RES,RES); ok=T>=0; idx=np.flatnonzero(ok); t=T.ravel()[idx]; b=B.reshape(-1,2)[idx].astype(float); w=np.c_[1-b.sum(1),b]; P=(V[F[t]]*w[...,None]).sum(1); Nl=norm((N[t]*w[...,None]).sum(1)); c=C[t]; q=Q[t]; T_=tg[t]; tick(f'texels {len(t)/1e6:.1f}M {ok.mean():.3f}')
e1,e2=V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]; d1,d2=UV[:,1]-UV[:,0],UV[:,2]-UV[:,0]; r=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; r=np.where(np.abs(r)<1e-14,1e-14,r); Tg=(e1*d2[:,1:]-e2*d1[:,1:])/r[:,None]; Bg=(e2*d1[:,:1]-e1*d2[:,:1])/r[:,None]; Tt=norm(Tg[t]); Tt=norm(Tt-Nl*(Tt*Nl).sum(1,keepdims=True)); Bt=np.cross(Nl,Tt); Bt*=np.sign((Bt*Bg[t]).sum(1,keepdims=True)); cm=float(np.median(np.sqrt(np.linalg.norm(np.cross(e1,e2),axis=1)/np.maximum(np.abs(r),1e-14)))/RES); tick(f'cm per texel {cm:.3f}')
X,Y,Z=P.T; nx,ny,nz=Nl.T; ax,ay,az=np.abs(Nl).T; is_=lambda *a:np.isin(T_,a)
line=lambda d,w_:1-ss(w_*.5,w_*.5+cm*.9,np.abs(d))
# ------------------------------------------------ the hull's own lines, they follow its corners
src=open('trans.py').read(); i=src.index('CR=[')+3; R2_=np.array(eval(src[i:src.index(']\n',i)+1]),float); i=src.index('NOSE=hull(')+10; R1_=np.array(eval(src[i:src.index("],'PUR'",i)+1]),float)
fr=X>399; H=np.zeros((len(X),8))
for R_,m_ in((R1_,fr),(R2_,~fr)): R_=R_[np.argsort(R_[:,0])]; H[m_]=PchipInterpolator(R_[:,0],R_[:,1:],axis=0)(np.clip(X[m_],R_[0,0],R_[-1,0]))
zb,ym,zm,ys,zs,yt,zt=[H[:,j] for j in range(1,8)]
pan=np.zeros(len(X)); riv=np.zeros(len(X)); body=is_('hull','nose')&(c==PUR)
ST=np.array([636,586,520,455,399,330,262,52,-140,-206,-272,-338,-404,-470,-540,-616,-694,-772,-850,-930])
def rivets(d,al,off,sp,rr): u=np.abs(((al/sp)%1)-.5)*sp; return 1-ss(rr-cm*.6,rr+cm*.5,np.hypot(np.abs(d)-off,u))
def stations(m,ST,al,wd=.55):
    k=np.flatnonzero(m); d=np.min(np.abs(X[k][:,None]-ST[None]),1) if len(k)<4e6 else np.minimum.reduce([np.abs(X[k]-s_) for s_ in ST]); pan[k]=np.maximum(pan[k],line(d,wd)); riv[k]=np.maximum(riv[k],rivets(d,al[k],2.0,3.6,.5))
def along(m,d,wd=.55,rv=True,sp=3.6): k=np.flatnonzero(m); pan[k]=np.maximum(pan[k],line(d[k],wd)); riv[k]=np.maximum(riv[k],rivets(d[k],X[k],2.0,sp,.5)) if rv else riv[k]
stations(body&(ax<.8),ST,np.where(ay>.5,Z,Y))
f1=(Z-zm)/np.maximum(zs-zm,1); f0=(Z-zb)/np.maximum(zm-zb,1); f2=(Z-zs)/np.maximum(zt-zs,1); side=ay>.45
along(body&side&(X<600)&((X<50)|(X>262)),(f1-.40)*(zs-zm)); along(body&side&(X<-140),(f1-.80)*(zs-zm)); along(body&(Z<zm)&(X<500),(f0-.45)*(zm-zb)); along(body&(Z>zs)&(X<399),(f2-.5)*(zt-zs)); along(body&(nz<-.6),np.abs(Y)-40)
dk=is_('deck')&(c==PUR); stations(dk,np.array([330,262,190,120,50,-24,-96,-168,-240,-312,-384,-450]),np.where(ay>.5,Z,Y)); along(dk&side,Z-352)
en=is_('eng')&(c==PUR); stations(en&(ax<.7),np.array([110,50,-20,-84]),np.where(ay>.5,Z,Y)); along(en&(nz>.6),np.abs(Y)-106); dr_=is_('door')&(c==PUR); stations(dr_,np.array([-72.,-14.]),Z); along(dr_,Z-186); pd=is_('pod')&(c==PUR); stations(pd,np.array([-196.,-250.,-306.,-362.,-410.]),Z)
fn=is_('fin')&(c==PUR); k=np.flatnonzero(fn&(ay>.6)&(Z>425))
for z_ in(446,486,530,574): d=Z[k]-z_; pan[k]=np.maximum(pan[k],line(d,.5)); riv[k]=np.maximum(riv[k],rivets(d,X[k],1.8,3.4,.48))
rg=is_('ring')&(c==PUR); rr=np.hypot(X+1106,Z-346); an=np.degrees(np.arctan2(Z-346,X+1106)); k=np.flatnonzero(rg)
for a_ in range(0,360,45): d=((an[k]-a_-22+180)%360-180)*np.pi/180*rr[k]; pan[k]=np.maximum(pan[k],line(d,.5)); riv[k]=np.maximum(riv[k],rivets(d,rr[k],1.8,3.4,.48))
tick('panels')
# ------------------------------------------------ noise, edges
nz1=fbm(P,.012,3,7); g=fbm(P,.06,3,6); g2=fbm(P,.35,3,5); st=fbm(P*np.array([1,1,.045]),.22,3,9); sr=fbm(P*np.array([.10,1,1.6]),.55,2,11); tick('noise')
de=np.full(len(P),30.)
for k_ in range(6): m=c==k_; ek=E[E[:,3]==k_][:,:3]; de[m]=cKDTree(ek).query(P[m],distance_upper_bound=12.,workers=4)[0] if len(ek) and m.any() else 30.
de=np.minimum(de,30); tick('edges')
import bpy
AR=2048
if not os.path.exists('work/ao_t.npy') or os.path.getmtime('work/ao_t.npy')<os.path.getmtime('work/uv_t.npz'):
    bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; me=bpy.data.meshes.new('r'); me.from_pydata(V.tolist(),[],F.tolist()); u=me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv',UV.astype(np.float32).ravel()); o=bpy.data.objects.new('r',me); S.collection.objects.link(o); me.shade_smooth(); me.normals_split_custom_set([tuple(x) for x in N.reshape(-1,3)]); mt=bpy.data.materials.new('m'); mt.use_nodes=True; im=bpy.data.images.new('ao',AR,AR,float_buffer=True); nn=mt.node_tree.nodes.new('ShaderNodeTexImage'); nn.image=im; mt.node_tree.nodes.active=nn; me.materials.append(mt); S.world=bpy.data.worlds.new('W'); S.world.light_settings.distance=60; S.render.engine='CYCLES'; S.cycles.samples=20; S.render.bake.margin=6; o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.bake(type='AO'); a=np.array(im.pixels[:],np.float32).reshape(AR,AR,4)[...,0]; np.save('work/ao_t.npy',nd.gaussian_filter(a,1.1))
ao=np.load('work/ao_t.npy'); uvp=(UV[t]*w[...,None]).sum(1)*AR-.5; ao=np.clip(nd.map_coordinates(ao,[uvp[:,1],uvp[:,0]],order=1,mode='nearest'),0,1); rot=is_('rotor'); ao=np.where(rot,.5+.5*ao,ao); tick('ao')
# ------------------------------------------------ colours
BASE=np.array([(.062,.018,.135),(.016,.0145,.019),(.10,.098,.105),(1,.45,.02),(.013,.0125,.014),(.40,.20,.030)]); RO=np.array([.44,.55,.36,.30,.86,.09]); ME=np.array([.0,.0,.92,0,0,1.0]); ROT=1; YEL=np.array([.80,.40,.010])
col=BASE[c]*(1+.26*nz1+.16*g+.10*g2)[:,None]; ro=RO[c]+.10*g+.08*g2+.20*(is_('rotor')&(c==BLK)); me=ME[c].copy()
# the belly is darker, with a sharp slanted border; a yellow line runs above it
cut=np.interp(X,[-1010,-800,-600,-480,-360,-250,-150,400,560,668],[276,264,243,208,166,136,126,126,138,160]); dp=body|(is_('plate','door')&(c==PUR)); dark=dp*ss(.4,-.4,Z-cut)
col=col*(1-dark[:,None])+np.array([.017,.010,.030])*dark[:,None]*(1+.3*nz1[:,None])
yl=np.zeros(len(X)); m=dp&(X>-960)&(X<505); yl[m]=np.maximum(yl[m],line(Z[m]-cut[m]-2.2,3.2))
sl=X+(Z-290)*.55; m=body&(X<-640); yl[m]=np.maximum(yl[m],np.maximum(line(sl[m]+800,16),line(sl[m]+832,6)))
m=is_('eng')&(c==PUR); sx=X+(Z-378)*.5; yl[m]=np.maximum(yl[m],line(sx[m]-142,6)); m=m&(ay>.8); yl[m]=np.maximum(yl[m],line(sx[m]+62,4))
m=(c==PUR)&is_('pod')&(ny*np.sign(Y)>.35); yl[m]=np.maximum(yl[m],line(Z[m]-np.interp(X[m],[-450,-300,-160],[131,110,108]),3.0)); hs=((X+Z)/13)%1; m=(c==BLK)&is_('plate')&(ay>.6)&(X>50)&(X<264)&(Z>98)&(Z<293); yl[m]=np.maximum(yl[m],ss(0,.05,hs[m]-.5)*ss(1,.95,hs[m])); m=is_('inside')&(np.abs(Y)>99)&(np.abs(Y)<107.5)&(Z<113)&(X>60)&(X<255); yl[m]=np.maximum(yl[m],ss(0,.05,hs[m]-.5)*ss(1,.95,hs[m]))
m=fn&(Z>425); yl[m]=np.maximum(yl[m],np.maximum(ss(576.4,577,Z[m]+(X[m]+1185)*.18),line(Z[m]+(X[m]+1185)*.18-567,3.4))); m=is_('fin')&(c==PUR)&(Z<400)&(np.abs(Y)>165)&(ay>.7); yl[m]=np.maximum(yl[m],ss(354,354.8,Z[m]))
m=is_('fin')&(c==PUR)&(Z<330)&(np.abs(Y)<166)&(az>.6); yl[m]=np.maximum(yl[m],line(np.abs(Y[m])-148,10))
hz=((an/12)%1); m=rg&(ay>.35)&(rr<96); yl[m]=np.maximum(yl[m],ss(0,.05,hz[m]-.5)*ss(1,.95,hz[m]))                           # danger stripes round the fan

r3=np.hypot(X+20,Y); m=rot&(c==BLK); yl[m]=np.maximum(yl[m],np.maximum(line(r3[m]-838,36),line(r3[m]-776,10)))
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
badge(fn&(ay>.6),-1150,512,30); badge(body&(ay>.4),-292,222,44)
FB='/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf'; FB=FB if os.path.exists(FB) else '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
wh=np.zeros(len(X))
def text(tx,cx,cz,wd,m,to,horiz=False):
    f=ImageFont.truetype(FB,160); L_=tx.split('|'); w_=int(max(f.getlength(q_) for q_ in L_))+20; im=Image.new('L',(w_,150*len(L_)+10)); d=ImageDraw.Draw(im); [d.text((w_/2,80+150*j),q_,font=f,fill=255,anchor='mm') for j,q_ in enumerate(L_)]; A_=np.array(im,np.float32)/255; hh=wd*A_.shape[0]/A_.shape[1]; vv=Y if horiz else Z
    k=np.flatnonzero(m&(np.abs(X-cx)<wd/2)&(np.abs(vv-cz)<hh/2))
    if not len(k): print('text misses',tx); return
    sg=np.where(Y[k]>0,-1,1) if not horiz else 1; u=(X[k]-cx)/wd*sg+.5; v_=.5-(vv[k]-cz)/hh; to[k]=np.maximum(to[k],nd.map_coordinates(A_,[v_*(A_.shape[0]-1),u*(A_.shape[1]-1)],order=1))
sd=body&(ay>.4); text('E 11',-604,276,40,sd,yl)
text('DANGER|TAIL FAN',-920,296,40,sd,wh); text('FAST ROPE',156,300,60,sd,yl); text('FUEL|2 x 900 L',-300,150,26,sd,wh); text('GROUND|HERE',430,120,18,sd,wh); text('PUSH',-60,170,18,is_('door')&(ay>.5),wh); text('HOT',-150,398,16,is_('eng')&(ay>.7),wh); text('NO STEP',-40,0,46,is_('deck')&(nz>.6),wh,True); text('OXYGEN',338,118,22,is_('plate')&(ay>.4),wh)
tick('paint')
chn=fbm(P,.42,4,15); wk=np.array([1,.5,.7,0,0,0])[c]; e_=np.clip((1.9-de)/1.9,0,1); chip=np.clip(e_*ss(.02,.26,chn+.35*g)*.9+.8*ss(.60,.66,chn+.10*g),0,1)*wk; scr=ss(.46,.56,sr)*ss(.0,.3,nz1+.4*g)*np.array([.6,.35,.4,0,0,0])[c]
yl=np.clip(yl,0,1)*(1-.85*ss(.34,.48,g2+.5*g))*(1-.9*chip); col=col*(1-yl[:,None])+YEL*(1+.25*nz1+.15*g)[:,None]*yl[:,None]; me*=1-yl; ro=ro*(1-yl)+.48*yl; wh=wh*(1-.7*ss(.25,.45,g2+.4*g))*.75; col=col*(1-wh[:,None])+np.array([.46,.45,.44])*wh[:,None]
pr=ss(.10,.45,chip+.5*scr); mt_=ss(.62,.9,chip); PRI=np.array([(.105,.080,.15),(.07,.068,.075),(.40,.40,.41),(1,.45,.02),(.03,.03,.03),(.4,.2,.03)])[c]; col=col*(1-pr[:,None]*.85)+PRI*pr[:,None]*.85; mm=mt_*(c<=1); col=col*(1-mm[:,None])+np.array([.26,.25,.27])*mm[:,None]; me=np.maximum(me,mm*.95); ro=ro*(1-mm)+.36*mm
kp=(c!=GLW)&(c!=GLS); oc=np.clip(1-ao,0,1); grime=np.clip(ss(.30,.90,oc)*(.6+.9*g),0,1)*kp; col*=(1-.55*grime)[:,None]; ro+=.14*grime
near=np.zeros(len(X)); strk=ss(.12,.42,st)*(1-ss(.35,.8,az))*np.clip(.55+1.4*nz1,0,1)*kp; col*=(1-.34*strk)[:,None]; ro-=.06*strk
dust=ss(.35,.9,nz)*np.clip(.35+.9*nz1,0,1)*(c!=GLS); col=col*(1-.16*dust[:,None])+np.array([.13,.12,.115])*.16*dust[:,None]; ro+=.10*dust; m=c==GLS; ro=np.where(m,np.clip(.07+.10*ss(.0,.5,nz1+.4*g)+.25*ss(3.2,.2,de)*np.clip(.5+g,0,1),.05,.5),ro); col=np.where(m[:,None],np.array([.50,.26,.040])*(1-.35*ss(3,.2,de))[:,None],col)
mud=(1-ss(48,112,Z+22*g))*ss(-.05,.35,nz1+.5*g)*(X>-700)*(~is_('inside'))*(~rot); col=col*(1-.5*mud[:,None])+np.array([.075,.064,.052])*.5*mud[:,None]; ro=ro*(1-mud)+.84*mud
so=ss(-190,-270,X)*ss(-1000,-440,X)*ss(262,322,Z+8*g)*ss(6,34,np.abs(Y))*np.clip(.55+1.5*fbm(P*np.array([.3,1,1]),.03,3,14),0,1)*np.isin(T_,['hull','plate','fin','deck']); col=col*(1-.8*so[:,None])+np.array([.010,.0095,.0095])*.8*so[:,None]; ro=ro*(1-so)+.8*so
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
def save(x,n,q_=1): f=np.zeros((RES*RES,)+x.shape[1:],np.uint8); f[idx]=u8(x); im=Image.fromarray(f[far][::-1]); im=im.resize((RES//q_,)*2,Image.BOX) if q_>1 else im; im.save(f'final/EnemyTransport_{n}.png',compress_level=2)
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(4) as ex: list(ex.map(lambda a:save(*a),[(srgb(col),'BaseColor'),(nm*.5+.5,'Normal'),(np.clip(ro,.05,.95),'Roughness'),(me,'Metallic'),(ao,'AO',2),(srgb(em),'Emissive',2)]))
np.savez('work/low_t.npz',v=V,f=F,n=N,uv=UV,c=C,g=G,gn=z['gn'],q=Q,tag=TAG); tick('saved')
