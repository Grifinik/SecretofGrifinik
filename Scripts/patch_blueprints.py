"""Brings the saved Blueprints (made with Unreal 5.8 on 22 Dec 2026) up to date without deleting and rebuilding them.

    .\\Scripts\\run_build.ps1 patch_blueprints

Why: build_gameplay.py and build_offshore.py write every graph as text, and Unreal 5.9 has another text language for
graphs. The saved Blueprints still load and work in 5.9, and since that build only the parts below changed: the real
weapons, the key card, the walk-in locker, SCP-682's model with its animations, and Grifinik's real armour.
So: never run the assets / graphs steps of those two scripts in 5.9 (they delete the Blueprints first); run this.

It can run again at any time: what is already there is only set again. The changed graphs are listed, in the old text,
in Scripts/patch_blueprints_graphs.md; graphs() below writes them in 5.9's language.
Needs the imported art (import_env.py), characters (import_characters.py) and hands (import_hands.py). Writes
Saved/patch_blueprints_report.txt; it should say ERRORS (0).
"""

import difflib
import os
import re
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bo_lib as L  # noqa: E402
import env_art  # noqa: E402
import ue59_tools as T  # noqa: E402
from bo_lib import err, log, vec  # noqa: E402

REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "patch_blueprints_report.txt")
BEAST_DIR = "/Game/Characters/SCP682"
MANNY = "/Game/Characters/Mannequins/Anims"
HANDS = "/Game/Characters/People/%s/SM_%s_Hands_%s"   # who, who, Pistol or Rifle
BACK_CM, BACK_SPEED = 100.0, 170.0   # SCP-682 steps back from the doorway: how far (cm), how fast (cm/s)


def comp(bp, name):
    """The component `name` of a Blueprint (its template), or None."""
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    for h in sub.k2_gather_subobject_data_for_blueprint(bp):
        data = lib.get_data(h)
        if str(lib.get_variable_name(data)) == name:
            return lib.get_object_for_blueprint(data, bp)
    return None


def need(bp, name):
    c = comp(bp, name)
    if c is None:
        raise RuntimeError(f"{bp.get_name()} has no component {name}")
    return c


def art(name):
    m = env_art.art_mesh(name)
    if m is None:
        raise RuntimeError(f"{name} is not imported: run import_env first")
    return m


def weapons():
    """Your own pistol and rifle, and the rifle in other people's hands: one real mesh each, the box parts are empty."""
    p = L.load_bp("BP_BreakoutPlayer")
    env_art.item_look(need(p, "PistolMesh"), "SM_Pistol_Guard")
    env_art.item_look(need(p, "RifleMesh"), "SM_Rifle_Compact")
    for n in ("PistolGrip", "RifleMag", "RifleStock"):
        need(p, n).set_static_mesh(None)
    s = L.load_bp("BP_StoryActor")
    gun = need(s, "Gun")
    env_art.wear(gun, art("SM_Rifle_Faction"))
    L.set_props(gun, relative_scale3d=vec(1, 1, 1))
    # marks without a mesh: the tests measure the hands with them (cm, seen from the gun)
    for n, at in (("RifleBarrel", (44.5, 0.0, -1.3)), ("RifleGrip", (-5.3, 0.0, -8.3)),
                  ("RifleGuard", (26.5, 0.0, -2.5)), ("RifleMag", (6.5, 0.0, -9.8))):
        c = need(s, n)
        c.set_static_mesh(None)
        L.set_props(c, relative_location=vec(*at), relative_scale3d=vec(1, 1, 1))
    return [p, s]


def small_things():
    k = L.load_bp("BP_Keycard")
    env_art.item_look(need(k, "CardMesh"), "SM_Keycard", (0, 0, -1), scale=0.7)
    # the real card has no collision: a box as big as the old card stops the "look at" trace (as in BP_Pickup)
    b = comp(k, "Box") or L.add_comp(k, unreal.BoxComponent, "Box")
    L.set_props(b, box_extent=vec(15, 10, 5))
    b.set_collision_profile_name("UI")
    # the walk-in locker with open doors; the four boards stay as its invisible collision
    h = L.load_bp("BP_HidingSpot")
    c = comp(h, "Art") or L.mesh_comp(h, "Art", L.CUBE, collision="NoCollision")
    env_art.wear(c, art("HideLocker"))
    for n in ("Back", "Left", "Right", "Top"):
        L.set_props(need(h, n), visible=False, cast_shadow=False)
    return [k, h]


def rain():
    """Mission 2's rain: three times as many streaks, a third as wide (as in build_offshore.py)."""
    r = unreal.load_asset("/Game/Offshore/Blueprints/BP_Rain")
    edit(r, "EventGraph", (f"{VEC} 0.014 0.014 0.55)", f"{VEC} 0.0046 0.0046 0.5)"))
    if L.BT.get_default_object(r).get_editor_property("PerTile") != 210:
        L.set_defaults(r, {"PerTile": 210})
    L.compile_bp(r)
    L.EAL.save_loaded_asset(r, only_if_is_dirty=False)
    return []   # (saved here, like the targets)


def targets():
    """The firing range's target (Mission 2): the board stands on its post and has round rings (as in build_offshore.py)."""
    t = unreal.load_asset("/Game/Offshore/Blueprints/BP_RangeTarget")
    m = "/Game/Offshore/Materials/"
    L.set_props(need(t, "Post"), relative_location=vec(0, 0, 35), relative_scale3d=vec(0.08, 0.08, 0.7))
    for n, x, size, colour in (("Ring", 2.0, 50, "MI_Red"), ("Ring2", 2.4, 36, "MI_Target"), ("Ring3", 2.8, 22, "MI_Red"),
                               ("Ring4", 3.2, 8, "MI_Target")):
        c = comp(t, n) or L.add_comp(need(t, "Pivot"), unreal.StaticMeshComponent, n)
        L.set_props(c, static_mesh=unreal.load_asset(L.CYLINDER), relative_location=vec(x, 0, 62),
                    relative_scale3d=vec(size / 100.0, size / 100.0, 0.01),
                    relative_rotation=unreal.Rotator(roll=0.0, pitch=90.0, yaw=0.0))
        c.set_material(0, unreal.load_asset(m + colour))
        c.set_collision_profile_name("NoCollision")
    L.compile_bp(t)
    L.EAL.save_loaded_asset(t, only_if_is_dirty=False)
    return []   # (saved here: the others are Mission 1's)


def beast():
    """SCP-682's model (Beast), shown instead of the box, with the variables and functions that move it."""
    m = L.load_bp("BP_SCP682")
    mesh = unreal.load_asset(f"{BEAST_DIR}/SKM_SCP682")
    if mesh is None:
        raise RuntimeError("SKM_SCP682 is not imported: run import_characters first")
    if comp(m, "Beast") is None:
        for n, t in (("BeastAnim", "int"), ("BeastSpeed", "float"), ("BeastLast", "Vector"), ("BeastYaw", "float"),
                     ("BeastUntil", "float")):
            L.add_var(m, n, t)
        L.add_fn(m, "BeastTick", [("DeltaSeconds", "float")])
        L.add_fn(m, "PlayOnce", [("Which", "int")])
        L.add_comp(m, unreal.SkeletalMeshComponent, "Beast")
        L.compile_bp(m)
    try:   # how far it still steps back (cm) without turning round (see way_home)
        L.BT.get_default_object(m).get_editor_property("BackLeft")
    except Exception:  # noqa: BLE001
        L.add_var(m, "BackLeft", "float")
        L.compile_bp(m)
    c = need(m, "Beast")
    L.set_props(c, skeletal_mesh_asset=mesh, relative_location=vec(0, 0, -50), absolute_scale=True,
                relative_rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0), bounds_scale=1.6,
                animation_mode=unreal.AnimationMode.ANIMATION_SINGLE_NODE,
                visibility_based_anim_tick_option=unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    c.set_collision_profile_name("NoCollision")   # (the box still stops your bullets)
    return [m]


# ---------------------------------------------------------------------------
# Graphs, in 5.9's language (Docs/GRAPHS_5.9.md)
# ---------------------------------------------------------------------------
ACTOR = "/Game/Breakout/Blueprints/BP_StoryActor"
BEAST = "/Game/Breakout/Blueprints/BP_SCP682"
SETLOC = "(`SceneComponent.K2_SetRelativeLocation`"
VEC = "(`KismetMathLibrary.MakeVector`"
NOW = "(`KismetSystemLibrary.GetGameTimeInSeconds`)"
COLOR = "(`MeshComponent.SetVectorParameterValueOnMaterials`"


def edit(bp, scope, *pairs):
    """Changes pieces of one graph (or of one event: "EventGraph/Name"). Every (old, new) must be there exactly once;
    a piece that is new already stays. Reads the graph again afterwards to see that the changes are in it.
    (old, new, seen): Unreal reads the new piece back as "seen" (it numbers its _returnvalue names again).
    old may be a tuple: the first text, or what an earlier version of this script made of it."""
    text = before = T.read_dsl(bp, scope)
    where = f"{bp.get_name()}.{scope}"
    pairs = [(p[0], p[1], p[-1]) for p in pairs]
    for old, new, seen in pairs:
        if text.count(seen) == 1:
            continue
        if isinstance(old, tuple):
            old = next((o for o in old if text.count(o) == 1), old[0])
        if text.count(old) != 1:
            raise RuntimeError(f"{where}: {text.count(old)} times in the graph instead of once: {old}")
        text = text.replace(old, new)
    if text == before:
        log(f"{where}: is up to date")
        return
    for w in T.write_dsl(bp, text, scope):
        log(f"{where}: warning: {w}")
    after = T.read_dsl(bp, scope)
    if after != text:
        d = "\n".join(difflib.unified_diff(text.splitlines(), after.splitlines(), "written", "read", lineterm="", n=0))
        lost = [seen for _old, _new, seen in pairs if after.count(seen) != 1]
        (err if lost else log)(f"{where}: reads differently from what was written:\n{d}")
    log(f"{where}: changed")


def renumber(bp, scope, *pairs):
    """Numbers that an earlier version of this script has put into a graph: (old, new). What is not there is skipped."""
    text = before = T.read_dsl(bp, scope)
    for old, new in pairs:
        text = text.replace(old, new)
    if text != before:
        write(bp, scope, text)


def write(bp, name, text):
    """Writes a whole function."""
    for w in T.write_dsl(bp, text, name):
        log(f"{bp.get_name()}.{name}: warning: {w}")
    log(f"{bp.get_name()}.{name}: written")


def anim(name, loop):
    a = f"{BEAST_DIR}/A_SCP682_{name}"
    if unreal.load_asset(a) is None:
        raise RuntimeError(f"{a} is not imported: run import_characters first")
    return f'(`SkeletalMeshComponent.PlayAnimation` (`self.Beast`) "{a}.A_SCP682_{name}" {"true" if loop else "false"})'


def beast_tick():
    """The model turns softly after the box and walks as fast as it really moves (also when others push it along)."""
    yaw = "(.yaw (`self.K2_GetActorRotation`))"
    turn = "(`KismetMathLibrary.MakeRotator` 0.0 0.0 "
    return f"""(fn `BeastTick`
  (params (DeltaSeconds))
  (bind _dt (select `bool` (> DeltaSeconds 0.001) :`false` 0.001 :`true` DeltaSeconds))
  (bind _raw (/ (`KismetMathLibrary.Vector_Distance` (`self.K2_GetActorLocation`) (`self.BeastLast`)) _dt))
  (set `self.BeastSpeed` (`KismetMathLibrary.FInterpTo` (`self.BeastSpeed`) (select `bool` (> _raw 900.0) :`false` _raw :`true` 900.0) DeltaSeconds 8.0))
  (set `self.BeastLast` (`self.K2_GetActorLocation`))
  (set `self.BeastYaw` (.yaw (`KismetMathLibrary.RInterpTo` {turn}(`self.BeastYaw`)) {turn}{yaw}) DeltaSeconds 5.0)))
  (`SceneComponent.K2_SetRelativeRotation` (`self.Beast`) {turn}(- (- (`self.BeastYaw`) {yaw}) 90.0)) false false)
  (if (>= {NOW} (`self.BeastUntil`))
    (bind _speed (`self.BeastSpeed`))
    (bind _want (select `bool` (< _speed 25.0) :`false` (select `bool` (< _speed 230.0) :`false` 3 :`true` 2) :`true` 1))
    (if (!= _want (`self.BeastAnim`))
      (set `self.BeastAnim` _want)
      (if (== _want 1)
        {anim("Idle", True)}
        (elif (== _want 2)
          {anim("Walk", True)}
          (else
            {anim("Run", True)}))))
    (bind _pace (/ _speed (select `bool` (== _want 2) :`false` 430.0 :`true` 120.0)))
    (`SkeletalMeshComponent.SetPlayRate` (`self.Beast`) (* (select `bool` (> (`self.BackLeft`) 0.0) :`false` 1.0 :`true` -1.0) (select `bool` (== _want 1) :`false` (select `bool` (< _pace 0.5) :`false` (select `bool` (> _pace 1.9) :`false` _pace :`true` 1.9) :`true` 0.5) :`true` 1.0)))))"""


def play_once():
    """1 sniff, 2 lunge, 3 roar, 4 smash, 5 tail swing, 6 hurt; until it is over BeastTick leaves the model alone."""
    moves = (("Sniff", 3.0), ("Lunge", 1.2), ("Roar", 2.5), ("Smash", 1.0), ("TailSwing", 1.5), ("Hurt", 0.6))
    chain = ""
    for i, (name, seconds) in reversed(list(enumerate(moves, 1))):
        chain = (f"({'if' if i == 1 else 'elif'} (== Which {i}) {anim(name, False)} "
                 f"(set `self.BeastUntil` (+ {NOW} {seconds})){' ' + chain if chain else ''})")
    return f"""(fn `PlayOnce`
  (params (Which))
  (set `self.BeastYaw` (.yaw (`self.K2_GetActorRotation`)))
  (set `self.BeastAnim` (+ 10 Which))
  {chain}
  (`SkeletalMeshComponent.SetPlayRate` (`self.Beast`) 1.0))"""


def armour_only_without_body(g):
    """Grifinik.ExtraSetup: the gray box armour is put on only when he does not wear his real body."""
    text = T.read_dsl(g, "ExtraSetup")
    if "(`self.bRealBody`)" in text:
        log("BP_Grifinik.ExtraSetup: is up to date")
        return
    lines = text.rstrip("\n").split("\n")
    parts = [i for i, s in enumerate(lines)
             if s.startswith(("  (`SceneComponent.K2_AttachToComponent` ", "  (`SceneComponent.SetVisibility` "))]
    if len(parts) != 122 or parts != list(range(parts[0], parts[0] + 122)):
        raise RuntimeError(f"BP_Grifinik.ExtraSetup: not the 61 armour parts, attached and shown ({len(parts)} lines)")
    a, b = parts[0], parts[-1] + 1
    lines[a:b] = ["  (if (not (`self.bRealBody`))"] + ["  " + s for s in lines[a:b]]
    lines[b] += ")"   # (the last part: the list is one line longer now)
    write(g, "ExtraSetup", "\n".join(lines))


def glass_scene(d):
    """The event with the scene at SCP-682's glass: it was the end of Free682, glass() makes it an event of its own."""
    return "EventGraph/GlassScene" if "(event `GlassScene`" in T.read_dsl(d, "") else "EventGraph/Free682"


def graphs():
    """The changed graphs of patch_blueprints_graphs.md, in 5.9's graph language. Returns the Blueprints it touched."""
    p = L.load_bp("BP_BreakoutPlayer")
    edit(p, "FindCamRig",
         (f"{SETLOC} (`self.PistolMesh`) {VEC} 44.0 6.0 -10.0)", f"{SETLOC} (`self.PistolMesh`) {VEC} 44.0 5.0 -8.0)"),
         (f"{SETLOC} (`self.RifleMesh`) {VEC} 34.0 8.0 -10.0)", f"{SETLOC} (`self.RifleMesh`) {VEC} 31.0 8.0 -9.5)"))
    aim = f"{SETLOC} (`self.PistolMesh`) {VEC} %s (select `bool` (`self.bNoShoot`) :`false` %s :`true` -45.0))"
    edit(p, "AimTick", (aim % ("44.0 6.0", "-10.0"), aim % ("44.0 5.0", "-8.0")))

    m = L.load_bp("BP_SCP682")
    write(m, "PlayOnce", play_once())
    write(m, "BeastTick", beast_tick())
    for fn, after, extra in (
            ("StartChase", "  (set `self.bCameThrough` false)\n", "  (set `self.BeastUntil` 0.0)\n"),
            ("CatchPlayer", "  (set `self.bChasing` false)\n", "  (`self.PlayOnce` self 2)\n"),
            ("Hurt", "  (set `self.Hits` (+ (`self.Hits`) 1))\n", "  (`self.PlayOnce` self 6)\n")):
        edit(m, fn, (after, after + extra))
    chase = "  (if (`self.bChasing`)\n    (if (`self.bExiting`)\n"
    edit(m, "CustomTick", (chase, "  (`self.BeastTick` self DeltaSeconds)\n" + chase))
    L.compile_bp(m)

    g = L.load_bp("BP_Grifinik")
    armour_only_without_body(g)
    red, green = f"{VEC} 1.0 0.03 0.02)", f"{VEC} 0.05 1.0 0.25)"
    first = f"{COLOR} (`self.VisorArc1`) \"Color\" "
    body = f"{COLOR} (`self.Body`) \"MoodColor\" "
    edit(g, "SetVisor",
         (f"    {first}{red}", f"    {body}{red})\n    {first}{red}"),
         (f"      {first}{green}", f"      {body}{green})\n      {first}{green}"))

    d = L.load_bp("BP_StoryDirector")
    # without a sound device (the tests run with -NoSound) there is no sound to stop
    for fn, pad, audio, end in (("PhoneChoice", "    ", "RingAudio", "\n"), ("StopAlarmSound", "  ", "AlarmAudio", ")")):
        stop = f"(`AudioComponent.Stop` (`self.{audio}`))"
        edit(d, fn, (f"{pad}{stop}{end}", f"{pad}(if (`KismetSystemLibrary.IsValid` (`self.{audio}`))\n{pad}  {stop}){end}"))

    def wait(seconds):
        return f"  (`KismetSystemLibrary.Delay` {seconds})\n"

    def play(which):
        return f"  (`{BEAST}.PlayOnce` (`self.Monster`) {which})\n"

    def stand(still):
        return f"  (set `{ACTOR}.bPaused` (`self.Monster`) {still})\n"

    sniff = "  (`GameplayStatics.PlaySound2D` \"/Game/Breakout/Audio/S_Sniff.S_Sniff\""
    scare = "  (`self.Scare` self 1.0)\n"
    teeth = "Its lips slide back from rows of teeth.\" (struct :`R` 0.95 :`G` 0.95 :`B` 0.95 :`A` 1.0) 3.0)\n"
    face = f"  (`{ACTOR}.FaceActor` (`self.Monster`) (`GameplayStatics.GetPlayerCharacter` 0))\n"
    edit(d, glass_scene(d),
         (f"{sniff} 0.9)\n", f"{sniff} 0.9)\n{play(1)}"),
         (f"{sniff})\n{scare}", f"{sniff})\n{play(1)}{scare}"),
         (teeth + wait("3.0"), teeth + wait("2.4") + play(3) + wait("0.6")))
    edit(d, "EventGraph/NearMiss",
         (face, face + play(2)),
         (wait("3.7"), wait("3.7") + play(1)),
         (wait("2.2"), wait("1.5") + stand("true") + play(5) + wait("0.7")),
         (wait("0.8"), wait("0.8") + stand("false")))
    return [p, m, g, d]


