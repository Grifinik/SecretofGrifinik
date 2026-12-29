# five crayon drawings of a child (own work): drawings/crayon_0..4.png. Since she is 16-17, drawings/sketch.py fades 0, 2 and 3
# (from when she was little) and draws the pencil ones; it writes T_Decal_Drawing_0..8. drawings/wall.json = where they hang.
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter as gf
O='/home/user/SecretofGrifinik/ArtSource/Env/Tools/drawings/'; W,H=560,684
K=(28,28,34);OR=(236,120,18);GR=(60,170,70);RD=(196,34,28);BL=(52,92,190);BR=(120,74,40);YE=(240,196,40);PK=(226,150,150);GY=(120,120,126)
def make(n,fn):
    rng=np.random.default_rng(40+n); im=np.ones((H,W,3))*np.array([214,206,186])/255.; tooth=gf(rng.random((H,W)),.8); tooth=(tooth-tooth.min())/(tooth.max()-tooth.min())
    im*=(1-.05*gf(rng.random((H,W)),14)*4)[...,None]; im*=(.95+.05*(gf(rng.random((H,W)),40)>.5))[...,None]
    def put(m,c,a):
        k=np.clip((m-.35*tooth-.18)*2.4,0,1)*a; im[:]=im*(1-k[...,None])+np.array(c)/255.*k[...,None]
    def line(P,c,w=7,a=.85,rep=2):
        for r in range(rep):
            L=Image.new('L',(W,H),0); d=ImageDraw.Draw(L); Q=[]
            for (x,y),(x2,y2) in zip(P,P[1:]):
                k=max(2,int(np.hypot(x2-x,y2-y)/14)); Q+=[(x+(x2-x)*i/k+rng.normal(0,1.6),y+(y2-y)*i/k+rng.normal(0,1.6)) for i in range(k+1)]
            d.line(Q,fill=255,width=w,joint='curve'); put(gf(np.asarray(L)/255.,.9),c,a)
    def scrib(x0,y0,x1,y1,c,w=7,gap=8,a=.8,ang=1):
        P=[]; y=y0; s=0
        while y<y1: P.append((x0+rng.normal(0,4) if s%2 else x1+rng.normal(0,4),y)); y+=gap*(.6+.8*rng.random()); s+=1
        line(P,c,w,a,1)
    def circ(x,y,r,c,w=6): line([(x+np.cos(t)*r,y+np.sin(t)*r*1.05) for t in np.linspace(0,6.6,18)],c,w)
    def hero(x,y,h,mood=GR):
        s=h/300; scrib(x-34*s,y-h,x+34*s,y-h+58*s,K,int(9*s)+2,7*s+2); scrib(x-62*s,y-h+62*s,x+62*s,y-h+165*s,K,int(10*s)+2,7*s+2); scrib(x-50*s,y-h+165*s,x-14*s,y,K,int(9*s)+2,7*s+2); scrib(x+14*s,y-h+165*s,x+50*s,y,K,int(9*s)+2,7*s+2)
        line([(x-62*s,y-h+75*s),(x-104*s,y-h+190*s)],K,int(20*s)+2); line([(x+62*s,y-h+75*s),(x+104*s,y-h+190*s)],K,int(20*s)+2)
        line([(x-26*s,y-h+32*s),(x+26*s,y-h+32*s)],mood,int(11*s)+2,1,3)
        for dx,dy in((0,105),(-38,85),(38,85),(-32,215),(32,215)): circ(x+dx*s,y-h+dy*s,5*s+1,OR,int(7*s)+3)
    def girl(x,y,h,smile=True):
        s=h/150; circ(x,y-h+26*s,22*s,K,5); line([(x-24*s,y-h+16*s),(x-30*s,y-h+66*s)],K,int(12*s)); line([(x+24*s,y-h+16*s),(x+30*s,y-h+66*s)],K,int(12*s)); line([(x-20*s,y-h+8*s),(x,y-h-2*s),(x+20*s,y-h+8*s)],K,int(12*s))
        line([(x,y-h+50*s),(x-32*s,y-40*s),(x+32*s,y-40*s),(x,y-h+50*s)],BL,5); scrib(x-20*s,y-h+72*s,x+20*s,y-42*s,BL,5,9)
        line([(x-10*s,y-40*s),(x-10*s,y)],K,5); line([(x+10*s,y-40*s),(x+10*s,y)],K,5); line([(x-6*s,y-h+60*s),(x-40*s,y-h+84*s)],K,5); line([(x+6*s,y-h+60*s),(x+42*s,y-h+80*s)],K,5)
        for dx in(-8,8): circ(x+dx*s,y-h+22*s,1.5,K,4)
        line([(x-9*s,y-h+34*s),(x,y-h+(39 if smile else 32)*s),(x+9*s,y-h+34*s)],RD,4)
    def ground(c=GR,y=612): line([(20,y),(W-20,y+4)],c,8); [line([(x,y),(x+rng.normal(0,6),y-16)],c,5,.8,1) for x in range(30,W-20,24)]
    fn(dict(line=line,scrib=scrib,circ=circ,hero=hero,girl=girl,ground=ground,rng=rng))
    im[:]=np.clip(im,0,1); a=np.ones((H,W)); e=np.minimum.reduce([np.arange(W)[None]*np.ones((H,1)),np.arange(H)[:,None]*np.ones((1,W)),W-1-np.arange(W)[None]*np.ones((H,1)),H-1-np.arange(H)[:,None]*np.ones((1,W))]); a=(e>4+3*gf(rng.random((H,W)),6)*2).astype(float); im*=(.78+.22*np.clip(e/40,0,1))[...,None]
    for cx in(W*.5,): t=(abs(np.arange(W)[None]-cx)<34)*(np.arange(H)[:,None]<30+rng.random()*6); im[:]=np.where(t[...,None],im*.35+np.array([.72,.7,.58])*.62,im)
    P=512; x=Image.fromarray((np.dstack([im,a])*255).astype('u1'),'RGBA').resize((P,P),Image.LANCZOS); x.save(O+f'crayon_{n}.png'); return x.resize((280,342))
