exec(bpy.data.texts['grif_lib.py'].as_string(), globals())
from mathutils.kdtree import KDTree
import os

ARM = D.objects["root"]
BODY = D.objects["Manny_Body"]
if "Export" not in D.collections:
    c = D.collections.new("Export")
    D.collections["Grifinik"].children.link(c)
lc = C.view_layer.layer_collection.children["Grifinik"].children["Export"]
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

RIGID = {"Helmet": "head"}
BODY_GROUPS = [g.name for g in BODY.vertex_groups]


def skin_weights(p, k=6):
    acc = {}
    tot = 0.0
    for co, idx, dist in kd.find_n(p, k):
        w = 1.0 / max(dist, 0.05) ** 2
        tot += w
        for b, x in bweights[idx].items():
            acc[b] = acc.get(b, 0.0) + x * w
    acc = {b: x / tot for b, x in acc.items()}
    top = sorted(acc.items(), key=lambda kv: -kv[1])[:4]
    s = sum(x for _b, x in top)
    return {b: x / s for b, x in top}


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


parts = []
for o in list(coll("Armor").objects) + list(coll("Glow").objects):
    if o.type != 'MESH':
        continue
    me = o.data.copy()
    me.transform(o.matrix_world)
    n = D.objects.new("X_" + o.name, me)
    coll("Export").objects.link(n)
    box_uv(me)
    rigid = next((b for pre, b in RIGID.items() if o.name.startswith(pre)), None)
    for nm in BODY_GROUPS:
        n.vertex_groups.new(name=nm)
    gi = {nm: i for i, nm in enumerate(BODY_GROUPS)}
    bm = bmesh.new()
    bm.from_mesh(me)
    dl = bm.verts.layers.deform.verify()
    if rigid or o.name.startswith("Glow_Orb"):
        if not rigid:
            c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
            rigid = max(skin_weights(c).items(), key=lambda kv: kv[1])[0]
        if rigid not in gi:
            n.vertex_groups.new(name=rigid)
            gi[rigid] = len(n.vertex_groups) - 1
        for v in bm.verts:
            v[dl][gi[rigid]] = 1.0
    else:
        for v in bm.verts:
            for b, x in skin_weights(v.co).items():
                v[dl][gi[b]] = x
    bm.to_mesh(me)
    bm.free()
    parts.append(n)

suit_me = BODY.data.copy()
suit_me.transform(BODY.matrix_world)
suit = D.objects.new("SKM_Grifinik", suit_me)
coll("Export").objects.link(suit)
for g in BODY.vertex_groups:
    suit.vertex_groups.new(name=g.name)
suit_me.materials.clear()
suit_me.materials.append(mat("M_Grif_Suit"))
uvname = suit_me.uv_layers[0].name if suit_me.uv_layers else "UVMap"
for p in parts:
    if p.data.uv_layers:
        p.data.uv_layers[0].name = uvname

with C.temp_override(active_object=suit, selected_editable_objects=[suit] + parts, selected_objects=[suit] + parts):
    bpy.ops.object.join()
suit = D.objects["SKM_Grifinik"]
order = ["M_Grif_Suit", "M_Grif_Armor", "M_Grif_ArmorEdge", "M_Grif_GlowMood", "M_Grif_GlowOrange"]
present = [(m.name if m else "M_Grif_Armor") for m in suit.data.materials]
remap = {i: order.index(nm) for i, nm in enumerate(present)}
new_idx = [remap[p.material_index] for p in suit.data.polygons]
suit.data.materials.clear()
for nm in order:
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
tris = sum(len(p.vertices) - 2 for p in suit.data.polygons)
from collections import Counter
result = {"idx": dict(Counter(new_idx)), "verts": len(suit.data.vertices), "tris": tris, "groups": len(suit.vertex_groups), "missing_bones": missing,
          "mats": [m.name for m in suit.data.materials], "uv": [u.name for u in suit.data.uv_layers]}
