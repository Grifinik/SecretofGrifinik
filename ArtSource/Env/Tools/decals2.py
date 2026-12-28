# more decals made by script (own work): floor paint, stencils, posters, grime, oil, puddles, claw marks -> T_Decal_<Name>_BC.png / _R.png
import numpy as np,os,sys,zlib
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from scipy.ndimage import gaussian_filter as gf,zoom
O='/home/user/SecretofGrifinik/ArtSource/Env/Decals/'; ONLY=set(sys.argv[1:]); DONE=[]
F='/usr/share/fonts/truetype/'
FN={'n':F+'liberation/LiberationSans-Bold.ttf','b':F+'dejavu/DejaVuSans-Bold.ttf','m':F+'liberation/LiberationMono-Bold.ttf','r':F+'liberation/LiberationSans-Regular.ttf','c':F+'crosextra/Carlito-Bold.ttf'}
font=lambda k,s: ImageFont.truetype(FN[k],int(s))
lin=lambda *c: (np.array(c)/255.)**2.2
def noise(w,h,seed,cell=256,o=5,asp=(1,1)):      # fractal noise 0..1, cell = size of the biggest blobs in pixels
    r=np.random.default_rng(seed); s=np.zeros((h,w),np.float32)
    for i in range(o):
        cx,cy=max(2,cell*asp[0]/2**i),max(2,cell*asp[1]/2**i); g=r.random((int(h/cy)+4,int(w/cx)+4)); z=zoom(g,(cy,cx),order=1 if min(cx,cy)<4 else 3)[:h,:w]; s+=(z-.5).astype(np.float32)/2**(i*.8)
    s=(s-s.mean())/(s.std()+1e-6); return np.clip(.5+s*.22,0,1)
sm=lambda a,b,x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def want(n): return not ONLY or n in ONLY
def save(n,rgb,a,r):      # rgb linear
    h,w=a.shape; rgb=np.broadcast_to(np.asarray(rgb,np.float32),(h,w,3)); r=np.broadcast_to(r,(h,w))
    Image.fromarray((np.dstack([np.clip(rgb,0,1)**(1/2.2),np.clip(a,0,1)])*255+.5).astype('u1'),'RGBA').save(O+f'T_Decal_{n}_BC.png'); Image.fromarray((np.clip(r,0,1)*255).astype('u1')).save(O+f'T_Decal_{n}_R.png'); DONE.append(n)
def worn(m,seed,amount=.35,cell=120):      # paint that is chipped and walked thin
    h,w=m.shape; big=noise(w,h,seed,cell*3); fine=noise(w,h,seed+1,18,3); sc=noise(w,h,seed+2,40,3,(6,.35))
    k=.55*big+.45*fine; keep=sm(amount-.07,amount+.07,k)*(1-.8*sm(.80,.86,sc)); thin=.72+.28*sm(.3,.7,big)
    return m*keep*thin
def paint(n,m,col,seed,amount=.35,rough=.55,cell=120):
    if not want(n): return
    h,w=m.shape; g=noise(w,h,seed+5,200); a=worn(m,seed,amount,cell); save(n,np.asarray(col)[None,None]*(.72+.5*g)[...,None],a*.95,rough+.2*g)
def mask(w,h,fn):      # drawn at double size
    im=Image.new('L',(w*2,h*2),0); fn(ImageDraw.Draw(im),w*2,h*2); return np.asarray(im.resize((w,h),Image.LANCZOS),np.float32)/255
STEN='ABDEGHKMNOPQRSUVWXZ0234689&'
def sten(d,xy,t,f,px,fill=255,track=.04,anchor='m',bridge=True):      # stencil letters: bridges through the closed ones
    ft=font(f,px); W=[ft.getlength(c)+px*track for c in t]; x=xy[0]-(sum(W)/2 if anchor=='m' else 0); y=xy[1]-px*.36
    for c,w in zip(t,W):
        l,tp,r,b=ft.getbbox(c); d.text((x,y-px*.18),c,font=ft,fill=fill)
        if bridge and c in STEN: g=px*.055; q=x+(l+r)/2; d.rectangle((q-g/2,y-px*.3,q+g/2,y+px*1.1),fill=0)
        x+=w
def fit(t,f,px,wmax,track=.04):
    w=sum(font(f,px).getlength(c)+px*track for c in t); return px*min(1,wmax/w)
