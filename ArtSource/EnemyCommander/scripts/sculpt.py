# the girl's skin: subdivides the MakeHuman head / hands (only those parts), closes the lips, adds very soft detail and paints colour per vertex. No photos used.
import bpy,os,pickle,math,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from npx import *
D=bpy.data; HERE=os.path.dirname(os.path.abspath(__file__))
R=pickle.load(open(HERE+'/w/human.pkl','rb')); LAB=np.array(R['lab']); BN=pickle.load(open(HERE+'/w/base.pkl','rb'))['bones']
def base(k,sub,name):
    ii=np.where(LAB==k)[0]; F=[R['f'][i] for i in ii]; used=sorted({i for q in F for i in q}); ix={i:n for n,i in enumerate(used)}; V=np.array([R['v'][i] for i in used],float)
    if k==1:      # close the lips: the two edges meet
        x,y,z=V.T; line=160.93+.05*np.cos(x*1.9)*(np.abs(x)<2.6); d=z-line; w=ss(3.2,2.5,np.abs(x))*ss(-10.5,-12.0,y)*(np.abs(d)<1.2); V[:,2]=line*w+z*(1-w)+w*np.sign(d)*np.maximum(np.abs(d)-.115*np.exp(-(d/.45)**2),0)
    me=D.meshes.new(name); me.from_pydata(V.tolist(),[],[[ix[i] for i in q] for q in F]); o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    if sub:
        m=o.modifiers.new('s','SUBSURF'); m.levels=m.render_levels=sub; dg=bpy.context.evaluated_depsgraph_get(); q=D.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=q; D.meshes.remove(me)
    o.data.shade_smooth(); return o
def arr(me):
    n=len(me.vertices); co=np.empty(n*3,np.float32); me.vertices.foreach_get('co',co); no=np.empty(n*3,np.float32); me.vertices.foreach_get('normal',no); e=np.empty(len(me.edges)*2,np.int32); me.edges.foreach_get('vertices',e); return co.reshape(-1,3).astype(float),no.reshape(-1,3).astype(float),e.reshape(-1,2)
def setco(me,co): me.vertices.foreach_set('co',np.asarray(co,np.float32).ravel()); me.update()
def attr(me,name,a):
    a=np.asarray(a,np.float32); k='FLOAT_COLOR' if a.ndim==2 else 'FLOAT'; x=me.attributes.get(name) or me.attributes.new(name,k,'POINT')
    if a.ndim==2: x.data.foreach_set('color',np.c_[a,np.ones(len(a),np.float32)].ravel())
    else: x.data.foreach_set('value',a.ravel())
