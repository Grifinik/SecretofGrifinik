# ctex.py [res] : textures of the commander's clothes from the detailed surface -> game/final/EnemyCommander_*.png
import os; GD='game'; NM='EnemyCommander'; sys_=__import__('sys'); sys_.path.append('..')
import sys,time,os; t0=time.time(); from rast import *; from scipy.spatial import cKDTree; from scipy import ndimage as nd; from sdf import fbm,ss
RES=int(sys.argv[1]) if len(sys.argv)>1 else 4096; tick=lambda s:print(f'[{time.time()-t0:5.1f}] {s}',flush=True); norm=lambda a:a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-9); srgb=lambda c:np.where(c<.0031308,c*12.92,1.055*np.clip(c,1e-6,None)**(1/2.4)-.055); u8=lambda a:(np.clip(a,0,1)*255+.5).astype(np.uint8)
h=np.load(GD+'/work/look.npz'); V,N,p_,A=h['V'],h['N'],h['p'],h['A']; z=np.load(GD+'/work/low.npz'); T=np.load(GD+'/work/tan.npz'); FL=z['f']; LV=z['v']; UV=z['uv']
mv=np.load(GD+'/work/mv.npz'); LO,EV=mv['v'],mv['t']      # where the corners were before cfix.py (colours come from there), and where its edge was evened
P2=np.concatenate([UV.reshape(-1,2)*RES,np.ones((len(FL)*3,1))],1).astype(np.float32); _,TI,B=zbuf(P2,np.arange(len(FL)*3,dtype=np.int32).reshape(-1,3),RES,RES); ok=TI>=0; idx=np.flatnonzero(ok); ti=TI.ravel()[idx]; bb=B.reshape(-1,2)[idx]; ww=np.concatenate([1-bb.sum(1,keepdims=True),bb],1).astype(np.float32); del TI,B; tick(f'filled {ok.mean():.3f}')
import bpy
def bake_ao():
    bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; me=bpy.data.meshes.new('r'); me.from_pydata(LV.tolist(),[],FL.tolist()); u=me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv',UV.astype(np.float32).ravel()); o=bpy.data.objects.new('r',me); S.collection.objects.link(o); me.shade_smooth(); mt=bpy.data.materials.new('m'); mt.use_nodes=True; im=bpy.data.images.new('ao',2048,2048,float_buffer=True); nn=mt.node_tree.nodes.new('ShaderNodeTexImage'); nn.image=im; mt.node_tree.nodes.active=nn; me.materials.append(mt); S.world=bpy.data.worlds.new('W'); S.world.light_settings.distance=14; S.render.engine='CYCLES'; S.cycles.samples=32; S.render.bake.margin=6; o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.bake(type='AO'); a=np.empty(2048*2048*4,np.float32); im.pixels.foreach_get(a); return nd.gaussian_filter(a.reshape(2048,2048,4)[...,0],.8)
if not os.path.exists(GD+'/work/ao.npy') or os.path.getmtime(GD+'/work/ao.npy')<os.path.getmtime(GD+'/work/low.npz'): np.save(GD+'/work/ao.npy',bake_ao())
AO=np.load(GD+'/work/ao.npy'); tick('shadows in the corners')
M=RES*RES; bc=np.zeros((M,3),np.uint8); nm=np.zeros((M,3),np.uint8); ro=np.zeros(M,np.uint8); me=np.zeros(M,np.uint8); ao=np.zeros(M,np.uint8); em=np.zeros((M,3),np.uint8); pt=z['p'][FL[ti,0]]
PS=[q for q in range(18) if (pt==q).any()]; OF={q:np.where(p_==q)[0] for q in PS}; KD={q:cKDTree(V[OF[q]]) for q in PS}; SG={q:.13 for q in PS}; SG.update({0:.16,13:.16,7:.17,8:.14,11:.07,14:.08,16:.09,6:.09}); CLO=(0,1,2,3,5,7,13,17); GLC=np.array([1,.47,.014])
def frame(t,w): nl=(T['N'][t]*w[...,None]).sum(1); tl=(T['T'][t]*w[...,None]).sum(1); sg=np.sign(tl[:,3:]); tl=tl[:,:3]; return nl.astype(np.float64),tl.astype(np.float64),(np.cross(nl,tl)*sg).astype(np.float64)
def put(j,x,fr,c,r,m_,e,t,w):
    x=norm(np.linalg.solve(np.stack([fr[1],fr[2],fr[0]],2),x[...,None])[...,0]); x[:,2]=np.maximum(x[:,2],.12); nm[j]=u8(norm(x)*.5+.5); u=(UV[t]*w[...,None]).sum(1)*2048-.5; a=np.clip(nd.map_coordinates(AO,[u[:,1],u[:,0]],order=1,mode='nearest')*1.08,0,1); ao[j]=u8(a); bc[j]=u8(srgb(c*(.62+.38*a)[:,None])); ro[j]=u8(r); me[j]=u8(m_); em[j]=u8(srgb(GLC*e[:,None]))
