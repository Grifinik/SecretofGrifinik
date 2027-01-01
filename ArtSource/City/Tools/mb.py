"""Mesh builder in Unreal's directions: x right (seen from the street), y towards the street, z up. Corners of a face: as you see it, bottom left, bottom right, top right, top left."""
import json,zlib,numpy as np; from where import *; hash=lambda a:zlib.crc32(repr(a).encode())
TR=json.load(open(TILES+'trim.json'))
class M:
    def __init__(s): s.v=[]; s.f=[]; s.uv=[]; s.m=[]; s.slots=[]
    def slot(s,n):
        if n not in s.slots: s.slots.append(n)
        return s.slots.index(n)
    def face(s,p,uv,slot):
        i=len(s.v); s.v+=[tuple(map(float,q)) for q in p]; s.f.append(tuple(range(i,i+len(p)))); s.uv.append([tuple(map(float,q)) for q in uv]); s.m.append(s.slot(slot))
    def add(s,o,at=(0,0,0),yaw=0,scale=(1,1,1)):
        c,n=np.cos(np.radians(yaw)),np.sin(np.radians(yaw)); i=len(s.v)
        for x,y,z in o.v: x,y,z=x*scale[0],y*scale[1],z*scale[2]; s.v.append((at[0]+x*c-y*n,at[1]+x*n+y*c,at[2]+z))
        s.f+=[tuple(k+i for k in f) for f in o.f]; s.uv+=o.uv; s.m+=[s.slot(o.slots[k]) for k in o.m]; return s
    # ---- a part of the trim sheet: name, and which part of it (0..1)
    def tuv(s,name,a=0,b=0,c=1,d=1):
        x,y,w,h=TR[name]; e=.3; x+=e; y+=e; w-=2*e; h-=2*e; P=lambda u,v:((x+u*w)/1024,1-(y+(1-v)*h)/1024); return [P(a,b),P(c,b),P(c,d),P(a,d)]
    def strip(s,name,lu,lv,off=0):
        """long strips: lu cm along, lv cm across (not more than the strip is high)"""
        x,y,w,h=TR[name]; lv=min(lv,h-.8); y0=y+(h-lv)/2; u0=off/1024; u1=(off+lu)/1024; return [(u0,1-(y0+lv)/1024),(u1,1-(y0+lv)/1024),(u1,1-y0/1024),(u0,1-y0/1024)]
    def quad(s,p,name,part=None,slot='T'):
        """on the sheet: strips by their real size, swatches whole"""
        p=[np.array(q,float) for q in p]; lu,lv=np.linalg.norm(p[1]-p[0]),np.linalg.norm(p[3]-p[0])
        if TR[name][2]==1024:
            off=(hash((name,round(float(p[0][0]),1),round(float(p[0][2]),1)))%900)
            if lv>lu: s.face([p[1],p[2],p[3],p[0]],s.strip(name,lv,lu,off),slot)
            else: s.face(p,s.strip(name,lu,lv,off),slot)
        else: s.face(p,s.tuv(name,*(part or (0,0,1,1))),slot)
    def wall_quad(s,p,slot='W'): s.face(p,[(q[0]/100,q[2]/100) for q in p],slot)
    def box(s,x0,x1,y0,y1,z0,z1,name,faces='fblrtd',slot=None,part=None):
        """f: to the street, b: back, l, r, t, d"""
        P={'f':[(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)],'b':[(x1,y0,z0),(x0,y0,z0),(x0,y0,z1),(x1,y0,z1)],'l':[(x0,y0,z0),(x0,y1,z0),(x0,y1,z1),(x0,y0,z1)],'r':[(x1,y1,z0),(x1,y0,z0),(x1,y0,z1),(x1,y1,z1)],
           't':[(x0,y1,z1),(x1,y1,z1),(x1,y0,z1),(x0,y0,z1)],'d':[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)]}
        for k in faces:
            if slot=='W' or name=='W': s.wall_quad(P[k])
            else: s.quad(P[k],name,part if k in 'fb' else None,slot or 'T')
    def obox(s,c,size,yaw=0,name='MetalPaint',roll=0,pitch=0,faces='fblrtd'):
        o=M(); x,y,z=[q/2 for q in size]; o.box(-x,x,-y,y,-z,z,name,faces); s.addr(o,c,yaw,pitch,roll)
    def addr(s,o,at,yaw=0,pitch=0,roll=0,scale=(1,1,1)):
        """turned freely: first roll about x, then pitch about y, then yaw about z"""
        a,b,c=np.radians([roll,pitch,yaw]); Rx=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]); Ry=np.array([[np.cos(b),0,np.sin(b)],[0,1,0],[-np.sin(b),0,np.cos(b)]]); Rz=np.array([[np.cos(c),-np.sin(c),0],[np.sin(c),np.cos(c),0],[0,0,1]]); R=Rz@Ry@Rx; i=len(s.v)
        v=(np.array(o.v)*np.array(scale))@R.T+np.array(at); s.v+=[tuple(q) for q in v]; s.f+=[tuple(k+i for k in f) for f in o.f]; s.uv+=o.uv; s.m+=[s.slot(o.slots[k]) for k in o.m]; return s
    def tube(s,p,q,r,name='MetalPaint',n=8,r2=None,caps=False):
        p,q=np.array(p,float),np.array(q,float); d=q-p; L=np.linalg.norm(d); d/=L; a=np.cross(d,[0,0,1.0]) if abs(d[2])<.9 else np.cross(d,[1.0,0,0]); a/=np.linalg.norm(a); b=np.cross(d,a); r2=r if r2 is None else r2; x,y,w,h=TR[name]; st=w==1024
        C=[np.cos(2*np.pi*i/n)*a+np.sin(2*np.pi*i/n)*b for i in range(n+1)]; W=min(2*np.pi*max(r,r2),h-1) if st else 0
        for i in range(n):
            P=[p+C[i+1]*r,p+C[i]*r,q+C[i]*r2,q+C[i+1]*r2]; v0,v1=i/n,(i+1)/n
            if st: o=(hash((round(float(p[0]),1),round(float(p[2]),1)))%800)/1024; uv=[(o,1-(y+.5+v1*W)/1024),(o,1-(y+.5+v0*W)/1024),(o+L/1024,1-(y+.5+v0*W)/1024),(o+L/1024,1-(y+.5+v1*W)/1024)]
            else: uv=s.tuv(name,v0,0,v1,1); uv=[uv[1],uv[0],uv[3],uv[2]]
            s.face(P,uv,'T')
        if caps:
            for c,rr,sg in ((p,r,-1),(q,r2,1)): pts=[c+C[i]*rr for i in range(n)][::-sg]; x,y,w,h=TR[name]; s.face(pts,[((x+w*.4+k[0]*.0+np.cos(2*np.pi*j/n)*min(h*.4,rr))/1024,1-(y+h*.5+np.sin(2*np.pi*j/n)*min(h*.4,rr))/1024) for j,k in enumerate(pts)],'T')
    def sweepx(s,prof,x0,x1,name,slot='T',ends=False):
        """profile [(y,z)...] from below to above, along x (a cornice)"""
        t=0
        for (ya,za),(yb,zb) in zip(prof,prof[1:]): s.quad([(x0,ya,za),(x1,ya,za),(x1,yb,zb),(x0,yb,zb)],name,slot=slot)
    def tris(s): return sum(len(f)-2 for f in s.f)
