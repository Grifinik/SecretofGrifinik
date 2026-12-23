# decal textures made by script: blood, dirt, scorch, papers, cracks (RGBA colour + roughness in _R)
import numpy as np,os
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter as gf,zoom
O='/home/user/SecretofGrifinik/ArtSource/Env/Decals/'; os.makedirs(O,exist_ok=True); N=1024
def noise(rng,o=5,b=4):
    s=np.zeros((N,N))
    for i in range(o):
        k=b*2**i; g=rng.random((k+3,k+3)); z=zoom(g,N/k,order=3)[:N,:N]; s+=z/2**i
    s-=s.min(); return s/s.max()
yy,xx=np.mgrid[0:N,0:N]/N*2-1
def save(n,rgb,a,r):
    Image.fromarray((np.dstack([np.clip(rgb,0,1)**(1/2.2),np.clip(a,0,1)])*255).astype('u1'),'RGBA').save(O+f'T_Decal_{n}_BC.png'); Image.fromarray((np.clip(r,0,1)*255).astype('u1')).save(O+f'T_Decal_{n}_R.png')
def splat(rng,k,spread,size):
    m=np.zeros((N,N))
    for _ in range(k):
        t=rng.random()*6.28; d=abs(rng.normal(0,spread)); s=size*rng.random()**3+.004; e=1+rng.random()*1.5*d
        u=(xx-np.cos(t)*d)*np.cos(t)+(yy-np.sin(t)*d)*np.sin(t); v=-(xx-np.cos(t)*d)*np.sin(t)+(yy-np.sin(t)*d)*np.cos(t); m=np.maximum(m,1-((u/e)**2+v**2)/s**2)
    return m
def blood(n,seed,shape):
    rng=np.random.default_rng(seed); w=(noise(rng,5,3)-.5)*.55; d=shape(rng); f=d+w*.8
    m=np.maximum(np.clip(f/.022,0,1),np.clip(splat(rng,90,.42,.035)*6,0,1)*(np.hypot(xx,yy)<.93)); m*=np.clip((.985-np.maximum(abs(xx),abs(yy)))/.03,0,1)
    th=np.clip(gf(np.clip(f,0,.5),6)/.3,0,1); g=noise(rng,6,8); edge=np.exp(-(np.clip(f,0,1)/.05)**2)
    c=np.dstack([.055+.05*(1-th)+.03*g,.004+.004*(1-th)+0*g,.003+.003*(1-th)+0*g])*(1-.45*edge*m)[...,None]
    save(n,c,m*(.86+.14*th),.12+.35*(1-th)+.3*edge)
blood('BloodPool_A',1,lambda r:.52-np.hypot(xx*1.05,yy*1.25)); blood('BloodPool_B',2,lambda r:np.maximum(.42-np.hypot(xx+.18,(yy-.05)*1.2),.3-np.hypot(xx-.35,yy+.12)))
blood('BloodSmear',3,lambda r:(.24-.1*(xx+.2)-abs(yy+.12*np.sin(xx*3)))-3*np.clip(abs(xx+.05)-.68,0,1)-np.clip(xx-.1,0,1)*(.55*noise(r,3,24)))
def handprint(): pass
rng=np.random.default_rng(9); g=noise(rng,6,4); rr=np.hypot(xx,yy); a=np.clip((.95-rr+(g-.5)*.9)/.5,0,1)
save('Dirt',np.ones((N,N,3))*np.array([.035,.03,.024]),a**1.5*.7*(.4+.6*noise(rng,6,16)),.85+0*g)
g=noise(rng,5,5); a=np.clip((.8-rr+(g-.5)*.8)/.6,0,1); save('Scorch',np.ones((N,N,3))*.008,a**1.3*.92,.95+0*g)
g=noise(rng,5,3); d=abs(rr-.62-(g-.5)*.25); a=np.clip(1-d/.035,0,1)*.6+np.clip((.62-rr+(g-.5)*.25)/.3,0,1)*.28; save('WaterStain',np.ones((N,N,3))*np.array([.09,.06,.03]),a,.5+0*g)
# scattered papers
im=Image.new('RGBA',(N,N),(0,0,0,0))
for i in range(9):
    p=Image.new('RGBA',(170,240),(0,0,0,0)); d=ImageDraw.Draw(p); b=int(150+rng.integers(0,45)); d.rectangle((3,3,166,236),fill=(b,b-6,b-22,255))
    if i%3==0: d.rectangle((14,14,70,50),fill=(70,70,72,255))
    for y in range(60 if i%3==0 else 22,215,11):
        x=14
        while x<150:
            w=int(rng.integers(6,26)); d.line((x,y,min(x+w,154),y),fill=(60,58,58,255),width=3); x+=w+5
            if rng.random()<.08: break
    if i%4==1: d.rectangle((40,90,130,104),fill=(15,15,15,255)); d.rectangle((20,140,100,152),fill=(15,15,15,255))
    if i%4==2: d.ellipse((90,150,150,210),outline=(120,30,25,255),width=4)
    p=p.rotate(float(rng.random()*360),expand=True,resample=Image.BICUBIC); t=rng.random()*6.28; q=rng.random()**.6*330; im.alpha_composite(p,(int(np.clip(512+np.cos(t)*q-p.width/2,0,N-p.width)),int(np.clip(512+np.sin(t)*q-p.height/2,0,N-p.height))))
A=np.asarray(im)/255.; g=noise(rng,5,6); save('Papers',A[...,:3]**2.2*(.7+.4*g)[...,None],A[...,3],.8+0*g)
# cracks
im=Image.new('L',(N,N),0); d=ImageDraw.Draw(im)
def crack(x,y,t,w,l):
    while l>0 and w>.6:
        t+=rng.normal(0,.28); s=rng.integers(8,26); x2,y2=x+np.cos(t)*s,y+np.sin(t)*s; d.line((x,y,x2,y2),fill=255,width=int(max(1,w))); x,y=x2,y2; l-=s; w*=.985
        if rng.random()<.09: crack(x,y,t+rng.choice([-1,1])*rng.uniform(.5,1.1),w*.6,l*.5)
for k in range(5): crack(512+rng.normal(0,15),512+rng.normal(0,15),k*1.257+rng.normal(0,.3),7,470)
a=np.asarray(im)/255.; a=np.clip(gf(a,.8)+gf(a,7)*.45,0,1); save('Cracks',np.ones((N,N,3))*.012,a*.95,.9+0*a)
o=Image.new('RGB',(1600,800),(120,122,118))
for i,n in enumerate(['BloodPool_A','BloodPool_B','BloodSmear','Dirt','Scorch','WaterStain','Papers','Cracks']):
    t=Image.open(O+f'T_Decal_{n}_BC.png').resize((400,400)); o.paste(t,(i%4*400,i//4*400),t)
o.save('/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad/env/lvl/_dec.jpg',quality=88)
