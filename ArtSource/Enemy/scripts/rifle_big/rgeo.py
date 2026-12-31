# rgeo.py : the elite soldiers' heavy gun as clean game geometry (cm, muzzle +X, his left +Y, up +Z) -> work/geo.npz  (v,f,n per corner,cls per tri,part per tri)
import bpy,bmesh,math,numpy as np; from mathutils import Vector
CLS=['PUR','BLK','MET','GLW','RUB','GLD']; PARTS=[]; TAGS=[]; T={'t':''}; AX=-.7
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
    PARTS.append((o,CLS.index(cls))); TAGS.append(T['t'])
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

def tg(n): T['t']=n
def oct_(h,z0,z1,c): return [(-h,z0+c),(-h,z1-c),(-h+c,z1),(h-c,z1),(h,z1-c),(h,z0+c),(h-c,z0),(-h+c,z0)]
def plate(pts,y0,hw,c1,c2,brd,lift=.14,ch=.12):       # a plate with a border of another colour on both sides
    p,q=inset(pts,brd); both([tuple(a) for a in p],y0,hw,c1,ch=ch,bev=.05); both([tuple(a) for a in q],y0+lift,hw,c2,ch=ch,bev=.05)
SH=[(0,-1.25),(1.35,-.35),(1.35,.95),(0,.62),(-1.35,.95),(-1.35,-.35)]; EYE=[(.10,-.20),(.30,-.22),(.62,.02),(1.0,.42),(.52,.24),(.22,.06)]
def sign(x,z,size,y0):
    p=[(x+a*size,z+b*size) for a,b in SH]; p,q=inset(p,.19*size/1.6); both([tuple(a) for a in p],y0,.22,'GLD',ch=.08,bev=.04); both([tuple(a) for a in q],y0+.06,.22,'BLK',ch=.05,bev=0)
    for e in(1,-1): both([(x+e*a*size,z+b*size) for a,b in EYE],y0+.14,.22,'GLW',bev=0)
AB=3.9                                          # height of the big barrel's axis
# ---- body: longer, taller and wider than the rifle's, with a hump that holds the big barrel
tg('body'); prism([(-13.6,-3.2),(-13.6,1.8),(-10.2,4.3),(-3.4,4.3),(-.6,6.4),(15.5,6.4),(20.6,5.2),(21.6,3.4),(21.6,-3.4),(18.2,-5.0),(-3,-4.4),(-9.6,-3.9)],-3.25,3.25,'PUR',ch=1.05,bev=.12)
tg('panel'); plate([(-11.6,-1.2),(-9.6,2.6),(-3.9,2.6),(-1.4,4.7),(14.4,4.7),(18.9,3.8),(19.6,2.4),(19.6,-2.6),(17.6,-3.8),(-2.6,-3.5),(-9.6,-3.0)],3.25,.20,'GLD','BLK',.30)
tg('sign'); sign(7.6,.75,2.75,3.62)
tg('bolt'); prism([(-3.0,2.0),(-1.0,3.7),(2.6,3.7),(2.6,2.0)],-3.8,-3.3,'MET',ch=.1,bev=.05); prism([(.2,2.3),(.2,3.4),(1.7,3.4),(1.7,2.3)],-5.1,-3.6,'MET',ch=.2,bev=.05)
for s in(1,-1):
    lathe((-6.4,s*3.4,-2.0),(0,s,0),[(0,.85),(.42,.85),(.5,.70),(.5,0)],'MET',12); prism([(-6.8,-2.3),(-3.7,-1.8),(-3.7,-1.4),(-6.6,-1.6)],min(s*3.6,s*4.1),max(s*3.6,s*4.1),'MET',bev=.05)
    for x,z in((-12.0,.4),(-9.0,.6),(16.9,2.6),(17.0,-2.3),(-.4,-2.4)): lathe((x,s*3.35,z),(0,s,0),[(0,.52),(.34,.52),(.44,.42),(.44,0)],'MET',6,ph=.5)
