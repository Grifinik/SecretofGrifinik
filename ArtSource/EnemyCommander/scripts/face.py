# face.py : the commander's head (adult woman, mid thirties) from the CC0 MakeHuman base: closed lips, soft detail, painted colour per vertex, sleek hair tied back in a low knot. No photos used.
import bpy,math,numpy as np; from mathutils import Vector; from npx import *; import sculpt; from sculpt import R,LAB,arr,setco,attr,bvh
D=bpy.data
ML=160.34; EX,EZ=3.13,167.12; HC=np.array([0,-1.4,168.4]); SKIN=np.array([.640,.440,.365]); HAIR=np.array([.0125,.0095,.0110]); HAIR2=np.array([.034,.024,.026])
KN=np.array([0,9.6,167.6])                                   # where the knot sits
def azel(p): d=np.asarray(p)-HC; return np.degrees(np.arctan2(d[...,0],-d[...,1])),np.degrees(np.arctan2(d[...,2],np.hypot(d[...,0],d[...,1])))
HL=np.array([(0,33.5),(8,34.5),(16,36),(26,36.8),(36,35),(46,29.5),(53,23),(59,14),(64,5),(68,-3),(72,-9),(76,-10),(80,-3),(85,3),(94,7),(104,4),(112,-8),(118,-22),(126,-34),(138,-41),(152,-45),(166,-47),(180,-48)],float)
POLE=np.array([0,1.,-.02])/np.linalg.norm([0,1.,-.02])
def flow(p):      # hair runs along the meridians of the pole "knot direction": phi across the strands, th along them
    d=np.asarray(p,float)-HC; d=d/np.linalg.norm(d,axis=-1,keepdims=True); k=POLE; u=np.cross(k,[1.,0,0]); u/=np.linalg.norm(u); w=np.cross(k,u); return np.arctan2(d@w,d@u),np.arccos(np.clip(d@k,-1,1))
def hair_mask(p,soft=2.2):
    az,el=azel(p); ph,th=flow(p); r=8.5*np.sin(np.clip(th,.2,2.9)); q=np.stack([np.cos(ph)*r,np.sin(ph)*r,th*.9],1); jag=noise(q,1.5,2,.6,seed=4)*3.0+noise(q,4.5,2,.7,seed=5)*4.6; return ss(-soft,soft,el-np.interp(np.abs(az),HL[:,0],HL[:,1])+jag+noise(p,.45,2,seed=3)*2.0)
def base(sub):
    ii=np.where(LAB==1)[0]; F=[R['f'][i] for i in ii]; used=sorted({i for q in F for i in q}); ix={i:n for n,i in enumerate(used)}; V=np.array([R['v'][i] for i in used],float); x,y,z=V.T
    line=ML+.05*np.cos(x*1.9)*(np.abs(x)<2.4); d=z-line; w=ss(2.9,2.3,np.abs(x))*ss(-9.4,-10.6,y)*(np.abs(d)<1.1); V[:,2]=line*w+z*(1-w)+w*np.sign(d)*np.maximum(np.abs(d)-.17*np.exp(-(d/.50)**2),0)
    me=D.meshes.new('h'); me.from_pydata(V.tolist(),[],[[ix[i] for i in q] for q in F]); o=D.objects.new('HH',me); bpy.context.scene.collection.objects.link(o); m=o.modifiers.new('s','SUBSURF'); m.levels=m.render_levels=sub; dg=bpy.context.evaluated_depsgraph_get(); q=D.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=q; o.data.shade_smooth(); return o
