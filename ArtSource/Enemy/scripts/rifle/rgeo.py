# rgeo.py : the enemies' rifle as clean game geometry (cm, muzzle +X, his left +Y, up +Z) -> work/geo.npz  (v,f,n per corner,cls per tri,part per tri)
import bpy,bmesh,math,numpy as np; from mathutils import Vector
CLS=['PUR','BLK','MET','GLW','RUB']; PARTS=[]; AX=-.7
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
def inset(p,d):          # polygon moved inwards by d (mitre)
    p=np.array(p,float); a=.5*sum(p[i-1][0]*p[i][1]-p[i][0]*p[i-1][1] for i in range(len(p))); p=p if a>0 else p[::-1]; o=[]
    for i in range(len(p)):
        e0=p[i]-p[i-1]; e1=p[(i+1)%len(p)]-p[i]; n0=np.array([-e0[1],e0[0]])/np.linalg.norm(e0); n1=np.array([-e1[1],e1[0]])/np.linalg.norm(e1); m=n0+n1; m/=max(m@m,.35); o.append(p[i]+m*2*d*.5*1.0 if False else p[i]+m*d*1.0)
    return p,np.array(o)
def emit(vs,fs,cls,bev,seg=1,ang=28,smooth=False):
    me=bpy.data.meshes.new('p'); me.from_pydata([tuple(v) for v in vs],[],[tuple(int(i) for i in f) for f in fs]); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new('p',me); S.collection.objects.link(o); me.shade_smooth()
    if bev: m=o.modifiers.new('b','BEVEL'); m.width=bev; m.segments=seg; m.limit_method='ANGLE'; m.angle_limit=math.radians(ang); m.harden_normals=True; m.use_clamp_overlap=True
    else: me.set_sharp_from_angle(angle=math.radians(ang))
    PARTS.append((o,CLS.index(cls)))
MAP={'xz':lambda p,t:(p[0],t,p[1]),'yz':lambda p,t:(t,p[0],p[1]),'xy':lambda p,t:(p[0],p[1],t)}
def prism(pts,lo,hi,cls,ch=0.,bev=.09,pl='xz',seg=1):       # polygon pushed from lo to hi, sides broken by ch
    P,I=inset(pts,ch); n=len(P); g=MAP[pl]; L=[(I,lo),(P,lo+ch),(P,hi-ch),(I,hi)] if ch else [(P,lo),(P,hi)]; vs=[g(q,t) for r,t in L for q in r]; fs=[list(range(n))[::-1],[n*(len(L)-1)+i for i in range(n)]]
    for k in range(len(L)-1): fs+=[[k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i] for i in range(n)]
    emit(vs,fs,cls,bev,seg)
def both(pts,y0,hw,cls,**k):
    for s in(1,-1): prism(pts,s*y0-hw,s*y0+hw,cls,**k)
def lathe(c,ax,prof,cls,n=20,bev=0,ang=35,ph=0.):       # prof: (place along the axis, radius)
    a=Vector(ax).normalized(); u=a.orthogonal().normalized() if abs(a.z)>.9 else Vector((0,0,1)); u=(u-a*u.dot(a)).normalized(); w=a.cross(u); c=Vector(c); vs=[]; R=[]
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
    emit(vs,fs,cls,bev,1,ang)
def tube(P,r,cls,n=8,m=26,rib=0.):
    from scipy.interpolate import CubicSpline; P=np.array(P,float); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; c=CubicSpline(t,P); T=np.linspace(0,t[-1],m); Q=c(T); D=c(T,1); vs=[]; fs=[]
    for i,(q,d) in enumerate(zip(Q,D)):
        d=Vector(d).normalized(); u=(Vector((0,0,1))-d*d.z).normalized(); w=d.cross(u); rr=r+rib*(i%2); vs+=[Vector(q)+(u*math.cos(2*math.pi*k/n)+w*math.sin(2*math.pi*k/n))*rr for k in range(n)]
    for i in range(m-1): fs+=[[i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k] for k in range(n)]
    fs+=[list(range(n))[::-1],[(m-1)*n+k for k in range(n)]]; emit(vs,fs,cls,0,1,50)
