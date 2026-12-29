# passes.py SCENE W H : light, colour, normals and depth of a model of the game -> SCENE.npz (for the pencil)
import sys,bpy,math,os,copy; from mathutils import Vector,Matrix,Quaternion; import numpy as np
S='/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad'; sys.path.insert(0,S+'/an'); from fall import *; import seat
sc,W,H=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); A_='/home/user/SecretofGrifinik/ArtSource/'; Sg=Matrix.Diagonal((1,-1,1,1))
def mu(p,q): return Matrix.Translation([float(x) for x in p])@Quaternion((float(q[3]),float(q[0]),float(q[1]),float(q[2]))).normalized().to_matrix().to_4x4()
def pose(ARM,r):
    ARM.data.pose_position='POSE'; AW=ARM.matrix_world.copy(); M={}; k=1 if (AW@ARM.data.bones['head'].head_local).z>10 else .01; order=[n for n in SK.order if n in ARM.data.bones]
    for b in order:
        d=Sg@(mu(r['pos'][b],r['rot'][b])@mu(SK.W[b][1],SK.W[b][0]).inverted())@Sg; d.translation*=k; M[b]=AW.inverted()@d@AW@ARM.data.bones[b].matrix_local
    for b in order:
        pb=ARM.pose.bones[b]; q=pb.parent; rest=ARM.data.bones[b].matrix_local
        pb.matrix_basis=(q.bone.matrix_local.inverted()@rest).inverted()@M[q.name].inverted()@M[b] if q and q.name in M else rest.inverted()@M[b]
def row(P): loc,pel,pos,rot=solve(copy.deepcopy(P)); return dict(pos=pos,rot=rot)
def openb(f,keep):
    bpy.ops.wm.open_mainfile(filepath=f)
    for o in list(bpy.data.objects):
        if not keep(o): bpy.data.objects.remove(o)
