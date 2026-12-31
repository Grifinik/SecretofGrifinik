# design.py : the enemy soldier's own pieces (hood, mask, plates, tank, coat) over the existing uniform. -Y forward, +X its left, cm, the mannequin's standing pose
import math,json,os,numpy as np; from scipy.interpolate import PchipInterpolator as PI; from scipy.spatial import ConvexHull; from sdf import *
_B={b['name']:np.array(b['world']['translation_cm'])*(1,-1,1) for b in json.load(open('/home/user/SecretofGrifinik/ArtSource/Reference/manny_ref_pose.json'))['bones']}
def vec(*a): return np.array(a,float)
un=lambda v:np.asarray(v,float)/np.linalg.norm(v); F=(0,-1,0)
def X_(o,y,front):
    y=un(y); f=np.array(front,float); z=un(f-(f@y)*y); X=np.eye(4); X[:3,0]=np.cross(y,z); X[:3,1]=y; X[:3,2]=z; X[:3,3]=o; return X
def part(m,a,b,front,rows,k=.4,n=2.3,nf=None,tag=None,op=ADD):       # rows: t 0..1, front, back, half width, (centre). Returns (t, angle, off) -> point; angle 90 = front, 0 = its left
    L=np.linalg.norm(b-a); X=X_(a,b-a,front); nf=nf or n; R=np.array([[r[0],r[1],-r[2],r[3],r[4] if len(r)>4 else 0] for r in rows],float)
    m.X=X; m.loft([(r[0]*L,r[1],r[2],r[3],r[4],nf,n) for r in R],k=k,tag=tag,op=op); m.X=None; I=PI(R[:,0],R[:,1:],axis=0)
    def s(t,an,off=0.):
        top,bot,hw,zc=I(min(max(t,0),1)); c,q=math.cos(math.radians(an)),math.sin(math.radians(an)); e=nf if q>0 else n
        x=(hw+off)*math.copysign(abs(c)**(2/e),c); z=zc+((top-zc+off)*abs(q)**(2/nf) if q>0 else -(zc-bot+off)*abs(q)**(2/n)); return X[:3,:3]@vec(x,t*L,z)+X[:3,3]
    return s
def line(m,s,pts,r=.3,st=7,op=SUB,tag='line',off=0.,k=.12,r1=None):
    T=np.linspace(0,1,(len(pts)-1)*st+1)*(len(pts)-1); q=np.array(pts,float); Q=[s(*[np.interp(t,range(len(q)),q[:,i]) for i in(0,1)],off) for t in T]; R=np.linspace(r,r1 or r,len(Q))
    for i in range(len(Q)-1): m.cone(Q[i],Q[i+1],R[i],R[i+1],k=k,op=op,tag=tag)
def run(m,P,R,tag,op=SUB,k=.08):
    R=[R]*len(P) if np.isscalar(R) else R
    for i in range(len(P)-1): m.cone(P[i],P[i+1],R[i],R[i+1],k=k,op=op,tag=tag)
def hull(pts,mirror=True):
    p=np.array([q for a in pts for q in(((a[0],a[1],a[2]),(-a[0],a[1],a[2])) if mirror else (tuple(a),))],float); p=np.unique(p,axis=0); E=ConvexHull(p).equations; o=[]
    for e in E:
        if not any(np.dot(e[:3],k[:3])>.9995 and abs(e[3]-k[3])<.06 for k in o): o.append(e)
    return np.array(o)
