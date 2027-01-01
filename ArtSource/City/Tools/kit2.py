"""Everything that stands in the street, on the roofs and in front of the houses. Same sheet, same directions as kit.py."""
import numpy as np; from mb import *; from kit import kit,KIT,M
R=np.random.default_rng
@kit
def Cube(m): m.box(-50,50,-50,50,-50,50,'W')
@kit
def Sign(m):
    x0,y0,w,h=TR['Sign0']; q=[((x0+a)/1024,1-(y0+b)/1024) for a,b in ((1,h-1),(w-1,h-1),(w-1,1),(1,1))]; m.face([(-170,6,-29),(170,6,-29),(170,6,29),(-170,6,29)],q,'S'); m.box(-170,170,0,6,-29,29,'MetalPaint','lrtd')
@kit
def Awning(m):
    for i in range(6): a,b=-165+55*i,-110+55*i; d=(i%2)*5; m.quad([(a,105-d,-52-d),(b,105-(5-d),-52-5+d),(b,0,0),(a,0,0)],'Awning',(i/6,0,(i+1)/6,1)); m.quad([(b,105-(5-d),-52-5+d),(a,105-d,-52-d),(a,0,0),(b,0,0)][::1],'Awning',(i/6,0,(i+1)/6,1)); m.quad([(a,106-d,-70+d*2),(b,106,-72-d),(b,106-(5-d),-52-5+d),(a,106-d,-52-d)],'Awning',(i/6,0,(i+1)/6,.14))
    for x in (-160,160): m.tube((x,0,-4),(x,104,-56),1.6,'MetalPaint',5); m.tube((x,0,-56),(x,100,-56),1.2,'Rust',5)
def heap(m,rad,h,seed,wall='W',n=16,stones=14,mats=('Concrete','Concrete','W:CityBrick','ConcreteDark')):
    r=R(seed); k=5; P=[[(0,0,h*r.uniform(.85,1.1))]*n]
    for j in range(1,k+1):
        t=j/k; P.append([(np.cos(a)*rad*t*r.uniform(.86,1.12),np.sin(a)*rad*t*r.uniform(.86,1.12),max(-6,h*(1-t)**1.15*r.uniform(.7,1.25)) if j<k else -8) for a in np.linspace(0,2*np.pi,n,False)])
    for j in range(k):
        for i in range(n):
            a,b,c,d=P[j][i],P[j][(i+1)%n],P[j+1][(i+1)%n],P[j+1][i]; m.face([d,c,b,a] if j else [d,c,b],[(0,0),(1,0),(1,1),(0,1)][:4 if j else 3],wall)
    for i in range(stones):
        a,t=r.uniform(0,6.283),r.uniform(.1,.98); s=r.uniform(16,58)*rad/150; z=h*(1-t)**1.15; q=M(); q.box(-s/2,s/2,-s*r.uniform(.2,.4),s*.3,-s*r.uniform(.12,.3),s*.16,mats[i%len(mats)] if not mats[i%len(mats)].startswith('W') else 'W'); q.slots=[mats[i%len(mats)] if u=='W' else u for u in q.slots]; m.addr(q,(np.cos(a)*rad*t,np.sin(a)*rad*t,z+s*.08),r.uniform(0,360),r.uniform(-35,35),r.uniform(-35,35))
@kit
def Heap(m): heap(m,150,78,1,stones=16); [m.tube((x,y,20),(x+a,y+b,20+c),1.2,'Rust',4) for x,y,a,b,c in ((20,10,60,20,70),(-40,-20,-50,30,55),(10,-50,20,-70,48))]
@kit
def Litter(m):
    """small stones and bricks lying about"""
    r=R(3)
    for i in range(26):
        s=r.uniform(4,15); a,t=r.uniform(0,6.28),r.uniform(0,1)**.6*150; q=M(); q.box(-s,s,-s*.5,s*.5,-s*.35,s*.35,'W' if i%3 else 'Concrete'); q.slots=['W:CityBrick' if u=='W' else u for u in q.slots]; m.addr(q,(np.cos(a)*t,np.sin(a)*t,s*.2),r.uniform(0,360),r.uniform(-18,18),r.uniform(-18,18))
# ---- roofs
def yagi(m,z,l,w,n,yaw=0):
    q=M(); q.box(-l/2,l/2,-1,1,-1,1,'Zinc','fbtd')
    for i in range(n): x=-l/2+l*i/(n-1); k=w*(1-.45*i/(n-1)); q.box(x-.6,x+.6,-k/2,k/2,-.6,.6,'Zinc','lrtd')
    m.addr(q,(0,0,z),yaw)
