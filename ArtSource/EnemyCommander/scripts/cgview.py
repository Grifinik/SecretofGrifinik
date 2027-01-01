# cgview.py out.jpg views WxH : the commander's game version with her textures (made from look2.py). env POSE=rest|stand|lunge|calm|aim, HEAD, SPP
import bpy,sys,os,math,time,numpy as np; t0=time.time(); HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.append(HERE+'/..'); bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data; S=bpy.context.scene
from mathutils import Vector; from PIL import Image; from npx import *; import mats; from mats import attrn,math_
z=np.load('game/work/low.npz'); out=sys.argv[1]; views=sys.argv[2].split(','); RW,RH=[int(q) for q in sys.argv[3].split('x')]; V=z['v'].astype(float); Fc=z['f']; p=z['p']; n=len(V); POSE=os.environ.get('POSE','stand'); x,y,zz=V.T
# ---- pose
import posing,skinw
def stand():      # upright, feet closer, arms hanging, the left one a little bent; chin up
    D_={k:v.copy() for k,v in posing.deltas('rest').items()}; SG=posing.SG; kids={}
    for n_,p_ in posing.PAR.items(): kids.setdefault(p_,[]).append(n_)
    def sub(n_): r=[n_]; [r.extend(sub(k)) for k in kids.get(n_,[])]; return r
    pos=lambda n_:(D_[n_]@np.r_[SG[:3,:3]@np.array(posing.RB[n_]['world']['translation_cm']),1])[:3]
    def rot(n_,ax_,deg):
        ax_=np.array(ax_,float); ax_/=np.linalg.norm(ax_); c=pos(n_); a_=math.radians(deg); K=np.array([[0,-ax_[2],ax_[1]],[ax_[2],0,-ax_[0]],[-ax_[1],ax_[0],0]]); R_=np.eye(3)+math.sin(a_)*K+(1-math.cos(a_))*K@K; M=np.eye(4); M[:3,:3]=R_; M[:3,3]=c-R_@c
        for k in sub(n_): D_[k]=M@D_[k]
    def aim(n_,child,d): v=pos(child)-pos(n_); v/=np.linalg.norm(v); d=np.array(d,float); d/=np.linalg.norm(d); c=np.cross(v,d); rot(n_,c,math.degrees(math.atan2(np.linalg.norm(c),v@d)))
    X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
    for sd,k,ua,fa,tw in(('l',1,(.17,-.03,-1),(.02,-.55,-1),-16),('r',-1,(-.16,.02,-1),(-.03,-.34,-1),14)):
        rot('clavicle_'+sd,Y,k*3); aim('upperarm_'+sd,'lowerarm_'+sd,ua); aim('lowerarm_'+sd,'hand_'+sd,fa); rot('hand_'+sd,Z,k*22); rot('hand_'+sd,X,14)
    # her weight on the right leg, the left foot a little forward and out
    for sd,k,t in(('l',1,(9.8,-8.5)),('r',-1,(-8.2,1.6))):
        h=pos('thigh_'+sd); tgt=np.array([t[0],t[1],pos('foot_'+sd)[2]+.6]); la=np.linalg.norm(pos('calf_'+sd)-h); lb=np.linalg.norm(pos('foot_'+sd)-pos('calf_'+sd)); d=tgt-h; L=min(np.linalg.norm(d),(la+lb)*.9995); q=d/np.linalg.norm(d); x_=(la*la+L*L-lb*lb)/(2*L); hh=math.sqrt(max(0,la*la-x_*x_)); pv=np.array([k*.18,-1,0.]); pv-=q*(pv@q); pv/=np.linalg.norm(pv); kn=h+q*x_+pv*hh; F0=D_['foot_'+sd][:3,:3].copy()
        aim('thigh_'+sd,'calf_'+sd,kn-h); aim('calf_'+sd,'foot_'+sd,h+q*L-kn); M=np.eye(4); c=pos('foot_'+sd); M[:3,:3]=F0@D_['foot_'+sd][:3,:3].T; M[:3,3]=c-M[:3,:3]@c
        for n_ in sub('foot_'+sd): D_[n_]=M@D_[n_]
        if sd=='l': rot('foot_l',Z,16)
        else: rot('foot_r',Z,-6)
    rot('spine_02',Z,3); rot('neck_01',Z,-9); rot('head',Z,-9); rot('head',X,-2.5); print('hands',np.round(pos('hand_l'),1),np.round(pos('hand_r'),1),'feet',np.round(pos('foot_l'),1),np.round(pos('foot_r'),1)); return D_