def d0(f): f['ground'](); f['hero'](220,610,430); f['girl'](392,610,175); [f['line']([(470+np.cos(t)*34,90+np.sin(t)*34),(470+np.cos(t)*62,90+np.sin(t)*62)],YE,7) for t in np.linspace(0,5.6,8)]; f['circ'](470,90,26,YE,9)
def d1(f):   # everything that follows him
    f['hero'](280,560,300); [f['line']([(280+np.cos(t)*(170+30*np.sin(9*t)),390+np.sin(t)*(215+20*np.sin(7*t))) for t in np.linspace(k,k+5.9,46)],OR,6,.7,1) for k in(0,.4,.9)]
    for x,y in((110,110),(420,90)): f['scrib'](x-34,y-14,x+34,y+16,GY,7,8); f['line']([(x+30,y),(x+86,y-6)],GY,7); f['line']([(x-62,y-32),(x+62,y-30)],K,5); f['line']([(x,y-30),(x,y-14)],K,4)
    f['line']([(30,640),(80,672),(230,672),(262,640),(30,640)],BL,7); f['line']([(130,640),(130,604),(176,604),(176,640)],BL,6); f['line']([(12,676),(60,668),(120,678),(200,668),(270,678),(550,670)],BL,6)
def d2(f):   # the big lizard behind the wall
    f['scrib'](120,250,440,430,BR,10,9); f['line']([(440,300),(540,330),(545,372),(440,400)],BR,12); f['line']([(120,330),(30,400),(14,470)],BR,16); [f['line']([(x,430),(x-14,540)],BR,16) for x in(150,215,350,410)]
    f['circ'](478,325,9,RD,8); [f['line']([(452+i*14,372),(459+i*14,392),(466+i*14,372)],K,4) for i in range(6)]; [f['line']([(130+i*34,252),(146+i*34,214),(162+i*34,252)],GR,7) for i in range(9)]
    [f['line']([(x,150),(x+f['rng'].normal(0,3),620)],GY,7) for x in range(40,550,62)]; f['girl'](90,668,96,False)
def d3(f):   # her room
    f['line']([(60,90),(500,90),(500,560),(60,560),(60,90)],K,9); f['line']([(320,170),(460,170),(460,300),(320,300),(320,170)],BL,7)
    for x in(358,422): f['circ'](x,215,14,K,4); f['line']([(x-18,298),(x-16,236),(x+16,236),(x+18,298)],GY,6)
    f['line']([(90,470),(240,470),(240,520),(90,520),(90,470)],PK,8); f['scrib'](96,474,236,516,PK,6,9); f['girl'](345,550,150,False); f['line']([(110,130),(110,240)],K,4); [f['line']([(100+i*13,130+40*j),(100+i*13,158+40*j)],K,4,.8,1) for j in range(6) for i in range(9)]
def d4(f):   # he comes back
    f['hero'](290,620,520,RD); [f['line']([(20+i*34,20+f['rng'].normal(0,5)),(50+i*34,64+f['rng'].normal(0,18))],K,8) for i in range(16)]; [f['line']([(x,650),(x+f['rng'].normal(0,10),610),(x+18,650)],OR,8) for x in range(30,530,30)]
o=Image.new('RGB',(1400,342),(90,95,90))
for i,fn in enumerate((d0,d1,d2,d3,d4)): x=make(i,fn); o.paste(x,(i*280,0),x)
o.save('_draw.jpg',quality=88)
