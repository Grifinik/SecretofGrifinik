"""What the city still needed: window frames and doors of the houses you can enter, furniture, rubble, wagons. Same sheet, same directions as kit.py."""
import numpy as np; from mb import *; from kit2 import *; from kit2 import heap,tyre,tuft; import kit2
def shards(m,a,b,c,d,y,seed,n=9,big=30):
    """broken glass that still sits in a frame, seen from both sides"""
    r=R(seed); per=2*(b-a+d-c)
    for i in range(n):
        t=per*(i+r.uniform(.1,.9))/n; w=r.uniform(8,24); l=r.uniform(8,big)
        def P(t):
            t%=per
            for (x0,z0),(x1,z1) in (((a,c),(b,c)),((b,c),(b,d)),((b,d),(a,d)),((a,d),(a,c))):
                L=abs(x1-x0)+abs(z1-z0)
                if t<=L: return np.array([x0+(x1-x0)*t/L,y,z0+(z1-z0)*t/L])
                t-=L
            return np.array([a,y,c])
        p,q=P(t-w/2),P(t+w/2); mid=(p+q)/2; cen=np.array([(a+b)/2,y,(c+d)/2]); v=cen-mid; v/=np.linalg.norm(v)+1e-6; e=mid+v*l+np.array([r.uniform(-6,6),0,r.uniform(-4,4)]); u=m.tuv('Glass0',.1,.5,.5,.9)
        for o,f in ((.4,1),(-.4,-1)): Q=[k+np.array([0,o,0]) for k in (p,q,e)]; n_=np.cross(Q[1]-Q[0],Q[2]-Q[0]); Q=Q if (n_[1]<0)==(f>0) else Q[::-1]; m.face(Q,u[:3],'T')
def frame(m,w,h,y0,y1,name,t=6,mull=False,low=0):
    a=w/2; m.box(-a,-a+t,y0,y1,low,h,name,'fbr'); m.box(a-t,a,y0,y1,low,h,name,'fbl'); m.box(-a+t,a-t,y0,y1,h-t,h,name,'fbd')
    if low==0 and t<8 and h<200: m.box(-a+t,a-t,y0,y1,0,t,name,'fbt')
    if mull: m.box(-3,3,y0,y1,t,h-t,name,'fblr')
def lining(m,w,h,sill=True):
    """plaster round the hole, and what runs off the sill"""
    a=w/2
    for x,f in ((-a,'r'),(a,'l')): m.box(x-.4,x+.4,-31,5,0,h,'Concrete',f)
    m.box(-a,a,-31,5,h-.4,h+.4,'Concrete','d')
    if sill: m.box(-a-7,a+7,2,12,-5,.6,'Zinc','flrtd'); m.box(-a-5,a+5,-44,-28,-4,1,'WoodWhite','bflrtd'); m.box(-a,a,-31,5,-.4,.4,'Concrete','t')
@kit
def OpenWinA(m): lining(m,150,120); frame(m,150,120,-14,-7,'WoodWhite'); shards(m,-69,69,6,114,-10.5,61,13,34)
@kit
def OpenWinB(m):
    lining(m,150,120); frame(m,150,120,-14,-7,'WoodWhite',mull=True)
    for s,ang,sd in ((-1,62,62),(1,-24,63)):
        q=M(); q.box(0,5,-2,2,0,106,'WoodWhite'); q.box(61,66,-2,2,0,106,'WoodWhite'); q.box(5,61,-2,2,0,5,'WoodWhite'); q.box(5,61,-2,2,101,106,'WoodWhite'); shards(q,5,61,5,101,0,sd,8,26)
        if s<0: m.addr(q,(-69,-13,7),-ang)
        else: m.addr(q,(69,-13,7),180-ang)
@kit
def OpenWinC(m):
    lining(m,150,120); frame(m,150,120,-14,-7,'WoodWhite',mull=True); r=R(64)
    for i,z in enumerate((14,38,62,88,108)):
        if i==3: continue
        m.obox((r.uniform(-6,6),7.5,z),(178,3,r.uniform(16,21)),0,'Planks',0,r.uniform(-5,5))
    shards(m,-69,-3,6,114,-10.5,65,7,26); shards(m,3,69,6,114,-10.5,66,7,40)
@kit
def OpenWinD(m): lining(m,150,120); frame(m,150,120,-14,-7,'WoodWhite'); shards(m,-69,69,6,114,-10.5,67,11,11)      # (almost no glass left: here you look out)
def leaf(w,h,name,back=None):
    q=M(); q.box(0,w,-2.2,2.2,1,h,name,'fb'); q.box(0,w,-2.2,2.2,1,h,'WoodBrown','lrtd')
    for s in (1,-1): q.box(w-12,w-6,s*2.2-.3*(s<0),s*2.2+.3*(s>0)+(2 if s>0 else 0),96,112,'Zinc') if s>0 else q.box(w-12,w-6,-4.5,-2.2,96,112,'Zinc')
    return q