def head(sub=4):
    lo=base(1); B=bvh(lo); o=base(sub); me=o.data; co,no,e=arr(me); n=len(co); x,y,z=co.T; S=Strokes(co); A=S.add
    def fr(pts):
        P=smooth_line([(a,0,b) for a,b in pts],36); r=[]
        for a,_,b in P: h=B.ray_cast(Vector((a,-60,b)),Vector((0,1,0)),120)[0]; r.append(h[:] if h else r[-1])
        return np.array(r)
    for s in(-1,1):
        f=lambda pts:fr([(s*a,b) for a,b in pts])
        A(f([(1.85,167.60),(2.5,168.24),(3.3,168.42),(4.1,168.22),(4.9,167.70)]),.062,.055,ridge=.35,side=(0,0,1),taper=(.2,.25),seed=1+s)       # fold of the upper lid
        A(f([(1.95,166.05),(2.6,165.62),(3.3,165.50),(4.0,165.66)]),.10,-.010,ridge=0,side=(0,0,1),taper=(.3,.4),seed=3+s)       # the soft little roll under the eye that young eyes have
    sc_=fr([(-4.75,164.6),(-5.05,164.0),(-5.25,163.45)]); A(sc_,.040,-.010,ridge=0,taper=(.3,.3),wob=.03,seed=50); A(sc_,.024,.010,ridge=0,taper=(.3,.3),wob=.03,seed=50,dark=0)       # a thin old scar on her right cheek
    bow=ss(.75,.0,np.abs(x))*.18; lipm=ss(1.05,.88,np.sqrt((x/2.52)**2+((z-ML)/np.where(z>ML,1.12-bow,1.14))**2))*(y<-10.2); crease=noise(np.stack([x*4.4+noise(co,1.6,1)*.5,z*.4,y*.2],1),1.0,2,seed=2)*lipm; line=ML+.05*np.cos(x*1.9); mline=ss(.085,.012,np.abs(z-line))*ss(2.62,2.15,np.abs(x))*(y<-10.2)
    hm=hair_mask(co); noseb=ss(1.9,.7,np.abs(x))*ss(162.1,163.0,z)*ss(167.0,165.0,z)*(y<-11.6); cheek=ss(1.7,3.0,np.abs(x))*ss(6.6,5.0,np.abs(x))*ss(160.2,162.6,z)*ss(166.0,164.2,z)*(y<-5)
    w1,w2=worley(co,5.6,1,True); w3=worley(co,6.8,5); por=np.clip(.45+.5*noseb+.3*cheek,0,1)*(1-lipm)*(1-hm); fine=-.0035*np.exp(-((w2-w1)/.12)**2)-.0065*np.exp(-(w3/.24)**2)*por
    lid=np.zeros(n)
    for s in(-1,1): lid=np.maximum(lid,ss(1.15,.85,np.sqrt(((x-s*EX)/1.75)**2+((z-EZ)/.80)**2))*(y<-7.5))
    h=(S.h+noise(co,.32,2,seed=1)*.010*(1-lipm)*(1-hm)+fine+crease*.014-mline*.018)*(1-lid*.85)
    # ---- the hair on the head: combed back, thicker away from the edge
    ear0=ss(7.0,7.5,np.abs(x))*ss(162.4,163.0,z)*ss(170.2,169.3,z)*(y>-2.2)*(y<3.6)*0; az,el=azel(co); ph,th=flow(co); r=8.5*np.sin(np.clip(th,.25,2.9)); q=np.stack([np.cos(ph)*r,np.sin(ph)*r,th*.55],1); dl=el-np.interp(np.abs(az),HL[:,0],HL[:,1]); hk=ss(-1.5,17,dl)*ss(-.0,.8,hm)
    comb=noise(q,.62,2,.55,seed=61)*.11+noise(q,1.7,2,.6,seed=62)*.05; strand=noise(q*np.array([1,1,.6]),5.2,2,.75,seed=63); fine_=noise(q*np.array([1,1,.5]),11.,1,seed=64)
    h=h*(1-hm)+hk*(.62+comb)+hm*(.030*strand+.012*fine_)+.06*hm; setco(me,co+no*h[:,None])
    # ---- colour
    n1=noise(co,.28,3,seed=11); n2=noise(co,.9,3,seed=12); n3=noise(co,3.0,2,seed=13); col=np.tile(SKIN,(n,1))*(1+.02*n1+.02*n2+.015*n3)[:,None]
    def mix(m,c,k):
        nonlocal col; a=(np.clip(m,0,1)*k)[:,None]; col=col*(1-a)+np.asarray(c)*a
    mix(np.clip(noise(co,.7,3,seed=21)*1.1,0,1),(.62,.39,.325),.22)
    ear=ss(7.3,7.9,np.abs(x))*ss(162.5,163.5,z)*ss(170,169,z)*(y>-4)*(y<3.5); mix(cheek*(.55+.5*np.clip(noise(co,.6,3,seed=22)+.4,0,1)),(.62,.290,.245),.34); mix(noseb*ss(164.9,163.7,z),(.51,.235,.19),.26); mix(ear,(.50,.22,.175),.40); mix(ss(1.8,.7,np.abs(x))*ss(158.3,157.2,z)*(y<-9),(.52,.27,.21),.2)
    mix(ss(3.6,4.9,np.abs(x))*ss(6.9,5.6,np.abs(x))*ss(164.6,163.3,z)*ss(160.6,162.4,z)*(y<-4),(.48,.30,.245),.10)                                      # shade below the cheekbone
    for s in(-1,1):
        q_=ss(1.15,.35,np.sqrt(((x-s*3.0)/1.95)**2+((z-165.77)/.95)**2))*(y<-7.5); mix(q_*(.75+.5*n2),(.50,.32,.29),.10)
        q_=ss(1.1,.3,np.hypot((x-s*1.72)/.62,(z-167.0)/.85))*(y<-7.5); mix(q_,(.46,.27,.235),.22)
        q_=ss(1.12,.40,np.sqrt(((x-s*3.35)/2.05)**2+((z-167.87)/.90)**2))*(y<-7.5)*(z>167.3); mix(q_,(.27,.150,.170),.34)                          # a little dark plum on the lids
        d=np.sqrt(((x-s*3.15)/1.68)**2+((z-167.14)/.72)**2); up=ss(-.1,.25,z-167.35); mix(ss(1.16,1.0,d)*(y<-7.5)*(.35+.65*up),(.045,.022,.028),.80)     # the lid's edge, with a thin dark line above
    vein=np.abs(noise(co*np.array([1,1,.8]),.75,3,.6,seed=23)); mix(ss(.035,.0,vein)*ss(4.5,6.5,np.abs(x))*ss(165,168,z)*(y<-3)*(1-hm),(.40,.31,.31),.04)
    w=worley(co+noise(co,3,1,seed=31)[:,None]*.08,1.1,35); mix(ss(.10,.05,w)*ss(.15,.35,noise(co,.8,2,seed=36))*(1-hm),(.23,.12,.08),.0)
    cav=np.clip(blur(h,e,n,30)-h,0,.05)/.05*(1-hm); mix(np.maximum(cav*.45,S.dark*.30*(1-hm)),(.42,.22,.175),.45)
    from scipy.spatial import cKDTree
    ds,_=cKDTree(smooth_line(sc_,60)).query(co); mix(ss(.08,.03,ds),(.70,.55,.49),.55)
    lc=np.array([.360,.090,.095])*(1+.45*crease+.10*n2)[:,None]; a=(lipm*(.74+.10*n2))[:,None]; col=col*(1-a)+lc*a; mix(mline,(.070,.018,.022),.85); mix(ss(.28,.05,np.abs(z-line))*lipm,(.14,.030,.040),.45)
    nos=ss(-.25,-.75,no[:,2])*ss(1.7,1.0,np.abs(x))*ss(161.9,162.4,z)*ss(164.0,163.4,z)*(y<-11); mix(nos*ss(.50,.22,np.hypot((np.abs(x)-.88)/.85,(y+12.4)/.85)),(.12,.045,.038),.85); mix(ss(-.2,-.8,no[:,2])*(z<157.5)*(y<-2),(.50,.30,.235),.35)
    for s in(-1,1):            # brows: dense, arched, sharp at the outer end
        bx=(s*x-1.30)/4.55; b=np.clip(bx,0,1); bz=BZ(b); bw=ss(.36,.10,np.abs(z-bz)/(1-.62*b**1.5))*ss(-.03,.10,bx)*ss(1.03,.86,bx)*(y<-6); st=ss(-.25,.30,noise(np.stack([z*3.0-s*x*1.6,s*x*3.8+z*1.2,y*0],1),1.7,2,seed=61)); mix(bw*(.62+.38*st),(.040,.024,.022),.82)
    mix((np.abs(x)<2.9)*(y>-9.0)*(y<0)*(z>158.6)*(z<163.0),(.020,.007,.007),1.)
    hs=ss(-.45,.55,strand+.5*fine_); hc=(HAIR+(HAIR2-HAIR)*(hs*(.55+.9*np.clip(noise(q,.9,2,seed=66)+.3,0,1)))[:,None])*(1-.55*ss(-.05,-.35,noise(q,1.7,2,.6,seed=62)))[:,None]; hv=np.clip(hm*1.0,0,1)[:,None]; col=col*(1-hv)+hc*hv
    attr(me,'Col',np.clip(col,.004,.8)); ro=(.47+.06*noise(co,.8,3,seed=71)-.08*noseb-.03*lipm-.04*cheek)*(1-hm)+(.36+.10*(1-hs))*hm; attr(me,'Rough',np.clip(ro,.25,.8)); attr(me,'Pore',np.clip((1-hm)*(1-lid)*(1-lipm*.6),0,1)); attr(me,'Q',np.stack([np.cos(ph)*r,np.sin(ph)*r,th*7.],1)); attr(me,'Hm',np.clip((dl+noise(q,1.5,2,.6,seed=4)*3.0+noise(co,.45,2,seed=3)*2.0)/12.+.5,0,1)*(1-ear0)); D.objects.remove(lo,do_unlink=True); return o
