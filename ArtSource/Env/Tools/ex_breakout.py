Z=json.load(open(H+'zones.json')); G={(c,r):z for c,r,z in Z['zones']}; cx=lambda c:2900.+400*c; cy=lambda r:4000.-400*r
COR={k for k,z in G.items() if z=='COR'}; walls=[]; doors=[]; PW=190
for a in A:
    if a.get('mesh')!='Cube' or a.get('mat')!='MI_Wall': continue
    sx,sy,sz=[round(s*100) for s in a['scale']]; x,y,z=a['loc']
    if min(sx,sy)==20 and sz>=390: walls.append((x,y,sx,sy))
    if '_top' in a['label'] and sz==100 and min(sx,sy)==20: doors.append((x,y,max(sx,sy),0 if sx>sy else 90))
for x,y,w,yaw in doors:
    if w in(200,240): add('DoorFrame' if w==200 else 'OpenFrame',x,y,0,yaw,'Frames')
def ndoor(x,y,d): return any(abs(x-a)<d and abs(y-b)<d for a,b,_,_ in doors)
def wall_at(x,y): return any(abs(x-a)<=sx/2+1 and abs(y-b)<=sy/2+1 for a,b,sx,sy in walls)
def dirs(c,r): return ((c-1,r) in COR or (c+1,r) in COR,(c,r-1) in COR or (c,r+1) in COR)
dark={'z' for z in ()}|{k for k,v in Z['doors'].items() if v[0]=='locked'}|{r[0] for r in Z['rooms'] if r[2]=='vault'}
RM={r[0]:r for r in Z['rooms']}
for a in A:
    x,y,z=a['loc']; c,r=round((x-2900)/400),round((4000-y)/400)
    if a['label'].startswith('Light_Main_') and 280<z<400:
        ax,ay=dirs(c,r) if (c,r) in COR else (True,False); yaw=90 if ay and not ax else 0
        if (c,r) not in COR and (c,r) in G:
            cs=[k for k,v in G.items() if v==G[(c,r)]]; yaw=90 if max(k[1] for k in cs)-min(k[1] for k in cs)>max(k[0] for k in cs)-min(k[0] for k in cs) else 0
        add('CeilingLamp',x,y,400,yaw,'Lamps'); add('CeilingLamp_Glow',x,y,400,yaw,'LampsGlow')
    if a['label'].startswith('Light_Alarm_') and 280<z<400:
        o=90 if x<2600 else 70 if (c,r) in COR else 0; add('AlarmLamp',x+o,y+o,400,0,'AlarmLamps'); add('AlarmLamp_Glow',x+o,y+o,400,0,'AlarmLampsGlow')
FY={(0,1):180,(0,-1):0,(1,0):90,(-1,0):270}
for (c,r) in sorted(COR):
    ax,ay=dirs(c,r); x,y=cx(c),cy(r)
    if ax:
        s=1 if r%2 else -1; add('PipeRun_400',x,y+s*PW,400,FY[(0,s)],'Pipes'); add('CableTray_400',x,y-s*115,400,0,'Trays')
    elif ay:
        s=1 if c%2 else -1; add('PipeRun_400',x+s*PW,y,400,FY[(s,0)],'Pipes'); add('CableTray_400',x-s*115,y,400,90,'Trays')
    for i,((dx,dy),yaw) in enumerate(FY.items()):
        wx,wy=x+dx*200,y+dy*200
        if (c+dx,r-dy) in COR or ndoor(wx,wy,190) or not all(wall_at(wx+(o if dy else 0),wy+(o if dx else 0)) for o in (-60,0,60)): continue
        k=h(c,r,i)%22; fx,fy=x+dx*PW,y+dy*PW; pipe=(ax and dy==(1 if r%2 else -1)) or (not ax and dx==(1 if c%2 else -1))
        if k<3: add('Vent',fx,fy,300 if k and not pipe else 40,yaw,'WallBits')
        elif k==3 and not pipe: add('ElectricBox',fx,fy,150,yaw,'WallBits')
        elif k==4: add('Extinguisher',fx,fy,110,yaw,'WallBits')
        elif k==5: add('Intercom',fx,fy,145,yaw,'WallBits')
    if ax and ay:
        cam=h('cam',c,r)%2
        for sx in (1,-1):
            for sy in (1,-1):
                if (c+sx,r) in COR and (c,r-sy) in COR and (c+sx,r-sy) not in COR:
                    add('CornerGuard',x+sx*PW,y+sy*PW,0,{(1,1):180,(-1,1):270,(-1,-1):0,(1,-1):90}[(sx,sy)],'WallBits')
                    if cam: add('Camera',x+sx*PW,y+sy*PW,315,{(1,1):135,(-1,1):225,(-1,-1):315,(1,-1):45}[(sx,sy)],'WallBits'); cam=0
