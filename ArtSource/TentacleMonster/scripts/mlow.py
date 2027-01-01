# mlow.py [body triangles] : light mesh: body made lighter, tentacles as clean tubes that lie on the detailed surface -> work/low.npz
import sys,time; t0=time.time(); import bpy,xatlas; from mrig import *; from scipy.spatial import cKDTree; from mathutils.bvhtree import BVHTree; from mathutils import Vector
tick=lambda s:print(f'[{time.time()-t0:5.1f}] {s}',flush=True); NB_=int(sys.argv[1]) if len(sys.argv)>1 else 44000; z=np.load('work/b3.npz'); v,f=z['v'].astype(float),z['f']; h=np.load('work/H2.npz')['v'].astype(float); CUT0=40.   # the tube starts 40 cm along the tentacle
D_=rawdist(v); td=D_[:,7:]; tn=np.argmin(td,1); allb=D_[:,:7].min(1); arc=np.zeros(len(v))
for i,k in enumerate(TC): o=np.where((tn==i)&(td[:,i]<allb))[0]; arc[o]=poly_arc(v[o],TC[k][0])[0]
own=np.where(td.min(1)<allb,tn,-1); tick('parts'); drop=(own>=0)&(arc>CUT0+6); keep=~drop[f].any(1); fb=f[keep]; u,i=np.unique(fb,return_inverse=True); fb=i.reshape(-1,3); vb=v[u]; print('body part',len(fb))
bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data
def mk(name,v,f):
    me=D.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index',np.asarray(f,np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,len(f)*3,3,dtype=np.int32)); me.update(calc_edges=True); o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
o=mk('b',vb,fb); vg=o.vertex_groups.new(name='w'); x,y,zz=vb.T; pw=D_[u]; hd=pw[:,2]<pw[:,0]; imp=.30+.5*hd*(y<-86)+.45*(zz<146)*(np.abs(x)>50)*(y<-14)*(zz>80)+.35*(zz<22)*(y<30)+.15*(zz>200)*(y<0)-.12*(y>70); imp=np.clip(1-imp,0,1); q=(imp*10).round().astype(int)
for k in range(11):
    ix=np.where(q==k)[0]
    if len(ix): vg.add(ix.tolist(),max(k/10,.02),'REPLACE')
bpy.context.view_layer.objects.active=o; md=o.modifiers.new('d','DECIMATE'); md.ratio=NB_/len(fb); md.vertex_group='w'; md.vertex_group_factor=1.2; md.use_collapse_triangulate=True; ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); ev.calc_loop_triangles(); lv=np.empty(len(ev.vertices)*3,np.float32); ev.vertices.foreach_get('co',lv); lv=lv.reshape(-1,3).astype(float); lf=np.empty(len(ev.loop_triangles)*3,np.int32); ev.loop_triangles.foreach_get('vertices',lf); lf=lf.reshape(-1,3); tick(f'body {len(lv)} corners {len(lf)} triangles')
W,fr=weights(lv); W=smooth(W,lf,fr); parts=[(lv,lf,W,np.zeros(len(lf),int))]; tick('body weights')
for i,k in enumerate(TC):
    q,r,L=TC[k]; a=TA[k][0]; s=np.where(own==i)[0]; mark=np.zeros(len(v),bool); mark[s]=1; ft=f[mark[f].all(1)]; uu,jj=np.unique(ft,return_inverse=True); T=BVHTree.FromPolygons(v[uu].tolist(),jj.reshape(-1,3).tolist()); ns=14 if k in LONG else 12
    A=[CUT0]
    while A[-1]<a[-1]-2.: A.append(A[-1]+max(1.6,min(6.2,1.05*np.interp(A[-1],a,r)*(1 if A[-1]>60 else .8))))
    A=[t for t in A if t<a[-1]-1.2]+[a[-1]-.4]; C=np.stack([np.interp(A,a,q[:,c]) for c in range(3)],1)
    from scipy.interpolate import CubicSpline
    cs=CubicSpline(a,q); C=cs(A); Tn=cs(A,1); Tn/=np.linalg.norm(Tn,axis=1)[:,None]; e=np.cross(Tn[0],[0,0,1.]); e/=np.linalg.norm(e); tv=[]
    for j in range(len(A)):
        e=e-Tn[j]*(e@Tn[j]); e/=np.linalg.norm(e); b=np.cross(Tn[j],e); rj=np.interp(A[j],a,r)
        for m_ in range(ns):
            t=2*math.pi*m_/ns; d=e*math.cos(t)+b*math.sin(t); hit=T.ray_cast(Vector(C[j]),Vector(d),rj*2.2+2)
            d_=hit[3] if hit[0] is not None else None; tv.append((j,m_,d,d_,rj))
    d=np.array([np.nan if x_[3] is None else x_[3] for x_ in tv]).reshape(len(A),ns); rr=np.array([x_[4] for x_ in tv]).reshape(len(A),ns); bad=np.isnan(d)|(d>rr*1.9+1)|(d<rr*.4); d=np.where(bad,rr,d); miss=bad.sum(); dirs=np.array([x_[2] for x_ in tv]).reshape(len(A),ns,3); d[0]-=.35; pts=C[:,None]+dirs*d[...,None]; vv=np.concatenate([pts.reshape(-1,3),(C[-1]+Tn[-1]*.8)[None]]); ff=[]
    for j in range(len(A)-1):
        for m_ in range(ns): p0,p1,p2,p3=j*ns+m_,j*ns+(m_+1)%ns,(j+1)*ns+(m_+1)%ns,(j+1)*ns+m_; ff+=[(p0,p1,p2),(p0,p2,p3)]
    e0=(len(A)-1)*ns; ff+=[(e0+m_,e0+(m_+1)%ns,len(vv)-1) for m_ in range(ns)]; ff=np.array(ff); c=vv[ff]; nn=np.cross(c[:,1]-c[:,0],c[:,2]-c[:,0]); ce=np.repeat(C[:-1],ns*2,0); flip=((nn[:len(ce)]*(c[:len(ce)].mean(1)-ce)).sum(1)<0).mean()
    if flip>.5: ff=ff[:,::-1]
    w=np.zeros((len(vv),len(BN))); cw,s_=tentw(vv,k); at_=np.r_[np.repeat(A,ns),a[-1]]; hw=[(TA[k][1][n+1]-TA[k][1][n])*.46 for n in range(NTB[k]-1)]; cw=chainw(at_,TA[k][1][1:-1],hw)
    for n in range(NTB[k]): w[:,IX[tb(k,n)]]=cw[:,n]
    near=at_<CUT0+7; w0,f0=weights(vv[near]); w[near]=w0; parts.append((vv,ff,w,np.full(len(ff),i+1))); print(k,'rings',len(A),'triangles',len(ff),'missed rays',miss)
