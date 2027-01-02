"""Imports the level art (ArtSource/Env and ArtSource/Items) and makes its materials.

Run it BEFORE build_gameplay, build_breakout and build_offshore:
    .\\Scripts\\run_build.ps1 import_env -TimeoutSec 3600

What it makes (outside /Game/Breakout and /Game/Offshore, so the other build scripts never delete it):
  /Game/Art/Env/Materials    M_EnvTile (walls, floors, ground: textures laid on by world position, a scaled cube needs
                             no UVs), M_EnvProp (furniture, machines, weapons), M_Env_Glass, M_EnvDecal, and one
                             instance per surface (MI_Tile_*), atlas (MI_Env_*) and decal (MI_Decal_*)
  /Game/Art/Env/Textures     T_Tile_*, T_Env_*, T_Decal_*
  /Game/Art/Env/Props        SM_Env_*: box props are normalised to a 100 cm cube, so they take the place of the cube
                             mesh of a box actor; their collision is exactly that cube. Extra pieces have no collision
  /Game/Art/Env/Items        SM_*: weapons and small items, real size, no collision
Which mesh goes where: ArtSource/Env/placement.json, used by env_art.py.

Only some of it:  -Phase materials | textures | props | items, with commas (textures needs no meshes, props and items
need the materials). Running it again reimports over the old assets; nothing that uses them loses its reference.
Writes Saved/import_env_report.txt; it should say ERRORS (0).
"""

import glob
import json
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fbx_info  # noqa: E402

ROOT = "/Game/Art/Env"
MAT, TEX, PROPS, ITEMS = (f"{ROOT}/{n}" for n in ("Materials", "Textures", "Props", "Items"))
PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ENV = os.path.join(PROJ, "ArtSource", "Env")
ITEM_SRC = os.path.join(PROJ, "ArtSource", "Items")
REPORT = os.path.join(PROJ, "Saved", "import_env_report.txt")
PHASES = set(os.environ.get("BREAKOUT_PHASE", "all").replace(" ", "").split(","))

# largest size used in the game, by the end of the texture's name (the graphics card has 4 GB)
SIZES = {"D": 1024, "BC": 2048, "N": 2048, "ORM": 1024, "E": 1024, "R": 512}
BIG = ("T_Env_Walls_", "T_Env_Lab_", "T_Env_Hangar_")      # atlases with writing and with things you stand close to: twice as large
ALWAYS_SHARP = tuple("T_Decal_" + n for n in ("St_", "LineWhite", "LineYellow", "HazardLine", "TyreMarks", "CartTracks", "BayCorners"))
EMISSIVE_STRENGTH = 6.0

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
ST = unreal.MaterialSamplerType
MP = unreal.MaterialProperty
ERRORS, NOTES = [], []


def log(msg):
    unreal.log(f"[Breakout] {msg}")
    NOTES.append(str(msg))


def err(msg):
    unreal.log_error(f"[Breakout] error: {msg}")
    ERRORS.append(str(msg))


def wants(phase):
    return bool(PHASES & {"all", phase})


def try_set(obj, prop, value):
    try:
        obj.set_editor_property(prop, value)
        return True
    except Exception as e:  # noqa: BLE001
        log(f"  ({prop} not set: {e})")
        return False


def tasks(todo, options=None):
    """Imports [(file, asset folder, asset name)]."""
    out = []
    for filename, dest, name in todo:
        t = unreal.AssetImportTask()
        for k, v in (("filename", filename), ("destination_path", dest), ("destination_name", name),
                     ("automated", True), ("replace_existing", True), ("save", False)):
            t.set_editor_property(k, v)
        if options is not None:
            t.set_editor_property("options", options)
        out.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(out)


# --------------------------------------------------------------------------------------------- textures
def texture_files():
    out = []
    for d in (os.path.join(ENV, "Tiles"), os.path.join(ENV, "Props"), os.path.join(ENV, "Decals"),
              os.path.join(ENV, "Backdrop"), ITEM_SRC):
        out += sorted(glob.glob(os.path.join(d, "T_*.png")))
    return out


