# body3.py : one of Grifinik's soldiers, version 3: both hands on the sword, smooth helmet, black collar plates, no belt point (own design; Alex's helmet, armour and sword pictures as the direction). Slim plates, bascinet with two eye slits, mail, long sword. -Y forward, +X its left, cm.
import math,numpy as np
from scipy.interpolate import PchipInterpolator as PI
from sdf import *
J=dict(shoulder_l=(18.6,1,151.5),elbow_l=(30.5,9,125),wrist_l=(30.5,-8,103.5),shoulder_r=(-18.6,1,151.5),elbow_r=(-33,7,126),wrist_r=(-38,-14,106),hip_l=(8.8,0,97),knee_l=(12.5,-13,55),ankle_l=(13.5,-8,10),hip_r=(-8.8,0,97),knee_r=(-13.5,-1,54),ankle_r=(-15.5,11,10))
# ---- the mannequin's own standing pose (Blender space: -Y forward, +X its left), 5.5 % bigger; the game mesh is scaled back at the end
import json
K=1.055; _B={b['name']:np.array(b['world']['translation_cm'])*(1,-1,1)*K for b in json.load(open('/home/user/SecretofGrifinik/ArtSource/Reference/manny_ref_pose.json'))['bones']}
for s_ in 'lr':
    for a_,b_ in(('shoulder','upperarm'),('elbow','lowerarm'),('wrist','hand'),('hip','thigh'),('knee','calf'),('ankle','foot')): J[f'{a_}_{s_}']=tuple(_B[f'{b_}_{s_}'])
_u=lambda v:v/np.linalg.norm(v); HAND={}
for s_,k_ in(('l',1),('r',-1)):          # how the fist sits on the hand bone: g = the way the blade points (thumb side), fh = knuckles, bk = back of the hand
    f_=_u(_B['middle_01_'+s_]-_B['hand_'+s_]); t_=_B['index_01_'+s_]-_B['pinky_01_'+s_]; t_=_u(t_-(t_@f_)*f_); g_=_u(t_*math.cos(math.radians(14))+f_*math.sin(math.radians(14))); h_=_u(f_-(f_@g_)*g_); HAND[s_]=(g_,h_,np.cross(g_,h_)*k_)
    HAND['c_'+s_]=_B['hand_'+s_]+h_*6.6; HAND['curl_'+s_]=_u((lambda c:c-(c@f_)*f_)(_B['middle_03_'+s_]-_B['middle_01_'+s_]))
def vec(*a): return np.array(a,float)
P=lambda n:vec(*J[n]); F=(0,-1,0)
def X_(o,y,front):
    y=np.array(y,float); y/=np.linalg.norm(y); f=np.array(front,float); z=f-(f@y)*y; z/=np.linalg.norm(z); x=np.cross(y,z); X=np.eye(4); X[:3,0]=x; X[:3,1]=y; X[:3,2]=z; X[:3,3]=o; return X
def part(m,a,b,front,rows,k=.4,n=2.3,nf=None,tag=None,op=ADD):       # rows: t 0..1, front, back, half width, (centre). Gives back a function (t, angle) -> point on the plate; angle 90 = front, 0 = its left
    L=np.linalg.norm(b-a); X=X_(a,b-a,front); nf=nf or n; R=np.array([[r[0],r[1],-r[2],r[3],r[4] if len(r)>4 else 0] for r in rows],float)
    m.X=X; m.loft([(r[0]*L,r[1],r[2],r[3],r[4],nf,n) for r in R],k=k,tag=tag,op=op); m.X=None; I=PI(R[:,0],R[:,1:],axis=0)
    def s(t,an,off=0.):
        top,bot,hw,zc=I(min(max(t,0),1)); c,q=math.cos(math.radians(an)),math.sin(math.radians(an)); e=nf if q>0 else n
        x=(hw+off)*math.copysign(abs(c)**(2/e),c); z=zc+((top-zc+off)*abs(q)**(2/nf) if q>0 else -(zc-bot+off)*abs(q)**(2/n)); return X[:3,:3]@vec(x,t*L,z)+X[:3,3]
    return s
def line(m,s,pts,r=.34,st=7,op=SUB,tag='line',off=0.,k=.15,r1=None):      # a groove (or a ridge) along a plate
    T=np.linspace(0,1,(len(pts)-1)*st+1)*(len(pts)-1); q=np.array(pts,float); Q=[s(*[np.interp(t,range(len(q)),q[:,i]) for i in(0,1)],off) for t in T]; R=np.linspace(r,r1 or r,len(Q))
    for i in range(len(Q)-1): m.cone(Q[i],Q[i+1],R[i],R[i+1],k=k,op=op,tag=tag)
