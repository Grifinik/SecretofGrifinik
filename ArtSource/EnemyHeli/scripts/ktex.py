# htex.py [res] : UVs + painted textures of the helicopter -> work/low_k.npz, final/EnemyTruck_*.png
import sys,time,os,math; t0=time.time(); os.environ.setdefault('NT','4'); from rast import *; import xatlas; from scipy.spatial import cKDTree; from scipy import ndimage as nd; from scipy.interpolate import PchipInterpolator; from sdf import fbm,ss; from PIL import ImageDraw,ImageFont
RES=int(sys.argv[1]) if len(sys.argv)>1 else 2048; tick=lambda s:print(f'[{time.time()-t0:5.1f}] {s}',flush=True); PUR,BLK,MET,GLW,RUB,GLS=range(6)
z=np.load('work/geo_k.npz'); V,F,N,C,Q,G=z['v'].astype(float),z['f'],z['n'].astype(float),z['c'],z['q'],z['g']; E=z['e']; TAG=z['tag']; tg=TAG[Q]; GN=[str(x) for x in z['gn']]; norm=lambda a:a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-9)
if not os.path.exists('work/uv_k.npz') or os.path.getmtime('work/uv_k.npz')<os.path.getmtime('work/geo_k.npz'):
    sc=np.ones(len(F)); sc[G==GN.index('WHEEL')]=1.0; sc[tg=='under']=.5; sc[(C==RUB)&(tg!='wheel')]=.6; sc[(C==BLK)&(tg!='wheel')]=.8; sc[(C==MET)]=.75; sc[C==GLS]=.8; sc[np.isin(tg,['can'])&(C==PUR)]=1.0; sc[tg=='inside']=.6; sc[tg=='rope']=.35
    rp=tg=='none'; lo_,hi_=1.2,2.4; UV=None        # the ropes use one small dark spot; the rest is packed as large as fits into one square
    for it in range(7):
        tp=(lo_+hi_)/2 if it else 1.75; a=xatlas.Atlas(); info=[]
        for s_ in np.unique(sc[~rp]): fi=np.where((sc==s_)&~rp)[0]; u,inv=np.unique(F[fi],return_inverse=True); a.add_mesh((V[u]*s_).astype(np.float32),inv.reshape(-1,3).astype(np.uint32)); info.append((fi,u))
        co=xatlas.ChartOptions(); co.max_iterations=2; co.normal_deviation_weight=1.0; co.max_cost=3.0; po=xatlas.PackOptions(); po.resolution=4096; po.padding=5; po.bilinear=True; po.texels_per_unit=tp; a.generate(co,po)
        if a.atlas_count>1 or max(a.width,a.height)>4096: hi_=tp; continue
        lo_=tp; UV=np.zeros((len(F),3,2)); use=a.utilization
        for k,(fi,u) in enumerate(info): vm,ix,uv=a[k]; assert (np.sort(u[vm[ix]],1)==np.sort(F[fi],1)).all(); UV[fi]=uv[ix]*[a.width/4096,a.height/4096]
    free=np.array([4088.,4088.])/4096; UV[rp]=free+np.array([[0,0],[4,0],[0,4]])/4096; print('charts',a.chart_count,'use',use,'texels per cm',lo_); np.savez('work/uv_k.npz',uv=UV)
