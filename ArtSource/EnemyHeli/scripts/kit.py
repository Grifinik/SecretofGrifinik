# kit.py : polygon kit for the enemy vehicles (cm, nose +X, left +Y, up +Z). Every part goes into PARTS with a class and a group.
import bpy,bmesh,math,numpy as np; from mathutils import Vector; from mathutils.bvhtree import BVHTree; from scipy.interpolate import PchipInterpolator,CubicSpline
CLS=['PUR','BLK','MET','GLW','RUB','GLS']; PARTS=[]; G=dict(g='BODY',t='hull'); bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
X,Y,Z=(1,0,0),(0,1,0),(0,0,1); V3=lambda *a:np.array(a,float)
def emit(vs,fs,cls,bev=0,seg=1,ang=28,wn=False):
    me=bpy.data.meshes.new('p'); me.from_pydata([tuple(map(float,v)) for v in vs],[],[tuple(int(i) for i in f) for f in fs]); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4); bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=1e-4); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new('p',me); S.collection.objects.link(o); me.shade_smooth()
    if bev: m=o.modifiers.new('b','BEVEL'); m.width=bev; m.segments=seg; m.limit_method='ANGLE'; m.angle_limit=math.radians(ang); m.harden_normals=not wn; m.use_clamp_overlap=True
    else: me.set_sharp_from_angle(angle=math.radians(ang))
    if wn: m=o.modifiers.new('w','WEIGHTED_NORMAL'); m.keep_sharp=True; m.weight=80
    PARTS.append((o,CLS.index(cls),G['g'],G['t'])); return o
def inset(p,d):
    p=np.array(p,float); a=.5*sum(p[i-1][0]*p[i][1]-p[i][0]*p[i-1][1] for i in range(len(p))); p=p if a>0 else p[::-1]; o=[]
    for i in range(len(p)):
        e0=p[i]-p[i-1]; e1=p[(i+1)%len(p)]-p[i]; n0=np.array([-e0[1],e0[0]])/np.linalg.norm(e0); n1=np.array([-e1[1],e1[0]])/np.linalg.norm(e1); m=n0+n1; m/=max(1+n0@n1,.35); o.append(p[i]+m*d)
    return p,np.array(o)
MAP={'xz':lambda p,t:(p[0],t,p[1]),'yz':lambda p,t:(t,p[0],p[1]),'xy':lambda p,t:(p[0],p[1],t)}
def loft(secs,cls,bev=0,seg=1,ang=28,cap=True,wn=False):       # list of rings with the same number of 3D points
    n=len(secs[0]); vs=[v for s in secs for v in s]; fs=[[k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i] for k in range(len(secs)-1) for i in range(n)]
    if cap in(True,'a'): fs+=[list(range(n))[::-1]]
    if cap in(True,'b'): fs+=[[(len(secs)-1)*n+i for i in range(n)]]
    return emit(vs,fs,cls,bev,seg,ang,wn)
def prism(pts,lo,hi,cls,ch=0.,bev=.5,pl='xz',seg=1):
    if lo>hi: lo,hi=hi,lo
    P,I=inset(pts,ch); g=MAP[pl]; L=[(I,lo),(P,lo+ch),(P,hi-ch),(I,hi)] if ch else [(P,lo),(P,hi)]; return loft([[g(q,t) for q in r] for r,t in L],cls,bev,seg)
def both(pts,y0,hw,cls,**k):
    for s in(1,-1): prism(pts,s*y0-hw,s*y0+hw,cls,**k)
def basis(a):
    a=Vector(a).normalized(); u=Vector((1,0,0)) if abs(a.z)>.9 else Vector((0,0,1)); u=(u-a*u.dot(a)).normalized(); return a,u,a.cross(u)
def lathe(c,ax,prof,cls,n=20,bev=0,ang=35,ph=0.):
    a,u,w=basis(ax); c=Vector(c); vs=[]; R=[]
    for t,r in prof:
        if r<1e-6: R.append([len(vs)]); vs.append(c+a*t)
        else: R.append(list(range(len(vs),len(vs)+n))); vs+=[c+a*t+(u*math.cos(2*math.pi*(i+ph)/n)+w*math.sin(2*math.pi*(i+ph)/n))*r for i in range(n)]
    fs=[]
    for A,B in zip(R,R[1:]):
        for i in range(n):
            j=(i+1)%n
            if len(A)==1 and len(B)==1: continue
            fs.append([A[0],B[j],B[i]] if len(A)==1 else [A[i],A[j],B[0]] if len(B)==1 else [A[i],A[j],B[j],B[i]])
    for q,e in((R[0],1),(R[-1],0)):
        if len(q)>1: fs.append(q[::-1] if e else q)
    return emit(vs,fs,cls,bev,1,ang)
def rod(a,b,r,cls,r2=None,n=10,bev=0): a,b=V3(*a),V3(*b); L=np.linalg.norm(b-a); return lathe(a,b-a,[(0,r),(L,r if r2 is None else r2)],cls,n,bev,40)
def tube(P,r,cls,n=8,m=22,rib=0.):
    P=np.array(P,float); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; c=CubicSpline(t,P) if len(P)>2 else (lambda T,d=0:np.outer(1-T/t[-1],P[0])+np.outer(T/t[-1],P[1]) if not d else np.tile(P[1]-P[0],(len(T),1))); T=np.linspace(0,t[-1],m); Q=c(T); D_=c(T,1); vs=[]
    pu=None
    for i,(q,d) in enumerate(zip(Q,D_)):
        d=Vector(d).normalized(); u=Vector(basis(d)[1]) if pu is None else (pu-d*pu.dot(d)).normalized(); pu=u; w=d.cross(u); rr=r+rib*(i%2); vs.append([Vector(q)+(u*math.cos(2*math.pi*k/n)+w*math.sin(2*math.pi*k/n))*rr for k in range(n)])
    return loft(vs,cls,0,1,50)
