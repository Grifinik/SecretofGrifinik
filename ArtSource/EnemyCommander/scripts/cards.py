# cards.py : fine hair on top of the sleek hair: along the hairline, over the head to the knot, loose strands, brows, lashes
import numpy as np,math; from mathutils import Vector; from npx import *; import sculpt,face,eyes
TILE=np.load(sculpt.HERE+'/tex/tiles.npy',allow_pickle=True).item(); rg=np.random.default_rng(7); nrm=lambda v:v/(np.linalg.norm(v)+1e-9)
class Cards:
    def __init__(s): s.v=[];s.n=[];s.f=[];s.uv=[]
    def add(s,rows,nr,tile,u0=0,u1=1,flip=False,v0=0.,v1=1.0,k=1):
        rows=np.asarray(rows,float); nr=np.asarray(nr,float); q,m=rows.shape[:2]; b=len(s.v); x,y,w,h=TILE[tile]; s.v+=rows.reshape(-1,3).tolist(); s.n+=nr.reshape(-1,3).tolist()
        def uv(i,j): u=j/(m-1); u=1-u if flip else u; return ((x+3+(w-6)*(u0+(u1-u0)*u))/2048,1-(y+1+(h-3)*(v0+(v1-v0)*i/(q-1)))/2048)
        for i in range(q-1):
            for j in range(m-1): s.f.append((b+i*m+j,b+i*m+j+1,b+(i+1)*m+j+1,b+(i+1)*m+j)); s.uv+=[uv(i,j),uv(i,j+1),uv(i+1,j+1),uv(i+1,j)]
