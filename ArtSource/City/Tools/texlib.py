"""Seamless textures made only with numpy: periodic noise, cells, bricks, cracks; height -> normal map."""
import numpy as np
from where import *
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.special import erf
N=2048
def C(*rgb):
    c=np.array(rgb,np.float32)/255; return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4).astype(np.float32)
def srgb(a): a=np.clip(a,0,1); return np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055)
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def mix(a,b,t):
    t=np.asarray(t,np.float32); 
    if np.ndim(a)==3 or np.ndim(b)==3 or (np.ndim(a)==1 and len(a)==3) or (np.ndim(b)==1 and np.size(b)==3): t=t[...,None]
    return a*(1-t)+b*t
_K=None
def noise(feat,seed,beta=1.0,wh=(400,400),an=(1,1),hi=None,uni=True,n=N):
    """periodic noise. feat: biggest feature in cm; beta: how fast small features fade; an: how much quicker it changes in x, y (streaks that run down: (3, .15)); uni: 0..1 evenly spread"""
    r=np.random.default_rng(seed); F=np.fft.rfft2(r.standard_normal((n,n)).astype(np.float32))
    ky=np.fft.fftfreq(n,1/n)[:,None]/wh[1]/an[1]; kx=np.fft.rfftfreq(n,1/n)[None]/wh[0]/an[0]; k=np.sqrt(kx*kx+ky*ky)*feat; k[0,0]=1e9
    A=np.where(k<.5,(k/.5)**3,1)*np.maximum(k,.5)**-(beta+1.0)
    if hi: A=A*np.exp(-(k/feat*hi)**2)
    a=np.fft.irfft2(F*A,s=(n,n)).astype(np.float32); a/=a.std()+1e-9
    return (.5+.5*erf(a/1.4142)).astype(np.float32) if uni else a
def XY(wh,n=N): x=(np.arange(n)+.5)/n*wh[0]; y=(np.arange(n)+.5)/n*wh[1]; return np.meshgrid(x.astype(np.float32),y.astype(np.float32))
def cells(num,seed,wh,warp=0,wf=20,pts=None,X=None,Y=None):
    """distance to the border between cells (cm), distance to the middle, number of the cell"""
    r=np.random.default_rng(seed); 
    if X is None: X,Y=XY(wh)
    if warp: X=X+warp*noise(wf,seed+1,1.2,wh,uni=False); Y=Y+warp*noise(wf,seed+2,1.2,wh,uni=False)
    pts=r.uniform(0,1,(num,2))*np.array(wh) if pts is None else pts; q=np.stack([np.mod(X,wh[0]),np.mod(Y,wh[1])],-1).reshape(-1,2); q=np.minimum(q,np.array(wh)-1e-3)
    d,i=cKDTree(pts,boxsize=wh).query(q,k=2,workers=4); return ((d[:,1]-d[:,0])/2).reshape(X.shape).astype(np.float32),d[:,0].reshape(X.shape).astype(np.float32),i[:,0].reshape(X.shape)
def blur(a,s): return ndi.gaussian_filter(a,s,mode='wrap')
def normal(h,wh,k=1.0):
    """h in cm"""
    sx,sy=N/wh[0],N/wh[1]; dx=(np.roll(h,-1,1)-np.roll(h,1,1))*.5*sx*k; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*.5*sy*k; n=np.stack([-dx,dy,np.ones_like(h)],-1); return n/np.linalg.norm(n,axis=-1,keepdims=True)
def cavity(h,wh,r=3.0): s=r*N/wh[0]; d=h-blur(h,s); return d/(abs(d).std()*3+1e-6)
def save(name,bc,h,ro,wh,me=0.0,mask=None,ao=None,k=1.0,out=TILES):
    a=np.ones(h.shape,np.float32) if mask is None else mask.astype(np.float32); im=np.concatenate([srgb(bc),(.03+.97*a)[...,None]],-1); Image.fromarray((np.clip(im,0,1)*255+.5).astype(np.uint8)).save(f'{out}/T_Tile_{name}_BC.png',compress_level=6)
    n=normal(h,wh,k); Image.fromarray(((n*.5+.5)*255+.5).astype(np.uint8)).save(f'{out}/T_Tile_{name}_N.png',compress_level=6)
    if ao is None: ao=np.clip(1+.35*np.minimum(cavity(h,wh,2.5),0),.3,1)
    o=np.stack([ao,np.broadcast_to(np.asarray(ro,np.float32),h.shape),np.broadcast_to(np.asarray(me,np.float32),h.shape)],-1); Image.fromarray((np.clip(o,0,1)*255+.5).astype(np.uint8)).resize((N//2,N//2),Image.BOX).save(f'{out}/T_Tile_{name}_ORM.png',compress_level=6)
def bricks(wh,bw,bh,mort,seed,warp=.25,bond=.5,jit=.12):
    """running bond. returns: edge distance (cm, <0 in the mortar), row, number of the brick, place in the brick (-1..1)"""
    X,Y=XY(wh); X=X+warp*noise(9,seed,1,wh,uni=False); Y=Y+warp*noise(9,seed+1,1,wh,uni=False); nr=round(wh[1]/bh); nc=round(wh[0]/bw); row=np.floor(Y/bh).astype(int)
    r=np.random.default_rng(seed+5); x=X/bw+(row%2)*bond; col=np.floor(x).astype(int); u=(x-col)*bw; v=Y-row*bh; row%=nr; col%=nc; d=np.minimum(np.minimum(u,bw-u),np.minimum(v,bh-v))-mort/2; 
    j=r.uniform(-jit,jit,(nr,nc))[row,col]; return d+j.astype(np.float32),row,row*nc+col,(u/bw*2-1),(v/bh*2-1)

def strokes(num,wh,seed,ln=(4,14),wd=(1.5,3),where=None,curl=.5,n=N):
    """short blades / straws lying about, wrapped round: mask, brightness of each blade"""
    from PIL import ImageDraw
    r=np.random.default_rng(seed); sx,sy=n/wh[0],n/wh[1]; M=Image.new('L',(n,n)); V=Image.new('L',(n,n)); dm,dv=ImageDraw.Draw(M),ImageDraw.Draw(V)
    for k in range(num):
        x,y=r.uniform(0,wh[0]),r.uniform(0,wh[1])
        if where is not None and where[int(y*sy)%n,int(x*sx)%n]<r.random(): continue
        a=r.uniform(0,6.283); l=r.uniform(*ln)/4; p=[(x,y)]
        for q in range(4): a+=r.normal(0,curl*.5); x+=np.cos(a)*l; y+=np.sin(a)*l; p.append((x,y))
        v=int(r.uniform(70,255)); w=int(round(r.uniform(*wd)*n/2048)) or 1; xs=[i[0] for i in p]; ys=[i[1] for i in p]
        for ox in ([0]+([wh[0]] if min(xs)<0 else [])+([-wh[0]] if max(xs)>wh[0] else [])):
            for oy in ([0]+([wh[1]] if min(ys)<0 else [])+([-wh[1]] if max(ys)>wh[1] else [])):
                pp=[((i+ox)*sx,(j+oy)*sy) for i,j in p]; dm.line(pp,fill=255,width=w); dv.line(pp,fill=v,width=w)
    return np.asarray(M,np.float32)/255,np.asarray(V,np.float32)/255
