# rast.py : fast software renderer (numba z-buffer, shadow maps, SSAO, GGX) for quick looks. No Blender needed.
import os,sys,math; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE+'/pylib'); os.environ.setdefault('NUMBA_CACHE_DIR',HERE+'/work/nbc')
import numpy as np, numba as nb
from PIL import Image
nb.set_num_threads(int(os.environ.get('NT',3)))
def vnormals(v,f):
    a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]]; n=np.cross(b-a,c-a); N=np.zeros_like(v,dtype=np.float64)
    for k in range(3):
        for j in range(3): N[:,j]+=np.bincount(f[:,k],weights=n[:,j],minlength=len(v))
    return (N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)).astype(np.float32)
def look(eye,tgt,up=(0,0,1)):
    e=np.asarray(eye,float);t=np.asarray(tgt,float); z=t-e; z/=np.linalg.norm(z); x=np.cross(z,up); 
    if np.linalg.norm(x)<1e-3: x=np.array([1,0,0.])
    x/=np.linalg.norm(x); y=np.cross(x,z); return np.stack([x,y,z]),e
@nb.njit(parallel=True,cache=True,fastmath=True)
def zbuf_(P,f,W,H,nt):   # P: x,y (pixels), z (1/depth or linear, larger = nearer). returns tri id, bary, z. tile-parallel over rows
    Z=np.full((H,W),-1e30,np.float32); T=np.full((H,W),-1,np.int32); B=np.zeros((H,W,2),np.float32); band=(H+nt-1)//nt
    for q in nb.prange(nt):
        r0=q*band; r1=min(H,r0+band)
        for i in range(len(f)):
            a,b,c=f[i,0],f[i,1],f[i,2]; 
            if P[a,2]<=-1e29 or P[b,2]<=-1e29 or P[c,2]<=-1e29: continue
            y0=min(P[a,1],P[b,1],P[c,1]); y1=max(P[a,1],P[b,1],P[c,1])
            if y1<r0 or y0>r1: continue
            x0=min(P[a,0],P[b,0],P[c,0]); x1=max(P[a,0],P[b,0],P[c,0])
            if x1<0 or x0>W: continue
            ar=(P[b,0]-P[a,0])*(P[c,1]-P[a,1])-(P[c,0]-P[a,0])*(P[b,1]-P[a,1])
            if abs(ar)<1e-9: continue
            for y in range(max(r0,int(math.ceil(y0-.5))),min(r1,int(math.floor(y1-.5))+1)):
                for x in range(max(0,int(math.ceil(x0-.5))),min(W,int(math.floor(x1-.5))+1)):
                    px=x+.5;py=y+.5
                    w1=((px-P[a,0])*(P[c,1]-P[a,1])-(P[c,0]-P[a,0])*(py-P[a,1]))/ar; w2=((P[b,0]-P[a,0])*(py-P[a,1])-(px-P[a,0])*(P[b,1]-P[a,1]))/ar
                    if w1<-1e-6 or w2<-1e-6 or w1+w2>1+1e-6: continue
                    z=P[a,2]*(1-w1-w2)+P[b,2]*w1+P[c,2]*w2
                    if z>Z[y,x]: Z[y,x]=z; T[y,x]=i; B[y,x,0]=w1; B[y,x,1]=w2
    return Z,T,B
def zbuf(P,f,W,H): return zbuf_(P,f,W,H,12)
class Cam:
    def __init__(s,eye,tgt,lens,W,H,sensor=36.): s.R,s.e=look(eye,tgt); s.f=lens/sensor*W; s.W=W;s.H=H
    def proj(s,v):
        p=(v-s.e)@s.R.T; z=p[:,2]; ok=z>2; q=np.empty((len(v),3),np.float32); zz=np.where(ok,z,1); q[:,0]=s.W/2+p[:,0]/zz*s.f; q[:,1]=s.H/2-p[:,1]/zz*s.f; q[:,2]=np.where(ok,1/zz,-1e30); return q
