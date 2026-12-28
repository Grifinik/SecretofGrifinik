"""Shared helpers for the Breakout build scripts.

These run INSIDE the Unreal Editor (Python Editor Script Plugin) and use Epic's
EditorToolset (BlueprintTools / ActorTools) that ships with UE 5.8, which can
write Blueprint graphs from a small text language ("graph DSL").

Nothing here is needed at runtime: the game itself is plain Blueprints + a level.
"""

import json
import re
import traceback

import unreal

try:   # UE 5.8
    from editor_toolset.toolsets.blueprint import BlueprintTools as BT, ContainerType, _BlueprintCache
    from editor_toolset.toolsets.actor import ActorTools as AT
    from editor_toolset.toolsets.object import ObjectTools as OT
except ImportError:   # UE 5.9 has them in C++, and a new graph language: see ue59_tools.py
    from ue59_tools import BT, AT, OT, ContainerType, _BlueprintCache
from toolset_registry import tool_raising_exceptions  # noqa: F401  (re-exported for the build scripts)

EAL = unreal.EditorAssetLibrary

ROOT = "/Game/Breakout"
BP_DIR = ROOT + "/Blueprints"
INPUT_DIR = ROOT + "/Input"
MAT_DIR = ROOT + "/Materials"
MAP_DIR = ROOT + "/Maps"
FX_DIR = ROOT + "/FX"          # made by build_fx.py, never wiped by the other scripts
AUDIO_DIR = ROOT + "/Audio"    # made by build_fx.py, never wiped by the other scripts

CUBE = "/Engine/BasicShapes/Cube.Cube"
CYLINDER = "/Engine/BasicShapes/Cylinder.Cylinder"
SPHERE = "/Engine/BasicShapes/Sphere.Sphere"
CONE = "/Engine/BasicShapes/Cone.Cone"

# The helicopter made in Blender (import_helicopter.py, never wiped by the build scripts). Nose +X, open door on its
# right (+Y), wheels on z 0. Both missions' helicopter Blueprints use it when it is there (else their gray box).
HELI_DIR = "/Game/Vehicles/Helicopter"
HELI_ROTOR_AT = (0.0, 0.0, 320.0)          # the main rotor's axis (spins on yaw)
HELI_TAIL_ROTOR_AT = (-880.0, 22.0, 330.0)  # the tail rotor's axis (spins on pitch, around Y)
HELI_DOOR_OPEN_X = -172.0                  # the door slides back this far to open
HELI_SEARCHLIGHT_AT = (395.0, 0.0, 50.0)   # the searchlight under the nose

# The realistic characters made in Blender (import_characters.py): group of characters -> (body, its material).
# A group that is not here, or not imported yet, stays a template mannequin.
PEOPLE_DIR = "/Game/Characters/People"
PEOPLE = {"Guard": ("Guard", "M_Guard_v2"),             # the Foundation's guards
          "Soldier": ("Villain", "M_Villain_v2"),       # the General's soldiers in Mission 1...
          "Squaddie": ("Villain", "M_Villain_v2"),      # ...and on the platform (Mission 2)
          "Elite": ("Elite", "M_Elite_v2"),             # the General's elite in the command hall
          "Villain": ("General", "M_General_v2"),       # the General himself
          "Grifinik": ("Grifinik", "M_Grifinik_v2"),
          "Girl": ("Girl", "M_Girl_v2"),
          "Scientist": ("Scientist", "M_Scientist_v2"),   # you
          **{n: ("Squad", f"MI_Squad_{n}") for n in ("Kade", "Mira", "Bronn", "Teo", "Ash", "Lukas")}}   # your squad

# bodies with a second material slot (the others: one material for the whole body)
SECOND_SLOT = {"Grifinik": "M_Grifinik_Mood", "Girl": "M_Girl_HairEyes", "General": "M_General_HairEyes"}

ERRORS = []
NOTES = []


def log(msg):
    unreal.log(f"[Breakout] {msg}")
    NOTES.append(str(msg))


def err(msg):
    unreal.log_error(f"[Breakout] {msg}")
    ERRORS.append(str(msg))


# ---------------------------------------------------------------------------
# Small value helpers
# ---------------------------------------------------------------------------

def color(r, g, b, a=1.0):
    """LinearColor literal for a Blueprint pin default."""
    return f"(R={r:.3f},G={g:.3f},B={b:.3f},A={a:.3f})"