def setup_texture(t, kind):
    TC, TG = unreal.TextureCompressionSettings, unreal.TextureGroup
    if kind == "N":     # Blender bakes OpenGL (+Y), Unreal wants DirectX
        props = (("compression_settings", TC.TC_NORMALMAP), ("srgb", False), ("flip_green_channel", True),
                 ("lod_group", TG.TEXTUREGROUP_WORLD_NORMAL_MAP))
    elif kind in ("ORM", "R"):
        props = (("compression_settings", TC.TC_MASKS), ("srgb", False), ("lod_group", TG.TEXTUREGROUP_WORLD))
    else:
        props = (("compression_settings", TC.TC_DEFAULT), ("srgb", True), ("lod_group", TG.TEXTUREGROUP_WORLD))
    size = SIZES[kind] * (2 if t.get_name().startswith(BIG) else 1)
    if kind == "D" or t.get_name() == "T_SeaNight_BC":      # the view through a window: big, and no steps in the dark sky
        props = (("compression_settings", TC.TC_BC7), ("srgb", kind != "D"), ("lod_group", TG.TEXTUREGROUP_WORLD))
        size = 1024 if kind == "D" else 4096
    sharp = t.get_name().startswith(ALWAYS_SHARP)        # streaming loads too small a picture for these very wide prints
    for k, v in props + (("max_texture_size", size), ("never_stream", sharp)):
        t.set_editor_property(k, v)


def import_textures():
    files = texture_files()
    if not wants("textures"):      # -Phase T_GlassRain_D: only these
        files = [f for f in files if os.path.splitext(os.path.basename(f))[0] in PHASES]
    n = 0
    for i in range(0, len(files), 12):      # in small groups: every one is a 2K or 4K picture
        part = files[i:i + 12]
        tasks([(f, TEX, os.path.splitext(os.path.basename(f))[0]) for f in part])
        for f in part:
            name = os.path.splitext(os.path.basename(f))[0]
            t = unreal.load_asset(f"{TEX}/{name}")
            if not isinstance(t, unreal.Texture2D):
                err(f"texture import failed: {name}")
                continue
            setup_texture(t, name.split("_")[-1])
            EAL.save_loaded_asset(t, only_if_is_dirty=False)
            n += 1
        unreal.SystemLibrary.collect_garbage()
    log(f"{n} of {len(files)} textures")


def tex(name):
    path = f"{TEX}/{name}"
    return unreal.load_asset(path) if EAL.does_asset_exist(path) else None