def shadowmap(v,f,L,tgt,S=1400,ext=330):   # directional
    R,e=look(np.asarray(tgt)+np.asarray(L)*1000,tgt); p=(v-e)@R.T; P=np.stack([S/2+p[:,0]/ext*S/2,S/2-p[:,1]/ext*S/2,-p[:,2]],1).astype(np.float32); Z,_,_=zbuf(P,f,S,S); return Z,R,e,S,ext
def spotmap(v,f,pos,tgt,S=1000,fov=100):
    lens=18/math.tan(math.radians(fov/2)); c=Cam(pos,tgt,lens,S,S); Z,_,_=zbuf(c.proj(v),f,S,S); return Z,c
def shsample(sm,p,bias=1.2):
    if isinstance(sm[1],Cam):
        Z,c=sm; q=(p-c.e)@c.R.T; z=np.maximum(q[...,2],1e-3); x=c.W/2+q[...,0]/z*c.f; y=c.H/2-q[...,1]/z*c.f; S=c.W; r=np.zeros(p.shape[:-1])
        for dx,dy in((-1,-1),(1,-1),(0,0),(-1,1),(1,1)):
            xi=np.clip((x+dx).astype(int),0,S-1); yi=np.clip((y+dy).astype(int),0,S-1); zz=Z[yi,xi]; r+=(1/z>=zz-bias/np.maximum(z*z,1e-6))
        return r/5*(q[...,2]>0)*((x>0)&(x<S)&(y>0)&(y<S))
    Z,R,e,S,ext=sm; q=(p-e)@R.T; x=S/2+q[...,0]/ext*S/2; y=S/2-q[...,1]/ext*S/2; r=np.zeros(p.shape[:-1])
    for dx,dy in((-1,-1),(1,-1),(0,0),(-1,1),(1,1)):
        xi=np.clip((x+dx).astype(int),0,S-1); yi=np.clip((y+dy).astype(int),0,S-1); r+=(-q[...,2]>=Z[yi,xi]-bias)
    return r/5
@nb.njit(parallel=True,cache=True,fastmath=True)
def ssao(D,N,Pp,f,rad,n):   # D depth, N normal (world), Pp world pos
    H,W=D.shape; out=np.ones((H,W),np.float32)
    for y in nb.prange(H):
        for x in range(W):
            if D[y,x]<=0: continue
            r=rad*f/D[y,x]; r=min(r,90.); o=0.;w=0.; ph=((x*12.9898+y*78.233)%6.2831)
            for i in range(n):
                a=ph+i*2.39996; q=r*math.sqrt((i+.5)/n); X=int(x+math.cos(a)*q); Y=int(y+math.sin(a)*q)
                if X<0 or Y<0 or X>=W or Y>=H: continue
                w+=1
                if D[Y,X]<=0: continue
                dx=Pp[Y,X,0]-Pp[y,x,0];dy=Pp[Y,X,1]-Pp[y,x,1];dz=Pp[Y,X,2]-Pp[y,x,2]; l=math.sqrt(dx*dx+dy*dy+dz*dz)+1e-4; c=(dx*N[y,x,0]+dy*N[y,x,1]+dz*N[y,x,2])/l
                if c>.08 and l<rad*2.2: o+=(c-.08)*(1-l/(rad*2.2))*2.2
            if w>0: out[y,x]=max(0.,1-1.25*o/w)
    return out
def tone(c,exp=1.): c=np.maximum(c*exp,0); c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); return np.clip(c,0,1)**(1/2.2)
def ggx(N,V,L,a):
    H=V+L; H/=np.maximum(np.linalg.norm(H,axis=-1,keepdims=True),1e-6); nh=np.clip((N*H).sum(-1),0,1); nl=np.clip((N*L).sum(-1),0,1); nv=np.clip((N*V).sum(-1),1e-3,1); vh=np.clip((V*H).sum(-1),0,1); a2=a**2; d=a2/(math.pi*((nh*nh*(a2-1)+1)**2)+1e-9); k=a/2; g=1/((nl*(1-k)+k)*(nv*(1-k)+k)+1e-6)/4; F=.04+.96*(1-vh)**5; return d*g*F*nl
