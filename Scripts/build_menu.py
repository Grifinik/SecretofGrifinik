"""Builds the main menu: the map level /Game/Menu/Maps/L_MainMenu and its materials in /Game/Menu/Materials.

Run it with Scripts/run_build.ps1 build_menu -WithRHI   (any time; it does not touch /Game/Breakout).
It rebuilds the materials and the level every time.

THE MENU IS A MAP. The game starts on a dark relief map of an invented land (mountains, river valleys, a ragged
coast with bays and islands, the sea in the east). Everything you have not been to yet is hidden under a
drifting fog. The menu (Continue, New Game, Settings, Quit) sits on the left. Continue flies the camera down to
the last place you reached, shows where you are in the story, then loads the mission there.

Most of it is C++ (Source/SecretOfGrifinik), this script only makes the assets the C++ uses:

  GrifinikWorldMap      the map actor: makes the land, the sea, the fog and the markers when the level starts
  GrifinikMenuGameMode  the game mode of L_MainMenu: the camera flights, Continue / New Game, the location card
  GrifinikMenuWidget    the menu on the left (also the pause menu in the mission), Settings
  GrifinikWorldData     THE LIST OF PLACES AND CHECKPOINTS: add a new place or mission there
  GrifinikProgress      the save that remembers where you are (Saved/SaveGames/Progress.sav)
  GrifinikSettings      graphics, mouse and volume settings (Saved/SaveGames/Settings.sav)
  GrifinikPause         the pause menu (P, or Esc in the packaged game) in every mission

Materials (all simple, no textures):

  M_MapTerrain  the land: the colour comes from the mesh (by height), with contour lines, a coastline and a faint grid
  M_MapSide     the dark sides of the map block
  M_MapSea      the sea: a dark see-through sheet with a faint grid, clearer near the coast
  M_MapTable    the dark "table" far below the map
  M_MapFog      the fog of war: two drifting layers; the C++ clears it around the places you have been
  M_MapMarker   the glowing ring and the beam of light over a place you have been (orange, the last one pulses)
  M_MapRoute    the dotted line drawn after the end of a mission

It also adds GrifinikLookModifier to the look actions (/Game/Input/Actions/IA_Look and IA_MouseLook), so the
mouse sensitivity and "invert mouse Y" from Settings work in every mission.
"""

import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bo_lib as L  # noqa: E402
from bo_lib import vec, log, err  # noqa: E402

REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "build_menu_report.txt")
ROOT = "/Game/Menu"
MAT_DIR = ROOT + "/Materials"
MAP_DIR = ROOT + "/Maps"
MAP = MAP_DIR + "/L_MainMenu"
LOOK_ACTIONS = ("/Game/Input/Actions/IA_Look", "/Game/Input/Actions/IA_MouseLook")

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
MEL = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty


# ---------------------------------------------------------------------------
# Material helpers
# ---------------------------------------------------------------------------

