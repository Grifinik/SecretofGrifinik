# Elite villain guard, part 1: torso. Padded underlayer, heavy faceted chest / stomach / rib / back plates, a spine
# plate with a power pack, flared collar plates, tassets, belt. Short red light slits and dark vent slots.
exec(bpy.data.texts['elite_lib.py'].as_string(), globals())
elite_materials()
for n in [o.name for o in D.objects if o.name.startswith("ET_")]:
    remove(n)
UP = Vector((0.0, 0.0, 1.0))
left = []


def zs(pts):
    return [(u, zv(z)) for u, z in pts]


# ---------------------------------------------------------------- padded underlayer
car_f = soft_plate("ET_UnderFront", FR, sym([(0.0, 102.0), (46.0, 102.0), (54.0, 105.0), (58.0, 116.0), (58.0, 130.0),
                                             (55.0, 137.0), (44.0, 144.0), (30.0, 149.0), (16.0, 149.5), (10.0, 145.5),
                                             (0.0, 144.5)]), KU, KV, res=1.2, offset=2.6, thick=1.4, rnd=0.5, material=G)
car_b = soft_plate("ET_UnderBack", FR, sym([(0.0, 102.0), (46.0, 102.0), (54.0, 105.0), (60.0, 116.0), (60.0, 130.0),
                                            (56.0, 139.0), (44.0, 146.0), (28.0, 150.5), (12.0, 151.5), (0.0, 151.0)], du=180.0),
                   KU, KV, res=1.2, offset=2.6, thick=1.4, rnd=0.5, material=G)
left.append((soft_plate("ET_UnderSideL", FR, rrect(50.0, 132.0, zv(103.0), zv(131.0), 5.0, zv(95.0) - zv(92.0)), KU, KV,
                        res=1.2, offset=2.4, thick=1.2, rnd=0.4, material=G), "ET_UnderSideR"))

# ---------------------------------------------------------------- chest: one faceted plate (4 facets), slits and a vent
ZC = 138.0
chest = hard("ET_Chest", FR, sym([(0.0, 126.5), (28.0, 126.5), (42.0, 130.0), (51.0, 137.0), (50.0, 144.0), (40.0, 149.0),
                                  (22.0, 150.5), (12.0, 148.0), (0.0, 146.5)]), KU, KV, offset=4.6, thick=1.8, chamfer=0.45,
             material=A, offset_fn=lambda u, v: 0.55 * max(0.0, 1.0 - abs(u) / 52.0) + 0.75 * max(0.0, 1.0 - abs(v - zv(ZC)) / (zv(150.5) - zv(ZC))),
             creases=[((0.0, zv(126.5)), (0.0, zv(146.5))), ((-51.0, zv(ZC)), (51.0, zv(ZC)))])
for sx, sn in ((1.0, "L"), (-1.0, "R")):
    el_line(chest, FR, line_uv((sx * 15.0, zv(130.6)), (sx * 23.0, zv(131.4)), 4), f"ET_GlowChest{sn}")
    el_line(chest, FR, line_uv((sx * 44.0, zv(133.0)), (sx * 46.0, zv(137.0)), 3), f"ET_GlowChestSide{sn}", width=0.32)
slots(chest, FR, (141.6, 143.4, 145.2), 22.0, 32.0, "ET_VentL", width=0.8)

# stomach plate with a V bottom
stom = hard("ET_Stomach", FR, sym([(0.0, 110.5), (12.0, 112.5), (24.0, 117.5), (27.0, 126.0), (0.0, 126.0)]), KU, KV, offset=4.4,
            thick=1.6, chamfer=0.4, material=A, offset_fn=lambda u, v: 0.5 * max(0.0, 1.0 - abs(u) / 27.0),
            creases=[((0.0, zv(110.5)), (0.0, zv(126.0)))])
for sx, sn in ((1.0, "L"), (-1.0, "R")):
    el_line(stom, FR, line_uv((sx * 21.5, zv(119.5)), (sx * 22.5, zv(123.0)), 3), f"ET_GlowStom{sn}", width=0.34)

# rib plates and lower abdomen plates
rib = hard("ET_RibL", FR, zs([(31.0, 113.0), (50.0, 111.0), (58.0, 118.0), (57.0, 128.0), (46.0, 131.0), (31.0, 127.0)]), KU, KV,
           offset=4.0, thick=1.4, chamfer=0.4, material=A, offset_fn=roof(44.0, 14.0, hu=0.5),
           creases=[((44.0, zv(111.5)), (44.0, zv(130.5)))])
gl = el_line(rib, FR, line_uv((47.0, zv(116.0)), (52.0, zv(116.5)), 3), "ET_GlowRibL", width=0.32)
left += [(rib, "ET_RibR"), (gl, "ET_GlowRibR")]
left.append((hard("ET_AbL", FR, zs([(3.0, 103.5), (26.0, 103.5), (30.0, 106.5), (29.5, 114.0), (23.0, 114.5), (12.0, 110.6),
                                    (3.0, 108.8)]), KU, KV, offset=4.0, thick=1.3, chamfer=0.35, material=A,
                 offset_fn=roof(15.0, 16.0, hu=0.3)), "ET_AbR"))

