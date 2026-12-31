# ropepose.py : the soldier hangs on the rope, both hands over the head, feet crossed on the rope -> work/rope.pkl (in the enemy folder)
import sys,os,pickle,numpy as np; os.chdir(os.path.dirname(os.path.abspath(__file__))+'/..'); sys.path.insert(0,os.getcwd()); from posing import *
R={k:(np.array(v[0],float),np.array(v[1],float),np.array(v[2],float)) for k,v in pickle.load(open('work/calm.pkl','rb')).items()}; par=SK.parent if hasattr(SK,'parent') else SK.par
kids={}; [kids.setdefault(par[b],[]).append(b) for b in SK.order if par.get(b)]
def chain(b): o=[b]; [o.extend(chain(k)) for k in kids.get(b,[])]; return o
def turn(b,D,J): 
    for k in chain(b):
        if k in R: r,p0,p1=R[k]; R[k]=(D@r,p0,J+D@(p1-J))
def arcrot(a,b):
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); v=np.cross(a,b); c=a@b; K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c+1e-9)
P=lambda b:R[b][2].copy()
def ik(u,l,h,T,pole):
    S,E,W=P(u),P(l),P(h); a,b=np.linalg.norm(E-S),np.linalg.norm(W-E); d=T-S; D=min(np.linalg.norm(d),.985*(a+b)); d/=np.linalg.norm(d); x=(a*a-b*b+D*D)/(2*D); q=pole-d*(pole@d); q/=np.linalg.norm(q); E2=S+d*x+q*np.sqrt(max(a*a-x*x,0)); turn(u,arcrot(E-S,E2-S),S); E=P(l); W=P(h); turn(l,arcrot(W-E,S+d*D-E),E)
v=lambda *a:np.array(a,float); rx,ry=5.,27.        # the rope in front of him
print({b:P(b).round(1).tolist() for b in('pelvis','head','upperarm_r','hand_r','foot_r','clavicle_r')}); hz=P('head')[2]
for s,k in(('r',-1),('l',1)): c=P('clavicle_'+s); turn('clavicle_'+s,arcrot(v(k,0,0),v(k*.9,.12,.42)),c)
ik('upperarm_r','lowerarm_r','hand_r',v(rx-3,ry-2,hz+29),v(-1,.1,-.5)); ik('upperarm_l','lowerarm_l','hand_l',v(rx+3,ry-2,hz+9),v(1,.1,-.6))
for s,k in(('r',-1),('l',1)): W=P('hand_'+s); f=R['hand_'+s][0]; pass
pz=P('pelvis')[2]; ik('thigh_r','calf_r','foot_r',v(rx-6,ry-16,pz-74),v(-.35,1,.2)); ik('thigh_l','calf_l','foot_l',v(rx+5,ry-10,pz-66),v(.35,1,.2))
for s in 'rl': J=P('foot_'+s); a=np.radians(-28); turn('foot_'+s,np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]),J)
c=P('neck_01'); a=np.radians(20); turn('neck_01',np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]),c)
print({b:P(b).round(1).tolist() for b in('hand_r','hand_l','foot_r','foot_l')}); pickle.dump(R,open('work/rope.pkl','wb'))
