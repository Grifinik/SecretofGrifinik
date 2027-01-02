"""Puts the look of Mission 3's city into the open level: city_dress.py says what stands where, import_city_art.py made the pieces.

build_city.py calls it. Without the art in /Game/Art/City the level stays gray. What the monster's code (GrifinikHunter.cpp) needs to know:
an actor tagged "Dress" loses its pieces where the monster breaks a hole; parts tagged "Thrown" (cars, lamps, benches) are flung aside
whole; boxes of an actor with the tags "Breaks" and "Unseen" only stand there so that you bump into such a thing, and go with it.
"""

import importlib
import math

import unreal

import build_offshore as B
import city_dress
import env_art
import import_city_art as A
from bo_lib import err, log, CUBE

EAL = unreal.EditorAssetLibrary
ENV_PROPS = "/Game/Art/Env/Props"
# group -> from how far away (cm) you don't see it any more (0: always), whether it throws a shadow, whether the monster flings it aside whole
GROUPS = {"Fronts": (0, True, False), "Signs": (22000, True, False), "Tiled": (0, True, False), "Roofs": (26000, True, False), "Windows": (9000, True, False),
          "Ceilings": (7000, False, False), "Floors": (8000, False, False), "Rooms": (5500, True, True), "Grass": (4500, False, False), "Litter": (4500, False, False),
          "Lines": (12000, False, False), "Kerbs": (12000, False, False), "Street": (14000, True, True), "Heaps": (20000, True, False), "Wires": (16000, False, True),
          "Poles": (26000, True, True), "Trees": (30000, True, True), "Cars": (30000, True, True)}
CELL = 12000.0          # one component per piece in each square of 120 m: what is behind you costs nothing


def ready():
    return EAL.does_asset_exist(f"{A.MESH}/SM_City_Cube") and EAL.does_asset_exist(A.surface("CityBrick"))


def plan(city_plan):
    """The plan of the look. Also makes the ruins as high as whole floors, so call it before the gray boxes are placed."""
    return importlib.reload(city_dress).make(city_plan)


_found = {}


def asset(path):
    if path not in _found:
        _found[path] = unreal.load_asset(path) if EAL.does_asset_exist(path) else None
        if _found[path] is None:
            err(f"the city's art misses {path}")
    return _found[path]


def component(actor, mesh, cull, shadow, tags=(), profile="NoCollision", numbers=0):
    c = env_art.add_component(actor, unreal.InstancedStaticMeshComponent.static_class())
    c.set_static_mesh(mesh)
    c.set_collision_profile_name(profile)
    c.set_editor_property("num_custom_data_floats", numbers)
    if cull:
        c.set_cull_distances(int(cull * 0.85), int(cull))
    if not shadow:
        c.set_cast_shadow(False)
    if profile == "NoCollision":                 # (the boxes carry the light that Lumen throws back; 90,000 pieces would only cost)
        B.setp(c, affect_distance_field_lighting=False)
        c.set_editor_property("generate_overlap_events", False)
    if tags:
        c.set_editor_property("component_tags", list(tags))
    return c


def single(actor, mesh, transform):
    """One plain part. For the models of other missions: their materials are not made for instances, in the finished game they would be gray."""
    c = env_art.add_component(actor, unreal.StaticMeshComponent.static_class())
    c.set_static_mesh(mesh)
    c.set_collision_profile_name("NoCollision")
    c.set_editor_property("generate_overlap_events", False)
    c.set_world_transform(transform, False, True)
    return c


def paint_walls(c, sm, wall):
    """The slots called W get the surface of this house. (A flat strip has only one slot, W_CityGround: it gets it too, or rugs and stone borders look like earth.)"""
    slots = sm.get_editor_property("static_materials")
    for k, s in enumerate(slots):
        slot = str(s.get_editor_property("material_slot_name")).split(".")[0]
        if slot == "W" or len(slots) == 1 and slot.startswith("W_"):
            c.set_material(k, asset(A.surface(wall)))


