"""Puts the imported level art (import_env.py) onto a finished gray box level: call dress() after every actor is there
and before the level is saved. What goes where: ArtSource/Env/placement.json (see ArtSource/Env/IMPORT.md).

The boxes stay what they are for the game: same actor, place, size, collision box, movement and hidden state. Only
their look changes: a prop's mesh (made for a 100 cm cube, so the actor's scale fits), or a tiling texture. Pieces the
gray box does not have (pipes, lamps, frames, papers, blood...) come as instanced meshes without collision.
Art that has not been imported is skipped, so the scripts still work without it (gray box).
"""

import json
import os
import zlib

import unreal

import bo_lib as L
from bo_lib import err, log, vec

ROOT = "/Game/Art/Env"
MAT, PROPS, ITEMS = f"{ROOT}/Materials", f"{ROOT}/Props", f"{ROOT}/Items"
PLACEMENT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ArtSource", "Env", "placement.json")
BASIC = ("Cube", "Cylinder", "Sphere", "Cone")
# from how far away the extra pieces are drawn, cm (group -> distance; "" = the rest; 0 = always)
CULL = {"breakout": {"WallBits": 3500, "Clutter": 2500, "Rooms": 4500, "decals": 3000, "": 7000},
        "offshore": {"Clutter": 3000, "": 0}, "city": {"": 0}}
NO_SHADOW = ("LampsGlow", "AlarmLampsGlow", "Clutter", "WallBits", "decals")
DOOR_TINTS = {"MI_SecurityDoor": (0.62, 0.72, 0.85), "MI_ExitDoor": (0.6, 0.9, 0.66), "MI_Red": (0.85, 0.36, 0.32)}

_assets = {}


def asset(path):
    if path not in _assets:
        _assets[path] = unreal.load_asset(path) if L.EAL.does_asset_exist(path) else None
    return _assets[path]


def art_mesh(m):
    """The mesh of a name in placement.json: SM_City_<piece of Mission 3's city>, SM_<item> as it is, everything else is SM_Env_<name>."""
    if m.startswith("SM_City_"):
        return asset(f"/Game/Art/City/Meshes/{m}")          # (import_city_art.py)
    return asset(f"{ITEMS}/{m}" if m.startswith("SM_") else f"{PROPS}/SM_Env_{m}")


def tinted(name, rgb):
    """The material instance `name` with a tint (made once, next to it)."""
    base = asset(f"{MAT}/{name}")
    if base is None or not rgb or tuple(rgb) == (1, 1, 1):
        return base
    new = f"{name}_{zlib.crc32(repr([round(float(c), 3) for c in rgb]).encode()) & 0xffffff:06x}"
    path = f"{MAT}/{new}"
    if asset(path) is None:
        mi = L.asset_tools().create_asset(new, MAT, unreal.MaterialInstanceConstant,
                                          unreal.MaterialInstanceConstantFactoryNew())
        MEL = unreal.MaterialEditingLibrary
        MEL.set_material_instance_parent(mi, base)
        MEL.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(*[float(c) for c in rgb], 1.0))
        MEL.update_material_instance(mi)
        L.EAL.save_loaded_asset(mi, only_if_is_dirty=False)
        _assets[path] = mi
    return _assets[path]


def wear(comp, sm, tint=None):
    """Gives a mesh component the prop's mesh and the prop's own materials. Returns the component to go on with: when a
    property changes, Unreal makes the components of a placed Blueprint actor new, and changes to the old one are lost."""
    comp.set_static_mesh(sm)
    a, name = comp.get_owner(), comp.get_name()   # (no owner: the component of the Blueprint itself, it stays)
    comp.set_editor_property("override_materials", [])
    if a:
        comp = next(c for c in a.get_components_by_class(unreal.StaticMeshComponent) if c.get_name() == name)
    if tint:
        for i, s in enumerate(sm.get_editor_property("static_materials")):
            mi = s.get_editor_property("material_interface")
            if mi and mi.get_name().startswith("MI_Env_"):
                comp.set_material(i, tinted(mi.get_name(), tint))
    return comp


def item_look(comp, m, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """Shows a weapon or small item (real size) on a mesh component, placed as ArtSource/Items/props.json says (rot:
    roll, pitch, yaw). False: not imported, the component keeps its gray box."""
    sm = art_mesh(m)
    if sm is None:
        return False
    comp = wear(comp, sm)
    r = unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2])
    if comp.get_owner():   # placed in a level: the functions keep the component, setting properties makes it new
        comp.set_relative_location_and_rotation(vec(*loc), r, False, True)
        comp.set_relative_scale3d(vec(scale, scale, scale))
    else:
        L.set_props(comp, relative_location=vec(*loc), relative_scale3d=vec(scale, scale, scale), relative_rotation=r)
    return True


