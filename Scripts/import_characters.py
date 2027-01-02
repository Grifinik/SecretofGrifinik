"""Imports the realistic characters and SCP-682 made in Blender (ArtSource/<Name>/v2) and makes their materials.

Run it BEFORE build_gameplay and build_offshore:  .\\Scripts\\run_build.ps1 import_characters

What it makes (outside /Game/Breakout and /Game/Offshore, so the other build scripts never delete it):
  /Game/Characters/People/<Name>/SKM_<Name>_v2     the skeletal mesh on the mannequin's skeleton (SK_Mannequin), so
                                                   every mannequin animation plays on it; it uses SKM_Manny_Simple's
                                                   physics asset (ragdolls); 4 levels of detail
  /Game/Characters/People/<Name>/T_<Name>_*        the textures baked in Blender (BaseColor and Normal 4K, the
                                                   others smaller in the game, to save video memory)
  /Game/Characters/People/<Name>/M_<Name>_v2       the material; "Tint" colours it, "EmissiveStrength" is how
                                                   bright its small lights are
  /Game/Characters/People/<Name>/M_<Name>_HairEyes   hair, brows and eyes (masked): Scientist, General, Girl
  /Game/Characters/People/<Name>/M_<Name>_Head     skin and eyes of the new faces (light goes into the skin): Girl, Mira,
                                                   Ash; the hair of Mira and Ash is M_<Name>_Hair
  /Game/Characters/People/Grifinik/M_Grifinik_Mood   his visor and chest line: glow in "MoodColor" (green calm, red
                                                   hostile; BP_Grifinik.SetVisor changes it while playing)
  /Game/Characters/People/Squad/MI_Squad_<Name>    one tint of the squad material per squad member
  SKM_Scientist_v2_FP, SKM_Squad_v2_FP             the same bodies without a head: what you see of yourself when
                                                   you look down (the camera sits where the head is)
  /Game/Characters/SCP682/...                      SCP-682: SKM_SCP682 on a skeleton of its own, its material and
                                                   nine animations A_SCP682_* (ArtSource/SCP682)
  /Game/Characters/TentacleMonster/...             Mission 3's tentacle monster, the same way: SKM_TentacleMonster,
                                                   skeleton (151 bones), material, its animations; for the scene in the
                                                   school also SKM_TentacleMonster_Slain and _Pieces (-Phase School)
Only some of it:  -Phase Guard,Elite  (these characters)   -Phase fp  (only the headless _FP bodies)
                  -Phase SCP682  or  -Phase TentacleMonster  (only that monster)   -Phase School  (it, cut to pieces)
                  -Phase meshes  (every body, not the textures: when only the models changed)
                  -Phase "meshes,T_Guard_BaseColor"  (T_... = only that one texture; keep the quotes)
Names: Guard (Foundation guards), Villain (the General's normal soldiers), Elite, Squad, Scientist (you), Grifinik,
General, Girl, GrifSoldier (Grifinik's soldier with his sword), Enemy and EnemyElite (Mission 3's Watchers, with their
rifles), EnemyCommander (their commander; her head is a mesh of its own, SKM_EnemyCommander_Head, and
-Phase head_EnemyCommander imports only that), Mira and Ash (the squad's women without the helmet; they wear the squad's
body material, so import Squad first).
Which group of characters wears what: PEOPLE in bo_lib.py.

Running it again reimports the meshes and textures over the old ones and rebuilds the materials in place (nothing
that uses them loses its reference). It does not touch anything else.
Writes Saved/import_characters_report.txt; it should say ERRORS (0).
"""

import json
import os
import traceback

import unreal

PEOPLE_DIR = "/Game/Characters/People"
MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"
# monsters with a skeleton of their own, from ArtSource/<Name> to /Game/Characters/<Name>:
# how long (along y), wide (x) and high they may be in cm, in the pose they are built in
BEASTS = {"SCP682": ((450.0, 700.0), (120.0, 260.0), (100.0, 230.0)),
          "TentacleMonster": ((570.0, 660.0), (380.0, 460.0), (360.0, 400.0))}
# the monster in the school's scene, from ArtSource/TentacleMonster/school: the slots of each mesh
SCHOOL = {"SKM_TentacleMonster_Slain": ("M_TentacleMonster", "Tips", "Hand", "Cut_Tips", "Cut_Hand"),
          "SKM_TentacleMonster_Pieces": ("Tips", "Hand", "M_TentacleMonster", "Cut", "Line")}
PLAYER_BP = "/Game/Breakout/Blueprints/BP_BreakoutPlayer"
PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
REPORT = os.path.join(PROJ, "Saved", "import_characters_report.txt")

PHASE = os.environ.get("BREAKOUT_PHASE", "all")   # all | fp | meshes | mesh_<Name> | body_<Name> (without the head) | cloth | School | names and T_<Name>_<Texture>, with commas
NAMES = ("Guard", "Villain", "Elite", "Squad", "Scientist", "Grifinik", "General", "Girl", "GrifSoldier",
         "Enemy", "EnemyElite", "EnemyCommander", "Mira", "Ash")
TWO_SIDED = NAMES   # single layers of cloth (coat fronts, loose flaps, collars) show from inside too
HAIR = ("Scientist", "General", "Girl")   # these have a second slot M_<Name>_HairEyes and <Name>_Hair_Eyes.png
MOOD_COLOR, MOOD_STRENGTH = (0.05, 1.0, 0.25), 8.0   # Grifinik's visor and chest line (calm)
TOP = {"Grifinik": (180.0, 205.0), "General": (175.0, 200.0), "Girl": (165.0, 200.0),
       "GrifSoldier": (180.0, 200.0), "EnemyCommander": (155.0, 168.0)}   # how high the top may be (cm)
HEADS = ("EnemyCommander",)   # the head is a second mesh SKM_<Name>_Head on the same bones, slots Head and Hair
FACES = ("Girl", "Mira", "Ash")   # the same kind of head, but inside the body's mesh: slots M_<Name>_Head and face_hair()
EYES = {"Girl", "General"}        # they blink and look about: shapes (morph targets) in the model, made by ArtSource/Faces/eyes.py, played by GrifinikEyes.cpp
EYE_SHAPES = {"BlinkHalf", "Blink", "LookLeft", "LookRight", "LookUp", "LookDown"}
BODY_OF = {"Mira": "Squad", "Ash": "Squad"}   # no body textures of their own: the squad's, in this member's MI_Squad_<Name>
HEAD_HAIR = (0.68, 0.15)   # roughness and specular of the hair on these heads (shinier, black hair looked like metal)
SKIN_LIGHT = 0.6           # how much of the Skin texture counts
# its textures, like TEXTURES; Skin = where light goes into the skin (0 on eyes, brows and scalp)
HEAD_TEXTURES = [("Head_BaseColor", "colour", 4096), ("Head_Normal", "normal", 4096), ("Head_Roughness", "mask", 2048),
                 ("Head_Metallic", "mask", 512), ("Head_Skin", "mask", 1024), ("Hair", "colour", 4096)]