def arc(cx,cz,r0,r1,a0,a1,n=9): t=np.radians(np.linspace(a0,a1,n)); return [(cx+r1*math.cos(a),cz+r1*math.sin(a)) for a in t]+[(cx+r0*math.cos(a),cz+r0*math.sin(a)) for a in t[::-1]]
X,Y=(1,0,0),(0,1,0)
# ---- body
prism([(-12.5,-2.4),(-12.5,1.5),(-9.4,3.4),(8.6,3.4),(14.4,2.6),(15.6,1.2),(15.6,-3.2),(12.6,-4.4),(-3,-4.1),(-9.2,-3.7)],-2.45,2.45,'PUR',ch=.85)
both([(-10.6,-.9),(-9.2,1.5),(-1.2,1.5),(1.6,-1.6),(12.8,-1.6),(13.6,-2.5),(12.2,-3.5),(-2.6,-3.3),(-8.8,-2.9)],2.45,.16,'BLK',ch=.1,bev=.04)          # dark panel on the sides, the yellow line runs above it
prism([(2.4,.0),(3.0,1.9),(8.8,1.9),(8.8,.0)],-2.6,-2.3,'MET',ch=.08,bev=.04); prism([(5.0,.45),(5.0,1.35),(6.2,1.35),(6.2,.45)],-3.5,-2.4,'MET',ch=.15,bev=.05)          # bolt and its handle on the right
for s in(1,-1):
    lathe((-6.2,s*2.4,-2.1),(0,s,0),[(0,.75),(.42,.75),(.5,.62),(.5,0)],'MET',12); a=2.72
    prism([(-6.5,-2.4),(-3.9,-1.9),(-3.9,-1.55),(-6.3,-1.75)],min(s*2.6,s*3.05),max(s*2.6,s*3.05),'MET',bev=.05)
    for x,z in((-10.9,.2),(12.9,1.0),(14.3,-2.4)): lathe((x,s*2.2,z),(0,s,0),[(0,.42),(.34,.42),(.42,.34),(.42,0)],'MET',6,ph=.5)
# ---- grip, trigger
prism([(-9.4,-3.2),(-3.2,-3.4),(-3.5,-5.6),(-3.0,-6.6),(-3.6,-8.6),(-3.2,-10.6),(-3.3,-13.2),(-4.1,-14.0),(-8.1,-13.8),(-8.6,-13.0),(-7.7,-8.6),(-8.2,-5.4)],-1.4,1.4,'RUB',ch=.6,bev=.12)
prism([(-8.75,-13.4),(-3.2,-13.7),(-3.5,-14.5),(-8.4,-14.3)],-1.15,1.15,'BLK',ch=.2)
prism([(-3.6,-5.85),(2.7,-5.85),(2.5,-6.25),(-3.6,-6.25)],-.55,.55,'BLK',bev=.06); prism([(2.5,-6.25),(3.9,-5.0),(3.9,-3.9),(3.4,-3.9),(3.4,-4.8),(2.7,-5.85)],-.55,.55,'BLK',bev=.06)
prism([(-.5,-3.9),(.6,-3.9),(.3,-4.8),(.75,-5.55),(.25,-5.55),(-.4,-4.8)],-.33,.33,'MET',bev=.06)
# ---- drum magazine with a round window
prism([(4.0,-3.7),(13.9,-3.7),(13.2,-6.6),(4.6,-6.6)],-1.95,1.95,'BLK',ch=.35); DC=(9.0,0,-9.9)
lathe(DC,Y,[(-2.55,0),(-2.55,2.0),(-2.25,2.3),(-2.25,4.35),(-1.75,4.95),(-.35,4.95),(-.25,4.8),(.25,4.8),(.35,4.95),(1.75,4.95),(2.25,4.35),(2.25,2.3),(2.55,2.0),(2.55,0)],'BLK',30)
for s in(1,-1):
    lathe((DC[0],s*2.5,DC[2]),(0,s,0),[(0,1.15),(.35,1.15),(.45,1.0),(.45,0)],'MET',6); g=arc(DC[0],DC[2],2.75,3.75,195,345,11); lo,hi=sorted((s*2.1,s*2.36)); prism(g,lo,hi,'GLW',ch=.06,bev=0)
    for a in(188,235,270,305,352): q=arc(DC[0],DC[2],2.55,3.95,a-3.4,a+3.4,2); lo,hi=sorted((s*2.1,s*2.5)); prism(q,lo,hi,'BLK',bev=.05)
