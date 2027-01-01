"""The front of a house in pieces: one bay is 360 cm wide and one floor (320 cm) high, its wall stands D cm in front of the gray box. Slots: W wall surface (by world position), T trim sheet, G glass (moved to another window by the instance's number)."""
import numpy as np; from mb import *
W2,H,D=180.0,320.0,18.0; KIT={}
def kit(f): KIT[f.__name__]=f; return f
def wall(m,holes=(),z0=0,z1=H,y=D,deep=6,x0=-W2,x1=W2):
    for a,b,c,d in holes_rects(x0,x1,z0,z1,holes): m.wall_quad([(a,y,c),(b,y,c),(b,y,d),(a,y,d)])
    for h in holes: a,b,c,d=h[:4]; q=deep if len(h)<5 else h[4]; m.wall_quad([(a,y,c),(a,q,c),(a,q,d),(a,y,d)]) ; m.wall_quad([(b,q,c),(b,y,c),(b,y,d),(b,q,d)]); m.wall_quad([(a,q,d),(b,q,d),(b,y,d),(a,y,d)]); m.wall_quad([(a,y,c),(b,y,c),(b,q,c),(a,q,c)])
def glass(m,a,b,c,d,y,part=(0,0,1,1)):
    m.face([(a,y,c),(b,y,c),(b,y,d),(a,y,d)],m.tuv('Glass0',*part),'G')
def window(m,h,cols=(.5,),rows=(),y=5,fr='WoodWhite',t=5.5,bar=5,sill=None,glassy=None,thin=False):
    """frame, bars and glass in the hole h; cols and rows: where the bars stand (0..1)"""
    a,b,c,d=h[:4]; f=y+5; F='flrtd' if not thin else 'f'
    m.box(a,a+t,y,f,c,d,fr,'fr'); m.box(b-t,b,y,f,c,d,fr,'fl'); m.box(a+t,b-t,y,f,c,c+t,fr,'ft'); m.box(a+t,b-t,y,f,d-t,d,fr,'fd')
    X=[a+t]+[a+t+(b-a-2*t)*k for k in cols]+[b-t]; Z=[c+t]+[c+t+(d-c-2*t)*k for k in rows]+[d-t]
    for k in X[1:-1]: m.box(k-bar/2,k+bar/2,y,f-.6,c+t,d-t,fr,'flr')
    for k in Z[1:-1]: m.box(a+t,b-t,y,f-.9,k-bar/2,k+bar/2,fr,'ftd')
    glass(m,a+t,b-t,c+t,d-t,y+1)
    if sill: m.box(a-8,b+8,D-2,D+sill[1],c-sill[2],c,sill[0],'flrtd')
def joints(m,z0=0,z1=H):
    for x in (-W2,W2-1.6): m.box(x,x+1.6,D-1,D+.25,z0,z1,'ConcreteDark','f')
    m.box(-W2,W2,D-1,D+.3,z0,z0+2.2,'ConcreteDark','f')
def rail(m,x0,x1,y0,y1,z0,z1,gap=13,t=1.5,name='MetalPaint'):
    """iron railing round a balcony: front and both sides"""
    for z,r in ((z1,2.2),(z0+8,1.6)): m.box(x0,x1,y1-r*2,y1,z-r*2,z,name,'fbtd'); m.box(x0,x0+r*2,y0,y1-r*2,z-r*2,z,name,'lrtd'); m.box(x1-r*2,x1,y0,y1-r*2,z-r*2,z,name,'lrtd')
    n=int((x1-x0)/gap)
    for i in range(1,n): x=x0+(x1-x0)*i/n; m.box(x-t/2,x+t/2,y1-3,y1-3+t,z0,z1-3,name,'fblr')
    n=max(2,int((y1-y0)/gap))
    for i in range(0,n): y=y0+(y1-y0)*i/n+2; m.box(x0+1,x0+1+t,y,y+t,z0,z1-3,name,'fblr'); m.box(x1-1-t,x1-1,y,y+t,z0,z1-3,name,'fblr')
def door(m,a,b,c,d,y,leaf,two=False,slot='T'):
    if two: x=(a+b)/2; m.quad([(a,y,c),(x,y,c),(x,y,d),(a,y,d)],leaf); q=m.tuv(leaf); m.face([(x,y,c),(b,y,c),(b,y,d),(x,y,d)],[q[1],q[0],q[3],q[2]],'T'); m.box(x-1.5,x+1.5,y,y+2,c,d,'WoodBrown','flr')
    else: m.quad([(a,y,c),(b,y,c),(b,y,d),(a,y,d)],leaf)