def material(name, blend=None, unlit=False, two_sided=False):
    """Creates the material, or empties it if it exists (so the level that uses it can stay loaded)."""
    path = f"{MAT_DIR}/{name}"
    if L.EAL.does_asset_exist(path):
        m = unreal.load_asset(path)
        MEL.delete_all_material_expressions(m)
    else:
        m = L.asset_tools().create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    L.try_set(m, "blend_mode", blend or unreal.BlendMode.BLEND_OPAQUE)
    L.try_set(m, "shading_model", unreal.MaterialShadingModel.MSM_UNLIT if unlit else unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    L.try_set(m, "two_sided", two_sided)
    return m


def node(m, cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        L.try_set(e, k, v)
    return e


def const(m, v, x, y):
    return node(m, unreal.MaterialExpressionConstant, x, y, r=float(v))


def scalar(m, name, v, x, y):
    return node(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=float(v))


def vector(m, name, rgb, x, y):
    return node(m, unreal.MaterialExpressionVectorParameter, x, y, parameter_name=name,
                default_value=unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))


def custom(m, code, inputs, out, x, y, desc="Custom"):
    """HLSL node. inputs: list of (input name, expression, output name of that expression)."""
    c = node(m, unreal.MaterialExpressionCustom, x, y)
    L.try_set(c, "code", code)
    L.try_set(c, "description", desc)
    L.try_set(c, "output_type", {1: unreal.CustomMaterialOutputType.CMOT_FLOAT1, 2: unreal.CustomMaterialOutputType.CMOT_FLOAT2,
                                 3: unreal.CustomMaterialOutputType.CMOT_FLOAT3, 4: unreal.CustomMaterialOutputType.CMOT_FLOAT4}[out])
    ins = []
    for name, _e, _o in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", name)
        ins.append(ci)
    L.try_set(c, "inputs", ins)
    for name, e, o in inputs:
        if not MEL.connect_material_expressions(e, o, c, name):
            err(f"{m.get_name()}: could not connect {e.get_name()}.{o or 'out'} to custom input {name}")
    return c


def link(m, e, out, prop):
    if not MEL.connect_material_property(e, out, prop):
        err(f"{m.get_name()}: could not connect {e.get_name()} to {prop}")


def wire(m, a, a_out, b, b_in):
    if not MEL.connect_material_expressions(a, a_out, b, b_in):
        err(f"{m.get_name()}: could not connect {a.get_name()} to {b.get_name()}.{b_in}")


def finish(m):
    MEL.recompile_material(m)
    MEL.layout_material_expressions(m)
    L.EAL.save_loaded_asset(m, False)


# Small value-noise used by the fog and the sea (a struct, because a Custom node can't declare functions).
NOISE = """
struct FMapNoise
{
    float H(float2 p) { p = frac(p * float2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return frac((p.x + p.y) * p.x); }
    float N(float2 p)
    {
        float2 i = floor(p); float2 f = frac(p); float2 u = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), u.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), u.x), u.y);
    }
    float F(float2 p)
    {
        float s = 0.0; float a = 0.5;
        for (int k = 0; k < 4; k++) { s += a * N(p); p = p * 2.03 + 17.1; a *= 0.5; }
        return s / 0.9375;
    }
};
FMapNoise MN;
"""

# Anti-aliased line: 1 on a line of the grid with spacing 1 (in units of v), about one pixel wide.
LINES = """
struct FMapLines
{
    float L(float v, float width)
    {
        float w = max(fwidth(v), 1e-5);
        float d = abs(frac(v + 0.5) - 0.5);
        return (1.0 - smoothstep(0.5 * w * width, 1.5 * w * width, d)) * saturate(1.6 - 3.0 * w);
    }
};
FMapLines ML;
"""


# ---------------------------------------------------------------------------
# The materials
# ---------------------------------------------------------------------------

def build_terrain():
    m = material("M_MapTerrain")
    vc = node(m, unreal.MaterialExpressionVertexColor, -900, 0)
    wp = node(m, unreal.MaterialExpressionWorldPosition, -900, 200)
    # The mesh stores its colours as sRGB (smooth dark shades); turned back to linear here.
    code = LINES + """
float3 base = pow(saturate(VC), 2.2);
float z = WP.z;
float land = smoothstep(4.0, 14.0, z);
float sea = 1.0 - smoothstep(-14.0, -4.0, z);
// contour lines every 60 cm of height, a stronger one every 300
float minor = ML.L(z / 60.0, 1.0) * land;
float major = ML.L(z / 300.0, 1.4) * land;
float deep = ML.L(z / 150.0, 1.0) * sea;            // faint depth lines under the sea
// the coastline: a thin light line just above sea level
float wz = max(fwidth(z), 1e-3);
float coast = 1.0 - smoothstep(1.0 * wz, 2.5 * wz, abs(z - 6.0));
// faint map grid every 20 m
float2 g = WP.xy / 2000.0;
float grid = max(ML.L(g.x, 1.0), ML.L(g.y, 1.0));
float3 ink = float3(0.20, 0.18, 0.145);
float3 c = base;
c = lerp(c, ink, saturate(minor * 0.30 + major * 0.55 + deep * 0.12));
c = lerp(c, float3(0.30, 0.28, 0.24), coast * 0.65);
c = lerp(c, float3(0.13, 0.15, 0.17), grid * 0.22);
return c;
"""
    col = custom(m, code, [("VC", vc, ""), ("WP", wp, "")], 3, -500, 100, "Map colour, contour lines, grid")
    link(m, col, "", MP.MP_BASE_COLOR)
    # a little light of its own, so the side away from the sun is dark but never black
    amb = scalar(m, "Ambient", 0.30, -500, 350)
    mul = node(m, unreal.MaterialExpressionMultiply, -250, 300)
    wire(m, col, "", mul, "A")
    wire(m, amb, "", mul, "B")
    link(m, mul, "", MP.MP_EMISSIVE_COLOR)
    link(m, const(m, 0.92, -250, 450), "", MP.MP_ROUGHNESS)
    link(m, const(m, 0.15, -250, 550), "", MP.MP_SPECULAR)
    finish(m)
    return m


def build_side():
    m = material("M_MapSide")
    wp = node(m, unreal.MaterialExpressionWorldPosition, -700, 0)
    code = """
// dark rock with faint layers
float l = frac(WP.z / 120.0);
float s = 0.85 + 0.15 * smoothstep(0.0, 0.08, l) * (1.0 - smoothstep(0.9, 1.0, l));
return float3(0.020, 0.021, 0.024) * s;
"""
    col = custom(m, code, [("WP", wp, "")], 3, -400, 0, "Side colour")
    link(m, col, "", MP.MP_BASE_COLOR)
    mul = node(m, unreal.MaterialExpressionMultiply, -200, 200)
    wire(m, col, "", mul, "A")
    wire(m, const(m, 0.5, -400, 250), "", mul, "B")
    link(m, mul, "", MP.MP_EMISSIVE_COLOR)
    link(m, const(m, 0.85, -200, 350), "", MP.MP_ROUGHNESS)
    finish(m)
    return m


def build_sea():
    m = material("M_MapSea", unreal.BlendMode.BLEND_TRANSLUCENT, unlit=True)
    wp = node(m, unreal.MaterialExpressionWorldPosition, -900, 0)
    t = node(m, unreal.MaterialExpressionTime, -900, 200)
    code = NOISE + LINES + """
float2 g = WP.xy / 1000.0;
float grid = max(ML.L(g.x, 1.0), ML.L(g.y, 1.0));
float shimmer = MN.F(WP.xy / 2600.0 + float2(T * 0.006, -T * 0.004));
float3 c = float3(0.009, 0.015, 0.023) * (0.8 + 0.4 * shimmer);
c += float3(0.030, 0.040, 0.050) * grid;
return c;
"""
    col = custom(m, code, [("WP", wp, ""), ("T", t, "")], 3, -500, 0, "Sea colour and grid")
    link(m, col, "", MP.MP_EMISSIVE_COLOR)
    # clearer where the water is shallow (near the coast), so the coast shows through
    df = node(m, unreal.MaterialExpressionDepthFade, -300, 250, fade_distance_default=420.0)
    wire(m, const(m, 0.78, -500, 250), "", df, "Opacity")
    link(m, df, "", MP.MP_OPACITY)
    finish(m)
    return m


def build_table():
    m = material("M_MapTable", unlit=True)
    wp = node(m, unreal.MaterialExpressionWorldPosition, -700, 0)
    code = LINES + """
float r = saturate(length(WP.xy) / 60000.0);
float2 g = WP.xy / 5000.0;
float grid = max(ML.L(g.x, 1.0), ML.L(g.y, 1.0));
float fall = 1.0 - smoothstep(0.0, 1.0, r);
return float3(0.0045, 0.005, 0.006) * (0.35 + 0.65 * fall) + float3(0.010, 0.012, 0.014) * grid * fall;
"""
    col = custom(m, code, [("WP", wp, "")], 3, -400, 0, "Table colour")
    link(m, col, "", MP.MP_EMISSIVE_COLOR)
    finish(m)
    return m


def build_fog():
    m = material("M_MapFog", unreal.BlendMode.BLEND_TRANSLUCENT, unlit=True)
    vc = node(m, unreal.MaterialExpressionVertexColor, -1000, 0)
    wp = node(m, unreal.MaterialExpressionWorldPosition, -1000, 200)
    t = node(m, unreal.MaterialExpressionTime, -1000, 350)
    # vertex colour: R = which layer (0 low and thick, 1 high and thin), A = how thick here (set by the C++)
    shape_code = NOISE + """
float up = step(0.5, Layer);
float2 drift = lerp(float2(-0.55, 0.62), float2(0.78, 0.30), up) * T * lerp(0.020, 0.012, up);
float2 p = WP.xy / lerp(3200.0, 5200.0, up) + drift + up * 7.3;
float n = MN.F(p);
float n2 = MN.F(p * 2.6 - drift * 1.7 + 3.1);
float d = saturate(0.58 + 1.05 * (n - 0.5) + 0.45 * (n2 - 0.5));
return d;
"""
    shape = custom(m, shape_code, [("Layer", vc, "R"), ("WP", wp, ""), ("T", t, "")], 1, -650, 200, "Drifting fog")
    a = node(m, unreal.MaterialExpressionMultiply, -400, 250)
    wire(m, vc, "A", a, "A")
    wire(m, shape, "", a, "B")
    df = node(m, unreal.MaterialExpressionDepthFade, -200, 250, fade_distance_default=380.0)
    wire(m, a, "", df, "Opacity")
    link(m, df, "", MP.MP_OPACITY)
    col_code = """
float3 low = lerp(float3(0.036, 0.042, 0.052), float3(0.095, 0.105, 0.120), D);
float3 high = lerp(float3(0.046, 0.052, 0.062), float3(0.115, 0.125, 0.140), D);
return lerp(low, high, step(0.5, Layer));
"""
    col = custom(m, col_code, [("Layer", vc, "R"), ("D", shape, "")], 3, -400, 0, "Fog colour")
    link(m, col, "", MP.MP_EMISSIVE_COLOR)
    finish(m)
    return m


def build_marker():
    m = material("M_MapMarker", unreal.BlendMode.BLEND_ADDITIVE, unlit=True, two_sided=True)
    # the marker is a glow drawn over the map: a hillside next to it must not cut its rings
    L.try_set(m, "disable_depth_test", True)
    vc = node(m, unreal.MaterialExpressionVertexColor, -900, 0)
    t = node(m, unreal.MaterialExpressionTime, -900, 150)
    color = vector(m, "Color", (1.0, 0.42, 0.10), -900, 250)
    inten = scalar(m, "Intensity", 6.0, -900, 400)
    pulse = scalar(m, "Pulse", 0.0, -900, 500)
    code = """
float beat = 1.0 + Pulse * (0.55 * sin(T * 2.6) - 0.1);
return Color * Intensity * A * beat;
"""
    col = custom(m, code, [("Color", color, ""), ("Intensity", inten, ""), ("Pulse", pulse, ""), ("A", vc, "A"),
                           ("T", t, "")], 3, -500, 200, "Marker glow")
    link(m, col, "", MP.MP_EMISSIVE_COLOR)
    finish(m)
    return m


def build_route():
    m = material("M_MapRoute", unreal.BlendMode.BLEND_TRANSLUCENT, unlit=True, two_sided=True)
    vc = node(m, unreal.MaterialExpressionVertexColor, -900, 0)
    uv = node(m, unreal.MaterialExpressionTextureCoordinate, -900, 150)
    color = vector(m, "Color", (1.0, 0.55, 0.22), -900, 300)
    reveal = scalar(m, "Reveal", 1.0, -900, 450)
    fade = scalar(m, "Fade", 1.0, -900, 550)
    # UV.x = how far along the line (0 at the place, 1 far out at sea), UV.y = across a dash
    op_code = """
float drawn = saturate((Reveal - UV.x) / 0.025);
float across = 1.0 - pow(abs(UV.y * 2.0 - 1.0), 3.0);
return saturate(A * Fade * drawn * across);
"""
    op = custom(m, op_code, [("UV", uv, ""), ("A", vc, "A"), ("Reveal", reveal, ""), ("Fade", fade, "")], 1,
                -500, 300, "Line drawn so far")
    link(m, op, "", MP.MP_OPACITY)
    mul = node(m, unreal.MaterialExpressionMultiply, -300, 100)
    wire(m, color, "", mul, "A")
    wire(m, const(m, 2.4, -500, 100), "", mul, "B")
    link(m, mul, "", MP.MP_EMISSIVE_COLOR)
    finish(m)
    return m


def build_materials():
    L.ensure_dir(MAT_DIR)
    mats = {}
    for fn in (build_terrain, build_side, build_sea, build_table, build_fog, build_marker, build_route):
        try:
            mm = fn()
            mats[mm.get_name()] = mm
            log(f"material {mm.get_name()}")
        except Exception:
            import traceback
            err(f"{fn.__name__}: " + traceback.format_exc())
    L.save_dir(MAT_DIR)
    return mats


# ---------------------------------------------------------------------------
# Look settings in every mission
# ---------------------------------------------------------------------------

def add_look_modifier():
    for path in LOOK_ACTIONS:
        ia = unreal.load_asset(path)
        if ia is None:
            err(f"{path} not found (mouse sensitivity / invert Y will not apply to it)")
            continue
        mods = [x for x in list(ia.get_editor_property("modifiers")) if not isinstance(x, unreal.GrifinikLookModifier)]
        mods.append(unreal.new_object(unreal.GrifinikLookModifier, ia))
        ia.set_editor_property("modifiers", mods)
        L.EAL.save_loaded_asset(ia, False)
        log(f"{path}: modifiers {[type(x).__name__ for x in ia.get_editor_property('modifiers')]}")


# ---------------------------------------------------------------------------
# The level
# ---------------------------------------------------------------------------

def spawn(cls, loc, rot=(0.0, 0.0, 0.0), label=None, folder=None):
    a = EAS.spawn_actor_from_class(cls, vec(*loc), unreal.Rotator(roll=rot[2], pitch=rot[1], yaw=rot[0]))
    if not a:
        raise RuntimeError(f"could not spawn {cls}")
    if label:
        a.set_actor_label(label)
    if folder:
        a.set_folder_path(folder)
    return a


def new_level():
    if L.EAL.does_asset_exist(MAP):
        # reuse it (it is the editor's startup map, which can't be deleted while loaded)
        if not LES.load_level(MAP):
            raise RuntimeError("could not load " + MAP)
        keep = (unreal.WorldSettings,)
        actors = [a for a in EAS.get_all_level_actors() if not isinstance(a, keep)]
        EAS.destroy_actors(actors)
        log(f"cleared {len(actors)} old actors")
        return
    L.ensure_dir(MAP_DIR)
    try:
        ok = LES.new_level(MAP, False)
    except TypeError:
        ok = LES.new_level(MAP)
    if not ok:
        raise RuntimeError("new_level failed")


def directional(label, yaw, pitch, intensity, rgb, shadows, priority):
    a = spawn(unreal.DirectionalLight, (0, 0, 4000), (yaw, pitch, 0.0), label, "Lights")
    c = a.get_component_by_class(unreal.DirectionalLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    L.set_props(c, intensity=float(intensity), light_color=unreal.Color(r=rgb[0], g=rgb[1], b=rgb[2], a=255),
                cast_shadows=shadows)
    # with two directional lights Unreal wants to know which one lights the see-through things (the sea, the fog)
    L.set_props(c, forward_shading_priority=int(priority))
    if shadows:
        # the camera looks at the map from far away: shadows must reach that far
        L.set_props(c, dynamic_shadow_distance_movable_light=90000.0, dynamic_shadow_cascades=4,
                    cascade_distribution_exponent=2.0)
    return a


def build_level(mats):
    new_level()
    m = spawn(unreal.GrifinikWorldMap, (0, 0, 0), label="WorldMap")
    for prop, name in (("terrain_material", "M_MapTerrain"), ("side_material", "M_MapSide"), ("sea_material", "M_MapSea"),
                       ("table_material", "M_MapTable"), ("fog_material", "M_MapFog"),
                       ("marker_material", "M_MapMarker"), ("route_material", "M_MapRoute")):
        if name in mats:
            L.try_set(m, prop, mats[name])
        else:
            err(f"WorldMap.{prop}: {name} is missing")
    # A low evening sun from the west-north-west (from the left of the screen, a little behind the hills):
    # long shadows give the relief its shape. A faint cold light from the other side fills the shadows a little.
    directional("Sun", 108.0, -19.0, 5.0, (255, 226, 190), True, 1)
    directional("Fill", -72.0, -35.0, 0.45, (150, 175, 220), False, 0)
    spawn(unreal.PlayerStart, (0, 0, 3000), label="PlayerStart")

    # The look for the editor viewport (the menu camera has the same settings in GrifinikMenuGameMode.cpp).
    ppv = spawn(unreal.PostProcessVolume, (0, 0, 2000), label="PostProcess", folder="Lights")
    L.set_props(ppv, unbound=True)
    s = ppv.get_editor_property("settings")
    for k, v in (("override_auto_exposure_method", True), ("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL),
                 ("override_auto_exposure_apply_physical_camera_exposure", True),
                 ("auto_exposure_apply_physical_camera_exposure", False),
                 ("override_auto_exposure_bias", True), ("auto_exposure_bias", 0.0),
                 ("override_vignette_intensity", True), ("vignette_intensity", 0.85),
                 ("override_bloom_intensity", True), ("bloom_intensity", 0.85),
                 ("override_dynamic_global_illumination_method", True),
                 ("dynamic_global_illumination_method", unreal.DynamicGlobalIlluminationMethod.NONE),
                 ("override_reflection_method", True), ("reflection_method", unreal.ReflectionMethod.NONE)):
        try:
            s.set_editor_property(k, v)
        except Exception as e:
            err(f"post process {k}: {e}")
    L.set_props(ppv, settings=s)

    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    ws = world.get_world_settings()
    L.set_props(ws, default_game_mode=unreal.GrifinikMenuGameMode.static_class())

    if not LES.save_current_level():
        err("save_current_level returned False")
    log("level built: " + ", ".join(a.get_actor_label() for a in EAS.get_all_level_actors()
                                    if not isinstance(a, unreal.WorldSettings)))


AT_SEA = ("offshore",)   # places of GrifinikWorldData.cpp that are not on land


def check():
    """A few checks on what was built."""
    for name in ("M_MapTerrain", "M_MapSide", "M_MapSea", "M_MapTable", "M_MapFog", "M_MapMarker", "M_MapRoute"):
        if not L.EAL.does_asset_exist(f"{MAT_DIR}/{name}"):
            err(f"{name} was not saved")
    if not L.EAL.does_asset_exist(MAP):
        err("L_MainMenu was not saved")
    # every place must be on land (above the sea), and a little inland from the coast; the platform must stand in open sea
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for loc in unreal.GrifinikTestLibrary.get_all_location_ids():
        r = unreal.GrifinikTestLibrary.get_location_info(world, loc)   # (position, ground, height) or None
        ok = r is not None
        pos, _ground, h = r[-3:] if ok else (unreal.Vector2D(0, 0), None, 0.0)
        name = unreal.GrifinikTestLibrary.get_location_name(loc)
        around = [unreal.GrifinikTestLibrary.get_map_height(pos.x + 0.04 * dx, pos.y + 0.04 * dy)
                  for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        what = f"height {h:.3f}, around it {min(around):.3f} to {max(around):.3f}"
        log(f"place {loc} '{name}' at {pos.x:.2f}, {pos.y:.2f}: {what}")
        if str(loc) in AT_SEA:
            if not ok or h >= -0.02 or max(around) >= 0.0:
                err(f"place {loc} is not in the open sea ({what})")
        elif not ok or h <= 0.02 or min(around) <= 0.0:
            err(f"place {loc} is not inland ({what})")


def main():
    try:
        with L.tool_raising_exceptions():
            L.open_blank_map()
            mats = build_materials()
            add_look_modifier()
            build_level(mats)
            check()
    except Exception:
        import traceback
        err("FATAL: " + traceback.format_exc())
    L.report(REPORT)


main()