YEL=lin(214,164,34); WHT=lin(206,204,192); BLK=lin(24,24,25); RED=lin(150,30,22); GRN=lin(40,120,78)
# ------------------------------------------------------------------ floor paint
paint('LineYellow',mask(2048,64,lambda d,w,h:d.rectangle((0,h*.08,w,h*.92),fill=255)),YEL,10,.36)
paint('LineWhite',mask(2048,64,lambda d,w,h:d.rectangle((0,h*.08,w,h*.92),fill=255)),WHT,11,.38)
paint('LineRed',mask(2048,64,lambda d,w,h:d.rectangle((0,h*.08,w,h*.92),fill=255)),RED,12,.36)
if want('HazardLine'):
    w,h=2048,128; m=mask(w,h,lambda d,W,H:d.rectangle((0,H*.04,W,H*.96),fill=255)); x,y=np.meshgrid(np.arange(w),np.arange(h)); t=((x+y)/128.)%1; s=sm(.49,.51,t)*(1-sm(.99,1,t)); g=noise(w,h,21,200)
    save('HazardLine',(YEL*(1-s[...,None])+BLK*s[...,None])*(.75+.45*g)[...,None],worn(m,20,.34)*.96,.52+.2*g)
def keep(d,w,h):
    e=h*.06; d.rectangle((0,0,w,h),fill=255); d.rectangle((e,e,w-e,h-e),fill=0)
    for i in range(-int(h/40)-2,int(w/40)+2,2): d.polygon([(i*40+0,h-e),(i*40+40*.55,h-e),(i*40+40*.55+h,e),(i*40+h,e)],fill=255)
    d.rectangle((0,0,w,e),fill=255); d.rectangle((0,h-e,w,h),fill=255); d.rectangle((0,0,e,h),fill=255); d.rectangle((w-e,0,w,h),fill=255); d.rectangle((w*.13,h*.27,w*.87,h*.73),fill=0); sten(d,(w/2,h*.5),'KEEP CLEAR','n',fit('KEEP CLEAR','n',h*.33,w*.70))
paint('KeepClear',mask(1024,512,keep),YEL,30,.36)
paint('Arrow',mask(512,1024,lambda d,w,h:d.polygon([(w/2,h*.03),(w*.95,h*.40),(w*.68,h*.40),(w*.68,h*.97),(w*.32,h*.97),(w*.32,h*.40),(w*.05,h*.40)],fill=255)),WHT,31,.38)
def bay(d,w,h):
    e=w*.028
    for a,b in((0,0),(1,0),(0,1),(1,1)):
        x0,y0=a*(w-w*.24),b*(h-h*.24); d.rectangle((x0,b*(h-e),x0+w*.24,b*(h-e)+e),fill=255); d.rectangle((a*(w-e),y0,a*(w-e)+e,y0+h*.24),fill=255)
paint('BayCorners',mask(1024,1024,bay),YEL,32,.36)
for i in range(1,5): paint(f'Num_{i}',mask(512,512,lambda d,w,h:sten(d,(w/2,h/2),str(i),'n',h*1.02)),WHT,33+i,.37)
# ------------------------------------------------------------------ stencils on walls: room and sector names
BLU=lin(46,66,72); STC=lin(38,42,40)
def name(n,t,col=STC,w=2048,h=256,sub=None,px=.92):
    def f(d,W,H):
        if sub: sten(d,(W/2,H*.36),t,'n',fit(t,'n',H*.72,W*.97)); sten(d,(W/2,H*.85),sub,'n',fit(sub,'n',H*.25,W*.9),track=.12)
        else: sten(d,(W/2,H*.5),t,'n',fit(t,'n',H*px*1.2,W*.97))
    paint(n,mask(w,h,f),col,zlib.crc32(n.encode())%9999,.33,.6,150)
for n,t in (('St_Cafeteria','CAFETERIA'),('St_Lab','RESEARCH LAB'),('St_Generator','GENERATOR HALL'),('St_Reactor','REACTOR CONTROL'),('St_Dormitory','DORMITORY'),('St_Medical','MEDICAL BAY'),('St_Quarters','STAFF QUARTERS'),('St_Armory','ARMORY'),('St_Lobby','STAFF ONLY'),('St_Containment','CONTAINMENT'),('St_Silence','QUIET PLEASE')): name(n,t)
name('St_Hangar','HANGAR 1'); name('St_Range','FIRING RANGE'); name('St_Deck','DECK 1'); name('St_NoSmoking','NO OPEN FLAME',RED); name('St_Yard','LOADING YARD')
for n,a,b in (('Sector_A','A','SECTOR'),('Sector_B','B','SECTOR'),('Sector_C','C','SECTOR'),('Sector_D','D','SECTOR')):
    def f(d,w,h,a=a,b=b): sten(d,(w/2,h*.16),b,'n',h*.2,track=.08); d.rectangle((w*.06,h*.30,w*.94,h*.325),fill=255); sten(d,(w/2,h*.66),a,'n',h*.72)
    paint(n,mask(1024,1024,f),STC,zlib.crc32(n.encode())%999,.33,.6,150)
if want('Emblem') and os.path.exists('/mnt/project-files/logos/oxwell_logo_on_dark.png'):      # Oxwell's emblem, painted on a steel wall
    im=Image.open('/mnt/project-files/logos/oxwell_logo_on_dark.png').convert('RGBA').crop((87,18,938,958)).resize((1024,1024),Image.LANCZOS); A=np.asarray(im,np.float32)/255; save('Emblem',A[...,:3]**2.2*.8,worn(A[...,3],77,.33,160)*.96,.55)
