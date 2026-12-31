# eyeballs (one solid ball each, painted iris, bulging cornea), wet line and lashes. exec'd after the head exists
import numpy as np,math,bpy; D=bpy.data
from mathutils import Vector
from npx import *
import sculpt
def eye_fit():
    v,f,u,_=sculpt.R['eyes']; v=np.array(v); r=[]
    for s in(-1,1):
        q=v[(v[:,0]*s>0)]; q=q[q[:,1]>q[:,1].min()+.35*np.ptp(q[:,1])*0+.55]; A=np.c_[2*q,np.ones(len(q))]; b=(q**2).sum(1); x=np.linalg.lstsq(A,b,rcond=None)[0]; r.append((x[:3],math.sqrt(x[3]+(x[:3]**2).sum())))
    return r
EYE=eye_fit(); GAZE=1.5; IR=.515
def eyeball(name,c,R,rings,seg,sx,color=True):
    """polar grid, pole = gaze"""
    ir=IR*R; aI=math.asin(ir/R); p=math.radians(GAZE); f=np.array([-sx*.020,-math.cos(p),math.sin(p)]); f/=np.linalg.norm(f); rt=np.cross(f,[0,0,1.]); rt/=np.linalg.norm(rt); up=np.cross(rt,f); T=np.concatenate([np.linspace(0,aI*1.15,int(rings*.55),endpoint=False),np.linspace(aI*1.15,math.radians(104),rings-int(rings*.55))]); V=[c+f*(R+.10)]; F=[]; TH=[0]; PH=[0]
    for i,t in enumerate(T[1:]):
        r=R+.10*max(0,1-(t/(aI*1.08))**2)**1.0
        for j in range(seg): a=2*math.pi*j/seg; V.append(c+(f*math.cos(t)+(rt*math.cos(a)+up*math.sin(a))*math.sin(t))*r); TH.append(t); PH.append(a)
    for j in range(seg): F.append((0,1+(j+1)%seg,1+j))
    for i in range(len(T)-2):
        for j in range(seg): a=1+i*seg; F.append((a+j,a+(j+1)%seg,a+seg+(j+1)%seg,a+seg+j))
    me=D.meshes.new(name); me.from_pydata([tuple(x) for x in V],[],F); me.shade_smooth(); o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    if color:
        V=np.array(V); th=np.array(TH); ph=np.array(PH); rr=np.sin(th)*R/ir; q=np.stack([np.cos(ph)*7,np.sin(ph)*7,rr*1.1],1); fib=noise(q*3.2,1,3,.65,seed=3+sx); fib2=noise(np.stack([np.cos(ph)*3,np.sin(ph)*3,rr*3],1),1,2,seed=5)
        base=np.array([.150,.085,.030]); irc=base*(1+.75*fib+.25*fib2)[:,None]; irc=irc*(1-.35*ss(.55,.95,rr))[:,None]; amb=ss(.62,.36,rr+.12*fib); irc=irc*(1-amb[:,None]*.5)+np.array([.42,.235,.040])*amb[:,None]*.5*(1+.6*fib)[:,None]
        limb=ss(.80,1.0,rr); irc=irc*(1-.80*limb)[:,None]; pup=ss(.42,.365,rr+.012*fib); irc=irc*(1-pup)[:,None]+.004*pup[:,None]
        ve=np.abs(noise(V,3.4,3,.6,seed=9)); ve2=np.abs(noise(V,7,2,.6,seed=19)); s=(ph*0)+np.abs(np.cos(ph)); vein=ss(.07,.0,ve)*.65+ss(.05,0,ve2)*.35; edge=ss(1.25,2.4,rr); scl=np.array([.62,.585,.555])*(1-.10*edge)[:,None]; k=(vein*(.25+.75*edge)*(.35+.65*s))[:,None]*.32; scl=scl*(1-k)+np.array([.42,.10,.075])*k; scl=scl*(1-(edge*.22)[:,None])+np.array([.50,.28,.24])*(edge*.22)[:,None]
        w=ss(.94,1.10,rr)[:,None]; col=irc*(1-w)+scl*w; sculpt.attr(me,'Col',np.clip(col,.003,.8)); sculpt.attr(me,'_pos',V)
    return o
