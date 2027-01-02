# runs a level build script with a fake "unreal" module and writes every spawned actor to JSON: mock.py breakout|offshore out.json
import sys,types,math,json,os
R=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','Scripts'))+'/'
class Any_:
    def __init__(s,n='any',**k): s.__dict__['_n']=n; s.__dict__['_p']=dict(k)
    def __getattr__(s,k):
        if k.startswith('__'): raise AttributeError(k)
        return s._p.setdefault(k,Any_(s._n+'.'+k))
    def __setattr__(s,k,v): s._p[k]=v
    def __call__(s,*a,**k): return Any_(s._n+'()')
    def __iter__(s): return iter(())
    def __len__(s): return 0
    def __bool__(s): return True
    def __getitem__(s,i): return Any_(s._n+'[]')
    def __float__(s): return 0.0
    def __int__(s): return 0
    def _b(s,*a): return 0.0
    __add__=__radd__=__sub__=__rsub__=__mul__=__rmul__=__truediv__=__rtruediv__=__neg__=_b
    def __lt__(s,o): return False
    __gt__=__le__=__ge__=__lt__
    def get_name(s): return s._n
    def set_editor_property(s,k,v): s._p[k]=v
    def get_editor_property(s,k): return s._p.setdefault(k,Any_(k))
class Vec:
    def __init__(s,x=0,y=0,z=0): s.x,s.y,s.z=float(x),float(y),float(z)
class Rot:
    def __init__(s,roll=0,pitch=0,yaw=0): s.roll,s.pitch,s.yaw=float(roll),float(pitch),float(yaw)
class Col:
    def __init__(s,*a,**k): s.v=a or tuple(k.get(c,0) for c in 'rgba')
ACT=[]
class Comp(Any_):
    def get_name(s): return s.__dict__.get('cname','x')
    def __init__(s,n): super().__init__(n); s.__dict__['mat']={}; s.__dict__['mesh']=None
    def set_static_mesh(s,m): s.__dict__['mesh']=m
    def set_material(s,i,m): s.mat[i]=m
class Actor(Any_):
    def __init__(s,cls,loc,rot):
        super().__init__(str(getattr(cls,'_n',cls))); d=s.__dict__; d['cls']=str(getattr(cls,'_n',cls)); d['loc']=loc; d['rot']=rot; d['sc']=Vec(1,1,1); d['lab']=''; d['fold']=''; d['comps']={}
        d['static_mesh_component']=s.comp('StaticMeshComponent'); ACT.append(s)
    def comp(s,n):
        c=s.comps.setdefault(n,Comp(n)); c.__dict__['own']=s; c.__dict__['cname']=n; return c
    def get_actor_forward_vector(s): w=math.radians(s.rot.yaw); return Vec(math.cos(w),math.sin(w),0)
    def set_actor_label(s,l): s.__dict__['lab']=l
    def get_actor_label(s): return s.lab
    def set_folder_path(s,f): s.__dict__['fold']=f
    def set_actor_scale3d(s,v): s.__dict__['sc']=v
    def set_actor_rotation(s,r,*a): s.__dict__['rot']=r if isinstance(r,Rot) else s.rot
    def set_actor_location(s,l,*a): s.__dict__['loc']=l
    def get_actor_location(s): return s.loc
    def get_component_by_class(s,c): return s.comp(getattr(c,'_n','c').split('.')[-1])
    def get_actor_bounds(s,*a): return (Vec(0,0,0),Vec(100,100,100)) if 'Volume' in s.cls else (s.loc,Vec(50,50,50))
    def get_components_by_class(s,c):
        n=getattr(c,'_n','c').split('.')[-1]
        if n=='PointLightComponent' and s.cls.endswith(('Heli.generated_class()','Teaser.generated_class()')): return [s.comp('CabinLight'),s.comp('FireLight')]
        return [] if n=='StaticMeshComponent' else [s.comp('Body' if 'Skeletal' in n else n)]
    def __setattr__(s,k,v): s._p[k]=v