for q in PS:
    al=np.flatnonzero(pt==q)
    for s in range(0,len(al),900000):
        k_=al[s:s+900000]; j=idx[k_]; t=ti[k_]; w=ww[k_]; tv=FL[t]; P=(LO[tv]*w[...,None]).sum(1).astype(np.float64); fr=frame(t,w); Nh=norm(fr[0])
        d,i=KD[q].query(P,k=6,workers=4); i=OF[q][i]; k=np.exp(-(d/SG[q])**2)+1e-7; k*=np.clip((N[i]*Nh[:,None]).sum(-1)+.35,.02,1); k/=k.sum(1,keepdims=True); a=(A[i]*k[...,None]).sum(1); x=norm((N[i]*k[...,None]).sum(1).astype(np.float64)); ev=(EV[tv]*w).sum(1)[:,None]; x=norm(x*(1-ev)+Nh*ev)
        if q==0:          # the coat's edge at the collar: no red of the lining on the outside
            e1=ev[:,0]>.2; red=e1&(a[:,0]>a[:,2]*.9)&(a[:,1]<.35*a[:,0]); pur=e1&(a[:,2]>1.5*a[:,0])
            if pur.any(): a[red]=np.median(a[pur],0); print('red edge points painted over',red.sum(),'of',e1.sum())
        g=fbm(P,1.6,3,77); sr=fbm(P*np.array([1,1,.22]),4.5,2,78); cl=a[:,5]
        if q in CLO:      # cloth: small weave and wrinkles in the light
            f_=lambda Q:.050*fbm(Q,1.7,3,91)+.012*fbm(Q,7.,1,92); f0=f_(P); e_=.05; gr=np.stack([(f_(P+np.eye(3)[c]*e_)-f0)/e_ for c in range(3)],1); gr-=x*(gr*x).sum(1,keepdims=True); x=norm(x-gr*cl[:,None]*1.0)
        amp=.04 if q==5 else .10
        put(j,x,fr,a[:,:3]*(1+amp*g+.08*sr*(q!=5)*(1-cl))[:,None],np.clip(a[:,3]+.08*g+.06*sr*(1-cl),.12,1),a[:,4],np.zeros(len(j)),t,w)
    tick(f'part {q}')
# gloves: black leather with a fine grain
al=np.flatnonzero(pt==18)
for s in range(0,len(al),900000):
    k_=al[s:s+900000]; j=idx[k_]; t=ti[k_]; w=ww[k_]; P=(LV[FL[t]]*w[...,None]).sum(1).astype(np.float64); fr=frame(t,w); x=norm(fr[0]); f_=lambda Q:.040*fbm(Q,2.6,4,51); f0=f_(P); e_=.04; gr=np.stack([(f_(P+np.eye(3)[c]*e_)-f0)/e_ for c in range(3)],1); gr-=x*(gr*x).sum(1,keepdims=True); g=fbm(P,1.4,3,52); put(j,norm(x-gr),fr,np.array([.011,.009,.012])*(1+.2*g)[:,None],np.clip(.40+.08*g,.1,1),np.zeros(len(j)),np.zeros(len(j)),t,w)
tick('gloves'); jx=nd.distance_transform_edt(~ok,return_distances=False,return_indices=True); far=(jx[0]*RES+jx[1]).ravel()
def save(a,n_,q=1): a=a[far].reshape((RES,RES)+a.shape[1:])[::-1]; im=Image.fromarray(a); im=im.resize((RES//q,RES//q),Image.BOX) if q>1 else im; im.save(f'{GD}/final/{NM}_{n_}.png',compress_level=6)
q=2 if RES>=4096 else 1; save(bc,'BaseColor'); save(nm,'Normal'); save(ro,'Roughness',q); save(me,'Metallic',q); save(ao,'AO',q); save(em,'Emissive',q); tick('saved '+str({f:round(os.path.getsize(GD+'/final/'+f)/1e6,1) for f in sorted(os.listdir(GD+'/final')) if f.endswith('.png')}))
