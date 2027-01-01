# body2.py out.npz (made by mk2.py) : the commander's second outfit as meshes (distance fields -> marching cubes). -Y forward, +X her left, cm, the mannequin's standing pose
import sys,os,time; t0=time.time(); HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE+'/..'); SC=float(os.environ.get('SC',1)); from design import *; from design import _B; from skimage.measure import marching_cubes; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; import numba as nb
B=lambda n:_B[n]; I_=lambda R:PI([r[0] for r in R],np.array([r[1:] for r in R],float),axis=0)
def solid(m,rows,yc,k=.4,n=2.25,nf=2.1,off=0.,z0=None,z1=None,tag=None):      # rows: z, front, back, half width -> a body of these cross cuts
    I=I_(rows); z0=z0 or rows[0][0]; z1=z1 or rows[-1][0]; a,b=vec(0,yc,z0),vec(0,yc,z1); t=np.linspace(0,1,14); return part(m,a,b,F,[(q,*(np.maximum(I(z0+(z1-z0)*q)+off,.4))) for q in t],k=k,n=n,nf=nf,tag=tag)
COAT=[(26,27,31,35.5),(48,25.5,28.5,34),(70,24,25.5,32.5),(94,22,21.5,31),(116,19.5,17.4,29.4),(130,17.4,15.2,27.6),(140,15.4,14.4,26.0),(146,13.4,13.5,24.2),(149.6,11.6,12.2,20.6),(152,9.8,10.8,15.6),(154,8.4,9.4,10.8)]
SUIT=[(85,13.9,13.4,18.2),(95,12.9,12.8,17.0),(105,9.8,9.1,12.3),(116,11.3,9.9,13.4),(126,14.2,10.9,15.1),(140,11.4,11.3,15.2),(148,8.6,10.1,12.2),(152,6.6,8.0,7.4)]
YC=.6; IC,IS=I_(COAT),I_(SUIT); ZT=154.0
def norm_angle(P,I,lo,hi):      # angle round the body, 0 = front, + = her left, in the stretched cross cut; and the radius there
    z=np.clip(P[:,2],lo,hi); f,b,w=I(z).T; y=P[:,1]-YC; ry=np.where(y<0,f,b); return np.degrees(np.arctan2(P[:,0]/w,-y/ry)),np.sqrt((P[:,0])**2+y**2)
AL=PI(*zip(*[(26,60),(60,64),(90,67),(106,65),(124,55),(140,39),(148,31),(156,36)])); AR=PI(*zip(*[(26,66),(60,70),(90,72),(106,68),(124,57),(140,40),(148,31),(156,36)]))
def edge(P): a,r=norm_angle(P,IC,26,ZT); z=np.clip(P[:,2],26,156); A=np.where(a>0,AL(z),AR(z)); return a,A,r
def poly(u,v,pts):      # signed distance to a polygon in a plane, < 0 inside
    p=np.array(pts,float); q=np.roll(p,-1,0); d=np.full(len(u),1e9); s=np.ones(len(u))
    for (ax,ay),(bx,by) in zip(p,q):
        ex,ey=bx-ax,by-ay; wx,wy=u-ax,v-ay; t=np.clip((wx*ex+wy*ey)/(ex*ex+ey*ey),0,1); d=np.minimum(d,(wx-ex*t)**2+(wy-ey*t)**2); c1=v>=ay; c2=v<by; c3=ex*wy>ey*wx; f=(c1&c2&c3)|(~c1&~c2&~c3); s=np.where(f,-s,s)
    return s*np.sqrt(d)
def armc(P,mode=None):       # along the sleeve (cm from the shoulder), angle round it (0 = inside of the elbow)
    s=np.where(P[:,0]>0,1.,-1.); q=P*np.stack([s,np.ones(len(P)),np.ones(len(P))],1); sh,el,wr=B('upperarm_l'),B('lowerarm_l'),B('hand_l'); u,f=un(el-sh),un(wr-el); L1,L2=np.linalg.norm(el-sh),np.linalg.norm(wr-el); t1=(q-sh)@u; t2=(q-el)@f; lower=((q-el)@un(u+f))>0 if mode is None else np.full(len(P),bool(mode)); l=np.where(lower,L1+t2,t1); c=np.where(lower[:,None],el+t2[:,None]*f,sh+t1[:,None]*u); d=q-c; ins=un(f-u*(f@u)); sd=np.cross(u,ins); i2=un(ins-f*(ins@f)); ax=np.where(lower[:,None],i2,ins); r=np.linalg.norm(d,axis=1); return l,np.arctan2((d*sd).sum(1),(d*ax).sum(1)),r,L1,L2,s
def armbis(P): q=P*np.stack([np.where(P[:,0]>0,1.,-1.),np.ones(len(P)),np.ones(len(P))],1); sh,el,wr=B('upperarm_l'),B('lowerarm_l'),B('hand_l'); return ss(-4.5,4.5,(q-el)@un(un(el-sh)+un(wr-el)))
def arm_w(P): l,a,r,L1,L2,s=armc(P); return ss(-1,7,l)*ss(12.,9.,r)
def coat_folds(P):
    x,y,z=P.T; a=np.arctan2(x,-(y-YC)); t=np.clip((142-z)/114,0,1); f=ss(.03,.85,t)*(1.55*np.sin(a*6+.9*np.sin(a*2.6+1)+.9*t)+.95*np.sin(a*10.5+2-1.5*t)+.35*np.sin(a*19+3*t)); return f*(.45+.75*t)+.22*fbm(P,.09,3,5)+.25*ss(150,140,z)*ss(118,130,z)*np.sin(np.abs(a)*7+z*.35)
