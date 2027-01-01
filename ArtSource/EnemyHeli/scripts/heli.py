# heli.py : the enemies' attack helicopter as clean game geometry -> work/geo.npz
from kit import *
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def hull(rows,cls,r=5,step=22,n=3,wn=True,yc=0,sub=True):       # rows: x, then (y,z) corners from the keel to the top
    R=np.array(rows,float); R=R[np.argsort(R[:,0])]; f=PchipInterpolator(R[:,0],R[:,1:],axis=0); xs=np.unique(np.concatenate([np.linspace(a,b,max(2,int(round((b-a)/step))+1)) for a,b in zip(R[:,0],R[1:,0])])) if sub else R[:,0]; secs=[]
    for x in xs:
        q=f(x).reshape(-1,2); ring=[(yc+y,z) for y,z in q]+[(yc-y,z) for y,z in q[::-1]]; ring=rnd(ring,min(r,.3*q[:,0].max()+.6),n); secs.append([(x,y,z) for y,z in ring])
    return loft(secs,cls,0,1,60,wn=wn)
# ------------------------------------------------ the hull: keel, chine, shoulder, top
HULL=hull([(580,5,132,9,142,8,149,4,154),(552,17,116,27,138,24,155,12,166),(500,26,101,41,134,37,167,20,184),(430,33,89,51,130,47,184,24,202),(340,37,80,57,127,54,199,40,212),(200,39,74,62,125,61,212,46,238),(80,39,72,66,125,66,222,46,262),(-70,37,76,66,129,64,226,42,268),(-180,31,95,57,144,55,226,36,264),(-280,21,136,42,174,40,226,25,256),(-380,14,169,30,197,28,228,17,250),(-560,10,192,22,212,21,234,12,248),(-742,8,206,17,221,16,238,9,248)],'PUR',r=5); T=bvh(HULL)
G['t']='plate'
# armour along the belly side, one line from the nose to the wing
for s in(1,-1):
    onto(T,[(470,112),(505,133),(300,133),(268,104)],s,2.2,'PUR',ch=1.2,sub=3); onto(T,[(262,104),(294,133),(98,133),(66,98)],s,2.2,'PUR',ch=1.2,sub=3)
    onto(T,[(-60,140),(-40,214),(-150,214),(-190,164)],s,1.6,'PUR',ch=.9,sub=2)
    # the slanted eyes of the nose
    onto(T,[(556,150),(536,158),(452,176),(470,160),(520,147)],s,1.6,'BLK',ch=.6,sub=2); onto(T,[(549,150.5),(533,155.3),(474,168),(486,160),(522,149.5)],s,2.5,'GLW',ch=.3,sub=2,bev=0)
    # hatches, steps, grilles
    onto(T,[(395,140),(395,176),(318,186),(318,140)],s,.7,'PUR',ch=.4,sub=2)
    for x,z in((250,148),(205,170),(150,150)): onto(T,[(x-13,z-5),(x-13,z+5),(x+13,z+5),(x+13,z-5)],s,.5,'BLK',ch=.3); a,n=skin(T,x,z+4.2,s); beam(a+n*1.6+V3(-11,0,0),a+n*1.6+V3(11,0,0),1.3,1.3,'MET',bev=.3)
    for i in range(6): onto(T,[(-212-i*9,186),(-206-i*9,212),(-210.5-i*9,212),(-216.5-i*9,186)],s,1.5,'BLK',ch=.4)
    onto(T,[(-322,214),(-330,219),(-442,223.5),(-434,219)],s,1.0,'GLW',ch=.2,sub=2,bev=0)          # light strip for flying in formation
    onto(T,[(-470,214),(-470,236),(-512,237),(-512,216)],s,3.6,'BLK',ch=.8)                        # flares
    for i in range(5):
        for j in range(3): a,n=skin(T,-474.5-i*8.2,218.5+j*6.4,s); lathe(a+n*3.2,n,[(0,2.4),(.9,2.4),(1.0,1.9),(.6,1.8),(.6,0)],'MET',8)
