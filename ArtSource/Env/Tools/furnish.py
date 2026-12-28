# furnish.py: extra furniture for the big story rooms that were nearly empty. Everything stands flat against a wall or in a
# free middle spot, never near doors, items, hiding spots, signs or story points. -> list of {"m","loc","yaw","size"}
# (placement.py puts them in extras (group RoomProps) and their blocking boxes in "solid")
import json,math,zlib,os
from collections import defaultdict
HR=os.path.dirname(os.path.abspath(__file__))+'/'
def furnish(A,PB,EX,Z):
    by={a['label']:a for a in A}
    def fin(a):      # final mesh, position, yaw and size of a dressed box
        b=PB[a['label']]; s=[abs(v)*100 for v in a['scale']]
        if b.get('swap'): s[0],s[1]=s[1],s[0]
        return b['m'],a['loc'],b['yaw'],s
    ART=[fin(a) for a in A if a['label'] in PB]
    def rot(x,y,w): w=math.radians(w); return x*math.cos(w)-y*math.sin(w),x*math.sin(w)+y*math.cos(w)
    def cluster(m,mates=(),r=90,pick=0):     # an existing piece and what stands on it
        c=[p for p in ART if p[0]==m]; best=None
        for q in c:
            o=[(q[0],0,0,q[1][2],0,q[3])]
            for p in ART:
                if p[0] in mates and p is not q:
                    dx,dy=rot(p[1][0]-q[1][0],p[1][1]-q[1][1],-q[2])
                    if abs(dx)<q[3][0]/2+5 and abs(dy)<q[3][1]/2+5 and abs(p[1][2]-q[1][2])<260: o.append((p[0],dx,dy,p[1][2],p[2]-q[2],p[3]))
            if best is None or len(o)>len(best): best=o
        return best
    K={'desk':cluster('Desk_A',('Monitor_A','Monitor_B')),'deskb':cluster('Desk_B',('Monitor_A','Monitor_B')),'bunk':cluster('Bunk',('BunkTop',)),'machine':cluster('Machine',('MachineTop',)),'work':cluster('Workbench',('Vice',)),'cons':cluster('Console_A',('Screen_A','Screen_B','Screen_C')),'consb':cluster('Console_B',('Screen_A','Screen_B','Screen_C'))}
    for m in ('Shelf_A','Shelf_B','Cabinet_A','Cabinet_B','Cabinet_C','Counter_A','Counter_B','Fridge','Lockers','Lockers_B','Bench','Bench_240','LabTable','ServerRack','MedBed','Drip','CafeTable','ArmoryRack','Crate_A','Crate_B','Crate_C','Cart','ItemTable','Equipment_A','Equipment_B','Drawers','Tank'):
        c=[p for p in ART if p[0]==m]
        if c: c.sort(key=lambda p:p[3][0]*p[3][1]*p[3][2]); q=c[len(c)//2]; K[m]=[(m,0,0,q[3][2]/2 if q[1][2]<200 else q[1][2],0,q[3])]
    def ext(k):      # footprint of a set
        x=[];y=[];h=0
        for m,dx,dy,z,w,s in K[k]:
            a,b=(s[0],s[1]) if round(w/90)%2==0 else (s[1],s[0]); x+=[dx-a/2,dx+a/2]; y+=[dy-b/2,dy+b/2]; h=max(h,z+s[2]/2)
        return min(x),max(x),min(y),max(y),h
    B=[];PTS=[]
    for a in A:
        x,y,z=a['loc']
        if a.get('mesh') in('Cube','Cylinder','Sphere'):
            s=[abs(v)*50 for v in a['scale']]; w=math.radians(a['rot'][2]); hx=abs(math.cos(w))*s[0]+abs(math.sin(w))*s[1]; hy=abs(math.sin(w))*s[0]+abs(math.cos(w))*s[1]
            k=9 if a.get('mat')=='MI_Wall' and s[2]>140 else 0      # against a wall is fine
            if z+s[2]>6 and z-s[2]<230 and max(s[0],s[1])<1250: B.append((x-hx+k,y-hy+k,x+hx-k,y+hy-k))
        elif 'Light' in a['cls'] or 'PostProcess' in a['cls'] or 'Director' in a['cls']: continue
        elif 'TextRender' in a['cls']:
            if z<235: B.append((x-90,y-90,x+90,y+90))
        else: PTS.append((x,y,190 if 'Door' in a['cls'] else 140))
    for x,y,d in [(a['loc'][0],a['loc'][1],170) for a in A if '_top' in a['label'] and a.get('mat')=='MI_Wall']: PTS.append((x,y,d))
    for e in EX:
        x,y,z=e['loc']
        if e['m'] in('Extinguisher','ElectricBox','Intercom') : B.append((x-45,y-45,x+45,y+45))
        if e['m'] in('Vent',) and z<200: B.append((x-50,y-50,x+50,y+50))
    OUT=[]
    def free(r,g=6):
        return not any(r[0]-g<b[2] and r[2]+g>b[0] and r[1]-g<b[3] and r[3]+g>b[1] for b in B) and not any(max(r[0]-x,0,x-r[2])**2+max(r[1]-y,0,y-r[3])**2<d*d for x,y,d in PTS)
    def put(k,x,y,yaw,room,front=55,gap=6):
        x0,x1,y0,y1,h=ext(k); c=[rot(a,b,yaw) for a in(x0,x1) for b in(y0,y1)]; r=(x+min(p[0] for p in c),y+min(p[1] for p in c),x+max(p[0] for p in c),y+max(p[1] for p in c))
        if not free(r,gap): return False
        fx,fy=rot(0,front,yaw)      # somebody must be able to stand in front of it
        if front and not free((min(r[0],r[0]+fx)+8,min(r[1],r[1]+fy)+8,max(r[2],r[2]+fx)-8,max(r[3],r[3]+fy)-8),0): return False
        B.append((r[0]+6,r[1]+6,r[2]-6,r[3]-6))
        for m,dx,dy,z,w,s in K[k]: a,b=rot(dx,dy,yaw); OUT.append({'m':m,'loc':[round(x+a,1),round(y+b,1),round(z,1)],'yaw':round((yaw+w)%360,1),'size':[round(v,1) for v in s],'room':room})
        return True
    def walls(room,rc,seq,only='NSEW',gap=6,skip0=0):
        X0,Y0,X1,Y1=rc; n=0
        for w in only:
            yaw={'N':180,'S':0,'E':90,'W':270}[w]; L=(X1-X0) if w in 'NS' else (Y1-Y0); t=12.+skip0
            while t<L-40:
                k=seq[n%len(seq)]
                if isinstance(k,(int,float)): t+=k; n+=1; continue
                x0,x1,y0,y1,h=ext(k); wd=x1-x0
                if t+wd>L-10: break
                u=t+wd/2; dp=-y0+3; off=(x0+x1)/2      # back side (-Y) on the wall
                q={'N':(X0+u+off,Y1-dp),'S':(X0+u-off,Y0+dp),'E':(X1-dp,Y0+u-off),'W':(X0+dp,Y0+u+off)}[w]
                if put(k,q[0],q[1],yaw,room): t+=wd+gap; n+=1
                else: t+=20
    def grid(room,rc,k,px,py,yaw=0,lim=99,inset=260,both=None):
        X0,Y0,X1,Y1=rc; nx=max(1,int((X1-X0-2*inset)//px)+1); ny=max(1,int((Y1-Y0-2*inset)//py)+1); c=0; ox=((X1-X0)-(nx-1)*px)/2; oy=((Y1-Y0)-(ny-1)*py)/2
        for j in range(ny):
            for i in range(nx):
                x,y=X0+ox+i*px,Y0+oy+j*py
                if c>=lim: return
                if both:      # two back to back
                    d=-ext(k)[2]+2; a,b=rot(0,d,yaw)
                    if put(k,x+a,y+b,yaw,room,90,14): c+=1; put(k,x-a,y-b,yaw+180,room,90,0)
                elif put(k,x,y,yaw,room,0,115): c+=1
    R=defaultdict(list)
    for c,r,z in Z['zones']: R[z].append((2900+400*c,4000-400*r))
    rc={n:(min(a for a,b in p)-190,min(b for a,b in p)-190,max(a for a,b in p)+190,max(b for a,b in p)+190) for n,p in R.items()}
    # the start: guard room, its office, storage A, observation
    walls('START',(10,-590,990,590),['Lockers','Lockers_B','Bench_240',120,'Cabinet_B','Cabinet_B','ItemTable',160,'Crate_A','Crate_B',200],only='SNW')
    walls('SEC_OFFICE',(310,610,890,1190),['Cabinet_B','Shelf_A',60,'Lockers_B',60,'Cabinet_B'],only='EWN')
    walls('STORE_A',(1410,-790,1990,-210),['Shelf_A','Shelf_B','Crate_A',30,'Shelf_B','Crate_C',40],only='SEW')
    walls('OFFICE',rc['OFFICE'],['Cabinet_B','Cabinet_B','desk','Shelf_A',60,'Shelf_B','deskb',90,'Cabinet_B','ItemTable',80]); grid('OFFICE',rc['OFFICE'],'desk',420,420,90,lim=4,inset=380,both=1)
    walls('LAB',rc['LAB'],['Counter_A','Counter_A','Cabinet_C','Equipment_A',90,'Counter_A','Cabinet_C','Shelf_A',140,'Cart',60,'Equipment_B','Cabinet_C',120])
    walls('CAFE',rc['CAFE'],['Counter_B','Counter_B','Fridge','Counter_B',200,'Bench_240',150,'Bench_240','Cart',220]); grid('CAFE',rc['CAFE'],'CafeTable',430,430,0,lim=8,inset=330); grid('CAFE',rc['CAFE'],'CafeTable',365,340,0,lim=9,inset=300)
    walls('DORMS',rc['DORMS'],['bunk','Lockers_B',50,'bunk','Lockers',70,'bunk','Bench',60])
    walls('MEDICAL',rc['MEDICAL'],['Cabinet_C','MedBed','Drip',60,'Cabinet_C','Cabinet_B',90,'MedBed','Drip',50])
    walls('SERVER',rc['SERVER'],['ServerRack','ServerRack','cons',60,'ServerRack','Cabinet_A',90])
    walls('ARMORY',rc['ARMORY'],['ArmoryRack','Crate_C','Lockers',40,'work','Cabinet_B',80])
    walls('LOBBY',rc['LOBBY'],['Bench_240',160,'Cabinet_B','Crate_A',260,'Cart',200],only='EW')
    walls('QUARANTINE',rc['QUARANTINE'],['MedBed','Drip','Cabinet_C',90,'MedBed','Drip',160,'Counter_A',60])
    return OUT
if __name__=='__main__':
    import sys; S='/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad/env/'
    P=json.load(open(HR+'placement.json'))['breakout']; o=furnish(json.load(open(S+'breakout.json')),P['boxes'],[e for e in P['extras'] if e['group']!='RoomProps'],json.load(open(HR+'zones.json'))); json.dump(o,open('/tmp/furn.json','w'))
    from collections import Counter; print(len(o)); C=defaultdict(Counter); [C[e['room']].update([e['m']]) for e in o]; [print(k,dict(v)) for k,v in C.items()]
