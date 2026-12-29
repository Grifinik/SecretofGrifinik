import json,sys; sys.path.insert(0,'/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad/an')
from fall import *; import girl,step,seat,pistol
exec(open(__file__.replace('export.py','look.txt')).read().split('def LOOK')[0])
MANNY='/Game/Characters/Mannequins/Anims'; CALM='/Game/Characters/Anims/A_Rifle_Calm_Idle.A_Rifle_Calm_Idle'
base={'A_Rifle_Calm_Step':CALM,'A_Rifle_Step':MANNY+'/Rifle/MF_Rifle_Idle_ADS.MF_Rifle_Idle_ADS'}; idle=MANNY+'/Unarmed/MM_Idle.MM_Idle'
out={'fps':30,'note':'Bone rotations (x,y,z,w) in the space of the parent bone, one row per frame; made by ArtSource/Anims/scripts. pelvis_cm = where the pelvis is. Bones that are not listed keep the first frame of "base".','anims':{}}
you,gd,gun=pistol.play(); still=[dict(gd[0],t=i/30) for i in range(31)]
ALL={**all_(),**girl.girls(),**step.all_steps(),**seat.seats(),'A_FP_TakePistol':you,'A_Guard_Slumped':still,'A_Guard_GunTaken':gd}
VIEW['A_FP_TakePistol']=pistol.VIEW
for n,rows in ALL.items():
    bones=step.LEG+['spine_01'] if 'Step' in n else [b for b in SK.order if b!='root' and not b.startswith('ik_') and b not in('interaction','center_of_mass')]
    tr={}
    for b in bones:
        q=np.array([r['loc'][b] for r in rows])
        for i in range(1,len(q)):
            if q[i]@q[i-1]<0: q[i]=-q[i]
        q=np.round(q,5); tr[b]=[q[0].tolist()] if np.abs(q-q[0]).max()<2e-5 else q.tolist()
    d={'base':base.get(n,idle),'frames':len(rows),'loop':n in ('A_FP_Sit','A_Girl_Cling','A_Girl_Kneel') or 'Step' in n or n.startswith(('A_Sit_','A_Pilot','A_Copilot')) or n=='A_Guard_Slumped','pelvis_cm':np.round([r['pel'] for r in rows],3).tolist(),'rot':tr}
    if n=='A_FP_TakePistol':      # the pistol hangs on the bone ik_hand_gun
        q=np.array([g[1] for g in gun])
        for i in range(1,len(q)):
            if q[i]@q[i-1]<0: q[i]=-q[i]
        tr['ik_hand_gun']=np.round(q,5).tolist(); d['places_cm']={'ik_hand_gun':np.round([g[0] for g in gun],3).tolist()}
    if n in VIEW: d['view_time_yaw_pitch']=VIEW[n]
    if d['loop']:
        e=max(np.abs(np.array(v[0])-np.array(v[-1])).max() for v in tr.values()); assert e<.004,(n,e)
    out['anims'][n]=d
for n,p in (('A_Girl_Cling',girl.CL),('A_Girl_Kneel',girl.KP)): out['anims'][n]['stands_at']={'x_left':float(p.o[0]),'y_forward':float(p.o[1]),'turned_right_deg':p.yaw}
r=gd[0]; hp,hq=r['pos']['hand_l'],r['rot']['hand_l']; gp,gq=pistol.GUN,qm(pistol.GQ,pistol.MESH)
out['take_pistol']={'note':'The guard sits on the floor with his back to a wall that is 22 cm behind his mesh origin. You stand x_left cm to his left and y_forward cm in front of him, turned_right_deg from where he faces.',
 'you':{'x_left':float(pistol.YOU.o[0]),'y_forward':float(pistol.YOU.o[1]),'turned_right_deg':pistol.YOU.yaw},'pistol_in_his_hand_l':{'place_cm':np.round(qr(qi(hq),gp-hp),3).tolist(),'turn_xyzw':np.round(qm(qi(hq),gq),5).tolist()},
 'fingers_open_s':{k:list(v) for k,v in pistol.OPEN.items()},'pistol_leaves_his_hand_s':pistol.TAKE,'you_look_at_it_s':[5.8,7.0],'you_look_at_his_face_s':[7.35,8.1],'length_s':pistol.T}
json.dump(out,open(sys.argv[1],'w'),separators=(',',':')); 
for n,d in out['anims'].items(): print(n,d['frames'],round((d['frames']-1)/30,2),'s loop' if d['loop'] else 's',len(d['rot']))
