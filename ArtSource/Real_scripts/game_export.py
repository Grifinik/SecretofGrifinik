# Game-ready version: copy the full SKM_<Name> (made by the rig script), decimate it, keep its skin weights
# (max 4 bones per vertex, normalized), re-mark sharp edges, and export SKM_<Name>_Game.fbx next to the .blend.
import bpy, math, os
D = bpy.data
C = bpy.context
RATIO = globals().get("RATIO", 0.3)
root = [c for c in D.collections if c.name in ("Guard", "Villain", "Elite", "Squad", "Scientist")][0].name
exp = D.collections["Export"]
lc = C.view_layer.layer_collection.children[root].children["Export"]
lc.exclude = False
src = [o for o in exp.objects if o.name.startswith("SKM_") and not o.name.endswith("_Game")][0]
old = D.objects.get(src.name + "_Game")
if old:
    D.objects.remove(old, do_unlink=True)
ARM = D.objects["root"]
me = src.data.copy()
g = D.objects.new(src.name + "_Game", me)
exp.objects.link(g)
for vg in src.vertex_groups:
    g.vertex_groups.new(name=vg.name)
g.matrix_world = src.matrix_world.copy()
m = g.modifiers.new("Dec", 'DECIMATE')
m.decimate_type = 'COLLAPSE'
m.ratio = RATIO
m.use_collapse_triangulate = True
for o in C.view_layer.objects:
    o.select_set(False)
g.select_set(True)
C.view_layer.objects.active = g
with C.temp_override(object=g, active_object=g, selected_objects=[g], selected_editable_objects=[g]):
    bpy.ops.object.modifier_apply(modifier="Dec")
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
me.shade_smooth()
try:
    me.set_sharp_from_angle(angle=math.radians(40.0))
except Exception:
    pass
g.parent = ARM
g.matrix_parent_inverse = ARM.matrix_world.inverted()
am = g.modifiers.new("Armature", 'ARMATURE')
am.object = ARM
unweighted = sum(1 for v in me.vertices if not any(x.weight > 0 for x in v.groups))
out = os.path.join(os.path.dirname(D.filepath), g.name + ".fbx")
for o in C.view_layer.objects:
    o.select_set(False)
with C.temp_override(selected_objects=[ARM, g], active_object=ARM):
    bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={'ARMATURE', 'MESH'}, apply_unit_scale=True,
                             global_scale=1.0, apply_scale_options='FBX_SCALE_NONE', axis_forward='-Z', axis_up='Y',
                             add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X', armature_nodetype='NULL',
                             use_armature_deform_only=False, mesh_smooth_type='FACE', bake_anim=False, use_mesh_modifiers=False)
lc.exclude = True
result = {"src": src.name, "src_tris": sum(len(p.vertices) - 2 for p in src.data.polygons),
          "tris": sum(len(p.vertices) - 2 for p in me.polygons), "verts": len(me.vertices), "unweighted": unweighted,
          "mats": len(me.materials), "fbx": out, "fbx_mb": round(os.path.getsize(out) / 1e6, 2)}
