"""A small rig for the Unreal mannequin, in component space: +Y forward, +X the body's left, +Z up (cm)."""
import json, math, numpy as np
from scipy.interpolate import PchipInterpolator
REF='/home/user/SecretofGrifinik/ArtSource/Reference/manny_ref_pose.json'
A=np.array
def qm(a,b):
    ax,ay,az,aw=a; bx,by,bz,bw=b
    return A([aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz])
def qi(q): return A([-q[0],-q[1],-q[2],q[3]])
def qn(q): q=np.asarray(q,float); return q/np.linalg.norm(q)
def qr(q,v): return qm(qm(q,A([v[0],v[1],v[2],0.])),qi(q))[:3]
def ax(a,deg): a=np.asarray(a,float); a=a/np.linalg.norm(a); h=math.radians(deg)/2; return A([*(a*math.sin(h)),math.cos(h)])
def eul(e): # x (back+/forward-), y (left+), z (right+ turn); applied x, then y, then z
    return qm(ax((0,0,1),e[2]),qm(ax((0,1,0),e[1]),ax((1,0,0),e[0])))
def slerp(a,b,t):
    d=float(a@b)
    if d<0: b=-b; d=-d
    if d>.9995: return qn(a+(b-a)*t)
    w=math.acos(d); return qn((a*math.sin((1-t)*w)+b*math.sin(t*w))/math.sin(w))
def m2q(M):
    t=np.trace(M)
    if t>0: s=math.sqrt(t+1)*2; q=[(M[2,1]-M[1,2])/s,(M[0,2]-M[2,0])/s,(M[1,0]-M[0,1])/s,s/4]
    else:
        i=int(np.argmax(np.diag(M))); j,k=(i+1)%3,(i+2)%3; s=math.sqrt(max(1e-12,1+M[i,i]-M[j,j]-M[k,k]))*2
        q=[0,0,0,0]; q[i]=s/4; q[j]=(M[j,i]+M[i,j])/s; q[k]=(M[k,i]+M[i,k])/s; q[3]=(M[k,j]-M[j,k])/s
    return qn(q)
def un(v): v=np.asarray(v,float); return v/max(1e-9,np.linalg.norm(v))
def frame(d,n): # columns d, n', d x n'
    d=un(d); n=np.asarray(n,float); n=un(n-d*(n@d)); return np.stack([d,n,np.cross(d,n)],1)
def fq(d0,n0,d1,n1): return m2q(frame(d1,n1)@frame(d0,n0).T)
def twist(q,a): # part of q about axis a, degrees
    a=un(a); p=float(q[:3]@a); w=math.degrees(2*math.atan2(p,q[3])); return (w+180)%360-180
class Skel:
    def __init__(s):
        B=json.load(open(REF))['bones']; s.names=[b['name'] for b in B if b['in_mesh']]; s.all={b['name']:b for b in B}
        s.par={b['name']:b['parent'] for b in B}
        s.W={n:(qn(s.all[n]['world']['rotation_quat_xyzw']),A(s.all[n]['world']['translation_cm'],float)) for n in s.names}
        s.T={n:A(s.all[n]['local']['translation_cm'],float) for n in s.names}
        o=[]; 
        def add(n):
            if n in o: return
            if s.par[n]: add(s.par[n])
            o.append(n)
        for n in s.names: add(n)
        s.order=o; s.ch={n:[c for c in o if s.par[c]==n] for n in o}
        s.fing={}
        for sd in 'lr':
            w=s.W; f=un(w['middle_01_'+sd][1]-w['hand_'+sd][1]); c=w['middle_03_'+sd][1]-w['middle_01_'+sd][1]; n=un(c-f*(c@f)); s.fing[sd]=(f,n)
    def fk_local(s,D,pel):
        """D: world turn of every bone from its reference -> (local rotations, world positions, world rotations)"""
        R={},{} ; rot={}; pos={}; loc={}
        for n in s.order:
            p=s.par[n]
            q=qn(qm(D[n],s.W[n][0])) if n in D else (qn(qm(qm(rot[p],qi(s.W[p][0])),s.W[n][0])) if p else s.W[n][0])
            rot[n]=q
            if p is None: pos[n]=A([0.,0,0]); loc[n]=q
            else:
                loc[n]=qn(qm(qi(rot[p]),q)); pos[n]=pel if n=='pelvis' else pos[p]+qr(rot[p],s.T[n])
        return loc,pos,rot
    def from_local(s,loc,pel):
        rot={}; pos={}
        for n in s.order:
            p=s.par[n]
            if p is None: rot[n]=loc[n]; pos[n]=A([0.,0,0])
            else: rot[n]=qn(qm(rot[p],loc[n])); pos[n]=pel if n=='pelvis' else pos[p]+qr(rot[p],s.T[n])
        return pos,rot