def BZ(b): return 168.82+1.15*np.sin(np.clip(b*1.12,0,1)*2.42)**1.0-.62*b
def tube(P,rad,seg=28,name='knot',turn=0.,seed=0,flat=1.0,dirn=None):       # a thick lock of hair: strands run along it and turn a little
    n=len(P); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); V=[];Q=[]; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    for i in range(n):
        a=np.array([0,1.,0]) if dirn is None else dirn(P[i]); a=a-T[i]*(a@T[i]); a/=np.linalg.norm(a); b=np.cross(T[i],a)
        for k in range(seg): t=2*math.pi*k/seg; V.append(P[i]+(a*math.cos(t)*flat+b*math.sin(t))*rad[i]); u=t+turn*i/(n-1); Q.append((math.cos(u)*max(rad[i],.6)*1.0,math.sin(u)*max(rad[i],.6)*1.0,L[i]))
    V=np.array(V);Q=np.array(Q)+np.array([seed*17.,0,0]); F=[(i*seg+k,(i+1)*seg+k,(i+1)*seg+(k+1)%seg,i*seg+(k+1)%seg) for i in range(n-1) for k in range(seg)]; me=D.meshes.new(name); me.from_pydata(V.tolist(),[],F); o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o); me.shade_smooth(); co,no,e=arr(me)
    setco(me,co+no*(noise(Q*np.array([1,1,.14]),1.5,2,.6,seed=62)*.09)[:,None]); m=len(co); attr(me,'Col',np.tile(HAIR,(m,1))); attr(me,'Rough',np.full(m,.4)); attr(me,'Pore',np.zeros(m)); attr(me,'Q',Q); attr(me,'Hm',np.ones(m)); return o
