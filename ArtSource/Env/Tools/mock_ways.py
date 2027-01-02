# walks the ways that Mission 1's story uses (girl, Grifinik, soldiers, SCP-682's chase) through the fake level: what stands in them?
# mock_ways.py -> one line for everything in the way; used by Scripts/check.py (Mission 2 and the city check their ways themselves)
import sys,os,io,re,contextlib; HERE=os.path.dirname(os.path.abspath(__file__)); src=open(os.path.join(HERE,'mock.py')).read()
pre,post=src.split("which,out=sys.argv[1:3]"); sys.argv=[__file__,'breakout',os.devnull]
exec(pre); sys.path.insert(0,R); import env_art, mood; env_art.dress=mood.apply=lambda *a,**k: None
with contextlib.redirect_stdout(io.StringIO()): exec("which,out=sys.argv[1:3]"+post)
WIDE={'SCP-682':70.0}; PERSON=22.0      # half as wide as what walks there (cm); a shoulder may brush a door post
OPENS=('SmashWall','Door','Gate_','Trigger','Lift','Elevator','HideZone','Invisible','Floor','Ceil','Ground','Roof','NightSky',
       'ChamberGlass','Shutter_Lockdown','Rubble_')      # (the glass breaks, the shutter closes and the ceiling falls later)
WALL=re.compile(r'W[XY]-?\d')      # the walls make themselves from the ways; SCP-682's RouteB and C are not seen
MUST={(w,'RouteA') for w in ('Girl_SubjectG','Grifinik','Guard_Escort','Soldier_1','Soldier_2','Soldier_3','Soldier_4')}|{
      ('Guard_Escort','RouteB'),('Guard_Escort','RouteC'),('SCP-682','ChasePath')}      # these have to walk, or nothing was checked
B=[]
for a in ACT:
    if 'StaticMeshActor' not in a.cls or WALL.match(a.lab) or not isinstance(a.sc,Vec) or not isinstance(a.loc,Vec): continue
    w=math.radians(a.rot.yaw); B.append((a.lab,a.loc.x,a.loc.y,a.loc.z,a.sc.x*50,a.sc.y*50,a.sc.z*50,math.cos(w),math.sin(w)))
def hit(x,y,r):      # (the whole facility has its floor at 0; the ways are given at half a body's height)
    for l,bx,by,bz,hx,hy,hz,c,s in B:
        if bz-hz>160 or bz+hz<20 or abs(x-bx)>hx+hy+r or abs(y-by)>hx+hy+r: continue
        dx,dy=x-bx,y-by; u,v=abs(dx*c+dy*s)-hx,abs(-dx*s+dy*c)-hy
        if math.hypot(max(u,0),max(v,0))<r and not any(o in l for o in OPENS): yield l
found={}; walked=set()
for a in ACT:
    r=WIDE.get(a.lab,PERSON)
    for k in ('RouteA','RouteB','RouteC','ChasePath') if a.lab!='SCP-682' else ('ChasePath',):
        p=a._p.get(k)
        if not isinstance(p,(list,tuple)) or not p or not isinstance(p[0],Vec): continue
        walked.add((a.lab,k))
        for q,t in zip(p,p[1:]):      # (from one way to the next they are moved, not walked)
            n=max(1,int(math.dist((q.x,q.y),(t.x,t.y))//15))
            for i in range(n+1):
                f=i/n; x,y=q.x+(t.x-q.x)*f,q.y+(t.y-q.y)*f
                for l in hit(x,y,r): found.setdefault((l,a.lab,k),(round(x),round(y)))
for (l,who,k),at in sorted(found.items()): print(f'IN THE WAY: {l} stands in the way of {who} ({k}) at {at}')
for e in bo_lib.ERRORS: print('BROKEN:',' '.join(e.split())[-300:])
for w,k in sorted(MUST-walked): print(f'BROKEN: {w} has no {k} any more (renamed on purpose? then MUST in mock_ways.py too)')
print('ways checked',len(B),'boxes')