@kit
def OpenDoor(m): lining(m,120,220,False); frame(m,120,220,-16,-6,'WoodBrown',7); m.addr(leaf(104,212,'DoorWood'),(-53,6,0),158); m.box(-60,60,-31,8,-1,2.2,'Concrete','fbt')
@kit
def OpenGate(m):
    lining(m,300,220,False); frame(m,300,220,-16,-6,'MetalPaint',7); m.addr(leaf(140,212,'DoorSteel'),(-143,7,0),166); m.addr(leaf(140,212,'DoorSteel'),(143,7,0),20); m.box(-150,150,-31,8,-1,2.2,'Concrete','fbt')
def inframe(m):
    """inside wall 15 thick"""
    a=60
    for s in (1,-1): y0,y1=(7.5,9.5) if s>0 else (-9.5,-7.5); k='f' if s>0 else 'b'; m.box(-a-8,-a+1,y0,y1,0,228,'WoodWhite',k+'lr'); m.box(a-1,a+8,y0,y1,0,228,'WoodWhite',k+'lr'); m.box(-a+1,a-1,y0,y1,219,228,'WoodWhite',k+'td')
    m.box(-a-.5,-a+1,-9.5,9.5,0,220,'WoodWhite','r'); m.box(a-1,a+.5,-9.5,9.5,0,220,'WoodWhite','l'); m.box(-a,a,-9.5,9.5,218.5,220,'WoodWhite','d'); m.box(-a,a,-7.5,7.5,-1,1.8,'WoodBrown','t')
@kit
def InFrame(m): inframe(m)
@kit
def InDoor(m): inframe(m); m.addr(leaf(106,214,'DoorWood'),(-57,12,2),172)
@kit
def NameBoard(m):
    """the name over a big entrance: 520 x 130 cm, letters from T_CityNames (2 x 8)"""
    m.face([(-260,10,0),(260,10,0),(260,10,130),(-260,10,130)],[(.001,1-.1245),(.499,1-.1245),(.499,1-.001),(.001,1-.001)],'L'); m.box(-260,260,0,10,0,130,'MetalPaint','lrtd'); [m.box(x-3,x+3,-6,0,10,120,'Rust','lrtd') for x in (-200,0,200)]
# ---- rubble
@kit
def Pile(m):
    """steep heap that fills its box: 360 x 360, 280 high. W = what lies on it"""
    r=R(70); n=20; prof=[(0,1),(.34,.97),(.58,.84),(.76,.62),(.90,.34),(1.0,.10),(1.06,-.03)]; Q=[]
    def rim(a): c,s=abs(np.cos(a)),abs(np.sin(a)); return 180/(c**4+s**4)**.25
    for t,h in prof: Q.append([(np.cos(a)*rim(a)*t*(r.uniform(.9,1.07) if t else 0),np.sin(a)*rim(a)*t*(r.uniform(.9,1.07) if t else 0),max(-8,280*h*(r.uniform(.84,1.1) if 0<t<1.05 else .98))) for a in np.linspace(0,2*np.pi,n,False)])
    for j in range(len(Q)-1):
        for i in range(n): a,b,c,d=Q[j][i],Q[j][(i+1)%n],Q[j+1][(i+1)%n],Q[j+1][i]; m.face([d,c,b,a] if j else [d,c,b],[(0,0)]*(4 if j else 3),'W')
    for i in range(34):
        j=r.integers(1,len(Q)-1); k=r.integers(0,n); p=np.array(Q[j][k]); s=r.uniform(24,90); q=M(); q.box(-s/2,s/2,-s*r.uniform(.25,.45),s*.3,-s*r.uniform(.10,.25),s*.14,'W' if i%3==0 else 'Concrete' if i%3==1 else 'ConcreteDark'); q.slots=['W:CityBrick' if u=='W' else u for u in q.slots]; m.addr(q,p*[.97,.97,1]+[0,0,r.uniform(-4,8)],r.uniform(0,360),r.uniform(-50,50),r.uniform(-50,50))
    for i in range(7): a=r.uniform(0,6.28); t=r.uniform(.2,.9); p=(np.cos(a)*170*t,np.sin(a)*170*t,280*(1-t**2.4)*.9); m.tube(p,(p[0]+r.uniform(-60,60),p[1]+r.uniform(-60,60),p[2]+r.uniform(40,90)),1.3,'Rust',4)
    m.obox((-60,30,250),(260,26,10),24,'WoodBrown',0,18); m.obox((70,-60,210),(300,18,14),-50,'Rust',0,-28)