B_LO,B_HI=np.array([-66,-44,-1.]),np.array([66,34,172.])
def build_body():
    m=Model(); m.cur='under'; m.cone((0,1,104),(0,1,146),10,12.5,k=6); m.cone((0,1,148),(0,0,166),6.2,6.2,k=4)
    for s in('l','r'): m.cone(P('shoulder_'+s),P('elbow_'+s),4.7,3.9,k=4); m.cone(P('elbow_'+s),P('wrist_'+s),4.0,2.8,k=3); m.cone(P('hip_'+s)*.72+P('knee_'+s)*.28-vec(math.copysign(1.2,P('hip_'+s)[0]),0,0),P('knee_'+s),6.3,5.0,k=5); m.cone(P('hip_'+s)*(.62,1,1)+vec(0,0,-3),P('hip_'+s)*.72+P('knee_'+s)*.28-vec(math.copysign(1.2,P('hip_'+s)[0]),0,0),7.2,6.3,k=5); m.cone(P('knee_'+s),P('ankle_'+s),4.8,3.2,k=3)
    # ---- waist: bands that lie over each other, then the breast plate with a strong ridge
    m.cur='chest'; tr=[(0,10.2,9.2,14.0),(.12,9.4,8.8,12.7),(.30,10.8,9.4,13.9),(.52,13.8,11.2,17.2),(.72,13.7,11.7,18.0),(.88,10.6,10,14.6),(1,6.8,7.4,9)]; a,b=vec(0,1,97),vec(0,1,158); I=PI([r[0] for r in tr],[r[1:] for r in tr],axis=0); part(m,a,b,F,tr,n=2.25)
    for i in range(5):
        t0=.015+i*.082; f0=I(t0)+.35; f1=I(t0+.105)+1.25; s=part(m,a+(b-a)*(t0),a+(b-a)*(t0+.105),F,[(0,*f0),(1,*f1)],k=.25,n=2.25,nf=2.0)
    c0=.43; q=[(0,*(I(c0)+1.5))]+[((t-c0)/(1-c0),*(I(t)+1.25)) for t in(.52,.62,.72,.80,.88)]+[(1,*(I(1.)+.5))]; ch=part(m,a+(b-a)*c0,b,F,q,k=.3,n=2.25,nf=1.75)
    line(m,ch,[(.0,90),(.4,90),(.60,90)],r=.95,r1=.55,op=ADD,tag='ridge',k=1.6)
    for s in(1,-1):
        A=lambda d:90-s*d
        line(m,ch,[(.05,A(6)),(.16,A(22)),(.40,A(40)),(.66,A(50)),(.84,A(44))],r=.30,st=7); line(m,ch,[(.10,A(38)),(.28,A(58)),(.50,A(72))],r=.26,st=7,r1=.14); line(m,ch,[(.40,A(4)),(.56,A(20)),(.80,A(24))],r=.26,st=7,r1=.14); line(m,ch,[(.05,A(6)),(.02,A(30)),(.09,A(60))],r=.24,st=7,r1=.14)      # a few long swept lines, not ribs
        for i in range(3): line(m,ch,[(.04+i*.20,A(180-5)),(.14+i*.2,A(150)),(.30+i*.17,A(122))],r=.32,st=5)                                 # the same on the back
        line(m,ch,[(0,A(0)),(0,A(40)),(.0,A(88)),(.0,A(140)),(0,A(180))],r=.55,op=ADD,tag='rim',k=.3,off=.1)
        line(m,ch,[(.93,A(8)),(.80,A(34)),(.70,A(58)),(.60,A(80))],r=.55,op=ADD,tag='rim',k=.4)                                                # rolled edge at the arm
    # ---- hips: two bands and narrow pointed plates over the thighs, one behind
    m.cur='hip'
    for i in range(3): part(m,vec(0,1,98.5-i*4.4),vec(0,1,92.6-i*4.6),F,[(0,10.6+i*.9,9.6+i*.8,14.4+i*.9),(1,12.2+i*1.0,10.9+i*.9,16.0+i*.8)],k=.25,nf=2.0)
    bl=part(m,vec(0,1,96.6),vec(0,1,100.4),F,[(0,11.2,10.2,14.9),(1,10.9,9.9,14.6)],k=.3); pass
    for s,q in((1,'l'),(-1,'r')):
        h=P('hip_'+q); kn=P('knee_'+q); d=(kn-h)/np.linalg.norm(kn-h)
        for (ox,oy,fx,fy,L,w) in((4.0,-8.6,.55,-1,25,6.6),(9.2,1.5,1,.08,24,6.2),(3.6,9.4,.45,1,22,6.4)):
            o=h+d*3.5+vec(s*ox,oy,0); dd=d*.8+vec(s*.09*(ox>5),0,-.2)+vec(0,(.05 if fy>.5 else -.05),0); m.cur='tasset'; X=X_(o,dd,(s*fx,fy,0)); m.X=X; m.loft([(0,1.3,-1.6,w*.82,-.6),(L*.35,1.6,-1.3,w,-.6),(L*.68,1.2,-1.1,w*.74,-.5),(L*.9,.6,-.8,w*.30,-.3),(L,.1,-.5,.3,-.2)],k=.3,n=1.9); m.X=None
            pt=lambda x,y,z=1.35: X[:3,:3]@vec(x,y,z)+X[:3,3]
            for e in(1,-1): m.cone(pt(e*w*.62,2,.9),pt(e*w*.60,L*.5,1.0),.30,.30,k=.15,op=SUB,tag='line'); m.cone(pt(e*w*.60,L*.5,1.0),pt(0,L*.86,.75),.30,.2,k=.15,op=SUB,tag='line')
    # ---- arms: three small shoulder plates that end in a point, narrow plates below
    for s,q in((1,'l'),(-1,'r')):
        sh,el,wr=P('shoulder_'+q),P('elbow_'+q),P('wrist_'+q); u=(el-sh)/np.linalg.norm(el-sh); f=(wr-el)/np.linalg.norm(wr-el); out=vec(s,0,0); m.cur='arm'; up=-u+vec(s*.5,0,0)
        nn=vec(s*.62,-.05,1.0); nn/=np.linalg.norm(nn)
        for i,(d,rx,ry,rz) in enumerate(((0,8.4,9.6,5.0),(3.6,8.0,9.4,2.6),(7.2,7.2,8.5,2.3),(10.6,6.3,7.5,2.1))):      # thin plates that lie over each other like scales, each ends in a flat point
            up=nn*(1-.17*i)+vec(s*.55*i*.35,0,0); up/=np.linalg.norm(up); c=sh+u*d+vec(s*(1.2+.25*i),0,2.6-i*.5); m.ellax(c,(rx,ry,rz),(0,1,0),up=up,k=.2); dr=vec(s,0,0)-(vec(s,0,0)@up)*up; dr/=np.linalg.norm(dr)
            m.spike(c+dr*2.0-up*(.3 if i else -.4),dr+vec(0,0,.10 if i==0 else -.05),13.2-i*1.5,6.0-i*.6,1.5-.15*i,up=up,k=.6)
            if i==0:
                for e in(-1,1): m.cone(c+up*rz*.93+dr*1.0+vec(0,e*1.2,0),c+dr*11.2+up*.9+vec(0,e*.5,0),.34,.24,k=.15,op=SUB,tag='line'); m.cone(c+up*rz*.80+vec(0,e*4.6,0)-dr*2.5,c+dr*7.6+up*1.2+vec(0,e*3.9,0),.32,.24,k=.15,op=SUB,tag='line')
        g,fh,bk=HAND[q]; wn=np.cross(u,f); wn/=np.linalg.norm(wn); wn*=np.sign(wn@vec(s,0,.3)) or 1; ax=vec(s*.6,-.6,.5)
        s1=part(m,sh+u*12.5,el-u*1,ax,[(0,5.3,5.3,5.3),(.5,5.0,5.2,5.0),(1,4.6,4.8,4.6)],k=.3,n=2.1); line(m,s1,[(.25,90),(.95,90)],r=.3)
        for z_ in(35,145): line(m,s1,[(.25,z_),(.9,z_)],r=.26)
        m.ellax(el,(5.3,5.4,5.0),u,k=.5); m.ellax(el+wn*3.7,(.9,5.0,4.4),np.cross(wn,f),up=wn,k=.4) if False else m.ellax(el+wn*3.9,(4.6,4.8,.9),f,up=wn,k=.4); m.spike(el+(u-f)*2.6,(u-f),7.4,2.2,1.6,k=1.0)
        s2=part(m,el+f*3.2,wr-f*1.0,bk,[(0,5.0,4.9,5.0),(.14,4.9,4.8,5.1),(.5,4.3,4.3,4.6),(1,3.2,3.3,3.7)],k=.3,n=2.0)
        for z_ in(90,20,160): line(m,s2,[(.1,z_),(.62,z_)],r=.3,r1=.2)
        cu=part(m,wr-f*9.5,wr+f*1.0,bk,[(0,5.7,5.6,6.2),(.35,4.7,4.6,5.1),(1,3.6,3.6,4.1)],k=.3,n=2.0); m.spike(cu(.25,90)-bk*.8,-f+bk*.18,7.5,2.6,.9,up=bk,k=.7)      # cuff with one swept point
        # ---- the hand closes round the grip: thumb towards the guard, fingers round the front, back of the hand outside
        c_=HAND['c_'+q]; m.cur='hand'; fm=f+fh; fm/=np.linalg.norm(fm)
        m.ellax(wr+fm*3.6+bk*1.0,(2.2,4.7,4.2),fm,up=bk,k=1.6) if False else m.ellax(wr+fm*3.6+bk*.9,(4.2,4.7,2.2),fm,up=bk,k=1.6); m.ellax(wr+fm*3.8+bk*2.3,(4.0,4.1,1.1),fm,up=bk,k=.3)
        for i in range(4):
            o=c_+g*(2.95-i*1.95); a_=o-fh*.6+bk*2.5; b_=o+fh*2.3+bk*1.5; c__=o+fh*2.4-bk*1.4; d_=o-fh*.5-bk*2.3; r_=1-.05*(i==3)
            for p0,p1,r0 in((a_,b_,1.13),(b_,c__,1.07),(c__,d_,1.0)): m.cone(p0,p1,r0*r_,r0*.97*r_,k=.3)
        t0=wr+fm*2.6+g*2.4-bk*1.0; t1=c_+g*4.0-fh*1.6-bk*2.2; t2=c_+g*2.3+fh*1.6-bk*3.0; m.cone(t0,t1,1.5,1.2,k=.9); m.cone(t1,t2,1.12,.98,k=.4)
    # ---- legs
    for s,q in((1,'l'),(-1,'r')):
        h,kn,an=P('hip_'+q),P('knee_'+q),P('ankle_'+q); u=(kn-h)/np.linalg.norm(kn-h); f=(an-kn)/np.linalg.norm(an-kn); m.cur='leg'; fr=vec(s*.12,-1,0)
        t1=part(m,h+u*6,kn-u*2.2,fr,[(0,8.1,7.8,7.7),(.35,7.9,7.5,7.5),(.8,6.5,6.0,6.1),(1,6.4,5.6,5.9)],k=.3,n=2.1,nf=1.9); line(m,t1,[(.45,90),(.95,90)],r=.3)
        for z_ in(45,135): line(m,t1,[(.4,z_),(.8,z_*.8+18),(.97,90+(z_-90)*.6)],r=.3)
        m.ellax(kn+vec(0,-1.4,0),(5.9,6.3,6.6),(0,-1,0),k=.4); m.spike(kn+vec(0,-5.2,-1),vec(0,-.32,1),10.5,3.6,1.7,up=(0,-1,0),k=.8); m.ellax(kn+vec(s*5.0,.4,0),(.9,5.0,5.0),(0,1,0),k=.4)
        for i in(-1,1): part(m,kn+u*(i*4.6-1.8)+vec(0,-.5,0),kn+u*(i*4.6+1.9)+vec(0,-.5,0),fr,[(0,6.7,5.3,6.2),(1,6.5,5.3,6.1)],k=.25)
        t2=part(m,kn+f*5,an+f*1.5,fr,[(0,5.7,5.6,5.5),(.28,5.5,7.2,6.1),(.62,4.6,5.3,4.8),(1,3.9,4.1,4.1)],k=.3,n=2.1,nf=1.7); line(m,t2,[(.04,90),(.96,90)],r=.7,op=ADD,tag='ridge',k=1.2)
        for z_ in(52,128): line(m,t2,[(.06,z_),(.5,z_+(90-z_)*.25),(.9,90+(z_-90)*.35)],r=.3,r1=.2)
        for z_ in(-35,215): line(m,t2,[(.10,z_),(.6,z_)],r=.28,r1=.18)
        m.cur='foot'; hl=an+vec(0,4.2,-4); m.X=X_(hl,vec(s*1.6,-23,-.6),(0,0,1)); m.loft([(-2,4.8,-5.6,3.1,0,2.2,4),(3,7.6,-5.8,3.9,0,2.2,4),(10,5.0,-5.8,4.4,0,2.0,4),(18,2.0,-5.6,4.4,0,1.9,4),(25,-1.2,-5.3,2.7,-2,1.9,4),(31.5,-4.2,-5.2,.3,-4.7,1.9,3)],k=.4)
        for i in range(5): m.loft([(7+i*3.6,6.5-i*1.15,-3,4.7-i*.16,0,2.0,3),(10+i*3.6,5.2-i*1.15,-3,4.8-i*.2,0,2.0,3)],k=.2)
        m.X=None
    # ---- neck: smooth plates that lie over each other, a collar on the chest and shoulders
    m.cur='collar'
    for z0,z1,b0,b1 in((159.5,170,(6.4,8.4,7.0),(5.6,7.6,6.4)),(155.6,161.6,(7.5,9.4,8.4),(6.5,8.6,7.2)),(151.6,157.6,(9.6,11.0,11.0),(7.6,9.8,8.8))): part(m,vec(0,.6,z0),vec(0,.6,z1),F,[(0,*b0),(1,*b1)],k=.25,n=2.1)
    cl=part(m,vec(0,.8,145.5),vec(0,.6,154.6),F,[(0,14.6,13.6,19.2),(.35,13.6,13.2,17.4),(.7,11.2,12.2,13.8),(1,9.0,11.0,10.6)],k=.3,n=2.15,nf=1.9)
    line(m,cl,[(.02,90+a) for a in(0,45,90,135,180,225,270,315,360)],r=.45,op=ADD,tag='rim',k=.3)
    for s in(1,-1): line(m,cl,[(.22,90-s*8),(.22,90-s*40),(.24,90-s*80)],r=.28,r1=.16); line(m,cl,[(.24,90-s*172),(.24,90-s*140),(.26,90-s*104)],r=.28,r1=.16)
    return m
