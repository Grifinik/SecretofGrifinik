"""All pieces as FBX for Unreal: ../Meshes/SM_City_<name>.fbx and meshes.json (triangles, size). python export.py [name ...]"""
import sys,json; from where import *; import bpy,numpy as np; from mb import *; import kit,kit2,kit3; from kit import KIT
ROUND={'Aerial2','Vent2','RoofTank','Dish','Lamp','LampTilted','LampDown','PowerPole','TrafficLight','TrafficArm','Barrel','Tyres','Log','TreeA','TreeB','TreeC','CarSedan','CarHatch','CarVan','Hydrant','Bollard','Wagon','Trailer','Wheelchair','Bin','Heap','Pile','Trolley'}
def main(names):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=.01; mats={}
    def mat(s): n=s.replace(':','_'); mats.setdefault(n,bpy.data.materials.get(n) or bpy.data.materials.new(n)); return mats[n]
    J=MESHES+'meshes.json'; info=json.load(open(J)) if os.path.exists(J) else {}
    for n in names or [k for k in KIT if k not in('Gap',)]:
        m=M(); KIT[n](m); o=to_blender(m,'SM_City_'+n,mat); me=o.data; t0=m.tris()
        if n in ROUND:          # soft edges: join the points, except where that would melt front and back of a leaf together
            import bmesh; b=bmesh.new(); b.from_mesh(me); k=len(b.faces); bmesh.ops.remove_doubles(b,verts=b.verts,dist=.02)
            if len(b.faces)==k: b.to_mesh(me); me.shade_smooth(); me.set_sharp_from_angle(angle=np.radians(38))
            else: print(n,'kept its hard edges',k-len(b.faces))
            b.free()
        sc.collection.objects.link(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; me.calc_loop_triangles(); t=sum(1 for q in me.loop_triangles if q.area>1e-5)
        bpy.ops.export_scene.fbx(filepath=MESHES+f'SM_City_{n}.fbx',use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',axis_forward='-Z',axis_up='Y',mesh_smooth_type='OFF' if 0 else 'FACE',use_tspace=False,add_leaf_bones=False,bake_anim=False)
        v=np.array(m.v); info[n]=dict(tris=t,size=[[round(float(q),1) for q in v.min(0)],[round(float(q),1) for q in v.max(0)]],slots=[s.replace(':','_') for s in m.slots]); bpy.data.objects.remove(o)
    json.dump(dict(sorted(info.items())),open(J,'w'),indent=0); print(len(info),'pieces,',sum(i['tris'] for i in info.values()),'triangles')
main(sys.argv[1:])