@kit
def Chunk(m):
    """a broken block of concrete in a cube of 1 m"""
    r=R(71); k=3; G={}
    def P(i,j,l):
        if (i,j,l) not in G: q=np.array([i,j,l],float)/k*100-50; e=sum(v in(0,k) for v in (i,j,l)); q+=r.uniform(-1,1,3)*(13 if e>1 else 7); q-=np.sign(q)*(e>1)*6; G[(i,j,l)]=tuple(np.clip(q,-50,50))
        return G[(i,j,l)]
    for a in range(k):
        for b in range(k):
            for F in (((a,k,b),(a+1,k,b),(a+1,k,b+1),(a,k,b+1)),((a+1,0,b),(a,0,b),(a,0,b+1),(a+1,0,b+1)),((0,a,b),(0,a+1,b),(0,a+1,b+1),(0,a,b+1)),((k,a+1,b),(k,a,b),(k,a,b+1),(k,a+1,b+1)),((a,b+1,k),(a+1,b+1,k),(a+1,b,k),(a,b,k)),((a,b,0),(a+1,b,0),(a+1,b+1,0),(a,b+1,0))): m.face([P(*q) for q in F],[(0,0)]*4,'W')
    for x,y,z,a,b,c in ((46,10,20,74,16,34),(46,-20,8,70,-34,20),(-20,46,24,-30,72,44),(-46,-14,-6,-76,-20,12)): m.tube((x*.8,y*.8,z),(a,b,c),1.5,'Rust',4)
# ---- wagons
def wagon(m,top=True):
    for bx in (-430,430):
        for x in (bx-62,bx+62):
            for y in (-76,76): tyre(m,(x,y,46),46,12)
            m.tube((x,-90,46),(x,90,46),6,'Rust',6)
        for s in (1,-1): m.box(bx-118,bx+118,s*102-6,s*102+6,36,66,'Rust'); [m.tube((bx+x,s*102,62),(bx+x,s*102,132),7,'Rust',6) for x in (-30,0,30)]
        m.box(bx-34,bx+34,-100,100,60,132,'Rust')
    m.box(-600,600,-130,130,132,158,'Rust'); m.box(-596,596,-140,140,158,350,'PanelPaint','lr')
    for s in (1,-1):
        for i in range(8): a=-596+149*i; q=[(a,s*140,158),(a+149,s*140,158),(a+149,s*140,350),(a,s*140,350)]; m.quad(q if s>0 else [q[1],q[0],q[3],q[2]],'PanelPaint' if i not in(3,4) else 'Planks',((i*.31)%.5,0,(i*.31)%.5+.5,1)); m.box(a-4,a+4,s*143-4,s*143+4,150,352,'Rust')
        m.box(-600,600,s*143-4,s*143+4,346,354,'Rust'); m.box(-170,170,s*150-3,s*150+3,164,170,'Rust')
    n=6; pr=[(140*np.cos(a),350+34*np.sin(a)) for a in np.linspace(0,np.pi,n+1)]
    for (a,b),(c,d) in zip(pr,pr[1:]): m.quad([(600,a,b),(-600,a,b),(-600,c,d),(600,c,d)][::-1],'PanelWave')
    for s in (1,-1): m.box(s*600-12,s*600+12,-8,8,118,140,'Rust'); [m.tube((s*600,y,128),(s*640,y,128),11,'Rust',8,14,caps=True) for y in (-70,70)]; pts=[(s*597,y,z) for y,z in pr]; m.face(pts[::-s],[((TR['PanelPaint'][0]+96+y*.5)/1024,1-(TR['PanelPaint'][1]+90-(z-350))/1024) for y,z in pr[::-s]],'T')
@kit
def Wagon(m): wagon(m)
@kit
def Trailer(m):
    """1040 x 300 x 330: a trailer across the street with a container on it; you crawl through between its wheels (132)"""
    for s in (1,-1):
        for x in (350,440) if s>0 else (-350,-440):
            for y in (-118,118): tyre(m,(x,y,50),50,30)
            m.tube((x,-110,50),(x,110,50),8,'Rust',6)
        m.box(s*400-90,s*400+90,-60,60,70,134,'Rust'); m.box(s*516-4,s*516+4,-140,140,60,150,'Rust')
    m.box(-520,520,-146,146,133,152,'Rust'); [m.box(-518,518,y-5,y+5,120+12,136,'MetalPaint') for y in (-60,60)]
    for s in (1,-1):
        for i in range(8): a=-510+127.5*i; q=[(a,s*140,156),(a+127.5,s*140,156),(a+127.5,s*140,326),(a,s*140,326)]; m.quad(q if s>0 else [q[1],q[0],q[3],q[2]],'PanelWave',(0,.05,.7,1))
        for z in (152,324): m.box(-514,514,s*142-5,s*142+5,z,z+8,'MetalPaint')
        for x in (-512,512): m.box(x-5,x+5,s*142-5,s*142+5,152,330,'MetalPaint')
        m.quad([(s*510,s*-140,156),(s*510,s*140,156),(s*510,s*140,326),(s*510,s*-140,326)][::1 if s>0 else 1],'DoorSteel' if s>0 else 'PanelWave')
    m.quad([(-512,142,329),(512,142,329),(512,-142,329),(-512,-142,329)],'PanelWave')