# ================ helmet: pointed skull, a visor with a sharp middle, two long eye slits, many small dark holes, mail down to the shoulders
H_LO,H_HI=np.array([-14,-17,152.]),np.array([14,17,203.]); SK=[(0,-2.0,11.6,8.6),(.10,1.0,11.2,8.7),(.24,7.5,11.4,9.7),(.44,10.3,11.8,10.4),(.60,9.9,11.7,9.9),(.74,8.0,10.6,8.2),(.85,5.2,8.8,5.7,-.8),(.94,1.8,6.4,3.0,-2.0),(1,-2.4,4.2,.6,-3.2)]
SA,SB=vec(0,.2,162),vec(0,.2,192.5)
def build_helm():
    m=Model(); m.cur='helmet'; sk=part(m,SA,SB,F,SK,k=.5,n=2.1)
    # one smooth face plate that runs down to a sharp chin; nothing stands out in the middle
    vz=part(m,vec(0,-.6,159.6),vec(0,-.4,186.5),F,[(0,9.9,-7.8,.6,8.7),(.076,11.0,-3.0,3.1,4.6),(.185,12.2,.4,6.2),(.32,12.9,1.6,8.7),(.464,12.9,2.0,10.3),(.607,12.2,2.0,10.9),(.74,10.7,2.0,10.3),(.84,8.6,2.0,8.7),(.92,5.2,2.0,5.6),(1,1.0,1.0,1.0)],k=.7,n=2.2,nf=1.95)
    EYE=lambda d:.574+.066*(d/80)**1.2                                                                                                             # the slit rises to the sides
    for s in(1,-1):
        A=lambda d:90-s*d
        line(m,vz,[(EYE(d),A(d)) for d in(0,18,36,52)],r=.50,st=9,op=SUB,tag='open',k=.10,r1=.78); line(m,vz,[(EYE(52),A(52)),(EYE(67),A(67))],r=.78,st=9,op=SUB,tag='open',k=.10,r1=.22)
        line(m,vz,[(.35,A(90)),(.52,A(91)),(.66,A(92))],r=.22,st=8,op=SUB,tag='seam',k=.12)
        line(m,vz,[(.02,A(4)),(.05,A(20)),(.09,A(38)),(.15,A(54)),(.22,A(66))],r=.36,st=9,op=ADD,tag='lip',k=.35,r1=.2)
        for i in range(4):       # small dark holes on the cheeks, the middle stays clean
            for j in range(4):
                if j>3-max(0,i-1): continue
                m.ell(vz(.425-i*.060-.008*(j%2),A(27+j*10.5+i*2)),(.42,.42,.42),k=.08,op=SUB,tag='hole')
        line(m,sk,[(.10,A(118)),(.30,A(122)),(.55,A(112)),(.72,A(96))],r=.20,op=SUB,tag='seam',k=.12)
    return m
