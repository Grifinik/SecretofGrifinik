# hits.py : where the blade crosses the monster's limbs (middle lines), for each of the three cuts
from stage import *
CH={k:[tb(k,i) for i in range(NTB[k])] for k in TC}
for L in'lr': CH['arm_'+L]=['clavicle_'+L,'upperarm_'+L,'lowerarm_'+L,'hand_'+L,'middle_01_'+L,'middle_02_'+L,'middle_03_'+L]; CH['leg_'+L]=['thigh_'+L,'calf_'+L,'foot_'+L]
CH['spine']=['pelvis','spine_01','spine_02','spine_03','spine_04','neck_01','neck_02','neck_03','head']; CH['tail']=[f'tail_0{i}' for i in range(1,8)]
def line(M,bs): P=[M[IX[b],:3,:3]@P0[b]+M[IX[b],:3,3] for b in bs]; b=bs[-1]; P.append(M[IX[b],:3,:3]@np.array(S[b][2],float)+M[IX[b],:3,3]); return put_m(np.array(P))
def tri(p,q,a,b,c):
    d=q-p; e1=b-a; e2=c-a; h=np.cross(d,e2); D=e1@h
    if abs(D)<1e-9: return None
    s=p-a; u=s@h/D; qv=np.cross(s,e1); v=d@qv/D; t=e2@qv/D
    return (t,p+t*d) if 0<=u<=1 and v>=0 and u+v<=1 and 0<=t<=1 else None
def hits(r=((13,29),(33,48),(58,70)),sub=3,fn=slain):
    out=[]
    for n,(a,b) in enumerate(r):
        for k in range(a*sub,b*sub):
            f0,f1=k/sub,(k+1)/sub; B=lambda x:blade(int(x))*(1-x%1)+blade(min(int(x)+1,120))*(x%1); b0,b1=B(f0),B(f1); M=fn(START+f0)
            for c,bs in CH.items():
                L=line(M,bs)
                for i in range(len(L)-1):
                    for T in((b0[0],b0[1],b1[1]),(b0[0],b1[1],b1[0])):
                        h=tri(L[i],L[i+1],*T)
                        if h: out.append((n+1,round(START+f0,1),c,bs[i],round(h[0],2),(h[1]*(1,-1,1)).round().astype(int).tolist()))
    return out
if __name__=='__main__':
    for h in hits(): print(h)

    if 1: # PRINT
        for f in (120,121,122,123,124,125,126): M=slain(f); print(f,'blade',(blade(f-START)*(1,-1,1)).round().astype(int).tolist(),'arm_l',(line(M,CH['arm_l'])*(1,-1,1)).round().astype(int).tolist()[1:6])
        M=slain(148); print('spine at the last cut',(line(M,CH['spine'])*(1,-1,1)).round().astype(int).tolist(),'blade',[(blade(i)*(1,-1,1)).round().astype(int).tolist() for i in(62,64,66)])