# ---- the square
@kit
def Monument(m):
    """obelisk on steps with a bronze star, a wreath and dead flowers: 560 x 560"""
    for i,(a,z0,z1) in enumerate(((280,-4,22),(225,22,44),(170,44,66))): m.box(-a,a,-a,a,z0,z1,'Stone')
    m.box(-105,105,-105,105,66,210,'Stone'); m.box(-118,118,-118,118,210,232,'Stone'); m.box(-92,92,-92,92,232,250,'Stone'); a,b=62,40
    for s in range(4):
        q=M(); q.quad([(-a,a,250),(a,a,250),(b,b,900),(-b,b,900)],'Stone'); z=250
        for z in range(250,900,38): t=(z-250)/650; w=a+(b-a)*t; t2=(z+38-250)/650; w2=a+(b-a)*t2; q.quad([(-w,w+.3,z),(w,w+.3,z),(w2,w2+.3,z+38),(-w2,w2+.3,z+38)],'Stone')
        q.quad([(-b,b,900),(b,b,900),(0,0,980),(0,0,980)],'Stone'); q.box(-70,70,105,108,96,180,'Rust'); m.addr(q,(0,0,0),90*s)
    for k in range(5): a0=np.pi/2+2*np.pi*k/5; p=[(np.cos(a0)*34,np.sin(a0)*34),(np.cos(a0+.63)*13,np.sin(a0+.63)*13),(np.cos(a0-.63)*13,np.sin(a0-.63)*13)]; m.face([(0,66,560),(p[2][0],62,560+p[2][1]),(p[0][0],61,560+p[0][1])][::-1],m.tuv('Rust',0,0,.02,1)[:3],'T'); m.face([(0,66,560),(p[0][0],61,560+p[0][1]),(p[1][0],62,560+p[1][1])][::-1],m.tuv('Rust',.02,0,.04,1)[:3],'T')
    r=R(72); [tuft(m,14,26,80+i,9,(r.uniform(-90,90),r.uniform(118,160))) for i in range(5)]; m.addr(_ring(),(0,112,92),0,-18)
def _ring():
    q=M(); n=14; [q.tube((np.cos(a)*30,0,np.sin(a)*30),(np.cos(a+.45)*30,0,np.sin(a+.45)*30),6,'Bark',5) for a in np.linspace(0,2*np.pi,n,False)]; return q
# ---- rooms
@kit
def SchoolDesk(m):
    """70 x 200 x 75 (two pupils, they look to +x) and two small chairs"""
    m.box(-25,35,-100,100,72,75,'Planks','flrbtd'); m.box(-22,30,-96,96,58,60,'PanelPaint','td'); [m.box(x-1.5,x+1.5,y-1.5,y+1.5,0,72,'MetalPaint','flrb') for x in (-22,32) for y in (-94,0,94)]; [m.box(-22,32,y-1.5,y+1.5,12,15,'MetalPaint','fbt') for y in (-94,0,94)]
    for y,t in ((-52,8),(46,-22)):
        q=M(); q.box(-19,19,-19,19,42,44.5,'WoodBrown'); q.box(-21,-18.5,-19,19,60,80,'WoodBrown'); [q.tube((a,b,0),(a*.92,b*.92,43),1.3,'MetalPaint',5) for a in (-18,18) for b in (-17,17)]; [q.tube((-18,b,43),(-21,b,80),1.3,'MetalPaint',5) for b in (-17,17)]; m.addr(q,(-58,y,0),t)