UV=np.load('work/uv_k.npz')['uv']; tick('uv')
P2=np.concatenate([UV.reshape(-1,2)*RES,np.ones((len(F)*3,1))],1).astype(np.float32); _,T,B=zbuf(P2,np.arange(len(F)*3,dtype=np.int32).reshape(-1,3),RES,RES); ok=T>=0; idx=np.flatnonzero(ok); t=T.ravel()[idx]; b=B.reshape(-1,2)[idx].astype(float); w=np.c_[1-b.sum(1),b]; P=(V[F[t]]*w[...,None]).sum(1); Nl=norm((N[t]*w[...,None]).sum(1)); c=C[t]; q=Q[t]; T_=tg[t]; tick(f'texels {len(t)/1e6:.1f}M {ok.mean():.3f}')
e1,e2=V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]; d1,d2=UV[:,1]-UV[:,0],UV[:,2]-UV[:,0]; r=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; r=np.where(np.abs(r)<1e-14,1e-14,r); Tg=(e1*d2[:,1:]-e2*d1[:,1:])/r[:,None]; Bg=(e2*d1[:,:1]-e1*d2[:,:1])/r[:,None]; Tt=norm(Tg[t]); Tt=norm(Tt-Nl*(Tt*Nl).sum(1,keepdims=True)); Bt=np.cross(Nl,Tt); Bt*=np.sign((Bt*Bg[t]).sum(1,keepdims=True)); cm=float(np.median(np.sqrt(np.linalg.norm(np.cross(e1,e2),axis=1)/np.maximum(np.abs(r),1e-14)))/RES); tick(f'cm per texel {cm:.3f}')
X,Y,Z=P.T; nx,ny,nz=Nl.T; ax,ay,az=np.abs(Nl).T; is_=lambda *a:np.isin(T_,a)
line=lambda d,w_:1-ss(w_*.5,w_*.5+cm*.9,np.abs(d))
# ------------------------------------------------ panel lines and rivets
pan=np.zeros(len(X)); riv=np.zeros(len(X)); body=is_('hull')&(c==PUR); side=ay>.45
def rivets(d,al,off,sp,rr): u=np.abs(((al/sp)%1)-.5)*sp; return 1-ss(rr-cm*.6,rr+cm*.5,np.hypot(np.abs(d)-off,u))
def seam(m,d,al,wd=.55,rv=True,off=2.2,sp=4.2,rr=.55): k=np.flatnonzero(m); pan[k]=np.maximum(pan[k],line(d[k],wd)); riv[k]=np.maximum(riv[k],rivets(d[k],al[k],off,sp,rr)) if rv else riv[k]
for x_ in(-300,-196,-92,12,60,232,330,392): seam(body&(ax<.75)&~((x_==12)&side),X-x_,np.where(ay>.5,Z,Y))
seam(body&(nz>.8)&(X<150),np.abs(Y)-88,X); seam(body&side&(X<150),Z-264.5,X,rv=False); seam(body&(X>212)&(X<424)&(ay>.5),Z-np.interp(X,[212,246,398,428],[178,178,163,151]),X)
seam(body&(nz>.6)&(X>246),np.abs(Y)-np.interp(X,[246,428],[108,72]),X); seam(body&(ax>.8)&(X<-398),np.abs(Y)-90,Z)
pl_=is_('plate')&(c==PUR); 
dr_=is_('door')&(c==PUR); seam(dr_,Z-232,Y); seam(dr_,Z-166,Y); gf=is_('gear')&(c==PUR); seam(gf&(ay>.7),(X-285)*(X>0)+(X+228)*(X<0),Z); seam(gf&(nz>.5),np.abs(Y)-138,X)
tu=is_('turret')&(c==PUR); seam(tu&(ay>.7),X+100,Z); seam(tu&(ay>.7),X+44,Z); pd=is_('pod')&(c==PUR); seam(pd&(ay>.6),Z-96,X)
tick('panels')
# ------------------------------------------------ noise, edges
nz1=fbm(P,.012,3,7); g=fbm(P,.06,3,6); g2=fbm(P,.35,3,5); st=fbm(P*np.array([1,1,.045]),.22,3,9); sr=fbm(P*np.array([.10,1,1.6]),.55,2,11); tick('noise')
de=np.full(len(P),30.)
for k_ in range(6): m=c==k_; ek=E[E[:,3]==k_][:,:3]; de[m]=cKDTree(ek).query(P[m],distance_upper_bound=12.,workers=4)[0] if len(ek) and m.any() else 30.
de=np.minimum(de,30); tick('edges')
import bpy
AR=2048
if not os.path.exists('work/ao_k.npy') or os.path.getmtime('work/ao_k.npy')<os.path.getmtime('work/uv_k.npz'):
    bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; me=bpy.data.meshes.new('r'); me.from_pydata(V.tolist(),[],F.tolist()); u=me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv',UV.astype(np.float32).ravel()); o=bpy.data.objects.new('r',me); S.collection.objects.link(o); me.shade_smooth(); me.normals_split_custom_set([tuple(x) for x in N.reshape(-1,3)]); mt=bpy.data.materials.new('m'); mt.use_nodes=True; im=bpy.data.images.new('ao',AR,AR,float_buffer=True); nn=mt.node_tree.nodes.new('ShaderNodeTexImage'); nn.image=im; mt.node_tree.nodes.active=nn; me.materials.append(mt); S.world=bpy.data.worlds.new('W'); S.world.light_settings.distance=60; S.render.engine='CYCLES'; S.cycles.samples=20; S.render.bake.margin=6; o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.bake(type='AO'); a=np.array(im.pixels[:],np.float32).reshape(AR,AR,4)[...,0]; np.save('work/ao_k.npy',nd.gaussian_filter(a,1.1))