def arm_folds(P):
    def gg(l,b,L1,L2,s):
        ib=.5+.5*np.cos(b); e=np.exp(-((l-L1)/7.5)**2); g=e*(.25+.75*ib)*(.55*np.sin(l*.95+1.1*np.cos(b)+s*.7+.9*np.sin(b*2+1)))+.26*e*np.sin(l*1.9+2*np.sin(b)+1)*ib; return g+.26*ss(L1+3,L1+10,l)*np.sin(l*.8+1.8*np.sin(b+.6*s)+.5)+.24*ss(L1-3,8,l)*ss(1,6,l)*np.sin(l*.6+2.2*np.sin(b+1+s*.4))
    (l1,b1,_,L1,L2,s),(l2,b2,_,_,_,_),t=armc(P,0),armc(P,1),armbis(P); return gg(l1,b1,L1,L2,s)*(1-t)+gg(l2,b2,L1,L2,s)*t+.14*fbm(P,.16,3,9)
def coat_model():
    m=Model(); m.cur='coat'; solid(m,COAT,YC,k=.5,z0=22,z1=ZT); return m
CUFF=lambda P:(lambda l,a,r,L1,L2,s:np.where((r<11)&(l>L1),l-(L1+L2-1.2),-50.))(*armc(P))      # > 0 beyond the end of the sleeve
def field(m,lo,hi,h,B_=12): n=tuple(int(v) for v in np.ceil((vec(*hi)-vec(*lo))/h)+1); return grid(*m.pack(),vec(*lo),h,n,B_),n
def pts(ix,lo,h): return np.stack(ix,1)*h+vec(*lo)
def dist_(m,q): K=m.pack(); return _d(K[0],K[3],K[4],K[5],q.astype(float),np.arange(len(m.tag)))
@nb.njit(parallel=True,fastmath=True)
def _d(T,M,P,L,p,ids):
    from_=np.full(len(p),1e2)
    for i in nb.prange(len(p)):
        for q in ids:
            d=prim(T[q],M[q],P[q],L,p[i,0],p[i,1],p[i,2])
            if d<from_[i]: from_[i]=d
    return from_
