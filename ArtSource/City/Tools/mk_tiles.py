import sys,json,time; from texlib import *
T={}
def tile(wh,use,**k):
    def d(f): T[f.__name__]=(f,wh,use,k); return f
    return d
def brickwork(wh,seed,pal,soot=.5,loss=.06,white=.0):
    d,row,i,u,v=bricks(wh,26,wh[1]/32 if wh[1]==240 else 7.5,1.15,seed); r=np.random.default_rng(seed); n=i.max()+1; col=np.array(pal,np.float32)[r.integers(0,len(pal),n)]*r.uniform(.72,1.18,(n,1)).astype(np.float32); c=col[i]
    fine=noise(3,seed+11,.6,wh); mid=noise(22,seed+12,1.1,wh); big=noise(120,seed+13,1.4,wh); burnt=(r.random(n)<.10)[i]; c=c*(.78+.42*fine[...,None]); c=mix(c,C(52,42,40)*(.7+.6*fine[...,None]),burnt*.7)
    br=sm(-.05,.22,d+.18*(fine-.5)); mo=C(150,142,128)*(.55+.5*noise(2,seed+14,.5,wh)[...,None])*(.75+.4*mid[...,None]); gone=(r.random(n)<loss)[i]*sm(.1,.5,mid); depth=r.uniform(-.25,.25,n).astype(np.float32)[i]
    h=br*(.75+depth)+(-.35+.18*fine)*(1-br)+.10*(fine-.5)+.12*(mid-.5)*br-1.3*gone*br; bc=mix(mo,c,br); bc=mix(bc,mo*.55,gone*br*.8)
    s=sm(.45,.95,.6*big+.4*mid)*soot; bc=bc*(1-.55*s[...,None]); ef=sm(.80,.97,noise(60,seed+15,1.2,wh,an=(1.6,.7)))*.35; bc=mix(bc,C(176,166,150),ef*.55*(.4+.6*fine))
    return bc,h,np.clip(.86-.1*br+.1*(1-fine),0,1),br
@tile((260,240),'Old red brick of the tenements and warehouses')
def CityBrick(wh): bc,h,ro,_=brickwork(wh,3,[C(128,76,60),C(116,68,55),C(138,88,70),C(108,64,54),C(126,84,70),C(96,60,52)]); return dict(bc=bc,h=h,ro=ro,mask=np.ones_like(h))
@tile((520,480),'Painted plaster that has come off in places: the brick under it shows. Alpha = paint')
def CityPlaster(wh):
    bw,hb,rb,_=brickwork((520,480),9,[C(138,84,66),C(124,72,58),C(150,98,76),C(112,68,56)],.35)
    fine=noise(2.5,31,.6,wh); mid=noise(30,32,1.1,wh); big=noise(210,33,1.5,wh); lo=noise(110,34,1.25,wh,an=(1.0,.8)); e=lo*.75+.17*mid+.08*fine; off=sm(.842,.852,e); lip=sm(.80,.842,e)*(1-off); under=sm(.842,.90,e)
    p=C(206,198,182)*(.80+.22*mid[...,None])*(.88+.2*fine[...,None]); st=noise(46,35,1.0,wh,an=(3.2,.16)); p=mix(p,C(104,94,80),sm(.60,.98,st)*.42); p=mix(p,C(70,64,56),sm(.70,1,big)*.35)
    e1,_,_=cells(34,41,wh,5,40); e2,_,_=cells(150,42,wh,3,24); ck=(1-sm(.10,.32,e1+.25*fine))*sm(.35,.6,noise(150,43,1.3,wh))+.7*(1-sm(.05,.2,e2+.2*fine))*sm(.62,.8,noise(120,44,1.3,wh)); ck=np.clip(ck,0,1)*(1-off); p=mix(p,C(58,50,42),ck*.8)
    gray=C(150,142,128)*(.7+.35*fine[...,None]); edge=(1-sm(.852,.868,e))*off; bc=mix(mix(p,bw,off),gray,np.clip(edge,0,1)); bc=mix(bc,bc*1.12,lip*.5)
    h=mix(1.5+.05*(fine-.5)+.25*(mid-.5)+.22*lip-.5*ck,hb*.9-.2,off); h=mix(h,.7+.3*fine,np.clip(edge,0,1)); return dict(bc=bc,h=h,ro=np.clip(.80+.14*fine-.05*mid,0,1),mask=(1-off)*(1-.6*ck))
