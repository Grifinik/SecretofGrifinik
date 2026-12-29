import json,sys; sys.path.insert(0,'/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad/an')
from fall import *; import girl,step
exec(open(__file__.replace('export.py','look.txt')).read().split('def LOOK')[0])
MANNY='/Game/Characters/Mannequins/Anims'; CALM='/Game/Characters/Anims/A_Rifle_Calm_Idle.A_Rifle_Calm_Idle'
base={'A_Rifle_Calm_Step':CALM,'A_Rifle_Step':MANNY+'/Rifle/MF_Rifle_Idle_ADS.MF_Rifle_Idle_ADS'}; idle=MANNY+'/Unarmed/MM_Idle.MM_Idle'
out={'fps':30,'note':'Bone rotations (x,y,z,w) in the space of the parent bone, one row per frame; made by ArtSource/Anims/scripts. pelvis_cm = where the pelvis is. Bones that are not listed keep the first frame of "base".','anims':{}}
ALL={**all_(),**girl.girls(),**step.all_steps()}
for n,rows in ALL.items():
    bones=step.LEG+['spine_01'] if 'Step' in n else [b for b in SK.order if b!='root' and not b.startswith('ik_') and b not in('interaction','center_of_mass')]
    tr={}
    for b in bones:
        q=np.array([r['loc'][b] for r in rows])
        for i in range(1,len(q)):
            if q[i]@q[i-1]<0: q[i]=-q[i]
        q=np.round(q,5); tr[b]=[q[0].tolist()] if np.abs(q-q[0]).max()<2e-5 else q.tolist()
    d={'base':base.get(n,idle),'frames':len(rows),'loop':n in ('A_FP_Sit','A_Girl_Cling','A_Girl_Kneel') or 'Step' in n,'pelvis_cm':np.round([r['pel'] for r in rows],3).tolist(),'rot':tr}
    if n in VIEW: d['view_time_yaw_pitch']=VIEW[n]
    if d['loop']:
        e=max(np.abs(np.array(v[0])-np.array(v[-1])).max() for v in tr.values()); assert e<.004,(n,e)
    out['anims'][n]=d
for n,p in (('A_Girl_Cling',girl.CL),('A_Girl_Kneel',girl.KP)): out['anims'][n]['stands_at']={'x_left':float(p.o[0]),'y_forward':float(p.o[1]),'turned_right_deg':p.yaw}
json.dump(out,open(sys.argv[1],'w'),separators=(',',':')); 
for n,d in out['anims'].items(): print(n,d['frames'],round((d['frames']-1)/30,2),'s loop' if d['loop'] else 's',len(d['rot']))