def knot():      # a low knot: one thick lock laid around itself, its end tucked in, and one crossing over
    o=[]; t=np.linspace(0,1,200); K=KN+np.array([0,-2.5,-.3])
    a=2*math.pi*1.30*t-1.9; r=2.55-.95*t; P=np.stack([np.cos(a)*r*1.18,K[1]+1.0+1.35*ss(0,.7,t)-1.6*ss(.86,1,t),K[2]+np.sin(a)*r*.98],1); o.append(tube(P,1.62*np.clip(t*10+.45,0,1)*(1-.30*t),name='k1',turn=5.,seed=1,seg=44,flat=.95))
    t=np.linspace(0,1,120); a=lerp(2.6,-.75,t); P=np.stack([np.cos(a)*2.0*1.1,K[1]+1.9+1.35*np.sin(np.pi*t),K[2]+.15+np.sin(a)*1.35],1); o.append(tube(P,1.18*np.sin(np.pi*np.clip(t*.92+.04,0,1))**.45,name='k2',turn=2.5,seed=2,seg=36,flat=.8))
    t=np.linspace(0,1,120); a=lerp(-2.7,.5,t); P=np.stack([np.cos(a)*1.55,K[1]+2.1+.9*np.sin(np.pi*t),K[2]-.55+np.sin(a)*1.15],1); o.append(tube(P,1.02*np.sin(np.pi*np.clip(t*.92+.04,0,1))**.45,name='k3',turn=-2.5,seed=3,seg=36,flat=.8)); t=np.linspace(0,1,60); P=np.stack([lerp(-2.2,2.2,t),0*t+K[1]+1.3,0*t+K[2]-.1],1); o.append(tube(P,2.2*np.sqrt(np.clip(1-(2*t-1)**2,.003,1)),name='k4',turn=1.,seed=4,seg=36)); return o