def way_home():
    """The end of the chase. SCP-682 is 5.8 m long and the changing room 3.8 m deep: with its head in the doorway, turned
    a little, its tail lies free between the wall and the lockers. Then it steps back, turns inside the room and leaves for
    the room's far end (RouteB's third point), where it vanishes behind the rubble. (It used to walk through the walls and
    the staff lobby.)"""
    m = L.load_bp("BP_SCP682")
    tick = "  (`self.BeastTick` self DeltaSeconds)\n  (if (`self.bChasing`)\n"
    step = f"(* DeltaSeconds {BACK_SPEED})"
    back = f"""  (if (> (`self.BackLeft`) 0.0)
    (`self.K2_AddActorLocalOffset` {VEC} (* (`KismetMathLibrary.FMin` (`self.BackLeft`) {step}) -1.0)) false true)
    (set `self.BackLeft` (`KismetMathLibrary.FMax` (- (`self.BackLeft`) {step}))))
"""
    edit(m, "CustomTick", (tick, back + tick))
    d = L.load_bp("BP_StoryDirector")
    door = "(.x (`self.K2_GetActorLocation` (`|GetArrayItem` (`self.Rubble`))))"   # the heap lies in the doorway's middle
    route = f"  (`{ACTOR}.StartRoute` (`self.Monster`) 1 %s true)\n"
    pace = "235.0"   # so that it stops with its tail in the doorway, where you see it strike
    wait = "  (`KismetSystemLibrary.Delay` %s)\n"
    edit(d, "EventGraph/NearMiss",
         (f"{VEC} (.x _returnvalue) (+ _nearmissy 260.0)", f"{VEC} (+ {door} 90.0) (+ _nearmissy 370.0)"),
         (f"{VEC} (.x _returnvalue_2) (- _nearmissy 160.0)", f"{VEC} (- (.x _returnvalue_2) 105.0) (- _nearmissy 40.0)",
          f"{VEC} (- (.x _returnvalue) 105.0) (- _nearmissy 40.0)"),
         (wait % "4.2" + route % "260.0", wait % "3.3" + f"  (set `{BEAST}.BackLeft` (`self.Monster`) {BACK_CM})\n" + wait % "0.9" + route % pace
          + f"  (set `{ACTOR}.WpIndex` (`self.Monster`) 2)\n"))
    return [m, d]


def calm():
    """bCalm: a guard holds his rifle low (make_calm_anims.py) as long as nothing is wrong. AnimTick changes the animation
    as soon as bCalm changes. The soldiers outside at the end of Mission 1 are only calm if you answered the phone."""
    s = L.load_bp("BP_StoryActor")
    cdo = L.BT.get_default_object(s)
    for n, ed in (("bCalm", True), ("bCalmNow", False)):
        try:
            cdo.get_editor_property(n)
        except Exception:  # noqa: BLE001
            L.add_var(s, n, "bool", editable=ed)
    L.compile_bp(s)
    play = "(`SkeletalMeshComponent.PlayAnimation` (`self.Body`) \"%s.%s\" true)"
    pairs = []
    for old, new in ((f"{MANNY}/Rifle/MF_Rifle_Idle_ADS", "A_Rifle_Calm_Idle"),
                     (f"{MANNY}/Rifle/Walk/MF_Rifle_Walk_Fwd", "A_Rifle_Calm_Walk")):
        aim = play % (old, old.rsplit("/", 1)[1])
        low = play % (f"/Game/Characters/Anims/{new}", new)
        pad = "\n" + " " * (12 if "Idle" in new else 14)
        pairs.append((f"(if _returnvalue{pad[:-2]}{aim}", f"(if _returnvalue{pad[:-2]}(if (`self.bCalm`){pad}{low}{pad}(else{pad}  {aim}))"))
    if "`self.LookTick`" not in T.read_dsl(s, "AnimTick"):      # (the step "turning" writes the whole function again)
        edit(s, "AnimTick",
             ("(if (not (== _returnvalue_3 (`self.CurAnim`)))\n",
              "(if (or (not (== _returnvalue_3 (`self.CurAnim`))) (!= (`self.bCalm`) (`self.bCalmNow`)))\n"
              "      (set `self.bCalmNow` (`self.bCalm`))\n"),
             *pairs)
    d = L.load_bp("BP_StoryDirector")
    appear = f"  (for _array_element (`self.EndSoldiers`)\n    (`{ACTOR}.Appear` _array_element"
    edit(d, "EventGraph/AfterCall", (appear + "))", appear + f")\n    (set `{ACTOR}.bCalm` _array_element (`self.bAnswered`)))"))
    return [s, d]


def lightning():
    """Lightning also lights the sea behind the command hall's window: MPC_Weather.SeaFlash (import_env.py) follows the
    light SeaFlash. It is read back by M_SeaWindow."""
    weather = "/Game/Art/Env/Materials/MPC_Weather"
    if not L.EAL.does_asset_exist(weather):
        raise RuntimeError(f"{weather} is missing: run import_env.py (materials) first")
    d = unreal.load_asset("/Game/Offshore/Blueprints/BP_OffshoreDirector")
    old = new = ""
    for sea, deck, wait, glow in (("4000000.0", "500000.0", "0.07", " 1.0"), ("0.0", "0.0", "0.12", ""),
                                  ("2500000.0", "300000.0", "0.05", " 0.6"), ("0.0", "0.0", "1.2", "")):   # ("": 0.0)
        a = f"  (`LightComponent.SetIntensity` (`self.SeaFlash`) {sea})\n"
        b = f"  (`LightComponent.SetIntensity` (`self.DeckFlash`) {deck})\n  (`KismetSystemLibrary.Delay` {wait})\n"
        old += a + b
        new += a + f"  (`KismetMaterialLibrary.SetScalarParameterValue` \"{weather}.MPC_Weather\" \"SeaFlash\"{glow})\n" + b
    edit(d, "EventGraph/Lightning", (old, new))
    L.compile_bp(d)
    L.EAL.save_loaded_asset(d, only_if_is_dirty=False)
    return []   # (saved here, like the targets)


def hands():
    """Your own arms on the raised weapon (import_hands.py): children of the two weapons, so ShowGun shows and hides them
    with it. The lab coat's or, with the vest, the squad's. While you aim, the arms of your own body are hidden.
    Weapons and hands are drawn as first-person parts, like your body: otherwise it covers them when you look down."""
    p = L.load_bp("BP_BreakoutPlayer")
    mine = unreal.FirstPersonPrimitiveType.FIRST_PERSON
    for weapon in ("Pistol", "Rifle"):
        c = comp(p, f"{weapon}Hands") or L.add_comp(need(p, f"{weapon}Mesh"), unreal.StaticMeshComponent, f"{weapon}Hands")
        sm = unreal.load_asset(HANDS % ("Scientist", "Scientist", weapon))
        if sm is None:
            raise RuntimeError("the hands are not imported: run import_hands first")
        L.set_props(c, static_mesh=sm, relative_location=vec(0, 0, 0), relative_scale3d=vec(1, 1, 1), visible=False,
                    cast_shadow=False, first_person_primitive_type=mine)
        L.set_props(need(p, f"{weapon}Mesh"), first_person_primitive_type=mine)
        c.set_collision_profile_name("NoCollision")
    L.compile_bp(p)

    def wear(who, pad):
        return "".join(f"\n{pad}(`StaticMeshComponent.SetStaticMesh` (`self.{w}Hands`) \"{HANDS % (who, who, w)}.SM_{who}_Hands_{w}\")"
                       for w in ("Pistol", "Rifle"))

    body = "(`SkeletalMeshComponent.SetSkeletalMeshAsset` _asskeletal_mesh_component \"/Game/Characters/People/%s/SKM_%s_v2_FP.SKM_%s_v2_FP\")"
    squad, coat = body % (("Squad",) * 3), body % (("Scientist",) * 3)
    edit(p, "WearBody", (squad, squad + wear("Squad", "    ")),
         (coat + ")))", coat + wear("Scientist", "      ") + "))\n  (`self.ShowGun` self))"))   # (a new mesh has all its bones)
    rifle = "(`SceneComponent.SetVisibility` (`self.RifleMesh`) (and (`self.bAiming`) (== (`self.Weapon`) 3)) true)"
    skin = "(`SkinnedMeshComponent.%s` _asskeletal_mesh_component \"upperarm_%s\"%s)"
    edit(p, "ShowGun", (rifle + ")", rifle + f"""
  (bind _asskeletal_mesh_component (cast `SkeletalMeshComponent` (`self.CamRig`)))
  (if (`self.bAiming`)
    {skin % ("HideBoneByName", "l", ' "PBO_None"')}
    {skin % ("HideBoneByName", "r", ' "PBO_None"')}
    (else
      {skin % ("UnHideBoneByName", "l", "")}
      {skin % ("UnHideBoneByName", "r", "")})))"""))
    return [p]


# ---------------------------------------------------------------------------
# After Alex's first play of Mission 1 (29 Dec 2026)
# ---------------------------------------------------------------------------
PLAYER = "/Game/Breakout/Blueprints/BP_BreakoutPlayer"
LINE = "GrifinikEscort"
ME = "(`GameplayStatics.GetPlayerCharacter` 0)"
HERE = "(`self.K2_GetActorLocation` %s)"
RED, WHITE = "(struct :`R` 1.0 :`G` 0.25 :`B` 0.2 :`A` 1.0)", "(struct :`R` 0.95 :`G` 0.95 :`B` 0.95 :`A` 1.0)"
PURPLE = "(struct :`R` 0.8 :`G` 0.5 :`B` 1.0 :`A` 1.0)"
FEAR_SPRINT, SPRINT = 720.0, 600.0   # how fast you sprint while SCP-682 is after you, and otherwise (cm/s)
FEAR_TIME = 14.0                     # ...and how long your breath lasts then (s): a perfect run to the staff lobby takes about 12.5
FEAR_REST = 0.2                      # ...and what you get back when you stop (s of breath per second; otherwise 1)
STAGGER, TIRED = 430.0, 120.0        # out of breath: you stagger on this fast in the chase, and otherwise (cm/s)
CATCH, CATCH_RUNNING = 230.0, 150.0   # it has you this close (cm): you stand or walk; you run (in the zigzag you pass close to it)
START_MERCY = 3.2                    # at the start it comes right up to you and snaps, but gives you this long to turn and run (s)
RUNNING, MERCY, HEAD_START = 400.0, 1.6, 1.2   # you run (cm/s); it holds back this long after that (s); it snaps at you first (s)
# SCP-682 behind you (its middle; its jaws are 2 m nearer): it comes up fast from far away and stays about 6 m behind you
FAR, FAR_PACE, NEAR, NEAR_PACE = 760.0, 1150.0, 620.0, 860.0        # (cm, cm/s)
CREEP, HOLD_NEAR, HOLD_CLOSE = 360.0, 560.0, 60.0   # nearer: you walk or stand; you run (6.2 m, 4.3 m behind you)
# Through the cells it bursts straight on along the middle row, and your zigzag crosses that row in every cell. So while you
# run it waits this far behind you along the row (cm): it breaks through the wall beside you, never into the cell ahead
IN_THE_CELLS, BESIDE = 2, 330.0      # (the piece of ChasePath through the cells)
BEAT_CALM, BEAT_FAST = 1.0, 0.5      # your heart in the chase: seconds from beat to beat, rested and out of breath
TOO_CLOSE = 700.0                    # fear hides you this close to Grifinik or the girl (cm; it was 400)
TOO_CLOSE_NOW = 560.0                # ...and this close to her at once, without the short pause after hiding
KEEP_OFF = 350.0                     # your run into cover never passes closer to one of them than this
HEAR = 1100.0                        # you hear them talk this far away (it was 800)
SPY_ROW = -4000.0                    # the middle of SCP-682's corridor (y; build_breakout.py, row 20)
PAST_SPOT = 650.0                    # both are this far past SpySpot: the 682 scene takes over as soon as you are in its corridor
GLASS_PACE = 140.0                   # they walk the rest of the way to the glass this fast (cm/s) while you watch
GLASS_WAIT = 14.0                    # ...and are put there after this long (s)


def fresh(bp, variables=(), functions=()):
    """Adds the variables (name, type) and functions (name, inputs, outputs) that are not there yet."""
    cdo, new = L.BT.get_default_object(bp), False
    for n, t in variables:
        try:
            cdo.get_editor_property(n)
        except Exception:  # noqa: BLE001
            L.add_var(bp, n, t)
            new = True
    have = T.read_dsl(bp, "")
    for n, inputs, outputs in functions:
        if f"(fn `{n}`" not in have:
            L.add_fn(bp, n, inputs, outputs)
            new = True
    if new:
        L.compile_bp(bp)


def say(text, color, seconds):
    return f'(`self.SayLine` self "{text}" {color} {seconds})'


def me(call, *args):
    """Calls a function of the player's Blueprint (one line, for the end of a function)."""
    return f"(bind _me (cast `{PLAYER}` {ME}))\n  (`{PLAYER}.{call}` _me{''.join(' ' + a for a in args)})"


def fear_legs():
    """While SCP-682 is after you (from its roar until the staff lobby) you sprint faster, and your breath just about lasts to
    the lobby. Out of breath you stagger on: slower, with its jaws right behind you, but still fast enough. Right behind you it
    holds back as long as you run (and for a moment after, so a bump at a door doesn't cost your life). When you walk or stand
    still it gets you. In the cells it stays behind you too: it never cuts you off. The first time it snaps at you before it
    comes after you. You feel its steps, it roars and snaps at you
    on the way, and the shorter your breath, the louder it is, and your heart with it."""
    p, d = L.load_bp("BP_BreakoutPlayer"), L.load_bp("BP_StoryDirector")
    fresh(p, [("bFearLegs", "bool"), ("NextBeat", "float"), ("LastBreath", "float")], [("FearLegs", [("On", "bool")], [])])
    write(p, "FearLegs", f"""(fn `FearLegs`
  (params (On))
  (set `self.bFearLegs` On)
  (set `self.Sprint Speed` (select `bool` On :`false` {SPRINT} :`true` {FEAR_SPRINT}))
  (set `self.Sprint Time` (select `bool` On :`false` 9.0 :`true` {FEAR_TIME}))
  (set `self.Recovering Walk Speed` (select `bool` On :`false` {TIRED} :`true` {STAGGER}))
  (set `self.Sprint Meter` (`self.Sprint Time`))
  (set `self.LastBreath` (`self.Sprint Time`))
  (set `self.Recovering` false)
  (set `CharacterMovementComponent.MaxWalkSpeed` (`self.CharacterMovement`) (select `bool` (`self.Wants to Sprint`) :`false` (`self.Walk Speed`) :`true` (`self.Sprint Speed`))))""")
    fear = "  (`self.FearTick` self DeltaSeconds)"
    # (the first version filled the bar again all the time: you could run without end, and it was not scary)
    endless = fear + "\n  (if (`self.bFearLegs`)\n    (set `self.Sprint Meter` (`self.Sprint Time`))))"
    if endless in T.read_dsl(p, "EventGraph/self.ReceiveTick"):
        edit(p, "EventGraph/self.ReceiveTick", (endless, fear + ")"))
    breath = "(/ (`self.Sprint Meter`) (`self.Sprint Time`))"   # 1 = rested, 0 = out of breath
    edit(p, "FearTick",
         ("  (if (and (> _output_get 0.25) (> _returnvalue (`self.NextFearShake`)))",
          f"  (if (`self.bFearLegs`)\n    (set `self.Fear` (`KismetMathLibrary.FMax` (`self.Fear`) (- 1.0 (* 0.5 {breath}))))\n"
          f"    (if (> _returnvalue (`self.NextBeat`))\n      (set `self.NextBeat` (+ _returnvalue (+ {BEAT_FAST} (* {BEAT_CALM - BEAT_FAST:.2f} {breath}))))\n"
          f"      (`GameplayStatics.PlaySound2D` {asset('/Game/Breakout/Audio/S_Heartbeat')} (- 0.9 (* 0.5 {breath})))))\n"
          "  (if (and (> _output_get 0.25) (> _returnvalue (`self.NextFearShake`)))", "(> _returnvalue (`self.NextBeat`))"),
         ("(set `self.NextBreath` (+ _returnvalue 3.4))",
          f"(set `self.NextBreath` (+ _returnvalue (select `bool` (`self.bFearLegs`) :`false` 3.4 :`true` (+ 1.5 (* 1.9 {breath})))))",
          "(select `bool` (`self.bFearLegs`) :`false` 3.4"))
    # (a stop at a door must not fill the bar again: then the worse you ran, the more breath you would have)
    scared = f"  (if (`self.bFearLegs`)\n    (set `self.Fear` (`KismetMathLibrary.FMax` (`self.Fear`) (- 1.0 (* 0.5 {breath}))))\n"
    edit(p, "FearTick",
         (scared, scared + "    (set `self.Sprint Meter` (`KismetMathLibrary.FMin` (`self.Sprint Meter`) (+ (`self.LastBreath`) "
          f"(* DeltaSeconds {FEAR_REST}))))\n    (set `self.LastBreath` (`self.Sprint Meter`))\n", "(set `self.LastBreath` (`self.Sprint Meter`))"))
    L.compile_bp(p)
    fresh(d, (), [("PlayerFearLegs", [("On", "bool")], [])])
    write(d, "PlayerFearLegs", f"(fn `PlayerFearLegs`\n  (params (On))\n  {me('FearLegs', 'On')})")
    run = "RUN! Through the cells - sprint with SHIFT!"
    faster = run + " Your breath will only just last!"
    endless_words = run + " Fear drives your legs faster than ever."
    legs = "  (`self.PlayerFearLegs` self %s)\n"
    edit(d, "EventGraph/Chase",
         ((say(run, RED, 4.0), say(endless_words, RED, 4.5)), say(faster, RED, 4.5)),
         ("(event `Chase`\n", "(event `Chase`\n" + legs % "true"))
    freeze = "  (`self.PlayerFreeze` self false)\n"
    edit(d, glass_scene(d),
         ((say(run, RED, 3.5), say(endless_words, RED, 4.5)), say(faster, RED, 4.5)),
         (freeze, legs % "true" + freeze))
    edit(d, "EventGraph/NearMiss", ("  (`self.Cinematic` self true)\n", legs % "false" + "  (`self.Cinematic` self true)\n"))
    edit(d, "OnPlayerCaught", ("(fn `OnPlayerCaught`\n", "(fn `OnPlayerCaught`\n" + legs % "false"))

    m = L.load_bp("BP_SCP682")
    fresh(m, [("Mercy", "float"), ("LastYou", "Vector"), ("HeadUntil", "float"), ("NextStep", "float"), ("NextSnap", "float"),
              ("Snaps", "int")], [("ChaseNoise", [("Far", "float")], [])])
    clock, fmax, back = "(`KismetSystemLibrary.GetGameTimeInSeconds`)", "`KismetMathLibrary.FMax`", "  (if (> (`self.BackLeft`) 0.0)\n"
    def pace(near, far=FAR, far_pace=FAR_PACE, mid=NEAR, mid_pace=NEAR_PACE):
        return (f"(select `bool` (> _returnvalue_4 {far}) :`false` (select `bool` (> _returnvalue_4 {mid}) :`false` {near} :`true` {mid_pace})"
                f" :`true` {far_pace})")

    def hold(near):
        return (f"(select `bool` (> (`self.Mercy`) 0.0) :`false` {CREEP} :`true` "
                f"(select `bool` (> _returnvalue_4 430.0) :`false` {HOLD_CLOSE} :`true` {near}))")
    first = (1100.0, 820.0, 650.0, 430.0)   # (how it was before)

    def beside(x):
        return (f"(select `bool` (and (== _chaseindex {IN_THE_CELLS}) (and (> (`self.Mercy`) 0.0) "
                f"(< (- (.x _returnvalue_2) (.x _returnvalue)) {BESIDE}))) :`false` {x})")

    def paced(x):
        return f"(bind _returnvalue_5 (select `bool` (> (`self.HeadUntil`) {clock}) :`false` {x}))"
    write(m, "ChaseNoise", f"""(fn `ChaseNoise`
  (params (Far))
  (bind _near (`KismetMathLibrary.FClamp` (- 1.25 (/ Far 1600.0)) 0.0 1.0))
  (if (and (`self.bChasing`) (> {clock} (`self.HeadUntil`)))
    (if (and (> {clock} (`self.NextStep`)) (> (`self.BeastSpeed`) 200.0))
      (set `self.NextStep` (+ {clock} 0.44))
      (`GameplayStatics.PlaySound2D` {asset('/Game/Breakout/Audio/S_Thud')} (* 0.55 _near))
      (`GameplayStatics.PlayWorldCameraShake` "/Game/Breakout/Blueprints/BP_FearShake.BP_FearShake_C" (`self.K2_GetActorLocation`) 450.0 1800.0))
    (if (and (> {clock} (`self.NextSnap`)) (< Far 760.0))
      (set `self.NextSnap` (+ {clock} (`KismetMathLibrary.RandomFloatInRange` 2.8 4.4)))
      (set `self.Snaps` (+ (`self.Snaps`) 1))
      (`self.PlayOnce` self 2)
      (`GameplayStatics.PlaySound2D` {asset('/Game/Breakout/Audio/S_Roar')} (* 0.7 _near)))))""")
    you = f"(/ (`KismetMathLibrary.Vector_Distance` _returnvalue (`self.LastYou`)) ({fmax} DeltaSeconds 0.001))"
    renumber(m, "CustomTick", ("(> _returnvalue_4 900.0)", f"(> _returnvalue_4 {FAR})"), (":`true` 800.0)", f":`true` {NEAR_PACE})"))
    edit(m, "CustomTick",
         ((f"(bind _returnvalue_5 {pace('300.0', *first)})", paced(pace(hold("150.0"), *first)), paced(pace(hold(HOLD_NEAR)))),
          paced(beside(pace(hold(HOLD_NEAR))))),
         ("  (`self.BeastTick` self DeltaSeconds)\n", "  (`self.BeastTick` self DeltaSeconds)\n  (`self.ChaseNoise` self _returnvalue_4)\n"),
         (back, f"  (set `self.Mercy` (select `bool` (> {you} {RUNNING}) :`false` ({fmax} (- (`self.Mercy`) DeltaSeconds)) :`true` {MERCY}))\n"
                f"  (set `self.LastYou` _returnvalue)\n{back}"),
         (f"(elif (< _returnvalue_4 {CATCH})", f"(elif (< _returnvalue_4 (select `bool` (> (`self.Mercy`) 0.0) :`false` {CATCH} :`true` {CATCH_RUNNING}))"))
    edit(m, "StartChase",
         ("  (set `self.BeastUntil` 0.0)\n",
          f"  (set `self.BeastUntil` 0.0)\n  (set `self.HeadUntil` (select `bool` Exit :`false` (+ {clock} {HEAD_START})))\n"),
         ("  (`self.Appear` self))", "  (`self.Appear` self)\n  (if (not Exit)\n    (`self.PlayOnce` self 2)))"),
         (f"(+ {clock} {HEAD_START})))\n", f"(+ {clock} {HEAD_START})))\n  (set `self.Mercy` {START_MERCY})\n", "(set `self.Mercy`"))
    L.compile_bp(m)
    return [p, d, m]


