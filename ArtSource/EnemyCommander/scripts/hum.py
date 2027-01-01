# the General's head and hands from the CC0 MakeHuman base mesh, fitted to Manny's bones -> w/human.pkl
import numpy as np, gzip, json, struct, os, pickle, sys
S='/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad/'; M=S+'anny/x/anny/data/mpfb2/'; A=S+'ara/x/package/assets/'; HERE=S+'enemy/boss/'
v=[];vt=[];F=[];FT=[];G=[];g=''
for l in open(M+'3dobjs/base.obj'):
    t=l.split()
    if not t: continue
    if t[0]=='v': v.append([float(x) for x in t[1:4]])
    elif t[0]=='vt': vt.append([float(x) for x in t[1:3]])
    elif t[0]=='g': g=t[1]
    elif t[0]=='f': q=[x.split('/') for x in t[1:]]; F.append([int(x[0])-1 for x in q]); FT.append([int(x[1])-1 for x in q]); G.append(g)
v=np.array(v); vt=np.array(vt)
def tgt(n,w):
    global v
    for l in gzip.open(M+'targets/'+n+'.target.gz','rt'):
        t=l.split()
        if len(t)==4 and t[0][0]!='#': v[int(t[0])]+=w*np.array([float(x) for x in t[1:]])
OLD=.0
RC=(('caucasian',.80),('asian',.12),('african',.08))
T=[(f'macrodetails/{r}-female-young',w*(1-OLD)) for r,w in RC]+[(f'macrodetails/{r}-female-old',w*OLD) for r,w in RC]+[('macrodetails/universal-female-young-averagemuscle-averageweight',(1-OLD)*.55),('macrodetails/universal-female-young-averagemuscle-minweight',(1-OLD)*.45),('macrodetails/universal-female-old-averagemuscle-averageweight',OLD),
 ('head/head-oval',.30),('head/head-invertedtriangular',.45),('head/head-fat-decr',.10),('head/head-scale-horiz-decr',.10),('forehead/forehead-scale-vert-decr',.18),
 ('chin/chin-bones-decr',.10),('chin/chin-width-decr',.42),('chin/chin-triangle',.30),('chin/chin-height-decr',.22),('chin/chin-prominent-incr',.04),
 ('nose/nose-scale-vert-decr',.12),('nose/nose-width1-decr',.35),('nose/nose-width2-decr',.42),('nose/nose-width3-decr',.45),('nose/nose-point-width-decr',.30),('nose/nose-nostrils-width-decr',.25),('nose/nose-point-up',.22),('nose/nose-hump-decr',.10),
 ('mouth/mouth-upperlip-volume-incr',.12),('mouth/mouth-lowerlip-volume-incr',.12),('mouth/mouth-cupidsbow-incr',.25),('mouth/mouth-angles-up',.10),('mouth/mouth-scale-horiz-decr',.12),
 ('eyebrows/eyebrows-angle-up',.16),('eyebrows/eyebrows-trans-up',.02),('neck/neck-scale-vert-incr',.12),('neck/neck-scale-horiz-decr',.20)]
for s in 'lr':
    T+=[(f'cheek/{s}-cheek-bones-incr',.22),(f'cheek/{s}-cheek-volume-incr',.12),(f'eyes/{s}-eye-corner2-up',.42),(f'eyes/{s}-eye-height2-incr',.14),(f'eyes/{s}-eye-scale-incr',.34),(f'eyes/{s}-eye-eyefold-up',.05),(f'ears/{s}-ear-scale-decr',.22),(f'ears/{s}-ear-wing-decr',.30)]
T+=[('expression/units/caucasian/eye-left-closure',.03),('expression/units/caucasian/eye-right-closure',.03),('expression/units/caucasian/eyebrows-left-down',.05),('expression/units/caucasian/eyebrows-right-down',.08)]
T+=[(a,float(b)) for a,b in [x.split('=') for x in sys.argv[1:] if '=' in x]]
for n,w in T:
    if os.path.exists(M+'targets/'+n+'.target.gz'): tgt(n,w)
    else: print('!! no target',n)