ao=np.load('work/ao_k.npy'); uvp=(UV[t]*w[...,None]).sum(1)*AR-.5; ao=np.clip(nd.map_coordinates(ao,[uvp[:,1],uvp[:,0]],order=1,mode='nearest'),0,1); rot=np.zeros(len(X),bool); tick('ao')
# ------------------------------------------------ colours
BASE=np.array([(.062,.018,.135),(.016,.0145,.019),(.10,.098,.105),(1,.45,.02),(.013,.0125,.014),(.40,.20,.030)]); RO=np.array([.44,.55,.36,.30,.86,.09]); ME=np.array([.0,.0,.92,0,0,1.0]); ROT=1; YEL=np.array([.80,.40,.010])
col=BASE[c]*(1+.26*nz1+.16*g+.10*g2)[:,None]; ro=RO[c]+.10*g+.08*g2; me=ME[c].copy()
# the lower part is darker, with a sharp slanted border that rises to the back; a yellow line runs above it
def poly(u,v,pts):
    d=np.full(len(u),1e9); s=np.ones(len(u)); p=np.c_[u,v]
    for a_,b_ in zip(pts,pts[1:]+pts[:1]):
        a_,b_=np.array(a_,float),np.array(b_,float); e_=b_-a_; w_=p-a_; q_=w_-np.clip((w_@e_)/(e_@e_),0,1)[:,None]*e_; d=np.minimum(d,(q_**2).sum(1)); c1=p[:,1]>=a_[1]; c2=p[:,1]<b_[1]; c3=e_[0]*w_[:,1]>e_[1]*w_[:,0]; fl=(c1&c2&c3)|(~c1&~c2&~c3); s=np.where(fl,-s,s)
    return np.sqrt(d)*s
