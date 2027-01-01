# pieces.py : cuts the monster along the soldier's three cuts -> w/cut.npz (mesh in rest pose, piece of every face, cut faces, lines) ; prints what there is
import sys; from stage import *; from hits import line,CH,hits; from mathutils.geometry import tessellate_polygon; from mathutils import Vector
UN=lambda q:np.asarray(q,float)/np.linalg.norm(q)
HOLD=150        # the pose it stands still in
V=Vm.copy(); W=Wm.copy(); F=Fm.copy().astype(int); UV=UVm.copy().astype(float); part=mon['part'].astype(int)
slot=np.zeros(len(F),int)       # 0 skin, 1 cut face, 2 glowing line
piece=np.zeros(len(F),int)      # 0 body, 1.. fallen parts
caps=[]                         # (piece a, piece b, loop of corners, normal towards a) filled by cut()
b2s=lambda p:np.stack([MX-p[...,1],p[...,0]-MY,p[...,2]],-1)     # monster space -> picture space; the planes below are written in monster space
def s2m(q): return np.array((-q[1]*1.0,MX-q[0],q[2])) if False else np.array((q[1]+MY,MX-q[0],q[2]))   # picture space -> monster space
def boneside(bs): return W[:,[IX[b] for b in bs]].sum(1)>.5
def cut(faces,P,n,d,a,b):
    """split the masked faces by the plane P.n=d; the side above gets piece a, below piece b"""
    global V,W,F,UV,piece,slot,part
    s=P@n-d; fi=np.where(faces)[0]; sg=s[F[fi]]>0; allp=sg.all(1); alln=(~sg).all(1); piece[fi[allp]]=a; piece[fi[alln]]=b; mx=fi[~(allp|alln)]; new={}; nV,nW=[],[]; addF,addU,addP,addS,addT=[],[],[],[],[]; seg=[]
    def nv(i,j):
        k=(min(i,j),max(i,j))
        if k not in new: t=s[k[0]]/(s[k[0]]-s[k[1]]); t=min(max(t,.02),.98); new[k]=len(V)+len(nV); nV.append(V[k[0]]*(1-t)+V[k[1]]*t); nW.append(W[k[0]]*(1-t)+W[k[1]]*t)
        return new[k]
    for f in mx:
        t=F[f]; g=s[t]>0; lone=int(np.where(g==(g.sum()==1))[0][0]); i,j,k=t[lone],t[(lone+1)%3],t[(lone+2)%3]; ui,uj,uk=UV[f][lone],UV[f][(lone+1)%3],UV[f][(lone+2)%3]; p,q=nv(i,j),nv(i,k); tp=abs(s[i])/(abs(s[i])+abs(s[j])); tq=abs(s[i])/(abs(s[i])+abs(s[k])); up=ui*(1-tp)+uj*tp; uq=ui*(1-tq)+uk*tq
        la,lb=(a,b) if s[i]>0 else (b,a); F[f]=(i,p,q); UV[f]=(ui,up,uq); piece[f]=la; addF+=[(p,j,k),(p,k,q)]; addU+=[(up,uj,uk),(up,uk,uq)]; addP+=[lb,lb]; addS+=[slot[f]]*2; addT+=[part[f]]*2; seg.append((p,q) if s[i]>0 else (q,p))      # seg: runs round the face of piece a
    if nV: V=np.concatenate([V,nV]); W=np.concatenate([W,nW]); F=np.concatenate([F,np.array(addF)]); UV=np.concatenate([UV,np.array(addU)]); piece=np.concatenate([piece,addP]); slot=np.concatenate([slot,addS]); part=np.concatenate([part,addT])
    nx={}
    for p,q in seg: nx.setdefault(p,[]).append(q)
    loops=[]; 
    while nx:
        st=next(iter(nx)); # start at an open end when there is one
        ends=set(nx)-{q for v in nx.values() for q in v}
        if ends: st=next(iter(ends))
        L=[st]; c=st
        while c in nx:
            c2=nx[c].pop(); 
            if not nx[c]: del nx[c]
            c=c2
            if c==st: break
            L.append(c)
        if len(L)>=5: loops.append((L,c==st))
    op=[L for L,c in loops if not c]; loops=[(L,c) for L,c in loops if c]      # open lines of one cut belong together: join them at their nearest ends
    if op:
        L=op.pop(0)
        while op: d=[np.linalg.norm(V[L[-1]]-V[q[0]]) for q in op]; L=L+op.pop(int(np.argmin(d)))
        loops.append((L,False))
    for L,closed in loops: caps.append((a,b,L,n))
    return len(mx),[(len(L),c) for L,c in loops]
def posed(f): return skin(V,W,slain(float(f)))
fm=lambda vm:vm[F].sum(1)>=2
# ---- first cut: the three long tentacles; second: the left hand
H=hits(); got={}
for h in H: got.setdefault((h[0],h[2]),h)
print('blade meets',[(k,v[1],v[3],v[4]) for k,v in got.items()])
TIP=('A_l','B_r','C_l'); INFO={}
def sweep(n,f): i=f-START; b0,b1=blade(int(i)),blade(int(i)+1); a=b0[1]-b0[0]; m=(b1.mean(0)-b0.mean(0)); q=np.cross(a,m); q=q/np.linalg.norm(q); return np.array((q[1],-q[0],q[2]))   # picture -> monster space (directions)
for j,k in enumerate(TIP,1):
    h=got[1,k]; f=h[1]; M=slain(f); P=skin(V,W,M); at=line(M,CH[k]); i=CH[k].index(h[3]); a_,b_=at[i],at[i+1]; c=s2m(a_*(1-h[4])+b_*h[4]); ax=s2m(b_)-s2m(a_); ax/=np.linalg.norm(ax); n=sweep(1,f); n=n*np.sign(n@ax); n=UN(n+ax*max(0,.55-n@ax)*1.2); sel=(part==j*0+(list(TC).index(k)+1)); r=cut(sel,P,n,c@n,j,0); INFO[j]=dict(name=k,frame=f,bone=h[3]); print('cut 1',k,'angle to the tentacle',round(float(n@ax),2),r)