@tile((300,300),'Prefabricated concrete panel of the blocks of flats, with washed pebbles. Alpha = paint')
def CityPanel(wh):
    X,Y=XY(wh); d1,m1,i1=cells(26000,5,wh); r=np.random.default_rng(5); pal=np.array([C(168,160,146),C(146,138,126),C(182,176,164),C(128,118,106),C(158,146,128),C(116,112,106)],np.float32); col=(pal[r.integers(0,6,26000)]*r.uniform(.8,1.15,(26000,1))).astype(np.float32)[i1]
    fine=noise(1.5,51,.5,wh); mid=noise(26,52,1.1,wh); big=noise(150,53,1.4,wh); peb=sm(.05,.35,d1)*sm(.12,.5,noise(8,54,.8,wh)+.25); cem=C(132,126,116)*(.7+.4*fine[...,None]); bc=mix(cem,col,peb); st=noise(40,55,1.0,wh,an=(3.4,.14)); bc=mix(bc,C(78,72,64),sm(.55,.98,st)*.45); bc=bc*(.82+.26*big[...,None])
    sp=sm(.93,.96,.7*noise(70,56,1.2,wh)+.3*mid); bc=mix(bc,C(150,146,138)*(.6+.5*fine[...,None]),sp); h=.32*peb*(1-sp)-.9*sp*(.6+.5*mid)+.06*fine; return dict(bc=bc,h=h,ro=.88-.06*peb,mask=(1-sp)*.9)
@tile((400,400),'Old asphalt: worn, cracked, with tar lines and patches')
def CityRoad(wh):
    fine=noise(1.2,61,.3,wh); mid=noise(24,62,1.0,wh); big=noise(190,63,1.5,wh); d,m,i=cells(52000,6,wh); r=np.random.default_rng(6); g=r.uniform(.55,1.5,52000).astype(np.float32)[i]; st=sm(.10,.34,d)*sm(.35,.75,r.random(52000).astype(np.float32)[i]+.35*(big-.5))
    bc=C(66,65,64)*(.72+.5*fine[...,None]); bc=mix(bc,C(112,109,104)*g[...,None],st*.62); bc=bc*(.72+.40*big[...,None])*(.88+.22*mid[...,None]); dust=sm(.55,.95,.6*mid+.4*big); bc=mix(bc,C(122,112,96),dust*.33)
    e1,_,_=cells(13,71,wh,9,60); e2,_,_=cells(420,72,wh,2.5,18); zone=sm(.70,.86,noise(170,73,1.4,wh)); w=.35+.5*mid; c1=(1-sm(w*.5,w,e1+.3*(fine-.5)))*sm(.28,.5,noise(90,74,1.1,wh)); c2=(1-sm(.1,.42,e2+.2*(fine-.5)))*zone; ck=np.clip(np.maximum(c1,c2),0,1); bc=mix(bc,C(34,31,28),ck*.85); near=np.clip(1-e1/3.0,0,1)*c1.max(); 
    seal=(1-sm(1.9,2.2,e1+.5*(mid-.5)))*sm(.72,.76,noise(160,75,1.5,wh)); bc=mix(bc,C(30,30,31),seal*.9); h=.16*st+.05*fine-.9*ck*(1-seal)-.25*zone*(1-sm(.3,2.5,e2))+.14*seal+.5*(big-.5); return dict(bc=bc,h=h,ro=np.clip(.90-.10*st+.0*dust-.30*seal,0,1))