G['t']='can'
# ------------------------------------------------ two seats, one behind the other; golden glass
F=[(462,16,196),(350,44,208),(254,51,216),(354,19,264),(258,24,277)]; Rr=[(266,22.5,275),(256,51,216),(196,54,222),(88,57,234),(206,21,326),(88,25,336)]
def m_(p): return (p[0],-p[1],p[2])
def solid(faces,cls='PUR'):
    vs=[];ix=[]
    for f in faces: ix.append(list(range(len(vs),len(vs)+len(f)))); vs+=list(f)
    emit(vs,ix,cls,1.6,2,18)
def mir(fs): return fs+[[m_(p) for p in f[::-1]] for f in fs]
a,b,c,d,e=F; low=lambda p:(p[0],p[1]*.9,p[2]-22)
sF=[[a,b,d],[b,c,e,d]]; mid=[[m_(a),a,d,m_(d)],[m_(d),d,e,m_(e)]]
solid(mir(sF+[[low(a),low(b),b,a],[low(b),low(c),c,b]])+mid+[[m_(c),m_(e),e,c],[m_(low(c)),m_(c),c,low(c)],[low(a),a,m_(a),m_(low(a))],[low(c),low(b),low(a),m_(low(a)),m_(low(b)),m_(low(c))]])
h,g_,i_,j,k,l=Rr; sR=[[h,g_,i_,k],[i_,j,l,k]]; midR=[[m_(h),h,k,m_(k)],[m_(k),k,l,m_(l)]]
solid(mir(sR+[[low(g_),low(i_),i_,g_],[low(i_),low(j),j,i_]])+midR+[[m_(j),m_(l),l,j],[m_(low(j)),m_(j),j,low(j)],[low(g_),g_,h,m_(h),m_(g_),m_(low(g_))],[low(j),low(i_),low(g_),m_(low(g_)),m_(low(i_)),m_(low(j))]])
def half(q): A,B,C_,D_=[V3(*p) for p in q]; m0=(A+B)/2; m1=(C_+D_)/2; return [[m0,B,C_,m1],[A,m0,m1,D_]]
for q in mir(sF+sR): pane(q,4.2,'GLS',out=.5)
for w in(mid[0],midR[0]):
    for q in half(w): pane(q,2.4,'GLS',out=.5)
for w in(mid[1],midR[1]): pane(w,5,'GLS',out=.5)
for s in(1,-1):          # hinges, handles, mirror, wire cutter
    for p,q in((d,e),(k,l)):
        p,q=V3(p[0],s*p[1],p[2]),V3(q[0],s*q[1],q[2])
        for t in(.18,.8): c0=p+(q-p)*t; rod(c0+V3(7,s*.8,.6),c0+V3(-7,s*.8,.6),1.5,'MET',n=8)
    for x,y,z in((300,48.6,213),(140,56.8,229.5)): beam((x-9,s*(y+1.4),z-3),(x+9,s*(y+1.4),z-4),1.6,2.2,'BLK',bev=.4)
    beam((330,s*24,262),(338,s*52,268),1.6,1.6,'BLK',bev=.3); prism([(-5,-5),(5,-4),(5,4),(-5,5)],334,338.5,'BLK',ch=.6,pl='yz') if 0 else loft([[(338+x_,s*(55+y_),268+z_) for y_,z_ in((-5,-4),(5,-4.5),(5,4.5),(-5,4))] for x_ in(-1.4,1.4)],'BLK',.5)
prism([(470,193),(425,224),(420,224),(440,198),(452,190)],-.9,.9,'MET',bev=.2); prism([(262,276),(236,306),(231,303),(248,276)],-.9,.9,'MET',bev=.2)
G['t']='deck'
# ------------------------------------------------ engine deck and mast
DECK=hull([(98,50,226,55,250,38,310,25,334),(40,52,228,58,254,42,318,27,344),(-50,50,228,56,254,42,316,27,342),(-140,42,226,48,250,36,300,22,322),(-240,28,222,32,242,24,268,13,280),(-330,14,222,18,234,13,247,7,252)],'PUR',r=4); TD=bvh(DECK)
for s in(1,-1):
    for i in range(7): onto(TD,[(-66-i*11,262),(-60-i*11,300-i*2.2),(-65-i*11,300-i*2.2),(-71-i*11,262)],s,1.6,'BLK',ch=.4)