# the first corridor and rooms
run('PipeRun_400',400,1010,2700,-190,400,'x',0,'Pipes'); run('CableTray_400',400,1010,2700,115,400,'x',0,'Trays'); run('Duct_400',400,10,990,0,400,'x',0,'Ducts')
run('PipeRun_400',400,-590,590,10,400,'y',270,'Pipes')
add('WindowFrame_Obs',2000,500,0,90,'Frames')
for i in range(11): add('GlassFrame_400',10900+400*i,-4200,0,0,'Frames')
for n,(x,y,yw) in enumerate(((1300,-190,0),(2450,190,180))): add('ElectricBox' if n else 'Extinguisher',x,y,110 if not n else 150,yw,'WallBits')
# rooms: an air duct, in technical rooms also pipes along a wall
for zn,sign,kind,c0,c1,r0,r1,_d in Z['rooms']:
    if zn in dark or kind in('cell','holding'): continue
    x0,x1,y0,y1=cx(c0)-190,cx(c1)+190,cy(r1)-190,cy(r0)+190; w,d=x1-x0,y1-y0; lx=w>=d
    if min(w,d)>700: (run('Duct_400',400,x0,x1,y0+d*.9,400,'x',0,'Ducts') if lx else run('Duct_400',400,y0,y1,x0+w*.9,400,'y',90,'Ducts'))
    if kind in('machines','tanks','crates','workshop','vehicles','consoles','kennels'):
        (run('PipeRun_400',400,x0,x1,y0,400,'x',0,'Pipes') if lx else run('PipeRun_400',400,y0,y1,x0,400,'y',270,'Pipes'))
# wall pieces in the rooms: vents up high, boxes and extinguishers only where no furniture stands
fur=[(a['loc'][0],a['loc'][1]) for a in A if a['label'] in B and a.get('mesh')]
for zn,sign,kind,c0,c1,r0,r1,_d in Z['rooms']:
    if zn in dark: continue
    n=0
    for c in range(c0,c1+1):
        for r in range(r0,r1+1):
            for (dx,dy),yaw in FY.items():
                if G.get((c+dx,r-dy))==G.get((c,r)): continue
                wx,wy=cx(c)+dx*200,cy(r)+dy*200; fx,fy=cx(c)+dx*PW,cy(r)+dy*PW
                if ndoor(wx,wy,190) or not all(wall_at(wx+(o if dy else 0),wy+(o if dx else 0)) for o in (-60,0,60)): continue
                k=h('room',c,r,dx,dy)%14; free=not any(abs(fx-x)<150 and abs(fy-y)<150 for x,y in fur)
                if k<4: add('Vent',fx,fy,310,yaw,'WallBits')
                elif free and k==4 and kind not in('cell','holding','bunks'): add('ElectricBox',fx,fy,150,yaw,'WallBits')
                elif free and k in(5,6) and kind not in('cell','holding'): add('Extinguisher',fx,fy,110,yaw,'WallBits')
                elif k==7 and n<1 and kind not in('bunks','showers'): add('Camera',fx,fy,340,yaw,'WallBits'); n+=1
# decals: face floor|wall|ceiling, yaw, size [w,h] cm
def dec(t,face,x,y,z,yaw,w,hh=0): D.append({'t':t,'face':face,'loc':[round(x,1),round(y,1),round(z,1)],'yaw':round(yaw%360,1),'size':[round(w),round(hh or w)]})
for a in A:
    l=a['label']
    if a.get('mat')=='MI_Blood':
        k=h(l)%5; w=a['scale'][0]*100*1.75*(1.35 if k==4 else 1); AD[l]={'t':'BloodPool_A' if k<2 else 'BloodPool_B' if k<4 else 'BloodSmear','yaw':h(l,1)%360,'size':[round(w)]*2}   # stays on its actor: the game moves and shows it
KD={z[0]:z[2] for z in Z['rooms']}; RND=lambda *k: (h(*k)%1000)/1000
for (c,r),z in sorted(G.items()):
    x,y=cx(c)+(RND('dx',c,r)-.5)*260,cy(r)+(RND('dy',c,r)-.5)*260; q=h('dec',c,r)%100; kd=KD.get(z,'cor' if z=='COR' else 'x')
    if z in dark: continue
    if q<20: dec('Dirt','floor',x,y,0,q*37,240+q*5)
    elif q<26: dec('WaterStain','floor',x,y,0,q*37,120+q*2)
    elif q<31: dec('Cracks','floor',x,y,0,q*51,220+q)
    elif q<36 or (kd in('office','shelves','security') and q<62): dec('Papers','floor',x,y,0,q*51,150)
    if h('ceil',c,r)%7==0: dec('WaterStain','ceiling',cx(c)+90,cy(r)-70,400,q*13,170+q)
    for (dx,dy),yaw in FY.items():
        wx,wy=cx(c)+dx*200,cy(r)+dy*200
        if h('wd',c,r,dx)%9 or not all(wall_at(wx+(o if dy else 0),wy+(o if dx else 0)) for o in (-90,0,90)) or ndoor(wx,wy,220): continue
        dec('Cracks' if h('w2',c,r)%3 else 'Dirt','wall',cx(c)+dx*PW,cy(r)+dy*PW,180+q,yaw,230)
for l,a in by.items():
    if re.match(r'SmashWall_\d$|ChamberDebris\d$',l): dec('Dirt','floor',a['loc'][0],a['loc'][1],0,h(l)%360,620); dec('Cracks','floor',a['loc'][0],a['loc'][1],0,h(l,2)%360,430)
HI+=[l for l in by if l.startswith('Drawing_')]   # the girl's drawings: pencil ones (1, 4-8), low down the old crayon ones (0, 2, 3)
for n_,(y,z,w,h_) in json.load(open('/home/user/SecretofGrifinik/ArtSource/Env/Tools/drawings/wall.json')).items(): dec(n_,'wall',2590,y,z,90,w,h_)