# ---- grip and trigger: the same places as on the rifle, so the hands fit
tg('grip'); prism([(-9.4,-3.2),(-3.2,-3.4),(-3.5,-5.6),(-3.0,-6.6),(-3.6,-8.6),(-3.2,-10.6),(-3.3,-13.2),(-4.1,-14.0),(-8.1,-13.8),(-8.6,-13.0),(-7.7,-8.6),(-8.2,-5.4)],-1.4,1.4,'RUB',ch=.6,bev=.12)
tg('x'); prism([(-8.75,-13.4),(-3.2,-13.7),(-3.5,-14.5),(-8.4,-14.3)],-1.15,1.15,'GLD',ch=.2)
prism([(-3.6,-5.85),(2.7,-5.85),(2.5,-6.25),(-3.6,-6.25)],-.55,.55,'BLK',bev=.06); prism([(2.5,-6.25),(3.9,-5.0),(3.9,-3.9),(3.4,-3.9),(3.4,-4.8),(2.7,-5.85)],-.55,.55,'BLK',bev=.06); prism([(-.5,-3.9),(.6,-3.9),(.3,-4.8),(.75,-5.55),(.25,-5.55),(-.4,-4.8)],-.33,.33,'MET',bev=.06)
# ---- the big drum with a ring of light and the chute that feeds the gun
prism([(4.6,-4.0),(16.8,-4.4),(16.0,-7.4),(5.6,-7.4)],-2.7,2.7,'BLK',ch=.45); DC=(10.8,0,-12.4)
tg('drum'); lathe(DC,Y,[(-3.6,0),(-3.6,2.6),(-3.2,3.0),(-3.2,6.4),(-2.5,7.2),(-.75,7.2),(-.6,7.0),(.6,7.0),(.75,7.2),(2.5,7.2),(3.2,6.4),(3.2,3.0),(3.6,2.6),(3.6,0)],'BLK',36)
tg('drumring'); [lathe((DC[0],s*2.0,DC[2]),(0,s,0),[(-.42,7.15),(-.42,7.5),(.42,7.5),(.42,7.15)],'GLD',36) for s in(1,-1)]
for s in(1,-1):
    tg('x'); lathe((DC[0],s*3.55,DC[2]),(0,s,0),[(0,1.8),(.35,1.8),(.5,1.55),(.5,0)],'GLD',6); lathe((DC[0],s*3.95,DC[2]),(0,s,0),[(0,1.0),(.45,1.0),(.6,.8),(.6,0)],'MET',6)
    lo,hi=sorted((s*3.05,s*3.32)); prism(arc(DC[0],DC[2],4.0,5.4,178,362,17),lo,hi,'GLW',ch=.06,bev=0)
    for a in np.linspace(176,364,8): q=arc(DC[0],DC[2],3.7,5.75,a-3.0,a+3.0,2); lo,hi=sorted((s*3.05,s*3.5)); prism(q,lo,hi,'BLK',bev=.05)
tg('chute'); tube([(13.6,-3.0,-9.6),(15.4,-4.5,-7.6),(16.2,-5.0,-4.6),(15.4,-4.7,-1.8),(13.6,-3.6,-.6)],1.15,'MET',8,24,.17); [lathe(c,d,[(-.7,1.55),(.7,1.55)],'GLD',10) for c,d in(((13.6,-3.1,-9.6),(.6,-.6,.6)),((13.9,-3.8,-.8),(-.8,.6,.5)))]
# ---- front, lower half: as wide as the rifle's, for his left hand
tg('x'); prism(oct_(2.05,-4.5,2.3,1.0),21.0,38.6,'BLK',pl='yz',bev=.08); tg('fore'); prism([(20.4,-4.3),(36.4,-4.3),(35.6,-5.3),(21.2,-5.3)],-1.45,1.45,'RUB',ch=.3)
tg('plates')
for i in range(2): x=22.4+i*7.2; plate([(x,-3.35),(x+5.7,-3.35),(x+7.3,1.35),(x+1.6,1.35)],2.2,.40,'GLD','PUR',.26,ch=.2)
# ---- front, upper half: a six-sided jacket with vents, rings that glow, and a heavy muzzle
tg('jacket'); prism([(-2.5,1.5),(-3.5,2.6),(-3.5,4.9),(-1.9,7.2),(1.9,7.2),(3.5,4.9),(3.5,2.6),(2.5,1.5)],20.8,46.0,'PUR',ch=.45,pl='yz',bev=.12)
tg('vents')
for i in range(6): x=23.4+i*3.55; both([(x,2.95),(x+1.5,2.95),(x+2.5,4.75),(x+1.0,4.75)],3.42,.16,'BLK',bev=.04)
tg('band'); JK=[(-2.75,1.3),(-3.8,2.5),(-3.8,5.0),(-2.05,7.5),(2.05,7.5),(3.8,5.0),(3.8,2.5),(2.75,1.3)]; prism(JK,20.9,22.3,'GLD',ch=.2,pl='yz'); prism(JK,44.6,46.4,'GLD',ch=.25,pl='yz')
tg('barrel'); lathe((0,0,AB),X,[(46,2.35),(47.0,2.35),(47.2,1.75),(69,1.75)],'MET',20)
for i in range(4):
    x=48.4+i*3.5; tg('coil'); lathe((x,0,AB),X,[(0,1.7),(0,2.75),(.25,3.0),(1.15,3.0),(1.4,2.75),(1.4,1.7)],'BLK',20); tg('glow'); lathe((x+1.4,0,AB),X,[(0,1.7),(0,2.15),(2.1,2.15),(2.1,1.7)],'GLW',20)
