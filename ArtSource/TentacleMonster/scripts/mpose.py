# mpose.py : test poses of the tentacle monster
from mrig import *
def ten(R,k,f):        # f(i,u) -> rotation of bone i (u 0..1 along the tentacle)
    n=NTB[k]
    for i in range(n): R[tb(k,i)]=f(i,i/(n-1))
def POSES(n):
    R={}
    if n=='rest': return pose({})
    if n=='step':        # in the middle of a long step
        R.update(pelvis=(6,0,6),spine_01=(3,0,-5),spine_02=(3,0,-5),spine_03=(0,0,-6),spine_04=(-2,0,-4),neck_01=(-4,0,4),neck_02=(-3,0,4),neck_03=(-2,0,3),head=(-6,0,2),upperarm_l=(28,0,0),lowerarm_l=(-10,0,0),upperarm_r=(-26,0,0),lowerarm_r=(-22,0,0))
        for i in range(1,8): R[f'tail_0{i}']=(1.5,0,7-1.2*i)
        for a,k in enumerate(TC): ten(R,k,lambda i,u,a=a:(7*math.sin(3.2*u+a),6*math.cos(4*u+a*1.7),5*math.sin(2*u+a*2.1)))
        return pose(R,(0,-6,-12),{'l':((34,-52,8),(0,0,0)),'r':((-30,52,14),(38,0,0))})
    if n=='strike':      # bent forward, three tentacles shoot to the front, claws out
        R.update(pelvis=(14,0,0),spine_01=(6,0,0),spine_02=(6,0,0),spine_03=(6,0,0),spine_04=(5,0,0),neck_01=(-6,0,0),neck_02=(-8,0,0),neck_03=(-8,0,0),head=(-10,0,0))
        for L,s in(('l',1),('r',-1)):
            R['clavicle_'+L]=(-8,0,s*-6); R['upperarm_'+L]=(-62,s*-18,0); R['lowerarm_'+L]=(-28,0,0); R['hand_'+L]=(34,0,0)
            for q in FN: R[f'{q}_01_{L}']=(-22,0,0); R[f'{q}_02_{L}']=(-14,0,0)
        for i in range(1,8): R[f'tail_0{i}']=(-6 if i<4 else 2,0,4)
        ten(R,'A_l',lambda i,u:(6,0,0) if i<5 else (-12,0,3)); ten(R,'B_r',lambda i,u:(0,0,-9) if i<4 else (-3,0,-10)); ten(R,'C_l',lambda i,u:(-9 if i<6 else -7,0,8 if i<5 else 0)); ten(R,'A_r',lambda i,u:(5,0,-4)); ten(R,'B_l',lambda i,u:(4,0,8)); ten(R,'C_r',lambda i,u:(0,6,-6)); ten(R,'D_l',lambda i,u:(6,-4,0)); ten(R,'D_r',lambda i,u:(6,5,0))
        return pose(R,(0,-14,-26),{'l':((40,-34,8),(0,0,8)),'r':((-38,26,8),(0,0,-10))})
    if n=='rear':        # up straight, everything spread out: the moment before it jumps
        R.update(pelvis=(-14,0,0),spine_01=(-6,0,0),spine_02=(-6,0,0),spine_03=(-5,0,0),spine_04=(-4,0,0),neck_01=(8,0,0),neck_02=(10,0,0),neck_03=(12,0,0),head=(18,0,0))
        for L,s in(('l',1),('r',-1)): R['upperarm_'+L]=(-20,s*-38,0); R['lowerarm_'+L]=(-46,0,0); R['hand_'+L]=(10,0,0)
        for i in range(1,8): R[f'tail_0{i}']=(5,0,-6)
        for a,k in enumerate(TC): s=1 if k[2]=='l' else -1; ten(R,k,lambda i,u,s=s,a=a:(-7+3*u,s*-7,s*(5-9*u)))
        return pose(R,(0,8,-4),{'l':((36,-6,8),(0,0,6)),'r':((-36,-2,8),(0,0,-6))})
