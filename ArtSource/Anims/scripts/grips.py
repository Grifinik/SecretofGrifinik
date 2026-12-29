# how the hands hold the guard's pistol: made with the hand poser of the first-person weapons -> grips.pkl
# for every grasp: where the wrist is and how the hand and the fingers are turned, in the pistol's space (x muzzle, y left, z up)
import bpy,sys,os,pickle,numpy as np
S='/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad'; sys.path.insert(0,S+'/fp'); os.chdir(S+'/fp')
from hands import *
z=np.load('SM_Pistol_Guard.npz'); tree=bvh(z['v'],z['t']); out={}
def keep(n,H): out[n]={'R':H.R.copy(),'p':H.p.copy(),'F':{k:m[:3,:3].copy() for k,m in H.mats().items()}}; print(n,np.round(H.p,1),{k:[round(float(q)) for q in v] for k,v in H.ang.items()})
y=np.array([0,1.,0])
def grip(body,name,loose=0):
    b=Body(body); R=Hand(b,'r'); g=unit((-.37,0,-.93)); p=np.array([.93,0,-.37]); a=np.radians(4); nr=np.sin(a)*p+np.cos(a)*y; R.place(g,nr,np.array([-6.7,0,-5.3])-nr*2.4-p*.6); R.slide(tree)
    for k in('middle','ring','pinky'): R.close(k,tree)
    R.ang['index']=(4,22,12); R.aim('thumb',np.array([-.5,2.9,-2.2]),tree); keep(name,R); return b
b=grip('Scientist','r_grip')
# the guard holds it in his left hand
G=Body('Squad'); L=Hand(G,'l'); g=unit((-.37,0,-.93)); p=np.array([.93,0,-.37]); a=np.radians(4); nl=np.sin(a)*p-np.cos(a)*y; L.place(g,nl,np.array([-6.7,0,-5.3])-nl*2.4-p*.6); L.slide(tree)
for k in('middle','ring','pinky'): L.close(k,tree)
L.ang['index']=(6,30,16); L.aim('thumb',np.array([-.5,-2.9,-2.2]),tree); keep('guard',L); shut=dict(L.ang); th=L.thumb0.copy()
for k,v in dict(index=(-6,10,8),middle=(2,16,12),ring=(6,18,14),pinky=(4,16,12),thumb=(0,10,8)).items(): L.ang[k]=v
L.thumb0=rot(L.F[:,2],np.radians(18)); keep('guard_open',L)
# your left hand closes over the right one
b=Body('Scientist'); R=Hand(b,'r'); g=unit((-.37,0,-.93)); nr=np.sin(a)*p+np.cos(a)*y; R.place(g,nr,np.array([-6.7,0,-5.3])-nr*2.4-p*.6); R.slide(tree)
for k in('middle','ring','pinky'): R.close(k,tree)
R.ang['index']=(4,22,12); R.aim('thumb',np.array([-.5,2.9,-2.2]),tree)
rid=np.unique(np.concatenate([R.own[k] for k in R.own]+[R.palm])); F=np.load('Scientist_tri.npy'); kp=np.zeros(len(b.v),bool); kp[rid]=1; tri=F[kp[F].all(1)]; mp=-np.ones(len(b.v),int); mp[rid]=np.arange(len(rid)); tree2=bvh(np.r_[z['v'],R.skin(rid)],np.r_[z['t'],mp[tri]+len(z['v'])])
L=Hand(b,'l'); a=np.radians(12); g2=unit((-.10,0,-1)); p2=np.array([.995,0,-.10]); nl=np.sin(a)*p2-np.cos(a)*y; L.place(g2,nl,np.array([-5.6,0,-8.5])-nl*3.); L.slide(tree2,start=8.)
for k in('index','middle','ring','pinky'): L.close(k,tree2)
L.aim('thumb',np.array([1.5,2.6,-3.6]),tree2); keep('l_support',L)
pickle.dump(out,open(S+'/an/grips.pkl','wb'))
