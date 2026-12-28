# gives the painted hull (body + door) its own UV sheet and material slot, bakes data maps, exports the FBX files
import bpy,sys,os,time,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
S=os.path.dirname(os.path.abspath(__file__)); ROOT='/home/user/SecretofGrifinik/ArtSource/Helicopter/'
RES=int(sys.argv[1]); 
bpy.ops.wm.open_mainfile(filepath=ROOT+'Helicopter.blend')
D=bpy.data;C=bpy.context
sc=D.scenes.new('bk'); C.window.scene=sc
real=[D.objects[n+'_Real'] for n in('SM_Heli_Body','SM_Heli_Door')]
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import random
random.seed(1)
hull=D.materials.new('M_Heli_Hull')
# all opaque faces as one ray target
V=[];F=[]
for o in real:
    n0=len(V); V+= [v.co.copy() for v in o.data.vertices]
    F+= [tuple(n0+i for i in p.vertices) for p in o.data.polygons if p.material_index==0]
bvh=BVHTree.FromPolygons(V,F)
def seen(p):
    n=p.normal; c=p.center+n*0.3; hit=0
    for k in range(40):
        d=Vector((random.gauss(0,1),random.gauss(0,1),random.gauss(0,1))).normalized()
        if d.dot(n)<0.05: d=-d
        if d.dot(n)<0.05: continue
        h=bvh.ray_cast(c,d,3000.0)
        if h[0] is None:
            hit+=1
            if hit>=2: return True
    return False
CUTS=[-1e9,-400,-110,80,1e9]
for o in real:
    s=D.objects[o.name[:-5]].data; me=o.data
    idx=np.zeros(len(s.polygons),int); s.polygons.foreach_get('material_index',idx)
    ip=[m.name for m in s.materials].index('M_Heli_Paint')
    mi=np.zeros(len(me.polygons),int); me.polygons.foreach_get('material_index',mi)
    me.materials.append(hull)
    ok=np.array([idx[p.index]==ip and seen(p) for p in me.polygons]); ar=np.array([p.area for p in me.polygons])
    # a hidden face with mostly visible neighbours counts as visible
    ef={}
    for p in me.polygons:
        for e in p.edge_keys: ef.setdefault(e,[]).append(p.index)
    for it in range(2):
        nb=np.zeros(len(ar)); nn=np.zeros(len(ar))
        for e,q in ef.items():
            if len(q)==2:
                a,b=q; nb[a]+=ok[b]; nb[b]+=ok[a]; nn[a]+=1; nn[b]+=1
        ok|=(idx==ip)&(nn>0)&(nb>=nn*0.6)
    print(o.name,'paint',ar[idx==ip].sum()/1e4,'visible',ar[ok].sum()/1e4,ok.sum())
    mi[ok]=2; me.polygons.foreach_set('material_index',mi); me.update()
    sc.collection.objects.link(o); o.hide_set(False); o.hide_viewport=False
UV0=[]
for o in real:
    u=np.zeros(len(o.data.loops)*2,np.float32); o.data.uv_layers[0].data.foreach_get('uv',u); UV0.append(u.reshape(-1,2))
for o in sc.objects: o.select_set(True)
C.view_layer.objects.active=real[0]
def edit(): bpy.ops.object.mode_set(mode='EDIT')
def objm(): bpy.ops.object.mode_set(mode='OBJECT')
edit()
C.tool_settings.mesh_select_mode=(False,False,True)
bpy.ops.mesh.select_all(action='DESELECT')
for o in real:
    C.view_layer.objects.active=o; o.active_material_index=2
    bpy.ops.object.material_slot_select()
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=np.radians(60),island_margin=0.0,area_weight=0.0,correct_aspect=True,scale_to_bounds=False)
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.seams_from_islands(mark_seams=True)
objm()
for o in real:
    me=o.data; seg=np.zeros(len(me.polygons),int)
    for p in me.polygons: seg[p.index]=sum(p.center.x>c for c in CUTS)
    big={}
    ek={e.key:e for e in me.edges}
    ef={}
    for p in me.polygons:
        if p.material_index==2:
            for e in p.edge_keys: ef.setdefault(e,[]).append(p.index)
    for e,q in ef.items():
        if len(q)==2 and seg[q[0]]!=seg[q[1]]: ek[e].use_seam=True
edit()
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.unwrap(method='ANGLE_BASED',margin=0.0)
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.average_islands_scale()
objm()
import pack
isl={};info=[]
for oi,o in enumerate(real):
    me=o.data; uv=np.zeros(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
    co=np.zeros(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    me.calc_loop_triangles(); n=len(me.loop_triangles)
    lt=np.zeros(n*3,int); me.loop_triangles.foreach_get('loops',lt); lt=lt.reshape(-1,3)
    pt=np.zeros(n,int); me.loop_triangles.foreach_get('material_index',pt); pp=np.zeros(n,int); me.loop_triangles.foreach_get('polygon_index',pp)
    lv=np.zeros(len(me.loops),int); me.loops.foreach_get('vertex_index',lv)
    par=np.arange(len(me.loops))
    def f(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    seen_={}
    for p in me.polygons:
        if p.material_index!=2: continue
        L=list(p.loop_indices)
        for l in L:
            par[f(l)]=f(L[0]); key=(lv[l],round(float(uv[l,0]),5),round(float(uv[l,1]),5))
            if key in seen_: par[f(l)]=f(seen_[key])
            else: seen_[key]=l
    q=lt[pt==2]; root=np.array([f(x) for x in q[:,0]])
    a=uv[q[:,1]]-uv[q[:,0]]; b=uv[q[:,2]]-uv[q[:,0]]; ua=np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])/2
    p=co[lv[q]]; wa=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)/2
    for r in np.unique(root):
        k=root==r; sc_=np.sqrt(wa[k].sum()/max(ua[k].sum(),1e-12)); info.append((oi,np.unique(q[k]),uv[q[k]]*sc_,sc_))
    o['_']=0; isl[oi]=uv
print('islands',len(info)); t=time.time()
k,res=pack.pack([i[2] for i in info])
print('packed',round(time.time()-t,1),'px/cm',k*4096)
for (oi,loops,tri,sc_),(a,m,off) in zip(info,res):
    new=(pack.rot(isl[oi][loops]*sc_,a)-m)*k+off; UV0[oi][loops]=new
for oi,o in enumerate(real): o.data.uv_layers[0].data.foreach_set('uv',UV0[oi].ravel()); o.data.update()
for o in real:
    me=o.data; uv=np.zeros(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
    A=0;W=0
    co=np.zeros(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    me.calc_loop_triangles()
    lt=np.zeros(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('loops',lt); lt=lt.reshape(-1,3)
    pt=np.zeros(len(me.loop_triangles),int); me.loop_triangles.foreach_get('material_index',pt)
    lv=np.zeros(len(me.loops),int); me.loops.foreach_get('vertex_index',lv)
    q=lt[pt==2]; a=uv[q[:,1]]-uv[q[:,0]]; b=uv[q[:,2]]-uv[q[:,0]]; ua=np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])/2
    p=co[lv[q]]; wa=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)/2
    print(o.name,'uv fill',ua.sum(),'px/cm at 4096',4096*np.sqrt(ua.sum()/wa.sum()),'uv range',uv[q.ravel()].min(0),uv[q.ravel()].max(0))

    import json
    np.save(S+'/uvtri_'+o.name+'.npy',uv[q])
bpy.ops.wm.save_as_mainfile(filepath=S+'/hull.blend',copy=True)
