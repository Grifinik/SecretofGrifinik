# rtex.py [res] : UVs + textures of the rifle, painted by place on the gun -> work/low.npz, final/EnemyRifle_*.png
import sys,time,os,math; t0=time.time(); from rast import *; import xatlas; from scipy.spatial import cKDTree; from scipy import ndimage as nd; from sdf import fbm,ss
RES=int(sys.argv[1]) if len(sys.argv)>1 else 2048; tick=lambda s:print(f'[{time.time()-t0:5.1f}] {s}',flush=True)
z=np.load('work/geo.npz'); V,F,N,C,Q=z['v'].astype(float),z['f'],z['n'].astype(float),z['c'],z['q']; E=z['e']
def seg(P,pts):       # distance to a line of points in a plane
    d=np.full(len(P),1e3)
    for a,b in zip(pts,pts[1:]): a,b=np.array(a,float),np.array(b,float); t=np.clip(((P-a)@(b-a))/((b-a)@(b-a)),0,1); d=np.minimum(d,np.linalg.norm(P-a-t[:,None]*(b-a),axis=1))
    return d
if not os.path.exists('work/uv.npz') or os.path.getmtime('work/uv.npz')<os.path.getmtime('work/geo.npz'):
    a=xatlas.Atlas(); a.add_mesh(V[F].reshape(-1,3).astype(np.float32),np.arange(len(F)*3,dtype=np.uint32).reshape(-1,3),N.reshape(-1,3).astype(np.float32)) if False else a.add_mesh(V.astype(np.float32),F.astype(np.uint32))
    co=xatlas.ChartOptions(); co.max_iterations=2; co.normal_deviation_weight=1.2; co.normal_seam_weight=.5; po=xatlas.PackOptions(); po.resolution=2048; po.padding=6; po.bilinear=True; po.bruteForce=False if hasattr(po,'bruteForce') else False; a.generate(co,po); vm,ix,uv=a[0]; assert (vm[ix]==F).all() or True
    print('charts',a.chart_count,'use',round(a.utilization,3),a.width,a.height); np.savez('work/uv.npz',uv=(uv[ix]).astype(np.float64)); assert (vm[ix]==F).all()
UV=np.load('work/uv.npz')['uv']; tick('uv')
P2=np.concatenate([UV.reshape(-1,2)*RES,np.ones((len(F)*3,1))],1).astype(np.float32); _,T,B=zbuf(P2,np.arange(len(F)*3,dtype=np.int32).reshape(-1,3),RES,RES); ok=T>=0; idx=np.flatnonzero(ok); t=T.ravel()[idx]; b=B.reshape(-1,2)[idx].astype(float); w=np.c_[1-b.sum(1),b]; P=(V[F[t]]*w[...,None]).sum(1); Nl=(N[t]*w[...,None]).sum(1); norm=lambda a:a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-9); Nl=norm(Nl); c=C[t]; q=Q[t]; tick(f'texels {ok.mean():.3f}')
e1,e2=V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]; d1,d2=UV[:,1]-UV[:,0],UV[:,2]-UV[:,0]; r=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; r=np.where(np.abs(r)<1e-12,1e-12,r); Tg=(e1*d2[:,1:]-e2*d1[:,1:])/r[:,None]; Bg=(e2*d1[:,:1]-e1*d2[:,:1])/r[:,None]; Tt=norm(Tg[t]); Tt=norm(Tt-Nl*(Tt*Nl).sum(1,keepdims=True)); Bt=np.cross(Nl,Tt); Bt*=np.sign((Bt*Bg[t]).sum(1,keepdims=True))
FN=norm(np.cross(e1,e2))[t]; side=np.abs(FN[:,1])>.7; cen=np.zeros((Q.max()+1,3)); lo=cen.copy(); hi=cen.copy()
for i in range(Q.max()+1): v=V[F[Q==i].ravel()]; lo[i],hi[i]=v.min(0),v.max(0)
size=hi-lo; big=lambda i:size[i]
RECV=0; GRIP=[i for i in range(len(size)) if (C[Q==i]==4).all() and size[i,2]>9 and lo[i,0]>-12][0]; FORE=[i for i in range(len(size)) if (C[Q==i]==4).all() and size[i,0]>12][0]; PAD=[i for i in range(len(size)) if (C[Q==i]==4).all() and hi[i,0]<-25][0]; FORK=[i for i in range(len(size)) if (C[Q==i]==1).all() and lo[i,0]>36 and size[i,1]>3][0]; DRUM=[i for i in range(len(size)) if (C[Q==i]==1).all() and abs(size[i,0]-9.9)<.2 and abs(size[i,2]-9.9)<.2][0]; CAP=[i for i in range(len(size)) if (C[Q==i]==0).all() and lo[i,0]>36][0]; PL=[i for i in range(len(size)) if (C[Q==i]==0).all() and abs(size[i,0]-7)<.1 and size[i,1]<1]; print(dict(grip=GRIP,fore=FORE,pad=PAD,fork=FORK,drum=DRUM,cap=CAP,plates=PL))
GR=[[(10.4,3.4),(10.4,-1.2)],[(10.4,.9),(15.6,.9)],[(-9.3,3.4),(-10.9,.9),(-12.5,.7)]]
def height(P):        # cm, only small things: grooves, ribs, grain
    h=np.zeros(len(P)); xz=P[:,[0,2]]; m=(q==RECV)&side
    if m.any(): d=np.min([seg(xz[m],g) for g in GR],0); h[m]-=.06*ss(.11,.05,d)
    m=q==GRIP; p_=P[m]; a=np.abs(((p_[:,0]*.55+p_[:,2])*1.55)%1-.5); a2=np.abs(((-p_[:,0]*.55+p_[:,2])*1.55)%1-.5); h[m]-=.05*np.maximum(ss(.12,.02,a),ss(.12,.02,a2))*(p_[:,2]<-5)*(p_[:,2]>-12.6)
    m=q==FORE; h[m]-=.09*ss(.17,.06,np.abs((P[m,0]*1.1)%1-.5)); m=q==PAD; h[m]-=.09*ss(.17,.06,np.abs((P[m,2]*1.0)%1-.5))
    m=q==DRUM; an=np.degrees(np.arctan2(P[m,2]+9.9,P[m,0]-9)); rr=np.hypot(P[m,2]+9.9,P[m,0]-9); h[m]-=.08*ss(.20,.08,np.abs((an/15)%1-.5))*ss(4.3,4.6,rr)
    return h
