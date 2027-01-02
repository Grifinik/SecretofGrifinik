"""The whole city in Blender, as Scripts/city_dress.py plans it. python city.py name [samples] [w h]; cameras below (Unreal's numbers)."""
import sys,math,time; from where import *; from prev import *; import kit,kit2,kit3; from kit import KIT
import city_plan as C, city_dress as CD
CAM=dict(fight=((60853,413,545),180,-7,90),fight2=((60853,413,545),185,-6.5,54),start=((200,-2000,170),45,2,90),square2=((36000,1000,900),75,-14,90),main=((3000,0,170),0,4,90),main2=((9000,420,170),12,8,90),square=((32600,-5000,170),48,6,90),square3=((33500,4300,170),-40,2,90),square4=((41500,2600,500),165,-14,95),chase=((28100,-24000,170),-90,2,90),rail=((20200,-31200,170),0,0,90),school=((57600,-400,170),10,6,90),hospital=((54200,8200,170),-60,8,90),air=((-2000,-9000,5200),40,-24,80),market=((45800,-31200,170),180,6,90),side=((16700,-12000,170),-88,6,90),apart=((16900,-22500,170),30,12,90),north=((3000,-35000,170),0,5,90),alley=((10400,11300,170),90,4,90),
 schoolin=((60870,300,545),92,-4,95),hospin=((52900,5735,165),180,-3,90),hospup=((54310,4800,525),40,-6,95),flat=((19082,-22670,485),45,-5,95),towerin=((36513,7792,505),30,-5,95),instin=((34412,-8578,565),0,-3,95),cinin=((55167,-16720,165),215,-4,95),
 policein=((22853,13433,505),-60,-5,95),churchin=((-1150,15833,165),-25,4,95),shopin=((12000,1500,165),75,-4,95),marketin=((42917,-29600,165),170,-2,95),yard=((58000,900,170),-30,2,90),plot=((2500,-8200,170),20,0,90),lot=((1500,-1000,170),-140,0,90))
def fighters(s,lib):
    """The people of Scripts/street_fight.py as posed bodies (lib: meshes F_W_aim_0, F_W_aim_gun0, F_O_aim_0..., F_T_Body..., in cm)."""
    import bpy, street_fight as F; n=0
    with bpy.data.libraries.load(lib) as (a,b): b.meshes=[m for m in a.meshes if m.startswith('F_')]
    def put(kind,x,y,z,yaw,k=1.0,roll=0.0):
        nonlocal n
        for me in [m for m in bpy.data.meshes if m.name.startswith('F_'+kind)]:
            o=bpy.data.objects.new(me.name,me); o.location=(x,-y,z); o.rotation_euler=(math.radians(roll),0,-math.radians(yaw)); o.scale=(k,k,k); s.collection.objects.link(o); n+=1
    for f in F.fighters():
        x,y=f['places'][0][:2]
        if f['who']>=0: put('O_aim' if f['who'] else 'W_aim',x,y,18 if f['dead'] else 0,f['yaw']-90,f['scale'],90 if f['dead'] else 0)
    for x,y,yaw,aim in F.TRUCKS:
        c,k=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
        for part,at in [('Body',(0,0,0))]+[('Wheel',(px,q*124,64)) for px in (285,-152,-306) for q in (-1,1)]+[('Turret',(-72,0,330.5)),('Gun',(-68,0,368))]: put('T_'+part,x+c*at[0]-k*at[1],y+k*at[0]+c*at[1],at[2],yaw)
    return n