def bvh(o): return BVHTree.FromPolygons([v.co[:] for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
# ---- where the hair grows: azimuth from the front, elevation above the head's middle
HC=np.array([0,-1.5,170.0])
def azel(p): d=np.asarray(p)-HC; return np.degrees(np.arctan2(d[...,0],-d[...,1])),np.degrees(np.arctan2(d[...,2],np.hypot(d[...,0],d[...,1])))
HL=np.array([(0,37),(8,37),(16,38),(26,39),(36,37),(46,31),(53,24),(59,15),(64,5),(69,-5),(73,-14),(78,-18),(82,-6),(86,3),(94,6),(103,5),(110,-4),(117,-18),(126,-32),(138,-41),(152,-47),(166,-50),(180,-51)],float)
def hair_mask(p,soft=3.0):
    az,el=azel(p); n=noise(p,.5,2,seed=3)*2.2+noise(np.stack([az*.55,el*.05,az*0],-1),1.0,2,seed=4)*3.6; return ss(-soft,soft,el-np.interp(np.abs(az),HL[:,0],HL[:,1])+n)
SKIN=np.array([.575,.385,.312])
EYX,EYZ=4.05,169.0
def head(sub=3,name='HH_Head'):
    lo=base(1,1,'tmp_head'); B=bvh(lo); o=base(1,sub,name); me=o.data; co,no,e=arr(me); n=len(co); x,y,z=co.T; S=Strokes(co); A=S.add
    def fr(pts):
        P=smooth_line([(a,0,b) for a,b in pts],36); r=[]
        for a,_,b in P: h=B.ray_cast(Vector((a,-60,b)),Vector((0,1,0)),120)[0]; r.append(h[:] if h else r[-1])
        return np.array(r)
    for s in(-1,1):
        f=lambda pts:fr([(s*a,b) for a,b in pts])
        A(f([(2.5,169.75),(3.3,170.28),(4.3,170.38),(5.3,170.0),(6.1,169.3)]),.075,.055,ridge=.35,side=(0,0,1),taper=(.2,.25),seed=1+s)     # the soft fold over the upper lid
        A(f([(2.5,168.0),(3.1,167.55),(4.1,167.35),(5.0,167.55)]),.10,.030,ridge=.5,side=(0,0,1),taper=(.2,.5),seed=3+s)                 # little fold under the eye
        A(f([(2.45,167.9),(3.0,167.05),(3.8,166.6)]),.20,.028,ridge=.2,taper=(.1,.6),seed=5+s)
    S.h*=.9
    lipc=ss(1.06,.80,np.sqrt((x/2.75)**2+((z-160.93)/np.where(z>160.93,.98,1.55))**2))*(y<-11.5)
    bow=ss(.9,.0,np.abs(x))*.18; lipm=ss(1.05,.86,np.sqrt((x/2.72)**2+((z-160.93)/np.where(z>160.93,.86-bow,1.42))**2))*(y<-11.5)
    crease=noise(np.stack([x*4.0+noise(co,1.6,1)*.5,z*.4,y*.2],1),1.0,2,seed=2)*lipm
    line=160.93+.05*np.cos(x*1.9); mline=ss(.10,.015,np.abs(z-line))*ss(2.85,2.35,np.abs(x))*(y<-11.5)
    big=noise(co,.32,2,seed=1)*.035; hm=hair_mask(co); noseb=ss(2.4,.9,np.abs(x))*ss(163.4,164.4,z)*ss(168.5,166.5,z)*(y<-13.2); cheek=ss(2.0,3.4,np.abs(x))*ss(7.6,5.6,np.abs(x))*ss(160.4,163.2,z)*ss(167.6,165.6,z)*(y<-6)
    w1,w2=worley(co,5.2,1,True); w3=worley(co,6.4,5); por=np.clip(.35+.5*noseb+.3*cheek,0,1)*(1-lipm)*(1-hm); fine=-.0035*np.exp(-((w2-w1)/.12)**2)-.0065*np.exp(-(w3/.24)**2)*por
    lid=np.zeros(n)
    for s in(-1,1): lid=np.maximum(lid,ss(1.15,.85,np.sqrt(((x-s*EYX)/2.1)**2+((z-EYZ)/.95)**2))*(y<-9))
    h=(S.h+big*(1-lipm)+fine+crease*.016-mline*.02)*(1-lid*.85); setco(me,co+no*h[:,None])
    # ---- colour: pale, a little tired, uneven
    n1=noise(co,.28,3,seed=11); n2=noise(co,.9,3,seed=12); n3=noise(co,3.0,2,seed=13); col=np.tile(SKIN,(n,1))*(1+.055*n1+.05*n2+.03*n3)[:,None]
    def mix(m,c,k):
        nonlocal col; a=(np.clip(m,0,1)*k)[:,None]; col=col*(1-a)+np.asarray(c)*a
    mix(np.clip(.5+n1,0,1),(.55,.385,.30),.30); mix(np.clip(noise(co,.7,3,seed=21)*1.1,0,1),(.56,.32,.26),.35)                 # paler and pinker patches
    ear=ss(8.9,9.6,np.abs(x))*ss(162.5,163.5,z)*ss(170,169,z)*(y>-4)*(y<3.5); tip=noseb*ss(165.6+1.6,165.4,z)
    mix(cheek*(.55+.6*np.clip(noise(co,.6,3,seed=22)+.4,0,1)),(.545,.235,.185),.42); mix(tip,(.54,.235,.185),.36); mix(ear,(.52,.215,.17),.42); mix(ss(2.0,.8,np.abs(x))*ss(158.4,157.4,z)*(y<-10),(.54,.27,.21),.25)
    mix(ss(1.25,.7,np.hypot((x)/1.9,(z-172.6)/2.4))*(y<-12),(.55,.40,.315),.25)
    for s in(-1,1):
        q=ss(1.15,.35,np.sqrt(((x-s*3.75)/2.35)**2+((z-167.35)/1.10)**2))*(y<-9); mix(q*(.75+.5*n2),(.335,.200,.215),.42)       # faint blue shadow under the eye
        q=ss(1.1,.3,np.hypot((x-s*2.35)/.75,(z-168.7)/1.0))*(y<-9); mix(q,(.36,.185,.175),.42)                                    # inner corner
        q=ss(1.1,.5,np.sqrt(((x-s*4.1)/2.3)**2+((z-169.75)/.75)**2))*(y<-9)*(z>169.2); mix(q,(.47,.265,.225),.35)                 # thin skin of the upper lid
        d=np.sqrt(((x-s*4.08)/1.98)**2+((z-169.02)/.84)**2); mix(ss(1.14,.98,d)*(y<-9),(.44,.20,.165),.45)                         # rim of the lids, a bit pink
    vein=np.abs(noise(co*np.array([1,1,.8]),.75,3,.6,seed=23)); mix(ss(.035,.0,vein)*ss(5,7.5,np.abs(x))*ss(165,168,z)*(y<-3)*(1-hm),(.42,.33,.33),.20)
    # freckles: small, light, mostly over the nose and the cheeks, all different
    fz=np.exp(-((z-166.0)/1.8)**2)*ss(7.4,4.6,np.abs(x))*(y<-7)+.18*ss(174,168,z)*(y<-6); 
    for fq,sd,r0,k in((2.6,31,.19,.58),(3.6,33,.19,.50),(1.7,35,.12,.50),(2.1,37,.13,.50)):
        w=worley(co+noise(co,3,1,seed=sd)[:,None]*.08,fq,sd); pick=ss(.02,.35,noise(co,1.6,2,seed=sd+1)+.55*fz-.12); mix(ss(r0,r0*.45,w)*np.clip(fz*1.25,0,1)*pick*(1-lipm)*(1-lid*.8),(.300,.155,.095),k)
    cav=np.clip(blur(h,e,n,24 if sub>2 else 8)-h,0,.05)/.05; mix(np.maximum(cav*.5,S.dark*.30),(.36,.17,.13),.55)
    lc=np.array([.470,.215,.185])*(1+.5*crease+.10*n2)[:,None]; a=(lipm*(.62+.12*n2))[:,None]; col=col*(1-a)+lc*a; mix(mline,(.16,.055,.048),.85); mix(ss(.30,.05,np.abs(z-line))*lipm,(.40,.13,.115),.35)
    nos=ss(-.25,-.75,no[:,2])*ss(2.0,1.2,np.abs(x))*ss(163.6,164.1,z)*ss(165.6,165.0,z)*(y<-13); mix(nos*ss(.55,.25,np.hypot((np.abs(x)-1.05)/1.0,(y+14.3)/.9)),(.14,.055,.045),.8)
    mix(ss(155.8,154.2,z)*(y<-1)*0+ss(-.2,-.8,no[:,2])*(z<158)*(y<-2),(.46,.265,.205),.30)
    # the scalp under the hair: skin with many thin dark roots, so nothing pale shines through
    ang=np.arctan2(x,-(y+1.5)); rad=np.hypot(x,y+1.5); q=np.stack([ang*9.0,rad*.3,z*.16],1); hs=ss(-.35,.25,noise(q*7.0,1.0,2,.7,seed=41)); hd=hair_mask(co+np.array([0,0,.75]),6.5)*(1-hm)*(y<4); mix(hd*ss(-.10,.35,noise(q*9.0,1.0,2,.7,seed=43)),(.13,.080,.058),.62); mix(hd,(.30,.195,.150),.30); mix(hm,(.040,.025,.018),.95); mix(hm*hs,(.022,.014,.010),.8); mix(ss(.16,.05,np.abs(x-1.7-.12*np.sin(y*1.1)))*hm*(y<4.5)*(z>172),SKIN*.8,.6)
    # brows: soft, thin, natural; short hairs drawn below the cards
    for s in(-1,1):
        bx=(s*x-1.75)/5.6; bz=170.85+.72*np.sin(np.clip(bx,0,1)*2.5)-.42*np.clip(bx,0,1)-(.10 if s>0 else 0); bw=ss(.46,.10,np.abs(z-bz)/(1-.5*np.clip(bx,0,1)))*ss(-.03,.14,bx)*ss(1.04,.80,bx)*(y<-7); st=ss(-.15,.35,noise(np.stack([z*3.0-s*x*1.6,s*x*3.8+z*1.2,y*0],1),1.4,2,seed=61)); mix(bw*(.55+.45*st),(.190,.115,.078),.42)
    attr(me,'Col',np.clip(col,.012,.8))
    ro=.50+.07*noise(co,.8,3,seed=71)-.10*noseb-.05*ss(3.0,1.0,np.abs(x))*ss(171,173,z)*(y<-8)-.14*lipm+.10*hm-.05*cheek; attr(me,'Rough',np.clip(ro,.28,.8)); attr(me,'Pore',np.clip((1-hm)*(1-lid),0,1)*.6)
    D.objects.remove(lo,do_unlink=True); return o
def hand(k,sub=3,name='HN'):
    """small soft hands: rosy knuckles, short pale nails, no veins"""
    sd='l' if k==2 else 'r'; s=1 if sd=='l' else -1; lo=base(k,1,'tmp_hand'); B=bvh(lo); o=base(k,sub,name); me=o.data; co,no,e=arr(me); n=len(co); J=lambda b:np.array(BN[b+'_'+sd][0]); FN=('index','middle','ring','pinky')
    nr=np.cross(J('index_01')-J('pinky_01'),J('middle_01')-J('hand')); nr/=np.linalg.norm(nr); nr=nr if nr@np.array([.5*s,0,.7])>0 else -nr; S=Strokes(co); nail=np.zeros(n); kn=np.zeros(n)
    def ring(p,d,nf,a0,a1,m=12):
        w=np.cross(d,nf); r=[]
        for a in np.radians(np.linspace(a0,a1,m)):
            q=nf*math.cos(a)+w*math.sin(a); h=B.ray_cast(Vector(p+q*3.0),Vector(-q),4.5)[0]
            if h is not None: r.append(h[:])
        return np.array(r)
    for fi,f in enumerate(FN+('thumb',)):
        j=[J(f'{f}_0{i}') for i in(1,2,3)]; ds=[j[1]-j[0],j[2]-j[1]]; L3=np.linalg.norm(ds[1])*(.92 if f!='thumb' else 1.0); d3=ds[1]/np.linalg.norm(ds[1]); bn=nr if f!='thumb' else np.array([.25*s,-.55,.65])/np.linalg.norm([.25,.55,.65])
        for q,(p,d) in enumerate(((j[1],ds[0]/np.linalg.norm(ds[0])+d3),(j[2],d3),(j[0],ds[0]))):
            d=d/np.linalg.norm(d); nf=bn-d*(bn@d); nf/=np.linalg.norm(nf)
            if q<2:
                for i,off in enumerate((-.22,.02,.25)):
                    r=ring(p+d*off,d,nf,-42,42)
                    if len(r)>4: S.add(r,.05,.018 if q==0 else .012,ridge=.4,wob=.02,seed=fi*7+i+q*31)
                r=ring(p,d,-nf,-60,60)
                if len(r)>4: S.add(r,.06,.028,ridge=.35,wob=.02,seed=fi*9+q)
            kn=np.maximum(kn,ss(1.25,.3,np.linalg.norm(co-(p+nf*.8),axis=1)))
        nf=bn-d3*(bn@d3); nf/=np.linalg.norm(nf); w=np.cross(d3,nf); c=j[2]+d3*L3*.66; q=co-c; u,v_,h=q@d3,q@w,q@nf; hw=(.50 if f!='pinky' else .42) if f!='thumb' else .60; nail=np.maximum(nail,ss(1.12,.98,np.sqrt((np.maximum(abs(u)-.15,0)/.46)**2+(v_/hw)**2))*(no@nf>.35)*(h>0))
    w3=worley(co,6.5,5); h=(S.h+noise(co,.8,2,seed=3)*.012-.005*np.exp(-(w3/.25)**2))*(1-nail)+nail*.022-ss(.02,.5,nail)*ss(.98,.5,nail)*.022; setco(me,co+no*h[:,None])
    n1=noise(co,.4,3,seed=11); n2=noise(co,1.1,3,seed=12); col=np.tile(SKIN*np.array([.98,.96,.95]),(n,1))*(1+.05*n1+.05*n2)[:,None]
    def mix(m,c,k):
        nonlocal col; a=(np.clip(m,0,1)*k)[:,None]; col=col*(1-a)+np.asarray(c)*a
    tipm=np.zeros(n)
    for f in FN+('thumb',): t=J(f'{f}_03'); tipm=np.maximum(tipm,ss(2.6,.6,np.linalg.norm(co-(t+(t-J(f'{f}_02'))*.75),axis=1)))
    mix(kn,(.52,.235,.185),.36); mix(tipm,(.54,.245,.20),.34); mix(np.clip(-(no@nr),0,1),(.55,.285,.225),.35); cav=np.clip(blur(h,e,n,10)-h,0,.04)/.04; mix(np.maximum(cav*.7,S.dark*.45),(.38,.17,.13),.45); mix(nail,(.565,.335,.285),.75)
    wx=ss(.30,.12,worley(co,1.8,77))*ss(.05,.3,noise(co,.9,2,seed=78))*(tipm>.35); 
    if sd=='r': mix(wx,(.62,.20,.045),.45)          # a trace of orange crayon on the drawing hand
    attr(me,'Col',np.clip(col,.012,.8)); attr(me,'Rough',np.clip(.52+.06*n2-.20*nail,.26,.8)); attr(me,'Pore',np.full(n,.6)); D.objects.remove(lo,do_unlink=True); return o