def plinth(m,h=55,name='Concrete',out=5,gaps=()):
    xs=[-W2]+[q for g in gaps for q in g]+[W2]
    for a,b in zip(xs[::2],xs[1::2]): m.box(a,b,D-1,D+out,-6,h,name,'flrt')
# ------------------------------------------------------------------ P: blocks of flats made of concrete panels
@kit
def P_Win(m): h=(-88,88,88,232); wall(m,[h]); joints(m); window(m,h,(.62,),sill=('Zinc',6,2.5))
@kit
def P_Win2(m):
    for h in ((-150,-42,88,232),(42,150,88,232)): window(m,h,(.5,),sill=('Zinc',6,2.5))
    wall(m,[(-150,-42,88,232),(42,150,88,232)]); joints(m)
@kit
def P_Small(m):
    h=(-120,-50,120,232); wall(m,[h]); joints(m); window(m,h,(),sill=('Zinc',6,2.5)); m.box(38,112,D,D+30,120,172,'PanelPaint','flrtd'); m.box(46,82,D+30,D+31,126,166,'ConcreteDark','f'); m.tube((40,D+6,118),(40,D+6,40),1.6,'Zinc',5); m.box(34,116,D,D+28,114,118,'Rust','flrtd')
@kit
def P_Blank(m): wall(m); joints(m)
def balcony(m,x=150,deep=108,panel='PanelPaint',top=104):
    m.box(-x,x,D-2,D+deep,-9,7,'Concrete','flrtd')
    for a,b in ((-x,-x+4),(x-4,x)): m.box(a,b,D,D+deep,7,top,panel,'lr',part=None); m.box(a,b,D,D+deep,top,top+4,'MetalPaint','lrt')
    n=3
    for i in range(n): a=-x+2*x*i/n; m.box(a+1,a+2*x/n-1,D+deep-3,D+deep,12,top-6,panel,'fb',part=[(0,0,.62,.9),(1,.1,.4,1),(.3,0,.95,.8)][i])
    m.box(-x,x,D+deep-4,D+deep,top,top+4,'MetalPaint','fbtlr'); m.box(-x,x,D+deep-3,D+deep-1,7,11,'MetalPaint','fb')
    for i in range(n+1): a=-x+(2*x-4)*i/n; m.box(a,a+4,D+deep-5,D+deep+.6,7,top,'MetalPaint','fblr')
@kit
def P_Balc(m):
    hs=[(-128,-44,7,222),(-20,120,88,222)]; wall(m,hs); joints(m); door(m,-122,-50,9,217,7,'DoorBalcony'); m.box(-128,-122,6,11,7,222,'WoodWhite','fr'); m.box(-50,-44,6,11,7,222,'WoodWhite','fl'); m.box(-122,-50,6,11,216,222,'WoodWhite','fd'); window(m,hs[1],(.5,),sill=('Zinc',5,2.5)); balcony(m)
@kit
def P_Log(m):
    """a balcony that somebody glazed in"""
    hs=[(-128,120,7,232)]; wall(m,hs); joints(m); glass(m,-128,120,7,232,6); balcony(m,panel='PanelWave'); y=D+108; x=150; P=5
    for i in range(6): a=-x+(2*x-P)*i/5; m.box(a,a+P,y-P,y,108,262,'WoodWhite','fblr')
    m.box(-x,x,y-P,y,258,264,'WoodWhite','fbd'); m.box(-x,x,D-2,y+4,264,268,'PanelWave','flrtd'); m.box(-x,x,y-P,y,182,186,'WoodWhite','fbtd')
    for i in range(5): a=-x+(2*x-P)*i/5+P; b=-x+(2*x-P)*(i+1)/5; glass(m,a,b,108,258,y-3,(i*.2,0,i*.2+.2,1))
    for s,a in ((1,-x+1),(-1,x-1)): q=[(a,D,108),(a,y-P,108),(a,y-P,258),(a,D,258)]; m.face(q if s>0 else [q[1],q[0],q[3],q[2]],m.tuv('Glass0'),'G')
