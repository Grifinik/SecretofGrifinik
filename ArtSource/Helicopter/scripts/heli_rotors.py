
# Rotors v2: main rotor (4 blades, radius 650, swept and drooped tips, elastomeric hub with a bifilar absorber on top)
# and tail rotor (4 blades, radius 85) as separate meshes with their pivot on the rotation axis, so Unreal can spin
# them (BP_OffshoreHeli: Rotor at (0, 0, 320) yaws, TailRotor at (-880, 22, 330) pitches). The main hub sits 35 cm
# above the pivot (spinning about the vertical axis keeps it in place). The export moves each rotor to the origin.
exec(bpy.data.texts['heli_lib.py'].as_string(), globals())
heli_materials()
for n in ("Heli_MainRotor", "Heli_TailRotor"):
    remove(n)
MAIN_HUB = Vector((0.0, 0.0, 320.0))
TAIL_HUB = Vector((-880.0, -22.0, 330.0))
ZH = 35.0


def naca(n=12, t=0.11):
    xs = [(1.0 - math.cos(math.pi * i / n)) / 2.0 for i in range(n + 1)]
    yt = [5.0 * t * (0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1036 * x ** 4) for x in xs]
    top = [(x, y) for x, y in zip(xs, yt)]
    bot = [(x, -y) for x, y in zip(xs, yt)][1:-1]
    return top + list(reversed(bot))


AF = naca()


def blade_bm(bm, u, c, w, stations, base=None):
    # stations: (r, chord, pitch_deg, thick_scale, sweep[, droop]); base: offset of the whole blade
    base = base if base is not None else Vector((0, 0, 0))
    rings = []
    for stt in stations:
        r, chord, pitch, ts, sweep = stt[:5]
        dz = stt[5] if len(stt) > 5 else 0.0
        pa = math.radians(pitch)
        cc = c * math.cos(pa) + w * math.sin(pa)
        ww = w * math.cos(pa) - c * math.sin(pa)
        ring = []
        for x, y in AF:
            p = base + u * r + w * dz + cc * ((0.25 - x) * chord - sweep) + ww * (y * chord * ts)
            ring.append(bm.verts.new(p))
        rings.append(ring)
    n = len(AF)
    faces = []
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            faces.append(bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])))
    faces.append(bm.faces.new(list(reversed(rings[0]))))
    faces.append(bm.faces.new(rings[-1]))
    return rings, faces


# ---------------------------------------------------------------- main rotor (local coords, pivot at 0, hub at ZH)
bm = bmesh.new()
W = Vector((0.0, 0.0, 1.0))
H = Vector((0.0, 0.0, ZH))
tip_faces, metal_faces = set(), set()
for i in range(4):
    th = math.radians(45.0 + 90.0 * i)
    u = Vector((math.cos(th), math.sin(th), 0.0))
    c = Vector((math.sin(th), -math.cos(th), 0.0))
    R = Matrix.Rotation(th, 3, 'Z')
    st = [(74.0, 30.0, 8.0, 2.2, 0.0), (90.0, 40.0, 8.0, 1.4, 0.0), (112.0, 46.0, 7.6, 1.0, 0.0)]
    for r in range(160, 611, 50):
        t = (r - 112.0) / (610.0 - 112.0)
        st.append((float(r), 46.0, 7.6 - 9.4 * t, 1.0, 0.0))
    rings, faces = blade_bm(bm, u, c, W, st, H)
    st2 = [(610.0, 46.0, -1.8, 1.0, 0.0, 0.0), (622.0, 45.0, -1.9, 0.96, 4.0, -0.8), (634.0, 42.0, -2.0, 0.9, 10.0, -2.2),
           (644.0, 36.0, -2.0, 0.82, 17.0, -4.0), (650.0, 26.0, -2.0, 0.7, 23.0, -5.5)]
    rings2, faces2 = blade_bm(bm, u, c, W, st2, H)
    tip_faces.update(faces2)
    # arm, elastomeric bearing, cuff, pitch horn and pitch link down to the rotating swashplate
    before = set(bm.faces)
    box_bm(bm, H + u * 34.0, (36.0, 20.0, 12.0), R)
    cyl_bm(bm, H + u * 40.0, H + u * 56.0, 10.0, seg=16)
    box_bm(bm, H + u * 66.0, (22.0, 28.0, 9.0), R)
    for k in (-1.0, 1.0):
        cyl_bm(bm, H + u * 60.0 + c * (k * 10.0) + W * 5.0, H + u * 60.0 + c * (k * 10.0) - W * 5.0, 2.2, seg=8)
    box_bm(bm, H + u * 46.0 + c * 15.0 - W * 7.0, (12.0, 10.0, 4.0), R)
    cyl_bm(bm, H + u * 46.0 + c * 19.0 - W * 8.0, u * 24.0 + c * 19.0 + W * 1.0, 1.5, seg=8)
    # droop stop and damper
    cyl_bm(bm, H + u * 22.0 - c * 14.0 - W * 2.0, H + u * 60.0 - c * 16.0 - W * 2.0, 3.0, seg=10)
    metal_faces.update(set(bm.faces) - before)
