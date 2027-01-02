# Makes T_Mood_Noise_M.png (python noise.py T_Mood_Noise_M.png; needs numpy and Pillow): three seamless noise pictures in one (R big clouds, G small clouds, B puddles), each spread evenly from 0 to 255
import numpy as np, sys
from PIL import Image
N=1024
def fbm(seed,f0,octs,gain,ridge=False):
    r=np.random.default_rng(seed); out=np.zeros((N,N)); amp=1.
    y,x=np.mgrid[0:N,0:N]/N
    for o in range(octs):
        f=f0*2**o; g=r.uniform(0,2*np.pi,(f,f)); gx,gy=np.cos(g),np.sin(g)
        u,v=x*f,y*f; i,j=u.astype(int),v.astype(int); a,b=u-i,v-j
        s=lambda t:t*t*t*(t*(t*6-15)+10)
        d=lambda di,dj:gx[(j+dj)%f,(i+di)%f]*(a-di)+gy[(j+dj)%f,(i+di)%f]*(b-dj)
        n=(1-s(b))*((1-s(a))*d(0,0)+s(a)*d(1,0))+s(b)*((1-s(a))*d(0,1)+s(a)*d(1,1))
        out+=amp*(1-2*np.abs(n) if ridge else n); amp*=gain
    return out
def even(a):
    k=np.argsort(np.argsort(a.ravel(),kind='stable')).reshape(a.shape); return k/(N*N-1)
img=np.stack([even(fbm(3,3,7,.52)),even(fbm(11,7,6,.55)),even(fbm(29,4,6,.42))],-1)
Image.fromarray((img*255+.5).astype('u1')).save(sys.argv[1],optimize=True)
