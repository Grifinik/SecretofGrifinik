# trans.py : the enemies' transport helicopter (open side doors, cabin, ropes) -> work/geo_t.npz
import sys; from kit import *
def hull(rows,cls,r=5,step=26,n=3,wn=True):
    R=np.array(rows,float); R=R[np.argsort(R[:,0])]; f=PchipInterpolator(R[:,0],R[:,1:],axis=0); xs=np.unique(np.concatenate([np.linspace(a,b,max(2,int(round((b-a)/step))+1)) for a,b in zip(R[:,0],R[1:,0])])); secs=[]
    for x in xs:
        q=f(x).reshape(-1,2); ring=[(y,z) for y,z in q]+[(-y,z) for y,z in q[::-1]]; ring=rnd(ring,min(r,.3*q[:,0].max()+.6),n); secs.append([(x,y,z) for y,z in ring])
    return loft(secs,cls,0,1,60,wn=wn)
def m_(p): return (p[0],-p[1],p[2])
def mir(fs): return fs+[[m_(p) for p in f[::-1]] for f in fs]
def solid(faces,cls='PUR',bev=1.8):
    vs=[];ix=[]
    for f in faces: ix.append(list(range(len(vs),len(vs)+len(f)))); vs+=list(f)
    emit(vs,ix,cls,bev,2,18)
def boolean(o,cut,wn=True):      # o minus cut; the new faces become a second part
    if not o.data.materials:
        for n in('a','b'): o.data.materials.append(bpy.data.materials.get(n) or bpy.data.materials.new(n))
    c=cut.data; c.materials.clear(); [c.materials.append(bpy.data.materials.get(n) or bpy.data.materials.new(n)) for n in('a','b')]; c.polygons.foreach_set('material_index',np.ones(len(c.polygons),np.int32)); m=o.modifiers.new('x','BOOLEAN'); m.operation='DIFFERENCE'; m.object=cut; m.solver='EXACT'
    ev=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(ev)); o.modifiers.clear(); o.data=me
def drop(o): PARTS[:]=[p for p in PARTS if p[0]!=o]; bpy.data.objects.remove(o)
# ------------------------------------------------ nose and cabin
G['t']='nose'; NOSE=hull([(668,5,150,11,162,10,174,5,181),(636,24,124,40,156,37,188,20,203),(570,56,96,84,148,78,206,48,228),(490,80,82,112,144,105,222,68,244),(392,95,74,131,142,124,238,84,262)],'PUR'); TN=bvh(NOSE)
CR=[(404,94,75,130,142,125,266,86,322),(330,100,70,138,142,134,276,92,331),(100,102,70,140,142,136,280,94,335),(-200,100,72,138,144,134,280,92,335),(-360,82,104,122,178,120,283,84,333),(-480,50,172,82,228,81,291,55,328),(-600,27,218,51,256,50,300,34,324),(-800,18,246,36,272,35,306,22,324),(-1010,14,260,28,282,27,310,16,324)]
G['t']='hull'; CAB=hull(CR,'PUR'); T=bvh(CAB); D0,D1,Z0,Z1=62,252,109,283
inn=loft([[(x,s*y,z) for s,y,z in((1,108,109),(1,124,146),(1,120,270),(1,82,316),(-1,82,316),(-1,120,270),(-1,124,146),(-1,108,109))] for x in(352,-245)],'BLK'); boolean(CAB,inn); drop(inn)
for s in(1,-1):
    dc=prism([(D0+8,Z0-.4),(D1-8,Z0-.4),(D1,Z0+8),(D1,Z1-12),(D1-12,Z1),(D0+12,Z1),(D0,Z1-12),(D0,Z0+8)],s*85,s*170,'BLK',bev=0); boolean(CAB,dc); drop(dc)
