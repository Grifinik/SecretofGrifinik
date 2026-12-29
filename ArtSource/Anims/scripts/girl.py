import sys; sys.path.insert(0,'/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad/an')
from fall import *
SC=.865
class Place:   # where the girl stands in the player's body space, and which way she faces (z turn, + = to the right)
    def __init__(s,x,y,yaw): s.o=A([x,y,0.]); s.q=ax((0,0,1),yaw); s.yaw=yaw
    def p(s,v): return qr(qi(s.q),A(v,float)-s.o)/SC
    def d(s,v): return qr(qi(s.q),A(v,float))
def lookat(frm,to):
    d=un(A(to)-A(frm)); return (math.degrees(math.asin(d[2])),0,-math.degrees(math.atan2(d[0],d[1])))
EYE=A([0,12.,166.])
# --- she holds your sleeve with both hands, close behind your left arm, and looks up at you
CL=Place(56,-15,42)
hr,hl=CL.p((33.5,1,103)),CL.p((36.5,12.5,97))
CLING=K(STAND,pel=(-3,3,91.5),pel_r=(-4,2,6),spine=(-6,3,4),head=(0,0,0),
 hand_r=hr,elb_r=(-.5,-.5,-1),fdir_r=CL.d((-.55,.8,.1)),palm_r=CL.d((-.8,-.5,-.1)),curl_r=(38,6,30),
 hand_l=hl,elb_l=(.7,-.3,-1),fdir_l=CL.d((-.75,.55,.25)),palm_l=CL.d((-.55,-.8,-.1)),curl_l=(38,6,30),
 clav_l=(9,10),clav_r=(9,10),foot_l=(10,4,8.3),foot_r_l=(0,0,-8),knee_l=(.1,1,0),foot_r=(-9,-9,8.3),foot_r_r=(0,0,14),knee_r=(.05,1,0))
hd=A([-3.,12,160.]); e=lookat(hd,CL.p(EYE)); CLING['head']=A([min(34,e[0]*.8),3,e[2]*.9]); print('cling head',CLING['head'])
def loop(P,dur,br=1.4,sh=.5,sway=.6,fps=30,hz=2):
    out=[]; N=int(dur*fps)+1; tau=2*math.pi
    for i in range(N):
        t=i/fps; u=t/dur; p=copy.deepcopy(P); b=math.sin(tau*hz*u); b2=math.sin(tau*hz*u-.6); s=(math.sin(tau*29*u)+math.sin(tau*37*u+1))*.5
        p['spine']=p['spine']+A([br*b*.6,sway*.5*math.sin(tau*u),.3*math.sin(tau*u+1)]); p['clav_l']=p['clav_l']+A([br*b2,0]); p['clav_r']=p['clav_r']+A([br*b2,0])
        p['head']=p['head']+A([sway*math.sin(tau*u+2)+.3*sh*s,sway*math.sin(tau*u+.5),1.2*sway*math.sin(tau*u)+.3*sh*s]); p['pel']=p['pel']+A([.35*sway*math.sin(tau*u),0,.12*b]); p['t']=t; out.append(p)
    return out
# --- she kneels at your left side, facing you, sits on her heels; her right hand lies on your left forearm
KP=Place(72,-48,86)
fore=(34.0,-66.0,24.0)   # a point on your left forearm while you sit (hand on the floor at 35,-74)
KN=K(STAND,pel=(0,-22,38),pel_r=(-20,0,0),spine=(-20,0,0),head=(0,0,0),
 hand_r=KP.p((39,-62,31)),elb_r=(-.6,-.6,-.6),fdir_r=KP.d((-.92,-.25,-.25)),palm_r=KP.d((-.25,-.1,-.95)),curl_r=(18,4,12),
 hand_l=(14,-1,31),elb_l=(1,-.6,.2),fdir_l=(-.25,.75,-.6),palm_l=(-.1,-.6,-.8),curl_l=(12,0,8),clav_l=(4,4),clav_r=(4,12),
 foot_l=(11,-38,8),foot_r_l=(-84,0,-4),knee_l=(.12,1,-.15),toe_l=0,foot_r=(-11,-38,8),foot_r_r=(-84,0,4),knee_r=(-.12,1,-.15),toe_r=0)
hd=A([0.,8,100.]); e=lookat(hd,KP.p((-2,-50,84))); KN['head']=A([e[0]-4,0,e[2]*.8]); print('kneel head',KN['head'])
KB=K(STAND,pel=(0,-6,68),pel_r=(-14,0,0),spine=(-20,0,0),head=(-20,0,6),hand_r=(-22,24,82),elb_r=(-1,-.6,0),fdir_r=(-.1,.8,-.5),palm_r=(.3,-.4,-.8),hand_l=(20,20,78),elb_l=(1,-.6,0),fdir_l=(-.1,.8,-.5),palm_l=(-.3,-.4,-.8),
 foot_l=(12,8,8.4),foot_r_l=(0,0,-6),knee_l=(.12,1,0),foot_r=(-11,-32,16),foot_r_r=(-44,0,6),knee_r=(-.1,1,-.1),toe_r=40)
KC=K(KB,pel=(0,-12,50),pel_r=(-10,0,0),spine=(-20,0,0),head=(-12,0,10),hand_r=(-20,30,64),hand_l=(16,24,58),foot_l=(12,-12,14),foot_r_l=(-40,0,-5),toe_l=30,knee_l=(.12,1,-.1),foot_r=(-11,-38,9),foot_r_r=(-80,0,4),knee_r=(-.12,1,-.15),toe_r=10)
KIN=[(0,STAND),(.42,KB),(.82,KC),(1.2,KN),(1.3,KN)]
KOUT=[(0,KN),(.4,KC),(.75,KB),(1.15,STAND),(1.2,STAND)]
def girls():
    return {'A_Girl_Cling':bake(loop(CLING,4.0,sh=1.0)),'A_Girl_Kneel_In':bake(animate(KIN,1.3),lambda t:1-sm(t/.2)),'A_Girl_Kneel':bake(loop(KN,4.0,br=1.0,sh=0,sway=.8,hz=1)),'A_Girl_Kneel_Out':bake(animate(KOUT,1.2),lambda t:sm((t-.85)/.3))}
if __name__=='__main__':
    import pickle; R=girls(); R['places']={'A_Girl_Cling':CL.__dict__,'A_Girl_Kneel':KP.__dict__}; pickle.dump(R,open('girl.pkl','wb'))
    for n,rows in R.items():
        if n=='places': continue
        r=rows[len(rows)//2]; print(n,len(rows),'far',sorted({(f[0],round(r['t'],2),float(f[1])) for r in rows for f in (r['far'] or [])},key=lambda x:x[1])[:6],'twist',np.round(np.abs(A([r['tw'] for r in rows])).max(0)),'head',np.round(r['pos']['head']))
        print('   lowest',sorted((round(float(r['pos'][n][2]),1),n) for n in SK.order if n!='root' and not n.startswith('ik') and n not in('interaction','center_of_mass'))[:4])