FIRST_PERSON = ("Scientist", "Squad")   # these also have a headless SKM_<Name>_v2_FP
# texture -> kind, largest size used in the game. colour (sRGB), normal (OpenGL normal map from Blender: green
# flipped), mask (linear, one channel)
TEXTURES = [("BaseColor", "colour", 4096), ("Normal", "normal", 4096), ("Roughness", "mask", 2048),
            ("Metallic", "mask", 1024), ("AO", "mask", 1024), ("Emissive", "colour", 1024)]
# other largest sizes than in TEXTURES: his fine orange lines are all in the Emissive one
SIZES = {("GrifSoldier", "BaseColor"): 2048, ("GrifSoldier", "Normal"): 2048, ("GrifSoldier", "Emissive"): 2048}
# things a character holds: static meshes from the same folder. (name, own textures or None = the character's material,
# long side, half its length at least and at most in cm, where its middle may be on that side)
HOLDS = {"GrifSoldier": (("SM_GrifSoldier_Sword", None, "y", (55.0, 72.0), (-90.0, -30.0)),),
         "Enemy": (("SM_Enemy_Rifle", "EnemyRifle", "x", (38.0, 47.0), (10.0, 20.0)),),
         "EnemyElite": (("SM_EnemyElite_Rifle", "EnemyEliteRifle", "x", (46.0, 56.0), (18.0, 28.0)),)}
HELD_SIZE = {"BaseColor": 2048, "Normal": 2048}   # the others 1024
LODS = 4                 # Unreal's own steps: about 100 %, 25 %, 12 % and 6 % of the triangles
FACE_LODS = (1.0, 0.5, 0.4)   # meshes with one of the new heads: with fewer the face gets holes at the eyes and the mouth
EMISSIVE_STRENGTH = 4.0
# cloth and gloves shine less than Unreal's usual 0.5: under a bright lamp it made your own dark sleeves pale grey
SPECULAR = {"Squad": 0.2}
# small differences between the squad members (multiplied with the texture's colour)
SQUAD_TINTS = {"Kade": (1.0, 0.92, 0.84), "Mira": (0.92, 0.97, 1.0), "Bronn": (0.86, 0.80, 0.72),
               "Teo": (0.84, 0.92, 1.06), "Ash": (0.88, 1.0, 0.86), "Lukas": (1.10, 1.04, 0.90)}

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
ST = unreal.MaterialSamplerType
ERRORS, NOTES = [], []


def log(msg):
    unreal.log(f"[Breakout] {msg}")
    NOTES.append(str(msg))


def err(msg):
    unreal.log_error(f"[Breakout] error: {msg}")
    ERRORS.append(str(msg))


def ensure_dir(path):
    if not EAL.does_directory_exist(path):
        EAL.make_directory(path)


def run_task(filename, dest, name, options=None):
    task = unreal.AssetImportTask()
    for k, v in (("filename", filename), ("destination_path", dest), ("destination_name", name),
                 ("automated", True), ("replace_existing", True), ("save", True)):
        task.set_editor_property(k, v)
    if options is not None:
        task.set_editor_property("options", options)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return [str(p) for p in task.get_editor_property("imported_object_paths")]


# --------------------------------------------------------------------------------------------- textures
def import_texture(d, name, png, kind, size):
    if not os.path.isfile(png):
        err(f"no texture file {png}")
        return None
    run_task(png, d, name)
    t = unreal.load_asset(f"{d}/{name}")
    if not isinstance(t, unreal.Texture2D):
        err(f"texture import failed: {name} is {t}")
        return None
    TC, TG = unreal.TextureCompressionSettings, unreal.TextureGroup
    if kind == "normal":
        props = {"compression_settings": TC.TC_NORMALMAP, "srgb": False, "flip_green_channel": True,
                 "lod_group": TG.TEXTUREGROUP_CHARACTER_NORMAL_MAP}   # Blender bakes OpenGL (+Y), Unreal wants DirectX
    elif kind == "mask":
        props = {"compression_settings": TC.TC_MASKS, "srgb": False, "lod_group": TG.TEXTUREGROUP_CHARACTER}
    else:
        props = {"compression_settings": TC.TC_DEFAULT, "srgb": True, "lod_group": TG.TEXTUREGROUP_CHARACTER}
    for k, v in props.items():
        t.set_editor_property(k, v)
    t.set_editor_property("max_texture_size", size)
    EAL.save_loaded_asset(t, only_if_is_dirty=False)
    log(f"texture {name}: {t.blueprint_get_size_x()} x {t.blueprint_get_size_y()} (at most {size} in the game), {kind}, "
        f"sRGB {t.get_editor_property('srgb')}")
    return t


# --------------------------------------------------------------------------------------------- materials
def material(d, name):
    path = f"{d}/{name}"
    if EAL.does_asset_exist(path):
        m = unreal.load_asset(path)
        MEL.delete_all_material_expressions(m)   # rebuilt in place: whatever uses it keeps its reference
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, d, unreal.Material,
                                                                   unreal.MaterialFactoryNew())
    m.set_editor_property("used_with_skeletal_mesh", True)
    if name.split("_")[1] in EYES:
        m.set_editor_property("used_with_morph_targets", True)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    return m


def sample(m, tex, sampler, y):
    s = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, -800, y)
    s.set_editor_property("texture", tex)
    s.set_editor_property("sampler_type", sampler)
    return s


def constant(m, value, y):
    c = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, y)
    c.set_editor_property("r", value)
    return c


def less_shine(m, name):
    MP = unreal.MaterialProperty
    if name in SPECULAR:
        c = MEL.get_material_property_input_node(m, MP.MP_SPECULAR)
        if c is None:
            c = constant(m, SPECULAR[name], 600)
            MEL.connect_material_property(c, "", MP.MP_SPECULAR)
        c.set_editor_property("r", SPECULAR[name])
        log(f"material {m.get_name()}: specular {SPECULAR[name]}")