@kit
def Aerial(m): m.tube((0,0,0),(0,0,330),2.2,'Zinc',5); yagi(m,318,150,110,9); yagi(m,262,90,80,6,70); m.box(-16,16,-16,16,0,6,'Concrete','flrtb')
@kit
def Aerial2(m): m.tube((0,0,0),(14,0,410),2.4,'Rust',5); yagi(m,395,110,90,7,20); [m.tube((8,0,230),(120*np.cos(a),120*np.sin(a),0),.5,'Zinc',3) for a in (0,2.1,4.2)]; m.box(-60,60,-1,1,300,302,'Zinc','fbtd')
@kit
def Vent(m): m.box(-45,45,-35,35,0,110,'Concrete','flrb'); m.box(-56,56,-46,46,118,128,'ConcreteDark'); [m.box(x-5,x+5,y-5,y+5,110,118,'ConcreteDark','flrb') for x in (-38,38) for y in (-28,28)]
@kit
def Vent2(m): m.tube((0,0,0),(0,0,90),13,'Zinc',10); m.tube((0,0,98),(0,0,116),24,'Rust',10,2); m.tube((0,0,90),(0,0,98),3,'Rust',4); m.tube((60,20,0),(60,20,60),9,'Rust',8,caps=True)
@kit
def Chimney(m): m.box(-40,40,-32,32,-120,150,'W'); m.slots=['W:CityBrick' if u=='W' else u for u in m.slots]; m.box(-47,47,-39,39,150,162,'Concrete'); [m.tube((x,0,162),(x,0,196),10,'Rust',8) for x in (-20,20)]
@kit
def Dish(m):
    m.tube((0,0,0),(0,0,70),3,'MetalPaint',6); n=12; q=M()
    for i in range(n): a,b=2*np.pi*i/n,2*np.pi*(i+1)/n; p=lambda t,r,y:(np.cos(t)*r,y,np.sin(t)*r); q.quad([p(a,45,18),p(b,45,18),p(b,2,0),p(a,2,0)],'PanelPaint',(.2,.2,.4,.4)); q.quad([p(b,45,18),p(a,45,18),p(a,2,0),p(b,2,0)],'PanelPaint',(.2,.2,.4,.4))
    q.tube((0,0,-20),(0,48,0),1,'MetalPaint',4); m.addr(q,(0,6,74),0,0,35)
@kit
def RoofTank(m):
    for x in (-60,60):
        for y in (-60,60): m.tube((x,y,0),(x,y,120),4,'Rust',5)
    m.box(-75,75,-75,75,116,122,'Rust'); m.tube((0,0,122),(0,0,290),74,'PanelPaint',14,caps=True); m.tube((0,0,290),(0,0,308),76,'PanelPaint',14,8); m.tube((-60,-60,60),(60,60,60),1.6,'Rust',4)
# ---- street lamps, poles, signs
def lamp(m,tilt=0,broken=False):
    q=M(); q.tube((0,0,-30),(0,0,130),11,'Concrete',8,9); q.tube((0,0,130),(0,0,720),8.5,'Concrete',8,5.5); q.tube((0,0,700),(0,90,790),3.6,'MetalPaint',6); q.tube((0,90,790),(0,190,806),3.6,'MetalPaint',6); q.box(-13,13,180,262,798,812,'MetalPaint'); q.box(-10,10,186,256,795,798,'Cloth' if not broken else 'Black','d'); q.box(-9,9,8.8,10.4,50,96,'PanelPaint','flrtd')
    m.addr(q,(0,0,0),0,0,tilt)
@kit
def Lamp(m): lamp(m)
@kit
def LampTilted(m): lamp(m,-9,True)
@kit
def LampDown(m): q=M(); lamp(q,0,True); m.tube((0,0,-30),(0,0,70),11,'Concrete',8,9.5); [m.tube((x,y,60),(x*2.2,y*2.2+8,104),.9,'Rust',4) for x,y in ((4,3),(-5,2),(0,-5))]; q2=M(); q2.addr(q,(0,0,0)); m.addr(q2,(26,16,16),14,0,-88)
@kit
def PowerPole(m):
    m.tube((0,0,-30),(0,0,880),14,'Bark',8,9.5); m.box(-110,110,-6,6,800,814,'WoodBrown'); m.box(-80,80,-6,6,730,742,'WoodBrown')
    for x in (-100,-60,60,100): m.tube((x,0,814),(x,0,834),4.5,'Cloth',6,3)
    m.obox((34,0,770),(110,3,6),0,'Rust',0,40); m.obox((-34,0,770),(110,3,6),0,'Rust',0,-40)
def icon(m,w,h,y=0): x0,y0,a,b=TR['NoEntry']; q=[((x0+p)/1024,1-(y0+t)/1024) for p,t in ((1,b-1),(a-1,b-1),(a-1,1),(1,1))]; m.face([(-w/2,y,-h/2),(w/2,y,-h/2),(w/2,y,h/2),(-w/2,y,h/2)],q,'I'); m.quad([(w/2,y-1,-h/2),(-w/2,y-1,-h/2),(-w/2,y-1,h/2),(w/2,y-1,h/2)],'Zinc')
@kit
def RoadSign(m): m.tube((0,0,-20),(0,0,290),3,'Zinc',7); q=M(); icon(q,66,70); m.addr(q,(0,4.5,250))
@kit
def RoadSignBent(m): m.tube((0,0,-20),(0,0,90),3,'Zinc',7); m.tube((0,0,90),(60,20,265),3,'Zinc',7); q=M(); icon(q,66,70); m.addr(q,(50,22,232),14,0,-19)
@kit
def TrafficLight(m):
    m.tube((0,0,-20),(0,0,330),7,'MetalPaint',8); m.box(-15,15,8,34,250,338,'Rubber'); q=M()
    for i,z in enumerate((322,294,266)): m.tube((0,34,z),(0,47,z),11.5,'Rubber',10); n=10; m.face([(np.cos(t)*10,35,z+np.sin(t)*10) for t in np.linspace(0,2*np.pi,n,False)],[((TR['NoEntry' if i==0 else 'Evacuated' if i==1 else 'BusStop'][0]+8+6*np.cos(t)*.6)/1024,1-(TR['NoEntry'][1]+8+6*np.sin(t)*.6)/1024) for t in np.linspace(0,2*np.pi,n,False)],'T')
    m.box(-22,22,5,8,246,342,'Rubber'); m.box(-9,9,6.8,10,90,112,'PanelPaint')
