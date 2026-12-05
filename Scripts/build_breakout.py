"""Builds the graybox level /Game/Breakout/Maps/L_Breakout for Mission 1 "The Breakout".

Run it with Scripts/run_build.ps1 build_breakout  (AFTER build_gameplay, it places those Blueprints).
It deletes and rebuilds the whole level every time.

Map (top view, X = east, Y = north, 1 unit = 1 cm, walls 400 high):

                 +--------+
                 |SECURITY|  (locked: the escort guard hands you the Level 2 card in the hub)
   +-------------+--[  ]--+      +------+------+                    +------+
   |                      |      | OBS  | GIRL |                    |SIDE B|  lockers
   |        HUB      start|      |  B  ||glass||                    |      |
   |   PlayerStart        +--||--+-[ ]--+-[D]--+---||---------------+-[ ]--+--+-----------+-----+
   |                         SEC              CORRIDOR (y -200..200)   WING             EXIT HALL  EXIT  END
   |                      +--||--+-[ ]--+------+---||----[ glass ]-------------+  phone      ||
   +----------------------+      |STOR A|            |  SCP-682     |          +-----------+-----+
                                 |lockers            |  chamber     |
                                 +------+            +--------------+
"""

import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bo_lib as L  # noqa: E402
from bo_lib import vec, log, err  # noqa: E402

REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "build_breakout_report.txt")
MAP = L.MAP_DIR + "/L_Breakout"

H = 400.0       # wall height
T = 20.0        # wall thickness
DOOR_H = 300.0  # doorway height

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def mat(name):
    return unreal.load_asset(f"{L.MAT_DIR}/{name}.{name}")


def rot(yaw=0.0, pitch=0.0, roll=0.0):
    return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)


def spawn(cls, loc, yaw=0.0, label=None, folder=None):
    a = EAS.spawn_actor_from_class(cls, vec(*loc), rot(yaw))
    if not a:
        raise RuntimeError(f"could not spawn {cls} at {loc}")
    if label:
        a.set_actor_label(label)
    if folder:
        a.set_folder_path(folder)
    return a


def spawn_bp(name, loc, yaw=0.0, label=None, folder=None):
    return spawn(L.bp_class(name), loc, yaw, label or name.replace("BP_", ""), folder)


def setp(obj, **props):
    for k, v in props.items():
        L.try_set(obj, k, v)


# ---------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------

_cube = None
_count = {"n": 0}


def box(label, center, size, material, folder="Geometry"):
    """Axis-aligned box. center/size in cm."""
    global _cube
    if _cube is None:
        _cube = unreal.load_asset(L.CUBE)
    if min(size) <= 0.5:
        return None
    _count["n"] += 1
    a = spawn(unreal.StaticMeshActor, center, 0.0, label, folder)
    smc = a.static_mesh_component
    smc.set_static_mesh(_cube)
    smc.set_material(0, material)
    a.set_actor_scale3d(vec(size[0] / 100.0, size[1] / 100.0, size[2] / 100.0))
    return a


def _segments(a0, a1, gaps):
    """Split the span a0..a1 around gaps [(g0, g1, z_bottom, z_top)].
    Returns (solid full-height spans, list of (g0, g1, zb, zt) openings)."""
    gaps = sorted(gaps)
    solids, cur = [], a0
    for g0, g1, zb, zt in gaps:
        if g0 > cur:
            solids.append((cur, g0))
        cur = max(cur, g1)
    if cur < a1:
        solids.append((cur, a1))
    return solids, gaps


