import sys; from where import *; from prev import *; from kit2 import *
s=start(); g=M(); g.wall_quad([(-9000,3000,0),(9000,3000,0),(9000,-9000,0),(-9000,-9000,0)]); inst('gr',g,'CityGround',(0,0,0))
names=list(KIT)[list(KIT).index('Cube')+1:]; r=np.random.default_rng(2)
def row(ns,y,x0,gap=90,S=1):
    x=x0
    for n in ns:
        m=M(); KIT[n](m); v=np.array(m.v); w=(v[:,0].max()-v[:,0].min())*S; z=-min(0,v[:,2].min()) if n in('Sign','Awning') else 0; z+=180 if n in('Sign','Awning') else 0; inst(n,m,'CityBrick',(x-v[:,0].min()*S,y,z),0,(S,S,S),(1,1,1),[(.5,.56,.42),(.62,.66,.7),(.66,.3,.22),(.8,.74,.5)][r.integers(4)],r.integers(0,8)); x+=w+gap
A=['CarSedan','CarHatch','CarVan','Kiosk','PhoneBox','BusStop','Dumpster','Bin','Bench','Hydrant']; B=['Barricade','Wagon','Jersey','Hedgehog','Sandbags','RoadBlock','Barrel','Tyres','Pallets','Suitcase','Trolley','Planter','Bollard']; C=['FenceConcrete','FenceWood','FenceIron','Shed','Playground','Swing','Sandpit','Laundry','Log','Bush','Weeds','Grass','Grass2','GrassLow','Heap','Litter','Papers']
D_=['Lamp','LampTilted','LampDown','PowerPole','TrafficLight','TrafficArm','RoadSign','RoadSignBent','TreeA','TreeB','TreeC','Aerial','Aerial2','Vent','Vent2','Chimney','Dish','RoofTank','Sign','Awning']
which=sys.argv[1]
row({'A':A,'B':B,'C':C,'D':D_}[which],0,-1700); cam={'A':((-350,1050,230),-90,-8,88),'B':((0,1250,260),-90,-8,92),'C':((900,1500,420),-90,-14,104),'D':((700,1750,300),-90,10,105)}[which]; shot(OUT+f'props_{which}.jpg',*cam[:1],*cam[1:],(1920,760),24)