def sdh(E,P,k=.12): q=(P@E[:,:3].T.astype(np.float32)+E[:,3].astype(np.float32))/k; m=q.max(1); return k*(m+np.log(np.exp(q-m[:,None]).sum(1)))      # flat faces, softly broken edges
def front(E,x,z): return max(-(e[3]+e[0]*x+e[2]*z)/e[1] for e in E if e[1]<-1e-6)
# ================ head: a faceted mask with two slanted lenses and a filter on each cheek, under a hood
MASK=hull([(.5,-13.6,163.0),(1.8,-14.6,168.6),(1.0,-14.2,175.5),(6.6,-10.6,176.6),(8.6,-6.0,174.0),(7.4,-9.4,167.5),(3.6,-11.9,160.2),(1.4,-11.6,158.0),(6.4,-6.5,160.0),(8.6,-2,166),(8.4,-1,178),(4.5,-8.8,183),(0,-10.6,182.5),(7.4,2,170),(5,2,158)])
on=lambda x,z,o=0.:vec(x,front(MASK,x,z)-o,z)
def mask_cuts():
    m=Model(); m.cur='mask'
    for s in(1,-1):
        c=on(s*4.4,172.7); a=on(s*2.6,171.2); b=on(s*6.4,174.0); n_=un(np.cross(b-a,on(s*4.35,174.2)-on(s*4.35,171))) ; n_=n_*np.sign(-n_[1]) ; [m.cone(p+n_*.12,q+n_*.12,r0,r1,k=.04,op=SUB,tag='lens') for p,q,r0,r1 in((a,c,.30,.86),(c,b,.86,.22))]        # lens in its deep frame
        run(m,[on(s*1.5,169.3),on(s*4.6,170.0),on(s*7.3,172.4)],[.12,.2,.12],'seam'); run(m,[on(s*2.0,176.3),on(s*5.0,176.6),on(s*7.6,176.0)],[.12,.2,.12],'seam')
        for i in range(3): run(m,[on(s*.7,165.6-i*1.25),on(s*2.5,165.9-i*1.25)],.20,'vent')
    run(m,[on(0,z) for z in np.linspace(170.6,180.5,23)],list(.21*np.sin(np.linspace(.35,2.8,23))),'line')
    return m
def filters():
    m=Model(); m.cur='filter'
    for s in(1,-1):
        o=vec(s*5.6,-8.9,163.6); d=un((s*.80,-.62,-.42)); up=un((0,-.4,1)); m.cone(o-d*2,o+d*1.0,2.0,2.1,k=.1); X=X_(o+d*.9,d,up); m.X=X; m.loft([(0,2.7,-2.7,2.7,0),(.25,2.95,-2.95,2.95,0),(2.5,2.95,-2.95,2.95,0),(2.75,2.6,-2.6,2.6,0)],k=.1,n=2.0); m.loft([(2.4,2.1,-2.1,2.1,0),(4,2.1,-2.1,2.1,0)],k=.08,op=SUB,n=2.0,tag='vent'); m.loft([(2.2,1.7,-1.7,1.7,0),(2.55,1.7,-1.7,1.7,0)],k=.05,n=2.0); m.X=None
        for i in range(3): a=[o+d*2.7+(X[:3,0]*math.cos(t)+X[:3,2]*math.sin(t))*3.0 for t in np.linspace(0,2*math.pi,25)] if i==0 else None; run(m,a,.16,'line') if a else None
    # hose from the left filter over the shoulder to the tank
    P=[vec(5.2,-8.8,160.4),vec(8.8,-10.6,154.5),vec(12.0,-7.8,152.2),vec(13.4,-1,154.4),vec(12.0,7,153.2),vec(8.0,13.5,147.0),vec(6.2,16.2,141)]; t=np.linspace(0,1,len(P)); I=PI(t,np.array(P),axis=0); Q=[I(x) for x in np.linspace(0,1,70)]
    for i in range(69): m.cone(Q[i],Q[i+1],1.02+.17*(i%2),1.02+.17*((i+1)%2),k=.12,tag='hose')
    return m
HA,HB=vec(0,.6,147.5),vec(0,1.2,188.6); HOOD=[(0,17.8,18.2,21.4),(.06,16.8,17.6,20.0),(.15,13.9,14.9,15.6),(.26,12.2,12.4,12.2),(.40,13.0,12.4,11.5),(.56,14.8,12.6,11.6),(.70,15.8,12.4,11.6),(.82,15.0,11.6,10.7),(.92,12.2,9.4,8.4),(.965,8.9,6.7,6.0),(.99,5.0,3.7,3.2),(1,2.4,1.8,1.5)]
def hood():
    m=Model(); m.cur='hood'; part(m,HA,HB,F,HOOD,k=.3,n=2.05,nf=1.8); e=HB-HA; part(m,HA-e*.02,HB-e*.05,F,[(r[0],max(r[1]-.85,.3),max(r[2]-.85,.3),max(r[3]-.85,.3)) for r in HOOD],k=.25,n=2.05,nf=1.8,op=SUB,tag='in'); return m
