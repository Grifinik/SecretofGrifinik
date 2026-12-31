# eyeballs, wet lines (lashes are in cards.py)
import eyes
EYES=[]; HB=sculpt.bvh(H); UL=[]
for s,(c,Rr) in zip((-1,1),eyes.EYE):
    o=eyes.eyeball('eye%d'%s,np.array(c),Rr,40,64,s); U,Lw=eyes.lid_curves(HB,np.array(c),Rr); eyes.shade_ball(o,U,Lw); EYES.append(o); UL.append((U,Lw)); EYES.append(eyes.ribbon('wet%d'%s,Lw[2:-2]+np.array([0,-.02,.01]),.045))
print('eyes',[(np.round(c,2),round(r,2)) for c,r in eyes.EYE],[len(u[0]) for u in UL])

co_,_,_=sculpt.arr(H.data); GOLDS=[]
for s in(-1,1):
    m_=(co_[:,0]*s>7.05)&(co_[:,1]>-3)&(co_[:,1]<3)&(co_[:,2]>160)&(co_[:,2]<168); q_=co_[m_]; q_=q_[q_[:,2]<q_[:,2].min()+.55]; c_=q_.mean(0)+np.array([s*.12,-.10,.05]); bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,radius=.27,location=c_.tolist()); g__=bpy.context.object; bpy.ops.object.transform_apply(location=True); g__.data.shade_smooth(); GOLDS.append(g__); print('earring',c_.round(2))
def grow(obs,k=1.05,c=(0,.8,151.5)):
    from mathutils import Matrix
    M=Matrix.Translation(c)@Matrix.Scale(k,4)@Matrix.Translation([-x for x in c])
    for o in obs: o.data.transform(M); o.data.update()
