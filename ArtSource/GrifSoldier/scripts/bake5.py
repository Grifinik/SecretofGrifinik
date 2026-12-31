# bake5.py [res] : textures from the high surface -> final/GrifSoldier_*.png
import sys,time,os; t0=time.time(); from wts import *; from scipy.spatial import cKDTree; from scipy import ndimage as nd; from PIL import Image; import numba as nb; from sdf import fbm; from rast import vnormals
def tick(s): print(f'[{time.time()-t0:5.1f}] {s}',flush=True)
RES=int(sys.argv[1]) if len(sys.argv)>1 else 4096; h=np.load('work/hi.npz'); V=h['v'].astype(float); F=h['f']; p_=h['p']; Z={k:h[k] for k in('open','line','hole','rim','ring','mail','seam')}; N=np.asarray(vnormals(V,F),float); n=len(V); sc=float(h['sc'])
# ---- the look, once for every point of the high surface (the same recipe as the approved pictures)
cv=np.zeros(n); cb=np.zeros(n)
for q,(st,ks) in enumerate(((3,1.),(9,1.),(9,1.6),(24,1.6))):
    I_=np.where(p_==q)[0]; st=int(round(st*(1.5/sc)**2)); U=V[I_]
    for s_,out,k_ in((st,cv,ks),(st*14,cb,1.)): T=cKDTree(U[::s_]); _,I=T.query(U,k=36,workers=4); out[I_]=((U-U[::s_][I].mean(1))*N[I_]).sum(1)*k_
