# cpoke.py [low.npz] : where the shirt comes through the coat, pose by pose (cm)
import bpy,numpy as np,sys,os,pickle; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import posing; from mathutils.bvhtree import BVHTree; from mathutils import Vector
COAT=(0,1,2,13,14,17)
def normals(v,F): fn=np.cross(v[F[:,1]]-v[F[:,0]],v[F[:,2]]-v[F[:,0]]); N=np.zeros_like(v); [np.add.at(N,F[:,i],fn) for i in range(3)]; return N/(np.linalg.norm(N,axis=1)[:,None]+1e-9)
def poses(NB):
    o={'rest':posing.deltas('rest'),'MM_Idle':posing.deltas('kade')}
    for k in('walk1','walk2','calm'):
        Rq=pickle.load(open('../work/'+k+'.pkl','rb')); DL={}
        for b,(r_,p0,p1) in Rq.items(): M=np.eye(4); M[:3,:3]=r_; M[:3,3]=p1-r_@p0; S_=np.diag([1,-1,1,1.]); DL[b]=S_@M@S_
        for q in NB: DL.setdefault(q,DL.get(posing.PAR.get(q),np.eye(4)))
        o[k]=DL
    return o
def run(z,show=True):
    V=z['v'].astype(float); F=z['f']; p=z['p']; W=z['w'].astype(float); NB=[str(q) for q in z['bones']]; cf=F[np.isin(p[F[:,0]],COAT)]; sh=np.where(np.isin(p,(5,11,16))&(V[:,2]>110))[0]; used=np.zeros(len(V),bool); used[F]=1; sh=sh[used[sh]]; res={}
    def cast(v,N,d): T=BVHTree.FromPolygons(v.tolist(),cf.tolist()); return np.array([(T.ray_cast(Vector(v[i]),Vector(d*N[i]),7.)[3] or 99.) for i in sh])
    N0=normals(V,F); out0=cast(V,N0,1); cov=out0<7
    for k,DL in poses(NB).items():
        v=posing.lbs(V,posing.blend(W,NB,DL)); N=normals(v,F); out=cast(v,N,1); inn=cast(v,N,-1); bad=cov&(out>6.9)&(inn<5); res[k]=(sh[bad],inn[bad],v)
        if show and bad.any(): q=V[sh[bad]]; print(f'{k:8} {bad.sum():4} of {cov.sum()} shirt corners outside the coat, up to {inn[bad].max():.1f} cm, left {(q[:,0]>0).sum()}, right {(q[:,0]<0).sum()}, rest x {np.abs(q[:,0]).min():.0f}..{np.abs(q[:,0]).max():.0f} y {q[:,1].min():.0f}..{q[:,1].max():.0f} z {q[:,2].min():.0f}..{q[:,2].max():.0f}')
        elif show: print(f'{k:8} clean')
    return sh[cov],out0[cov],res
if __name__=='__main__': run(np.load(sys.argv[1] if len(sys.argv)>1 else 'game/work/low.npz'))
