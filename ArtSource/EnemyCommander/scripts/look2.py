# look2.py (made by mk2l.py) body.npz out.jpg views WxH : the commander in colour. env: SUB head detail, SPP, POSE=rest|stand, HEAD=0 leaves the head out
import bpy,sys,os,math,time,numpy as np; t0=time.time(); HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.append(HERE+'/..'); bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data; S=bpy.context.scene
from mathutils import Vector; from PIL import Image; from npx import *; import mats; from mats import attrn,math_
z=np.load(sys.argv[1]); out=sys.argv[2]; views=sys.argv[3].split(','); RW,RH=[int(x) for x in sys.argv[4].split('x')]; V=z['v'].astype(float); Fc=z['f']; p=z['p']; ax=z['aux'].astype(float); n=len(V); POSE=os.environ.get('POSE','stand'); x,y,zz=V.T
def nrm_(V,Fc):
    a,b,c=(V[Fc[:,i]] for i in range(3)); g=np.cross(b-a,c-a); N=np.stack([np.bincount(Fc.ravel(),np.repeat(g[:,k],3),len(V)) for k in range(3)],1); return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
N=nrm_(V,Fc); PUR=np.array([.043,.012,.098]); RED=np.array([.270,.010,.016]); LIN=RED; SU=np.array([.030,.024,.042]); YEL=np.array([.80,.42,.018]); GOLD=np.array([.78,.46,.10])
nz=noise(V,.07,4,seed=3); nf=noise(V,.6,3,seed=4); col=np.zeros((n,3)); ro=np.full(n,.8); me_=np.zeros(n); cl=np.zeros(n)
def put(k,c,r,m=0.,w=0.): i=p==k; col[i]=c; ro[i]=r; me_[i]=m; cl[i]=w
put(0,PUR,.82,0,1); put(1,PUR*.80,.80,0,1); put(2,PUR*.80,.80,0,1); put(3,SU,.70,0,.7); put(4,SU*1.15,.62,0,.5); put(5,(.62,.60,.63),.74,0,.10); put(6,(.330,.012,.018),.42,0,.45); put(7,SU*.55,.72,0,.7); put(8,(.010,.009,.012),.30); put(9,(.008,.007,.009),.5); put(10,(.016,.011,.012),.42); put(11,GOLD,.27,1.); put(12,(.020,.020,.024),.38,.6); put(13,PUR,.82,0,1); put(14,GOLD,.27,1.); put(15,(.013,.010,.014),.34,0,.12); put(16,(.014,.010,.012),.38,0,.1); put(17,PUR*.9,.80,0,1); put(3,(.020,.013,.034),.58,0,.5); put(7,(.017,.013,.024),.80,0,.8); put(8,(.010,.008,.011),.26); put(1,RED*.62,.52,0,.35)
from design import part  # (keeps the same modules)
ctr=np.stack([0*x,0*x+.6,zz],1); rad=((V-ctr)*N).sum(1); s_=np.sign(x); 
import body_w as bw
aw=bw.arm_w(V)*np.isin(p,(5,15)); Nw=(V[:,0]*N[:,0]+(V[:,1]-.6)*N[:,1]); inner=((p==0)&(Nw<0)&(ax>.25))|((p==2)&(V[:,0]*N[:,0]+(V[:,1]-1.4)*N[:,1]<0)&(ax>.25)); sx=np.where(p==13,(V[:,0]-np.sign(x)*np.interp(zz,[83,112,141],[34,30.6,22.6]))*N[:,0]+(V[:,1]-np.interp(zz,[83,112,141],[8.6,5.6,2.6]))*N[:,1],1.); inner=inner|((p==13)&(sx<0)&(ax>.25)&(zz<98))
col[inner]=LIN; ro[inner]=.42; cl[inner]=.15
pip=np.zeros(n)
pip=np.where((p==0),ss(1.05,.90,ax)*(ax>-.5),pip); pip=np.where(p==1,ss(.70,.58,ax),pip); pip=np.where(p==2,ss(1.0,.85,ax),pip); pip=np.where((p==13)&~inner,np.maximum(ss(1.15,1.0,ax),ss(6.2,6.35,ax)*ss(7.3,7.15,ax)),pip); pip=np.where((p==3)&(zz>112),ss(.55,.42,ax),pip); pip=np.where(p==15,ss(.75,.62,ax),pip); pip=np.where(p==8,ss(.85,.70,ax),pip)
l,b_,r_,L1,L2,_s=bw.armc(V); cuff=np.zeros(n,bool); d1=l-(L1+L2-1.2); pip=np.where(cuff,np.maximum(ss(-1.1,-.95,d1),ss(-7.2,-7.05,d1)*ss(-6.2,-6.35,d1)),pip)
seam=np.zeros(n); seam=np.where(cuff,ss(.13,.03,np.abs(d1+8.0)),seam); seam=np.where((p==0)&~inner,ss(.14,.03,np.abs(ax-1.8)),seam); seam=np.where(p==3,np.maximum(ss(.10,.03,np.abs(np.abs(x)-6.6-.05*(zz-110))),ss(.10,.03,np.abs(x)))*(np.abs(y-.6)>2),seam); seam=np.where(p==16,ss(.07,.02,np.abs(ax-.28))*.7*(zz>100),seam); seam=np.where((p==0)&~inner,np.maximum(seam,ss(.13,.03,np.abs(np.abs(x)-13.5-.1*np.maximum(118-zz,0)))*(y>2)*.7),seam); seam=np.where((p==4)|(p==3),ss(.10,.03,np.abs(ax-.42))*.5,seam); seam=np.where((p==0)&(aw<.5)&(y>2)&(zz>78),np.maximum(seam,ss(.13,.03,np.abs(x))*.6),seam); seam=np.where((p==5),ss(.08,.02,np.abs(ax-.35))*.35,seam)
import scipy.sparse as sp_; e0=np.concatenate([Fc[:,[0,1]],Fc[:,[1,2]],Fc[:,[2,0]]]); G_=sp_.coo_matrix((np.ones(len(e0)*2),(np.r_[e0[:,0],e0[:,1]],np.r_[e0[:,1],e0[:,0]])),shape=(n,n)).tocsr(); dg=np.maximum(np.asarray(G_.sum(1)).ravel(),1)
for _ in range(5): pip=.4*pip+.6*(G_@pip)/dg
pip=ss(.25,.75,pip)
nz=np.where(p==5,nz*.25,nz); col*=(1+.22*nz+.12*nf)[:,None]; col=col*(1-pip[:,None])+YEL*(1+.12*nf)[:,None]*pip[:,None]; ro=ro*(1-pip)+.55*pip; col*=(1-.65*seam)[:,None]
ga=(p==5)&(np.abs(ax-20)<9)&(ax-20<.05); col[ga]=(.014,.010,.012); ro[ga]=.38; cl[ga]=.1; ge=(p==5)&(ax<30)&(np.abs(ax-20+.02)<.16)&(zz<148); col[ge]=YEL*.9; ro[ge]=.5
L12=L1+L2; gr=(p==15)&(np.abs(np.abs(b_)-math.pi)<.24)&(ax>1.0); col[gr]=RED*.9; ro[gr]=.36                  # a red strip on the outside of the gauntlets
B_=bw.B; toe=np.zeros(n)
for s1,q1 in((1,'l'),(-1,'r')):
    an,bl=B_('foot_'+q1),B_('ball_'+q1); dr=bw.un(np.array([(bl-an)[0],(bl-an)[1],0])); he=np.array([an[0],an[1],0])-dr*6.2; t_=(V-he)@dr; m_=(p==8)&(x*s1>0)&(zz<12); toe[m_]=ss(20.8,21.0,t_[m_]+.35*np.abs((V[m_]-he)@np.array([-dr[1],dr[0],0])))
    kx=np.abs(x)-np.interp(zz,[8,50,93],[14.1,12.3,10]); st_=(p==7)&(x*s1>0)&(kx>1)&(zz>30); w_=np.abs(y+.3-.02*(zz-50)); col=np.where((st_&(w_<.85))[:,None],RED*.75,col); col=np.where((st_&(np.abs(w_-1.05)<.2))[:,None],YEL*.8,col)