def hiding():
    """Fear hides you from 7 m away, and it never carries you to a place in front of Grifinik: not to a spot ahead of him
    or the girl while you are behind them, and never along a path that comes close to one of them."""
    d = L.load_bp("BP_StoryDirector")
    fresh(d, [("bPathOk", "bool")], [("HidePathOk", [("Index", "int"), ("From", "Vector"), ("Behind", "bool")], [("Ok", "bool")])])
    if L.BT.get_default_object(d).get_editor_property("WalkTalkRange") != HEAR:
        L.set_defaults(d, {"WalkTalkRange": HEAR})
    grif, girl = HERE % "(`self.Grifinik`)", HERE % "(`self.Girl`)"
    near = "(`KismetMathLibrary.Vector_Distance` _returnvalue_3 %s)"
    apart = "(`KismetMathLibrary.Vector_Distance` %s %s)"
    edit(d, "CheckTooClose", ("(< _returnvalue 400.0)", f"(< _returnvalue {TOO_CLOSE})"),
         (f"(< {apart % (girl, 'Loc')} 400.0)", f"(< {apart % (girl, 'Loc')} {TOO_CLOSE})"))

    def way(who):   # how close the run (from you over A, B and C to the spot) comes to one of them
        legs = [f"(`KismetMathLibrary.GetPointDistanceToSegment` {who} {a} {b})"
                for a, b in (("From", "_a"), ("_a", "_b"), ("_b", "_c"), ("_c", "_spot"))]
        low = "(`KismetMathLibrary.FMin` %s %s)"
        return low % (low % (legs[0], legs[1]), low % (legs[2], legs[3]))

    def keep(who):   # (you may already be closer than KEEP_OFF: then it must not get much closer)
        return f"(`KismetMathLibrary.FMin` {KEEP_OFF} (* 0.9 {apart % ('From', who)}))"

    write(d, "HidePathOk", f"""(fn `HidePathOk`
  (params (Index) (From) (Behind))
  (returns (Ok))
  (bind _spot {HERE % '(`|GetArrayItem` (`self.HideSpots`) Index)'})
  (bind _a (`|GetArrayItem` (`self.HideRunA`) Index))
  (bind _b (`|GetArrayItem` (`self.HideRunB`) Index))
  (bind _c (`|GetArrayItem` (`self.HideRunC`) Index))
  (bind _grif {grif})
  (bind _girl {girl})
  (set `self.bPathOk` (and (>= {way('_grif')} {keep('_grif')}) (>= {way('_girl')} {keep('_girl')})))
  (if (and Behind (`self.bPathOk`))
    (bind _aheada (`self.PlayerAhead` self _a))
    (bind _aheadspot (`self.PlayerAhead` self _spot))
    (set `self.bPathOk` (not (or _aheada _aheadspot))))
  (return (`self.bPathOk`)))""")
    write(d, "HideAtNearest", f"""(fn `HideAtNearest`
  (bind _returnvalue {HERE % ME})
  (bind _returnvalue_2 {grif})
  (bind _hidespots (`self.HideSpots`))
  (bind _bestindex (`self.BestIndex`))
  (set `self.BestScore` 10000000.0)
  (set `self.bHasBest` false)
  (bind _ahead (`self.PlayerAhead` self _returnvalue))
  (for _index (range (`KismetArrayLibrary.Array_Length` _hidespots))
    (bind _returnvalue_3 {HERE % '(`|GetArrayItem` _hidespots _index)'})
    (bind _output (`|GetArrayItem` (`self.HideRunA`) _index))
    (if (or (and (> {near % '_returnvalue_2'} 450.0) (> {near % girl} 450.0)) (< {near % '_returnvalue'} 180.0))
      (bind _seen (`self.SeenFrom` self _returnvalue_2 _returnvalue_3))
      (bind _score (+ (+ {apart % ('_returnvalue', '_output')} {apart % ('_output', '_returnvalue_3')}) (select `bool` _seen :`false` 0.0 :`true` 2500.0)))
      (if (< _score (`self.BestScore`))
        (bind _ok (`self.HidePathOk` self _index _returnvalue (not _ahead)))
        (if _ok
          (bind _clear (`self.ClearLine` self _returnvalue (`KismetMathLibrary.MakeVector` (.x _output) (.y _output) (.z _returnvalue))))
          (if _clear
            (set `self.BestScore` _score)
            (set `self.BestIndex` _index)
            (set `self.bHasBest` true))))))
  (set `self.HideFrom` _returnvalue)
  (if (not (`self.bHasBest`))
    (`self.PlayerCower` self true)
    (else
      (set `self.HideFrom` (`|GetArrayItem` (`self.HideRunA`) _bestindex))
      (set `self.BestSpot` (`|GetArrayItem` _hidespots _bestindex))
      (`KismetArrayLibrary.Array_Clear` (`self.RunTmp`))
      (`KismetArrayLibrary.Array_Add` (`self.RunTmp`) (`|GetArrayItem` (`self.HideRunA`) _bestindex))
      (`KismetArrayLibrary.Array_Add` (`self.RunTmp`) (`|GetArrayItem` (`self.HideRunB`) _bestindex))
      (`KismetArrayLibrary.Array_Add` (`self.RunTmp`) (`|GetArrayItem` (`self.HideRunC`) _bestindex))
      (`KismetArrayLibrary.Array_Add` (`self.RunTmp`) {HERE % '(`self.BestSpot`)'})
      (bind _me (cast `{PLAYER}` {ME}))
      (`{PLAYER}.StartRun` _me (`self.RunTmp`) _returnvalue_2))))""")
    # (the hint "Sneak up..." no longer switches the fear off: that is how you could walk up to them at the glass)
    edit(d, "FollowTick", ("(elif (and (> _returnvalue (`self.NextOverwhelm`)) (not (`self.bSpyHinted`)))",
                           f"(elif (or (> _returnvalue (`self.NextOverwhelm`)) (< _returnvalue_4 {TOO_CLOSE_NOW}))"))
    return [d]


def glass():
    """SCP-682's glass: the scene takes over as soon as you are in its corridor (row 20) and both of them are well past
    SpySpot. You run behind the crate by yourself, they walk on to the glass, then it goes on as before (GlassScene).
    Nobody gets past SpySpot: whoever turns up further on is put there while the screen is dark."""
    d = L.load_bp("BP_StoryDirector")
    fresh(d, [("SpyStage", "int"), ("SpyUntil", "float"), ("SpySecs", "float"), ("bSpyWalk", "bool")],
          [("SpyReady", [("Loc", "Vector")], [("Ready", "bool")]), ("SpyTick", [], []), ("PlaceLeaders", [], [])])
    grif, girl, spy = (HERE % f"(`self.{n}`)" for n in ("Grifinik", "Girl", "SpySpot"))
    moving = f"(`{ACTOR}.bMoving` (`self.Grifinik`))"

    def row(who, wide):
        return f"(< (`KismetMathLibrary.Abs` (- (.y {who}) {SPY_ROW})) {wide})"

    write(d, "SpyReady", f"""(fn `SpyReady`
  (params (Loc))
  (returns (Ready))
  (bind _spy {spy})
  (bind _girl {girl})
  (bind _grif {grif})
  (bind _past (- (`KismetMathLibrary.FMin` (.x _girl) (.x _grif)) (.x _spy)))
  (bind _gone (and (> _past {PAST_SPOT}) (and {row('_girl', 300.0)} {row('_grif', 300.0)})))
  (bind _here (and {row('Loc', 240.0)} (> (.x Loc) (- (.x _spy) 1820.0))))
  (return (and _here (or _gone (> (.x Loc) (+ (.x _spy) 60.0))))))""")
    write(d, "SpyRun", f"""(fn `SpyRun`
  (returns (Secs))
  (bind _p {HERE % ME})
  (bind _spy {spy})
  (bind _column (and (and (< (.x _p) 9120.0) (> (.x _p) 8680.0)) (and (> (.y _p) -3760.0) (< (.y _p) -2580.0))))
  (bind _row (and {row('_p', 240.0)} (and (> (.x _p) 8350.0) (< (.x _p) (+ (.x _spy) 60.0)))))
  (bind _corner (`KismetMathLibrary.MakeVector` (select `bool` _column :`false` (.x _p) :`true` 8900.0) (.y _spy) (.z _p)))
  (set `self.bSpyWalk` (or _column _row))
  (set `self.SpySecs` (select `bool` (`self.bSpyWalk`) :`false` 0.8 :`true` (+ 0.3 (/ (+ {'(`KismetMathLibrary.Vector_Distance` _p _corner)'} {'(`KismetMathLibrary.Vector_Distance` _corner _spy)'}) 650.0))))
  (set `self.SpyFadeAlpha` (select `bool` (`self.bSpyWalk`) :`false` 1.0 :`true` 0.0))
  (`KismetArrayLibrary.Array_Clear` (`self.RunTmp`))
  (`KismetArrayLibrary.Array_Add` (`self.RunTmp`) _corner)
  (`KismetArrayLibrary.Array_Add` (`self.RunTmp`) _spy)
  (if (`self.bSpyWalk`)
    (bind _me (cast `{PLAYER}` {ME}))
    (`{PLAYER}.StartRun` _me (`self.RunTmp`) (`KismetMathLibrary.MakeVector` (+ (.x _spy) 1000.0) (.y _spy) (.z _spy)))
    (else
      (`self.Fade` self 0.0 1.0 0.6)))
  (return (`self.SpySecs`)))""")
    write(d, "PlaceLeaders", f"""(fn `PlaceLeaders`
  (bind _way (`{ACTOR}.Waypoints` (`self.Grifinik`)))
  (bind _end (`|GetArrayItem` _way (`KismetArrayLibrary.Array_LastIndex` _way)))
  (set `{ACTOR}.bMoving` (`self.Grifinik`) false)
  (`self.K2_SetActorLocation` (`self.Grifinik`) (`KismetMathLibrary.MakeVector` (.x _end) (.y _end) (.z {grif})) false true)
  (`self.K2_SetActorLocation` (`self.Girl`) (`KismetMathLibrary.MakeVector` (.x _end) (- (.y _end) 70.0) (.z {girl})) false true))""")
    text = T.read_dsl(d, "EventGraph/Free682")
    stand = "  " + say("Grifinik and the girl stand at the glass wall of SCP-682's chamber.", PURPLE, 4.5) + "\n"
    if stand in text:   # the second half of the scene becomes an event of its own
        faces = "".join(f"  (`{ACTOR}.FaceActor` (`self.{n}`) (`self.ChamberGlass`))\n" for n in ("Grifinik", "Girl"))
        write(d, "EventGraph/GlassScene", f"(event `GlassScene`\n  (`{ACTOR}.StopFollow` (`self.Girl`))\n{faces}"
              + text[text.index(stand):])
        L.compile_bp(d)
    pace = "".join(f"  (set `{ACTOR}.MoveSpeed` (`self.{n}`) {GLASS_PACE})\n" for n in ("Grifinik", "Girl"))
    write(d, "EventGraph/Free682", f"""(event `Free682`
  (set `self.bWalkTalk` false)
  (`self.SetGates` self false)
  (set `self.bHiding` false)
  (`self.Objective` self "")
  (`self.Cinematic` self true)
  (`self.PlayerFreeze` self true)
  (`self.HoldLeaders` self 0.0)
{pace}  (bind _secs (`self.SpyRun` self))
  (`KismetSystemLibrary.Delay` _secs)
  (`self.PlaceSpy` self)
  (if (> (`self.SpyFadeAlpha`) 0.5)
    (`self.PlaceLeaders` self)
    (`self.Fade` self 1.0 0.0 1.0))
  {say("You press yourself against the wall and hold your breath.", WHITE, 4.0)}
  (`KismetSystemLibrary.Delay` 4.3)
  (if {moving}
    {say("Grifinik and the girl walk on, to the wall of glass at the end of the corridor.", PURPLE, 4.5)})
  (set `self.SpyUntil` (+ {NOW} {GLASS_WAIT}))
  (set `self.SpyStage` 1))""")
    L.compile_bp(d)
    write(d, "SpyTick", f"""(fn `SpyTick`
  (if (and (== (`self.SpyStage`) 1) (or (not {moving}) (> {NOW} (`self.SpyUntil`))))
    (set `self.SpyStage` 2)
    (if {moving}
      (`self.PlaceLeaders` self))
    (`self.GlassScene` self)))""")
    gate = "  (`self.GateTick` self)"
    edit(d, "EventGraph/self.ReceiveTick", (gate + ")", gate + "\n  (`self.SpyTick` self))"))
    pad = "    "
    old = (f"(if (and (and (not {moving}) (< (`KismetMathLibrary.Vector_Distance` _returnvalue_3 {spy}) 380.0)) (not (`self.bHiding`)))")
    edit(d, "FollowTick", (pad + old, f"{pad}(bind _ready (`self.SpyReady` self _returnvalue_3))\n{pad}(if (and _ready (not (`self.bHiding`)))"))
    return [d]


STORY, SCENE = "GrifinikStoryLibrary", "GrifinikSceneView"
PC0 = "(`GameplayStatics.GetPlayerController` 0)"
BOARD = "GrifinikBoarding"
BODY = "(`self.Body`)"
ANIMS = "/Game/Characters/Anims"
INK, PENCIL, REDPEN = ("(struct :`R` 0.06 :`G` 0.08 :`B` 0.22 :`A` 1.0)", "(struct :`R` 0.22 :`G` 0.22 :`B` 0.25 :`A` 0.75)",
                       "(struct :`R` 0.75 :`G` 0.15 :`B` 0.15 :`A` 1.0)")
