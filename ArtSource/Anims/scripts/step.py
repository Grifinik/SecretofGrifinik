import sys,json; sys.path.insert(0,'/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad/an')
from fall import *
GUARD=json.loads('''{"pelvis":[0.3787,-0.5946,0.2526,0.6627,2.99,-2.39,93.08],"thigh_r":[-0.0993,0.1605,-0.9818,0.0214],"calf_r":[0.1228,0.0193,0.2106,0.9696],"foot_r":[-0.0853,0.0249,-0.0857,0.9923],"ball_r":[-0.001,0.0015,0.7085,0.7057],"thigh_l":[-0.1641,-0.1007,0.0246,0.981],"calf_l":[-0.0665,-0.0171,0.2235,0.9723],"foot_l":[-0.0452,0.0842,-0.0866,0.9917],"ball_l":[-0.0029,0.002,0.7137,0.7004]}''')
LEG=['pelvis']+[a+s for s in 'lr' for a in ('thigh_','thigh_twist_01_','thigh_twist_02_','calf_','calf_twist_01_','calf_twist_02_','foot_','ball_')]
def two(a,b): c=np.cross(a,b); return qn([*c,1+a@b])
def steps(loc0,pel0,dur=.9,lift=6.5,fps=30):
    pos0,rot0=SK.from_local(loc0,pel0); out=[]; N=int(round(dur*fps))+1; tau=2*math.pi; mid=(pos0['foot_l']+pos0['foot_r'])/2
    base={sd:A([pel0[0]+(1 if sd=='l' else -1)*11.5+(pos0['foot_'+sd][0]-mid[0])*.15,pel0[1]+(pos0['foot_'+sd][1]-mid[1])*.35,pos0['foot_'+sd][2]]) for sd in 'lr'}
    for i in range(N):
        u=i/(N-1); loc=dict(loc0); side=math.sin(tau*(u+.02)); pel=pel0+A([-2.3*side*1.0,0,-1.6+.9*math.cos(2*tau*u)])   # left foot up in the first half: the weight is on the right (-X)
        wob=qm(ax((0,1,0),1.6*side),ax((0,0,1),2.2*math.cos(tau*u))); rp=qn(qm(wob,rot0['pelvis'])); loc['pelvis']=rp   # (the pelvis hangs on the root, which does not turn)
        loc['spine_01']=qn(qm(qi(rp),qm(qm(ax((0,0,1),-1.2*math.cos(tau*u)),wob if False else A([0,0,0,1.])),rot0['spine_01'])))
        rot={'root':rot0['root'],'pelvis':rp}; P={}
        for sd,ph in (('l',0.),('r',.5)):
            v=((u-ph)%1.)/.5; up=math.sin(math.pi*v)**1.2 if v<1 else 0; tgt=base[sd]+A([0,up*1.5,lift*up]); fr=qn(qm(ax((1,0,0),-14*up),rot0['foot_'+sd]))
            s0=pel+qr(rp,SK.T['thigh_'+sd]); th0,ca0=qn(qm(rp,loc0['thigh_'+sd])),None
            la=np.linalg.norm(SK.T['calf_'+sd]); lb=np.linalg.norm(SK.T['foot_'+sd]); d=tgt-s0; L=min(np.linalg.norm(d),(la+lb)*.998); q=un(d); x=(la*la+L*L-lb*lb)/(2*L); h=math.sqrt(max(0,la*la-x*x))
            kd=un(A([0.35*(1 if sd=='l' else -1),1,0])); pv=un(kd-q*(kd@q)); k=s0+q*x+pv*h
            th=qn(qm(two(un(qr(rot0['thigh_'+sd],SK.T['calf_'+sd])),un(k-s0)),rot0['thigh_'+sd])); ca=qn(qm(two(un(qr(rot0['calf_'+sd],SK.T['foot_'+sd])),un(s0+q*L-k)),rot0['calf_'+sd]))
            loc['thigh_'+sd]=qn(qm(qi(rp),th)); loc['calf_'+sd]=qn(qm(qi(th),ca)); loc['foot_'+sd]=qn(qm(qi(ca),fr))
        ps,rt=SK.from_local(loc,pel); out.append(dict(t=i/fps,loc=loc,pel=pel,pos=ps,rot=rt))
    return out
def bases():
    g={n:SK.all[n]['local'] for n in SK.order}; G={n:qn(g[n]['rotation_quat_xyzw']) for n in SK.order}
    for k,v in GUARD.items(): G[k]=qn(v[:4])
    EL,EP,_=load_pose('/mnt/project-files/realistic/scripts_v2/pose_elite.json')
    for n in SK.order:   # (to look at: the upper body of the aiming pose)
        if n not in GUARD: G[n]=EL[n]
    return {'A_Step':(IL,IP),'A_Rifle_Calm_Step':(G,A(GUARD['pelvis'][4:])),'A_Rifle_Step':(EL,EP)}
def all_steps(): return {n:steps(*b) for n,b in bases().items()}
if __name__=='__main__':
    import pickle; R=all_steps(); pickle.dump(R,open('step.pkl','wb'))
    for n,r in R.items(): print(n,len(r),'ball min',round(min(float(x['pos']['ball_'+s][2]) for x in r for s in 'lr'),1),'feet',np.round(r[0]['pos']['foot_l']),np.round(r[0]['pos']['foot_r']))
