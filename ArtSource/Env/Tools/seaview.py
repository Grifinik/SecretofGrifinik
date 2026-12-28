# the night sea behind the command hall's window (own work, all computed): a picture of all directions to the west,
# 180 degrees wide and 90 high, horizon in the middle -> T_SeaNight_BC.png (alpha = where the water glitters) and T_GlassRain_D.png
# (red, green = how a drop bends the view, blue = its shine)
import numpy as np,sys
from PIL import Image
from scipy.ndimage import map_coordinates,gaussian_filter as gf,zoom
O='/home/user/SecretofGrifinik/ArtSource/Env/Backdrop/'; K=int(sys.argv[1]) if len(sys.argv)>1 else 1
W,H=4096//K,2048//K; sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
rng=np.random.default_rng(3); LAT=[rng.random((256,256)).astype(np.float32) for _ in range(8)]
def vn(x,y,i=0): x=x+.61*i; y=y+.37*i; fx,fy=np.floor(x),np.floor(y); u,v=x-fx,y-fy; q=lambda t:t*t*t*(t*(t*6-15)+10); return map_coordinates(LAT[i%8],[np.mod(fy+q(v),256),np.mod(fx+q(u),256)],order=1,mode='grid-wrap',prefilter=False)
LATS=[gf(l,.7,mode='wrap') for l in LAT]; LAT=[(l-l.mean())/l.std()*.5 for l in LATS]
def fb(x,y,o=5,g=.55,i=0): return sum(vn(x*2**k,y*2**k,i+k)*g**k for k in range(o))
az=(np.arange(W)+.5)/W*np.pi-np.pi/2; el=np.pi/4-(np.arange(H)+.5)/H*np.pi/2; AZ,EL=np.meshgrid(az.astype(np.float32),el.astype(np.float32)); C=np.cos(EL); dx,dy,dz=C*np.sin(AZ),C*np.cos(AZ),np.sin(EL)
MA,ME=np.radians(12.5),np.radians(9.5); m=np.array([np.cos(ME)*np.sin(MA),np.cos(ME)*np.cos(MA),np.sin(ME)])
def sky(dx,dy,dz,clouds=True):
    dz=np.maximum(dz,.004); e=np.arcsin(np.clip(dz,0,1)); ang=np.arccos(np.clip(dx*m[0]+dy*m[1]+dz*m[2],-1,1)); base=np.stack([.030+.05*np.exp(-e/.10),.045+.062*np.exp(-e/.11),.075+.075*np.exp(-e/.12)],-1).astype(np.float32); glow=.55*np.exp(-(ang/.10))+.22*np.exp(-(ang/.42)); base+=glow[...,None]*np.array([.62,.74,.95],np.float32)
    if not clouds: return base
    q=1/(dz+.06); x,y=dx*q,dy*q; w=fb(x*.5,y*.5,3,.5,5); n=fb(x*.9+w*.5,y*1.3+w*.4,6,.56); n2=fb((x+m[0]*.10)*.9+w*.5,(y+m[1]*.10)*1.3+w*.4,6,.56); d=.30+.70*sm(-1.25,.15,n); lit=np.clip((n2-n)*-1.1+.35,0,1.4); thin=1-d
    moon=np.clip(1-(ang/.0100)**4,0,1)*.75; c=base*(thin*1.15)[...,None]+(d*(.10+.5*lit*np.exp(-(ang/.55))+.30*np.exp(-(ang/.16))*(1.15-d)))[...,None]*np.array([.40,.56,.84],np.float32)*.72+(d*.030)[...,None]*np.array([.7,1,1.5],np.float32)
    c+=((.34*np.exp(-ang/.035)+.16*np.exp(-ang/.12))*(.45+.55*thin+.25*lit))[...,None]*np.array([.70,.80,1.0],np.float32); c+=(moon*np.clip(.55+thin-.35*n,.25,1.2))[...,None]*np.array([1.7,1.7,1.55],np.float32); hz=np.exp(-e/.045)[...,None]; return c*(1-hz*.75)+hz*.75*(np.array([.055,.075,.105],np.float32)+(.20*np.exp(-((np.arctan2(dx,dy)-MA)/.45)**2))[...,None]*np.array([.62,.74,.95],np.float32))
S_=sky(dx,dy,dz)
# ---- the sea, 9 m below the eye: waves as slopes of noise, seen sky by reflection
h0=9.0; low=EL<-.0008; t=np.where(low,h0/np.maximum(-dz,1e-4),1e5); X,Y=dx*t,dy*t; foot=t*np.pi/W/np.maximum(-dz,.02); sx=np.zeros_like(X); sy=np.zeros_like(X); hh=np.zeros_like(X); e_=.03
for k,(L,a) in enumerate(((46,.16),(21,.20),(9.5,.24),(4.2,.26),(1.9,.26),(.85,.24),(.4,.2))):
    f=np.clip(1.4-foot/L*1.6,0,1); r=.5+.35*k; c,s=np.cos(r),np.sin(r); u=(X*c+Y*s)/L*1.0; v=(-X*s+Y*c)/L*.42; n0=vn(u,v,k); gu=(vn(u+e_,v,k)-n0)/e_; gv=(vn(u,v+e_,k)-n0)/e_*.42; sx+=a*f*(gu*c-gv*s); sy+=a*f*(gu*s+gv*c); hh+=n0*L*.02*f
