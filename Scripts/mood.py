"""The look of Missions 1 and 2 that Alex asked for on 2 Jan 2027 ("Better graphics"): fog that catches the light, wet
floors with puddles, a storm sky, rain that splashes, dust in the air, turning alarm lamps, glow and colours.

Everything that belongs to this look is in this file, so the lamps and walls of the level scripts stay as they are.

    .\\Scripts\\run_build.ps1 mood -Phase materials -WithRHI -Offscreen     # once, and when a material below changed
    .\\Scripts\\run_build.ps1 mood -Phase breakout                          # puts it onto the saved Mission 1, no rebuild needed
    .\\Scripts\\run_build.ps1 mood -Phase offshore                          # the same for Mission 2
    .\\Scripts\\run_build.ps1 mood -Phase breakout,offshore

build_breakout and build_offshore call apply() at their end, so a rebuilt level has the look too. It can run again and again:
every number is set new, nothing is added twice. To tune the look, change the numbers in LOOK and run the phase again.
Single parts for comparing (fog, sky, wet, rain, dust, beacons, colours): $env:MOOD_ONLY = "fog,colours"; the others stay as they are.

Mission 3 has no rain and is not touched here (its light: MOOD in build_city.py).
Volumetric fog belongs to the shadow quality: off on Low and Medium (the plain fog stays), cheap on High, finer on Epic.
Writes Saved/mood_report.txt; it should say ERRORS (0).
"""

import os
import random
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bo_lib as L  # noqa: E402
from bo_lib import err, log, vec  # noqa: E402

ROOT = "/Game/Art/Mood"
ENV_MAT = "/Game/Art/Env/Materials"
SRC = os.path.join(HERE, "..", "ArtSource", "Mood")
REPORT = os.path.abspath(os.path.join(HERE, "..", "Saved", "mood_report.txt"))
MAPS = {"breakout": "/Game/Breakout/Maps/L_Breakout", "offshore": "/Game/Offshore/Maps/L_Offshore"}
PLANE = "/Engine/BasicShapes/Plane.Plane"
RAIN_SOUND = "/Game/Breakout/Audio/S_Rain"

YARD = (4300.0, -10200.0, 7500.0, -5400.0)          # Mission 1's yard (OUTSIDE_RECT in build_breakout.py): x0, y0, x1, y1
DECK = (-2600.0, -2200.0, 2600.0, 2200.0)           # Mission 2's deck
ROOFS = ((900.0, -600.0, 2000.0, 600.0), (-800.0, 700.0, 1400.0, 2200.0))       # dry under them: TOWER and HANGAR in build_offshore.py

