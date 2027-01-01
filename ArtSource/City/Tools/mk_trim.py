"""One sheet for everything that isn't a big surface: glass, doors, frames, gutters, panels, signs. 1024 x 1024 cm on 4096 pixels."""
import json; from texlib import *; from PIL import ImageDraw,ImageFont,ImageFilter
S=4096; PX=4; W=(1024,1024); H_=np.zeros((S,S),np.float32); BC=np.zeros((S,S,3),np.float32)+.05; RO=np.full((S,S),.8,np.float32); ME=np.zeros((S,S),np.float32); MA=np.zeros((S,S),np.float32); AO=np.ones((S,S),np.float32); R={}
fine=noise(1.5,301,.4,W,n=S); mid=noise(20,302,1,W,n=S); big=noise(90,303,1.2,W,n=S); streak=noise(24,304,1,W,an=(3,.14),n=S); grain=noise(30,305,.8,W,an=(.06,3),n=S); vgrain=noise(30,306,.8,W,an=(3,.06),n=S); rustn=noise(14,307,.7,W,n=S)
def sw(name,x,y,w,h):
    R[name]=[x,y,w,h]; s=(slice(y*PX,(y+h)*PX),slice(x*PX,(x+w)*PX)); v,u=np.mgrid[0:h*PX,0:w*PX].astype(np.float32)/PX+.5/PX; return s,u,v,w,h
def put(s,bc,h=0,ro=.8,me=0,ma=0,ao=1): BC[s]=bc; H_[s]=h; RO[s]=ro; ME[s]=me; MA[s]=ma; AO[s]=ao
def rust(s): return mix(C(74,42,28),C(140,84,48),rustn[s])*(.5+.75*fine[s][...,None])
def edge(u,v,w,h): return np.minimum(np.minimum(u,w-u),np.minimum(v,h-v))
def peel(s,paint,under,amount,seed_field=None):
    f=.5*big[s]+.32*mid[s]+.18*fine[s] if seed_field is None else seed_field; off=sm(amount+.004,amount-.004,f); lip=sm(amount+.03,amount,f)*(1-off); return mix(paint,under,off),off,lip