CAB.modifiers.clear(); CAB.data.set_sharp_from_angle(angle=math.radians(35)); m=CAB.modifiers.new('w','WEIGHTED_NORMAL'); m.keep_sharp=True
# the inside of the shell becomes its own dark part
bm=bmesh.new(); bm.from_mesh(CAB.data); bi=bm.copy(); bmesh.ops.delete(bi,geom=[f for f in bi.faces if f.material_index==0],context='FACES'); bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index==1],context='FACES'); mi=bpy.data.meshes.new('in'); bi.to_mesh(mi); bm.to_mesh(CAB.data); INO=bpy.data.objects.new('in',mi); S.collection.objects.link(INO); mi.shade_smooth(); mi.set_sharp_from_angle(angle=math.radians(30)); PARTS.append((INO,CLS.index('BLK'),'BODY','inside')); bm.free(); bi.free()
G['t']='inside'
prism([(-243,-107),(350,-107),(350,107),(-243,107)],109.2,111.5,'MET',bev=.2,pl='xy')          # floor with grip rails
for y in(-78,-39,0,39,78): prism([(-240,y-2),(346,y-2),(346,y+2),(-240,y+2)],111,113,'BLK',bev=.3,pl='xy')
for x in(-180,-100,-20,300): loft([[(x+d,s*y,z) for s,y,z in((1,123,146),(1,119,269),(1,82,314.5),(-1,82,314.5),(-1,119,269),(-1,123,146),(-1,116,148),(-1,112,266),(-1,79,307),(1,79,307),(1,112,266),(1,116,148))] for d in(-4,4)],'PUR',.6)
for s in(1,-1): prism([(-238,150),(40,150),(40,154),(-238,154)],s*121,s*124.5,'GLW',bev=0) if 0 else prism([(-236,s*60-3),(346,s*60-3),(346,s*60+3),(-236,s*60+3)],313.5,316.5,'GLW',bev=0,pl='xy')
for s in(1,-1):              # benches along the walls behind the door, seats behind the pilots
    for x in(-215,-165,-115,-65,-15): prism([(x-21,s*76),(x+21,s*76),(x+21,s*114),(x-21,s*114)],150,157,'PUR',ch=1.6,bev=.6,pl='xy'); prism([(x-20,160),(x+20,160),(x+18,232),(x-18,232)],s*112,s*118,'PUR',ch=1.4,bev=.6); prism([(x-15,236),(x+15,236),(x+13,256),(x-13,256)],s*111,s*118,'BLK',ch=1.4,bev=.6); [beam((x+d,s*110.8,162),(x+d*.6,s*110.8,230),4,1.2,'YEL' if 0 else 'BLK',up=(0,s,0),bev=.2) for d in(-11,11)]
    beam((-238,s*80,148),(8,s*80,148),4,4,'MET',bev=.5); [rod((x,s*80,112),(x,s*80,148),1.8,'MET',n=8) for x in(-236,-155,-75,6)]
    rod((60,s*70,304),(250,s*70,304),2.0,'MET',n=8)                                               # rail to hold on to