var=.075+.06*sm(20,900,t); nx,ny=-sx*.78,-sy*.78; nn=1/np.sqrt(nx*nx+ny*ny+1); nx,ny,nz=nx*nn,ny*nn,nn; cs=np.clip(-(dx*nx+dy*ny+dz*nz),.0,1); rx,ry,rz=dx+2*cs*nx,dy+2*cs*ny,dz+2*cs*nz; rz=np.abs(rz); F=.02+.98*(1-np.clip(cs,.03,1))**5*.75
R=sky(rx,ry,rz,False)*.55; hx,hy,hz=m[0]-dx,m[1]-dy,m[2]-dz; q=1/np.sqrt(hx*hx+hy*hy+hz*hz); hx,hy,hz=hx*q,hy*q,hz*q; tx,ty=hx/hz-nx/nz,hy/hz-ny/nz; gl=np.exp(-(tx*tx+ty*ty)/(2*var**2))/(var**2)*.0125
sea=np.array([.006,.012,.018],np.float32)+R*F[...,None]*.9+(gl*np.clip(F*7,.15,1.5))[...,None]*np.array([.80,.92,1.05],np.float32)*.55
cap=sm(.80,1.55,fb(X/7,Y/3.2,4,.6,2)+hh*.2)*np.clip(1.5-foot/3,0,1); sea+=(cap*.17)[...,None]*np.array([.75,.9,1.05],np.float32); fog=np.exp(-t/1500.)[...,None]; hzc=np.array([.055,.075,.105],np.float32)+(.20*np.exp(-((AZ-MA)/.45)**2))[...,None]*np.array([.62,.74,.95],np.float32); sea=sea*fog+hzc*.72*(1-fog)
im=np.where(low[...,None],sea,S_).astype(np.float32); glit=np.where(low,np.clip(gl*.9,0,1)*fog[...,0]+.10*cap,0)
# ---- far away: another platform and two ships, black against the haze, with small lights that shine in the water
deg=lambda a: (a/180+.5)*W
def shape(P,col=(.012,.017,.024)):
    from PIL import ImageDraw
    k=3; x0,x1=int(min(p[0] for p in P))-3,int(max(p[0] for p in P))+4; y0,y1=int(min(p[1] for p in P))-3,int(max(p[1] for p in P))+4; M=Image.new('L',((x1-x0)*k,(y1-y0)*k),0); ImageDraw.Draw(M).polygon([((x-x0)*k,(y-y0)*k) for x,y in P],fill=255); M=np.asarray(M.resize((x1-x0,y1-y0),Image.BOX),np.float32)[...,None]/255; im[y0:y1,x0:x1]=im[y0:y1,x0:x1]*(1-M)+np.array(col,np.float32)*M
def lamp(x,y,s,c,refl=True):
    s=s/K; r=int(s*9)+2; xi,yi=int(x),int(y); yy,xx=np.mgrid[yi-r:yi+r+1,xi-r:xi+r+1]; d=np.hypot(xx-x,yy-y); im[yi-r:yi+r+1,xi-r:xi+r+1]+=(np.exp(-(d/s)**2)*1.2+.10*np.exp(-d/(s*2.4)))[...,None]*np.array(c,np.float32)
    if refl:
        n=int(46/K); y0=H//2+int(3/K); ys=np.arange(y0,y0+n); w=np.exp(-np.arange(n)/(15/K))*(.35+.65*rng.random(n)); g=np.exp(-((np.arange(xi-r,xi+r+1)[None]-x)/(s*1.1+np.arange(n)[:,None]*.05))**2); im[ys[0]:ys[0]+n,xi-r:xi+r+1]+=(g*w[:,None])[...,None]*np.array(c,np.float32)*.30
