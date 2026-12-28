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
    (old, new, seen): Unreal reads the new piece back as "seen" (it numbers its _returnvalue names again)."""
    text = before = T.read_dsl(bp, scope)
    where = f"{bp.get_name()}.{scope}"
    pairs = [(p[0], p[1], p[-1]) for p in pairs]
    for old, new, seen in pairs:
        if text.count(seen) == 1:
            continue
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
    edit(d, "EventGraph/Free682",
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


def main():
    try:
        with L.tool_raising_exceptions():
            touched = []
            for step in (weapons, small_things, rain, targets, beast, graphs, hands, way_home, calm, lightning):
                touched += step()
                log(f"{step.__name__} done")
            for bp in dict.fromkeys(touched):
                L.compile_bp(bp)
            L.save_dir(L.BP_DIR)
    except Exception:  # noqa: BLE001
        err("FATAL: " + traceback.format_exc())
    L.report(REPORT)


main()
