# etex.py [res] : textures of the enemy soldier from the detailed surface and the old uniform -> game/final/Enemy_*.png
import os; EL_=bool(os.environ.get('ELITE')); GD='game_elite' if EL_ else 'game'; NM='EnemyElite' if EL_ else 'Enemy'; RD='rifle_big' if EL_ else 'rifle'
import sys,time,os; t0=time.time(); from rast import *; from scipy.spatial import cKDTree; from scipy import ndimage as nd; from sdf import fbm,ss
RES=int(sys.argv[1]) if len(sys.argv)>1 else 4096; tick=lambda s:print(f'[{time.time()-t0:5.1f}] {s}',flush=True); norm=lambda a:a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-9); srgb=lambda c:np.where(c<.0031308,c*12.92,1.055*np.clip(c,1e-6,None)**(1/2.4)-.055); u8=lambda a:(np.clip(a,0,1)*255+.5).astype(np.uint8)
h=np.load(GD+'/work/look.npz'); V,N,p_,A=h['V'],h['N'],h['p'],h['A']; z=np.load(GD+'/work/low.npz'); T=np.load(GD+'/work/tan.npz'); FL=z['f']; LV=z['v']; UV=z['uv']
P2=np.concatenate([UV.reshape(-1,2)*RES,np.ones((len(FL)*3,1))],1).astype(np.float32); _,TI,B=zbuf(P2,np.arange(len(FL)*3,dtype=np.int32).reshape(-1,3),RES,RES); ok=TI>=0; idx=np.flatnonzero(ok); ti=TI.ravel()[idx]; bb=B.reshape(-1,2)[idx]; ww=np.concatenate([1-bb.sum(1,keepdims=True),bb],1).astype(np.float32); del TI,B; tick(f'filled {ok.mean():.3f}')
import bpy
def bake_ao():
    bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; me=bpy.data.meshes.new('r'); me.from_pydata(LV.tolist(),[],FL.tolist()); u=me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv',UV.astype(np.float32).ravel()); o=bpy.data.objects.new('r',me); S.collection.objects.link(o); me.shade_smooth(); mt=bpy.data.materials.new('m'); mt.use_nodes=True; im=bpy.data.images.new('ao',2048,2048,float_buffer=True); nn=mt.node_tree.nodes.new('ShaderNodeTexImage'); nn.image=im; mt.node_tree.nodes.active=nn; me.materials.append(mt); S.world=bpy.data.worlds.new('W'); S.world.light_settings.distance=14; S.render.engine='CYCLES'; S.cycles.samples=32; S.render.bake.margin=6; o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.bake(type='AO'); a=np.empty(2048*2048*4,np.float32); im.pixels.foreach_get(a); return nd.gaussian_filter(a.reshape(2048,2048,4)[...,0],.8)
if not os.path.exists(GD+'/work/ao.npy') or os.path.getmtime(GD+'/work/ao.npy')<os.path.getmtime(GD+'/work/low.npz'): np.save(GD+'/work/ao.npy',bake_ao())
AO=np.load(GD+'/work/ao.npy'); tick('shadows in the corners')
M=RES*RES; bc=np.zeros((M,3),np.uint8); nm=np.zeros((M,3),np.uint8); ro=np.zeros(M,np.uint8); me=np.zeros(M,np.uint8); ao=np.zeros(M,np.uint8); em=np.zeros((M,3),np.uint8); pt=z['p'][FL[ti,0]]
KD=[cKDTree(V[p_==q]) for q in range(5)]; OF=[np.where(p_==q)[0] for q in range(5)]; SG=(.09,.10,.17,.13 if EL_ else .21,.19); GLC=np.array([1,.47,.014])
def frame(t,w): nl=(T['N'][t]*w[...,None]).sum(1); tl=(T['T'][t]*w[...,None]).sum(1); sg=np.sign(tl[:,3:]); tl=tl[:,:3]; return nl.astype(np.float64),tl.astype(np.float64),(np.cross(nl,tl)*sg).astype(np.float64)
def put(j,x,fr,c,r,m_,e,t,w):
    x=norm(np.linalg.solve(np.stack([fr[1],fr[2],fr[0]],2),x[...,None])[...,0]); x[:,2]=np.maximum(x[:,2],.12); nm[j]=u8(norm(x)*.5+.5); u=(UV[t]*w[...,None]).sum(1)*2048-.5; a=np.clip(nd.map_coordinates(AO,[u[:,1],u[:,0]],order=1,mode='nearest')*1.08,0,1); ao[j]=u8(a); bc[j]=u8(srgb(c*(.62+.38*a)[:,None])); ro[j]=u8(r); me[j]=u8(m_); em[j]=u8(srgb(GLC*e[:,None]))