def lid_curves(head_bvh,c,R):
    """upper and lower lid edge: where the skin leaves the ball, seen from the front. returns (n,3) upper, lower"""
    U=[];L=[]
    xs=np.linspace(c[0]-R*1.02,c[0]+R*1.02,80)
    for x in xs:
        op=[]
        for z in np.arange(c[2]-R*.75,c[2]+R*.75,.02):
            h=head_bvh.ray_cast(Vector((x,-30,z)),Vector((0,1,0)),60); d=R*R-(x-c[0])**2-(z-c[2])**2
            if d<=0: continue
            ye=c[1]-math.sqrt(d)
            if h[0] is None or h[0].y>ye-.0: op.append((z,ye))
        if len(op)>2: L.append((x,op[0][1],op[0][0])); U.append((x,op[-1][1],op[-1][0]))
    return np.array(U),np.array(L)
def shade_ball(o,U,L):
    """the lid's shadow and the wet edge, painted into the ball"""
    from scipy.spatial import cKDTree
    me=o.data; co,no,e=sculpt.arr(me); n=len(co); a=np.empty(n*4,np.float32); me.attributes['Col'].data.foreach_get('color',a); a=a.reshape(-1,4)[:,:3]
    zu=np.interp(co[:,0],U[:,0],U[:,2]); zl=np.interp(co[:,0],L[:,0],L[:,2]); sh=ss(.42,-.02,zu-co[:,2])*.55+ss(.12,-.02,co[:,2]-zl)*.20; x0,x1=U[0,0],U[-1,0]; sh=np.clip(sh+.30*ss(.35,0,np.minimum(co[:,0]-x0,x1-co[:,0])),0,.85); sculpt.attr(me,'Col',np.clip(a*(1-sh)[:,None]*np.array([1,.97,.95]),.002,.8)); sculpt.attr(me,'Rough',np.full(n,.05)); sculpt.attr(me,'Pore',np.zeros(n))
def ribbon(name,P,r,seg=6,col=(.40,.22,.19),rough=.06):
    P=smooth_line(P,30 if seg>4 else 12); V=[];F=[]
    for i,p in enumerate(P):
        d=P[min(i+1,len(P)-1)]-P[max(i-1,0)]; d/=np.linalg.norm(d); a=np.cross(d,[0,-1.,0]); a/=np.linalg.norm(a); b=np.cross(d,a); rr=r*(.35+.65*math.sin(math.pi*i/(len(P)-1))**.5)
        for k in range(seg): t=2*math.pi*k/seg; V.append(p+(a*math.cos(t)+b*math.sin(t))*rr)
    for i in range(len(P)-1):
        for k in range(seg): F.append((i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k))
    me=D.meshes.new(name); me.from_pydata([tuple(v) for v in V],[],F); me.shade_smooth(); o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o); n=len(V); sculpt.attr(me,'Col',np.tile(col,(n,1))); sculpt.attr(me,'Rough',np.full(n,rough)); sculpt.attr(me,'Pore',np.zeros(n)); return o
def lashes(C,U,L):
    for P,tl,w0,upz in((U,'lashU',.80,1),(L,'lashL',.36,-1)):
        P=smooth_line(P[3:-3],13); rows0=[];rows1=[];rows2=[]
        for i,p in enumerate(P):
            t=i/12; out=np.array([(p[0]-(P[0,0]+P[-1,0])/2)*.35,-1.0,upz*.10]); out/=np.linalg.norm(out); o=p+np.array([0,-.07,upz*.05]); rows0.append(o); rows1.append(o+out*w0*.50+np.array([0,0,.07*upz])); rows2.append(o+out*w0*.80+np.array([0,0,(.40 if upz>0 else .12)*upz]))
        R_=np.array([rows0,rows1,rows2]); C.add(R_,np.tile(np.array([0,-.8,.6*upz]),(3,13,1)),tl)