YOURS = "(struct :`R` 0.95 :`G` 0.9 :`B` 0.75 :`A` 1.0)"
GUARD_BLUE = "(struct :`R` 0.5 :`G` 0.65 :`B` 1.0 :`A` 1.0)"
DISSOLVE = 4.5                       # a dead body takes this long to fall apart into sparks (s)
STOP_FAR, STOP_NEAR = 420.0, 320.0   # the guard stops when you are further away than this, and goes on when closer than that
LOOK_AFTER, TURN_AFTER = 0.5, 1.8    # ...looks back over his shoulder after this long, and turns round after that long (s)
CLING = (56.0, -15.0, 42.0)          # where the girl stands: cm to your left, cm ahead of your mesh, degrees turned right
KNEEL = (72.0, -48.0, 86.0)          # (ArtSource/Anims/story_anims.json, stands_at)
LOOK_BACK = "-100.0 -40.0 1.0 1.8 0.9 24.0 12.0"  # yaw, pitch, turn (s), stay (s), back (s), lean (cm), rise (cm): you
# bend over your own shoulder, far enough to see her face and her hand on your sleeve


def asset(path):
    if unreal.load_asset(path) is None:
        raise RuntimeError(f"{path} is missing")
    return f'"{path}.{path.split("/")[-1]}"'


def notebook():
    """The notebook with the mouse: click a thing to take it in your hand, put it away, switch it on or leave it behind."""
    p, h = L.load_bp("BP_BreakoutPlayer"), L.load_bp("BP_BreakoutHUD")
    hud = "/Game/Breakout/Blueprints/BP_BreakoutHUD"
    myhud = f"(cast `{hud}` (`PlayerController.GetHUD` {PC0}))"
    fresh(h, [("HoverItem", "int"), ("bHoverLeave", "bool"), ("bHoverPage", "bool"), ("HintText", "string"), ("HintEnd", "float")],
          [("ShowHint", [("Text", "string"), ("Duration", "float")], []),
           ("DrawTag", [("Thing", "int"), ("X", "float"), ("Y", "float")], []),
           ("DrawHover", [("X", "float"), ("Y", "float")], [])])
    fresh(p, [("bToldNotebook", "bool")],
          [("UseThing", [("Index", "int")], []), ("NotebookClick", [], []), ("CloseNotebook", [], []),
           ("TakeInHand", [("Which", "int"), ("Taken", "string"), ("Away", "string")], []), ("LeaveThing", [("Index", "int")], [])])
    write(h, "ShowHint", f"""(fn `ShowHint`
  (params (Text) (Duration))
  (set `self.HintText` Text)
  (set `self.HintEnd` (+ {NOW} Duration)))""")
    write(h, "DrawTag", f"""(fn `DrawTag`
  (params (Thing) (X) (Y))
  (bind _me (cast `{PLAYER}` {ME}))
  (bind _gun (`{PLAYER}.Weapon` _me))
  (if (or (and (== Thing 6) (== _gun 1)) (or (and (== Thing 16) (== _gun 2)) (and (== Thing 18) (== _gun 3))))
    (`self.DrawText` "in your hand" {REDPEN} X Y null 1.0))
  (if (and (== Thing 15) (`{PLAYER}.bFlashlightOn` _me))
    (`self.DrawText` "switched on" {REDPEN} X Y null 1.0)))""")
    line = "(`self.DrawLine` (+ X %s) (+ Y %s) (+ X %s) (+ Y %s) " + PENCIL + " 2.0)"
    frame = [(-8, -5, 412, -3), (412, -3, 410, 85), (410, 85, -6, 87), (-6, 87, -8, -5),
             (-5, -7, 409, -6), (414, -6, 413, 83), (413, 88, -9, 85), (-9, 84, -5, -7)]     # (drawn twice, by hand)
    lines = "\n  ".join(line % tuple(float(v) for v in f) for f in frame)
    write(h, "DrawHover", f"(fn `DrawHover`\n  (params (X) (Y))\n  {lines})")
    text = "(`KismetMathLibrary.Conv_IntToDouble` (+ %s %d))"
    ex, ey = "_returnvalue_6", "_returnvalue_7"
    items = "(`KismetArrayLibrary.Array_Length` _items)"
    leave = ("(`self.DrawText` (select `bool` (== (`self.DropCount`) 1) :`false` (select `bool` (== (`self.DropCount`) 2) :`false` "
             "\"[3] leave it\" :`true` \"[2] leave it\") :`true` \"[1] leave it\") ")
    edit(h, "DrawNotebook",
         ('"TAB closes.  1 2 3: leave a found thing behind."',
          '"Click a thing to use it or put it away.  Click \'leave it\' (or press 1 2 3) to leave it behind.  TAB or Esc closes."'),
         ("  (for _index_3 (range " + items + ")\n",
          f"  (bind (_spot _corner _onpage) (`GrifinikNotebook.NotebookSpot` {PC0} SizeX SizeY {items}))\n"
          "  (set `self.HoverItem` _spot)\n  (set `self.bHoverLeave` _corner)\n  (set `self.bHoverPage` _onpage)\n"
          "  (for _index_3 (range " + items + ")\n", "`GrifinikNotebook.NotebookSpot`"),
         ("    (if (== _output 6)\n      (for _index_5",
          f"    (if (== _index_3 (`self.HoverItem`))\n      (`self.DrawHover` self {text % (ex, 0)} {text % (ey, 0)}))\n"
          f"    (`self.DrawTag` self _output {text % (ex, 322)} {text % (ey, 4)})\n"
          "    (if (== _output 6)\n      (for _index_5", "(`self.DrawHover` self"),
         (leave + "(struct :`R` 0.75 :`G` 0.15 :`B` 0.15 :`A` 0.7)",
          leave + "(select `bool` (and (`self.bHoverLeave`) (== _index_3 (`self.HoverItem`))) "
          f":`false` (struct :`R` 0.75 :`G` 0.15 :`B` 0.15 :`A` 0.7) :`true` (struct :`R` 1.0 :`G` 0.05 :`B` 0.05 :`A` 1.0))", "(`self.bHoverLeave`) (== "))
    note = "  (if (`self.bNotebook`)\n    (`self.DrawNotebook` self SizeX SizeY))"
    edit(h, "EventGraph/self.ReceiveDrawHUD",
         (note, f"  (if (< {NOW} (`self.HintEnd`))\n    (`self.DrawText` (`self.HintText`) (struct :`R` 1.0 :`G` 0.9 :`B` 0.5 :`A` 1.0) "
                "(/ (- SizeX (`self.GetTextSize` (`self.HintText`) null 1.6)) 2) "
                f"(`KismetMathLibrary.Conv_IntToDouble` (/ (* SizeY 7) 10)) null 1.6))\n{note}", "(`self.GetTextSize` (`self.HintText`)"),
         # what you say about a thing stands right under the open notebook: in a small window the paper covered it
         ("(`KismetMathLibrary.Conv_IntToDouble` (/ (* SizeY 4) 5))", "(`KismetMathLibrary.Conv_IntToDouble` (select `bool` (`self.bNotebook`) :`false` (/ (* SizeY 4) 5) :`true` (`KismetMathLibrary.Min` (- SizeY 30) (+ (/ SizeY 2) 338))))",
          "(+ (/ SizeY 2) 338)"))
    L.compile_bp(h)

    write(p, "TakeInHand", f"""(fn `TakeInHand`
  (params (Which) (Taken) (Away))
  (bind _held (== (`self.Weapon`) Which))
  (set `self.Weapon` (select `bool` _held :`false` Which :`true` 0))
  (`self.AimStop` self)
  (`GameplayStatics.PlaySound2D` "/Game/Breakout/Audio/S_Click.S_Click" 0.5)
  (`self.SayLine` self (select `bool` _held :`false` Taken :`true` Away) {YOURS} 3.0))""")
    write(p, "UseThing", f"""(fn `UseThing`
  (params (Index))
  (bind _id (`|GetArrayItem` (`self.Items`) Index))
  (bind _hud {myhud})
  (if (== _id 6)
    (`self.TakeInHand` self 1 "The pistol is in your hand. Hold the right mouse button to raise it." "You put the pistol away.")
    (elif (== _id 16)
      (`self.TakeInHand` self 2 "The sidearm is in your hand. Hold the right mouse button to raise it." "You put the sidearm away.")
      (elif (== _id 18)
        (`self.TakeInHand` self 3 "The rifle is in your hands. Hold the right mouse button to raise it." "You let the rifle hang.")
        (elif (== _id 15)
          (`self.ToggleFlashlight` self)
          (elif (== _id 17)
            (`self.SayLine` self "Magazines for your guns. R loads a new one." {YOURS} 3.0)
            (else
              (`self.SayLine` self (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`|GetArrayItem` (`{hud}.ItemNote1` _hud) _id) " ") (`|GetArrayItem` (`{hud}.ItemNote2` _hud) _id)) {YOURS} 3.5))))))))""")
    write(p, "LeaveThing", """(fn `LeaveThing`
  (params (Index))
  (set `self.DropTmp` 0)
  (for _index (range (+ Index 1)))
    (if (== (`|GetArrayItem` (`self.ItemKinds`) (`|GetArrayItem` (`self.Items`) _index)) 2)
      (set `self.DropTmp` (+ (`self.DropTmp`) 1))))
  (bind _n (`self.DropTmp`))
  (`self.DropRoomItem` self _n))""".replace("(+ Index 1)))\n", "(+ Index 1))\n"))
    write(p, "NotebookClick", f"""(fn `NotebookClick`
  (bind _hud {myhud})
  (bind _thing (`{hud}.HoverItem` _hud))
  (if (and (>= _thing 0) (< _thing (`KismetArrayLibrary.Array_Length` (`self.Items`))))
    (if (and (`{hud}.bHoverLeave` _hud) (== (`|GetArrayItem` (`self.ItemKinds`) (`|GetArrayItem` (`self.Items`) _thing)) 2))
      (`self.LeaveThing` self _thing)
      (else
        (`self.UseThing` self _thing)))
    (elif (not (`{hud}.bHoverPage` _hud))
      (`self.CloseNotebook` self))))""")
    write(p, "CloseNotebook", """(fn `CloseNotebook`
  (if (`self.bNotebookOpen`)
    (`self.ToggleNotebook` self)))""")
    write(p, "ToggleNotebook", f"""(fn `ToggleNotebook`
  (if (or (`self.bNotebookOpen`) (not (`self.bFrozen`)))
    (set `self.bNotebookOpen` (not (`self.bNotebookOpen`)))
    (if (`self.bNotebookOpen`)
      (`self.AimStop` self))
    (bind _hud {myhud})
    (`{hud}.ShowNotebook` _hud (`self.bNotebookOpen`))
    (`GrifinikNotebook.SetNotebookMouse` {PC0} (`self.bNotebookOpen`))))""")
    aiming = "  (if (and (`self.bAiming`) (not (`self.bFrozen`)))\n    (if (`self.bNoShoot`)"      # (no aiming while it is open)
    edit(p, "Fire", (aiming, "  (if (`self.bNotebookOpen`)\n    (`self.NotebookClick` self))\n" + aiming))
    edit(p, "AimStart", ("(not (`self.bFrozen`))", "(and (not (`self.bFrozen`)) (not (`self.bNotebookOpen`)))"))
    edit(p, "Freeze", ("  (set `self.bFrozen` On)\n", "  (set `self.bFrozen` On)\n  (if On\n    (`self.CloseNotebook` self))\n"))
    edit(p, "RespawnAt", ("  (`self.K2_SetActorLocation`", "  (`self.CloseNotebook` self)\n  (`self.K2_SetActorLocation`", "(`self.CloseNotebook` self)"))
    usable = "(or (== Id 6) (or (== Id 15) (or (== Id 16) (== Id 18))))"
    edit(p, "ApplyItem", ("  (if (== Id 6)\n", f"""  (if (and (not (`self.bToldNotebook`)) {usable})
    (set `self.bToldNotebook` true)
    (bind _hud {myhud})
    (`{hud}.ShowHint` _hud "TAB: notebook - click a thing to use it" 9.0))
  (if (== Id 6)
""", "(set `self.bToldNotebook` true)"))
    return [h, p]


def dissolve():
    """The dead take a few seconds to fall apart into sparks (Source: GrifinikSoul), and the sparks fly to Grifinik."""
    a, d = L.load_bp("BP_StoryActor"), L.load_bp("BP_StoryDirector")
    write(a, "Collect", f"""(fn `Collect`
  (params (By))
  (set `self.CollectBy` By)
  (set `self.CollectT` 0.0)
  (set `self.CollectStage` 1)
  (`self.SetAura` self true)
  (`self.SetGlow` self 0.05)
  (bind _far (* (`KismetMathLibrary.Vector_Distance` (`self.K2_GetActorLocation`) (`self.K2_GetActorLocation` By)) 0.00111111))
  (`GrifinikSoul.Dissolve` self {BODY} By {DISSOLVE} (`KismetMathLibrary.FClamp` _far 2.0 4.0)))""")
    edit(a, "Absorb", ("  (`self.SetGlow` self 1.0)\n", "  (`self.SetGlow` self 0.55)\n"),
         ("(select `bool` (< _returnvalue 1.6) :`false` _returnvalue :`true` 1.6)", "(select `bool` (< _returnvalue 2.0) :`false` _returnvalue :`true` 2.0)"))
    bend = "(.z _driftfrom) (+ (.z _returnvalue) 30.0) _returnvalue_9)"
    edit(a, "EffectsTick",
         ("(`self.SetGlow` self (select `bool` (> _output_get 1.0) :`false` _output_get :`true` 1.0))",
          f"(`self.SetGlow` self (+ 0.05 (* 0.5 (`KismetMathLibrary.FClamp` (/ _output_get {DISSOLVE})))))"),
         ("(if (> _output_get 1.2)\n", f"(if (> _output_get {DISSOLVE})\n"),
         ("(`KismetMathLibrary.Lerp` " + bend, "(+ (`KismetMathLibrary.Lerp` " + bend + " (* 60.0 (`KismetMathLibrary.Sin` (* 3.14159 _returnvalue_9))))"),
         ("(`self.SetGlow` self (- 1.0 (* 0.6 _returnvalue_9)))", "(`self.SetGlow` self (- 0.55 (* 0.25 _returnvalue_9)))"))
    L.compile_bp(a)
    edit(d, "AbsorbSoldier", (f"(`{ACTOR}.Absorb` ", f"(`{ACTOR}.Collect` "))
    return [a, d]