# ------------------------------------------------------------------ printed signs and posters
def sheet(w,h,seed,im,edge=.012,rough=.55,fade=.18,torn=0,name_=None):      # an image as an old print: folds, stains, worn corners
    A=np.asarray(im.convert('RGB').resize((w,h),Image.LANCZOS),np.float32)/255; g=noise(w,h,seed,300); f=noise(w,h,seed+1,20,3); y,x=np.mgrid[0:h,0:w]; u,v=x/w,y/h
    c=A**2.2; grey=c.mean(2,keepdims=True); c=c*(1-fade)+grey*fade; c=c*.80+.018; c*=(.80+.36*g)[...,None]
    for q in(.5,): c*=(1-.16*np.exp(-((v-q+.004*f)/.0035)**2)+.10*np.exp(-((v-q-.006)/.004)**2))[...,None]
    stain=sm(.70,.92,noise(w,h,seed+3,260)); c*=(1-stain[...,None]*np.array([.18,.30,.45])); e=np.minimum(np.minimum(u,1-u)*w/h if w<h else np.minimum(u,1-u),np.minimum(v,1-v)); c*=(1-.35*np.exp(-(e/.012)**2))[...,None]
    a=sm(0,.004,e-.0035-(f-.5)*edge)
    for cx,cy in((0,0),(1,0),(0,1),(1,1)):
        r=np.random.default_rng(seed*7+int(cx*2+cy)); k=r.random()
        if k<.35+torn: d=abs(u-cx)*w/h+abs(v-cy); a*=sm(0,.004,d-.05-.10*k-(f-.5)*.03)
    save(name_,c,a,rough+.15*g)
def para(d,x,y,w,n,px,col,seed,lead=1.9):      # lines of small text that is only hinted at
    r=np.random.default_rng(seed)
    for i in range(n):
        X=x; end=x+w*(1 if i<n-1 else .55)
        while X<end: l=px*r.uniform(1.0,4.2); d.rectangle((X,y+i*px*lead,min(X+l,end),y+i*px*lead+px*.62),fill=col); X+=l+px*.6
def poster(n,fn,seed,w=1024,h=1024,**k):
    if not want(n): return
    W,H=1200,1700; im=Image.new('RGB',(W,H),(200,194,176)); fn(ImageDraw.Draw(im),W,H,im); sheet(w,h,seed,im,name_=n,**k)
def T(d,x,y,t,f,px,col,wmax=None,anchor='mm'): px=px if wmax is None else px*min(1,wmax/font(f,px).getlength(t)); d.text((x,y),t,font=font(f,px),fill=col,anchor=anchor)
def p1(d,W,H,im):      # an eye that sees everything
    d.rectangle((0,0,W,H),fill=(28,52,58)); d.rectangle((60,60,W-60,H-60),outline=(214,204,176),width=10); cx,cy=W/2,680
    P=[(cx+520*np.cos(t),cy-300*np.sin(t)*abs(np.sin(t))**.35) for t in np.linspace(0,2*np.pi,90)]; d.polygon(P,fill=(214,204,176)); d.ellipse((cx-250,cy-250,cx+250,cy+250),fill=(190,82,36)); d.ellipse((cx-120,cy-120,cx+120,cy+120),fill=(20,24,26)); d.ellipse((cx+40,cy-110,cx+110,cy-40),fill=(226,220,200))
    for i in range(7): t=np.radians(150-20*i); d.line([(cx+560*np.cos(t),cy-350*np.sin(t)),(cx+650*np.cos(t),cy-470*np.sin(t))],fill=(214,204,176),width=16)
    T(d,W/2,1180,'NEVER BLINK','n',190,(214,204,176),W-200); T(d,W/2,1330,'WATCH THE GLASS. LOG EVERYTHING.','n',60,(190,82,36),W-200); T(d,W/2,1540,'FACILITY SAFETY OFFICE','n',44,(150,160,150))
poster('Poster_1',p1,101)
def p2(d,W,H,im):      # door closing behind you
    d.rectangle((0,0,W,H),fill=(188,60,36)); d.polygon([(330,300),(870,300),(870,1120),(330,1120)],fill=(24,24,26)); d.polygon([(330,300),(600,380),(600,1200),(330,1120)],fill=(222,212,184)); d.ellipse((545,760,580,795),fill=(24,24,26)); d.ellipse((690,560,770,640),fill=(222,212,184)); d.polygon([(680,660),(780,660),(800,900),(770,1110),(740,1110),(730,920),(720,1110),(690,1110),(660,900)],fill=(222,212,184))
    T(d,W/2,170,'CLOSE IT','n',200,(222,212,184),W-160); T(d,W/2,1330,'BEHIND YOU.','n',170,(222,212,184),W-160); T(d,W/2,1480,'EVERY DOOR. EVERY TIME.','n',70,(24,24,26),W-200); T(d,W/2,1620,'FACILITY SAFETY OFFICE','n',40,(90,24,16))
