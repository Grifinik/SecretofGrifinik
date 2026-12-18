# Player scientist: join body, coat and all parts into SKM_Scientist on the mannequin skeleton and export the FBX.
# Body keeps the mannequin's weights; the coat's fitted part and small parts get the nearest skin weights; the coat's
# skirt hangs from the pelvis and blends into the thighs towards the hem (so it doesn't tear between the legs); parts
# sitting on the coat copy the coat's weights; head, hair, ears, eyes and glasses are rigid to the head.
exec(bpy.data.texts['sci_lib.py'].as_string(), globals())
from mathutils.kdtree import KDTree
import os

ARM = D.objects["root"]
BODY = D.objects["Manny_Body"]
if "Export" not in D.collections:
    c = D.collections.new("Export")
    D.collections[ROOT].children.link(c)
lc = C.view_layer.layer_collection.children[ROOT].children["Export"]
lc.exclude = False
for o in list(coll("Export").objects):
    remove(o.name)
bw = BODY.matrix_world
gname = {g.index: g.name for g in BODY.vertex_groups}
kd = KDTree(len(BODY.data.vertices))
bweights = []
for v in BODY.data.vertices:
    kd.insert(bw @ v.co, v.index)
    bweights.append({gname[g.group]: g.weight for g in v.groups if g.weight > 0.001})
kd.balance()
BODY_GROUPS = [g.name for g in BODY.vertex_groups]
RIGID = {"Sci_Head": "head", "Sci_Hair": "head", "Sci_Ears": "head", "Sci_Eyes": "head", "Sci_Iris": "head",
         "Sci_Glasses": "head"}


def top4(acc):
    top = sorted(acc.items(), key=lambda kv: -kv[1])[:4]
    s = sum(x for _b, x in top)
    return {b: x / s for b, x in top}


def skin_weights(p, k=6):
    acc, tot = {}, 0.0
    for co, idx, dist in kd.find_n(p, k):
        w = 1.0 / max(dist, 0.05) ** 2
        tot += w
        for b, x in bweights[idx].items():
            acc[b] = acc.get(b, 0.0) + x * w
    return top4({b: x / tot for b, x in acc.items()})


def skirt_weights(p):
    t = smoothstep(CUT_Z, HEM_Z, p.z)
    wl = smoothstep(-7.0, 7.0, p.x)
    w = {"pelvis": 1.0 - 0.7 * t, "thigh_twist_01_l": 0.7 * t * wl, "thigh_twist_01_r": 0.7 * t * (1.0 - wl)}
    w = {b: x for b, x in w.items() if x > 0.002}
    s = smoothstep(CUT_Z - 1.0, CUT_Z + 7.0, p.z)     # blend into the fitted coat above the skirt
    if s > 0.0:
        sk = skin_weights(p)
        acc = {b: x * (1.0 - s) for b, x in w.items()}
        for b, x in sk.items():
            acc[b] = acc.get(b, 0.0) + x * s
        w = acc
    return top4(w)


def box_uv(me, scale=0.02):
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers[0].data
    for poly in me.polygons:
        n = poly.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            a, b = [(1, 2), (0, 2), (0, 1)][ax]
            uv[li].uv = (co[a] * scale, co[b] * scale)


def weighted_copy(o, fn):
    me = o.data.copy()
    me.transform(o.matrix_world)
    n = D.objects.new("X_" + o.name, me)
    coll("Export").objects.link(n)
    box_uv(me)
    for nm in BODY_GROUPS:
        n.vertex_groups.new(name=nm)
    gi = {nm: i for i, nm in enumerate(BODY_GROUPS)}
    bm = bmesh.new()
    bm.from_mesh(me)
    dl = bm.verts.layers.deform.verify()
    for v in bm.verts:
        for b, x in fn(v.co).items():
            v[dl][gi[b]] = x
    bm.to_mesh(me)
    bm.free()
    return n