P=np.stack([v[:,0]*10,-v[:,2]*10,v[:,1]*10],1)
def pack(fn):
    b=gzip.decompress(open(A+fn,'rb').read()); n=struct.unpack('<I',b[4:8])[0]; h=json.loads(b[8:8+n]); o=8+n; r={}
    for a in h['arrays']:
        ty={'Uint32Array':'<u4','Float32Array':'<f4','Uint16Array':'<u2','Uint8Array':'u1','Int32Array':'<i4','Int16Array':'<i2'}[a['type']]; r[a['name']]=np.frombuffer(b,ty,a['length'],o+a['offset'])
    return h,r
def proxy(fn):
    h,r=pack(fn); R=r['refs'].reshape(-1,3).astype(int); W=r['weights'].reshape(-1,3); O=r['offsets'].reshape(-1,3) if 'offsets' in r else np.zeros((len(R),3))
    sc=[abs(v[a][i]-v[b][i])/d for i,(a,b,d) in enumerate(h['meta']['scale'])] if 'scale' in h['meta'] else [1,1,1]
    q=(v[R]*W[:,:,None]).sum(1)+O*np.array(sc); return h,r,np.stack([q[:,0]*10,-q[:,2]*10,q[:,1]*10],1)
B=pickle.load(open(HERE+'w/base.pkl','rb')); mb={k:(np.array(h),np.array(t)) for k,(h,t) in B['bones'].items()}
rig=json.load(open(M+'rigs/standard/rig.game_engine.json')); W=json.load(open(M+'rigs/standard/weights.game_engine.json'))['weights']
cube={}
for i,g in enumerate(G):
    if g.startswith('joint-'): cube.setdefault(g,set()).update(F[i])
def joint(d):
    st=d['strategy']
    if st=='CUBE': return P[sorted(cube[d['cube_name']])].mean(0)
    if st=='MEAN': return P[d['vertex_indices']].mean(0)
    if st=='VERTEX': return P[d['vertex_index']]
rj={k:(joint(r['head']),joint(r['tail'])) for k,r in rig.items()}
N=len(P); wt={k:np.zeros(N) for k in W}
for k,l in W.items():
    for i,w in l: wt[k][i]=w
def kabsch(a,b):
    ca,cb=a.mean(0),b.mean(0); H=(a-ca).T@(b-cb); U,s,Vt=np.linalg.svd(H); d=np.sign(np.linalg.det(Vt.T@U.T)); return Vt.T@np.diag([1,1,d])@U.T
def rot(a,b):
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); v_=np.cross(a,b); c=a@b; K=np.array([[0,-v_[2],v_[1]],[v_[2],0,-v_[0]],[-v_[1],v_[0],0]]); return np.eye(3)+K+K@K/(1+c)
out=P.copy(); lab=np.zeros(N,int)
bodyv=np.array(sorted({j for i,g in enumerate(G) if g=='body' for j in F[i]})); hT=mb['head'][0]; hR=rj['head'][0]
hv=bodyv[(P[bodyv,2]>hR[2]-1)&(np.abs(P[bodyv,0])<9)]; crown=P[hv,2].max(); fr=bodyv[(np.abs(P[bodyv,0])<.4)&(P[bodyv,1]<hR[1]-3)&(P[bodyv,2]<crown-8)&(P[bodyv,2]>crown-26)]
HH=float(os.environ.get('HH','23.9')); o_=np.argsort(P[fr,2]); chin=None
for z in np.arange(crown-26,crown-10,.1):
    q=fr[np.abs(P[fr,2]-z)<.8]
    if len(q) and P[q,1].min()<hR[1]-6.5: chin=z; break
s=HH/(crown-chin); print('raw head height',round(crown-chin,2),'scale',round(s,3),'joint above chin',round(hR[2]-chin,2)); HY,HZ=float(os.environ.get('HY','-.6')),float(os.environ.get('HZ','1.0'))
def head_xf(q):
    q=np.asarray(q,float); r=(q-hR); k=np.full(len(q),s)
    zc=chin-hR[2]; back=np.clip((r[:,1]+6.5)/6.0,0,1); t=np.clip((zc+1.2+back*2.2-r[:,2])/7.0,0,1); t=t*t*(3-2*t); kk=s*(1-t)+s*.93*t
    out=np.stack([r[:,0]*kk,(r[:,1]-1.2)*kk+1.2*s,r[:,2]*s],1); return out+hT+np.array([0,HY,HZ])