for i in range(6): onto(TD,[(-100-i*10,-12),(-100-i*10,12),(-105-i*10,12),(-105-i*10,-12)],'T',1.5,'BLK',ch=.4)
G['t']='eng'
# engines: octagon boxes with slanted mouths
def eng(s):
    def o8(x,y,z,hw,hh,c,sh=0.): return [(x+sh*(b/hh)*1.0+0*a,s*(y+a),z+b) for a,b in((-hw,-hh+c),(-hw+c,-hh),(hw-c,-hh),(hw,-hh+c),(hw,hh-c),(hw-c,hh),(-hw+c,hh),(-hw,hh-c))]
    y,z=80,262
    loft([o8(64,y,z,21,25,8,-13),o8(75,y,z,24,28,9,-14),o8(78,y,z,24,28,9,-14),o8(20,y,z+1,27,31,10,-6),o8(-60,y,z+1,27,31,10),o8(-120,y-2,z,23,26,9),o8(-150,y-3,z-1,19,21,8)][2:],'PUR',2.2,2,20,cap='b')
    loft([o8(80,y,z,24.6,28.6,9,-14),o8(84,y,z,23,27,9,-14),o8(80,y,z,19.5,23.5,8,-14),o8(66,y,z,18.6,22.6,7.4,-12.6)],'PUR',.8,1,20,cap=False)
    loft([o8(66.4,y,z,18.6,22.6,7.4,-12.6),o8(30,y,z,16,20,7,-8),o8(29,y,z,2,2,.5,-1)],'BLK',0,cap='b')
    for t in np.linspace(-15,15,6): beam((66+12.6*.9,s*(y+t),z-21),(66-12.6*.9,s*(y+t),z+21),1.1,4.5,'BLK',up=X,bev=.25)
    # exhaust, turned outwards, dark metal with slats
    loft([o8(-146,y-3,z-1,17.5,19.5,7),o8(-172,y+2,z+1,18,19,7),o8(-205,y+14,z+5,17,17,6.5),o8(-206,y+14.4,z+5,14.5,14.5,5.5),o8(-180,y+4,z+2,13.5,13.5,5)],'MET',.9,1,20,cap='b')
    for i in range(5): x=-152-i*9; w_=18.6+.2*i; loft([o8(x,y-2.4+i*2.3,z-.6+i*.7,w_,20.4-.3*i,7.4),o8(x-3.4,y-1.5+i*2.3,z-.3+i*.7,w_,20.4-.3*i,7.4)],'BLK',.4)
    beam((10,s*52,262),(-70,s*52,262),44,34,'PUR',bev=2)
    prism([(28,232),(40,246),(-90,246),(-108,234)],s*106,s*109,'BLK',ch=.8); prism([(18,268),(26,282),(-52,282),(-60,268)],s*106.6,s*108.4,'PUR',ch=.6)
    for x in(6,-42): lathe((x,s*107,250),(0,s,0),[(0,2.4),(3.0,2.4),(3.6,1.8),(3.6,0)],'MET',8)