for f in bm.faces:
    f.material_index = 1
for f in tip_faces:
    f.material_index = 2
for f in metal_faces:
    f.material_index = 0
before = set(bm.faces)
cyl_bm(bm, (0, 0, -6.0), (0, 0, ZH - 4.0), 11.0, seg=24)                      # rotating mast
cyl_bm(bm, (0, 0, ZH - 6.0), (0, 0, ZH + 6.0), 30.0, seg=32)                  # hub plates
cyl_bm(bm, (0, 0, ZH + 6.0), (0, 0, ZH + 10.0), 22.0, 18.0, seg=32)
cyl_bm(bm, (0, 0, -5.0), (0, 0, 0.0), 25.0, seg=32)                           # rotating swashplate ring
cyl_bm(bm, (0, 0, ZH + 10.0), (0, 0, ZH + 24.0), 8.0, seg=20)                 # bifilar post
for i in range(4):
    th = math.radians(90.0 * i)
    u = Vector((math.cos(th), math.sin(th), 0.0))
    box_bm(bm, Vector((0, 0, ZH + 20.0)) + u * 14.0, (28.0, 6.0, 5.0), Matrix.Rotation(th, 3, 'Z'))
    cyl_bm(bm, Vector((0, 0, ZH + 14.0)) + u * 28.0, Vector((0, 0, ZH + 26.0)) + u * 28.0, 6.5, seg=16)
for f in set(bm.faces) - before:
    f.material_index = 0
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
mr = new_obj("Heli_MainRotor", bm, "Rotors", ["M_Heli_Metal", "M_Heli_Dark", "M_Heli_Tip"], shade=40)
mr.location = MAIN_HUB
# ---------------------------------------------------------------- tail rotor (disc in the XZ plane, axis along Y)
bm = bmesh.new()
Yax = Vector((0.0, -1.0, 0.0))
tip_faces = set()
for i in range(4):
    th = math.radians(45.0 + 90.0 * i)
    u = Vector((math.cos(th), 0.0, math.sin(th)))
    c = Vector((-math.sin(th), 0.0, math.cos(th)))
    st = [(12.0, 10.0, 8.0, 2.0, 0.0), (20.0, 15.0, 8.0, 1.0, 0.0), (55.0, 15.0, 5.0, 1.0, 0.0), (76.0, 15.0, 3.0, 1.0, 0.0)]
    blade_bm(bm, u, c, Yax, st, Vector((0, -2.0, 0)))
    st2 = [(76.0, 15.0, 3.0, 1.0, 0.0), (82.0, 14.0, 3.0, 0.9, 1.5), (85.0, 11.0, 3.0, 0.8, 3.0)]
    rings2, faces2 = blade_bm(bm, u, c, Yax, st2, Vector((0, -2.0, 0)))
    tip_faces.update(faces2)
for f in bm.faces:
    f.material_index = 1
for f in tip_faces:
    f.material_index = 2
before = set(bm.faces)
cyl_bm(bm, (0, 3.0, 0), (0, -7.0, 0), 9.0, seg=20)
cyl_bm(bm, (0, -7.0, 0), (0, -11.0, 0), 7.0, 3.0, seg=20)
for i in range(4):
    th = math.radians(45.0 + 90.0 * i)
    u = Vector((math.cos(th), 0.0, math.sin(th)))
    cyl_bm(bm, u * 6.0 + Vector((0, -2.0, 0)), u * 16.0 + Vector((0, -2.0, 0)), 4.0, seg=10)
for f in set(bm.faces) - before:
    f.material_index = 0
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
tr = new_obj("Heli_TailRotor", bm, "Rotors", ["M_Heli_Metal", "M_Heli_Dark", "M_Heli_Tip"], shade=40)
tr.location = TAIL_HUB
result = {"main_tris": sum(len(p.vertices) - 2 for p in mr.data.polygons),
          "tail_tris": sum(len(p.vertices) - 2 for p in tr.data.polygons)}
