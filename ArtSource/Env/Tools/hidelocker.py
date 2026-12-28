# hidelocker.py: the walk-in locker you hide in (BP_HidingSpot). 130 x 130 x 230 cm, open to Blender +Y = Unreal -Y, double doors
# standing open. Uses the blue locker paint of the Furniture atlas, no texture of its own. -> Props/SM_Env_HideLocker.fbx
import bpy,bmesh,math,os,sys
from mathutils import Matrix,Vector
P=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/Props/'
DA=(.004,.004,.496,.102); DB=(.503,.004,.994,.102); SIDE=(.486,.270,.780,.354); TOP=(.006,.388,.235,.448); DARK=(.930,.838,.992,.902)
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; ob=[]
mt=bpy.data.materials.new('M_Env_Furniture'); mt.use_nodes=True
def box(c,s,rect,front=None,frect=None,bev=.35,M=Matrix()):
    """a sheet of steel: c centre, s size; every face takes the paint patch with the long side along u. front: normal of the door face"""
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=s,verts=bm.verts)
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,min(s)*.3),segments=1,affect='EDGES',profile=.5)
    ul=bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        n=f.normal; ax=max(range(3),key=lambda i:abs(n[i])); e=[i for i in(0,1,2) if i!=ax]; hi,lo=(e[0],e[1]) if s[e[0]]>=s[e[1]] else (e[1],e[0])
        if s[2]>60 and ax!=2: hi,lo=2,[i for i in e if i!=2][0]
        r=frect if front is not None and n.dot(Vector(front))>.9 else rect; sg=1
        if front is not None and n.dot(Vector(front))>.9: rt=Vector((0,0,1)).cross(n); sg=1 if rt[lo]>0 else -1     # to the right for somebody who looks at it
        for l in f.loops:
            p=l.vert.co; a=.5-p[hi]/s[hi]; b=.5+sg*p[lo]/s[lo]      # up = -u, right = +v
            if r is rect:      # keep the paint's scale: about 200 x 60 cm for the whole patch
                a=.5+(a-.5)*min(1,s[hi]/200); b=.5+(b-.5)*min(1,s[lo]/60)
            l[ul].uv=(r[0]+a*(r[2]-r[0]),r[1]+b*(r[3]-r[1]))
    me=bpy.data.meshes.new('b'); bmesh.ops.transform(bm,matrix=M@Matrix.Translation(c),verts=bm.verts); bm.to_mesh(me); bm.free(); me.materials.append(mt); o=bpy.data.objects.new('b',me); S.collection.objects.link(o); ob.append(o)
def rod(a,b,r,rect,seg=10):
    a,b=Vector(a),Vector(b); bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r,depth=(b-a).length); bmesh.ops.transform(bm,matrix=Matrix.Translation((a+b)/2)@(b-a).to_track_quat('Z','Y').to_matrix().to_4x4(),verts=bm.verts); ul=bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for l in f.loops: l[ul].uv=((rect[0]+rect[2])/2+l.vert.co.x*1e-5,(rect[1]+rect[3])/2+l.vert.co.z*1e-5)
        f.smooth=len(f.verts)==4
    me=bpy.data.meshes.new('r'); bm.to_mesh(me); bm.free(); me.materials.append(mt); o=bpy.data.objects.new('r',me); S.collection.objects.link(o); ob.append(o)
W=65.; T=2.2
for sx in(-1,1):
    for y in(-32.4,32.4): box((sx*(W-T/2),y,115),(T,64.6,227),SIDE)
    box((sx*(W-3),0,117),(2.4,3,220),SIDE); box((sx*(W+.2),0,8),(1.2,130,10),DARK)           # rib inside, kick plate
    box((sx*59,63.4,113),(12,3.2,214),SIDE)                                                                     # front post
for sx in(-1,1): box((sx*32.2,-W+T/2,115),(64.6,T,227),SIDE)
box((0,-W+3.4,117),(3,2.4,220),SIDE); box((0,0,229),(131,131,3),TOP,bev=.6); box((0,63.4,223),(130,3.2,11),SIDE); box((0,0,.9),(129.5,129,1.8),DARK)
box((0,63.8,2.5),(108,4,5),DARK)
for k in(-1,1):      # louvres high in the back wall
    for i in range(5): box((k*32,-W+T+.6,196+i*4),(34,1.6,.9),DARK,bev=0,M=Matrix())