from sdf import prim
VV,FF,PP,AX=[],[],[],[]; k0=0
def out(G,lo,h,pid,aux=None,smooth=6,minv=120):
    global k0
    G[[0,-1]]=5; G[:,[0,-1]]=5; G[:,:,[0,-1]]=5; v,f,_,_=marching_cubes(G,0.0,spacing=(h,h,h)); v=v+vec(*lo); g=coo_matrix((np.ones(len(f)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),shape=(len(v),)*2); k,l=connected_components(g,directed=False); cnt=np.bincount(l); keep=(cnt>minv/SC**2)[l]; ix=np.cumsum(keep)-1; f=ix[f[keep[f[:,0]]]]; v=v[keep]; ax=aux(v) if aux else np.full(len(v),9.)
    if smooth:
        g=coo_matrix((np.ones(len(f)*6),(np.r_[f[:,0],f[:,1],f[:,2],f[:,1],f[:,2],f[:,0]],np.r_[f[:,1],f[:,2],f[:,0],f[:,0],f[:,1],f[:,2]])),shape=(len(v),)*2).tocsr(); dg=np.asarray(g.sum(1)).ravel()[:,None]
        for it in range(smooth): v=v+(.5 if it%2==0 else -.52)*(g@v/dg-v)
    print(f'[{time.time()-t0:.1f}] part {pid} pieces {sorted(cnt)[::-1][:5]} verts {len(v)} box {v.min(0).round()} {v.max(0).round()}',flush=True); VV.append(v); FF.append(f+k0); PP.append(np.full(len(v),pid)); AX.append(np.asarray(ax,np.float32)); k0+=len(v)
def band(G,w): return np.nonzero(np.abs(G)<w)
TH=.55
# ---- 0: the coat, 1: its lapels, collar, straps
lo,hi,h=(-42,-32,24),(42,36,158),.36*SC; G,n=field(coat_model(),lo,hi,h,32); ix=band(G,5.2); P=pts(ix,lo,h); d=G[ix]-coat_folds(P); G[ix]=d
def coat_cut(P):
    a,A,r=edge(P); op=(A-np.abs(a))*np.radians(1)*r; op=np.where(P[:,1]>YC+6,-50,op); vent=np.where((P[:,1]>YC)&(P[:,2]<78),(np.abs(a)-180+2.2+4.5*ss(78,30,P[:,2]))*np.radians(1)*r,-50); hem=28+.7*np.sin(np.radians(a)*3+1)-P[:,2]; return op,vent,hem,np.full(len(P),-50.),np.minimum(P[:,2]-149.6,10.0-np.hypot(P[:,0],(P[:,1]-1.4)*.98))
c=np.max(coat_cut(P),0); S_=np.maximum(np.maximum(d,-(d+TH)),c); H=np.where(G>0,5.,5.).astype(np.float32); H[ix]=S_; H[(np.abs(G)>=5.2)]=5
def coat_aux(v): q=np.array(coat_cut(v)); return -q[:4].max(0)
out(H,lo,h,0,coat_aux,smooth=18)
LAP=[(-.6,104),(7.6,134.5),(4.4,137.0),(6.6,145.6),(3.2,151.5),(-.6,153)]
def lap2(P): a,A,r=edge(P); u=(np.abs(a)-A)*.40; return np.where((P[:,1]<YC+1)&(P[:,2]>90),poly(u,P[:,2],LAP),9.)
l2=lap2(P); H=np.full(G.shape,5,np.float32); H[ix]=np.maximum(np.maximum(d-.95-.35*ss(0,-2.4,l2),-(d-.12)),l2); out(H,lo,h,1,lambda v:-lap2(v),smooth=18)
del H
SLV={}
def slv_part(m,s,off=0.,z0=0.,z1=1.):
    A_,B_,C_=vec(s*20.6,2.4,146.0),vec(s*30.6,5.6,112),vec(s*34.0,8.6,83.5); SLV[s]=(A_,B_,C_); fr=vec(s*.10,-1,0)
    part(m,A_,B_+un(B_-A_)*1.5,fr,[(0,2.6+off,2.6+off,1.6+off),(.16,5.0+off,5.0+off,2.7+off),(.40,5.9+off,5.7+off,3.4+off),(1,5.2+off,5.2+off,3.2+off)],k=2.2,n=2.1); part(m,B_,C_+un(C_-B_)*4,fr,[(0,5.2+off,5.2+off,3.2+off),(.6,5.4+off,5.2+off,3.3+off),(1,6.0+off,5.8+off,3.7+off)],k=2.2,n=2.1)
def slv_l(P): s=np.where(P[:,0]>0,1.,-1.); q=P*np.stack([s,np.ones(len(P)),np.ones(len(P))],1); A_,B_,C_=SLV[1]; return (q-C_)@un(C_-B_)
for s in(1,-1):
    m=Model(); slv_part(m,s); lo,hi,h=((18,-9,76) if s>0 else (-44,-9,76)),((44,20,150) if s>0 else (-18,20,150)),.28*SC; G,n=field(m,lo,hi,h); ix=band(G,3); P=pts(ix,lo,h); l=slv_l(P); a=np.arctan2(P[:,0]-s*30,P[:,1]-5); wr_=.42*np.sin(P[:,2]*.42+1.6*np.sin(a+s)+s)*ss(82,96,P[:,2])*ss(140,124,P[:,2])+.30*np.exp(-((P[:,2]-112)/7)**2)*np.sin(P[:,2]*.95+2*np.cos(a))+.5*np.sin(a*3+P[:,2]*.05)*ss(144,130,P[:,2])*.5; d=G[ix]-wr_; H=np.full(G.shape,5,np.float32); H[ix]=np.maximum(np.maximum(d,-(d+.7)*ss(-9,-4,l)-5*ss(-4,-9,l)),l); out(H,lo,h,13,lambda v:-slv_l(v),smooth=10)
COL=[(146.5,8.6,10.4,11.0),(150,8.2,9.6,9.6),(154,8.6,9.8,9.6),(160.5,10.6,11.6,11.8)]; ICO=I_(COL); m=Model(); solid(m,COL,1.4,k=.2,n=2.1,nf=2.0); lo,hi,h=(-15,-13,146),(15,17,163),.26*SC; G,n=field(m,lo,hi,h); ix=band(G,3); P=pts(ix,lo,h); d=G[ix]-.25*fbm(P,.12,2,3)
def col_cut(P): z=np.clip(P[:,2],146.5,160.5); f,b,w=ICO(z).T; a=np.degrees(np.arctan2(P[:,0]/w,-(P[:,1]-1.4)/f)); A=np.interp(z,[146.5,151,160.5],[34,40,57]); return (A-np.abs(a))*np.radians(1)*9.5,P[:,2]-(160.2-1.6*ss(110,57,np.abs(a))+.3*np.sin(np.radians(a)*3)),147-P[:,2]
H=np.full(G.shape,5,np.float32); H[ix]=np.maximum(np.maximum(d,-(d+.6)),np.max(col_cut(P),0)); out(H,lo,h,2,lambda v:-np.array(col_cut(v))[:2].max(0),smooth=18)
# ---- 3: suit jacket, 4: its lapels, 5: shirt, 6: tie
def suit_model(off=0.):
    m=Model(); m.cur='suit'; solid(m,SUIT,YC,k=.5,off=off,z0=81,z1=152)
    for s in(1,-1): m.cone(vec(s*6,2.0,148.0),vec(s*16.0,2.2,143.6),2.8+off,3.6+off,k=5)
    return m
def suit_folds(P): x,y,z=P.T; a=np.arctan2(x,-(y-YC)); return .16*fbm(P,.12,3,15)+.20*np.exp(-((z-109)/6)**2)*np.sin(z*.9+3*np.cos(a*1.5)+1.5*np.sin(a*3))*ss(.35,.9,np.abs(a))+.30*ss(101,86,z)*np.sin(a*5+1.2)+.10*np.exp(-((z-113)/7)**2)*np.sin(np.abs(x)*1.1-z*.8)
VEE=[(0,113.2),(-3.0,122),(-6.0,134),(-6.6,147),(-6.6,156),(6.6,156),(6.6,147),(6.0,134),(3.0,122)]
lo,hi,h=(-23,-18,79),(23,18,156),.27*SC; G,n=field(suit_model(),lo,hi,h,32); ix=band(G,3.2); P=pts(ix,lo,h); d=G[ix]-suit_folds(P); G[ix]=d; Gsh=G.shape; LOS,HS=lo,h
def vest_top(P): x,y,z=P.T; return z-np.where(y<YC,119.6+.42*np.abs(x)-.55*np.maximum(np.abs(x)-9,0),123.4)
def suit_cut(P): x,y,z=P.T; ax_=np.abs(x); hem=np.where(y<YC,97.0-4.2*np.clip(1-np.abs(ax_-3.4)/np.where(ax_<3.4,3.4,7.0),0,1),97.0); return vest_top(P),np.where((y<YC)&(z<99.5),.02+(98.5-z)*.12-np.abs(x),-50),hem-z
H=np.full(G.shape,5,np.float32); H[ix]=np.maximum(np.maximum(d,-(d+1.4)),np.max(suit_cut(P),0)); out(H,lo,h,3,lambda v:-np.array(suit_cut(v)).max(0))
ix_,P_s,d_s=ix,P,d
def straps(P):       # two straps over the shoulders and one under each arm, 2.7 cm wide
    x,y,z=P.T; ax=np.abs(x); f=y<YC+1.0; c=np.where(f,np.interp(z,[118,132,148],[8.2,9.0,9.8]),np.interp(z,[118,135,150],[4.6,7.6,9.8])); w1=np.abs(ax-c)-1.35; w1=np.maximum(w1,117-z); w2=np.maximum(np.abs(z-np.where(f,131.5-.10*(ax-9),131.0))-1.15,np.where(f,9.0-ax,7.2-ax)); return np.minimum(w1,w2)
q=straps(P); H=np.full(G.shape,5,np.float32); dd=d+1.15; H[ix]=np.maximum(np.maximum(dd-.62,-(dd+.05)),np.maximum(q,-(vest_top(P)+3.0)*0-50)); H[ix]=np.where(P[:,2]>152,5,H[ix]); out(H,lo,h,16,lambda v:-straps(v),smooth=4)
sh=d+1.15; H=np.full(G.shape,5,np.float32); H=None
TIE=[(-1.05,148),(1.05,148),(1.55,142),(3.6,116),(3.6,108),(-3.6,108),(-3.6,116),(-1.55,142)]
def tie(P): return np.where(P[:,1]<YC,poly(P[:,0],P[:,2],TIE),9.)
ix,P,d=ix_,P_s,d_s; sh=d+1.15; G=np.full(Gsh,5,np.float32); q=tie(P); bul=.75*np.sqrt(np.clip(1-(P[:,0]/np.interp(P[:,2],[116,142,147],[4.2,2.0,1.7]))**2,0,1)); H=np.full(G.shape,5,np.float32); H[ix]=np.maximum(np.maximum(sh-.18-bul-.10*np.sin(P[:,0]*2.4+P[:,2]*.25)*ss(146,138,P[:,2]),-(sh+.2)),q); out(H,LOS,HS,6,smooth=14)
# the shirt: body and sleeves in one
def shirt_model():
    m=suit_model(-1.15)
    for s,q in((1,'l'),(-1,'r')): sh_,el,wr=B('upperarm_'+q),B('lowerarm_'+q),B('hand_'+q); m.cone(sh_+vec(-s*1.8,0,.2),el,5.15,4.35,k=4.5); m.cone(el,wr,4.35,3.75,k=2.6)
    return m
garter=lambda P:(lambda l,a,r,L1,L2,s:np.where((r<8)&(P[:,2]<148),np.abs(l-15.2)-1.15,9.))(*armc(P))
lo,hi,h=(-56,-18,92),(56,18,153),.30*SC; G,n=field(shirt_model(),lo,hi,h,24); ix=band(G,2.5); P=pts(ix,lo,h); w=arm_w(P); ga=garter(P); d=G[ix]-suit_folds(P)*(1-w)-arm_folds(P)*w*(1-ss(1.5,-.5,ga))-.22*np.sin(P[:,2]*.7+np.abs(P[:,0])*.9)*ss(113,121,P[:,2])*ss(136,126,P[:,2])*(1-w)+.10*0; G[ix]=np.maximum(d-.30*ss(.12,-.12,ga)+.22*np.exp(-((np.abs(ga+1.15)-1.9)/.6)**2)*(ga<3),np.maximum(np.maximum(P[:,2]-151,97-P[:,2]),(lambda q:np.where((q[2]<9)&(q[0]>q[3]),q[0]-(q[3]+q[4]-10.0),-50.))(armc(P)))); out(G,lo,h,5,lambda v:garter(v)+20,smooth=4)
# the gauntlets of her gloves: to the middle of the forearm, higher on the outside
def gau(P): l,a,r,L1,L2,s=armc(P); return (L1+L2-13.2-1.7*np.cos(a-math.pi))-l
m=Model()
for q in 'lr': el,wr=B('lowerarm_'+q),B('hand_'+q); f=un(wr-el); L2_=np.linalg.norm(wr-el); m.cone(el+f*(L2_-19),wr-f*3,5.55,3.85,k=1.); m.cone(wr-f*3,wr+f*2.2,3.85,3.55,k=1.)
lo,hi,h=(-60,-22,78),(60,8,118),.20*max(SC,.6)
for s in(1,-1):
    wr=B('hand_l')*(s,1,1); el=B('lowerarm_l')*(s,1,1); c0=np.minimum(wr,el)-8; c1=np.maximum(wr,el)+8; G,n=field(m,tuple(c0),tuple(c1),h); ix=band(G,1.5); P=pts(ix,tuple(c0),h); l,a,r,L1,L2,_=armc(P); g=gau(P); G[ix]=np.maximum(np.maximum(G[ix]-.12*np.sin(l*2.2+1.5*np.sin(a))*np.exp(-((l-L1-L2+1.5)/3)**2)-.14*ss(1.1,.9,np.abs(g+.9)),-(G[ix]+.5)),np.maximum(g,l-(L1+L2+1.8))); H=G; H[np.where(np.abs(G)>=1.5)]=np.where(G[np.where(np.abs(G)>=1.5)]<0,5,G[np.where(np.abs(G)>=1.5)]); out(H,tuple(c0),h,15,lambda v:-gau(v),smooth=6)
# knot of the tie and the shirt collar
m=Model(); a,b=vec(0,-7.95,145.2),vec(0,-7.0,149.9); part(m,a,b,F,[(0,1.15,-1.3,1.15),(.35,1.75,-1.3,1.65),(.8,1.75,-1.3,1.95),(1,1.2,-1.0,1.6)],k=.25,n=2.4); lo,hi,h=(-4,-12,144),(4,-3,153),.12*max(SC,.6); G,n=field(m,lo,hi,h); ix=band(G,1); P=pts(ix,lo,h); G[ix]-=.05*np.sin(P[:,0]*3.2-P[:,2]*1.2)+.03; out(G,lo,h,6,smooth=6,minv=900)
NECK=[(146.5,7.2,7.6,8.0),(149.5,6.55,6.9,6.9),(152,6.35,6.6,6.3),(155.2,6.45,6.7,6.2)]; NK=I_(NECK)
def ring(off0,off1,z0,z1,sl): m=Model(); I=NK; part(m,vec(0,1.0,z0),vec(0,.55+.0,z1),F,[(t,*(I(z0+(z1-z0)*t)+off0+(off1-off0)*t)) for t in np.linspace(0,1,8)],k=.1,n=2.05,nf=2.0); return m
lo,hi,h=(-12,-14,145),(12,12,157),.16*max(SC,.6); G,n=field(ring(.0,.0,147,155.2,0),lo,hi,h); G2,_=field(ring(2.0,.55,148.2,155.6,0),lo,hi,h); ix=np.nonzero(np.minimum(np.abs(G),np.abs(G2))<2.2); P=pts(ix,lo,h); g1,g2=G[ix],G2[ix]
def wing(P): x,y,z=P.T; ax=np.abs(x); bot=np.interp(ax,[.35,1.2,4.6,6.5],[152.2,149.4,146.9,148.5]); bot=np.where(y>YC-2,150.2,bot); return np.maximum(bot-z,np.where(y<0,.42+.30*np.maximum(153.8-z,0)*0-ax,-50))
stand=np.maximum(np.maximum(g1-.05,-(g1+.35)),np.maximum(P[:,2]-155.0,np.where(P[:,1]<0,-50.,-50))); fold_=np.maximum(np.maximum(g2,-(g2+.36)),np.maximum(wing(P),P[:,2]-155.3)); top=np.maximum(np.maximum(g2,-(g1+.35)),np.maximum(np.abs(P[:,2]-155.1)-.32,np.where(P[:,1]<0,.42-np.abs(P[:,0]),-50))); H=np.full(G.shape,5,np.float32); H[ix]=np.minimum(np.minimum(stand,fold_),top); out(H,lo,h,5,lambda v:-wing(v),smooth=4)
# ---- 7: trousers
m=Model(); m.cur='trousers'
for s,q in((1,'l'),(-1,'r')):
    hp,kn,an=B('thigh_'+q),B('calf_'+q),B('foot_'+q); fr=vec(s*.10,-1,0); u=un(kn-hp); part(m,hp+u*-2+vec(-s*1.2,.6,0),kn+u*1.5,fr,[(0,6.7,10.3,8.1),(.2,7.6,10.1,8.3),(.55,7.2,8.1,7.2),(1,6.3,6.4,6.0)],k=2.2,n=2.1,nf=1.85); f=un(an-kn); part(m,kn-f*1.5,an-f*-3.2,fr,[(0,6.3,6.4,6.0),(.22,5.2,6.1,4.9),(.6,4.6,5.2,4.4),(1,4.2,4.6,4.0)],k=1.6,n=2.1,nf=1.75)
part(m,vec(0,.2,82),vec(0,.2,103),F,[(0,8.2,10.2,14.6),(.4,9.8,11.9,16.0),(1,8.6,8.6,11.6)],k=3,n=2.2)
lo,hi,h=(-26,-16,3),(26,17,104),.32*SC; G,n=field(m,lo,hi,h); ix=band(G,2.5); P=pts(ix,lo,h); x,y,z=P.T; kx=np.abs(x)-np.interp(z,[8,50,93],[14.1,12.3,10]); a=np.arctan2(kx,-(y+1)); f=.34*np.exp(-((z-47)/5)**2)*np.sin(z*.62+1.6*np.sin(a+.4)+(x>0)*1.4)+.22*np.exp(-((z-84)/6)**2)*np.sin(np.abs(x)*.5-z*.6)*(y<0)+.30*np.exp(-(a/.07)**2)*ss(43,50,z)*ss(90,80,z)+.16*np.sin(a*3+z*.10+(x>0))*ss(92,80,z)+.04*fbm(P,.10,2,21); G[ix]=np.maximum(G[ix]-f,np.maximum((5.6+.12*(y+2))-z,-(G[ix]-f+2.2))); out(G,lo,h,7,lambda v:v[:,2]-(5.6+.12*(v[:,1]+2)))
# ---- 8: ankle boots with a low heel
m=Model(); m2=Model(); m.cur='boot'
for s,q in((1,'l'),(-1,'r')):
    an,bl=B('foot_'+q),B('ball_'+q); dr=un(vec((bl-an)[0],(bl-an)[1],0)); he=vec(an[0],an[1],0)-dr*6.2; X=X_(he,dr,(0,0,1)); m.X=X; L=27.0; m.loft([(0,7.2,-2.6,1.9,3.6),(1.4,10.8,-2.4,3.1,3.6),(5,12.0,-2.2,3.5,3.4),(8.5,10.4,-1.7,3.6,2.9),(12,7.8,-1.1,3.8,2.2),(16.5,5.9,-.7,4.25,1.6),(20,4.8,-.7,4.1,1.5),(24,3.7,-.9,2.9,1.6),(L,2.5,-1.4,.9,1.8)],k=.4,n=2.3)
    m.X=None; kn=B('calf_'+q); part(m,an+vec(0,.6,1.0),kn-un(kn-an)*3.5,vec(s*.10,-1,0),[(0,4.6,4.9,4.2),(.18,4.7,5.2,4.5),(.5,5.5,6.7,5.5),(.78,6.2,7.1,6.1),(1,6.7,6.9,6.5)],k=2.0,n=2.1,nf=1.9); m2.X=X; m2.loft([(.4,2.9,0,2.7,1.4),(4.6,2.7,0,3.2,1.4),(5.6,2.6,.3,3.1,1.5)],k=.1,n=4.5); m2.loft([(10.5,1.6,.75,3.4,1.1),(13,.9,0,4.1,.45),(17,.9,0,4.5,.45),(21,.95,0,4.05,.5),(24.6,1.1,.25,2.8,.6),(27.4,1.5,.8,.8,1.1)],k=.2,n=3.5); m2.X=None
lo,hi,h=(-25,-26,-1),(25,14,50),.26*SC; G,n=field(m,lo,hi,h); ix=band(G,2); P=pts(ix,lo,h); x,y,z=P.T; an=B('foot_l'); G[ix]=np.maximum(G[ix]-.16*np.exp(-((y+5.5)/2.6)**2)*np.sin(y*2.1+z*.8)*ss(3,6,z)-.05*fbm(P,.3,2,3)-.20*np.exp(-((z-15)/6)**2)*np.sin(z*.9+1.5*np.sin(np.arctan2(np.abs(x)-14,-y))+(x>0)),z-(43.2-.30*(y+1))); G2,_=field(m2,lo,hi,h); G2=np.maximum(G2,-(np.arange(n[2])*h+lo[2])[None,None,:]); out(G,lo,h,8,lambda v:(43.2-.30*(v[:,1]+1))-v[:,2],smooth=4); out(G2,lo,h,9,smooth=2)
# ---- 10: belt, holster, pistol; 11: gold: buckle, buttons, pin, bars
m=Model(); g_=Model(); gc=Model(); th=Model(); gun=Model(); BZ=(101.0,106.2); IB=lambda z:IS(z)+.55; bl=part(m,vec(0,YC,BZ[0]),vec(0,YC,BZ[1]),F,[(0,*(IB(101.0)+.15)),(.12,*(IB(101.6)+.35)),(.88,*(IB(105.6)+.35)),(1,*(IB(106.2)+.15))],k=.1,n=2.25,nf=2.1)
X=X_(vec(0,bl(.5,90)[1]-.1,103.6),(1,0,0),F); g_.X=X; BY=bl(.5,90)[1]-.1; [(g_.cone((.62,c_*.50,.70),(-.05,c_*1.25,.70),.12,.44,k=.05),g_.cone((-.05,c_*1.25,.70),(-1.05,c_*2.25,.70),.44,.10,k=.05)) for c_ in(1,-1)]; g_.X=None
for an_ in(38,265,-35): c=bl(.5,an_,.25); o=un((c-vec(0,YC,c[2]))*(1,1,0)); m.X=X_(c-vec(0,0,2.9),(0,0,1),o); m.loft([(0,.5,-.9,.95,0),(5.8,.5,-.9,.95,0)],k=.08,n=4.0); m.X=None
hc=bl(.35,140,.0); o=un((hc-vec(0,YC,hc[2]))*(1,1,0)); dn=un(vec(.03,-.10,-1)); X=X_(hc+o*1.6+vec(0,0,2.4),dn,o); sd=X[:3,0]*np.sign(X[:3,0]@F)          # sd = forward along the hip
fw=1. if X[:3,0]@vec(0,-1,0)>0 else -1.
m.X=X; m.loft([(1.2,1.5,-1.5,3.0,0,2,2,fw*.2),(4.5,1.75,-1.5,3.5,0,2,2,fw*.1),(9,1.65,-1.5,3.0,0,2,2,fw*-.1),(17.5,1.4,-1.35,2.3,0,2,2,fw*-.3),(19.0,1.1,-1.1,1.9,0,2,2,fw*-.3)],k=.2,n=3.2); m.loft([(-1.5,.2,-1.75,1.9,0,2,2,fw*.0),(4,.2,-1.75,1.9,0,2,2,fw*.0)],k=.1,n=5.0); m.X=None
gun.X=X; gun.loft([(-4.2,1.15,-1.1,2.05,0,2,2,fw*.1),(-3.6,1.3,-1.25,2.25,0,2,2,fw*.1),(3.,1.3,-1.25,2.25,0,2,2,fw*.1)],k=.1,n=5.0); X2=X_(X[:3,:3]@vec(-fw*.2,-1.4,0)+X[:3,3],X[:3,:3]@un(vec(-fw*1.,-.22,0)),o); gun.X=X2; gun.loft([(0,1.35,-1.25,2.3,0),(3,1.35,-1.3,1.95,0),(8.6,1.4,-1.35,2.25,0),(9.4,1.25,-1.2,2.2,0)],k=.2,n=3.4); gun.X=None
st=[X[:3,:3]@vec(*q)+X[:3,3] for q in((-fw*1.6,2.2,1.75),(-fw*1.9,-1.0,1.75),(-fw*1.8,-3.2,1.55),(-fw*1.6,-3.6,-1.2))]; run(m,st,.42,'strap',op=ADD,k=.1); g_.ell(X[:3,:3]@vec(-fw*1.7,.4,2.1)+X[:3,3],(.45,.45,.45),k=.05)
lo,hi,h=(-24,-20,80),(20,18,116),.20*max(SC,.55); G,n=field(m,lo,hi,h); out(G,lo,h,10,smooth=2,minv=30); G,n=field(gun,lo,hi,h); ix=band(G,1); P=pts(ix,lo,h); q=(P-X2[:3,3])@X2[:3,:3]; G[ix]+=.05*(np.abs(np.sin(q[:,1]*4.2+q[:,0]*4.2))>.8)*(q[:,1]>1.5)*(q[:,1]<8.5)*(np.abs(q[:,0])<1.6); out(G,lo,h,12,smooth=1,minv=30)
# gold on the coat: buttons in two rows, on the shoulder straps, on the half belt at the back; the pin
from sdf import at
CM=coat_model().pack(); SM=suit_model().pack()
def surf(K,o,d,fold=None):      # first point of the surface from outside along d
    o=np.asarray(o,float); d=un(d); t=0.
    for _ in range(60): p=o+d*t; q=float(at(*K,p[None])[0]); q-=float(fold(p[None])[0]) if fold else 0; t+=q*.8; 
    return o+d*t
def button(p,nr,r=.95,mm=None): nr=un(nr); (mm or g_).cone(p-nr*.2,p+nr*.32,r,r*.86,k=.12); (mm or g_).cone(p+nr*.32,p+nr*.36,r*.55,r*.5,k=.1)
def coat_pt(ang,z,off=0.): f,b,w=IC(z); a=math.radians(ang); d_=vec(math.sin(a)*w,-math.cos(a)*(f if math.cos(a)>0 else b),0); p=surf(CM,vec(0,YC,z)+d_*2.2,-d_,coat_folds); return p+un(d_)*off,un(d_)
for z in(98,88,78): 
    for s in(1,-1): p,nr=coat_pt(s*(float(AL(z) if s>0 else AR(z))+7.),z); button(p,nr,1.05,gc)
for s in(1,-1): p,nr=coat_pt(180-s*14,107.2,.55); button(p,nr,.85,gc)
half=Model(); PT=[coat_pt(a_,107.2) for a_ in np.linspace(180-18,180+18,15)]
for (p0,n0),(p1,n1) in zip(PT,PT[1:]): half.X=X_(p0,p1-p0,un(n0+n1)); half.loft([(-.1,.55,-.8,2.3,0),(np.linalg.norm(p1-p0)+.1,.55,-.8,2.3,0)],k=.1,n=5); half.X=None
bars=Model()
for s in(1,-1):
    A_,B_=vec(s*10.4,1.8,166),vec(s*20.4,2.2,166); P_=[surf(CM,A_+(B_-A_)*t,(0,0,-1),coat_folds) for t in np.linspace(0,1,9)]
    for p0,p1 in zip(P_,P_[1:]): half.X=X_(p0,p1-p0,(0,0,1)); half.loft([(-.1,.62,-.9,2.35,0),(np.linalg.norm(p1-p0)+.1,.62,-.9,2.35,0)],k=.1,n=5); half.X=None
    for t in(.52,.66,.80): i=int(t*8); p=P_[i]+(P_[i+1]-P_[i])*(t*8-i); u=un(P_[i+1]-P_[i]); bars.X=X_(p,u,(0,0,1)); bars.loft([(-.42,.90,-.3,1.75,0),(.42,.90,-.3,1.75,0)],k=.06,n=5); bars.X=None
    button(P_[1]+vec(0,0,.6),(0,0,1),.7,gc)
for z in(117.2,112.6,108.4):
    for x_ in(2.3,-2.3): p=surf(SM,vec(x_*(1+.05*(z-108)),-40,z),(0,1,0),suit_folds); button(p,(x_*.03,-1,0),.72)
def buckle(p,nr,up,w=1.9,l=1.35,mm=None):
    mm=mm or g_; mm.X=X_(p,un(up),nr); mm.loft([(-l,.42,-.25,w,0),(l,.42,-.25,w,0)],k=.08,n=6.0); mm.loft([(-l+.42,.7,.12,w-.45,0),(l-.42,.7,.12,w-.45,0)],k=.05,op=SUB,n=6.0); mm.cone((0,-l+.2,.30),(0,l-.1,.34),.15,.13,k=.05); mm.X=None
for s in(1,-1):
    for z,x_ in((127.0,8.72),(139.6,9.42)): p=surf(SM,vec(s*x_,-40,z),(0,1,0),suit_folds); q1=surf(SM,vec(s*x_,-40,z+1),(0,1,0),suit_folds); q2=surf(SM,vec(s*(x_+1),-40,z),(0,1,0),suit_folds); nr=un(np.cross(q2-p,q1-p)); nr=nr*np.sign(-nr[1]); buckle(p-nr*.55,nr,q1-p)
# a chain that holds the coat, from lapel to lapel
CP=[]
for t in np.linspace(-1,1,61): x_=12.4*t; z_=140.6-6.6*(1-t*t)**.9; p=surf(SM,vec(x_,-40,z_),(0,1,0),suit_folds); CP.append(p+vec(0,-.75-1.9*abs(t)**3,0))
CP=np.array(CP); L_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(CP,axis=0),axis=1))]; nl=int(L_[-1]/1.42); chain=Model()
for i in range(nl):
    c_=(i+.5)*L_[-1]/nl; p=np.array([np.interp(c_,L_,CP[:,k]) for k in range(3)]); q=np.array([np.interp(min(c_+.3,L_[-1]),L_,CP[:,k]) for k in range(3)]); u=un(q-p) if np.linalg.norm(q-p)>1e-6 else u; o_=un(np.cross(u,vec(0,-1,0))); o2=un(np.cross(u,o_)); w_=un(o_+o2*(.55 if i%2 else -.55)); R=[p+u*math.cos(a_)*.98+w_*math.sin(a_)*.58 for a_ in np.linspace(0,2*math.pi,11)]; [chain.cone(R[k],R[k+1],.17,.17,k=.03) for k in range(10)]