# ---------------------------------------------------------------------------------------------------- the numbers
# fog: density (the plain fog, far away), thicker (so many times as thick near you, where the lamps light it), reach of that part in cm,
#      forward (how much brighter a lamp glows when you look towards it, 0 to 1), its own faint glow
# lights: start of the label -> (how strongly the fog shows this light, lumens or None = as the level script made it)
# wet: label -> puddles (part of the floor), film (how wet the rest is), rain (rings in the puddles)
# colours: exposure below 0 = darker; saturation; contrast; colour of the dark and of the bright parts; glow; grain; dark corners
LOOK = {
    "breakout": {
        "fog": {"density": 0.035, "thicker": 6.0, "falloff": 0.03, "reach": 6000.0, "forward": 0.45, "start": 0.0,
                "far": (0.006, 0.008, 0.012), "own": (0.0, 0.0, 0.0), "cutoff": 25000.0},
        "lights": {"Light_Main_": (0.5, None), "Light_AlarmFill_": (0.3, None), "Light_Alarm_": (1.6, 850.0), "Light_LiftTop": (1.0, None),
                   "Light_Outside_": (0.4, 1500.0), "Light_Flood_0": (1.6, 14000.0), "Light_Flood_1": (1.6, 14000.0),
                   "Light_Flood_2": (0.7, 3000.0), "Light_Flood_3": (0.7, 3000.0)},
        "sky": {"label": "NightSky", "moon": (0.55, -0.62, 0.42), "glow": 1.0},
        "wet": {"Floor_Facility": (0.13, 0.35, 0.0), "Floor_West": (0.05, 0.30, 0.0),
                **{n: (0.42, 0.9, 1.0) for n in ("Outside_Ground", "Helipad", "Helipad_Ring", "Helipad_H_L", "Helipad_H_R", "Helipad_H_M")}},
        "roofs": (),
        "colours": {"exposure": -0.35, "saturation": 0.92, "contrast": 1.08, "shadows": (0.93, 1.0, 1.07), "lights": (1.04, 1.0, 0.95),
                    "bloom": 0.9, "grain": 0.15, "vignette": 0.6},
    },
    "offshore": {
        "fog": {"density": 0.03, "thicker": 6.0, "falloff": 0.05, "reach": 7000.0, "forward": 0.5, "start": 0.0,
                "far": (0.012, 0.016, 0.024), "own": (0.0, 0.0, 0.0), "cutoff": 55000.0},
        "lights": {"Light_Flood0": (2.0, 14000.0), "Light_Flood1": (2.0, 14000.0), "Light_Flood2": (0.7, 2500.0), "Light_Flood3": (0.7, 2500.0),
                   "Light_Flood4": (1.3, None), "Light_Flood5": (0.6, None), "Light_Walk": (0.9, None), "Light_TowerDoor": (1.5, None),
                   "Light_HangarDoor": (1.5, None), "Light_HangarSide": (1.0, None), "Light_Hangar": (0.5, None), "Light_Pad_Green": (1.5, None),
                   "Light_HallGeneral": (2.5, None), "Light_HallWindow": (1.5, None), "Light_HallRed": (1.2, None), "Light_MapTable": (1.5, None),
                   "Light_Hall": (0.5, None), "Light_Cor": (0.6, None), "Light_Armory": (0.3, None), "Light_Range": (0.3, None), "Light_": (0.6, None),
                   "Moon": (0.3, None)},
        "sky": {"label": "Mood_Sky", "moon": (-0.80, 0.35, 0.40), "glow": 1.0},
        "wet": {"Deck_Slab": (0.42, 1.0, 1.0), "Helipad": (0.34, 1.0, 1.0), "Train_Mat": (0.30, 1.0, 1.0), "In_Floor": (0.0, 0.35, 0.0)},
        "roofs": ROOFS,
        "colours": {"exposure": -0.25, "saturation": 0.92, "contrast": 1.08, "shadows": (0.91, 0.98, 1.10), "lights": (1.06, 1.0, 0.93),
                    "bloom": 0.9, "grain": 0.15, "vignette": 0.6},
    },
}
# the alarm of Mission 1: these red lamps get a beam that turns, where SCP-682 hunts you (grid cells of build_breakout.py, column and row)
BEACONS = ((28, 20), (22, 20), (16, 20), (18, 22), (14, 24), (12, 20), (24, 8), (24, 4))
BEACON = {"lumens": 5200.0, "cone": 25.0, "reach": 1300.0, "fog": 3.5, "pitch": -13.0, "turns": 150.0}       # turns: degrees per second


def wants(part):
    only = os.environ.get("MOOD_ONLY", "").replace(" ", "")
    return not only or part in only.split(",")


# ---------------------------------------------------------------------------------------------------- materials
# Which part of the floor is under water? One seamless noise, evenly spread from 0 to 1, so "0.4" really is four tenths of the floor.
# returns (puddle, damp, open sky)
WATER_CODE = """float up = step(0.7, N.z);
float2 q = max(A0.xy - P.xy, P.xy - A1.xy), r = max(B0.xy - P.xy, P.xy - B1.xy);
float sky = smoothstep(-90, 50, max(q.x, q.y)) * smoothstep(-90, 50, max(r.x, r.y));
float some = Level * sky * lerp(0.35, 1.65, B.r);
float pud = smoothstep(0.0, 0.035, some - A.b) * up;
float damp = saturate(smoothstep(-0.22, 0.0, some - A.b) * step(0.001, Level) + Film * sky * (0.45 + 0.55 * B.g)) * up;
return float3(pud, damp, sky);"""
WET_COLOUR_CODE = """float3 c = lerp(T * Tint, Tint, Flat);
return c * lerp(1.0, 0.62, W.y) * lerp(1.0, 0.55, W.x);"""
WET_ROUGH_CODE = """float r = lerp(M.g * RS, 0.5, Flat);
r = lerp(r, min(r, 0.27), W.y * 0.85);
return lerp(r, 0.055, W.x);"""
# rings of falling drops: three sheets of drops, only near you and only where water stands
RINGS_CODE = """float2 s = 0;
float near = saturate(1.3 - D / 1100.0) * W.x * W.z * Rain;
if (near > 0.01) {
  for (int i = 0; i < 3; i++) {
    float2 p = P.xy / (19.0 + 6.0 * i) + 17.3 * i, c = floor(p);
    float3 h = frac(sin(float3(dot(c, float2(127.1, 311.7)), dot(c, float2(269.5, 183.3)), dot(c, float2(419.2, 371.9)))) * 437.5853);
    float t = frac(T * (0.9 + 0.35 * h.x) + h.z);
    float2 d = p - c - 0.3 - 0.4 * h.xy;
    float r = length(d), w = (r - t * 0.34) * 46.0;
    s += d / max(r, 0.001) * sin(w) * exp(-w * w * 0.10) * (1 - t) * smoothstep(0.34, 0.24, r);
  }
}
return float3(s * 0.34 * near, 0);"""
WET_NORMAL_CODE = "return normalize(lerp(Wn, N, 0.96 * W.x) + Rings);"

