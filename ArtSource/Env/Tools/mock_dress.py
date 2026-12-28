# dresses the fake level: checks env_art.dress() runs, and counts what it did
import sys; D='/tmp/claude-0/-home-user/8501019e-77f1-59ec-bf2f-265bf95338eb/scratchpad/env/'
src=open('/home/user/SecretofGrifinik/ArtSource/Env/Tools/mock.py').read()
pre,post=src.split("src=open(sys.argv[0]).read()")
exec(pre)
class Mesh(Any_):
    pass
class Tr:
    def __init__(s,l,r,c): s.l,s.r,s.c=l,r,c
class SMA: pass
import unreal as U
U.StaticMeshActor=type('StaticMeshActor',(),{'__instancecheck__':None})
class Meta(type):
    def __instancecheck__(c,o): return isinstance(o,Actor) and 'StaticMeshActor' in o.cls
U.StaticMeshActor=Meta('StaticMeshActor',(),{'_n':'unreal.StaticMeshActor'})
U.Transform=Tr; U.Actor=Any_('unreal.Actor')
Comp.get_editor_property=lambda s,k: s.mesh if k=='static_mesh' else s._p.setdefault(k,Any_(k)); Comp.get_material=lambda s,i: s.mat.get(i)
Any_.get_name=lambda s: s._n.split('/')[-1].split(':')[-1]
Rot.get_forward_vector=lambda s: Vec(math.cos(math.radians(s.yaw)),math.sin(math.radians(s.yaw)),0)
Actor.get_actor_rotation=lambda s: s.rot; Actor.get_actor_scale3d=lambda s: s.sc
bo_lib.EAL.does_asset_exist=lambda p: True
Actor.get_actor_bounds=lambda s,*a: (Vec(0,0,0),Vec(100,100,100)) if 'Volume' in s.cls else (s.loc,Vec(50,50,50))
import env_art
env_art.wear=lambda c,sm,tint=None: (c.set_static_mesh(sm),c)[1]
INST=[]
class HI(Any_):
    def add_instances(s,t,*a): s.__dict__['t']=t; INST.append(s)
    def get_instance_count(s): return len(s.t)
env_art.add_component=lambda a,c: HI('hism')
bo_lib.log=print; env_art.log=print; env_art.err=lambda m: print('ERR',m); env_art.tinted=lambda n,rgb: Any_(n+str(rgb or ''))
exec("src=open(sys.argv[0]).read()"+post)
print('instances',sum(len(i.t) for i in INST),'in',len(INST))
