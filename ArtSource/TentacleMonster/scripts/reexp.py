# reexp.py Name ... : writes single movements again (Hurt, Strike, Land ...) out of manim.py and school/ranim.py, without work/stage.blend:
# the skeleton comes out of TentacleMonster.blend. Reads every file again and compares it with the numbers. Used when only a pose changed:
#   /opt/bpyenv/bin/python ArtSource/TentacleMonster/scripts/reexp.py Hurt Strike Land        then Scripts/check_models.py TentacleMonster
# (--out DIR writes somewhere else. Not for Slain: the hand that is cut off is a model of its own and has to match, see school/pieces.py)
import os,sys,tempfile,types; H=os.path.dirname(os.path.abspath(__file__)); ART=os.path.dirname(H); W_=tempfile.mkdtemp(); os.symlink(H,W_+'/monster'); os.environ.setdefault('MONSTER_WORK',W_)
try: import numba
except Exception:             # only the distance fields need it, not the skeleton
    n_=types.ModuleType('numba'); d_=lambda *a,**k: a[0] if a and callable(a[0]) else (lambda f:f); n_.njit=n_.jit=d_; n_.prange=range; n_.__getattr__=lambda q:d_; sys.modules['numba']=n_
sys.path[:0]=[H,H+'/school',os.path.join(ART,'..','..','Scripts')]
import numpy as np, bpy; from mathutils import Matrix; from ranim import *; import check_models as cm
NM='TentacleMonster'; q_=sys.argv[1:]; OUT=ART
if '--out' in q_: i=q_.index('--out'); OUT=os.path.abspath(q_[i+1]); del q_[i:i+2]
FBX=dict(apply_unit_scale=True,global_scale=1.0,apply_scale_options='FBX_SCALE_NONE',axis_forward='-Z',axis_up='Y',add_leaf_bones=False,primary_bone_axis='Y',secondary_bone_axis='X',armature_nodetype='NULL',use_armature_deform_only=False,use_mesh_modifiers=False,path_mode='STRIP')
ANI=dict(object_types={'ARMATURE'},bake_anim=True,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_force_startend_keying=True,bake_anim_step=1.0,bake_anim_simplify_factor=0.0)
MOVES={q[0]:(q[1],q[2]) for q in LIST+NEW}; PA={b:S[b][0] for b in BN}; BLEND=cm.real_file(ART+f'/{NM}.blend')[0]
def write(n):
    fn,N=MOVES[n]; bpy.ops.wm.open_mainfile(filepath=BLEND); D=bpy.data; C=bpy.context; A=D.objects['root']; Ms=[fn(f) for f in range(N+1)]; R={q.name:np.array(A.data.bones[q.name].matrix_local) for q in A.pose.bones}; Ri={k:np.linalg.inv(v) for k,v in R.items()}
    old=D.actions.get(f'A_{NM}_{n}')
    if old: old.name='old'
    act=D.actions.new(f'A_{NM}_{n}'); act.use_fake_user=True; A.animation_data_create(); A.animation_data.action=act; prev={}
    for pb in A.pose.bones: pb.rotation_mode='QUATERNION'
    for f,Mx in enumerate(Ms):
        X={b:Mx[i]@R[b] for i,b in enumerate(BN)}
        for b in BN:
            p=PA[b]; m=Matrix(((Ri[b]@X[b]) if p is None else np.linalg.inv(Ri[p]@R[b])@np.linalg.inv(X[p])@X[b]).tolist()); q=m.to_quaternion(); pb=A.pose.bones[b]
            if b in prev and prev[b].dot(q)<0: q.negate()
            prev[b]=q.copy(); pb.rotation_quaternion=q; pb.location=m.to_translation(); pb.keyframe_insert('rotation_quaternion',frame=f)
            if p is None or f==0: pb.keyframe_insert('location',frame=f)
    act.use_frame_range=True; act.frame_start=0; act.frame_end=N; C.scene.frame_start=0; C.scene.frame_end=N; C.scene.render.fps=30
    for x in D.objects: x.select_set(x==A)
    C.view_layer.objects.active=A; to=f'{OUT}/A_{NM}_{n}.fbx'
    with cm.quiet(): bpy.ops.export_scene.fbx(filepath=to,use_selection=True,**ANI,**FBX)
    print('wrote',os.path.relpath(to),N+1,'pictures, joints off by',again(to,Ms),'cm',flush=True)
def again(to,Ms):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.unit_settings.system='METRIC'; s.unit_settings.scale_length=.01; s.render.fps=30
    with cm.quiet(): bpy.ops.import_scene.fbx(filepath=to)
    a=[x for x in bpy.data.objects if x.type=='ARMATURE'][0]; r=a.animation_data.action.frame_range; e=0
    if round(r[1]-r[0])!=len(Ms)-1: raise SystemExit(f'{to}: {r[1]-r[0]} pictures instead of {len(Ms)-1}')
    for f in range(0,len(Ms),3): s.frame_set(int(round(r[0]))+f); bpy.context.view_layer.update(); e=max(e,max(np.abs(np.array(a.matrix_world@a.pose.bones[b].head)-(Ms[f][i]@np.r_[P0[b],1])[:3]).max() for i,b in enumerate(BN)))
    return round(float(e),3)
for n in q_: write(n)
