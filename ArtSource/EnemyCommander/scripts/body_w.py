# body_w.py : where a point lies along her arm (shared by body.py and look.py)
import sys,os; sys.path.append(os.path.dirname(os.path.abspath(__file__))+'/..'); import numpy as np; from design import _B,un
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1)); B=lambda n:_B[n]
def armc(P,mode=None):       # along the sleeve (cm from the shoulder), angle round it (0 = inside of the elbow)
    s=np.where(P[:,0]>0,1.,-1.); q=P*np.stack([s,np.ones(len(P)),np.ones(len(P))],1); sh,el,wr=B('upperarm_l'),B('lowerarm_l'),B('hand_l'); u,f=un(el-sh),un(wr-el); L1,L2=np.linalg.norm(el-sh),np.linalg.norm(wr-el); t1=(q-sh)@u; t2=(q-el)@f; lower=((q-el)@un(u+f))>0 if mode is None else np.full(len(P),bool(mode)); l=np.where(lower,L1+t2,t1); c=np.where(lower[:,None],el+t2[:,None]*f,sh+t1[:,None]*u); d=q-c; ins=un(f-u*(f@u)); sd=np.cross(u,ins); i2=un(ins-f*(ins@f)); ax=np.where(lower[:,None],i2,ins); r=np.linalg.norm(d,axis=1); return l,np.arctan2((d*sd).sum(1),(d*ax).sum(1)),r,L1,L2,s
def armbis(P): q=P*np.stack([np.where(P[:,0]>0,1.,-1.),np.ones(len(P)),np.ones(len(P))],1); sh,el,wr=B('upperarm_l'),B('lowerarm_l'),B('hand_l'); return ss(-4.5,4.5,(q-el)@un(un(el-sh)+un(wr-el)))
def arm_w(P): l,a,r,L1,L2,s=armc(P); return ss(-1,7,l)*ss(12.,9.,r)