@kit
def CinemaSeat(m): m.box(-27,-23,-26,20,0,62,'WoodBrown'); m.box(23,27,-26,20,0,62,'WoodBrown'); m.obox((0,-18,68),(46,9,62),0,'Tarp',-9); m.obox((0,-4,48),(44,8,40),0,'Tarp',-14)
@kit
def Pew(m): m.box(-250,250,-4,34,42,46,'WoodBrown'); m.obox((0,-14,66),(500,4,52),0,'Planks',-8); [m.box(x-3,x+3,-20,36,0,46,'WoodBrown') for x in (-246,-82,82,246)]; [m.box(x-3,x+3,-24,-12,46,98,'WoodBrown') for x in (-246,246)]; m.box(-246,246,-24,-6,80,83,'WoodBrown')
@kit
def Altar(m): m.box(-120,120,-60,60,0,14,'Stone'); m.box(-100,100,-42,42,14,88,'Stone'); m.box(-118,118,-58,58,88,100,'Stone'); m.quad([(-70,59,50),(70,59,50),(70,59,100.6),(-70,59,100.6)],'Cloth'); m.quad([(-70,59,100.6),(70,59,100.6),(70,-58,100.6),(-70,-58,100.6)],'Cloth'); [(m.tube((x,-20,100),(x,-20,106),7,'Rust',8,3),m.tube((x,-20,106),(x,-20,128),2.4,'Cloth',6,2.2,caps=True)) for x in (-80,80)]; m.box(-3,3,-30,-24,100,190,'WoodBrown'); m.box(-26,26,-30,-24,154,160,'WoodBrown')
@kit
def Radiator(m): [m.box(-52+i*8.6,-45+i*8.6,-4,5,12,62,'WoodWhite','flrt') for i in range(12)]; m.tube((-60,0,18),(55,0,18),1.8,'WoodWhite',6); m.tube((-60,0,56),(55,0,56),1.8,'WoodWhite',6); m.tube((-60,-2,0),(-60,-2,300),1.8,'WoodWhite',6)
@kit
def Sofa(m): m.box(-95,95,-36,36,14,40,'Tarp'); [m.box(x-44,x+44,-24,40,40,54,'Tarp') for x in (-46,46)]; m.obox((0,-34,58),(188,16,50),0,'Tarp',-10); [m.box(x-9,x+9,-38,38,14,62,'Tarp') for x in (-90,90)]; [m.box(x-3,x+3,y-3,y+3,0,14,'WoodBrown') for x in (-84,84) for y in (-28,28)]; m.obox((30,8,62),(46,14,38),10,'Cloth',-50)
@kit
def TvSet(m): m.box(-45,45,-25,25,6,58,'Planks'); m.box(-43,43,-24,24,0,6,'WoodBrown'); m.box(-1,1,25,25.6,8,56,'Rubber','f'); m.box(-33,33,-20,20,58,108,'WoodBrown'); m.face([(-29,20.4,63),(18,20.4,63),(18,20.4,103),(-29,20.4,103)],m.tuv('Glass4',.1,.1,.9,.9),'T'); m.box(20,30,20,20.6,64,102,'Rubber','f'); [m.tube((25,20,z),(25,22,z),2.4,'Zinc',6,caps=True) for z in (94,86)]; [m.tube((0,0,108),(s*34,0,150),.5,'Zinc',3) for s in (1,-1)]
@kit
def Wheelchair(m):
    for s in (1,-1): tyre(m,(s*29,-8,30),30,3.5,0,90,False); [m.tube((s*29,-8,30),(s*29,-8+28*np.cos(a),30+28*np.sin(a)),.4,'Zinc',3) for a in np.linspace(0,6.28,8,False)]; tyre(m,(s*24,34,9),9,3,0,90); m.tube((s*24,-20,52),(s*24,-30,96),1.3,'Zinc',5); m.tube((s*24,-30,96),(s*24,-42,97),1.6,'Rubber',5); m.tube((s*24,-20,52),(s*24,30,50),1.3,'Zinc',5); m.tube((s*24,30,50),(s*24,40,14),1.3,'Zinc',5); m.box(s*24-3,s*24+3,-16,18,68,71,'Rubber'); m.tube((s*24,16,70),(s*24,16,50),1.1,'Zinc',5); m.box(s*12-9,s*12+9,38,54,12,14,'Zinc')
    m.box(-23,23,-20,26,50,54,'Tarp'); m.obox((0,-26,74),(46,3,42),0,'Tarp',-13)
@kit
def Drip(m): [m.tube((0,0,8),(np.cos(a)*26,np.sin(a)*26,4),1.3,'Zinc',4) for a in np.linspace(0,6.28,5,False)]; m.tube((0,0,6),(0,0,178),1.3,'Zinc',6); m.tube((-14,0,178),(14,0,178),1,'Zinc',5); m.box(8,20,-2,2,150,174,'Cloth'); m.tube((14,0,150),(4,3,60),.4,'Cloth',3)
@kit
def Plant(m): m.tube((0,0,0),(0,0,34),15,'PanelPaint',10,20); m.face([(18*np.cos(a),18*np.sin(a),31) for a in np.linspace(0,2*np.pi,10,False)],[(0,0)]*10,'W:CityGround'); r=R(75); q=M(); [treelet(q,r) for _ in range(4)]; m.add(q,(0,0,30),0,(.55,.55,.5)); tuft(m,26,26,76,8)
@kit
def Candles(m): m.box(-30,30,-14,14,70,74,'Rust'); m.box(-27,27,-11,11,38,40,'Rust'); [m.box(x-1.5,x+1.5,y-1.5,y+1.5,0,72,'Rust','flrb') for x in (-27,27) for y in (-11,11)]; r=R(77); [m.tube((x,y,74),(x,y,74+r.uniform(3,22)),1.7,'Cloth',5,1.5,caps=True) for x in range(-26,27,7) for y in (-8,0,8) if r.random()<.75]
# ---- what repeats along streets and on roofs
@kit
def Kerb(m): m.box(-150,150,-13,1.5,-6,12.5,'Kerb','ftlr'); m.box(-150.3,-149.6,-13,1.8,-6,12.8,'Rubber','ft')
@kit
def Line(m): m.face([(-50,50,1.1),(50,50,1.1),(50,-50,1.1),(-50,-50,1.1)],[(0,0)]*4,'W')
@kit
def Wire(m):
    """100 long (x), 100 cm of sag: four wires between two poles"""
    n=12; f=lambda t:-100*4*t*(1-t)
    for y,z in ((-100,0),(-60,0),(60,0),(100,0)):
        for i in range(n): a,b=i/n,(i+1)/n; p,q=(100*a,y,f(a)),(100*b,y,f(b)); [m.quad([(p[0],y+c0,p[2]+d0*6),(q[0],y+c0,q[2]+d0*6),(q[0],y+c1,q[2]+d1*6),(p[0],y+c1,p[2]+d1*6)],'Rubber') for (c0,d0),(c1,d1) in (((-.8,-.2),(0,.25)),((0,.25),(.8,-.2)),((.8,-.2),(-.8,-.2)))]