prism([(349.5,-107),(349.5,-118)] if 0 else [(-106,112),(106,112),(120,148),(116,268),(80,314),(-80,314),(-116,268),(-120,148)],346,350,'PUR',bev=.4,pl='yz'); prism([(-34,113),(34,113),(34,276),(22,290),(-22,290),(-34,276)],343.5,347,'BLK',ch=1,bev=.4,pl='yz'); prism([(-14,232),(14,232),(14,262),(-14,262)],342.5,345,'GLS',ch=.6,bev=.2,pl='yz')
G['t']='plate'
for s in(1,-1):
    onto(T,[(D0-9,100),(D0-9,292),(D0-3,292),(D0-3,100)],s,2,'BLK',ch=.6,sub=4); onto(T,[(D1+3,100),(D1+3,291),(D1+9,291),(D1+9,100)],s,2,'BLK',ch=.6,sub=4)
    for z in(101,286.5): onto(T,[(D1+2,z-1.8),(D1+2,z+1.8),(-150,z+1.8),(-150,z-1.8)],s,3.2,'MET',ch=.7,sub=6)              # door rails
    beam((D0+16,s*139,84),(D1-16,s*139,84),12,3,'BLK',bev=.6); [beam((x,s*120,92),(x,s*139,84),3,4,'MET',bev=.4) for x in(D0+30,D1-30)]
    onto(TN,[(652,156),(628,168),(520,196),(546,172),(600,156)],s,1.8,'BLK',ch=.7,sub=2); onto(TN,[(643,158),(625,165.5),(548,185),(564,171.5),(604,159.5)],s,2.8,'GLW',ch=.3,sub=2,bev=0)
    onto(TN,[(574,112),(566,137),(514,134),(520,106)],s,2.0,'GLS',ch=.5,sub=4)                       # windows to look down
    onto(T,[(384,96),(384,140),(290,140),(290,92)],s,.8,'PUR',ch=.4,sub=2); onto(T,[(330,168),(330,250),(276,254),(276,168)],s,1.0,'GLS',ch=.5,sub=1)
    for x in(-190,-110,-30): pass
    for i in range(7): onto(T,[(-404-i*10,262),(-398-i*10,288),(-403-i*10,288),(-409-i*10,262)],s,1.7,'BLK',ch=.4)
    onto(T,[(-520,284),(-529,290),(-676,302),(-667,296)],s,1.1,'GLW',ch=.2,sub=2,bev=0)
    onto(T,[(-706,282),(-706,304),(-760,306),(-760,285)],s,3.8,'BLK',ch=.8)
    for i in range(6):
        for j in range(3): a,n=skin(T,-711-i*8.8,288+j*6.2,s); lathe(a+n*3.4,n,[(0,2.5),(.9,2.5),(1.0,2.0),(.6,1.9),(.6,0)],'MET',8)
    # the door, pushed back on its rails
    G['g']='DOOR'; G['t']='door'; q=[(-134,103),(44,103),(50,109),(50,271),(38,284),(-122,284),(-134,271)]; ys=lambda z:np.interp(z,[70,142,280,300],[102.5,141.5,138,125])+7.0
    lv=[(103,-134,44),(109,-134,50),(125,-134,50),(142,-134,50),(158,-134,50),(210,-134,50),(271,-134,50),(284,-122,38)]; loft([[(a_+dx,s*(ys(z)+o_),z) for a_,dx,o_ in((x0,0,0),(x0,0,3.2),(x0,1.6,4.6),(x1,-1.6,4.6),(x1,0,3.2),(x1,0,0))] for z,x0,x1 in lv],'PUR',.3,1,40); w_=[(-96,196),(10,196),(14,202),(14,258),(6,266),(-92,266),(-100,258),(-100,202)]; W_,WI=inset(w_,1.0); loft([[(x,s*(ys(z)+o_),z) for x,z in R_] for R_,o_ in((W_,3),(W_,5.2),(WI,5.8))],'GLS',.3)
    beam((22,s*(ys(170)+7.4),170),(22,s*(ys(188)+7.4),188),2.4,2,'BLK',up=X,bev=.4); G['g']='BODY'; G['t']='plate'