def door_look(comp, material):
    """The door panel of BP_Door, in the colour its gray box material stands for. False: no art, paint the box."""
    sm = art_mesh("DoorPanel")
    if sm is None:
        return False
    wear(comp, sm, DOOR_TINTS.get(material.get_name() if material else ""))
    return True


# ------------------------------------------------------------------------------------------ instanced extras
def add_component(actor, cls):
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    root = sub.k2_gather_subobject_data_for_instance(actor)[0]
    h, why = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=cls,
                                                                blueprint_context=None))
    comp = lib.get_object(lib.get_data(h))
    if comp is None:
        raise RuntimeError(f"no component: {why}")
    return comp


def instances(label, folder, sm, transforms, cull=0.0, shadow=True, hidden=False, solid=False):
    """solid: invisible boxes that only block (for furniture that has no gameplay box of its own)"""
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    a = eas.spawn_actor_from_class(unreal.Actor, vec(0, 0, 0))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    c = add_component(a, unreal.HierarchicalInstancedStaticMeshComponent.static_class())
    c.set_static_mesh(sm)
    c.set_collision_profile_name("BlockAll" if solid else "NoCollision")
    if solid:
        c.set_visibility(False)
    L.set_props(c, cast_shadow=bool(shadow), can_ever_affect_navigation=False)
    if not shadow:
        L.set_props(c, affect_distance_field_lighting=False)
    if cull:
        c.set_cull_distances(int(cull * 0.8), int(cull))
    c.add_instances(transforms, False, True)
    if c.get_instance_count() != len(transforms):
        err(f"{label}: {c.get_instance_count()} of {len(transforms)} instances")
    if hidden:
        a.set_actor_hidden_in_game(True)
    return a


def transform(loc, rot, scale):
    """rot: roll, pitch, yaw"""
    return unreal.Transform(vec(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]), vec(*scale))


def decal_transform(d):
    """SM_DecalQuad stands upright and is seen from +Y; a decal lies 0.4 cm above its floor, wall or ceiling."""
    x, y, z = d["loc"]
    off, yaw = 0.4, d["yaw"]
    w, h = d["size"]
    if d["face"] == "floor":
        return transform((x, y, z + off), (-90.0, 0.0, yaw), (w / 100.0, 1.0, h / 100.0))
    if d["face"] == "ceiling":
        return transform((x, y, z - off), (90.0, 0.0, yaw), (w / 100.0, 1.0, h / 100.0))
    n = unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw + 90.0).get_forward_vector()    # away from the wall
    return transform((x + n.x * off, y + n.y * off, z), (0.0, 0.0, yaw), (w / 100.0, 1.0, h / 100.0))


