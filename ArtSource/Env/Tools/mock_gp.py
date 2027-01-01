# does build_gameplay.py still run through (fake editor), with and without art
import sys,os; src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mock.py')).read(); pre,_=src.split("src=open(sys.argv[0]).read()"); exec(pre)
ART=sys.argv[0] and os.environ.get('ART')=='1'
bo_lib.EAL.does_asset_exist=lambda p: ART or not ('/Art/' in str(p) or '/SCP682/' in str(p))
import unreal as U
U.Class=type('Class',(),{}); U.Transform=lambda *a: Any_('T')
class Q:
    def __init__(s,*a): pass
    def rotator(s): return Rot()
U.Quat=Q
Any_.__format__=lambda s,f: '0'; Any_.__abs__=lambda s:0.0
Any_.__iter__=lambda s: iter(()); Vec.__getattr__=lambda s,k: 0.0
bo_lib.report=lambda p: print('ERRORS',len(bo_lib.ERRORS),[e[:200] for e in bo_lib.ERRORS[:4]])
G={}
def wg(bp,n,code): G[n]=code; return True
bo_lib.write_graph=wg
os.environ['BREAKOUT_PHASE']='all'; f=R+'build_gameplay.py'; g={'__name__':'__main__','__file__':f}
import re
t=open(f).read(); t=re.sub(r'def (\w+_parts)\(([^)]*)\):',r'def \1(*a):\n    return []\ndef _\1(\2):',t); exec(compile(t,f,'exec'),g)
print(len(G),'graphs'); print([l for l in G['FindCamRig'].splitlines() if 'MakeVector' in l])
def bal(c):   # brackets outside of quotes
    c=re.sub(r'"[^"]*"','',c); return c.count('(')-c.count(')')
print('unbalanced graphs:',[(k,bal(c)) for k,c in G.items() if bal(c)])
for k in os.environ.get('SHOW','').split(','):
    if k in G: print('---',k); print(G[k])