tg('coil'); lathe((62.4,0,AB),X,[(0,1.7),(0,2.75),(.25,3.0),(1.6,3.0),(1.9,2.7),(1.9,1.7)],'BLK',20)
tg('muzzle'); prism([(y,z+AB) for y,z in oct_(3.15,-3.15,3.15,1.35)],66.2,71.2,'PUR',ch=.5,pl='yz',bev=.12); prism([(y,z+AB) for y,z in oct_(3.4,-3.4,3.4,1.45)],70.6,71.9,'GLD',ch=.22,pl='yz')
lathe((0,0,AB),X,[(71.6,2.6),(73.6,2.6),(73.9,2.3),(73.9,1.45),(70.8,1.35),(70.8,0)],'MET',20)
for i in range(3): both([(67.0+i*1.25,AB-1.5),(67.6+i*1.25,AB-1.5),(67.9+i*1.25,AB+1.5),(67.3+i*1.25,AB+1.5)],3.12,.10,'BLK',bev=0)
# ---- the fork: longer, hooked, with three rings of light
tg('forkbase'); prism([(38.0,2.6),(41.8,2.0),(47.0,-1.2),(48.6,-3.6),(48.6,-6.6),(46.8,-7.8),(39.8,-7.8),(38.0,-6.2)],-2.5,2.5,'BLK',ch=.55); tg('x'); both([(38.9,1.2),(41.0,.8),(45.4,-2.0),(45.4,-3.0),(38.9,-3.0)],2.5,.2,'GLD',ch=.1,bev=.04)
tg('blade'); both([(47.4,-4.0),(62.0,-3.9),(66.0,-2.9),(71.4,-.6),(69.2,-4.0),(65.6,-6.1),(60.4,-7.4),(58.8,-9.0),(58.2,-7.0),(47.4,-6.8)],1.75,.30,'MET',ch=.12,bev=.05)
tg('x'); [both([(x,-3.55),(x+1.9,-3.55),(x+1.9,-7.15),(x,-7.15)],1.75,.52,'GLW',ch=.12,bev=0) for x in(53.6,57.0)]
for i in range(3): both([(49.0+i*1.5,-3.5),(49.8+i*1.5,-3.5),(49.8+i*1.5,-7.2),(49.0+i*1.5,-7.2)],1.75,.60,'BLK',bev=.07)
# ---- the air bottle is the stock, thicker than the rifle's
tg('x'); lathe((0,0,AX),(-1,0,0),[(13.2,2.3),(14.3,2.3),(14.4,1.6),(15.2,1.6)],'MET',14); tg('bottle'); lathe((0,0,AX),(-1,0,0),[(14.6,1.6),(15.1,2.5),(16.0,3.2),(17.0,3.5),(24.0,3.5),(25.2,3.0),(25.6,2.2)],'PUR',28,ang=50)
tg('x')
for x in(17.0,22.8): lathe((0,0,AX),(-1,0,0),[(x,3.45),(x,3.82),(x+1.3,3.82),(x+1.3,3.45)],'GLD',28)
for s in(1,-1):
    w=[(-22.3,AX-.45),(-21.85,AX-.9),(-19.15,AX-.9),(-18.7,AX-.45),(-18.7,AX+.45),(-19.15,AX+.9),(-21.85,AX+.9),(-22.3,AX+.45)]; lo,hi=sorted((s*3.1,s*3.64)); prism(w,lo,hi,'GLW',bev=.05); _,q=inset(w,-.34); lo,hi=sorted((s*3.0,s*3.56)); prism(q,lo,hi,'BLK',bev=.05)
