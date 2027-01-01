# detail.py in.npz out.npz : plates, scales, tight skin, veins + colours, roughness, glow on the voxel body
import sys,time; t0=time.time()
from body import *
from scipy.spatial import cKDTree
from rast import vnormals
def tick(s): print(f'[{time.time()-t0:5.1f}] {s}',flush=True)
z=np.load(sys.argv[1]); V=z['v'].astype(float); F=z['f']; n=len(V); N=vnormals(V,F).astype(float); m=build(); PK=m.pack()
TEN=tent_curves(); tags=['trunk','tail','ridge','head','horn','eye','claw','arm_l','arm_r','leg_l','leg_r']+['ten_'+k for k in TEN]; ti=np.array([tags.index(t) if t in tags else -1 for t in m.tag],np.int32); ND=nearest(*PK,V,ti,len(tags)); nd=lambda t:ND[:,tags.index(t)]
big=['trunk','tail','head','arm_l','arm_r','leg_l','leg_r']+['ten_'+k for k in TEN]; part=np.argmin(np.stack([nd(t) for t in big],1),1); is_=lambda t:part==big.index(t); ten=part>=7; tick('fields')
claw=ss(.5,.1,nd('claw')); horn=np.maximum(ss(.7,.1,nd('horn')),ss(.55,.05,nd('ridge'))*(nd('ridge')<np.minimum(nd('trunk'),nd('tail'))+.2)*1.); eye=(nd('eye')<.35)&is_('head')
# flow direction and the "outside" (armoured side) of every part
fd=np.zeros((n,3)); out=np.zeros(n); tt=np.zeros(n); ang=np.zeros(n); Jv=lambda k:np.array(J[k],float)
def along(sel,pts):
    q=V[sel]; best=np.full(len(sel),1e9); a_=np.zeros(len(sel)); D=np.zeros((len(sel),3)); C=np.zeros((len(sel),3)); acc=0
    for a,b in zip(pts[:-1],pts[1:]):
        d=b-a; l=np.linalg.norm(d); d=d/l; t=np.clip((q-a)@d,0,l); p=a+t[:,None]*d; e=np.linalg.norm(q-p,axis=1); u=e<best; best[u]=e[u]; a_[u]=acc+t[u]; D[u]=d; C[u]=p[u]; acc+=l
    fd[sel]=D; tt[sel]=a_/acc; return a_,acc,C
s=np.where(is_('trunk')|is_('head'))[0]; along(s,[Jv(k) for k in('pelvis','spine_01','spine_02','spine_03','spine_04','neck_01','neck_02','neck_03','head','head_end')]); 
dor=np.zeros((n,3)); u=np.cross(np.tile([1.,0,0],(len(s),1)),fd[s]); u*=np.sign(u@np.array([0,.6,.8]))[:,None]; dor[s]=u
s=np.where(is_('tail'))[0]; along(s,[Jv('pelvis')]+[Jv('tail_0%d'%i) for i in range(1,8)]+[Jv('tail_end')]); dor[s]=np.array([0,.45,.9])
for S_ in('l','r'):
    sg=1 if S_=='l' else -1
    s=np.where(is_('arm_'+S_))[0]; along(s,[Jv(k+'_'+S_) for k in('clavicle','upperarm','lowerarm','hand','hand_end')]); dor[s]=np.array([sg*.75,.62,.25])
    s=np.where(is_('leg_'+S_))[0]; along(s,[Jv(k+'_'+S_) for k in('thigh','calf','foot','toe','toe_end')]); dor[s]=np.array([sg*.62,-.62,.45])