for s in(1,-1): eng(s)
G['t']='small'
lathe((0,0,336),Z,[(0,34),(6,33),(14,20),(16,15)],'BLK',20,.5); 
G['t']='wing'
# ------------------------------------------------ little wings with the weapons
def sect(y,xl,xt,z,t,s): c=xl-xt; return [(xl,s*y,z),(xl-.16*c,s*y,z+t*.5),(xl-.55*c,s*y,z+t*.5),(xt,s*y,z+.5),(xt,s*y,z-.5),(xl-.55*c,s*y,z-t*.42),(xl-.16*c,s*y,z-t*.42)]
WZ=lambda y:176-(y-50)*.11
for s in(1,-1):
    G['t']='wing'
    loft([sect(48,72,-66,WZ(48),24,s),sect(70,64,-62,WZ(70),20,s),sect(236,26,-52,WZ(236),13,s),sect(246,14,-48,WZ(246),9,s)],'PUR',1.0,2,14)
    loft([sect(150,.8,-59.5,WZ(150)-.2,17.4,s),sect(153,.4,-59.5,WZ(153)-.2,17.4,s)],'BLK',.2) if 0 else None
    G['t']='store'
    zt=WZ(246); prism([(52,zt-4),(58,zt),(52,zt+4),(-70,zt+4),(-78,zt),(-70,zt-4)],s*245,s*253,'BLK',ch=1.2)
    yy=s*262; lathe((0,yy,zt),X,[(-88,4.6),(-84,5.6),(70,5.6),(72,5.0),(84,4.6),(94,2.6),(96,0)],'PUR',14,ang=30); lathe((0,yy,zt),X,[(86,4.4),(93,2.9),(96.3,1.2),(96.6,0)],'GLS',14)
    for a_ in range(4):
        q=math.radians(45+90*a_); cy,cz=math.cos(q),math.sin(q)
        for x0,x1,x2,r_ in((-58,-88,-90,15),(62,50,47,10)): f_=[(x0,5),(x1+6,r_),(x2,r_),(x2+1,5)]; tn=V3(0,-cz,cy)*.4; loft([[V3(x,yy+cy*r,zt+cz*r)+tn*e_ for x,r in f_] for e_ in(-1,1)],'BLK',.15)
    lathe((-78,s*249,zt),(-1,0,0),[(0,3),(3,2.8),(5,1.6),(5.6,0)],'GLW',10)
    # rocket pod
    y1=s*122; z1=WZ(122)-46; prism([(34,z1+20),(22,WZ(122)-6),(-50,WZ(122)-5),(-62,z1+20)],y1-5,y1+5,'PUR',ch=1.6,bev=.6); prism([(24,z1+17),(24,z1+24),(-48,z1+24),(-48,z1+17)],y1-9,y1+9,'BLK',ch=1)
    lathe((0,y1,z1),X,[(-98,13),(-94,17),(-80,20),(76,20),(88,18.6),(90,17.6),(86.5,17.2),(86.5,0)],'PUR',28,ang=30)
    for x in(-52,20): lathe((0,y1,z1),X,[(x,19.9),(x,20.9),(x+5,20.9),(x+5,19.9)],'BLK',28)
    hs=[(0,0)]+[(8*math.cos(t),8*math.sin(t)) for t in np.radians(np.arange(0,360,60))]+[(14.2*math.cos(t),14.2*math.sin(t)) for t in np.radians(np.arange(15,375,30))]
    for u,w in hs: lathe((86,y1+u,z1+w),X,[(0,3.4),(1.6,3.4),(1.6,2.8),(-.2,2.8)],'MET',10); lathe((82,y1+u,z1+w),X,[(4.6,2.5),(5.0,2.4),(7.4,1.2),(8.0,0)],'GLW' if 0 else 'BLK',8)
    lathe((-96,y1,z1),(-1,0,0),[(0,12),(3,11),(0,9),(-3,0)],'BLK',16)
    # four heavy missiles
    y2=s*196; z2=WZ(196)-34; prism([(24,z2+11),(14,WZ(196)-5),(-44,WZ(196)-4),(-54,z2+11)],y2-4.5,y2+4.5,'PUR',ch=1.4,bev=.6); prism([(44,z2+4),(40,z2+13),(-62,z2+13),(-66,z2+4)],y2-15,y2+15,'BLK',ch=2)
    prism([(38,z2-22),(34,z2+6),(-58,z2+6),(-62,z2-22)],y2-2.5,y2+2.5,'BLK',ch=.8)
    for dy in(-11.5,11.5):
        for dz in(-4,-26):
            c0=(0,y2+dy,z2+dz-3); lathe(c0,X,[(-84,6),(-81,7.8),(62,7.8),(64,7.0),(73,6.2),(80,3.6),(82,0)],'PUR',14,ang=30); lathe(c0,X,[(70,6.55),(74,6.1),(80.4,3.7),(82.6,0)],'GLS',14); lathe(c0,X,[(40,7.75),(40,8.1),(44,8.1),(44,7.75)],'MET',14)
            beam((30,y2+dy*.55,z2+dz-3+6),(-50,y2+dy*.55,z2+dz-3+6),5,3,'BLK',bev=.4)
            for a_ in range(4):
                q=math.radians(45+90*a_); cy,cz=math.cos(q),math.sin(q)
                for x0,x1,x2,r_ in((-58,-76,-80,14.5),(22,10,7,12.5)): f_=[(x0,7),(x1+5,r_),(x2,r_),(x2+1,7)]; tn=V3(0,-cz,cy)*.4; loft([[V3(x,c0[1]+cy*r,c0[2]+cz*r)+tn*e_ for x,r in f_] for e_ in(-1,1)],'BLK',.15)