# --------------------------------------------------------------------------------------------- materials
class Graph:
    """A small helper to write a material's nodes."""

    def __init__(self, name, **props):
        path = f"{MAT}/{name}"
        if EAL.does_asset_exist(path):
            self.m = unreal.load_asset(path)
            MEL.delete_all_material_expressions(self.m)    # rebuilt in place: whatever uses it keeps its reference
        else:
            self.m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MAT, unreal.Material,
                                                                            unreal.MaterialFactoryNew())
        for k, v in props.items():
            try_set(self.m, k, v)
        self.y = 0

    def node(self, cls, x=-900, **props):
        e = MEL.create_material_expression(self.m, getattr(unreal, "MaterialExpression" + cls), x, self.y)
        self.y += 160
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def scalar(self, name, value):
        return self.node("ScalarParameter", parameter_name=name, default_value=float(value))

    def vector(self, name, rgb):
        return self.node("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*rgb, 1.0))

    def texture(self, name, default, sampler, uv=None):
        e = self.node("TextureSampleParameter2D", -600, parameter_name=name, texture=default, sampler_type=sampler)
        if uv is not None:
            self.link(uv, "", e, "UVs")
        return e

    def link(self, a, out, b, inp):
        names = (inp, "Coordinates", "") if inp == "UVs" else (inp,)     # (the pin's name differs between versions)
        if not any(MEL.connect_material_expressions(a, out, b, n) for n in names):
            err(f"{self.m.get_name()}: {a.get_name()}.{out or 'out'} -> {b.get_name()}.{inp} not connected")

    def op(self, cls, a, b, x=-300):
        """a, b: (node, output)"""
        e = self.node(cls, x)
        self.link(a[0], a[1], e, "A")
        self.link(b[0], b[1], e, "B")
        return e

    def lerp(self, a, b, alpha, x=-300):
        e = self.op("LinearInterpolate", a, b, x)
        self.link(alpha[0], alpha[1], e, "Alpha")
        return e

    def custom(self, code, out_type, inputs, desc):
        """inputs: [(name, node, output)]"""
        e = self.node("Custom", -500, code=code, output_type=out_type, description=desc)
        ins = []
        for n, _a, _o in inputs:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", n)
            ins.append(ci)
        e.set_editor_property("inputs", ins)
        for n, a, o in inputs:
            self.link(a, o, e, n)
        return e

    def out(self, e, output, prop):
        if not MEL.connect_material_property(e, output, prop):
            err(f"{self.m.get_name()}: {e.get_name()} -> {prop} not connected")

    def done(self):
        MEL.recompile_material(self.m)
        EAL.save_loaded_asset(self.m, only_if_is_dirty=False)
        log(f"material {self.m.get_name()}")
        return self.m


UV_CODE = """float3 a = abs(N);
if (a.z > 0.7) return P.xy / S.xy;
float v = -(P.z - S.z) / S.y;
return (a.x > a.y) ? float2(P.y / S.x, v) : float2(P.x / S.x, v);"""

# U and V are the world directions in which the texture runs right and down on this face; the normal map's green
# channel is already turned round to "down" (flip_green_channel)
NORMAL_CODE = """float3 a = abs(N), U, V;
if (a.z > 0.7) { U = float3(1,0,0); V = float3(0,1,0); }
else if (a.x > a.y) { U = float3(0,1,0); V = float3(0,0,-1); }
else { U = float3(1,0,0); V = float3(0,0,-1); }
U = normalize(U - N * dot(U, N)); V = normalize(V - N * dot(V, N));
return normalize(U * T.x * K + V * T.y * K + N * T.z);"""


def make_tile_material():
    F1, F2, F3 = (getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{i}") for i in (1, 2, 3))
    g = Graph("M_EnvTile", tangent_space_normal=False, used_with_instanced_static_meshes=True)
    pos = g.node("WorldPosition", -1500)
    obj = g.node("ActorPositionWS", -1500)
    loc = g.scalar("Local", 0.0)           # 1: the texture moves with the actor (gates, shutters)
    move = g.op("Multiply", (obj, ""), (loc, ""), -1300)
    rel = g.op("Subtract", (pos, ""), (move, ""), -1200)
    p = g.node("TruncateLWC", -1100)
    g.link(rel, "", p, "")
    n = g.node("VertexNormalWS", -1100)
    sx, sy, oz = g.scalar("TileX", 400), g.scalar("TileY", 400), g.scalar("OffsetZ", 0)
    s2 = g.op("AppendVector", (sx, ""), (sy, ""), -750)
    s3 = g.op("AppendVector", (s2, ""), (oz, ""), -700)
    uv = g.custom(UV_CODE, F2, [("P", p, ""), ("N", n, ""), ("S", s3, "")], "World UV")
    bc = g.texture("BC", tex("T_Tile_FacilityWall_BC"), ST.SAMPLERTYPE_COLOR, uv)
    nm = g.texture("N", tex("T_Tile_FacilityWall_N"), ST.SAMPLERTYPE_NORMAL, uv)
    orm = g.texture("ORM", tex("T_Tile_FacilityWall_ORM"), ST.SAMPLERTYPE_MASKS, uv)
    tint = g.vector("Tint", (1, 1, 1))
    wet = g.scalar("Wetness", 0.0)
    dry, dark = g.node("Constant", r=1.0), g.node("Constant", r=0.6)
    base = g.op("Multiply", (bc, "RGB"), (tint, ""))
    base = g.op("Multiply", (base, ""), (g.lerp((dry, ""), (dark, ""), (wet, "")), ""), -100)
    rs, shiny = g.scalar("RoughnessScale", 1.0), g.node("Constant", r=0.12)
    rough = g.lerp((g.op("Multiply", (orm, "G"), (rs, "")), ""), (shiny, ""), (wet, ""), -100)
    k = g.scalar("NormalStrength", 1.0)
    wn = g.custom(NORMAL_CODE, F3, [("T", nm, "RGB"), ("N", n, ""), ("K", k, "")], "World normal")
    g.out(base, "", MP.MP_BASE_COLOR)
    g.out(rough, "", MP.MP_ROUGHNESS)
    g.out(orm, "B", MP.MP_METALLIC)
    g.out(orm, "R", MP.MP_AMBIENT_OCCLUSION)
    g.out(wn, "", MP.MP_NORMAL)
    return g.done()


def make_prop_material():
    g = Graph("M_EnvProp", used_with_instanced_static_meshes=True)
    bc = g.texture("BC", tex("T_Env_Arch_BC"), ST.SAMPLERTYPE_COLOR)
    nm = g.texture("N", tex("T_Env_Arch_N"), ST.SAMPLERTYPE_NORMAL)
    orm = g.texture("ORM", tex("T_Env_Arch_ORM"), ST.SAMPLERTYPE_MASKS)
    em = g.texture("E", tex("T_Env_Black_E"), ST.SAMPLERTYPE_COLOR)
    tint, white = g.vector("Tint", (1, 1, 1)), g.node("Constant3Vector", constant=unreal.LinearColor(1, 1, 1, 1))
    paint = g.lerp((white, ""), (tint, ""), (bc, "A"))     # alpha = where the paint is, never transparency
    g.out(g.op("Multiply", (bc, "RGB"), (paint, ""), -100), "", MP.MP_BASE_COLOR)
    g.out(g.op("Multiply", (orm, "G"), (g.scalar("RoughnessScale", 1.0), "")), "", MP.MP_ROUGHNESS)
    g.out(orm, "B", MP.MP_METALLIC)
    g.out(orm, "R", MP.MP_AMBIENT_OCCLUSION)
    g.out(nm, "RGB", MP.MP_NORMAL)
    g.out(g.op("Multiply", (em, "RGB"), (g.scalar("EmissiveStrength", EMISSIVE_STRENGTH), "")), "",
          MP.MP_EMISSIVE_COLOR)
    return g.done()


def make_glass_material():
    g = Graph("M_Env_Glass", blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, used_with_instanced_static_meshes=True)
    mode = next((getattr(unreal.TranslucencyLightingMode, n) for n in ("TLM_SURFACE_PER_PIXEL_LIGHTING",
                 "TLM_SURFACE_FORWARD_SHADING") if hasattr(unreal.TranslucencyLightingMode, n)), None)
    if mode is not None:
        try_set(g.m, "translucency_lighting_mode", mode)
    g.out(g.node("Constant3Vector", constant=unreal.LinearColor(0.05, 0.065, 0.06, 1)), "", MP.MP_BASE_COLOR)
    for value, prop in ((0.16, MP.MP_OPACITY), (0.08, MP.MP_ROUGHNESS), (0.5, MP.MP_SPECULAR)):
        g.out(g.node("Constant", r=value), "", prop)
    return g.done()


def make_decal_material():
    """For thin quads just above a surface (mesh decals, instanced) and for ordinary decal actors."""
    g = Graph("M_EnvDecal", material_domain=unreal.MaterialDomain.MD_DEFERRED_DECAL,
              blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, used_with_instanced_static_meshes=True)
    bc = g.texture("BC", tex("T_Decal_Dirt_BC"), ST.SAMPLERTYPE_COLOR)
    r = g.texture("R", tex("T_Decal_Dirt_R"), ST.SAMPLERTYPE_MASKS)
    g.out(bc, "RGB", MP.MP_BASE_COLOR)
    g.out(r, "R", MP.MP_ROUGHNESS)
    g.out(g.op("Multiply", (bc, "A"), (g.scalar("Opacity", 1.0), "")), "", MP.MP_OPACITY)
    return g.done()


# The night sea behind the command hall's window (ArtSource/Env/Tools/seaview.py): the picture hangs on the direction you
# look in, not on the glass, so it seems endlessly far away. It covers 180 degrees around west (-X) and 90 up and down.
SEA_UV_CODE = """float3 d = -normalize(V);
float2 uv = float2(atan2(-d.y, abs(d.x)) * 0.3183099 + 0.5, 0.5 - asin(clamp(d.z, -1, 1)) * 0.6366198);
float sea = saturate((uv.y - 0.503) * 30) * (1 + 8 * (uv.y - 0.5));
uv.x += sea * 0.0007 * sin(uv.y * 900 - T * 1.6 + 2 * sin(uv.x * 160));
uv.y += sea * 0.0009 * sin(uv.x * 210 + T * 1.1 + sin(uv.y * 90 + T * 0.5));
return uv + (A.xy + B.xy - 1.004) * K;"""

SEA_COLOR_CODE = """float tw = sin(UV.x * 1900 + T * 2.3 + 2.5 * sin(UV.y * 700 - T * 1.7)) * sin(UV.y * 1300 + T * 1.3);
float3 c = S * (1 + 0.7 * G * tw);
c += (A.z + B.z) * 0.25 * (S + 0.12);
c += F * (0.25 + 2.2 * dot(S, float3(0.33, 0.33, 0.33))) * float3(0.80, 0.88, 1.0);
return c * Glow;"""


def weather_collection():
    """MPC_Weather.SeaFlash: 1 while lightning lights the sea (BP_OffshoreDirector sets it), otherwise 0."""
    path = f"{MAT}/MPC_Weather"
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path)
    c = unreal.AssetToolsHelpers.get_asset_tools().create_asset("MPC_Weather", MAT, unreal.MaterialParameterCollection,
                                                                unreal.MaterialParameterCollectionFactoryNew())
    p = unreal.CollectionScalarParameter()
    p.set_editor_property("parameter_name", "SeaFlash")
    p.set_editor_property("default_value", 0.0)
    c.set_editor_property("scalar_parameters", [p])
    EAL.save_loaded_asset(c, only_if_is_dirty=False)
    return c


def make_sea_window():
    F2, F3 = (getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{i}") for i in (2, 3))
    g = Graph("M_SeaWindow")
    p = g.node("TruncateLWC", -1500)
    g.link(g.node("WorldPosition", -1700), "", p, "")
    v, t = g.node("CameraVectorWS", -1500), g.node("Time", -1500)
    # two layers of rain on the glass: drops that stay, and a layer that runs down slowly
    stay = g.custom("return float2(-P.y, -P.z) / 90;", F2, [("P", p, "")], "Drops that stay")
    run = g.custom("return float2(-P.y / 62 + 0.37, -P.z / 140 - T * 0.045);", F2, [("P", p, ""), ("T", t, "")], "Drops that run")
    a = g.texture("RainA", tex("T_GlassRain_D"), ST.SAMPLERTYPE_LINEAR_COLOR, stay)
    b = g.texture("RainB", tex("T_GlassRain_D"), ST.SAMPLERTYPE_LINEAR_COLOR, run)
    uv = g.custom(SEA_UV_CODE, F2, [("V", v, ""), ("T", t, ""), ("A", a, "RGB"), ("B", b, "RGB"),
                                    ("K", g.scalar("RainBend", 0.07), "")], "Where you look")
    s = g.texture("Sea", tex("T_SeaNight_BC"), ST.SAMPLERTYPE_COLOR, uv)
    try:
        flash = g.node("CollectionParameter", -700)
        flash.set_editor_property("collection", weather_collection())
        flash.set_editor_property("parameter_name", "SeaFlash")
    except Exception as e:  # noqa: BLE001
        err(f"M_SeaWindow: no MPC_Weather, the window stays dark in lightning: {e}")
        flash = g.scalar("Flash", 0.0)
    c = g.custom(SEA_COLOR_CODE, F3, [("UV", uv, ""), ("T", t, ""), ("S", s, "RGB"), ("G", s, "A"), ("A", a, "RGB"),
                                      ("B", b, "RGB"), ("F", flash, ""), ("Glow", g.scalar("Glow", 3.0), "")], "Night sea")
    g.out(c, "", MP.MP_EMISSIVE_COLOR)      # it glows by itself; the hall is mirrored in the black glass in front
    g.out(g.node("Constant3Vector", constant=unreal.LinearColor(0.004, 0.005, 0.006, 1)), "", MP.MP_BASE_COLOR)
    g.out(g.node("Constant", r=0.06), "", MP.MP_ROUGHNESS)
    return g.done()


def instance(name, parent, textures, scalars=None, vectors=None):
    path = f"{MAT}/{name}"
    if EAL.does_asset_exist(path):
        mi = unreal.load_asset(path)
    else:
        mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, parent)
    for k, v in textures.items():
        if v is None:
            err(f"{name}: no texture for {k}")
        else:
            MEL.set_material_instance_texture_parameter_value(mi, k, v)
    for k, v in (scalars or {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
    for k, v in (vectors or {}).items():
        MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v, 1.0))
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi, only_if_is_dirty=False)
    return mi