# ---- crest: one row of feathers along the middle of the skull, from the forehead to the neck
C_LO,C_HI=np.array([-5,-24,168.]),np.array([5,32,217.])
def build_crest():
    m=Model(); sk=part(Model(),SA,SB,F,SK,n=2.1); pr=[sk(t,90) for t in np.linspace(.74,1,30)]+[sk(t,-90) for t in np.linspace(1,.42,50)]; pr=np.array(pr); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pr,axis=0),axis=1))]; at=lambda q:np.array([np.interp(q,s,pr[:,i]) for i in range(3)])
    m.cur='crest'; Q=[at(q) for q in np.linspace(0,s[-1],50)]
    for a,b in zip(Q,Q[1:]): m.cone(a,b,.95,.95,k=.3)
    rng=np.random.default_rng(3); N_=40; C=vec(0,2.5,173.5)
    for i,q in enumerate(np.linspace(.5,s[-1]-.4,N_)):
        t=i/(N_-1); b=at(q); d=b-C; d/=np.linalg.norm(d); d=d+vec((-1)**i*.05+rng.uniform(-.015,.015),.42+.25*t,-.05-.45*t); d/=np.linalg.norm(d); L=.86*(5.0+8.0*math.sin(math.pi*min(1,.14+t*.86))**.8)*(1+.05*rng.uniform(-1,1)); m.ellax(b+d*L*.5,(.95,L*.55,.42),d,up=(1,0,0),k=.12); m.cone(b,b+d*L*.98,.32,.22,k=.2)
    return m