G['t']='ring'
# ------------------------------------------------ tail: fan in a ring, fin, small wing
C0=V3(-812,0,268); n_=44; th=np.linspace(0,2*np.pi,n_,endpoint=False)
def ringr(t):       # outside of the ring, pulled to the boom in front and down to the skid
    t=(t+np.pi)%(2*np.pi)-np.pi; return 82+16*np.exp(-(t/.55)**2)+9*np.exp(-((t+1.9)/.5)**2)
def rg(R,y): return [(C0[0]+r*math.cos(t),y,C0[2]+r*math.sin(t)) for r,t in zip(R,th)]
ro=np.array([ringr(t) for t in th]); q=[rg(np.full(n_,59.),-16),rg(np.full(n_,63.),-18.5),rg(ro-7,-14),rg(ro,-5),rg(ro,5),rg(ro-7,14),rg(np.full(n_,63.),18.5),rg(np.full(n_,59.),16)]; loft(q+[q[0]],'PUR',0,1,40,cap=False,wn=True)
loft([rg(np.full(n_,59.1),-15.8),rg(np.full(n_,57.6),-15.5),rg(np.full(n_,57.6),15.5),rg(np.full(n_,59.1),15.8)],'BLK',0,1,40,cap=False)
for a_ in(90,210,330): q=math.radians(a_+12); beam(C0+V3(12*math.cos(q),-9,12*math.sin(q)),C0+V3(58*math.cos(q),-9,58*math.sin(q)),5,9,'BLK',up=Y,bev=.8)
lathe(C0+V3(0,-14,0),Y,[(0,8),(1.5,13),(14,14)],'BLK',18)
G['g']='FAN'; lathe(C0+V3(0,1,0),Y,[(0,14),(8,14),(11,10),(12.5,0)],'MET',18,.4)
for i in range(11):
    q=2*np.pi*i/11; r=V3(math.cos(q),0,math.sin(q)); t=np.cross(V3(0,1,0),r); secs=[]
    for R_,w_,tw in((12,9,52),(30,11,42),(56,12,30)): a_=math.radians(tw); u=t*math.cos(a_)+V3(0,1,0)*math.sin(a_); v_=np.cross(r,u); c0=C0+V3(0,5,0)+r*R_; secs.append([c0+u*w_*.6,c0+u*w_*.2+v_*.9,c0-u*w_*.5,c0+u*w_*.2-v_*.9])
    loft(secs,'BLK',0,1,40)
G['g']='BODY'
G['t']='fin'
def fin(rows,cls,t0=5): # rows: x lead, x trail, z, thickness
    loft([[(a,0,z),(a-.22*(a-b),t/2,z),(a-.6*(a-b),t/2,z),(b,.4,z),(b,-.4,z),(a-.6*(a-b),-t/2,z),(a-.22*(a-b),-t/2,z)] for a,b,z,t in rows],cls,.9,2,12)