def beam(a,b,w,h,cls,up=Z,bev=.4,w2=None,h2=None):       # box between two points
    a,b=V3(*a),V3(*b); d=(b-a)/np.linalg.norm(b-a); s=np.cross(up,d); s/=np.linalg.norm(s); u=np.cross(d,s); w2=w if w2 is None else w2; h2=h if h2 is None else h2
    return loft([[p+s*q*w_/2+u*r*h_/2 for q,r in((-1,-1),(1,-1),(1,1),(-1,1))] for p,w_,h_ in((a,w,h),(b,w2,h2))],cls,bev)
def rnd(P,r,n=3):        # round the corners of a closed ring
    P=np.array(P,float); o=[]
    for i in range(len(P)):
        a,b,c=P[i-1],P[i],P[(i+1)%len(P)]; la,lc=np.linalg.norm(a-b),np.linalg.norm(c-b); ra=min(r,la*.42); rc=min(r,lc*.42); p0=b+(a-b)/la*ra; p1=b+(c-b)/lc*rc
        for t in np.linspace(0,1,n+1): o.append(p0*(1-t)**2+2*b*t*(1-t)+p1*t*t)
    return np.array(o)
def pane(q,d,cls,out=.6,deep=1.5,bev=.35,ch=0):      # a plate on a (nearly) flat polygon, d from its border
    q=np.array(q,float); c=q.mean(0); n=sum(np.cross(q[i]-c,q[(i+1)%len(q)]-c) for i in range(len(q))); n/=np.linalg.norm(n); u=q[1]-q[0]; u-=n*(u@n); u/=np.linalg.norm(u); w=np.cross(n,u); p2=np.c_[(q-c)@u,(q-c)@w]; _,I=inset(p2,d)
    return I,(c,u,w,n),loft([[c+u*a+w*b+n*t+0*n for a,b in r] for r,t in((I,-deep),(I,out))],cls,bev)
def bvh(o): dg=bpy.context.evaluated_depsgraph_get(); return BVHTree.FromObject(o,dg)
def onto(tree,poly,side,th,cls,ch=.5,bev=.35,sink=1.2,sub=0,pl='xz'):      # plate that lies on the skin; poly in x,z seen from the side (or x,y from above for side 'T'/'B')
    P=np.array(poly,float)
    if sub: P=np.concatenate([P[i]+(P[(i+1)%len(P)]-P[i])*np.linspace(0,1,sub+1)[:-1,None] for i in range(len(P))])
    P,I=inset(P,ch)
    def hit(p):
        if side in('T','B'): o=Vector((p[0],p[1],600 if side=='T' else -100)); d=Vector((0,0,-1 if side=='T' else 1))
        else: o=Vector((p[0],side*400,p[1])); d=Vector((0,-side,0))
        h=tree.ray_cast(o,d); assert h[0] is not None,('no skin at',p,side); return np.array(h[0]),np.array(h[1])
    H=[hit(p) for p in P]; HI=[hit(p) for p in I]; n=np.mean([h[1] for h in H],0); n/=np.linalg.norm(n)
    return loft([[h[0]-n*sink for h in H],[h[0]+n*(th-ch) for h in H],[h[0]+n*th for h in HI]],cls,bev)
def skin(tree,x,z,side): h=tree.ray_cast(Vector((x,side*400,z)),Vector((0,-side,0))); return np.array(h[0]),np.array(h[1])
def export(path):
    V=[];F=[];N=[];C=[];Q=[];E=[];R=[]; GR=[]; k=0; dg=bpy.context.evaluated_depsgraph_get()
    for i,(o,c,g,_t) in enumerate(PARTS):
        if g not in GR: GR.append(g)
        bm=bmesh.new(); bm.from_mesh(o.data)
        for e in bm.edges:
            if len(e.link_faces)==2 and e.calc_face_angle(0)>.45 and e.is_convex: a,b=e.verts[0].co,e.verts[1].co; m=max(2,int((b-a).length/1.2)); E.append(np.c_[np.array([a.lerp(b,t)[:] for t in np.linspace(0,1,m)]),np.full(m,c)])
        bm.free(); me=o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); v=np.array([q.co[:] for q in me.vertices]); f=np.array([t.vertices[:] for t in me.loop_triangles]); cn=np.array([q.vector[:] for q in me.corner_normals]); l=np.array([t.loops[:] for t in me.loop_triangles]); V.append(v);F.append(f+k);N.append(cn[l]);C.append(np.full(len(f),c));Q.append(np.full(len(f),i));R.append(np.full(len(f),GR.index(g)));k+=len(v); o.evaluated_get(dg).to_mesh_clear()
    V,F,N,C,Q,R=[np.concatenate(a) for a in(V,F,N,C,Q,R)]; a=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1); ok=a>1e-5; print('verts',len(V),'tris',ok.sum(),'parts',len(PARTS),V.min(0).round(),V.max(0).round(),{GR[i]:int((R[ok]==i).sum()) for i in range(len(GR))}); np.savez(path,v=V,f=F[ok],n=N[ok],c=C[ok],q=Q[ok],g=R[ok],gn=np.array(GR),tag=np.array([p[3] for p in PARTS]),e=np.concatenate(E))