@kit
def TrafficArm(m): TrafficLight(m); m.tube((0,0,330),(0,0,560),6,'MetalPaint',7); m.tube((0,0,552),(0,420,580),4.5,'MetalPaint',7); q=M(); TrafficLight(q); k=M(); [k.face([q.v[i] for i in f],u,q.slots[s]) for f,u,s in zip(q.f,q.uv,q.m) if min(q.v[i][2] for i in f)>240]; m.addr(k,(0,392,210),90)
# ---- furniture of the street
@kit
def Bench(m):
    for x in (-70,70): m.box(x-4,x+4,-22,22,0,42,'Concrete'); m.box(x-3,x+3,-26,-20,42,88,'MetalPaint')
    for y in (-16,-5,6,17): m.box(-92,92,y-4.5,y+4.5,42,46,'WoodBrown')
    for z in (58,72,85): m.obox((0,-18,z),(184,4,9),0,'WoodBrown')
@kit
def Bin(m): m.tube((0,0,0),(0,0,78),20,'MetalPaint',10,24); m.tube((0,0,78),(0,0,84),25,'MetalPaint',10,25,caps=True); m.tube((34,8,0),(34,8,40),9,'Cloth',6,2)
@kit
def Dumpster(m):
    m.box(-90,90,-52,52,14,104,'PanelPaint'); m.box(-92,92,-54,54,100,108,'MetalPaint','flrb'); m.obox((0,-26,128),(184,62,4),0,'PanelPaint',28); [m.tube((x,y-5,8),(x,y+5,8),8,'Rubber',8,caps=True) for x in (-74,74) for y in (-40,40)]
    for i,(x,y,z) in enumerate(((-50,10,104),(-6,18,106),(44,8,108),(20,-8,112))): m.obox((x,y,z),(46,40,34),i*33,'Tarp' if i%2 else 'Cloth',i*9-10,12)
@kit
def BusStop(m):
    for x in (-180,180): m.box(x-4,x+4,-70,-62,0,240,'MetalPaint','fblr'); m.box(x-4,x+4,54,62,0,240,'MetalPaint','fblr')
    m.obox((0,0,246),(400,160,8),0,'PanelPaint',-3); [glass2(m,a,a+112,40,210,-66,k) for k,a in enumerate((-172,-56,60))]; m.box(-176,176,-68,-64,36,40,'MetalPaint'); m.box(-176,176,-68,-64,210,214,'MetalPaint'); [m.box(-120,120,y,y+8,44,48,'WoodBrown') for y in (-48,-36,-24)]; [m.box(x-3,x+3,-50,-14,0,44,'MetalPaint') for x in (-100,100)]; m.box(172,178,-60,40,60,200,'Awning','lr')
def glass2(m,a,b,c,d,y,k):
    if k==1: return
    m.face([(a,y,c),(b,y,c),(b,y,d),(a,y,d)],m.tuv('Glass0',.1,.1,.9,.9),'G'); m.face([(b,y-.5,c),(a,y-.5,c),(a,y-.5,d),(b,y-.5,d)],m.tuv('Glass0',.1,.1,.9,.9),'G')
@kit
def Kiosk(m):
    m.box(-130,130,-95,95,0,24,'Concrete','flrtb'); m.box(-120,120,-85,85,24,96,'PanelPaint','flrb'); m.box(-118,118,-83,83,96,212,'Black','lrb'); [m.face([(a,84,98),(a+74,84,98),(a+74,84,208),(a,84,208)],m.tuv('Glass0'),'G') for a in (-116,-37,42)]; [m.box(a,a+5,80,87,96,212,'MetalPaint','flr') for a in (-120,-42,37,115)]; m.box(-150,150,-110,135,212,226,'PanelPaint'); m.box(-120,120,-85,85,226,262,'PanelPaint'); [m.face([(s*121,s*-84,98),(s*121,s*84,98),(s*121,s*84,208),(s*121,s*-84,208)],m.tuv('Glass0'),'G') for s in (1,-1)]; m.quad([(40,-86,24),(-40,-86,24),(-40,-86,206),(40,-86,206)],'DoorSteel'); q=M(); KIT['Sign'](q); m.addr(q,(0,86,246),0,scale=(.66,1,.6))
@kit
def PhoneBox(m):
    for x in (-42,42):
        for y in (-42,42): m.box(x-4,x+4,y-4,y+4,0,222,'MetalPaint','fblr')
    m.box(-50,50,-50,50,222,240,'PanelPaint'); m.box(-48,48,-48,48,-4,8,'Concrete'); m.quad([(38,-46,10),(-38,-46,10),(-38,-46,222),(38,-46,222)],'PanelPaint'); m.quad([(-38,-44,10),(38,-44,10),(38,-44,222),(-38,-44,222)],'PanelPaint'); [m.face([(s*44,s*-38,60),(s*44,s*38,60),(s*44,s*38,216),(s*44,s*-38,216)],m.tuv('Glass0'),'G') for s in (1,-1)]; m.box(-20,20,-44,-22,110,170,'PanelPaint'); m.obox((8,-18,124),(8,8,26),0,'Rubber',0,20)
@kit
def Bollard(m): m.tube((0,0,-10),(0,0,82),9,'Concrete',8,7,caps=True)
@kit
def Planter(m): m.tube((0,0,0),(0,0,55),60,'Concrete',10,74); m.tube((0,0,55),(0,0,50),74,'Concrete',10,62); m.face([(62*np.cos(a),62*np.sin(a),46) for a in np.linspace(0,2*np.pi,10,False)],[(0,0)]*10,'W:CityGround'); tuft(m,26,70,7,40)
# ---- what the army left
@kit
def Jersey(m):
    p=[(-30,0),(-30,8),(-14,26),(-8,90),(8,90),(14,26),(30,8),(30,0)]
    for (a,b),(c,d) in zip(p,p[1:]): m.quad([(150,a,b),(-150,a,b),(-150,c,d),(150,c,d)],'Concrete')
    for s in (1,-1):
        for i in (0,1,2): a,b=p[i],p[i+1]; q=[(s*150,a[0],a[1]),(s*150,-a[0],a[1]),(s*150,-b[0],b[1]),(s*150,b[0],b[1])]; m.quad(q if s>0 else [q[1],q[0],q[3],q[2]],'ConcreteDark')
