"""The scene on floor 2 of the school in Mission 3 (GrifinikRescue.cpp): places it and fills in its meshes, animations and
sounds, puts the orange particles in front of the school, and makes the dust. build_city.py calls place().

Before it: import_characters -Phase "TentacleMonster,School", make_story_anims -Phase A_GrifSoldier_Rescue, build_fx (the
sword's sound). Making the dust needs a renderer, once: run_build.ps1 build_city -WithRHI -Offscreen.
"""

import json
import os

import unreal

import bo_lib as L
import build_offshore as B
import city_plan
import env_art
from bo_lib import err, log, vec

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
MONSTER, PEOPLE = "/Game/Characters/TentacleMonster", "/Game/Characters/People"
STORY, RIFLE = "/Game/Characters/Anims", "/Game/Characters/Mannequins/Anims/Rifle"
WEAK = "School_WeakCeiling"           # the box of city_plan.py that is a part of the scene, not of the gray school
FROM_WEAK = (147.75, 600.0)           # from its middle to the hiding room's door (x, y): the scene's origin
BRONN_SCALE = 1.1                     # (like in Mission 2)
# the faction's rifle in the right hand, as in the aiming pose (build_gameplay.py, RIFLE_HAND and RIFLE_PARTS)
RIFLE_HAND = ((-17.71, 8.46, 139.81), (0.0414, -0.1712, 0.6348, -0.7523))
RIFLE_AT = (-15.2, 22.5, 148.3)
ANIMS = {"land": f"{MONSTER}/A_TentacleMonster_Land", "drop": f"{MONSTER}/A_TentacleMonster_DropB", "run_inside": f"{MONSTER}/A_TentacleMonster_RunIn",
         "slain": f"{MONSTER}/A_TentacleMonster_Slain", "apart": f"{MONSTER}/A_TentacleMonster_Pieces",
         "soldier_walk": f"{STORY}/A_GrifSoldier_Walk", "soldier_rescue": f"{STORY}/A_GrifSoldier_Rescue", "bronn_idle": f"{STORY}/A_Rifle_Calm_Idle",
         "bronn_aim": f"{RIFLE}/MF_Rifle_Idle_ADS", "bronn_run": f"{RIFLE}/Jog/MF_Rifle_Jog_Fwd", "bronn_back": f"{RIFLE}/Jog/MF_Rifle_Jog_Bwd",
         "bronn_shove": f"{STORY}/A_Bronn_Shove"}
SOUNDS = {"Thud": "S_Thud", "Crash": "S_Explosion", "Roar": "S_Roar", "Sniff": "S_Sniff", "Heart": "S_Heartbeat", "Breath": "S_Breath_Scared",
          "Shot": "S_Gunshot", "Fight": "S_Gunfire_Muffled", "Reload": "S_Reload", "Glow": "S_Glow", "Slash": "S_Slash"}


def asset(path):
    a = unreal.load_asset(path) if L.EAL.does_asset_exist(path) else None
    if a is None:
        err(f"the school scene misses {path}")
    return a