# ---- glass: what you see in a dead window
def glass(k,kind):
    s,u,v,w,h=sw(f'Glass{k}',k*128,0,128,168); r=np.random.default_rng(400+k); inner=C(20,23,25)*(.5+.5*v[...,None]/h); bc=np.broadcast_to(inner,(*u.shape,3)).copy(); ro=np.full(u.shape,.10,np.float32); hh=np.zeros(u.shape,np.float32); me=0
    if kind=='curtain' or kind=='brown':
        c=C(150,146,134) if kind=='curtain' else C(104,76,54); fold=.5+.5*np.sin(u*.9+2.5*np.sin(u*.13+k)+.6*np.sin(v*.03)); open_=abs(u-w*(.5+.1*np.sin(v*.02)))<(10+8*np.sin(v*.017+1)); cu=c*(.18+.22*fold[...,None])*(.7+.5*mid[s][...,None]); bc=np.where(open_[...,None],bc,cu); hem=(v>h-14-4*np.sin(u*.4)); bc=np.where(hem[...,None]&True,inner,bc)
    if kind=='paper':
        im=Image.new('L',(w*PX,h*PX),0); d=ImageDraw.Draw(im); 
        for i in range(26):
            x,y=r.uniform(-10,w),r.uniform(-10,h); a=r.uniform(-.25,.25); q=[(0,0),(44,0),(44,58),(0,58)]; d.polygon([((x+p*np.cos(a)-t*np.sin(a))*PX,(y+p*np.sin(a)+t*np.cos(a))*PX) for p,t in q],fill=int(r.uniform(90,220)),outline=40)
        a=np.asarray(im,np.float32)/255; line=.82+.18*(np.mod(v,1.9)>.8); col=np.where((np.mod(u,16)<1.2),1,line); bc=np.where((a>.1)[...,None],C(150,136,108)*(a*col)[...,None]*(.5+.4*mid[s][...,None]),bc)
    if kind=='blind':
        sl=np.mod(v,5)/5; lim=h*.62+6*np.sin(u*.05); tilt=np.where(u>w*.55,(u-w*.55)*.18,0); vv=v-tilt; sl=np.mod(vv,5)/5; bl=C(150,148,138)*(.12+.28*sl[...,None]); bc=np.where((vv<lim)[...,None],bl,bc)
    film=np.clip(.10+.55*sm(.35,1,.5*big[s]+.5*mid[s])+.45*sm(26,2,edge(u,v,w,h)+12*(mid[s]-.5))+.35*sm(.6,1,streak[s]),0,1)*(.6+.6*fine[s]); dirt=C(112,110,102); bc=mix(bc,dirt,np.clip(film*.34,0,1)); ro=np.clip(ro+film*.5,0,1)
    if kind in('broken','gone','crack'):
        im=Image.new('L',(w*PX,h*PX),0); d=ImageDraw.Draw(im); lines=Image.new('L',im.size,0); dl=ImageDraw.Draw(lines); cx,cy=w*r.uniform(.35,.65)*PX,h*r.uniform(.3,.6)*PX; n=15; base={'broken':(.18,.42),'gone':(.55,.98),'crack':(.0,.03)}[kind]; an=np.sort(r.uniform(0,6.283,n)+0); pts=[]
        for i,a in enumerate(an):
            for t,f in ((0,1),(.5,.45 if kind!='gone' else .8)):
                b=a+(an[(i+1)%n]-a)%6.283*t; L_=r.uniform(*base)*f*(w*PX if kind!='gone' else w*PX*.9); pts.append((cx+np.cos(b)*L_,cy+np.sin(b)*L_*1.25))
            e=(cx+np.cos(a)*900,cy+np.sin(a)*900); m_=(cx+np.cos(a+.06)*260,cy+np.sin(a+.06)*260); dl.line([(cx,cy),m_,e],fill=255,width=2)
        d.polygon(pts,fill=255); hole=np.asarray(im,np.float32)/255; ln=np.asarray(lines.filter(ImageFilter.GaussianBlur(.7)),np.float32)/255; rim=np.asarray(im.filter(ImageFilter.MaxFilter(5)),np.float32)/255-hole; bc=mix(bc,C(190,200,200),np.clip(ln*.5*(1-hole)+rim*.6,0,1)); dark=C(9,9,10)*(.4+.9*mid[s][...,None]); bc=mix(bc,dark,hole); ro=mix(ro,.95,hole); hh=-1.2*hole+.1*ln
    put(s,bc,hh,ro)
for k,t in enumerate(['dark','curtain','broken','gone','crack','paper','blind','brown']): glass(k,t)
# ---- leaves of doors, boards, shutters
s,u,v,w,h=sw('Boards',0,168,128,168); r=np.random.default_rng(1); BC[s]=C(10,10,11); H_[s]=-1
for i in range(8):
    a=r.uniform(-.07,.07); y0=i*21+r.uniform(0,4); hw=r.uniform(7.5,9.8); d=v-(y0+10+(u-w/2)*a); on=(abs(d)<hw)&(u>r.uniform(0,5))&(u<w-r.uniform(0,5)) if r.random()>.1 else np.zeros_like(u,bool); g=np.roll(grain[s],int(r.integers(0,300)),0); c=mix(C(104,88,70),C(152,134,110),g)*r.uniform(.65,1.05)*(.75+.35*fine[s][...,None]); nail=(np.hypot(u-6,d-3)<.7)|(np.hypot(u-w+6,d+2)<.7); c=np.where(nail[...,None],C(40,34,30),c); ed=np.clip((hw-abs(d))/1.2,0,1); BC[s]=np.where(on[...,None],c*(.6+.4*ed[...,None]),BC[s]); H_[s]=np.where(on,1.5+r.uniform(0,1)+.25*g,H_[s]); RO[s]=.88
