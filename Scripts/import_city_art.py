"""Imports the art of Mission 3's city (ArtSource/City) and makes its materials. Run it before build_city:

    .\\Scripts\\run_build.ps1 import_city_art -WithRHI -Offscreen -TimeoutSec 3000

What it makes, in /Game/Art/City:
  Textures    T_Tile_City* (walls, roads, roofs), T_CityTrim (one sheet for windows, doors, wood, metal, signs), T_CityNames, T_CityNoise
  Materials   M_CityTile (by world position; each instance has its own colour, big stains so that no wall looks tiled, dirt near the
              ground, puddles), M_CitySheet (by the mesh's UVs; each instance picks its window or sign and the colour of its paint),
              and one instance per surface and sheet: MI_City*
  Meshes      SM_City_*: pieces of house fronts and everything that stands in the streets and rooms. No collision: the boxes do that
Seven numbers per instance (custom data): 0-2 colour of the wall, 3 which window or sign, 4-6 colour of the paint.

Only some of it: -Phase textures | materials | meshes, with commas, or names (SM_City_Bench, T_CityTrim). -Phase nanite | nonanite turns
Nanite on or off for all pieces. Writes Saved/import_city_art_report.txt; it should say ERRORS (0).
"""

import glob
import json
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import import_env as E  # noqa: E402    (its helpers: textures, graphs, meshes in the right size)

ROOT = "/Game/Art/City"
E.MAT, E.TEX, MESH = ROOT + "/Materials", ROOT + "/Textures", ROOT + "/Meshes"
SRC = os.path.join(E.PROJ, "ArtSource", "City")
REPORT = os.path.join(E.PROJ, "Saved", "import_city_art_report.txt")
ENV_TEX = "/Game/Art/Env/Textures"
ENV_TILES = ("CityConcrete", "BareConcrete", "Carpet", "RuinWall", "RubbleStone")       # surfaces of the other missions that the city uses too
STOREYS = {"CityDado": (320, 340, 360, 380), "CityWallpaper": (320,)}                   # as high as the floors of the houses they are in
# puddles (0..1) for each surface: none. It doesn't rain in Mission 3 (Alex, 2 Jan 2027). With puddles it was CityRoad 1.0, CityPavement 0.75, CityGround 0.5,
# CityRoof 0.9, CityDebris 0.3
WET = {}
INDOORS = ("CityDado", "CityWallpaper", "CityParquet", "CityLino", "CityTiles", "CityCeiling", "Carpet")       # no dirt from the street
# sheets: how far the next window or sign is (u, v), how many stand in a row, and whether the wall's colour is used
SHEETS = {"T": ("T_CityTrim", 0, 0, 1, 0), "G": ("T_CityTrim", 0.125, 0, 8, 0), "S": ("T_CityTrim", 0.25, 46 / 1024, 4, 0),
          "I": ("T_CityTrim", 96 / 1024, 0, 10, 0), "L": ("T_CityNames", 0.5, 0.125, 2, 0), "U": ("T_Tile_CityRoofTile", 0, 0, 1, 1)}
ST, MP = E.ST, E.MP

COLOUR_CODE = """float3 a = abs(N);
float big = lerp(0.62, 1.30, A.r * 0.55 + B.g * 0.45);
float3 c = T.rgb * lerp(float3(1, 1, 1), Tint * W, T.a) * big;
float up = step(0.7, N.z);
float low = saturate(1 - P.z / 230) * (1 - up) * Dirt;
c = lerp(c, c * float3(0.42, 0.38, 0.32), saturate(low * (0.35 + 1.1 * A.g)));
float run = saturate((B.b - 0.52) * 3.2) * (1 - up) * (1 - step(0.7, -N.z)) * Dirt;
c *= 1 - 0.28 * run;
float pud = smoothstep(0.60, 0.68, A.b * 0.75 + B.r * 0.25) * up * Wet;
float damp = smoothstep(0.46, 0.66, A.b * 0.75 + B.r * 0.25) * up * Wet;
c *= lerp(1, 0.55, damp);
return float4(c, pud);"""


def files():
    return sorted(glob.glob(os.path.join(SRC, "Tiles", "T_*.png")))


def name_of(f):
    return os.path.splitext(os.path.basename(f))[0]


