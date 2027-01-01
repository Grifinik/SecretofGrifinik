# weights from the mannequin's skin, as in finish1
import numpy as np,pickle,os
from scipy.spatial import cKDTree
from npx import *
HERE=os.path.dirname(os.path.abspath(__file__)); B=pickle.load(open(HERE+'/w/base.pkl','rb')); NB=B['gn']; GI={n:i for i,n in enumerate(NB)}; BW=B['W']/np.maximum(B['W'].sum(1,keepdims=True),1e-6); KD=cKDTree(B['v'])
def sw(co,k=8):
    d,j=KD.query(co,k=k); w=1/np.maximum(d,.05)**2; W=(BW[j]*w[...,None]).sum(1)/w.sum(1)[:,None]; return W
def only(co,**kw):
    W=np.zeros((len(co),len(NB)))
    for n,w in kw.items(): W[:,GI[n]]=w
    return W
def smooth(W,e,it): return blur(W,e,len(W),it,.5)
def skirt(co,W,zt=88.0,side=0):
    """hanging coat: hips -> thighs, left half to the left leg, right half to the right one; below the vent the halves part sharply"""
    x,y,z=co.T; t=ss(103,80,z); w=6.5; x=x+side*w*ss(zt,zt-24,z)*(y>0); wl=np.where(y>0,ss(-1,1,x/w),ss(-7,7,x)); k=.78+.14*ss(5,-4,y); S=np.zeros_like(W); S[:,GI['pelvis']]=1-k*t; S[:,GI['thigh_twist_01_l']]=k*t*wl; S[:,GI['thigh_twist_01_r']]=k*t*(1-wl); s=ss(97,108,z)[:,None]; return W*s+S*(1-s)
def top4(W):
    i=np.argsort(-W,1)[:,:4]; Z=np.zeros_like(W); np.put_along_axis(Z,i,np.take_along_axis(W,i,1),1); Z[Z<.01]=0; return Z/Z.sum(1,keepdims=True)