@tile((300,300),'Pavement of 50 cm concrete slabs, weeds and dirt in the gaps')
def CityPavement(wh):
    X,Y=XY(wh); X=X+.3*noise(20,81,1,wh,uni=False); Y=Y+.3*noise(20,82,1,wh,uni=False); S=50.0; cx=np.floor(X/S).astype(int)%6; cy=np.floor(Y/S).astype(int)%6; u,v=np.mod(X,S),np.mod(Y,S); r=np.random.default_rng(8); fine=noise(1.5,83,.4,wh); mid=noise(20,84,1.0,wh); big=noise(140,85,1.4,wh)
    d=np.minimum(np.minimum(u,S-u),np.minimum(v,S-v))+.35*(mid-.5); t=r.uniform(.78,1.12,(6,6)).astype(np.float32)[cy,cx]; tx,ty=r.normal(0,.010,(2,6,6)).astype(np.float32); dz=r.uniform(-.35,.35,(6,6)).astype(np.float32)[cy,cx]; face=sm(.35,.9,d)
    bc=C(146,141,131)*t[...,None]*(.72+.42*fine[...,None])*(.80+.3*mid[...,None]); e,_,ci=cells(30,86,wh,4,30); brk=(r.random((6,6))<.34)[cy,cx]; ck=(1-sm(.12,.42,e+.25*(fine-.5)))*brk*face; miss=(r.random(30)<.25)[ci]*brk*sm(.3,1,e); soil=C(86,74,58)*(.5+.8*noise(4,87,.8,wh)[...,None]); bc=mix(bc,C(60,54,46),ck*.9); sp=sm(.55,.95,big*.6+mid*.4); bc=mix(bc,C(104,96,82),sp*.4)
    gum=sm(.20,.10,cells(60,88,wh)[1]/10); bc=mix(bc,bc*.62,gum*.7); bm,bv=strokes(9000,wh,93,(2,8),(1.5,3),np.clip(1-d/5,0,1)*sm(.5,.75,noise(40,89,1.0,wh))); weeds=(1-face)*sm(.38,.62,noise(40,89,1.0,wh)+.25*(noise(3,90,.6,wh)-.5)); near=np.clip(1-d/2.6,0,1)*sm(.66,.85,noise(40,89,1.0,wh)); gcol=mix(C(92,92,48),C(122,108,66),noise(6,91,.7,wh))*(.45+.9*noise(1.6,92,.3,wh)[...,None])
    bc=mix(bc,soil,1-face); bc=mix(bc,soil,miss); bc=mix(bc,gcol,np.clip(weeds+near*.8,0,1)); bc=mix(bc,mix(C(84,84,42),C(164,148,98),bv)*(.5+.6*bv[...,None]),bm*.9); h=.8*bm+face*(1.3+dz+(u/S-.5)*S*tx[cy,cx]+(v/S-.5)*S*ty[cy,cx])+.10*fine+.15*(mid-.5)-.9*ck-1.1*miss+np.clip(weeds+near*.7,0,1)*(.6+.8*noise(1.6,92,.3,wh)); return dict(bc=bc,h=h,ro=.90-.06*face*sp)
@tile((400,400),'Dry ground: soil, pebbles, dead grass')
def CityGround(wh):
    fine=noise(1.5,101,.4,wh); mid=noise(26,102,1.0,wh); big=noise(180,103,1.4,wh); bc=mix(C(92,78,60),C(124,110,88),mid)*(.55+.75*fine[...,None]); d,m,i=cells(9000,7,wh); r=np.random.default_rng(7); has=r.random(9000)<.34; sz=r.uniform(.5,1.0,9000).astype(np.float32)[i]; st=sm(.05,.4,d)*has[i]*sm(1.9*sz,1.4*sz,m); bc=mix(bc,np.array([C(140,132,120),C(112,104,94),C(160,152,140)],np.float32)[r.integers(0,3,9000)][i]*(.7+.5*fine[...,None]),st)
    g=sm(.40,.66,big*.6+mid*.4); bm,bv=strokes(52000,wh,107,(4,15),(1.5,3.2),.12+.88*g); gc=mix(C(96,84,48),C(168,150,104),bv)*(.55+.6*bv[...,None]); bc=bc*(1-.35*(g*sm(.3,.8,noise(7,104,.6,wh)))[...,None]); bc=mix(bc,gc,bm*.92); ld,lm,li=cells(2600,108,wh,.6,6); lf=(r.random(2600)<.16)[li]*sm(2.4,2.0,lm+.5*(fine-.5)); bc=mix(bc,np.array([C(120,78,42),C(96,66,40),C(146,104,54)],np.float32)[r.integers(0,3,2600)][li]*(.6+.5*fine[...,None]),lf*.85); h=.9*st*sz+.35*fine+1.2*(mid-.5)+bm*(.5+1.1*bv)+.25*lf; return dict(bc=bc,h=h,ro=.94-.05*st)
