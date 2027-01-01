# strand atlas: long dark brown hair, wisps, brows, lashes -> tex/hair.png (2048, straight alpha) + tile table
import numpy as np, os
from PIL import Image, ImageDraw
from scipy import ndimage as nd
HERE=os.path.dirname(os.path.abspath(__file__)); rng=np.random.default_rng(5); SS=2; N=2048*SS
TILE={}
for i in range(6): TILE[f'h{i}']=(i*256,0,256,1408)          # full locks, denser to thinner
for i in range(4): TILE[f'w{i}']=(1536+i*128,0,128,1408)      # wisps
for i in range(4): TILE[f'e{i}']=(i*256,1420,256,300)
for i in range(2): TILE[f'r{i}']=(i*256,1730,256,318)         # soft roots at the hairline
TILE['lashU']=(1024,1420,1024,190); TILE['lashL']=(1024,1614,1024,110)
A,B_,C=np.array([17,14,16])/255,np.array([36,29,32])/255,np.array([66,53,56])/255
def tone(r):
    t=r.random()**1.35; c=A*(1-2*t)+B_*2*t if t<.5 else B_*(2-2*t)+C*(2*t-1); return c*r.uniform(.88,1.1)
def strands(im,box,n,wid,spread,curl,lmin,clump=0,rj=.03,tilt=0,dark=1.0,edge=.08,tip=.75):
    x0,y0,w,h=[q*SS for q in box]; d=ImageDraw.Draw(im); cl=rng.uniform(.1,.9,max(clump,1)); lv=rng.uniform(.80,1.12,max(clump,1))
    for k in range(n):
        u=rng.uniform(edge,1-edge); L=h*rng.uniform(lmin,1)*.985; r0=rng.uniform(0,rj); a=rng.uniform(-1,1)*curl; ph=rng.uniform(0,6.3); f=rng.uniform(.5,1.4); j_=int(np.argmin(abs(cl-u))); g=tone(rng)*(.52+.48*k/n)*dark*(lv[j_] if clump else 1); tc=cl[j_] if clump else u; m=30; P=[]
        for j in range(m+1):
            t=j/m; uu=u+(tc-u)*spread*t**1.6+a*np.sin(ph+t*4*f)*(.25+.75*t)*t**.3+tilt*t; P.append((x0+np.clip(uu,.03,.97)*w,y0+r0*h+t*(L-r0*h)))
        for j in range(m):
            t=j/m; ww=max(1,wid*SS*(1-tip*t**2)*(.8+.2*min(1,t*8))); s=g*(.55+.45*min(1,t*2.6))*(1+.10*np.sin(ph+t*9)); c=tuple(int(v) for v in np.clip(s*255,0,255)); d.line([P[j],P[j+1]],fill=(*c,255),width=int(round(ww)))
im=Image.new('RGBA',(N,N),(0,0,0,0))
for i,(n,w,cl) in enumerate(((330,2.9,9),(300,2.8,8),(260,2.7,8),(220,2.6,7),(170,2.5,6),(120,2.4,5))): strands(im,TILE[f'h{i}'],n,w,.42 if i<3 else .55,.022,.80 if i<3 else .70,clump=cl,rj=[.010,.012,.018,.025,.05,.08][i])
for i,n in enumerate((34,24,15,9)): strands(im,TILE[f'w{i}'],n,2.2,.55,.07,.6,clump=2,edge=.2,rj=.08)
for i in range(4): strands(im,TILE[f'e{i}'],[26,23,18,13][i],2.8,.25,.05,.5,clump=3,tilt=.10,rj=.25,dark=1.55)
for i in range(2): strands(im,TILE[f'r{i}'],[150,110][i],2.4,.35,.02,.75,clump=6,rj=.24,tip=.9)
d=ImageDraw.Draw(im)
for nm,n,ln in(('lashU',72,.80),('lashL',34,.70)):
    x0,y0,w,h=[q*SS for q in TILE[nm]]
    for k in range(n):
        u=(k+.5+rng.uniform(-.35,.35))/n; L=h*ln*rng.uniform(.55,1)*(.55+.45*np.sin(np.pi*min(1,u*1.15))); lean=(u-.45)*h*.6+rng.uniform(-.12,.12)*h; P=[(x0+u*w+lean*(t/10)**1.6,y0+L*t/10) for t in range(11)]
        for j in range(10): d.line([P[j],P[j+1]],fill=(12,9,10,255),width=max(1,int(round((4.6-.36*j)*SS*.8))))
a=np.asarray(im).astype(np.float32)/255; a=a.reshape(2048,SS,2048,SS,4); al=a[...,3:].mean((1,3)); c=(a[...,:3]*a[...,3:]).mean((1,3))/np.maximum(al,1e-4); k=nd.distance_transform_edt(al[...,0]<.25,return_distances=False,return_indices=True); c=c[k[0],k[1]]
np.save(HERE+'/tex/tiles.npy',TILE,allow_pickle=True); Image.fromarray((np.concatenate([c,np.clip(al*1.25,0,1)],-1)*255+.5).astype(np.uint8)).save(HERE+'/tex/hair.png')
bg=Image.new('RGBA',(2048,2048),(150,110,95,255)); bg.alpha_composite(Image.open(HERE+'/tex/hair.png')); bg.convert('RGB').resize((800,800)).save(HERE+'/pv/hairtex.jpg'); print('cov',[(k,round(float(al[y:y+h,x:x+w].mean()),2)) for k,(x,y,w,h) in TILE.items()])