box((0,-43,192),(125,40,1.8),SIDE); box((0,-23.6,190.6),(125,1.4,4.6),SIDE)                                 # hat shelf
rod((-61,-40,181),(61,-40,181),1.3,DARK); [box((x,-40,186),(2,3,11),DARK,bev=0) for x in(-60,0,60)]
for x in(-44,-31,20,49):      # wire hangers
    rod((x,-40,182.4),(x,-40,174),.28,DARK,6); rod((x,-40,174),(x+1.5,-58,166),.3,DARK,6); rod((x,-40,174),(x-1.5,-22,166),.3,DARK,6); rod((x+1.5,-58,166),(x-1.5,-22,166),.3,DARK,6)
for sx,rect,ang in((-1,DA,112),(1,DB,97)):      # doors, hinged on the posts
    H=Matrix.Translation((sx*53.5,65.2,0))@Matrix.Rotation(math.radians(-sx*ang if sx>0 else ang),4,'Z')
    c=(-sx*26.5,0,112.5); box(c,(53,2.4,207),SIDE,front=(0,1,0),frect=rect,M=H); box((c[0],-2.0,112.5),(40,1.6,3),SIDE,M=H); box((c[0],-2.0,60),(40,1.6,3),SIDE,M=H); box((c[0],-2.0,165),(40,1.6,3),SIDE,M=H)
    [rod(H@Vector((0,0,z)),H@Vector((0,0,z+11)),1.3,DARK,8) for z in(28,107,186)]
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in ob]; bpy.context.view_layer.objects.active=ob[0]; bpy.ops.object.join(); o=bpy.context.object; o.name='SM_Env_HideLocker'; o.data.name=o.name
o.modifiers.new('t','TRIANGULATE'); bpy.context.view_layer.update(); print('tris',sum(len(p.vertices)-2 for p in o.data.polygons),[ (round(min(v.co[i] for v in o.data.vertices),1),round(max(v.co[i] for v in o.data.vertices),1)) for i in range(3)])
if __name__=='__main__':
    S.unit_settings.system='METRIC'; S.unit_settings.scale_length=.01
    bpy.ops.export_scene.fbx(filepath=P+'SM_Env_HideLocker.fbx',use_selection=True,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',axis_forward='-Z',axis_up='Y',use_mesh_modifiers=True,mesh_smooth_type='FACE',add_leaf_bones=False,bake_anim=False)
    if len(sys.argv)>1:
        b=mt.node_tree.nodes['Principled BSDF']; nt=mt.node_tree
        for f,k,cs in(('BC','Base Color','sRGB'),):
            i=nt.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(P+f'T_Env_Furniture_{f}.png'); nt.links.new(i.outputs[0],b.inputs[k])
        b.inputs['Metallic'].default_value=.3; b.inputs['Roughness'].default_value=.5
        w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.57,.6,1)
        L=bpy.data.lights.new('l','AREA'); L.energy=2.5e6; L.size=120; lo=bpy.data.objects.new('l',L); lo.location=(120,330,330); lo.rotation_euler=(Vector((0,0,100))-lo.location).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(lo)
        c=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',c); S.collection.objects.link(co); S.camera=co; c.clip_end=5000; c.angle=.75; S.render.engine='CYCLES'; S.cycles.samples=16; S.cycles.use_denoising=True; S.render.resolution_x=560; S.render.resolution_y=640; S.view_settings.view_transform='Standard'
        from PIL import Image; I=[]
        for k,l in enumerate(((160,430,170),(-420,250,190),(0,20,150))):
            co.location=l; t=Vector((0,0,112)) if k<2 else Vector((0,400,140)); co.rotation_euler=(t-co.location).to_track_quat('-Z','Y').to_euler(); c.angle=.75 if k<2 else 1.5; S.render.filepath=f'/tmp/hl{k}.png'; bpy.ops.render.render(write_still=True); I.append(Image.open(f'/tmp/hl{k}.png').convert('RGB'))
        W_=Image.new('RGB',(1680,640)); [W_.paste(i,(560*k,0)) for k,i in enumerate(I)]; W_.save(sys.argv[1])