@kit
def P_Gnd(m):
    h=(-88,88,100,232); wall(m,[h]); joints(m); window(m,h,(.62,),sill=('Zinc',6,2.5)); plinth(m,62)
    for i in range(1,12): x=-88+176*i/12; m.box(x-.8,x+.8,D+2,D+3.6,98,234,'Rust','flr')
    for z in (110,166,222): m.box(-92,92,D+1,D+4.5,z-1,z+1,'Rust','ftd')
    m.box(-140,-100,D+4,D+6,18,40,'ConcreteDark','f')
@kit
def P_Ent(m):
    h=(-120,64,0,236,3); wall(m,[h,(84,150,60,236,3)]); joints(m); plinth(m,62,gaps=((-120,64),)); door(m,-112,-22,0,214,5,'DoorSteel'); m.box(-120,-112,3,9,0,236,'MetalPaint','fr'); m.box(-22,-14,3,9,0,236,'MetalPaint','flr'); m.quad([(-14,5,0),(64,5,0),(64,5,214),(-14,5,214)],'GlassBrick'); m.box(-112,64,3,9,214,236,'MetalPaint','fd'); m.quad([(84,5,60),(150,5,60),(150,5,236),(84,5,236)],'GlassBrick')
    m.box(-165,165,D-2,D+150,252,268,'Concrete','flrtd'); m.box(-165,165,D-2,D+151,268,272,'Zinc','flrt'); m.box(-160,-146,D+126,D+142,-6,252,'Concrete','fblr'); m.box(146,160,D+126,D+142,-6,252,'Concrete','fblr'); m.box(70,82,D,D+3,120,150,'PanelPaint','flrtd')
@kit
def P_Stair(m): h=(-60,60,20,320-20,5); wall(m,[h]); joints(m); m.quad([(-60,6,20),(60,6,20),(60,6,300),(-60,6,300)],'GlassBrick')
# ------------------------------------------------------------------ T: old houses with plaster and stucco
def band(m,z=0): m.sweepx([(D,z),(D+6,z+4),(D+6,z+12),(D,z+15)],-W2,W2,'Stone')
def surround(m,h,t=14,o=5,name='Stone',sill=True):
    a,b,c,d=h[:4]; m.box(a-t,a,D-1,D+o,c,d+t,name,'flrt'); m.box(b,b+t,D-1,D+o,c,d+t,name,'flrt'); m.box(a,b,D-1,D+o,d,d+t,name,'ftd')
    if sill: m.box(a-t-5,b+t+5,D-1,D+o+8,c-9,c,name,'flrtd')
@kit
def T_Win(m): h=(-58,58,78,268); wall(m,[h]); band(m); surround(m,h); window(m,h,(.5,),(.66,)); m.box(-10,10,D,D+8,264,286,'Stone','flrtd')
@kit
def T_Win2(m):
    h=(-58,58,78,256); wall(m,[h]); band(m); surround(m,h); window(m,h,(.5,),(.66,)); y=D+13; m.box(-82,82,D-1,y,270,277,'Stone','flrtd')
    for s in (-1,1):
        p=[(-86,y,277),(0,y,306),(0,y,314),(-86,y,284)] if s<0 else [(0,y,306),(86,y,277),(86,y,284),(0,y,314)]; m.quad(p,'Stone'); q=[(-86,y,284),(0,y,314),(0,D,314),(-86,D,284)] if s<0 else [(0,y,314),(86,y,284),(86,D,284),(0,D,314)]; m.quad(q,'Stone')
    m.face([(-80,D+2,277),(80,D+2,277),(0,D+2,305)],[(.1,.6),(.2,.6),(.15,.61)],'T')
@kit
def T_Balc(m):
    h=(-58,58,10,258); wall(m,[h]); band(m); surround(m,h,sill=False); x=0; door(m,-52,52,10,205,7,'DoorBalcony',True); m.box(-58,-52,6,12,10,258,'WoodWhite','fr'); m.box(52,58,6,12,10,258,'WoodWhite','fl'); m.box(-52,52,6,12,205,211,'WoodWhite','ftd'); m.box(-52,52,6,12,252,258,'WoodWhite','fd'); glass(m,-52,52,211,252,7,(0,.7,1,1)); m.box(-105,105,D-2,D+92,-8,8,'Stone','flrtd')
    for s in (-80,66): m.box(s,s+14,D,D+60,-34,-8,'Stone','flrd')
    rail(m,-102,102,D,D+89,8,104)
