import pickle,numpy as np,bpy; from posing import *
from PIL import Image
for nme in('calm','aim'):
    R=pickle.load(open(f'work/{nme}.pkl','rb')); f=gun_at(R)
    # inverse: f(q)=q@A+b
    b=f(np.zeros((1,3)))[0]; A=np.array([f(np.eye(3)[i:i+1])[0]-b for i in range(3)]); inv=lambda p:(p-b)@np.linalg.inv(A)
    for k in('hand_r','index_01_r','index_03_r','middle_01_r','middle_03_r','pinky_03_r','thumb_03_r','hand_l','index_01_l','middle_01_l','middle_03_l','pinky_01_l','pinky_03_l','thumb_02_l','thumb_03_l'):
        if k in R: print(nme,k,inv(np.array(R[k][2])*M_).round(1))
    bs=np.load('work/Guard.npz'); bn=[str(x) for x in bs['bones']]; bv=skin_base(bs['v'].astype(float),bs['w'],bn,R)
    np.save(f'work/hands_{nme}.npy',inv(bv))
    for s in 'rl':
        ix=[i for i,x in enumerate(bn) if x.endswith('_'+s) and x.startswith(('hand','thumb','index','middle','ring','pinky'))]; m=bs['w'][:,ix].sum(1)>.6; q=inv(bv[m]); print(nme,s,'box',q.min(0).round(1),q.max(0).round(1))
with bpy.data.libraries.load('/home/user/SecretofGrifinik/ArtSource/Items/Weapons.blend') as (s,d): print(s.objects); d.objects=['SM_Rifle_Faction']
og=d.objects[0]; q=np.array([(og.matrix_world@v.co)[:] for v in og.data.vertices]); og.data.calc_loop_triangles(); t=np.array([x.vertices[:] for x in og.data.loop_triangles]); print('tris',len(t)); np.savez('work/rifle.npz',v=q,f=t)
import matplotlib
