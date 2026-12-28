"""Stand-ins for Epic's Python Blueprint tools of UE 5.8, on top of the C++ toolsets that replaced them in UE 5.9.

UE 5.9 dropped editor_toolset.toolsets.blueprint / actor / object; the same work is now done by
unreal.BlueprintToolset and unreal.ActorToolset (plugins BlueprintToolsets and EditorToolset, see the .uproject).
bo_lib.py uses the old tools when the engine has them and this file when it does not. Only what our build scripts
call is here.

Not here: the old graph language. UE 5.9 has a new one (Docs/GRAPHS_5.9.md), read_dsl / write_dsl below speak it.
The graph texts in build_gameplay.py and build_offshore.py are written in the OLD language and raise OLD_GRAPHS.
"""

import json

import unreal

OLD_GRAPHS = ("old graph text (UE 5.8 language), not usable in UE 5.9: the Blueprints saved in Git are kept, "
              "changes go in with write_dsl (Docs/GRAPHS_5.9.md)")


# ---------------------------------------------------------------------------
# Any toolset function by name (also those that Python cannot call directly)
# ---------------------------------------------------------------------------

def call_tool(toolset, tool, **args):
    """Runs a tool of the toolset registry, e.g. call_tool("BlueprintToolsets.BlueprintDslToolset", "Read", ...)."""
    r = unreal.ToolsetRegistry.execute_tool(toolset, tool, json.dumps(args))
    if r.error:
        raise RuntimeError(f"{toolset.split('.')[-1]}.{tool}: {r.error}")
    if not r.is_complete:
        raise RuntimeError(f"{toolset.split('.')[-1]}.{tool}: did not finish at once")
    return json.loads(r.value).get("returnValue") if r.value else None


DSL = "BlueprintToolsets.BlueprintDslToolset"


def asset_path(bp):
    """'/Game/X/BP_Y.BP_Y' of a Blueprint object (or the path itself)."""
    return bp if isinstance(bp, str) else bp.get_path_name()


def read_dsl(bp, scope=""):
    """The text of a Blueprint, of one graph ("SetPrompt") or of one entry ("EventGraph/Name")."""
    return call_tool(DSL, "Read", assetPath=asset_path(bp), scope=scope)["dsl"]


def write_dsl(bp, text, scope=""):
    """Writes text in the new graph language. Returns its warnings; raises on an error (nothing is changed then)."""
    return call_tool(DSL, "Write", assetPath=asset_path(bp), dsl=text, scope=scope).get("warnings") or []


# ---------------------------------------------------------------------------
# Types
# ---------------------------------------------------------------------------

class ContainerType:
    ARRAY = "Array"
    SET = "Set"


_TYPES = {"bool": "Boolean", "int": "Integer", "float": "Float", "byte": "Byte", "name": "Name", "string": "String",
          "text": "Text"}


def _type_text(t, container=None):
    """How the Blueprint editor words a type: 'Integer', 'Vector Structure', 'Array of Actor Object Reference'."""
    if isinstance(t, unreal.Class):
        path = t.get_path_name()
        # a native class by its name, a Blueprint class by its asset's path
        t = (t.get_name() if path.startswith("/Script/") else path.split(".")[0]) + " Object Reference"
    elif t in _TYPES:
        t = _TYPES[t]
    elif " " not in t:
        t = f"{t} Structure"
    return f"{container} of {t}" if container else t


# ---------------------------------------------------------------------------
# The old tool classes
# ---------------------------------------------------------------------------

class BT:
    """BlueprintTools"""
    _t = unreal.BlueprintToolset

    @staticmethod
    def create(folder, name, parent_class):
        parent = parent_class if isinstance(parent_class, unreal.Class) else parent_class.static_class()
        return BT._t.create(folder, name, parent)

    @staticmethod
    def add_variable(bp, name, vtype, container_type=None):
        BT._t.add_variable(bp, name, _type_text(vtype, container_type))

    add_object_variable = add_variable

    @staticmethod
    def set_variable_instance_editable(bp, name, editable):
        unreal.BlueprintEditorLibrary.set_blueprint_variable_instance_editable(bp, name, editable)

    @staticmethod
    def set_variable_category(bp, name, category):
        BT._t.set_variable_category(bp, name, category)

    @staticmethod
    def add_function_graph(bp, name):
        return BT._t.add_function_graph(bp, name, None)

    @staticmethod
    def add_function_param(graph, name, ptype, is_input, container_type=None):
        return BT._t.add_function_param(graph, name, _type_text(ptype, container_type), is_input)

    add_object_function_param = add_function_param

    @staticmethod
    def add_event(bp, name):
        return BT._t.add_event(bp, name, None)

    @staticmethod
    def compile_blueprint(bp, warnings_as_errors=False):
        return list(BT._t.compile_blueprint(bp, warnings_as_errors) or [])

    @staticmethod
    def get_default_object(bp):
        return BT._t.get_default_object(bp)

    @staticmethod
    def get_graph(bp, name):
        return BT._t.get_graph(bp, name)

    @staticmethod
    def find_nodes(graph):
        return BT._t.find_nodes(graph)

    @staticmethod
    def delete_node(node):
        BT._t.delete_node(node)

    @staticmethod
    def find_node_types(graph, suffix):
        raise RuntimeError(OLD_GRAPHS)

    @staticmethod
    def write_graph_dsl(graph, code):
        raise RuntimeError(OLD_GRAPHS)

    @staticmethod
    def create_node(graph, type_id, pos):
        raise RuntimeError(OLD_GRAPHS)


class AT:
    """ActorTools"""

    @staticmethod
    def add_component(owner, comp_class, name):
        return unreal.ActorToolset.add_component(owner, comp_class, name)


class OT:
    """ObjectTools"""

    @staticmethod
    def set_properties(obj, values_json):
        return call_tool("EditorToolset.ObjectToolset", "SetProperties",
                         instance={"refPath": obj.get_path_name()}, values=values_json)


class _BlueprintCache:
    _graph_node_types = {}