s,u,v,w,h=sw('BrickUp',128,168,128,168); row=np.floor(v/8).astype(int); x=u/26+(row%2)*.5+.13*np.sin(row*2.1); col=np.floor(x).astype(int); d=np.minimum(np.minimum((x-col)*26,26-(x-col)*26),np.minimum(v-row*8,8-(v-row*8)))+.5*(mid[s]-.5); t=np.sin(row*12.9+col*78.2)*43758; t=(t-np.floor(t)); b=sm(.5,.9,d); put(s,mix(C(140,132,120)*(.5+.6*fine[s][...,None]),mix(C(120,110,98),C(140,92,74),t>.55)*(.7+.35*t[...,None])*(.7+.5*fine[s][...,None]),b),b*.8+.1*fine[s],.92)
s,u,v,w,h=sw('Shutter',256,168,128,168); p=np.mod(v,8)/8; pf=np.sin(p*np.pi)**.6; paint=C(150,152,148)*(.7+.3*mid[s][...,None]); f=.45*big[s]+.35*streak[s]+.2*fine[s]+.15*sm(h-30,h,v)*-1; bc,off,lip=peel(s,paint,rust(s),.36,f); gr=sm(.5,1,streak[s]); bc=mix(bc,C(70,62,52),gr*.4); put(s,bc*(.55+.45*pf[...,None]),pf*1.2,mix(.5,.9,off),0,1-off)
def leaf(name,x,w_,paint,under,panels,glass_=False,amount=.34):
    s,u,v,w,h=sw(name,x,168,w_,168); hh=np.zeros(u.shape,np.float32); gmask=np.zeros(u.shape,bool)
    for (a,b,c,d,g) in panels: e=np.minimum(np.minimum(u-a*w,c*w-u),np.minimum(v-b*h,d*h-v)); hh+=np.where(e>0,-np.clip(e,0,1.6)*.7+np.clip(e-3.5,0,1.4)*(.6 if not g else -.4),0); gmask|=(e>1.5) if g else False
    bc,off,lip=peel(s,paint*(.72+.36*mid[s][...,None]),under(s),amount); bc=bc*(1-.45*sm(h-40,h,v)*mid[s])[...,None]; edg=sm(1.2,0,edge(u,v,w,h)); bc=mix(bc,C(22,20,18),edg*.8); hh=hh-.25*off-edg*1.5; ro=mix(.52,.9,off); ma=1-off
    film=.15+.6*mid[s]*sm(.3,1,big[s]); gc=mix(C(14,16,18),C(118,108,90),film*.35); bc=np.where(gmask[...,None],gc,bc); ro=np.where(gmask,.1+.5*film,ro); ma=np.where(gmask,0,ma)
    kx=w*.9; kn=np.hypot(u-kx,(v-h*.52))<2.3; bar=(abs(u-kx+4)<5.5)&(abs(v-h*.52)<.9); pl=(abs(u-kx)<2.6)&(abs(v-h*.54)<9); m_=kn|bar|pl; bc=np.where(m_[...,None],C(96,90,80)*(.6+.5*fine[s][...,None]),bc); hh=np.where(m_,1.6,hh); ma=np.where(m_,0,ma); put(s,bc,hh,np.where(m_,.45,ro),np.where(m_,.8,0),ma)
wood=lambda s:mix(C(92,74,56),C(146,126,102),vgrain[s])*(.6+.5*fine[s][...,None])
leaf('DoorWood',384,88,C(186,180,166),wood,[(.12,.06,.88,.36,1),(.12,.42,.88,.62,0),(.12,.67,.88,.94,0)],amount=.40)
leaf('DoorSteel',472,88,C(160,164,160),rust,[(.08,.05,.92,.47,0),(.08,.53,.92,.95,0)],amount=.36)
leaf('DoorShop',560,112,C(150,152,150),rust,[(.09,.05,.91,.80,1),(.09,.85,.91,.95,0)],amount=.26)
leaf('DoorBalcony',672,88,C(190,186,174),wood,[(.11,.05,.89,.64,1),(.11,.70,.89,.94,0)],amount=.38)
leaf('GateWood',760,136,C(176,170,156),wood,[(.05,.05,.47,.40,0),(.53,.05,.95,.40,0),(.05,.45,.47,.95,0),(.53,.45,.95,.95,0)],amount=.44)
s,u,v,w,h=sw('GlassBrick',896,168,128,168); a,b=np.mod(u,16),np.mod(v,16.8); e=np.minimum(np.minimum(a,16-a),np.minimum(b,16.8-b)); g=sm(.7,1.4,e); i=np.floor(u/16)+9*np.floor(v/16.8); t=np.sin(i*91.7)*9973; t=t-np.floor(t); gl=mix(C(60,70,68),C(112,124,116),.4*mid[s]+.6*t)*(.6+.4*np.sin(a*.8)[...,None]**2); gl=np.where((t>.9)[...,None],C(8,8,9),gl); put(s,mix(C(150,144,132)*(.6+.5*fine[s][...,None]),gl,g),g*.5-1.5*(t>.9)*g,mix(.9,.2+.3*mid[s],g))
# ---- long strips, they go round for ever to the right
Y=336
def strip(name,h_):
    global Y; q=sw(name,0,Y,1024,h_); Y+=h_; return q