SK=Skel()
def load_pose(f):
    P=json.load(open(f))['bones']; w={n:(qn(P[n][3:]),A(P[n][:3],float)) for n in SK.order}; loc={}
    for n in SK.order: p=SK.par[n]; loc[n]=qn(qm(qi(w[p][0]),w[n][0])) if p else w[n][0]
    return loc,w['pelvis'][1],w
SPW=[.12,.2,.26,.24,.18]
def solve(P):
    """P: parameters of one moment -> local rotations, pelvis place, world positions, world rotations"""
    W=SK.W; D={'root':A([0,0,0,1.])}; D['pelvis']=eul(P['pel_r']); sp=np.asarray(P['spine'],float); acc=np.zeros(3)
    for i,w in enumerate(SPW): acc=acc+sp*w; D[f'spine_0{i+1}']=qm(D['pelvis'],eul(acc))
    ch=D['spine_05']; hd=eul(P['head'])   # the head's own direction in the room
    D['neck_01']=slerp(ch,hd,.3); D['neck_02']=slerp(ch,hd,.6); D['head']=hd
    for sd,k in (('l',1),('r',-1)):
        e,fw=P['clav_'+sd]; D['clavicle_'+sd]=qm(ch,qm(ax((0,1,0),-e*k),ax((0,0,1),fw*k)))
    pel=np.asarray(P['pel'],float); loc,pos,rot=SK.fk_local(D,pel)
    for sd,k in (('l',1),('r',-1)):
        for up,mid,end,tgt,pole,tw in ((f'upperarm_{sd}',f'lowerarm_{sd}',f'hand_{sd}',P['hand_'+sd],P['elb_'+sd],0),(f'thigh_{sd}',f'calf_{sd}',f'foot_{sd}',P['foot_'+sd],P['knee_'+sd],1)):
            a0,b0,c0=(W[x][1] for x in (up,mid,end)); la,lb=np.linalg.norm(b0-a0),np.linalg.norm(c0-b0); s0=pos[up]; t=np.asarray(tgt,float); d=t-s0; L=np.linalg.norm(d); Lm=min(max(L,abs(la-lb)+2),(la+lb)*.998); u=d/max(L,1e-6)
            x=(la*la+Lm*Lm-lb*lb)/(2*Lm); h=math.sqrt(max(0,la*la-x*x)); pv=np.asarray(pole,float); pv=un(pv-u*(pv@u)); m=s0+u*x+pv*h; e=s0+u*Lm
            # the bend's own side in the reference (elbow back, knee forward)
            r=c0-a0; r=un(r); off=(b0-a0)-r*((b0-a0)@r); n0=un(off)
            if up.startswith('thigh'): n0=un(A([0,1.,0])-un(b0-a0)*un(b0-a0)[1])
            D[up]=fq(b0-a0,n0,m-s0,pv); D[mid]=fq(c0-b0,n0,e-m,pv)
            if L>(la+lb)*.998+.3: P.setdefault('_far',[]).append((end,round(L-(la+lb),1)))
        f0,n0=SK.fing[sd]; D['hand_'+sd]=fq(f0,n0,P['fdir_'+sd],P['palm_'+sd])
        # forearm and upper arm: the turn goes evenly along them
        la=D[f'lowerarm_{sd}']; a=qr(qi(la),un(qr(la,W[f'hand_{sd}'][1]-W[f'lowerarm_{sd}'][1]))); rel=qm(qi(la),D['hand_'+sd]); tw=twist(rel,a)
        D[f'lowerarm_twist_02_{sd}']=qm(la,ax(a,tw*.33)); D[f'lowerarm_twist_01_{sd}']=qm(la,ax(a,tw*.67)); P['_tw_'+sd]=tw
        ua=D[f'upperarm_{sd}']; cl=D['clavicle_'+sd]; a=un(W[f'lowerarm_{sd}'][1]-W[f'upperarm_{sd}'][1]); tw=twist(qm(qi(cl),ua),a); P['_utw_'+sd]=tw
        D[f'upperarm_twist_01_{sd}']=qm(ua,ax(a,-tw*.6)); D[f'upperarm_twist_02_{sd}']=qm(ua,ax(a,-tw*.3))
        D['foot_'+sd]=eul(P['foot_r_'+sd]); fz=P['foot_r_'+sd]; D['ball_'+sd]=qm(D['foot_'+sd],ax((1,0,0),P['toe_'+sd]))
        cf=D[f'calf_{sd}']; a=un(W[f'foot_{sd}'][1]-W[f'calf_{sd}'][1]); tw=twist(qm(qi(cf),D['foot_'+sd]),a); P['_ctw_'+sd]=tw
        D[f'calf_twist_02_{sd}']=qm(cf,ax(a,tw*.25)); D[f'calf_twist_01_{sd}']=qm(cf,ax(a,tw*.5))
        th=D[f'thigh_{sd}']; a=un(W[f'calf_{sd}'][1]-W[f'thigh_{sd}'][1]); tw=twist(qm(qi(D['pelvis']),th),a); P['_ttw_'+sd]=tw
        D[f'thigh_twist_01_{sd}']=qm(th,ax(a,-tw*.6)); D[f'thigh_twist_02_{sd}']=qm(th,ax(a,-tw*.3))
        hq=D['hand_'+sd]; a=np.cross(f0,n0); c=P['curl_'+sd]
        for g in ('index','middle','ring','pinky'):
            D[f'{g}_metacarpal_{sd}']=hq; cc=c[0]
            one=P.get('fing_'+sd,{}).get(g) or (cc,cc*1.1,cc*.8)   # (fing_l, fing_r: every finger by itself, its three joints in degrees, to lie on something)
            for j in (1,2,3): D[f'{g}_0{j}_{sd}']=qm(hq,ax(a,sum(one[:j])))
        tq=qm(hq,ax(n0,-k*c[1])); D[f'thumb_01_{sd}']=tq; D[f'thumb_02_{sd}']=qm(tq,ax(a,c[2]*.5)); D[f'thumb_03_{sd}']=qm(tq,ax(a,c[2]))
    loc,pos,rot=SK.fk_local(D,pel)
    return loc,pel,pos,rot
VEC=['pel','pel_r','spine','head']+[a+sd for sd in 'lr' for a in ('clav_','hand_','elb_','fdir_','palm_','curl_','foot_','foot_r_','knee_')]; SCA=['toe_l','toe_r']
def animate(keys,dur,fps=30,delay={}):
    """keys: [(time, full parameter dict)]; delay: channel -> seconds later (overlap)"""
    ts=A([k[0] for k in keys],float); N=int(round(dur*fps))+1; out=[]; I={}
    for c in VEC+SCA:
        Y=np.stack([np.atleast_1d(np.asarray(k[1][c],float)) for k in keys]); I[c]=PchipInterpolator(ts,Y,axis=0)
    for i in range(N):
        t=i/fps; P={}
        for c in VEC+SCA:
            v=I[c](np.clip(t-delay.get(c,0),ts[0],ts[-1])); P[c]=float(v[0]) if c in SCA else v
        P['t']=t; out.append(P)
    return out