g1=toe>.5; col[g1]=GOLD; ro[g1]=.24; me_[g1]=1; cl[g1]=0; rg_=(p==8)&(np.abs(zz-12.6-.3*y*.2)<1.2)*1>0
hl=(p==9)&(zz>1.0)&(zz<1.3); tq=p==6; st=(np.sin((x+zz*.62)*2*math.pi/2.3)>.72)&tq; col[st]=np.array([.150,.006,.010])            # thin purple stripes on the tie
low=ss(16,3,zz)*(np.isin(p,[7,8,9]))*.30*ss(-.2,.4,nz); col=col*(1-low[:,None])+np.array([.045,.040,.038])*low[:,None]; col=np.clip(col,.002,1)
if os.environ.get('DUMP'): np.savez(os.environ['DUMP'],V=V.astype(np.float32),N=N.astype(np.float32),p=p.astype(np.int8),A=np.concatenate([col,ro[:,None],me_[:,None],cl[:,None]],1).astype(np.float32)); print('dumped'); sys.exit()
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
DL=posing.deltas('rest') if POSE=='rest' else stand(); NB=skinw.NB; GI=skinw.GI
e=np.concatenate([Fc[:,[0,1]],Fc[:,[1,2]]])
def weights():
    st=max(1,int(n/110000)); I=np.arange(0,n,st); W0=skinw.sw(V[I]).astype(np.float32); from scipy.spatial import cKDTree
    W=np.zeros((n,len(NB)),np.float32); 
    for ks in((0,1,2,13,14,17),(3,4,5,6,10,11,12,15,16),(7,),(8,9)):
        m=np.isin(p,ks); 
        if not m.any(): continue
        J=I[m[I]]; w0=W0[np.searchsorted(I,J)]; k=cKDTree(V[J]); d,j=k.query(V[m],k=6,workers=4); w=(1/np.maximum(d,.02)**2).astype(np.float32); w/=w.sum(1,keepdims=True); mi=np.where(m)[0]
        for c_ in range(0,len(mi),200000): sl=slice(c_,c_+200000); W[mi[sl]]=(w0[j[sl]]*w[sl][...,None]).sum(1)
    m=np.isin(p,(0,1,13,14,17)); tt=ss(74,112,zz[m]); tn=ss(147,153,zz[m])*.0; W[m]=0; I_m=np.where(m)[0]; W[I_m,GI['spine_04']]=.25+.75*tt; W[I_m,GI['pelvis']]=.75*(1-tt)          # the coat hangs from the shoulders, the arms don't move it
    m=np.isin(p,(3,4,6,10,12)); m=m|((p==11)&(zz>84)&(zz<119)); t=ss(106,98,zz)[:,None]*m[:,None]; t=t.astype(np.float32); W*=(1-t); W[:,GI['pelvis']]+=t[:,0]
    m=np.isin(p,(10,12))|((p==11)&(np.abs(x)<8.5)&(y<0)&(zz<107)&(zz>84)); W[m]=0; W[np.where(m)[0],GI['pelvis']]=1
    m=((p==11)&(zz>107))|(p==6)|((p==16)&(zz>90)); W[m]=skinw.sw(np.c_[x[m]*.55,y[m],zz[m]])
    m=p==15; c0=np.where(p==5)[0][::4]; kc=cKDTree(V[c0]); W[m]=0; W[np.where(m&(x>0))[0],GI['lowerarm_l']]=1; W[np.where(m&(x<0))[0],GI['lowerarm_r']]=1
    m=p==2; W[m]=0; tt=ss(149,158,zz[m]); W[np.where(m)[0],GI['spine_04']]=1-.55*tt; W[np.where(m)[0],GI['neck_01']]=.55*tt
    m=(p==5)&(zz>146.5)&(np.hypot(x,y-1)<8.6); tt=ss(148.5,155,zz[m]); W[m]=0; W[np.where(m)[0],GI['spine_04']]=1-.75*tt; W[np.where(m)[0],GI['neck_01']]=.75*tt
    return W/np.maximum(W.sum(1,keepdims=True),1e-9)