s,u,v,w,h=strip('WoodWhite',14); un=mix(C(92,76,58),C(142,124,102),grain[s])*(.6+.5*fine[s][...,None]); bc,off,lip=peel(s,C(200,196,184)*(.78+.25*mid[s][...,None]),un,.38,.35*big[s]+.35*mid[s]+.3*grain[s]); put(s,bc,.15*(1-off)+.1*grain[s],mix(.6,.9,off),0,1-off)
s,u,v,w,h=strip('WoodBrown',14); put(s,mix(C(74,54,38),C(128,100,74),grain[s])*(.65+.5*fine[s][...,None]),.25*grain[s],.85)
s,u,v,w,h=strip('MetalPaint',20); bc,off,lip=peel(s,C(178,180,176)*(.75+.28*mid[s][...,None]),rust(s),.33); put(s,bc,.12*(1-off)+.1*fine[s],mix(.5,.9,off),0,1-off)
s,u,v,w,h=strip('Rust',20); put(s,rust(s)*(.7+.5*mid[s][...,None]),.2*fine[s]+.2*rustn[s],.92)
s,u,v,w,h=strip('Zinc',14); put(s,mix(C(120,124,124),C(160,162,158),mid[s])*(.75+.25*fine[s][...,None])*(1-.35*sm(.6,1,rustn[s])[...,None]),.05*fine[s],.55,.35)
s,u,v,w,h=strip('Stone',44); bc=mix(C(150,142,126),C(186,178,160),mid[s])*(.7+.36*fine[s][...,None]); put(s,mix(bc,C(66,60,52),np.clip(sm(.5,1,big[s])*.5+.15*rustn[s],0,1)),.2*fine[s]+.3*mid[s],.9,0,.8)
s,u,v,w,h=strip('Concrete',44); bc=C(150,146,136)*(.66+.28*mid[s][...,None]+.22*fine[s][...,None]); ck=sm(.985,.999,1-abs(noise(60,311,1,W,n=S)[s]-.5)*2); bc=mix(bc,C(60,54,46),np.clip(ck*.8+sm(.55,1,big[s])*.35,0,1)); put(s,bc,.15*fine[s]+.25*mid[s]-.5*ck,.9)
s,u,v,w,h=strip('ConcreteDark',30); put(s,C(96,92,86)*(.6+.4*mid[s][...,None]+.25*fine[s][...,None]),.2*fine[s]+.3*mid[s],.92)
s,u,v,w,h=strip('Rubber',14); put(s,C(38,37,36)*(.7+.6*fine[s][...,None]),.1*fine[s],.8)
s,u,v,w,h=strip('Kerb',26); j=np.minimum(np.mod(u,100),100-np.mod(u,100)); g=sm(.3,1.0,j+.5*(mid[s]-.5)); t=np.sin(np.floor(u/100)*57.3)*991; t=t-np.floor(t); bc=C(146,142,132)*(.62+.34*mid[s][...,None]+.25*fine[s][...,None])*(.85+.25*t[...,None]); chip=sm(.80,.84,noise(16,312,.9,W,n=S)[s]+.10*sm(8,0,v)); bc=mix(bc,C(112,106,96)*(.6+.6*fine[s][...,None]),chip); put(s,mix(C(50,46,38),bc,g),g*.9-.9*chip+.15*fine[s],.9)
Y3=Y; assert Y3<=576,Y3
# ---- panels
s,u,v,w,h=sw('PanelPaint',0,576,192,160); e=edge(u,v,w,h); f=.4*big[s]+.25*streak[s]+.2*mid[s]+.15*fine[s]-.10*sm(12,0,e)-.06*sm(h-40,h,v); bc,off,lip=peel(s,C(188,186,178)*(.74+.3*mid[s][...,None]),rust(s),.335,f); bc=mix(bc,C(92,80,64),sm(.6,1,streak[s])*.45*(1-off)); put(s,bc,.15*(1-off)+.8*sm(0,2,e),mix(.55,.92,off),0,1-off)
s,u,v,w,h=sw('PanelWave',192,576,192,160); wv=.5+.5*np.cos(u/7.5*2*np.pi); bc=mix(C(150,148,140),C(184,180,168),mid[s])*(.7+.3*fine[s][...,None]); bc=mix(bc,C(78,72,60),sm(.55,1,streak[s])*.6); bc=mix(bc,mix(C(74,80,48),C(112,114,76),fine[s]),sm(.72,.9,.5*big[s]+.5*mid[s])*.7); put(s,bc*(.62+.38*wv[...,None]),2.2*wv,.88,0,.8)
s,u,v,w,h=sw('Planks',384,576,192,160); i=np.floor(u/12); t=np.sin(i*33.3)*991; t=t-np.floor(t); e=np.minimum(np.mod(u,12),12-np.mod(u,12)); g=sm(.2,.6,e); bc=mix(C(92,80,66),C(150,136,116),vgrain[s])*(.62+.45*t[...,None])*(.7+.4*fine[s][...,None]); bc=mix(bc,C(60,64,40),sm(h-50,h,v)*mid[s]*.7); put(s,mix(C(12,11,10),bc,g),g*(1+.5*t)+.3*vgrain[s],.9)
s,u,v,w,h=sw('Awning',576,576,128,160); st=(np.mod(u,32)<16); f=np.sin(u*.3+2*np.sin(v*.05))*.5+.5; bc=mix(C(186,178,160),C(140,64,52),st)*(.6+.25*f[...,None])*(.75+.3*mid[s][...,None]); tear=sm(.80,.82,.5*big[s]+.5*mid[s]); bc=mix(bc,C(70,62,50),sm(.5,1,streak[s])*.5); put(s,mix(bc,C(20,18,16),tear),.4*f-.5*tear,.92)
s,u,v,w,h=sw('Tarp',704,576,128,160); f=noise(30,313,1.1,W,an=(1,.4),n=S)[s]; bc=C(96,104,92)*(.45+.8*f[...,None])*(.8+.3*fine[s][...,None]); put(s,bc,3*f,.7,0,1)
s,u,v,w,h=sw('Bark',832,576,64,160); f=noise(12,314,.9,W,an=(1.6,.25),n=S)[s]; put(s,mix(C(48,42,36),C(118,106,92),f)*(.7+.4*fine[s][...,None]),1.5*f,.92)
s,u,v,w,h=sw('Blade',896,576,64,160); put(s,mix(mix(C(150,132,84),C(104,98,54),sm(0,h,v)),C(184,164,112),vgrain[s]*.7)*(.7+.4*fine[s][...,None]),.2*vgrain[s],.85)
s,u,v,w,h=sw('Cloth',960,576,64,160); f=noise(24,315,1.1,W,an=(.6,.5),n=S)[s]; put(s,C(150,142,126)*(.4+.75*f[...,None])*(.8+.3*fine[s][...,None]),3*f,.95,0,1)
# ---- signs
F='/usr/share/fonts/'; fonts=dict(a=F+'truetype/liberation/LiberationSans-Bold.ttf',b=F+'truetype/dejavu/DejaVuSerif-Bold.ttf',c=F+'truetype/crosextra/Carlito-Bold.ttf',d=F+'truetype/freefont/FreeSansBold.ttf')
SG=[('BAKERY','b',(120,52,40),(236,222,190)),('PHARMACY','a',(226,228,220),(36,104,66)),('BOOKS','b',(44,62,54),(226,206,150)),('CAFE CENTRAL','b',(62,44,34),(230,206,160)),('BARBER','a',(210,206,196),(44,62,110)),('FLOWERS','b',(210,214,200),(120,60,86)),('HARDWARE','a',(178,128,40),(34,30,28)),('CITY BANK','b',(70,74,78),(214,208,190)),('SUPERMARKET','a',(160,40,34),(236,234,226)),('HOTEL','b',(40,44,58),(232,206,140)),('SHOES','c',(216,206,186),(92,52,40)),('RADIO - TV','a',(52,70,92),(230,228,220)),('BUTCHER','b',(222,214,200),(140,36,32)),('TOYS','c',(206,172,70),(150,48,44)),('CAR REPAIR','a',(58,62,60),(222,200,90)),('CLOSED','c',(200,196,184),(120,40,34))]
def text(size,txt,font,px,fill=255):
    im=Image.new('L',size,0); f=ImageFont.truetype(fonts[font],px); d=ImageDraw.Draw(im); b=d.textbbox((0,0),txt,font=f); k=min(1,(size[0]*.88)/(b[2]-b[0])); f=ImageFont.truetype(fonts[font],int(px*k)); b=d.textbbox((0,0),txt,font=f); d.text(((size[0]-b[2]-b[0])/2,(size[1]-b[3]-b[1])/2),txt,font=f,fill=fill); return np.asarray(im,np.float32)/255