@kit
def RoofBay(m):
    """one bay of a tiled roof: 360 along the ridge (x), eaves at y = -500 and 500 (z 0), ridge at z 100 (scaled)"""
    for s in (1,-1):
        p=[(-180*s*-1*-1,s*500,0)]; a,b=(-180,180) if s>0 else (180,-180); L=2.42; k=4
        for i in range(k): t0,t1=i/k,(i+1)/k; y=lambda t:s*500*(1-t); m.face([(a,y(t0),100*t0),(b,y(t0),100*t0),(b,y(t1),100*t1),(a,y(t1),100*t1)],[(a/300,L*t0),(b/300,L*t0),(b/300,L*t1),(a/300,L*t1)],'U:CityRoofTile')
        m.quad([(a,s*500,-4),(b,s*500,-4),(b,s*500,.5),(a,s*500,.5)],'WoodBrown'); m.quad([(a,s*440,-4),(b,s*440,-4),(b,s*500,-4),(a,s*500,-4)],'WoodBrown')
    m.quad([(-180,16,98),(180,16,98),(180,0,103),(-180,0,103)],'Rust'); m.quad([(180,-16,98),(-180,-16,98),(-180,0,103),(180,0,103)],'Rust')
@kit
def RoofEnd(m):
    """the gable: a wall 1000 wide (y), looks to +x, with a small window; sits at the roof's end"""
    m.face([(0,470,0),(0,-470,0),(0,0,94)],[(0,0)]*3,'W'); m.face([(1,45,20),(1,-45,20),(1,-45,52),(1,45,52)],m.tuv('Glass7'),'G')
    for s in (1,-1): a=[(8,s*500,-2),(8,0,101),(-14,0,101),(-14,s*500,-2)]; m.quad(a if s<0 else a[::-1],'WoodBrown'); b=[(8,s*500,-9),(8,0,94),(8,0,102),(8,s*500,-1)]; m.quad(b if s>0 else b[::-1],'WoodBrown')
@kit
def Poster(m): m.face([(-21,0,0),(21,0,0),(21,0,60),(-21,0,60)],m.tuv('Cloth',.05,.05,.95,.6),'T')
# ---- more for the rooms and the market
@kit
def MarketStall(m):
    for x in (-142,142):
        for y,h in ((-100,236),(100,214)): m.box(x-3,x+3,y-3,y+3,0,h,'MetalPaint','flrb')
        m.obox((x,0,225),(4,204,4),0,'MetalPaint',-6)
    [m.box(x-3,x+3,-19,-13,0,30,'WoodBrown','flrb') for x in (-132,0,132)]          # (legs: without them the counter floated)
    m.box(-140,140,-20,96,80,86,'Planks','flrbtd'); m.box(-138,138,93,96,10,80,'PanelPaint','fb'); [m.box(s*138-2,s*138+2,-20,94,10,80,'PanelPaint','lr') for s in (1,-1)]; m.box(-136,136,-18,90,30,33,'Planks','ft')
    r=R(91)
    for i in range(6):
        a,b=-150+50*i,-100+50*i; z=[226,222,219,221,225,228][i]; z2=[222,219,221,225,228,230][i]; t=r.uniform(0,16); u=(i/6,0,(i+1)/6,1)
        m.quad([(a,118,z-22-t),(b,118,z2-22-t),(b,-108,z2+20),(a,-108,z+20)],'Awning',u); m.quad([(b,118,z2-22.4-t),(a,118,z-22.4-t),(a,-108,z+19.6),(b,-108,z2+19.6)],'Awning',u)
        if i not in (2,): m.quad([(a,119,z-44-t),(b,119,z2-40-t),(b,118,z2-22-t),(a,118,z-22-t)],'Awning',(i/6,0,(i+1)/6,.14)); m.quad([(b,117.6,z2-40-t),(a,117.6,z-44-t),(a,117.6,z-22-t),(b,117.6,z2-22-t)],'Awning',(i/6,0,(i+1)/6,.14))