def make_materials():
    if not wants("materials"):     # -Phase MI_Decal_Drawing_5,MI_Env_Hangar: only these prints and atlases
        for n in sorted(p for p in PHASES if p.startswith("MI_Decal_")):
            instance(n, unreal.load_asset(f"{MAT}/M_EnvDecal"), {k: tex(f"T_{n[3:]}_{k}") for k in ("BC", "R")})
        for n in sorted(p for p in PHASES if p.startswith("MI_Env_")):
            instance(n, unreal.load_asset(f"{MAT}/M_EnvProp"), {k: tex(f"T_{n[3:]}_{k}") for k in ("BC", "N", "ORM", "E")
                                                                       if k != "E" or EAL.does_asset_exist(f"{TEX}/T_{n[3:]}_E")})
        return
    tile, prop, _glass, decal = make_tile_material(), make_prop_material(), make_glass_material(), make_decal_material()
    with open(os.path.join(ENV, "Tiles", "tiles.json"), encoding="utf-8") as f:
        tiles = json.load(f)
    for n, d in tiles.items():
        instance(f"MI_Tile_{n}", tile, {k: tex(f"T_Tile_{n}_{k}") for k in ("BC", "N", "ORM")},
                 {"TileX": d["size_cm"][0], "TileY": d["size_cm"][1], "OffsetZ": d.get("offset_z", 0),
                  "Local": 1 if n == "Shutter" else 0})
    names = [os.path.splitext(os.path.basename(f))[0] for f in texture_files()]
    atlases = sorted(n[6:-3] for n in names if n.startswith("T_Env_") and n.endswith("_BC"))
    for a in atlases:
        t = {k: tex(f"T_Env_{a}_{k}") for k in ("BC", "N", "ORM")}
        if f"T_Env_{a}_E" in names:
            t["E"] = tex(f"T_Env_{a}_E")
        instance(f"MI_Env_{a}", prop, t)
    decals = sorted(n[8:-3] for n in names if n.startswith("T_Decal_") and n.endswith("_BC"))
    for d in decals:
        instance(f"MI_Decal_{d}", decal, {k: tex(f"T_Decal_{d}_{k}") for k in ("BC", "R")})
    if tex("T_SeaNight_BC") and tex("T_GlassRain_D"):
        make_sea_window()
    log(f"material instances: {len(tiles)} surfaces, {len(atlases)} atlases, {len(decals)} decals")