def import_textures():
    some = files() if E.wants("textures") else [f for f in files() if name_of(f) in E.PHASES]
    E.SIZES.update(BC=2048, N=2048, ORM=1024, M=512)
    E.BIG = ("T_CityTrim_",)
    for i in range(0, len(some), 6):
        part = some[i:i + 6]
        E.tasks([(f, E.TEX, name_of(f)) for f in part])
        for f in part:
            t = unreal.load_asset(f"{E.TEX}/{name_of(f)}")
            if not isinstance(t, unreal.Texture2D):
                E.err(f"texture import failed: {name_of(f)}")
                continue
            kind = name_of(f).split("_")[-1]
            E.setup_texture(t, "ORM" if kind == "M" else kind)
            if kind == "M":
                t.set_editor_property("max_texture_size", 512)
                t.set_editor_property("never_stream", True)
            E.EAL.save_loaded_asset(t, only_if_is_dirty=False)
        unreal.SystemLibrary.collect_garbage()
    E.log(f"{len(some)} textures")


def custom_data(g, index, default, three=False):
    cls = "PerInstanceCustomData3Vector" if three else "PerInstanceCustomData"
    e = g.node(cls, -1400, data_index=index)
    e.set_editor_property("const_default_value", unreal.LinearColor(default, default, default, 1) if three else float(default))
    return e


# Tiles and slabs: every piece of 3 m is laid another way round (moved by whole tiles), so that the same broken corner does not come back all over the square.
GRID = {"CityTiles": (20, 20), "CityPavement": (6, 6), "CityLino": (8, 8)}
SHIFT_CODE = """float2 c = floor(UV), h = frac(sin(float2(dot(c, float2(127.1, 311.7)), dot(c, float2(269.5, 183.3)))) * 437.585);
return UV + floor(h * Grid) / max(Grid, 1);"""