@kit
def Curtain(m):
    x=-90
    for w,y0,y1 in ((60,-14,14),(60,14,-12),(60,-12,16)):
        a=np.degrees(np.arctan2(y1-y0,w)); q=M(); [q.box(k-1.2,k+1.2,-1.2,1.2,6,176,'Zinc','flrb') for k in (0,60)]; q.box(0,60,-1.2,1.2,174,176.4,'Zinc','fbt'); q.quad([(2,.4,26),(58,.4,26),(58,.4,172),(2,.4,172)],'Cloth'); q.quad([(58,-.4,26),(2,-.4,26),(2,-.4,172),(58,-.4,172)],'Cloth'); q.box(-1,3,-14,14,3,6,'Zinc','fblrt'); m.addr(q,(x,y0,0),a); x+=w*np.cos(np.radians(a))
@kit
def Chair(m): [m.box(x-1.6,x+1.6,y-1.6,y+1.6,0,44 if y>0 else 88,'WoodBrown','fblrt') for x in (-18,18) for y in (-18,18)]; m.box(-21,21,-20,22,43,47,'Planks'); m.box(-17,17,-19.4,-17,62,86,'Planks','fbtd'); m.box(-17,17,-1,1,18,21,'WoodBrown','fbt')
@kit
def Table(m): m.box(-60,60,-38,38,72,76,'Planks'); [m.box(x-2.5,x+2.5,y-2.5,y+2.5,0,72,'WoodWhite','fblr') for x in (-54,54) for y in (-32,32)]; m.box(-54,54,30,33,62,72,'WoodWhite','fb'); m.box(-54,54,-33,-30,62,72,'WoodWhite','fb'); [m.box(x-1,x+1,-32,32,62,72,'WoodWhite','lr') for x in (-54,54)]
@kit
def Blackboard(m): m.quad([(-150,3,0),(150,3,0),(150,3,120),(-150,3,120)],'PanelPaint'); [m.box(a,b,0,5,c,d,'WoodBrown','flrtd') for a,b,c,d in ((-155,155,-5,0),(-155,155,120,125),(-155,-150,0,120),(150,155,0,120))]; m.box(-150,150,4,13,-7,-4,'WoodBrown','ftd')
@kit
def HangLamp(m): m.tube((0,0,0),(2,1,-62),.5,'Rubber',4); m.tube((0,0,0),(0,0,-4),5,'WoodWhite',8,3); m.tube((2,1,-62),(2,1,-80),5,'MetalPaint',10,21); m.tube((2,1,-80),(2,1,-63),20,'WoodWhite',10,4.4); m.tube((2,1,-66),(2,1,-79),4,'Cloth',7,2.5,caps=True)
@kit
def Wardrobe(m):
    m.box(-55,55,-28,26,8,192,'Planks','blrtd'); m.box(-52,52,-26,24,0,8,'WoodBrown','flr'); m.box(-58,58,-30,30,192,197,'WoodBrown'); m.quad([(-53,24,10),(53,24,10),(53,24,190),(-53,24,190)],'Black'); m.box(-53,-1,26,28.5,10,190,'Planks'); q=M(); q.box(0,51,0,2.5,10,190,'Planks'); m.addr(q,(53,26,0),180-34,0,0); [m.box(a,a+2,28.5,31,92,106,'Zinc') for a in (-7,)]; m.quad([(-20,25,14),(20,25,14),(14,10,40),(-16,10,40)],'Cloth')
@kit
def Dresser(m):
    m.box(-52,52,-22,20,6,84,'Planks','blrtd'); m.box(-54,54,-23,23,84,87,'WoodBrown'); [m.box(x-3,x+3,y-3,y+3,0,6,'WoodBrown','flrb') for x in (-48,48) for y in (-18,16)]
    for k,z in enumerate((8,34,60)):
        o=(0,0,13)[k]; m.box(-51,51,20,22+o,z,z+24,'Planks','flrtd'); [m.box(x-5,x+5,22+o,24.5+o,z+11,z+13,'Zinc') for x in (-24,24)]
    m.quad([(-40,34,82),(-4,34,82),(-4,20,86),(-40,20,86)],'Cloth')
@kit
def BookCase(m):
    m.box(-46,46,-16,-14,0,190,'Planks','fb'); [m.box(x-1.5,x+1.5,-16,16,0,190,'WoodBrown','flrb') for x in (-45,45)]; [m.box(-44,44,-15,15,z,z+2.5,'WoodBrown','ftd') for z in (6,44,82,120,158,187)]; r=R(93)
    for z in (8.5,46.5,84.5,122.5,160.5):
        x=-43
        while x<40:
            w=r.uniform(2.4,5.5); h=r.uniform(17,27)
            if r.random()<.72: m.obox((x+w/2,2,z+h/2),(w-.3,r.uniform(15,21),h),0,('PanelPaint','Tarp','Rust','Cloth','WoodBrown')[r.integers(5)],0,r.choice((0,0,0,9,-7)),'flrt')
            else: x+=r.uniform(3,16)
            x+=w