# --------------------------------------------------------------------------------------------- meshes
def mesh_options(scale=1.0):
    ui = unreal.FbxImportUI()
    for k, v in (("import_mesh", True), ("import_as_skeletal", False),
                 ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH),
                 ("import_materials", False), ("import_textures", False), ("import_animations", False),
                 ("automated_import_should_detect_type", False)):
        ui.set_editor_property(k, v)
    sd = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("auto_generate_collision", False),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS),
                 ("convert_scene", True), ("force_front_x_axis", False), ("import_uniform_scale", scale),
                 ("remove_degenerates", True), ("build_nanite", False), ("generate_lightmap_u_vs", False)):
        try_set(sd, k, v)
    return ui


def prop_table():
    """mesh name -> its entry in props_*.json (variants included)."""
    out = {}
    for f in sorted(glob.glob(os.path.join(ENV, "Props", "props_*.json"))):
        with open(f, encoding="utf-8") as fh:
            j = json.load(fh)
        for p in (j.get("props", j) if isinstance(j, dict) else j):
            files = [p.get("file") or f"SM_Env_{p['name']}.fbx"]
            files += [(v.get("file") or f"SM_Env_{v['name']}.fbx") if isinstance(v, dict) else f"SM_Env_{v}.fbx"
                      for v in p.get("variants") or []]
            for n in files:
                out[os.path.splitext(n)[0]] = p
    return out