@kit
def Hedgehog(m):
    for d in ((1,1,1),(-1,1,1),(0,-1.3,1)): v=np.array(d,float); v/=np.linalg.norm(v); y=np.degrees(np.arctan2(v[1],v[0])); p=-np.degrees(np.arcsin(v[2])); [m.obox((0,0,52),s,y,'Rust',0,p) for s in ((170,12,2.5),(170,2.5,12))]
@kit
def Sandbags(m):
    r=R(8)
    for k in range(6):
        for i in range(5-(k%2)):
            x=-120+60*i+(k%2)*30; s=M(); s.box(-31,31,-19,19,-8.5,8.5,'Cloth'); s.v=[(a*(1-.16*(abs(c)>8)),b*(1-.22*(abs(c)>8)),c) for a,b,c in s.v]; m.addr(s,(x,r.uniform(-4,4),9+16*k),r.uniform(-6,6),r.uniform(-4,4),r.uniform(-5,5))
@kit
def RoadBlock(m):
    """red and white board on two legs"""
    for x in (-70,70): m.obox((x,14,46),(6,4,100),0,'MetalPaint',16); m.obox((x,-14,46),(6,4,100),0,'MetalPaint',-16)
    m.box(-95,95,6,10,62,88,'Awning','fb',part=(0,.1,1,.25)); m.box(-95,95,6,10,86,90,'MetalPaint'); q=M(); icon(q,52,58); m.addr(q,(0,12,62))
@kit
def Barrel(m): [m.tube((0,0,a),(0,0,b),c,'PanelPaint',12,d) for a,b,c,d in ((0,28,28,28),(28,31,28,30),(31,34,30,28),(34,58,28,28),(58,61,28,30),(61,64,30,28),(64,90,28,28))]; m.tube((0,0,90),(0,0,87),28,'Rust',12,25); m.face([(25*np.cos(a),25*np.sin(a),87) for a in np.linspace(0,2*np.pi,12,False)],[((TR['PanelPaint'][0]+40+20*np.cos(a))/1024,1-(TR['PanelPaint'][1]+60+20*np.sin(a))/1024) for a in np.linspace(0,2*np.pi,12,False)],'T')
def tyre(m,at,rad=32,w=20,roll=0,yaw=0,hub=True):
    q=M(); n=14; C=[(np.cos(a),np.sin(a)) for a in np.linspace(0,2*np.pi,n+1)]; pr=[(-w/2,rad*.62),(-w/2,rad*.94),(-w*.35,rad),(w*.35,rad),(w/2,rad*.94),(w/2,rad*.62)]
    for i in range(n):
        for (y0,r0),(y1,r1) in zip(pr,pr[1:]): a,b=C[i],C[i+1]; q.quad([(a[0]*r0,y0,a[1]*r0),(b[0]*r0,y0,b[1]*r0),(b[0]*r1,y1,b[1]*r1),(a[0]*r1,y1,a[1]*r1)][::-1],'Rubber',slot='T')
    if hub:
        for s in (-1,1): pts=[(c[0]*rad*.63,s*w*.36,c[1]*rad*.63) for c in C[:n]]; x,y,ww,h=TR['Rust']; q.face(pts if s<0 else pts[::-1],[((x+60+c[0]*9)/1024,1-(y+10+c[1]*9)/1024) for c in (C[:n] if s<0 else C[:n][::-1])],'T')
    m.addr(q,at,yaw,0,roll)
@kit
def Tyres(m): [tyre(m,(a,b,11+21*k),32,20,90,0,False) for k,(a,b) in enumerate(((0,0),(4,-3),(-3,4)))]; tyre(m,(62,10,11),32,20,90,0,False); tyre(m,(-44,30,29),32,20,16,40,False)
@kit
def Pallets(m):
    for k,y in enumerate((0,8,-5)):
        q=M(); [q.box(-60,60,a,a+13,10,13,'WoodBrown') for a in (-40,-22,-5,12,27)]; [q.box(-60,60,a,a+9,2,10,'WoodBrown') for a in (-40,-4,31)]; m.addr(q,(k*4,0,k*14),y)
@kit
def Suitcase(m): m.box(-34,34,-11,11,0,46,'Tarp'); m.box(-35,35,-3,-1,0,47,'MetalPaint'); m.box(-9,9,-2,2,46,52,'Rubber'); q=M(); q.box(-26,26,-9,9,-18,18,'PanelPaint'); m.addr(q,(62,26,9),30,0,84)
@kit
def Trolley(m):
    for z,k in ((52,1),(76,1.15),(98,1.3)): a,b=42*k,26*k; m.box(-a,a,b-1,b+1,z,z+2,'Zinc'); m.box(-a,a,-b-1,-b+1,z,z+2,'Zinc'); m.box(-a-1,-a+1,-b,b,z,z+2,'Zinc'); m.box(a-1,a+1,-b,b,z,z+2,'Zinc')
    for i in range(9):
        t=-1+i/4
        for s in (-1,1): m.tube((42*t,26*s,46),(55*t,34*s,98),.5,'Zinc',3); m.tube((42*s,26*t,46),(55*s,34*t,98),.5,'Zinc',3)
    [m.box(-42,42,y-.6,y+.6,45,46.2,'Zinc') for y in np.linspace(-26,26,8)]; [m.tube((x,y,8),(x*.9,y*.9,46),1.3,'Zinc',4) for x in (-40,40) for y in (-24,24)]; [tyre(m,(x,y,6),6,3) for x in (-40,40) for y in (-24,24)]; m.tube((-58,-34,104),(-58,34,104),2,'Rubber',6)