def make_tile_material():
    F1, F2, F3, F4 = (getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{i}") for i in (1, 2, 3, 4))
    g = E.Graph("M_CityTile", tangent_space_normal=False, used_with_instanced_static_meshes=True, used_with_nanite=True)
    p = g.node("TruncateLWC", -1700)
    g.link(g.node("WorldPosition", -1900), "", p, "")
    n = g.node("VertexNormalWS", -1700)
    size = g.op("AppendVector", (g.op("AppendVector", (g.scalar("TileX", 400), ""), (g.scalar("TileY", 400), ""), -1300), ""), (g.scalar("OffsetZ", 0), ""), -1200)
    uv = g.custom(E.UV_CODE, F2, [("P", p, ""), ("N", n, ""), ("S", size, "")], "World UV")
    flat = uv
    uv = g.custom(SHIFT_CODE, F2, [("UV", flat, ""), ("Grid", g.op("AppendVector", (g.scalar("GridU", 0), ""), (g.scalar("GridV", 0), ""), -1000), "")], "Every 3 m laid another way")
    slope = [g.node(k, -800) for k in ("DDX", "DDY")]                  # (how fast the picture changes, from before it was moved: no blurred lines where two pieces meet)
    for s in slope:
        g.link(flat, "", s, "")

    def picture(name, kind, sampler):
        t = g.texture(name, tile_tex("CityBrick", kind), sampler, uv)
        t.set_editor_property("mip_value_mode", unreal.TextureMipValueMode.TMVM_DERIVATIVE)
        for s, pins in zip(slope, (("DDX(UVs)", "CoordinatesDX", "DDX"), ("DDY(UVs)", "CoordinatesDY", "DDY"))):
            if not any(E.MEL.connect_material_expressions(s, "", t, p) for p in pins):
                E.err(f"M_CityTile: the slope of {name} is not connected")
        return t
    far1 = g.custom(E.UV_CODE.replace("S.xy", "float2(1270, 1270)").replace("S.x", "1270").replace("S.y", "1270").replace("S.z", "0"), F2, [("P", p, ""), ("N", n, "")], "Stains, 13 m")
    far2 = g.custom(E.UV_CODE.replace("S.xy", "float2(4130, 4130)").replace("S.x", "2100").replace("S.y", "5200").replace("S.z", "0"), F2, [("P", p, ""), ("N", n, "")], "Stains, 40 m")
    bc, nm, orm = (picture(k, k, q) for k, q in (("BC", ST.SAMPLERTYPE_COLOR), ("N", ST.SAMPLERTYPE_NORMAL), ("ORM", ST.SAMPLERTYPE_MASKS)))
    a = g.texture("Noise", E.tex("T_CityNoise_M"), ST.SAMPLERTYPE_MASKS, far1)
    b = g.texture("Noise2", E.tex("T_CityNoise_M"), ST.SAMPLERTYPE_MASKS, far2)
    tint = custom_data(g, 0, 1.0, True)
    colour = g.custom(COLOUR_CODE, F4, [("T", bc, "RGBA"), ("Tint", tint, ""), ("W", g.vector("Tint", (1, 1, 1)), ""), ("A", a, "RGB"), ("B", b, "RGB"), ("P", p, ""), ("N", n, ""),
                                        ("Dirt", g.scalar("Dirt", 1.0), ""), ("Wet", g.scalar("Wet", 0.0), "")], "Colour, stains, dirt, puddles")
    rgb = g.node("ComponentMask", -200, r=True, g=True, b=True, a=False)
    wet = g.node("ComponentMask", -200, r=False, g=False, b=False, a=True)
    g.link(colour, "", rgb, "")
    g.link(colour, "", wet, "")
    shiny = g.node("Constant", r=0.07)
    rough = g.lerp((g.op("Multiply", (orm, "G"), (g.scalar("RoughnessScale", 1.0), "")), ""), (shiny, ""), (wet, ""), -100)
    wn = g.custom(E.NORMAL_CODE.replace("* K", "* K * (1 - 0.94 * Wa)"), F3, [("T", nm, "RGB"), ("N", n, ""), ("K", g.scalar("NormalStrength", 1.0), ""), ("Wa", wet, "")], "World normal")
    g.out(rgb, "", MP.MP_BASE_COLOR)
    g.out(rough, "", MP.MP_ROUGHNESS)
    g.out(orm, "B", MP.MP_METALLIC)
    g.out(orm, "R", MP.MP_AMBIENT_OCCLUSION)
    g.out(wn, "", MP.MP_NORMAL)
    return g.done()


SHEET_UV_CODE = """float v = floor(Nr + 0.01);
return UV + float2(fmod(v, Cols) * StepU, floor(v / Cols) * StepV);"""
SHEET_COLOUR_CODE = """float3 c = T.rgb * lerp(float3(1, 1, 1), lerp(Paint, Wall, UseWall), T.a) * W;
return c * lerp(0.72, 1.18, A.r);"""


def make_sheet_material():
    F2, F3 = (getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{i}") for i in (2, 3))
    g = E.Graph("M_CitySheet", used_with_instanced_static_meshes=True, used_with_nanite=True)
    p = g.node("TruncateLWC", -1700)
    g.link(g.node("WorldPosition", -1900), "", p, "")
    uv = g.custom(SHEET_UV_CODE, F2, [("UV", g.node("TextureCoordinate", -1500), ""), ("Nr", custom_data(g, 3, 0.0), ""), ("Cols", g.scalar("Cols", 1), ""), ("StepU", g.scalar("StepU", 0), ""),
                                      ("StepV", g.scalar("StepV", 0), "")], "Which window, which sign")
    bc = g.texture("BC", E.tex("T_CityTrim_BC"), ST.SAMPLERTYPE_COLOR, uv)
    nm = g.texture("N", E.tex("T_CityTrim_N"), ST.SAMPLERTYPE_NORMAL, uv)
    orm = g.texture("ORM", E.tex("T_CityTrim_ORM"), ST.SAMPLERTYPE_MASKS, uv)
    a = g.texture("Noise", E.tex("T_CityNoise_M"), ST.SAMPLERTYPE_MASKS, g.custom("return float2(P.x + P.y * 0.83, P.z * 1.3 + P.y * 0.31) / 900;", F2, [("P", p, "")], "Stains"))
    c = g.custom(SHEET_COLOUR_CODE, F3, [("T", bc, "RGBA"), ("Paint", custom_data(g, 4, 1.0, True), ""), ("Wall", custom_data(g, 0, 1.0, True), ""), ("UseWall", g.scalar("UseWall", 0), ""),
                                         ("W", g.vector("Tint", (1, 1, 1)), ""), ("A", a, "RGB")], "Colour of the paint")
    g.out(c, "", MP.MP_BASE_COLOR)
    g.out(g.op("Multiply", (orm, "G"), (g.scalar("RoughnessScale", 1.0), "")), "", MP.MP_ROUGHNESS)
    g.out(orm, "B", MP.MP_METALLIC)
    g.out(orm, "R", MP.MP_AMBIENT_OCCLUSION)
    g.out(nm, "RGB", MP.MP_NORMAL)
    return g.done()


FIRE_CODE = """float n = Cols * Rows, t = frac(View.GameTime * Speed / n + Phase) * n, a = floor(t), b = fmod(a + 1, n), k = t - a;
float2 cell = float2(1 / Cols, 1 / Rows), in_ = clamp(UV, 0.004, 0.996);
float4 p = Texture2DSample(Tex, TexSampler, (float2(fmod(a, Cols), floor(a / Cols)) + in_) * cell);
float4 q = Texture2DSample(Tex, TexSampler, (float2(fmod(b, Cols), floor(b / Cols)) + in_) * cell);
float4 c = lerp(p, q, k);
c.rgb *= lerp(Smoke, Fire, saturate((c.r - c.b) * 3.5 - 0.1));
float side = UV.x * 2 - 1;
return c * smoothstep(0, Top, UV.y - (Top - 0.16) * 0.7 * side * side);"""      # (Top: so much of the card's height fades out, round at the corners)


def make_fire_material():
    """A picture book of 8 x 6 pictures (T_CityFire, T_CitySmoke) on a card: the smoke covers, the flames shine."""
    g = E.Graph("M_CityFire", blend_mode=unreal.BlendMode.BLEND_ALPHA_COMPOSITE, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    tex = g.node("TextureObjectParameter", -900, parameter_name="Book", texture=E.tex("T_CityFire_BC"), sampler_type=ST.SAMPLERTYPE_COLOR)
    phase = g.node("ScalarParameter", -900, parameter_name="Phase", default_value=0.0)
    phase.set_editor_property("use_custom_primitive_data", True)
    phase.set_editor_property("primitive_data_index", 0)
    c = g.custom(FIRE_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT4,
                 [("UV", g.node("TextureCoordinate", -900), ""), ("Tex", tex, ""), ("Cols", g.scalar("Cols", 8), ""), ("Rows", g.scalar("Rows", 6), ""), ("Speed", g.scalar("Speed", 15), ""),
                  ("Phase", phase, ""), ("Smoke", g.scalar("Smoke", 1.6), ""), ("Fire", g.scalar("Fire", 4.5), ""), ("Top", g.scalar("Top", 0.16), "")], "Two pictures of the book, one melting into the other")
    rgb = g.node("ComponentMask", -200, r=True, g=True, b=True, a=False)
    cover = g.node("ComponentMask", -200, r=False, g=False, b=False, a=True)
    g.link(c, "", rgb, "")
    g.link(c, "", cover, "")
    g.out(rgb, "", MP.MP_EMISSIVE_COLOR)
    near = g.node("DepthFade", 0, fade_distance_default=60.0)          # (no hard line where the card meets the ground)
    g.link(cover, "", near, "Opacity")
    g.out(near, "", MP.MP_OPACITY)
    return g.done()


FLASH_CODE = """float2 p = (UV - 0.5) * 2; float r = length(p), a = atan2(p.y, p.x) + Seed * 1.7;
float rays = pow(abs(cos(a * 2.5 + sin(Seed * 3.1))), 7) * 0.75 + pow(abs(cos(a * 3.5 + Seed * 2.3)), 12) * 0.5;
float reach = min(0.24 + rays * (0.5 + 0.2 * sin(a * 9 + Seed * 7)), 0.96);
float flame = pow(saturate(1 - r / reach), 2.2), core = pow(saturate(1 - r / 0.2), 2), halo = pow(saturate(1 - r), 3) * 0.06;
return float3(1, 0.42, 0.1) * (flame * 40 + halo * 20) + float3(1, 0.8, 0.5) * core * 60;"""


def make_flash_material():
    """The flame at the end of a barrel: a star that is another one for every shot (custom primitive data 0), on a plane that looks at you."""
    g = E.Graph("M_MuzzleFlash", blend_mode=unreal.BlendMode.BLEND_ADDITIVE, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    seed = g.node("ScalarParameter", -900, parameter_name="Seed", default_value=0.0)
    seed.set_editor_property("use_custom_primitive_data", True)
    seed.set_editor_property("primitive_data_index", 0)
    c = g.custom(FLASH_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3, [("UV", g.node("TextureCoordinate", -900), ""), ("Seed", seed, "")], "The star")
    g.out(c, "", MP.MP_EMISSIVE_COLOR)
    return g.done()


def make_tracer_material():
    """The light of a shot that flies: only glow, in the colour of its instance (numbers 0 to 2)."""
    g = E.Graph("M_Tracer", blend_mode=unreal.BlendMode.BLEND_ADDITIVE, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, used_with_instanced_static_meshes=True)
    g.out(g.op("Multiply", (custom_data(g, 0, 1.0, True), ""), (g.scalar("Bright", 16.0), ""), -400), "", MP.MP_EMISSIVE_COLOR)
    return g.done()


FLARE_CODE = """float3 q = P / Size; q.z -= View.GameTime * Rise / Size;
float2 w = abs(N.xy) / (abs(N.x) + abs(N.y) + 0.001);
float n = Texture2DSample(Tex, TexSampler, q.yz).r * w.x + Texture2DSample(Tex, TexSampler, q.xz + 0.37).r * w.y;
float puff = smoothstep(0.12, 0.88, n), soft = pow(saturate(dot(N, V)), 1.9);
return float4(lerp(Dark, Bright, puff * (0.8 + 0.2 * N.z)), soft * lerp(0.48, 1, puff) * Thick * Most);"""


def make_flare_material():
    """Red smoke for the signal flares (GrifinikFlare.cpp): balls with soft edges, and a pattern that rises with them gives the smoke its folds.
    The instance's number 0 is how thick this cloud is."""
    g = E.Graph("M_FlareSmoke", blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, used_with_instanced_static_meshes=True)
    p = g.node("TruncateLWC", -1700)
    g.link(g.node("WorldPosition", -1900), "", p, "")
    tex = g.node("TextureObjectParameter", -900, parameter_name="Noise", texture=E.tex("T_CityNoise_M"), sampler_type=ST.SAMPLERTYPE_MASKS)
    c = g.custom(FLARE_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT4,
                 [("P", p, ""), ("N", g.node("VertexNormalWS", -1700), ""), ("V", g.node("CameraVectorWS", -1700), ""), ("Tex", tex, ""),
                  ("Thick", custom_data(g, 0, 0.5), ""), ("Size", g.scalar("Size", 420), ""), ("Rise", g.scalar("Rise", 140), ""), ("Most", g.scalar("Most", 0.8), ""),
                  ("Dark", g.vector("Dark", (0.10, 0.003, 0.003)), ""), ("Bright", g.vector("Bright", (0.78, 0.03, 0.018)), "")], "Folds that rise")
    rgb = g.node("ComponentMask", -200, r=True, g=True, b=True, a=False)
    cover = g.node("ComponentMask", -200, r=False, g=False, b=False, a=True)
    g.link(c, "", rgb, "")
    g.link(c, "", cover, "")
    g.out(rgb, "", MP.MP_BASE_COLOR)
    g.out(g.op("Multiply", (rgb, ""), (g.scalar("Glow", 0.24), ""), 0), "", MP.MP_EMISSIVE_COLOR)
    near = g.node("DepthFade", 0, fade_distance_default=40.0)          # (no line where a cloud touches a wall)
    g.link(cover, "", near, "Opacity")
    g.out(near, "", MP.MP_OPACITY)
    return g.done()


INSIDE_CODE = """float3 n = normalize(float3(N.xy, 0.0001)), t = float3(-n.y, n.x, 0);
float3 d = float3(dot(-V, t), -V.z, max(dot(V, n), 0.03));
d.x = abs(d.x) < 0.0005 ? 0.0005 : d.x; d.y = abs(d.y) < 0.0005 ? 0.0005 : d.y;
float2 size = float2(360, 320), q = float2(dot(P, t), P.z - 2) / size, cell = floor(q), f = (q - cell) * size;
float deep = 430, k = frac(sin(dot(cell, float2(12.9898, 78.233)) + dot(n.xy, float2(3.1, 7.7))) * 43758.5), k2 = frac(k * 57.31);
float tu = ((d.x > 0 ? size.x : 0) - f.x) / d.x, tv = ((d.y > 0 ? size.y : 0) - f.y) / d.y, tw = deep / d.z, m = min(tu, min(tv, tw));
float3 h = float3(f, 0) + d * m;
float3 wall = k < 0.35 ? float3(0.34, 0.40, 0.33) : k < 0.7 ? float3(0.46, 0.40, 0.29) : float3(0.33, 0.37, 0.42);
float3 c; float2 at;
if (m == tv) { c = d.y > 0 ? float3(0.38, 0.37, 0.34) : float3(0.20, 0.155, 0.115); at = h.xz; }
else if (m == tu) { c = wall; at = h.zy; }
else { float2 door = abs(h.xy - float2(size.x * (0.3 + 0.4 * k2), 102)) - float2(44, 102); c = max(door.x, door.y) < 0 ? float3(0.02, 0.02, 0.02) : wall; at = h.xy; }
if (m != tv) c *= h.y < 130 ? 0.72 : 1;
float3 s = Texture2DSample(Tex, TexSampler, at / 620 + k).rgb;
c *= lerp(0.68, 1.12, s.r) * (1 - 0.3 * saturate(s.g * 3 - 1.7));
float corner = saturate(min(min(h.x, size.x - h.x), min(h.y, size.y - h.y)) / 45 + (m == tw ? 0 : 0.45)) * 0.5 + 0.5;
float light = pow(saturate(1 - h.z / deep * 0.8), 1.6);
return c * light * corner * Bright;"""


def make_inside_material():
    """A room behind a hole in a wall that is only painted: the picture is worked out from where you look through it, so it has depth."""
    g = E.Graph("M_CityInside", used_with_instanced_static_meshes=True, used_with_nanite=True)
    p = g.node("TruncateLWC", -1700)
    g.link(g.node("WorldPosition", -1900), "", p, "")
    tex = g.node("TextureObjectParameter", -900, parameter_name="Noise", texture=E.tex("T_CityNoise_M"), sampler_type=ST.SAMPLERTYPE_MASKS)
    c = g.custom(INSIDE_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3, [("P", p, ""), ("N", g.node("VertexNormalWS", -1700), ""), ("V", g.node("CameraVectorWS", -1700), ""), ("Tex", tex, ""), ("Bright", g.scalar("Bright", 0.8), "")], "The room behind the hole")
    g.out(c, "", MP.MP_BASE_COLOR)
    g.out(g.node("Constant", r=1.0), "", MP.MP_ROUGHNESS)
    g.out(g.node("Constant", r=0.0), "", MP.MP_SPECULAR)
    return g.done()


def tile_tex(tile, kind):
    own = E.tex(f"T_Tile_{tile}_{kind}")
    path = f"{ENV_TEX}/T_Tile_{tile}_{kind}"
    return own or (unreal.load_asset(path) if E.EAL.does_asset_exist(path) else None)


def tiles():
    out = {}
    for f in (os.path.join(E.ENV, "Tiles", "tiles.json"), os.path.join(SRC, "Tiles", "tiles_city.json")):
        with open(f, encoding="utf-8") as fh:
            for n, d in json.load(fh).items():
                if f.endswith("tiles_city.json") or n in ENV_TILES:
                    out[n] = d["size_cm"]
    return out


def make_materials():
    if not E.wants("materials"):
        return
    tile, sheet = make_tile_material(), make_sheet_material()
    n = 0
    for name, (sx, sy) in tiles().items():
        for high in (None, *STOREYS.get(name, ())):
            t = {k: tile_tex(name, k) for k in ("BC", "N", "ORM")}
            E.instance(f"MI_{'' if name.startswith('City') else 'City'}{name}" + (f"_{high}" if high else ""), tile, t,
                       {"TileX": sx, "TileY": high or sy, "Dirt": 0.0 if name in INDOORS else 1.0, "Wet": WET.get(name, 0.0),
                        "GridU": GRID.get(name, (0, 0))[0], "GridV": GRID.get(name, (0, 0))[1]})
            n += 1
    fire = make_fire_material()
    make_flash_material()
    make_tracer_material()
    make_flare_material()
    E.instance("MI_CityInside", make_inside_material(), {"Noise": E.tex("T_CityNoise_M")}, {"Bright": 0.8})
    E.instance("MI_CityFire", fire, {"Book": E.tex("T_CityFire_BC")}, {"Speed": 15})
    E.instance("MI_CitySmoke", fire, {"Book": E.tex("T_CitySmoke_BC")}, {"Speed": 4.5, "Top": 0.5})
    for k, (pic, su, sv, cols, wall) in SHEETS.items():
        E.instance(f"MI_CitySheet_{k}", sheet, {q: E.tex(f"{pic}_{q}") for q in ("BC", "N", "ORM")}, {"StepU": su, "StepV": sv, "Cols": cols, "UseWall": wall})
        n += 1
    E.log(f"{n} material instances")


def surface(name):
    """The material of a wall surface: CityBrick, CityDado@380, RuinWall"""
    n, _, high = name.partition("@")
    return f"{E.MAT}/MI_{'' if n.startswith('City') else 'City'}{n}" + (f"_{high}" if high else "")


def slot_material(slot):
    """Slots of the meshes: T G S I L = sheets, U_x = a sheet with a surface's pictures, E = broken brick, W = the house's wall (set per component), W_x = surface x"""
    slot = slot.split(".")[0]
    if slot in ("F", "K"):
        return f"{E.MAT}/MI_City{'Fire' if slot == 'F' else 'Inside'}"
    if slot in SHEETS or slot.startswith("U_"):
        return f"{E.MAT}/MI_CitySheet_{slot[0]}"
    return surface("CityBrick" if slot == "E" else slot[2:] if slot.startswith("W_") else "CityConcrete")


def nanite(sm, on):
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    s = sub.get_nanite_settings(sm)
    s.set_editor_property("enabled", on)
    s.set_editor_property("fallback_percent_triangles", 1.0)
    sub.set_nanite_settings(sm, s, True)


def import_meshes():
    with open(os.path.join(SRC, "Meshes", "meshes.json"), encoding="utf-8") as f:
        info = json.load(f)
    some = sorted(glob.glob(os.path.join(SRC, "Meshes", "SM_City_*.fbx")))
    if not E.wants("meshes"):
        some = [f for f in some if name_of(f) in E.PHASES]

    def finish(sm, tris, *_):
        for i, s in enumerate(sm.get_editor_property("static_materials")):
            path = slot_material(str(s.get_editor_property("material_slot_name")))
            if E.EAL.does_asset_exist(path):
                sm.set_material(i, unreal.load_asset(path))
            else:
                E.err(f"{sm.get_name()}: no material {path}")
        E.set_collision(sm, "none")
        if sm.get_num_triangles(0) != tris:
            E.err(f"{sm.get_name()}: {sm.get_num_triangles(0)} triangles, it should be {tris}")
        E.EAL.save_loaded_asset(sm, only_if_is_dirty=False)
    was, E.finish_mesh = E.finish_mesh, finish
    try:
        E.import_meshes(some, MESH, lambda name: (info[name[8:]]["tris"],))
    finally:
        E.finish_mesh = was


def main():
    try:
        for d in ("/Game/Art", ROOT, E.MAT, E.TEX, MESH):
            if not E.EAL.does_directory_exist(d):
                E.EAL.make_directory(d)
        if E.wants("textures") or any(p.startswith("T_") for p in E.PHASES):
            import_textures()
        make_materials()
        if E.wants("meshes") or any(p.startswith("SM_") for p in E.PHASES):
            import_meshes()
        if E.PHASES & {"nanite", "nonanite"}:
            for path in E.EAL.list_assets(MESH, recursive=False):
                sm = unreal.load_asset(path)
                nanite(sm, "nanite" in E.PHASES)
                E.EAL.save_loaded_asset(sm, only_if_is_dirty=False)
            E.log("Nanite " + ("on" if "nanite" in E.PHASES else "off"))
    except Exception:  # noqa: BLE001
        E.err("FATAL: " + traceback.format_exc())
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("ERRORS (%d)\n%s\n\nNOTES\n%s\n" % (len(E.ERRORS), "\n".join(E.ERRORS), "\n".join(E.NOTES)))
    E.log(f"import_city_art finished, errors: {len(E.ERRORS)}, see {REPORT}")


if __name__ == "__main__":
    main()