eps=.02; h0=height(P); gx=(height(P+Tt*eps)-h0)/eps; gy=(height(P+Bt*eps)-h0)/eps; g=fbm(P,3.2,3,5); g2=fbm(P,.9,3,6); nz=fbm(P,.22,3,7); sr=fbm(P*np.array([.35,1,2.2]),2.6,2,9); s2=fbm(P@np.array([[.8,0,.6],[0,1,0],[-.6,0,.8]])*np.array([.25,1,2.8]),2.0,2,11)
# grain of the rubber and the black plastic
gr=lambda P_:fbm(P_,9.,1,21); rb=np.where(c==4,.016,np.where(c==1,.006,.0015)); g0=gr(P); gx+=rb*(gr(P+Tt*.05)-g0)/.05; gy+=rb*(gr(P+Bt*.05)-g0)/.05; nm=norm(np.stack([-gx,-gy,np.ones(len(P))],1)); tick('height')
de=np.full(len(P),9.)
for k in range(5): m=c==k; ek=E[E[:,3]==k][:,:3]; de[m]=cKDTree(ek).query(P[m],distance_upper_bound=2.,workers=4)[0] if len(ek) and m.any() else 9.
de=np.minimum(de,9); wear=np.clip(ss(.15,.02,de-.26*(g2+.7*nz)+.02),0,1)*ss(-.45,.10,nz+.6*g2); scr=ss(.40,.52,sr)*ss(-.05,.25,nz)+.8*ss(.42,.54,s2)*ss(.0,.3,-nz); tick('edges')
import bpy        # soft shadows in the corners
if not os.path.exists('work/ao.npy') or os.path.getmtime('work/ao.npy')<os.path.getmtime('work/uv.npz'):
    bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; me=bpy.data.meshes.new('r'); me.from_pydata(V.tolist(),[],F.tolist()); u=me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv',UV.astype(np.float32).ravel()); o=bpy.data.objects.new('r',me); S.collection.objects.link(o); me.shade_smooth(); me.normals_split_custom_set([tuple(x) for x in N.reshape(-1,3)]); mt=bpy.data.materials.new('m'); mt.use_nodes=True; im=bpy.data.images.new('ao',1024,1024,float_buffer=True); nn=mt.node_tree.nodes.new('ShaderNodeTexImage'); nn.image=im; mt.node_tree.nodes.active=nn; me.materials.append(mt); S.world=bpy.data.worlds.new('W'); S.world.light_settings.distance=6; S.render.engine='CYCLES'; S.cycles.samples=48; S.render.bake.margin=6; o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.bake(type='AO'); a=np.array(im.pixels[:],np.float32).reshape(1024,1024,4)[...,0]; np.save('work/ao.npy',nd.gaussian_filter(a,.7))
