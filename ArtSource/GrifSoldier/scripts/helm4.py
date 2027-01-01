# helm4.py : the helmet as flat plates with sharp edges (two convex shapes: skull and face plate), in real cm, plus the crest on top of it
import os,math,numpy as np; from scipy.spatial import ConvexHull; from sdf import *
def vec(*a): return np.array(a,float)
def hull(pts):
    p=np.array([q for a in pts for q in((a[0],a[1],a[2]),(-a[0],a[1],a[2]))],float); p=np.unique(p,axis=0); E=ConvexHull(p).equations; o=[]
    for e in E:
        if not any(np.dot(e[:3],k[:3])>.9995 and abs(e[3]-k[3])<.06 for k in o): o.append(e)
    return np.array(o)
SKULL=hull([(0,1.5,193.5),(0,6.5,190.0),(4.4,-6.0,184.0),(7.0,1.0,184.6),(3.6,9.6,183.5),(3.0,-10.4,177),(9.5,-1.5,177),(9.7,4.5,176),(3.8,12.0,175.5),(8.6,-1.0,163.0),(9.4,5.0,161.0),(4.2,13.6,159.6),(3.4,-7.5,166)])
def front_(E,x,z): return max(-(e[3]+e[0]*x+e[2]*z)/e[1] for e in E if e[1]<-1e-6)
_s=lambda x,z,o:(x,front_(SKULL,x,z)-o,z)          # a point just in front of the skull
FACE=hull([(.55,-11.0,157.4),(2.2,-13.1,174.6),(10.2,-2.4,177.6),(7.7,-8.3,170.4),(9.9,-1.6,169.0),(7.9,-1.8,163.4),_s(2.0,183.0,.30),_s(6.2,184.0,.25),(9.3,-1.8,181.2),(8.4,.4,179),(7.4,.4,165.5)])
def sd(E,P,k=.10):          # soft maximum: the edges are rounded by about k
    q=(P@E[:,:3].T.astype(np.float32)+E[:,3].astype(np.float32))/k; m=q.max(1); return k*(m+np.log(np.exp(q-m[:,None]).sum(1)))
def front(x,z,E=FACE):      # the y of the face plate at (x,z)
    y=[-(e[3]+e[0]*x+e[2]*z)/e[1] for e in E if e[1]<-1e-6]; return max(y)
def ray(o,d,Es=(SKULL,FACE)):
    b=0
    for E in Es:
        c=E[:,:3]@d; h=-(E[:,:3]@o+E[:,3]); t=[h_/c_ for h_,c_ in zip(h,c) if c_>1e-6]; b=max(b,min(t))
    return o+d*b
def lines():                # the cuts: eye slit, holes, joints
    m=Model(); m.cur='helmet'; on=lambda x,z:vec(x,front(x,z),z)
    def run(P,R,tag,op=SUB):
        for i in range(len(P)-1): m.cone(P[i],P[i+1],R[i],R[i+1],k=.05,op=op,tag=tag)
    for s in(1,-1):
        X=np.linspace(0,8.7,30); run([on(s*x,172.9+2.6*(x/8.7)**1.15) for x in X],np.interp(X,[0,2.5,6.2,8.7],[.42,.48,.64,.10]),'open')
        for i in range(4):          # clear dark holes in even rows on the flat cheek
            for j in range(4-max(0,i-1)):
                m.ell(on(s*(2.7+j*1.28-i*.10),169.6-i*1.75+j*.30),(.40,.40,.40),op=SUB,tag='hole')
        J=[on(s*x,z) for x,z in((.9,159.0),(3.0,160.9),(5.2,162.9),(7.2,164.9))]; run(J,[.16,.2,.2,.12],'seam')          # line along the jaw
        # thin joint on the skull behind the face plate
        Q=[ray(vec(0,1,174),vec(s*math.cos(a),math.sin(a)*.0+.42,math.sin(a))/np.linalg.norm((math.cos(a),.42,math.sin(a))),(SKULL,)) for a in np.linspace(-.95,.95,26)]; run(Q,[.16]*26,'seam')
    return m
C_LO,C_HI=np.array([-4,-22,166.]),np.array([4,30,212.])
def crest():
    m=Model(); m.cur='crest'; o=vec(0,1.5,175); A=np.radians(np.linspace(52,190,80)); pr=np.array([ray(o,vec(0,-math.cos(a),math.sin(a))) for a in A]); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pr,axis=0),axis=1))]; at=lambda q:np.array([np.interp(q,s,pr[:,i]) for i in range(3)])
    Q=[at(q) for q in np.linspace(0,s[-1],50)]
    if os.environ.get('STRIPE'):          # the other helmet: only a flat glowing stripe from the forehead to the neck, tapered at both ends
        A=np.radians(np.linspace(46,196,90)); pr=[ray(o,vec(0,-math.cos(a),math.sin(a))) for a in A]; w=np.interp(np.linspace(0,1,90),[0,.12,.8,1],[.10,.62,.62,.12])
        for i in range(89): m.cone(pr[i],pr[i+1],w[i],w[i+1],k=.05)
        return m
    for a,b in zip(Q,Q[1:]): m.cone(a,b,.80,.80,k=.3)
    rng=np.random.default_rng(3); N_=40; C=vec(0,3,171)
    for i,q in enumerate(np.linspace(.4,s[-1]-.3,N_)):
        t=i/(N_-1); b=at(q); d=b-C; d/=np.linalg.norm(d); d=d+vec((-1)**i*.05+rng.uniform(-.015,.015),.45+.25*t,-.05-.40*t); d/=np.linalg.norm(d); L=.80*(4.6+7.6*math.sin(math.pi*min(1,.14+t*.86))**.8)*(1+.06*rng.uniform(-1,1)); m.ellax(b+d*L*.5,(.85,L*.55,.38),d,up=(1,0,0),k=.12); m.cone(b,b+d*L*.98,.28,.20,k=.2)
    return m