def body_material(name, d, tex, called=None):
    MP = unreal.MaterialProperty
    called = called or f"M_{name}_v2"
    m = material(d, called)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    m.set_editor_property("two_sided", name in TWO_SIDED)
    base = sample(m, tex["BaseColor"], ST.SAMPLERTYPE_COLOR, -500)
    tint = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -800, -250)
    tint.set_editor_property("parameter_name", "Tint")
    tint.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    tinted = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, -400)
    MEL.connect_material_expressions(base, "RGB", tinted, "A")
    MEL.connect_material_expressions(tint, "", tinted, "B")
    emi = sample(m, tex["Emissive"], ST.SAMPLERTYPE_COLOR, 1000)
    k = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -800, 1250)
    k.set_editor_property("parameter_name", "EmissiveStrength")
    k.set_editor_property("default_value", EMISSIVE_STRENGTH)
    glow = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 1050)
    MEL.connect_material_expressions(emi, "RGB", glow, "A")
    MEL.connect_material_expressions(k, "", glow, "B")
    MEL.connect_material_property(tinted, "", MP.MP_BASE_COLOR)
    MEL.connect_material_property(sample(m, tex["Roughness"], ST.SAMPLERTYPE_MASKS, 0), "R", MP.MP_ROUGHNESS)
    MEL.connect_material_property(sample(m, tex["Metallic"], ST.SAMPLERTYPE_MASKS, 250), "R", MP.MP_METALLIC)
    MEL.connect_material_property(sample(m, tex["Normal"], ST.SAMPLERTYPE_NORMAL, 500), "RGB", MP.MP_NORMAL)
    MEL.connect_material_property(sample(m, tex["AO"], ST.SAMPLERTYPE_MASKS, 750), "R", MP.MP_AMBIENT_OCCLUSION)
    MEL.connect_material_property(glow, "", MP.MP_EMISSIVE_COLOR)
    less_shine(m, name)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    log(f"material {called}")
    return m


def head_materials(name, d, tex, hair=None):
    """Skin (light goes into it) and hair of a finished head, as {"Head": ..., "Hair": ...}. hair: the hair material's name."""
    MP = unreal.MaterialProperty
    m = material(d, f"M_{name}_Head")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_SUBSURFACE_PROFILE)   # the engine's skin
    m.set_editor_property("two_sided", False)
    for t, kind, out, prop, y in (("BaseColor", ST.SAMPLERTYPE_COLOR, "RGB", MP.MP_BASE_COLOR, -500),
                                  ("Roughness", ST.SAMPLERTYPE_MASKS, "R", MP.MP_ROUGHNESS, 0),
                                  ("Metallic", ST.SAMPLERTYPE_MASKS, "R", MP.MP_METALLIC, 250),
                                  ("Normal", ST.SAMPLERTYPE_NORMAL, "RGB", MP.MP_NORMAL, 500),
                                  ("Skin", ST.SAMPLERTYPE_MASKS, "R", MP.MP_OPACITY, 750)):
        node = sample(m, tex[f"Head_{t}"], kind, y)
        if t == "Skin":
            less = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -250, y)
            less.set_editor_property("const_b", SKIN_LIGHT)
            MEL.connect_material_expressions(node, out, less, "A")
            node, out = less, ""
        if not MEL.connect_material_property(node, out, prop):
            err(f"M_{name}_Head: {t} not connected")
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    log(f"material M_{name}_Head: skin")
    return {"Head": m, "Hair": hair_material(d, tex["Hair"], name, hair or f"M_{name}_Hair", *HEAD_HAIR)}


def hair_material(d, tex, name, called=None, rough=0.55, spec=0.25):
    MP = unreal.MaterialProperty
    called = called or f"M_{name}_HairEyes"
    m = material(d, called)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("opacity_mask_clip_value", 0.4)
    m.set_editor_property("two_sided", True)
    s = sample(m, tex, ST.SAMPLERTYPE_COLOR, 0)
    MEL.connect_material_property(s, "RGB", MP.MP_BASE_COLOR)
    MEL.connect_material_property(s, "A", MP.MP_OPACITY_MASK)
    MEL.connect_material_property(constant(m, rough, 250), "", MP.MP_ROUGHNESS)
    MEL.connect_material_property(constant(m, spec, 350), "", MP.MP_SPECULAR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    log(f"material {called}: masked, two-sided")
    return m


def mood_material(d):
    """Grifinik's visor and chest line: black, glowing in MoodColor."""
    MP = unreal.MaterialProperty
    m = material(d, "M_Grifinik_Mood")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    m.set_editor_property("two_sided", True)
    c = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -800, 0)
    c.set_editor_property("parameter_name", "MoodColor")
    c.set_editor_property("default_value", unreal.LinearColor(*MOOD_COLOR, 1.0))
    k = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -800, 250)
    k.set_editor_property("parameter_name", "MoodStrength")
    k.set_editor_property("default_value", MOOD_STRENGTH)
    glow = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 100)
    MEL.connect_material_expressions(c, "", glow, "A")
    MEL.connect_material_expressions(k, "", glow, "B")
    MEL.connect_material_property(glow, "", MP.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(constant(m, 0.02, 350), "", MP.MP_BASE_COLOR)
    MEL.connect_material_property(constant(m, 0.25, 450), "", MP.MP_ROUGHNESS)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    log("material M_Grifinik_Mood")
    return m


def squad_tints(d, parent):
    for who, rgb in SQUAD_TINTS.items():
        name = f"MI_Squad_{who}"
        path = f"{d}/{name}"
        mi = unreal.load_asset(path) if EAL.does_asset_exist(path) else \
            unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, d, unreal.MaterialInstanceConstant,
                                                                   unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, parent)
        MEL.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(*rgb, 1.0))
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi, only_if_is_dirty=False)
        got = MEL.get_material_instance_vector_parameter_value(mi, "Tint")
        if any(abs(g - w) > 0.01 for g, w in zip((got.r, got.g, got.b), rgb)):
            err(f"{name}: Tint is {got}, want {rgb}")
    log(f"squad materials: {', '.join('MI_Squad_' + n for n in SQUAD_TINTS)}")


