# body.py : the tentacle monster of Mission 3 (own design) as primitives. -Y = forward, +X = its left, cm. About 3.2 m tall.
import math,numpy as np
from sdf import *
J=dict(pelvis=(0,24,170),spine_01=(0,27,190),spine_02=(0,24,213),spine_03=(0,14,237),spine_04=(0,-2,259),neck_01=(0,-22,277),neck_02=(0,-45,290),neck_03=(0,-68,299),head=(0,-88,303),head_end=(0,-154,284),
 tail_01=(0,44,162),tail_02=(0,74,144),tail_03=(0,110,118),tail_04=(0,150,89),tail_05=(0,193,64),tail_06=(0,238,46),tail_07=(0,284,37),tail_end=(0,330,42))
JL=dict(clavicle=(12,-14,264),upperarm=(38,-10,263),lowerarm=(66,20,203),hand=(66,-30,146),hand_end=(66,-44,124),
 thigh=(19,24,168),calf=(31,-24,112),foot=(29,40,50),toe=(32,-2,8),toe_end=(33,-24,4))
for k,(x,y,z) in JL.items(): J[k+'_l']=(x,y,z); J[k+'_r']=(-x,y,z)
def vec(*a): return np.array(a,float)
def spline(P,n):   # Catmull-Rom through the points, even steps
    from scipy.interpolate import CubicSpline
    P=np.array(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1)**.5)]; c=CubicSpline(d,P,bc_type='natural'); t=np.linspace(0,d[-1],400); q=c(t); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; u=np.interp(np.linspace(0,L[-1],n),L,t); return c(u),L[-1]
# tentacles: name, base radius, control points for the left side (the right ones differ a little: nothing alive is a mirror)
TENT=[
 ('A',10.5,[(17,16,262),(27,44,284),(52,60,322),(92,40,350),(118,-14,344),(124,-66,308),(112,-112,268),(98,-160,240),(96,-208,232),(108,-250,248),(112,-276,280),(98,-284,306)]),
 ('B',9.5,[(20,22,246),(38,54,256),(78,78,272),(130,72,276),(172,38,252),(188,-4,214),(182,-36,178),(164,-48,158)]),
 ('C',9.0,[(17,28,228),(32,64,226),(62,100,212),(108,122,170),(146,118,116),(170,92,62),(186,44,24),(192,-14,8.5),(186,-78,7),(168,-130,6),(148,-160,10),(142,-178,24)]),
 ('D',7.5,[(12,34,210),(20,72,200),(38,112,172),(60,138,126),(72,146,76),(78,138,34),(86,112,10),(98,82,5.5),(104,54,6)])]
TR=dict(A=[(-17,16,262),(-29,44,286),(-50,66,328),(-80,62,366),(-108,22,376),(-122,-28,356),(-116,-66,326),(-98,-84,306)],
 B=[(-20,22,246),(-40,52,252),(-84,72,256),(-136,60,238),(-178,24,206),(-206,-30,170),(-218,-90,136),(-208,-146,116),(-182,-184,120),(-164,-190,144)],
 C=[(-17,28,228),(-33,66,230),(-68,98,224),(-112,106,194),(-140,86,148),(-138,50,108),(-120,20,90),(-100,8,96)],
 D=[(-12,34,210),(-22,74,196),(-44,112,160),(-60,130,116),(-68,130,80),(-76,120,52)])
TN=64; LONG={'A_l','C_l','B_r'}; CUT={'D_r'}   # three reach much further than the others, one lost its end in a fight
def tent_curves():
    out={}
    for n,r,P in TENT:
        for s in('l','r'):
            q,L=spline(P if s=='l' else TR[n],TN); u=np.linspace(0,1,TN); rr=r*(1.18*np.exp(-u*9)*.55+(1-u)**.72*.93+.075)*(1 if s=='l' else .96)*(1.10 if n+'_'+s in LONG else 1); rr=np.maximum(rr,3.3*(1+.18*np.exp(-((u-.95)/.05)**2))) if n+'_'+s in CUT else rr; out[n+'_'+s]=(q,rr,L)
    return out