def clay(objs,v=.75):      # one light grey for everything: only form and light
    m=bpy.data.materials.new('clay'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(v,v,v,1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9
    for o in objs: o.data.materials.clear(); o.data.materials.append(m)
def box(loc,size,v=.6,rz=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=(0,0,rz)); o=bpy.context.object; o.scale=size; clay([o],v); return o
def cyl(loc,r,h,v=.8): bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=h,location=loc,vertices=48); o=bpy.context.object; clay([o],v); bpy.ops.object.shade_smooth(); return o
sun=((1,-1.2,1.6),3.2); amb=.35
if sc in('hero','bust'):
    openb(A_+'Grifinik/v2/Grifinik_v2.blend',lambda o:o.name in('root','SKM_Grifinik_v2')); ar=bpy.data.objects['root']
    P=K(STAND,pel=(0,0,93.5),pel_r=(0,0,0),spine=(3,0,0),head=(-6,0,-14 if sc=='hero' else 0),hand_l=(37,6,84),fdir_l=(.05,.15,-1),curl_l=(24,4,16),hand_r=(-37,6,84),fdir_r=(-.05,.15,-1),curl_r=(24,4,16),foot_l=(17,4,8.5),foot_r=(-17,-4,8.5),clav_l=(3,0),clav_r=(3,0)); pose(ar,row(P))
    cam=((120,-330,60),(0,0,96),30) if sc=='hero' else ((62,-88,166),(0,0,158),36); sun=((-1.2,-.6,1.3),3.4)
elif sc=='lizard':
    openb(A_+'SCP682/SCP682.blend',lambda o:o.name in('root','SKM_SCP682')); ar=bpy.data.objects['root']; ar.animation_data_create(); ac=bpy.data.actions['A_SCP682_Roar']; ar.animation_data.action=ac
    try: ar.animation_data.action_slot=ac.slots[0]
    except Exception as e: print(e)
    fr=ac.frame_range; bpy.context.scene.frame_set(int(fr[0]+(fr[1]-fr[0])*float(os.environ.get('FR','.45')))); cam=((430,-560,135),(10,-75,82),40); sun=((1.5,-.2,1.4),3.2)
elif sc=='you':      # the scientist at the desk behind the window, head on the hand, the cup beside
    openb(A_+'Scientist/v2/Scientist_v2.blend',lambda o:o.name=='root' or (o.type=='MESH' and o.name.startswith('SKM_Scientist'))); ar=bpy.data.objects['root']
    P=K(seat.BENCH,pel=(0,0,50),pel_r=(-10,0,0),spine=(-30,6,0),head=(-34,14,10),hand_l=(9,40,99),elb_l=(.5,.5,-1),fdir_l=(-.25,.15,1),palm_l=(-.3,-1,.1),curl_l=(30,6,14),hand_r=(-15,46,79),elb_r=(-1,.2,-.6),fdir_r=(.75,.65,-.05),palm_r=(.1,0,-1),curl_r=(22,6,12)); pose(ar,row(P))
    box((0,-72,37),(190,70,74),.55); box((-46,-66,77),(28,38,.8),.9,.2); cyl((40,-62,79.5),4.2,10); box((0,20,40),(46,44,6),.4); box((0,40,72),(44,5,60),.4); cam=((-140,-250,150),(0,-40,82),34); sun=((-.6,-1.2,2),3.)
elif sc=='hands':
    openb(A_+'Girl/v2/Girl_v2.blend',lambda o:o.name=='root' or (o.type=='MESH' and o.name.startswith('SKM_Girl_v2'))); ar=bpy.data.objects['root']; g=[o for o in bpy.data.objects if o.type=='MESH'][0]
    vg={v.index:v.name for v in g.vertex_groups}; keepv=np.zeros(len(g.data.vertices),bool)
    for v in g.data.vertices: keepv[v.index]=sum(e.weight for e in v.groups if vg[e.group].split('_')[0] in('hand','lowerarm','thumb','index','middle','ring','pinky') and not vg[e.group].startswith('hand_root'))>.5
    hx={sd:Vector(ar.data.bones['hand_'+sd].head_local) for sd in 'lr'}; ex={sd:Vector(ar.data.bones['lowerarm_'+sd].head_local) for sd in 'lr'}; q_=ar.matrix_world.inverted()@g.matrix_world
    for v in g.data.vertices:
        c_=q_@v.co; sd='l' if (c_-hx['l']).length<(c_-hx['r']).length else 'r'; u_=(ex[sd]-hx[sd]).normalized()
        if (c_-hx[sd]).dot(u_)>9.5: keepv[v.index]=False
    import bmesh; b=bmesh.new(); b.from_mesh(g.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b,geom=[v for v in b.verts if not keepv[v.index]],context='VERTS'); b.to_mesh(g.data); b.free()
    P=K(STAND,hand_l=(12,42,125),elb_l=(.7,-.2,-1),fdir_l=(-.12,.1,1),palm_l=(-.35,1,-.05),curl_l=(14,16,10),hand_r=(-3,42,104),elb_r=(-.8,-.2,-1),fdir_r=(-.25,.35,.9),palm_r=(.95,.35,.1),curl_r=(48,10,34)); pose(ar,row(P)); cam=((30,-190,125),(5,-40,119.5),16); sun=((-1.4,-.5,1.2),3.2); amb=.4
elif sc=='heli':
    openb(A_+'Helicopter/Helicopter.blend',lambda o:o.type=='MESH' and not o.hide_render)
    pts=np.array([(o.matrix_world@Vector(c))[:] for o in bpy.data.objects for c in o.bound_box]); print('heli',pts.min(0),pts.max(0)); c=(pts.min(0)+pts.max(0))/2; ar=None; cam=((c[0]+900,c[1]-1150,c[2]-330),(c[0]+40,c[1],c[2]-20),42); sun=((-.8,-.8,1.6),3.)
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=24; s.cycles.use_denoising=True; s.cycles.max_bounces=3; s.render.resolution_x,s.render.resolution_y=W,H; s.render.resolution_percentage=100; s.render.film_transparent=True; s.render.threads_mode='FIXED'; s.render.threads=int(os.environ.get('TH','2'))
s.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=amb
l=bpy.data.lights.new('s','SUN'); l.energy=sun[1]; l.angle=.12; o=bpy.data.objects.new('s',l); o.rotation_euler=Vector(sun[0]).to_track_quat('Z','Y').to_euler(); s.collection.objects.link(o)
c=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',c); s.collection.objects.link(co); s.camera=co; k=1
if ar is not None and (ar.matrix_world@ar.data.bones[0].head_local-ar.matrix_world.translation).length<1 and max(max(o.dimensions) for o in bpy.data.objects if o.type=='MESH')<10: k=.01
print('unit',k); co.location=Vector(cam[0])*k; co.rotation_euler=(Vector(cam[1])-Vector(cam[0])).to_track_quat('-Z','Y').to_euler(); c.lens_unit='FOV'; c.angle=math.radians(cam[2]); c.clip_start=1*k; c.clip_end=1e5*k
s.render.image_settings.file_format='OPEN_EXR'; s.render.image_settings.color_mode='RGBA'; s.render.image_settings.color_depth='32'
def shot(n):
    f=f'{S}/draw/{sc}_{n}.exr'; s.render.filepath=f; bpy.ops.render.render(write_still=True); i=bpy.data.images.load(f); i.colorspace_settings.name='Non-Color'; a=np.array(i.pixels[:],dtype=np.float32).reshape(H,W,4)[::-1]; bpy.data.images.remove(i); os.remove(f); return a
out={'light':shot('light')}
def over(n):
    m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); e=t.nodes.new('ShaderNodeEmission'); o=t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(e.outputs[0],o.inputs[0]); g=t.nodes.new('ShaderNodeNewGeometry'); c=t.nodes.new('ShaderNodeCameraData')
    if n=='normal': v=t.nodes.new('ShaderNodeVectorMath'); v.operation='MULTIPLY_ADD'; v.inputs[1].default_value=(.5,.5,.5); v.inputs[2].default_value=(.5,.5,.5); t.links.new(g.outputs['Normal'],v.inputs[0]); t.links.new(v.outputs[0],e.inputs[0])
    elif n=='depth': t.links.new(c.outputs['View Z Depth'],e.inputs[1]); e.inputs[0].default_value=(1,1,1,1)
    else: d=t.nodes['x']
    return m
s.cycles.samples=8; s.cycles.use_denoising=False; s.cycles.max_bounces=0
for n in('normal','depth'): s.view_layers[0].material_override=over(n); out[n]=shot(n)
m=bpy.data.materials.new('clay2'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.8,.8,.8,1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9; s.view_layers[0].material_override=m; s.cycles.samples=24; s.cycles.use_denoising=True; s.cycles.max_bounces=2; out['form']=shot('form')
np.savez_compressed(f'{S}/draw/{sc}.npz',light=out['light'].astype(np.float16),form=out['form'].astype(np.float16),normal=out['normal'][...,:3].astype(np.float16),depth=out['depth'][...,0]/k)
from PIL import Image; q=lambda a: (np.clip(a[...,:3]*a[...,3:]+(1-a[...,3:]),0,1)**(1/2.2)*255).astype('u1'); Image.fromarray(np.hstack([q(out['light']),q(out['form'])])).resize((W,H//2)).save(f'{S}/draw/{sc}_chk.jpg')