poster('Poster_2',p2,102)
def p3(d,W,H,im):      # what to do in an alarm
    d.rectangle((0,0,W,H),fill=(206,200,182)); d.rectangle((0,0,W,300),fill=(170,40,30)); T(d,W/2,150,'WHEN THE ALARM SOUNDS','n',110,(226,220,204),W-120)
    for i,(a,b) in enumerate((('STOP','Leave your work where it is.'),('LISTEN','The speakers tell you which way is safe.'),('HIDE','Use a locker. Close it. Breathe slowly.'),('WAIT','Do not open the door for a voice you know.'))):
        y=420+i*290; d.ellipse((90,y,290,y+200),fill=(40,60,66)); T(d,190,y+100,str(i+1),'n',140,(226,220,204)); T(d,340,y+60,a,'n',110,(40,44,46),anchor='lm'); T(d,340,y+155,b,'r',46,(60,62,62),W-420,'lm')
    T(d,W/2,1640,'PROCEDURE 7   REV. 12','m',40,(120,114,100))
poster('Poster_3',p3,103)
def p4(d,W,H,im):      # talking is dangerous
    d.rectangle((0,0,W,H),fill=(222,176,62)); d.ellipse((330,330,870,980),fill=(34,34,36)); d.rectangle((560,300,640,1010),fill=(222,176,62)); d.polygon([(470,900),(730,900),(760,1160),(440,1160)],fill=(34,34,36))
    d.rounded_rectangle((575,420,625,960),24,fill=(208,90,40)); T(d,W/2,180,'SILENCE SAVES','n',150,(34,34,36),W-140); T(d,W/2,1290,'WHAT YOU SAW HERE','n',100,(34,34,36),W-160); T(d,W/2,1420,'STAYS HERE','n',160,(170,44,24),W-160); T(d,W/2,1610,'INTERNAL SECURITY','n',44,(110,80,24))
poster('Poster_4',p4,104)
def p5(d,W,H,im):      # Oxwell's recruiting poster for Mission 2
    d.rectangle((0,0,W,H),fill=(26,27,30)); 
    for i in range(9): d.polygon([(W/2,820),(W/2+1500*np.cos(np.radians(20*i-4)),820-1500*np.sin(np.radians(20*i-4))),(W/2+1500*np.cos(np.radians(20*i+6)),820-1500*np.sin(np.radians(20*i+6)))],fill=(62,16,16))
    p='/mnt/project-files/logos/oxwell_logo_on_dark.png'
    if os.path.exists(p): L=Image.open(p).convert('RGBA').crop((87,18,938,958)).resize((600,663),Image.LANCZOS); im.paste(L,(300,420),L)
    T(d,W/2,230,'ORDER','n',250,(206,196,170),W-200); T(d,W/2,1250,'BEGINS WITH','n',120,(206,196,170),W-240); T(d,W/2,1400,'OBEDIENCE','n',190,(178,40,32),W-160); T(d,W/2,1600,'OXWELL SECURITY DIVISION','n',46,(140,132,116),W-200)
poster('Poster_5',p5,105)
def p6(d,W,H,im):      # weapon care: exploded rifle drawing
    d.rectangle((0,0,W,H),fill=(196,192,176)); T(d,W/2,140,'KEEP IT CLEAN','n',150,(36,38,40),W-160); K=(48,52,54)
    for (x,y,a,b) in((160,420,520,60),(700,400,340,100),(200,620,260,150),(520,640,420,70),(980,620,90,190),(230,880,110,230),(420,900,480,46),(960,900,120,120)): d.rounded_rectangle((x,y,x+a,y+b),16,outline=K,width=9); d.line((x+a/2,y+b,x+a/2,y+b+50),fill=(150,40,30),width=5); T(d,x+a/2,y+b+76,str(1+int(x*7+y)%9),'n',40,(150,40,30))
    for i in range(3): para(d,150,1220+i*140,900,3,20,(84,84,80),i)
poster('Poster_6',p6,106)
def notices(n,seed):
    if not want(n): return
    W,H=1024,512; r=np.random.default_rng(seed); im=Image.new('RGBA',(W,H),(0,0,0,0)); x=30
    for i in range(6):
        w,h=int(r.integers(120,190)),int(r.integers(170,250)); c=[(206,202,188),(214,196,120),(206,202,188),(170,196,204),(206,202,188),(204,160,150)][i%6]; p=Image.new('RGBA',(w+8,h+8),(0,0,0,0)); d=ImageDraw.Draw(p); d.rectangle((4,4,w,h),fill=c+(255,)); d.rectangle((14,14,w*.75,30),fill=(50,50,54,255))
        if i%3==1: d.rectangle((16,44,w-16,h*.55),fill=(90,92,92,255)); para(d,16,h*.62,w-34,4,7,(80,80,82,255),i+seed)
        else: para(d,16,46,w-34,int((h-70)/14),7,(84,84,86,255),i+seed)
        if i==4: d.ellipse((w*.45,h*.6,w*.9,h*.85),outline=(160,36,28,255),width=5)
        d.ellipse((w/2-6,8,w/2+6,20),fill=(150,40,30,255)); p=p.rotate(float(r.normal(0,4)),expand=True,resample=Image.BICUBIC); im.alpha_composite(p,(min(x,W-p.width),int(r.integers(6,max(7,H-p.height-6))))); x+=int(w*.92)
    A=np.asarray(im,np.float32)/255; g=noise(W,H,seed,200); save(n,A[...,:3]**2.2*(.62+.4*g)[...,None],A[...,3],.8)