onto(T,[(-300,-70),(-300,70),(-470,40),(-470,-40)],'B',2,'BLK',ch=1,sub=3) if 0 else None
# ------------------------------------------------ cockpit with golden glass
G['t']='can'; a,b,c,d,e=(548,40,229),(476,86,240),(398,121,258),(438,46,326),(396,68,331); low=lambda p:(p[0],p[1]*.9,p[2]-26)
solid(mir([[a,b,d],[b,c,e,d],[low(a),low(b),b,a],[low(b),low(c),c,b]])+[[m_(a),a,d,m_(d)],[m_(d),d,e,m_(e)],[m_(c),m_(e),e,c],[m_(low(c)),m_(c),c,low(c)],[low(a),a,m_(a),m_(low(a))],[low(c),low(b),low(a),m_(low(a)),m_(low(b)),m_(low(c))]])
A,B,C_,D_=[V3(*p) for p in(m_(a),a,d,m_(d))]; m0=(A+B)/2; m1=(C_+D_)/2; pane([m0,B,C_,m1],3,'GLS'); pane([A,m0,m1,D_],3,'GLS')
for q in mir([[a,b,d],[b,c,e,d]]): pane(q,5,'GLS')
for s in(1,-1): beam((556,s*16,229),(498,s*22,282),1.2,1.6,'BLK',bev=.2); beam((440,s*66,326),(452,s*128,322),2,2,'BLK',bev=.3); loft([[(452+x_,s*(131+y_),318+z_) for y_,z_ in((-7,-10),(7,-10),(7,8),(-7,8))] for x_ in(-1.5,1.5)],'BLK',.5)
prism([(560,226),(520,262),(514,262),(540,230)],-1,1,'MET',bev=.2); prism([(438,326),(410,352),(404,350),(420,326)],-1,1,'MET',bev=.2)
# ------------------------------------------------ engine deck, two engines
G['t']='deck'; DECK=hull([(384,54,322,60,330,48,338,26,342),(250,72,324,80,352,68,388,40,404),(60,78,326,86,356,74,402,44,424),(-90,76,326,84,354,72,400,42,421),(-240,58,324,66,346,54,378,30,393),(-400,32,318,38,330,30,346,16,354),(-500,14,312,18,320,13,330,7,334)],'PUR'); TD=bvh(DECK)
for i in range(8): onto(TD,[(-150-i*11,-16),(-150-i*11,16),(-155.5-i*11,16),(-155.5-i*11,-16)],'T',1.6,'BLK',ch=.4)
for s in(1,-1):
    for i in range(6): onto(TD,[(196-i*11,346),(201-i*11,374),(196-i*11,374),(191-i*11,346)],s,1.6,'BLK',ch=.4)
def eng(s,y=106,z=378,k=1.12,x0=70):
    G['t']='eng'
    def o8(x,yy,zz,hw,hh,c,sh=0.): return [(x0+(x+sh*(b/hh))*k,s*(yy+a*k),zz+b*k) for a,b in((-hw,-hh+c),(-hw+c,-hh),(hw-c,-hh),(hw,-hh+c),(hw,hh-c),(hw-c,hh),(-hw+c,hh),(-hw,hh-c))]
    loft([o8(78,y,z,24,28,9,-14),o8(20,y,z+1,27,31,10,-6),o8(-90,y,z+1,27,31,10),o8(-160,y-2,z,23,26,9),o8(-190,y-3,z-1,19,21,8)],'PUR',2.2,2,20,cap='b')
    loft([o8(80,y,z,24.6,28.6,9,-14),o8(84,y,z,23,27,9,-14),o8(80,y,z,19.5,23.5,8,-14),o8(66,y,z,18.6,22.6,7.4,-12.6)],'PUR',.8,1,20,cap=False); loft([o8(66.4,y,z,18.6,22.6,7.4,-12.6),o8(30,y,z,16,20,7,-8),o8(29,y,z,2,2,.5,-1)],'BLK',0,cap='b')
    for t in np.linspace(-15,15,6): beam((x0+(66+11.3)*k,s*(y+t*k),z-21*k),(x0+(66-11.3)*k,s*(y+t*k),z+21*k),1.2,5,'BLK',up=X,bev=.25)
    loft([o8(-186,y-3,z-1,17.5,19.5,7),o8(-212,y+2,z+1,18,19,7),o8(-245,y+16,z+5,17,17,6.5),o8(-246,y+16.4,z+5,14.5,14.5,5.5),o8(-220,y+4,z+2,13.5,13.5,5)],'MET',.9,1,20,cap='b')
    for i in range(5): x=-192-i*9; w_=18.6+.2*i; loft([o8(x,y-2.4+i*2.6,z-.6+i*.7,w_,20.4-.3*i,7.4),o8(x-3.4,y-1.5+i*2.6,z-.3+i*.7,w_,20.4-.3*i,7.4)],'BLK',.4)
    prism([(110,340),(124,354),(-60,354),(-84,340)],s*135,s*139,'BLK',ch=.8); [lathe((x,s*136,372),(0,s,0),[(0,2.6),(2.6,2.6),(3.2,1.9),(3.2,0)],'MET',8) for x in(96,30,-50)]