sys.path.insert(0,HERE)
if POSE!='rest': W=weights(); Mb=np.stack([DL[q] for q in NB]).astype(np.float32); V=np.concatenate([posing.lbs(V[c_:c_+200000],np.einsum('vb,bij->vij',W[c_:c_+200000],Mb)) for c_ in range(0,n,200000)]); del W
print('posed',round(time.time()-t0,1))
def mesh(name,v,f):
    me=D.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index',np.asarray(f,np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,len(f)*3,3,dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth(); o=D.objects.new(name,me); S.collection.objects.link(o); return o
o=mesh('body',V,Fc); at=o.data
for nme,a in(('Ro',ro),('Me',me_),('Cl',cl)): q=at.attributes.new(nme,'FLOAT','POINT'); q.data.foreach_set('value',np.asarray(a,np.float32))
q=at.attributes.new('Col','FLOAT_COLOR','POINT'); q.data.foreach_set('color',np.concatenate([col,np.ones((n,1))],1).astype(np.float32).ravel()); q=at.attributes.new('P0','FLOAT_VECTOR','POINT'); q.data.foreach_set('vector',z['v'].astype(np.float32).ravel())
def cloth():
    m=D.materials.new('cloth'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; nd=nt.nodes.new; L=nt.links.new; P0=attrn(nt,'P0','Vector'); L(attrn(nt,'Ro'),b.inputs['Roughness']); L(attrn(nt,'Me'),b.inputs['Metallic'])
    def ns(sc,d=3.): a=nd('ShaderNodeTexNoise'); a.inputs['Scale'].default_value=sc; a.inputs['Detail'].default_value=d; L(P0,a.inputs['Vector']); return a.outputs[0]
    f1,f2=ns(9.,4.),ns(2.2,4.); mr=math_(nt,'MULTIPLY_ADD',math_(nt,'MULTIPLY',attrn(nt,'Cl'),math_(nt,'SUBTRACT',f1,.5)),.9,1.); vm=nd('ShaderNodeVectorMath'); vm.operation='SCALE'; L(attrn(nt,'Col','Color'),vm.inputs[0]); L(mr,vm.inputs[3]); L(vm.outputs[0],b.inputs['Base Color'])
    bu=nd('ShaderNodeBump'); bu.inputs['Distance'].default_value=.06; L(math_(nt,'MULTIPLY_ADD',attrn(nt,'Cl'),.55,.03),bu.inputs['Strength']); L(math_(nt,'MULTIPLY_ADD',f2,1.4,f1),bu.inputs['Height']); L(bu.outputs[0],b.inputs['Normal'])
    L(math_(nt,'MULTIPLY',attrn(nt,'Cl'),.12),b.inputs['Sheen Weight']); b.inputs['Sheen Roughness'].default_value=.4; return m
at.materials.append(cloth())
# ---- head, hands
if os.environ.get('HEAD','1')=='1':
    import sculpt,face,cards; H=face.head(int(os.environ.get('SUB',3))); K=face.knot(); exec(open(HERE+'/headparts.py').read()); CA=cards.build(H,UL); grow([H,CA]+K+EYES+GOLDS); MG0=D.materials.new('gold'); MG0.use_nodes=True; b0=MG0.node_tree.nodes['Principled BSDF']; b0.inputs['Base Color'].default_value=(.78,.46,.10,1); b0.inputs['Metallic'].default_value=1; b0.inputs['Roughness'].default_value=.25; [g.data.materials.append(MG0) for g in GOLDS]; MS=mats.skinhair(); ME=mats.plain(); CA.data.materials.append(mats.cards(HERE+'/tex/hair.png')); H.data.materials.append(MS); [k.data.materials.append(MS) for k in K]; [k.data.materials.append(ME) for k in EYES]
    for ob in [H,CA]+K+EYES+GOLDS:
        co,_,_=sculpt.arr(ob.data); W=np.zeros((len(co),len(NB))); q=co[:,2]; t1=ss(148,154,q); t2=ss(153,159,q); t3=ss(156.5,162.5,q+.55*np.clip(-co[:,1]-2,0,6)) if ob is H else np.ones(len(co)); W[:,GI['head']]=t3; W[:,GI['neck_02']]=(1-t3)*t2; W[:,GI['neck_01']]=(1-t3)*(1-t2)*t1; W[:,GI['spine_04']]=(1-t3)*(1-t2)*(1-t1)
        if ob is H: sculpt.setco(ob.data,posing.lbs(co,posing.blend(W,NB,DL)))
        else: M=DL['head']; ob.data.transform(__import__('mathutils').Matrix(M.tolist())); ob.data.update()
    MG=D.materials.new('glove'); MG.use_nodes=True; nt=MG.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.011,.009,.012,1); b.inputs['Roughness'].default_value=.40; no=nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=2.6; no.inputs['Detail'].default_value=5; tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],no.inputs['Vector']); bu=nt.nodes.new('ShaderNodeBump'); bu.inputs['Distance'].default_value=.12; bu.inputs['Strength'].default_value=.5; nt.links.new(no.outputs[0],bu.inputs['Height']); nt.links.new(bu.outputs[0],b.inputs['Normal'])
    R=sculpt.R
    for k in(2,3):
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
VW={'front':((0,0,92),900,-14,3,145),'fr2':((0,0,92),900,32,4,145),'back':((0,0,92),900,158,6,145),'side':((0,0,92),900,-90,3,145),'head':((0,-2,163),420,-20,1,260),'headf':((0,-2,163),420,0,0,260),'headb':((0,2,160),420,150,8,230),'chest':((0,-2,133),420,-12,3,170),'hip':((-6,-4,98),420,-28,3,190),'feet':((0,0,18),500,-30,8,170)}
sp=lambda a,e:Vector((math.sin(math.radians(a))*math.cos(math.radians(e)),-math.cos(math.radians(a))*math.cos(math.radians(e)),math.sin(math.radians(e))))
def light(size,c): l=D.lights.new('L','AREA'); l.size=size; l.color=c; o=D.objects.new('L',l); S.collection.objects.link(o); return o
cam=D.objects.new('C',D.cameras.new('C')); S.collection.objects.link(cam); S.camera=cam; cam.data.clip_end=9999; VW.update(head=((1,-2,160),420,-20,2,190)); ims=[]; K_=[light(s_,c_) for s_,c_ in((240,(1,.97,.93)),(170,(.78,.86,1)),(150,(.95,.9,1)))]
for v in views:
    c_,d,az,el,ln=VW[v]; c_=Vector(c_); cam.location=c_+sp(az,el)*d; cam.rotation_euler=(c_-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.lens=ln
    for l,(a,e_,pw) in zip(K_,((az-42,38,5.6e6),(az+140,32,5.5e6),(az+62,14,1.7e6))): l.location=c_+sp(a,e_)*750; l.rotation_euler=(c_-l.location).to_track_quat('-Z','Y').to_euler(); l.data.energy=pw*.5
    S.render.filepath=os.path.abspath(out+'_t.png'); bpy.ops.render.render(write_still=True); ims.append(Image.open(out+'_t.png').convert('RGB').copy())
sh=Image.new('RGB',(RW*len(ims),RH)); [sh.paste(i,(RW*k,0)) for k,i in enumerate(ims)]; sh.save(out,quality=90); print('done',round(time.time()-t0,1))