@kit
def Papers(m):
    r=R(12)
    for i in range(16):
        a,t=r.uniform(0,6.28),r.uniform(0,170); q=M(); w,h=(10.5,14.8) if i%3 else (20,28); z=r.uniform(.3,1.2); b=r.uniform(0,3); p=[(-w,-h,z),(w,-h,z+b),(w,h,z),(-w,h,z+b*.5)]; n=('Cloth','Sign15','Cloth','Crossing','Cloth')[i%5]; q.quad(p,n,(.1,.1,.6,.5)); q.quad([p[1],p[0],p[3],p[2]],n,(.1,.1,.6,.5)); m.addr(q,(np.cos(a)*t,np.sin(a)*t,0),r.uniform(0,360))
# ---- fences
@kit
def FenceConcrete(m):
    m.box(-9,9,-9,9,-20,236,'Concrete'); [m.box(9,300-9,-4,4,z,z+70,'Concrete') for z in (4,77,150)]; m.box(-4,4,-4,4,236,240,'ConcreteDark','t')
@kit
def FenceWood(m):
    r=R(5); m.box(0,8,-4,4,0,200,'WoodBrown'); m.box(0,300,-6,-3,46,55,'WoodBrown'); m.box(0,300,-6,-3,150,159,'WoodBrown')
    for i in range(23):
        if r.random()<.08: continue
        x=6+i*12.8; h=r.uniform(176,196); k=r.uniform(0,.9); q=M(); q.box(-6,6,-1.2,1.2,0,h,'Planks',part=(k,0,k+.0625,1)); m.addr(q,(x,0,0),0,r.uniform(-2,2) if r.random()<.85 else r.uniform(-9,9))
@kit
def FenceIron(m):
    m.box(-14,14,-14,14,-10,150,'W'); m.slots=['W:CityBrick' if u=='W' else u for u in m.slots]; m.box(-18,18,-18,18,150,160,'Concrete'); m.box(14,300-14,-9,9,-10,34,'Concrete'); [m.box(14,300-14,-1.6,1.6,z,z+4,'MetalPaint') for z in (46,136)]; [m.box(x-.9,x+.9,-.9,.9,34,152,'MetalPaint','fblrt') for x in range(24,284,13)]
@kit
def Gap(m):
    """the wall between two houses: boards and sheets on a brick wall (100 wide, scaled)"""
    m.box(-50,50,-50,50,286,294,'Concrete')
# ---- plants
def tuft(m,rad,h,seed,n=22,at=(0,0)):
    r=R(seed)
    for i in range(n):
        a=r.uniform(0,6.283); t=rad*r.uniform(0,1)**.7; x,y=at[0]+np.cos(a)*t,at[1]+np.sin(a)*t; b=a+r.normal(0,.8); hh=h*r.uniform(.45,1.1); w=r.uniform(.9,2.0)*(h/40)**.5; l=hh*r.uniform(.2,.8); dx,dy=np.cos(b),np.sin(b); nx,ny=-dy*w,dx*w; P=[(0,0),(l*.3,hh*.6),(l,hh)]; u0=r.uniform(0,.8)
        for (p,z0),(q,z1),(w0,w1),(v0,v1) in ((P[0],P[1],(1,.7),(0,.6)),(P[1],P[2],(.7,.05),(.6,1))):
            A=[(x+dx*p-nx*w0,y+dy*p-ny*w0,z0),(x+dx*p+nx*w0,y+dy*p+ny*w0,z0),(x+dx*q+nx*w1,y+dy*q+ny*w1,z1),(x+dx*q-nx*w1,y+dy*q-ny*w1,z1)]; m.quad(A,'Blade',(u0,v0,u0+.15,v1)); m.quad([A[1],A[0],A[3],A[2]],'Blade',(u0,v0,u0+.15,v1))
@kit
def Grass(m): tuft(m,34,42,21,26)
@kit
def Grass2(m): tuft(m,60,70,22,34)
@kit
def GrassLow(m): tuft(m,70,20,23,40)
@kit
def Weeds(m):
    r=R(24); tuft(m,24,30,25,10)
    for i in range(6):
        a=r.uniform(0,6.28); x,y=np.cos(a)*r.uniform(4,22),np.sin(a)*r.uniform(4,22); h=r.uniform(70,135); tx,ty=x+r.uniform(-16,16),y+r.uniform(-16,16); m.tube((x,y,-3),(tx,ty,h),.9,'Bark',3,.4)
        for k in range(7): t=.35+.1*k; px,py,pz=x+(tx-x)*t,y+(ty-y)*t,h*t; b=r.uniform(0,6.28); l=r.uniform(8,20)*(1.2-t); q=[(px,py,pz),(px+np.cos(b+.3)*l*.5,py+np.sin(b+.3)*l*.5,pz+2),(px+np.cos(b)*l,py+np.sin(b)*l,pz-3+l*.2),(px+np.cos(b-.3)*l*.5,py+np.sin(b-.3)*l*.5,pz+2)]; m.quad(q,'Blade',(.1,.0,.5,.5)); m.quad(q[::-1],'Blade',(.1,.0,.5,.5))
