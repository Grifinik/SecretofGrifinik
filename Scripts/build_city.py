"""Mission 3, step 1: the abandoned city as a gray level, /Game/City/Maps/L_City. Only boxes with collision, so the size and
the ways can be tried before anything is made pretty: no story, no enemies, no art.

Where everything stands comes from city_plan.py (and that takes the approved map from Docs/Mission3/city.json). Check a change
there first with `python Scripts/city_plan.py` (no Unreal needed), then build and let the robot walk it. The scene in the
school is school_scene.py, the fight you see from its window street_fight.py.
    .\\Scripts\\run_build.ps1 build_city
    .\\Scripts\\run_build.ps1 test_city -Phase chase
"""

import importlib
import math
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bo_lib as L  # noqa: E402
import build_offshore as B  # noqa: E402    (its helpers: levels, lights, materials)
import city_art  # noqa: E402
import city_plan  # noqa: E402
import env_art  # noqa: E402
import school_scene  # noqa: E402
import street_fight  # noqa: E402
import ue59_tools as T  # noqa: E402
from bo_lib import err, log, vec  # noqa: E402

city_plan = importlib.reload(city_plan)
REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "build_city_report.txt")
L.ROOT = "/Game/City"
L.BP_DIR, L.MAT_DIR, L.MAP_DIR = L.ROOT + "/Blueprints", L.ROOT + "/Materials", L.ROOT + "/Maps"
MAP = L.MAP_DIR + "/L_City"

GRID = "/Game/LevelPrototyping/Materials/M_PrototypeGrid"
# what a box is -> its gray (a grid of 1 m squares on it, so you see how big things are)
GRAYS = {"Wall": (0.42, 0.42, 0.42), "Floor": (0.25, 0.25, 0.26), "Roof": (0.2, 0.2, 0.21), "Stair": (0.3, 0.36, 0.44),
         "Ruin": (0.16, 0.155, 0.15), "Rubble": (0.23, 0.2, 0.17), "Street": (0.16, 0.16, 0.17), "Ground": (0.24, 0.23, 0.21),
         "Vehicle": (0.17, 0.2, 0.16), "Fire": (0.42, 0.11, 0.04), "Thing": (0.33, 0.3, 0.26), "Fence": (0.3, 0.3, 0.32),
         "House": (0.27, 0.26, 0.25), "Brick": (0.27, 0.21, 0.18), "Office": (0.22, 0.25, 0.28), "Warehouse": (0.24, 0.26, 0.22),
         "Mark": (0.6, 0.35, 0.05)}
# from how far away (cm) you don't see them any more: small things inside houses, not the big shapes of the city
CULL = {"Thing": 9000, "Stair": 14000, "Fence": 20000, "Rubble": 40000, "Vehicle": 40000, "Fire": 40000}
# what the monster of the chase may run through; of the houses with rooms only the walls (it comes after you, also upstairs)
BREAKS = ("Chase", "Hiding", "Market", "Cinema", "Vehicles", "Things", "Plots", "Houses", "Gaps", "Ruins", "Rubble", "Closed")
HOUSES = ("Apartments", "Tower", "Institute", "Hospital", "Police", "Church")      # (not the shop: there you are safe)
MONSTER = "/Game/Characters/TentacleMonster"
SPRINT_FOREVER = 100000.0        # seconds: while you try out the city you never get out of breath


def grays():
    L.ensure_dir(L.MAT_DIR)
    own = L.MAT_DIR + "/M_CityGrid"              # a copy that may be used on instances (without that the game shows a plain default)
    if not L.EAL.does_asset_exist(own):
        L.EAL.duplicate_asset(GRID, own)
    m = unreal.load_asset(own)                   # (making it needs a renderer: run_build.ps1 build_city -WithRHI -Offscreen, once)
    if not m.get_editor_property("used_with_instanced_static_meshes"):
        m.set_editor_property("used_with_instanced_static_meshes", True)
        unreal.MaterialEditingLibrary.recompile_material(m)
        L.EAL.save_loaded_asset(m)
    for n, c in GRAYS.items():
        line = tuple(v * 0.72 for v in c)
        B.make_mi("MI_City_" + n, own, {"SurfaceColor": c, "TopSurfaceColor": c, "GridColor": line, "TopGridColor": line},
                  {"Grid Size": 100.0 if n not in ("Ruin", "Ground", "Street", "House", "Brick", "Office", "Warehouse") else 500.0})
    L.save_dir(L.MAT_DIR)


