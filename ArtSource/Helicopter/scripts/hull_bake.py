import bpy,sys,os,time,numpy as np
S=os.path.dirname(os.path.abspath(__file__)); RES=int(sys.argv[1]); KINDS=sys.argv[2].split(',')
bpy.ops.wm.open_mainfile(filepath=S+'/hull.blend')
D=bpy.data;C=bpy.context; sc=D.scenes['bk']; C.window.scene=sc
real=[D.objects['SM_Heli_Body_Real'],D.objects['SM_Heli_Door_Real']]
print([ [m.name for m in o.data.materials] for o in real])
m=D.materials['M_Heli_Hull']; m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
out=nt.nodes.new('ShaderNodeOutputMaterial'); em=nt.nodes.new('ShaderNodeEmission'); nt.links.new(em.outputs[0],out.inputs[0])
tc=nt.nodes.new('ShaderNodeTexCoord')
sh=nt.nodes.new('ShaderNodeVectorMath'); sh.operation='MULTIPLY_ADD'; sh.inputs[1].default_value=(.5,.5,.5); sh.inputs[2].default_value=(.5,.5,.5)
nt.links.new(tc.outputs['Normal'],sh.inputs[0])
ao=nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.samples=1; ao.inputs['Distance'].default_value=40
ed=nt.nodes.new('ShaderNodeAmbientOcclusion'); ed.samples=1; ed.inside=True; ed.inputs['Distance'].default_value=1.4
src={'pos':tc.outputs['Object'],'nrm':sh.outputs[0],'ao':ao.outputs['AO'],'edge':ed.outputs['AO']}
dummy=D.images.new('dummy',8,8)
for o in real:
    for x in o.data.materials:
        if x is m: continue
        x.use_nodes=True; n=x.node_tree.nodes.new('ShaderNodeTexImage'); n.image=dummy; x.node_tree.nodes.active=n
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.use_denoising=False
sc.world=D.worlds.new('w')
for k in KINDS:
    t=time.time(); im=D.images.new(k,RES,RES,alpha=False,float_buffer=True); im.colorspace_settings.name='Non-Color'
    im.generated_color=(-9999,-9999,-9999,1)
    nd=nt.nodes.new('ShaderNodeTexImage'); nd.image=im; nt.nodes.active=nd
    nt.links.new(src[k],em.inputs[0]); sc.cycles.samples={'ao':16,'edge':16}.get(k,1)
    for o in sc.objects: o.select_set(o in real)
    for o in real:   # one after the other into the same picture
        C.view_layer.objects.active=o
        for q in sc.objects: q.select_set(q is o)
        bpy.ops.object.bake(type='EMIT',margin=0,use_clear=False)
    a=np.empty(RES*RES*4,np.float32); im.pixels.foreach_get(a); a=a.reshape(RES,RES,4)[::-1,:,:3]
    if k in('ao','edge'): a=a[...,0]
    np.save(f'{S}/h_{k}_{RES}.npy',a); print(k,round(time.time()-t,1),float(a[a>-9000].min()),float(a.max()),float((a>-9000).mean()))