def fill(c, rows, what):
    """rows: [(transform, numbers)]"""
    c.add_instances([r[0] for r in rows], False, True)
    if c.get_instance_count() != len(rows):
        err(f"{what}: {c.get_instance_count()} of {len(rows)} pieces")
        return
    last = (len(rows) - 1, len(rows[-1][1]) - 1)
    for i, (_t, numbers) in enumerate(rows):
        for k, v in enumerate(numbers):
            c.set_custom_data_value(i, k, float(v), (i, k) == last)


def boxes(D, all_boxes, tags, culls):
    """The gray boxes: what you still see gets the surface of a wall, floor or road, what a mesh stands for only stays as something you bump into."""
    groups, rest = {}, []
    for b in all_boxes:
        n = b["name"]
        if n in D["drop"]:
            continue
        if n in D["hide"]:
            groups.setdefault((b["folder"], b["kind"], None), []).append((b, ()))
        elif n in D["boxes"]:
            tile, tint = D["boxes"][n]
            groups.setdefault((b["folder"], b["kind"], tile), []).append((b, tint))
        else:
            rest.append(b)
    cube = asset(CUBE)
    for (folder, kind, tile), some in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2] or "")):
        a = B.spawn(unreal.Actor, (0, 0, 0), 0.0, f"{folder.split('/')[-1]}_{kind}_{(tile or 'Unseen').replace('@', '_')}", folder)
        tags(a, folder, kind, tile is None)
        c = component(a, cube, culls.get(kind, 0) if tile else 0, tile is not None, (), "BlockAll", 3 if tile else 0)
        if tile:
            c.set_material(0, asset(A.surface(tile)))
        else:
            c.set_visibility(False)
        fill(c, [(env_art.transform(b["c"], (b["roll"], b["pitch"], b["yaw"]), [v / 100.0 for v in b["s"]]), t) for b, t in some], f"{folder} {kind}")
    log(f"{sum(map(len, groups.values()))} boxes with a surface or unseen, {len(rest)} still gray, {len(D['drop'])} left out")
    return rest


def pavements(D):
    a = B.spawn(unreal.Actor, (0, 0, 0), 0.0, "Pavements", "City/Ground")
    c = component(a, asset(CUBE), 0, True, (), "BlockAll", 3)
    c.set_material(0, asset(A.surface("CityPavement")))
    h = city_dress.PAVE_H
    fill(c, [(env_art.transform(((x0 + x1) / 2, (y0 + y1) / 2, h / 2 - 10), (0, 0, 0), ((x1 - x0) / 100, (y1 - y0) / 100, (h + 20) / 100)), (1, 1, 1)) for x0, y0, x1, y1 in D["solid"]], "pavements")


def posts(D):
    """Unseen boxes for the solid things that are new: cars at the kerb, lamps, benches, cupboards."""
    a = B.spawn(unreal.Actor, (0, 0, 0), 0.0, "Street_Unseen", "City/Dress")
    a.set_editor_property("tags", ["Breaks", "Unseen"])
    c = component(a, asset(CUBE), 0, False, (), "BlockAll")
    c.set_visibility(False)
    fill(c, [(env_art.transform((x, y, z), (0, 0, yaw), (w / 100, d / 100, h / 100)), ()) for x, y, z, w, d, h, yaw in D["posts"]], "unseen boxes")


def helicopter(row):
    """The one you came with: its parts as in BP_OffshoreHeli, standing still."""
    x, y, z, yaw = row[:4]
    a = B.spawn(unreal.Actor, (0, 0, 0), 0.0, "Helicopter_Look", "City/Dress")
    for part, at, turn in (("Body", (0, 0, 0), 0), ("Door", (0, 0, 0), 0), ("MainRotor", (0, 0, 320), 17), ("TailRotor", None, 0)):
        mesh = asset(f"/Game/Vehicles/Helicopter/SM_Heli_{part}")
        if mesh is None or at is None:
            continue
        m = math.radians(yaw)
        single(a, mesh, env_art.transform((x + at[0] * math.cos(m) - at[1] * math.sin(m), y + at[0] * math.sin(m) + at[1] * math.cos(m), z + at[2]), (0, 0, yaw + turn), (1, 1, 1)))


