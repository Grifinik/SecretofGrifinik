# Player + squad extras on top of the guard parts: small cyan lights (helmet side, chest), a flip-up NVG on the mount.
exec(bpy.data.texts['squad_lib.py'].as_string(), globals())
squad_materials()
for n in [o.name for o in D.objects if o.name.startswith(("Helmet_Light", "Helmet_NVG", "Gear_ChestLight", "Gear_ChestScreen"))]:
    remove(n)
hel = D.objects["Helmet_Shell"]
hbvh = bvh_of(hel)
HC = Vector((0.0, -1.2, 170.0))


def on_helmet(az, el):
    d = sph(az, el)
    hit, nrm, _i, _dd = hbvh.ray_cast(HC + d * 40.0, -d, 40.0)
    return hit, d


# helmet side light (left), like the ref
p, d = on_helmet(72.0, 24.0)
up = Vector((0.0, 0.0, 1.0))
xa = up.cross(d).normalized()
box_part("Helmet_LightHousing", p + d * 0.9, xa, d, (3.0, 2.6, 1.8), material="M_Squad_Hard", chamfer=0.35)
box_part("Helmet_LightLens", p + d * 1.85, xa, d, (1.6, 1.3, 0.3), material="M_Squad_Light", chamfer=0.08)
# flip-up night vision on the front mount
mount = D.objects["Helmet_Mount"]
mc = sum((mount.matrix_world @ v.co for v in mount.data.vertices), Vector()) / len(mount.data.vertices)
p, d = on_helmet(0.0, 36.0)
fwd = Vector((0.0, -1.0, 0.0))
nv = mc + d * 1.4 + fwd * 1.2
box_part("Helmet_NVGBridge", nv, Vector((1.0, 0.0, 0.0)), d, (6.0, 2.6, 1.6), material="M_Squad_Hard", chamfer=0.4)
for sx, sn in ((1.0, "L"), (-1.0, "R")):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=1.3, radius2=1.15, depth=3.6)
    axis = (fwd + d * 0.35).normalized()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(nv + Vector((sx * 1.9, 0.0, 0.0)) + axis * 2.2) @ axis.to_track_quat('Z', 'Y').to_matrix().to_4x4(),
                        verts=bm.verts)
    o = new_obj(f"Helmet_NVG{sn}", bm, GEAR, ["M_Squad_Hard"])
    add_mod(o, 'BEVEL', width=0.12, segments=1, limit_method='ANGLE')
    apply_mods(o)
    smooth(o, 40)
# small cyan screen on the upper chest
vest = D.objects["Gear_VestFront"]
TA, TB = Vector((0.0, -2.5, 92.0)), Vector((0.0, 0.5, 158.0))
FR = frame(TA, TB)
p, n = on_surface(vest, FR, -24.0, (141.0 - 92.0) / 66.0)
box_part("Gear_ChestScreen", p + n * 0.5, Vector((1.0, 0.0, 0.0)), n, (4.2, 2.8, 0.9), material="M_Squad_Hard", chamfer=0.25)
box_part("Gear_ChestLight", p + n * 1.0, Vector((1.0, 0.0, 0.0)), n, (3.0, 1.7, 0.25), material="M_Squad_Light", chamfer=0.06)
result = {"ok": [o.name for o in D.objects if o.name.startswith(("Helmet_Light", "Helmet_NVG", "Gear_Chest"))]}