for s in(1,-1): eng(s)
G['t']='small'; lathe((-20,0,410),Z,[(0,46),(12,44),(20,26),(22,20)],'BLK',22,.5)
# ------------------------------------------------ side pods with tanks and wheels
def pod(s):
    G['t']='pod'; f=lambda rows,cls,**k: loft([[(x,s*(cy+a),cz+b) for a,b in rnd([(-hw,-hh*.6),(-hw*.6,-hh),(hw*.45,-hh),(hw,-hh*.35),(hw,hh*.2),(hw*.4,hh),(-hw,hh)],min(5,hw*.3),3)] for x,cy,cz,hw,hh in rows],cls,0,1,60,wn=True,**k)
    f([(-150,132,104,12,10),(-162,136,103,26,22),(-200,142,102,40,34),(-300,142,103,42,36),(-380,136,112,32,28),(-440,124,130,14,13),(-452,120,133,6,6)],'PUR')
    prism([(-206,62),(-206,92),(-222,108),(-300,108),(-316,92),(-316,62)],s*160,s*186.5,'BLK',ch=1.5) if 0 else None
    w=(-262,s*150,41); G['t']='gear'; lathe(w,(0,s,0),[(0,16),(0,31),(4,38),(8,41),(20,41),(24,38),(28,31),(28,20),(25,18)],'RUB',36,ang=26); lathe(w,(0,s,0),[(1,20),(25,20),(26.4,17.4),(20,15),(20,7),(29,6),(30,4),(30,0)],'MET',22,.3); beam((-262,s*142,41),(-262,s*138,90),12,10,'BLK',up=X,bev=1.2)
    for i in range(8): t=math.radians(45*i); lathe((-262+11.5*math.cos(t),s*170,41+11.5*math.sin(t)),(0,s,0),[(0,1.9),(2.2,1.9),(2.6,1.4),(2.6,0)],'BLK',6)
    G['t']='small'; lathe((-172,s*160,120),(1,s*.45,0),[(-6,6),(2,6),(3,5.2),(2,4.6)],'BLK',14); lathe((-172,s*160,120),(1,s*.45,0),[(1.4,4.6),(2.6,3),(2.8,0)],'GLW',14)
for s in(1,-1): pod(s)
G['t']='gear'; beam((432,0,86),(424,0,34),15,13,'PUR',up=X,bev=1.6,w2=9,h2=9); rod((478,0,84),(428,0,44),4.4,'MET',n=10); rod((424,-24,29),(424,24,29),4,'MET',n=12)
for s in(1,-1): w=(424,s*8,29); lathe(w,(0,s,0),[(0,12),(0,22),(2.4,27),(6,29),(12,29),(15.6,27),(18,22),(18,14),(16,13)],'RUB',30,ang=26); lathe(w,(0,s,0),[(1,14),(16.4,14),(17.4,12),(13,10),(13,5),(19,4),(20,3),(20,0)],'MET',18,.3)
# ------------------------------------------------ tail: the fan in its ring, fin, small wing
G['t']='ring'; K=1.36; C0=V3(-1106,0,346); n_=52; th=np.linspace(0,2*np.pi,n_,endpoint=False)
def ringr(t): t=(t+np.pi)%(2*np.pi)-np.pi; return K*(82+16*np.exp(-(t/.55)**2)+6*np.exp(-((t+1.9)/.5)**2))
rg=lambda R,y:[(C0[0]+r*math.cos(t),y,C0[2]+r*math.sin(t)) for r,t in zip(R,th)]; fu=lambda r:np.full(n_,r*K)
ro=np.array([ringr(t) for t in th]); q=[rg(fu(59.),-21),rg(fu(63.),-24.5),rg(ro-9,-19),rg(ro,-7),rg(ro,7),rg(ro-9,19),rg(fu(63.),24.5),rg(fu(59.),21)]; loft(q+[q[0]],'PUR',0,1,40,cap=False,wn=True); loft([rg(fu(59.1),-20.8),rg(fu(57.6),-20.5),rg(fu(57.6),20.5),rg(fu(59.1),20.8)],'BLK',0,1,40,cap=False)
for a_ in(90,210,330): q=math.radians(a_+12); beam(C0+V3(16*math.cos(q),-12,16*math.sin(q)),C0+V3(79*math.cos(q),-12,79*math.sin(q)),7,12,'BLK',up=Y,bev=.8)
lathe(C0+V3(0,-18,0),Y,[(0,11),(2,17),(18,18)],'BLK',20)
G['g']='FAN'; lathe(C0+V3(0,1,0),Y,[(0,18),(10,18),(14,13),(16,0)],'MET',20,.4)
for i in range(13):
    q=2*np.pi*i/13; r=V3(math.cos(q),0,math.sin(q)); t=np.cross(V3(0,1,0),r); secs=[]
    for R_,w_,tw in((15,10,52),(40,13,42),(76,14,30)): a_=math.radians(tw); u=t*math.cos(a_)+V3(0,1,0)*math.sin(a_); v_=np.cross(r,u); c0=C0+V3(0,6,0)+r*R_; secs.append([c0+u*w_*.6,c0+u*w_*.2+v_*1.1,c0-u*w_*.5,c0+u*w_*.2-v_*1.1])
    loft(secs,'BLK',0,1,40)