def turning():
    """People turn like people: the body follows softly with small steps, one animation fades into the next, head and chest
    look at whoever they face (Source: GrifinikStoryAnim). The guard looks back over his shoulder when you stop."""
    a, d = L.load_bp("BP_StoryActor"), L.load_bp("BP_StoryDirector")
    actor_class, anim_class = unreal.Actor.static_class(), unreal.AnimSequence.static_class()
    fresh(a, [("LookWho", actor_class), ("LookTill", "float"), ("TurnLeft", "float"), ("bTurnStep", "bool"),
              ("NextAnim", "int"), ("bOwnAnim", "bool")],
          [("LookFor", [("Who", actor_class), ("Seconds", "float")], []), ("LookTick", [], []), ("PlayFall", [], []),
           ("PlayOwn", [("Anim", anim_class), ("Loop", "bool"), ("Fade", "float")], []), ("StopOwn", [], []),
           ("GoTo", [("Place", "Vector"), ("Speed", "float")], []), ("Stand", [("Place", "Vector"), ("Yaw", "float")], [])])
    write(a, "LookFor", f"""(fn `LookFor`
  (params (Who) (Seconds))
  (set `self.LookWho` Who)
  (set `self.LookTill` (+ {NOW} Seconds)))""")
    write(a, "LookTick", f"""(fn `LookTick`
  (if (and (`KismetSystemLibrary.IsValid` (`self.LookWho`)) (< {NOW} (`self.LookTill`)))
    (`{STORY}.LookAtActor` {BODY} (`self.LookWho`))
    (else
      (`{STORY}.LookAtActor` {BODY}))))""")
    write(a, "PlayOwn", f"""(fn `PlayOwn`
  (params (Anim) (Loop) (Fade))
  (set `self.bOwnAnim` true)
  (`{STORY}.PlaySmooth` {BODY} Anim Loop Fade)
  (`{STORY}.SetSmoothRate` {BODY} 1.0))""")
    write(a, "StopOwn", "(fn `StopOwn`\n  (set `self.bOwnAnim` false)\n  (set `self.CurAnim` 0))")
    write(a, "GoTo", """(fn `GoTo`
  (params (Place) (Speed))
  (`KismetArrayLibrary.Array_Clear` (`self.Waypoints`))
  (`KismetArrayLibrary.Array_Add` (`self.Waypoints`) (`KismetMathLibrary.MakeVector` (.x Place) (.y Place) (.z (`self.K2_GetActorLocation`))))
  (set `self.WpIndex` 0)
  (set `self.MoveSpeed` Speed)
  (set `self.bHideAtEnd` false)
  (set `self.bPaused` false)
  (set `self.bWander` false)
  (set `self.bMoving` true))""")
    write(a, "Stand", """(fn `Stand`
  (params (Place) (Yaw))
  (set `self.bMoving` false)
  (`self.K2_SetActorLocationAndRotation` (`KismetMathLibrary.MakeVector` (.x Place) (.y Place) (.z (`self.K2_GetActorLocation`))) (`KismetMathLibrary.MakeRotator` 0.0 0.0 Yaw) false))""")
    dead = "/Game/Characters/Mannequins/Anims/Death/MM_Death_%s_01"

    def play(path, loop, fade):
        return f"(`{STORY}.PlaySmooth` {BODY} {asset(path)} {loop} {fade})"
    write(a, "PlayFall", f"""(fn `PlayFall`
  (bind _way (`self.DeathAnim`))
  (`{STORY}.LookAtActor` {BODY})
  (set `self.RagdollAt` (+ {NOW} 1.0))
  (if (== _way 1)
    {play(dead % "Back", "false", 0.12)}
    (elif (== _way 2)
      {play(dead % "Left", "false", 0.12)}
      (elif (== _way 3)
        {play(dead % "Right", "false", 0.12)}
        (else
          {play(dead % "Front", "false", 0.12)})))))""")
    edit(a, "Fall", ("(`self.PlayDeath` self false)", "(`self.PlayFall` self)"))
    m = "/Game/Characters/Mannequins/Anims"

    def three(calm, rifle, free, fade, pad):
        i = "\n" + " " * pad
        return (f"(if _rifle{i}  (if (`self.bCalm`){i}    {play(calm, 'true', fade)}{i}    (else{i}      {play(rifle, 'true', fade)})){i}"
                f"  (else{i}    {play(free, 'true', fade)}))")
    write(a, "AnimTick", f"""(fn `AnimTick`
  (bind _rifle (== (`self.AnimSet`) 1))
  (bind _speed (select `bool` (`self.bFollowLeader`) :`false` (`self.MoveSpeed`) :`true` (`self.CurSpeed`)))
  (bind _moving (select `bool` (`self.bFollowLeader`) :`false` (and (`self.bMoving`) (not (`self.bPaused`))) :`true` (and (`self.bStepping`) (not (`self.bPaused`)))))
  (bind _walk (and _moving (< (`self.TurnLeft`) 75.0)))
  (if (and (`self.bUseBody`) (not (`self.bDead`)))
    (set `self.TurnLeft` (`{STORY}.TurnBody` {BODY} 170.0))
    (set `self.bTurnStep` (> (`self.TurnLeft`) (select `bool` (`self.bTurnStep`) :`false` 25.0 :`true` 6.0)))
    (set `self.NextAnim` (select `bool` _walk :`false` (select `bool` (`self.bTurnStep`) :`false` 1 :`true` 4) :`true` (select `bool` (> _speed (* 250.0 (`self.BodyScale`))) :`false` 2 :`true` 3)))
    (`self.LookTick` self)
    (if (and (not (`self.bOwnAnim`)) (or (!= (`self.NextAnim`) (`self.CurAnim`)) (!= (`self.bCalm`) (`self.bCalmNow`))))
      (set `self.bCalmNow` (`self.bCalm`))
      (set `self.CurAnim` (`self.NextAnim`))
      (if (== (`self.CurAnim`) 1)
        {three(ANIMS + "/A_Rifle_Calm_Idle", m + "/Rifle/MF_Rifle_Idle_ADS", m + "/Unarmed/MM_Idle", 0.3, 8)}
        (elif (== (`self.CurAnim`) 2)
          {three(ANIMS + "/A_Rifle_Calm_Walk", m + "/Rifle/Walk/MF_Rifle_Walk_Fwd", m + "/Unarmed/Walk/MF_Unarmed_Walk_Fwd", 0.25, 10)}
          (elif (== (`self.CurAnim`) 4)
            {three(ANIMS + "/A_Rifle_Calm_Step", ANIMS + "/A_Rifle_Step", ANIMS + "/A_Step", 0.2, 12)}
            (elif _rifle
              {play(m + "/Rifle/Jog/MF_Rifle_Jog_Fwd", "true", 0.25)}
              (else
                {play(m + "/Unarmed/Jog/MF_Unarmed_Jog_Fwd", "true", 0.25)}))))))
    (if (not (`self.bOwnAnim`))
      (`{STORY}.SetSmoothRate` {BODY} (select `bool` (or (== (`self.CurAnim`) 2) (== (`self.CurAnim`) 3)) :`false` 1.0 :`true` (/ _speed (* (select `bool` (== (`self.CurAnim`) 3) :`false` 160.0 :`true` 380.0) (`self.BodyScale`))))))
    (elif (and (`self.bDead`) (and (not (`self.bRagdoll`)) (or (> {NOW} (`self.RagdollAt`)) (`{STORY}.FallMeetsWall` {BODY}))))
      (`self.Ragdoll` self)
      (elif (and (`self.bRagdoll`) (and (not (`self.bBloodPlaced`)) (> {NOW} (+ (`self.RagdollAt`) 2.0))))
        (`self.PlaceBlood` self)))))""")
    # whoever faces somebody looks at them too, and nobody walks sideways: first the turn, then the way
    edit(a, "FaceActor", ("(params (Target :type \"Actor Object Reference\"))\n", "(params (Target :type \"Actor Object Reference\"))\n  (`self.LookFor` self Target 5.0)\n"))
    edit(a, "StepTo", ("(`KismetMathLibrary.VInterpTo_Constant` _returnvalue Target DeltaSeconds Speed)",
                       "(`KismetMathLibrary.VInterpTo_Constant` _returnvalue Target DeltaSeconds (* Speed (`KismetMathLibrary.FClamp` (- 1.6 (/ (`self.TurnLeft`) 60.0)))))"))
    edit(a, "Wander", ("  (set `self.bWander` true)", "  (set `self.bWander` true)\n  (`self.LookFor` self Face 9999.0)"))
    edit(a, "StopWander", ("  (set `self.bWander` false)\n", "  (set `self.bWander` false)\n  (set `self.LookTill` 0.0)\n"))
    L.compile_bp(a)

    fresh(d, [("EscortStop", "float"), ("NextCall", "float"), ("Calls", "int")], [("EscortWait", [], [])])
    guard = "(`self.Escort`)"
    write(d, "EscortWait", f"""(fn `EscortWait`
  (bind _far (`KismetMathLibrary.Vector_Distance` {HERE % guard} {HERE % ME}))
  (bind _odd (== (`KismetMathLibrary.Percent_IntInt` (`self.Calls`) 2) 1))
  (set `{ACTOR}.bPaused` {guard} (> _far (select `bool` (`{ACTOR}.bPaused` {guard}) :`false` {STOP_FAR} :`true` {STOP_NEAR})))
  (if (`{ACTOR}.bPaused` {guard})
    (if (<= (`self.EscortStop`) 0.0)
      (set `self.EscortStop` {NOW})
      (set `self.NextCall` (`KismetMathLibrary.FMax` (`self.NextCall`) (+ {NOW} 4.0))))
    (if (> {NOW} (+ (`self.EscortStop`) {LOOK_AFTER}))
      (`{ACTOR}.LookFor` {guard} {ME} 0.4))
    (if (> {NOW} (+ (`self.EscortStop`) {TURN_AFTER}))
      (`{ACTOR}.FaceActor` {guard} {ME}))
    (if (> {NOW} (`self.NextCall`))
      (set `self.NextCall` (+ {NOW} 12.0))
      (`self.SayLine` self (select `bool` _odd :`false` "Guard: You coming, doc?" :`true` "Guard: This way, doc.") {GUARD_BLUE} 2.5)
      (set `self.Calls` (+ (`self.Calls`) 1)))
    (else
      (set `self.EscortStop` 0.0))))""")
    far = "_returnvalue"
    text = T.read_dsl(d, "EscortTick")
    old = (f"    (set `{ACTOR}.bPaused` {guard} (> {far} 420.0))\n    (if (> {far} 420.0)\n"
           f"      (`{ACTOR}.FaceActor` {guard} {ME})))")
    if old in text:
        head = text[text.index("  (bind _returnvalue "):text.index("  (bind _escortstage")]
        text = text.replace(head, "").replace(old, "    (`self.EscortWait` self))")
        write(d, "EscortTick", text)
    return [a, d]


def girls_room():
    """The scene in the girl's room: she holds your sleeve and you look back at her, the blast throws you on your butt, you
    see your own legs, she kneels beside you, and you get up (Source: GrifinikSceneView)."""
    p, d = L.load_bp("BP_BreakoutPlayer"), L.load_bp("BP_StoryDirector")
    girl, grif = "(`self.Girl`)", "(`self.Grifinik`)"
    fresh(d, (), [("BesideYou", [("Left", "float"), ("Ahead", "float")], [("Place", "Vector")]),
                  ("GirlStands", [("Left", "float"), ("Ahead", "float"), ("Turn", "float")], [])])
    write(d, "BesideYou", f"""(fn `BesideYou`
  (params (Left) (Ahead))
  (returns (Place))
  (bind _me {HERE % ME})
  (bind _facing (`self.K2_GetActorRotation` {ME}))
  (bind _ahead (`KismetMathLibrary.GetForwardVector` _facing))
  (bind _right (`KismetMathLibrary.GetRightVector` _facing))
  (return (`KismetMathLibrary.MakeVector` (- (+ (.x _me) (* (.x _ahead) (- Ahead 20.0))) (* (.x _right) Left)) (- (+ (.y _me) (* (.y _ahead) (- Ahead 20.0))) (* (.y _right) Left)) (.z _me))))""")
    write(d, "GirlStands", f"""(fn `GirlStands`
  (params (Left) (Ahead) (Turn))
  (bind _place (`self.BesideYou` self Left Ahead))
  (`{ACTOR}.Stand` {girl} _place (+ (.yaw (`self.K2_GetActorRotation` {ME})) Turn))
  (`{ACTOR}.LookFor` {girl} {ME} (select `bool` (> Turn 60.0) :`false` 7.0 :`true` 14.0)))""")   # (then only now and then: people())
    view = f"(`{SCENE}.Of` {ME})"

    def own(name, loop, fade):
        return f"  (`{ACTOR}.PlayOwn` {girl} {asset(f'{ANIMS}/{name}')} {loop} {fade})\n"

    def wait(t):
        return f"  (`KismetSystemLibrary.Delay` {t})\n"

    def go(name, spot):
        return (f"  (bind {name} (`self.BesideYou` self {spot[0]} {spot[1]}))\n  (`{ACTOR}.GoTo` {girl} {name} 110.0)\n")
    soldier = "(struct :`R` 1.0 :`G` 0.55 :`B` 0.45 :`A` 1.0)"
    move = "  " + say("Soldier: We can. Move, or we move you.", soldier, 3.5) + "\n"
    sleeve = "  " + say("Your knees are shaking. You step in front of her anyway. She holds on to your sleeve.", WHITE, 4.5) + "\n"
    face = "  (`self.SoldiersFace` self (`self.Grifinik`))\n"
    lift = "  " + say("Grifinik doesn't flinch. He doesn't say a word. He only lifts one hand.", PURPLE, 3.5) + "\n"
    thrown = "  " + say("The air bursts outward and throws you off your feet.", WHITE, 3.5) + "\n"
    thud = '  (`GameplayStatics.PlaySound2D` "/Game/Breakout/Audio/S_Thud.S_Thud")\n'
    spot = HERE % "(`self.GirlSpot`)"
    # (she was a little girl first: other places beside you, and another look over your shoulder)
    renumber(d, "EventGraph/GuardsArrive", ("(`self.BesideYou` self 45.0 -21.0)", f"(`self.BesideYou` self {CLING[0]} {CLING[1]})"),
             ("(`self.GirlStands` self 45.0 -21.0 28.0)", f"(`self.GirlStands` self {CLING[0]} {CLING[1]} {CLING[2]})"),
             ("-102.0 -57.0 1.0 1.8 0.9 50.0 26.0", LOOK_BACK), ("-100.0 -28.0 1.0 1.8 0.9 24.0 12.0", LOOK_BACK), (f"{girl} {ME} 600.0)", f"{girl} {ME} 4.0)"))
    edit(d, "EventGraph/GuardsArrive",
         ("  (`self.PlacePlayer` self)\n", f"  (`self.PlacePlayer` self)\n  (`{SCENE}.HoldStill` {view})\n  (`{ACTOR}.LookFor` {girl} {ME} 4.0)\n", f"(`{SCENE}.HoldStill`"),
         (move + wait(3.9), move + go("_place", CLING) + wait(3.9)),
         (sleeve + wait(4.9), sleeve + f"  (`self.GirlStands` self {CLING[0]} {CLING[1]} {CLING[2]})\n" + own("A_Girl_Cling", "true", 0.4)
          + wait(0.5) + f"  (`{SCENE}.LookBack` {view} {LOOK_BACK})\n" + wait(4.4), f"(`{SCENE}.LookBack`"),
         (face, face + f"  (`{ACTOR}.StopOwn` {girl})\n  (`{ACTOR}.GoTo` {girl} {spot} 130.0)\n"),
         (lift, lift + f"  (`{ACTOR}.FaceActor` {girl} {grif})\n  (`{ACTOR}.LookFor` {girl} {grif} 12.0)\n"),
         (thrown + thud + "  (`self.PlayerLie` self true)\n  (`self.Startle` self)\n" + wait("4.0"),
          thrown + f"  (`{SCENE}.Fall` {view})\n" + wait(0.56) + thud + "  (`self.Startle` self)\n" + wait(3.44), f"(`{SCENE}.Fall`"))
    glow = f"  (for _array_element{{}} (`self.Soldiers`)\n    (`{ACTOR}.SetGlow` _array_element{{}} {{}}))\n"
    embers = "  " + say("The bodies begin to glow - a warm, orange light, like embers.", WHITE, 4.5) + "\n"
    out = "  " + say("The light goes out... but a haze of orange sparks stays around them.", WHITE, 5.0) + "\n"
    hand = "  " + say("Grifinik raises his hand. One by one, the bodies flare up... and are gone.", PURPLE, 5.0) + "\n"
    drift = "  " + say("Their glow drifts through the air to Grifinik and gathers around him: a swarm of orange sparks. Only the blood is left.", WHITE, 6.0) + "\n"
    text = T.read_dsl(d, "EventGraph/Revival")
    if out in text:     # no flare any more: a faint glow, then they come apart slowly, one after the other
        text = text.replace(glow.format("", "", "0.4"), glow.format("", "", "0.05"))
        a, b = text.index(embers) + len(embers), text.index(hand)
        text = (text[:a] + wait(2.5) + glow.format("_2", "_2", "0.1") + wait(3.0) + "  "
                + say("Grifinik raises his hand. One by one, the bodies come apart: skin, cloth, steel, all of it turns to sparks.", PURPLE, 5.5)
                + "\n" + text[b + len(hand):])
        tail = wait(1.3) + wait(1.5) + drift
        if text.count(tail) != 1:
            raise RuntimeError("Revival: the end of the glow is not where it should be")
        text = text.replace(tail, wait(5.0) + "  " + say("The sparks drift through the air to Grifinik and gather around him: a swarm of orange light. Only the blood is left.", WHITE, 6.0) + "\n")
        text = text.replace("SetGlow` _array_element 0.4)", "SetGlow` _array_element 0.05)")
        write(d, "EventGraph/Revival", text)
    kneels = "  " + say("The girl kneels beside you. Her hand is cold.", WHITE, 4.0) + "\n"
    you = f"  (`{ACTOR}.FaceActor` (`self.Girl`) {ME})\n"
    nod = "  " + say("Grifinik looks down at you for a long moment. Then he nods, once.", PURPLE, 4.5) + "\n"
    edit(d, "EventGraph/Revival",
         (f"  (`{ACTOR}.StartRoute` (`self.Girl`) 1 120.0 false)\n" + wait("2.0") + you + kneels + wait(4.5),
          go("_place", KNEEL) + wait("2.0") + f"  (`self.GirlStands` self {KNEEL[0]} {KNEEL[1]} {KNEEL[2]})\n"
          + own("A_Girl_Kneel_In", "false", 0.3) + kneels + wait(1.3) + own("A_Girl_Kneel", "true", 0.2) + wait(3.2)),
         (nod + wait("5.0"), nod + f"  (`{ACTOR}.LookFor` {grif} {ME} 6.0)\n" + wait(3.8) + own("A_Girl_Kneel_Out", "false", 0.25)
          + wait(1.2) + f"  (`{ACTOR}.StopOwn` {girl})\n"))
    edit(d, "EventGraph/GetUp", ("  (`self.PlayerLie` self false)\n" + wait("6.0"), f"  (`{SCENE}.GetUp` {view})\n" + wait(6.3), f"(`{SCENE}.GetUp`"))
    L.compile_bp(d)
    # whatever gives you the controls back gives you your normal body and view back too
    edit(p, "Freeze", ("    (else\n      (`CharacterMovementComponent.SetMovementMode`",
                       f"    (else\n      (`{SCENE}.Finish` (`{SCENE}.Of` self))\n      (`CharacterMovementComponent.SetMovementMode`",
                       f"(`{SCENE}.Finish`"))
    edit(p, "RespawnAt", ("  (`self.CloseNotebook` self)\n", f"  (`self.CloseNotebook` self)\n  (`{SCENE}.Finish` (`{SCENE}.Of` self))\n",
                          f"(`{SCENE}.Finish`"))
    return [p, d]


def look_down():
    """You can't look straight down any more: your body has no head, so you would see into your own collar. A soft stop, always,
    not only while you aim (GrifinikSceneView: KeepLookUp; in a scene, where only your head turns, it does it itself)."""
    p = L.load_bp("BP_BreakoutPlayer")
    level = "  (`self.LevelCamera` self)\n"
    edit(p, "EventGraph/self.ReceiveTick", (level, level + f"  (`{SCENE}.KeepLookUp` self DeltaSeconds)\n"))
    # (the first version: only while you aimed)
    pitch = "(`KismetMathLibrary.NormalizeAxis` (.pitch _returnvalue))"
    push = f"(* (`KismetMathLibrary.FMax` (- -62.0 {pitch})) (`KismetMathLibrary.FClamp` (* DeltaSeconds 14.0)))"
    if push in T.read_dsl(p, "AimTick"):
        edit(p, "AimTick", (f"(+ {pitch} {push})", "(.pitch _returnvalue)", "(+ (.pitch _returnvalue)"))
    L.compile_bp(p)
    return [p]


# ---------------------------------------------------------------------------
# After Alex's second play (29 Dec 2026, noon)
# ---------------------------------------------------------------------------
WALK = 170.0                         # you walk this fast (cm/s; build_gameplay.py WALK_SPEED)
PACE_MIN, PACE_MAX = 135.0, 215.0    # whoever walks ahead of you walks as fast as you do, a bit slower or faster to keep the gap
ESCORT_GAP, GUIDE_GAP = 260.0, 290.0   # how far ahead of you the guard and the soldiers on the platform like to be (cm)
LIFT_FRONT, LIFT_YOU, LIFT_BACK = 1545.0, 1655.0, 1758.0   # Mission 2's elevator: where everybody stands during the ride (x)


