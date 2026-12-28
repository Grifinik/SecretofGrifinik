# paints the hull sheet from the baked position / normal / occlusion maps: panels, rivets, hatches, waves in the skin,
# grime, soot, oil, chipped edges, markings. Writes Heli_Hull_{BaseColor,Normal,ORM}.png
import sys,os,time,numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter,distance_transform_edt,binary_erosion
from PIL import Image,ImageDraw,ImageFont
S=os.path.dirname(os.path.abspath(__file__)); RES=int(sys.argv[1]); OUT=sys.argv[2] if len(sys.argv)>2 else S
T0=time.time()
st=4096//RES
P=np.load(S+'/h_pos_4096.npy')[st//2::st,st//2::st]; N=np.load(S+'/h_nrm_4096.npy')[st//2::st,st//2::st]*2-1
AO=np.load(S+'/h_ao_4096.npy')[st//2::st,st//2::st]; ED=np.load(S+'/h_edge_4096.npy')[st//2::st,st//2::st]
M=np.abs(np.linalg.norm(N,axis=2)-1)<.12
iy,ix=np.nonzero(M); p=P[M]; n=N[M]; ao=gaussian_filter(np.where(M,AO,1),1.0)[M]; ed=ED[M]
X,Y,Z=p.T; nx,ny,nz=n.T; ax,ay,az=np.abs(n).T
cm=1/3.435*st   # cm per texel
print('texels',len(X),round(time.time()-T0,1))
def noise(q,f,seed,octv=4,g=.5):
    r=np.random.default_rng(seed); out=0; amp=1; tot=0
    for o in range(octv):
        L=48; lat=r.random((L,L,L),dtype=np.float32); c=[(q[k]*np.float32(f[k]*2**o)+r.random()*L)%L for k in range(3)]
        out=out+amp*map_coordinates(lat,np.stack(c),order=1,mode='grid-wrap'); tot+=amp; amp*=g
    return (out/tot).astype(np.float32)
Q=(X,Y,Z)
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def line(d,w): return 1-ss(w*.5,w*.5+cm*.8,d)          # a line of width w at distance d
side=ay>=az
A=np.where(side,Z,Y)                                    # the coordinate that runs along a station line
body=(Z<258)&(X>-800)&(np.abs(Y)<125)
tail=(X<-805); dog=(Z>=256)&(X>-180)&~tail; boomtop=(Z>=256)&(X<=-180)&~tail
ST=np.array([-862,-806,-752,-690,-628,-566,-503,-441,-392,-346,-292,-236,-178,-122,-66,-12,47,104,163,221,283,331,377,419,452],np.float32)
si=np.clip(np.searchsorted(ST,X),1,len(ST)-1); dx=np.minimum(np.abs(X-ST[si-1]),np.abs(X-ST[si]))
fx=(X-ST[si-1])/(ST[si]-ST[si-1])
ZS=np.array([20,61,101,148,196,231,262,300,345,390,440],np.float32); YS=np.array([-150,-92,-48,0,48,92,150],np.float32)
def grid(v,G):
    i=np.clip(np.searchsorted(G,v),1,len(G)-1); return i,np.minimum(np.abs(v-G[i-1]),np.abs(v-G[i])),(v-G[i-1])/(G[i]-G[i-1])
zi,dz,fz=grid(Z,ZS); yi,dy,fy=grid(Y,YS)
ai=np.where(side,zi,yi+20); da=np.where(side,dz,dy); fa=np.where(side,fz,fy)
use=(ax<.85)
cell=(si*131+ai*17+(Y>0)*7+tail*301+dog*411)%997
rnd=np.random.default_rng(5); R1=rnd.random(997).astype(np.float32); R2=rnd.random(997).astype(np.float32)
# some neighbouring panels are one big sheet: their line is left out
hasx=R1[(si*77+ai*5+(Y>0)*3)%997]>.0; hasa=R2[(si*31+ai*91+(Y>0)*13)%997]>.22
lx=line(dx,.55)*use; la=line(da,.55)*use*hasa*np.where(side,ay>.25,az>.25)
pan=np.maximum(lx,la)
def rivets(d,al,off,sp,r):
    q=np.abs(((al/sp)%1)-.5)*sp; return 1-ss(r-cm*.6,r+cm*.5,np.hypot(d-off,q))
rv=np.maximum(rivets(dx,A,2.1,3.6,.52)*use, rivets(da,X,2.1,3.6,.52)*use*hasa)
mid=np.abs(fx-.5)*(ST[si]-ST[si-1]); rv2=rivets(mid,A,0,3.6,.42)*use*(R1[cell]>.35)
print('panels',round(time.time()-T0,1))
h=np.zeros(len(X),np.float32); h-=pan*.16; h+=rv*.075; h+=rv2*.045
# the thin skin bulges between its frames
h+=.32*np.maximum(np.sin(np.pi*np.clip(fx,0,1))*np.sin(np.pi*np.clip(fa,0,1)),0)**1.2*(R2[cell]*1.5-.65)*use
h+=(noise(Q,(.03,.03,.03),1,2)-.5)*.5
# hatches: (x, a, width, height, where)  where: L / R side, T top
hat=np.zeros(len(X),np.float32); hatfill=np.zeros(len(X),np.float32); scr=np.zeros(len(X),np.float32); hid=np.zeros(len(X),np.int16)
HT=[(-205,120,34,30,'L'),(-205,120,34,30,'R'),(-262,215,26,18,'L'),(-262,215,26,18,'R'),(-405,170,40,26,'L'),(-470,205,22,22,'R'),
    (-560,225,30,16,'L'),(-575,234,24,14,'R'),(-90,84,42,16,'L'),(24,84,30,16,'L'),(118,72,30,20,'R'),(118,72,30,20,'L'),(300,95,34,26,'L'),(300,95,34,26,'R'),
    (-150,84,24,16,'R'),(-740,262,20,10,'L'),(-885,330,30,36,'R'),(-880,395,22,20,'L'),(-262,170,20,20,'L'),
    (-300,24,34,30,'T'),(-300,-24,34,30,'T'),(-420,0,30,24,'T'),(-560,0,30,16,'T'),(150,0,46,30,'T'),(20,30,40,26,'T'),(20,-30,40,26,'T'),(-90,30,40,26,'T'),(-90,-30,40,26,'T')]
for i,(hx,ha,w,hh,wh) in enumerate(HT):
    ok=(ny>.35) if wh=='L' else (ny<-.35) if wh=='R' else (nz>.4)
    a=Z if wh in'LR' else Y
    k=np.nonzero(ok&(np.abs(X-hx)<w/2+4)&(np.abs(a-ha)<hh/2+4))[0]
    if not len(k): continue
    qx=np.abs(X[k]-hx)-w/2+3; qa=np.abs(a[k]-ha)-hh/2+3
    sd=np.hypot(np.maximum(qx,0),np.maximum(qa,0))+np.minimum(np.maximum(qx,qa),0)-3
    hat[k]=np.maximum(hat[k],line(np.abs(sd),.7)); hatfill[k]=np.maximum(hatfill[k],1-ss(-.2,.2,sd)); hid[k]=np.where(sd<0,i+1,hid[k])
    # fasteners every ~8 cm inside the rim
    ux,ua=X[k]-hx,a[k]-ha; nxs=max(2,round((w-4)/8)); nas=max(2,round((hh-4)/8)); s_=np.zeros(len(k),np.float32)
    for q in range(nxs+1):
        for e in(-1,1): s_=np.maximum(s_,1-ss(.62,.62+cm,np.hypot(ux-(-w/2+2.2+q*(w-4.4)/nxs),ua-e*(hh/2-2.2))))
    for q in range(nas+1):
        for e in(-1,1): s_=np.maximum(s_,1-ss(.62,.62+cm,np.hypot(ux-e*(w/2-2.2),ua-(-hh/2+2.2+q*(hh-4.4)/nas))))
    scr[k]=np.maximum(scr[k],s_)
keep=1-hatfill
h=h*(1-.85*hatfill)+(-.2*hat)+hatfill*.03-scr*.05; pan*=keep; rv*=keep; rv2*=keep
print('hatches',round(time.time()-T0,1))
# ------------------------------------------------------------ colour (linear)
base=np.array([.052,.056,.062],np.float32)
n1=noise(Q,(.012,.012,.012),2); n2=noise(Q,(.09,.09,.09),3); n3=noise(Q,(.6,.6,.6),4,3)
v=1+.22*(R1[cell]-.5)+.5*(n1-.5)+.22*(n2-.5)+.12*(n3-.5)
v*=1+.16*ss(.2,.9,nz)-.14*ss(.2,.9,-nz)                   # the sun bleached the top
v*=1+hatfill*.35*(R2[(hid*37)%997]-.45)
col=base[None]*v[:,None]
# touched-up paint: soft patches of a slightly other gray
tp=ss(.62,.66,noise(Q,(.02,.02,.028),7,3)); col=col*(1-tp[:,None])+col*np.array([1.22,1.2,1.14],np.float32)*tp[:,None]
rough=.56+.16*(n2-.5)+.12*(n1-.5)+.05*tp; metal=np.zeros(len(X),np.float32)
# markings
FB='/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf'
def text(lines,px=220,fill=255,stencil=True):
    f=ImageFont.truetype(FB,px); w=max(int(f.getlength(t)) for t in lines)+40; im=Image.new('L',(w,int(px*1.0)*len(lines)+30)); d=ImageDraw.Draw(im)
    for i,t in enumerate(lines): d.text((w/2,15+int(px*1.0)*(i+.5)),t,font=f,fill=fill,anchor='mm')
    return np.array(im,np.float32)/255
def decal(img,cx,ca,width,where,color,op=.9,wear=.5,minabs=0,rng=None):
    global col,rough
    hh=width*img.shape[0]/img.shape[1]; ok=(ny>.3) if where=='L' else (ny<-.3) if where=='R' else (nz>.4)
    if rng is not None: ok=ok&rng
    a=Z if where in'LR' else Y
    k=np.nonzero(ok&(np.abs(X-cx)<width/2)&(np.abs(a-ca)<hh/2))[0]
    if not len(k): print('decal misses',cx,ca); return
    # seen from the left (+Y) the nose is on the left hand
    u=(X[k]-cx)/width; u=(-u if where=='L' else u)+.5; vv=.5-(a[k]-ca)/hh
    m=map_coordinates(img,[vv*(img.shape[0]-1),u*(img.shape[1]-1)],order=1)
    m*=op*(1-wear*ss(.5,.68,noise((X[k],Y[k],Z[k]),(.25,.25,.25),31,3)))
    col[k]=col[k]*(1-m[:,None])+np.array(color,np.float32)[None]*m[:,None]; rough[k]=rough[k]*(1-m)+.62*m
LG=(.17,.18,.19); W=(.5,.5,.48); YE=(.52,.34,.03); RD=(.32,.03,.022)
logo=Image.open('/home/user/SecretofGrifinik/ArtSource/Logo/T_Oxwell_Logo_Dark.png').convert('RGBA')
La=np.array(logo,np.float32)/255; Ll=np.where(La<=.04045,La/12.92,((La+.055)/1.055)**2.4)
def logod(cx,cz,w,where,rng=None):
    global col
    ok=(ny>.2) if where=='L' else (ny<-.2)
    if rng is not None: ok=ok&rng
    k=np.nonzero(ok&(np.abs(X-cx)<w/2)&(np.abs(Z-cz)<w/2))[0]
    u=(X[k]-cx)/w; u=(-u if where=='L' else u)+.5; vv=.5-(Z[k]-cz)/w; hS,wS=La.shape[:2]
    c=[vv*(hS-1),u*(wS-1)]; al=map_coordinates(La[...,3],c,order=1)*.92*(1-.55*ss(.52,.7,noise((X[k],Y[k],Z[k]),(.22,.22,.22),33,3)))
    for j in range(3): col[k,j]=col[k,j]*(1-al)+map_coordinates(Ll[...,j],c,order=1)*.62*al
out=np.abs(Y)>40
logod(-330,182,90,'L',out); logod(-330,182,90,'R',out); logod(-900,340,64,'L',np.abs(Y)>2)
for w in'LR':
    decal(text(['OX-07']),-628,243,44,w,LG,.95,.5)
    decal(text(['DANGER','KEEP CLEAR OF ROTOR']),-716,250,40,w,W,.8,.5)
    decal(text(['OXWELL CORPORATION']),-885,300 if w=='R' else 285,44,w,LG,.9,.5)
decal(text(['RESCUE']),92,150,30,'R',YE,.95,.35)
arrow=np.zeros((60,160),np.float32); ay_,ax_=np.mgrid[0:60,0:160]
arrow[(np.abs(ay_-30)<9)&(ax_>50)]=1; arrow[(ax_<=60)&(np.abs(ay_-30)<ax_*.5)]=1
decal(arrow,92,138,26,'R',YE,.95,.35)
decal(text(['FIRE EXTINGUISHER','INSIDE']),92,122,22,'R',W,.7,.4)
for (x,z,w,t) in [(-205,101,'L',['FUEL','2 x 680 L']),(-205,101,'R',['GROUND','HERE']),(-262,203,'L',['HYD. PRESSURE','CHECK']),(-405,152,'L',['BATTERY 24 V']),(300,78,'L',['AVIONICS']),(300,78,'R',['AVIONICS']),(118,58,'L',['NO PUSH']),(24,72,'L',['EXT. POWER']),(-560,214,'L',['TAIL SHAFT']),(-575,223,'R',['NO HAND HOLD'])]:
    decal(text(t),x,z,17,w,W,.62,.5)
for (x,y,t) in [(-250,0,['NO STEP']),(-480,0,['NO STEP']),(70,0,['NO STEP']),(-90,0,['OIL','COOLER'])]: decal(text(t),x,y,24,'T',W,.62,.5)
# warning band in front of the tail rotor
b=((X>-792)&(X<-780)&~tail)*(1-.5*ss(.5,.66,noise(Q,(.25,.25,.25),35,3)))*.85; col=col*(1-b[:,None])+np.array(RD,np.float32)*b[:,None]
print('markings',round(time.time()-T0,1))
# dirt
grime=ss(.35,.95,1-ao)*(.55+.7*n2)
col*=(1-.6*np.clip(grime,0,1))[:,None]; rough+=.12*grime
seam=np.clip(np.maximum(1-ss(0,4.5,dx),(1-ss(0,4.5,da))*hasa)*use*ss(.35,.6,n2),0,1); col*=(1-.28*seam*keep)[:,None]
sv=noise((X,Y,Z),(.32,.32,.014),11,3); up=1-ss(.35,.75,az)
streak=ss(.5,.72,sv)*up*(.45+.8*n1); col*=(1-.42*streak)[:,None]; rough-=.1*streak
sv2=ss(.62,.76,noise((X,Y,Z),(.5,.5,.012),12,2))*up; col=col*(1-.16*sv2[:,None])+np.array([.12,.115,.1],np.float32)*(.16*sv2[:,None]); rough+=.08*sv2
col*=(1-.8*pan)[:,None]; col*=(1-.75*hat)[:,None]; col*=(1+.18*rv+.1*rv2)[:,None]; col*=(1-.5*scr)[:,None]
# mud thrown up at the belly
mud=(1-ss(48,112,Z+26*(n2-.5)))*ss(.3,.62,noise(Q,(.05,.05,.05),13,4))*(X>-520); col=col*(1-.6*mud[:,None])+np.array([.075,.062,.045],np.float32)*(.6*mud[:,None]); rough=rough*(1-mud)+.86*mud
# exhaust soot along the boom, oil that runs down from the engine deck
so=ss(208,268,Z)*ss(-140,-215,X)*ss(-720,-330,X)*ss(4,30,np.abs(Y))*(.35+1.1*noise(Q,(.016,.05,.05),14,4)); so=np.clip(so*1.25,0,.93)
col=col*(1-so[:,None])+np.array([.011,.0105,.010],np.float32)*so[:,None]; rough=rough*(1-so)+.82*so
r=np.random.default_rng(9)
for i in range(26):
    x0=r.uniform(-165,225); L=r.uniform(25,110); w=r.uniform(.6,2.2); s=r.choice([-1,1])
    k=np.nonzero((np.abs(X-x0)<9)&(ny*s>.15)&(Z<262)&(Z>258-L-10))[0]
    if not len(k): continue
    wob=x0+3*np.sin(Z[k]*.05+i)+1.2*np.sin(Z[k]*.17+i*2); d=np.abs(X[k]-wob); t=(260-Z[k])/L
    m=(1-ss(w*.5,w*.5+1.2,d))*(1-ss(.5,1,t))*.75; col[k]=col[k]*(1-m[:,None])+np.array([.014,.011,.008],np.float32)*m[:,None]; rough[k]=rough[k]*(1-m)+.24*m
# chipped edges, scratches: primer, then bare metal
cn=noise(Q,(.35,.35,.35),15,4); e=np.clip((1-ed-.12)*2.4,0,1)*np.where((Z>250)&(X<-150)&(X>-800),.45,1)
near=np.exp(-((X-(-25))**2/110**2+((Z-60)/45)**2))*(ny<0)            # boots at the door sill
chip=np.clip(e*ss(.44,.56,cn+.10*near)+ss(.79,.81,cn+.06*near)*.8+scr*ss(.5,.6,cn)*.8,0,1)
pr=ss(.05,.45,chip); mt=ss(.5,.85,chip)
col=col*(1-pr[:,None])+np.array([.17,.165,.13],np.float32)*pr[:,None]; col=col*(1-mt[:,None])+np.array([.42,.42,.43],np.float32)*mt[:,None]
metal=mt; rough=rough*(1-mt)+.38*mt; h-=.03*pr
rough=np.clip(rough+.05*(n3-.5),.18,.95)
print('dirt',round(time.time()-T0,1))
# ------------------------------------------------------------ height -> tangent normal, by texel differences of position
H=np.zeros((RES,RES),np.float32); H[M]=h
def dif(axis,sgn):
    Hp=np.roll(H,-1,axis); Hm=np.roll(H,1,axis); Mp=np.roll(M,-1,axis)&M; Mm=np.roll(M,1,axis)&M
    Pp=np.roll(P,-1,axis); Pm=np.roll(P,1,axis)
    dp=np.linalg.norm(Pp-P,axis=2); dm=np.linalg.norm(P-Pm,axis=2); lim=cm*3.2
    Mp&=(dp<lim)&(dp>1e-5); Mm&=(dm<lim)&(dm>1e-5)
    a=np.where(Mp,(Hp-H)/np.maximum(dp,1e-5),0); b=np.where(Mm,(H-Hm)/np.maximum(dm,1e-5),0); c=Mp.astype(np.float32)+Mm
    return sgn*(a+b)/np.maximum(c,1)
gu=dif(1,1); gv=dif(0,-1)                                  # v runs up, rows run down
fine=noise(Q,(1.6,1.6,1.6),21,2)                            # orange peel of the paint
F=np.zeros((RES,RES),np.float32); F[M]=fine*.012; H=F; gu+=dif(1,1); gv+=dif(0,-1)
nt=np.dstack([-gu,-gv,np.ones_like(gu)]); nt/=np.linalg.norm(nt,axis=2,keepdims=True)
print('normal',round(time.time()-T0,1), 'mean tilt',float(np.degrees(np.arccos(nt[M][:,2])).mean()))
def fill(img,fillv):
    A=np.zeros((RES,RES,img.shape[1]),np.float32); A[M]=img; return A
idx=distance_transform_edt(~M,return_distances=False,return_indices=True)
def save(A,name,srgb=False):
    A=A[idx[0],idx[1]]
    if srgb: A=np.clip(A,0,1); A=np.where(A<=.0031308,A*12.92,1.055*A**(1/2.4)-.055)
    Image.fromarray((np.clip(A,0,1)*255+.5).astype(np.uint8)).save(f'{OUT}/Heli_Hull_{name}.png',compress_level=4)
save(fill(col,0),'BaseColor',True); save(nt*.5+.5,'Normal'); save(fill(np.stack([np.clip(.25+.75*ao,0,1),rough,metal],1),0),'ORM')
print('done',round(time.time()-T0,1))