def vec(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


def bp_path(name):
    return f"{BP_DIR}/{name}"


def bp_class_path(name):
    return f"{BP_DIR}/{name}.{name}_C"


def load_bp(name):
    return unreal.load_asset(bp_path(name))


def bp_class(name):
    bp = load_bp(name)
    return bp.generated_class() if bp else None


def class_cat(name):
    """Category used by node type ids for functions of a Blueprint class, e.g. BP_Door -> 'Class|BPDoor'."""
    return "Class|" + name.replace("_", "")


# ---------------------------------------------------------------------------
# Assets
# ---------------------------------------------------------------------------

def ensure_dir(path):
    if not EAL.does_directory_exist(path):
        EAL.make_directory(path)


def wipe_dir(path):
    if EAL.does_directory_exist(path):
        EAL.delete_directory(path)


def save_dir(path):
    EAL.save_directory(path, only_if_is_dirty=False, recursive=True)


def asset_tools():
    return unreal.AssetToolsHelpers.get_asset_tools()


# ---------------------------------------------------------------------------
# Blueprints
# ---------------------------------------------------------------------------

def create_bp(name, parent_class):
    path = bp_path(name)
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    bp = BT.create(BP_DIR, name, parent_class)
    log(f"created {name}")
    return bp


def _pin_type_for(bp_or_graph_type):
    return bp_or_graph_type


def add_var(bp, name, vtype, array=False, editable=False, category="Breakout"):
    """vtype: 'bool','int','float','name','string','Vector','Rotator','LinearColor' or a UClass for object refs."""
    ct = ContainerType.ARRAY if array else None
    if isinstance(vtype, unreal.Class):
        BT.add_object_variable(bp, name, vtype, container_type=ct)
    else:
        BT.add_variable(bp, name, vtype, container_type=ct)
    if editable:
        BT.set_variable_instance_editable(bp, name, True)
    try:
        BT.set_variable_category(bp, name, category)
    except Exception:
        pass


def add_fn(bp, name, inputs=(), outputs=()):
    """Create a function graph with typed params. Param type like add_var's vtype; ('array', t) for arrays."""
    g = BT.add_function_graph(bp, name)
    for is_input, params in ((True, inputs), (False, outputs)):
        for pname, ptype in params:
            ct = None
            if isinstance(ptype, tuple) and ptype[0] == "array":
                ct = ContainerType.ARRAY
                ptype = ptype[1]
            if isinstance(ptype, unreal.Class):
                BT.add_object_function_param(g, pname, ptype, is_input, ct)
            else:
                BT.add_function_param(g, pname, ptype, is_input, ct)
    return g


def add_event(bp, name):
    return BT.add_event(bp, name)


def add_comp(owner, comp_class, name):
    return AT.add_component(owner, comp_class.static_class(), name)


def set_props(obj, **props):
    for k, v in props.items():
        try_set(obj, k, v)


def try_set(obj, prop, value):
    try:
        obj.set_editor_property(prop, value)
        return True
    except Exception as e:
        err(f"set {obj.get_name()}.{prop}: {e}")
        return False


def plate_behind(text_actor):
    """Centre and size (cm) of a thin plate just behind the centred text of a sign that faces along X or Y. (Sideways the
    middle is the actor: the bounds are still those of the text before it was centred.)"""
    c = text_actor.get_component_by_class(unreal.TextRenderComponent)
    o, e = unreal.SystemLibrary.get_component_bounds(c)[:2]
    at, f = text_actor.get_actor_location(), text_actor.get_actor_forward_vector()
    wide, high = max(e.x, e.y) * 2 + 18.0, e.z * 2 + 10.0
    if abs(f.x) > 0.5:
        return (at.x - f.x, at.y, o.z), (1.0, wide, high)
    return (at.x, at.y - f.y, o.z), (wide, 1.0, high)


def open_blank_map():
    """Load an empty map so nothing under /Game/Breakout stays loaded (needed before deleting assets)."""
    try:
        unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    except Exception as e:
        err(f"new_blank_map: {e}")
    unreal.SystemLibrary.collect_garbage()


def mesh_comp(owner, name, mesh_path, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), material=None, collision=None):
    c = add_comp(owner, unreal.StaticMeshComponent, name)
    c.set_editor_property("static_mesh", unreal.load_asset(mesh_path))
    c.set_editor_property("relative_location", vec(*loc))
    c.set_editor_property("relative_scale3d", vec(*scale))
    c.set_editor_property("relative_rotation", unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    if material:
        c.set_material(0, unreal.load_asset(material))
    if collision:
        c.set_collision_profile_name(collision)
    return c


def real_body(group, first_person=False):
    """(skeletal mesh, material) of a group's realistic body, or None: the group has none or import_characters.py has
    not run (the caller shows the tinted mannequin then). first_person: the copy without a head (your own body)."""
    if group not in PEOPLE:
        return None
    who, material = PEOPLE[group]
    m, mt = f"{PEOPLE_DIR}/{who}/SKM_{who}_v2" + ("_FP" if first_person else ""), f"{PEOPLE_DIR}/{who}/{material}"
    if not (EAL.does_asset_exist(m) and EAL.does_asset_exist(mt)):
        log(f"no realistic body for {group} ({m}; run import_characters): mannequin")
        return None
    return unreal.load_asset(m), unreal.load_asset(mt)


def second_material(group):
    """The material of slot 1 of a group's realistic body (hair and eyes; Grifinik: his visor and chest line)."""
    who, material = PEOPLE[group]
    path = f"{PEOPLE_DIR}/{who}/{SECOND_SLOT[who]}" if who in SECOND_SLOT else ""
    return unreal.load_asset(path if path and EAL.does_asset_exist(path) else f"{PEOPLE_DIR}/{who}/{material}")


def heli_meshes():
    """The imported helicopter meshes {part: StaticMesh}, or None if import_helicopter.py has not run."""
    out = {}
    for part in ("Body", "Door", "MainRotor", "TailRotor"):
        path = f"{HELI_DIR}/SM_Heli_{part}"
        if not EAL.does_asset_exist(path):
            return None
        out[part] = unreal.load_asset(path)
    return out


def real_heli_parts(owner, door_open=True):
    """Adds the Blender helicopter to a Blueprint: Body (hull, cabin, glass; its UCX boxes are the collision), Door
    (open: slid back), Rotor (scene component on the main rotor's axis) holding MainRotor, TailRotor (scene component
    on the tail rotor's axis) holding TailRotorMesh. Returns (rotor, tail_rotor), or None when the meshes are missing
    (the caller builds its gray box then)."""
    meshes = heli_meshes()
    if not meshes:
        log(f"no helicopter meshes in {HELI_DIR} (run import_helicopter): gray box helicopter")
        return None
    body = add_comp(owner, unreal.StaticMeshComponent, "Body")
    set_props(body, static_mesh=meshes["Body"])
    door = add_comp(owner, unreal.StaticMeshComponent, "Door")
    set_props(door, static_mesh=meshes["Door"], relative_location=vec(HELI_DOOR_OPEN_X if door_open else 0.0, 0, 0))
    rotor = add_comp(owner, unreal.SceneComponent, "Rotor")
    set_props(rotor, relative_location=vec(*HELI_ROTOR_AT))
    mr = add_comp(rotor, unreal.StaticMeshComponent, "MainRotor")
    set_props(mr, static_mesh=meshes["MainRotor"])
    mr.set_collision_profile_name("NoCollision")
    tail = add_comp(owner, unreal.SceneComponent, "TailRotor")
    set_props(tail, relative_location=vec(*HELI_TAIL_ROTOR_AT))
    tr = add_comp(tail, unreal.StaticMeshComponent, "TailRotorMesh")
    set_props(tr, static_mesh=meshes["TailRotor"])
    tr.set_collision_profile_name("NoCollision")
    log(f"{owner.get_name()}: the Blender helicopter ({HELI_DIR}), door {'open' if door_open else 'closed'}")
    return rotor, tail


def compile_bp(bp):
    try:
        BT.compile_blueprint(bp, False)
    except Exception as e:
        err(f"compile {bp.get_name()}: {e}")
        return
    try:
        if bp.get_editor_property("status") == unreal.BlueprintStatus.BS_UP_TO_DATE_WITH_WARNINGS:
            NOTES.append(f"WARNING: {bp.get_name()} compiled with warnings")
    except Exception:
        pass


def set_defaults(bp, values: dict):
    """Set Blueprint variable defaults on the CDO (after a compile)."""
    compile_bp(bp)
    cdo = BT.get_default_object(bp)
    ok = OT.set_properties(cdo, json.dumps(values))
    if not ok:
        err(f"set_defaults failed on {bp.get_name()}: {values}")


def clear_event_graph(bp):
    g = unreal.BlueprintEditorLibrary.find_event_graph(bp)
    for n in BT.find_nodes(g):
        try:
            BT.delete_node(n)
        except Exception:
            pass
    return g


def refresh_node_cache():
    _BlueprintCache._graph_node_types.clear()


_TOKEN = re.compile(r"@(?:(BP_[A-Za-z0-9_]+)\.)?([A-Za-z_][A-Za-z0-9_]*)")


def resolve_tokens(graph, code):
    """Replace @Name (own/inherited member) and @BP_Class.Name (member of another Blueprint)
    with the real node type ids found in this graph's action list."""
    cache = {}

    def rep(m):
        key = m.group(0)
        # A call to one of this Blueprint's own functions/events, e.g. (@SayLine "hi" ...):
        # the DSL writer maps the first positional argument to the hidden 'self' (Target) pin,
        # so we pass `self` explicitly in that slot.
        is_head = m.start() > 0 and code[m.start() - 1] == "("
        if key in cache:
            t = cache[key]
            return t + " self" if (is_head and _is_own_call(t)) else t
        cls, name = m.group(1), m.group(2)
        names = [name]
        bm = re.match(r"^(Get|Set)b([A-Z]\w*)$", name)
        if bm:  # bool variables show up without their 'b' prefix (bOpen -> GetOpen)
            names.append(bm.group(1) + bm.group(2))
        t = None
        for n in names:
            if cls:
                t = find_type(graph, n, (class_cat(cls) + "|",), strict=True)
            else:
                t = find_type(graph, n)
            if t:
                break
        if not t:
            raise RuntimeError(f"cannot resolve {key} (no own/inherited member with that name)")
        cache[key] = t
        return t + " self" if (is_head and not cls and _is_own_call(t)) else t

    out = _TOKEN.sub(rep, code)
    if cache:
        NOTES.append(f"  tokens {graph.get_outer().get_name()}.{graph.get_name()}: " +
                     ", ".join(f"{k}->{v}" for k, v in cache.items()))
    return out


def write_graph(bp, graph_name, code):
    """Write DSL code into a graph ('EventGraph' or a function name). Errors are collected, not raised."""
    try:
        if graph_name == "EventGraph":
            g = unreal.BlueprintEditorLibrary.find_event_graph(bp)
        else:
            g = None
            try:
                g = BT.get_graph(bp, graph_name)
            except Exception:
                pass
            if not g:  # e.g. an override that was not created yet
                g = BT.add_function_graph(bp, graph_name)
            if not g:
                raise RuntimeError(f"no graph {graph_name}")
        code = resolve_tokens(g, code)
        BT.write_graph_dsl(g, code)
        return True
    except Exception as e:
        err(f"DSL {bp.get_name()}.{graph_name}: {e}")
        return False


def _is_own_call(type_id):
    """True for a call to a function/event of the Blueprint itself (not a variable get/set)."""
    return type_id.startswith("|") or type_id.startswith("CallFunction|")


def find_type(graph, suffix, prefer_prefixes=("|", "CallFunction|", "Variables|Default|", "Variables|Breakout|",
                                              "Components|", "Default|", "Breakout|"), strict=True):
    """Find a node type id ending with '|<suffix>' in a graph, only in the Blueprint's own categories.
    Returns None instead of guessing (a wrong guess silently builds the wrong node)."""
    cands = [t for t in BT.find_node_types(graph, suffix) if t.split("|")[-1].lower() == suffix.lower()]
    for p in prefer_prefixes:
        for c in cands:
            if c.startswith(p) and c.count("|") == p.count("|"):
                return c
    if not strict:
        for c in cands:
            if not c.startswith("Class|"):
                return c
    if cands:
        NOTES.append(f"  find_type {suffix}: no own match among {cands[:6]}")
    return None


def wire_input(bp, action_name, trigger_pin, func_name, pos):
    """Enhanced Input event (e.g. IA_Interact 'Started') -> call self function/custom event."""
    g = unreal.BlueprintEditorLibrary.find_event_graph(bp)
    try:
        ev_type = f"Input|EnhancedActionEvents|{action_name}"
        existing = [n for n in BT.find_nodes(g) if n.get_node_title().replace(" ", "").endswith(action_name)]
        ev = existing[0] if existing else BT.create_node(g, ev_type, unreal.IntPoint(*pos))
        call_type = find_type(g, func_name)
        if not call_type:
            raise RuntimeError(f"no call node type for {func_name}")
        call = BT.create_node(g, call_type, unreal.IntPoint(pos[0] + 400, pos[1] + (0 if trigger_pin == "Started" else 160)))
        ev_info = BT._get_node_info(ev)
        out = next(p for p in ev_info.output_pins if p.name == trigger_pin)
        call_info = BT._get_node_info(call)
        exec_in = next(p for p in call_info.input_pins if p.type_id == "Exec")
        BT.connect_pins(out.pin_id, exec_in.pin_id)
        return True
    except Exception as e:
        err(f"wire_input {bp.get_name()} {action_name}.{trigger_pin} -> {func_name}: {e}")
        return False


def report(path):
    with open(path, "w", encoding="utf-8") as f:
        f.write("ERRORS (%d)\n" % len(ERRORS))
        f.write("\n".join(ERRORS))
        f.write("\n\nNOTES\n")
        f.write("\n".join(NOTES))
    if ERRORS:
        unreal.log_error(f"[Breakout] finished with {len(ERRORS)} error(s), see {path}")
    else:
        unreal.log(f"[Breakout] finished OK, see {path}")
