# ex_detail.py: small things for plain walls and floors (run by placement.py after everything else stands).
# Wall pieces and prints go only where the wall is free: not on doors, signs, furniture, keycards, drawings or other pieces.
import random
WB={x['name']:x for x in P if x.get('bounds')}
def dcl(t,face,x,y,z,yaw,w,hh=0): D.append({'t':t,'face':face,'loc':[round(x,1),round(y,1),round(z,1)],'yaw':round(yaw%360,1),'size':[round(w),round(hh or w)]})
WLL=re.compile(r'W[XY]-?\d|Hub_|Cor_|Sec_|Sto_|Obs_|Girl_[NESW]|(Hangar|Hall|Arm|Tower|Range|LiftTop|Hull)_[NESW]|.*(Floor|Ceil|Ground|Slab|Roof)|_Block|Block_|NightSky|Sea$|Train_Mat|Helipad|Hall_Carpet')
OCC=[]; PRT=[]; BODY=[]; DOORS=[]      # boxes (x0,x1,y0,y1,z0,z1): things, prints on walls, bodies and items on the floor, doors
def box_(x,y,yaw,hx,hy,z0,z1,ox=0,oy=0):
    w=math.radians(yaw); c,s=abs(math.cos(w)),abs(math.sin(w)); a,b=hx*c+hy*s,hx*s+hy*c; X_=x+ox*math.cos(w)-oy*math.sin(w); Y_=y+ox*math.sin(w)+oy*math.cos(w); return (X_-a,X_+a,Y_-b,Y_+b,z0,z1)
for a in A:
    l=a['label']; x,y,z=a['loc']; cl=a['cls']
    if 'TextRender' in cl: PRT.append(box_(x,y,a['rot'][2]+90,150,14,z-30,z+34)); continue
    if 'generated' in cl:
        if l.startswith('Door'): DOORS.append((x,y)); OCC.append((x-128,x+128,y-128,y+128,z-20,z+335))
        elif re.match('Fallen|Dead|Item|Keycard|Look|Talk|Guard|Girl|Hide|Locker|Gear|Range|Trainee|Shooter|Instr|Elite|Quarter|Squad|Escort|Villain',l): BODY.append((x,y)); (OCC.append((x-55,x+55,y-55,y+55,z-60,z+110)) if re.match('Item|Keycard|Look|Talk_Dr|Hide|Locker|Gear',l) else None)
        continue
    if a.get('mesh') not in('Cube','Cylinder','Sphere') or WLL.match(l) or a.get('mat')=='MI_Blood': continue
    s=[abs(v)*50 for v in a['scale']]
    if max(s[:2])>1300: continue
    OCC.append(box_(x,y,a['rot'][2],s[0],s[1],z-s[2],z+s[2]))
for e in X:
    if e['group'] in('Lamps','LampsGlow','AlarmLamps','AlarmLampsGlow','Clutter','Trays','Ducts'): continue
    x,y,z=e['loc']
    if e['group']=='RoomProps': OCC.append(box_(x,y,e['rot'][2],e['scale'][0]*50,e['scale'][1]*50,z-e['scale'][2]*50,z+e['scale'][2]*50)); continue
    b=WB.get(e['m'])
    if b and b.get('real'): (x0,y0,z0),(x1,y1,z1)=b['bounds']; s=e['scale']; OCC.append(box_(x,y,e['rot'][2],(x1-x0)/2*s[0],(y1-y0)/2*s[1],z+z0,z+z1,(x0+x1)/2*s[0],-(y0+y1)/2*s[1]))
for d in D:
    if d['t'].startswith('Drawing'): x,y,z=d['loc']; PRT.append((x-40,x+40,y-40,y+40,z-40,z+40))