def tree(m,h,seed,spread=.55,levels=5,r0=13):
    r=R(seed)
    def grow(p,d,l,rad,k):
        d=d/np.linalg.norm(d); segs=3 if k>1 else 1; q=p
        for s in range(segs): d=d+r.normal(0,.10,3)+np.array([0,0,.04]); d/=np.linalg.norm(d); e=q+d*l/segs; r1=rad*(1-.28*(s+1)/segs); m.tube(q,e,rad*(1-.28*s/segs),'Bark',7 if k>3 else 5 if k>1 else 3,r1); q=e
        if k==0: return
        n=3 if k>=levels-1 else r.integers(2,4)
        for i in range(n):
            a=r.uniform(0,6.283) if k<levels-1 else 6.283*i/n+r.uniform(-.4,.4); ax=np.cross(d,[np.cos(a),np.sin(a),.2]); ax/=np.linalg.norm(ax); t=spread*r.uniform(.6,1.35); nd=d*np.cos(t)+ax*np.sin(t); grow(q-d*l*r.uniform(0,.28)*(i>0),nd,l*r.uniform(.6,.82),rad*.72*r.uniform(.72,.95),k-1)
        if k>1 and r.random()<.7: grow(p+(q-p)*.6,np.cross(d,r.normal(0,1,3))+d*.5,l*.5,rad*.4,max(0,k-3))
    grow(np.array([0,0,-20.]),np.array([r.uniform(-.08,.08),r.uniform(-.08,.08),1.]),h*.30,r0,levels)
@kit
def TreeA(m): tree(m,900,31)
@kit
def TreeB(m): tree(m,1150,35,.45,5,17)
@kit
def TreeC(m): tree(m,620,39,.7,4,10)
@kit
def Bush(m): r=R(41); [treelet(m,r) for _ in range(9)]; tuft(m,55,45,42,18)
def treelet(m,r):
    a=r.uniform(0,6.28); p=np.array([np.cos(a)*r.uniform(0,20),np.sin(a)*r.uniform(0,20),-5]); d=np.array([np.cos(a)*.5,np.sin(a)*.5,1.0])
    for k in range(4):
        d=d/np.linalg.norm(d)+r.normal(0,.22,3); q=p+d*r.uniform(24,44); m.tube(p,q,1.8*(1-k*.2),'Bark',3,1.8*(1-(k+1)*.2)); 
        for _ in range(3): e=p+(q-p)*r.random(); b=r.normal(0,1,3); b[2]=abs(b[2]); m.tube(e,e+b/np.linalg.norm(b)*r.uniform(14,38),.7,'Bark',3,.2)
        p=q