@tile((400,400),'Flat roof: tar with gravel, puddle stains')
def CityRoof(wh):
    fine=noise(1.2,111,.3,wh); mid=noise(26,112,1,wh); big=noise(180,113,1.4,wh); X,Y=XY(wh); s=np.minimum(np.mod(X,100),100-np.mod(X,100)); seam=1-sm(.3,1.2,s+.5*(mid-.5)); bc=C(82,80,77)*(.6+.55*fine[...,None])*(.8+.35*mid[...,None]); bc=mix(bc,C(128,120,104),sm(.5,.95,big)*.45); b2=noise(120,114,1.3,wh); ring=np.exp(-((big-.62)/.012)**2)*.16+np.exp(-((b2-.7)/.01)**2)*.16; bc=mix(bc,C(140,132,116),ring); gd,gm,gi=cells(15000,115,wh); gk=(np.random.default_rng(115).random(15000)<.28+.0)[gi]*sm(1.3,1.0,gm)*sm(.35,.7,mid); bc=mix(bc,C(134,128,118)*(.7+.5*fine[...,None]),gk*.8); bc=mix(bc,C(40,39,38),seam*.6); return dict(bc=bc,h=.35*seam+.16*fine+.3*mid+.5*gk,ro=.92-.12*seam)
@tile((240,300),'Trapezoid steel sheet, old paint and rust. Alpha = paint')
def CitySheet(wh):
    X,Y=XY(wh); p=np.mod(X,20)/20; prof=sm(.10,.24,p)*(1-sm(.60,.74,p)); fine=noise(1.5,121,.4,wh); mid=noise(24,122,1,wh,an=(1.6,.6)); big=noise(150,123,1.3,wh); paint=C(176,178,172)*(.82+.2*mid[...,None])*(.92+.12*fine[...,None]); st=noise(40,124,1,wh,an=(3.5,.12)); joint=1-sm(.2,.9,np.minimum(np.mod(Y,150),150-np.mod(Y,150))); ru=sm(.66,.80,.45*big+.3*st+.2*fine+.25*joint); rc=mix(C(92,50,30),C(140,82,46),noise(5,125,.7,wh))*(.55+.7*fine[...,None]); bc=mix(paint,C(96,84,68),sm(.5,1,st)*.45); bc=mix(bc,rc,ru)
    sx=(np.mod(X,20)-8.4); sy=np.mod(Y+75,150)-75; sc=1-sm(.9,1.25,np.hypot(sx,np.mod(sy+12,24)-12 if False else sy)); h=3.2*prof*.55+.5*sc-.6*joint+.05*fine+.10*ru*fine; bc=mix(bc,C(60,58,56),joint*.7); return dict(bc=bc,h=h,ro=mix(.48+.1*fine,.9,ru),mask=1-ru,me=.0)
@tile((300,240),'Clay roof tiles, moss, some missing. For slopes: rows run along the eaves')
def CityRoofTile(wh):
    W_,H=20.0,24.0; X,Y=XY(wh); X=X+.25*noise(20,131,1,wh,uni=False); row=np.floor(Y/H).astype(int); x=X/W_+(row%2)*.5; col=np.floor(x).astype(int); u=x-col; v=Y/H-row; row%=10; col%=15; r=np.random.default_rng(13); t=r.uniform(.68,1.15,(10,15)).astype(np.float32)[row,col]; fine=noise(1.5,132,.5,wh); mid=noise(24,133,1,wh); big=noise(140,134,1.3,wh); pal=np.array([C(150,82,58),C(134,72,54),C(162,96,68),C(118,70,56)],np.float32)[r.integers(0,4,(10,15))][row,col]; bc=pal*t[...,None]*(.68+.5*fine[...,None]); lo=v>1-.25*(2*abs(u-.5))**2.2; miss=(r.random((10,15))<.035)[row,col]
    gap=(1-sm(.0,.035,np.minimum(u,1-u)))+(1-sm(0,.05,1-v)); gap=np.clip(gap,0,1); h=2.2*v+.7*np.sqrt(np.clip(1-(2*u-1)**2,0,1))+.12*fine; h=np.where(miss,.2,h); bc=mix(bc,C(26,22,20),np.clip(gap*.8+miss*.9,0,1)); mo=sm(.62,.88,.5*big+.3*mid+.2*fine+.10*(1-v)); bc=mix(bc,mix(C(74,76,46),C(110,112,76),fine),mo*.8); bc=bc*(.72+.35*big[...,None]); return dict(bc=bc,h=h+.5*mo*fine,ro=.86+.08*mo)
