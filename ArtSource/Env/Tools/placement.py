# turns props.json + the level data into one plain list the build scripts can follow -> placement.json
#  <level>.boxes  {actor label: {"m": mesh name without SM_Env_, "yaw": final yaw, "swap": swap the X and Y scale, "tint": [r,g,b]}}
#  <level>.hide   [actor labels whose mesh is hidden (collision stays)]
#  <level>.extras [{"m","loc","rot":[roll,pitch,yaw],"scale","group"}]  extra pieces, no collision
#  <level>.actor_decals {actor label: {"t","yaw","size"}}  a flat box that becomes a floor decal but stays the same actor (blood the game moves)
#  <level>.solid [{"loc","yaw","size"}]  invisible blocking boxes for the extra furniture (group RoomProps)
#  <level>.tiles  {material slot: tiling texture}; <level>.tile_by_label {actor label: tiling texture}
import json,re,zlib,math,os,sys
S='/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad/env/'; H=S+'lvl/'
h=lambda *a: zlib.crc32(repr(a).encode())
P=[]
for d,dl in (('furn','breakout'),('arch','breakout'),('offshore','offshore')):
    f=S+d+'/final/props.json'
    if os.path.exists(f):
        j=json.load(open(f)); j=j.get('props',j) if isinstance(j,dict) else j
        for x in j: x.setdefault('level',dl); P.append(x)