@kit
def Log(m): m.tube((-240,0,22),(190,20,16),22,'Bark',9,14,caps=True); [m.tube((x,8,24),(x+a,b,c),6,'Bark',6,2) for x,a,b,c in ((40,70,90,80),(-60,40,-70,60),(140,60,70,20),(170,120,-20,60))]
# ---- cars
def car(m,L=430,W=168,kind='sedan',flat=(0,0,0,0),burnt=False,open_=False):
    """stations along x (front = +x): from the side: sill, belt, and the roof over them"""
    w=W/2; bz=86; sill=26; h=L/2; paint='PanelPaint'; X=[-h,-h+10,-h+60,-h+150,0,h-150,h-60,h-10,h]; top=[62,bz-4,bz,bz+1,bz,bz-1,bz-5,bz-12,60]; hw=[w*.86,w*.95,w*.99,w,w,w,w*.99,w*.94,w*.84]; low=[34,sill,sill,sill,sill,sill,sill,sill,34]; mid=54
    ax=(-h+82,h-80); wr=33
    def part(x0,x1): a,b=(x0+h)/L,(x1+h)/L; return a*.9+.05,b*.9+.05
    for i in range(8):
        a,b=X[i],X[i+1]; p,q=part(a,b)
        for s in (1,-1):
            A=[(a,s*hw[i]*.94,low[i]),(b,s*hw[i+1]*.94,low[i+1]),(b,s*hw[i+1],mid),(a,s*hw[i],mid)]; B=[(a,s*hw[i],mid),(b,s*hw[i+1],mid),(b,s*hw[i+1]*.95,top[i+1]),(a,s*hw[i]*.95,top[i])]
            for Q,(v0,v1) in ((A,(0,.4)),(B,(.4,1))): (m.quad(Q[::-1] if False else [Q[1],Q[0],Q[3],Q[2]],paint,(q,v0*.8+.1,p,v1*.8+.1)) if s>0 else m.quad(Q,paint,(p,v0*.8+.1,q,v1*.8+.1)))
        m.quad([(a,hw[i]*.95,top[i]),(a,-hw[i]*.95,top[i]),(b,-hw[i+1]*.95,top[i+1]),(b,hw[i+1]*.95,top[i+1])][::-1],paint,(.1,p,.9,q))
    for s,i in ((-1,0),(1,8)): x=X[i]; Q=[(x,s*-hw[i]*.95,34),(x,s*hw[i]*.95,34),(x,s*hw[i]*.93,top[i]),(x,s*-hw[i]*.93,top[i])]; m.quad(Q,paint,(.1,.1,.9,.4)); m.box(x-4 if s<0 else x-2,x+2 if s<0 else x+4,-w*.92,w*.92,36,48,'Zinc' if not burnt else 'Rust'); [m.box(x-1.5 if s<0 else x,x if s<0 else x+1.5,y-13,y+13,52,64,'Cloth' if s>0 else 'NoEntry') for y in (-w*.62,w*.62)]; (m.box(x,x+1,-w*.4,w*.4,50,62,'Rubber') if s>0 else None)
    # greenhouse: bottom ring, top ring
    b0,b1,t0,t1={'sedan':(-h+88,h-138,-h+148,h-205),'hatch':(-h+14,h-130,-h+52,h-196),'van':(-h+8,h-60,-h+20,h-105)}[kind]; rz=bz+(54 if kind!='van' else 104); bw,tw=w*.94,w*.74 if kind!='van' else w*.86; P={'bl':(b0,-bw,bz),'br':(b0,bw,bz),'fl':(b1,-bw,bz-2),'fr':(b1,bw,bz-2),'tbl':(t0,-tw,rz-3),'tbr':(t0,tw,rz-3),'tfl':(t1,-tw,rz),'tfr':(t1,tw,rz)}
    m.quad([P['tfl'],P['tfr'],P['tbr'],P['tbl']],paint,(.1,.1,.9,.9))
    def pane(a,b,c,d,ins,slot='G',n=1,back=False):
        """bottom left, bottom right, top right, top left as seen from outside"""
        a,b,c,d=[np.array(q,float) for q in (a,b,c,d)]; m.quad([a,b,c,d],paint,(.1,.4,.9,.9)); nn=np.cross(b-a,d-a); nn=-nn/np.linalg.norm(nn); nn=nn if False else np.array([nn[0],nn[1],nn[2]])
        mid_=(a+b+c+d)/4; out=mid_-np.array([(b0+b1)/2,0,bz]); nn=nn*np.sign(np.dot(nn,out)) 
        for i in range(n):
            u0,u1=(i+ins)/n,(i+1-ins)/n; E=lambda u,v:(a*(1-u)+b*u)*(1-v)+(d*(1-u)+c*u)*v+nn*.5; q=[E(u0,.10),E(u1,.10),E(u1,.90),E(u0,.90)]
            if slot=='G': m.face(q,m.tuv('Glass0',i/n,0,(i+1)/n,1),'G')
            else: m.quad(q,'Black')
    side=2 if kind!='van' else 3; pane(P['bl'],P['fl'],P['tfl'],P['tbl'],.05,n=side); pane(P['fr'],P['br'],P['tbr'],P['tfr'],.05,n=side); pane(P['fl'],P['fr'],P['tfr'],P['tfl'],.06); pane(P['br'],P['bl'],P['tbl'],P['tbr'],.08)
    for j,x in enumerate(ax):
        for s in (1,-1):
            f=flat[j*2+(s>0)]; n=12; pts=[(x+np.cos(a)*(wr+5),s*w*1.004,max(sill-1,34+np.sin(a)*(wr+5))) for a in np.linspace(0,2*np.pi,n,False)]; m.face(pts if s<0 else pts[::-1],[((TR['Black'][0]+30+10*np.cos(a))/1024,1-(TR['Black'][1]+50+10*np.sin(a))/1024) for a in np.linspace(0,2*np.pi,n,False)],'T')
            if f<2: tyre(m,(x,s*(w-7),30-f*6),30,18)
    for x in (-10,-h+150,h-165): [m.box(x-.5,x+.5,s*w*.985-.6,s*w*.985+.6,34,84,'Rubber','fb') for s in (1,-1)]
    for s in (1,-1): m.box(h-176,h-162,s*(w+8)-7,s*(w+8)+7,bz+2,bz+14,'Rubber'); [m.box(x,x+14,s*w*.995-1,s*w*.995+1,70,73,'Zinc') for x in (-40,-h+120)]
    if open_: q=M(); q.box(-60,60,-1.5,1.5,-30,32,paint); m.addr(q,(h-120,w+48,58),62)
@kit
def CarSedan(m): car(m,440,170,'sedan',(1,0,1,1))
@kit
def CarHatch(m): car(m,370,160,'hatch',(1,1,0,2),open_=True)
@kit
def CarVan(m): car(m,460,180,'van',(0,1,1,0))
# ---- rails
@kit
def Rails(m):
    for y in (-76,76): m.box(-300,300,y-3.5,y+3.5,8,21,'Rust','fbt'); m.box(-300,300,y-8,y+8,6,9,'Rust','fbt')
    for i in range(10): m.box(-300+30+60*i-12,-300+30+60*i+12,-125,125,-4,7,'WoodBrown','fblrt')
@kit
def Wagon(m):
    """goods wagon, 1200 long (x), 290 wide, 370 high; under it you can crawl (130)"""
    for x in (-430,-310,310,430):
        for y in (-76,76): tyre(m,(x,y,46),46,12); 
        m.tube((x,-90,46),(x,90,46),6,'Rust',6)
    for x in (-370,370): m.box(x-120,x+120,-108,-96,34,66,'Rust'); m.box(x-120,x+120,96,108,34,66,'Rust')
    m.box(-600,600,-118,118,104,134,'Rust'); m.box(-596,596,-140,140,134,350,'PanelPaint','lr')
    for s in (1,-1):
        for i in range(8): a=-596+149*i; q=[(a,s*140,134),(a+149,s*140,134),(a+149,s*140,350),(a,s*140,350)]; m.quad(q if s>0 else [q[1],q[0],q[3],q[2]],'PanelPaint' if i not in(3,4) else 'Planks',((i*.31)%.5,0,(i*.31)%.5+.5,1)); m.box(a-4,a+4,s*143-4,s*143+4,130,352,'Rust')
        m.box(-600,600,s*143-4,s*143+4,346,354,'Rust'); m.box(-170,170,s*150-3,s*150+3,140,146,'Rust')
    n=6; pr=[(140*np.cos(a),350+34*np.sin(a)) for a in np.linspace(0,np.pi,n+1)]
    for (a,b),(c,d) in zip(pr,pr[1:]): m.quad([(600,a,b),(-600,a,b),(-600,c,d),(600,c,d)][::-1],'PanelWave')
    for s in (1,-1): m.box(s*600-12,s*600+12,-8,8,96,118,'Rust'); [m.tube((s*600,y,112),(s*640,y,112),11,'Rust',8,14,caps=True) for y in (-70,70)]; pts=[(s*597,y,z) for y,z in pr]; m.face(pts[::-s],[((TR['PanelPaint'][0]+96+y*.5)/1024,1-(TR['PanelPaint'][1]+90-(z-350))/1024) for y,z in pr[::-s]],'T')