dp=body|(pl_&side); LO=poly(X,Z,[(560,60),(560,120),(428,151),(398,163),(232,179),(-279.5,185),(-262.6,262.5),(-560,262.5),(-560,60)]); dark=dp*ss(.4,-.4,LO)
dark=np.maximum(dark,1.0*(gf|pd)); dark=np.maximum(dark,(is_('door')&(c==PUR))*ss(.4,-.4,Z-236)); dark=np.where(body&(X<-398)&(ax>.7),ss(.4,-.4,Z-262),dark)
col=col*(1-dark[:,None])+np.array([.018,.011,.032])*dark[:,None]*(1+.3*nz1[:,None])
yl=np.zeros(len(X)); wheel=is_('wheel'); m=dp&(X>-399)&(X<424)&(ay>.35); yl[m]=np.maximum(yl[m],line(LO[m]-2.4,3.4)); hz=lambda a_,w_: ss(0,.06,(a_/w_)%1-.5)*ss(1,.94,(a_/w_)%1)
m=is_('door')&(c==PUR); yl[m]=np.maximum(yl[m],line(Z[m]-238.4,3.2)); m=body&(X<-398)&(ax>.7); yl[m]=np.maximum(yl[m],line(Z[m]-264.4,3.2))
sl=X+(Z-270)*-.22; m=(body|pl_)&(ay>.35)&(X<-290)&(LO>4); yl[m]=np.maximum(yl[m],np.maximum(line(sl[m]+366,13),line(sl[m]+348,5)))
m=gf&(ay>.75); fx=np.where(X>0,np.abs(X-285),np.maximum(np.abs(X+228)-76,0)); fr_=np.maximum((fx-41)*.55+(Z-150)*.84,np.maximum(fx-84,Z-153)); yl[m]=np.maximum(yl[m],line(fr_[m]+2.6,2.6)*(Z[m]>96))
m=(c==BLK)&is_('ram')&(X>428); yl[m]=np.maximum(yl[m],hz(np.abs(Y[m])+(Z[m]-76)*.62,30)*ss(44,46,Z[m])*ss(109,107,Z[m]))                   # danger stripes on the ram
m=is_('small')&(c==BLK)&(np.abs(Y)>110)&(X>69)&(X<201)&(Z<125)&(ay>.6); yl[m]=np.maximum(yl[m],hz(X[m]+Z[m],13)); m=is_('small')&(c==BLK)&(X<-420)&(Z<130)&(ax>.6); yl[m]=np.maximum(yl[m],hz(Y[m]+Z[m],13))
m=is_('nose')&(c==PUR)&(X>424); bz=np.interp(np.abs(Y),[0,24,52,86],[188,190.5,186,181]); yl[m]=np.maximum(yl[m],line(Z[m]-bz[m]+3.4,2.4)*(nx[m]>.2)*(Z[m]>165)); m=body&(nz>.5)&(X>246); yl[m]=np.maximum(yl[m],np.maximum(line(np.abs(Y[m])-np.interp(X[m],[246,428],[108,72])-4.5,2.6),0))
m=tu&(ay>.7); tx=X-(-72)-(Z-321-47)*-.5; yl[m]=np.maximum(yl[m],np.maximum(line(tx[m]-34,7),line(tx[m]-24,2.6))); m=is_('gun')&(c==PUR); yl[m]=np.maximum(yl[m],line(np.abs(Y[m])-21,2.2)*(X[m]<0))
wr=np.hypot(X-285,Z-64); m=wheel&(c==PUR); yl[m]=np.maximum(yl[m],line(wr[m]-31.2,3.2)*(Y[m]>136)); m=is_('roof')&(c==PUR)&(X<-200)&(X>-275); hr=np.hypot(X+236,np.abs(Y)-46); yl[m]=np.maximum(yl[m],line(hr[m]-24,2.4))
m=is_('tbox')&(c==BLK)&(np.abs(Y)>60); yl[m]=np.maximum(yl[m],line(Z[m]-366,2.4))
# the sign of their people: two slanted eyes
def poly(u,v,pts):
    d=np.full(len(u),1e9); s=np.ones(len(u)); p=np.c_[u,v]
    for a_,b_ in zip(pts,pts[1:]+pts[:1]):
        a_,b_=np.array(a_,float),np.array(b_,float); e_=b_-a_; w_=p-a_; q_=w_-np.clip((w_@e_)/(e_@e_),0,1)[:,None]*e_; d=np.minimum(d,(q_**2).sum(1)); c1=p[:,1]>=a_[1]; c2=p[:,1]<b_[1]; c3=e_[0]*w_[:,1]>e_[1]*w_[:,0]; fl=(c1&c2&c3)|(~c1&~c2&~c3); s=np.where(fl,-s,s)
    return np.sqrt(d)*s
EYE=[(.10,-.20),(.30,-.22),(.62,.02),(1.0,.42),(.52,.24),(.22,.06)]
def badge(m,U,W,cu,cw,size,ring=True):
    k=np.flatnonzero(m&(np.abs(U-cu)<size*1.6)&(np.abs(W-cw)<size*1.6))
    if not len(k): print('badge misses',cu,cw); return
    u=(U[k]-cu)/size; v_=(W[k]-cw)/size; d=poly(np.abs(u),v_,EYE)*size; yl[k]=np.maximum(yl[k],1-ss(-cm*.5,cm*.5,d))
    if ring: hx2=poly(np.abs(u),v_,[(-.1,-1.25),(0,-1.25),(1.35,-.35),(1.35,.95),(0,.62),(-.1,.62)])*size; yl[k]=np.maximum(yl[k],line(hx2,size*.085)*(hx2>-size*.2)*~((np.abs(u)<.02)&(hx2<-size*.12)))