# ---- front: black core with three slanted purple plates on each side
oc=lambda h,z0,z1,c:[(-h,z0+c),(-h,z1-c),(-h+c,z1),(h-c,z1),(h,z1-c),(h,z0+c),(h-c,z0),(-h+c,z0)]
prism(oc(2.05,-4.5,2.3,1.0),15.2,36.6,'BLK',pl='yz',bev=.08)
for i in range(3): x=15.7+i*6.55; both([(x,-3.25),(x+5.3,-3.25),(x+7.0,1.55),(x+1.7,1.55)],2.2,.42,'PUR',ch=.28,bev=.06)
prism([(14.6,2.0),(15.6,3.3),(33.6,3.3),(36.4,2.0)],-1.45,1.45,'PUR',ch=.45); prism([(17.5,-4.3),(33.8,-4.3),(33.0,-5.1),(18.4,-5.1)],-1.35,1.35,'RUB',ch=.3)
prism(oc(2.6,-4.9,2.8,1.25),36.4,38.7,'PUR',ch=.3,pl='yz'); lathe((38.6,0,AX),X,[(0,1.9),(.5,1.9),(.6,1.3),(2.6,1.3),(2.6,1.95),(3.0,2.2),(4.2,2.2),(4.3,1.75),(5.0,1.75),(5.1,2.2),(6.0,2.2),(6.1,1.75),(6.8,1.75),(6.9,2.2),(7.8,2.2),(7.9,1.75),(8.6,1.75),(8.7,2.2),(10.0,2.2),(10.5,1.8),(10.5,1.1),(8.8,1.05),(8.8,0)],'MET',16)
# ---- the fork: keeps their monsters away
prism([(36.6,-4.4),(42.0,-4.2),(43.4,-4.7),(43.4,-6.2),(42.2,-6.9),(38.0,-6.9),(36.6,-5.9)],-1.95,1.95,'BLK',ch=.4)
both([(42.6,-4.85),(53.6,-4.85),(57.4,-3.5),(55.6,-5.6),(54.0,-6.1),(42.6,-6.1)],1.3,.24,'MET',ch=.08,bev=.05); both([(50.6,-4.6),(53.3,-4.6),(53.3,-6.35),(50.6,-6.35)],1.3,.42,'GLW',ch=.12,bev=0)
for i in range(4): both([(44.0+i*1.5,-4.5),(44.8+i*1.5,-4.5),(44.8+i*1.5,-6.45),(44.0+i*1.5,-6.45)],1.3,.5,'BLK',bev=.07)
# ---- the air bottle is the stock
lathe((0,0,AX),(-1,0,0),[(12.2,1.9),(13.3,1.9),(13.4,1.35),(14.6,1.35)],'MET',14); lathe((0,0,AX),(-1,0,0),[(14.0,1.45),(14.5,2.15),(15.4,2.75),(16.6,3.05),(23.6,3.05),(24.8,2.6),(25.3,1.9)],'PUR',26,ang=50)
for x in(16.9,22.4): lathe((0,0,AX),(-1,0,0),[(x,3.0),(x,3.32),(x+1.2,3.32),(x+1.2,3.0)],'BLK',26)
for s in(1,-1):
    w=[(-21.7,AX-.35),(-21.35,AX-.7),(-18.95,AX-.7),(-18.6,AX-.35),(-18.6,AX+.35),(-18.95,AX+.7),(-21.35,AX+.7),(-21.7,AX+.35)]; lo,hi=sorted((s*2.7,s*3.2)); prism(w,lo,hi,'GLW',bev=.05); _,q=inset(w,-.32); lo,hi=sorted((s*2.6,s*3.12)); prism(q,lo,hi,'BLK',bev=.05)