def render(v,f,cam,lights,amb=((.35,.4,.5),(.10,.09,.08)),col=None,rough=None,vn=None,tex=None,uv=None,tang=None,emis=None,floor=(.10,.10,.105),exp=1.,ss=2,ao=26.,wall=None,fog=None):
    """lights: list of dict(type dir|spot, dir|pos, tgt, col, shadow) ; col/rough per vertex, or tex=dict(bc,n,r,e,ao) with uv per corner (len(f),3,2) and tang per corner (len(f),3,4)"""
    W,H=cam.W*ss,cam.H*ss; c2=Cam.__new__(Cam); c2.R,c2.e,c2.f,c2.W,c2.H=cam.R,cam.e,cam.f*ss,W,H; v=np.asarray(v,np.float32); nv=len(v)
    G=2500.; gv=[[-G,-G,0],[G,-G,0],[G,G,0],[-G,G,0.]]
    g=np.linspace(-1,1,25)*G; gx,gy=np.meshgrid(g,g); gv=np.stack([gx.ravel(),gy.ravel(),np.zeros(625)],1); gi=np.arange(24)[:,None]*25+np.arange(24); gi=gi.ravel(); gf=np.concatenate([np.stack([gi,gi+1,gi+26],1),np.stack([gi,gi+26,gi+25],1)])
    if wall is not None:
        wx=wall; q=np.stack([gx.ravel(),np.full(625,wx),gy.ravel()+G*.0],1); gf=np.concatenate([gf,gf+625]); gv=np.concatenate([gv,q])
    vv=np.concatenate([v,gv.astype(np.float32)]); ff=np.concatenate([f,gf+nv]).astype(np.int32); nf=len(f)
    Z,T,B=zbuf(c2.proj(vv),ff,W,H); hit=T>=0; body=hit&(T<nf); t=np.where(hit,T,0); w1,w2=B[...,0],B[...,1]; w0=1-w1-w2; iz=c2.proj(vv)[:,2]; tri=ff[t]; pw=np.stack([w0*iz[tri[...,0]],w1*iz[tri[...,1]],w2*iz[tri[...,2]]],-1); pw/=pw.sum(-1,keepdims=True)
    P=(vv[tri]*pw[...,None]).sum(-2); D=np.where(hit,1/np.maximum(Z,1e-9),0).astype(np.float32)
    if vn is None: vn=vnormals(v,f)
    N=np.zeros(P.shape,np.float32); N[...,2]=1; 
    if wall is not None: k=hit&(T>=nf+len(gf)//2); N[k]=(0,-1,0)
    tb=tri[body]; wb=pw[body][...,None]; nb_=(vn[tb]*wb).sum(-2); C=np.zeros(P.shape,np.float32); C[...]=floor; R=np.full(P.shape[:2],.8,np.float32); E=np.zeros(P.shape,np.float32); aot=np.ones(P.shape[:2],np.float32)
    if tex is not None:
        tt=T[body]; U=(uv[tt]*wb).sum(-2); 
        def smp(im):
            h,w=im.shape[:2]; x=np.clip(U[:,0]*w-.5,0,w-1.001); y=np.clip((1-U[:,1])*h-.5,0,h-1.001); i=x.astype(int); j=y.astype(int); a=(x-i)[:,None]; b=(y-j)[:,None]; im=im.reshape(h,w,-1); return (im[j,i]*(1-a)*(1-b)+im[j,i+1]*a*(1-b)+im[j+1,i]*(1-a)*b+im[j+1,i+1]*a*b).astype(np.float32)/255
        bc=smp(tex['bc'])[:,:3]; C[body]=np.where(bc<.04045,bc/12.92,((bc+.055)/1.055)**2.4); R[body]=smp(tex['r'])[:,0]
        if 'ao' in tex: aot[body]=smp(tex['ao'])[:,0]
        if 'e' in tex: e=smp(tex['e'])[:,:3]; E[body]=np.where(e<.04045,e/12.92,((e+.055)/1.055)**2.4)*tex.get('es',3.)
        if 'n' in tex:
            nm=smp(tex['n'])[:,:3]*2-1; tg=(tang[tt]*wb).sum(-2); tN=nb_/np.linalg.norm(nb_,axis=1,keepdims=True); tT=tg[:,:3]; bT=np.cross(nb_,tT)*np.sign(tg[:,3:]); nb_=tT*nm[:,:1]+bT*nm[:,1:2]+nb_*nm[:,2:3]
    else:
        C[body]=(np.asarray(col,np.float32)[tb]*wb).sum(-2) if col is not None and np.ndim(col)==2 else (col if col is not None else (.32,.31,.29))
        R[body]=(np.asarray(rough,np.float32)[tb][...,None]*wb).sum(-2)[:,0] if rough is not None and np.ndim(rough)==1 else (rough or .55)
        if emis is not None: E[body]=(np.asarray(emis,np.float32)[tb]*wb).sum(-2)
    nb_/=np.maximum(np.linalg.norm(nb_,axis=1,keepdims=True),1e-9); N[body]=nb_; V=c2.e-P; V/=np.linalg.norm(V,axis=-1,keepdims=True); k=(N*V).sum(-1); fl=(k<0)&body; N[fl]-=(k[fl]*1.0)[:,None]*V[fl]; N/=np.maximum(np.linalg.norm(N,axis=-1,keepdims=True),1e-9)
    A=ssao(D,N.astype(np.float32),P.astype(np.float32),float(c2.f),ao,20) if ao else np.ones(D.shape); A=A*aot; up=N[...,2:3]*.5+.5; col_=C*(np.array(amb[0])*up+np.array(amb[1])*(1-up))*A[...,None]
    # soft ambient reflection for the wet look
    fr=.04+.5*(1-np.clip((N*V).sum(-1),0,1))**5; Rf=2*(N*V).sum(-1,keepdims=True)*N-V; ur=Rf[...,2:3]*.5+.5; col_+=(np.array(amb[0])*ur**2)*(fr*(1-R)*A)[...,None]*1.5
    rr=np.clip(R,.05,1)**2
    for l in lights:
        if l['type']=='dir': L=np.asarray(l['dir'],float); L=L/np.linalg.norm(L); sh=shsample(shadowmap(vv[:nv],f,L,l.get('tgt',(0,20,60)),ext=l.get('ext',330)),P) if l.get('shadow',True) else 1.; Lv=np.broadcast_to(L,P.shape); I=np.ones(D.shape)
        else:
            Lv=np.asarray(l['pos'],float)-P; d=np.linalg.norm(Lv,axis=-1); Lv=Lv/np.maximum(d,1)[...,None]; I=(100./np.maximum(d,20))**2; sh=1.
            if l.get('shadow',True): sh=shsample(spotmap(vv[:nv],f,l['pos'],l.get('tgt',(0,-60,60)),fov=l.get('fov',110)),P)
            if 'cone' in l: ax=np.asarray(l['tgt'],float)-np.asarray(l['pos'],float); ax/=np.linalg.norm(ax); ca=-(Lv*ax).sum(-1); c0=math.cos(math.radians(l['cone'])); I=I*np.clip((ca-c0)/(1-c0)*2.5,0,1)
        nl=np.clip((N*Lv).sum(-1),0,1); s=(nl*I*sh)[...,None]*np.array(l['col']); col_+=C*s*(.6+.4*A[...,None])/1.; col_+=(ggx(N,V,Lv,rr)*I*sh)[...,None]*np.array(l['col'])*(.4+.6*A[...,None])
    col_+=E; bg=np.array(amb[0])*.25; col_[~hit]=bg
    if fog: k=np.clip((D-fog[0])/(fog[1]-fog[0]),0,1)[...,None]; k[~hit]=1; col_=col_*(1-k)+np.array(fog[2])*k
    im=tone(col_,exp); im=im.reshape(cam.H,ss,cam.W,ss,3).mean((1,3)); return (im*255+.5).astype(np.uint8)
STUDIO=[dict(type='dir',dir=(-.55,-.75,.95),col=(2.6,2.45,2.25)),dict(type='dir',dir=(.9,.7,.45),col=(1.1,1.3,1.6),shadow=False),dict(type='dir',dir=(-.9,.8,.3),col=(.5,.6,.8),shadow=False)]
def sph(az,el): a,e=math.radians(az),math.radians(el); return np.array([math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)])
VW={'q':((0,20,62),900,-38,12,60,.6),'side':((0,35,66),1150,90,4,66,.42),'front':((0,-120,75),620,0,6,60,.8),'top':((0,35,70),1150,0,88,60,.7),'back':((0,60,70),900,145,20,60,.6),'head':((0,-190,82),330,-55,10,60,.7),'headL':((0,-190,82),330,55,10,60,.7),'headside':((0,-190,82),330,-90,3,60,.6),'headf':((0,-200,80),300,-14,2,60,.8),'crouch':((0,-200,85),260,-20,4,32,.7),'qr':((0,20,62),900,38,12,60,.6),'sideR':((0,35,66),1150,-90,4,66,.42),'arm':((60,-75,50),300,35,12,60,.8),'under':((0,-100,60),420,-30,-14,50,.7),'flank':((30,0,85),330,80,12,60,.7),'hands':((55,-100,20),220,20,35,60,.7),'eye':((22,-172,102),120,55,6,60,.7),'mouth':((0,-215,78),190,-25,2,60,.8),'spine':((0,-30,140),330,-70,35,60,.7),'eyeR':((-22,-172,102),120,-55,6,60,.7)}
def views(v,f,vs,R=640,studio_rot=True,**kw):
    ims=[]
    for n in vs:
        c,d,az,el,ln,asp=VW[n]; cam=Cam(np.array(c)+sph(az,el)*d,c,ln,R,int(R*asp)); LL=[]
        for l in STUDIO:
            l=dict(l); a=math.radians(az); x,y,z=l['dir']; l['dir']=(x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a),z); l['tgt']=c; l['ext']=min(330,d*.55); LL.append(l)
        ims.append(render(v,f,cam,LL,**kw))
    return ims
def sheet(ims,cols,out,pad=3):
    rows=[ims[i:i+cols] for i in range(0,len(ims),cols)]; W=max(sum(i.shape[1]+pad for i in r) for r in rows); H=sum(max(i.shape[0] for i in r)+pad for r in rows); S=np.zeros((H,W,3),np.uint8); y=0
    for r in rows:
        x=0
        for i in r: S[y:y+i.shape[0],x:x+i.shape[1]]=i; x+=i.shape[1]+pad
        y+=max(i.shape[0] for i in r)+pad
    Image.fromarray(S).save(out,quality=91)
if __name__=='__main__':
    import time; t=time.time(); z=np.load(sys.argv[1]); vs=sys.argv[3].split(','); R=int(sys.argv[4]) if len(sys.argv)>4 else 640
    ims=views(z['v'],z['f'],vs,R,col=z['c'] if 'c' in z.files else None,rough=z['r'] if 'r' in z.files else None); sheet(ims,int(os.environ.get('COLS',2)),sys.argv[2]); print('rendered',round(time.time()-t,1))