# ------------------------------------------------------------------------------------------ the whole level
def dress(level, director=None):
    """level: breakout, offshore or city. director: gets the lamps that go off and on with the alarm."""
    if asset(f"{MAT}/M_EnvProp") is None:
        log("no level art imported (run import_env): gray box")
        return
    with open(PLACEMENT, encoding="utf-8") as f:
        P = json.load(f)[level]
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    boxes, hide, by_label, tiles = P["boxes"], set(P["hide"]), P["tile_by_label"], P["tiles"]
    special = P.get("materials", {})      # label -> a material of its own (the sea behind the hall's window)
    n = {"props": 0, "tiles": 0, "hidden": 0, "plain": 0}
    missing, seen = set(), set()
    quad = asset(f"{PROPS}/SM_DecalQuad")
    for a in eas.get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        label, c = a.get_actor_label(), a.static_mesh_component
        sm = c.get_editor_property("static_mesh")
        if sm is None or sm.get_name() not in BASIC:
            continue
        d = P["actor_decals"].get(label)
        if d:       # blood: a flat decal on the same actor, the game shows it and moves it under the body
            seen.add(label)
            mi, w = asset(f"{MAT}/MI_Decal_{d['t']}"), [v / 100.0 for v in d["size"]]
            if quad is None or mi is None:
                missing.add("decal " + d["t"])
                continue
            c.set_static_mesh(quad)
            c.set_material(0, mi)
            L.set_props(c, cast_shadow=False)
            a.set_actor_rotation(unreal.Rotator(roll=-90.0, pitch=0.0, yaw=float(d["yaw"])), False)
            a.set_actor_scale3d(vec(w[0], 1.0, w[1]))
            n["props"] += 1
            continue
        if label in hide:
            c.set_visibility(False)      # its collision stays
            n["hidden"] += 1
            seen.add(label)
            continue
        b = boxes.get(label)
        if b:
            seen.add(label)
            art = art_mesh(b["m"])
            if art is None:
                missing.add(b["m"])
                continue
            r, s = a.get_actor_rotation(), a.get_actor_scale3d()
            if b.get("swap"):
                a.set_actor_scale3d(vec(s.y, s.x, s.z))
            a.set_actor_rotation(unreal.Rotator(roll=r.roll, pitch=r.pitch, yaw=float(b["yaw"])), False)
            wear(c, art, b.get("tint"))
            n["props"] += 1
            continue
        if label in special:
            seen.add(label)
            m = asset(f"{MAT}/{special[label]}")
            if m is None:
                missing.add(special[label])
            else:
                c.set_material(0, m)
                n["tiles"] += 1
            continue
        old = c.get_material(0)
        t = by_label.get(label) or tiles.get(old.get_name() if old else "")
        t = {"tile": t} if isinstance(t, str) else t
        mi = tinted(f"MI_Tile_{t['tile']}", t.get("tint")) if t else None
        if mi:
            c.set_material(0, mi)
            n["tiles"] += 1
        else:
            n["plain"] += 1
    groups = {}
    for e in P["extras"]:
        groups.setdefault((e["group"], e["m"], tuple(e.get("tint") or ())), []).append(transform(e["loc"], e["rot"], e["scale"]))
    cull = CULL[level]
    lamps = {"LampsGlow": [], "AlarmLampsGlow": []}
    for (g, m, tint), ts in sorted(groups.items(), key=lambda kv: kv[0]):
        art = art_mesh(m)
        if art is None:
            missing.add(m)
            continue
        a = instances(f"Env_{g}_{m}", f"Art/{g}", art, ts, cull.get(g, cull[""]), g not in NO_SHADOW,
                      hidden=g == "AlarmLampsGlow")
        if tint:
            c = a.get_component_by_class(unreal.HierarchicalInstancedStaticMeshComponent)
            for i, s in enumerate(art.get_editor_property("static_materials")):
                mi = s.get_editor_property("material_interface")
                if mi and mi.get_name().startswith("MI_Env_"):
                    c.set_material(i, tinted(mi.get_name(), tint))
        if g in lamps:
            lamps[g].append(a)
    if P.get("solid"):
        cube = unreal.load_asset("/Engine/BasicShapes/Cube")
        instances("Env_Solid", "Art/RoomProps", cube,
                  [transform(b["loc"], (0, 0, b["yaw"]), [v / 100.0 for v in b["size"]]) for b in P["solid"]],
                  shadow=False, solid=True)
    dec = {}
    for d in P["decals"]:
        dec.setdefault(d["t"], []).append(decal_transform(d))
    for t, ts in sorted(dec.items()):
        mi = asset(f"{MAT}/MI_Decal_{t}")
        if quad is None or mi is None:
            missing.add("decal " + t)
            continue
        a = instances(f"Env_Decal_{t}", "Art/Decals", quad, ts, cull.get("decals", cull[""]), False)
        a.get_component_by_class(unreal.HierarchicalInstancedStaticMeshComponent).set_material(0, mi)
    if director:
        for prop, g in (("MainLights", "LampsGlow"), ("AlarmLights", "AlarmLampsGlow")):
            if lamps[g]:
                director.set_editor_property(prop, list(director.get_editor_property(prop)) + lamps[g])
    gone = (set(boxes) | hide | set(special) | set(P["actor_decals"])) - seen
    log(f"level art ({level}): {n}, {len(groups)} kinds of extras ({len(P['extras'])}), {len(P['decals'])} decals")
    if gone:
        log(f"  {len(gone)} labels of placement.json are not in the level (run ArtSource/Env/Tools again?): "
            f"{sorted(gone)[:12]}")
        if len(gone) > 8:      # (then the numbers in the labels have moved, and whole rooms stay gray boxes)
            err(f"level art ({level}): {len(gone)} pieces lost their models, the labels changed: {sorted(gone)[:12]}")
    if missing:
        err(f"level art not imported: {sorted(missing)}")