def dress(D):
    """Everything else. One actor per group and square, one component per piece and wall surface."""
    cells = {}
    for (mesh, wall, group), rows in D["items"].items():
        if mesh == "Heli":
            helicopter(rows[0])
            continue
        for r in rows:
            cells.setdefault((group, int(r[0] // CELL), int(r[1] // CELL)), {}).setdefault((mesh, wall), []).append(r)
    parts = pieces = 0
    for (group, i, j), some in sorted(cells.items()):
        cull, shadow, thrown = GROUPS[group]
        a = B.spawn(unreal.Actor, (0, 0, 0), 0.0, f"Dress_{group}_{i}_{j}", f"City/Dress/{group}")
        a.set_editor_property("tags", ["Dress"])
        for (mesh, wall), rows in sorted(some.items()):
            own = not mesh.startswith("Env:")
            sm = asset(f"{A.MESH}/SM_City_{mesh}" if own else f"{ENV_PROPS}/SM_Env_{mesh[4:]}")
            if sm is None:
                continue
            c = component(a, sm, cull, shadow, ("Thrown",) if thrown else (), "NoCollision", 7 if own else 0)
            if own and wall:
                paint_walls(c, sm, wall)
            fill(c, [(env_art.transform(r[:3], (r[5], r[4], r[3]), r[6:9]), (*r[9:12], r[12], *r[13:16]) if own else ()) for r in rows], f"{group} {mesh}")
            parts += 1
            pieces += len(rows)
    log(f"the city's look: {pieces} pieces in {parts} parts, {len(cells)} actors")


def fires(D):
    """Burning cars, and tall smoke behind the houses (GrifinikFire.cpp)."""
    if not hasattr(unreal, "GrifinikFire"):
        err("no fires: compile the game's C++ code first (GrifinikFire)")
        return
    card, sound = asset(f"{A.MESH}/SM_City_Card"), "/Game/Breakout/Audio/S_Fire"
    for i, (x, y, z, k) in enumerate([(*f[:3], f[3]) for f in D["fires"]] + [(x, y, 0.0, k) for x, y, k in D["smokes"]]):
        smoke = i >= len(D["fires"])
        a = B.spawn(unreal.GrifinikFire, (x, y, z), 0.0, f"Smoke_{i - len(D['fires']) + 1}" if smoke else f"Fire_{i + 1}", "City/Fires")
        c = a.get_editor_property("card")
        c.set_static_mesh(card)
        c.set_material(0, asset(f"{A.E.MAT}/MI_City{'Smoke' if smoke else 'Fire'}"))
        c.set_relative_scale3d(unreal.Vector(16.0 * k, 1.0, 36.0 * k) if smoke else unreal.Vector(4.6 * k, 1.0, 6.9 * k))
        c.set_default_custom_primitive_data_float(0, (i * 0.37) % 1.0)
        c.set_editor_property("translucency_sort_priority", -1 if smoke else 0)
        if smoke:
            a.set_editor_property("brightness", 0.0)
            a.get_editor_property("glow").set_visibility(False)
            a.get_editor_property("crackle").set_auto_activate(False)
        elif EAL.does_asset_exist(sound):
            a.get_editor_property("crackle").set_editor_property("sound", unreal.load_asset(sound))
        else:
            err("no S_Fire: run build_fx")
    log(f"{len(D['fires'])} fires, {len(D['smokes'])} columns of smoke")


def barrier_look(name, D):
    """What you see in a street that closes after the school: its own actor, hidden until BP_CityBarrier shows it."""
    a = B.spawn(unreal.Actor, (0, 0, 0), 0.0, f"{name}_Look", "City/Closed")
    groups = {}
    for mesh, wall, x, y, z, yaw, pitch, roll, scale in D["later"][name]:
        groups.setdefault((mesh, wall), []).append((env_art.transform((x, y, z), (roll, pitch, yaw), scale), () if "/" in mesh else (1, 1, 1, 0, .42, .44, .36)))
    for (mesh, wall), rows in sorted(groups.items()):
        own = "/" not in mesh
        sm = asset(f"{A.MESH}/SM_City_{mesh}" if own else mesh)
        if sm is None:
            continue
        if not own:
            for t, _numbers in rows:
                single(a, sm, t)
            continue
        c = component(a, sm, 0, True, (), "NoCollision", 7)
        if wall:
            paint_walls(c, sm, wall)
        fill(c, rows, f"{name} {mesh}")
    a.set_actor_hidden_in_game(True)
    return a