# --------------------------------------------------------------------------------------------- meshes
def mesh_options(skel, phys, shapes=False):
    ui = unreal.FbxImportUI()
    for k, v in (("import_mesh", True), ("import_as_skeletal", True),
                 ("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH), ("skeleton", skel),
                 ("import_materials", False), ("import_textures", False), ("import_animations", False),
                 ("create_physics_asset", False), ("physics_asset", phys),
                 ("automated_import_should_detect_type", False)):
        ui.set_editor_property(k, v)
    sd = ui.get_editor_property("skeletal_mesh_import_data")
    for k, v in (("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS),
                 ("import_morph_targets", shapes), ("convert_scene", True), ("use_t0_as_ref_pose", False),
                 ("update_skeleton_reference_pose", False), ("import_meshes_in_bone_hierarchy", True)):
        try:
            sd.set_editor_property(k, v)
        except Exception as e:  # noqa: BLE001
            log(f"  (import option {k} not set: {e})")
    return ui


def import_mesh(name, d, fbx, manny, mats):
    if not os.path.isfile(fbx):
        err(f"no model file {fbx}")
        return None
    skel, phys = manny.get_editor_property("skeleton"), manny.get_editor_property("physics_asset")
    if name.split("_")[1] in EYES and EAL.does_asset_exist(f"{d}/{name}"):
        # (over an old mesh the classic importer goes by what that one was imported with: without this the shapes stay out)
        unreal.load_asset(f"{d}/{name}").get_editor_property("asset_import_data").set_editor_property("import_morph_targets", True)
    paths = run_task(fbx, d, name, mesh_options(skel, phys, name.split("_")[1] in EYES))
    sk = unreal.load_asset(f"{d}/{name}")
    if not isinstance(sk, unreal.SkeletalMesh):
        err(f"import failed: {name} is {sk} (imported {paths})")
        return None
    if phys and sk.get_editor_property("physics_asset") != phys:
        sk.set_editor_property("physics_asset", phys)
    # materials by slot name
    slots = []
    for i, s in enumerate(sk.get_editor_property("materials")):
        n = str(s.get_editor_property("material_slot_name"))
        m = mats.get(n)
        if m is None:
            err(f"{name}: slot {i} '{n}' has no material of that name")
        else:
            s.set_editor_property("material_interface", m)
        slots.append(s)
    sk.set_editor_property("materials", slots)
    # exact UVs (the default 16-bit ones are off by up to two texels of a 4K texture), then the levels of detail
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    try:
        bs = sub.get_lod_build_settings(sk, 0)
        bs.set_editor_property("use_full_precision_u_vs", True)
        sub.set_lod_build_settings(sk, 0, bs)
    except Exception as e:  # noqa: BLE001
        log(f"  ({name}: full precision UVs not set: {e})")
    try:
        if levels(name) != LODS:   # the levels must be there before they can get their numbers; the next call makes them with these
            sub.regenerate_lod(sk, levels(name), True, False)
            sk.lod_settings = face_steps()   # as an attribute: set_editor_property does not hand the numbers on to the mesh
            sk.lod_settings = None           # the mesh keeps the numbers, not the object, which is never saved
        if not sub.regenerate_lod(sk, levels(name), True, False):
            err(f"{name}: levels of detail not made")
    except Exception as e:  # noqa: BLE001
        err(f"{name}: levels of detail: {e}")
    EAL.save_loaded_asset(sk, only_if_is_dirty=False)
    check(sk, manny, sub)
    return sk


def bone_names(sk):
    mod = unreal.SkeletonModifier()   # read only: nothing is committed back
    mod.set_skeletal_mesh(sk)
    return [str(b) for b in mod.get_all_bone_names()]


def levels(mesh):
    """How many levels of detail: SKM_<Name>_v2 of a character in FACES and the heads of their own get fewer."""
    return len(FACE_LODS) if mesh.endswith("_Head") or mesh.split("_")[1] in FACES else LODS


def try_set(obj, prop, value):
    try:
        obj.set_editor_property(prop, value)
    except Exception as e:  # noqa: BLE001
        log(f"  ({prop} not set: {e})")


def face_steps():
    """FACE_LODS as Unreal's settings: how many triangles each level keeps and how small on the screen it starts."""
    groups = []
    for i, part in enumerate(FACE_LODS):
        r, size, g = unreal.SkeletalMeshOptimizationSettings(), unreal.PerPlatformFloat(), unreal.SkeletalMeshLODGroupSettings()
        r.set_editor_property("num_of_triangles_percentage", part)
        try_set(r, "remap_morph_targets", True)      # (the eyes go on moving in the next level)
        size.set_editor_property("default", 0.5 ** i)
        g.set_editor_property("reduction_settings", r)
        g.set_editor_property("screen_size", size)
        groups.append(g)
    steps = unreal.new_object(unreal.SkeletalMeshLODSettings)
    steps.set_editor_property("lod_groups", groups)
    return steps


def check(sk, manny, sub):
    name = sk.get_name()
    if sk.get_editor_property("skeleton") != manny.get_editor_property("skeleton"):
        err(f"{name}: not on the mannequin's skeleton")
    if not sk.get_editor_property("physics_asset"):
        err(f"{name}: no physics asset")
    try:
        have, want = bone_names(sk), bone_names(manny)
        if set(have) != set(want):
            miss, extra = [b for b in want if b not in have], [b for b in have if b not in want]
            err(f"{name}: bones differ from SKM_Manny_Simple: missing {miss[:10]}, extra {extra[:10]}")
    except Exception as e:  # noqa: BLE001
        err(f"{name}: bone check: {e}")
    b = sk.get_bounds()
    lo, hi = b.origin - b.box_extent, b.origin + b.box_extent
    top = (140.0, 175.0) if name.endswith("_FP") else TOP.get(name.split("_")[1], (175.0, 195.0))
    if name.endswith("_Head"):   # only a head: where the body's collar ends, small, and looking forward
        if not (172.0 < hi.z < 188.0 and 140.0 < lo.z < 152.0 and hi.x - lo.x < 30.0 and hi.y - lo.y < 35.0):
            err(f"{name}: not where the head belongs: x {lo.x:.0f}..{hi.x:.0f}, y {lo.y:.0f}..{hi.y:.0f}, "
                f"z {lo.z:.1f}..{hi.z:.1f}")
    elif not (top[0] < hi.z < top[1] and -5.0 < lo.z < 5.0):
        err(f"{name}: does not stand on z 0 at a person's height: z {lo.z:.1f} .. {hi.z:.1f}")
    if not name.endswith("_Head") and (not 90.0 < hi.x - lo.x < 160.0 or not 30.0 < hi.y - lo.y < 90.0):
        err(f"{name}: turned? x {lo.x:.0f}..{hi.x:.0f}, y {lo.y:.0f}..{hi.y:.0f} (arms along x, facing +y)")
    if name.split("_")[1] in EYES:
        try:
            have = {str(x) for x in sk.get_all_morph_target_names()}
        except Exception:  # noqa: BLE001
            have = {x.get_name() for x in sk.get_editor_property("morph_targets")}
        if not EYE_SHAPES <= have:
            err(f"{name}: shapes for the eyes are missing: {sorted(EYE_SHAPES - have)}")
    n = sub.get_lod_count(sk)
    verts = [sub.get_num_verts(sk, i) for i in range(n)]
    if n != levels(name) or any(b_ >= a for a, b_ in zip(verts, verts[1:])):
        err(f"{name}: {n} levels of detail with {verts} vertices, want {levels(name)}, each smaller")
    slots = [(str(s.get_editor_property("material_slot_name")), s.get_editor_property("material_interface").get_name()
              if s.get_editor_property("material_interface") else None) for s in sk.get_editor_property("materials")]
    log(f"{name}: x {lo.x:.0f}..{hi.x:.0f}, y {lo.y:.0f}..{hi.y:.0f}, z {lo.z:.1f}..{hi.z:.1f} cm; vertices per "
        f"level of detail {verts}; slots {slots}")


def note_player():
    """For the report: how the player's own body is set up (which mesh you see, which one casts the shadow)."""
    if not EAL.does_asset_exist(PLAYER_BP):
        return
    try:
        sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
        bfl = unreal.SubobjectDataBlueprintFunctionLibrary
        bp = unreal.load_asset(PLAYER_BP)
        seen = set()
        for h in sds.k2_gather_subobject_data_for_blueprint(bp):
            o = bfl.get_object(bfl.get_data(h))
            if not isinstance(o, unreal.SkeletalMeshComponent) or o.get_name() in seen:
                continue
            seen.add(o.get_name())
            p = {}
            for k in ("visible", "hidden_in_game", "owner_no_see", "only_owner_see", "cast_shadow", "cast_hidden_shadow",
                      "first_person_primitive_type", "relative_location", "relative_rotation", "attach_socket_name",
                      "anim_class", "skeletal_mesh_asset"):
                try:
                    v = o.get_editor_property(k)
                    p[k] = v.get_name() if hasattr(v, "get_name") else str(v)
                except Exception as e:  # noqa: BLE001
                    p[k] = f"? {e}"[:60]
            log(f"player: {o.get_name()}: {p}")
    except Exception as e:  # noqa: BLE001
        log(f"  (player's body not read: {e})")


def import_classic(name, d, src, manny, mats):
    """import_mesh with the classic FBX importer (its options are the FbxImportUI ones); switched back afterwards."""
    cvar = "Interchange.FeatureFlags.Import.FBX"
    was = unreal.SystemLibrary.get_console_variable_bool_value(cvar)
    unreal.SystemLibrary.execute_console_command(None, f"{cvar} 0")
    try:
        import_mesh(name, d, os.path.join(src, f"{name}.fbx"), manny, mats)
    finally:
        unreal.SystemLibrary.execute_console_command(None, f"{cvar} {1 if was else 0}")


def character(name, d, src, manny):
    """One character: textures, materials, the body and (for you) the headless copy."""
    if name in BODY_OF:
        mats = {**borrowed_body(name), **face_materials(name, d, src)}
        if None not in mats.values():
            import_classic(f"SKM_{name}_v2", d, src, manny, mats)
        return
    tex = {t: import_texture(d, f"T_{name}_{t}", os.path.join(src, f"{name}_{t}.png"), kind,
                             SIZES.get((name, t), size)) for t, kind, size in TEXTURES}
    if None in tex.values():
        return
    mats = {f"M_{name}_v2": body_material(name, d, tex)}
    if name in FACES:
        mats.update(face_materials(name, d, src))
        if None in mats.values():   # a texture is missing (reported above): better the old mesh than one without a face
            return
    elif name in HAIR:
        hair = import_texture(d, f"T_{name}_HairEyes", os.path.join(src, f"{name}_Hair_Eyes.png"), "colour", 2048)
        mats[f"M_{name}_HairEyes"] = hair_material(d, hair, name)
    if name == "Grifinik":
        mats["M_Grifinik_Mood"] = mood_material(d)
    if name == "Squad":
        squad_tints(d, mats["M_Squad_v2"])
    import_classic(f"SKM_{name}_v2", d, src, manny, mats)
    if name in FIRST_PERSON:
        import_classic(f"SKM_{name}_v2_FP", d, src, manny, mats)
    if name in HEADS:
        head(name, d, src, manny)
    for held, own, side, half, middle in HOLDS.get(name, ()):
        m = mats[f"M_{name}_v2"]
        if own:
            t = {k: import_texture(d, f"T_{own}_{k}", os.path.join(src, f"{own}_{k}.png"), kind, HELD_SIZE.get(k, 1024))
                 for k, kind, _ in TEXTURES}
            if None in t.values():
                continue
            m = body_material(own, d, t, called=f"M_{own}")
        import_held(held, d, src, m, side, half, middle)


def borrowed_body(name):
    """{slot: material} of a body that is another character's (BODY_OF): the squad's, tinted for this member."""
    who = BODY_OF[name]
    path = f"{PEOPLE_DIR}/{who}/MI_{who}_{name}"
    m = unreal.load_asset(path) if EAL.does_asset_exist(path) else None
    if m is None:
        err(f"{name}: no {path}; import {who} first")
    return {f"M_{who}_v2": m}


def face_hair(name):
    return f"M_{name}_HairEyes" if name in HAIR else f"M_{name}_Hair"   # the girl's keeps the name the levels use


def face_materials(name, d, src, textures=True):
    """{slot: material} of a new face inside the body's mesh (FACES): head and hair. textures False: they are there already."""
    slots = {f"M_{name}_Head": "Head", face_hair(name): "Hair"}
    if not textures:
        return {slot: unreal.load_asset(f"{d}/{slot}") for slot in slots}
    files = {t: (f"T_{name}_{t}", f"{name}_{t}.png") for t, _kind, _size in HEAD_TEXTURES}
    if name in HAIR:
        files["Hair"] = (f"T_{name}_HairEyes", f"{name}_Hair_Eyes.png")
    tex = {t: import_texture(d, files[t][0], os.path.join(src, files[t][1]), kind, size) for t, kind, size in HEAD_TEXTURES}
    if None in tex.values():
        return dict.fromkeys(slots)
    made = head_materials(name, d, tex, face_hair(name))
    return {slot: made[part] for slot, part in slots.items()}


def head(name, d, src, manny, textures=True):
    """A head of its own: in the game a second mesh component under the body's, with the body as its leader pose."""
    if textures:
        tex = {t: import_texture(d, f"T_{name}_{t}", os.path.join(src, f"{name}_{t}.png"), kind, size)
               for t, kind, size in HEAD_TEXTURES}
        if None in tex.values():
            return
        mats = head_materials(name, d, tex)
    else:
        mats = {slot: unreal.load_asset(f"{d}/M_{name}_{slot}") for slot in ("Head", "Hair")}
    import_classic(f"SKM_{name}_Head", d, src, manny, mats)


def import_held(name, d, src, material_, side, half, middle):
    """A thing for the hand. Grifinik's soldier: his sword, origin at the grip; where it goes in the hand is written in
    ArtSource/Anims/soldier_anims.json ("sword"). The enemies' rifle: same origin and direction as SM_Rifle_Faction."""
    fbx = os.path.join(src, f"{name}.fbx")
    if not os.path.isfile(fbx):
        err(f"no model file {fbx}")
        return
    ui = unreal.FbxImportUI()
    for k, v in (("import_mesh", True), ("import_as_skeletal", False),
                 ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH),
                 ("import_materials", False), ("import_textures", False), ("import_animations", False),
                 ("automated_import_should_detect_type", False)):
        ui.set_editor_property(k, v)
    sd = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("auto_generate_collision", False),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS),
                 ("convert_scene", True), ("force_front_x_axis", False), ("import_uniform_scale", 1.0),
                 ("build_nanite", False), ("generate_lightmap_u_vs", False)):
        sd.set_editor_property(k, v)
    cvar = "Interchange.FeatureFlags.Import.FBX"
    was = unreal.SystemLibrary.get_console_variable_bool_value(cvar)
    unreal.SystemLibrary.execute_console_command(None, f"{cvar} 0")
    try:
        run_task(fbx, d, name, ui)
    finally:
        unreal.SystemLibrary.execute_console_command(None, f"{cvar} {1 if was else 0}")
    sm = unreal.load_asset(f"{d}/{name}")
    if not isinstance(sm, unreal.StaticMesh):
        err(f"import failed: {name} is {sm}")
        return
    sm.set_material(0, material_)
    EAL.save_loaded_asset(sm, only_if_is_dirty=False)
    b = sm.get_bounds()
    log(f"{name}: middle {b.origin.x:.0f} {b.origin.y:.0f} {b.origin.z:.0f}, half size {b.box_extent.x:.0f} "
        f"{b.box_extent.y:.0f} {b.box_extent.z:.0f} cm")
    if not (half[0] < getattr(b.box_extent, side) < half[1] and middle[0] < getattr(b.origin, side) < middle[1]):
        err(f"{name}: not as long as it should be, or it points the wrong way (long side {side}, half its length "
            f"{half[0]:.0f}..{half[1]:.0f}, middle {middle[0]:.0f}..{middle[1]:.0f})")