SG=defaultdict_=None
from collections import defaultdict as _dd
SG=_dd(list)
for s in SOL:
    for i in range(int(s[0]//500),int(s[1]//500)+1):
        for j in range(int(s[2]//500),int(s[3]//500)+1): SG[(i,j)].append(s)
def solid(x,y,z): return any(s[0]-1<=x<=s[1]+1 and s[2]-1<=y<=s[3]+1 and s[4]<=z<=s[5] for s in SG.get((int(x//500),int(y//500)),()))
def hit(B_,q): return any(b[0]<q[1] and b[1]>q[0] and b[2]<q[3] and b[3]>q[2] and b[4]<q[5] and b[5]>q[4] for b in B_)
class Run:      # a straight piece of wall seen from one side: axis 'x' or 'y', its face at `fix`, n = from the room into the wall
    def __init__(s,zone,kind,axis,fix,a0,a1,n,z0,H): s.zone,s.kind,s.axis,s.fix,s.a0,s.a1,s.n,s.z0,s.H=zone,kind,axis,fix,a0,a1,n,z0,H; s.yaw=(180 if n>0 else 0) if axis=='x' else (90 if n>0 else 270); s.L=a1-a0
    def at(s,t): return (t,s.fix) if s.axis=='x' else (s.fix,t)
    def box(s,t,w,z0,z1,dep):
        a,b=(s.fix-dep,s.fix+8) if s.n>0 else (s.fix-8,s.fix+dep); return (t-w/2,t+w/2,a,b,z0,z1) if s.axis=='x' else (a,b,t-w/2,t+w/2,z0,z1)
    def wall(s,t,w,z):      # is there wall behind all of it?
        n=max(2,int(w//35)+1); f=s.fix+s.n*10
        return all(solid(*((q,f) if s.axis=='x' else (f,q)),z) for q in [t-w/2+w*i/n for i in range(n+1)])
    def free(s,t,w,z0,z1,dep,mg=8,wear=False):
        if t-w/2<s.a0+4 or t+w/2>s.a1-4: return False
        q=s.box(t,w+2*mg,z0-mg,z1+mg,dep)
        return s.wall(t,w,(z0+z1)/2) and not hit(PRT,q) and (wear or not hit(OCC,q))
R=random.Random(20)
def spots(run,w,where): 
    c=(run.a0+run.a1)/2; n=int(max(0,run.L-w)//20)+1; T_=[run.a0+w/2+6+20*i for i in range(n)]
    if where=='c': T_.sort(key=lambda t:abs(t-c))
    else: R.shuffle(T_)
    return T_
SZ={'NoticeBoard':175,'Whiteboard':180,'WallClock':288,'HoseCabinet':130,'FirstAid':152,'WallScreen':215,'PipeDrop':0,'WallPanel':160,'WallPhone':150,'Speaker':338}
def hang(run,m,where='r',z=None):      # one object on the wall
    if m in('PipeDrop','WallPanel') and run.H!=400: return False
    b=WB.get(m); (x0,y0,z0),(x1,y1,z1)=b['bounds']; w=2*max(abs(x0),abs(x1)); z=run.z0+(SZ[m] if z is None else z); top=min(z+z1,run.z0+run.H-45 if m in('PipeDrop','WallPanel') else 1e9)
    for t in spots(run,w,where):
        if run.free(t,w,z+z0,top,-y0+2,10): x,y=run.at(t); add(m,x,y,z,run.yaw,'WallBits' if m not in('PipeDrop','WallScreen') else 'Walls'); OCC.append(run.box(t,w,z+z0,z+z1,-y0)); return t
    return False
def print_(run,t_,w,hh,z,where='r',frame=False,wear=False):      # a flat print on the wall
    for t in spots(run,w,where):
        if run.free(t,w,run.z0+z-hh/2,run.z0+z+hh/2,4,10,wear):
            x,y=run.at(t); dcl(t_,'wall',x,y,run.z0+z,run.yaw,w,hh); PRT.append(run.box(t,w,run.z0+z-hh/2,run.z0+z+hh/2,4))
            if frame: add('PosterFrame',x,y,run.z0+z,run.yaw,'WallBits')
            return t
    return False
def poster(run,n,where='r',z=182): return print_(run,n,58,88,z,where,True)
def letters(run,n,w=480,z=292):
    w=min(w,run.L*.8); return w>150 and print_(run,n,w,w/8,z,'c')
def wear(run,p,kinds,step=280):      # streaks, damp, rust, peeling paint: may lie behind things, but not under signs and prints
    t=run.a0+R.uniform(40,step)
    while t<run.a1-60:
        if R.random()<p:
            k=R.choice(kinds); w,hh={'Streaks_A':(R.uniform(230,340),R.uniform(200,330)),'Streaks_B':(R.uniform(230,340),R.uniform(180,300)),'RustLeak':(R.uniform(60,110),R.uniform(170,290)),'Damp':(R.uniform(210,330),R.uniform(130,210)),'Peel_A':(R.uniform(90,165),)*2,'Peel_B':(R.uniform(90,165),)*2,'Cracks':(R.uniform(170,260),)*2}[k]
            z=run.H-hh/2-1 if k[0] in 'SR' else hh/2+1 if k=='Damp' else R.uniform(150,250)
            if run.free(t,w*.92,run.z0+z-hh*.45,run.z0+z+hh*.45,4,0,True): x,y=run.at(t); dcl(k,'wall',x,y,run.z0+z,run.yaw,w,hh)
        t+=step*R.uniform(.7,1.5)
def stand(run,m,where='r',clear=95):      # an object on the floor against the wall, with its own blocking box
    b=WB.get(m); w,d,hh=b['size']; 
    for t in spots(run,w,where):
        q=run.box(t,w,run.z0+2,run.z0+hh,d+8); x,y=run.at(t); o=(d/2+6)*-run.n; x,y=(x,y+o) if run.axis=='x' else (x+o,y)
        if not run.free(t,w,run.z0+4,run.z0+hh,d+clear,6) or any(abs(x-a_)<w/2+130 and abs(y-b_)<w/2+130 for a_,b_ in BODY) or any(math.hypot(x-a_,y-b_)<230+w/2 for a_,b_ in DOORS+DR): continue
        add(m,x,y,run.z0,run.yaw,'RoomThings'); OCC.append(q); EXS.append({'loc':[round(x,1),round(y,1),round(run.z0+hh/2,1)],'yaw':run.yaw,'size':[w-6,d-6,hh]}); return t
    return False
EXS=[]; DR=[(a['loc'][0],a['loc'][1]) for a in A if '_top' in a['label'] and a.get('mat')=='MI_Wall']
def rect(zone,kind,x0,y0,x1,y1,z0=0,H=400,out=False):
    s=-1 if out else 1; return [Run(zone,kind,'x',y1,x0,x1,s,z0,H),Run(zone,kind,'x',y0,x0,x1,-s,z0,H),Run(zone,kind,'y',x1,y0,y1,s,z0,H),Run(zone,kind,'y',x0,y0,y1,-s,z0,H)]
def floor(t,x,y,yaw,w,hh=0,z=0):
    if t!='Patch': dcl(t,'floor',x,y,z,yaw,w,hh)   # (the repaired patch looks like a carpet from afar)
def line(t,x0,y0,x1,y1,w=10,z=0,step=400):      # a painted line between two points
    L=math.hypot(x1-x0,y1-y0); n=max(1,round(L/step)); yaw=math.degrees(math.atan2(y1-y0,x1-x0))
    for i in range(n): q=(i+.5)/n; floor(t,x0+(x1-x0)*q,y0+(y1-y0)*q,yaw,L/n+1,w,z)
def bay(x,y,w,d,yaw=0,z=0,num=None): floor('BayCorners',x,y,yaw,w,d,z); num and floor(f'Num_{num}',x,y,yaw,90,90,z)
if lv=='breakout':
    RUN=[]; segs=_dd(list)
    for (c,r),z in G.items():
        if z in dark: continue
        for (dx,dy),yaw in FY.items():
            if G.get((c+dx,r-dy))==z: continue
            if not wall_at(cx(c)+dx*200,cy(r)+dy*200) and not ndoor(cx(c)+dx*200,cy(r)+dy*200,30): continue
            segs[(z,dx,dy,r if dy else c)].append(c if dy else r)
    for (z,dx,dy,f),L in segs.items():
        L.sort(); g=[[L[0]]]
        for v in L[1:]: g[-1].append(v) if v==g[-1][-1]+1 else g.append([v])
        for q in g:
            if dy: RUN.append(Run(z,KD.get(z,z),'x',cy(f)+dy*PW,cx(q[0])-190,cx(q[-1])+190,dy,0,400))
            else: RUN.append(Run(z,KD.get(z,z),'y',cx(f)+dx*PW,cy(q[-1])-190,cy(q[0])+190,dx,0,400))
    RUN+=rect('START','START',10,-590,990,590)+rect('SEC_OFFICE','office',310,610,890,1190)+rect('STORE_A','crates',1410,-790,1990,-210)+rect('COR0','COR',1010,-190,2700,190)
    BZ=_dd(list); [BZ[q.zone].append(q) for q in RUN]
    for q in BZ.values(): q.sort(key=lambda q:-q.L)
    def some(z,k=0): L=BZ[z]; return L[k%len(L)]
    def room(z,obj=(),pst=(),name=None,nw=480,big=1,w=.3,kinds=('Streaks_A','Streaks_B','Damp','Peel_A','Streaks_B','Damp','Peel_B')):
        L=BZ.get(z)
        if not L: return
        if name:
            for q in L[:big]: letters(q,name,nw)
        for i,m in enumerate(obj):
            for j in range(len(L)):
                q=L[(i+j)%len(L)]
                if (stand(q,m) if m in('Vending','TrashBin','DeadPlant') else hang(q,m,'c' if m=='WallClock' else 'r')): break
        for i,m in enumerate(pst):
            for j in range(len(L)):
                q=L[(i+1+j)%len(L)]
                if (print_(q,m,*{'Notices_A':(118,59,172),'Notices_B':(118,59,172)}.get(m,(46,46,192))) if m[:4] in('Warn','Noti') else poster(q,m)): break
        for q in L: wear(q,w,kinds)
    room('START',('NoticeBoard','WallClock','WallScreen','WallPhone','TrashBin','Speaker','Whiteboard'),('Poster_3','Poster_1','Plan','Notices_A','Poster_4','Warn_Danger'),None,w=.25)
    room('SEC_OFFICE',('WallScreen','WallClock','NoticeBoard'),('Notices_B',),w=.2); room('STORE_A',('PipeDrop',),('Warn_Danger','Warn_Fire'),w=.45); 
    room('CAFE',('Vending','Vending','NoticeBoard','WallClock','TrashBin','TrashBin','WallScreen','HoseCabinet','DeadPlant','FirstAid','Speaker','Whiteboard'),('Poster_2','Poster_4','Poster_1','Poster_3','Notices_A','Notices_B','Plan','Warn_Fire'),'St_Cafeteria',560,2,.35)
    room('LAB',('Whiteboard','Whiteboard','WallClock','FirstAid','NoticeBoard','WallPanel','WallScreen','WallPhone','HoseCabinet','TrashBin','Speaker'),('Warn_Eyes','Poster_3','Warn_Danger','Poster_1','Notices_A','Warn_Rad','Plan'),'St_Lab',560,2,.22)
    room('SERVER',('WallScreen','WallPanel','WallPanel','WallClock','PipeDrop'),('Warn_Volt','Warn_Volt','Poster_4','Notices_B'),w=.22)
    room('DORMS',('NoticeBoard','WallClock','TrashBin','DeadPlant','Speaker','HoseCabinet'),('Poster_2','Poster_1','Poster_4','Notices_A','Plan'),'St_Dormitory',480,1,.4)
    room('MEDICAL',('FirstAid','Whiteboard','WallClock','NoticeBoard','WallScreen','TrashBin'),('Plan','Poster_3','Warn_Eyes','Notices_B'),'St_Medical',480,1,.25)
    room('LOBBY',('NoticeBoard','WallClock','WallScreen','WallPhone','TrashBin','DeadPlant','HoseCabinet','Speaker','PipeDrop'),('Plan','Poster_2','Poster_1','Poster_3','Notices_A','Poster_4'),'St_Lobby',480,2,.35)
    room('OFFICE',('Whiteboard','NoticeBoard','WallClock','DeadPlant','TrashBin','WallPhone'),('Poster_4','Poster_1','Notices_A','Notices_B','Poster_2'),w=.25)
    room('ARMORY',('WallPanel','WallClock','NoticeBoard'),('Warn_Danger','Notices_A','Warn_Eyes','Poster_2'),'St_Armory',420,1,.25)
    room('LIFT',('WallPhone',),('Plan','Warn_Danger'),w=.4); room('LIFTTOP',('WallPhone',),('Warn_Danger',),w=.5)
    CK=('Streaks_A','Streaks_B','RustLeak','Damp','Peel_A','Cracks','RustLeak')
    for q in BZ['CHAMBER']:
        if q.L>2000: letters(q,'St_Containment',760,250)
        for i in range(max(1,int(q.L//900))): w=R.uniform(230,330); print_(q,'Claws',w,w*.85,R.uniform(120,230))
        wear(q,.75,CK,230)
    KO={'shelves':(('WallClock','NoticeBoard','TrashBin'),('Poster_4','Notices_A')),'office':(('Whiteboard','WallScreen','WallClock','NoticeBoard'),('Poster_1','Notices_B')),'machines':(('PipeDrop','WallPanel','HoseCabinet','PipeDrop','WallPhone'),('Warn_Volt','Warn_Danger','Poster_2')),
        'tanks':(('PipeDrop','WallPanel','PipeDrop','HoseCabinet'),('Warn_Danger','Poster_2')),'bunks':(('NoticeBoard','WallClock','DeadPlant','TrashBin','Speaker'),('Poster_4','Poster_1','Poster_2','Notices_A')),'security':(('WallScreen','NoticeBoard','WallPhone','WallClock','WallScreen'),('Poster_1','Plan','Notices_B')),
        'storage':(('PipeDrop','FirstAid'),('Warn_Danger','Notices_A')),'lab':(('Whiteboard','WallClock','FirstAid','WallPanel','NoticeBoard'),('Warn_Eyes','Poster_3','Notices_B')),'showers':(('PipeDrop','WallClock'),('Poster_3',)),'crates':(('HoseCabinet','PipeDrop','WallPhone'),('Warn_Danger','Notices_B','Warn_Fire')),
        'servers':(('WallScreen','WallPanel','WallPhone'),('Warn_Volt','Poster_4')),'lockers':(('WallClock','NoticeBoard'),('Poster_2','Notices_A')),'kitchen':(('Vending','NoticeBoard','WallClock','TrashBin'),('Poster_4','Poster_2','Notices_B')),'medical':(('FirstAid','Whiteboard','WallClock'),('Warn_Eyes','Plan','Poster_3')),
        'kennels':(('HoseCabinet','PipeDrop'),('Warn_Danger',)),'workshop':(('WallPanel','WallClock','NoticeBoard','FirstAid'),('Warn_Eyes','Warn_Danger','Poster_2')),'benches':(('WallClock','DeadPlant'),('Poster_4','Poster_1')),'consoles':(('WallScreen','WallScreen','WallPanel','WallPanel','Whiteboard','WallClock','WallPhone','NoticeBoard','HoseCabinet','PipeDrop','PipeDrop'),('Warn_Rad','Warn_Rad','Warn_Volt','Poster_3','Plan','Poster_1')),
        'morgue':(('WallClock','WallPhone'),('Warn_Danger','Notices_A')),'vehicles':(('HoseCabinet','WallPanel','WallClock','NoticeBoard','PipeDrop'),('Warn_Fire','Warn_Danger','Poster_2','Poster_3'))}
    ST={'GENERATOR':'St_Generator','REACTOR':'St_Reactor','QUARTERS_A':'St_Quarters','QUARTERS_B':'St_Quarters','LIBRARY':'St_Silence','QUIET_RM':'St_Silence','ISOLATION':'St_Medical','MOTOR_POOL':'St_NoSmoking','BOILER':'St_NoSmoking','INCINERATOR':'St_NoSmoking','LAB_B':'St_Lab'}
    WK={'cell':(.75,CK),'holding':(.75,CK),'machines':(.5,CK),'tanks':(.65,CK),'showers':(.6,CK),'kennels':(.6,CK),'vehicles':(.45,CK),'crates':(.45,CK),'storage':(.45,CK),'morgue':(.35,CK),'workshop':(.4,CK)}
    for z,rw in RM.items():
        if z in dark or z not in BZ: continue
        k=rw[2]; o,p_=KO.get(k,((),())); w,kk=WK.get(k,(.28,('Streaks_A','Streaks_B','Damp','Peel_A','Streaks_A','Damp','Peel_B')))
        if k in('cell','holding'):
            for q in BZ[z]:
                if h(z,q.axis,q.n)%3==0: print_(q,'Claws',R.uniform(130,200),R.uniform(120,170),R.uniform(120,190))
        room(z,o,p_,ST.get(z),420,1,w,kk)
    # corridors: something every few metres, more along the containment hall; the sector letter depends only on where it is
    for q in RUN:
        if q.kind!='COR': continue
        n=int(q.L//400)+(1 if q.L%400>200 else 0); busy=1.7 if q.axis=='x' and -4400<q.fix<-3700 else 1.25
        for i in range(n):
            t0=q.a0+400*i; S_=Run(q.zone,q.kind,q.axis,q.fix,max(q.a0,t0-20),min(q.a1,t0+420),q.n,0,400); k=(h('cw',round(q.fix),round(t0),q.n)%1000)/10/busy; mx=q.at(t0+200)[0]
            sec='A' if mx<7100 else 'B' if mx<12300 else 'C' if mx<18000 else 'D'; v=h('v',round(t0),round(q.fix))
            if k<8: poster(S_,'Poster_%d'%(1+v%4))
            elif k<13: print_(S_,'Sector_'+sec,150,150,225,'c')
            elif k<17: print_(S_,'Notices_'+'AB'[v%2],118,59,172)
            elif k<20: poster(S_,'Plan')
            elif k<24: hang(S_,'WallPhone')
            elif k<28: hang(S_,'PipeDrop')
            elif k<32: hang(S_,'HoseCabinet')
            elif k<35: hang(S_,'WallPanel')
            elif k<39: print_(S_,['Warn_Volt','Warn_Danger','Warn_Rad','Warn_Fire'][v%4],46,46,195)
            elif k<44: hang(S_,'Speaker')
            elif k<46: hang(S_,'NoticeBoard')
            elif k<48: hang(S_,'WallClock')
        wear(q,.42,('Streaks_A','Streaks_B','Damp','Peel_A','Streaks_A','RustLeak','Streaks_B','Damp','Peel_B'),330)
    # 682 came this way: claw marks along the chase corridor; shots and hands near the dead guards
    for q in BZ['COR']:
        if q.axis=='x' and -4400<q.fix<-3700:
            for i in range(int(q.L//1300)): w=R.uniform(180,280); print_(q,'Claws',w,w*.8,R.uniform(110,200))
    n=[0,0]
    for a in A:
        if not re.match(r'(Fallen|Dead)_\d+$',a['label']): continue
        x,y,z=a['loc']; best=None
        for q in RUN:
            t,o=(x,y-q.fix) if q.axis=='x' else (y,x-q.fix)
            if q.a0+90<t<q.a1-90 and abs(o)<260 and q.n*o<=0 and (best is None or abs(o)<best[0]): best=(abs(o),q,t)
        if not best: continue
        _,q,t=best; k=h('shot',a['label'])%10; S_=Run(q.zone,q.kind,q.axis,q.fix,max(q.a0,t-180),min(q.a1,t+180),q.n,0,400)
        if k<6 and print_(S_,'BulletHoles',150,150,R.uniform(130,180),'c'): n[0]+=1
        elif k<8 and n[1]<6 and print_(S_,'HandSmear',95,95,125,'c'): n[1]+=1
    print('  shots',n)
    # ---- floors
    for (c,r),z in sorted(G.items()):
        if z in dark or z=='OUTSIDE': continue
        x,y=cx(c),cy(r); kd=KD.get(z,z); q=h('fl2',c,r)%100; u=lambda k:(h('u',k,c,r)%1000)/1000
        if z=='COR':
            ax,ay=dirs(c,r); yw=0 if ax else 90
            if q<20: floor('Scuffs',x+(u(1)-.5)*120,y+(u(2)-.5)*120,q*37,300+q*6)
            elif q<36 and ax!=ay: floor('CartTracks',x,y+(u(3)-.5)*40 if ax else y,yw,520,130)
            elif q<41: floor('Puddle_'+'AB'[q%2],x+(u(4)-.5)*160,y+(u(5)-.5)*160,q*51,150+q*3)
            elif q<43: floor('Patch',x+(u(4)-.5)*160,y+(u(5)-.5)*160,(q%4)*90,150)
            if ax!=ay and c>=24:      # the east half has yellow lines along its corridors, the hall at the containment chamber red ones
                for o in(-150,150): (line('LineYellow',x-200,y+o,x+200,y+o) if ax else line('LineYellow',x+o,y-200,x+o,y+200))
            elif r==20 and 15<=c<24 and ax!=ay: [line('LineRed',x-200,y+o,x+200,y+o) for o in(-150,150)]
            continue
        if q<38: floor('Scuffs',x+(u(1)-.5)*200,y+(u(2)-.5)*200,q*29,380+q*5)
        if kd in('machines','vehicles','workshop','tanks') and 38<=q<56: floor('Oil_'+'AB'[q%2],x+(u(3)-.5)*220,y+(u(4)-.5)*220,q*31,110+q*2)
        if kd in('tanks','showers','kennels','CHAMBER') and 45<=q<68: floor('Puddle_'+'AB'[q%2],x+(u(3)-.5)*160,y+(u(4)-.5)*160,q*31,180+q*3)
        if kd in('CAFE','crates','MEDICAL','medical','storage','LOBBY','LAB') and 68<=q<80: floor('CartTracks',x,y+(u(3)-.5)*200,(q%2)*90+(u(5)-.5)*30,560,140)
        if kd in('showers','kitchen','morgue','kennels','tanks','CAFE','MEDICAL','medical','CHAMBER','cell','LAB') and h('dr',c,r)%(3 if kd!='LAB' else 7)==0: floor('Drain',x+100,y-100,0,62 if kd=='CHAMBER' else 44)
        if 80<=q<83: floor('Patch',x+(u(4)-.5)*120,y+(u(5)-.5)*120,0,170)
        if kd in('crates','vehicles') and (c+r)%2==0: bay(x,y,300,300,0,0,1+(c+2*r)%4)
        if kd=='consoles' and 60<=q<72: floor('CartTracks',x,y,(q%2)*90,560,140)
    for zn,_s,kd,c0,c1,r0,r1,ent in Z['rooms']:      # hazard line in front of the dangerous doors
        for (c,r),(c2,r2) in ent:
            if kd in('cell','vault','consoles','machines','security','kennels') or zn in('ARMORY',):
                mx_,my_=(cx(c)+cx(c2))/2,(cy(r)+cy(r2))/2; al=0 if r!=r2 else 90
                for o in((-46,46) if zn not in dark else ((46,) if (c2,r2) in COR and ((cy(r2)>my_) if al==0 else (cx(c2)>mx_)) else (-46,))): floor('HazardLine',mx_+(0 if al==0 else o),my_+(o if al==0 else 0),al,204,18)
    q=[a for a in A if a['label'].startswith('Door_') and re.search('Observation|SubjectG|StorageA|WingC|Elevator$|Elevator_Top|Door_Security$',a['label'])]
    for a in q:
        x,y,_=a['loc']; al=round(a['rot'][2])%180
        for o in(-46,46): floor('HazardLine',x+(o if al==90 else 0),y+(0 if al==90 else o),al,204,18)
    # the control room of the reactor: a painted safety ring of lines around the middle
    c0,c1,r0,r1=RM['REACTOR'][3:7]; x0,x1,y0,y1=cx(c0),cx(c1),cy(r1),cy(r0); [line('HazardLine',*p,22) for p in((x0,y0,x1,y0),(x0,y1,x1,y1),(x0,y0,x0,y1),(x1,y0,x1,y1))]
    c0,c1,r0,r1=RM['GENERATOR'][3:7]; x0,x1,y0,y1=cx(c0)-60,cx(c1)+60,cy(r1)-60,cy(r0)+60; [line('LineYellow',*p,10) for p in((x0,y0,x1,y0),(x0,y1,x1,y1),(x0,y0,x0,y1),(x1,y0,x1,y1))]
    # cafeteria: a painted walkway between the tables and the wall
    x0,x1,y0,y1=13310,15290,-1590,-10; [line('LineYellow',*p,9) for p in((x0,y0,x1,y0),(x0,y1,x1,y1),(x1,y0,x1,y1))]
    # ---- the yard
    YW=[q for q in RUN if q.zone=='OUTSIDE']; YW.sort(key=lambda q:-q.L)
    for i,q in enumerate(YW):
        if q.L>2000: letters(q,'St_Yard',640,255); print_(q,'Sector_D',210,210,215); hang(q,'HoseCabinet'); hang(q,'WallPanel'); hang(q,'WallPhone'); hang(q,'PipeDrop'); print_(q,'Warn_Danger',60,60,200); print_(q,'St_NoSmoking',300,38,240); hang(q,'Speaker')
        elif q.L>700: print_(q,'Warn_Fire',50,50,195); hang(q,'PipeDrop')
        wear(q,.8,('Streaks_A','Streaks_B','RustLeak','Damp','Cracks','Streaks_A','Peel_B'),250)
    for x,y,w,s_ in((6650,-7300,90,1000),(6500,-7900,84,1000),(5300,-6900,60,900),(5700,-9500,8,900)): floor('TyreMarks',x,y,w,s_,s_/2)
    for i in range(22):
        x,y=4500+h('py',i)%2800,-9950+h('px',i)%4300
        if math.hypot(x-6100,y+8800)>420: floor('Puddle_'+'AB'[i%2],x,y,i*47,260+h('ps',i)%340)
    for i in range(16): x,y=4550+h('qy',i)%2700,-9900+h('qx',i)%4200; floor(['Patch','Cracks','Oil_A','Scuffs','Oil_B','Cracks'][i%6],x,y,i*61,[210,340,150,520,130,420][i%6])
    bay(6900,-6000,820,340,0); bay(4500,-9200,380,280,0); bay(7300,-8800,270,270,0); bay(4900,-6000,320,270,0); line('LineWhite',4420,-7250,7380,-7250,14); line('LineWhite',4420,-7000,7380,-7000,14); floor('KeepClear',5900,-7125,0,300,150)
    SO+=EXS
if lv=='offshore':
    Z1=-1000; W2=('Streaks_A','Streaks_B','RustLeak','Damp','RustLeak'); 
    HG,TW,CO,AR,RG,HL=rect('HANGAR','h',-790,710,1390,2190,0,600),rect('TOWER','t',910,-590,1990,590,0,500),rect('CORR','c',-390,-160,1500,160,Z1,400),rect('ARM','a',110,-890,1290,-180,Z1,400),rect('RANGE','r',-340,-1690,1290,-910,Z1,400),rect('HALL','g',-2600,-1000,-410,1000,Z1,550)
    N_,S_,E_,W_=0,1,2,3
    print_(HG[N_],'Emblem',330,330,390,'c'); letters(HG[W_],'St_Hangar',640,430); letters(HG[E_],'St_NoSmoking',520,330); print_(HG[S_],'Poster_5',58,88,182,'r',True); [poster(HG[k],n) for k,n in((N_,'Poster_6'),(E_,'Poster_5'),(W_,'Poster_3'))]
    [hang(HG[k],m) for k,m in((N_,'HoseCabinet'),(N_,'NoticeBoard'),(E_,'WallClock'),(W_,'WallPhone'),(W_,'HoseCabinet'),(N_,'FirstAid'),(S_,'Speaker'),(N_,'WallScreen'))]; [print_(HG[k],n,50,50,195) for k,n in((N_,'Warn_Fire'),(W_,'Warn_Danger'),(E_,'Warn_Eyes'),(S_,'Warn_Danger'))]; print_(HG[N_],'Notices_B',118,59,172)
    [wear(q,.75,W2,250) for q in HG]
    line('HazardLine',-600,742,400,742,26); [line('LineYellow',*p,11) for p in((-600,900,-600,1900),(400,900,400,1900),(-600,1900,400,1900))]; [line('LineYellow',*p,9) for p in((700,740,700,1950),(900,740,900,1950))]
    floor('TyreMarks',-120,1250,88,1000,500); floor('Oil_A',-60,1430,20,190); floor('Oil_B',160,1700,70,130); floor('Oil_B',1180,1250,10,110); bay(1250,2050,280,230); bay(-650,2050,250,210); bay(-650,1750,210,210); [floor('Scuffs',x,y,x,s_) for x,y,s_ in((800,1000,420),(800,1650,460),(-100,1000,480),(1200,1700,380),(-300,2000,420))]; floor('KeepClear',-100,930,180,300,150); floor('Drain',560,1500,0,60); floor('Patch',200,1150,0,180); floor('Puddle_A',-250,860,30,260); floor('CartTracks',800,1400,90,620,150)
    [hang(TW[k],m) for k,m in((N_,'NoticeBoard'),(S_,'WallScreen'),(E_,'WallClock'),(N_,'WallPhone'),(S_,'FirstAid'),(W_,'HoseCabinet'))]; [poster(TW[k],n) for k,n in((N_,'Poster_5'),(S_,'Plan'),(W_,'Poster_3'))]; [wear(q,.4,W2) for q in TW]; floor('Scuffs',1200,0,0,460); floor('Scuffs',1200,-350,90,360); line('HazardLine',1490,-150,1490,150,20); floor('Puddle_B',1000,40,0,200); print_(TW[S_],'Notices_A',118,59,172)
    [hang(CO[k],m) for k,m in((N_,'WallPhone'),(S_,'NoticeBoard'),(N_,'FirstAid'),(S_,'HoseCabinet'),(N_,'PipeDrop'),(S_,'WallPanel'),(N_,'Speaker'),(S_,'PipeDrop'))]; [poster(CO[k],n) for k,n in((N_,'Poster_5'),(S_,'Poster_5'),(N_,'Plan'),(S_,'Poster_3'),(N_,'Poster_6'))]; print_(CO[N_],'Notices_A',118,59,172); print_(CO[S_],'Sector_A',150,150,225); [print_(CO[k],n,46,46,195) for k,n in((N_,'Warn_Volt'),(S_,'Warn_Fire'))]; [wear(q,.45,W2) for q in CO]
    [line('LineYellow',-390,y,1490,y,9,Z1) for y in(-120,120)]; [floor('Scuffs',x,0,x,300,0,Z1) for x in(-150,420,980,1320)]; floor('CartTracks',500,20,0,700,150,Z1); floor('HazardLine',-350,0,90,250,18,Z1)
    [hang(AR[k],m) for k,m in((S_,'NoticeBoard'),(W_,'WallClock'),(N_,'Whiteboard'),(W_,'WallPanel'),(N_,'FirstAid'),(S_,'WallScreen'))]; letters(AR[S_],'St_Armory',420,300); [poster(AR[k],n) for k,n in((N_,'Poster_6'),(S_,'Poster_5'),(W_,'Poster_6'))]; [print_(AR[k],n,46,46,195) for k,n in((N_,'Warn_Danger'),(S_,'Warn_Eyes'))]; print_(AR[N_],'Notices_B',118,59,172); [wear(q,.35,W2) for q in AR]
    line('LineRed',250,-600,1050,-600,12,Z1); floor('Scuffs',700,-420,30,420,0,Z1); floor('Scuffs',1000,-330,80,320,0,Z1); floor('CartTracks',500,-330,8,560,140,Z1); floor('KeepClear',1130,-520,90,240,120,Z1); floor('Oil_B',330,-300,0,70,0,Z1)
    letters(RG[S_],'St_Range',520,300); [hang(RG[k],m) for k,m in((S_,'HoseCabinet'),(N_,'WallClock'),(S_,'FirstAid'),(N_,'Speaker'),(E_,'NoticeBoard'),(S_,'WallPanel'))]; [poster(RG[k],n) for k,n in((N_,'Poster_6'),(S_,'Poster_5'),(E_,'Poster_3'))]; [print_(RG[k],n,56,56,195) for k,n in((S_,'Warn_Eyes'),(N_,'Warn_Danger'),(N_,'Warn_Eyes'))]
    for q in(RG[S_],RG[N_]):
        for t in(-200,-40,130): B_=Run('RANGE','r','x',q.fix,t-90,t+90,q.n,Z1,400); print_(B_,'BulletHoles',150,150,R.uniform(130,200),'c')
        wear(q,.4,W2)
    [line('LineWhite',-290,y,820,y,8,Z1) for y in(-1500,-1300,-1100)]; line('HazardLine',815,-1690,815,-910,24,Z1); [floor(f'Num_{i+1}',760,y,90,70,70,Z1) for i,y in enumerate((-1600,-1400,-1200,-1000))]; [floor('Scuffs',980,y,y,260,0,Z1) for y in(-1500,-1150)]; floor('Scuffs',300,-1300,10,520,0,Z1); [floor('Dirt',x,y,x,360,0,Z1) for x,y in((-150,-1450),(-120,-1100))]
    for q in(HL[N_],HL[S_]):
        for t in(-1550,-1100,-650): hang(Run('HALL','g','x',q.fix,t-150,t+150,q.n,Z1,550),'WallScreen','c',232)
    for y in(-555,555): print_(Run('HALL','g','y',HL[E_].fix,y-200,y+200,1,Z1,550),'Emblem',230,230,300,'c')
    X0,X1,Y0,Y1=-2480,-500,-900,900; [line('LineRed',*p,7,Z1) for p in((X0,Y0,X1,Y0),(X0,Y1,X1,Y1),(X0,Y0,X0,-130),(X0,130,X0,Y1),(X1,Y0,X1,-130),(X1,130,X1,Y1))]
    floor('Emblem',-1450,-560,270,280,280,Z1); floor('Emblem',-1450,560,270,280,280,Z1)
    # the deck: outer walls of the hangar and the tower, wet and marked floor
    HO,TO=rect('DECK','d',-810,690,1410,2210,0,600,True),rect('DECK','d',890,-610,2010,610,0,500,True)
    print_(HO[W_],'Emblem',420,420,360,'c'); letters(HO[S_],'St_Deck',420,470); [print_(HO[k],n,60,60,200) for k,n in((S_,'Warn_Danger'),(W_,'Warn_Fire'),(E_,'Warn_Danger'))]; [hang(q,m) for q,m in((HO[S_],'HoseCabinet'),(HO[W_],'HoseCabinet'),(TO[W_],'WallPhone'),(TO[S_],'HoseCabinet'),(HO[S_],'Speaker'),(TO[W_],'Speaker'))]; letters(TO[S_],'St_NoSmoking',420,300); letters(TO[N_],'St_Deck',420,300); print_(TO[S_],'Emblem',260,260,170); [wear(q,.95,('Streaks_A','RustLeak','Streaks_B','RustLeak'),210) for q in HO+TO]
    line('HazardLine',-600,655,400,655,26); [line('LineYellow',-700,y,885,y,11) for y in(-110,110)]; [line('LineYellow',*p,11) for p in((-690,110,-690,640),(-690,640,-600,640))]
    bay(1700,830,680,320); bay(2300,830,680,320) if 0 else None; bay(1500,-1200,680,320); bay(1900,1500,680,320,90); bay(-2000,1800,680,320); bay(-2150,-1750,680,320,90); bay(2200,-1700,680,320,90)
    for i,(x,y) in enumerate(((-450,300),(250,-50),(620,330),(-600,-250),(-900,900),(-2300,300),(-1900,-900),(-1200,1300),(1000,-900),(1250,-1700),(300,-300),(2100,300),(-700,1900),(-1500,-1800),(560,560),(2300,-1000),(-2350,1200),(1700,-800),(1450,1100),(-100,480))): floor('Puddle_'+'AB'[i%2],x,y,i*47,260+(i*73)%300)
    for i,(x,y,t,s_) in enumerate(((-100,420,'TyreMarks',900),(-200,520,'Oil_A',170),(1900,-900,'Oil_B',160),(-900,-700,'Scuffs',480),(700,0,'Scuffs',460),(100,60,'CartTracks',760),(-2200,-300,'Oil_A',140),(-1800,1500,'Cracks',0),(1100,-1500,'Scuffs',480),(2250,-420,'Oil_B',230))):
        if s_: floor(t,x,y,90 if t=='TyreMarks' else i*37 if t!='CartTracks' else 0,s_,s_/2 if t=='TyreMarks' else s_/4 if t=='CartTracks' else 0)