G['g']='BODY'; G['t']='fin'
def fin(rows,cls): loft([[(a,0,z),(a-.22*(a-b),t/2,z),(a-.6*(a-b),t/2,z),(b,.4,z),(b,-.4,z),(a-.6*(a-b),-t/2,z),(a-.22*(a-b),-t/2,z)] for a,b,z,t in rows],cls,.9,2,12)
fin([(-1010,-1184,424,24),(-1056,-1200,486,17),(-1130,-1240,596,11),(-1142,-1245,606,7)],'PUR'); fin([(-1184,-1206,440,9),(-1202,-1228,492,8),(-1241,-1260,588,5)],'BLK')
for s in(1,-1):
    loft([[(a,s*y,z),(a-.25*(a-b),s*y,z+t/2),(a-.6*(a-b),s*y,z+t/2),(b,s*y,z+.4),(b,s*y,z-.4),(a-.6*(a-b),s*y,z-t/2),(a-.25*(a-b),s*y,z-t/2)] for y,a,b,z,t in((14,-850,-952,316,14),(168,-900,-968,313,9),(172,-904,-968,313,6))],'PUR',.8,2,12)
    prism([(-872,292),(-920,372),(-972,378),(-978,308),(-958,282)],s*171,s*177,'PUR',ch=1.2,bev=.6)
G['t']='gear'; rod((-1118,0,238),(-1140,0,212),4,'MET',3); beam((-1150,0,212),(-1128,0,211),12,3,'BLK',bev=.8)
# ------------------------------------------------ winch arms and ropes over the doors
ROPE=[]
for s in(1,-1):
    for x in(104,210):
        G['t']='small'; beam((x,s*92,330),(x,s*188,326),11,10,'BLK',bev=1.2,w2=8,h2=7); beam((x,s*96,342),(x,s*150,332),4,5,'MET',bev=.5); lathe((x-5,s*184,318),X,[(0,8),(1.5,9),(2.5,7),(7.5,7),(8.5,9),(10,8)],'MET',18,.2); lathe((x-11,s*106,344),X,[(0,9),(22,9)],'PUR',18,.8); prism([(s*180,314),(s*191,314),(s*191,330),(s*180,330)],x-7,x-5,'PUR',bev=.4,pl='yz'); prism([(s*180,314),(s*191,314),(s*191,330),(s*180,330)],x+5,x+7,'PUR',bev=.4,pl='yz')
        G['g']='ROPE'; G['t']='rope'; X_=x; Y_=s*191.5; tube([(X_,Y_,318),(X_,Y_,100),(X_+1.5,Y_,-250),(X_-2,Y_+2,-640)],1.7,'RUB',7,60); lathe((X_-2,Y_+2,-640),(0,0,-1),[(-3,2.6),(5,2.6),(6,1.6),(6,0)],'MET',10); G['g']='BODY'; ROPE.append((X_,Y_))