notices('Notices_A',201); notices('Notices_B',202)
def plan(d,W,H,im):      # evacuation plan of a made-up floor
    d.rectangle((0,0,W,H),fill=(214,210,196)); d.rectangle((0,0,W,190),fill=(34,96,66)); T(d,W/2,95,'EVACUATION PLAN','n',110,(222,220,206),W-120); K=(60,62,64); r=np.random.default_rng(5)
    for i in range(5):
        for j in range(6):
            x,y=110+i*200,270+j*170; a,b=170+(r.random()<.3)*30,140; d.rectangle((x,y,x+a,y+b),outline=K,width=6); 
            if r.random()<.5: d.rectangle((x+20,y+20,x+60,y+50),outline=(130,130,126),width=4)
    d.line([(300,1250),(300,770),(700,770),(700,430),(1080,430)],fill=(40,140,90),width=16,joint='curve'); d.polygon([(1060,395),(1130,430),(1060,465)],fill=(40,140,90)); d.ellipse((270,1220,330,1280),fill=(180,40,30)); T(d,340,1330,'YOU ARE HERE','n',44,(180,40,30),anchor='lm'); para(d,110,1420,980,6,20,(110,108,100),3)
poster('Plan',plan,107)
def sign(n,fn,seed,w=512,h=512):
    if not want(n): return
    im=Image.new('RGBA',(1024,1024),(0,0,0,0)); fn(ImageDraw.Draw(im),1024); A=np.asarray(im.resize((w,h),Image.LANCZOS),np.float32)/255; g=noise(w,h,seed,120); a=A[...,3]*(1-.9*sm(.82,.86,noise(w,h,seed+1,22,4))); save(n,A[...,:3]**2.2*(.62+.4*g)[...,None],a,.4+.2*g)
def tri(d,N,fn): d.polygon([(N/2,30),(N-20,N-90),(20,N-90)],fill=(22,22,22,255)); d.polygon([(N/2,110),(N-90,N-130),(90,N-130)],fill=(214,164,34,255)); fn(d)
K=(22,22,22,255)
sign('Warn_Volt',lambda d,N:tri(d,N,lambda d:d.polygon([(560,300),(400,620),(510,620),(450,850),(650,540),(535,540),(610,300)],fill=K)),301)
def rad(d):
    c=(512,640)
    for i in range(3): d.pieslice((c[0]-190,c[1]-190,c[0]+190,c[1]+190),240+120*i,300+120*i,fill=K)
    d.ellipse((c[0]-62,c[1]-62,c[0]+62,c[1]+62),fill=(214,164,34,255)); d.ellipse((c[0]-38,c[1]-38,c[0]+38,c[1]+38),fill=K)
sign('Warn_Rad',lambda d,N:tri(d,N,rad),302)
sign('Warn_Danger',lambda d,N:tri(d,N,lambda d:(d.polygon([(466,330),(558,330),(540,690),(484,690)],fill=K),d.ellipse((464,730,560,826),fill=K))),303)
def mand(d,N): d.ellipse((60,60,964,964),fill=(30,78,132,255)); d.ellipse((270,330,754,860),fill=(214,214,206,255)); d.rectangle((250,560,774,640),fill=(30,78,132,255)); d.rounded_rectangle((280,480,500,650),50,outline=(30,78,132,255),width=26,fill=(214,214,206,255)); d.rounded_rectangle((524,480,744,650),50,outline=(30,78,132,255),width=26,fill=(214,214,206,255))
sign('Warn_Eyes',mand,304)
def fire(d,N): d.rectangle((40,40,984,984),fill=(160,32,24,255)); d.rounded_rectangle((420,360,640,880),60,fill=(214,210,200,255)); d.rectangle((490,250,570,370),fill=(214,210,200,255)); d.line([(500,270),(330,300),(300,520)],fill=(214,210,200,255),width=40)
sign('Warn_Fire',fire,305)
# ------------------------------------------------------------------ wear and dirt
if want('Streaks_A') or want('Streaks_B'):
    for n,sd,col in (('Streaks_A',41,lin(52,46,38)),('Streaks_B',42,lin(40,42,40))):      # water running down from the ceiling; the top is the upper edge
        w=h=1024; y=np.linspace(0,1,h)[:,None]; x=np.linspace(0,1,w)[None]; c=noise(w,1,sd,60,5)[0][None]; ln=.25+.75*noise(w,1,sd+1,90,5)[0][None]; f=noise(w,h,sd+2,26,3,(.6,9)); g=noise(w,h,sd+3,300)
        a=sm(.46,.72,c)*(1-sm(ln*.55,ln*1.05,y))*(.45+.8*f)+.55*np.exp(-(y/.05)**2)*(.5+g); a*=sm(0,.10,np.minimum(x,1-x)+.05*(g-.5)); save(n,np.ones((h,w,3))*col,np.clip(a,0,1)*.62,.75)