def main(names,spp,wh):
    C.build(); D=CD.make(C); print("planned"); s=start(); s.render.threads_mode="FIXED"; s.render.threads=2; far=45000
    G={}
    import bpy
    def env(n):
        if n not in G:
            bpy.ops.object.select_all(action='DESELECT'); b4=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=ENV+f'Props/SM_Env_{n}.fbx'); new=[o for o in bpy.data.objects if o not in b4 and o.type=='MESH' and not o.name.startswith('UCX')]; o=new[0]
            me=o.data.copy(); M_=o.matrix_world.copy(); me.transform(M_); sc=max(max(abs(c) for c in v.co) for v in me.vertices); k=.01 if sc>1500 else 100 if sc<5 else 1; me.transform(__import__('mathutils').Matrix.Scale(k,4))
            for i,m in enumerate(me.materials):
                g=next((q for q in ('Arch','Beds','City','Command','Debris','Deck','Desks','Furniture','Hall','Hangar','Lab','Machines','Vehicles','Walls') if m and q in m.name),None)
                if g: me.materials[i]=sheet_mat('U',ENV+f'Props/T_Env_{g}_')
            print('env',n,[round(max(v.co[i] for v in me.vertices)-min(v.co[i] for v in me.vertices)) for i in range(3)],round(sc,2)); G[n]=me; [bpy.data.objects.remove(o) for o in set(bpy.data.objects)-b4]
        return G[n]
    import builtins; T0=time.time()
    import os
    L=OUT+'env.blend'
    if not os.path.exists(L):
        for n in sorted({k[0][4:] for k in D['items'] if k[0].startswith('Env:')}): env(n).name='ENV_'+n
        bpy.data.libraries.write(L,set(G.values())); print('library written')
    else:
        with bpy.data.libraries.load(L) as (a,b): b.meshes=[m for m in a.meshes if m.startswith('ENV_')]
        for m in bpy.data.meshes:
            if m.name.startswith('ENV_'): G[m.name[4:]]=m
    for nm in names:
        bpy.data.batch_remove([o for o in bpy.data.objects if o.type=="MESH"])
        at,yaw,pitch,fov=CAM[nm]; cx,cy=math.cos(math.radians(yaw)),math.sin(math.radians(yaw)); half=math.radians(fov/2+8) if abs(pitch)<20 else 3.2
        def see(x,y,rad,maxd):
            dx,dy=x-at[0],y-at[1]; d=math.hypot(dx,dy)
            if d<rad+1500: return True
            return d<maxd+rad and abs(math.atan2(cx*dy-cy*dx,cx*dx+cy*dy))<half+math.asin(min(1,rad/d))
        n=0; cube=M(); cube.box(-50,50,-50,50,-50,50,'W')
        for b in C.boxes:
            if b['name'] in D['hide'] or b['name'] in D['drop']: continue
            (x,y,z),(w,d,h)=b['c'],b['s']
            if not see(x,y,math.hypot(w,d)/2,far): continue
            t,ti=D['boxes'].get(b['name'],('CityConcrete',(1,1,1))); t=t.split('@')
            m=mesh('boxy'+('@'.join(t)),cube,t[0]); 
            if len(t)>1: m.materials[0]=tile_mat(t[0],True,0,float(t[1])); 
            o=bpy.data.objects.new('b',m); o.location=(x,-y,z); o.scale=(w/100,d/100,h/100); o.rotation_euler=(0,0,-math.radians(b['yaw'])); o['tint']=[*map(float,ti)]; s.collection.objects.link(o); n+=1
        for x0,y0,x1,y1 in D['solid']:
            if see((x0+x1)/2,(y0+y1)/2,math.hypot(x1-x0,y1-y0)/2,far): inst('boxyp',cube,'CityPavement',((x0+x1)/2,(y0+y1)/2,5.5),0,((x1-x0)/100,(y1-y0)/100,.11)); n+=1
        LIM=dict(Grass=5000,Litter=4500,Rooms=5000,Floors=6000,Ceilings=6000,Windows=9000,Lines=14000,Kerbs=12000,Street=16000,Heaps=18000,Wires=15000,Roofs=30000)
        from mathutils import Euler
        for (me,wall,g),some in D['items'].items():
            lim=LIM.get(g,far); 
            some=[a for a in some if see(a[0],a[1],600,lim)]
            if not some: continue
            if me.startswith('Env:'): data=env(me[4:])
            elif me=='Heli': continue
            else:
                q=M(); KIT[me](q); data=mesh(me,q,wall.split('@')[0] or 'CityConcrete')
            for a in some:
                o=bpy.data.objects.new(me,data); o.location=(a[0],-a[1],a[2]); o.scale=a[6:9]; o.rotation_euler=Euler((math.radians(a[5]) if a[5] else 0,math.radians(-a[4]) if 0 else 0,-math.radians(a[3])))
                if a[4] or a[5]:
                    from mathutils import Matrix
                    R=Matrix.Rotation(-math.radians(a[3]),4,'Z')@Matrix.Rotation(-math.radians(a[4]),4,'Y')@Matrix.Rotation(math.radians(a[5]),4,'X'); o.rotation_euler=R.to_euler()
                o['tint']=a[9:12]; o['variant']=a[12]+.01; o['paint']=a[13:16]; s.collection.objects.link(o); n+=1
        if nm.startswith('fight') and os.path.exists(OUT+'fight.blend'): n+=fighters(s,OUT+'fight.blend')
        INSIDE=nm in ('schoolin','flat','hospin','hospup','towerin','instin','cinin','policein','churchin','shopin','marketin'); s.view_settings.exposure=1.6 if INSIDE else .8
        for o in [o for o in bpy.data.objects if o.type=='LIGHT' and o.name.startswith('L_')]: bpy.data.objects.remove(o)
        for x,y,z,rad in C.lights:
            if math.hypot(x-at[0],y-at[1])<3500: l=bpy.data.lights.new('L_','POINT'); l.energy=2.5e5*(rad/1100)**2; l.color=(1,.9,.76); l.shadow_soft_size=12; o=bpy.data.objects.new('L_',l); o.location=(x,-y,z); s.collection.objects.link(o)
        print('placed',n,round(time.time()-T0),flush=True); t=time.time(); shot(OUT+f'city_{nm}.jpg',at,yaw,pitch,fov,wh,spp); print(nm,n,'objects',round(time.time()-t),'s',flush=True)
a=sys.argv; names=a[1].split(','); main(names,int(a[2]) if len(a)>2 else 16,(int(a[3]),int(a[4])) if len(a)>4 else (1280,720))