import pickle; NB=[str(q) for q in z['bones']]; GI={q:i for i,q in enumerate(NB)}
if POSE in('rest','stand','kade'): DL=posing.deltas(POSE) if POSE!='stand' else stand()
else:
    Rq=pickle.load(open('../work/'+POSE+'.pkl','rb')); DL={}
    for k,(r_,p0,p1) in Rq.items(): M=np.eye(4); M[:3,:3]=r_; M[:3,3]=p1-r_@p0; S_=np.diag([1,-1,1,1.]); DL[k]=S_@M@S_
    for q in NB: DL.setdefault(q,DL.get(posing.PAR.get(q),np.eye(4)))
V=posing.lbs(V,posing.blend(z['w'].astype(float),NB,DL))
def mesh(name,v,f):
    me=D.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index',np.asarray(f,np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,len(f)*3,3,dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth(); o=D.objects.new(name,me); S.collection.objects.link(o); return o
o=mesh('body',V,Fc); o.data.uv_layers.new(name='UVMap').data.foreach_set('uv',z['uv'].astype(np.float32).ravel()); m=D.materials.new('m'); m.use_nodes=True; nt=m.node_tree; b_=nt.nodes['Principled BSDF']; L=nt.links.new
def tex(nm,cs): q=nt.nodes.new('ShaderNodeTexImage'); q.image=D.images.load(os.path.abspath(f'game/final/EnemyCommander_{nm}.png')); q.image.colorspace_settings.name='sRGB' if cs else 'Non-Color'; return q.outputs[0]
L(tex('BaseColor',1),b_.inputs['Base Color']); L(tex('Roughness',0),b_.inputs['Roughness']); L(tex('Metallic',0),b_.inputs['Metallic']); nm=nt.nodes.new('ShaderNodeNormalMap'); L(tex('Normal',0),nm.inputs['Color']); L(nm.outputs[0],b_.inputs['Normal']); o.data.materials.append(m)
# ---- head, hands
if os.environ.get('HEAD','1')=='1':
    import sculpt,face,cards; H=face.head(int(os.environ.get('SUB',3))); K=face.knot(); exec(open(HERE+'/headparts.py').read()); CA=cards.build(H,UL); grow([H,CA]+K+EYES+GOLDS); MG0=D.materials.new('gold'); MG0.use_nodes=True; b0=MG0.node_tree.nodes['Principled BSDF']; b0.inputs['Base Color'].default_value=(.78,.46,.10,1); b0.inputs['Metallic'].default_value=1; b0.inputs['Roughness'].default_value=.25; [g.data.materials.append(MG0) for g in GOLDS]; MS=mats.skinhair(); ME=mats.plain(); CA.data.materials.append(mats.cards(HERE+'/tex/hair.png')); H.data.materials.append(MS); [k.data.materials.append(MS) for k in K]; [k.data.materials.append(ME) for k in EYES]
    for ob in [H,CA]+K+EYES+GOLDS:
        co,_,_=sculpt.arr(ob.data); W=np.zeros((len(co),len(NB))); q=co[:,2]; t1=ss(148,154,q); t2=ss(153,159,q); t3=ss(156.5,162.5,q+.55*np.clip(-co[:,1]-2,0,6)) if ob is H else np.ones(len(co)); W[:,GI['head']]=t3; W[:,GI['neck_02']]=(1-t3)*t2; W[:,GI['neck_01']]=(1-t3)*(1-t2)*t1; W[:,GI['spine_04']]=(1-t3)*(1-t2)*(1-t1)
        if ob is H: sculpt.setco(ob.data,posing.lbs(co,posing.blend(W,NB,DL)))
        else: M=DL['head']; ob.data.transform(__import__('mathutils').Matrix(M.tolist())); ob.data.update()
    MG=D.materials.new('glove'); MG.use_nodes=True; nt=MG.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.011,.009,.012,1); b.inputs['Roughness'].default_value=.40; no=nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=2.6; no.inputs['Detail'].default_value=5; tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],no.inputs['Vector']); bu=nt.nodes.new('ShaderNodeBump'); bu.inputs['Distance'].default_value=.12; bu.inputs['Strength'].default_value=.5; nt.links.new(no.outputs[0],bu.inputs['Height']); nt.links.new(bu.outputs[0],b.inputs['Normal'])
    R=sculpt.R
    for k in():
        ii=np.where(sculpt.LAB==k)[0]; F=[R['f'][i] for i in ii]; us=sorted({i for q in F for i in q}); ix={i:m for m,i in enumerate(us)}; v=np.array([R['v'][i] for i in us],float); W=skinw.sw(v)
        for nme,w in R['hw'].items():
            if nme.endswith('_l' if k==2 else '_r') and nme in GI: pass
        W=np.zeros((len(us),len(NB)))
        for nme,w in R['hw'].items():
            if nme in GI: W[:,GI[nme]]+=np.asarray(w)[us]
        W/=np.maximum(W.sum(1,keepdims=True),1e-9); v2=posing.lbs(v,posing.blend(W,NB,DL)); me=D.meshes.new('g'); me.from_pydata(v2.tolist(),[],[[ix[i] for i in q] for q in F]); me.shade_smooth(); ob=D.objects.new('g',me); S.collection.objects.link(ob); me.materials.append(MG); q=ob.modifiers.new('d','DISPLACE'); q.strength=.16; q.mid_level=0; q=ob.modifiers.new('s','SUBSURF'); q.levels=q.render_levels=2