if want('RustLeak'):
    w,h=512,1024; y=np.linspace(0,1,h)[:,None]; x=np.linspace(-1,1,w)[None]; r=np.random.default_rng(51); a=np.zeros((h,w))
    for _ in range(26): c=r.normal(0,.28); wd=r.uniform(.01,.045); L=r.uniform(.25,.95); a=np.maximum(a,np.exp(-((x-c-.02*np.sin(y*9+c*20))/(wd*(1+y)))**2)*(1-sm(L*.4,L,y))*r.uniform(.4,1))
    f=noise(w,h,52,40,4,(.7,3)); a=np.clip(a*(.5+.8*f)+np.exp(-((x/.45)**2+(y/.05)**2))*.8,0,1); save('RustLeak',lin(92,56,34)*(.6+.8*f)[...,None],a*.72,.8)
def peel(n,seed):
    if not want(n): return
    w=h=1024; y,x=np.mgrid[0:h,0:w]/1024.*2-1; g=noise(w,h,seed,330,6); f=noise(w,h,seed+1,60,5); d=.62-np.hypot(x*1.0,y*1.15)+(g-.5)*1.25+(f-.5)*.18; m=sm(0,.012,d)
    sh=np.clip(gf(m,5)-gf(np.roll(np.roll(m,9,0),6,1),5),-1,1); pl=noise(w,h,seed+2,90,5); base=lin(112,108,98)*(.50+.75*pl)[...,None]; dark=np.exp(-(np.clip(d,0,9)/.03)**2); c=base*(1-.55*dark*sm(-.2,.6,-y+x*.4)[...]*1)[...,None]
    curl=sm(-.012,-.002,d)*(1-m)*sm(.35,.65,noise(w,h,seed+6,90,4)); c=np.where((curl>m)[...,None],lin(176,170,152)*1.0,c); br=sm(.62,.72,noise(w,h,seed+4,200,5))*sm(.10,.2,d); c=c*(1-br[...,None])+lin(112,84,68)*(.5+.7*pl)[...,None]*br[...,None]*1.0
    save(n,c,np.clip(m+curl*.65,0,1),.88)
peel('Peel_A',61); peel('Peel_B',64)
if want('Damp'):
    w=h=1024; y,x=np.mgrid[0:h,0:w]/1024.; g=noise(w,h,71,300,6); e=np.minimum(x,1-x)*2; top=.34+(g-.5)*.9+.35*(1-e); a=sm(0,.16,y-top)*sm(0,.12,e+(g-.5)*.12); ring=np.exp(-((y-top-.03)/.018)**2)*sm(0,.15,e); f=noise(w,h,72,16,3); mould=sm(.62,.78,f)*sm(.12,.4,y-top)*.8
    save('Damp',lin(62,56,40)*(1-.7*mould)[...,None],np.clip(a*.42+ring*.35+mould*a*.4,0,1),.7)
if want('Scuffs'):
    w=h=1024; r=np.random.default_rng(81); im=Image.new('L',(w*2,h*2),0); d=ImageDraw.Draw(im)
    for _ in range(150):
        x,y=r.normal(1024,420,2); t=r.normal(.35,.9); L=r.uniform(20,170); k=r.normal(0,.5); P=[(x+L*s*np.cos(t+k*s),y+L*s*np.sin(t+k*s)) for s in np.linspace(0,1,8)]; d.line(P,fill=int(r.integers(70,220)),width=int(r.integers(2,14)))
    a=np.asarray(im.resize((w,h),Image.LANCZOS),np.float32)/255; n=noise(w,h,82,10,3); a=gf(a,.8)*sm(.3,.6,n); g=noise(w,h,83,300); y,x=np.mgrid[0:h,0:w]/512.-1; a=np.clip(a*.8+sm(.45,.8,g)*.20,0,1)*(1-sm(.75,.99,np.hypot(x,y))); save('Scuffs',np.ones((h,w,3))*lin(28,27,26),a*.85,.62)
