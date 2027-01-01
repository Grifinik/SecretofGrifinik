# look.py mesh.npz out.jpg views res : studio picture with colours
import bpy,sys,math,os; from view import *
z=np.load(sys.argv[1]); out=sys.argv[2]; vs=sys.argv[3].split(','); R=int(sys.argv[4]); spp=int(os.environ.get('SPP',24)); D=bpy.data; S=bpy.context.scene
def body(z):
    o=mesh('mon',z['v'],z['f'],z['c'][:,:3]); me=o.data
    for k,a in(('Ro',z['c'][:,3]),('Em',z['e']),('Sk',z['sk'])): x=me.attributes.new(k,'FLOAT','POINT'); x.data.foreach_set('value',a.astype(np.float32))
    m=D.materials.new('mon'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; at={}
    for k in('Col','Ro','Em','Sk'): a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name=k; at[k]=a
    nt.links.new(at['Col'].outputs['Color'],b.inputs['Base Color']); nt.links.new(at['Ro'].outputs['Fac'],b.inputs['Roughness'])
    b.inputs['Emission Color'].default_value=(1,.035,.012,1); x=nt.nodes.new('ShaderNodeMath'); x.operation='MULTIPLY'; x.inputs[1].default_value=float(os.environ.get('GLOW',5)); nt.links.new(at['Em'].outputs['Fac'],x.inputs[0]); nt.links.new(x.outputs[0],b.inputs['Emission Strength'])
    b.inputs['Subsurface Weight'].default_value=.0; tc=nt.nodes.new('ShaderNodeTexCoord'); prev=None
    for sc,ds,typ in((.9,.10,'V'),(2.6,.05,'N')):
        t=nt.nodes.new('ShaderNodeTexVoronoi' if typ=='V' else 'ShaderNodeTexNoise'); t.inputs['Scale'].default_value=sc; nt.links.new(tc.outputs['Object'],t.inputs['Vector']); bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.55; bp.inputs['Distance'].default_value=ds*2; nt.links.new(t.outputs[0],bp.inputs['Height'])
        if prev: nt.links.new(prev.outputs[0],bp.inputs['Normal'])
        prev=bp
    nt.links.new(prev.outputs[0],b.inputs['Normal']); me.materials.append(m); return o
if __name__=='__main__':
    o=body(z); g=mesh('g',np.array([[-3000,-3000,0],[3000,-3000,0],[3000,3000,0],[-3000,3000,0.]]),np.array([[0,1,2],[0,2,3]])); g.data.materials.append(mat('gm',(.10,.10,.11),.8))
    w=D.worlds.new('W'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.42,.46,.52,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55
    S.render.engine='CYCLES'; S.cycles.samples=spp; S.cycles.use_denoising=True; S.cycles.max_bounces=3; S.render.threads_mode='FIXED'; S.render.threads=4; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.render.use_persistent_data=True; S.view_settings.exposure=.5
    cam=D.objects.new('C',D.cameras.new('C')); S.collection.objects.link(cam); S.camera=cam; cam.data.clip_end=9999; cam.data.clip_start=1; ims=[]; key=light((0,0,1),(0,0,0),260,1); rim=light((0,0,1),(0,0,0),200,1,(.8,.9,1)); r2=light((0,0,1),(0,0,0),200,1)
    def sph(az,el): a,e=math.radians(az),math.radians(el); return Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
    for v in vs:
        c_,d,az,el,ln=VW[v]; c_=Vector(c_); cam.location=c_+sph(az,el)*d; cam.data.lens=ln; cam.rotation_euler=(c_-cam.location).to_track_quat('-Z','Y').to_euler()
        for l,a,e_,dd,pw in((key,az-50,42,800,9e6),(rim,az+140,35,800,1.0e7),(r2,az-150,16,800,5e6)): l.location=c_+sph(a,e_)*dd; l.rotation_euler=(c_-l.location).to_track_quat('-Z','Y').to_euler(); l.data.energy=pw
        S.render.resolution_x=R; S.render.resolution_y=R; S.render.filepath=out+'_t.png'; bpy.ops.render.render(write_still=True); ims.append(Image.open(out+'_t.png').convert('RGB').copy())
    k=min(len(ims),int(os.environ.get('COLS',3))); sh=Image.new('RGB',(R*k,R*((len(ims)+k-1)//k)))
    for i,im in enumerate(ims): sh.paste(im,(i%k*R,i//k*R))
    sh.save(out,quality=91); os.remove(out+'_t.png')