badge((body|pl_)&(ay>.35)&(nz>.2),X,Z,-20,289,15); badge(is_('plate','nose')&(c==PUR)&(nz>.7),Y,X,-46,361,11) if 0 else None; badge(dr_&(nx<-.7),Y,Z,41,199,15); badge(dr_&(nx<-.7),Y,Z,-41,199,15)
FB='/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf'; FB=FB if os.path.exists(FB) else '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; wh=np.zeros(len(X))
def text(tx,cx,cz,wd,m,to,mode='side'):
    f=ImageFont.truetype(FB,160); L_=tx.split('|'); w_=int(max(f.getlength(q_) for q_ in L_))+20; im=Image.new('L',(w_,150*len(L_)+10)); d=ImageDraw.Draw(im); [d.text((w_/2,80+150*j),q_,font=f,fill=255,anchor='mm') for j,q_ in enumerate(L_)]; A_=np.array(im,np.float32)/255; hh=wd*A_.shape[0]/A_.shape[1]
    U,W={'side':(X,Z),'rear':(-Y,Z),'front':(Y,Z),'top':(X,Y)}[mode]; k=np.flatnonzero(m&(np.abs(U-cx)<wd/2)&(np.abs(W-cz)<hh/2))
    if not len(k): print('text misses',tx); return
    sg=np.where(Y[k]>0,-1,1) if mode=='side' else 1; u=(U[k]-cx)/wd*sg+.5; v_=.5-(W[k]-cz)/hh; to[k]=np.maximum(to[k],nd.map_coordinates(A_,[v_*(A_.shape[0]-1),u*(A_.shape[1]-1)],order=1))