for q in range(5):
    al=np.flatnonzero(pt==q)
    for s in range(0,len(al),900000):
        k_=al[s:s+900000]; j=idx[k_]; t=ti[k_]; w=ww[k_]; tv=FL[t]; P=(LV[tv]*w[...,None]).sum(1).astype(np.float64); fr=frame(t,w); Nh=norm(fr[0])
        d,i=KD[q].query(P,k=6,workers=4); i=OF[q][i]; k=np.exp(-(d/SG[q])**2)+1e-7; k*=np.clip((N[i]*Nh[:,None]).sum(-1)+.35,.02,1); k/=k.sum(1,keepdims=True); a=(A[i]*k[...,None]).sum(1); x=norm((N[i]*k[...,None]).sum(1).astype(np.float64))
        g=fbm(P,1.6,3,77); sr=fbm(P*np.array([1,1,.22]),4.5,2,78); cl=a[:,6]
        if q in(2,4):       # cloth: small weave and wrinkles in the light
            f_=lambda Q:.055*fbm(Q,1.7,3,91)+.010*fbm(Q,7.,1,92); f0=f_(P); e_=.05; gr=np.stack([(f_(P+np.eye(3)[c]*e_)-f0)/e_ for c in range(3)],1); gr-=x*(gr*x).sum(1,keepdims=True); x=norm(x-gr*1.15)
        put(j,x,fr,a[:,:3]*(1+.13*g+.12*sr*(1-cl))[:,None],np.clip(a[:,3]+.10*g+.08*sr,.2,1),a[:,4],a[:,5]*np.clip(1.,0,1),t,w)
    tick(f'part {q}')
# the uniform: closest place on the old guard's body, his textures in purple
b=np.load('work/Guard.npz'); bv,bf,buv=b['v'].astype(np.float64),b['f'],b['uv'].astype(np.float64); bn=[str(x) for x in b['bones']]; c=b['c']; bw=np.array([b['w'][c==i].sum(0).argmax() if (c==i).any() else 0 for i in range(c.max()+1)]); keep=np.array([i in(8,22) or bn[bw[i]].startswith(('hand_','thumb','index','middle','ring','pinky','foot','ball','calf','thigh')) for i in range(c.max()+1)])[c]; m=keep[bf[:,0]]; bf,buv=bf[m],buv[m]
wv,wi=np.unique(np.round(bv,3),axis=0,return_inverse=True); wn=np.asarray(vnormals(wv,wi[bf].reshape(-1,3)),float)[wi.ravel()]
e1,e2=bv[bf[:,1]]-bv[bf[:,0]],bv[bf[:,2]]-bv[bf[:,0]]; d1,d2=buv[:,1]-buv[:,0],buv[:,2]-buv[:,0]; r=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; r=np.where(np.abs(r)<1e-12,1e-12,r); TG=norm((e1*d2[:,1:]-e2*d1[:,1:])/r[:,None]); BG=norm((e2*d1[:,:1]-e1*d2[:,:1])/r[:,None])
@nb.njit(parallel=True,cache=False)
def near(P,I,A_,B_,C_):        # the closest of the listed triangles: number and place in it
    n=len(P); T_=np.zeros(n,np.int64); W_=np.zeros((n,3))
    for q in nb.prange(n):
        best=1e30
        for k in range(I.shape[1]):
            t=I[q,k]; a=A_[t]; ab=B_[t]-a; ac=C_[t]-a; ap=P[q]-a; d00=(ab*ab).sum(); d01=(ab*ac).sum(); d11=(ac*ac).sum(); d20=(ap*ab).sum(); d21=(ap*ac).sum(); de=d00*d11-d01*d01
            if de<1e-14: continue
            v=(d11*d20-d01*d21)/de; w=(d00*d21-d01*d20)/de; v=max(v,0.); w=max(w,0.); s=v+w
            if s>1: v/=s; w/=s
            x=a+v*ab+w*ac-P[q]; d=(x*x).sum()
            if d<best: best=d; T_[q]=t; W_[q,0]=1-v-w; W_[q,1]=v; W_[q,2]=w
    return T_,W_