# ---------------------------------------------------------------- back: two plates, spine plate, lower plate, power pack
bk = hard("ET_BackL", FR, zs([(176.0, 121.5), (142.0, 121.5), (134.0, 128.0), (136.0, 144.0), (150.0, 150.5), (176.0, 151.0)]), KU, KV,
          offset=4.5, thick=1.6, chamfer=0.4, material=A, offset_fn=roof(156.0, 22.0, hu=0.5),
          creases=[((156.0, zv(121.5)), (156.0, zv(150.8)))])
gl = el_line(bk, FR, line_uv((146.0, zv(125.5)), (151.0, zv(125.5)), 3), "ET_GlowBackL", width=0.34)
left += [(bk, "ET_BackR"), (gl, "ET_GlowBackR")]
spine = hard("ET_Spine", FR, zs([(176.0, 117.5), (184.0, 117.5), (184.0, 150.0), (180.0, 153.0), (176.0, 150.0)]), KU, KV,
             offset=5.0, thick=1.8, chamfer=0.35, material=A, offset_fn=roof(180.0, 4.0, hu=0.4),
             creases=[((180.0, zv(117.5)), (180.0, zv(153.0)))])
hard("ET_BackLow", FR, sym([(0.0, 104.0), (30.0, 104.0), (36.0, 107.5), (36.0, 116.0), (30.0, 118.0), (0.0, 118.0)], du=180.0),
     KU, KV, offset=4.2, thick=1.3, chamfer=0.35, material=A, offset_fn=roof(180.0, 36.0, hu=0.4),
     creases=[((180.0, zv(104.0)), (180.0, zv(118.0)))])
p, n = on_surface(spine, FR, 180.0, zv(134.0))
xa = Vector((1.0, 0.0, 0.0))
box_part("ET_Pack", p + n * 2.4, xa, n, (14.0, 16.0, 4.4), material=A, chamfer=0.7)
box_part("ET_PackPanel", p + n * 4.75, xa, n, (9.0, 11.0, 0.5), material=T, chamfer=0.2)
for sx, sn in ((1.0, "L"), (-1.0, "R")):
    box_part(f"ET_PackLight{sn}", p + n * 4.7 + xa * sx * 5.7, xa, n, (0.45, 6.0, 0.4), material=R, chamfer=0.08)

# ---------------------------------------------------------------- flared collar plates (front and back)
flare = lambda u, v: 1.6 * smoothstep(zv(147.0), zv(157.5), v)
left.append((hard("ET_CollarBL", FR, zs([(175.0, 151.6), (152.0, 150.4), (141.0, 152.6), (146.0, 157.6), (175.0, 158.6)]), KU, KV,
                  offset=4.6, thick=1.4, chamfer=0.35, material=A, offset_fn=flare), "ET_CollarBR"))

# ---------------------------------------------------------------- belt, buckle, tassets over the hips
belt = shell("ET_Belt", FR, 96, 3, lambda s, t: (lerp(-180.0, 180.0, s), zv(lerp(97.0, 103.0, t))), offset=3.3, thick=1.2,
             material=G, bevel=0.3, collection=GEAR, shade=40.0)
bm = bmesh.new()
bm.from_mesh(belt.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.08)
bm.to_mesh(belt.data)
bm.free()
smooth(belt, 40)
p, n = on_surface(belt, FR, 0.0, zv(100.0))
box_part("ET_Buckle", p + n * 0.6, xa, n, (7.6, 5.0, 1.3), material=A, chamfer=0.4)
box_part("ET_BuckleLight", p + n * 1.3, xa, n, (3.6, 0.5, 0.3), material=R, chamfer=0.08)
tas = hard("ET_TassetL", FR, zs([(62.0, 100.5), (110.0, 100.5), (114.0, 93.0), (104.0, 85.5), (68.0, 86.5), (60.0, 93.0)]), KU, KV,
           offset=4.7, thick=1.4, chamfer=0.4, material=A, offset_fn=roof(87.0, 26.0, hu=0.45),
           creases=[((87.0, zv(100.5)), (87.0, zv(86.0)))])
gl = el_line(tas, FR, line_uv((92.0, zv(95.0)), (100.0, zv(95.0)), 3), "ET_GlowTassetL", width=0.34)
left += [(tas, "ET_TassetR"), (gl, "ET_GlowTassetR")]
for nm, u, w, h, d in (("ET_BeltPouchL", 128.0, 7.0, 8.5, 3.4), ("ET_BeltPouchR", -128.0, 7.0, 8.5, 3.4)):
    p, n = on_surface(belt, FR, u, zv(100.0))
    pouch(nm, p - UP * 2.0, n, UP, w, h, d, flap=2.6, material=G)

for o, rn in left:
    if o is not None:
        mirror_copy(o, rn)
swap_mats(("ET_",))
et = [o for o in D.objects if o.name.startswith("ET_")]
result = {"n": len(et), "tris": sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in et),
          "empty": [o.name for o in et if len(o.data.vertices) == 0]}