hy_=H/2+1; u=1/K
def rig(a,s):
    x=deg(a); 
    for o in(-46,-18,18,46): shape([(x+(o-4)*s*u,hy_),(x+(o-3)*s*u,hy_-40*s*u),(x+(o+3)*s*u,hy_-40*s*u),(x+(o+4)*s*u,hy_)])
    shape([(x-60*s*u,hy_-38*s*u),(x-60*s*u,hy_-54*s*u),(x+60*s*u,hy_-54*s*u),(x+60*s*u,hy_-38*s*u)]); shape([(x-40*s*u,hy_-54*s*u),(x-40*s*u,hy_-74*s*u),(x-6*s*u,hy_-74*s*u),(x-6*s*u,hy_-54*s*u)]); shape([(x+10*s*u,hy_-54*s*u),(x+18*s*u,hy_-128*s*u),(x+23*s*u,hy_-128*s*u),(x+31*s*u,hy_-54*s*u)]); shape([(x+44*s*u,hy_-54*s*u),(x+78*s*u,hy_-98*s*u),(x+79*s*u,hy_-94*s*u),(x+50*s*u,hy_-54*s*u)])
    r=np.random.default_rng(8)
    for i in range(22): lamp(x+r.uniform(-56,56)*s*u,hy_-r.choice([42,50,58,64,70])*s*u if r.random()<.6 else hy_-46*s*u,1.5*s,[(1.0,.72,.38),(.85,.92,1.0)][i%2],i%4==0)
    lamp(x+20.5*s*u,hy_-130*s*u,2.0*s,(1.0,.10,.05),False)
rig(-19,.9); rig(47,.5)
for a,s,fl in((-40,1.0,1),(27,.6,-1)):
    x=deg(a); shape([(x-52*s*u,hy_),(x-56*s*u*1.0,hy_-9*s*u),(x+58*s*u,hy_-10*s*u),(x+50*s*u,hy_)]); shape([(x-fl*46*s*u,hy_-8*s*u),(x-fl*46*s*u,hy_-24*s*u),(x-fl*28*s*u,hy_-24*s*u),(x-fl*28*s*u,hy_-8*s*u)]); [shape([(x+fl*o*s*u,hy_-8*s*u),(x+fl*o*s*u,hy_-16*s*u),(x+fl*(o+17)*s*u,hy_-16*s*u),(x+fl*(o+17)*s*u,hy_-8*s*u)]) for o in(-20,0,20)]
    lamp(x-fl*37*s*u,hy_-31*s*u,1.7*s,(1,.93,.8)); lamp(x+fl*52*s*u,hy_-18*s*u,1.4*s,(1,.93,.8),False); [lamp(x-fl*(44-i*5)*s*u,hy_-19*s*u,1.0*s,(1.0,.7,.36),i==1) for i in range(4)]
g=im*1.0; blur=np.stack([gf(np.clip(im[...,i]-.25,0,3),14/K) for i in range(3)],-1); im=im+blur*.35; im=im/(1+im*.35); im=np.clip(im*1.22,0,1); im=im*(.55+.45*sm(.02,.22,im.max(2,keepdims=True)))
o=im**(1/2.2)+(rng.random((H,W,1)).astype(np.float32)-.5)/255*1.4; a=np.clip(glit,0,1); T=(np.dstack([np.clip(o,0,1),a])*255+.5).astype('u1')
if K==1: Image.fromarray(T,'RGBA').save(O+'T_SeaNight_BC.png')
Image.fromarray(T[...,:3]).resize((2048,1024) if K==1 else (W,H),Image.LANCZOS).save('/tmp/sea.jpg',quality=92)
# ---- rain on the glass: drops that stand and streaks that run, tileable
N=1024; D=np.zeros((N,N),np.float32); r=np.random.default_rng(5); yy,xx=np.mgrid[0:N,0:N].astype(np.float32)
def blob(cx,cy,rx,ry,hgt):
    R_=int(max(rx,ry)*1.2)+2; ys=np.arange(int(cy)-R_,int(cy)+R_+1); xs=np.arange(int(cx)-R_,int(cx)+R_+1); q=1-((xs[None]-cx)/rx)**2-((ys[:,None]-cy)/ry)**2; v=np.sqrt(np.clip(q,0,1))*hgt; ix=np.ix_(ys%N,xs%N); D[ix]=np.maximum(D[ix],v)
for i in range(1500): s=2.0+9*r.random()**3.2; blob(r.uniform(0,N),r.uniform(0,N),s,s*r.uniform(1.0,1.35),s)
for i in range(26):
    x=r.uniform(0,N); y=r.uniform(0,N); L=int(r.uniform(150,620)); ph=r.uniform(0,6)
    for j in range(0,L,3): blob(x+5*np.sin(j/38+ph)+2*np.sin(j/11),y-j,2.6*(1-j/L)+.7,4.2,2.8*(1-j/L)**.5*(1 if r.random()<.8 else .3))
    blob(x+5*np.sin(ph),y,7,10,8)
D=gf(D,.8,mode='wrap'); gx=(np.roll(D,-1,1)-np.roll(D,1,1))/2; gy=(np.roll(D,-1,0)-np.roll(D,1,0))/2; sh=np.clip((-gx*.5-gy)*.9-.25,0,1)*np.clip(D/2,0,1); Image.fromarray((np.dstack([np.clip(.5+gx*.32,0,1),np.clip(.5+gy*.32,0,1),np.clip(sh,0,1)])*255+.5).astype('u1')).save(O+'T_GlassRain_D.png')