def set_collision(sm, shape):
    """shape: box = exactly the 100 cm cube the prop was made for; round = a cylinder-like hull; none."""
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    sub.remove_collisions(sm)
    if shape == "none":
        return
    try:
        elems = []
        # round: an octagon out of four thin boxes (a sphyl would be round at the top as well)
        for x, y, yaw in ([(92.4, 38.3, a) for a in (0, 45, 90, 135)] if shape == "round" else [(100.0, 100.0, 0)]):
            b = unreal.KBoxElem()
            for k, v in (("x", x), ("y", y), ("z", 100.0), ("rotation", unreal.Rotator(roll=0, pitch=0, yaw=yaw))):
                b.set_editor_property(k, v)
            elems.append(b)
        body = sm.get_editor_property("body_setup")
        agg = unreal.KAggregateGeom()
        agg.set_editor_property("box_elems", elems)
        body.set_editor_property("agg_geom", agg)
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
        if sub.get_simple_collision_count(sm) != len(elems):
            raise RuntimeError(f"{sub.get_simple_collision_count(sm)} collision boxes")
    except Exception as e:  # noqa: BLE001
        err(f"{sm.get_name()}: exact collision box not set ({e}); a box around the whole mesh instead")
        sub.add_simple_collisions(sm, unreal.ScriptingCollisionShapeType.BOX)