@kit
def T_Blank(m): wall(m); band(m)
@kit
def T_Gnd(m):
    h=(-55,55,95,262); wall(m,[h]); surround(m,h,12,4); window(m,h,(.5,),(.62,)); plinth(m,70,'Stone',7)
    for z in (110,150,190,230,270,310): m.box(-W2,-72,D,D+1.5,z-2,z,'ConcreteDark','f'); m.box(72,W2,D,D+1.5,z-2,z,'ConcreteDark','f')
@kit
def T_Door(m):
    h=(-62,62,0,272,2); wall(m,[h]); surround(m,h,20,9,sill=False); door(m,-54,54,0,216,4,'GateWood'); m.box(-62,-54,2,9,0,272,'WoodBrown','fr'); m.box(54,62,2,9,0,272,'WoodBrown','fl'); m.box(-54,54,2,9,216,223,'WoodBrown','ftd'); glass(m,-54,54,223,272,4,(0,.6,1,1)); plinth(m,70,'Stone',7,((-82,82),)); m.sweepx([(D+9,292),(D+26,300),(D+26,308),(D,312)],-92,92,'Stone'); m.box(-80,80,D+9,D+34,-6,8,'Stone','flrt')
def shop(m,x0,x1,zs,dx0,dx1,fr='MetalPaint',sign=282,shut=False):
    wall(m,[(x0,x1,zs,sign-24,2),(dx0,dx1,0,sign-24,2)],0,H); m.box(x0-4,dx1+4 if dx1>x1 else x1+4,D-1,D+5,sign-26,sign-22,fr,'flrtd')
    if shut: m.quad([(x0,6,zs),((x0+x1)/2,6,zs),((x0+x1)/2,6,sign-24),(x0,6,sign-24)],'Shutter'); m.quad([((x0+x1)/2,6,zs),(x1,6,zs),(x1,6,sign-24),((x0+x1)/2,6,sign-24)],'Shutter'); m.box((x0+x1)/2-2,(x0+x1)/2+2,5,9,zs,sign-24,fr,'flr')
    else: window(m,(x0,x1,zs,sign-24),(.5,),(.78,),2,fr,5,4)
    door(m,dx0+4,dx1-4,0,212,4,'DoorShop'); m.box(dx0,dx0+4,2,8,0,sign-24,fr,'fr'); m.box(dx1-4,dx1,2,8,0,sign-24,fr,'fl'); m.box(dx0+4,dx1-4,2,8,212,216,fr,'ftd'); glass(m,dx0+4,dx1-4,216,sign-24,4,(0,.7,1,1)); m.box(x0-6,x1+6,D-1,D+6,zs-7,zs,'Stone','flrtd')
@kit
def T_Shop(m): shop(m,-160,40,62,62,158); plinth(m,40,'Stone',4,((62,158),)); m.sweepx([(D,308),(D+12,312),(D+12,320),(D,320)],-W2,W2,'Stone')
@kit
def T_Shut(m): shop(m,-160,40,20,62,158,shut=True); m.sweepx([(D,308),(D+12,312),(D+12,320),(D,320)],-W2,W2,'Stone')
@kit
def T_Cornice(m):
    m.sweepx([(D,-34),(D+5,-30),(D+5,-20),(D+14,-10),(D+16,2),(D+34,14),(D+44,18),(D+44,30),(D+40,34),(D-20,40)],-W2,W2,'Stone')
    for i in range(6): x=-W2+30+60*i; m.box(x-8,x+8,D+2,D+30,-14,6,'Stone','flrd')
# ------------------------------------------------------------------ B: brick houses
@kit
def B_Win(m): h=(-62,62,84,252); wall(m,[h]); window(m,h,(.5,),(.64,)); m.box(-80,80,D-1,D+2.5,252,276,'Concrete','flrtd'); m.box(-74,74,D-1,D+9,76,84,'Concrete','flrtd')
@kit
def B_Win2(m):
    for h in ((-142,-48,84,252),(48,142,84,252)): window(m,h,(),(.64,)); m.box(h[0]-16,h[1]+16,D-1,D+2.5,252,274,'Concrete','flrtd'); m.box(h[0]-10,h[1]+10,D-1,D+9,76,84,'Concrete','flrtd')
    wall(m,[(-142,-48,84,252),(48,142,84,252)])