def build(H,UL):
    C=Cards(); B=sculpt.bvh(H); K=face.KN+np.array([0,-.6,-.2])
    def fdir(p,n): r=nrm(p-face.HC); d=face.POLE-r*(r@face.POLE); d=d-n*(d@n); return nrm(d)
    def near(p): h=B.find_nearest(Vector(p)); return np.array(h[0]),np.array(h[1])
    # roots on the hairline
    co,no,_=sculpt.arr(H.data); az,el=face.azel(co); dl=el-np.interp(np.abs(az),face.HL[:,0],face.HL[:,1]); earz=(np.abs(co[:,0])>6.9)&(co[:,1]>-2.0)&(co[:,1]<3.8)&(co[:,2]<169.6)
    edge=np.where((np.abs(dl)<3.2)&~earz&(co[:,2]>158))[0]; ins=np.where((dl>1)&(dl<16)&~earz&(co[:,2]>159))[0]
    def strand(p,L,lift,ds=.8,jit=.12,lift1=None):
        P=[];N_=[]; q=np.array(p,float); d=None; l=0; jv=rg.normal(size=3)*jit
        while l<=L:
            c,n=near(q); 
            if np.linalg.norm(c-K)<3.6 or (abs(c[0])>6.75 and -2.6<c[1]<4.2 and 161<c[2]<170.3): break
            f=nrm(fdir(c,n)+jv*(1-l/L*.7)); f=f if d is None else nrm(.4*d+.6*f); f=nrm(f-n*(f@n)); t=l/L; P.append(c+n*(.02+lift*ss(0,.25,t) if lift1 is None else .02+lift*ss(0,.3,t)+(lift1-lift)*t**2)); N_.append(n); d=f; q=c+f*ds; l+=ds
        return np.array(P),np.array(N_)
    def card(P,N_,W,tile,m=2,v0=0.,v1=1.,taper=.35,cup=.04):
        T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9; rows=[];nr=[]; k=len(P)
        for i in range(k):
            t=i/(k-1); a=nrm(np.cross(N_[i],T[i])); w=W*(1-taper*t**2); u=np.linspace(-.5,.5,m); rows.append([P[i]+a*w*q-N_[i]*cup*W*4*q*q for q in u]); nr.append([nrm(N_[i]+a*q*.8) for q in u])
        C.add(rows,nr,tile,flip=rg.random()>.5,v0=v0,v1=v1)
    for i in rg.choice(edge,420,replace=False):      # short hairs that start in the skin and lie back over the edge
        P,N_=strand(co[i],rg.uniform(2.2,5.0),rg.uniform(.05,.30),ds=.7)
        if len(P)>2: card(P,N_,rg.uniform(.5,1.0),f"r{rg.integers(0,2)}",v0=.0,v1=.95)
    for i in rg.choice(np.where((dl>.8)&(dl<5)&~earz&(co[:,2]>158))[0],260,replace=False):
        P,N_=strand(co[i],rg.uniform(9,24),rg.uniform(.10,.24),ds=1.3,jit=.06)
        if len(P)>4: card(P,N_,rg.uniform(.45,1.05),f"h{rg.integers(2,6)}",m=3)
    for i in rg.choice(ins,230,replace=False):
        P,N_=strand(co[i],rg.uniform(8,20),rg.uniform(.05,.16),ds=1.3,jit=.10)
        if len(P)>4: card(P,N_,rg.uniform(.4,.9),f"h{rg.integers(3,6)}",m=3)
    for i in rg.choice(np.r_[edge,ins],46,replace=False):     # a few loose ones that stand off
        P,N_=strand(co[i],rg.uniform(6,16),.15,ds=1.1,jit=.25,lift1=rg.uniform(.35,.95))
        if len(P)>4: card(P,N_,rg.uniform(.25,.5),f"w{rg.integers(0,4)}")
    # two thin strands in front of the ears
    for s,L,w_ in():
        p=np.array([s*6.9,-4.4+rg.uniform(-.3,.3),167.6]); P=[];N_=[]
        for t in np.linspace(0,1,9): c,n=near(p+np.array([-s*.25*t,-.6*np.sin(t*2.2)+.3*t,-L*t])); P.append(c+n*(.05+.30*np.sin(np.pi*min(1,t*1.1)))); N_.append(n)
        card(np.array(P),np.array(N_),w_,f"w{rg.integers(1,4)}",taper=.5)
    # the fringe: a parting above her left eye; the hair falls from it across the forehead to her right and, shorter, to her left; two longer locks frame the face
    def fr_pt(x,z):
        h=B.ray_cast(Vector((x,-60,z)),Vector((0,1,0)),120); return (np.array(h[0]),np.array(h[1])) if h[0] is not None else near(np.array([x,-7.,z]))
    def fall(path,lift,W,tile,m=3,taper=.45,cut=1.0,jt=.10):
        P=smooth_line(np.asarray(path,float),20); P=P[:max(8,int(20*cut))]; N_=[]; k=len(P)
        for a in range(k):
            t=a/19; c,n=near(P[a]); d=(P[a]-c)@n; want=.10+lift*math.sin(math.pi*min(1,t*1.15+.05))**.8+.10*t
            if d<want: P[a]=P[a]+n*(want-d)
            o=np.array([P[a][0]*.10,-1.,.35-.5*t]); N_.append(nrm(n*.7+nrm(o)*.5))
        P[1:-1]=.25*P[:-2]+.5*P[1:-1]+.25*P[2:]; card(P,np.array(N_),W,tile,m=m,taper=taper)
    PX,PZ=2.6,175.6                                              # the parting
    def lock(s,u,back):       # u 0 = next to the parting (longest reach to the middle of the face) .. 1 = at the temple
        x0=PX+s*(.15+u*(4.6 if s<0 else 2.9)); r0,n0=near(np.array([x0,-8.8+back*3.4,PZ+back*1.7-u*.7])); 
        if s<0: tx=lerp(-2.4,-7.3,u**.75); tz=lerp(169.6,163.2,u**1.5)
        else: tx=lerp(5.6,7.7,u**.8); tz=lerp(168.0,162.0,u**1.2)
        e,_=fr_pt(np.clip(tx,-6.4,6.4),max(tz,165.)); e=np.array([tx,e[1]-(.35 if abs(tx)<6.4 else -.9*(abs(tx)-6.4)),tz]); mid=(r0+e)/2; q1=r0+np.array([s*.25*(1-u),-.9,.55]); q2,_=fr_pt(np.clip(x0+(tx-x0)*.42,-6.6,6.6),lerp(r0[2],tz,.40)); q2=q2+np.array([0,-.75,0]); q3,_=fr_pt(np.clip(x0+(tx-x0)*.80,-6.6,6.6),lerp(r0[2],tz,.74)); q3=q3+np.array([0,-.55,0])
        return np.array([r0,q1,q2,q3,e])
    for k in range(210):
        s=-1 if k%10<7 else 1; u=rg.random()**.85; bk=rg.random()**1.4; P=lock(s,u,bk); P=P+rg.normal(size=(5,3))*np.array([.10,.05,.10])*np.array([0,.6,1,1.4,2.0])[:,None]
        thin=k%6==0; fall(P,rg.uniform(.35,.95)*(1-.25*u),rg.uniform(.8,1.5) if not thin else rg.uniform(.3,.55),f"h{rg.integers(2,6)}" if not thin else f"w{rg.integers(0,4)}",cut=rg.uniform(.82,1.0),taper=.62)
    LK={-1:[(2.0,-8.2,176.0),(-2.2,-10.6,175.0),(-6.2,-9.9,171.6),(-8.1,-8.9,167.0),(-7.9,-8.8,162.6),(-6.9,-9.2,158.6),(-6.7,-9.3,155.2)],1:[(3.2,-8.2,176.0),(5.8,-9.4,174.3),(7.7,-8.9,170.8),(8.1,-8.2,166.6),(7.6,-8.4,162.6),(7.2,-8.5,160.2)]}
    for s in(1,-1):
        base=np.array(LK[s])
        for i in range(26 if s<0 else 18):
            j=rg.normal(size=3)*np.array([.26,.42,.30]); q=base+j[None]*np.linspace(.4,1.4,len(base))[:,None]+rg.normal(size=base.shape)*.10; fall(q,rg.uniform(.35,.8),rg.uniform(1.0,1.8) if i%4 else rg.uniform(.35,.6),f"h{rg.integers(2,6)}" if i%4 else f"w{rg.integers(0,3)}",cut=rg.uniform(.74,1.0),taper=.66)
    # brows
    for s in(-1,1):
        for i in range(64):
            u=(i+rg.random())/64; bx=1.35+u*4.45; bz=float(face.BZ(u))+rg.uniform(-.22,.16)*(1-.75*u); h=B.ray_cast(Vector((s*bx,-60,bz)),Vector((0,1,0)),120)
            if h[0] is None: continue
            c=np.array(h[0]); nn=np.array(h[1]); an=lerp(1.15,.25,min(1,u*2.6)) if u<.38 else lerp(.25,-.52,(u-.38)/.62); f=np.array([s*math.cos(an),0,math.sin(an)])+rg.normal(size=3)*.08; f-=nn*(f@nn); f=nrm(f); L=lerp(.50,.66,u)*rg.uniform(.75,1.15); sd=np.cross(nn,f); W=.27*rg.uniform(.8,1.2); rows=[];ns_=[]
            for j in range(3): t=j/2; o=c-nn*.02+f*L*t+nn*(.09*t-.03*t*t); rows.append([o-sd*W/2,o+sd*W/2]); ns_.append([nn,nn])
            C.add(rows,ns_,f'e{rg.integers(1,4) if u<.12 or u>.85 else rg.integers(0,4)}',flip=rg.random()>.5)
    for U,L in UL:       # lashes
        for P,tl,w0,upz in((U,'lashU',.78,1),(L,'lashL',.30,-1)):
            P=smooth_line(P[3:-3],17); rows=[[],[],[]]
            for i,p in enumerate(P):
                out=np.array([(p[0]-(P[0,0]+P[-1,0])/2)*.42,-1.0,upz*.10]); out/=np.linalg.norm(out); o=p+np.array([0,-.05,upz*.04]); rows[0].append(o); rows[1].append(o+out*w0*.50+np.array([0,0,.07*upz])); rows[2].append(o+out*w0*.80+np.array([0,0,(.40 if upz>0 else .12)*upz]))
            C.add(np.array(rows),np.tile(np.array([0,-.8,.6*upz]),(3,17,1)),tl)
    V=np.array(C.v); N_=np.array(C.n); UV=np.array(C.uv).reshape(-1,4,2)
    for i,f in enumerate(C.f):
        g=np.cross(V[f[2]]-V[f[0]],V[f[3]]-V[f[1]])
        if g@N_[list(f)].sum(0)<0: C.f[i]=tuple(f[::-1]); UV[i]=UV[i][::-1].copy()
    import bpy; D=bpy.data; me=D.meshes.new('cards'); me.from_pydata(V.tolist(),[],C.f); me.uv_layers.new(name='UV').data.foreach_set('uv',UV.reshape(-1,2).astype(np.float32).ravel()); me.shade_smooth(); me.normals_split_custom_set_from_vertices((N_/np.linalg.norm(N_,axis=1,keepdims=True)).tolist()); o=D.objects.new('cards',me); bpy.context.scene.collection.objects.link(o); print('card quads',len(C.f)); return o