# what the plane cuts off on the wrong side of the same tentacle stays on the body: only the part behind the cut may fall
h=got[2,'arm_l']; f=h[1]; M=slain(f); P=skin(V,W,M); at=line(M,CH['arm_l']); i=CH['arm_l'].index(h[3]); c=s2m(at[i]*(1-h[4])+at[i+1]*h[4]); ax=UN(s2m(at[i+1])-s2m(at[i])); c=c-ax*6; n=sweep(2,f); n=n*np.sign(n@ax); n=UN(n+ax*max(0,.6-n@ax)*1.2); hand=W[:,[IX[b] for b in BN if b.endswith('_l') and (b[:5]=='hand_' or b.split('_')[0] in FN)]].sum(1)>.5; fore=W[:,IX['lowerarm_l']]>.5; hf=fm(hand); piece[hf]=4; near=np.linalg.norm(P[F].mean(1)-c,axis=1)<26; r=cut((fm(fore)|hf)&near&(part==0),P,n,c@n,4,0); INFO[4]=dict(name='hand_l',frame=f,bone=h[3]); print('cut 2 hand, angle',round(float(n@ax),2),r)
# ---- third cut and the lines nobody saw: in the pose it stands still in
P=posed(HOLD); M=slain(HOLD); J=lambda b:M[IX[b],:3,:3]@P0[b]+M[IX[b],:3,3]; fwd=UN((J('head')-J('spine_04'))*(1,1,0)); lat=np.cross((0,0,1),fwd); print('pelvis',J('pelvis').round(),'chest',J('spine_04').round(),'head',J('head').round(),'looks',fwd.round(2))
grp=lambda f:W[:,[IX[b] for b in BN if f(b)]].sum(1)>.5; cen=lambda:P[F].mean(1); ARM=('upperarm','lowerarm','hand','index','middle','ring','thumb'); skinb=part==0
piece[piece==0]=12        # everything below the waist until the cuts say something else
n1=UN(UN(J('neck_02')-J('neck_01'))+lat*.18); cn=J('neck_01')*.5+J('neck_02')*.5; hd=fm(grp(lambda b:b in('neck_03','head','neck_02'))); piece[(piece==12)&hd&(part==0)]=5; print('neck',cut((piece>=5)&(part==0)&(np.linalg.norm(cen()-cn,axis=1)<50),P,n1,cn@n1,5,12)); P=posed(HOLD)
up=fm(grp(lambda b:b.startswith(ARM+('tentacle','clavicle','spine_03','spine_04')))); piece[(piece==12)&((part>0)|up)]=11
waist=UN(np.array((0,0,1.))+lat*.25-fwd*.5); cw=J('spine_01')*.75+J('spine_02')*.25; arms=fm(grp(lambda b:b.startswith(ARM))); print('waist',cut((piece>=11)&(part==0)&~arms,P,waist,cw@waist,11,12)); P=posed(HOLD)
mid=UN(lat+np.array((0,0,.10))); cm=J('spine_03'); arms=fm(grp(lambda b:b.startswith(ARM))); u=piece==11; side=(cen()-cm)@mid>0
for i,k in enumerate(TC): u_=u&(part==i+1); piece[u_]=6 if k[2]=='l' else 7
aL=fm(grp(lambda b:b.startswith(ARM) and b.endswith('_l'))); piece[u&(part==0)&arms]=np.where(aL,6,7)[u&(part==0)&arms]
sg_=6 if (J('upperarm_l')-cm)@mid>0 else 7; assert sg_==6,'left is the other side'
print('from above, upper',cut((piece==11)&~arms,P,mid,cm@mid,6,7)); P=posed(HOLD)
cp=J('pelvis'); m2=UN(lat*37-fwd*12+np.array((0,0,2.))); q0=cp+fwd*15; leg=lambda s_:fm(grp(lambda b:b in('calf_'+s_,'foot_'+s_,'toe_'+s_,'t1_'+s_,'t2_'+s_,'t3_'+s_))); tl=fm(grp(lambda b:b.startswith('tail'))); low=piece==12; L_,R_=leg('l')&low,leg('r')&low; piece[L_]=8; piece[R_]=9; far=tl&low&((cen()-cp)@fwd<-34); piece[far]=8; print('lower',cut((piece==12),P,m2,q0@m2,8,9)); P=posed(HOLD)
print('pieces',{int(k):int((piece==k).sum()) for k in np.unique(piece)})
np.savez('w/cut.npz',V=V,W=W,F=F,UV=UV,piece=piece,part=part); pickle.dump((caps,INFO),open('w/caps.pkl','wb')); print(len(caps),'cut faces',[ (a,b,len(L)) for a,b,L,n in caps])
