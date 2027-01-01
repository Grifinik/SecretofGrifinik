# sold.py : one long move of Grifinik's soldier for the school: the three cuts, he stays low while the pieces fall, stands up, turns to his right, looks at you, nods, dissolves -> anims2.pkl
import sys,os; S=os.environ['MONSTER_WORK']; os.chdir(S+'/knight/game'); sys.path.insert(0,'.')
import soldier as so; from soldier import *; import pickle
so.CH.append('turn'); old_ready=so.ready; DUR=8.6
def rz(a,v): a=math.radians(a); v=A(v,float); return A([v[0]*math.cos(a)-v[1]*math.sin(a),v[0]*math.sin(a)+v[1]*math.cos(a),v[2]])   # a>0: from his left (+X) towards the front (+Y) = turns to his right
def ready(P):       # the whole body turned about the place he stands on
    P=old_ready(P); t=float(np.ravel(P.get('turn',0))[0])
    if abs(t)<1e-6: return P
    for c in('pel','grip','grip_g','s','e','hand_l','hand_r','fdir_l','fdir_r','palm_l','palm_r','elb_l','elb_r','knee_l','knee_r','foot_l','foot_r'): P[c]=rz(t,P[c])
    P['sw']=tuple(rz(t,x) for x in P['sw']); P['pel_r']=A(P['pel_r'],float)+A([0,0,t])
    for q in 'lr': P['foot_r_'+q]=A(P['foot_r_'+q],float)+A([0,0,t])
    return P
so.ready=ready
# the keys of the three cuts, taken out of soldier.cuts
K={}; p_=so.play; so.play=lambda keys,*a,**k:K.setdefault('k',keys); so.cuts(); so.play=p_; keys=[(t,dict(k,turn=A([0.]))) for t,k in K['k'] if t<=2.3]; F3=keys[-1][1]; f0=float(np.ravel(F3['fwd'])[0])
def at(k,**q): return dict(so.K_(k,**q),turn=A([float(np.ravel(q.get('turn',k.get('turn',0)))[0])]))
H=at(F3,pel=(0,177,73.5),grip=(1,210,76.5)); H2=at(H,pel=(0,177.5,74.2),grip=(1,210,77.2),spine=(-25,0,4))
G=dict(so.GUARD); Y=f0
R1=at(H2,pel=(0,Y+2,83),pel_r=(-6,0,2),spine=(-10,0,-2),head=(-10,0,0),grip=(-6,Y+33,90),s=(.02,.88,-.12),e=(0,-.12,-.88),clav_l=(1,8),clav_r=(1,6),elb_l=(.95,-.15,-.75),elb_r=(-.95,-.3,-.6),lx=12,ly=Y+2,lz=7,lh=8,lo=8,rx=-12,ry=Y-12,ro=24,rz=0,rh=14,fwd=Y)
L2=at(R1,pel=(0,Y-5,92.5),pel_r=(-1,0,4),spine=(1,0,-1),grip=(-24,Y+14,90),s=(-.16,.84,-.50),e=(0,-.50,-.84),free=1.,clav_l=(0,0),clav_r=(0,0),head=(-4,0,0),elb_l=(.6,-1,0),elb_r=(-.5,-1,0),ly=Y-7,lz=0,lh=0,lx=10.5,lo=6,rx=-11.5,ry=Y-13,ro=20,rh=0,rz=0)
def mid(a,b,w=.5): return {c:A(a[c],float)*(1-w)+A(b[c],float)*w for c in a}
T=34.; L3=at(L2,grip=(-26,Y+8,87),s=(-.13,.74,-.66),e=(0,-.66,-.74),spine=(2,0,2),head=(-1,0,8))
TA=dict(mid(L3,L3),rz=A([6.]),rh=A([10.]),turn=A([T*.45])); TB=dict(mid(L3,L3),lz=A([5.]),lh=A([8.]),turn=A([T*.85])); TC_=at(L3,spine=(2,0,9),head=(-1,-2,38),turn=T)
L4=at(TC_,head=(-1,-2,42)); L5=at(L4,head=(-10,-2,43),spine=(1,0,9)); L6=at(L4,spine=(4,0,6),head=(3,-1,30),pel=(0,Y-5.5,93.3))
keys+=[(2.85,H),(3.75,H2),(4.25,R1),(4.85,L2),(5.0,L3),(5.25,TA),(5.5,TB),(5.75,TC_),(6.05,L4),(6.35,L5),(6.7,L4),(7.3,L6),(DUR,L6)]
def sub(t,P): P=dict(P); P['grip']=P['grip']-A([0,float(np.ravel(P['fwd'])[0]),0]); return P
if __name__=='__main__':
    r=so.play(keys,DUR,extra=sub,anchor='start'); old=pickle.load(open('work/anims.pkl','rb'))['A_GrifSoldier_Cuts']; d=max(float(np.linalg.norm(a['pos'][b]-c['pos'][b])) for a,c in zip(r[:68],old[:68]) for b in('hand_r','hand_l','head','foot_l')); far={}
    for f in r:
        for e_,x in f['far']: far[e_]=max(far.get(e_,0),float(x))
    print(len(r),'frames; furthest from the old cuts',round(d,2),'cm; too far',far,'wrist',{q:max((f['wrist'][q][0],round(f['t'],2)) for f in r) for q in 'lr'},'turn',{q:max((abs(f['wrist'][q][1]),round(f['t'],2)) for f in r) for q in 'lr'},'step',{b:round(float(max(np.linalg.norm(a['pos'][b]-c['pos'][b]) for a,c in zip(r,r[1:]))),1) for b in('hand_r','hand_l','calf_l','calf_r')})
    low=min((f['sword'][0]+f['sword'][1]*103)[2]*1.055 for f in r); print('lowest point of the blade',round(low,1),'cm'); pickle.dump({'A_GrifSoldier_Rescue':r},open(S+'/rescue/anims2.pkl','wb'))