def beast_options(skel=None):
    """skel None: the mesh, with a new skeleton. Otherwise: one animation on that skeleton."""
    ui = unreal.FbxImportUI()
    kind = unreal.FBXImportType.FBXIT_ANIMATION if skel else unreal.FBXImportType.FBXIT_SKELETAL_MESH
    for k, v in (("automated_import_should_detect_type", False), ("mesh_type_to_import", kind),
                 ("import_as_skeletal", True), ("import_mesh", skel is None), ("import_animations", skel is not None),
                 ("skeleton", skel), ("import_materials", False), ("import_textures", False),
                 ("create_physics_asset", False)):
        ui.set_editor_property(k, v)
    data = ui.get_editor_property("anim_sequence_import_data" if skel else "skeletal_mesh_import_data")
    more = (("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME),
            ("import_bone_tracks", True), ("import_custom_attribute", False), ("convert_scene", True)) if skel else \
        (("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS), ("import_morph_targets", False),
         ("convert_scene", True), ("use_t0_as_ref_pose", False), ("import_meshes_in_bone_hierarchy", True))
    for k, v in more:
        try:
            data.set_editor_property(k, v)
        except Exception as e:  # noqa: BLE001
            log(f"  (import option {k} not set: {e})")
    return ui


def beast(name):
    """A monster: textures, material, the mesh with its own skeleton, the animations of anims.json if there are any."""
    d, src, mesh = f"/Game/Characters/{name}", os.path.join(PROJ, "ArtSource", name), f"SKM_{name}"
    ensure_dir(d)
    tex = {t: import_texture(d, f"T_{name}_{t}", os.path.join(src, f"{name}_{t}.png"), kind, size)
           for t, kind, size in TEXTURES}
    if None in tex.values():
        return
    m = body_material(name, d, tex, called=f"M_{name}")
    cvar = "Interchange.FeatureFlags.Import.FBX"   # the classic importer, like import_classic
    was = unreal.SystemLibrary.get_console_variable_bool_value(cvar)
    unreal.SystemLibrary.execute_console_command(None, f"{cvar} 0")
    try:
        old = unreal.load_asset(f"{d}/{mesh}") if EAL.does_asset_exist(f"{d}/{mesh}") else None
        ui = beast_options()
        if old:   # again over the old one: keep its skeleton (the animations hang on it)
            ui.set_editor_property("skeleton", old.get_editor_property("skeleton"))
        run_task(os.path.join(src, f"{mesh}.fbx"), d, mesh, ui)
        sk = unreal.load_asset(f"{d}/{mesh}")
        if not isinstance(sk, unreal.SkeletalMesh):
            err(f"import failed: {mesh} is {sk}")
            return
        slots = list(sk.get_editor_property("materials"))
        for s in slots:
            s.set_editor_property("material_interface", m)
        sk.set_editor_property("materials", slots)
        sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
        try:
            if not sub.regenerate_lod(sk, LODS, True, False):
                err(f"{mesh}: levels of detail not made")
        except Exception as e:  # noqa: BLE001
            err(f"{mesh}: levels of detail: {e}")
        EAL.save_loaded_asset(sk, only_if_is_dirty=False)
        skel = sk.get_editor_property("skeleton")
        EAL.save_loaded_asset(skel, only_if_is_dirty=False)
        b = sk.get_bounds()
        lo, hi = b.origin - b.box_extent, b.origin + b.box_extent
        log(f"{mesh}: x {lo.x:.0f}..{hi.x:.0f}, y {lo.y:.0f}..{hi.y:.0f}, z {lo.z:.1f}..{hi.z:.1f} cm; "
            f"{len(bone_names(sk))} bones; {len(slots)} slot(s)")
        for side, size, (least, most) in zip(("long (y)", "wide (x)", "high (z)"),
                                             (hi.y - lo.y, hi.x - lo.x, hi.z), BEASTS[name]):
            if not least < size < most:
                err(f"{mesh}: wrong size, or turned: {size:.0f} cm {side}, want {least:.0f} to {most:.0f}")
        listed = os.path.join(src, "anims.json")
        anims = []
        if os.path.isfile(listed):
            with open(listed, encoding="utf-8") as f:
                anims = json.load(f)["animations"]
        else:
            log(f"{mesh}: no animations yet")
        for a in anims:
            clip = a["file"].rsplit(".", 1)[0]
            run_task(os.path.join(src, a["file"]), d, clip, beast_options(skel))
            seq = unreal.load_asset(f"{d}/{clip}")
            if not isinstance(seq, unreal.AnimSequence):
                err(f"import failed: {clip} is {seq}")
                continue
            if seq.get_editor_property("skeleton") != skel:
                err(f"{clip}: on another skeleton")
            if abs(seq.get_play_length() - a["seconds"]) > 0.1:
                err(f"{clip}: {seq.get_play_length():.2f} s long, want {a['seconds']:.2f}")
            EAL.save_loaded_asset(seq, only_if_is_dirty=False)
            log(f"{clip}: {seq.get_play_length():.2f} s")
    finally:
        unreal.SystemLibrary.execute_console_command(None, f"{cvar} {1 if was else 0}")


# the cut: bundles of muscle with pale skin between them, a bone in the middle. rgb: the flesh, a: how brightly each place glows
# (the cut faces' UV: 60 cm = 1, the middle of the cut is 0.5; ArtSource/TentacleMonster/scripts/school/mesh2.py)
CUT_CODE = """float2 p = (UV - 0.5) * 60, w = p + 0.7 * sin(p.yx * 0.9 + 1.3) + 0.3 * sin(p.yx * 2.3) + 0.12 * sin(p.yx * 6.1), q = w / 2.3, c = floor(q);
float f1 = 9, f2 = 9, id = 0;
for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++)
{
  float2 g = c + float2(x, y);
  float2 h = frac(sin(float2(dot(g, float2(127.1, 311.7)), dot(g, float2(269.5, 183.3)))) * 43758.5453);
  float d = length(g + 0.15 + 0.7 * h - q);
  if (d < f1) { f2 = f1; f1 = d; id = h.x; } else if (d < f2) f2 = d;
}
float skin = (1 - smoothstep(0.0, 0.08, f2 - f1)) * (0.45 + 0.55 * sin(w.x * 1.1) * sin(w.y * 1.3)), r = length(p + 0.25 * sin(p.yx * 1.3));
float fibre = 0.5 + 0.28 * sin(w.x * 11 + 3 * id) * sin(w.y * 10) + 0.22 * sin(w.x * 23 + w.y * 7) * sin(w.y * 21 - w.x * 5);
float bone = 1 - smoothstep(2.0, 2.3, r), marrow = 1 - smoothstep(1.0, 1.5, r);
float3 flesh = lerp(float3(0.085, 0.007, 0.011), float3(0.19, 0.017, 0.021), id * 0.45 + 0.55 * fibre) * (0.6 + 0.5 * fibre);
flesh = lerp(flesh, float3(0.2, 0.085, 0.065), saturate(skin) * 0.4) * (0.66 + 0.34 * sin(p.x * 0.31 + 2 * sin(p.y * 0.23)) * sin(p.y * 0.27 + 1.5 * sin(p.x * 0.19)));
flesh = lerp(lerp(flesh, float3(0.42, 0.36, 0.27), bone), float3(0.12, 0.02, 0.02), marrow);
return float4(flesh, (0.06 + 0.5 * id * fibre + 1.1 * saturate(skin)) * (1 - 0.75 * bone));"""


def cut_material(d):
    """What you see inside the monster when it is cut: dark, wet flesh (light seams between the bundles made it look like stone). `Heat` lets the cut glow (GrifinikRescue.cpp)."""
    m = material(d, "M_TentacleMonster_Cut")
    inside = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -1100, 0)
    uv = unreal.CustomInput()
    uv.set_editor_property("input_name", "UV")
    for k, v in (("code", CUT_CODE), ("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4), ("description", "Inside the monster"), ("inputs", [uv])):
        inside.set_editor_property(k, v)
    MEL.connect_material_expressions(MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -1300, 0), "", inside, "UV")
    masks = {}
    for part, y in (("rgb", 0), ("a", 150)):
        masks[part] = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -800, y)
        for channel in "rgba":
            masks[part].set_editor_property(channel, channel in part)
        MEL.connect_material_expressions(inside, "", masks[part], "")
    glow = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -700, 300)
    glow.set_editor_property("constant", unreal.LinearColor(3.0, 0.84, 0.15, 1.0))
    heat = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 450)
    heat.set_editor_property("parameter_name", "Heat")
    heat.set_editor_property("default_value", 0.0)
    each = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -550, 350)
    MEL.connect_material_expressions(masks["a"], "", each, "A")
    MEL.connect_material_expressions(heat, "", each, "B")
    hot = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 350)
    MEL.connect_material_expressions(glow, "", hot, "A")
    MEL.connect_material_expressions(each, "", hot, "B")
    MEL.connect_material_property(masks["rgb"], "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(hot, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(constant(m, 0.2, 550), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


def inside_out(d, skin):
    """The monster's skin for its pieces: seen from the inside too, where a piece is not closed."""
    name = "MI_TentacleMonster_Pieces"
    mi = (unreal.load_asset(f"{d}/{name}") if EAL.does_asset_exist(f"{d}/{name}") else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, d, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()))
    mi.set_editor_property("parent", skin)
    how = mi.get_editor_property("base_property_overrides")
    how.set_editor_property("override_two_sided", True)
    how.set_editor_property("two_sided", True)
    mi.set_editor_property("base_property_overrides", how)
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi, only_if_is_dirty=False)
    return mi