U=types.ModuleType('unreal'); root=Any_('unreal')
class EAS:
    def spawn_actor_from_class(s,c,l,r=None): return Actor(c,l,r or Rot())
    def get_all_level_actors(s): return list(ACT)
    def destroy_actors(s,a): pass
class LES_(Any_): pass
def sub(c): return EAS() if 'EditorActorSubsystem' in getattr(c,'_n','') else LES_('les')
U.get_editor_subsystem=sub; U.Vector=Vec; U.Rotator=Rot; U.Color=Col; U.LinearColor=Col
U.load_asset=lambda p,*a: Any_('asset:'+str(p).split('.')[0]); U.log=lambda m: None; U.log_warning=U.log; U.log_error=lambda m: print('ERR',m)
def ga(k):
    if k.startswith('__'): raise AttributeError(k)
    return getattr(root,k)
U.__getattr__=ga
def look(a,b):
    d=(b.x-a.x,b.y-a.y,b.z-a.z); return Rot(0,math.degrees(math.atan2(d[2],math.hypot(d[0],d[1]))),math.degrees(math.atan2(d[1],d[0])))
root._p['MathLibrary']=ml=Any_('MathLibrary'); ml._p['find_look_at_rotation']=look
root._p['SystemLibrary']=sl=Any_('SystemLibrary'); sl._p['get_component_bounds']=lambda c: (c.own.loc,Vec(60,1,12),61.0)      # sign plates: roughly the size of a text
class WS: pass
U.WorldSettings=WS
sys.modules['unreal']=U
for n in ('editor_toolset','editor_toolset.toolsets','editor_toolset.toolsets.blueprint','editor_toolset.toolsets.actor','editor_toolset.toolsets.object','toolset_registry'):
    m=types.ModuleType(n); m.__getattr__=(lambda n: lambda k: (_ for _ in ()).throw(AttributeError(k)) if k.startswith('__') else Any_(n+'.'+k))(n); sys.modules[n]=m
import contextlib
@contextlib.contextmanager
def tre(*a,**k): yield
sys.modules['toolset_registry'].tool_raising_exceptions=tre
which,out=sys.argv[1:3]; phase=sys.argv[3] if len(sys.argv)>3 else 'level'; os.environ['BREAKOUT_PHASE']=phase
sys.path.insert(0,R); sys.argv=[R+f'build_{which}.py']
import bo_lib; bo_lib.report=lambda p: None
src=open(sys.argv[0]).read()
# where the chest lies after each death animation, measured in Unreal (23 Dec 2026): the furniture leaves the dead room,
# so without these numbers some pieces differ and every later number in the labels shifts
src=src.replace("_death_off = {}\n","_death_off = {0: (-126.07594784149524, 16.004028771358186), 1: (185.11810888054046, 16.871317286490516), 2: (-25.539996095887314, 200.2658389130452), 3: (-2.400786907987854, -211.6010849763349)}\n")
g={'__name__':'__main__','__file__':sys.argv[0]}; exec(compile(src,sys.argv[0],'exec'),g)
for e in bo_lib.ERRORS: print('error:',e[:300])
nm=lambda m: m._n.replace('asset:','').split('/')[-1] if m is not None and hasattr(m,'_n') else None
J=[]
for a in ACT:
    lights={k:{q:(getattr(v,'v',v) if not isinstance(v,Any_) else v._n) for q,v in c._p.items()} for k,c in a.comps.items() if 'Light' in k}
    t=a._p.get('text'); tc=a.comps.get('TextRenderComponent'); 
    J.append(dict(cls=a.cls,label=a.lab,folder=a.fold,loc=[a.loc.x,a.loc.y,a.loc.z] if isinstance(a.loc,Vec) else None,rot=[a.rot.roll,a.rot.pitch,a.rot.yaw],scale=[a.sc.x,a.sc.y,a.sc.z] if isinstance(a.sc,Vec) else None,
      mesh=nm(a.static_mesh_component.mesh),mat=nm(a.static_mesh_component.mat.get(0)),lights=lights))
json.dump(J,open(out,'w'),default=str); print(len(J),'actors')
