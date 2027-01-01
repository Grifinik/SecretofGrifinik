# gview.py out.jpg views [WxH] : the light game soldier with his textures; env POSE, GUN, SPP, THR like look.py
import os; EL_=bool(os.environ.get('ELITE')); GD='game_elite' if EL_ else 'game'; NM='EnemyElite' if EL_ else 'Enemy'; RD='rifle_big' if EL_ else 'rifle'
import bpy,sys,math,os,pickle; from view import *; from PIL import Image; out=sys.argv[1]; views=sys.argv[2].split(','); RW,RH=[int(x) for x in (sys.argv[3] if len(sys.argv)>3 else '600x860').split('x')]; spp=int(os.environ.get('SPP',12))
from posing import skin; z=np.load(GD+'/work/low.npz'); v=z['v'].astype(float); f=z['f']; Rr=None
if os.environ.get('POSE'): Rr=pickle.load(open(os.environ['POSE'],'rb')); v=skin(v,z['w'].astype(float),[str(x) for x in z['bones']],Rr)
o=mesh('enemy',v,f); o.data.uv_layers.new(name='UVMap').data.foreach_set('uv',z['uv'].astype(np.float32).ravel()); m=D.materials.new('m'); m.use_nodes=True; nt=m.node_tree; b_=nt.nodes['Principled BSDF']; L=nt.links.new
def tex(n,cs): q=nt.nodes.new('ShaderNodeTexImage'); q.image=D.images.load(os.path.abspath(f'{GD}/final/{NM}_{n}.png')); q.image.colorspace_settings.name='sRGB' if cs else 'Non-Color'; return q.outputs[0]
L(tex('BaseColor',1),b_.inputs['Base Color']); L(tex('Roughness',0),b_.inputs['Roughness']); L(tex('Metallic',0),b_.inputs['Metallic']); L(tex('Emissive',1),b_.inputs['Emission Color']); b_.inputs['Emission Strength'].default_value=1.05; nm=nt.nodes.new('ShaderNodeNormalMap'); L(tex('Normal',0),nm.inputs['Color']); L(nm.outputs[0],b_.inputs['Normal']); o.data.materials.append(m)
s=open('look.py').read(); exec(s[s.index("if os.environ.get('GUN')"):])
