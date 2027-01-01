# cfix.py : after clow.py and the textures: the shirt stays under the coat on the shoulders (moves with it, lies deeper, and is left out where
# it still came through), and the coat's neck opening closes around the collar. Same UVs, so the textures stay. low_before_shoulder.npz -> low.npz
import bpy,numpy as np; import cpoke; from cpoke import *; from scipy.spatial import cKDTree
z=dict(np.load('game/work/low_before_shoulder.npz')); V=z['v'].astype(float); F=z['f']; p=z['p']; W=z['w'].astype(float); NB=[str(q) for q in z['bones']]; ss=lambda a,b,t:(lambda u:u*u*(3-2*u))(np.clip((t-a)/(b-a),0,1))
print('before'); cov,out,res=cpoke.run(z); N=normals(V,F); used=np.zeros(len(V),bool); used[F]=1; sh=np.where(np.isin(p,(5,11,16))&(V[:,2]>104)&used)[0]; free=np.setdiff1d(sh,cov); d=cKDTree(V[free]).query(V[cov])[0]; c=ss(0,3.2,d)
co=np.where(np.isin(p,(0,1))&used)[0]; wc=W[co][cKDTree(V[co]).query(V[cov],k=4)[1]].mean(1); ax=np.abs(V[cov,0]); g=(.85*ss(30,20,ax)*c)[:,None]; W[cov]=(1-g)*W[cov]+g*wc; V[cov]-=N[cov]*(1.3*c)[:,None]
# the coat's neck opening: its edge was jagged and stood half a centimetre off the collar (red lining showed). Now a smooth line, hidden in the collar
fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); fn/=np.linalg.norm(fn,axis=1)[:,None]+1e-9; C0=np.array([0,.5]); CT=BVHTree.FromPolygons(V.tolist(),F[p[F[:,0]]==2].tolist())
from collections import defaultdict; idx=np.unique(np.round(V*50).astype(int),axis=0,return_inverse=True)[1].ravel(); pos=np.zeros((idx.max()+1,3)); pos[idx]=V; E=defaultdict(list)
for f in np.where(p[F[:,0]]==0)[0]:
    a_,b_,c_=idx[F[f]]
    for e in((a_,b_),(b_,c_),(c_,a_)): E[tuple(sorted(e))].append(f)
ang=lambda P:np.arctan2(P[...,0]-C0[0],P[...,1]-C0[1]); rad=lambda P:np.hypot(P[...,0]-C0[0],P[...,1]-C0[1]); rim=set()
for e,fs in E.items():
    m=(pos[e[0]]+pos[e[1]])/2
    if m[2]>150 and rad(m)<12 and -np.radians(139.5)<ang(m)<np.radians(133) and (abs(ang(m))<np.radians(128) or m[2]>153.3) and (len(fs)==1 or fn[fs[0]]@fn[fs[1]]<.2): rim|=set(e)
RP=pos[np.array(sorted(rim))]; RP=RP[rad(RP)<11.6]; ra,rz,rr=ang(RP),RP[:,2],rad(RP); gs=np.radians(np.linspace(-140,134,138)); K=np.exp(-.5*((gs[:,None]-ra)/np.radians(7))**2); gz=(K*rz).sum(1)/K.sum(1); gr=(K*rr).sum(1)/K.sum(1)
def outer(a,zc): d=Vector((-np.sin(a),-np.cos(a),0)); q=CT.ray_cast(Vector((C0[0]+25*np.sin(a),C0[1]+25*np.cos(a),zc)),d,20.); return rad(np.array(q[0])) if q[0] else np.nan
go=np.array([outer(a,zc) for a,zc in zip(gs,gz)]); ok=np.isfinite(go); go=np.interp(gs,gs[ok],go[ok]); print('edge stood off the collar %.2f..%.2f cm, jagged by up to %.2f cm'%((gr-go).min(),(gr-go).max(),np.abs(np.interp(ra,gs,gz)-rz).max()))
co=np.where(np.isin(p,(0,14,17))&used&(V[:,2]>145)&(rad(V)<16)&(ang(V)<np.radians(140))&(ang(V)>-np.radians(152)))[0]; a=ang(V[co]); q=cKDTree(RP).query(V[co])[1]; d=np.linalg.norm(V[co]-RP[q],axis=1); t=ss(3.2,.35,d)*np.where(a<0,ss(np.radians(-152),np.radians(-140),a),ss(np.radians(140),np.radians(126),a))
dz=np.interp(RP[q,0]*0+ang(RP[q]),gs,gz)-RP[q,2]; dr=np.interp(a,gs,go)-.38-rad(RP[q]); u=np.stack([np.sin(a),np.cos(a)],1); V[co,:2]+=u*(dr*t)[:,None]; V[co,2]+=dz*t; EV=np.zeros(len(V)); EV[co]=ss(4.,1.5,d)*np.where(a<0,ss(np.radians(-152),np.radians(-140),a),ss(np.radians(140),np.radians(126),a))
# the collar's foot moves with the coat, only its top follows the neck
k=np.where((p==2)&used)[0]; nk=[i for i,b in enumerate(NB) if b in('neck_01','neck_02','head')]; s4=NB.index('spine_04'); h=V[k,2]-np.interp(ang(V[k]),gs,gz); m=ss(.5,5.5,h); mv=W[np.ix_(k,nk)]*(1-m)[:,None]; W[np.ix_(k,nk)]-=mv; W[k,s4]+=mv.sum(1)
k4=np.argsort(-W,1)[:,4:]; np.put_along_axis(W,k4,0,1); W/=W.sum(1,keepdims=True); z['v'],z['w']=V.astype(z['v'].dtype),W.astype(np.float32); print('moved'); _,_,res=cpoke.run(z)
bad=np.unique(np.concatenate([r[0] for r in res.values()])); cset=np.zeros(len(V),bool); cset[cov[c>.15]]=1; near=np.zeros(len(V),bool)
if len(bad): near[cov]=cKDTree(V[bad]).query(V[cov])[0]<1.8
rm=(near&cset)[F].all(1); keep=~rm; print('left out',rm.sum(),'triangles of the shirt under the coat'); z['f'],z['r'],z['uv']=F[keep],z['r'][keep],z['uv'][keep]; np.savez('game/work/low.npz',**z); print('after'); cpoke.run(z)
np.savez('game/work/mv.npz',v=np.load('game/work/low_before_shoulder.npz')['v'],t=EV)