@kit
def B_Esc(m):
    """a window with the fire stairs in front"""
    h=(-62,62,84,252); wall(m,[h]); window(m,h,(.5,),(.64,)); m.box(-80,80,D-1,D+2.5,252,276,'Concrete','flrtd'); m.box(-74,74,D-1,D+9,76,84,'Concrete','flrtd'); m.box(-150,150,D,D+100,4,8,'Rust','flrtd'); rail(m,-150,150,D,D+100,8,106,24,2,'Rust')
    for s in (0,1): m.obox((20,D+52+s*36,166),(355,3,16),0,'Rust',0,-64)
    for i in range(12): z=14+i*26; x=-58+i*14.3; m.box(x-7,x+9,D+52,D+88,z,z+2.5,'Rust','flrtd')
@kit
def B_Blank(m): wall(m)
@kit
def B_Gnd(m): h=(-62,62,96,258); wall(m,[h]); window(m,h,(.5,),(.64,)); m.box(-80,80,D-1,D+2.5,258,282,'Concrete','flrtd'); m.box(-74,74,D-1,D+9,88,96,'Concrete','flrtd'); plinth(m,58); m.box(-W2,W2,D-1,D+4,306,320,'Concrete','ftd')
@kit
def B_Board(m): h=(-62,62,96,258); wall(m,[h]); m.quad([(-62,10,96),(62,10,96),(62,10,258),(-62,10,258)],'Boards'); m.box(-80,80,D-1,D+2.5,258,282,'Concrete','flrtd'); m.box(-74,74,D-1,D+9,88,96,'Concrete','flrtd'); plinth(m,58); m.box(-W2,W2,D-1,D+4,306,320,'Concrete','ftd')
@kit
def B_Door(m): h=(-58,58,0,262,2); wall(m,[h]); door(m,-50,50,0,212,4,'DoorWood'); m.box(-58,-50,2,10,0,262,'WoodWhite','fr'); m.box(50,58,2,10,0,262,'WoodWhite','fl'); m.box(-50,50,2,10,212,220,'WoodWhite','ftd'); glass(m,-50,50,220,262,4,(0,.7,1,1)); m.box(-78,78,D-1,D+6,262,288,'Concrete','flrtd'); plinth(m,58,gaps=((-58,58),)); m.box(-82,82,D,D+70,288,296,'Concrete','flrtd'); m.box(-W2,W2,D-1,D+4,306,320,'Concrete','ftd')
@kit
def B_Shop(m): shop(m,-160,40,62,62,158,'WoodBrown'); plinth(m,40,'Concrete',4,((62,158),)); m.box(-W2,W2,D-1,D+7,306,320,'Concrete','ftd')
@kit
def B_Cornice(m):
    m.box(-W2,W2,D-1,D+8,-26,-14,'W','fd'); m.box(-W2,W2,D-1,D+16,2,24,'W','fd'); m.box(-W2,W2,D-20,D+22,24,38,'Concrete','fdt')
    for i in range(12): x=-W2+15+30*i; m.box(x-7,x+7,D,D+14,-14,2,'W','flr')
# ------------------------------------------------------------------ O: offices
def fins(m,z0=0,z1=H):
    for x in (-W2,W2-9): m.box(x,x+9,D-1,D+16,z0,z1,'Concrete','flr')