def set_lods(sm, tris):
    if tris < 1200:
        return
    o = unreal.EditorScriptingMeshReductionOptions()
    steps = [(1.0, 1.0), (0.45, 0.22), (0.15, 0.07)]
    o.set_editor_property("reduction_settings", [
        unreal.EditorScriptingMeshReductionSettings(percent_triangles=p, screen_size=s) for p, s in steps])
    o.set_editor_property("auto_compute_lod_screen_size", False)
    try:
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).set_lods(sm, o)
    except Exception as e:  # noqa: BLE001
        log(f"  (no levels of detail for {sm.get_name()}: {e})")


def finish_mesh(sm, normalised, collision, tris):
    name = sm.get_name()
    slots = [str(s.get_editor_property("material_slot_name")) for s in sm.get_editor_property("static_materials")]
    for i, s in enumerate(slots):
        s = s.split(".")[0]
        want = "M_Env_Glass" if s == "M_Env_Glass" else "MI_Decal_Dirt" if s == "M_EnvDecal" else \
            s.replace("M_Env_", "MI_Env_")
        path = f"{MAT}/{want}"
        if EAL.does_asset_exist(path):
            sm.set_material(i, unreal.load_asset(path))
        else:
            err(f"{name}: no material {want} for slot {i} ({s})")
    if normalised:
        b = sm.get_bounding_box()
        size = [getattr(b.max, a) - getattr(b.min, a) for a in "xyz"]
        # parts may stick out of the box; on a thin one that is a lot of percent (a monitor's back: 29 cm out of 8 cm)
        box = normalised if isinstance(normalised, (list, tuple)) else (100, 100, 100)
        if not all(s >= 60.0 and (s <= 420.0 or (s / 100.0 - 1.0) * c <= 50.0) for s, c in zip(size[:2], box)):
            err(f"{name}: {size[0]:.0f} x {size[1]:.0f} x {size[2]:.0f} cm, a box prop should be about 100 wide")
    set_collision(sm, collision)
    set_lods(sm, tris)
    EAL.save_loaded_asset(sm, only_if_is_dirty=False)