def walker():
    """The player for trying out the city (sprints as long as you like) and the game mode that uses them."""
    for name, parent in (("BP_CityWalker", "BP_BreakoutPlayer"), ("BP_CityGameMode", "BP_BreakoutGameMode")):
        if not L.EAL.does_asset_exist(L.bp_path(name)):
            L.create_bp(name, B.bo_class(parent))
        L.compile_bp(L.load_bp(name))
    you = L.BT.get_default_object(L.load_bp("BP_CityWalker"))
    for k in ("Sprint Time", "Sprint Meter"):
        you.set_editor_property(k, SPRINT_FOREVER)
    L.BT.get_default_object(L.load_bp("BP_CityGameMode")).set_editor_property("default_pawn_class", L.bp_class("BP_CityWalker"))
    L.save_dir(L.BP_DIR)
    got = L.BT.get_default_object(L.load_bp("BP_CityWalker")).get_editor_property("Sprint Time")
    log(f"the walker sprints {got:.0f} s")


def barrier_bp():
    """A box that is not there until the player has been in its trigger (floor 2 of the school): then it stands in the way."""
    if not L.EAL.does_asset_exist(L.bp_path("BP_CityBarrier")):
        bp = L.create_bp("BP_CityBarrier", unreal.Actor.static_class())
        L.add_comp(bp, unreal.SceneComponent, "Base")            # (so the wall's size does not change the trigger's)
        t = L.add_comp(bp, unreal.BoxComponent, "Trigger")
        t.set_collision_profile_name("Trigger")
        L.mesh_comp(bp, "Wall", L.CUBE, collision="NoCollision")
        L.compile_bp(bp)
    bp = L.load_bp("BP_CityBarrier")
    try:
        L.BT.get_default_object(bp).get_editor_property("Look")
    except Exception:  # noqa: BLE001          (the thing you see instead of the gray box; older ones don't have it)
        L.add_var(bp, "Look", unreal.Actor.static_class(), editable=True)
        L.compile_bp(bp)
    T.write_dsl(bp, """(event `self.ReceiveActorBeginOverlap`
  (params (OtherActor :type "Actor Object Reference"))
  (cast `/Game/Breakout/Blueprints/BP_BreakoutPlayer` OtherActor)
  (`SceneComponent.SetVisibility` (`self.Wall`) true false)
  (`PrimitiveComponent.SetCollisionProfileName` (`self.Wall`) "BlockAll" true)
  (if (`KismetSystemLibrary.IsValid` (`self.Look`))
    (`SceneComponent.SetVisibility` (`self.Wall`) false false)
    (`Actor.SetActorHiddenInGame` (`self.Look`) false)))""", "EventGraph")
    L.compile_bp(bp)
    L.save_dir(L.BP_DIR)