@kit
def Card(m): m.face([(-50,0,0),(50,0,0),(50,0,100),(-50,0,100)],[(0,0),(1,0),(1,1),(0,1)],'F')
if __name__=='__main__':
    import sys
    for n,f in list(KIT.items())[list(KIT).index('OpenWinA')-1:]: m=M(); f(m); v=np.array(m.v); print(n,m.tris(),v.min(0).round(),v.max(0).round())
# ---- the camp on the square, the lines in its paving
@kit
def Tent(m):
    """an army tent, 430 x 600, open at the front (+y)"""
    r=R(95); Y=[-300,-150,0,150,300]; top=[300,291,296,288,299]; eave=[(168+r.uniform(-7,5),170+r.uniform(-7,5)) for _ in Y]
    def both(p,part,n='Tarp'): m.quad(p,n,part); m.quad([(q[0],q[1],q[2]-.4) for q in (p[1],p[0],p[3],p[2])],n,part)
    for i in range(4):
        a,b=Y[i],Y[i+1]; u=(i%2*.5,0,i%2*.5+.5,1)
        both([(208,b,eave[i+1][1]),(208,a,eave[i][1]),(0,a,top[i]),(0,b,top[i+1])],u); both([(-208,a,eave[i][0]),(-208,b,eave[i+1][0]),(0,b,top[i+1]),(0,a,top[i])],u)
        both([(216,b,0),(216,a,0),(204,a,eave[i][1]+3),(204,b,eave[i+1][1]+3)],u); both([(-216,a,0),(-216,b,0),(-204,b,eave[i+1][0]+3),(-204,a,eave[i][0]+3)],u)
        both([(209,b,eave[i+1][1]-22),(209,a,eave[i][1]-22),(208,a,eave[i][1]),(208,b,eave[i+1][1])],(0,.0,1,.12)); both([(-209,a,eave[i][0]-22),(-209,b,eave[i+1][0]-22),(-208,b,eave[i+1][0]),(-208,a,eave[i][0])],(0,.0,1,.12))
    both([(214,-299,0),(-214,-299,0),(-204,-299,168),(204,-299,170)],None); [m.face(p,m.tuv('Tarp')[:3],'T') for p in ([(204,-299,170),(-204,-299,168),(0,-299,300)],[(-204,-298.6,168),(204,-298.6,170),(0,-298.6,300)])]
    both([(-214,299,0),(-96,312,0),(-62,300,206),(-204,299,168)],(0,0,.5,1)); m.face([(-204,299,168),(-62,300,206),(0,299,299)],m.tuv('Tarp')[:3],'T'); both([(150,318,0),(214,299,0),(204,299,170),(158,306,186)],(0,0,.35,1)); m.face([(158,306,186),(204,299,170),(0,299,299)],m.tuv('Tarp')[:3],'T')
    for y in (-296,0,294): m.box(-3,3,y-3,y+3,0,290,'WoodBrown','fblr')
    for y in Y[::2]:
        for s in (1,-1): m.tube((s*207,y,168),(s*318,y*1.06,2),.9,'Cloth',4); m.tube((s*316,y*1.06,-4),(s*322,y*1.06,16),1.8,'WoodBrown',5)
    m.obox((-120,-170,26),(74,190,6),0,'Cloth'); m.obox((120,-170,26),(74,190,6),0,'Cloth'); [m.box(x-38,x+38,y-2,y+2,0,24,'MetalPaint','fblr') for x in (-120,120) for y in (-256,-84)]; m.obox((-118,-238,34),(50,32,12),6,'Cloth'); m.obox((150,30,30),(60,90,60),8,'Planks'); m.obox((146,26,70),(44,44,20),30,'PanelPaint'); m.obox((-150,60,38),(56,110,76),-4,'Tarp')
@kit
def Band(m): m.face([(-250,-30,0),(250,-30,0),(250,30,0),(-250,30,0)],[(0,0)]*4,'W:CityGround')
@kit
def TreeGrate(m): m.box(-75,75,-75,75,-6,3,'ConcreteDark','t'); [m.box(a,b,c,d,-6,7,'Kerb','fblrt') for a,b,c,d in ((-80,80,-80,-68),(-80,80,68,80),(-80,-68,-68,68),(68,80,-68,68))]; m.face([(-66,-66,4),(66,-66,4),(66,66,4),(-66,66,4)],[(0,0)]*4,'W:CityGround')
@kit
def FieldLamp(m):
    for a in (90,210,330): c,n=np.cos(np.radians(a)),np.sin(np.radians(a)); m.tube((c*55,n*55,0),(0,0,120),1.6,'MetalPaint',6)
    m.tube((0,0,100),(0,0,246),2.2,'MetalPaint',6); m.box(-52,52,-3,3,244,250,'MetalPaint'); [(m.obox((s*32,8,262),(46,14,34),0,'Rubber',-12),m.quad([(s*32-21,16.5,249),(s*32+21,16.5,249),(s*32+21,10,278),(s*32-21,10,278)],'Glass0',None,'G')) for s in (1,-1)]