H=head_xf(P); out=H.copy()
for sd in 'lr':
    f=['thumb','index','middle','ring','pinky']; a=np.array([rj['hand_'+sd][0]]+[rj[x+'_01_'+sd][0] for x in f[1:]]); b=np.array([mb['hand_'+sd][0]]+[mb[x+'_01_'+sd][0] for x in f[1:]])
    R=kabsch(a,b); k=np.linalg.norm(b[1:]-b[0],axis=1).mean()/np.linalg.norm(a[1:]-a[0],axis=1).mean(); k=float(np.clip(k,.92,1.12))
    X={'hand_'+sd:(R,a[0],b[0],k)}
    la=rj['lowerarm_'+sd][0]-rj['hand_'+sd][0]; lb=mb['lowerarm_'+sd][0]-mb['hand_'+sd][0]; X['lowerarm_'+sd]=(rot(R@la,lb)@R,a[0],b[0],k)
    for x in f:
        par=R
        for i in(1,2,3):
            n=f'{x}_0{i}_{sd}'; h,t=rj[n]; mh=mb[n][0]; mt=mb[f'{x}_0{i+1}_{sd}'][0] if i<3 else mh+(mb[n][0]-mb[f'{x}_02_{sd}'][0])
            r=rot(par@(t-h),mt-mh)@par; X[n]=(r,h,mh,k); par=r
    acc=np.zeros((N,3)); tot=np.zeros(N)
    for n,(r,h,m_,k_) in X.items():
        w=wt[n]; acc+=w[:,None]*(((P-h)*k_)@r.T+m_); tot+=w
    sel=(tot>.5)&((P[:,0]>0)==(sd=='l')); out[sel]=acc[sel]/tot[sel][:,None]; lab[sel]=1 if sd=='l' else 2
dist=lambda sd:np.linalg.norm(out-mb['hand_'+sd][0],axis=1)
handw={sd:wt['hand_'+sd]+sum(wt[f'{x}_0{i}_{sd}'] for x in('thumb','index','middle','ring','pinky') for i in(1,2,3)) for sd in 'lr'}
keep=np.zeros(N,int); nd_=np.hypot(H[:,0],H[:,1]-1.8); keep[(lab==0)&(H[:,2]>145)&((H[:,2]>153.5)|(nd_<7.6+.0*H[:,2]))]=1
for i,sd in enumerate('lr'): keep[(lab==i+1)&((handw[sd]>.3)|(dist(sd)<10))]=2+i
FF_=[];UV_=[];LB=[]
for i,g in enumerate(G):
    if g!='body': continue
    kk={keep[j] for j in F[i]}
    if len(kk)==1 and 0 not in kk: FF_.append(F[i]); UV_.append([vt[j] for j in FT[i]]); LB.append(kk.pop())
print('faces',len(FF_),'head z',out[keep==1].min(0).round(1),out[keep==1].max(0).round(1))
# hand skin weights straight from the MakeHuman rig (finger by finger), renamed to Manny: used later
hw={}
for sd in 'lr':
    for n in ['hand_'+sd,'lowerarm_'+sd]+[f'{x}_0{i}_{sd}' for x in('thumb','index','middle','ring','pinky') for i in(1,2,3)]: hw[n]=wt[n]
res=dict(v=out,f=FF_,uv=UV_,lab=LB,hw=hw)
for nm,fn in(('eyes','proxies/eyes_high-poly.pack'),('brow','proxies/eyebrows_eyebrow010.pack'),('lash','proxies/eyelashes_eyelashes02.pack'),('teeth','proxies/teeth_teeth_base.pack')):
    h,r,q=proxy(fn); fs=r['faceSizes']; o=0; ff=[];uu=[]; uv=r['uvs'].reshape(-1,2)
    for n in map(int,fs): ff.append(r['faceVerts'][o:o+n].tolist()); uu.append(uv[r['faceUVs'][o:o+n]].tolist()); o+=n
    res[nm]=(head_xf(q),ff,uu,h['meta'].get('material',{})); print(nm,len(q),head_xf(q).min(0).round(2),head_xf(q).max(0).round(2))
pickle.dump(res,open(HERE+'w/human.pkl','wb'))