def people():
    """Nobody walks through the girl any more (she lets you out where a scene has put you too close). She looks where she goes,
    and only now and then back at you. Whoever walks ahead of you keeps your pace."""
    a, d = L.load_bp("BP_StoryActor"), L.load_bp("BP_StoryDirector")
    fresh(a, [("bSolid", "bool"), ("bGlances", "bool"), ("NextGlance", "float"), ("Glances", "int"), ("bPace", "bool"),
              ("PaceGap", "float"), ("PaceStop", "float")],
          [("LifeTick", [], []), ("PaceFor", [("Gap", "float")], []), ("PaceTick", [], []), ("WalkAhead", [("Route", "int"), ("Gap", "float")], [])])
    here = "(`self.K2_GetActorLocation`)"
    far = f"(`KismetMathLibrary.Vector_Distance` {here} {HERE % ME})"
    write(a, "PaceFor", f"""(fn `PaceFor`
  (params (Gap))
  (set `self.MoveSpeed` (`KismetMathLibrary.FClamp` (+ {WALK} (* 0.4 (- Gap {far}))) {PACE_MIN} {PACE_MAX})))""")
    write(a, "WalkAhead", """(fn `WalkAhead`
  (params (Route) (Gap))
  (set `self.PaceGap` Gap)
  (set `self.PaceStop` 0.0)
  (set `self.bFollowLeader` false)
  (`self.StartRoute` self Route 170.0 false)
  (set `self.bPace` true))""")
    write(a, "PaceTick", f"""(fn `PaceTick`
  (bind _end (`|GetArrayItem` (`self.Waypoints`) (`KismetArrayLibrary.Array_LastIndex` (`self.Waypoints`))))
  (bind _far {far})
  (bind _you (`KismetMathLibrary.Vector_Distance` {HERE % ME} _end))
  (bind _i (`KismetMathLibrary.Vector_Distance` {here} _end))
  (if (< _you (- _i 60.0))
    (set `self.bPaused` false)
    (set `self.MoveSpeed` 240.0)
    (else
      (`self.PaceFor` self (`self.PaceGap`))
      (set `self.bPaused` (> _far (+ (`self.PaceGap`) (select `bool` (`self.bPaused`) :`false` 330.0 :`true` 170.0))))))
  (if (`self.bPaused`)
    (if (<= (`self.PaceStop`) 0.0)
      (set `self.PaceStop` {NOW}))
    (`self.LookFor` self {ME} 0.4)
    (if (> {NOW} (+ (`self.PaceStop`) {TURN_AFTER}))
      (`self.FaceActor` self {ME}))
    (else
      (set `self.PaceStop` 0.0))))""")
    write(a, "LifeTick", f"""(fn `LifeTick`
  (if (and (`self.bGlances`) (> {NOW} (`self.NextGlance`)))
    (set `self.NextGlance` (+ {NOW} (`KismetMathLibrary.RandomFloatInRange` 12.0 25.0)))
    (if (> {NOW} (`self.LookTill`))
      (set `self.Glances` (+ (`self.Glances`) 1))
      (`self.LookFor` self {ME} (`KismetMathLibrary.RandomFloatInRange` 1.4 2.6))))
  (if (and (`self.bPace`) (and (`self.bMoving`) (not (`self.bFollowLeader`))))
    (`self.PaceTick` self)))""")
    # (any other route ends the walk ahead of you)
    edit(a, "StartRoute", ("  (set `self.bPaused` false)\n", "  (set `self.bPaused` false)\n  (set `self.bPace` false)\n"))
    side = "  (`self.SideTick` self DeltaSeconds)\n"
    edit(a, "EventGraph/self.ReceiveTick", (side, "  (`self.LifeTick` self)\n" + side))
    L.compile_bp(a)
    g = L.load_bp("BP_Girl")
    L.compile_bp(g)
    L.set_defaults(g, {"bSolid": True, "bGlances": True})

    guard = "(`self.Escort`)"
    wait = "  (if (`%s.bPaused` %s)\n    (if (<= (`self.EscortStop`) 0.0)" % (ACTOR, guard)
    edit(d, "EscortWait", (wait, f"  (`{ACTOR}.PaceFor` {guard} {ESCORT_GAP})\n" + wait))
    # the soldiers who walk you from the elevator to the helicopter: two ahead, one behind you
    one = f"(`{ACTOR}.StartRoute` _array_element_3 0 150.0 false)"
    text = T.read_dsl(d, "EventGraph/EndingAnswer")
    if one in text:
        a0 = text.index("  (for _array_element_3 (`self.LiftSoldiers`)")
        b0 = text.index(one) + len(one) + 1
        lift = "(`|GetArrayItem` (`self.LiftSoldiers`)%s)"
        text = (text[:a0] + "  (for _array_element_3 (`self.LiftSoldiers`)\n"
                f"    (`{ACTOR}.StopWander` _array_element_3))\n"
                f"  (`{ACTOR}.WalkAhead` {lift % ''} 0 260.0)\n  (`{ACTOR}.WalkAhead` {lift % ' 1'} 0 400.0)\n"
                f"  (`{ACTOR}.StartFollowBehind` {lift % ' 2'} {ME} 70.0 230.0 {WALK})" + text[b0:])
        write(d, "EventGraph/EndingAnswer", text)
    L.compile_bp(d)
    return [a, g, d]


def pistol():
    """Taking the pistol out of the dead guard's hand is a real scene now: he sits against the wall and holds it, you step to
    his side, kneel, open his fingers and lift it out (GrifinikSceneView.TakePistol). Grifinik and the girl walk on
    meanwhile, and nothing can happen to you."""
    a, d = L.load_bp("BP_StoryActor"), L.load_bp("BP_StoryDirector")
    try:
        L.BT.get_default_object(a).get_editor_property("bSlumped")
    except Exception:  # noqa: BLE001
        L.add_var(a, "bSlumped", "bool", editable=True)   # (set in the level: build_breakout.py)
        L.compile_bp(a)
    done = "  (`self.ExtraSetup` self))"
    edit(a, "EventGraph/self.ReceiveBeginPlay",
         (done, f"  (if (`self.bSlumped`)\n    (`self.PlayOwn` self {asset(ANIMS + '/A_Guard_Slumped')} true 0.0)\n"
          f"    (`{SCENE}.PutPistolInHand` {BODY}))\n" + done, "(if (`self.bSlumped`)"))
    L.compile_bp(a)
    fresh(d, [("bTakingPistol", "bool")])
    body = f"(`{ACTOR}.Body` (`self.PistolGuard`))"

    def wait(t):
        return f"  (`KismetSystemLibrary.Delay` {t})\n"

    def sound(name, loud, pitch):
        return f"  (`GameplayStatics.PlaySound2D` {asset('/Game/Breakout/Audio/' + name)} {loud} {pitch})\n"
    you = "(struct :`R` 0.95 :`G` 0.9 :`B` 0.75 :`A` 1.0)"
    inner = (f"  (set `self.bPistolTaken` true)\n  (set `self.bTakingPistol` true)\n"
             "  (`self.SetActorEnableCollision` (`self.PistolPoint`) false)\n  (`self.Cinematic` self true)\n  (`self.PlayerFreeze` self true)\n"
             f"  (`{SCENE}.TakePistol` (`{SCENE}.Of` {ME}) {body})\n" + wait(0.5)
             + "  " + say("You kneel beside him and open his fingers, one by one, from the grip of his pistol.", WHITE, 3.4) + "\n" + wait(0.7)
             + sound("S_Breath_Scared", 0.55, 1.0) + wait(2.8)
             + "  " + say("You: Sorry. I need this more than you now.", you, 2.4) + "\n" + wait(0.9)
             + sound("S_Click", 0.5, 0.8) + wait(1.6)
             + "  " + say("One magazine. Eight rounds.", WHITE, 2.5) + "\n" + wait(4.25))
    inner = "\n".join("  " + x if x else x for x in inner.rstrip("\n").split("\n"))
    write(d, "EventGraph/TakePistol", f"""(event `TakePistol`
  (if (not (`self.bPistolTaken`))
{inner}
    (bind _asbp_breakout_player (cast `/Game/Breakout/Blueprints/BP_BreakoutPlayer` {ME})
      (:`then`
        (`/Game/Breakout/Blueprints/BP_BreakoutPlayer.GivePistol` _asbp_breakout_player)
        (`self.PistolSceneEnd` self))
      (:`CastFailed`
        (`self.PistolSceneEnd` self)))))""")
    edit(d, "EventGraph/PistolSceneEnd", ("  (`self.PlayerCower` self false)\n", "  (set `self.bTakingPistol` false)\n"))
    edit(d, "FollowTick", ("  (if (`self.bFollowing`)\n", "  (if (and (`self.bFollowing`) (not (`self.bTakingPistol`)))\n"))
    L.compile_bp(d)
    return [a, d]


# All six walk ahead of you, in two loose columns (the routes: build_offshore.py): how far ahead (cm), and they don't all set
# off at once (s). The ones nearest to the big door go first
SQUAD_AHEAD = {2: 700.0, 1: 630.0, 5: 530.0, 3: 460.0, 4: 370.0, 0: 290.0}   # Bronn, Mira, Lukas, Teo, Ash, Kade
SQUAD_DELAY = {2: 0.0, 1: 0.5, 0: 1.1, 5: 1.7, 3: 2.3, 4: 2.7}   # (Kade stands in front: as the last one he met you at the door)
SQUAD_GOAL = "Follow your squad to the helicopter on the helipad"
SQUAD_GOAL_OLD = ("Walk to the helicopter on the helipad - your squad follows you", "Walk to the helicopter on the helipad with your squad")
HANGAR_DOOR_Y = 690.0                # south of this you are out of the hangar (its big door: x -600 to 400)


def squad():
    """On the way to the helicopter all six walk ahead of you, each on a way of their own through the big door, and wait for you
    when you fall behind and at the helicopter. (Before, four walked with you: whoever walks straight toward you ends up at
    the hangar's wall, because the big door is only a part of it.)"""
    d = unreal.load_asset("/Game/Offshore/Blueprints/BP_OffshoreDirector")
    fresh(d, [("SquadFrom", "float"), ("SquadOff", "int")], [("SquadJoin", [("Who", "int")], []), ("SquadLeave", [], []),
                                                             ("SquadWaits", [], [])])
    who = "(`|GetArrayItem` (`self.Squad`) Who)"
    chain = ""
    for i, gap in SQUAD_AHEAD.items():
        chain += f"  (if (== Who {i})\n    (`{ACTOR}.WalkAhead` _who 1 {gap}))\n"
    # (who stands outside already, when you go on from the save, does not go back to the door first)
    chain += f"  (if (< (.y {HERE % '_who'}) {HANGAR_DOOR_Y})\n    (set `{ACTOR}.WpIndex` _who 1))\n"
    write(d, "SquadJoin", f"""(fn `SquadJoin`
  (params (Who))
  (bind _who {who})
  (`{ACTOR}.StopWander` _who)
{chain.rstrip()})""")
    order = sorted(SQUAD_DELAY, key=SQUAD_DELAY.get)
    steps = "".join(f"    (if (and (== (`self.SquadOff`) {n}) (> {NOW} (+ (`self.SquadFrom`) {SQUAD_DELAY[i]})))\n"
                    f"      (set `self.SquadOff` {n + 1})\n      (`self.SquadJoin` self {i}))\n" for n, i in enumerate(order))
    # (only after Kade's order, SquadFollow: before, all six left at once while he still talked, and the first ones walked
    #  through the big door, which had only begun to roll up)
    write(d, "SquadLeave", f"(fn `SquadLeave`\n  (if (`self.bSquadFollowing`)\n{steps.rstrip()}))")
    write(d, "SquadFollow", f"""(fn `SquadFollow`
  (set `self.bSquadFollowing` true)
  (set `self.SquadOff` 0)
  (set `self.SquadFrom` {NOW}))""")
    # whoever has arrived turns to you and waits
    write(d, "SquadWaits", f"""(fn `SquadWaits`
  (for _member (`self.Squad`)
    (if (and (`{ACTOR}.bPace` _member) (not (`{ACTOR}.bMoving` _member)))
      (`{ACTOR}.FaceActor` _member {ME})
      (`{ACTOR}.LookFor` _member {ME} 0.4))))""")
    catch, leave = "    (`self.CatchUpTick` self)\n", "    (`self.SquadLeave` self)\n"
    edit(d, "SquadTick", ((leave + catch, catch), leave + "    (`self.SquadWaits` self)\n" + catch))
    # (the ones ahead of you never jump: they are where they should be)
    edit(d, "CatchUpTick", ("(if (> _returnvalue_4 1500.0)",
                            f"(if (and (> _returnvalue_4 1500.0) (`{ACTOR}.bFollowLeader` _output))"))
    orange = "(struct :`R` 0.95 :`G` 0.78 :`B` 0.5 :`A` 1.0)"
    edit(d, "EventGraph/SquadReady",
         ((say("Kade: Squad - on the doctor. Loose formation, give him room. Move.", orange, 4.0),
           say("Kade: Squad - around the doctor. Ash and I take the front. Move.", orange, 4.0)),
          say("Kade: Squad - we take the lead. Wait for the doctor. Move.", orange, 4.0)),
         (SQUAD_GOAL_OLD, SQUAD_GOAL))
    edit(d, "EventGraph/StartHeli",
         ((say("Kade: The chopper's on the pad, doc. Lead the way - we're right behind you.", orange, 4.5),
           say("Kade: The chopper's on the pad, doc. Stay between us.", orange, 4.5)),
          say("Kade: The chopper's on the pad, doc. We'll take the lead.", orange, 4.5)),
         (SQUAD_GOAL_OLD, SQUAD_GOAL))
    # the soldier who leads you over the platform keeps your pace, too
    guide = "    (set `%s.bPaused` (`self.EscortA`) _returnvalue_3)\n" % ACTOR
    if guide in T.read_dsl(d, "GuideTick"):   # (line() has written it anew since then)
        edit(d, "GuideTick", (guide, guide + f"    (`{ACTOR}.PaceFor` (`self.EscortA`) {GUIDE_GAP})\n"))
    # (at your pace you are at the elevator sooner: the talking has to fit, and the last line is never lost)
    edit(d, "EventGraph/GreetEscorts", (f"(set `self.BusyUntil` (+ {NOW} 15.0))",
                                        f"(set `self.BusyUntil` (+ {NOW} (select `bool` (`self.bRefused`) :`false` 9.6 :`true` 12.4)))"))
    there = "    (set `self.Stage` 2)\n"
    edit(d, "EventGraph/GuideArrived", (there, there + "    (if (not (`self.bDeckLine2`))\n      (set `self.bDeckLine2` true)\n      (`self.TowerLine` self))\n"))
    L.compile_bp(d)
    L.EAL.save_loaded_asset(d, only_if_is_dirty=False)
    return []   # (saved here: Mission 2 has a folder of its own)


# The people in the helicopter (its own space, cm: x to the nose, y right; ArtSource/Reference/helicopter_seats.json). The
# middle of a story person is 90 cm above the floor they stand on; the cabin's floor is at 55
HELICOPTERS = ("/Game/Offshore/Blueprints/BP_OffshoreHeli", "/Game/Breakout/Blueprints/BP_Helicopter")
HELI_AT, HELI_TURN = (-1500.0, 0.0), -90.0   # on the pad (HP, HELI_YAW in build_offshore.py)
CABIN = 55.0
COCKPIT = {"Pilot": (303.0, -43.0, "A_Pilot", 0.0), "Copilot": (303.0, 43.0, "A_Copilot", 3.1)}
COCKPIT_LIGHT = 4.0                  # (candela)
PILOT_LEAN = 7.5                     # they lean a little to the console between them: you see them past their seats (degrees)
BENCH_Y, BENCH_X = -85.5, (-170.0, -95.0, -20.0, 55.0, 130.0)
KADE_AT = (-172.0, 85.5)             # the small bench behind the door
GUARDS_X = (55.0, 130.0)             # the two guards who fly in with you
SQUAD_SIT = {1: "A_Sit_Rest", 2: "A_Sit_Rifle", 3: "A_Sit_Rest", 4: "A_Sit_Rifle_B", 5: "A_Sit_Rifle"}   # Mira ... Lukas


def on_pad(x, y):
    """A place in the helicopter on the pad, for the middle of a story person (nose south: x -> -y, y -> x)."""
    return f"(`KismetMathLibrary.MakeVector` {HELI_AT[0] + y} {HELI_AT[1] - x} {CABIN + 90.0})"