seg=np.zeros(n)
for k,(q,r,L) in TEN.items():
    s=np.where(is_('ten_'+k))[0]; a_,acc,C=along(s,list(q)); T=np.gradient(q,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; K=np.gradient(T,axis=0); K/=np.maximum(np.linalg.norm(K,axis=1)[:,None],1e-6)
    from scipy.ndimage import gaussian_filter1d
    K=gaussian_filter1d(K,3,axis=0); i=np.clip(a_/acc*(len(q)-1),0,len(q)-1.001); j=i.astype(int); f=(i-j)[:,None]; d=-(K[j]*(1-f)+K[j+1]*f); d-=(d*fd[s]).sum(1)[:,None]*fd[s]; d/=np.maximum(np.linalg.norm(d,axis=1)[:,None],1e-6); dor[s]=d; seg[s]=np.interp(a_/acc,np.linspace(0,1,len(r)),np.cumsum(1/np.maximum(r,1.1))*L/len(r))      # ring counter: ring length follows the thickness
dor/=np.maximum(np.linalg.norm(dor,axis=1)[:,None],1e-6); od=(N*dor).sum(1)
fd-=(fd*N).sum(1)[:,None]*N; fd/=np.maximum(np.linalg.norm(fd,axis=1)[:,None],1e-3); xd=np.cross(N,fd); tick('directions')
nz=fbm(V,.05,4,5); nb_=fbm(V,.16,4,6); nf=fbm(V,.8,3,7)
P_h=(V-headX()[:3,3])@headX()[:3,:3]; hd=is_('head')*1.; hy=np.where(is_('head'),P_h[:,1],99)
# armour 0..1: hard plates outside, bare tight skin inside, on the belly and on the face
arm=np.where(ten,ss(-.30,.25,od+.12*nb_),ss(-.05,.55,od+.22*nz)); facez=np.where(is_('head'),ss(-6,12,P_h[:,2]*1.0+.42*(P_h[:,1]+44)*1.0+4*nb_),1.); arm=np.where(is_('head'),np.minimum(ss(-.1,.5,N@headX()[:3,2]+.25*nb_),facez),arm)
eyeD=np.min([np.linalg.norm(P_h-np.array([sx*14.0,-46.5,2.9]),axis=1) for sx in(1,-1)],0); arm=np.where(is_('head'),np.maximum(arm*ss(5,9,eyeD),0),arm)
chest=is_('trunk')*ss(.25,.7,-N[:,1]+.25*nb_)*ss(226,252,V[:,2]+10*nz)*ss(38,14,np.abs(V[:,0])+6*nb_)*ss(-10,-20,V[:,1])*.9; arm=np.maximum(arm,chest); shl=np.maximum(is_('arm_l'),is_('arm_r'))*ss(222,236,V[:,2]+6*nz)*ss(-.45,.0,od); arm=np.maximum(arm,shl)
hand=np.zeros(n)
for S_ in('l','r'): hand=np.maximum(hand,is_('arm_'+S_)*ss(150,136,V[:,2])); hand=np.maximum(hand,is_('leg_'+S_)*ss(24,12,V[:,2]))
arm=arm*(1-.45*hand)
# ---- scales
r=np.where(ten,np.interp(tt,[0,.5,1],[4.2,2.6,1.3]),np.where(is_('trunk'),5.2,np.where(is_('head'),3.0,np.where(is_('tail'),np.interp(tt,[0,1],[4.8,1.9]),4.0)))); r=np.where(is_('head'),r*(.55+.45*ss(6,18,eyeD)),r); r=r*(1-.55*hand); r=r*(.62+.38*arm)*(1+.22*fbm(V,.05,2,61)); r=np.maximum(r,1.2)
rng=np.random.default_rng(5); cand=rng.permutation(n)[:min(n,220000)]; T=cKDTree(V[cand]); alive=np.ones(len(cand),bool); keep=[]; rc=r[cand]*.92
for i in range(len(cand)):
    if alive[i]: keep.append(i); alive[T.query_ball_point(V[cand[i]],rc[i])]=False
S=cand[np.array(keep)]; TS=cKDTree(V[S]); W=V+np.stack([fbm(V,.35,2,71),fbm(V,.35,2,72),fbm(V,.35,2,73)],1)*r[:,None]*.16; _,I=TS.query(W,k=9,workers=4); dl=W[:,None]-V[S[I]]; al=(dl*fd[:,None]).sum(-1); ac=(dl*xd[:,None]).sum(-1); dn=(dl*N[:,None]).sum(-1); d=((np.abs(al)/1.3)**3+np.abs(ac)**3+np.abs(dn*1.2)**3)**(1/3)/r[S[I]]; o=np.argsort(d,1)[:,:2]; ra=np.arange(n); e=d[ra,o[:,1]]-d[ra,o[:,0]]; cid=I[ra,o[:,0]]; al=al[ra,o[:,0]]; ac=ac[ra,o[:,0]]; cr=rng.random((len(S),3)); c0,c1,c2=[cr[cid,i] for i in range(3)]; tick(f'{len(S)} scales')
on=ss(.42,.52,arm[S][cid]+.62*(c1-.5)); arm=np.where(ten,arm,on*ss(.05,.3,arm)); sk=None
dome=ss(.02,.20,e)**.7; keel=np.exp(-(ac/(r*.20))**2)*ss(1.1,.1,np.abs(al)/r)*r*.12
hs=(dome*r*(.085+.10*c0)+keel*dome+.10*al*dome)*arm-.30*(1-dome)*arm
# ---- tentacles: overlapping rings on the outside, two rows of soft pads inside
g=seg*2.1; fr=g-np.floor(g); ring=ten*arm; hs=np.where(ten,hs*.40+ring*(.62*(1-fr)**1.6-.25)*np.clip(r/2.6,.35,1.5),hs)
side_=(N*np.cross(fd,dor)).sum(1); rr=np.where(ten,np.interp(tt,[0,1],[9,1.2]),1); pad=ten*(1-arm)*np.exp(-((np.abs(side_)-.42)/.24)**2)*np.exp(-((g*1.0-np.floor(g*1.0)-.5)/.24)**2)*ss(.12,.25,tt); hs+=pad*np.clip(rr*.13,.12,1.0)
# ---- tight skin: fine wrinkles across the pull, sinews, veins
sk=(1-arm)*(1-horn)*(1-claw)*(1-eye); pl=(V*fd).sum(1); wr=np.abs(np.sin(math.pi*(pl/3.4+1.2*fbm(V,.07,2,81)+.3*fbm(V,.25,2,82))))**.6; hsk=sk*(.26*(wr-.7)*(~ten)*(~is_('head'))+.22*nb_+.10*nf)
# face: skin pulled over the closed jaw in shallow upright folds, no opening anywhere
face=is_('head')*ss(4,-6,P_h[:,2])*ss(-20,-34,P_h[:,1]); fold=np.sin(2*math.pi*((P_h[:,1]*.9-np.abs(P_h[:,0])*.7)/5.2+.55*fbm(P_h*np.array([1,1,.35]),.10,2,84))); hsk+=face*(.30*fold*np.exp(-((P_h[:,2]+11.5)/7.5)**2)+.10*fbm(P_h*np.array([1.6,1.6,.35]),.5,3,85))
v1=1-np.abs(fbm(V*np.array([1,1,.55]),.085,3,91))/.035; v2=1-np.abs(fbm(V*np.array([1,1,.6]),.19,2,92))/.05; vein=np.clip(np.maximum(v1,.7*v2),0,1)**.8*sk*ss(-.25,.2,nz+.25*hd+.1); hsk+=.24*vein
H=(hs+hsk)*(1-claw)*(1-horn)*(1-eye)+horn*(.22*fbm(V*np.array([1,.5,.5]),.9,3,37,ridge=True))
# bullet marks: small chips and flattened lead on the plates of the front and the shoulders
SC=np.zeros(n); LP=np.zeros(n); CE=np.zeros(n); rs=np.random.default_rng(12)
def slash(P2,pts,w,mask,dep=1.):     # one cut: a groove, swollen edges, thin at both ends
    global SC,LP,CE
    pts=np.array(pts,float); best=np.full(n,1e9); par=np.zeros(n); acc=0; q=P2+np.stack([fbm(V,.11,2,int(rs.integers(900))),fbm(V,.11,2,int(rs.integers(900)))],1)*w*.9
    for a,b in zip(pts[:-1],pts[1:]):
        d=b-a; l=np.linalg.norm(d); d/=l; t=np.clip((q-a)@d,0,l); e_=np.linalg.norm(q-a-t[:,None]*d,axis=1); u=e_<best; best[u]=e_[u]; par[u]=acc+t[u]; acc+=l
    wt=w*np.sqrt(np.clip(np.sin(np.pi*np.clip(par/acc,.004,.996)),.02,1)); x=best/wt; SC=np.maximum(SC,ss(1.05,.45,x)*mask*dep); CE=np.maximum(CE,ss(.42,.05,x)*mask*dep); LP=np.maximum(LP,np.exp(-((x-1.3)/.38)**2)*mask*dep)
xz=V[:,[0,2]]; yz=V[:,[1,2]]; fr_=is_('trunk')*ss(.05,-.25,N[:,1])*(V[:,1]<12); rt_=ss(.0,-.3,N[:,0])*(V[:,0]<0)
slash(xz,[(33,266),(14,246),(-6,224),(-25,196)],3.0,fr_)                                        # one long clean cut over the chest, like from a sword
slash(xz,[(-6,262),(-20,250),(-31,234)],1.7,fr_); slash(xz,[(12,214),(2,196),(-3,180)],1.8,fr_)
for i in range(3): slash(yz,[(30-i*3,166-i*11),(8-i*2,156-i*11),(-16+i*3,134-i*9)],2.1-.25*i,is_('leg_r')*rt_); slash(yz,[(-20+i*11,256-i*3),(-6+i*11,232-i*3),(4+i*10,206-i*3)],2.0,is_('trunk')*rt_)      # claws of something as big as itself
slash(yz,[(-6,268),(6,250),(10,232)],2.0,is_('arm_r')*rt_); slash(yz,[(14,96),(-2,84),(-14,70)],1.7,is_('leg_r')*rt_); slash(yz,[(70,156),(84,140),(100,118)],2.0,is_('tail')*rt_); slash(yz,[(150,96),(160,86),(172,72)],1.6,is_('tail')*rt_)
hr=is_('head')*(P_h[:,0]<-2)*ss(.15,-.15,N@headX()[:3,0]); slash(P_h[:,[1,2]],[(-26,21),(-38,12),(-49,1),(-57,-9),(-61,-17)],1.55,hr*(~eye)); slash(P_h[:,[1,2]],[(-58,8),(-66,1),(-70,-9)],.9,hr)
xl=is_('head')*ss(.1,.5,N@headX()[:3,2]); slash(P_h[:,:2],[(9,-20),(2,-36),(-3,-50)],1.2,xl)
sl=np.stack([V[:,0]+V[:,1]*.4,V[:,2]+V[:,1]*.3],1)
for k,at_ in(('A_l',.22),('A_l',.47),('B_r',.30),('B_r',.55),('C_l',.35),('C_r',.4),('B_l',.4),('A_r',.45),('D_l',.4)):
    g_=is_('ten_'+k); q,r_,L_=TEN[k]; p=q[int(at_*(len(q)-1))]; rad_=r_[int(at_*(len(q)-1))]; loc=np.stack([(V-p)@np.array([.2,-.98,.0]),0*V[:,0]],1); T_=q[int(at_*(len(q)-1))+1]-p; T_/=np.linalg.norm(T_); A_=(V-p)@T_; cr_=np.cross(T_,[0,-1.,.2]); cr_/=max(np.linalg.norm(cr_),1e-6); B_=(V-p)@cr_
    slash(np.stack([A_,B_],1),[(-rad_*1.1,-rad_*1.3),(0,0),(rad_*1.2,rad_*1.3)],max(.9,rad_*.24),g_*(np.linalg.norm(V-p,axis=1)<rad_*2.6))
# bullets that did nothing: small dents with flattened lead
BP=np.zeros(n); BR=np.zeros(n); fz=np.where((arm>.55)&(N[:,1]<-.3)&(V[:,2]>40)&(eyeD>8)&(horn<.3)&(claw<.1))[0]; bz=np.where((arm>.6)&(N[:,1]>-.1)&(V[:,2]>80)&(horn<.3))[0]; hits=np.r_[rs.choice(fz,85,replace=False),rs.choice(bz,45,replace=False)]; hs_=rs.uniform(1.05,1.75,len(hits)); dh,ih=cKDTree(V[hits]).query(V,distance_upper_bound=5); ok=np.isfinite(dh); x=np.full(n,9.); x[ok]=dh[ok]/hs_[ih[ok]]; BP=ss(1.,.35,x); BR=np.exp(-((x-1.25)/.32)**2)
H=H*(1-.8*np.maximum(SC,BP))-1.05*SC-.55*CE+.50*LP*(1-SC)-.65*BP+.26*BR
H=np.clip(H,-2.0,1.9); Vd=V+N*H[:,None]; Nd=vnormals(Vd,F); tick(f'height {H.min():.2f}..{H.max():.2f}')
# ================ colour
def Lc(h): h=np.array([int(h[i:i+2],16)/255 for i in(0,2,4)]); return np.where(h<.04045,h/12.92,((h+.055)/1.055)**2.4)
def mix(a,b,t): return a*(1-t[:,None])+b*t[:,None]
one=lambda h:np.tile(Lc(h),(n,1)); inv=1-dome
Pl=mix(one('24262b'),one('33343a'),ss(.2,.9,c0+.3*nb_)); Pl=mix(Pl,one('15161a'),ss(0,.5,-nz+.6*(c1-.5))*.8); Pl=mix(Pl,one('2b2a22'),ss(.05,.5,fbm(V,.06,3,113))*.6); Pl=mix(Pl,one('77736a'),ss(.55,1,dome)*ss(.05,.6,nf+.5*(c2-.45))*.30); Pl=mix(Pl,one('0b0b0d'),inv*.8)
Sk=mix(one('7d7670'),one('5a5452'),ss(-.1,.5,nb_)); Sk=mix(Sk,one('948c81'),ss(.05,.5,nz)*.55); Sk=mix(Sk,one('6a4a49'),ss(.0,.5,fbm(V,.09,3,115))*.45); Sk=mix(Sk,one('2f2b38'),vein*.75); Sk=mix(Sk,one('4a4340'),(1-wr)*.45*(~ten)*(~is_('head'))); Sk=mix(Sk,one('5b4a48'),face*ss(.1,-.9,fold)*.45*np.exp(-((P_h[:,2]+11.5)/8)**2)); Sk=mix(Sk,one('7d5a55'),pad*.6)
edgeb=ss(.05,.5,arm)*(1-ss(.5,.95,arm)); C=mix(Sk,Pl,ss(.25,.75,arm+.25*(dome-.6))); C=mix(C,one('4b3733'),edgeb*.35)
C=mix(C,mix(one('1b1a1a'),one('6f675a'),ss(.0,.6,nf+.4*nb_)*.7),horn); C=mix(C,mix(one('121111'),one('4d463c'),ss(.1,.7,nf)*.5),claw)
dust=ss(.15,.75,N[:,2])*ss(-.1,.4,nb_)*.22+ss(70,0,V[:,2])*.30*ss(-.2,.4,nb_); C=mix(C,one('5f5a51'),np.clip(dust,0,1)*(1-eye))       # city dust and ash
C=mix(C,one('140f10'),is_('head')*ss(6.4,3.6,eyeD)*.85)
tis=mix(one('a08379'),one('8d8880'),ss(.4,.8,arm)); C=mix(C,one('5a413c'),LP*.45*(1-eye)); C=mix(C,tis,SC*.82); C=mix(C,one('3b1514'),CE*.85); C=mix(C,one('0c0c0d'),BR*.55); C=mix(C,one('9a9b9c'),ss(.75,.2,x)*.8)
wet=ss(.0,.45,fbm(V*np.array([1,1,.35]),.07,4,111)); R=np.where(arm>.5,.46,.52)+.10*nf-.15*wet; R=R*(1-horn)+horn*.42; R=R*(1-claw)+claw*.3; R=R+.25*np.clip(dust,0,1); R=R-.12*CE-.14*ss(.75,.2,x); C*=(1-.22*wet)[:,None]
E=np.zeros(n)
for sx in(1,-1):
    c=np.array([sx*11.6,-44.6,2.9]); ax=np.array([sx*.70,-.71,-.03]); ax/=np.linalg.norm(ax); q=P_h-c; k=eye&(np.sign(P_h[:,0])==sx); u=q[k]/np.maximum(np.linalg.norm(q[k],axis=1)[:,None],1e-6); up=np.array([0,0,1.])-ax*ax[2]; up/=np.linalg.norm(up); rt=np.cross(ax,up); a_=u@rt; b_=u@up; rad=np.sqrt(a_*a_+b_*b_); slit=ss(.13,.07,np.abs(a_)/np.sqrt(np.clip(1-(b_/.6)**2,.02,1)))
    E[k]=ss(.80,.30,rad)*(1-slit*.96)*(.55+.45*(.5+.5*np.sin(np.arctan2(b_,a_)*19)))+.02; C[k]=Lc('2a0504')
R[eye]=.10
np.savez(sys.argv[2],v=Vd.astype(np.float32),f=F,c=np.clip(np.c_[C,np.clip(R,.08,.95)],.002,.95).astype(np.float32),e=E.astype(np.float32),sk=sk.astype(np.float32)); tick('saved')