prism([(-13.2,2.2),(-11.2,4.1),(-17,4.5),(-25.6,4.5),(-25.6,3.0),(-14.5,2.8)],-1.3,1.3,'BLK',ch=.35); prism([(-25.0,4.8),(-26.3,5.0),(-26.9,-1.5),(-26.3,-7.8),(-24.9,-7.9),(-24.2,-3.6),(-24.2,2)],-2.1,2.1,'BLK',ch=.45); tg('pad'); prism([(-26.2,4.6),(-27.0,4.5),(-27.5,-1.5),(-26.9,-7.5),(-26.1,-7.5),(-26.6,-1.5)],-1.8,1.8,'RUB',ch=.3)
tg('x'); prism([(-24.7,-7.4),(-24.7,-5.9),(-18.4,-4.3),(-16.9,-4.3),(-16.9,-5.0)],-.7,.7,'BLK',ch=.15)
tube([(-14.4,1.2,.9),(-13.4,3.3,1.3),(-11.0,4.1,.9),(-8.8,4.0,-.4),(-7.9,3.3,-1.0)],.45,'RUB',7,20,.11); lathe((-14.4,1.1,.8),(.4,.9,.2),[(-.5,.7),(.5,.7)],'MET',8); lathe((-7.9,3.3,-1.0),(0,1,.0),[(0,.72),(.5,.72)],'MET',8)
# ---- rail, sight, and a handle for carrying in front of it
tg('rail'); prism([(-9.4,4.1),(-3.0,4.1),(-.4,6.2),(20.0,6.2),(19.6,6.8),(-.8,6.8),(-3.4,4.7),(-9.0,4.7)],-1.1,1.1,'BLK',bev=.05)
for i in range(10): x=.2+i*1.9; prism([(x,6.75),(x+1.05,6.75),(x+.95,7.2),(x+.1,7.2)],-1.1,1.1,'BLK',bev=.04)
tg('sight'); prism([(-3.2,4.7),(-.4,6.7),(5.4,6.7),(5.0,7.6),(-3.0,7.6)],-1.35,1.35,'BLK',ch=.25); prism([(-3.6,7.2),(5.0,7.2),(7.2,8.2),(8.2,10.2),(-1.6,10.4),(-4.0,9.3)],-1.9,1.9,'BLK',ch=.6)
prism([(-1.8,10.2),(7.9,10.0),(9.4,10.6),(-.2,11.0)],-1.5,1.5,'GLD',ch=.25); lathe((0,0,8.95),X,[(6.3,1.3),(8.0,1.3),(8.0,1.1),(7.6,1.1)],'MET',14); lathe((0,0,8.95),X,[(7.5,1.12),(7.75,1.0),(7.85,0)],'GLW',14); lathe((0,0,8.6),(-1,0,0),[(3.4,1.25),(4.7,1.25),(4.8,1.1),(4.4,1.0),(4.4,0)],'RUB',14)
tg('x'); prism([(24.6,7.0),(26.2,7.0),(27.2,9.6),(37.4,9.6),(38.6,7.0),(40.2,7.0),(38.6,10.9),(37.8,11.4),(26.8,11.4),(26.0,10.9)],-.85,.85,'BLK',ch=.25); prism([(27.6,9.45),(37.0,9.45),(37.0,11.6),(27.6,11.6)],-1.1,1.1,'RUB',ch=.35)
if __name__=='__main__':
    V=[];F_=[];N=[];C=[];Q=[];E=[]; k=0; dg=bpy.context.evaluated_depsgraph_get()
    for i,(o,c) in enumerate(PARTS):
        me0=o.data; bm=bmesh.new(); bm.from_mesh(me0)
        for e in bm.edges:
            if len(e.link_faces)==2 and e.calc_face_angle(0)>.5 and e.is_convex: a,b=e.verts[0].co,e.verts[1].co; m=max(2,int((b-a).length/.12)); E.append(np.c_[np.array([a.lerp(b,t)[:] for t in np.linspace(0,1,m)]),np.full(m,c)])
        bm.free(); me=o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); v=np.array([q.co[:] for q in me.vertices]); f=np.array([t.vertices[:] for t in me.loop_triangles]); cn=np.array([q.vector[:] for q in me.corner_normals]); l=np.array([t.loops[:] for t in me.loop_triangles]); V.append(v);F_.append(f+k);N.append(cn[l]);C.append(np.full(len(f),c));Q.append(np.full(len(f),i));k+=len(v)
    V,F_,N,C,Q=[np.concatenate(a) for a in(V,F_,N,C,Q)]; a=np.linalg.norm(np.cross(V[F_[:,1]]-V[F_[:,0]],V[F_[:,2]]-V[F_[:,0]]),axis=1); ok=a>1e-7; print('verts',len(V),'tris',ok.sum(),'parts',len(PARTS),V.min(0).round(1),V.max(0).round(1)); np.savez('work/geo.npz',v=V,f=F_[ok],n=N[ok],c=C[ok],q=Q[ok],e=np.concatenate(E),tag=np.array(TAGS))