# the storm: three sheets of cloud that drift over each other, a moon behind them, haze at the horizon, and lightning inside
CLOUD_UV_CODE = """float3 d = -normalize(V);
return d.xy / (max(d.z, 0.0) + 0.22) * Size + T * Wind.xy;"""
SKY_CODE = """float3 d = -normalize(V);
float thick = smoothstep(0.20, 0.72, A * 0.50 + B * 0.32 + F * 0.18);
float3 c = lerp(Bright, Dark, thick);
float m = saturate(dot(d, normalize(Moon)));
c += MoonColour * (pow(m, 10) * 0.22 + pow(m, 90) * 0.6) * (1 - 0.88 * thick);
c = lerp(c, Haze, exp(-max(d.z, 0.0) * 7.5));
c += Flash * float3(0.75, 0.85, 1.0) * (0.10 + 0.75 * pow(saturate(-d.x * 0.9 + 0.1), 4)) * (1 - 0.75 * thick) * smoothstep(-0.02, 0.12, d.z);
return c * Glow;"""

# small things in the air: every instance is a picture that always faces you. Its numbers: 0-2 where it is, 3 its own random number.
FACE = "float3 to = normalize(Eye - c), right = normalize(cross(float3(0, 0, 1), to));\n"
SPLASH_PLACE = """float k = T * 1.7 + R * 7.31, n = floor(k), t = k - n;
float2 h = frac(sin(float2(n * 12.9898 + R * 78.233, n * 39.346 + R * 11.135)) * 437.5853) - 0.5;
float3 c = C + float3(h * 90.0, 0);
""" + FACE + """return c + right * (UV.x - 0.5) * 11.0 + float3(0, 0, 1) * ((1 - UV.y) * 8.0 - 0.3) - P;"""
SPLASH_SHAPE = """float t = frac(T * 1.7 + R * 7.31), a = 0;
float2 q = float2((UV.x - 0.5) * 11.0, (1 - UV.y) * 8.0);
for (int i = 0; i < 5; i++) {
  float h = frac(R * 91.7 + i * 0.618);
  float2 p = float2((i - 2 + h * 0.8) * 2.2 * (0.25 + t), (3.0 + 4.0 * h) * 4 * t * (1 - t) * (1.1 - 0.1 * i * h));
  a += smoothstep(0.55, 0.05, length(q - p));
}
a += 0.6 * smoothstep(0.9, 0.0, q.y) * smoothstep(0.8, 0.0, abs(abs(q.x) - 4.5 * t));
return 0.6 * saturate(a) * (1 - t) * saturate(1.4 - D / 1600.0) * smoothstep(40, 120, D);"""
DUST_PLACE = """float3 c = C + float3(sin(T * 0.11 + R * 40), cos(T * 0.13 + R * 70), sin(T * 0.07 + R * 90)) * 45.0;
""" + FACE + """float s = lerp(0.35, 0.95, R) * (1 + length(Eye - c) * 0.0012);
return c + right * (UV.x - 0.5) * s + cross(to, right) * (UV.y - 0.5) * s - P;"""
DUST_SHAPE = """float r = length(UV - 0.5) * 2;
return 0.5 * smoothstep(1.0, 0.1, r) * smoothstep(60, 160, D) * saturate(1.5 - D / 700.0);"""
RAIN_PLACE = """float3 c = C + float3(0, 0, 125.0 - 250.0 * frac(T * (4.6 + 1.2 * R) + R * 13.7));
""" + FACE + """float w = max(0.30, length(Eye - c) * 0.00085);
return c + right * (UV.x - 0.5) * w + (float3(0.06, 0.02, 1)) * (UV.y - 0.5) * 34.0 - P;"""
RAIN_SHAPE = """float t = frac(T * (4.6 + 1.2 * R) + R * 13.7);
return 0.34 * smoothstep(1, 0.2, abs(UV.x - 0.5) * 2) * smoothstep(1, 0.5, abs(UV.y - 0.5) * 2) * smoothstep(150, 350, D) * smoothstep(0, 0.1, t) * smoothstep(1, 0.9, t);"""


def graphs():
    """import_env's helper for writing materials, told to write into this look's own folder."""
    import import_env as E
    E.MAT, E.TEX = ROOT + "/Materials", ROOT + "/Textures"
    return E