uni = D.objects["Sci_Body"]
suit_me = uni.data.copy()
suit_me.transform(uni.matrix_world)
suit = D.objects.new("SKM_Scientist", suit_me)
coll("Export").objects.link(suit)
for g in uni.vertex_groups:
    suit.vertex_groups.new(name=g.name)
uvname = suit_me.uv_layers[0].name if suit_me.uv_layers else "UVMap"
if not suit_me.uv_layers:
    box_uv(suit_me)

coat = D.objects["Coat_Body"]
cw = coat.matrix_world
coat_w = [skirt_weights(cw @ v.co) if (cw @ v.co).z < CUT_Z + 7.0 else skin_weights(cw @ v.co) for v in coat.data.vertices]
ckd = KDTree(len(coat.data.vertices))
for v in coat.data.vertices:
    ckd.insert(cw @ v.co, v.index)
ckd.balance()


def coat_copy(p):
    _co, idx, _d = ckd.find(p)
    return coat_w[idx]


parts = []
cache = {}
for o in list(coll(GEAR).objects):
    if o.type != 'MESH' or o.name == "Sci_Body":
        continue
    if o.name == "Coat_Body":
        fn = coat_copy
    elif o.name.startswith(("CoatX_", "Coat_")):
        fn = coat_copy
    elif o.name in RIGID:
        bone = RIGID[o.name]
        fn = (lambda p, b=bone: {b: 1.0})
    else:
        fn = skin_weights
    n = weighted_copy(o, fn)
    if n.data.uv_layers:
        n.data.uv_layers[0].name = uvname
    parts.append(n)

with C.temp_override(active_object=suit, selected_editable_objects=[suit] + parts, selected_objects=[suit] + parts):
    bpy.ops.object.join()
suit = D.objects["SKM_Scientist"]
present = [(m.name if m else "M_Sci_Coat") for m in suit.data.materials]
remap = {i: SMATS.index(nm) for i, nm in enumerate(present)}
new_idx = [remap[p.material_index] for p in suit.data.polygons]
suit.data.materials.clear()
for nm in SMATS:
    suit.data.materials.append(mat(nm))
suit.data.polygons.foreach_set("material_index", new_idx)
suit.data.update()
suit.parent = ARM
suit.matrix_parent_inverse = ARM.matrix_world.inverted()
m = suit.modifiers.new("Armature", 'ARMATURE')
m.object = ARM
used = set()
for v in suit.data.vertices:
    for g in v.groups:
        if g.weight > 0:
            used.add(g.group)
for g in list(suit.vertex_groups):
    if g.index not in used:
        suit.vertex_groups.remove(g)
missing = [g.name for g in suit.vertex_groups if g.name not in ARM.data.bones]
unweighted = sum(1 for v in suit.data.vertices if not any(g.weight > 0 for g in v.groups))
out = os.path.join(os.path.dirname(bpy.data.filepath), "SKM_Scientist.fbx")
for o in C.view_layer.objects:
    try:
        o.select_set(False)
    except Exception:
        pass
with C.temp_override(selected_objects=[ARM, suit], active_object=ARM):
    bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={'ARMATURE', 'MESH'}, apply_unit_scale=True,
                             global_scale=1.0, apply_scale_options='FBX_SCALE_NONE', axis_forward='-Z', axis_up='Y',
                             add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X', armature_nodetype='NULL',
                             use_armature_deform_only=False, mesh_smooth_type='FACE', bake_anim=False, use_mesh_modifiers=False)
lc.exclude = True
from collections import Counter
result = {"verts": len(suit.data.vertices), "tris": sum(len(p.vertices) - 2 for p in suit.data.polygons),
          "slots": dict(Counter(new_idx)), "groups": len(suit.vertex_groups), "missing_bones": missing,
          "unweighted": unweighted, "fbx_mb": round(os.path.getsize(out) / 1e6, 2), "fbx": out}
