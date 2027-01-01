# wts.py : skin weights for the plates on the mannequin's bones (at most 4 a vertex); plates stay stiff, bends sit in the gaps
from design import *; from design import _B
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def hats(x,knots):     # knots: [(place, bone)] -> soft change from one bone to the next
    x=np.asarray(x,float); o={}
    for i,(p,b) in enumerate(knots):
        lo=knots[i-1][0] if i else -1e9; hi=knots[i+1][0] if i<len(knots)-1 else 1e9; w=np.where(x<p,(ss(lo,p,x) if i else 1.),(1-ss(p,hi,x) if i<len(knots)-1 else 1.)); o[b]=o.get(b,0)+w
    return o
def mix(a,b,t):        # a*(1-t)+b*t for two weight dicts
    o={k:v*(1-t) for k,v in a.items()}
    for k,v in b.items(): o[k]=o.get(k,0)+v*t
    return o
SPINE=[(99,'pelvis'),(105,'spine_01'),(111,'spine_02'),(117,'spine_03'),(124,'spine_04'),(138,'spine_04'),(153,'spine_05')]
def arm(v,q):
    sh,el,wr=(_B[b+'_'+q] for b in('upperarm','lowerarm','hand')); u=(el-sh)/np.linalg.norm(el-sh); f=(wr-el)/np.linalg.norm(wr-el); tu=((v-sh)@u)/np.linalg.norm(el-sh); tf=((v-el)@f)/np.linalg.norm(wr-el)
    U=hats(tu,[(.10,f'upperarm_twist_01_{q}'),(.45,f'upperarm_twist_02_{q}'),(.80,f'upperarm_{q}')]); L=hats(tf,[(.10,f'lowerarm_{q}'),(.45,f'lowerarm_twist_02_{q}'),(.80,f'lowerarm_twist_01_{q}')])
    b=u+f; b/=np.linalg.norm(b); return U,L,ss(-2.2,2.2,(v-el)@b),tu
def leg(v,q):
    h,k,a=(_B[b+'_'+q] for b in('thigh','calf','foot')); z=v[:,2]; T=hats(-z,[(-h[2]+6,f'thigh_twist_01_{q}'),(-h[2]+18,f'thigh_twist_02_{q}'),(-k[2]-12,f'thigh_{q}')]); C=hats(-z,[(-k[2]+4,f'calf_{q}'),(-k[2]+18,f'calf_twist_02_{q}'),(-k[2]+33,f'calf_twist_01_{q}')]); return mix(T,C,ss(k[2]+4,k[2]-4,z))
def foot(v,q):
    bl=_B['ball_'+q]; return hats(-(v[:,1]),[(-bl[1]-2.5,f'foot_{q}'),(-bl[1]+2.5,f'ball_{q}')])
def weights(v,near,cur,part):
    names=list(_B); ix={n:i for i,n in enumerate(names)}; W=np.zeros((len(v),len(names))); near=near.copy()
    def put(m,d,vv):
        for b,w in d.items(): W[np.where(m)[0],ix[b]]+=np.broadcast_to(w,(m.sum(),))
    g=np.array(list(cur))[np.argmin(np.where(np.array(list(cur))=='under',near+.35,near),1)]; g=np.where(part==1,'helmet',np.where(part==2,'helmet',g)); W[g=='helmet',ix['head']]=1
    for sd,k in(('l',1),('r',-1)):
        S=v[:,0]*k>0
        for n in('arm','hand','leg','foot','tasset','under'):
            m=S&(g==n); vv=v[m]
            if not len(vv): continue
            if n=='hand': W[m,ix['hand_'+sd]]=1
            elif n=='arm':
                U,L,t,tu=arm(vv,sd); d=mix(U,L,t); c=.50*(1-ss(.30,.52,tu)); put(m,mix(d,{'clavicle_'+sd:1.},c),vv)     # shoulder plates move half with the collarbone
            elif n=='leg': put(m,leg(vv,sd),vv)
            elif n=='foot': put(m,mix(foot(vv,sd),{f'calf_twist_01_{sd}':1.},ss(9.5,14.,vv[:,2])*.6),vv)
            elif n=='tasset': t=.12+.62*ss(97,80,vv[:,2]); put(m,mix({'pelvis':1.},{f'thigh_twist_02_{sd}':1.},t),vv)
            else:
                sh=_B['upperarm_'+sd]; out=vv[:,0]*k; ar=(out>17.5)&(vv[:,2]>100)&(vv[:,2]<158); lg=(vv[:,2]<95)&~ar; tr=~ar&~lg
                if ar.any(): U,L,t,_=arm(vv[ar],sd); mm=np.zeros(len(v),bool); mm[np.where(m)[0][ar]]=1; put(mm,mix(U,L,t),vv[ar])
                if lg.any(): mm=np.zeros(len(v),bool); mm[np.where(m)[0][lg]]=1; put(mm,mix(leg(vv[lg],sd),{'pelvis':1.},ss(86,95,vv[lg][:,2])),vv[lg])
                if tr.any(): mm=np.zeros(len(v),bool); mm[np.where(m)[0][tr]]=1; put(mm,hats(vv[tr][:,2],SPINE+[(161,'neck_01'),(167,'neck_02'),(172,'head')]),vv[tr])
    for n in('chest','hip'): m=g==n; put(m,hats(v[m][:,2],SPINE) if n=='chest' else {'pelvis':1.},v[m])
    m=g=='collar'; r=np.hypot(v[:,0],v[:,1]-.6); neck=ss(154.5,157.,v[:,2])*(r<12.); put(m,mix({'spine_05':1.},hats(v[m][:,2],[(154,'spine_05'),(160,'neck_01'),(166,'neck_02'),(171,'head')]),neck[m]),v[m])
    W/=np.maximum(W.sum(1,keepdims=True),1e-9); s=np.argsort(-W,1)[:,4:]; np.put_along_axis(W,s,0,1); W[W<.01]=0; W/=W.sum(1,keepdims=True); return W,names,g