prism([(-12.2,1.5),(-10.4,3.1),(-17,3.7),(-25.2,3.9),(-25.2,2.4),(-14.5,2.2)],-1.05,1.05,'BLK',ch=.35); prism([(-24.8,4.2),(-26.3,4.4),(-26.9,-1.5),(-26.3,-7.2),(-24.9,-7.3),(-24.2,-3.6),(-24.2,2)],-1.75,1.75,'BLK',ch=.45)
prism([(-26.2,4.0),(-27.0,3.9),(-27.5,-1.5),(-26.9,-6.9),(-26.1,-6.9),(-26.6,-1.5)],-1.5,1.5,'RUB',ch=.3); prism([(-24.7,-6.9),(-24.7,-5.4),(-18.4,-3.75),(-16.9,-3.75),(-16.9,-4.4)],-.6,.6,'BLK',ch=.15)
tube([(-13.4,.9,.6),(-12.6,2.5,.9),(-10.6,3.05,.6),(-8.6,3.0,-.5),(-7.6,2.5,-1.0)],.36,'RUB',7,20,.09); lathe((-13.5,.8,.5),(.4,.9,.2),[(-.5,.62),(.5,.62)],'MET',8); lathe((-7.7,2.3,-1.0),(0,1,.0),[(0,.62),(.5,.62)],'MET',8)
# ---- sight
prism([(-8.6,3.2),(13.6,3.2),(13.2,3.75),(-8.2,3.75)],-1.0,1.0,'BLK',bev=.05)
for i in range(12): x=-8.0+i*1.8; prism([(x,3.7),(x+1.0,3.7),(x+.9,4.15),(x+.1,4.15)],-1.0,1.0,'BLK',bev=.04)
prism([(-1.6,3.9),(5.6,3.9),(4.8,5.2),(-.8,5.2)],-1.3,1.3,'BLK',ch=.25); prism([(-3.0,5.0),(4.9,5.0),(6.9,6.0),(7.9,8.0),(-1.2,8.2),(-3.4,7.1)],-1.75,1.75,'BLK',ch=.6)
prism([(-1.4,8.05),(7.6,7.85),(9.0,8.35),(.0,8.75)],-1.35,1.35,'PUR',ch=.25); lathe((0,0,6.75),X,[(6.0,1.2),(7.7,1.2),(7.7,1.0),(7.3,1.0)],'MET',14); lathe((0,0,6.75),X,[(7.2,1.02),(7.45,.9),(7.55,0)],'GLW',14); lathe((0,0,6.4),(-1,0,0),[(3.0,1.15),(4.3,1.15),(4.4,1.0),(4.0,.9),(4.0,0)],'RUB',14)
if __name__=='__main__':
    V=[];F_=[];N=[];C=[];Q=[];E=[]; k=0; dg=bpy.context.evaluated_depsgraph_get()
    for i,(o,c) in enumerate(PARTS):
        me0=o.data; bm=bmesh.new(); bm.from_mesh(me0)
        for e in bm.edges:
            if len(e.link_faces)==2 and e.calc_face_angle(0)>.5 and e.is_convex: a,b=e.verts[0].co,e.verts[1].co; m=max(2,int((b-a).length/.12)); E.append(np.c_[np.array([a.lerp(b,t)[:] for t in np.linspace(0,1,m)]),np.full(m,c)])
        bm.free(); me=o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); v=np.array([q.co[:] for q in me.vertices]); f=np.array([t.vertices[:] for t in me.loop_triangles]); cn=np.array([q.vector[:] for q in me.corner_normals]); l=np.array([t.loops[:] for t in me.loop_triangles]); V.append(v);F_.append(f+k);N.append(cn[l]);C.append(np.full(len(f),c));Q.append(np.full(len(f),i));k+=len(v)
    V,F_,N,C,Q=[np.concatenate(a) for a in(V,F_,N,C,Q)]; a=np.linalg.norm(np.cross(V[F_[:,1]]-V[F_[:,0]],V[F_[:,2]]-V[F_[:,0]]),axis=1); ok=a>1e-7; print('verts',len(V),'tris',ok.sum(),'parts',len(PARTS),V.min(0).round(1),V.max(0).round(1)); np.savez('work/geo.npz',v=V,f=F_[ok],n=N[ok],c=C[ok],q=Q[ok],e=np.concatenate(E))