@tile((400,300),'Inside wall of school and hospital, one storey high: oil paint up to 1.35 m, whitewash above. Alpha = oil paint')
def CityDado(wh):
    X,Y=XY(wh); z=wh[1]-Y; fine=noise(1.5,141,.5,wh); mid=noise(30,142,1.1,wh); big=noise(190,143,1.4,wh); oil=sm(.15,-.15,z-135+.25*(mid-.5)); w=C(198,194,182)*(.86+.16*mid[...,None])*(.95+.08*fine[...,None]); o=C(190,194,186)*(.84+.2*mid[...,None]); st=noise(44,144,1,wh,an=(3.2,.14)); w=mix(w,C(132,118,92),sm(.66,1,st)*.5*sm(150,290,z)); e=.72*noise(95,145,1.2,wh)+.2*mid+.08*fine; off=sm(.80,.806,e); lip=sm(.77,.80,e)*(1-off); raw=C(158,148,130)*(.68+.4*fine[...,None])
    bc=mix(w,o,oil); line=sm(.9,.5,abs(z-135)); bc=mix(bc,C(70,66,60),line*.8); dirt=sm(70,0,z+30*(mid-.5)); bc=mix(bc,C(84,76,64),dirt*.5); bc=mix(bc,raw,off); sk=sm(9.2,8.8,z); bc=mix(bc,C(74,70,64)*(.8+.3*mid[...,None]),sk); scr=sm(.93,.99,noise(30,146,.6,wh,an=(.16,3.5)))*sm(40,70,z)*sm(130,110,z); bc=mix(bc,C(90,84,74),scr*.5); h=.28*(1-off)+.10*lip+.05*fine+.12*mid+.9*sk; return dict(bc=bc,h=h,ro=mix(mix(.86,.40+.12*mid,oil),.9,off),mask=oil*(1-off)*(1-sk))
@tile((212,320),'Old wallpaper with a faded pattern, one storey high, coming off. Alpha = paper')
def CityWallpaper(wh):
    X,Y=XY(wh); z=wh[1]-Y; fine=noise(1.2,151,.4,wh); mid=noise(26,152,1.1,wh); big=noise(170,153,1.4,wh); S=26.5; u=(X/S)%1-.5; v=((Y/40)+.5*(np.floor(X/S)%2))%1-.5; rr=np.hypot(u*1.0,v*1.5); a=np.arctan2(v*1.5,u); fl=sm(.02,-.02,rr-.20-.07*np.cos(6*a)); ce=sm(.02,-.02,rr-.07); vine=sm(.035,.015,abs(u-.16*np.sin(2*np.pi*((Y/40)%1))))*sm(.2,.26,rr); str_=sm(.02,.0,abs(abs(u)-.47)); base=C(190,176,146)*(.9+.12*mid[...,None]); bc=mix(base,C(150,120,96),fl*.55); bc=mix(bc,C(126,84,70),ce*.55); bc=mix(bc,C(126,128,98),vine*.45); bc=mix(bc,C(160,140,110),str_*.6); bc=mix(bc,C(128,104,70),sm(.5,1,noise(60,154,1,wh,an=(2.2,.3)))*.5)
    wx=np.mod(X,53); sd=np.minimum(wx,53-wx); e=.70*noise(85,155,1.2,wh,an=(1.3,.7))+.18*mid+.12*np.clip(1-sd/9,0,1); off=sm(.80,.804,e); lip=sm(.765,.80,e)*(1-off); pl=C(176,168,150)*(.72+.35*fine[...,None])*(.85+.2*mid[...,None]); bc=mix(bc,pl,off); bc=mix(bc,C(96,80,58),sm(40,0,z)*.4); sk=sm(10.2,9.8,z); bc=mix(bc,C(120,100,76)*(.7+.4*noise(20,156,.8,wh,an=(.2,4))[...,None]),sk); h=.12*(1-off)+.45*lip+.03*fine+1.3*sk-.15*sm(.5,.1,sd); return dict(bc=bc,h=h,ro=mix(.72,.9,off),mask=(1-off)*(1-sk))