@kit
def Barricade(m):
    """300 x 300 x 330: what people piled up across a street"""
    r=R(50); [m.box(x-72,x+72,y-38,y+38,z,z+74,'Concrete') for x,y,z in ((-76,-90,0),(76,-86,0),(-70,92,0),(78,88,0),(0,-60,75),(-60,50,75),(90,52,75))]
    for i in range(7): m.obox((r.uniform(-90,90),r.uniform(-90,90),r.uniform(150,250)),(r.uniform(120,230),r.uniform(30,80),r.uniform(6,40)),r.uniform(0,180),('Planks','PanelPaint','PanelWave','WoodBrown','PanelPaint')[i%5],r.uniform(-25,25),r.uniform(-25,25))
    for s in (1,-1): m.obox((10*s,s*128,160),(290,5,300),0,'PanelWave',s*-8,2*s); m.obox((-90*s,s*138,190),(130,4,240),0,'PanelPaint',s*-9,-5*s); m.obox((90*s,s*140,120),(20,7,290),0,'WoodBrown',s*-10,24*s)
    for i in range(4): tyre(m,(-100+66*i,120,240+12*(i%2)),32,20,80,i*40,False); tyre(m,(-90+66*i,-118,250),32,20,95,i*50,False)
    heap(m,170,40,51,'W:CityDebris',stones=8); [m.obox((r.uniform(-60,60),r.uniform(-60,60),300),(r.uniform(150,220),12,12),r.uniform(0,180),'WoodBrown',0,r.uniform(-20,20)) for _ in range(4)]
@kit
def Playground(m):
    """a slide and a climbing frame"""
    for x in (-180,-110):
        for y in (-30,30): m.tube((x,y,-10),(x,y,250),3,'MetalPaint',6)
    m.box(-184,-106,-34,34,146,151,'WoodBrown'); [m.box(-186-i*9,-182-i*9,-26,26,140-i*24,143-i*24,'MetalPaint') for i in range(6)]; m.obox((30,0,80),(330,44,2.5),0,'PanelPaint',0,26); [m.obox((30,y,88),(330,2,18),0,'PanelPaint',0,26) for y in (-22,22)]; [m.box(-184,-106,y-1,y+1,190,194,'MetalPaint') for y in (-30,30)]
@kit
def Swing(m):
    for x in (-150,150): [m.tube((x,y*80,-6),(x,0,230),3.4,'MetalPaint',6) for y in (1,-1)]
    m.tube((-160,0,230),(160,0,230),3.6,'MetalPaint',6)
    for x,a in ((-70,12),(64,-5)): s=np.sin(np.radians(a)); [m.tube((x+d,0,228),(x+d,175*s,52),.7,'Rust',3) for d in (-20,20)]; m.box(x-24,x+24,175*s-9,175*s+9,49,52,'WoodBrown')
@kit
def Sandpit(m): [m.box(*q,'WoodBrown') for q in ((-165,165,-165,-152,0,28),(-165,165,152,165,0,28),(-165,-152,-152,152,0,28),(152,165,-152,152,0,28))]; m.face([(-152,-152,16),(152,-152,16),(152,152,12),(-152,152,18)],[(0,0)]*4,'W:CityGround'); tuft(m,90,34,52,20)
@kit
def Shed(m): m.box(-160,160,-120,120,0,212,'Planks','flrb'); m.obox((0,0,224),(350,270,7),0,'PanelWave',5); m.quad([(-40,122,2),(50,122,2),(50,122,196),(-40,122,196)],'DoorWood'); m.face([(80,122,90),(140,122,90),(140,122,150),(80,122,150)],m.tuv('Glass0'),'G')
@kit
def Laundry(m): [m.tube((x,0,-10),(x,0,210),4,'Rust',6) for x in (-200,200)]; [m.box(x-3,x+3,-60,60,204,210,'Rust') for x in (-200,200)]; [m.tube((-200,y,207),(200,y,203),.4,'Zinc',3) for y in (-45,0,45)]; [(m.quad([(x,y,a),(x+w,y+4,a+4),(x+w,y,205),(x,y,205)],'Cloth',(0,0,1,.6)),m.quad([(x+w,y+4,a+4),(x,y,a),(x,y,205),(x+w,y,205)],'Cloth',(0,0,1,.6))) for x,w,a,y in ((-150,80,80,-45),(-20,60,110,0),(70,90,70,45))]
@kit
def Hydrant(m): m.tube((0,0,0),(0,0,62),11,'NoEntry',9,11); m.tube((0,0,62),(0,0,76),12,'NoEntry',9,4); m.tube((-17,0,46),(17,0,46),5,'NoEntry',7,caps=True)
if __name__=='__main__':
    for n,f in KIT.items(): m=M(); f(m); print(n,m.tris(),end='; ')