TI=json.load(open(S+'tiles/final/tiles.json')); SLOT={s:k for k,v in TI.items() for s in v['slots']}
TINT={'MI_ContRed':[.42,.05,.035],'MI_ContBlue':[.045,.14,.33],'MI_ContGreen':[.07,.2,.11],'MI_ContGrey':[.4,.42,.43]}
TT={'MI_RuinDark':[.35]*3,'MI_Burnt':[.3]*3}
TBL={'breakout':[('^Gate_','Shutter'),('^Outside_Ground$','YardConcrete'),('^(Helipad|Outside_)','YardConcrete')],'offshore':[('^Helipad$','DeckPlate'),('^Train_Mat$','InFloor')],'city':[('^RuinEnd|^EndWall','RuinWall')]}
OUT={}
for lv in ('breakout','offshore','city'):
    A=json.load(open(S+lv+'.json')); by={a['label']:a for a in A}; B={};HI=[];X=[];D=[];AD={}
    RU=[(re.compile(b),x) for x in P if x['level']==lv for b in x.get('boxes') or [] if not b.startswith('<')]
    RH=[re.compile(b) for x in P if x['level']==lv for b in x.get('hide') or []]
    SOL=[]
    for a in A:
        if a.get('mesh')=='Cube' and a['scale'][2]>=2.9 and re.match(r'W[XY]|Hub_|Cor_|Sec_|Sto_|Obs_|Girl_[NESW]|SmashWall_\d+$|Hangar_[NESW]_|Hall_[NESW]_|Arm_[NESW]_|Tower_[NESW]_|Range_[NESW]_',a['label']):
            hx,hy,hz=[s*50 for s in a['scale']]
            if round(a['rot'][2])%180==90: hx,hy=hy,hx
            x,y,z=a['loc']; SOL.append((x-hx,x+hx,y-hy,y+hy,z-hz,z+hz))
    def dist(a,sg,yaw,hy):
        w=math.radians(yaw); dx,dy=-math.sin(w)*sg,math.cos(w)*sg; x0,y0,z0=a['loc']
        L=[s for s in SOL if s[4]<=z0<=s[5] and s[0]-1300<x0<s[1]+1300 and s[2]-1300<y0<s[3]+1300]
        for t in range(0,1200,10):
            x,y=x0+dx*(hy+t),y0+dy*(hy+t)
            if any(s[0]<=x<=s[1] and s[2]<=y<=s[3] for s in L): return t
        return 1200
    for a in A:
        l=a['label']
        if a.get('mesh') not in ('Cube','Cylinder','Sphere'): continue
        if any(r.search(l) for r in RH): HI.append(l); continue
        for r,x in RU:
            if not r.search(l): continue
            V=x.get('variants') or [x['file'][7:-4] if x.get('file') else x['name']]; V=[{'name':v} if isinstance(v,str) else v for v in V]
            if all(isinstance(v,str) for v in x.get('variants') or []): V=[{'name':x['file'][7:-4]}]+V if x.get('variants') else V
            sp=[v for v in V if v.get('only_for') and re.search(v['only_for'],l)]; V=sp or [v for v in V if not v.get('only_for')] or V
            n=int(re.findall(r'\d+',l)[-1]) if re.findall(r'\d+',l) else 0
            v=V[(h(l)>>3)%len(V)]; t=x.get('turn') or 0; yaw=a['rot'][2]+t; hy=a['scale'][1]*50
            if x.get('auto_turn') or (lv=='breakout' and x.get('front')=='-Y' and 'auto_turn' not in x):
                if x.get('front')!='any' and dist(a,1,yaw,hy)<dist(a,-1,yaw,hy): yaw+=180
            if re.match('Hall_BannerN|Tower_Lockers',l): yaw+=180
            if x['name']=='SkylineTower' and n%2: yaw+=90; t=90
            if x['name']=='FloodHead': yaw={0:-135,1:135+180,2:0,3:180,4:0,5:0}.get(n,0)
            e={'m':v['name'],'yaw':round(yaw%360,2)}
            if t%180==90: e['swap']=True
            if a.get('mat') in TINT: e['tint']=TINT[a['mat']]
            if x['name']=='Marker': e['tint']=[.45,.03,.02] if a['mat']=='MI_Red' else [.03,.03,.035]
            B[l]=e; break
    # things that belong together look the same way
    def near(a,pat,d=130):
        c=[(abs(q['loc'][0]-a['loc'][0])+abs(q['loc'][1]-a['loc'][1]),k) for k,q in by.items() if re.search(pat,k) and k in B]; c=min(c,default=(1e9,0)); return c[1] if c[0]<d else None
    for l in list(B):
        if re.search(r'(?<!Office)(?<!Security)(?<!Observation)Monitor_\d+$',l) and 'Nook' not in l: k=near(by[l],r'_Desk_\d+$')
        elif re.search('BunkTop_',l): k=near(by[l],r'Bunk_\d+$')
        else: continue
        if k: B[l]['yaw']=B[k]['yaw']
    def add(p,x,y,z,yaw=0,g='',sc=(1,1,1)): X.append({'m':p,'loc':[round(x,1),round(y,1),round(z,1)],'rot':[0,0,round(yaw%360,2)],'scale':[round(s,4) for s in sc],'group':g or p})
    def run(p,step,a0,a1,fix,z,axis,yaw,g=''):   # modules in a row from a0 to a1
        n=max(1,round(abs(a1-a0)/step)); s=abs(a1-a0)/(n*step)
        for i in range(n):
            c=min(a0,a1)+abs(a1-a0)*(i+.5)/n; add(p,*((c,fix) if axis=='x' else (fix,c)),z,yaw,g,(s,1,1))
    if lv=='breakout': exec(open(H+'ex_breakout.py').read())
    if lv=='offshore':
        for l,a in by.items():
            m=re.match(r'(Rail|Fence)_\w+_Rail0$',l)
            if m or re.match(r'Deck_Pipe\d$',l):
                L=[s*100 for s in a['scale']]; ax='x' if L[0]>L[1] else 'y'; c=a['loc'][0 if ax=='x' else 1]; n=max(L[:2]); fix=a['loc'][1 if ax=='x' else 0]
                p,st=('DeckPipe_400',400) if not m else ('Railing_300',300) if m[1]=='Rail' else ('Fence_250',250)
                yaw=(0 if fix<0 else 180) if ax=='x' else (270 if fix<0 else 90)
                run(p,st,c-n/2,c+n/2,fix,0,ax,yaw,p)
        add('Crane',2250,-400,0); add('LampBracket',870,0,336,90,'Dressing'); add('LampBracket',800,670,346,180,'Dressing')
        for x in (-400,0,400): add('TrainBar',x,-1000,0,0,'Dressing')
        for x,y,w in ((-2430,-900,90),(2430,1100,270)): add('Winch',x,y,0,w,'Dressing')
        for x,y,w in ((-2540,600,90),(-2540,-1500,90),(-1700,2130,0),(-1200,-2130,0),(1900,2130,0),(2530,1700,90),(400,-2130,0)): add('Bollard',x,y,0,w,'Dressing')
        for x,y,w in ((-2400,-820,20),(2380,1190,70),(-1150,-1640,0),(300,560,40),(-1640,2060,10)): add('RopeCoil',x,y,0,w,'Dressing')
        for x,y,w in ((-2540,1000,270),(-2540,-700,270),(-1000,2150,180),(-1500,-2150,0),(2540,400,90)): add('LifeRing',x,y,0,w,'Dressing')
        for x,y in ((-640,560),(1080,-760),(2200,760)): add('VentMushroom',x,y,0,h(x,y)%360,'Dressing')
        for z in (0,-1000): add('LiftInterior',1650,0,z,0,'Lift')
    if lv=='city':
        for l,a in by.items():
            if re.match(r'(Car\d_Body|Bus|Patch\d+)$',l): D.append({'t':'Scorch','face':'floor','loc':[a['loc'][0],a['loc'][1],3],'yaw':h(l)%360,'size':[620,620] if l!='Bus' else [1300,900]})
            if re.match(r'Patch\d+$',l): HI.append(l)
        for i in range(26): D.append({'t':['Cracks','Dirt','Cracks','Papers'][i%4],'face':'floor','loc':[-3200+i*340+h(i)%200,(h(i,1)%1100)-550,3],'yaw':h(i,2)%360,'size':[[420]*2,[600]*2,[420]*2,[170]*2][i%4]})
        for l,a in by.items():
            m=re.match(r'Car(\d)_Body$',l)
            if m: add('CarWreck_'+'AB'[int(m[1])%2],a['loc'][0],a['loc'][1],0,a['rot'][2],'Wrecks')
            if re.match(r'Lamp\d_Pole$',l): add('StreetLamp',a['loc'][0],a['loc'][1],0,180 if a['loc'][1]>0 else 0,'StreetLamps')
        G={}
        for l,a in by.items():
            m=re.match(r'(Ruin\w+?)_Col(\d+)$',l)
            if m: G.setdefault(m[1],[]).append((a['loc'][0],a['loc'][1],a['scale'][2]*100))
        for g,c in G.items():
            ax='x' if max(p[0] for p in c)-min(p[0] for p in c)>max(p[1] for p in c)-min(p[1] for p in c) else 'y'; i=0 if ax=='x' else 1; c.sort(key=lambda p:p[i])
            f=c[0][1-i]; street=-1 if (f>0 or ax=='y') else 1
            for a,b in zip(c,c[1:]):
                w=b[i]-a[i]; mid=(a[i]+b[i])/2; H0=min(a[2],b[2]); nf=int((H0+120)//340)
                for k in range(nf):
                    q=h(g,round(mid),k)%100; top=(k==nf-1)
                    if q<14 and k: continue
                    p='Facade_Broken' if top or q<30 else ('Facade_Shop' if k==0 and q>45 else 'Facade_Balcony' if k and q>72 else 'Facade_Window')
                    fx=f+street*22
                    if ax=='x': add(p,mid,fx,k*340,0 if street>0 else 180,'Facades',(w/380,1,1))
                    else: add(p,fx,mid,k*340,90,'Facades',(w/380,1,1))
    # small things on desks and tables (m starting with SM_ = full mesh name, from ArtSource/Items)
    def put(l,m,u,v,rot=0,g='Clutter',dz=0):   # u,v in -.5...5 of the top; +v = the sitting side
        a=by[l]; b=B[l]; sx,sy,sz=[q*100 for q in a['scale']]
        if b.get('swap'): sx,sy=sy,sx
        w=math.radians(b['yaw']); x,y=u*sx,v*sy; X.append({'m':m,'loc':[round(a['loc'][0]+x*math.cos(w)-y*math.sin(w),1),round(a['loc'][1]+x*math.sin(w)+y*math.cos(w),1),round(a['loc'][2]+sz/2+dz,1)],'rot':[0,0,round((b['yaw']+rot)%360,1)],'scale':[1,1,1],'group':g})
    for l in list(B):   # the desks in Mission 1 already carry their own things
        m=B[l]['m']
        if m=='MapTable': S_=[('SM_FolderStack',-.42,.25,12),('SM_Papers',-.36,-.2,80),('SM_Papers',.33,.28,10),('SM_Radio',.45,-.25,30),('SM_Mug',.4,.3,0),('SM_Bottle',-.45,-.3,0)]
        else: continue
        for it in S_: put(l,*it,dz=2)   # they lie on the map sheet
    T={s:({'tile':t,'tint':TT[s]} if s in TT else {'tile':t}) for s,t in SLOT.items()}
    T['MI_Ceil']={'tile':'SteelPanel','tint':[.4,.4,.42]}
    TL={}
    for l in by:
        for r,t in TBL[lv]:
            if re.search(r,l) and l not in B and by[l].get('mesh'): TL[l]=t; break
    left={}
    for a in A:
        if a.get('mesh') in('Cube','Cylinder','Sphere') and a['label'] not in B and a['label'] not in HI and a['label'] not in TL and a.get('mat') not in T: left.setdefault((a['mat'],re.sub(r'\d+','#',a['label'])),0); left[(a['mat'],re.sub(r'\d+','#',a['label']))]+=1
    SO=[]
    if lv=='breakout':      # furniture for the empty story rooms (furnish.py); it gets blocking boxes of its own
        sys.path.insert(0,H); from furnish import furnish
        for e in furnish(A,B,X,json.load(open(H+'zones.json'))):
            X.append({'m':e['m'],'loc':e['loc'],'rot':[0,0,e['yaw']],'scale':[round(v/100,4) for v in e['size']],'group':'RoomProps'}); a,b,c=e['size']
            if a*b*c>60000: SO.append({'loc':e['loc'],'yaw':e['yaw'],'size':e['size']})
    if lv in('breakout','offshore'): exec(open(H+'ex_detail.py').read())      # prints, painted lines, dirt and small objects on plain walls and floors
    if lv=='breakout':      # the yard's ground (Outside_Ground) is 1 cm higher than the other floors
        for d in D:
            if d['face']=='floor' and 4300<=d['loc'][0]<=7500 and -10200<=d['loc'][1]<=-5400: d['loc'][2]=max(d['loc'][2],1)
        D[:]=[d for d in D if d['face']!='floor' or math.hypot(d['loc'][0]-6100,d['loc'][1]-(-8800))>=790]      # nothing under the helipad
        for x in X:                                                          # (it stuck through the hiding locker Locker_Lobby_1)
            if x['m']=='WallScreen' and x['loc'][:2]==[7362,-3010]: x['loc'][0]=7215.0
    seen=[]                                                                  # no two of the same poster side by side
    for d in [d for d in D if d['face']=='wall' and d['t'].startswith(('Poster','Plan','Notices'))]:
        if any(e['t']==d['t'] and e['yaw']==d['yaw'] and math.dist(e['loc'],d['loc'])<260 for e in seen):
            D.remove(d); X[:]=[x for x in X if x['m']!='PosterFrame' or math.dist(x['loc'],d['loc'])>1]
        else: seen.append(d)
    OUT[lv]={'solid':SO,'tiles':T,'tile_by_label':TL,'boxes':B,'hide':HI,'extras':X,'decals':D,'actor_decals':AD}
    if lv=='offshore': OUT[lv]['materials']={'Hall_Window':'M_SeaWindow'}   # the night sea (seaview.py)
    from collections import Counter
    print(lv,'boxes',len(B),'hide',len(HI),'decals',len(D),'extras',len(X),dict(Counter(e['m'] for e in X)),'\n   still plain:',left)
json.dump(OUT,open(H+'placement.json','w'),indent=0)