def dust():
    """Gray dust: the edges fade out, and every cloud has its own thickness (its instance's number)."""
    path = L.MAT_DIR + "/M_Dust"
    if L.EAL.does_asset_exist(path):
        return unreal.load_asset(path)
    mel = unreal.MaterialEditingLibrary
    m = L.asset_tools().create_asset("M_Dust", L.MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("used_with_instanced_static_meshes", True)

    def node(cls, x, y, **values):
        n = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        for k, v in values.items():
            n.set_editor_property(k, v)
        return n

    def link(a, b, pin):
        if not mel.connect_material_expressions(a, "", b, pin):
            err(f"the dust: {a.get_name()} -> {b.get_name()} {pin} not connected")
    base = node("Constant3Vector", -500, 0, constant=unreal.LinearColor(0.42, 0.39, 0.35, 1.0))
    edge = node("Fresnel", -800, 300, exponent=1.0, base_reflect_fraction=0.0)
    middle, soft = node("OneMinus", -650, 300), node("Power", -500, 300, const_exponent=2.4)
    thick = node("PerInstanceCustomData", -800, 450, const_default_value=0.5)
    most, own, near = node("Multiply", -350, 350, const_b=0.5), node("Multiply", -200, 400), node("DepthFade", 0, 400, fade_distance_default=60.0)
    link(edge, middle, "")
    link(middle, soft, "Base")
    link(soft, most, "A")
    link(most, own, "A")
    link(thick, own, "B")
    link(own, near, "Opacity")
    mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(near, "", unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    L.EAL.save_loaded_asset(m)
    return m


def aura(label, at, folder):
    a = B.spawn(unreal.NiagaraActor, at, 0.0, label, folder)
    a.get_component_by_class(unreal.NiagaraComponent).set_asset(asset("/Game/Breakout/FX/NS_ArmyAura"))
    return a


def in_hand(comp, hand, at, turn):
    """A component of bone `hand`'s that should be at `at` (in the mesh's space) while the hand is at RIFLE_HAND."""
    want = unreal.Transform(vec(*at), turn, vec(1, 1, 1))
    rel = unreal.MathLibrary.make_relative_transform(want, unreal.Transform(vec(*hand[0]), unreal.Quat(*hand[1]).rotator(), vec(1, 1, 1)))
    comp.set_relative_location_and_rotation(rel.translation, rel.rotation.rotator(), False, True)


def place(weak, surface=None):
    """weak: city_plan.py's box of the weak ceiling; surface: what it is made of when the city has its art."""
    with open(os.path.join(PROJ, "ArtSource", "Anims", "soldier_anims.json"), encoding="utf-8") as f:
        soldier = json.load(f)
    x0, y0, x1, y1 = next(city_plan.rect(b) for b in city_plan.plan["buildings"] if b["name"] == "School")
    at = (weak["c"][0] + FROM_WEAK[0], weak["c"][1] + FROM_WEAK[1], 380.0)
    a = B.spawn(unreal.GrifinikRescue, at, 0.0, "SchoolScene", "City/Scene")
    part = {n: a.get_editor_property(n) for n in ("monster", "pieces", "bronn", "rifle", "ceiling", "dust", "flash")}
    part["monster"].set_skeletal_mesh_asset(asset(f"{MONSTER}/SKM_TentacleMonster_Slain"))
    part["pieces"].set_skeletal_mesh_asset(asset(f"{MONSTER}/SKM_TentacleMonster_Pieces"))

    real = L.real_body("Bronn")
    if real:
        part["bronn"].set_skeletal_mesh_asset(real[0])
        part["bronn"].set_material(0, real[1])
        part["bronn"].set_material(1, L.second_material("Bronn"))
    else:
        err("Bronn has no body: run import_characters")
    part["bronn"].set_relative_scale3d(vec(BRONN_SCALE, BRONN_SCALE, BRONN_SCALE))
    part["rifle"].set_static_mesh(env_art.art_mesh("SM_Rifle_Faction"))
    in_hand(part["rifle"], RIFLE_HAND, RIFLE_AT, unreal.Rotator(roll=0.0, pitch=0.0, yaw=90.0))

    c = part["ceiling"]
    c.set_relative_location(vec(*(w - o for w, o in zip(weak["c"], at))), False, True)
    c.set_relative_scale3d(vec(*(v / 100.0 for v in weak["s"])))
    c.set_material(0, unreal.load_asset(surface or f"{L.MAT_DIR}/MI_City_{weak['kind']}"))
    part["dust"].set_material(0, dust())
    part["flash"].set_material(0, asset("/Game/Art/City/Materials/M_MuzzleFlash"))

    for name, path in ANIMS.items():
        a.set_editor_property(name, asset(path))
    a.set_editor_property("sounds", {k: asset(f"/Game/Breakout/Audio/{v}") for k, v in SOUNDS.items()})
    a.set_editor_property("soldier_mesh", asset(f"{PEOPLE}/GrifSoldier/SKM_GrifSoldier_v2"))
    a.set_editor_property("sword_mesh", asset(f"{PEOPLE}/GrifSoldier/SM_GrifSoldier_Sword"))
    a.set_editor_property("sword_place", unreal.Transform(vec(*soldier["sword"]["place_cm"]), unreal.Quat(*soldier["sword"]["turn_xyzw"]).rotator(),
                                                          vec(1, 1, 1)))
    a.set_editor_property("soldier_scale", soldier["body_scale"])
    a.set_editor_property("soldier_forward", soldier["anims"]["A_GrifSoldier_Rescue"]["forward_cm"])
    a.set_editor_property("aura", aura("SchoolScene_Aura", (at[0] - 120, at[1] + 560, at[2] + 100), "City/Scene"))
    B.setp(a, school_middle=vec((x0 + x1) / 2, (y0 + y1) / 2, 400), school_half=vec((x1 - x0) / 2, (y1 - y0) / 2, 500))

    # orange particles in front of the school: somebody of Grifinik's army is inside
    x, y = city_plan.plan["marks"]["from_grifinik"][:2]
    for i, (ox, oy, oz) in enumerate(((0, 0, 60), (130, 210, 90), (-90, -230, 75), (380, 40, 110), (760, 160, 130))):
        aura(f"FromGrifinik_{i + 1}", (x + ox, y + oy, oz), "City/Scene")
    log(f"the school scene stands at ({at[0]:.0f}, {at[1]:.0f}, {at[2]:.0f})")