@tile((360,300),'Herringbone parquet, worn and dusty')
def CityParquet(wh):
    X,Y=XY(wh); L,W_=60.0,10.0; # straight staves, joints moved row by row
    row=np.floor(Y/W_).astype(int)%30; r=np.random.default_rng(16); off=(r.integers(0,6,30)/6)[row]; x=X/L+off; col=np.floor(x).astype(int)%6; u=(x%1)*L; v=np.mod(Y,W_); d=np.minimum(np.minimum(u,L-u),np.minimum(v,W_-v)); t=r.uniform(.66,1.12,(30,6)).astype(np.float32)[row,col]; gr=noise(30,161,.8,wh,an=(.10,3.0)); fine=noise(2,162,.5,wh,an=(.3,2)); mid=noise(30,163,1,wh); big=noise(160,164,1.4,wh); bc=mix(C(104,72,46),C(150,112,76),gr)*t[...,None]*(.8+.3*fine[...,None]); wear=sm(.45,.9,.6*big+.4*mid); bc=mix(bc,C(140,128,110),wear*.5); g=1-sm(.03,.22,d); bc=mix(bc,C(30,24,20),g*.9); miss=(r.random((30,6))<.02)[row,col]; bc=np.where(miss[...,None],C(74,66,58)*(.6+.5*fine[...,None]),bc); cup=r.uniform(-.1,.1,(30,6)).astype(np.float32)[row,col]; h=-.35*g+cup*(v/W_-.5)*2+.05*gr-.8*miss; return dict(bc=bc,h=h,ro=mix(.45+.15*gr,.85,wear))
@tile((240,240),'Worn vinyl floor of 30 cm tiles in two colours')
def CityLino(wh):
    X,Y=XY(wh); S=30.0; cx,cy=np.floor(X/S).astype(int)%8,np.floor(Y/S).astype(int)%8; r=np.random.default_rng(17); u,v=np.mod(X,S),np.mod(Y,S); d=np.minimum(np.minimum(u,S-u),np.minimum(v,S-v)); ch=((cx+cy)%2); fine=noise(1.5,171,.5,wh); mid=noise(26,172,1,wh); big=noise(120,173,1.3,wh); fl=sm(.72,.85,noise(4,174,.5,wh)); bc=np.where(ch[...,None]==0,C(176,170,152),C(112,118,108))*r.uniform(.86,1.06,(8,8))[cy,cx][...,None]; bc=mix(bc,bc*.72,fl*.5); wear=sm(.4,.95,.6*big+.4*mid); bc=mix(bc,C(112,100,82),wear*.5); g=1-sm(.04,.18,d); bc=mix(bc,C(52,46,38),g*.75); miss=(r.random((8,8))<.045)[cy,cx]; bc=np.where(miss[...,None],C(88,80,70)*(.55+.6*fine[...,None]),bc); tl=r.normal(0,.0016,(2,8,8)); h=-.14*g+tl[0][cy,cx]*u+tl[1][cy,cx]*v-.35*miss+.02*fine; return dict(bc=bc.astype(np.float32),h=h.astype(np.float32),ro=np.where(miss,.9,mix(.38+.1*fine,.8,wear)))