def school():
    """For the scene in the school: the monster with the seams of the first two cuts (on its own skeleton, so its animations
    fit), and its pieces, which have a skeleton and an animation of their own. After the phase TentacleMonster."""
    d, src = "/Game/Characters/TentacleMonster", os.path.join(PROJ, "ArtSource", "TentacleMonster", "school")
    whole = unreal.load_asset(f"{d}/SKM_TentacleMonster")
    skin = unreal.load_asset(f"{d}/M_TentacleMonster")
    if not whole or not skin:
        err("school: first import TentacleMonster")
        return
    cut, both = cut_material(d), inside_out(d, skin)
    cvar = "Interchange.FeatureFlags.Import.FBX"
    was = unreal.SystemLibrary.get_console_variable_bool_value(cvar)
    unreal.SystemLibrary.execute_console_command(None, f"{cvar} 0")
    try:
        for mesh, slots in SCHOOL.items():
            own = mesh.endswith("_Pieces")
            old = unreal.load_asset(f"{d}/{mesh}") if EAL.does_asset_exist(f"{d}/{mesh}") else None
            skel = (old.get_editor_property("skeleton") if old else None) if own else whole.get_editor_property("skeleton")
            ui = beast_options()
            if skel:
                ui.set_editor_property("skeleton", skel)
            run_task(os.path.join(src, f"{mesh}.fbx"), d, mesh, ui)
            sk = unreal.load_asset(f"{d}/{mesh}")
            if not isinstance(sk, unreal.SkeletalMesh):
                err(f"import failed: {mesh} is {sk}")
                continue
            if not own and sk.get_editor_property("skeleton") != skel:
                err(f"{mesh}: not on the monster's skeleton")
            have = list(sk.get_editor_property("materials"))
            names = [str(s.get_editor_property("material_slot_name")) for s in have]
            if sorted(names) != sorted(slots):
                err(f"{mesh}: slots {names}, want {slots} (the scene shows and hides them by name)")
            for s, n in zip(have, names):
                s.set_editor_property("material_interface", cut if n.startswith(("Cut", "Line")) else both if own else skin)
            sk.set_editor_property("materials", have)     # (no levels of detail: it is only ever seen from close by)
            EAL.save_loaded_asset(sk, only_if_is_dirty=False)
            skel = sk.get_editor_property("skeleton")
            EAL.save_loaded_asset(skel, only_if_is_dirty=False)
            b = sk.get_bounds()
            log(f"{mesh}: {2 * b.box_extent.x:.0f} x {2 * b.box_extent.y:.0f} x {2 * b.box_extent.z:.0f} cm, {len(bone_names(sk))} bones, slots {names}")
            if own:
                clip = mesh.replace("SKM_", "A_")
                run_task(os.path.join(src, f"{clip}.fbx"), d, clip, beast_options(skel))
                seq = unreal.load_asset(f"{d}/{clip}")
                if not isinstance(seq, unreal.AnimSequence):
                    err(f"import failed: {clip} is {seq}")
                    continue
                if seq.get_editor_property("skeleton") != skel:
                    err(f"{clip}: on another skeleton")
                EAL.save_loaded_asset(seq, only_if_is_dirty=False)
                log(f"{clip}: {seq.get_play_length():.2f} s")
    finally:
        unreal.SystemLibrary.execute_console_command(None, f"{cvar} {1 if was else 0}")