if want('CartTracks'):
    w,h=2048,512; r=np.random.default_rng(91); y,x=np.mgrid[0:h,0:w].astype(np.float32); a=np.zeros((h,w),np.float32)
    for i in range(5):
        c=h*.5+r.normal(0,60); am=r.uniform(8,40); fr=r.uniform(.6,1.6); ph=r.uniform(0,6); s,e=sorted(r.uniform(-.1,1.1,2)); e=max(e,s+.45)
        for o in(-52,52): l=c+o+am*np.sin(x/w*6.28*fr+ph); a=np.maximum(a,np.exp(-((y-l)/r.uniform(5,9))**4)*sm(s,s+.12,x/w)*(1-sm(e-.12,e,x/w))*r.uniform(.3,.75))
    a*=.35+.9*noise(w,h,92,30,4,(4,.6)); u=x/w; a*=sm(0,.06,np.minimum(u,1-u)); save('CartTracks',np.ones((h,w,3))*lin(24,23,22),np.clip(a,0,1)*.8,.6)
if want('TyreMarks'):
    w,h=2048,1024; y,x=np.mgrid[0:h,0:w].astype(np.float32); u=x/w; a=np.zeros((h,w),np.float32)
    for c0,b,o_ in((300,420,0),(700,420,0),(380,-180,0)):
        l=c0+b*u**2; q=(y-l)/46; tread=.55+.45*np.sign(np.sin((x+abs(y-l)*1.2)/9)); a=np.maximum(a,np.exp(-q**6)*tread*(1-.55*np.exp(-(q/.12)**2))*(.45 if c0!=380 else .22))
    a*=(.3+1.0*noise(w,h,93,120,5))*sm(0,.12,np.minimum(u,1-u)); save('TyreMarks',np.ones((h,w,3))*lin(18,18,18),np.clip(a,0,1)*.85,.65)
if want('Oil_A') or want('Oil_B'):
    for n,sd in(('Oil_A',111),('Oil_B',112)):
        w=h=1024; y,x=np.mgrid[0:h,0:w]/512.-1; g=noise(w,h,sd,420,6); d=.42-np.hypot(x*(1.1 if sd%2 else .85),y)+(g-.5)*.9; r=np.random.default_rng(sd); halo=sm(-.22,.0,d)*.34*(.6+.8*noise(w,h,sd+5,120))
        for _ in range(26): c=r.normal(0,.5,2); q=r.uniform(.006,.028); d=np.maximum(d,q-np.hypot(x-c[0],y-c[1]))
        m=sm(0,.02,d); rim=sm(.80,.97,np.maximum(abs(x),abs(y))); a=np.clip(m*.86+halo*(1-m),0,1)*(1-rim); save(n,lin(17,14,11)*(1+.6*(1-m))[...,None],a,.16+.55*(1-m)+.08*g)
if want('Puddle_A') or want('Puddle_B'):
    for n,sd in(('Puddle_A',121),('Puddle_B',122)):
        w=h=1024; y,x=np.mgrid[0:h,0:w]/512.-1; g=noise(w,h,sd,460,5); d=.50-np.hypot(x*.92,y*1.1)+(g-.5)*1.3; e=sm(.82,.98,np.maximum(abs(x),abs(y))); m=sm(-.01,.05,d)*(1-e); wet=sm(-.14,.0,d)*(1-e)*.35; save(n,lin(30,32,30)*np.ones((h,w,3)),np.clip(m*.62+wet*(1-m),0,1),.04+.5*(1-m))
if want('Drain'):
    N=512; y,x=np.mgrid[0:N,0:N]/N; e=np.minimum(np.minimum(x,1-x),np.minimum(y,1-y)); a=sm(.03,.04,e); fr=sm(.03,.045,e)*(1-sm(.105,.115,e)); sl=(sm(.25,.32,(x*9)%1)*(1-sm(.70,.77,(x*9)%1)))*(sm(.115,.13,e)); br=np.exp(-((y-.5)/.018)**2); g=noise(N,N,131,60,5); s=sl*(1-br)
    c=lin(112,108,100)*(.45+.8*g)[...,None]; c=c*(1-s[...,None])+lin(8,8,8)*s[...,None]; rust=sm(.55,.75,g); c=c*(1-.6*rust[...,None]*(1-s[...,None]))+lin(96,52,26)*(.6*rust*(1-s))[...,None]; dirt=np.exp(-((e-.03)/.03)**2)*.5*(e<.04); save('Drain',c,np.clip(a+dirt,0,1),.4+.4*rust+.3*s)
if want('Patch'):      # a repaired square of concrete with a steel plate look around it
    N=1024; y,x=np.mgrid[0:N,0:N]/N; g=noise(N,N,141,300,6); f=noise(N,N,142,14,3); e=np.minimum(np.minimum(x,1-x),np.minimum(y,1-y)); d=e-.05-(g-.5)*.05; a=sm(0,.01,d)*.75; seam=np.exp(-(d/.010)**2); save('Patch',lin(84,85,81)*(.6+.55*g+.15*f)[...,None]*(1-.75*seam)[...,None],a,.85)