@kit
def O_Win(m): wall(m,[(-W2+9,W2-9,96,284)]); fins(m); window(m,(-W2+9,W2-9,96,284),(.333,.667),(.74,),4,'MetalPaint',5,5); [m.box(a,a+111,D-1,D+3,8,90,'PanelPaint','ftdlr',part=q) for a,q in zip((-W2+10,-56,W2-121),((0,0,.7,.6),(1,.3,.25,1),(.1,.35,.9,1)))]; m.box(-W2+9,W2-9,D-1,D+8,90,96,'Zinc','ftd')
@kit
def O_Blank(m): wall(m); fins(m); [m.box(a,a+111,D-1,D+3,8,90,'PanelPaint','ftdlr',part=q) for a,q in zip((-W2+10,-56,W2-121),((0,0,.7,.6),(1,.3,.25,1),(.1,.35,.9,1)))]
@kit
def O_Gnd(m): h=(-W2+9,W2-9,26,290); wall(m,[h]); fins(m); window(m,h,(.333,.667),(.74,),3,'MetalPaint',6,6); plinth(m,26)
@kit
def O_Door(m): h=(-W2+9,W2-9,0,290,2); wall(m,[h]); fins(m); door(m,-92,92,0,226,5,'DoorShop',True); window(m,(-W2+9,-92,0,290),(),(.78,),2,'MetalPaint',6); window(m,(92,W2-9,0,290),(),(.78,),2,'MetalPaint',6); m.box(-92,92,2,9,226,234,'MetalPaint','ftd'); glass(m,-92,92,234,290,4,(0,.6,1,1)); m.box(-170,170,D,D+170,262,274,'PanelPaint','flrtd'); m.tube((-150,D+150,0),(-150,D+150,262),5,'MetalPaint',8); m.tube((150,D+150,0),(150,D+150,262),5,'MetalPaint',8)
# ------------------------------------------------------------------ W: halls and warehouses of sheet steel
@kit
def W_Win(m): h=(-165,165,196,292); wall(m,[h]); window(m,h,(.125,.25,.375,.5,.625,.75,.875),(.5,),6,'Rust',4,3); plinth(m,70); m.box(-W2,-W2+8,D-1,D+7,0,H,'MetalPaint','flr')
@kit
def W_Blank(m): wall(m); plinth(m,70); m.box(-W2,-W2+8,D-1,D+7,0,H,'MetalPaint','flr')
@kit
def W_Up(m): wall(m); m.box(-W2,-W2+8,D-1,D+7,0,H,'MetalPaint','flr')
@kit
def W_Gate(m): h=(-150,150,0,286,2); wall(m,[h]); [m.quad([(a,5,0),(a+150,5,0),(a+150,5,286),(a,5,286)],'Shutter') for a in (-150,0)]; m.box(-162,-150,D-16,D+6,0,292,'Rust','flr'); m.box(150,162,D-16,D+6,0,292,'Rust','flr'); m.box(-166,166,D-14,D+20,286,316,'PanelPaint','flrtd'); m.box(-1.5,1.5,5,7.5,0,286,'Rust','flr')
@kit
def W_Door(m): h=(-52,52,0,222,2); wall(m,[h]); door(m,-46,46,0,216,5,'DoorSteel'); m.box(-52,-46,2,D+3,0,222,'MetalPaint','flr'); m.box(46,52,2,D+3,0,222,'MetalPaint','flr'); m.box(-46,46,2,D+3,216,222,'MetalPaint','ftd'); plinth(m,70,gaps=((-52,52),)); m.box(-70,70,D,D+60,238,243,'MetalPaint','flrtd')
# ------------------------------------------------------------------ R: ruins. A wall of small cells with pieces broken out
def broken(m,keep,nx=12,nz=10,y0=-6,y1=D,seed=0,jit=9,back=True,edge='W',goes_on=True):
    """keep[i][k]: is this cell still there. Front (and back) by world position, the broken edges too"""
    r=np.random.default_rng(seed); dx,dz=2*W2/nx,H/nz; X=np.zeros((nx+1,nz+1,2)); K=np.zeros((nx+2,nz+2),bool); K[1:-1,1:-1]=keep; K[:,0]=True; K[:,-1]=goes_on; K[0,:]=K[1,:]; K[-1,:]=K[-2,:]; Y=np.zeros((nx+1,nz+1))
    for i in range(nx+1):
        for k in range(nz+1):
            c=K[i:i+2,k:k+2]; loose=(0<c.sum()<4) and 0<i<nx and k>0 and (k<nz or not goes_on); jx,jz=(r.uniform(-jit,jit,2) if loose else (0,0)); X[i,k]=(-W2+i*dx+jx,k*dz+jz)
    P=lambda i,k,y:(X[i,k][0],y,X[i,k][1])
    for i in range(nx):
        for k in range(nz):
            if not keep[i][k]: continue
            m.wall_quad([P(i,k,y1),P(i+1,k,y1),P(i+1,k+1,y1),P(i,k+1,y1)])
            if back: m.wall_quad([P(i+1,k,y0),P(i,k,y0),P(i,k+1,y0),P(i+1,k+1,y0)])
            for di,dk,a,b in ((-1,0,(i,k),(i,k+1)),(1,0,(i+1,k+1),(i+1,k)),(0,-1,(i+1,k),(i,k)),(0,1,(i,k+1),(i+1,k+1))):
                if not K[i+1+di,k+1+dk]: m.face([P(*a,y0),P(*a,y1),P(*b,y1),P(*b,y0)][::-1],[(0,0),(.2,0),(.2,.3),(0,.3)],'E')