HR=-13.   # pitch of the head
def headX():
    h=vec(*J['head']); R=rotm(rx=-HR)if False else rotm(rx=HR*-1); X=np.eye(4); X[:3,:3]=R; X[:3,3]=h; return X
# head in its own frame: y=0 at the neck joint, -y forward.  rows: y,top,bot,halfwidth,zc
SKULL=[(20,9,-12,9,-2),(8,14.5,-16.5,13.4,-1),(-6,19,-19.5,16.4,0),(-20,20.6,-21,17.2,-.5),(-33,19.4,-21.6,16.6,-1),(-45,16.4,-21.4,15.2,-2),(-54,12.8,-20.6,12.4,-3.4),(-64,9.6,-19.4,10.8,-4.4),(-71,6.8,-17.4,9.6,-5),(-77,2.8,-14,7.4,-5.4),(-81,-2.2,-9,3.4,-5.6)]
CLAWS=[]; MOUTH=[]
def build(tent=True):
    CLAWS.clear(); m=Model(); c=m.cone; e=m.ell; ex=m.ellax; rng=np.random.default_rng(31)
    P=lambda n:vec(*J[n])
    # ---- trunk: thin waist, deep narrow rib cage, hump of muscle where the tentacles grow
    m.cur='trunk'
    ex((0,21,171),(20,15,14),(0,.1,1),k=8); c((0,27,176),(0,22,214),13.5,14.5,k=10); c((0,24,205),(0,6,248),15,21,k=12)
    ex((0,2,240),(26,33,19.5),(0,-.52,1),up=(0,1,.3),k=12)                # rib cage
    ex((0,-6,258),(33,17,19),(0,-.5,1),up=(0,1,.3),k=12)                  # shoulders
    for s in(1,-1):
        v=lambda x,y,z:vec(s*x,y,z)
        c(v(15,20,226),v(17,8,262),12.5,14,k=12); c(v(13,29,192),v(16,24,226),7.5,10,k=10)       # back muscles, tentacle roots
        c(v(8,-25,238),v(23,-20,259),9.5,12,k=12); ex(v(12,-23,264),(15,9,8),(s*.5,0,.1),k=12)                                                    # breast
        ex(v(13,8,205),(8,24,11),(s*-.12,-.12,1),k=9)                                               # flank
        ex(v(18,20,162),(11,17,13),(s*.3,-.3,-1),k=9)                                               # hip bone
        c(v(10,8,182),v(19,11,176),3.6,5,k=5)                                                      # edge of the pelvis
        c(v(20,-24,264),v(39,-13,268),4.0,5.2,k=6)                                                 # collar bone
        c(v(20,-6,270),v(10,-34,283),9.5,8,k=10)                                                   # trapezius
        for i in range(9):                                                                         # ribs under tight skin
            t=i/8; zc=258-i*7.4; yb=13+t*13; yf=-32+t*24-(i>6)*-6; w=25.5-1.0*i-(i>5)*(i-5)*1.6
            q=[vec(s*w*math.sin(a),(yb+yf)/2+(yb-yf)/2*math.cos(a)*1.02,zc+5-12*(a/math.pi)) for a in np.linspace(.35,2.75,9)]
            for a,b in zip(q[:-1],q[1:]): c(a,b,2.9,2.9,k=2.8)
    c((0,-20,216),(0,-33,250),5.5,5,k=8)                                                          # breast bone
    c((0,-2,180),(0,-14,212),10,8.5,k=11)                                                         # sunken belly
    e((0,-16,196),(11,9,13),(0,0,0),k=9,op=SUB)
    # ---- neck: long, sinewy
    NK=[(0,-6,262),(0,-24,279),(0,-46,291),(0,-68,299),(0,-90,302)]; rr=[17,13.5,11.2,10.6,11.5]
    for a,b,r1,r2 in zip(NK[:-1],NK[1:],rr[:-1],rr[1:]): c(a,b,r1,r2,k=9)
    for s in(1,-1):
        v=lambda x,y,z:vec(s*x,y,z); c(v(13,-26,268),v(6.5,-62,286),4.4,3.4,k=5); c(v(6.5,-62,286),v(9,-88,294),3.4,4,k=5); c(v(9,-22,287),v(8,-84,309),5,4.6,k=6)
    c((0,-34,268),(0,-80,287),4.2,3.6,k=5)                                                        # wind pipe
    # ---- tail
    T=[P('tail_0%d'%i) for i in range(1,8)]+[P('tail_end')]; q,_=spline([(0,18,172)]+T,46); u=np.linspace(0,1,46); r=14.8*(1-u)**.95+1.1
    for i in range(45): c(q[i],q[i+1],r[i],r[i+1],k=5,tag='tail')
    # ---- vertebrae: a ridge of blunt plates from the head to the tail
    RID=[(0,-78,313.5),(0,-52,303),(0,-28,291.5),(0,-4,279.5),(0,17,262),(0,33,236),(0,40.5,212),(0,41,190),(0,42,178)]+[tuple(q[i]+vec(0,.45,.9)*r[i]*.98) for i in range(11,45,4)]
    rq,L=spline(RID,70); 
    for i in range(69):
        t=i/69; d=rq[i+1]-rq[i]; d/=np.linalg.norm(d); up=np.cross(vec(1,0,0),d); up=up if up@vec(0,.5,.8)>0 else -up; big=(1.75*math.exp(-((t-.33)/.17)**2)+.70)*(1-.72*max(0,(t-.45)/.55))
        ex(rq[i],(2.7*big+.6,3.4*big+.8,3.0*big+.7),d,up=up,k=2.4,tag='ridge')
        if i%2==0: m.spike(rq[i]+up*1.0*big,up*.95+d*.75,(10.5*big+1.2)*(.36 if i in(14,20,22,30) else 1),1.9*big+.4,3.2*big+.5,up=vec(1,0,0),k=1.6,tag='ridge')
    # ---- arms: too long, three fingers and a thumb
    for s in(1,-1):
        L='l' if s>0 else 'r'; v=lambda x,y,z:vec(s*x,y,z); m.cur='arm_'+L
        ex(v(41.5,-9,262),(13.8,20.5,15),(s*.62,.35,-1),k=9); c(v(39,-10,262),v(66,20,203),11.2,7.4,k=8)
        ex(v(51,10,232),(9.0,22,9.8),(s*.42,.55,-1),k=6); ex(v(53.5,-5,230),(8.0,19,8.8),(s*.42,.35,-1),k=6)
        c(v(66,21,203),v(67,28,208),5,3.6,k=3)                                                     # elbow
        c(v(66,18,202),v(66,-30,147),9.0,5.6,k=6); ex(v(69.5,6,188),(6.6,21,9.2),(s*-.05,-.85,-1),k=5); ex(v(63,4,187),(6.2,20,8.6),(s*.05,-.85,-1),k=5); c(v(68,20,200),v(69,-29,148),3.8,3.0,k=2.4)
        ex(v(66,-34,138),(7.4,12.5,4.8),(0,-.5,-1),up=(0,-1,.4),k=5)
        # fingers: base, knuckle, tip, claw
        for n,dx,sp,l1,l2,cl,r0 in(('index',-5.6,-.24,19,17,13,2.7),('middle',.2,.02,22,19,15,2.9),('ring',5.8,.27,19.5,17,13,2.7)):
            b=v(66+dx,-41,128); d1=vec(s*sp,-.62,-1); d1/=np.linalg.norm(d1); k1=b+d1*l1; d2=vec(s*sp*.4,.12,-1); d2/=np.linalg.norm(d2); k2=k1+d2*l2; d3=vec(s*sp*.1,.55,-1); d3/=np.linalg.norm(d3)
            c(v(66+dx*.4,-34,138),b,r0*1.1,r0*1.12,k=3.4); e(b,(r0*1.25,)*3,k=2); c(b,k1,r0,r0*.82,k=1.8); e(k1,(r0*1.06,)*3,k=1.6); c(k1,k2,r0*.84,r0*.66,k=1.5); CLAWS.append((L,n,k2-d2*1.2,d3,cl,r0*.72)); c(k2-d2*2,k2+d3*cl*.4,r0*.7,r0*.5,k=1); c(k2+d3*cl*.3,k2+d3*cl*.75+vec(0,1.2,0),r0*.55,r0*.33,k=.8,tag='claw'); c(k2+d3*cl*.7+vec(0,1.1,0),k2+d3*cl*1.12+vec(0,3.4,0),r0*.34,.18,k=.6,tag='claw')
        b=v(60,-30,140); k1=b+vec(s*-.5,-.5,-.85)*14; k2=k1+vec(s*-.12,-.25,-1)*10; c(v(64,-32,142),b,3,2.9,k=3); c(b,k1,2.7,2.3,k=1.8); e(k1,(2.6,)*3,k=1.5); c(k1,k2,2.2,1.7,k=1.4); c(k2,k2+vec(0,.9,-6),1.5,.95,k=.8,tag='claw'); c(k2+vec(0,.9,-6),k2+vec(0,3.2,-11),.95,.18,k=.6,tag='claw')
    # ---- legs: like a big running lizard, standing on its toes
    for s in(1,-1):
        L='l' if s>0 else 'r'; v=lambda x,y,z:vec(s*x,y,z); m.cur='leg_'+L
        c(v(19.5,24,166),v(31,-22,114),15.2,9.4,k=9); ex(v(25,-10,143),(11.2,31,13.2),(s*.22,-.9,-1),k=8); ex(v(33,2,141),(7.0,27,10.5),(s*.10,-.85,-1),k=5.5)   # thigh: front and outer muscle
        c(v(23,29,154),v(27.5,15,128),11.5,9.8,k=8); c(v(27.5,15,128),v(30.5,-7,103),9.8,6.6,k=8); ex(v(19,31,163),(12.5,15,16),(s*.25,-.2,-1),k=9); c(v(25.5,26,136),v(27,0,98),5.6,3.8,k=5)   # back of the thigh, buttock, tendon behind the knee
        ex(v(36,-17,123),(4.2,11,6.2),(s*-.12,-.5,-1),k=4); ex(v(25.5,-20,122),(4.4,9.5,6.0),(s*.2,-.5,-1),k=4)                                            # two drops of muscle above the knee
        ex(v(31.5,-28,112.5),(7.2,8.6,6.4),(0,-.3,-1),k=4)                                              # knee cap
        c(v(31,-21,111),v(29,39,52),10.4,7.0,k=6); ex(v(35.2,4,92),(7.8,27,12.0),(s*-.05,1.0,-1),k=6); ex(v(27,6,90),(7.4,28,11.6),(s*.05,1.0,-1),k=6); c(v(30.5,-27,105),v(29,29,52),4.8,3.4,k=3.2)   # calf: two bellies, high up; the shin
        c(v(29,40,51),v(29,49,57),6.2,4.6,k=3); c(v(29.5,27,78),v(29,47,56),4.2,3.8,k=4)             # hock + tendon
        c(v(29,40,49),v(32,2,11),7.8,7.9,k=5); ex(v(30.3,24,32),(7.6,20,8.8),(s*.06,-1,-1),k=5); c(v(29.5,44,45),v(32,10,9),3.4,3.8,k=3); c(v(30.6,30,45),v(32,-2,15),2.6,2.4,k=2.4)
        ex(v(32,-2,9.2),(11.0,12,6.8),(0,-1,-.2),k=5)
        for n,dx,sp,l1,l2,cl,r0 in(('t1',-6.2,-.42,13,9,9.5,4.1),('t2',0,.02,17,11,11.5,4.5),('t3',6.4,.44,13.5,9,9.5,4.1)):
            b=v(32+dx,-8,7.2); d=vec(s*sp,-1,0); d/=np.linalg.norm(d); k1=b+d*l1+vec(0,0,-.4); k2=k1+d*l2+vec(0,0,-2.6); c(v(32+dx*.4,0,8),b,r0*1.1,r0*1.08,k=3.4); c(b,k1,r0,r0*.9,k=2); e(k1+vec(0,0,.6),(r0*1.05,)*3,k=1.6); c(k1,k2,r0*.88,r0*.72,k=1.6)
            c(k2+vec(0,0,.6),k2+d*cl*.5+vec(0,0,.4),r0*.66,r0*.46,k=1,tag='claw'); c(k2+d*cl*.45+vec(0,0,.4),k2+d*cl+vec(0,0,-2.6),r0*.47,.2,k=.6,tag='claw')
        c(v(30,16,20),v(26,22,14),2.6,1.9,k=2.4); c(v(26,22,14),v(24.6,26,9),1.6,.3,k=.8,tag='claw')            # dew claw
    # ---- head: a long lizard skull; where the mouth should be there is only skin
    m.X=headX(); m.cur='head'; m.loft(SKULL,k=9,n=2.3)
    for s in(1,-1):
        v=lambda x,y,z:(s*x,y,z)
        c(v(6,-6,20.5),v(12.6,-34,14.6),5,4.6,k=6); c(v(12.6,-32,14.6),v(14.6,-43,10.2),4.8,3.0,k=4); c(v(14.6,-43,10.2),v(8.6,-54,8.2),2.9,2.0,k=4); c(v(8.6,-54,8.2),v(5.4,-72,4.8),2.2,1.7,k=5)     # brow running into a ridge on the snout
        c(v(17.0,-26,1.5),v(14.2,-48,-4.6),4.8,3.4,k=6); c(v(14.2,-48,-4.6),v(9.4,-68,-5.2),3.2,2.4,k=5)       # cheek bone
        e(v(16.4,-14,-9),(5.6,13,12),(0,0,0),k=7); c(v(15.6,-12,-18.6),v(10.0,-58,-17.4),3.6,2.4,k=8)            # jaw muscle and jaw bone under the skin
        ex(v(15.4,-48,3.0),(6.6,6.0,4.3),(s*.74,-.67,0),k=2.6,op=SUB)                                             # eye socket
        e(v(17.2,-22,1),(3.4,9,6),(0,0,0),k=6,op=SUB)                                                           # temple
        for i,(y,z,L,w) in enumerate(((2,17,20,3.6),(6,9.5,16,3.0),(9,1,12,2.4))):                                # three blunt bone plates lying back from the skull
            x=(8.6,13.2,14.2)[i]; m.spike(v(x,y-8,z-1),v(.24+.12*i,1,.20-.16*i),(L+8)*(.5 if s<0 and i==0 else 1),w*1.25,w*.62,up=v(.5+.3*i,0,.8-.3*i),k=4.5,tag='horn')
        for i in range(2): c(v(3.4+i*1.6,-76.6+i*2.6,2.0+i*1.7),v(4.6+i*1.8,-72.6+i*2.6,3.6+i*1.7),.62,.5,k=.9,op=SUB,tag='nostril')  # two slits
        # where a mouth would be: one closed sheet of skin, sunk between cheek bone and jaw, pulled tight in upright cords
        ex(v(18.4,-44,-11.0),(3.0,21,6.6),(s*.16,1,.02),k=8,op=SUB,tag='mouth')
        q=[vec(s*x,y,-11.4) for x,y in((15.9,-27),(15.3,-36),(14.2,-46),(12.6,-57),(10.4,-66),(7.8,-73),(4.2,-77.5),(1.2,-79.4))]
        MOUTH[:]=[q] if s>0 else MOUTH+[q]
    m.cur='eye'
    for s in(1,-1): e((s*11.6,-44.6,2.9),(4.2,4.2,4.0),k=.2)
    m.cur='head'
    for s in(1,-1):
        v=lambda x,y,z:vec(s*x,y,z); c(v(17.4,-39,5.6),v(14.6,-47.6,7.2),1.9,1.7,k=1.6); c(v(14.6,-47.6,7.2),v(10.2,-52.4,3.6),1.7,1.2,k=1.4)      # upper lid, angry slant
        c(v(17.2,-39,2.6),v(14.8,-46.6,-1.2),1.7,1.5,k=1.6); c(v(14.8,-46.6,-1.2),v(10.2,-52.4,1.2),1.5,1.1,k=1.4)
    m.X=None
    # ---- tentacles
    if tent:
        for n,(q,r,L) in tent_curves().items():
            m.cur='ten_'+n
            for i in range(TN-1): c(q[i],q[i+1],r[i],r[i+1],k=(9*math.exp(-i/3.5)+1.2))
            c(q[0]*.7+vec(0,6,q[0][2]*.3-1),q[1],r[0]*1.35,r[1]*1.12,k=9)
    return m
LO=np.array([-234,-300,-4.]); HI=np.array([208,342,392.])