if want('Claws'):      # four long gouges in plaster and steel
    w=h=1024; im=Image.new('L',(w*2,h*2),0); d=ImageDraw.Draw(im); r=np.random.default_rng(151)
    for i in range(4):
        x0=430+i*330; L=[1450,1750,1650,1250][i]; P=[]
        for s in np.linspace(0,1,40): P.append((x0+330*s*s-120*s+r.normal(0,5),150+(60*abs(i-1.4))+L*s))
        for (a_,b_),s in zip(zip(P,P[1:]),np.linspace(0,1,39)): d.line([a_,b_],fill=255,width=int(8+58*np.sin(np.pi*min(1,s*1.02+.03))**.8*(1-.45*s)))
    m=np.asarray(im.resize((w,h),Image.LANCZOS),np.float32)/255; f=noise(w,h,152,34,4); core=sm(.55,.75,gf(m,2)+(f-.5)*.35); chip=sm(.18,.34,gf(m,9)+(f-.5)*.55); c=lin(150,144,130)*(.5+.7*f)[...,None]; dk=gf(core,2.5)*sm(.4,.7,noise(w,h,153,60,4,(.4,4))+.2); c=c*(1-core[...,None])+lin(20,18,17)*core[...,None]; save('Claws',c,np.clip(np.maximum(core,chip*.9)+sm(.02,.14,gf(m,24))*.22,0,1),.9)
if want('HandSmear'):      # a bloody hand dragged along the wall
    w=h=1024; im=Image.new('L',(w,h),0); d=ImageDraw.Draw(im); r=np.random.default_rng(161); cx,cy=250,330; d.ellipse((cx-86,cy-70,cx+86,cy+110),fill=255)
    for i,(a_,L) in enumerate(((-150,130),(-112,190),(-90,210),(-68,190),(-30,120))): t=np.radians(a_); p=(cx+70*np.cos(t),cy+60*np.sin(t)); q=(cx+(70+L)*np.cos(t),cy+(60+L)*np.sin(t)*.95); d.line([p,q],fill=255,width=44); d.ellipse((q[0]-23,q[1]-23,q[0]+23,q[1]+23),fill=255)
    m=np.asarray(im,np.float32)/255; hand=gf(m,2); y,x=np.mgrid[0:h,0:w]; sme=np.zeros((h,w),np.float32); k=m.copy()
    for i in range(1,56): sh=np.roll(np.roll(m,int(i*11),1),int(i*4.5+.05*i*i),0); sh[:, :i*11]=0; sme=np.maximum(sme,sh*(1-i/56.)**1.3)
    st=noise(w,h,162,22,4,(9,.8)); f=noise(w,h,163,30,4); a=np.clip(np.maximum(hand*sm(.22,.5,f+.12),sme*sm(.38,.62,st)*.85),0,1)
    for _ in range(9): c=r.uniform(170,520); L=r.uniform(80,420); wd=r.uniform(3,6); a=np.maximum(a,np.exp(-((x-c)/wd)**2)*((y>cy+40)&(y<cy+40+L))*.8)
    e=np.minimum(np.minimum(x,w-1-x),np.minimum(y,h-1-y)); save('HandSmear',np.ones((h,w,3))*np.array([.075,.005,.004]),a*sm(0,30,e),.42)
if want('BulletHoles'):
    w=h=1024; y,x=np.mgrid[0:h,0:w].astype(np.float32); r=np.random.default_rng(171); core=np.zeros((h,w),np.float32); chip=core.copy(); dust=core.copy(); f=noise(w,h,172,26,4)
    for i in range(13):
        cx,cy=(r.normal(430,190),r.normal(470,150)) if i<9 else (r.uniform(120,900),r.uniform(120,900)); q=r.uniform(9,13); d=np.hypot(x-cx,y-cy); a_=np.arctan2(y-cy,x-cx); R_=q*r.uniform(2.2,4.2)*(1+.35*np.sin(a_*3+i)+.25*np.sin(a_*7+2*i)); core=np.maximum(core,1-sm(q*.8,q*1.15,d)); chip=np.maximum(chip,1-sm(R_*.86,R_*1.02,d+(f-.5)*14)); dust=np.maximum(dust,np.exp(-(d/(R_*2.1))**2)*.5)
    c=lin(150,146,136)*(.55+.6*f)[...,None]; c=c*(1-(dust*(1-chip))[...,None])+lin(52,50,47)*(dust*(1-chip))[...,None]; c=c*(1-core[...,None])+lin(10,10,10)*core[...,None]; save('BulletHoles',c,np.clip(np.maximum(chip,dust*.6),0,1),.9)
print(len(DONE),DONE)
if DONE:
    n=len(DONE); cols=8; o=Image.new('RGB',(cols*230,-(-n//cols)*230),(128,128,118))
    for i,k in enumerate(DONE):
        t=Image.open(O+f'T_Decal_{k}_BC.png'); q=226/max(t.size); t=t.resize((max(1,int(t.width*q)),max(1,int(t.height*q))),Image.LANCZOS); o.paste(t,(i%cols*230,i//cols*230),t)
    o.save(os.path.dirname(os.path.abspath(__file__))+'/_dec2.jpg',quality=90)
