# how the guard on the deck takes your pistol: his left hand over the slide, from the front -> added to grips.pkl as "over_slide"
import bpy,sys,os,pickle,numpy as np
S='/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad'; sys.path.insert(0,S+'/fp'); os.chdir(S+'/fp')
from hands import *
z=np.load('SM_Pistol_Guard.npz'); tree=bvh(z['v'],z['t']); out=pickle.load(open(S+'/an/grips.pkl','rb'))
G=Body('Squad'); L=Hand(G,'l'); L.place(np.array([-1.,0,0]),np.array([0,.10,-1.]),np.array([4.3,.2,1.9])); print('slid',L.slide(tree))
for k in('index','middle','ring','pinky'): print(k,L.close(k,tree))
print('thumb',L.aim('thumb',np.array([6.5,-1.9,-1.0]),tree)); out['over_slide']={'R':L.R.copy(),'p':L.p.copy(),'F':{k:m[:3,:3].copy() for k,m in L.mats().items()}}; print(np.round(L.p,1))
pickle.dump(out,open(S+'/an/grips.pkl','wb'))
