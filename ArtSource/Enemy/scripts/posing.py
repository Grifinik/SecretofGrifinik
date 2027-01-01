# posing.py : bone transforms of a pose, weights of the new pieces, bending both meshes
import sys,numpy as np; S='/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad'; from wts import *; from design import _B; sys.path[:0]=[S+'/an']; from rig import SK,qr,qm,qi,load_pose; import rig
M_=np.array([1,-1,1.])
def rm(q): x,y,z_,w=q; return np.array([[1-2*(y*y+z_*z_),2*(x*y-z_*w),2*(x*z_+y*w)],[2*(x*y+z_*w),1-2*(x*x+z_*z_),2*(y*z_-x*w)],[2*(x*z_-y*w),2*(y*z_+x*w),1-2*(x*x+y*y)]])
def bones(pos,rot): return {b:(rm(rot[b])@rm(SK.W[b][0]).T,SK.W[b][1],np.asarray(pos[b],float)) for b in SK.order}
def pose_file(f): l,p,w=load_pose(f'/mnt/project-files/realistic/scripts_v2/{f}.json'); return bones({b:w[b][1] for b in w},{b:w[b][0] for b in w})
def pose_calm():
    import step; w=step.GUARD; return bones({b:np.array(w[b][4:]) for b in w},{b:rig.qn(np.array(w[b][:4])) for b in w}) if all(b in w for b in SK.order) else None
def skin(v,W,names,R):
    o=np.zeros_like(v); q=v*M_
    for i,b in enumerate(names):
        if b in R and W[:,i].max()>0: r,p0,p1=R[b]; o+=W[:,i:i+1]*((q-p0)@r.T+p1)
    return o*M_
skin_base=lambda v,W,names,R:skin(v,W,names,R)
def weights_new(V,p,g):
    names=list(_B); ix={n:i for i,n in enumerate(names)}; W=np.zeros((len(V),len(names))); z=V[:,2]
    def put(m,d):
        for b,w in d.items(): W[np.where(m)[0],ix[b]]+=np.broadcast_to(w,(m.sum(),))
    UP=[(120,'spine_03'),(127,'spine_04'),(143,'spine_05')]
    m=p==0; put(m,{'head':1.}); m=p==1; zz=V[m]; put(m,mix({'spine_05':1.},{'head':1.},ss(152,159.5,zz[:,2])*(zz[:,1]<2)))
    m=p==2; put(m,hats(z[m],[(151,'spine_05'),(157,'neck_01'),(162,'neck_02'),(167,'head')])); m=(p==3)&((g=='chest')|(g=='collar')|((g=='belt')&(z>104.5))); put(m,hats(z[m],UP)); m=(p==3)&(g=='tank'); put(m,{'spine_04':.5,'spine_05':.5}); m=(p==3)&(g=='belt')&(z<=104.5); put(m,{'pelvis':1.})
    for sd,k in(('l',1),('r',-1)):
        S_=V[:,0]*k>0; m=S_&(p==3)&(g=='arm'); U,L,t,tu=arm(V[m],sd); d=mix(U,L,ss(.3,.7,t)); put(m,mix(d,{'clavicle_'+sd:1.},.45*(1-ss(.20,.50,tu)))); m=S_&(p==3)&(g=='leg'); put(m,{'calf_'+sd:.4,'calf_twist_02_'+sd:.6})
    m=(p==3)&(g=='guard'); put(m,{'spine_05':1.})
    for sd,k in(('l',1),('r',-1)): put((V[:,0]*k>0)&(p==3)&(g=='thigh'),{'thigh_'+sd:.6,'thigh_twist_02_'+sd:.4})
    m=p==4; x=V[m][:,0]; zz=z[m]; t=.80*ss(100,66,zz); l=ss(-7,7,x); 
    b_=(V[m][:,1]<-14)&(np.abs(x)<10.6)&bool(__import__('os').environ.get('ELITE')); t=np.where(b_,.75*t,t); l=np.where(b_,.5+.018*x,l); put(m,{'pelvis':1-t,'thigh_l':t*l,'thigh_r':t*(1-l)}); return W,names
def skin_new(V,p,g,z,R): W,names=weights_new(V,p,g); assert abs(W.sum(1)-1).max()<.02; return skin(V,W,names,R)
RH=((-17.71,8.46,139.81),(0.0414,-0.1712,0.6348,-0.7523)); GUN=(-15.2,22.5,148.3)
def gun_at(R):      # points of the rifle mesh (muzzle +X, Blender file) -> the place in his hand (Blender space)
    r,p0,p1=R['hand_r']; Rh=r@rm(SK.W['hand_r'][0]); R0=rm(rig.qn(np.array(RH[1]))); A=np.array([[0,-1,0],[1,0,0],[0,0,1.]])        # muzzle to +Y (his front)
    return lambda q:((((q*M_)@A.T+np.array(GUN)-np.array(RH[0]))@R0)@Rh.T+p1)*M_
