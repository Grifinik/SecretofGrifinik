# pencil drawings of a 16-17-year-old who draws every day (own work): T_Decal_Drawing_0, 1, 4 (new), 5, 6, 7 ; the old crayon ones 2 and 3 fade
import numpy as np,sys,os
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter as gf,sobel,map_coordinates,rotate,zoom,binary_dilation
S='/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad/draw/'; PEN=np.array([52,53,60])/255.
ss=lambda a,b,x:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1))
def nz(rng,sh,s): n=gf(rng.standard_normal(sh),s); return n/n.std()
def strokes(rng,sh,ang,ln=26,w=.9,gap=5.):      # many pencil strokes in one direction: a threshold picture 0..1
    H,W=sh; D=int(np.hypot(H,W))+8; y=np.arange(D)[:,None]*np.ones((1,D)); wob=nz(rng,(D//8+2,D//8+2),4); wob=zoom(wob,8,order=1)[:D,:D]
    line=.5+.5*np.cos(2*np.pi*(y+wob*1.6)/gap); r=np.repeat(rng.random((D//int(gap)+2,D)),int(gap),0)[:D]; press=gf(r,(1.2,ln)); press=(press-press.mean())/press.std()*.16; a=line*.8+press+.1; a=rotate(a,ang,reshape=False,order=1,mode='reflect'); o=(D-H)//2,(D-W)//2; return np.clip(a[o[0]:o[0]+H,o[1]:o[1]+W],0,1)
def paper(rng,H,W,tint=(236,231,218)):
    t=nz(rng,(H,W),.8)*.5+nz(rng,(H,W),2.2)*.5; im=np.ones((H,W,3))*np.array(tint)/255.; im*=(1+.012*t)[...,None]; im*=(1-.010*np.clip(zoom(nz(rng,(H//16+3,W//16+3),2.),16,order=1)[:H,:W],-1,2))[...,None]; return im,t
def lay(im,k,c=PEN): im[:]=im*(1-k[...,None])+c*k[...,None]
def edges(z):
    a=z['light'][...,3].astype(float); d=z['depth'].astype(float); d=np.where(a>.5,d,np.nan); far=np.nanmax(d)*1.25; d=np.where(np.isnan(d),far,d); n=z['normal'].astype(float); g=lambda x:np.hypot(sobel(x,0),sobel(x,1))
    out=ss(.02,.07,g(np.log(np.maximum(d,1)))); inn=ss(.7,2.6,np.sqrt(sum(g(gf(n[...,i],.8))**2 for i in range(3)))); return out,inn,a
def draw(n,name,seed,tone=1.,dark=.55,col=None,smudge=None,after=None,flip=False,floor=0.,fade=(.06,.06,.06,.06),face=None,turn=0,margin=.07,under=True,contrast=1.):
    z=np.load(S+name+'.npz'); rng=np.random.default_rng(seed); out,inn,a=edges(z); H0,W0=a.shape; m=int(max(H0,W0)*margin); pad=lambda x,v=0.:np.pad(x,m,constant_values=v); H,W=H0+2*m,W0+2*m
    L=(z['light'][...,:3].astype(float)@np.array([.3,.6,.1])); F=(z['form'][...,:3].astype(float)@np.array([.3,.6,.1])); L=np.clip(L,0,1)**.45; F=np.clip(F,0,1)**.6
    T=np.clip(1-(dark*L+(1-dark)*F),0,1)*a; T=np.clip((T-.10)*contrast*tone,0,.96); T=np.maximum(T,floor*a); fy,fx=np.mgrid[0:H0,0:W0].astype(float); q_=.012*nz(rng,(H0//4+1,W0//4+1),6).repeat(4,0).repeat(4,1)[:H0,:W0]; l_,r_,t_,b_=fade; f_=ss(0,1,(fx/W0+q_)/max(l_,1e-3))*ss(0,1,(1-fx/W0+q_)/max(r_,1e-3))*ss(0,1,(fy/H0+q_)/max(t_,1e-3))*ss(0,1,(1-fy/H0+q_)/max(b_,1e-3)); T,out,inn=T*f_,out*f_,inn*f_; T,out,inn,a=pad(T),pad(out),pad(inn),pad(a)
    if flip: T,out,inn,a=(x[:,::-1] for x in(T,out,inn,a))
    im,gr=paper(rng,H,W); yy,xx=np.mgrid[0:H,0:W].astype(float)
    def warp(x,amp,s,sd): r=np.random.default_rng(sd); u,v=(gf(r.standard_normal((H//4+2,W//4+2)),s/4) for _ in range(2)); u,v=(zoom(q/q.std(),4,order=1)[:H,:W]*amp for q in(u,v)); return map_coordinates(x,[yy+u,xx+v],order=1,mode='nearest')
    if under:      # faint lines of the first try: ellipses and an axis
        ys,xs=np.where(a>.5); cx,cy,rw,rh=xs.mean(),ys.mean(),(xs.max()-xs.min())/2,(ys.max()-ys.min())/2; I=Image.new('L',(W,H),0); d=ImageDraw.Draw(I)
        for j in range(5): q=rng.normal(0,5,4); d.arc((cx-rw*.55+q[0],cy-rh*1.02+q[1],cx+rw*.55+q[2],cy+rh*1.02+q[3]),rng.integers(0,360),rng.integers(500,700),fill=255,width=2)
        d.line([(cx-rw*1.1,cy+rh*.02),(cx+rw*1.1,cy-rh*.03)],fill=255,width=2); d.line([(cx,cy-rh*1.12),(cx+4,cy+rh*1.08)],fill=255,width=2); lay(im,gf(np.asarray(I)/255.,.8)*.16*(gr>-.4))
    soft=gf(T,5)                                     # a soft layer under the strokes, a bit past the edges
    lay(im,np.clip(soft*.42*(1+.22*gr),0,1))
    for ang,lo,hi,k in((-52,.10,.62,.55),(-38,.34,.80,.55),(38,.52,.95,.6),(-70,.70,1.05,.7)):      # light tone: one direction; darker: across
        st=strokes(rng,(H,W),ang+rng.normal(0,3),ln=rng.integers(22,40),gap=rng.uniform(4.2,5.4)); q=ss(lo,hi,warp(T,1.6,30,seed+int(ang)+99)); k_=ss(1-q-.16,1-q+.22,st)*ss(0,.10,q)*k*(1+.34*gr); lay(im,np.clip(k_,0,1))
    for i,(amp,al) in enumerate(((1.1,.80),(2.2,.42))):      # the outline twice: a sure hand, not a ruler
        press=.72+.28*np.clip(zoom(nz(np.random.default_rng(seed+i),(H//30+2,W//30+2),1.2),30,order=1)[:H,:W],-1.6,1.4)
        o=warp(gf(binary_dilation(out>.5,iterations=1).astype(float),.8),amp,34,seed*7+i); ii=warp(inn,amp*.7,34,seed*7+i+40); lay(im,np.clip((o*al+ii*al*.62)*press*(1+.30*gr),0,1))
    env=dict(im=im,gr=gr,T=T,a=a,W=W,H=H,rng=rng,lay=lay,m=m,warp=warp)
    if after: after(env)
    finish(im,n,rng,gr,turn=turn)
    return im
def finish(im,n,rng,gr,P=1024,tape=((.5,0),),yellow=0,turn=0,worn=1.):
    H,W=im.shape[:2]; yy,xx=np.mgrid[0:H,0:W].astype(float); e=np.minimum.reduce([yy,xx,H-1-yy,W-1-xx]); im*=(.90+.10*np.clip(e/(W*.05),0,1))[...,None]
    fx,fy=W*rng.uniform(.46,.54),H*rng.uniform(.46,.54)            # it was folded once
    for q in(abs(yy-fy+nz(rng,(H,W),30)*.6),) if rng.random()<.6 else (): im*=(1-.10*np.exp(-(q/2.)**2)+.03*np.exp(-((q-5)/3.)**2))[...,None]
    for tx,ty in tape:
        cx,cy=tx*W,ty*H; an=rng.normal(0,.12)+(0 if ty in(0,1) else 0); u=(xx-cx)*np.cos(an)+(yy-cy)*np.sin(an); v=-(xx-cx)*np.sin(an)+(yy-cy)*np.cos(an); t=(abs(u)<W*.075)&(abs(v)<H*.034); im[:]=np.where(t[...,None],im*.42+np.array([.80,.77,.62])*.52,im)
    im[:]=np.clip(im,0,1); al=np.ones((H,W)); r=1.5+1.2*gf(rng.random((H,W)),8); al=np.clip(e-r+.5,0,1)
    x=Image.fromarray((np.dstack([im,al])*255).astype('u1'),'RGBA'); w0,h0=x.size; bg=Image.new('RGBA',x.size,tuple(int(v*255) for v in im.mean((0,1)))+(0,)); x=x.rotate(turn,Image.BICUBIC,expand=True,fillcolor=bg.getpixel((0,0))); print(n,'aspect',round(w0/h0,3),'grows',round(x.width/w0,3),round(x.height/h0,3)); x=x.resize((P,P),Image.LANCZOS); x.save(S+f'T_Decal_Drawing_{n}_BC.png'); Image.new('L',(64,64),205).save(S+f'T_Decal_Drawing_{n}_R.png'); Image.fromarray((im*255).astype('u1')).save(S+f'v_{n}.jpg',quality=92)
OR=np.array([238,122,20])/255.
def dots(e,k,cx,cy,rx,ry,smin=3,smax=9,seed=5):      # the only colour: his orange lights
    r=np.random.default_rng(seed); H,W=e['H'],e['W']; yy,xx=np.mgrid[0:H,0:W].astype(float)
    for i in range(k):
        t=r.uniform(0,2*np.pi); q=r.uniform(.72,1.25); x,y=cx+np.cos(t)*rx*q,cy+np.sin(t)*ry*q; s=r.uniform(smin,smax)
        if not(e['m']*.5<x<W-e['m']*.5 and e['m']*.5<y<H-e['m']*.5): continue
        d=np.hypot((xx-x)*r.uniform(.8,1.2),(yy-y)*r.uniform(.8,1.2)); e['lay'](e['im'],np.clip(ss(s*1.15,s*.5,d)*.92*(1+.30*e['gr']),0,1),OR); e['lay'](e['im'],np.clip(ss(s*3.6,s*.6,d)*.20*(1+.5*e['gr']),0,1),OR)
def rub(e,cx,cy,rx,ry,ang=-.25,k=.80):      # rubbed out with the eraser and the finger
    H,W=e['H'],e['W']; yy,xx=np.mgrid[0:H,0:W].astype(float); u=(xx-cx)*np.cos(ang)+(yy-cy)*np.sin(ang); v=-(xx-cx)*np.sin(ang)+(yy-cy)*np.cos(ang); w=ss(1.12,.72,np.hypot(u/rx,v/ry)+.10*nz(e['rng'],(H,W),9)); im=e['im']
    bl=np.dstack([gf(im[...,i],(5,16)) for i in range(3)]); st=strokes(e['rng'],(H,W),12,ln=60,gap=11); pp=np.array([228,224,213])/255.; f=np.clip(k*w*(.75+.4*st),0,1)[...,None]; im[:]=im*(1-w[...,None])+(bl*(1-f)+pp*f)*w[...,None]
def old(n,turn,seed):      # her crayon pictures from when she was little: faded, yellow, creased
    rng=np.random.default_rng(seed); I=Image.open(f'/home/user/SecretofGrifinik/ArtSource/Env/Decals/T_Decal_Drawing_{n}_BC.png' if not os.path.exists(S+f'crayon_{n}.png') else S+f'crayon_{n}.png').convert('RGBA'); I.save(S+f'crayon_{n}.png'); I=I.resize((840,1026),Image.LANCZOS); x=np.asarray(I).astype(float)/255.; im,al=x[...,:3].copy(),x[...,3].copy(); H,W=al.shape; yy,xx=np.mgrid[0:H,0:W].astype(float)
    g=im.mean(2,keepdims=True); im=g+(im-g)*.62; im=.34+im*.68; im*=np.array([1.0,.965,.87]); st=np.clip(zoom(nz(rng,(H//24+3,W//24+3),2.4),24,order=1)[:H,:W],-1,2.2); im*=(1-.045*np.clip(st,0,2))[...,None]; e=np.minimum.reduce([yy,xx,H-1-yy,W-1-xx]); im*=(.80+.20*np.clip(e/70,0,1))[...,None]
    for a_,b_,c_ in((0,1,H*.5),(1,0,W*.5),(.6,.8,rng.uniform(500,900)),(.9,-.43,rng.uniform(100,400))): q=a_*xx+b_*yy-c_+nz(rng,(H//8+1,W//8+1),5).repeat(8,0).repeat(8,1)[:H,:W]*2; im*=(1-.13*np.exp(-(q/2.2)**2)+.05*np.exp(-((q-6)/4)**2))[...,None]
    cx,cy=rng.choice([0,W]),H; al*=(np.hypot(xx-cx,yy-cy)+14*nz(rng,(H//6+1,W//6+1),3).repeat(6,0).repeat(6,1)[:H,:W]>rng.uniform(55,95)); im=np.clip(im,0,1)
    x=Image.fromarray((np.dstack([im,al])*255).astype('u1'),'RGBA'); x=x.rotate(turn,Image.BICUBIC,expand=True,fillcolor=(200,190,165,0)); print(n,'old, aspect',round(W/H,3),'grows',round(x.width/W,3),round(x.height/H,3)); x.resize((512,512),Image.LANCZOS).save(S+f'T_Decal_Drawing_{n}_BC.png'); Image.new('L',(64,64),220).save(S+f'T_Decal_Drawing_{n}_R.png'); o=Image.new('RGB',x.size,(90,95,95)); o.paste(x,(0,0),x); o.save(S+f'v_{n}.jpg',quality=92)
if __name__=='__main__':
    want=sys.argv[1:] or list('012345678')
    def hero(e): H,W=e['H'],e['W']; rub(e,W*.535,H*.163,W*.062,H*.040); dots(e,46,W*.48,H*.50,W*.33,H*.40,3,8,5)
    def bust(e): H,W=e['H'],e['W']; rub(e,W*.42,H*.44,W*.15,H*.125,-.35,.74); dots(e,18,W*.50,H*.40,W*.40,H*.34,4,10,8)
    if '4' in want: draw(4,'hero',11,after=hero,dark=.28,tone=.92,fade=(.02,.02,.02,.05),turn=1.2)
    if '1' in want: draw(1,'bust',23,after=bust,dark=.22,tone=.9,fade=(.10,.22,.02,.26),turn=-1.8)
    if '8' in want: draw(8,'lizard',31,dark=.55,turn=-1.0)
    if '5' in want: draw(5,'you',43,dark=.75,fade=(.10,.16,.04,.22),turn=1.6)
    if '6' in want: draw(6,'hands',57,dark=.40,under=False,fade=(.03,.03,.03,.03),turn=2.2)
    if '7' in want: draw(7,'heli',61,dark=0.,tone=.8,floor=.24,fade=(.03,.03,.06,.03),turn=-1.4)
    for n_,t_ in(('0',-2.4),('2',1.8),('3',-1.2)):
        if n_ in want: old(int(n_),t_,70+int(n_))