def barriers(later, looks=None, D=None):
    """city_plan.py's `later`: they appear when you have been on floor 2 of the school."""
    x0, y0, x1, y1 = next(city_plan.rect(b) for b in city_plan.plan["buildings"] if b["name"] == "School")
    z0, z1 = city_plan.SCHOOL_UP
    for b in later:
        a = B.spawn_own("BP_CityBarrier", b["c"], b["yaw"], b["name"], "City/Closed")
        wall = a.get_component_by_class(unreal.StaticMeshComponent)
        wall.set_relative_scale3d(vec(*(v / 100.0 for v in b["s"])))
        wall.set_material(0, unreal.load_asset(f"{L.MAT_DIR}/MI_City_{b['kind']}"))
        wall.set_visibility(False)
        if D:
            B.setp(a, Look=looks.barrier_look(b["name"], D))
        t = a.get_component_by_class(unreal.BoxComponent)
        t.set_box_extent(vec((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2))
        t.set_world_location(vec((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), False, True)
    log(f"{len(later)} barriers that appear after the school")


def tags(a, folder, kind, unseen=False):
    """What the monster's code asks for: may it break this, and is it only the unseen box of a thing?"""
    part = folder.split("/")[-1]
    if part in BREAKS and kind != "Mark" or part in HOUSES and kind in ("Wall", "Thing"):
        a.set_editor_property("tags", ["Breaks", "Unseen"] if unseen else ["Breaks"])


def place(boxes):
    """All boxes of one kind in one part of the city are one actor (instances of a cube)."""
    groups = {}
    for b in boxes:
        groups.setdefault((b["folder"], b["kind"]), []).append(b)
    cube = unreal.load_asset(L.CUBE)
    for (folder, kind), some in sorted(groups.items()):
        a = B.spawn(unreal.Actor, (0, 0, 0), 0.0, f"{folder.split('/')[-1]}_{kind}", folder)
        tags(a, folder, kind)
        c = env_art.add_component(a, unreal.InstancedStaticMeshComponent.static_class())
        c.set_static_mesh(cube)
        c.set_material(0, unreal.load_asset(f"{L.MAT_DIR}/MI_City_{kind}"))
        c.set_collision_profile_name("BlockAll")
        if kind in CULL:
            c.set_cull_distances(int(CULL[kind] * 0.8), CULL[kind])
        c.add_instances([env_art.transform(b["c"], (b["roll"], b["pitch"], b["yaw"]), [v / 100.0 for v in b["s"]]) for b in some],
                        False, True)
        if c.get_instance_count() != len(some):
            err(f"{folder} {kind}: {c.get_instance_count()} of {len(some)} boxes")
    log(f"{len(boxes)} boxes in {len(groups)} actors")


def daylight():
    """The teaser's morning, but with the sun higher and more light from the sky, so you see everything in the shade too."""
    B.build_city_lights()
    actors = {a.get_actor_label(): a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()}
    actors["Sun"].set_actor_rotation(B.rot(-48.0, -50.0), False)
    B.setp(actors["SkyLight"].get_component_by_class(unreal.SkyLightComponent), intensity=6.0)


# The mood of the city with its art: a cold, hazy morning, a low warm sun that reaches only the upper floors and the crossings, smoke in the air.
# "volumetric" (fog that catches the light) and "clouds" stay off until Alex is at the PC: they belong to the "Better graphics" ideas, and those don't go into
# the game before Alex says so (2 Jan 2027). Both are ready: True switches them on.
MOOD = {"sun_yaw": -38.0, "sun_height": -33.0, "sun": 9.0, "sun_colour": (255, 212, 164), "sky": 3.6, "sky_colour": (214, 226, 240),
        "fog": 0.034, "fog_falloff": 0.09, "fog_start": 500.0, "fog_colour": (0.36, 0.40, 0.45), "fog_sun": (1.0, 0.66, 0.38), "volumetric": False, "clouds": False,
        "exposure": -0.75, "saturation": 0.84, "contrast": 1.08, "shadows": (0.93, 0.99, 1.06), "lights": (1.05, 1.0, 0.94), "grain": 0.16, "vignette": 0.5, "bloom": 0.6}


def mood():
    """After daylight(): the same sun, sky and haze, set for the finished look. Every number stands in MOOD."""
    M = MOOD
    actors = {a.get_actor_label(): a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()}
    actors["Sun"].set_actor_rotation(B.rot(M["sun_yaw"], M["sun_height"]), False)
    sun = actors["Sun"].get_component_by_class(unreal.DirectionalLightComponent)
    r, g, b = M["sun_colour"]
    B.setp(sun, intensity=M["sun"], light_color=unreal.Color(r=r, g=g, b=b, a=255), light_source_angle=1.2, volumetric_scattering_intensity=1.6,
           enable_light_shaft_bloom=True, bloom_scale=0.12, bloom_threshold=0.0, cast_shadows_on_clouds=False)
    r, g, b = M["sky_colour"]
    B.setp(actors["SkyLight"].get_component_by_class(unreal.SkyLightComponent), intensity=M["sky"], light_color=unreal.Color(r=r, g=g, b=b, a=255))
    fog = actors["Haze"].get_component_by_class(unreal.ExponentialHeightFogComponent)
    B.setp(fog, fog_density=M["fog"], fog_height_falloff=M["fog_falloff"], start_distance=M["fog_start"], fog_inscattering_luminance=unreal.LinearColor(*M["fog_colour"], 1.0),
           directional_inscattering_luminance=unreal.LinearColor(*M["fog_sun"], 1.0), directional_inscattering_exponent=7.0, directional_inscattering_start_distance=1500.0,
           enable_volumetric_fog=M["volumetric"], volumetric_fog_scattering_distribution=0.55, volumetric_fog_extinction_scale=0.9, volumetric_fog_distance=7000.0)
    if M["clouds"] and hasattr(unreal, "VolumetricCloud"):
        B.spawn(unreal.VolumetricCloud, (0, 0, 0), 0.0, "Clouds", "Lights")
    v = actors["PostProcess"]
    st = v.get_editor_property("settings")
    V4 = lambda c, k=1.0: unreal.Vector4(c[0], c[1], c[2], k)  # noqa: E731
    for k, x in (("auto_exposure_bias", M["exposure"]), ("color_saturation", V4((1, 1, 1), M["saturation"])), ("color_contrast", V4((1, 1, 1), M["contrast"])), ("color_gain_shadows", V4(M["shadows"])),
                 ("color_gain_highlights", V4(M["lights"])), ("film_grain_intensity", M["grain"]), ("vignette_intensity", M["vignette"]), ("bloom_intensity", M["bloom"])):
        L.try_set(st, "override_" + k, True)
        L.try_set(st, k, x)
    B.setp(v, settings=st)


# all lamps in the rooms together (1: the floor under them as bright as until 2 Jan 2027). A bit more than half: with 1 the windows of the flats glowed
# white in the daylight. Inside, the eye gets used to it.
LAMPS = 0.55


def lamps(lights):
    """The lamps in the rooms. They hang 30 to 100 cm under the ceiling, and real light (it falls with the square of the way) burned a white spot into it
    (seen in the cinema, the market hall and the church, 2 Jan 2027: 50 to 90 times as bright as the floor). So these get weaker towards their radius only:
    the ceiling is hardly brighter than the floor then. The school keeps real light: its scene is made for it."""
    x0, y0, x1, y1 = city_plan.rect(next(b for b in city_plan.plan["buildings"] if b["name"] == "School"))
    for i, (x, y, z, radius) in enumerate(lights):
        a = B.spawn(unreal.PointLight, (x, y, z), 0.0, f"Lamp{i}", "Lights/Inside")
        c = a.get_component_by_class(unreal.PointLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        L.set_props(c, intensity_units=unreal.LightUnits.LUMENS)
        lumens = 900.0 * (radius / 1100.0) ** 2
        if x0 < x < x1 and y0 < y < y1:
            L.set_props(c, intensity=lumens)
        else:
            L.set_props(c, use_inverse_squared_falloff=False, light_falloff_exponent=city_plan.LAMP_FALL)
            L.set_props(c, intensity=LAMPS * city_plan.lamp_strength(x, y, z, radius, lumens))
        L.set_props(c, attenuation_radius=radius, cast_shadows=False, max_draw_distance=9000.0, max_distance_fade_range=1500.0,
                    light_color=unreal.Color(r=255, g=236, b=210, a=255))


def flare_smoke():
    """Red smoke for the signal flares: the edges fade out, and every cloud has its own thickness (its instance's number).
    Making it needs a renderer: run_build.ps1 build_city -WithRHI -Offscreen, once."""
    path = L.MAT_DIR + "/M_FlareSmoke"
    if L.EAL.does_asset_exist(path):
        return unreal.load_asset(path)
    mel = unreal.MaterialEditingLibrary
    m = L.asset_tools().create_asset("M_FlareSmoke", L.MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("used_with_instanced_static_meshes", True)

    def node(cls, x, y, **values):
        n = mel.create_material_expression(m, cls, x, y)
        for k, v in values.items():
            n.set_editor_property(k, v)
        return n

    def link(a, out, b, pin):
        if not mel.connect_material_expressions(a, out, b, pin):
            err(f"M_FlareSmoke: {b.get_class().get_name()} has no pin {pin!r}")
    base = node(unreal.MaterialExpressionConstant3Vector, -500, 0, constant=unreal.LinearColor(0.7, 0.02, 0.012, 1.0))
    glow = node(unreal.MaterialExpressionConstant3Vector, -500, 150, constant=unreal.LinearColor(0.2, 0.004, 0.002, 1.0))
    edge = node(unreal.MaterialExpressionFresnel, -1100, 300, exponent=1.0, base_reflect_fraction=0.0)
    middle = node(unreal.MaterialExpressionOneMinus, -950, 300)
    soft = node(unreal.MaterialExpressionPower, -800, 300, const_exponent=2.6)     # (1 would be a ball with a hard edge)
    near = node(unreal.MaterialExpressionDepthFade, 0, 400, fade_distance_default=70.0)     # (no line where a cloud touches a wall)
    thick = node(unreal.MaterialExpressionPerInstanceCustomData, -800, 450, const_default_value=0.5) \
        if hasattr(unreal, "MaterialExpressionPerInstanceCustomData") else None
    most = node(unreal.MaterialExpressionConstant, -800, 600, r=0.85)
    a, b = node(unreal.MaterialExpressionMultiply, -400, 350), node(unreal.MaterialExpressionMultiply, -200, 400)
    link(edge, "", middle, "")
    link(middle, "", soft, "Base")
    link(soft, "", a, "A")
    link(most, "", a, "B")
    link(a, "", b, "A")
    link(thick or most, "", b, "B")
    mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    link(b, "", near, "Opacity")
    mel.connect_material_property(near, "", unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    L.EAL.save_loaded_asset(m)
    return m


def flares(places):
    """Red signal flares that show the way of the chase (GrifinikFlare.cpp)."""
    smoke, glow = flare_smoke(), "/Game/Offshore/Materials/M_OffGlow"
    part_of = {"stick": B.make_mi("MI_FlareStick", glow, {"Color": (0.02, 0.004, 0.003)}, {"Glow": 1.0}),
               "tip": B.make_mi("MI_FlareTip", glow, {"Color": (1.0, 0.04, 0.015)}, {"Glow": 2.0})}     # (brighter it looks like salmon)
    for look in part_of.values():
        L.EAL.save_loaded_asset(look, only_if_is_dirty=False)     # (make_mi does not save a new one: then the level loses it)
    if not smoke or not L.EAL.does_asset_exist(glow):
        err("the flares miss a material")
    for i, (x, y, z) in enumerate(places):
        a = B.spawn(unreal.GrifinikFlare, (x, y, z), (i * 67) % 360, f"Flare_{i + 1}", "City/Flares")
        for part, look in part_of.items():
            a.get_editor_property(part).set_material(0, look)
        a.get_editor_property("smoke").set_material(0, smoke)
    log(f"{len(places)} red flares")


def names(signs):
    for text, x, y, z, yaw in signs:
        a = B.spawn(unreal.TextRenderActor, (x, y, z), yaw, "Sign_" + text.title(), "Signs")
        t = a.text_render
        t.set_text(text)
        t.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
        t.set_world_size(90.0)
        t.set_text_render_color(unreal.Color(r=255, g=190, b=60, a=255))


def scares():
    """Where later a tail or a tentacle slides round a corner: only an invisible point."""
    for i, s in enumerate(city_plan.plan.get("scares", ())):
        a = B.spawn(unreal.TargetPoint, (*s["at"], 100), 0.0, f"Scare_{i + 1}_{s['what']}", "City/Scares")
        a.set_editor_property("tags", [s["what"], s["note"]])
    for name, at in city_plan.plan["marks"].items():             # the monsters, the lizard, what Grifinik left: also only points
        points = [at] if isinstance(at, list) and isinstance(at[0], (int, float)) else at if isinstance(at, list) else []
        for i, p in enumerate(p for p in points if isinstance(p, list)):
            B.spawn(unreal.TargetPoint, (*p[:2], 100), 0.0, f"Mark_{name}" + (f"_{i + 1}" if i else ""), "City/Marks")


def hunter():
    """The tentacle monster (GrifinikHunter.cpp): it waits in the street at monster_2, hunts you to the school and listens at the huts."""
    plan = city_plan.plan
    (x, y), (px, py) = plan["marks"]["monster_2"], city_plan.tours["Chase"][0][:2]
    h = B.spawn(unreal.GrifinikHunter, (x, y, 0), math.degrees(math.atan2(py - y, px - x)), "Hunter", "City/Monster")
    mesh = unreal.load_asset(f"{MONSTER}/SKM_TentacleMonster")
    h.get_component_by_class(unreal.SkeletalMeshComponent).set_skeletal_mesh_asset(mesh)
    for prop, anim in (("idle", "Idle"), ("walk", "Walk"), ("threat", "Threat"), ("strike", "Strike"), ("drop", "DropB"), ("run", "RunB"),
                       ("run_inside", "RunIn")):
        h.set_editor_property(prop, unreal.load_asset(f"{MONSTER}/A_TentacleMonster_{anim}"))
    for prop, sound in (("step_sound", "S_Thud"), ("roar_sound", "S_Roar"), ("sniff_sound", "S_Sniff"), ("heart_sound", "S_Heartbeat")):
        h.set_editor_property(prop, unreal.load_asset(f"/Game/Breakout/Audio/{sound}"))
    missing = [p for p in ("idle", "walk", "threat", "strike", "drop", "run", "run_inside", "step_sound", "roar_sound", "sniff_sound", "heart_sound")
               if h.get_editor_property(p) is None]
    if missing or mesh is None:
        err(f"the monster misses {missing} (mesh: {mesh is not None}): run import_characters -Phase TentacleMonster")
    rooms = [(*r, 290.0) for r in city_plan.huts]
    small = len(rooms)
    for b in plan["buildings"]:
        if b["name"] == "School":
            sx0, sy0, sx1, sy1 = city_plan.rect(b)
        elif b["name"] == "Shop":
            rooms.append((*city_plan.rect(b), 6000.0))
    B.setp(h, room_middles=[vec((x0 + x1) / 2, (y0 + y1) / 2, z / 2) for x0, y0, x1, y1, z in rooms],
           room_halves=[vec((x1 - x0) / 2, (y1 - y0) / 2, z / 2) for x0, y0, x1, y1, z in rooms], small_rooms=small,
           safe_middle=vec((sx0 + sx1) / 2, (sy0 + sy1) / 2, 0), safe_half=vec((sx1 - sx0) / 2, (sy1 - sy0) / 2, 3000))
    log(f"the monster waits at ({x:.0f}, {y:.0f}); {small} small rooms, {len(rooms) - small} safe house")


def main():
    try:
        with L.tool_raising_exceptions():
            bad = city_plan.main()
            if bad:
                raise RuntimeError(f"the plan has {bad} mistakes: python Scripts/city_plan.py")
            L.open_blank_map()
            grays()
            walker()
            barrier_bp()
            B.new_level(MAP)
            weak = [b for b in city_plan.boxes if b["name"].startswith(school_scene.WEAK)]
            looks = importlib.reload(city_art)
            D = looks.plan(city_plan) if looks.ready() else None
            rest = [b for b in city_plan.boxes if b not in weak]
            place(looks.boxes(D, rest, tags, CULL) if D else rest)
            if D:
                looks.pavements(D)
                looks.posts(D)
                looks.dress(D)
                looks.fires(D)
            else:
                log("no city art imported (run import_city_art): the city stays gray")
            barriers(city_plan.later, looks, D)
            daylight()
            if D:
                mood()
            lamps(city_plan.lights)
            flares(city_plan.flares)
            if not D:
                names(city_plan.signs)
            scares()
            hunter()
            importlib.reload(school_scene).place(weak[0], looks.A.surface("CityCeiling") if D else None)
            if D:
                importlib.reload(street_fight).place()
            x, y, yaw = city_plan.START
            B.spawn(unreal.PlayerStart, (x, y, 100), yaw, "PlayerStart", "City")
            world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
            B.setp(world.get_world_settings(), default_game_mode=L.bp_class("BP_CityGameMode"))
            if not B.LES.save_current_level():
                err("save_current_level returned False")
            log("the gray city is built")
    except Exception:
        import traceback
        err("FATAL: " + traceback.format_exc())
    L.report(REPORT)


if __name__ == "__main__":
    main()
