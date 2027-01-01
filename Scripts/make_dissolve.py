"""Makes the materials for "the dead dissolve into sparks" (Source/SecretOfGrifinik/GrifinikSoul.cpp uses them):

  <material>_Dissolve         a copy of a guard's, soldier's or gun's material that can dissolve: from the hands and feet
                              inward, with a ragged, thin glowing edge. A body wears it only for these few seconds.
                              Dissolve 0 = whole, 1 = gone; DissolveMiddle, DissolveReach = where the body is, how large
  /Game/Breakout/FX/M_SoulSpark   the sparks: a soft glowing speck

    .\\Scripts\\run_build.ps1 make_dissolve -WithRHI -Offscreen
    .\\Scripts\\run_build.ps1 make_dissolve -Phase GrifSoldier -WithRHI -Offscreen      only this one (Guard, Villain, Elite,
                                                                        GrifSoldier, EnvProp, with commas), the others stay
Run it again after import_characters or import_env made one of these materials anew. Writes Saved/make_dissolve_report.txt.
"""

import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "make_dissolve_report.txt")
SOURCES = ("/Game/Characters/People/Guard/M_Guard_v2", "/Game/Characters/People/Villain/M_Villain_v2",
           "/Game/Characters/People/Elite/M_Elite_v2", "/Game/Characters/People/GrifSoldier/M_GrifSoldier_v2",
           "/Game/Art/Env/Materials/M_EnvProp")
FX = "/Game/Breakout/FX"
PHASE = os.environ.get("BREAKOUT_PHASE", "all").split(",")
EMBER = (1.0, 0.33, 0.045)      # the orange of Grifinik's swarm
EAL, MEL, MP = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialProperty
CMOT = unreal.CustomMaterialOutputType
NOTES, ERRORS = [], []

# x: > 0 where the body is still there, y: how brightly it glows there. The sparks (GrifinikSoul.cpp) use the same sum.
CODE = """struct Ragged {
  float h(float3 p) { p = frac(p * 0.3183099 + 0.1); p *= 17.0; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float n(float3 x) { float3 i = floor(x), f = frac(x); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y),
                lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); }
} r;
float n = 0.55 * r.n(P * 0.13 + 40.0) + 0.45 * r.n(P * 0.55 + 90.0);
float left = 1.05 - 1.1 * D - (0.7 * saturate(length(P) / R) + 0.3 * n);
float edge = pow(saturate(1.0 - left / 0.045), 2.0);
float ember = pow(saturate(1.0 - left / 0.3), 3.0) * n * 0.10;
return float2(left, (edge + ember) * saturate(D * 12.0));"""


def node(m, cls, x, y, **props):
    e = MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def link(a, out, b, inp):
    if not MEL.connect_material_expressions(a, out, b, inp):
        ERRORS.append(f"{a.get_name()}.{out} -> {b.get_name()}.{inp} not connected")


def copy_of(path):
    if not EAL.does_asset_exist(path):
        ERRORS.append(f"{path} is missing")
        return
    new = path + "_Dissolve"
    if EAL.does_asset_exist(new):
        EAL.delete_asset(new)          # (only ever made by this script)
    m = EAL.duplicate_asset(path, new)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("opacity_mask_clip_value", 0.5)
    m.set_editor_property("two_sided", True)      # you see into the shell where it is open
    glow = MEL.get_material_property_input_node(m, MP.MP_EMISSIVE_COLOR)
    glow_out = MEL.get_material_property_input_node_output_name(m, MP.MP_EMISSIVE_COLOR)
    place = node(m, "WorldPosition", -1600, 1500)
    middle = node(m, "VectorParameter", -1600, 1650, parameter_name="DissolveMiddle")
    away = node(m, "Subtract", -1400, 1550)
    link(place, "", away, "A")
    link(middle, "", away, "B")
    near = node(m, "TruncateLWC", -1250, 1550)
    link(away, "", near, "")
    reach = node(m, "ScalarParameter", -1250, 1700, parameter_name="DissolveReach", default_value=100.0)
    gone = node(m, "ScalarParameter", -1250, 1800, parameter_name="Dissolve", default_value=0.0)
    c = node(m, "Custom", -1000, 1600, code=CODE, output_type=CMOT.CMOT_FLOAT2, description="Dissolve")
    ins = []
    for n in ("P", "R", "D"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    for n, e in (("P", near), ("R", reach), ("D", gone)):
        link(e, "", c, n)
    left = node(m, "ComponentMask", -750, 1550, r=True, g=False, b=False, a=False)
    link(c, "", left, "")
    hot = node(m, "ComponentMask", -750, 1700, r=False, g=True, b=False, a=False)
    link(c, "", hot, "")
    mask = node(m, "Add", -500, 1550, const_b=0.5)
    link(left, "", mask, "A")
    color = node(m, "Constant3Vector", -750, 1850, constant=unreal.LinearColor(*[v * 26.0 for v in EMBER], 1.0))
    burn = node(m, "Multiply", -500, 1750)
    link(color, "", burn, "A")
    link(hot, "", burn, "B")
    both = burn
    if glow:
        both = node(m, "Add", -250, 1700)
        link(burn, "", both, "A")
        link(glow, glow_out, both, "B")
    for e, p in ((mask, MP.MP_OPACITY_MASK), (both, MP.MP_EMISSIVE_COLOR)):
        if not MEL.connect_material_property(e, "", p):
            ERRORS.append(f"{new}: {p} not connected")
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    NOTES.append(f"{new}: made ({'with' if glow else 'without'} the glow of the original)")


def spark():
    path = f"{FX}/M_SoulSpark"
    if EAL.does_asset_exist(path):
        m = unreal.load_asset(path)
        MEL.delete_all_material_expressions(m)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_SoulSpark", FX, unreal.Material, unreal.MaterialFactoryNew())
    for k, v in (("blend_mode", unreal.BlendMode.BLEND_ADDITIVE), ("two_sided", True), ("used_with_instanced_static_meshes", True),
                 ("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)):
        m.set_editor_property(k, v)
    uv = node(m, "TextureCoordinate", -900, 0)
    c = node(m, "Custom", -650, 0, output_type=CMOT.CMOT_FLOAT3, description="Spark",
             code="float d = saturate(1.0 - 2.0 * length(UV - 0.5));\n"
                  f"return float3({EMBER[0]}, {EMBER[1]}, {EMBER[2]}) * (pow(d, 2.2) * 9.0) + float3(1.0, 0.75, 0.4) * (pow(d, 7.0) * 26.0);")
    ci = unreal.CustomInput()
    ci.set_editor_property("input_name", "UV")
    c.set_editor_property("inputs", [ci])
    link(uv, "", c, "UV")
    if not MEL.connect_material_property(c, "", MP.MP_EMISSIVE_COLOR):
        ERRORS.append("M_SoulSpark: the glow is not connected")
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    NOTES.append("M_SoulSpark: made")


try:
    todo = [s for s in SOURCES if "all" in PHASE or s.split("/M_")[-1].removesuffix("_v2") in PHASE]
    if not todo:
        ERRORS.append(f"no such material: {','.join(PHASE)}")
    if "all" in PHASE:
        spark()
    for source in todo:
        copy_of(source)
except Exception:  # noqa: BLE001
    ERRORS.append(traceback.format_exc())
with open(REPORT, "w", encoding="utf-8") as f:
    f.write(f"ERRORS ({len(ERRORS)})\n" + "\n".join(ERRORS) + "\n\nNOTES\n" + "\n".join(NOTES) + "\n")
unreal.log(f"[Dissolve] finished with {len(ERRORS)} error(s)")