def texture_sizes(name, d):
    """The largest size each texture has in the game (also for textures imported earlier)."""
    for t, _kind, size in TEXTURES:
        size = SIZES.get((name, t), size)
        path = f"{d}/T_{name}_{t}"
        tex = unreal.load_asset(path) if EAL.does_asset_exist(path) else None
        if tex and tex.get_editor_property("max_texture_size") != size:
            tex.set_editor_property("max_texture_size", size)
            EAL.save_loaded_asset(tex, only_if_is_dirty=False)
            log(f"T_{name}_{t}: at most {size} in the game")


def main():
    manny = unreal.load_asset(MANNY)
    ensure_dir(PEOPLE_DIR)
    for name in NAMES:
        d, src = f"{PEOPLE_DIR}/{name}", os.path.join(PROJ, "ArtSource", name, "v2")
        if not os.path.isdir(src):
            err(f"{name}: no folder {src}")
            continue
        ensure_dir(d)
        try:
            if PHASE == "all" or name in PHASE.split(","):
                character(name, d, src, manny)
            elif {"meshes", f"mesh_{name}", f"body_{name}"} & set(PHASE.split(",")) or ("fp" in PHASE.split(",") and name in FIRST_PERSON):
                # the textures and materials are there already
                mats = borrowed_body(name) if name in BODY_OF else \
                    {m: unreal.load_asset(f"{d}/{m}") for m in
                     [f"M_{name}_v2"] + ([f"M_{name}_HairEyes"] if name in HAIR else []) +
                     (["M_Grifinik_Mood"] if name == "Grifinik" else [])}
                if name in FACES:
                    mats.update(face_materials(name, d, src, textures=False))
                if None in mats.values():    # (better the old mesh than one without a face or clothes)
                    err(f"{name}: not imported, {[m for m, v in mats.items() if v is None]} missing: run the phase {name} first")
                    continue
                body = mats.get(f"M_{name}_v2")
                if body and body.get_editor_property("two_sided") != (name in TWO_SIDED):
                    body.set_editor_property("two_sided", name in TWO_SIDED)
                    MEL.recompile_material(body)
                    EAL.save_loaded_asset(body, only_if_is_dirty=False)
                    log(f"material M_{name}_v2: two-sided {name in TWO_SIDED}")
                if {"meshes", f"mesh_{name}", f"body_{name}"} & set(PHASE.split(",")):
                    import_classic(f"SKM_{name}_v2", d, src, manny, mats)
                    if name in HEADS and {"meshes", f"mesh_{name}"} & set(PHASE.split(",")):
                        head(name, d, src, manny, textures=False)
                if name in FIRST_PERSON:
                    import_classic(f"SKM_{name}_v2_FP", d, src, manny, mats)
            if "cloth" in PHASE.split(",") and name in SPECULAR:
                m = unreal.load_asset(f"{d}/M_{name}_v2")
                less_shine(m, name)
                MEL.recompile_material(m)
                EAL.save_loaded_asset(m, only_if_is_dirty=False)
            for t, kind, size in TEXTURES:
                if f"T_{name}_{t}" in PHASE.split(","):
                    import_texture(d, f"T_{name}_{t}", os.path.join(src, f"{name}_{t}.png"), kind,
                                   SIZES.get((name, t), size))
            if f"T_{name}_HairEyes" in PHASE.split(","):
                import_texture(d, f"T_{name}_HairEyes", os.path.join(src, f"{name}_Hair_Eyes.png"), "colour",
                               4096 if name in FACES else 2048)
            if f"head_{name}" in PHASE.split(",") and name in HEADS:
                head(name, d, src, manny)
            texture_sizes(name, d)
        except Exception as e:  # noqa: BLE001
            err(f"{name}: {e!r}\n{traceback.format_exc()}")
        EAL.save_directory(d, only_if_is_dirty=True, recursive=True)
    for name in BEASTS:
        if PHASE == "all" or name in PHASE.split(","):
            try:
                beast(name)
            except Exception as e:  # noqa: BLE001
                err(f"{name}: {e!r}\n{traceback.format_exc()}")
            EAL.save_directory(f"/Game/Characters/{name}", only_if_is_dirty=True, recursive=True)
    if PHASE == "all" or "School" in PHASE.split(","):
        try:
            school()
        except Exception as e:  # noqa: BLE001
            err(f"school: {e!r}\n{traceback.format_exc()}")
    note_player()
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("ERRORS (%d)\n%s\n\nNOTES\n%s\n" % (len(ERRORS), "\n".join(ERRORS), "\n".join(NOTES)))
    log(f"import_characters finished, errors: {len(ERRORS)}, see {REPORT}")


main()