def import_right_size(f, dest, name):
    """Imports one mesh so that it is exactly as big as its points say (they are all in centimetres). Some files have a
    node scale of 100 on top of that, which Unreal would multiply in; and whatever else goes wrong is measured."""
    node, want = fbx_info.read(f)
    scale = 1.0 / node
    for attempt in range(2):
        tasks([(f, dest, name)], mesh_options(scale))
        sm = unreal.load_asset(f"{dest}/{name}")
        if not isinstance(sm, unreal.StaticMesh):
            err(f"import failed: {name} is {sm}")
            return None
        b = sm.get_bounding_box()
        got = max(getattr(b.max, a) - getattr(b.min, a) for a in "xyz")
        ratio = got / want[-1]
        if 0.95 < ratio < 1.05:
            return sm
        log(f"  {name} came in {ratio:.3g} times too big, once more")
        scale /= max(ratio, 1e-6)
    err(f"{name}: {got:.1f} cm long, it should be {want[-1]:.1f}")
    return sm


def import_meshes(files, dest, info):
    """info(name) -> (normalised: False or the size of its box in cm, collision, triangles)"""
    cvar = "Interchange.FeatureFlags.Import.FBX"      # the classic FBX importer, switched back afterwards
    was = None
    try:
        was = unreal.SystemLibrary.get_console_variable_bool_value(cvar)
        unreal.SystemLibrary.execute_console_command(None, f"{cvar} 0")
    except Exception as e:  # noqa: BLE001
        log(f"  ({cvar} not switched: {e})")
    n = 0
    try:
        for f in files:
            name = os.path.splitext(os.path.basename(f))[0]
            try:
                sm = import_right_size(f, dest, name)
                if sm is None:
                    continue
                finish_mesh(sm, *info(name))
                n += 1
            except Exception as e:  # noqa: BLE001
                err(f"{name}: {e!r}")
    finally:
        if was is not None:
            unreal.SystemLibrary.execute_console_command(None, f"{cvar} {1 if was else 0}")
    log(f"{n} of {len(files)} meshes in {dest}")


def import_props():
    table = prop_table()

    def info(name):
        if name == "SM_DecalQuad":
            return False, "none", 2
        p = table.get(name)
        if p is None:
            log(f"  ({name} is not in props_*.json: box prop)")
            return True, "box", 2000
        real = bool(p.get("real"))
        return not real and (p.get("size") or True), "none" if real else p.get("collision") or "box", p.get("tris") or 2000

    files = sorted(glob.glob(os.path.join(ENV, "Props", "SM_Env_*.fbx"))) + [os.path.join(ENV, "Decals", "SM_DecalQuad.fbx")]
    if not wants("props"):         # -Phase SM_Env_Vending: only these
        files = [f for f in files if os.path.splitext(os.path.basename(f))[0] in PHASES]
    import_meshes(files, PROPS, info)


def import_items():
    with open(os.path.join(ITEM_SRC, "props.json"), encoding="utf-8") as f:
        tris = {p["name"]: p.get("tris", 1000) for p in json.load(f)["props"]}
    import_meshes(sorted(glob.glob(os.path.join(ITEM_SRC, "SM_*.fbx"))), ITEMS,
                  lambda name: (False, "none", tris.get(name, 1000)))


def main():
    try:
        for d in ("/Game/Art", ROOT, MAT, TEX, PROPS, ITEMS):
            if not EAL.does_directory_exist(d):
                EAL.make_directory(d)
        for phase, fn in (("textures", import_textures), ("materials", make_materials), ("props", import_props),
                          ("items", import_items)):
            named = {"textures": "T_", "materials": "MI_", "props": "SM_Env_"}.get(phase)
            if wants(phase) or named and any(p.startswith(named) for p in PHASES):
                fn()
    except Exception:  # noqa: BLE001
        err("FATAL: " + traceback.format_exc())
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("ERRORS (%d)\n%s\n\nNOTES\n%s\n" % (len(ERRORS), "\n".join(ERRORS), "\n".join(NOTES)))
    log(f"import_env finished, errors: {len(ERRORS)}, see {REPORT}")


if __name__ == "__main__":       # (import_city_art.py borrows its helpers)
    main()
