from where import *; from prev import *; from kit import *; import time
s=start(); B={}
for n,f in KIT.items(): m=M(); f(m); B[n]=m
ground=M(); ground.wall_quad([(-9000,3000,0),(9000,3000,0),(9000,-9000,0),(-9000,-9000,0)]); inst('gr',ground,'CityRoad',(0,0,0))
pv=M(); pv.box(-9000,9000,0,200,-10,10,'W'); inst('pv',pv,'CityPavement',(0,0,0))
r=np.random.default_rng(5); X=-5200
LOOK=[('T','CityPlaster',(.80,.66,.46),(.85,.85,.8),['T_Shop','T_Door','T_Shut','T_Gnd','T_Shop'],[['T_Win','T_Balc','T_Win2','T_Balc','T_Win']]*3,'T_Cornice'),
 ('P','CityPanel',(1,1,1),(.9,.9,.9),['P_Gnd','P_Ent','P_Gnd','P_Gnd'],[['P_Win','P_Stair','P_Balc','P_Win2'],['P_Win','P_Stair','P_Log','P_Small']]*3,None),
 ('B','CityBrick',(1,1,1),(.45,.5,.42),['B_Gnd','B_Shop','B_Door','B_Board','B_Gnd'],[['B_Win','B_Esc','B_Win2','B_Win','B_Blank']]*3,'B_Cornice'),
 ('O','CityPanel',(.9,.95,1),(.35,.45,.5),['O_Gnd','O_Door','O_Gnd'],[['O_Win','O_Win','O_Win']]*4,None),
 ('W','CitySheet',(.6,.7,.62),(.4,.45,.5),['W_Door','W_Gate','W_Win'],[['W_Up','W_Up','W_Up']],None),
 ('R','CityPlaster',(.75,.72,.62),(.8,.8,.8),['R_Win','R_Win2','R_Blank','R_Hole'],[['R_Win','R_Win','R_Hole','R_Win2'],['C_Full','C_Slope','C_Spike','C_Low']],None)]
for st,w,ti,pa,g,up,co in LOOK:
    n=len(g); rows=[g]+up
    for j,row in enumerate(rows):
        for i,k in enumerate(row): inst(k,B[k],w,(X+360*i+180,0,320*j),0,(1,1,1),ti,pa,r.choice(8,p=[.3,.14,.12,.18,.08,.06,.06,.06]))
    if co: [inst(co,B[co],w,(X+360*i+180,0,320*len(rows)),0,(1,1,1),ti,pa) for i in range(n)]
    bx=M(); bx.box(X,X+360*n,-900,0,0,320*len(rows)-(320 if st=='R' else 0),'W'); inst('box'+st,bx,w,(0,0,0),0,(1,1,1),ti); X+=360*n+120
t=time.time(); shot(OUT+'kit_a.jpg',(-3300,1300,170),-90,14,80,(1600,900),40); print(time.time()-t); shot(OUT+'kit_b.jpg',(2000,1400,170),-90,12,95,(1600,900),40); shot(OUT+'kit_c.jpg',(-5000,420,170),-28,10,80,(1600,900),40); print(time.time()-t)