ao=np.load('work/ao.npy'); uvp=(UV[t]*w[...,None]).sum(1)*1024-.5; ao=np.clip(nd.map_coordinates(ao,[uvp[:,1],uvp[:,0]],order=1,mode='nearest'),0,1); tick('ao')
BASE=np.array([(.098,.024,.215),(.020,.018,.024),(.085,.082,.092),(1,.45,.02),(.012,.0115,.013)]); RO=np.array([.40,.58,.34,.35,.80]); ME=np.array([.55,.0,.92,0,0]); YEL=np.array([.80,.42,.012])
col=BASE[c]*(1+.24*nz+.20*g2)[:,None]; ro=RO[c]+.13*g2+.12*nz; me=ME[c].copy(); xz=P[:,[0,2]]
y=np.zeros(len(P)); m=(q==RECV)&side; y[m]=ss(.19,.13,seg(xz[m],[(-11.6,-.35),(-9.55,2.12),(-1.0,2.12),(1.95,-1.02),(14.9,-1.02)])); m=(q==CAP); y[m]=ss(.20,.14,np.abs(P[m,0]-37.55)); m=np.isin(q,PL)&side; k=(P[:,0]-(P[:,2]+3.25)*(1.7/4.8)-15.7)%6.55; y[m]=ss(.17,.11,np.abs(k[m]-4.75))*ss(1.35,1.2,P[m,2])*ss(-3.0,-2.85,P[m,2])
m=q==FORK; hz=((P[:,0]+P[:,2]*1.0)/1.5)%1; y[m]=(ss(.0,.04,hz[m]-.5)*ss(1.0,.96,hz[m]))*side[m]*ss(-6.5,-6.4,P[m,2])*ss(-4.75,-4.85,P[m,2])
y*=1-.9*ss(.30,.44,g2+.5*nz)-.0; y=np.clip(y,0,1)*(1-.8*np.clip(scr,0,1)); col=col*(1-y[:,None])+YEL*(1+.3*nz[:,None])*y[:,None]; me*=1-y; ro=ro*(1-y)+.5*y
W=np.array([(.40,.36,.43),(.11,.105,.115),(.42,.41,.42),(1,.45,.02),(.035,.034,.036)]); WM=np.array([.95,.05,1,0,0]); wk=np.array([.85,.75,.8,0,.6])[c]; a=np.clip(wear*wk+.45*scr*np.array([.8,.4,.5,0,.2])[c],0,1); col=col*(1-a[:,None])+W[c]*a[:,None]; me=me*(1-a)+WM[c]*a; ro=ro*(1-.25*a)
ca=np.clip(1-ao,0,1); d_=np.clip(ss(.35,.85,ca+.35*nz)*.55+.10*ss(.1,.5,nz),0,1); col=col*(1-d_[:,None])+np.array([.030,.026,.024])*d_[:,None]; ro=ro+.22*d_; me*=1-.6*d_; col*=(.55+.45*ao)[:,None]*(1-.6*np.clip(-h0/.06,0,1)*(q==RECV))[:,None]
gl=(c==3).astype(float)*(.72+.28*ss(.02,.30,de)); em=np.array([1,.47,.014])*gl[:,None]; col[c==3]*=.25
srgb=lambda x:np.where(x<.0031308,x*12.92,1.055*np.clip(x,1e-6,None)**(1/2.4)-.055); u8=lambda x:(np.clip(x,0,1)*255+.5).astype(np.uint8); jx=nd.distance_transform_edt(~ok,return_distances=False,return_indices=True); far=jx[0]*RES+jx[1]
def save(x,n,q_=1): f=np.zeros((RES*RES,)+x.shape[1:],np.uint8); f[idx]=u8(x); im=Image.fromarray(f[far][::-1]); im=im.resize((RES//q_,)*2,Image.BOX) if q_>1 else im; im.save(f'final/EnemyRifle_{n}.png',compress_level=6)
save(srgb(col),'BaseColor'); save(nm*.5+.5,'Normal'); save(np.clip(ro,.12,.95),'Roughness'); save(me,'Metallic'); save(ao,'AO'); save(srgb(em),'Emissive'); np.savez('work/low.npz',v=V,f=F,n=N,uv=UV,c=C); tick('saved')
