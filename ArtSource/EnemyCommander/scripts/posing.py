# numpy skinning with the game's pose files (same maths as look.py)
import json,math,numpy as np,os
HERE=os.path.dirname(os.path.abspath(__file__))
def q2m(q):
    x,y,z,w=np.array(q)/np.linalg.norm(q); return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def m4(t,q): M=np.eye(4); M[:3,:3]=q2m(q); M[:3,3]=t; return M
REF=json.load(open('/home/user/SecretofGrifinik/ArtSource/Reference/manny_ref_pose.json'))['bones']; RB={b['name']:b for b in REF}; SG=np.diag([1,-1,1,1.])
PAR={b['name']:b.get('parent') for b in REF}
def deltas(pose='kade'):
    P=json.load(open(HERE+'/pose_kade.json'))['bones']; D={}
    if pose=='rest': return {n:np.eye(4) for n in RB}
    for n,b in RB.items():
        if n in P: D[n]=SG@(m4(P[n][:3],P[n][3:])@np.linalg.inv(m4(b['world']['translation_cm'],b['world']['rotation_quat_xyzw'])))@SG
        else: D[n]=D.get(PAR.get(n),np.eye(4))
    kids={}
    for n,p in PAR.items(): kids.setdefault(p,[]).append(n)
    def sub(n): r=[n]; [r.extend(sub(k)) for k in kids.get(n,[])]; return r
    def rot(n,ax,deg):
        h=np.r_[SG[:3,:3]@np.array(RB[n]['world']['translation_cm']),1]; c=(D[n]@h)[:3]; a=math.radians(deg); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]],float); R=np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K; M=np.eye(4); M[:3,:3]=R; M[:3,3]=c-R@c
        for k in sub(n): D[k]=M@D[k]
    X,Y=(1,0,0),(0,1,0)
    if pose=='step': rot('thigh_l',X,-28); rot('calf_l',X,12); rot('thigh_r',X,26); rot('calf_r',X,22)
    if pose=='wide': rot('thigh_l',Y,-13); rot('thigh_r',Y,13); rot('thigh_l',X,-14); rot('calf_l',X,20); rot('thigh_r',X,8); rot('calf_r',X,14)
    return D
def blend(W,names,D): return np.einsum('vb,bij->vij',np.asarray(W,float),np.stack([D[n] for n in names]))
def lbs(v,M): return np.einsum('vij,vj->vi',M[:,:3,:3],v)+M[:,:3,3]
def unlbs(v,M): return np.linalg.solve(M[:,:3,:3],(v-M[:,:3,3])[...,None])[...,0]