G='/home/user/SecretofGrifinik/ArtSource/Guard/v2/Guard_'; img=lambda f,m_:np.asarray(Image.open(f).convert(m_))[::-1]
X={'bc':img('work/base_bc.png','RGB'),'n':img(G+'Normal.png','RGB'),'r':img(G+'Roughness.png','L'),'m':img(G+'Metallic.png','L')}
def smp(a,u):
    H,W_=a.shape[:2]; x=np.clip(u[:,0]*W_-.5,0,W_-1.001); y=np.clip(u[:,1]*H-.5,0,H-1.001); x0=x.astype(int); y0=y.astype(int); fx=x-x0; fy=y-y0; g=lambda yy,xx:a[yy,xx].astype(np.float32)/255; s=(slice(None),None) if a.ndim==3 else slice(None); return g(y0,x0)*((1-fx)*(1-fy))[s]+g(y0,x0+1)*(fx*(1-fy))[s]+g(y0+1,x0)*((1-fx)*fy)[s]+g(y0+1,x0+1)*(fx*fy)[s]
KT=cKDTree(bv[bf].mean(1)); al=np.flatnonzero(pt==5); lin=lambda c:np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4)
for s in range(0,len(al),900000):
    k_=al[s:s+900000]; j=idx[k_]; t=ti[k_]; w=ww[k_]; P=(LV[FL[t]]*w[...,None]).sum(1).astype(np.float64); fr=frame(t,w); _,I=KT.query(P,k=14,workers=4); tt,wt=near(P,I,bv[bf[:,0]],bv[bf[:,1]],bv[bf[:,2]]); u=(buv[tt]*wt[...,None]).sum(1); x=smp(X['n'],u)*2-1; n0=norm((wn[bf[tt]]*wt[...,None]).sum(1)); tg=norm(TG[tt]-n0*(TG[tt]*n0).sum(1,keepdims=True)); bg=np.cross(n0,tg); bg*=np.sign((bg*BG[tt]).sum(1,keepdims=True)); x=norm(tg*x[:,:1]+bg*x[:,1:2]+n0*x[:,2:]); x*=np.where((x*norm(fr[0])).sum(1,keepdims=True)<-.2,-1,1); put(j,x,fr,lin(smp(X['bc'],u)),smp(X['r'],u),smp(X['m'],u),np.zeros(len(j)),t,w)
tick('uniform'); jx=nd.distance_transform_edt(~ok,return_distances=False,return_indices=True); far=(jx[0]*RES+jx[1]).ravel()
def save(a,n_,q=1): a=a[far].reshape((RES,RES)+a.shape[1:])[::-1]; im=Image.fromarray(a); im=im.resize((RES//q,RES//q),Image.BOX) if q>1 else im; im.save(f'{GD}/final/{NM}_{n_}.png',compress_level=6)
q=2 if RES>=4096 else 1; save(bc,'BaseColor'); save(nm,'Normal'); save(ro,'Roughness',q); save(me,'Metallic',q); save(ao,'AO',q); save(em,'Emissive',q); tick('saved '+str({f:round(os.path.getsize(GD+'/final/'+f)/1e6,1) for f in sorted(os.listdir(GD+'/final')) if f.endswith('.png')}))