def crew():
    """The helicopter is not empty any more: pilot and co-pilot, always; two guards fly in with you and get out first; on
    the way out your squad sits on the benches."""
    a = L.load_bp("BP_StoryActor")
    anim_class = unreal.AnimSequence.static_class()
    fresh(a, [("SitStage", "int"), ("SitPlace", "Vector"), ("SitYaw", "float"), ("SitAnim", anim_class), ("bSitRifle", "bool"),
              ("Ride", unreal.Actor.static_class())],
          [("SitNow", [("Anim", anim_class), ("Skip", "float"), ("Rifle", "bool")], []),
           ("SitAtEnd", [("Place", "Vector"), ("Yaw", "float"), ("Anim", anim_class), ("Rifle", "bool")], []),
           ("SitTick", [], []), ("GetOff", [], [])])
    gun = "(`SceneComponent.SetVisibility` (`self.Gun`) %s true)"
    write(a, "SitNow", f"""(fn `SitNow`
  (params (Anim) (Skip) (Rifle))
  (set `self.bMoving` false)
  (set `self.bWander` false)
  (set `self.bFollowLeader` false)
  (set `self.SitStage` 3)
  (`self.PlayOwn` self Anim true 0.0)
  (`{STORY}.SkipAhead` {BODY} Skip)
  (`{STORY}.HideCarried` self true)
  {gun % 'Rifle'})""")
    write(a, "SitAtEnd", """(fn `SitAtEnd`
  (params (Place) (Yaw) (Anim) (Rifle))
  (set `self.SitPlace` Place)
  (set `self.SitYaw` Yaw)
  (set `self.SitAnim` Anim)
  (set `self.bSitRifle` Rifle)
  (set `self.SitStage` 1))""")
    write(a, "SitTick", f"""(fn `SitTick`
  (if (and (== (`self.SitStage`) 1) (not (`self.bMoving`)))
    (if (`KismetSystemLibrary.IsValid` (`self.Ride`))
      (if (`{BOARD}.IsDoorFree` (`self.Ride`))
        (set `self.SitStage` 3)
        (set `self.bOwnAnim` true)
        (`{BOARD}.ClimbIn` self {BODY} (`self.Gun`) (`self.bSitRifle`) (`self.Ride`) (`self.SitPlace`) (`self.SitYaw`) (`self.SitAnim`) (`KismetMathLibrary.RandomFloatInRange` 0.0 6.0)))
      (else
        (set `self.SitStage` 2)
        (`self.PlayOwn` self (`self.SitAnim`) true 0.5)
        (`{STORY}.SkipAhead` {BODY} (`KismetMathLibrary.RandomFloatInRange` 0.0 6.0))
        (`{STORY}.HideCarried` self true)
        {gun % '(`self.bSitRifle`)'})))
  (if (== (`self.SitStage`) 2)
    (`self.K2_SetActorLocationAndRotation` (`KismetMathLibrary.VInterpTo_Constant` (`self.K2_GetActorLocation`) (`self.SitPlace`) (`GameplayStatics.GetWorldDeltaSeconds`) 130.0) (`KismetMathLibrary.MakeRotator` 0.0 0.0 (`self.SitYaw`)) false true)))""")
    write(a, "GetOff", f"""(fn `GetOff`
  (set `self.SitStage` 0)
  (`self.StopOwn` self)
  (`{STORY}.HideCarried` self false)
  {gun % '(== (`self.AnimSet`) 1)'}
  (`self.StartRoute` self 1 185.0 false))""")
    life = "  (`self.LifeTick` self)\n"
    edit(a, "EventGraph/self.ReceiveTick", (life, life + "  (`self.SitTick` self)\n"))
    L.compile_bp(a)

    # ---- pilot and co-pilot: parts of the helicopter itself (also of the one in Mission 1 and in the teaser)
    body, cloth = unreal.load_asset("/Game/Characters/People/Villain/SKM_Villain_v2"), unreal.load_asset("/Game/Characters/People/Villain/M_Villain_v2")
    for path in HELICOPTERS:
        h = unreal.load_asset(path)
        for name, (x, y, move, skip) in COCKPIT.items():
            c = comp(h, name) or L.add_comp(h, unreal.SkeletalMeshComponent, name)
            c.set_skeletal_mesh_asset(body)
            c.set_material(0, cloth)
            c.set_collision_profile_name("NoCollision")
            L.set_props(c, relative_location=vec(x, y, CABIN + 3.0), relative_rotation=unreal.Rotator(roll=0.0, pitch=PILOT_LEAN if y < 0 else -PILOT_LEAN, yaw=-90.0),
                        animation_mode=unreal.AnimationMode.ANIMATION_SINGLE_NODE,
                        animation_data=unreal.SingleAnimationPlayData(anim_to_play=unreal.load_asset(f"{ANIMS}/{move}"), saved_looping=True,
                                                                      saved_playing=True, saved_position=skip, saved_play_rate=1.0))
        # (a small lamp above the console between them, or you would not see them from the dark cabin at night)
        lamp = comp(h, "CockpitLight") or L.add_comp(h, unreal.PointLightComponent, "CockpitLight")
        L.set_props(lamp, relative_location=vec(262.0, 0.0, 236.0), intensity_units=unreal.LightUnits.CANDELAS, intensity=COCKPIT_LIGHT,
                    attenuation_radius=170.0, source_radius=3.0, light_color=unreal.Color(r=190, g=235, b=215), cast_shadows=False,
                    mobility=unreal.ComponentMobility.MOVABLE)
        L.compile_bp(h)
        L.EAL.save_loaded_asset(h, only_if_is_dirty=False)
        log(f"{h.get_name()}: pilot and co-pilot")

    # ---- the two guards who greet you come with you
    d = unreal.load_asset("/Game/Offshore/Blueprints/BP_OffshoreDirector")
    fresh(d, [], [("SeatGuards", [], [])])
    front, back, heli = "(`self.EscortA`)", "(`self.EscortB`)", "(`self.Heli`)"
    write(d, "SeatGuards", f"""(fn `SeatGuards`
  (`{STORY}.SeatIn` {front} {heli} (`KismetMathLibrary.MakeVector` {GUARDS_X[0]} {BENCH_Y} {CABIN + 90.0}) 90.0)
  (`{STORY}.SeatIn` {back} {heli} (`KismetMathLibrary.MakeVector` {GUARDS_X[1]} {BENCH_Y} {CABIN + 90.0}) 90.0))""")

    def sits(who, rifle, skip):
        rest, held = asset(f"{ANIMS}/A_Sit_Rest"), asset(f"{ANIMS}/{rifle}")
        return (f"(if (`self.bRefused`)\n    (`{ACTOR}.SitNow` {who} {held} {skip} true)\n"
                f"    (else\n      (`{ACTOR}.SitNow` {who} {rest} {skip} false)))")
    start = "  (set `self.LandT` 0.0)\n"
    edit(d, "EventGraph/Intro", (start, f"  {sits(front, 'A_Sit_Rifle', 0.4)}\n  {sits(back, 'A_Sit_Rifle_B', 3.7)}\n  (`self.SeatGuards` self)\n" + start,
                                 "(`self.SeatGuards` self)"),
         ("(+ (`self.HeliFromYaw`) 28.0)", "(- (`self.HeliFromYaw`) 6.0)"))
    you = f"    (`self.K2_SetActorLocation` {ME} "
    edit(d, "LandTick", (you, "    (`self.SeatGuards` self)\n" + you))
    free = "  (`self.Cinematic` self false)\n  (`self.PlayerFreeze` self false)\n"
    slower = f"  (set `{HELICOPTERS[0]}.RotorSpeed` {heli} 260.0)\n"
    goal = '  (`self.Objective` self "Climb out of the helicopter")\n'
    slam = "  " + say("The skids slam onto the deck. Wind and rain roar in through the open door.", WHITE, 4.0) + "\n"
    edit(d, "EventGraph/Landed",
         (free + slower + goal + slam + "  (`KismetSystemLibrary.Delay` 4.4)\n",
          slower + slam + f"  (`KismetSystemLibrary.Delay` 0.4)\n  (`{ACTOR}.GetOff` {front})\n  (`KismetSystemLibrary.Delay` 1.0)\n"
          f"  (`{ACTOR}.GetOff` {back})\n  (`KismetSystemLibrary.Delay` 2.6)\n" + free + goal, f"(`{ACTOR}.GetOff` {back})"))
    # ---- the way out, how it was first: your squad sits down (aboard() writes these two events anew)
    if f"(`{BOARD}.ClimbIn`" in T.read_dsl(a, "SitTick") and f"(`{SCENE}.ClimbIn`" in T.read_dsl(d, "EventGraph/Board"):
        L.compile_bp(d)
        L.EAL.save_loaded_asset(d, only_if_is_dirty=False)
        return [a]
    seats = "".join(f"  (`{ACTOR}.SitAtEnd` (`|GetArrayItem` (`self.Squad`) {i}) {on_pad(BENCH_X[i - 1], BENCH_Y)} {HELI_TURN + 90.0} "
                    f"{asset(f'{ANIMS}/{move}')} {'false' if move == 'A_Sit_Rest' else 'true'})\n" for i, move in SQUAD_SIT.items())
    wait = "  (`KismetSystemLibrary.Delay` 5.5)\n"
    edit(d, "EventGraph/BoardSquad", (wait, seats + wait, f"(`{ACTOR}.SitAtEnd` (`|GetArrayItem` (`self.Squad`) 1)"))
    kade = "(`|GetArrayItem` (`self.Squad`))"
    put = f"  (`self.K2_SetActorLocation` {kade} (`self.KadeSeat`) false true)\n"
    edit(d, "EventGraph/Board",
         (put, f"  (`self.K2_SetActorLocationAndRotation` {kade} {on_pad(*KADE_AT)} (`KismetMathLibrary.MakeRotator` 0.0 0.0 180.0) false true)\n"
          f"  (`{ACTOR}.SitNow` {kade} {asset(ANIMS + '/A_Sit_Rest')} 1.5 false)\n"
          f"  (for _array_element (`self.Squad`)\n    (if (== (`{ACTOR}.SitStage` _array_element) 1)\n"
          f"      (set `{ACTOR}.bMoving` _array_element false)\n"
          f"      (`self.K2_SetActorLocation` _array_element (`{ACTOR}.SitPlace` _array_element) false true)))\n", f"(`{ACTOR}.SitNow` {kade}"),
         ("(`self.PlacePlayer` self (`self.PlayerSeat`) 0.0)", "(`self.PlacePlayer` self (`self.PlayerSeat`) 135.0)"))
    L.compile_bp(d)
    L.EAL.save_loaded_asset(d, only_if_is_dirty=False)
    return [a]


def manners():
    """Nobody can be walked through any more: guards, soldiers, the General and his people, your squad and the girl are solid.
    They have manners: whoever walks goes round you, whoever stands in your way steps aside when you push, looks at you and
    goes back afterwards (GrifinikManners.cpp). Grifinik and SCP-682 have their own rules."""
    a = L.load_bp("BP_StoryActor")
    fresh(a, [("bAside", "bool")], [("MannersTick", [("DeltaSeconds", "float")], [])])
    walks = "(or (`self.bFollowLeader`) (or (`self.bWander`) (and (`self.bMoving`) (not (`self.bPaused`)))))"
    down = "(or (or (`self.bDead`) (`self.bSinking`)) (or (> (`self.CollectStage`) 0) (or (`self.bSlumped`) (> (`self.SitStage`) 1))))"
    write(a, "MannersTick", f"""(fn `MannersTick`
  (params (DeltaSeconds))
  (if (`self.bSolid`)
    (bind _aside (`GrifinikManners.MindYou` self {BODY} (`self.StaticMeshComponent`) {walks} (`self.bOwnAnim`) {down} (== (`self.AnimSet`) 1) (`self.bCalm`) DeltaSeconds))
    (if (and (`self.bAside`) (not _aside))
      (set `self.CurAnim` 0))
    (set `self.bAside` _aside)
    (if _aside
      (`self.LookFor` self {ME} 1.0))))""")
    move = "  (`self.MoveTick` self DeltaSeconds)\n"
    edit(a, "EventGraph/self.ReceiveTick", (move, move + "  (`self.MannersTick` self DeltaSeconds)\n"))
    own = "(and (not (`self.bOwnAnim`)) (or (!= (`self.NextAnim`)"
    rate = "    (if (not (`self.bOwnAnim`))\n      (`GrifinikStoryLibrary.SetSmoothRate`"
    edit(a, "AnimTick", (own, own.replace("(not (`self.bOwnAnim`))", "(not (or (`self.bOwnAnim`) (`self.bAside`)))")),
         (rate, rate.replace("(not (`self.bOwnAnim`))", "(not (or (`self.bOwnAnim`) (`self.bAside`)))")))
    near = "  (return (< (`KismetMathLibrary.Vector_Distance` (`self.K2_GetActorLocation`) Target) 8.0))"
    edit(a, "StepTo", (near, "  (return (or (< (`KismetMathLibrary.Vector_Distance` (`self.K2_GetActorLocation`) Target) 8.0) (`GrifinikManners.CloseEnough` self Target)))"))
    L.compile_bp(a)
    for name in ("BP_Guard", "BP_Soldier", "BP_Girl"):
        b = L.load_bp(name)
        L.compile_bp(b)
        L.set_defaults(b, {"bSolid": True})
    return [a] + [L.load_bp(n) for n in ("BP_Guard", "BP_Soldier", "BP_Girl")]


def drawings():
    """The girl is 16 or 17: she draws with a pencil now. The crayon pictures low on the wall are from when she was little,
    so you see how many years she has been in here. (The pictures: ArtSource/Env/Tools/drawings.py.)"""
    d, o = L.load_bp("BP_StoryDirector"), unreal.load_asset("/Game/Offshore/Blueprints/BP_OffshoreDirector")

    def line(text, seconds):
        return f"  {say(text, WHITE, seconds)}\n  (`KismetSystemLibrary.Delay` {seconds + 0.4:.1f})\n"
    edit(d, "EventGraph/LookDrawings",
         (line("Crayon drawings cover the wall. The same tall black figure in every one.", 4.5) +
          line("Tiny orange dots float around him. Dozens of them.", 3.5),
          line("Pencil drawings cover the wall. The same tall black figure, again and again.", 4.0) +
          line("Tiny orange dots float around him. The only colour she uses.", 3.5) +
          line("Lower down, faded crayon pictures. She was little when they brought her here.", 4.5) +
          line("One of the new ones is you, tired at your desk, behind the glass.", 4.0)))
    edit(o, "EventGraph/Answer", ("Coffee, crayons, the small things.", "Coffee, pencils, the small things."))
    L.compile_bp(o)
    L.EAL.save_loaded_asset(o, only_if_is_dirty=False)
    return [d]


def line():
    """Mission 2: the soldiers and you walk in one line, all on the same track: one in front, you, and up to the General's
    hall one behind you. You look around freely, but you stay in the line (GrifinikEscort.cpp): on every walk they take you
    on, never while you talk, in the armory, at the firing range or in the hangar."""
    d = unreal.load_asset("/Game/Offshore/Blueprints/BP_OffshoreDirector")
    fresh(d, [("bLine", "bool"), ("bLineB", "bool"), ("bToldLine", "bool")],
          [("LineGo", [("Route", ("array", "Vector")), ("Both", "bool")], []), ("LineEnd", [], []), ("LineTick", [], [])])
    front, back, none = "(`self.EscortA`)", "(`self.EscortB`)", "(`KismetMathLibrary.MakeVector` 0.0 0.0 0.0)"
    write(d, "LineEnd", f"""(fn `LineEnd`
  (`{LINE}.EndLine` {ME})
  (if (`self.bLineB`)
    (`{ACTOR}.StopFollow` {back}))
  (set `self.bLine` false)
  (set `self.bLineB` false))""")
    # (at the hall's door the one in front steps aside, and you walk in with the other one behind you)
    write(d, "LineGo", f"""(fn `LineGo`
  (params (Route) (Both))
  (`self.LineEnd` self)
  (`self.GuideGo` self Route 150.0)
  (`{LINE}.StartLine` {ME} {front} {back} Both Route (select `bool` (== (`self.Stage`) 3) :`false` {none} :`true` (`|GetArrayItem` (`self.HallAside`))))
  (set `self.bLine` true)
  (set `self.bLineB` Both)
  (set `self.bToldLine` false)
  (if Both
    (`{ACTOR}.StopWander` {back})
    (`{ACTOR}.StopFollow` {back})
    (set `{ACTOR}.RouteA` {back} (`{LINE}.BackRoute` {ME}))
    (`{ACTOR}.StartRoute` {back} 0 170.0 false)
    (set `{ACTOR}.bPaused` {back} true)))""")
    orange = "(struct :`R` 1.0 :`G` 0.55 :`B` 0.45 :`A` 1.0)"
    write(d, "LineTick", f"""(fn `LineTick`
  (if (`self.bLine`)
    (if (not (`{LINE}.InLine` {ME}))
      (`self.LineEnd` self)
      (elif (`self.bLineB`)
        (bind _pace (`{LINE}.BackPace` {ME}))
        (set `{ACTOR}.bPaused` {back} (<= _pace 0.0))
        (if (> _pace 0.0)
          (set `{ACTOR}.MoveSpeed` {back} _pace))
        (if (and (not (`self.bToldLine`)) (and (> (`{LINE}.StoodStill` {ME}) 8.0) (> {NOW} (`self.BusyUntil`))))
          (set `self.bToldLine` true)
          (set `self.BusyUntil` (+ {NOW} 3.5))
          (`{ACTOR}.LookFor` {back} {ME} 3.0)
          (if (`self.bRefused`)
            {say("Soldier: Move. Stay in line.", orange, 3.0)}
            (else
              {say("Soldier: Keep moving, doctor. Stay in line.", orange, 3.0)})))))))""")
    write(d, "GuideTick", f"""(fn `GuideTick`
  (`self.LineTick` self)
  (bind _you {HERE % ME})
  (bind _he {HERE % front})
  (bind _way (`{ACTOR}.Waypoints` {front}))
  (bind _end (`|GetArrayItem` _way (`KismetArrayLibrary.Array_LastIndex` _way)))
  (bind _behind (and (> (`KismetMathLibrary.Vector_Distance` _you _he) 480.0) (not (< (`KismetMathLibrary.Vector_Distance` _you _end) (`KismetMathLibrary.Vector_Distance` _he _end)))))
  (bind _pace (`{LINE}.FrontPace` {ME}))
  (bind _waits (select `bool` (>= _pace 0.0) :`false` _behind :`true` (<= _pace 0.0)))
  (if (`self.bGuiding`)
    (set `{ACTOR}.bPaused` {front} _waits)
    (if (> _pace 0.0)
      (set `{ACTOR}.MoveSpeed` {front} _pace)
      (else
        (`{ACTOR}.PaceFor` {front} {GUIDE_GAP})))
    (if _waits
      (`{ACTOR}.FaceActor` {front} {ME}))
    (if (not (`{ACTOR}.bMoving` {front}))
      (set `self.bGuiding` false)
      (`self.GuideArrived` self))))""")
    # the elevator: in the dark everybody gets into line, turned to the door: the one in front, you, the other one behind you
    write(d, "ShiftLift", f"""(fn `ShiftLift`
  (bind _up (> (`self.LiftDZ`) 0.0))
  (bind _z (select `bool` _up :`false` -910.0 :`true` 90.0))
  (set `self.Rides` (+ (`self.Rides`) 1))
  (`self.PlacePlayer` self (`KismetMathLibrary.MakeVector` {LIFT_YOU} 0.0 (+ (.z {HERE % ME}) (`self.LiftDZ`))) 180.0)
  (set `{ACTOR}.bMoving` {front} false)
  (`self.K2_SetActorLocationAndRotation` {front} (`KismetMathLibrary.MakeVector` {LIFT_FRONT} 0.0 _z) (`KismetMathLibrary.MakeRotator` 0.0 0.0 180.0) false true)
  (if (`self.bRiderB`)
    (`self.K2_SetActorLocationAndRotation` {back} (`KismetMathLibrary.MakeVector` {LIFT_BACK} 0.0 _z) (`KismetMathLibrary.MakeRotator` 0.0 0.0 180.0) false true)))""")

    follow = '(`self.Objective` self "Follow the soldiers%s")'
    edit(d, "EventGraph/GreetEscorts",
         (f"  (`self.GuideGo` self (`self.RouteDeck`) 150.0)\n  (`{ACTOR}.StartFollowBehind` {back} {ME} 30.0 "
          "(select `bool` (`self.bRefused`) :`false` 210.0 :`true` 140.0) 160.0)\n", "  (`self.LineGo` self (`self.RouteDeck`) true)\n"),
         (follow % "", follow % ", stay in line"))
    edit(d, "EventGraph/LiftRide", ("  (`self.PlayerFreeze` self true)\n", "  (`self.LineEnd` self)\n  (`self.PlayerFreeze` self true)\n"))
    edit(d, "AfterLift", ("(`self.GuideGo` self (`self.RouteCorridor`) 150.0)", "(`self.LineGo` self (`self.RouteCorridor`) true)"),
         ("(`self.GuideGo` self (`self.RouteHangar`) 150.0)", "(`self.LineGo` self (`self.RouteHangar`) false)"),
         (follow % "", follow % ", stay in line"))
    edit(d, "EventGraph/HallEnter", (f"  (`{ACTOR}.StopFollow` {back})\n", f"  (`self.LineEnd` self)\n  (`{ACTOR}.StopFollow` {back})\n"))
    edit(d, "EventGraph/Closing", ("(`self.GuideGo` self (`self.RouteArmory`) 150.0)", "(`self.LineGo` self (`self.RouteArmory`) false)"))
    edit(d, "EventGraph/ArmoryExit", ("(`self.GuideGo` self (`self.RouteToLift`) 150.0)", "(`self.LineGo` self (`self.RouteToLift`) false)"))
    aside = "      (`self.GuideGo` self (`self.HallAside`) 120.0)\n"
    edit(d, "EventGraph/GuideArrived", (aside, f"      (`{LINE}.FrontLeaves` {ME})\n" + aside),
         *[(f"(set `self.Stage` {n})\n", f"(set `self.Stage` {n})\n{' ' * pad}(`self.LineEnd` self)\n") for n, pad in ((7, 10), (11, 14))])
    L.compile_bp(d)
    L.EAL.save_loaded_asset(d, only_if_is_dirty=False)
    return []   # (saved here: Mission 2 has a folder of its own)


AIM_BREATH = (0.25, 0.15)            # Mission 2: how far the pistol and the rifle move while you aim (degrees)


def steady():
    """Mission 2: a calm aim. In Mission 1 the scientist is scared and the gun trembles in his hands, a new little push in
    every frame (that stays exactly as it was: AimCalm is 0). On the platform he has learned to breathe: the gun only goes up
    and down as slowly as he breathes (GrifinikStoryAnim: AimBreath), and fear does not shake the view while he aims."""
    p = L.load_bp("BP_BreakoutPlayer")
    fresh(p, [("AimCalm", "float")])
    text = T.read_dsl(p, "AimTick")
    if "AimBreath" not in text:
        rifle = "(select `bool` (== (`self.Weapon`) 3) :`false` 1.0 :`true` 0.45)"
        push = "(`KismetMathLibrary.RandomFloatInRange` (- _returnvalue_5) _returnvalue_5)"
        aims = "  (if (`self.bAiming`)\n"
        for old, new in ((rifle, f"(* {rifle} (- 1.0 (`self.AimCalm`)))"),
                         (aims, f"  (bind _breath (`{STORY}.AimBreath` (* (`self.AimCalm`) (select `bool` (== (`self.Weapon`) 3) :`false` {AIM_BREATH[0]} "
                                f":`true` {AIM_BREATH[1]})) DeltaSeconds))\n" + aims),
                         (f"(+ (.pitch _returnvalue) {push})", f"(+ (+ (.pitch _returnvalue) {push}) (.pitch _breath))"),
                         (f"(+ (.yaw _returnvalue) {push})", f"(+ (+ (.yaw _returnvalue) {push}) (.yaw _breath))")):
            if text.count(old) != 1:
                raise RuntimeError(f"AimTick: {text.count(old)} times instead of once: {old}\n{text}")
            text = text.replace(old, new)
        write(p, "AimTick", text)
        log(T.read_dsl(p, "AimTick"))
    late = "(> _returnvalue (`self.NextFearShake`))"
    edit(p, "FearTick", (f"(and (> _output_get 0.25) {late})",
                         f"(and (> _output_get 0.25) (and {late} (not (and (`self.bAiming`) (> (`self.AimCalm`) 0.0)))))"))
    L.compile_bp(p)
    d = unreal.load_asset("/Game/Offshore/Blueprints/BP_OffshoreDirector")
    you = "  (set `self.Pl` _asbp_breakout_player)\n"
    edit(d, "EventGraph/self.ReceiveBeginPlay", (you, you + f"  (set `{PLAYER}.AimCalm` _asbp_breakout_player 1.0)\n"))
    L.compile_bp(d)
    L.EAL.save_loaded_asset(d, only_if_is_dirty=False)
    return [p]