fin([(-742,-868,320,18),(-778,-880,370,13),(-836,-908,452,9),(-846,-912,460,6)],'PUR'); fin([(-868,-884,336,7),(-882,-900,372,6.4),(-909,-922,446,4.5)],'BLK'); fin([(-782,-848,190,11),(-812,-858,150,7.5),(-818,-858,142,5)],'PUR')
for s in(1,-1):
    loft([[(a,s*y,z),(a-.25*(a-b),s*y,z+t/2),(a-.6*(a-b),s*y,z+t/2),(b,s*y,z+.4),(b,s*y,z-.4),(a-.6*(a-b),s*y,z-t/2),(a-.25*(a-b),s*y,z-t/2)] for y,a,b,z,t in((10,-622,-690,238,10),(104,-652,-700,236,7),(108,-655,-700,236,5))],'PUR',.7,2,12)
    prism([(-634,222),(-668,276),(-704,280),(-708,232),(-694,214)],s*107,s*111.5,'PUR',ch=1.0,bev=.5)
G['t']='gear'; rod((-838,0,150),(-856,0,104),3.4,'MET',2.6); beam((-820,0,154),(-858,0,108),4,6,'BLK',bev=.8); 
for s in(1,-1): beam((-862,s*7,107),(-869,s*7,88),2.4,5,'BLK',up=X,bev=.4)
rod((-862,-8,107),(-862,8,107),2.6,'MET'); lathe((-869,-5,88),Y,[(0,8),(0,15),(1.6,17.5),(8.4,17.5),(10,15),(10,8)],'RUB',20,ang=30)
G['t']='gear'
# ------------------------------------------------ wheels
for s in(1,-1):
    a=V3(96,s*48,108); b=V3(66,s*96,40); beam(a,b,13,11,'PUR',up=X,bev=1.6,w2=8,h2=8); rod((20,s*50,150),(62,s*92,48),4.6,'MET',n=12); rod((20,s*50,150),(42,s*72,96),6.4,'BLK',n=12); rod((66,s*84,36),(66,s*108,36),4,'MET',n=12)
    onto(T,[(116,92),(116,122),(74,126),(74,94)],s,3,'BLK',ch=1.2)
    w=(66,s*96,36); lathe(w,(0,s,0),[(0,14),(0,27),(3,33),(7,35.5),(15,35.5),(19,33),(22,27),(22,17),(19,16)],'RUB',34,ang=26); lathe(w,(0,s,0),[(1,17),(20,17),(21,15.4),(16,13),(16,6),(23,5),(24,3.6),(24,0)],'MET',20,.3)
    for i in range(6): t=math.radians(60*i); lathe((66+10*math.cos(t),s*111.5,36+10*math.sin(t)),(0,s,0),[(0,1.7),(2,1.7),(2.4,1.2),(2.4,0)],'BLK',6)
G['t']='small'
# ------------------------------------------------ nose: sensor drum with four lenses
lathe((530,0,86),Z,[(0,9),(2,13),(20,14),(24,12.5),(34,12)],'BLK',24,.4)
for y in(-5.6,5.6):
    for z,r in((101,3.9),(93,2.7)): lathe((543-abs(y)*.35-0,y,z),(1,y*.02,0),[(-4,r+1),(1.2,r+1),(1.6,r+.5),(.5,r)],'MET',14); lathe((542.4-abs(y)*.35,y,z),(1,0,0),[(0,r),(1.0,r*.8),(1.5,0)],'GLW',14)