@tile((300,300),'White wall tiles of 15 cm, cracked and dirty')
def CityTiles(wh):
    X,Y=XY(wh); S=15.0; cx,cy=np.floor(X/S).astype(int)%20,np.floor(Y/S).astype(int)%20; r=np.random.default_rng(18); u,v=np.mod(X,S),np.mod(Y,S); d=np.minimum(np.minimum(u,S-u),np.minimum(v,S-v)); fine=noise(1.5,181,.5,wh); mid=noise(26,182,1,wh); big=noise(150,183,1.3,wh); bc=C(198,200,192)*r.uniform(.88,1.04,(20,20))[cy,cx][...,None]*(.95+.07*fine[...,None]); g=1-sm(.12,.26,d); st=noise(44,184,1,wh,an=(3,.16)); bc=mix(bc,C(128,112,82),sm(.6,1,st)*.5); e,_,_=cells(90,185,wh,3,20); brk=(r.random((20,20))<.14)[cy,cx]; ck=(1-sm(.04,.16,e))*brk; miss=(r.random((20,20))<.05)[cy,cx]*1.0; miss=np.maximum(miss,sm(.90,.91,noise(80,186,1.1,wh)))>.5; bc=mix(bc,C(70,62,52),np.clip(g*.85+ck*.8,0,1)); bc=np.where(miss[...,None],C(136,126,110)*(.6+.5*fine[...,None]),bc); tl=r.normal(0,.0022,(2,20,20)); h=.35*(1-g)+tl[0][cy,cx]*(u-7)+tl[1][cy,cx]*(v-7)-.15*ck; h=np.where(miss,-.25+.25*fine,h); return dict(bc=bc.astype(np.float32),h=h.astype(np.float32),ro=np.where(miss|(g>.5),.9,.22+.25*sm(.5,1,big)))
@tile((400,400),'Ceiling: whitewash that peels, brown water stains')
def CityCeiling(wh):
    fine=noise(1.5,191,.5,wh); mid=noise(28,192,1.1,wh); big=noise(200,193,1.5,wh); bc=C(196,192,180)*(.86+.16*mid[...,None])*(.95+.08*fine[...,None]); w=.75*big+.25*mid; bc=mix(bc,C(150,120,78),sm(.66,.84,w)*.5); bc=mix(bc,C(104,76,44),np.exp(-((w-.70)/.012)**2)*.7); e=.7*noise(90,194,1.1,wh)+.3*noise(9,195,.9,wh); off=sm(.80,.805,e); lip=sm(.755,.80,e)*(1-off); bc=mix(bc,C(150,142,126)*(.7+.35*fine[...,None]),off); return dict(bc=bc,h=.22*(1-off)+.45*lip+.06*fine,ro=.9)
@tile((400,400),'Floor of broken plaster, dust, glass and small stones (ruins, under holes)')
def CityDebris(wh):
    fine=noise(1.5,201,.4,wh); mid=noise(26,202,1,wh); big=noise(170,203,1.4,wh); bc=mix(C(120,110,96),C(150,142,128),mid)*(.6+.6*fine[...,None]); h=.5*fine+1.0*mid; r=np.random.default_rng(20)
    for num,seed,keep,s0,hh in ((16000,21,.55,1.2,.8),(2600,22,.5,3.4,2.2),(500,23,.35,8.5,3.6)):
        d,m,i=cells(num,seed,wh,.5,8); k=(r.random(num)<keep)[i]; sz=r.uniform(.6,1,num).astype(np.float32)[i]*s0; s=sm(.05,.35,d)*k*sm(sz*1.25,sz,m+.3*(fine-.5)*s0); pal=np.array([C(168,160,146),C(140,130,116),C(128,74,56),C(184,178,166),C(112,106,98)],np.float32)[r.integers(0,5,num)][i]*r.uniform(.75,1.1,num)[i][...,None]; sh=np.clip(blur(s,hh*3)-s,0,1); bc=mix(bc,C(50,44,38),sh*.6); bc=mix(bc,pal.astype(np.float32)*(.75+.35*fine[...,None]),s); tl=r.normal(0,.16,(num,)).astype(np.float32)[i]; h=h*(1-s)+s*(h*.2+hh*(1+tl*(m/s0)))
    return dict(bc=bc.astype(np.float32),h=h.astype(np.float32),ro=.93)
if __name__=='__main__':
    want=sys.argv[1:] or list(T); J={}
    try: J=json.load(open(TILES+'tiles_city.json'))
    except Exception: pass
    for n in want:
        t=time.time(); f,wh,use,k=T[n]; o=f(wh); save(n,o['bc'],o['h'],o['ro'],wh,o.get('me',0.0),o.get('mask')); J[n]=dict(size_cm=list(wh),use=use,slots=[],offset_z=0); print(n,round(time.time()-t,1),'mean albedo',[round(float(x),3) for x in o['bc'].mean((0,1))],flush=True)
    json.dump(J,open(TILES+'tiles_city.json','w'),indent=1)