def wall_x(name, x, y0, y1, gaps=(), material=None):
    """Wall on the line X = x, from y0 to y1. Gaps: (y_start, y_end, z_bottom, z_top)."""
    m = material or WALL
    solids, openings = _segments(y0, y1, gaps)
    for i, (a, b) in enumerate(solids):
        box(f"{name}_{i}", (x, (a + b) / 2, H / 2), (T, b - a, H), m)
    for j, (a, b, zb, zt) in enumerate(openings):
        if zb > 0:
            box(f"{name}_low{j}", (x, (a + b) / 2, zb / 2), (T, b - a, zb), m)
        if zt < H:
            box(f"{name}_top{j}", (x, (a + b) / 2, (zt + H) / 2), (T, b - a, H - zt), m)


def wall_y(name, y, x0, x1, gaps=(), material=None):
    """Wall on the line Y = y, from x0 to x1. Gaps: (x_start, x_end, z_bottom, z_top)."""
    m = material or WALL
    solids, openings = _segments(x0, x1, gaps)
    for i, (a, b) in enumerate(solids):
        box(f"{name}_{i}", ((a + b) / 2, y, H / 2), (b - a, T, H), m)
    for j, (a, b, zb, zt) in enumerate(openings):
        if zb > 0:
            box(f"{name}_low{j}", ((a + b) / 2, y, zb / 2), (b - a, T, zb), m)
        if zt < H:
            box(f"{name}_top{j}", ((a + b) / 2, y, (zt + H) / 2), (b - a, T, H - zt), m)


def door_gap(c, w=200.0):
    return (c - w / 2, c + w / 2, 0.0, DOOR_H)


def open_gap(c, w):
    return (c - w / 2, c + w / 2, 0.0, H)


def build_geometry():
    # floor + ceiling slabs over everything
    box("Floor", (3100, -100, -10), (6600, 3000, 20), FLOOR)
    box("Ceiling", (3100, -100, H + 10), (6600, 3000, 20), CEIL)

    # HUB  x 0..1000, y -600..600
    wall_x("Hub_W", 0, -600, 600)
    wall_y("Hub_S", -600, 0, 1000)
    wall_y("Hub_N", 600, 0, 1000, [door_gap(600)])
    wall_x("Hub_E", 1000, -600, 600, [open_gap(0, 400)])

    # SECURITY OFFICE  x 300..900, y 600..1200
    wall_x("Sec_W", 300, 600, 1200)
    wall_x("Sec_E", 900, 600, 1200)
    wall_y("Sec_N", 1200, 300, 900)

    # CORRIDOR  y -200..200, x 1000..4400
    wall_y("Cor_N", 200, 1000, 4400, [door_gap(1700), door_gap(2300), door_gap(4050)])
    wall_y("Cor_S", -200, 1000, 4400, [door_gap(1700), open_gap(3400, 1000)])
    wall_x("SecDoorWall", 1200, -200, 200, [door_gap(0)])
    wall_x("WingDoorWall", 2700, -200, 200, [door_gap(0)])

    # OBSERVATION B  x 1400..2000, y 200..800   (glass window into the girl's room)
    wall_x("Obs_W", 1400, 200, 800)
    wall_y("Obs_N", 800, 1400, 2000)
    wall_x("ObsGlassWall", 2000, 200, 800, [(350, 650, 100, 300)])
    g = box("ObservationGlass", (2000, 500, 200), (8, 300, 200), GLASS, "Geometry/Glass")

    # GIRL'S ROOM (Subject G)  x 2000..2600, y 200..800
    wall_y("Girl_N", 800, 2000, 2600)
    wall_x("Girl_E", 2600, 200, 800)

    # STORAGE A  x 1400..2000, y -800..-200
    wall_x("Sto_W", 1400, -800, -200)
    wall_x("Sto_E", 2000, -800, -200)
    wall_y("Sto_S", -800, 1400, 2000)

    # SCP-682 CHAMBER  x 2800..4000, y -1400..-200
    wall_x("Ch_W", 2800, -1400, -200)
    wall_x("Ch_E", 4000, -1400, -200)
    wall_y("Ch_S", -1400, 2800, 4000)

    # SIDE ROOM B (lockers)  x 3800..4300, y 200..800
    wall_x("SideB_W", 3800, 200, 800)
    wall_x("SideB_E", 4300, 200, 800)
    wall_y("SideB_N", 800, 3800, 4300)

    # EXIT HALL  x 4400..5600, y -600..600
    wall_x("Exit_W", 4400, -600, 600, [open_gap(0, 400)])
    wall_y("Exit_S", -600, 4400, 5600)
    wall_y("Exit_N", 600, 4400, 5600)
    wall_x("ExitDoorWall", 5600, -600, 600, [door_gap(0)])

    # END AREA beyond the exit door  x 5600..6200, y -300..300
    wall_y("End_S", -300, 5600, 6200)
    wall_y("End_N", 300, 5600, 6200)
    wall_x("End_E", 6200, -300, 300)

    # props
    box("SecurityDesk", (600, 1050, 37.5), (220, 80, 75), DESK, "Props")
    box("SecurityMonitor", (560, 1075, 100), (60, 8, 45), PHONE_M, "Props")
    box("ObservationDesk", (1460, 500, 37.5), (80, 320, 75), DESK, "Props")
    box("ObservationMonitor1", (1450, 430, 100), (8, 60, 45), PHONE_M, "Props")
    box("ObservationMonitor2", (1450, 570, 100), (8, 60, 45), PHONE_M, "Props")
    box("GirlBed", (2490, 660, 25), (180, 100, 50), LOCKER, "Props")
    box("GirlChair", (2180, 500, 22), (50, 50, 45), DESK, "Props")
    box("StorageCrate1", (1500, -300, 50), (100, 100, 100), DESK, "Props")
    box("StorageCrate2", (1900, -300, 40), (80, 80, 80), DESK, "Props")
    box("ChamberHazard", (3400, -280, 1), (1000, 60, 2), HAZARD, "Props")
    box("ChamberHazard2", (3400, -1320, 1), (1100, 60, 2), HAZARD, "Props")
    box("ChamberDebris1", (3000, -1100, 60), (120, 160, 120), WALL, "Props")
    box("ChamberDebris2", (3800, -600, 40), (90, 90, 80), WALL, "Props")
    box("ExitDesk", (5000, 460, 37.5), (220, 80, 75), DESK, "Props")
    box("ExitHazard", (5560, 0, 1), (60, 400, 2), HAZARD, "Props")
    return g


