# mesh2.py : w/pieces_mesh.npz (every piece closed with its cut faces, glowing lines along the cuts, weights on the pieces' own bones) and w/slain_mesh.npz (the living monster with the parts that fall as sections of their own)
from stage import *; from mathutils.geometry import tessellate_polygon; from mathutils import Vector
z=np.load('w/cut.npz'); V,W,F,UV,piece=z['V'],z['W'],z['F'],z['UV'],z['piece']; caps,INFO=pickle.load(open('w/caps.pkl','rb')); q=np.load('w/fall.npz'); names=[tuple(x.split(':')) for x in q['names']]; names=[(int(a),b) for a,b in names]; GO={i+1:int(g) for i,g in enumerate(q['GO'])}
def nrm(P,F): n=np.zeros_like(P); c=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); [np.add.at(n,F[:,i],c) for i in range(3)]; return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
N=nrm(V,F); HOLD=150; PO={p:skin(V,W,slain(float(GO[p] if p<5 else HOLD))) for p in range(1,10)}
def extra(pc,pose,L,n,sgn,close=True):     # the cut face of one side and its line: corners (rest), faces, direction, uv
    P=pose[L]; n=n*sgn; a=np.cross(n,(0,0,1.) if abs(n[2])<.9 else (1.,0,0)); a/=np.linalg.norm(a); b=np.cross(n,a); c=P.mean(0); uv=np.stack([(P-c)@a,(P-c)@b],1); T=tessellate_polygon([[Vector((x,y,0)) for x,y in uv]]); T=np.array([t for t in T if len(set(t))==3]); pn=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]])@(-n); T[pn<0]=T[pn<0][:,::-1]; return T,uv/60+.5,-n
def build(groups):       # groups: list of (pieces of the faces, name of the slot, piece id for the bones or None)
    pass
# ---- the pieces
OV,OW,OF,OU,ON,OS=[],[],[],[],[],[]; off=0; bi={nb:i for i,nb in enumerate(names)}
def up(p,b):
    while b is not None:
        if (p,b) in bi: return bi[p,b]
        b=S[b][0]
    have=[x for a,x in names if a==p]; return None
def wmap(p,w):
    o=np.zeros((len(w),len(names))); have=[(i,nb[1]) for i,nb in enumerate(names) if nb[0]==p]
    for j in np.where(w.sum(0)>0)[0]:
        b=BN[j]; t=up(p,b)
        if t is None: t=min(have,key=lambda h:np.linalg.norm(P0[h[1]]-P0[b]))[0]
        o[:,t]+=w[:,j]
    return o
cap_of={p:[] for p in range(1,10)}
for a,b,L,n in caps:
    if a<5: cap_of[a].append((L,n,1))
    elif (a,b)==(5,12): cap_of[5].append((L,n,1)); cap_of[6].append((L,n,-1)); 
    elif (a,b)==(11,12): cap_of[6].append((L,n,1)); cap_of[8].append((L,n,-1))
    else: cap_of[a].append((L,n,1)); cap_of[b].append((L,n,-1))
# the stumps the first two cuts left behind belong to the chest and its arm
stump={1:6,2:7,3:6,4:6}
for a,b,L,n in caps:
    if a<5: cap_of[stump[a]].append((L,n,-1))
def put(p,vi,f,uv,no,sl,rest=None): 
    global off
    OV.append(V[vi] if rest is None else rest); OW.append(wmap(p,W[vi])); OF.append(f+off); OU.append(uv); ON.append(no); OS.append(np.full(len(f),sl)); off+=len(vi)
SL={p:(1 if p<4 else 2 if p==4 else 3) for p in range(1,10)}        # slot of the skin: 1 tentacles, 2 hand, 3 the body
side=lambda p,vi:True
for p in range(1,10):
    fi=piece==p; vi,iv=np.unique(F[fi],return_inverse=True); put(p,vi,iv.reshape(-1,3),UV[fi],N[vi],SL[p]); own=set(vi.tolist())
    for L,n,s in cap_of[p]:
        pose=PO[p]; L=np.array(L); 
        if p>4 and (s==-1 or s==1) and p in(6,7,8,9):      # neck and waist are shared by left and right: keep the corners that belong to this piece
            k=np.array([x in own for x in L]); 
            if k.sum()<5: continue
            L=L[k]
        T,uv,d=extra(p,pose,L,n,s); put(p,L,T,uv[T],np.tile(d,(len(L),1)),4)
        k=len(L); inn=n*s; M=slain(float(GO[p] if p<5 else HOLD)); Tm=np.einsum('nb,bij->nij',W[L],M); R_=Tm[:,:3,:3]; lift=V[L]+N[L]*.35; down=V[L]+N[L]*.35+np.einsum('nji,j->ni',R_,inn)*1.1; f=[]      # the line: a narrow band on the skin
        for i in range(k-1): 
            if np.linalg.norm(V[L[i]]-V[L[i+1]])<9: f+=[(i,i+1,k+i+1),(i,k+i+1,k+i)]
        f=np.array(f); put(p,np.r_[L,L],f,np.full((len(f),3,2),.5),np.r_[N[L],N[L]],5,np.r_[lift,down])
A=dict(V=np.concatenate(OV),W=np.concatenate(OW),F=np.concatenate(OF),UV=np.concatenate(OU),N=np.concatenate(ON),S=np.concatenate(OS)); np.savez('w/pieces_mesh.npz',**A); print('pieces',len(A['F']),'triangles',len(names),'bones, weights',A['W'].sum(1).min().round(3),A['W'].sum(1).max().round(3),{int(s):int((A['S']==s).sum()) for s in np.unique(A['S'])})
# ---- the living one: body, the three tips, the hand, and the cut faces of the stumps (they show only after the cut)
OV,OW,OF,OU,ON,OS=[],[],[],[],[],[]; off=0
def put2(vi,f,uv,no,sl): 
    global off
    OV.append(V[vi]); OW.append(W[vi]); OF.append(f+off); OU.append(uv); ON.append(no); OS.append(np.full(len(f),sl)); off+=len(vi)
for sl,ps in((0,(5,6,7,8,9)),(1,(1,2,3)),(2,(4,))): fi=np.isin(piece,ps); vi,iv=np.unique(F[fi],return_inverse=True); put2(vi,iv.reshape(-1,3),UV[fi],N[vi],sl)
for a,b,L,n in caps:
    if a<5: L=np.array(L); T,uv,d=extra(a,PO[a],L,n,-1); R_=np.einsum('nb,bij->nij',W[L],slain(float(GO[a])))[:,:3,:3]; put2(L,T,uv[T],np.einsum('nji,j->ni',R_,d),3 if a<4 else 4)
A=dict(V=np.concatenate(OV),W=np.concatenate(OW),F=np.concatenate(OF),UV=np.concatenate(OU),N=np.concatenate(ON),S=np.concatenate(OS)); np.savez('w/slain_mesh.npz',**A); print('living',len(A['F']),'triangles',{int(s):int((A['S']==s).sum()) for s in np.unique(A['S'])})