for i,(t,fo,bg,fg) in enumerate(SG):
    s,u,v,w,h=sw('Sign'+str(i),(i%4)*256,736+(i//4)*46,256,46); tx=text((w*PX,h*PX),t,fo,int(30*PX)); e=edge(u,v,w,h); f=.42*big[s]+.3*mid[s]+.15*fine[s]+.13*streak[s]; bc=mix(C(*bg),C(*fg),tx)*(.66+.3*mid[s][...,None]); line=sm(.5,.2,abs(e-3)-.3); bc=mix(bc,C(*fg)*.7,line*.8); bc,off,lip=peel(s,bc,rust(s),.345,f); fade=sm(.4,.9,big[s]); bc=mix(bc,C(158,150,136),fade*.25*(1-off)); bc=mix(bc,C(70,60,48),sm(.55,1,streak[s])*.5); put(s,bc,.5*tx*(1-off)+.8*sm(0,1.5,e),mix(.55,.92,off))
def icon(name,x,draw,y=920,w_=96,h_=104):
    s,u,v,w,h=sw(name,x,y,w_,h_); im=Image.new('RGB',(w*PX*2,h*PX*2),(0,0,0)); d=ImageDraw.Draw(im); draw(d,w*PX*2,h*PX*2); a=np.asarray(im.resize((w*PX,h*PX),Image.LANCZOS),np.float32)/255; a=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4).astype(np.float32); f=.4*big[s]+.3*mid[s]+.2*fine[s]+.1*streak[s]; bc,off,lip=peel(s,a*(.62+.35*mid[s][...,None]),rust(s),.31,f); bc=mix(bc,C(70,60,48),sm(.6,1,streak[s])*.4); put(s,bc,.1*(1-off),mix(.5,.92,off))
def fnt(f,p): return ImageFont.truetype(fonts[f],p)
def ctext(d,x,y,t,f,c): b=d.textbbox((0,0),t,font=f); d.text((x-(b[2]+b[0])/2,y-(b[3]+b[1])/2),t,font=f,fill=c)
WH,RD,BL,BK=(226,224,214),(168,34,30),(34,70,138),(24,24,24)
def noentry(d,w,h): d.rectangle((0,0,w,h),fill=RD); d.rectangle((w*.16,h*.42,w*.84,h*.58),fill=WH)
def limit(d,w,h): d.rectangle((0,0,w,h),fill=RD); d.ellipse((w*.15,h*.15,w*.85,h*.85),fill=WH); ctext(d,w/2,h/2,'50',fnt('d',int(w*.42)),BK)
def park(d,w,h): d.rectangle((0,0,w,h),fill=BL); ctext(d,w/2,h/2,'P',fnt('a',int(w*.8)),WH)
def cross(d,w,h): d.rectangle((0,0,w,h),fill=BL); d.polygon([(w/2,h*.12),(w*.9,h*.86),(w*.1,h*.86)],fill=WH); d.ellipse((w*.47,h*.3,w*.55,h*.38),fill=BK); d.line([(w*.51,h*.38),(w*.5,h*.58),(w*.4,h*.78)],fill=BK,width=int(w*.045)); d.line([(w*.5,h*.58),(w*.62,h*.78)],fill=BK,width=int(w*.045)); d.line([(w*.38,h*.55),(w*.51,h*.43),(w*.64,h*.53)],fill=BK,width=int(w*.035))
def stop(d,w,h): d.rectangle((0,0,w,h),fill=RD); ctext(d,w/2,h/2,'STOP',fnt('c',int(w*.36)),WH)
def busst(d,w,h): d.rectangle((0,0,w,h),fill=(40,104,70)); d.rounded_rectangle((w*.14,h*.14,w*.86,h*.62),40,fill=WH); ctext(d,w/2,h*.38,'BUS',fnt('a',int(w*.27)),(40,104,70)); ctext(d,w/2,h*.78,'12  17  31',fnt('c',int(w*.17)),WH)
def warn(d,w,h): d.rectangle((0,0,w,h),fill=(206,164,40)); d.polygon([(w/2,h*.08),(w*.92,h*.66),(w*.08,h*.66)],fill=BK); ctext(d,w/2,h*.48,'!',fnt('a',int(w*.34)),(206,164,40)); ctext(d,w/2,h*.8,'EVACUATED',fnt('c',int(w*.16)),BK)
def quar(d,w,h): d.rectangle((0,0,w,h),fill=WH); d.rectangle((0,0,w,h*.26),fill=RD); ctext(d,w/2,h*.13,'DANGER',fnt('a',int(w*.18)),WH); ctext(d,w/2,h*.45,'QUARANTINE',fnt('c',int(w*.155)),BK); ctext(d,w/2,h*.6,'ZONE',fnt('c',int(w*.2)),BK); ctext(d,w/2,h*.82,'NO ENTRY',fnt('c',int(w*.15)),RD)
def plate_(d,w,h): d.rectangle((0,0,w,h),fill=(36,58,104)); [ctext(d,w/2,h*(i+.5)/4,t,fnt('b',int(w*.105)),WH) for i,t in enumerate(['MAIN STREET','STATION ROAD','MILL LANE','OLD SQUARE'])]; [d.line([(0,h*i/4),(w,h*i/4)],fill=WH,width=6) for i in range(1,4)]
def nums(d,w,h): d.rectangle((0,0,w,h),fill=(150,40,36)); [ctext(d,w*(i%3+.5)/3,h*(i//3+.5)/3,str(n),fnt('a',int(w*.17)),WH) for i,n in enumerate([4,7,12,15,23,28,31,46,59])]
for i,(n,f) in enumerate([('NoEntry',noentry),('Limit',limit),('Parking',park),('Crossing',cross),('Stop',stop),('BusStop',busst),('Evacuated',warn),('Quarantine',quar),('StreetNames',plate_),('Numbers',nums)]): icon(n,i*96,f)
s,u,v,w,h=sw('Black',960,920,64,104); put(s,C(10,10,11),0,.95)
if __name__=='__main__':
    n=normal_=None; k=PX; dx=(np.roll(H_,-1,1)-np.roll(H_,1,1))*.5*k; dy=(np.roll(H_,-1,0)-np.roll(H_,1,0))*.5*k; n=np.stack([-dx,dy,np.ones_like(H_)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True)
    cav=H_-ndi.gaussian_filter(H_,10); AO=np.clip(1+.5*np.minimum(cav,0),.35,1)
    Image.fromarray((np.concatenate([srgb(BC),(.03+.97*MA)[...,None]],-1)*255+.5).astype(np.uint8)).save(TILES+'T_CityTrim_BC.png'); Image.fromarray(((n*.5+.5)*255+.5).astype(np.uint8)).save(TILES+'T_CityTrim_N.png'); Image.fromarray((np.clip(np.stack([AO,RO,ME],-1),0,1)*255+.5).astype(np.uint8)).resize((2048,2048),Image.BOX).save(TILES+'T_CityTrim_ORM.png'); json.dump(R,open(TILES+'trim.json','w')); Image.fromarray((srgb(BC)*255).astype(np.uint8)).resize((1800,1800),Image.LANCZOS).save(OUT+'trim.jpg',quality=88); print(Y3,len(R))