# ---------------------------------------------------------------------------
# Lights, labels, post process
# ---------------------------------------------------------------------------

def point_light(label, loc, lumens, radius, color, shadows, folder):
    a = spawn(unreal.PointLight, loc, 0.0, label, folder)
    c = a.get_component_by_class(unreal.PointLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    setp(c, intensity_units=unreal.LightUnits.LUMENS)
    setp(c, intensity=float(lumens), attenuation_radius=float(radius), light_color=color, cast_shadows=shadows)
    return a


def build_lights():
    main, alarm = [], []
    white = unreal.Color(r=255, g=236, b=210, a=255)
    red = unreal.Color(r=255, g=25, b=15, a=255)
    main_spots = [(250, -300), (250, 300), (750, -300), (750, 300), (600, 900),
                  (1100, 0), (1700, 0), (2300, 0), (2900, 0), (3500, 0), (4100, 0),
                  (1700, 500), (2300, 500), (1700, -500), (3100, -800), (3700, -800), (4050, 500),
                  (4700, -300), (4700, 300), (5300, -300), (5300, 300), (5900, 0)]
    for i, (x, y) in enumerate(main_spots):
        main.append(point_light(f"Light_Main_{i:02d}", (x, y, 360), 3500, 900, white, False, "Lights/Main"))
    alarm_spots = [(500, 0), (600, 900), (1400, 0), (2600, 0), (3800, 0), (1700, 500), (2300, 500),
                   (1700, -500), (3400, -800), (4050, 500), (5000, 0), (5900, 0)]
    for i, (x, y) in enumerate(alarm_spots):
        alarm.append(point_light(f"Light_Alarm_{i:02d}", (x, y, 360), 2200, 1000, red, True, "Lights/Alarm"))

    ppv = spawn(unreal.PostProcessVolume, (500, 0, 200), 0.0, "PostProcess", "Lights")
    setp(ppv, unbound=True)
    s = ppv.get_editor_property("settings")
    for k, v in (("override_auto_exposure_min_brightness", True), ("auto_exposure_min_brightness", 1.0),
                 ("override_auto_exposure_max_brightness", True), ("auto_exposure_max_brightness", 10.0),
                 ("override_vignette_intensity", True), ("vignette_intensity", 0.6)):
        try:
            s.set_editor_property(k, v)
        except Exception as e:
            err(f"post process {k}: {e}")
    setp(ppv, settings=s)
    return main, alarm


def label_text(text, loc, yaw, size=34.0):
    """Wall sign. The text faces the actor's +X direction (yaw 0 = readable from +X)."""
    a = spawn(unreal.TextRenderActor, loc, yaw, "Sign_" + text.replace(" ", "_"), "Signs")
    c = a.get_component_by_class(unreal.TextRenderComponent)
    try:
        c.set_text(unreal.Text(text))
    except Exception:
        setp(c, text=unreal.Text(text))
    setp(c, world_size=size, text_render_color=unreal.Color(r=255, g=220, b=120, a=255))
    try:
        c.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
    except Exception:
        setp(c, horizontal_alignment=unreal.HorizTextAligment.EHTA_CENTER)
    return a


def build_signs():
    # yaw: -90 faces south (-Y), 90 faces north (+Y), 180 faces west (-X)
    label_text("SECURITY OFFICE", (600, 585, 330), -90)
    label_text("SECURE AREA - LEVEL 2", (1185, 0, 330), 180, 26)
    label_text("OBSERVATION B", (1700, 185, 330), -90, 30)
    label_text("SUBJECT G", (2300, 185, 330), -90, 30)
    label_text("STORAGE A", (1700, -185, 330), 90, 30)
    label_text("WING C", (2685, 0, 330), 180, 30)
    label_text("SCP-682 CONTAINMENT", (3400, -185, 370), 90, 30)
    label_text("LOCKERS", (4050, 185, 330), -90, 30)
    label_text("EXIT HALL", (4385, 0, 330), 180, 30)
    label_text("EXIT", (5585, 0, 330), 180, 40)


# ---------------------------------------------------------------------------
# Gameplay actors
# ---------------------------------------------------------------------------

def door(label, loc, yaw, material, **props):
    d = spawn_bp("BP_Door", loc, yaw, label, "Gameplay/Doors")
    mesh = [c for c in d.get_components_by_class(unreal.StaticMeshComponent) if c.get_name().startswith("DoorMesh")]
    if mesh:
        mesh[0].set_material(0, material)
    setp(d, **props)
    return d


def story_actor(bp_name, label, loc, scale, material, yaw=0.0, mesh=None, **props):
    a = spawn_bp(bp_name, loc, yaw, label, "Story")
    a.set_actor_scale3d(vec(*scale))
    smc = a.static_mesh_component
    if mesh:
        smc.set_static_mesh(unreal.load_asset(mesh))
    smc.set_material(0, material)
    setp(a, **props)
    return a


def trigger(beat, loc, scale):
    t = spawn_bp("BP_StoryTrigger", loc, 0.0, f"Trigger_Beat{beat}", "Story/Triggers")
    t.set_actor_scale3d(vec(*scale))
    setp(t, BeatId=beat)
    return t


def locker(label, loc, yaw):
    return spawn_bp("BP_HidingSpot", loc, yaw, label, "Gameplay/Lockers")


def V(x, y, z):
    return vec(x, y, z)


def build_gameplay_actors(chamber_glass, main_lights, alarm_lights):
    spawn(unreal.PlayerStart, (200, 0, 100), 0.0, "PlayerStart", "Gameplay")

    # keycards (the Level 2 card is handed to you by the escort guard at the start)
    kc3 = spawn_bp("BP_Keycard", (2300, 290, 2), -30.0, "Keycard_Level3_Guard", "Gameplay/Keycards")
    kc3.set_actor_scale3d(vec(1.8, 1.8, 1.8))
    setp(kc3, CardName="Level3", CardLabel="Level 3 keycard", Prompt="[E] Take the guard's Level 3 keycard")

    # doors (BP_Door panel is 200 wide along its local X)
    # Until the escort reaches them, the doors on the way stay locked: you can't wander off.
    sec_door = door("Door_Security", (1200, 0, 0), 90.0, mat("MI_SecurityDoor"),
                    bRequiresCard=True, RequiredCard="Level2", CardLabel="the Level 2 keycard",
                    bLocked=True, LockedMessage="Wait for the guard.", Prompt="[E] Open security door")
    obs_door = door("Door_Observation", (1700, 200, 0), 0.0, mat("MI_Door"),
                    bLocked=True, LockedMessage="Locked. The guard has the code.")
    girl_door = door("Door_SubjectG", (2300, 200, 0), 0.0, mat("MI_Door"),
                     bLocked=True, LockedMessage="Subject G's room. Check on her through the observation window first.")
    door("Door_StorageA", (1700, -200, 0), 0.0, mat("MI_Door"),
         bLocked=True, LockedMessage="Storage A. Not on your rounds tonight.")
    wing_door = door("Door_WingC", (2700, 0, 0), 90.0, mat("MI_SecurityDoor"),
                     bLocked=True, LockedMessage="Wing C is sealed. Authorized personnel only.",
                     Prompt="[E] Open Wing C door")
    door("Door_Security_Office", (600, 600, 0), 0.0, mat("MI_Door"),
         bLocked=True, LockedMessage="Security Office. Nothing for you in there tonight.")
    exit_door = door("Door_Exit", (5600, 0, 0), 90.0, mat("MI_ExitDoor"),
                     bRequiresCard=True, RequiredCard="Level3", CardLabel="the Level 3 keycard",
                     Prompt="[E] Open exit door")

    # phone on the exit hall desk
    phone = spawn_bp("BP_Phone", (5000, 460, 75), 180.0, "Phone", "Gameplay")

    # lockers (open side faces the room)
    locker("Locker_StorageA_1", (1550, -725, 0), 180.0)
    locker("Locker_StorageA_2", (1750, -725, 0), 180.0)
    locker("Locker_SideB_1", (3950, 725, 0), 0.0)
    locker("Locker_SideB_2", (4150, 725, 0), 0.0)
    locker("Locker_ExitHall", (4900, -525, 0), 180.0)

    # story characters (placeholders: cylinder body + sphere head)
    ghost = "OverlapAllDynamic"   # scripted characters never block the player
    girl = story_actor("BP_StoryActor", "Girl_SubjectG", (2200, 500, 75), (0.45, 0.45, 1.5), mat("MI_Girl"), 180.0,
                       DisplayName="Girl", MoveSpeed=230.0, bSweepRoute=False,
                       RouteA=[V(2300, 420, 75), V(2300, 60, 75), V(2700, 0, 75), V(4300, 0, 75)])
    # Grifinik waits invisible just inside the door, behind where the guards will stand
    grif = story_actor("BP_StoryActor", "Grifinik", (2300, 250, 110), (0.6, 0.6, 2.2), mat("MI_Grifinik"), 90.0,
                       DisplayName="Grifinik", MoveSpeed=230.0, bSweepRoute=False,
                       RouteA=[V(2300, 60, 110), V(2700, -40, 110), V(4300, -40, 110)])
    # the Foundation guard who walks you from the hub to Observation B
    escort = story_actor("BP_StoryActor", "Guard_Escort", (430, 110, 90), (0.55, 0.55, 1.8), mat("MI_Guard"), 180.0,
                         DisplayName="Guard", MoveSpeed=150.0, bSweepRoute=False,
                         RouteA=[V(700, 90, 90), V(1090, 95, 90)],                                   # to the security door
                         RouteB=[V(1300, 95, 90), V(1700, 95, 90), V(1700, 330, 90), V(1600, 680, 90)],  # into Observation B
                         RouteC=[V(1700, 330, 90), V(1730, 80, 90), V(2120, 70, 90)])               # to the girl's door
    # the four guards who come for the girl: they line up between the door and the player
    guards, pools = [], []
    finals = [(2160, 350), (2250, 330), (2350, 330), (2440, 350)]
    for i, y0 in enumerate((-150, -50, 50, 150)):
        fx, fy = finals[i]
        lane = -60 + 40 * i
        g = story_actor("BP_StoryActor", f"Guard_{i + 1}", (1300, y0, 90), (0.55, 0.55, 1.8), mat("MI_Guard"), 0.0,
                        DisplayName="Guard", MoveSpeed=260.0, bSweepRoute=False,
                        RouteA=[V(2300 - 40 * (1.5 - i), y0 * 0.4, 90), V(2300, 260, 90), V(fx, fy, 90)],
                        RouteB=[V(2300, 260, 90), V(2300, lane, 90), V(2700, lane, 90), V(4300, lane, 90)])
        guards.append(g)
        pool = spawn(unreal.StaticMeshActor, (fx, fy, 1), 0.0, f"BloodPool_{i + 1}", "Story")
        pool.static_mesh_component.set_static_mesh(unreal.load_asset(L.CYLINDER))
        pool.static_mesh_component.set_material(0, mat("MI_Blood"))
        pool.static_mesh_component.set_collision_profile_name("NoCollision")
        pool.set_actor_scale3d(vec(1.3 + 0.2 * (i % 2), 1.1, 0.02))
        pool.set_actor_hidden_in_game(True)
        pools.append(pool)
    for a in [girl, grif, escort] + guards:
        a.static_mesh_component.set_collision_profile_name(ghost)
    # where the cutscene puts you (facing the door) and the girl (behind you)
    player_spot = spawn(unreal.TargetPoint, (2300, 545, 100), -90.0, "Cutscene_PlayerSpot", "Story")
    girl_spot = spawn(unreal.TargetPoint, (2300, 700, 75), 0.0, "Cutscene_GirlSpot", "Story")

    monster = story_actor("BP_SCP682", "SCP-682", (3400, -800, 60), (4.0, 1.6, 1.2), mat("MI_Monster"), 90.0,
                          mesh=L.CUBE, DisplayName="SCP-682", bSweepRoute=False, ChaseSpeed=430.0,
                          RouteB=[V(3400, -60, 60), V(3400, -800, 60)])

    # story triggers (box is 200x200x200 at scale 1)
    trigger(1, (1850, 500, 0), (1.2, 2.5, 1.5))     # observation room, in front of the glass
    trigger(2, (2300, 560, 0), (2.4, 1.9, 1.5))     # inside the girl's room
    trigger(3, (2300, 0, 0), (1.8, 1.6, 1.5))       # corridor outside the girl's room, after the cutscene
    chase = trigger(4, (3950, 0, 0), (1.0, 2.0, 1.5))  # corridor past the 682 chamber, by the locker room
    trigger(5, (4600, 0, 0), (1.0, 2.0, 1.5))       # entering the exit hall
    trigger(6, (5900, 0, 0), (1.5, 2.5, 1.5))       # beyond the exit door

    checkpoint = spawn(unreal.TargetPoint, (2950, 0, 100), 0.0, "Checkpoint_Chase", "Story")

    # director: one actor that runs the whole mission
    d = spawn_bp("BP_StoryDirector", (300, 0, 320), 0.0, "StoryDirector", "Story")
    setp(d, Girl=girl, Grifinik=grif, Monster=monster, GirlDoor=girl_door, WingDoor=wing_door, ExitDoor=exit_door,
         Phone=phone, GuardCard=kc3, ChaseTrigger=chase, Checkpoint=checkpoint, ChamberGlass=chamber_glass,
         Escort=escort, SecurityDoor=sec_door, ObsDoor=obs_door, PlayerSpot=player_spot, GirlSpot=girl_spot,
         Guards=guards, BloodPools=pools, MainLights=main_lights, AlarmLights=alarm_lights)
    # sanity check the wiring
    for prop in ("Girl", "Grifinik", "Monster", "GirlDoor", "WingDoor", "ExitDoor", "Phone", "GuardCard",
                 "ChaseTrigger", "Checkpoint", "ChamberGlass", "Escort", "SecurityDoor", "ObsDoor", "PlayerSpot",
                 "GirlSpot"):
        try:
            if d.get_editor_property(prop) is None:
                err(f"director.{prop} is not set")
        except Exception as e:
            err(f"director.{prop}: {e}")
    for prop, n in (("Guards", 4), ("BloodPools", 4), ("MainLights", len(main_lights)), ("AlarmLights", len(alarm_lights))):
        try:
            got = len(d.get_editor_property(prop))
            if got != n:
                err(f"director.{prop} has {got}, expected {n}")
        except Exception as e:
            err(f"director.{prop}: {e}")


# ---------------------------------------------------------------------------

def new_level():
    if L.EAL.does_asset_exist(MAP):
        # reuse the existing map (it may be the editor's startup map, which can't be deleted while loaded)
        if not LES.load_level(MAP):
            raise RuntimeError("could not load " + MAP)
        keep = (unreal.WorldSettings,)
        actors = [a for a in EAS.get_all_level_actors() if not isinstance(a, keep)]
        EAS.destroy_actors(actors)
        left = [a.get_name() for a in EAS.get_all_level_actors() if not isinstance(a, keep)]
        log(f"cleared {len(actors)} old actors, left: {left}")
        return
    L.open_blank_map()
    L.ensure_dir(L.MAP_DIR)
    ok = False
    try:
        ok = LES.new_level(MAP, False)
    except TypeError:
        ok = LES.new_level(MAP)
    if not ok:
        raise RuntimeError("new_level failed")


def main():
    global WALL, FLOOR, CEIL, GLASS, DESK, LOCKER, HAZARD, PHONE_M
    try:
      with L.tool_raising_exceptions():
        new_level()
        WALL, FLOOR, CEIL = mat("MI_Wall"), mat("MI_Floor"), mat("MI_Ceiling")
        GLASS, DESK, LOCKER, HAZARD, PHONE_M = mat("M_Glass"), mat("MI_Desk"), mat("MI_Locker"), mat("MI_Hazard"), mat("MI_Phone")

        build_geometry()
        chamber_glass = box("ChamberGlass_682", (3400, -200, H / 2), (1000, 12, H), GLASS, "Geometry/Glass")
        main_l, alarm_l = build_lights()
        build_signs()
        build_gameplay_actors(chamber_glass, main_l, alarm_l)

        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        ws = world.get_world_settings()
        setp(ws, default_game_mode=L.bp_class("BP_BreakoutGameMode"))

        if not LES.save_current_level():
            err("save_current_level returned False")
        log(f"level built: {_count['n']} boxes, {len(main_l)} main lights, {len(alarm_l)} alarm lights")
    except Exception:
        import traceback
        err("FATAL: " + traceback.format_exc())
    L.report(REPORT)


WALL = FLOOR = CEIL = GLASS = DESK = LOCKER = HAZARD = PHONE_M = None
main()