off=np.cumsum([0]+[len(p[0]) for p in parts]); V=np.concatenate([p[0] for p in parts]); F=np.concatenate([p[1]+off[i] for i,p in enumerate(parts)]); W=np.concatenate([p[2] for p in parts]); G_=np.concatenate([p[3] for p in parts]); tick(f'{len(F)} triangles')
# follow the big folds of the detailed skin (what the picture alone cannot show at the edge)
KT=cKDTree(v); d,I=KT.query(V,k=24,workers=4); w=np.exp(-(d/1.1)**2)+1e-6; w/=w.sum(1,keepdims=True); lay=V+((h-v)[I]*w[...,None]).sum(1); base=V
c=base[F].mean(1); hy=((c-headX()[:3,3])@headX()[:3,:3]); reg=np.where((G_==0)&(c[:,1]<-84)&(c[:,2]>262),0,np.where((G_==0)&(np.abs(c[:,0])>48)&(c[:,2]<148)&(c[:,2]>70)&(c[:,1]<-10),1,np.where(G_==0,2,3))); SCL={0:1.7,1:1.25,2:1.0,3:.92}; at=xatlas.Atlas(); info=[]
for r in range(4): fi=np.where(reg==r)[0]; uu,inv=np.unique(F[fi],return_inverse=True); at.add_mesh((base[uu]*SCL[r]).astype(np.float32),inv.reshape(-1,3).astype(np.uint32)); info.append(fi)
co=xatlas.ChartOptions(); co.max_cost=7.0; co.normal_deviation_weight=1.0; co.straightness_weight=3.; co.max_iterations=3; po=xatlas.PackOptions(); po.resolution=4096; po.padding=6; po.bilinear=True; po.create_image=False; at.generate(co,po); tick(f'atlas {at.width}x{at.height} charts {at.chart_count} use {at.utilization} pages {at.atlas_count}'); assert at.atlas_count==1
UV=np.zeros((len(F),3,2),np.float32)
for r,fi in enumerate(info): _,ix,uv=at[r]; UV[fi]=uv[ix]
W=four(W); np.savez('work/low.npz',v=lay.astype(np.float32),base=base.astype(np.float32),f=F.astype(np.int32),uv=UV,w=W.astype(np.float32),bones=np.array(BN),part=G_); tick(f'low {len(F)} triangles {len(V)} corners, {len(BN)} bones, box {lay.min(0).round()} {lay.max(0).round()}')