def opening(P):       # the hole for the face: an upright egg, open down to the throat; < 0 inside
    x,y,z=P.T; h=np.where(z>171,(z-171)/14.2,(z-171)/19.); w=8.9-.10*np.maximum(171-z,0)*.9; w=np.maximum(w,2.5); r=np.sqrt((x/w)**2+h**2); d=(r-1)*8.; return np.maximum(d,y+1.5)
# ================ body: breastplate, collar, shoulder plates, arm and shin plates, tank on the back
B=lambda n:_B[n]
def plates():
    m=Model(); m.cur='chest'; a,b=vec(0,1.2,110),vec(0,1.2,152); tr=[(0,14.4,12.8,16.6),(.05,15.4,13.4,17.2),(.30,17.6,14.6,18.2),(.62,18.4,15.0,18.8),(.86,15.8,14.0,16.8),(1,12.4,12.4,12.6)]
    ch=part(m,a,b,F,tr,k=.3,n=2.9,nf=2.5); I=PI([r[0] for r in tr],[r[1:] for r in tr],axis=0)
    # upper plate: flat faces with sharp broken edges (points of a convex shape, front half only)
    up=part(m,a+(b-a)*.43,b+vec(0,0,.4),F,[((t-.43)/.57,*(I(t)+vec(1.5,1.2,1.0))) for t in(.43,.55,.7,.84,.95)]+[(1,*(I(1)+.4))],k=.12,n=2.9,nf=2.1)
    for s in(1,-1):
        A=lambda d:90-s*d
        line(m,up,[(.0,A(0)),(.16,A(24)),(.17,A(44)),(.55,A(56)),(.80,A(58))],r=.24,r1=.18); line(m,up,[(.17,A(0)),(.34,A(20)),(.62,A(38)),(.86,A(40))],r=.16,tag='seam')
        line(m,up,[(.0,A(180)),(.22,A(152)),(.55,A(132)),(.8,A(128))],r=.24); line(m,ch,[(.30,A(58)),(.30,A(74)),(.42,A(80))],r=.18,tag='seam')
        for i in range(3): line(m,up,[(.46+i*.10,A(47)),(.50+i*.10,A(58))],r=.30,tag='vent',st=4)
        # straps from the plate over the shoulder
        P=[up(.70,A(33),.35),up(.92,A(40),.6),vec(s*10.5,-4,154.2),vec(s*10.6,3,155.0),vec(s*10.4,9,152.0),up(.72,A(148),.4)]; I3=PI(np.linspace(0,1,6),np.array(P),axis=0); m.cur='belt'
        for q0,q1 in zip([I3(x) for x in np.linspace(0,1,26)],[I3(x) for x in np.linspace(0,1,26)][1:]): m.X=X_(q0,q1-q0,un((q0+q1)/2-vec(s*7,1,140))); L_=np.linalg.norm(q1-q0); m.loft([(-.1,.35,-.6,1.9,0),(L_+.1,.35,-.6,1.9,0)],k=.1,n=5); m.X=None
        m.cur='chest'
    # three pouches on the lower plate, each with a yellow tab
    m.cur='belt'
    for x_,an_ in((0,90),(1,66),(-1,114)):
        c=ch(.06,an_,.2); o=un(vec(math.cos(math.radians(an_))*.9,-math.sin(math.radians(an_)),0)); m.X=X_(c-vec(0,0,1.0),(0,0,1),o); m.loft([(0,2.1,-1.6,3.1,0),(.7,2.5,-1.6,3.5,0),(12.4,2.4,-1.6,3.5,0),(13,2.1,-1.6,3.2,0)],k=.15,n=5.0); m.loft([(8.6,2.95,-1.4,3.75,0),(13.3,2.85,-1.4,3.75,0)],k=.06,n=5.0); m.cone((-1.5,9.5,3.0),(1.5,9.5,3.0),.38,.38,k=.05,op=SUB,tag='line'); m.X=None
    m.cur='chest'
    for s in(1,-1):
        # armholes
        sh=B('upperarm_l' if s>0 else 'upperarm_r'); el=B('lowerarm_l' if s>0 else 'lowerarm_r'); m.cone(sh+(sh-el)*.05,sh+(el-sh)*.6,8.0,8.4,k=.5,op=SUB,tag='in')
    m.cur='collar'; part(m,vec(0,1.4,148.5),vec(0,.6,160),F,[(0,10.6,11.4,13.0),(.5,8.6,10.4,9.4),(1,8.2,9.8,8.6)],k=.25,n=2.1)
    # --- shoulders: three flat bent plates over each other; the left one is larger and has the yellow edge
    for s,q in((1,'l'),(-1,'r')):
        sh,el,wr=B('upperarm_'+q),B('lowerarm_'+q),B('hand_'+q); u=un(el-sh); f=un(wr-el); m.cur='arm'; big=1.12 if s>0 else 1.0; out=un(vec(s,0,0)-u*(vec(s,0,0)@u)); fw=np.cross(u,out)*(1 if np.cross(u,out)[1]<0 else -1)
        for i,(d0,d1,r0,r1,w0,w1) in enumerate(((-5.0,7.2,7.9,9.0,7.4,9.6),(5.2,12.4,8.3,8.5,8.6,8.8),(10.6,17.4,7.5,7.5,7.8,7.7))):
            r0,r1,w0,w1=[x*big for x in(r0,r1,w0,w1)]; cc=sh+out*(.6-.2*i)+vec(0,-.1,.8); p=part(m,cc+u*d0,cc+u*d1,out,[(0,r0*.80,-2.6,w0*.78),(.18,r0,-1.8,w0*.96),(.8,r1,-1.2,w1),(1,r1*.97,-1.0,w1*.92)],k=.2,n=3.2,nf=2.9)
            part(m,cc+u*(d0+1.4),cc+u*(d1+2),out,[(0,r0-1.6,4,w0-1.5),(1,r1-1.3,4,w1-1.3)],k=.1,n=3.0,nf=2.8,op=SUB,tag='in')
            if s>0: line(m,p,[(.86,25),(.86,155)],r=.34,st=16)
            elif i==0: line(m,p,[(.86,60),(.86,120)],r=.30,st=9)
            line(m,p,[(.22,40),(.70,40)],r=.16,tag='seam'); line(m,p,[(.22,140),(.70,140)],r=.16,tag='seam')
        L=np.linalg.norm(wr-el); ax=un(out*.75+fw*.55); s2=part(m,el+f*3.6,wr-f*3.4,ax,[(0,6.1,-1.2,5.4),(.2,6.6,-.6,5.8),(.75,5.4,-.5,4.9),(1,4.8,-.6,4.2)],k=.2,n=2.6,nf=2.4); line(m,s2,[(.12,90),(.80,90)],r=.32); line(m,s2,[(.3,50),(.9,56)],r=.17,tag='seam'); line(m,s2,[(.3,130),(.9,124)],r=.17,tag='seam')
        m.ellax(el+out*1.2-fw*2.2,(5.2,5.4,4.6),u,k=.3)
    # --- shins
    for s,q in((1,'l'),(-1,'r')):
        kn,an=B('calf_'+q),B('foot_'+q); f=un(an-kn); fr=vec(s*.15,-1,0); m.cur='leg'; s3=part(m,kn+f*8.5,an-f*7.5,fr,[(0,9.6,-1.0,7.4),(.12,10.2,-.5,8.0),(.7,9.0,-.5,7.4),(1,8.0,-.6,6.4)],k=.2,n=2.5,nf=1.9); line(m,s3,[(.10,90),(.45,90)],r=.26); line(m,s3,[(.06,48),(.94,56)],r=.18,tag='seam'); line(m,s3,[(.06,132),(.94,124)],r=.18,tag='seam')
    # --- the tank with two bottles, a yellow light in a window of each
    m.cur='tank'; X=X_(vec(0,17.0,118),(0,.02,1),(0,1,0)); m.X=X; m.loft([(0,2.6,-3.2,8.6,0),(1.2,3.6,-3.2,9.6,0),(26,3.6,-3.2,9.6,0),(27.6,2.6,-3.2,8.4,0)],k=.2,n=4.0)
    for e in(1,-1):
        m.cone((e*5.0,2.2,4.2),(e*5.0,24.6,4.2),4.0,4.0,k=.2)
        for y in(5.5,20.5): m.loft([(y,4.5+4.2,-4.5+4.2,4.5,4.2,2,2,e*5.0),(y+1.6,4.5+4.2,-4.5+4.2,4.5,4.2,2,2,e*5.0)],k=.1)
        m.cone((e*5.0,24,4.2),(e*5.0,30.5,4.0),1.5,1.3,k=.3)
        m.cone((e*5.0,9.6,8.0),(e*5.0,17.6,8.0),.75,.75,k=.06,op=SUB,tag='lens')
    m.X=None
    # belt with a plain clasp
    m.cur='belt'; bl=part(m,vec(0,-.4,96.6),vec(0,-.4,101.8),F,[(0,16.2,15.0,19.0),(1,16.0,14.8,18.6)],k=.2,n=2.35); m.X=X_(vec(0,-17.2,99.2),(1,0,0),F); m.loft([(-3.2,1.2,-1,2.4,0),(3.2,1.2,-1,2.4,0)],k=.15,n=5.0); m.X=None; m.cone((-1.7,-18.5,99.2),(1.7,-18.5,99.2),.42,.42,k=.05,op=SUB,tag='line')
    for an_ in(205,238,302,335,-8,188): c=bl(.42,an_,.8); o=un((c-vec(0,-.4,c[2]))*(1,1,0)); m.X=X_(c-vec(0,0,4.2),(0,0,1),o); m.loft([(0,2.4,-1.5,2.9,0),(.6,2.9,-1.5,3.3,0),(7.2,2.9,-1.5,3.3,0),(7.6,2.5,-1.5,3.0,0)],k=.15,n=4.5); m.loft([(5.0,3.25,-1.5,3.5,0),(7.9,3.25,-1.5,3.5,0)],k=.06,n=4.5); m.X=None
    return m
