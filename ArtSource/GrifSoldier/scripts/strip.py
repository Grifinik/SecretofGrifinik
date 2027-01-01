# strip.py ANIM out.jpg t,t,.. az,el,dist,z [cellW x cellH] : the game mesh with its game textures in the poses of an animation, side by side
import bpy,sys,math,os,pickle,numpy as np; from PIL import Image; from view import *; from rig_ import SK,qr,qm,qi
an,out,ts,vw=sys.argv[1:5]; ts=[float(x) for x in ts.split(',')]; az,el,dist,cz=[float(x) for x in vw.split(',')]; CW,CH=[int(x) for x in (sys.argv[5] if len(sys.argv)>5 else '420x620').split('x')]; K=1.055; EM=float(os.environ.get('EM',1.)); spp=int(os.environ.get('SPP',10)); DIM=os.environ.get('DIM')
z=np.load('work/low.npz'); V,F,W,UV,p,B=z['v']/K,z['f'],z['w'],z['uv'],z['p'],[str(b) for b in z['bones']]; M=np.array([1,-1,1.]); sold=p[F[:,0]]<3
def rm(q): x,y,z_,w=q; return np.array([[1-2*(y*y+z_*z_),2*(x*y-z_*w),2*(x*z_+y*w)],[2*(x*y+z_*w),1-2*(x*x+z_*z_),2*(y*z_-x*w)],[2*(x*z_-y*w),2*(y*z_+x*w),1-2*(x*x+y*y)]])
rows=pickle.load(open('work/anims.pkl','rb'))[an]; Vm=V*M
def pose(r):
    o=np.zeros_like(V); fw=np.array([0,r['fwd'] if os.environ.get('WORLD') else 0,0])
    for i,b in enumerate(B):
        w=W[:,i:i+1]
        if w.max()<=0: continue
        R=rm(r['rot'][b])@rm(SK.W[b][0]).T; o+=w*((Vm-SK.W[b][1])@R.T+r['pos'][b]+fw)
    c,s,e=r['sword']; e=e-s*(e@s); e/=np.linalg.norm(e); X=np.stack([e,s,np.cross(e,s)],1); q=p==3; o[q]=(V[q])@X.T+c+fw; return o*M     # the sword: its Y along the blade, its X the edge
o=mesh('k',V,F); me=o.data; uv=me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv',UV.astype(np.float32).ravel()); m=D.materials.new('k'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; me.materials.append(m)
def tex(f,c): n=nt.nodes.new('ShaderNodeTexImage'); n.image=D.images.load(os.path.abspath(f'final/GrifSoldier_{f}.png')); n.image.colorspace_settings.name='sRGB' if c else 'Non-Color'; return n.outputs[0]
for f,i,c in(('BaseColor','Base Color',1),('Roughness','Roughness',0),('Metallic','Metallic',0),('Emissive','Emission Color',1)): nt.links.new(tex(f,c),b.inputs[i])
nm=nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map='UVMap'; nt.links.new(tex('Normal',0),nm.inputs['Color']); nt.links.new(nm.outputs[0],b.inputs['Normal']); b.inputs['Emission Strength'].default_value=4.2*EM
g=mesh('g',np.array([[-3000,-3000,0],[3000,-3000,0],[3000,3000,0],[-3000,3000,0.]]),np.array([[0,1,2],[0,2,3]])); g.data.materials.append(mat('gm',(.10,.105,.115),.6))
for i in range(-12,13): q=mesh('l',np.array([[-600,i*50-.6,.1],[600,i*50-.6,.1],[600,i*50+.6,.1],[-600,i*50+.6,.1]]),np.array([[0,1,2],[0,2,3]])); q.data.materials.append(mat('lm',(.02,.02,.022),.8))
w=D.worlds.new('W'); S.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(.45,.5,.6,1); bg.inputs[1].default_value=.12 if DIM else .55
S.render.engine='CYCLES'; S.cycles.samples=spp; S.cycles.use_denoising=True; S.cycles.max_bounces=3; S.render.use_persistent_data=True; S.render.threads_mode='FIXED'; S.render.threads=int(os.environ.get('THR',4)); S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
sp=lambda a,e:Vector((math.sin(math.radians(a))*math.cos(math.radians(e)),-math.cos(math.radians(a))*math.cos(math.radians(e)),math.sin(math.radians(e))))
c_=Vector((0,0,cz)); cam=D.objects.new('C',D.cameras.new('C')); S.collection.objects.link(cam); S.camera=cam; cam.location=c_+sp(az,el)*dist; cam.rotation_euler=(-sp(az,el)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=float(os.environ.get('LENS',70)); cam.data.clip_end=9999
for a,e,pw in((az-50,45,2.6e6),(az+130,35,3.0e6)): light(c_+sp(a,e)*700,c_,220,pw*(.12 if DIM else .5),(.85,.9,1))
S.render.resolution_x,S.render.resolution_y=CW,CH; S.render.filepath=os.path.abspath(out+'_t.png'); ims=[]
for t in ts:
    r=rows[min(len(rows)-1,int(round(t*30)))]; me.vertices.foreach_set('co',pose(r).astype(np.float32).ravel()); me.update(); bpy.ops.render.render(write_still=True); ims.append(Image.open(out+'_t.png').convert('RGB').copy())
cols=int(os.environ.get('COLS',min(6,len(ims)))); rw=-(-len(ims)//cols); sh=Image.new('RGB',(CW*cols,CH*rw))
for i,im in enumerate(ims): sh.paste(im,(CW*(i%cols),CH*(i//cols)))
sh.save(out,quality=88)