# ------------------------------------------------ nose sensor, gun, antennas, lights
G['t']='small'; lathe((610,0,92),Z,[(0,11),(2,16),(24,17),(29,15),(46,15)],'BLK',26,.4)
for y in(-7,7):
    for z,r in((111,4.8),(101,3.3)): lathe((625.4-abs(y)*.35,y,z),(1,y*.02,0),[(-4,r+1.2),(1.2,r+1.2),(1.6,r+.6),(.5,r)],'MET',14); lathe((624.8-abs(y)*.35,y,z),(1,0,0),[(0,r),(1.0,r*.8),(1.5,0)],'GLW',14)
for s in(1,-1): rod((650,s*16,166),(688,s*20,168),1.2,'MET',.7,8); lathe((520,s*34,82),(.6,0,-1),[(-6,9),(4,9.6),(9,9),(9,8),(7.4,7.6)],'BLK',18); lathe((520,s*34,82),(.6,0,-1),[(7,7.7),(8.2,6),(8.6,0)],'GLS',18)
for x,z,h_ in((-560,322,34),(-690,320,26)): prism([(x+12,z-2),(x-4,z+h_),(x-17,z+h_),(x-14,z-2)],-1,1,'BLK',bev=.25)
for x in(300,-60): prism([(x+12,74),(x-2,46),(x-16,46),(x-18,76)],-1,1,'BLK',bev=.25)
lathe((-330,0,378),Z,[(-4,6),(2.6,6),(5,4.6),(6,0)],'GLW',14); lathe((0,0,71),(0,0,-1),[(-6,6),(2,6),(4,4.4),(4.8,0)],'GLW',14)
for s in(1,-1): tube([(-640,s*51,300),(-700,s*62,308),(-840,s*62,310),(-900,s*36,308)],.8,'MET',6,24); lathe((-930,s*177.4,340),(0,s,0),[(0,3),(2,2.8),(3.6,1.6),(4,0)],'GLW',10)
# ------------------------------------------------ the rotor: six wide blades
G['g']='ROTOR'; G['t']='rotor'; HZ=496; HX=-20
lathe((HX,0,424),Z,[(0,16),(54,14),(56,19),(63,34),(78,34),(83,26),(94,24),(101,16),(104,0)],'MET',26,.4); lathe((HX,0,436),Z,[(0,18),(0,29),(7,29),(7,18)],'BLK',24,.4)
for i in range(6):
    q=2*np.pi*i/6+.27; R_=np.array([[math.cos(q),-math.sin(q),0],[math.sin(q),math.cos(q),0],[0,0,1]]); W=lambda p:R_@V3(*p)+V3(HX,0,0); dr=lambda r:-34*(max(r-110,0)/770)**1.7
    B_=lambda r,le,te,t,d_:[W((r,y,HZ+d_+z)) for y,z in((le,0),(le-.12*(le-te),t*.5),(le-.38*(le-te),t*.5),(te,.6),(te,-.6),(le-.38*(le-te),-t*.42),(le-.12*(le-te),-t*.42))]
    loft([B_(r,le,te,t,dr(r)) for r,le,te,t in((104,12,-12,9),(134,13,-16,8.6),(178,19,-41,8),(420,19,-43,7.4),(660,19,-43,6.6),(764,19,-43,6),(822,11,-46,5.2),(862,-8,-51,4),(878,-22,-54,2.6))],'BLK',.4,1,20)
    beam(W((28,0,HZ)),W((84,0,HZ)),30,16,'MET',bev=2,w2=22,h2=15); beam(W((78,0,HZ)),W((118,0,HZ)),27,19,'BLK',bev=2)
    for y in(-9,9): lathe(W((92,y,HZ-12)),Z,[(0,3.4),(24,3.4),(25,2.4),(25,0)],'MET',8)
    rod(W((16,23,444)),W((82,19,HZ-4)),2.4,'MET',n=8); beam(W((38,14,HZ+10)),W((86,30,HZ+4)),4,5,'BLK',bev=.6)
if __name__=='__main__': export('work/geo_t.npz')