def noise(E, g, name, uv):
    return g.texture(name, unreal.load_asset(f"{ROOT}/Textures/T_Mood_Noise_M"), E.ST.SAMPLERTYPE_MASKS, uv)


def place(g):
    """Where the pixel is, as plain numbers."""
    p = g.node("TruncateLWC", -1500)
    g.link(g.node("WorldPosition", -1700), "", p, "")
    return p


def wet_material(E):
    F1, F2, F3 = (getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{i}") for i in (1, 2, 3))
    env_tex = "/Game/Art/Env/Textures/T_Tile_DeckPlate_"
    g = E.Graph("M_WetFloor", tangent_space_normal=False, used_with_instanced_static_meshes=True)
    p, n, t, d = place(g), g.node("VertexNormalWS", -1500), g.node("Time", -1500), g.node("PixelDepth", -1500)
    size = g.op("AppendVector", (g.op("AppendVector", (g.scalar("TileX", 200), ""), (g.scalar("TileY", 200), ""), -1100), ""), (g.scalar("OffsetZ", 0), ""), -1000)
    uv = g.custom(E.UV_CODE, F2, [("P", p, ""), ("N", n, ""), ("S", size, "")], "World UV")
    bc = g.texture("BC", unreal.load_asset(env_tex + "BC"), E.ST.SAMPLERTYPE_COLOR, uv)
    nm = g.texture("N", unreal.load_asset(env_tex + "N"), E.ST.SAMPLERTYPE_NORMAL, uv)
    orm = g.texture("ORM", unreal.load_asset(env_tex + "ORM"), E.ST.SAMPLERTYPE_MASKS, uv)
    a = noise(E, g, "Noise", g.custom("return P.xy / 1130.0;", F2, [("P", p, "")], "Puddles, 11 m"))
    b = noise(E, g, "Noise2", g.custom("return P.xy / 3970.0 + 0.37;", F2, [("P", p, "")], "Where more of them are, 40 m"))
    far = (-999999.0, -999999.0, 0.0)
    rects = [(k, g.vector(f"Roof{k}", far), "") for k in ("A0", "A1", "B0", "B1")]
    w = g.custom(WATER_CODE, F3, [("P", p, ""), ("N", n, ""), ("A", a, "RGB"), ("B", b, "RGB"), *rects, ("Level", g.scalar("Puddles", 0.3), ""),
                                  ("Film", g.scalar("Film", 0.5), "")], "Puddles, damp, open sky")
    flat, tint = g.scalar("Flat", 0.0), g.vector("Tint", (1, 1, 1))
    base = g.custom(WET_COLOUR_CODE, F3, [("T", bc, "RGB"), ("Tint", tint, ""), ("Flat", flat, ""), ("W", w, "")], "Wet is darker")
    rough = g.custom(WET_ROUGH_CODE, F1, [("M", orm, "RGB"), ("RS", g.scalar("RoughnessScale", 1.0), ""), ("Flat", flat, ""), ("W", w, "")], "Wet shines")
    rings = g.custom(RINGS_CODE, F3, [("P", p, ""), ("T", t, ""), ("D", d, ""), ("W", w, ""), ("Rain", g.scalar("Rain", 0.0), "")], "Rings of the drops")
    wn = g.custom(E.NORMAL_CODE, F3, [("T", nm, "RGB"), ("N", n, ""), ("K", g.scalar("NormalStrength", 1.0), "")], "World normal")
    wn = g.custom(WET_NORMAL_CODE, F3, [("Wn", wn, ""), ("N", n, ""), ("W", w, ""), ("Rings", rings, "")], "Water is flat")
    metal = g.custom("return M.b * (1 - W.x) * (1 - Flat);", F1, [("M", orm, "RGB"), ("W", w, ""), ("Flat", flat, "")], "Water is no metal")
    for node, prop in ((base, E.MP.MP_BASE_COLOR), (rough, E.MP.MP_ROUGHNESS), (metal, E.MP.MP_METALLIC), (wn, E.MP.MP_NORMAL)):
        g.out(node, "", prop)
    g.out(orm, "R", E.MP.MP_AMBIENT_OCCLUSION)
    return g.done()


def sky_material(E):
    F2, F3 = (getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{i}") for i in (2, 3))
    g = E.Graph("M_StormSky", shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    v, t = g.node("CameraVectorWS", -1500), g.node("Time", -1500)
    sheets = [noise(E, g, f"Cloud{i}", g.custom(CLOUD_UV_CODE, F2, [("V", v, ""), ("T", t, ""), ("Size", g.scalar(f"Size{i}", s), ""), ("Wind", g.vector(f"Wind{i}", w), "")], "Clouds"))
              for i, s, w in ((1, 0.085, (0.0024, 0.0011, 0)), (2, 0.23, (0.0052, 0.0014, 0)), (3, 0.71, (0.0110, 0.0040, 0)))]
    try:
        flash = g.node("CollectionParameter", -700)
        flash.set_editor_property("collection", unreal.load_asset(ENV_MAT + "/MPC_Weather"))       # (the director of Mission 2 sets it when lightning strikes)
        flash.set_editor_property("parameter_name", "SeaFlash")
    except Exception as e:  # noqa: BLE001
        err(f"M_StormSky: no MPC_Weather, the clouds stay dark in lightning: {e}")
        flash = g.scalar("Flash", 0.0)
    colours = [(k, g.vector(k, c), "") for k, c in (("Bright", (0.034, 0.045, 0.070)), ("Dark", (0.0075, 0.010, 0.017)), ("Haze", (0.026, 0.034, 0.052)),
                                                    ("MoonColour", (0.20, 0.24, 0.33)), ("Moon", (0.5, 0.5, 0.5)))]
    c = g.custom(SKY_CODE, F3, [("V", v, ""), ("A", sheets[0], "R"), ("B", sheets[1], "G"), ("F", sheets[2], "G"), *colours, ("Flash", flash, ""), ("Glow", g.scalar("Glow", 1.0), "")], "Storm sky")
    g.out(c, "", E.MP.MP_EMISSIVE_COLOR)
    return g.done()


def sprite_material(E, name, where, shape, colour):
    """One picture per instance, moved and turned to you by the graphics card: nothing ticks."""
    F1, F3 = (getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{i}") for i in (1, 3))
    g = E.Graph(name, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True, used_with_instanced_static_meshes=True,
                translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    p, eye = place(g), g.node("TruncateLWC", -1500)
    g.link(g.node("CameraPositionWS", -1700), "", eye, "")
    c = g.node("PerInstanceCustomData3Vector", -1500, data_index=0, const_default_value=unreal.LinearColor(0, 0, 0, 1))
    r = g.node("PerInstanceCustomData", -1500, data_index=3, const_default_value=0.5)
    t, uv = g.node("Time", -1500), g.node("TextureCoordinate", -1500)
    move = g.custom(where, F3, [("P", p, ""), ("Eye", eye, ""), ("C", c, ""), ("R", r, ""), ("T", t, ""), ("UV", uv, "")], "Where it is now, facing you")
    seen = g.custom(shape, F1, [("UV", uv, ""), ("R", r, ""), ("T", t, ""), ("D", g.node("PixelDepth", -1500), "")], "Its shape")
    g.out(g.vector("Colour", colour), "", E.MP.MP_BASE_COLOR)
    g.out(g.op("Multiply", (seen, ""), (g.scalar("Strength", 1.0), "")), "", E.MP.MP_OPACITY)
    g.out(move, "", E.MP.MP_WORLD_POSITION_OFFSET)
    return g.done()


def make_materials():
    E = graphs()
    for d in (ROOT, E.MAT, E.TEX):
        L.ensure_dir(d)
    picture = os.path.join(SRC, "T_Mood_Noise_M.png")
    E.tasks([(os.path.abspath(picture), E.TEX, "T_Mood_Noise_M")])
    t = unreal.load_asset(f"{E.TEX}/T_Mood_Noise_M")
    if not isinstance(t, unreal.Texture2D):
        raise RuntimeError("T_Mood_Noise_M was not imported")
    for k, v in (("compression_settings", unreal.TextureCompressionSettings.TC_MASKS), ("srgb", False), ("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)):
        t.set_editor_property(k, v)
    L.EAL.save_loaded_asset(t, only_if_is_dirty=False)
    wet_material(E)
    sky_material(E)
    sprite_material(E, "M_Splash", SPLASH_PLACE, SPLASH_SHAPE, (0.75, 0.82, 0.90))
    sprite_material(E, "M_Dust", DUST_PLACE, DUST_SHAPE, (0.80, 0.76, 0.68))
    sprite_material(E, "M_Streaks", RAIN_PLACE, RAIN_SHAPE, (0.75, 0.82, 0.90))
    for e in E.ERRORS:
        err(e)


# ---------------------------------------------------------------------------------------------------- putting it on
def mine(name):
    return unreal.load_asset(f"{ROOT}/Materials/{name}") if L.EAL.does_asset_exist(f"{ROOT}/Materials/{name}") else None


def everybody():
    return list(unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors())


def spawn(cls, at, label, folder="Mood"):
    a = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(cls, vec(*at), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    return a


def fog(M, actors):
    F = M["fog"]
    a = actors.get("StormFog") or actors.get("Mood_Fog") or spawn(unreal.ExponentialHeightFog, (0, 0, 0), "Mood_Fog")
    c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
    L.set_props(c, fog_density=F["density"], fog_height_falloff=F["falloff"], start_distance=F["start"], fog_cutoff_distance=F["cutoff"],
                fog_inscattering_luminance=unreal.LinearColor(*F["far"], 1.0), enable_volumetric_fog=True, volumetric_fog_scattering_distribution=F["forward"],
                volumetric_fog_extinction_scale=F["thicker"], volumetric_fog_distance=F["reach"], volumetric_fog_emissive=unreal.LinearColor(*F["own"], 1.0),
                volumetric_fog_albedo=unreal.Color(r=235, g=240, b=255, a=255))


def lights(M, actors):
    """How strongly the fog shows every lamp, and a few that are stronger or weaker than the level script made them."""
    rules = sorted(M["lights"].items(), key=lambda kv: -len(kv[0]))       # the longest name that fits counts
    used, n = set(), 0
    for label, a in actors.items():
        rule = next(((k, v) for k, v in rules if label.startswith(k)), None)
        c = a.get_component_by_class(unreal.LightComponent) if rule else None
        if c is None:
            continue
        name, (shown, lumens) = rule
        used.add(name)
        n += 1
        L.set_props(c, volumetric_scattering_intensity=shown, cast_volumetric_shadow=True)
        if lumens is not None:
            L.set_props(c, intensity=lumens)
    if len(M["lights"]) - len(used) > 1:
        err(f"no lamp for {sorted(set(M['lights']) - used)}: the labels changed")
    log(f"mood: {n} lamps show in the fog")


def sky(M, actors):
    S, storm = M["sky"], mine("M_StormSky")
    if storm is None:
        return
    a = actors.get(S["label"])
    if a is None:
        a = spawn(unreal.StaticMeshActor, (0, 0, 0), S["label"])
        c = a.static_mesh_component
        c.set_static_mesh(unreal.load_asset(L.SPHERE))
        c.set_collision_profile_name("NoCollision")
        a.set_actor_scale3d(vec(1300, 1300, 1300))
        L.set_props(c, cast_shadow=False, affect_dynamic_indirect_lighting=False, affect_distance_field_lighting=False, can_ever_affect_navigation=False)
    name = "MI_StormSky_" + S["label"]
    look = instance(name, storm, {"Glow": S["glow"]}, {"Moon": S["moon"]})
    a.get_component_by_class(unreal.StaticMeshComponent).set_material(0, look)


def instance(name, parent, numbers, colours, pictures=None):
    mel, path = unreal.MaterialEditingLibrary, f"{ROOT}/Materials/{name}"
    mi = unreal.load_asset(path) if L.EAL.does_asset_exist(path) else \
        L.asset_tools().create_asset(name, f"{ROOT}/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    for k, v in numbers.items():
        mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
    for k, v in colours.items():
        mel.set_material_instance_vector_parameter_value(mi, k, v if isinstance(v, unreal.LinearColor) else unreal.LinearColor(*[float(x) for x in v], 1.0))
    for k, v in (pictures or {}).items():
        mel.set_material_instance_texture_parameter_value(mi, k, v)
    mel.update_material_instance(mi)
    L.EAL.save_loaded_asset(mi, only_if_is_dirty=False)
    return mi


def wet(level, M, actors):
    """The floors keep their own pictures and colour; the wet material is a copy of theirs with water on it."""
    water, mel = mine("M_WetFloor"), unreal.MaterialEditingLibrary
    if water is None:
        return
    roofs = {}
    for k, r in zip("AB", M["roofs"]):
        roofs[f"Roof{k}0"], roofs[f"Roof{k}1"] = (r[0], r[1], 0.0), (r[2], r[3], 0.0)
    for label, (puddles, film, rain) in M["wet"].items():
        a = actors.get(label)
        if a is None:
            err(f"no floor {label}")
            continue
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        old = c.get_material(0)
        name = f"MI_Wet_{level}_{label}"
        numbers = {"Puddles": puddles, "Film": film, "Rain": rain}
        if old and old.get_name() == name:            # (done before: only the numbers are new)
            instance(name, water, numbers, roofs)
            continue
        if not (old and old.get_name().startswith("MI_Tile_")):
            err(f"{label} wears {old.get_name() if old else 'nothing'}, not a surface of import_env: it stays dry")
            continue
        for k in ("TileX", "TileY", "OffsetZ", "RoughnessScale", "NormalStrength"):
            numbers[k] = mel.get_material_instance_scalar_parameter_value(old, k)
        colours = {"Tint": mel.get_material_instance_vector_parameter_value(old, "Tint"), **roofs}
        c.set_material(0, instance(name, water, numbers, colours, {k: mel.get_material_instance_texture_parameter_value(old, k) for k in ("BC", "N", "ORM")}))


def sprites(label, material, spots, turn, scale, cull):
    """Many small pictures in one actor. spots: where each one is."""
    import env_art
    look = mine(material)
    if look is None or not spots:
        return
    a = spawn(unreal.Actor, (0, 0, 0), label)
    c = env_art.add_component(a, unreal.InstancedStaticMeshComponent.static_class())
    c.set_static_mesh(unreal.load_asset(PLANE))
    c.set_material(0, look)
    c.set_collision_profile_name("NoCollision")
    L.set_props(c, num_custom_data_floats=4, cast_shadow=False, can_ever_affect_navigation=False, affect_distance_field_lighting=False,
                affect_dynamic_indirect_lighting=False, generate_overlap_events=False)
    c.set_cull_distances(int(cull * 0.9), int(cull))
    c.add_instances([env_art.transform(p, turn, scale) for p in spots], False, True)
    dice = random.Random(label)
    for i, p in enumerate(spots):
        for k, v in enumerate((*p, dice.random())):
            c.set_custom_data_value(i, k, float(v), i == len(spots) - 1 and k == 3)
    log(f"mood: {len(spots)} {label}")


def under_roof(x, y, roofs, more=30.0):
    return any(x0 - more < x < x1 + more and y0 - more < y < y1 + more for x0, y0, x1, y1 in roofs)


def scattered(rect, step, z, seed, roofs=()):
    """One spot in every square of `step` cm, somewhere in it."""
    dice, out = random.Random(seed), []
    for i in range(int((rect[2] - rect[0]) // step)):
        for j in range(int((rect[3] - rect[1]) // step)):
            x, y = rect[0] + (i + dice.random()) * step, rect[1] + (j + dice.random()) * step
            if not under_roof(x, y, roofs):
                out.append((x, y, z if isinstance(z, (int, float)) else dice.uniform(*z)))
    return out


def rain(level, M):
    if level == "offshore":          # (the streaks there are BP_Rain's)
        sprites("Mood_Splashes", "M_Splash", scattered(DECK, 95.0, 2.0, 5, M["roofs"]), (0, 0, 0), (1.0, 1.0, 1.0), 2400.0)
        return
    inside = (YARD[0] + 40, YARD[1] + 40, YARD[2] - 40, YARD[3] - 40)
    sprites("Mood_Splashes", "M_Splash", scattered(inside, 110.0, 3.0, 6), (0, 0, 0), (1.0, 1.0, 1.0), 2400.0)
    drops = [(x, y, z0 + 125.0) for k, z0 in enumerate((0, 250, 500, 750)) for x, y, _z in scattered(inside, 78.0, 0.0, 10 + k)]
    sprites("Mood_Streaks", "M_Streaks", drops, (0, 90, 0), (2.6, 0.5, 1.0), 2600.0)
    if L.EAL.does_asset_exist(RAIN_SOUND):
        a = spawn(unreal.AmbientSound, ((YARD[0] + YARD[2]) / 2, (YARD[1] + YARD[3]) / 2, 300.0), "Mood_RainSound")
        c = a.get_component_by_class(unreal.AudioComponent)
        c.set_sound(unreal.load_asset(RAIN_SOUND))
        s = c.get_editor_property("attenuation_overrides")
        L.set_props(s, attenuation_shape=unreal.AttenuationShape.BOX, falloff_distance=700.0,
                    attenuation_shape_extents=vec((YARD[2] - YARD[0]) / 2, (YARD[3] - YARD[1]) / 2, 600.0))
        L.set_props(c, override_attenuation=True, attenuation_overrides=s, volume_multiplier=0.7)


def dust(actors):
    """Specks that float under the lamps of Mission 1's rooms and corridors."""
    dice, out = random.Random(8), []
    for label in sorted(k for k in actors if k.startswith("Light_Main_")):
        at = actors[label].get_actor_location()
        out += [(at.x + dice.uniform(-170, 170), at.y + dice.uniform(-170, 170), dice.uniform(40, 270)) for _ in range(9)]
    sprites("Mood_Dust", "M_Dust", out, (0, 0, 0), (1.1, 1.1, 1.0), 1100.0)


def beacons(actors, director):
    """A beam that turns, in some of the red alarm lamps. They go on and off with the alarm, like every lamp in the director's AlarmLights."""
    import env_art
    red = {k: a.get_actor_location() for k, a in actors.items() if k.startswith("Light_Alarm_")}
    made = []
    for i, (col, row) in enumerate(BEACONS):
        x, y = 2900.0 + 400.0 * col, 4000.0 - 400.0 * row
        at = min(red.values(), key=lambda p: (p.x - x) ** 2 + (p.y - y) ** 2, default=None)
        if at is None or (at.x - x) ** 2 + (at.y - y) ** 2 > 700.0 ** 2:
            err(f"no alarm lamp near cell {col}, {row}")
            continue
        a = spawn(unreal.SpotLight, (at.x, at.y, at.z), f"Mood_Beacon_{i}")
        a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=BEACON["pitch"], yaw=47.0 * i), False)
        c = a.get_component_by_class(unreal.SpotLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        L.set_props(c, intensity_units=unreal.LightUnits.LUMENS)
        L.set_props(c, intensity=BEACON["lumens"], outer_cone_angle=BEACON["cone"], inner_cone_angle=BEACON["cone"] * 0.5, attenuation_radius=BEACON["reach"],
                    light_color=unreal.Color(r=255, g=40, b=22, a=255), cast_shadows=True, volumetric_scattering_intensity=BEACON["fog"], cast_volumetric_shadow=True,
                    max_draw_distance=3200.0, max_distance_fade_range=600.0)
        turn = env_art.add_component(a, unreal.RotatingMovementComponent.static_class())
        L.set_props(turn, rotation_rate=unreal.Rotator(roll=0.0, pitch=0.0, yaw=BEACON["turns"] * (-1 if i % 2 else 1)), rotation_in_local_space=False)
        made.append(a)
    if director and made:
        director.set_editor_property("AlarmLights", [x for x in director.get_editor_property("AlarmLights") if x] + made)
        for a in made:
            a.set_actor_hidden_in_game(True)        # (until the alarm)
    log(f"mood: {len(made)} turning alarm lamps")


def colours(M, actors):
    C, a = M["colours"], actors.get("PostProcess")
    if a is None:
        err("no PostProcess in the level")
        return
    s = a.get_editor_property("settings")
    four = lambda c, k=1.0: unreal.Vector4(c[0], c[1], c[2], k)  # noqa: E731
    for k, v in (("auto_exposure_bias", C["exposure"]), ("color_saturation", four((1, 1, 1), C["saturation"])), ("color_contrast", four((1, 1, 1), C["contrast"])),
                 ("color_gain_shadows", four(C["shadows"])), ("color_gain_highlights", four(C["lights"])), ("bloom_intensity", C["bloom"]),
                 ("film_grain_intensity", C["grain"]), ("vignette_intensity", C["vignette"])):
        L.try_set(s, "override_" + k, True)
        L.try_set(s, k, v)
    L.set_props(a, settings=s)


PARTS = {"Mood_Fog": "fog", "Mood_Splashes": "rain", "Mood_Streaks": "rain", "Mood_RainSound": "rain", "Mood_Dust": "dust", "Mood_Beacon_": "beacons"}


def apply(level, director=None):
    """level: breakout or offshore. Call it after the level has all its actors and its art, before it is saved."""
    M = LOOK[level]
    if mine("M_WetFloor") is None:
        log("mood: its materials are not made yet (run mood -Phase materials): only fog, lamps and colours")
    old = [a for a in everybody() if any(a.get_actor_label().startswith(k) and wants(p) for k, p in PARTS.items() if k != "Mood_Fog")]
    if old:
        if director:
            gone = {a.get_name() for a in old}
            director.set_editor_property("AlarmLights", [x for x in director.get_editor_property("AlarmLights") if x and x.get_name() not in gone])
        unreal.get_editor_subsystem(unreal.EditorActorSubsystem).destroy_actors(old)
    actors = {a.get_actor_label(): a for a in everybody()}
    if wants("fog"):
        fog(M, actors)
        lights(M, actors)
    if wants("sky"):
        sky(M, actors)
    if wants("wet"):
        wet(level, M, actors)
    if wants("rain"):
        rain(level, M)
    if level == "breakout" and wants("dust"):
        dust(actors)
    if level == "breakout" and wants("beacons"):
        beacons(actors, director)
    if wants("colours"):
        colours(M, actors)
    log(f"mood: {level} has its look")


def main():
    phases = os.environ.get("BREAKOUT_PHASE", "all").replace(" ", "").split(",")
    try:
        with L.tool_raising_exceptions():
            if {"all", "materials"} & set(phases):
                make_materials()
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            for level in MAPS:
                if not {"all", level} & set(phases):
                    continue
                if not les.load_level(MAPS[level]):
                    raise RuntimeError("could not open " + MAPS[level])
                apply(level, next((a for a in everybody() if a.get_actor_label() == "StoryDirector"), None))
                if not les.save_current_level():
                    err(f"{level}: save_current_level returned False")
    except Exception:  # noqa: BLE001
        import traceback
        err("FATAL: " + traceback.format_exc())
    L.report(REPORT)


if __name__ == "__main__":
    main()