# ================ sword, standing on its own: grip round the origin, blade towards +Y (local), flat side = local Z
S_LO,S_HI=np.array([-15,-27,-3.]),np.array([15,111,3.])
def build_sword():
    m=Model(); m.cur='blade'; m.loft([(9,.62,-.62,2.75,0),(30,.58,-.58,2.65,0),(70,.52,-.52,2.40,0),(95,.46,-.46,2.05,0),(103,.36,-.36,1.35,0),(108,.10,-.10,.12,0)],k=.1,n=1.45)
    for z in(1,-1):
        for x in(.62,-.62): m.cone((x,9,z*.78),(x*.75,82,z*.70),.42,.34,k=.12,op=SUB,tag='line')
    m.cur='guard'; m.loft([(4.6,1.5,-1.5,2.2,0),(8,1.55,-1.55,2.6,0),(12,1.25,-1.25,2.5,0),(16,.9,-.9,1.2,0),(18,.6,-.6,.2,0)],k=.2,n=2.6)            # the small shield where blade and guard meet
    for s in(1,-1):
        a=vec(s*1.8,6.6,0); b=vec(s*13.4,8.4,0); L=np.linalg.norm(b-a); m.cone(a,b,.62,.55,k=.2)
        ax=(b-a)/L; e1=vec(0,0,1); e2=np.cross(ax,e1)
        for ph in(0,math.pi):
            q=[a+ax*t*L+(e1*math.cos(ph+t*13)+e2*math.sin(ph+t*13))*.52 for t in np.linspace(0,1,30)]
            for u,v in zip(q,q[1:]): m.cone(u,v,.50,.48,k=.12)
        m.ellax(b,(1.05,1.5,1.05),ax,k=.2)
    m.cur='grip'; m.cone((0,-19.5,0),(0,5,0),1.05,1.35,k=.2)
    for i in range(16): m.ellax((0,-18.2+i*1.05,0),(1.38,.36,1.38),(0,1,0),k=.15)
    for y in(-1.0,-2.0,4.4): m.ellax((0,y,0),(1.75,.5,1.75),(0,1,0),k=.15)
    m.cur='pommel'; m.loft([(-26,.7,-.7,.8,0),(-25,1.4,-1.4,1.6,0),(-23,1.6,-1.6,1.9,0),(-20.8,1.0,-1.0,1.15,0),(-19.4,1.25,-1.25,1.35,0)],k=.2,n=2.3)
    return m