OLD_PISTOL, OLD_ROUNDS = 6, 3        # the pistol from Mission 1 (its number in ITEMS), and what is left in it
NO_PISTOL = "pistol_missed"          # what the save remembers when you left the dead guard's pistol where it was
IN_FRONT = 85.0                      # the soldier who takes it stops this far in front of you (cm); you step to him


def house_rules():
    """You land on the platform with the dead guard's pistol from Mission 1, and the soldier in front takes it before you walk
    on: the armory has better ones. Whoever never took it in Mission 1 has none to give (a save from before counts as if you
    had). Later checkpoints: it is gone already. You hold it out, he takes it (GrifinikSceneView.HandOver, 5.4 s)."""
    s = L.load_bp("BP_StoryDirector")
    flag = f"  (`GrifinikProgressLibrary.SetStoryFlag` \"{NO_PISTOL}\" %s)\n"
    for event, point in (("Intro", "night_shift"), ("Shove", "girls_room")):
        there = f'  (`GrifinikProgressLibrary.ReachCheckpoint` "breakout" "{point}")\n'
        edit(s, f"EventGraph/{event}", (there, there + flag % "(not (`self.bPistolTaken`))"))
    taken = "    (set `self.bPistolTaken` true)\n"
    edit(s, "EventGraph/TakePistol", (taken, taken + "  " + flag % "false", f'SetStoryFlag` "{NO_PISTOL}")'))
    L.compile_bp(s)

    d = unreal.load_asset("/Game/Offshore/Blueprints/BP_OffshoreDirector")
    fresh(d, [("bOldPistol", "bool"), ("bHandedOver", "bool")], [("BringPistol", [], []), ("LosePistol", [], [])])
    you, front = "(`self.Pl`)", "(`self.EscortA`)"
    write(d, "BringPistol", f"""(fn `BringPistol`
  (if (not (`GrifinikProgressLibrary.HasStoryFlag` "{NO_PISTOL}"))
    (set `self.bOldPistol` true)
    (`KismetArrayLibrary.Array_AddUnique` (`{PLAYER}.Items` {you}) {OLD_PISTOL})
    (set `{PLAYER}.Weapon` {you} 1)
    (set `{PLAYER}.Ammo` {you} {OLD_ROUNDS})
    (set `{PLAYER}.NoFireLine` {you} "You (to yourself): Not here. Not with all of them watching.")))""")
    write(d, "LosePistol", f"""(fn `LosePistol`
  (set `self.bOldPistol` false)
  (set `self.bHandedOver` true)
  (`{PLAYER}.AimStop` {you})
  (`KismetArrayLibrary.Array_RemoveItem` (`{PLAYER}.Items` {you}) {OLD_PISTOL})
  (set `{PLAYER}.Weapon` {you} 0)
  (`{PLAYER}.ShowGun` {you}))""")
    point = '  (`GrifinikProgressLibrary.ReachCheckpoint` "offshore" "arrival")\n'
    edit(d, "EventGraph/Intro", (point, point + "  (`self.BringPistol` self)\n"))
    soldier = "(struct :`R` 1.0 :`G` 0.55 :`B` 0.45 :`A` 1.0)"

    def wait(t, pad):
        return f"{pad}(`KismetSystemLibrary.Delay` {t})\n"
    p4, p6 = "    ", "      "
    at_you = (f"(`KismetMathLibrary.Add_VectorVector` {HERE % ME} (`KismetMathLibrary.Multiply_VectorFloat` "
              f"(`KismetMathLibrary.GetDirectionUnitVector` {HERE % ME} {HERE % front}) {IN_FRONT}))")
    scene = ("  (if (`self.bOldPistol`)\n"
             f"    (set `self.BusyUntil` (+ (`self.BusyUntil`) (select `bool` (`self.bRefused`) :`false` 11.6 :`true` 9.9)))\n"
             f"    (`self.PlayerFreeze` self true)\n"
             f"    (`{ACTOR}.GoTo` {front} {at_you} 150.0)\n"
             f"    (if (`self.bRefused`)\n"
             f"      {say('Soldier: Gun. Now. Slowly.', soldier, 2.6)}\n"
             f"      (else\n        {say('Soldier: One thing first, doctor. Your pistol. House rules.', soldier, 4.2)}))\n"
             + wait(2.2, p4) +
             f"    (`{ACTOR}.FaceActor` {front} {ME})\n"
             + wait(0.5, p4) +
             # (yours is put away first: in the scene it comes out of your coat)
             f"    (`self.LosePistol` self)\n"
             f"    (set `{ACTOR}.bOwnAnim` {front} true)\n"
             f"    (`{SCENE}.HandOver` (`{SCENE}.Of` {ME}) (`{ACTOR}.Body` {front}))\n"
             + wait(5.6, p4) +
             f"    (`{ACTOR}.StopOwn` {front})\n"
             f"    (if (`self.bRefused`)\n      {say('Soldier: Good.', soldier, 1.4)}\n" + wait(1.6, p6) +
             f"      (else\n        {say('Soldier: Thank you. You will not need it here.', soldier, 3.1)}\n" + wait(3.3, p6 + "  ").rstrip("\n") + "))\n"
             f"    (`self.PlayerFreeze` self false))\n")
    go = "  (`self.LineGo` self (`self.RouteDeck`) true)\n"
    edit(d, "EventGraph/GreetEscorts", (go, scene + go, "(`self.LosePistol` self)"))
    L.compile_bp(d)
    L.EAL.save_loaded_asset(d, only_if_is_dirty=False)
    return [s]


BOARD_FROM = 1000.0                  # they begin to climb in when you are this close to the middle of the helipad (cm)
BOARD_PACE = 185.0                   # their way from where they waited to the helicopter's door (cm/s)


def aboard():
    """The way out. When you come near, your squad climbs into the helicopter, one after the other, and sits down
    (GrifinikBoarding; their way to the door is RouteA from build_offshore.py). You are the last: you climb in yourself and
    sit down by the door (GrifinikSceneView.ClimbIn)."""
    d = unreal.load_asset("/Game/Offshore/Blueprints/BP_OffshoreDirector")
    fresh(d, [], [("BoardTick", [], [])])
    heli, squad_ = "(`self.Heli`)", "(`self.Squad`)"
    orange = "(struct :`R` 0.95 :`G` 0.78 :`B` 0.5 :`A` 1.0)"
    seats = ""
    for i in range(6):
        who = f"(`|GetArrayItem` {squad_} {i})"
        move = SQUAD_SIT.get(i, "A_Sit_Rest")
        place = on_pad(BENCH_X[i - 1], BENCH_Y) if i else on_pad(*KADE_AT)
        seats += (f"  (`{ACTOR}.SitAtEnd` {who} {place} {HELI_TURN + 90.0 if i else 180.0} {asset(f'{ANIMS}/{move}')} {'false' if move == 'A_Sit_Rest' else 'true'})\n"
                  f"  (set `{ACTOR}.SitStage` {who} 0)\n  (set `{ACTOR}.Ride` {who} {heli})\n  (`{BOARD}.Join` {heli} {who})\n")
    write(d, "EventGraph/BoardSquad", f"""(event `BoardSquad`
  (`self.Objective` self "")
  (set `self.bSquadFollowing` false)
  {say("Kade: Mount up!", orange, 2.5)}
{seats.rstrip()}
  (`KismetSystemLibrary.Delay` 3.0)
  (if (not (`self.bBanter2`))
    (set `self.bBanter2` true)
    (`self.Banter2` self)))""")
    who = f"(`|GetArrayItem` {squad_} _next)"
    write(d, "BoardTick", f"""(fn `BoardTick`
  (bind _next (`{BOARD}.NextOne` {heli} {BOARD_PACE}))
  (if (>= _next 0)
    (`{ACTOR}.StopWander` {who})
    (`{ACTOR}.StopFollow` {who})
    (`{ACTOR}.StartRoute` {who} 0 {BOARD_PACE} false)
    (set `{ACTOR}.SitStage` {who} 1))
  (if (and (not (`self.bCanBoard`)) (== (`{BOARD}.CountSeated` {heli}) 6))
    (set `self.bCanBoard` true)
    {say("Kade: In you get, doc. Mind your head.", orange, 3.5)}
    (`self.SetActorEnableCollision` (`self.HeliDoorPoint`) true)
    (`self.Objective` self "Climb into the helicopter [E]")))""")
    text = T.read_dsl(d, "SquadTick")
    if "BoardTick" not in text:
        for old, new in ((" 760.0)", f" {BOARD_FROM})"), ("(fn `SquadTick`\n", "(fn `SquadTick`\n  (if (== (`self.Stage`) 14)\n    (`self.BoardTick` self))\n")):
            if text.count(old) != 1:
                raise RuntimeError(f"SquadTick: {text.count(old)} times instead of once: {old}\n{text}")
            text = text.replace(old, new)
        write(d, "SquadTick", text)
        log(T.read_dsl(d, "SquadTick"))
    write(d, "EventGraph/Board", f"""(event `Board`
  (`self.Objective` self "")
  (set `self.bCanBoard` false)
  (`GrifinikProgressLibrary.MarkMissionComplete` "offshore")
  (`self.PlayerFreeze` self true)
  (`self.SetActorEnableCollision` (`self.HeliDoorPoint`) false)
  (`{SCENE}.ClimbIn` (`{SCENE}.Of` {ME}) {heli})
  (`KismetSystemLibrary.Delay` 5.2)
  (set `{HELICOPTERS[0]}.RotorSpeed` {heli} 340.0)
  {say("Kade drags the door shut, and the deck drops away into the rain.", WHITE, 4.5)}
  (`KismetSystemLibrary.Delay` 4.9)
  (`self.Fade` self 0.0 1.0 2.5)
  {say("Lukas: Welcome to the family, doc.", orange, 3.0)}
  (`KismetSystemLibrary.Delay` 3.4)
  (`self.Objective` self "")
  (`self.BigText` self "END OF MISSION 2 - THE ASSIGNMENT" 30.0)
  (`KismetSystemLibrary.Delay` 6.5)
  (`GrifinikProgressLibrary.OpenWorldMap`))""")
    L.compile_bp(d)
    L.EAL.save_loaded_asset(d, only_if_is_dirty=False)
    return []


def light_colors():
    """Four lamps had red and blue swapped (unreal.Color takes its plain numbers as b, g, r): your flashlight, the key
    card's glow, the glow of Grifinik's army (light blue instead of orange) and Mission 1's searchlight."""
    touched = []
    for bp, lamp, (r, g, b) in (("BP_BreakoutPlayer", "Flashlight", (255, 244, 222)), ("BP_Keycard", "Glow", (80, 200, 255)),
                                ("BP_StoryActor", "AuraLight", (255, 140, 30)), ("BP_Helicopter", "Searchlight", (255, 245, 225))):
        asset_ = unreal.load_asset(f"{L.BP_DIR}/{bp}")
        L.set_props(need(asset_, lamp), light_color=unreal.Color(r=r, g=g, b=b, a=255))
        touched.append(asset_)
    return touched


def alive():
    """Nobody stands like a doll: who says a line moves his hands and nods, who stands near turns to him (GrifinikStoryAnim.cpp:
    SomebodySays; the HUD tells it every line). In Mission 2 the General really lays his hand on your shoulder."""
    h = L.load_bp("BP_BreakoutHUD")
    text = T.read_dsl(h, "ShowSubtitle")
    if "SomebodySays" not in text:
        first = "  (set `self.SubtitleText` Text)\n"
        if text.count(first) != 1:
            raise RuntimeError(f"ShowSubtitle looks different:\n{text}")
        write(h, "ShowSubtitle", text.replace(first, f"  (`{STORY}.SomebodySays` Text Duration)\n" + first))
    L.compile_bp(h)
    d = unreal.load_asset("/Game/Offshore/Blueprints/BP_OffshoreDirector")
    text = T.read_dsl(d, "EventGraph/Closing")
    if "LayHand" not in text:
        line = next((x for x in text.split("\n") if "rests a heavy hand on your shoulder" in x), None)
        if line is None:
            raise RuntimeError(f"Closing: nobody rests his hand on your shoulder:\n{text}")
        pad = line[:len(line) - len(line.lstrip())]
        write(d, "EventGraph/Closing", text.replace(line, f"{pad}(`{STORY}.LayHand` (`self.Villain`) {ME})\n{line}", 1))
        log(T.read_dsl(d, "EventGraph/Closing"))
    # "a faint red glow": his whole coat was bright red for that moment
    text = T.read_dsl(d, "EventGraph/Closing")
    lines = [x for x in text.split("\n") if "VillainGlow" in x and "SetIntensity" in x]
    if not lines:
        raise RuntimeError(f"Closing: no line sets the light of his hand:\n{text}")
    for old in lines:
        new = old
        for was, now in ((" 1800.0)", " 620.0)"), (" 900.0)", " 320.0)"), (" 300.0)", " 110.0)")):
            new = new.replace(was, now)
        text = text.replace(old, new)
    if text != T.read_dsl(d, "EventGraph/Closing"):
        write(d, "EventGraph/Closing", text)
    L.compile_bp(d)
    L.EAL.save_loaded_asset(d, only_if_is_dirty=False)
    return [h]


def block_at(text, first):
    """A whole piece of a graph from its "(" on, to the ")" that closes it."""
    deep = 0
    for i in range(first, len(text)):
        deep += {"(": 1, ")": -1}.get(text[i], 0)
        if deep == 0:
            return text[first:i + 1]
    raise RuntimeError("a bracket stays open")


def through_doors():
    """Who leaves a room goes through its door (seen by the watchman on 2 Jan 2027): the three soldiers at the end of Mission 1
    walked out through the elevator's wall, and in Mission 2 the soldier behind you cut the corner of the hall's door."""
    s = L.load_bp("BP_StoryDirector")
    text = T.read_dsl(s, "EventGraph/EndingAnswer")
    loops = [b for b in (block_at(text, m.start()) for m in re.finditer(r"\(for \S+ \(`self\.LiftSoldiers`\)", text)) if "Wander`" in b and "StopWander`" not in b]
    if loops:
        who = loops[0].split()[1]
        text = text.replace(loops[0], f"(for {who} (`self.LiftSoldiers`)\n    (`{ACTOR}.StopWander` {who})\n    (`{ACTOR}.StartRoute` {who} 1 150.0 false))", 1)
        write(s, "EventGraph/EndingAnswer", text)
        text = T.read_dsl(s, "EventGraph/EndingAnswer")
    if not re.search(r"StartRoute` \S+ 1 150", text):
        raise RuntimeError(f"EndingAnswer: nobody walks out through the door:\n{text}")
    L.compile_bp(s)

    d = unreal.load_asset("/Game/Offshore/Blueprints/BP_OffshoreDirector")
    text = T.read_dsl(d, "EventGraph/HallEnter")
    post = next((x for x in text.split("\n") if "Array_Add" in x and "TmpRoute" in x and "EscortBPost" in x), None)
    if post is None:
        raise RuntimeError(f"HallEnter: the soldier behind you has no way to his place:\n{text}")
    door = post.replace("(`self.EscortBPost`)", "(`KismetMathLibrary.MakeVector` -470.0 0.0 (.z (`self.EscortBPost`)))")
    if "-470.0 0.0" not in text:
        write(d, "EventGraph/HallEnter", text.replace(post, door + "\n" + post, 1))
        if "-470.0 0.0" not in T.read_dsl(d, "EventGraph/HallEnter"):
            raise RuntimeError("HallEnter: the way through the door is not in it")
    L.compile_bp(d)
    L.EAL.save_loaded_asset(d, only_if_is_dirty=False)
    return [s]


def dead_poses():
    """The dead don't all lie in the same two ways: whoever has a DeadPose (A_Dead_*, set in the level: build_breakout.py) starts in
    it instead of at the end of the template's fall, and goes limp in it 0.3 s later. The pose has its chest at the origin, so the
    body is put where his chest would have come to lie (DeathOffset)."""
    a = L.load_bp("BP_StoryActor")
    try:
        L.BT.get_default_object(a).get_editor_property("DeadPose")
    except Exception:  # noqa: BLE001
        L.add_var(a, "DeadPose", unreal.AnimSequence.static_class(), editable=True)
        L.compile_bp(a)
    done = "  (`self.ExtraSetup` self))"
    edit(a, "EventGraph/self.ReceiveBeginPlay",
         (done, "  (if (and (`self.bStartDead`) (`KismetSystemLibrary.IsValid` (`self.DeadPose`)))\n"
          f"    (`SkeletalMeshComponent.PlayAnimation` {BODY} (`self.DeadPose`) false)\n"
          f"    (`SceneComponent.K2_AddWorldOffset` {BODY} (`KismetMathLibrary.GreaterGreater_VectorRotator` (`self.DeathOffset`) "
          "(`self.K2_GetActorRotation`)) false true))\n" + done, "(`self.DeadPose`) false)"))
    L.compile_bp(a)
    return [a]


def main():
    try:
        with L.tool_raising_exceptions():
            touched = []
            steps = (weapons, small_things, rain, targets, beast, graphs, hands, way_home, calm, lightning,
                     fear_legs, hiding, glass, notebook, dissolve, turning, girls_room, look_down,
                     people, pistol, squad, crew, drawings, manners, line, steady, house_rules, aboard, light_colors, alive, through_doors, dead_poses)
            only = os.environ.get("BREAKOUT_PHASE", "all").split(",")   # -Phase hiding,glass: only these steps
            for step in [f for f in steps if "all" in only or f.__name__ in only]:
                touched += step()
                log(f"{step.__name__} done")
            for bp in dict.fromkeys(touched):
                L.compile_bp(bp)
            L.save_dir(L.BP_DIR)
    except Exception:  # noqa: BLE001
        err("FATAL: " + traceback.format_exc())
    L.report(REPORT)


main()