def holes_rects(x0,x1,z0,z1,holes):
    xs=sorted({x0,x1,*[h[0] for h in holes],*[h[1] for h in holes]}); zs=sorted({z0,z1,*[h[2] for h in holes],*[h[3] for h in holes]}); out=[]
    for a,b in zip(xs,xs[1:]):
        col=[]
        for c,d in zip(zs,zs[1:]):
            if any(h[0]<(a+b)/2<h[1] and h[2]<(c+d)/2<h[3] for h in holes): continue
            if col and col[-1][3]==c: col[-1][3]=d
            else: col.append([a,b,c,d])
        out+=col
    return out
def to_blender(m,name,mats,smooth=None):
    """m -> a Blender object (y turned round, as the FBX way into Unreal does)"""
    import bpy; me=bpy.data.meshes.new(name); me.from_pydata([(x,-y,z) for x,y,z in m.v],[],m.f); u=me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv',[c for f in m.uv for q in f for c in q])
    for s in m.slots: me.materials.append(mats(s))
    me.polygons.foreach_set('material_index',m.m); me.update(); o=bpy.data.objects.new(name,me)
    if smooth:
        import bmesh; b=bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b,verts=b.verts,dist=.02); b.to_mesh(me); b.free(); me.shade_smooth(); me.set_sharp_from_angle(angle=np.radians(smooth))
    return o