print('scene',round(time.time()-t0,1))
zmin=min((V[:,2]).min(),0); gr=mesh('ground',np.array([[-3000,-3000,zmin],[3000,-3000,zmin],[3000,3000,zmin],[-3000,3000,zmin]]),np.array([[0,1,2],[0,2,3]])); mg=D.materials.new('gm'); mg.use_nodes=True; mg.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.10,.10,.115,1); mg.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.55; gr.data.materials.append(mg)
w=D.worlds.new('W'); S.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(.42,.46,.56,1); bg.inputs[1].default_value=.34
S.render.engine='CYCLES'; S.cycles.samples=int(os.environ.get('SPP',12)); S.cycles.use_denoising=True; S.cycles.max_bounces=4; S.cycles.transparent_max_bounces=40; S.render.use_persistent_data=True; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.render.resolution_x,S.render.resolution_y=RW,RH
VW={'cf':((-5,-7,151),420,-30,14,620),'cf2':((5,-7,151),420,30,14,620),'cf3':((-8,-4,151),420,-70,25,620),'cb':((0,8,150),420,175,22,620),'cb2':((7,6,150),420,130,26,620),'arm':((-30,-2,122),420,-60,12,230),'arm2':((30,-2,122),420,60,12,230),'sh':((0,2,148),420,-35,42,260),'shb':((0,2,148),420,160,32,240),'front':((0,0,92),900,-14,3,145),'fr2':((0,0,92),900,32,4,145),'back':((0,0,92),900,158,6,145),'side':((0,0,92),900,-90,3,145),'head':((0,-2,163),420,-20,1,260),'headf':((0,-2,163),420,0,0,260),'headb':((0,2,160),420,150,8,230),'chest':((0,-2,133),420,-12,3,170),'hip':((-6,-4,98),420,-28,3,190),'feet':((0,0,18),500,-30,8,170)}
sp=lambda a,e:Vector((math.sin(math.radians(a))*math.cos(math.radians(e)),-math.cos(math.radians(a))*math.cos(math.radians(e)),math.sin(math.radians(e))))
def light(size,c): l=D.lights.new('L','AREA'); l.size=size; l.color=c; o=D.objects.new('L',l); S.collection.objects.link(o); return o
cam=D.objects.new('C',D.cameras.new('C')); S.collection.objects.link(cam); S.camera=cam; cam.data.clip_end=9999; VW.update(head=((1,-2,160),420,-20,2,190)); ims=[]; K_=[light(s_,c_) for s_,c_ in((240,(1,.97,.93)),(170,(.78,.86,1)),(150,(.95,.9,1)))]
for v in views:
    c_,d,az,el,ln=VW[v]; c_=Vector(c_); cam.location=c_+sp(az,el)*d; cam.rotation_euler=(c_-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.lens=ln
    for l,(a,e_,pw) in zip(K_,((az-42,38,5.6e6),(az+140,32,5.5e6),(az+62,14,1.7e6))): l.location=c_+sp(a,e_)*750; l.rotation_euler=(c_-l.location).to_track_quat('-Z','Y').to_euler(); l.data.energy=pw*.5
    S.render.filepath=os.path.abspath(out+'_t.png'); bpy.ops.render.render(write_still=True); ims.append(Image.open(out+'_t.png').convert('RGB').copy())
sh=Image.new('RGB',(RW*len(ims),RH)); [sh.paste(i,(RW*k,0)) for k,i in enumerate(ims)]; sh.save(out,quality=90); print('done',round(time.time()-t0,1))