for s in(1,-1): rod((566,s*14,150),(596,s*17,151),1.0,'MET',.6,8); rod((548,s*24,150),(566,s*14,150),1.8,'BLK',1.2,8)
lathe((452,0,83),(.45,0,-1),[(-6,9),(4,9.6),(9,9),(9,8),(7.4,7.6)],'BLK',18); lathe((452,0,83),(.45,0,-1),[(7,7.7),(8.2,6),(8.6,0)],'GLW',18) if 0 else lathe((452,0,83),(.45,0,-1),[(7,7.7),(8.2,6),(8.6,0)],'GLS',18)
G['t']='gun'
# ------------------------------------------------ the gun under the chin
lathe((372,0,64),Z,[(0,17),(3,20),(14,22),(22,22)],'BLK',26,.5)
G['g']='GUN'; lathe((372,0,48),Z,[(0,9),(2,12),(14,13),(18,13)],'BLK',22,.4)
for s in(1,-1): prism([(356,62),(388,62),(392,42),(380,34),(362,34),(354,44)],s*13,s*17,'PUR',ch=1.0,bev=.5)
prism([(342,54),(404,54),(412,48),(412,38),(400,32),(346,32),(338,40)],-9,9,'BLK',ch=2.4,bev=.6); lathe((410,0,43),X,[(0,8.6),(16,8.6),(18,7),(26,7)],'MET',18,.3)
for i in range(3): q=math.radians(90+120*i); rod((430,4*math.cos(q),43+4*math.sin(q)),(548,4*math.cos(q),43+4*math.sin(q)),1.75,'MET',n=10); lathe((548,4*math.cos(q),43+4*math.sin(q)),X,[(0,2.3),(9,2.3),(9.4,1.9),(9.4,1.1),(6,1.0),(6,0)],'MET',10)
for x in(452,496,538): lathe((x,0,43),X,[(0,6.6),(3.2,6.6),(3.2,0)],'BLK',18,.25)
G['g']='BODY'; tube([(352,8,44),(330,16,50),(318,22,66),(312,24,86)],4.6,'RUB',8,26,.7)
G['t']='small'
# ------------------------------------------------ antennas, lights, small things
for x,z,h_ in((-300,253,26),(-440,248,20)): prism([(x+10,z-2),(x-4,z+h_),(x-14,z+h_),(x-12,z-2)],-.8,.8,'BLK',bev=.25)
prism([(250,78),(238,58),(226,58),(222,80)],-.8,.8,'BLK',bev=.25); prism([(-120,84),(-134,62),(-146,62),(-150,92)],-.8,.8,'BLK',bev=.25)
for s in(1,-1): tube([(-470,s*20,240),(-520,s*30,246),(-640,s*30,247),(-700,s*20,243)],.7,'MET',6,24); lathe((-560,s*29,246),(0,s,0),[(-8,1.1),(1,1.1)],'MET',8)
lathe((-150,0,322),Z,[(-4,5),(2.4,5),(4.6,3.9),(5.4,0)],'GLW',14); lathe((-200,0,96),(0,0,-1),[(-6,4.6),(1.6,4.6),(3.4,3.4),(4,0)],'GLW',14)
G['t']='rotor'
# ------------------------------------------------ the rotor: five blades with swept tips
G['g']='ROTOR'; HZ=398
lathe((0,0,346),Z,[(0,11),(40,10),(42,14),(47,24),(56,24),(60,18),(70,17),(76,12),(78,0)],'MET',22,.4); lathe((0,0,356),Z,[(0,13),(0,21),(5,21),(5,13)],'BLK',20,.4)
for i in range(5):
    q=2*np.pi*i/5+.32; R_=np.array([[math.cos(q),-math.sin(q),0],[math.sin(q),math.cos(q),0],[0,0,1]]); W=lambda p:R_@V3(*p)
    def B(r,le,te,t,dr=0.): return [W((r,y,HZ+dr+z)) for y,z in((le,0),(le-.12*(le-te),t*.5),(le-.38*(le-te),t*.5),(te,.5),(te,-.5),(le-.38*(le-te),-t*.42),(le-.12*(le-te),-t*.42))]
    dr=lambda r:-22*(max(r-80,0)/560)**1.7
    loft([B(r,le,te,t,dr(r)) for r,le,te,t in((74,9,-9,7),(96,10,-12,6.6),(128,14,-30,6),(300,14,-31,5.6),(470,14,-31,5),(548,14,-31,4.6),(590,8,-33,4),(622,-6,-37,3),(634,-16,-39,2))],'BLK',.35,1,20)
    beam(W((20,0,HZ)),W((60,0,HZ)),22,12,'MET',bev=1.6,w2=16,h2=11); beam(W((56,0,HZ)),W((84,0,HZ)),20,14,'BLK',bev=1.6)
    for y in(-7,7): lathe(W((66,y,HZ-9)),Z,[(0,2.6),(18,2.6),(19,1.8),(19,0)],'MET',8)
    rod(W((12,17,362)),W((58,14,HZ-3)),1.8,'MET',n=8); beam(W((28,10,HZ+7)),W((62,22,HZ+3)),3,4,'BLK',bev=.5)
if __name__=='__main__': export('work/geo.npz')
