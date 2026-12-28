# bitmap packer: islands (lists of uv triangles in cm) -> scale, and per island (angle, offset); fills one square sheet
import numpy as np
from scipy.fft import rfft2,irfft2
from scipy.ndimage import binary_dilation
from PIL import Image,ImageDraw
def bbox_angle(p):
    best=None
    for a in np.radians(np.arange(0,90,1.0)):
        c,s=np.cos(a),np.sin(a); q=p@np.array([[c,s],[-s,c]]); w=np.ptp(q,axis=0); A=w[0]*w[1]
        if best is None or A<best[0]-1e-6: best=(A,a)
    return best[1]
def rot(p,a):
    c,s=np.cos(a),np.sin(a); return p@np.array([[c,s],[-s,c]])
def raster(t,k):
    w=int(np.ceil(t[...,0].max()*k))+3; h=int(np.ceil(t[...,1].max()*k))+3
    im=Image.new('L',(w*2,h*2)); d=ImageDraw.Draw(im)
    for q in t: d.polygon([(x*k*2+2,y*k*2+2) for x,y in q],fill=255,outline=255)
    a=np.array(im).reshape(h,2,w,2).max((1,3))>0
    return binary_dilation(a,iterations=1)
def pack(isl,G=640,lo=None,hi=None,steps=6):
    base=[]
    for t in isl:
        a=bbox_angle(t.reshape(-1,2)); V=[]
        for r in range(4):
            q=rot(t.reshape(-1,2),a+r*np.pi/2); m=q.min(0); V.append((a+r*np.pi/2,m,(q-m).reshape(t.shape)))
        base.append(V)
    ar=[np.ptp(v[0][2].reshape(-1,2),axis=0).prod() for v in base]; order=np.argsort(ar)[::-1]
    def attempt(k):
        occ=np.zeros((G,G),np.float32); res=[None]*len(isl); 
        Fo=rfft2(occ)
        for i in order:
            best=None
            for a,m,q in base[i]:
                b=raster(q,k); h,w=b.shape
                if h>G or w>G: continue
                ys,xs=np.nonzero(b)
                if len(ys)<60:
                    free=np.ones((G-h+1,G-w+1),bool)
                    for y,x in zip(ys,xs): free&=occ[y:y+G-h+1,x:x+G-w+1]<.5
                else:
                    c=irfft2(Fo*np.conj(rfft2(b.astype(np.float32),(G,G))),(G,G)); free=c[:G-h+1,:G-w+1]<.5
                if not free.any(): continue
                yy,xx=np.nonzero(free); j=np.argmin((yy+h)*1.0+(xx+w)*0.35); s=(yy[j]+h)+(xx[j]+w)*0.35
                if best is None or s<best[0]: best=(s,a,m,yy[j],xx[j],b)
            if best is None: return None
            _,a,m,y,x,b=best; h,w=b.shape; occ[y:y+h,x:x+w]+=b; Fo=rfft2(occ); res[i]=(a,m,np.array([x+1,y+1])/G)
        return res
    tot=sum(np.abs((t[:,1,0]-t[:,0,0])*(t[:,2,1]-t[:,0,1])-(t[:,1,1]-t[:,0,1])*(t[:,2,0]-t[:,0,0])).sum()/2 for t in isl)
    hi=hi or G/np.sqrt(tot)*0.95; lo=lo or hi*0.6; best=None
    for s in range(steps):
        k=(lo+hi)/2; r=attempt(k)
        if r: best=(k,r); lo=k
        else: hi=k
    return best[0]/G,best[1]   # sheet units per cm