for s in(1,-1): button(CP[0 if s<0 else -1]+vec(0,.1,0),(s*.35,-1,0),1.15)
# two straps round her right thigh
hp,kn=B('thigh_r'),B('calf_r'); u=un(kn-hp); 
for d0 in(17.5,22.6): t_=d0/np.linalg.norm(kn-hp); c_=hp+u*d0+vec(1.0*(1-t_),.4,0); k_=np.interp(t_,[0,.2,.55,1],[8.0,7.7,6.3,5.0]); fr_=np.interp(t_,[0,.2,.55,1],[6.6,7.1,6.3,5.5]); bk=np.interp(t_,[0,.2,.55,1],[10.2,9.5,7.1,5.4]); sd_=part(th,c_,c_+u*2.7,vec(-.10,-1,0),[(0,fr_+1.35,bk+1.35,k_+1.35),(1,fr_+1.3,bk+1.25,k_+1.3)],k=.12,n=2.1,nf=1.85); q=sd_(.5,62); buckle(q-un(q-(c_+u*1.35))*.12,un(q-(c_+u*1.35)),un(np.cross(u,q-c_)),w=1.75,l=1.5)
# the pin on her left lapel: two slanted eyes, the sign of her people
pp,nr=coat_pt(float(AL(133.5))+9.5,133.5); X=X_(pp+nr*1.12,un(vec(0,.0,1)-nr*(nr@vec(0,0,1))),nr); bars.X=X
for s in(1,-1): bars.cone((s*.38,-.55,0),(s*1.05,.0,0),.14,.46,k=.05); bars.cone((s*1.05,.0,0),(s*2.0,.85,0),.46,.10,k=.05)
bars.X=None
lo,hi,h=(-24,-24,76),(24,20,156),.16*max(SC,.55)
def sparse(mm,pid,sm=1):       # small things far apart: a grid round each cluster
    K=mm.pack(); C=np.array([-(M_[:,:3].T@M_[:,3]) for M_ in K[3]]); from scipy.cluster.hierarchy import fcluster,linkage; lab=fcluster(linkage(C,'single'),4.2,'distance') if len(C)>1 else np.array([1])
    for l in np.unique(lab): c=C[lab==l]; lo=c.min(0)-7.6137; hi=c.max(0)+7.6; h=.13*max(SC,.6); n=tuple(int(v) for v in np.ceil((hi-lo)/h)+1); G=grid(*mm.pack(),lo,h,n,12); out(G,lo,h,pid,smooth=sm,minv=6)
