
# Game export: SM_Heli_Body (skin + glass + outside parts + interior, with UCX collision boxes), SM_Heli_Door
# (closed position; slide it -172 cm on Unreal X to open it), SM_Heli_MainRotor and SM_Heli_TailRotor (pivot on the
# rotation axis; place them at Unreal (0, 0, 320) and (-880, 22, 330); the main hub sits 35 cm above its pivot). FBX settings as for the characters.
exec(bpy.data.texts['heli_lib.py'].as_string(), globals())
import os
OUT = os.path.dirname(D.filepath)
exp = coll("Export")
lc = C.view_layer.layer_collection.children["Helicopter"].children["Export"]
lc.exclude = False
lc.hide_viewport = False
for o in list(exp.objects):
    remove(o.name)


def baked_copy(src, name, at_origin=False):
    me = src.data.copy()
    M = src.matrix_world.copy()
    if at_origin:
        M = Matrix.Translation(-src.matrix_world.translation) @ M
    me.transform(M)
    o = D.objects.new(name, me)
    exp.objects.link(o)
    return o


body_src = [D.objects["Heli_Skin"], D.objects["Heli_Glass"], D.objects["Heli_Radome"]] + \
           [o for o in D.objects if o.name.startswith(("Ext_", "Int_")) and o.type == 'MESH']
copies = [baked_copy(o, "X_" + o.name) for o in body_src]
body = join_into("SM_Heli_Body", copies, "Export")
door_src = D.objects["Heli_Door"]
door = baked_copy(door_src, "SM_Heli_Door")
for v in door.data.vertices:
    v.co.x += door_src.get("closed_offset_x", 172.0)
mr = baked_copy(D.objects["Heli_MainRotor"], "SM_Heli_MainRotor", at_origin=True)
tr = baked_copy(D.objects["Heli_TailRotor"], "SM_Heli_TailRotor", at_origin=True)
UCX = {"SM_Heli_Body": [((65, 0, 47), (590, 220, 16)), ((15, 0, 268), (490, 236, 10)), ((0, 112, 160), (460, 12, 210)),
                        ((-170, -112, 160), (120, 12, 210)), ((145, -112, 160), (170, 12, 210)),
                        ((-235, 0, 160), (14, 230, 230)), ((300, 0, 155), (90, 220, 210)), ((420, 0, 120), (150, 160, 120)),
                        ((-420, 0, 170), (260, 160, 200)), ((-700, 0, 242), (300, 50, 50)), ((30, 0, 290), (400, 180, 56)),
                        ((-860, 0, 290), (100, 26, 120)), ((-905, 0, 390), (90, 18, 90)), ((232, 130, 30), (64, 22, 64)),
                        ((232, -130, 30), (64, 22, 64)), ((-552, 0, 40), (40, 24, 80))],
       "SM_Heli_Door": [((-25, -114, 154), (170, 10, 192))]}
ucx = {}
for base, boxes in UCX.items():
    ucx[base] = []
    for i, (c, s) in enumerate(boxes):
        bm = bmesh.new()
        box_bm(bm, Vector(c), s)
        o = new_obj(f"UCX_{base}_{i:02d}", bm, "Export", [], shade=0)
        o.display_type = 'WIRE'
        ucx[base].append(o)
info = {}
for o in (body, door, mr, tr):
    smooth(o, 35.0)
    for x in C.view_layer.objects:
        x.select_set(False)
    sel = [o] + ucx.get(o.name, [])
    path = os.path.join(OUT, o.name + ".fbx")
    with C.temp_override(selected_objects=sel, active_object=o):
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                                 global_scale=1.0, apply_scale_options='FBX_SCALE_NONE', axis_forward='-Z', axis_up='Y',
                                 mesh_smooth_type='FACE', use_mesh_modifiers=True, bake_anim=False, path_mode='AUTO')
    info[o.name] = {"tris": sum(len(p.vertices) - 2 for p in o.data.polygons), "slots": len(o.data.materials),
                    "mb": round(os.path.getsize(path) / 1e6, 2)}
lc.exclude = True
result = info