sd=(body|pl_)&(ay>.35); text('W 07',-222,290,58,sd,yl); text('W 07',136,193,26,sd,yl); text('DIESEL|400 L',3,106,24,pd&(ay>.6),wh); text('STAY|BACK',-48,287,30,dr_&(nx<-.7),wh,'rear'); text('50|METERS',48,287,30,dr_&(nx<-.7),wh,'rear')
text('LIFT|HERE',378,176,12,sd,wh); text('NO STEP',-140,0,46,body&(nz>.8),wh,'top'); text('5.5 BAR',285,146,20,gf&(ay>.7),wh); text('5.5 BAR',-228,146,20,gf&(ay>.7),wh); text('AMMO',-80,354,20,is_('tbox')&(ay>.6),wh); text('FRESH WATER',30,340,40,is_('roof')&(nz>.8),wh,'top') if 0 else None
tick('paint')
chn=fbm(P,.42,4,15); wk=np.array([1,.5,.7,0,0,0])[c]; e_=np.clip((1.9-de)/1.9,0,1); chip=np.clip(e_*ss(.02,.26,chn+.35*g)*.9+.8*ss(.60,.66,chn+.10*g),0,1)*wk; scr=ss(.46,.56,sr)*ss(.0,.3,nz1+.4*g)*np.array([.6,.35,.4,0,0,0])[c]
yl=np.clip(yl,0,1)*(1-.85*ss(.34,.48,g2+.5*g))*(1-.9*chip); col=col*(1-yl[:,None])+YEL*(1+.25*nz1+.15*g)[:,None]*yl[:,None]; me*=1-yl; ro=ro*(1-yl)+.48*yl; wh=wh*(1-.7*ss(.25,.45,g2+.4*g))*.75; col=col*(1-wh[:,None])+np.array([.46,.45,.44])*wh[:,None]
pr=ss(.10,.45,chip+.5*scr); mt_=ss(.62,.9,chip); PRI=np.array([(.105,.080,.15),(.07,.068,.075),(.40,.40,.41),(1,.45,.02),(.03,.03,.03),(.4,.2,.03)])[c]; col=col*(1-pr[:,None]*.85)+PRI*pr[:,None]*.85; mm=mt_*(c<=1); col=col*(1-mm[:,None])+np.array([.26,.25,.27])*mm[:,None]; me=np.maximum(me,mm*.95); ro=ro*(1-mm)+.36*mm
kp=(c!=GLW)&(c!=GLS); oc=np.clip(1-ao,0,1); grime=np.clip(ss(.30,.90,oc)*(.6+.9*g),0,1)*kp; col*=(1-.55*grime)[:,None]; ro+=.14*grime
near=np.zeros(len(X)); strk=ss(.12,.42,st)*(1-ss(.35,.8,az))*np.clip(.55+1.4*nz1,0,1)*kp; col*=(1-.34*strk)[:,None]; ro-=.06*strk
dust=ss(.35,.9,nz)*np.clip(.35+.9*nz1,0,1)*(c!=GLS); col=col*(1-.16*dust[:,None])+np.array([.13,.12,.115])*.16*dust[:,None]; ro+=.10*dust; m=c==GLS; ro=np.where(m,np.clip(.07+.10*ss(.0,.5,nz1+.4*g)+.25*ss(3.2,.2,de)*np.clip(.5+g,0,1),.05,.5),ro); col=np.where(m[:,None],np.array([.50,.26,.040])*(1-.35*ss(3,.2,de))[:,None],col)
wl=is_('wheel'); mud=(1-ss(60,150,Z+26*g))*ss(-.18,.35,nz1+.5*g)*(~is_('inside'))*(~wl)*(c!=GLW)*(c!=GLS); mud=np.maximum(mud,wl*np.clip(ss(26,60,wr+16*g)*(.45+.9*g),0,1)*np.where(c==RUB,.9,.75)); spl=ss(.10,.42,fbm(P,.16,3,31))*(1-ss(110,205,Z+40*nz1))*(~is_('inside'))*(~wl)*(ay>.4)*(c!=GLW)*.55; mud=np.clip(np.maximum(mud,spl),0,1)
col=col*(1-.62*mud[:,None])+np.array([.088,.074,.058])*.62*mud[:,None]*(1+.3*g[:,None]); ro=ro*(1-mud)+.86*mud
so=ss(150,340,Z)*np.exp(-((X-20)/60)**2)*(Y>95)*np.clip(.5+1.4*nz1,0,1)*(X<52)*.7*np.isin(T_,['hull','plate']); col=col*(1-.75*so[:,None])+np.array([.010,.0095,.0095])*.75*so[:,None]; ro=ro*(1-so)+.8*so
m=is_('exh')&(c==MET); hot=m*ss(240,340,Z); col=col*(1-.55*hot[:,None])+np.array([.075,.045,.032])*.55*hot[:,None]; ro+=.12*hot
m=is_('ram'); wr_=m*ss(.15,.5,fbm(P*np.array([.4,.25,2.2]),.22,3,17)+.25*nz1)*ss(112,60,Z)*(X>430); col=col*(1-.75*wr_[:,None])+np.array([.20,.19,.195])*.75*wr_[:,None]; me=np.maximum(me,.9*wr_); ro=ro*(1-wr_)+.40*wr_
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
def save(x,n,q_=1): f=np.zeros((RES*RES,)+x.shape[1:],np.uint8); f[idx]=u8(x); im=Image.fromarray(f[far][::-1]); im=im.resize((RES//q_,)*2,Image.BOX) if q_>1 else im; im.save(f'final/EnemyTruck_{n}.png',compress_level=2)
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(4) as ex: list(ex.map(lambda a:save(*a),[(srgb(col),'BaseColor'),(nm*.5+.5,'Normal'),(np.clip(ro,.05,.95),'Roughness'),(me,'Metallic'),(ao,'AO',2),(srgb(em),'Emissive',2)]))
np.savez('work/low_k.npz',v=V,f=F,n=N,uv=UV,c=C,g=G,gn=z['gn'],q=Q,tag=TAG); tick('saved')