def hood_folds(P):      # soft cloth: folds that hang from the brow to the shoulder and gather at the throat (cm outwards)
    x,y,z=P.T; a=np.arctan2(x,-(y-1)); lo=ss(172,152,z); aa=np.abs(a); f=.75*lo*np.sin(aa*9+.10*(z-150)+1.3*np.sin(aa*2.3)+.6*np.sign(x))+.35*lo*np.sin(aa*17-.16*(z-150)+2)
    g=np.sin(.62*(z-160)+2.6*np.cos(a*1.0)+.5*np.sin(3*a)); f=f+.42*ss(150,158,z)*ss(170,162,z)*g*ss(.9,1.8,aa)+.30*ss(164,172,z)*ss(188,178,z)*np.sin(.5*z+4*aa)*ss(1.1,1.9,aa)
    return f+.28*fbm(P,.16,3,12)
# ================ coat: an open skirt from the belt to above the knee, slit at the back
CA,CB=vec(0,-.4,100),vec(0,1.6,49); COAT=[(0,15.4,14.4,18.2),(.12,16.4,15.6,19.6),(.45,18.6,18.6,23.0),(1,21.5,23.5,27.0)]
def coat_sd(P):      # shell with soft vertical folds (its own function: folds need the angle)
    t=np.clip((CA[2]-P[:,2])/(CA[2]-CB[2]),-.1,1.1); I=PI([r[0] for r in COAT],[r[1:] for r in COAT],axis=0); fr,bk,hw=I(np.clip(t,0,1)).T; yc=CA[1]+(CB[1]-CA[1])*t; x,y=P[:,0],P[:,1]-yc; ry=np.where(y<0,fr,bk); a=np.arctan2(x/hw,-y/ry); r=np.sqrt((x/hw)**2+(y/ry)**2); g=np.sqrt((x/hw**2)**2+(y/ry**2)**2)/np.maximum(r,1e-6); fo=ss(.05,.9,t)*(1.35*np.sin(a*7+.8*np.sin(a*3+1)+1.2*t)+.70*np.sin(a*13+2-1.5*t))
    d=(r-1)/np.maximum(g,1e-6)-fo; d=np.abs(d)-.42; hem=51+1.2*np.sin(a*5+1); d=np.maximum(d,hem-P[:,2]); d=np.maximum(d,P[:,2]-99.5); aw=np.abs(a); op_=(np.radians(34)+.16*t-aw)*np.minimum(hw,fr); sl=((aw-np.pi)+np.radians(2.5)+.10*ss(.25,1,t))*bk; return np.maximum(d,np.maximum(op_,sl)),op_,sl,P[:,2]-hem