def rebar(m,pts,seed=0):
    r=np.random.default_rng(seed)
    for x,y,z,ln in pts: a=(x,y,z); b=(x+r.uniform(-14,14),y+r.uniform(-8,22),z+ln*.6); c=(b[0]+r.uniform(-22,22),b[1]+r.uniform(-6,26),b[2]+ln*.4*r.uniform(-.6,1)); m.tube(a,b,1.1,'Rust',4); m.tube(b,c,1.0,'Rust',4)
def mask(holes,nx=12,nz=10,top=None,seed=0,ragged=.5):
    """holes in cells (i0,i1,k0,k1); top[i]: how high the wall still is"""
    r=np.random.default_rng(seed); k=np.ones((nx,nz),bool)
    for a,b,c,d in holes:
        k[a:b,c:d]=False
        for i in range(a-1,b+1):
            for j in range(c-1,d+1):
                if 0<=i<nx and 0<=j<nz and r.random()<ragged*.5: k[i,j]=False
    if top is not None:
        for i in range(nx): k[i,int(top[i]):]=False
    return k
@kit
def R_Win(m): broken(m,mask([(4,8,2,8)],seed=1,ragged=.35),seed=1,y0=1,back=False); m.quad([(-90,2,40),(90,2,40),(90,2,290),(-90,2,290)],'Black',None,'K'); m.box(-56,-51,4,9,70,256,'WoodBrown','flr'); m.obox((10,9,150),(120,4,5),0,'WoodBrown',0,38); m.box(-62,62,D-1,D+9,56,64,'Concrete','flrtd')
@kit
def R_Win2(m): broken(m,mask([(2,10,1,8)],seed=2,ragged=.7),seed=2,y0=1,back=False); m.quad([(-150,2,6),(150,2,6),(150,2,300),(-150,2,300)],'Black',None,'K'); rebar(m,[(-60,8,250,60),(20,8,262,50),(74,8,252,70),(-96,8,60,50)],2); [m.obox((x,10,z),(s,16,s*.7),y,'Concrete',r,p) for x,z,s,y,r,p in ((-70,44,46,20,10,12),(-10,40,60,-15,0,-8),(60,46,50,35,14,20))]
@kit
def R_Blank(m): broken(m,mask([],seed=3),seed=3,y0=1,back=False)
@kit
def R_Hole(m): broken(m,mask([(5,9,4,8),(1,3,1,3)],seed=4,ragged=.9),seed=4,y0=1,back=False); m.quad([(-172,2,6),(172,2,6),(172,2,310),(-172,2,310)],'Black',None,'K'); rebar(m,[(0,8,250,40),(40,8,250,60),(70,8,140,50)],4)
def crown(m,holes,top,seed): k=mask(holes,top=top,seed=seed,ragged=.4); broken(m,k,seed=seed,y0=-14,y1=D,goes_on=False); rebar(m,[(-W2+30*i+15,2,32*int(top[i])-10,70) for i in range(0,12,3) if top[i]>1],seed)
@kit
def C_Full(m): crown(m,[(4,8,3,8)],[10]*12,11)
@kit
def C_Slope(m): crown(m,[(3,7,3,7)],[10,10,10,10,10,10,9,7,6,5,3,2],12)
@kit
def C_Low(m): crown(m,[(4,8,3,8)],[5,4,4,3,2,2,2,3,4,4,6,6],13)
@kit
def C_Stub(m): crown(m,[],[3,3,2,2,1,1,1,2,1,2,2,3],14)
@kit
def C_Spike(m): crown(m,[(1,4,3,8),(8,11,3,8)],[8,9,10,10,10,9,7,5,4,3,3,4],15)
@kit
def Quoin(m):
    """corner of an old house"""
    for i in range(8): s=3 if i%2 else 0; m.box(-D-4+0,24-s*3,-24+s*3,D+4,i*40+1,i*40+39,'Stone','flrtb')