tick('edges'); head=(p_==1); crest=(p_==2); sw=(p_==3); edge=ss(.12,.45,cv); line_=ss(.22,.02,Z['line']); eye=ss(.12,-.04,Z['open'])*head*(N[:,1]<.75); hole=ss(.2,.0,Z['hole']); rim=ss(.35,.0,Z['rim'])*head; nz=fbm(V,.09,4,7); nf=fbm(V,.55,3,8); sl=V[:,1]*sw
br=np.clip(ss(26,-2,V[:,2]+14*nz)*.75*(p_==0)+ss(.24,.5,nz)*.5*(p_==0)+sw*ss(70,112,sl+9*nz)*.75,0,1)
E1=(1.5*line_*np.clip(.75+1.5*fbm(V,.16,3,41),.10,1.5)+.30*edge*np.clip(.7+1.6*fbm(V,.10,3,42),.15,1.4)+.10*rim+.25*crest*(.3+.7*ss(-.05,.3,cv))+.16*sw*ss(0,14,sl-9)+.012)*(1-.9*hole)*(1+.35*nf)*(1-.70*head); E1=np.clip(E1,.004,2)*(1-eye)
ed=.8*ss(.13,.30,cv)*head*(1-hole); ba=(1-.97*hole)*(1-.9*ss(.12,.0,Z['seam']))*(1-.6*line_); BCv=np.array([.17,.142,.13])*ba[:,None]*(1+.25*nf)[:,None]; BCv=BCv*(1-ed[:,None])+np.array([.62,.52,.46])*ed[:,None]; BCv[eye>.5]=.01
AOv=np.clip(1-.75*ss(.0,-1.1,cb)-.35*ss(-.05,-.4,cv),.12,1)*(1-.8*hole); A=np.concatenate([BCv,E1[:,None],eye[:,None],br[:,None],AOv[:,None],(1-line_*.4)[:,None]],1).astype(np.float32); tick('look')
z=np.load('work/low.npz'); T=np.load('work/tan.npz'); FL=z['f']
src=open('../../env/scp682/bake.py').read(); exec(src[src.index('@nb.njit(parallel=True,cache=True)\ndef rast'):src.index("I,B=rast(")].replace('cache=True','cache=False'))
I,B=rast(z['uv'].astype(np.float64),RES); ok=I>=0; idx=np.flatnonzero(ok); ti=I.ravel()[idx]; bb=B.reshape(-1,2)[idx]; ww=np.concatenate([1-bb.sum(1,keepdims=True),bb],1); del I,B; tick(f'filled {ok.mean():.3f}')
KD=[cKDTree(V[p_==q]) for q in range(4)]; OF=[np.where(p_==q)[0] for q in range(4)]; SG=(.20,.11,.12,.09); norm=lambda a:a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-9); srgb=lambda c:np.where(c<.0031308,c*12.92,1.055*np.clip(c,1e-6,None)**(1/2.4)-.055); u8=lambda a:(np.clip(a,0,1)*255+.5).astype(np.uint8)
M=RES*RES; bc=np.zeros((M,3),np.uint8); nm=np.zeros((M,3),np.uint8); ro=np.zeros(M,np.uint8); me=np.zeros(M,np.uint8); ao=np.zeros(M,np.uint8); em=np.zeros((M,3),np.uint8); fa=np.zeros(M,np.uint8); pt=z['p'][FL[ti,0]]
for q in range(4):
    al=np.flatnonzero(pt==q)
    for s in range(0,len(al),900000):
        k_=al[s:s+900000]; j=idx[k_]; t=ti[k_]; w=ww[k_].astype(np.float32); tv=FL[t]; P=(z['v'][tv]*w[...,None]).sum(1).astype(np.float64); nl=(T['N'][t]*w[...,None]).sum(1); tl=(T['T'][t]*w[...,None]).sum(1); sg=np.sign(tl[:,3:]); tl=tl[:,:3]; bl=np.cross(nl,tl)*sg; Nh=norm(nl.astype(np.float64))
        d,i=KD[q].query(P,k=6,workers=4); i=OF[q][i]; k=np.exp(-(d/SG[q])**2)+1e-7; k*=np.clip((N[i]*Nh[:,None]).sum(-1)+.35,.02,1); k/=k.sum(1,keepdims=True); a=(A[i]*k[...,None]).sum(1); x=norm((N[i]*k[...,None]).sum(1))
        g=fbm(P,1.6,3,77); sr=fbm(P*np.array([1,1,.22]),4.5,2,78)      # fine wear and scratches
        R=np.stack([tl,bl,nl],2).astype(np.float64); x=norm(np.linalg.solve(R,x[...,None])[...,0]); x[:,2]=np.maximum(x[:,2],.12); nm[j]=u8(norm(x)*.5+.5)
        bc[j]=u8(srgb(a[:,:3]*(1+.35*g+.25*sr)[:,None])); ro[j]=u8(.37+.16*g+.12*sr+.25*a[:,3].clip(0,.6)); me[j]=u8(.8*(1-a[:,4])*np.ones(len(j))); ao[j]=u8(a[:,6]); fa[j]=u8(a[:,5])
        e=np.clip(a[:,3]/1.6,0,1)[:,None]; t_=np.clip(e/.75,0,1); col=np.array([1,.10,.004])*(1-t_)+np.array([1,.33,.045])*t_; em[j]=u8(srgb(col*e*(1-a[:,4:5])+np.array([.012,.13,1.])*a[:,4:5]))
tick('texels'); jx=nd.distance_transform_edt(~ok,return_distances=False,return_indices=True); far=(jx[0]*RES+jx[1]).ravel()
def save(a,n_,q=1): a=a[far].reshape((RES,RES)+a.shape[1:])[::-1]; im=Image.fromarray(a); im=im.resize((RES//q,RES//q),Image.BOX) if q>1 else im; im.save(f'final/GrifSoldier_{n_}.png',compress_level=6)
q=2 if RES>=4096 else 1; save(bc,'BaseColor'); save(nm,'Normal'); save(ro,'Roughness',q); save(me,'Metallic',q); save(ao,'AO',q); save(em,'Emissive',q); save(fa,'Fade',q); tick('saved '+str({f:round(os.path.getsize('final/'+f)/1e6,1) for f in sorted(os.listdir('final')) if f.endswith('.png')}))
