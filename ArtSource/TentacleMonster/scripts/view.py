# view.py mesh.npz out.jpg views [res]  : quick clay render of an npz mesh (v,f[,c])
import bpy,sys,math,numpy as np,os
from mathutils import Vector
from PIL import Image
D=bpy.data; bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
def mesh(name,v,f,c=None,flat=False):
    me=D.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index',np.asarray(f,np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,len(f)*3,3,dtype=np.int32)); me.update(calc_edges=True)
    if not flat: me.shade_smooth()
    if c is not None: a=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); q=np.ones((len(v),4),np.float32); q[:,:c.shape[1]]=c; a.data.foreach_set('color',q.ravel())
    o=D.objects.new(name,me); S.collection.objects.link(o); return o
def mat(name,col,rough=.6,attr=False):
    m=D.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough
    if attr: a=m.node_tree.nodes.new('ShaderNodeAttribute'); a.attribute_name='Col'; m.node_tree.links.new(a.outputs['Color'],b.inputs['Base Color'])
    return m
def light(loc,tgt,size,power,col=(1,1,1)):
    l=D.lights.new('L','AREA'); l.size=size; l.energy=power; l.color=col; o=D.objects.new('L',l); S.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
VW={'lq':((0,0,92),620,-35,4,62),'ls':((0,10,92),620,-90,2,62),'lb':((0,10,92),620,150,4,62),'lf':((0,0,92),620,0,2,62),'eye':((8,-132,298),200,-30,2,80),'face':((0,-130,293),300,-22,-2,60),'q':((0,20,185),1250,-35,6,100),'front':((0,0,190),1300,0,3,100),'side':((0,30,185),1300,-90,3,100),'back':((0,20,190),1300,150,12,100),'head':((0,-112,296),330,-48,4,60),'headf':((0,-120,294),330,-8,0,60),'heads':((0,-112,296),330,-90,2,60),'hands':((60,-40,130),330,30,5,60),'feet':((0,0,30),420,-35,12,60)}
if __name__=='__main__':
    z=np.load(sys.argv[1]); out=sys.argv[2]; vs=sys.argv[3].split(','); R=int(sys.argv[4]) if len(sys.argv)>4 else 640; spp=int(os.environ.get('SPP',12))
    c=z['c'] if 'c' in z.files else None; o=mesh('m',z['v'],z['f'],c); o.data.materials.append(mat('clay',(.33,.32,.30),.55,c is not None))
    g=mesh('g',np.array([[-3000,-3000,0],[3000,-3000,0],[3000,3000,0],[-3000,3000,0.]]),np.array([[0,1,2],[0,2,3]])); g.data.materials.append(mat('gm',(.12,.12,.13),.8))
    w=D.worlds.new('W'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.4,.48,1); w.node_tree.nodes['Background'].inputs[1].default_value=.35
    S.render.engine='CYCLES'; S.cycles.samples=spp; S.cycles.use_denoising=True; S.cycles.max_bounces=3; S.render.threads_mode='FIXED'; S.render.threads=4; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.render.use_persistent_data=True
    cam=D.objects.new('C',D.cameras.new('C')); S.collection.objects.link(cam); S.camera=cam; cam.data.clip_end=9999; cam.data.clip_start=1; ims=[]
    key=light((0,0,1),(0,0,0),220,1); rim=light((0,0,1),(0,0,0),160,1); r2=light((0,0,1),(0,0,0),160,1)
    def sph(az,el): a,e=math.radians(az),math.radians(el); return Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
    for v in vs:
        c_,d,az,el,ln=VW[v]; c_=Vector(c_); cam.location=c_+sph(az,el)*d; cam.data.lens=ln; cam.rotation_euler=(c_-cam.location).to_track_quat('-Z','Y').to_euler()
        for l,a,e_,dd,pw in((key,az-55,48,800,18e6),(rim,az+140,30,800,12e6),(r2,az-150,14,800,6e6)):
            l.location=c_+sph(a,e_)*dd; l.rotation_euler=(c_-l.location).to_track_quat('-Z','Y').to_euler(); l.data.energy=pw*.35
        S.render.resolution_x=R; S.render.resolution_y=int(R*1.0); S.render.filepath=out+'_t.png'; bpy.ops.render.render(write_still=True); ims.append(Image.open(out+'_t.png').convert('RGB').copy())
    cols=min(len(ims),4); W=R*cols; rows=[ims[i:i+cols] for i in range(0,len(ims),cols)]; H=sum(max(i.height for i in r) for r in rows); sh=Image.new('RGB',(W,H)); y=0
    for r in rows:
        x=0
        for i in r: sh.paste(i,(x,y)); x+=R
        y+=max(i.height for i in r)
    sh.save(out,quality=90); os.remove(out+'_t.png')