sparse(g_,11); sparse(gc,14)
lo,hi,h=(-4.4,BY-2,99.6),(4.4,BY+2,107.6),.075*max(SC,.6); ax3=[np.arange(a_,b_,h) for a_,b_ in zip(lo,hi)]; gx,gy,gz=np.meshgrid(*ax3,indexing='ij'); gz=gz-103.6; bx=lambda w,t,y0,y1,rr:(lambda q:np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(q.max(-1),0)-rr)(np.stack([np.abs(gx)-w+rr,np.abs(gz)-t+rr,np.abs(gy-(y0+y1)/2)-abs(y1-y0)/2+rr],-1)); out(np.maximum(bx(3.4,2.95,BY-.95,BY+.9,.18),-bx(2.8,2.35,BY-3,BY-.55,.08)).astype(np.float32),lo,h,11,lambda v:v[:,0]*0+9.,smooth=1); sparse(bars,14,0); sparse(half,17,2); sparse(chain,11,0); lo,hi,h=(-24,-14,60),(0,16,84),.20*max(SC,.6); G,n=field(th,lo,hi,h); out(G,lo,h,16,smooth=2)
np.savez(sys.argv[1],v=np.concatenate(VV).astype(np.float32),f=np.concatenate(FF).astype(np.int32),p=np.concatenate(PP).astype(np.int8),aux=np.concatenate(AX),sc=np.array(SC)); print('done',round(time.time()-t0,1))
