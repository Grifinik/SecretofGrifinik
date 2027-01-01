"""Automatic play test for the main menu (the map, L_MainMenu), the pause menu and Settings.

Starts Play-In-Editor in its own big window (1920 x 1080 asked) and plays the menu like a person would (keys W/S/A/D,
Enter, Esc, P and mouse clicks on the menu), checking every step. It writes PASS/FAIL lines to
Saved/test_menu_report.txt and screenshots to Saved/Screenshots/Menu.

What it plays:
  1. a first start (no save): no Continue, nothing on the map but fog. Settings: changes some, they are saved.
     New Game: the camera dives to the facility, the fog clears, the card says "Night shift", the mission opens.
     In the mission: the pause menu (P), its Settings, Resume, then "Back to the map": the map opens right above
     the facility and pulls back to the overview, now with Continue.
  2. Continue from "Subject G's room": Esc while the card is up goes back to the menu; the second time the
     mission opens locked in the girl's room.
  3. Continue from "The staff lobby": the mission opens with your phone ringing.
  4. after the end of Mission 1: the map opens on the facility and shows the helicopter's flight out to the
     offshore platform, the fog clears there, the card names Mission 2's start. The map stays there until you choose
     Continue or Main menu (Esc); the key that skips the flight chooses nothing. Continue opens Mission 2 (and its
     pause menu's Back to the map works); Continue from Mission 2's armory checkpoint; after the end of Mission 2
     the flight to the abandoned city, then the camera dives down into the teaser there (the squad jumps out of the
     helicopter, an explosion, rifles up, cut to black, TO BE CONTINUED) and it comes back to the map with
     "You flew out with your new squad... / To be continued"; Continue plays the teaser again (left through the
     pause menu's Back to the map).
  5. New Game with a save: "Start over?" (Cancel, then Esc during the dive keeps the save), then a real new game.
  6. Quit ends the game.
Everywhere it checks that places you have not been to have no marker, no name and stay under the fog.

Your own Progress.sav, Settings.sav and Breakout.sav are put aside first and brought back at the end.
Leave the PC alone while it runs (about 18 minutes): the game window takes the keyboard and the mouse, so a key
press or a click goes into the game and spoils the test.

Run:  .\\Scripts\\run_build.ps1 test_menu -WithRHI -TimeoutSec 2050
"""

import math
import os
import re
import sys
import time
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import watchman  # noqa: E402    (he looks at everybody while this test runs)

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, ".."))
REPORT = os.path.join(PROJECT, "Saved", "test_menu_report.txt")
SHOTS = os.path.join(PROJECT, "Saved", "Screenshots", "Menu")
SAVES = os.path.join(PROJECT, "Saved", "SaveGames")
MENU_MAP = "/Game/Menu/Maps/L_MainMenu"
WIDTH, HEIGHT = 1920, 1080
TIMEOUT = 1900         # seconds (real time) for the whole test
STEP_TIMEOUT = 120     # seconds (real time) a "wait until" step may keep waiting
POLL = 0.1

KEEP_EDITOR_OPEN = True   # tells run_build.ps1 not to quit; we quit when the test is done

LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
GS = unreal.GameplayStatics
TL = unreal.GrifinikTestLibrary
PL = unreal.GrifinikProgressLibrary
SL = unreal.GrifinikSettingsLibrary

AGAIN = "again"
results = []
state = {"run": 1, "shots": []}


def check(name, ok, detail=""):
    tag = f"[run {state['run']}] " if state["run"] > 1 else ""
    results.append(("PASS" if ok else "FAIL", tag + name, str(detail)))
    (unreal.log if ok else unreal.log_warning)(f"[MenuTest] {'PASS' if ok else 'FAIL'} {tag}{name} {detail}")


# ---------------------------------------------------------------------------
# Looking at the game
# ---------------------------------------------------------------------------

def world():
    return UES.get_game_world()


def level():
    w = world()
    return str(GS.get_current_level_name(w, True)) if w else ""


def flow():
    return str(TL.get_menu_flow(world()))


def purpose():
    return str(TL.get_menu_purpose(world()))


def page():
    return str(TL.get_menu_page(world()))


def entries():
    return [str(x) for x in TL.get_menu_entries(world())]


def selected():
    return int(TL.get_menu_selected(world()))


def value(label):
    return str(TL.get_menu_value(world(), label))


def texts():
    return [str(x) for x in TL.get_menu_texts(world())]


def card():
    return [str(x) for x in TL.get_menu_card(world())]


def markers():
    return [str(x) for x in TL.get_map_markers(world())]


def key(name):
    return TL.menu_press_key(world(), name)


def click(label):
    return TL.menu_click(world(), label)


def place(loc="facility"):
    # (Python leaves out the true/false result of these calls: it gives the values, or None)
    pos, ground, _height = TL.get_location_info(world(), loc)[-3:]
    return pos, ground


def fog(loc="facility"):
    return float(TL.get_fog_density(world(), place(loc)[0]))


def cam_distance(loc="facility"):
    cam_loc, _rot, fov = TL.get_menu_camera(world())[-3:]
    ground = place(loc)[1]
    return ((cam_loc.x - ground.x) ** 2 + (cam_loc.y - ground.y) ** 2 + (cam_loc.z - ground.z) ** 2) ** 0.5, fov


def progress():
    r = PL.get_progress_summary(world())
    if r is None:
        return {"has": False, "mission": "", "cp": "", "title": "", "loc": "", "visited": [], "done": False}
    mission, cp, title, loc, visited, done = r[-6:]
    return {"has": str(mission) not in ("", "None"), "mission": str(mission), "cp": str(cp), "title": str(title), "loc": str(loc),
            "visited": [str(v) for v in visited], "done": bool(done)}


def settings():
    q, wm, res, vs, sens, inv, vol = SL.get_grifinik_settings(world())
    return {"quality": q, "window": wm, "res": (res.x, res.y), "vsync": bool(vs), "sens": round(sens, 2),
            "invert": bool(inv), "volume": round(vol, 2)}


def applied():
    sens, inv, vol, scal = SL.get_applied_settings(world())
    return {"sens": round(sens, 2), "invert": bool(inv), "volume": round(vol, 2), "quality": scal}


def blur():
    """(motion blur in the settings, what the engine draws with)"""
    return tuple(bool(x) for x in SL.get_motion_blur(world()))


def actor(label):
    for a in GS.get_all_actors_of_class(world(), unreal.Actor):
        if a.get_actor_label() == label:
            return a
    return None


def director():
    return actor("StoryDirector")


def player():
    return GS.get_player_pawn(world(), 0)


def dist2d(a, b):
    return ((a.x - b.x) ** 2 + (a.y - b.y) ** 2) ** 0.5


def shot(name):
    os.makedirs(SHOTS, exist_ok=True)
    path = os.path.join(SHOTS, name + ".png")
    if os.path.exists(path):
        os.remove(path)
    TL.request_ui_screenshot(path)
    state["shots"].append(path)
    unreal.log(f"[MenuTest] screenshot {path}")


def since(name):
    """Seconds since mark(name) (a very long time if it was never marked)."""
    return time.time() - state.get(name, 0.0)


def mark(name):
    state[name] = time.time()


COUNTERS = re.compile(r"\d+\s*(/|of)\s*\d+|locked|\?\?\?|\bmissions?\b|\bchapters?\b|\bleft\b(?! in the helicopter)",
                      re.IGNORECASE)


def check_nothing_unvisited(where, visited):
    """No marker, no name, no hint for a place you have not been to: it stays under the fog."""
    all_text = " | ".join(texts())
    ms = markers()
    for loc in [str(x) for x in TL.get_all_location_ids()]:
        name = str(TL.get_location_name(loc))
        if loc in visited:
            continue
        check(f"{where}: no marker for a place you have not been to ({name})", loc not in ms, ms)
        check(f"{where}: its name is nowhere on screen ({name})", name.upper() not in all_text.upper(), all_text)
        check(f"{where}: it is under the fog ({name})", fog(loc) > 0.85, round(fog(loc), 3))
    for loc in ms:
        check(f"{where}: every marker is a place you have been to ({loc})", loc in visited, visited)
    check(f"{where}: no counters, locked places or mission lists", not COUNTERS.search(all_text), all_text)


# ---------------------------------------------------------------------------
# Starting and stopping Play
# ---------------------------------------------------------------------------

def s_start_pie():
    if LES.is_in_play_in_editor():
        return AGAIN
    ok = TL.start_play_in_new_window(WIDTH, HEIGHT)
    if not ok:
        return AGAIN
    mark("pie_start")


def s_wait_menu():
    """Waits until the map menu is up and waiting (the intro is over)."""
    if not (LES.is_in_play_in_editor() and world() is not None and level() == "L_MainMenu" and flow() == "Overview"):
        return AGAIN


def s_end_pie():
    if LES.is_in_play_in_editor():
        LES.editor_request_end_play()


def s_wait_no_pie():
    if LES.is_in_play_in_editor():
        return AGAIN


def restart(run):
    def s_restart_mark():
        state["run"] = run
    return [(0.0, s_end_pie), (0.5, s_wait_no_pie), (1.0, s_start_pie), (1.0, s_wait_menu), (0.0, s_restart_mark)]


def wait_flow(f, then=None):
    def fn():
        if flow() != f:
            return AGAIN
        return then() if then else None
    fn.__name__ = f"s_wait_{f.lower()}"
    return fn


def check_controls(where):
    """The menu keeps the keyboard and the mouse for itself; a level opened from it must get them back."""
    pc = GS.get_player_controller(world(), 0)
    check(f"{where}: the keyboard and the mouse are the game's again, no mouse pointer",
          not TL.is_game_input_ignored(world()) and not pc.get_editor_property("show_mouse_cursor"),
          (TL.is_game_input_ignored(world()), pc.get_editor_property("show_mouse_cursor")))


def with_controls(where, extra):
    """The step extra; when it is through, the check of the controls (0.5 s after the level opened, at the earliest)."""
    def fn():
        if state.get("controls_of") != where:
            state["controls_of"] = where
            mark("level_open")
        if since("level_open") < 0.5:
            return AGAIN
        if extra and extra() is AGAIN:
            return AGAIN
        check_controls(where)
        state.pop("controls_of", None)
    return fn


def s_walk():
    """Holds W like a person would (through the game window) and looks whether you walk."""
    if "walk_from" not in state:
        if since("mission") < 2.0:
            return AGAIN
        state["walk_from"] = player().get_actor_location()
        TL.hold_game_key(world(), "W", True)
        mark("walk")
        return AGAIN
    if since("walk") < 1.5:
        return AGAIN
    TL.hold_game_key(world(), "W", False)
    d = dist2d(player().get_actor_location(), state.pop("walk_from"))
    check("New Game: holding W walks", d > 50, f"{d:.0f} cm in 1.5 s")


def wait_mission(extra=None):
    """Waits until the mission level is open and its story director has started."""
    def fn():
        if not (level() == "L_Breakout" and director() is not None and player() is not None):
            return AGAIN
        if extra:
            return extra()
    fn.__name__ = "s_wait_mission"
    return fn


# ---------------------------------------------------------------------------
# Run 1: a first start
# ---------------------------------------------------------------------------

def s_faded():
    # the fade from black takes 1.4 s; the first frames after Play starts can be slow, so give it a moment
    if TL.get_menu_fade(world()) >= 0.02 and since("menu_up") < 3.0:
        return AGAIN
    check("the screen has faded in from black", TL.get_menu_fade(world()) < 0.02, TL.get_menu_fade(world()))


def s_fresh_menu():
    mark("menu_up")
    # Unreal makes the window as big as asked, but never bigger than the free part of the screen (on a 1920 x 1080
    # screen at 125 % that is about 1530 x 780). The menu scales with the window, so the layout is the same.
    vp = TL.get_viewport_size(world())
    check("the game window is big (1920 x 1080 asked, at most the free part of the screen)",
          vp.x >= 1200 and vp.y >= 640, (vp.x, vp.y))
    check("the menu opens on the map (L_MainMenu is the start map)", level() == "L_MainMenu", level())
    check("first start: no Continue, only New Game, Settings and Quit", entries() == ["NEW GAME", "SETTINGS", "QUIT"],
          entries())
    t = texts()
    check("the title is on the left", "THE SECRET OF" in t and "GRIFINIK" in t, t)
    check("the small 'early build' note is there", "early build" in t, t)
    check("first start: no progress saved", not progress()["has"], progress())
    check("first start: no markers on the map at all", markers() == [], markers())
    d, fov = cam_distance()
    check("the camera looks at the whole map from high above", d > 20000 and abs(fov - 50) < 1, (round(d), fov))
    check_nothing_unvisited("first start", [])
    s = settings()
    state["orig_settings"] = s
    check("settings start at the defaults (sensitivity 1.0, not inverted, volume 100%)",
          (s["sens"], s["invert"], s["volume"]) == (1.0, False, 1.0), s)


def s_shot_first():
    shot("01_first_start")


def s_keys():
    seq = []
    for k in ("S", "S", "S", "W", "Down", "Up", "W"):
        key(k)
        seq.append(selected())
    check("W / S and the arrow keys move the highlight, wrapping around", seq == [1, 2, 0, 2, 0, 2, 1], seq)
    TL.menu_hover(world(), "QUIT")
    a = selected()
    TL.menu_hover(world(), "NEW GAME")
    b = selected()
    check("the mouse highlights what it is over", (a, b) == (2, 0), (a, b))
    TL.menu_hover(world(), "SETTINGS")


def s_open_settings():
    key("Enter")
    check("Enter on Settings opens the settings page", page() == "Settings", page())
    check("Settings has all the options", entries() == ["Graphics quality", "Window mode", "Resolution", "VSync", "Motion blur",
                                                        "Mouse sensitivity", "Invert mouse Y", "Master volume", "BACK"],
          entries())
    check("graphics quality shows a level", value("Graphics quality") in ("Low", "Medium", "High", "Epic"),
          value("Graphics quality"))
    check("window mode shows a mode", value("Window mode") in ("Fullscreen", "Borderless", "Windowed"), value("Window mode"))
    check("resolution shows a size", re.fullmatch(r"\d+ x \d+", value("Resolution")) is not None, value("Resolution"))
    check("the sliders show their values", value("Mouse sensitivity") == "1.0" and value("Master volume") == "100%",
          (value("Mouse sensitivity"), value("Master volume")))


def s_change_settings():
    s0 = state["orig_settings"]
    names = ["Low", "Medium", "High", "Epic"]
    TL.menu_hover(world(), "Graphics quality")
    key("D")
    q = (s0["quality"] + 1) % 4
    check("D changes the graphics quality, and the game uses it at once",
          value("Graphics quality") == names[q] and applied()["quality"] == q, (value("Graphics quality"), applied()))
    key("A")   # and back (the screenshots should show the quality you play with)
    check("A changes it back", value("Graphics quality") == names[s0["quality"]] and applied()["quality"] == s0["quality"],
          (value("Graphics quality"), applied()))
    state["new_quality"] = s0["quality"]
    TL.menu_hover(world(), "VSync")
    key("Enter")
    check("motion blur is on at first", value("Motion blur") == "On" and blur() == (True, True), (value("Motion blur"), blur()))
    TL.menu_hover(world(), "Motion blur")
    key("Enter")
    check("Enter switches motion blur off, and the game uses it at once", value("Motion blur") == "Off" and blur() == (False, False),
          (value("Motion blur"), blur()))
    TL.menu_hover(world(), "Graphics quality")
    seen = []
    for _ in range(4):      # (once round, back to the quality it was)
        key("D")
        seen.append((value("Graphics quality"), blur()[1]))
    check("...and it stays off with every graphics quality", len(seen) == 4 and not any(b for _n, b in seen), seen)
    TL.menu_hover(world(), "Mouse sensitivity")
    for _ in range(3):
        key("D")
    TL.menu_hover(world(), "Invert mouse Y")
    key("Right")
    TL.menu_hover(world(), "Master volume")
    for _ in range(4):
        key("A")
    check("Enter switches VSync", value("VSync") == ("Off" if s0["vsync"] else "On"), value("VSync"))
    check("D moves the mouse sensitivity slider up (1.0 -> 1.3)", value("Mouse sensitivity") == "1.3",
          value("Mouse sensitivity"))
    check("invert mouse Y switches on", value("Invert mouse Y") == "On", value("Invert mouse Y"))
    check("A moves the volume slider down (100% -> 80%)", value("Master volume") == "80%", value("Master volume"))


def s_settings_applied():
    a = applied()
    check("the new settings are used right away (look sensitivity, invert, volume, graphics quality)",
          (a["sens"], a["invert"], a["volume"], a["quality"]) == (1.3, True, 0.8, state["new_quality"]), a)
    check("the settings are saved (Saved/SaveGames/Settings.sav)", os.path.exists(os.path.join(SAVES, "Settings.sav")))


def s_shot_settings():
    shot("04_settings")


def s_settings_back():
    key("Escape")
    check("Esc goes back from Settings to the menu, on Settings", page() == "Main" and selected() == 1,
          (page(), selected()))


def s_new_game_fresh():
    ok = click("NEW GAME")
    check("first start: New Game starts right away (nothing to lose, no question)", ok and flow() == "FlyIn" and
          purpose() == "NewGame", (ok, flow(), purpose()))
    check("the menu slides away", not TL.is_menu_panel_shown(world()))
    mark("flight")


def s_mid_flight():
    if since("flight") < 1.3:
        return AGAIN
    d, fov = cam_distance()
    check("mid-flight the camera is on its way down (closer, narrower view)", 5500 < d < 26000 and 42 < fov < 50,
          (round(d), round(fov, 1)))
    shot("02_mid_flight")


def s_newgame_hold():
    c = card()
    check("New Game: the card says THE FACILITY / Night shift / THE BREAKOUT",
          c == ["THE FACILITY", "Night shift", "THE BREAKOUT"], c)
    check("New Game: the facility gets its marker as you arrive", markers() == ["facility"], markers())
    d, fov = cam_distance()
    check("the camera has come down close above the facility", d < 6500 and abs(fov - 42) < 1, (round(d), fov))
    t = " ".join(texts())
    check("the card says how to go on or back", "ENTER" in t and "ESC" in t, t)
    mark("hold")


def s_newgame_fog():
    if since("hold") < 1.2:
        return AGAIN
    check("New Game: the fog has cleared around the facility", fog() < 0.2, round(fog(), 3))
    shot("03_arrival_new_game")


def s_mission1():
    p = progress()
    if p["cp"] != "night_shift":
        return AGAIN
    check("New Game opens the mission from the very start (the night shift)",
          p["has"] and p["mission"] == "breakout" and not p["done"] and int(director().get_editor_property("DebugStart")) == 0,
          p)
    check("the start request was used up (opening the mission again starts normally)", PL.get_requested_start(world()) == 0)
    a = applied()
    check("in the mission the settings are used too (sensitivity 1.3, inverted, volume 80%)",
          (a["sens"], a["invert"], a["volume"]) == (1.3, True, 0.8), a)
    mods = []
    for path in ("/Game/Input/Actions/IA_Look", "/Game/Input/Actions/IA_MouseLook"):
        ia = unreal.load_asset(path)
        mods.append(any(isinstance(m, unreal.GrifinikLookModifier) for m in ia.get_editor_property("modifiers")))
    check("the look actions use the settings (GrifinikLookModifier on IA_Look and IA_MouseLook)", all(mods), mods)
    mark("mission")


def s_pause_open():
    if since("mission") < 3.0:
        return AGAIN
    if not TL.is_pause_menu_open(world()):
        if since("p_pressed") > 0.8:
            TL.simulate_game_key(world(), "P")
            mark("p_pressed")
        return AGAIN
    check("P opens the pause menu and pauses the game", TL.is_game_paused(world()), TL.is_game_paused(world()))
    check("the pause menu has Resume, Settings, Back to the map and Quit",
          entries() == ["RESUME", "SETTINGS", "BACK TO THE MAP", "QUIT"], entries())
    check("its title says PAUSED", "PAUSED" in texts(), texts())


def s_shot_pause():
    shot("05_pause")


def s_pause_settings():
    click("SETTINGS")
    ok = page() == "Settings"
    vals = (value("Mouse sensitivity"), value("Invert mouse Y"), value("Master volume"), value("Motion blur"))
    check("Settings in the pause menu show the saved settings", ok and vals == ("1.3", "On", "80%", "Off"), (page(), vals))
    check("in the mission there is no motion blur either", blur() == (False, False), blur())
    TL.menu_hover(world(), "Motion blur")
    key("D")
    on = blur()
    key("A")
    check("...and the pause menu switches it on and off", on == (True, True) and blur() == (False, False), (on, blur()))
    key("Escape")
    check("Esc goes back to the pause menu", page() == "Main" and TL.is_pause_menu_open(world()), page())


def s_pause_resume():
    key("P")
    if TL.is_pause_menu_open(world()) or TL.is_game_paused(world()):
        return AGAIN
    check("P again resumes the game", True)
    state.pop("p_pressed", None)


def s_pause_again():
    if not TL.is_pause_menu_open(world()):
        if since("p_pressed") > 0.8:
            TL.simulate_game_key(world(), "P")
            mark("p_pressed")
        return AGAIN
    if not click("BACK TO THE MAP"):
        return AGAIN   # the pause menu is still sliding in
    q = " ".join(texts())
    check("Back to the map asks first", page() == "Confirm" and "Go back to the map?" in q and
          entries() == ["BACK TO THE MAP", "CANCEL"] and selected() == 1, (page(), q, entries(), selected()))
    key("Enter")
    check("Cancel (the default) keeps you in the pause menu", page() == "Main" and TL.is_pause_menu_open(world()), page())
    click("BACK TO THE MAP")
    click("BACK TO THE MAP")
    mark("leave")


def s_back_on_map():
    if not (level() == "L_MainMenu" and flow() == "ReturnIntro"):
        return AGAIN
    d, fov = cam_distance()
    check("Back to the map: the map opens right above the facility", d < 7000, round(d))
    c = card()
    check("... with the card of where you are", c == ["THE FACILITY", "Night shift", "THE BREAKOUT"], c)
    mark("return")


def s_shot_return():
    shot("08_back_to_the_map")


def s_pulled_back():
    if flow() != "Overview":
        return AGAIN
    d, fov = cam_distance()
    check("... then the camera pulls back to the whole map", d > 20000, round(d))
    e = entries()
    t = texts()
    check("now the menu has Continue first", e[:1] == ["CONTINUE"] and selected() == 0, e)
    check("Continue says where you are: The Facility · Night shift", "The Facility  ·  Night shift" in t, t)
    check("the facility has its marker, and the fog is gone around it", markers() == ["facility"] and fog() < 0.2,
          (markers(), round(fog(), 3)))
    mark("overview")


def s_label():
    if since("overview") < 1.2:
        return AGAIN
    check("the facility's name is shown on the map", "THE FACILITY" in texts(), texts())
    check_nothing_unvisited("after the first visit", ["facility"])
    shot("06_menu_with_progress")


# ---------------------------------------------------------------------------
# Run 2 and 3: Continue from later checkpoints
# ---------------------------------------------------------------------------

def s_fake_girls_room():
    PL.reach_checkpoint(world(), "breakout", "girls_room")
    check("(test) the progress is set to Subject G's room", progress()["cp"] == "girls_room", progress())


def s_settings_kept():
    s = settings()
    check("the settings are still there after a restart (read from Settings.sav)",
          (s["sens"], s["invert"], s["volume"], s["quality"]) == (1.3, True, 0.8, state["new_quality"]), s)
    check("...motion blur too: still off", blur() == (False, False), blur())


def s_continue_menu_room():
    t = texts()
    check("Continue says: The Facility · Subject G's room", entries()[:1] == ["CONTINUE"] and
          "The Facility  ·  Subject G's room" in t, t)
    key("Enter")
    check("Enter on Continue starts the flight", flow() == "FlyIn" and purpose() == "Continue", (flow(), purpose()))


def s_continue_hold_room():
    c = card()
    check("Continue: the card says THE FACILITY / Subject G's room / THE BREAKOUT",
          c == ["THE FACILITY", "Subject G's room", "THE BREAKOUT"], c)
    mark("hold")


def s_shot_card():
    shot("03_arrival_card")


def s_esc_back():
    key("Escape")
    check("Esc while the card is up flies back instead", flow() == "FlyBack", flow())


def s_back_in_menu():
    if flow() != "Overview":
        return AGAIN
    check("... to the menu, no mission opened", level() == "L_MainMenu" and TL.is_menu_panel_shown(world()) and
          entries()[:1] == ["CONTINUE"], (level(), entries()))
    key("Enter")


def s_skip_card():
    TL.menu_click_screen(world())   # a click skips the card
    check("a click while the card is up goes on at once", flow() == "FadeOut", flow())


def room_ready():
    d = director()
    if not d.get_editor_property("bInRoom"):
        return AGAIN
    p = player().get_actor_location()
    check("Continue from Subject G's room: you are locked in the girl's room",
          dist2d(p, unreal.Vector(2300, 430, 0)) < 150, p)
    check("the progress still says Subject G's room", progress()["cp"] == "girls_room", progress())


def s_fake_after_chase():
    PL.reach_checkpoint(world(), "breakout", "after_chase")
    check("(test) the progress is set to the staff lobby", progress()["cp"] == "after_chase", progress())


def s_continue_menu_lobby():
    t = texts()
    check("Continue says: The Facility · The staff lobby", "The Facility  ·  The staff lobby" in t, t)
    key("Enter")


def s_skip_space():
    key("SpaceBar")
    check("Space while the card is up goes on at once", flow() == "FadeOut", flow())


def lobby_ready():
    d = director()
    if not d.get_editor_property("bPhoneAwaiting"):
        return AGAIN
    lobby = actor("LobbySpot")
    p = player().get_actor_location()
    check("Continue from the staff lobby: you are in the lobby and your phone is ringing",
          lobby is not None and dist2d(p, lobby.get_actor_location()) < 250, p)


# ---------------------------------------------------------------------------
# Run 4: after the end of the mission
# ---------------------------------------------------------------------------

def s_fake_m1_complete():
    PL.mark_mission_complete(world(), "breakout")
    p = progress()
    check("(test) Mission 1 marked complete: Continue now means Mission 2 from its start",
          p["mission"] == "offshore" and p["cp"] == "arrival" and not p["done"], p)


def restart_reveal(run):
    """Like restart(), but the map opens with the flight to a new place (it doesn't wait for the menu)."""
    def s_restart_mark():
        state["run"] = run
        mark("reveal")

    def s_wait_reveal():
        if not (LES.is_in_play_in_editor() and world() is not None and level() == "L_MainMenu" and flow() == "Reveal"):
            return AGAIN
    return [(0.0, s_end_pie), (0.5, s_wait_no_pie), (1.0, s_start_pie), (0.0, s_wait_reveal), (0.0, s_restart_mark)]


def s_reveal1_start():
    check("after Mission 1 the map opens with the flight from the facility to the new place",
          str(TL.get_menu_reveal(world())) == "facility>offshore", TL.get_menu_reveal(world()))
    c = card()
    check("...it starts above the facility with the line the mission ended on",
          c[:2] == ["THE FACILITY", "You left in the helicopter..."], c)
    check("...no menu yet", not TL.is_menu_panel_shown(world()))
    check("...the new place is still under the fog", fog("offshore") > 0.85 and "offshore" not in markers(),
          (round(fog("offshore"), 3), markers()))
    check_nothing_unvisited("before the flight", ["facility"])


def s_reveal1_route():
    if since("reveal") < 4.0:
        return AGAIN
    check("a dotted line runs from the facility out over the sea", TL.is_route_visible(world()) and
          TL.get_route_progress(world()) > 0.2, TL.get_route_progress(world()))
    shot("09_flight_to_the_platform")


def s_reveal1_card():
    c = card()
    if c[:1] != ["THE OFFSHORE PLATFORM"]:
        return AGAIN
    check("the fog clears over the new place, the card: THE OFFSHORE PLATFORM / The helipad / THE ASSIGNMENT",
          c == ["THE OFFSHORE PLATFORM", "The helipad", "THE ASSIGNMENT"], c)
    shot("10_offshore_card")


def s_reveal1_cleared():
    if fog("offshore") > 0.3:
        return AGAIN
    check("...the fog over the platform is gone", True, round(fog("offshore"), 3))
    check_nothing_unvisited("during the flight", ["facility", "offshore"])


M2_CARD = ["THE OFFSHORE PLATFORM", "The helipad", "THE ASSIGNMENT"]


def s_stay():
    if flow() != "Stay":
        return AGAIN
    state["n_stay"] = 0
    check("then the map stays: two choices under the card, Continue and Main menu",
          page() == "Map" and entries() == ["CONTINUE", "MAIN MENU"] and selected() == 0, (page(), entries(), selected()))
    check("the flight is shown only once (the save forgets it)", PL.get_pending_reveal(world()) is None,
          PL.get_pending_reveal(world()))
    mark("stay")


def s_stay_shot():
    shot("10b_the_map_stays")


def s_stay_lasts():
    if since("stay") < 21.0:
        state["n_stay"] += flow() != "Stay"
        return AGAIN
    d, _fov = cam_distance("offshore")
    check("20 seconds later it is still there: close above the platform, with its card",
          state["n_stay"] == 0 and flow() == "Stay" and d < 7000 and card() == M2_CARD, (flow(), round(d), card()))
    check("...and the dotted line from the facility", TL.is_route_visible(world()))
    check_nothing_unvisited("while the map stays", ["facility", "offshore"])
    seq = []
    for k in ("S", "S", "Down", "W"):
        key(k)
        seq.append(selected())
    TL.menu_hover(world(), "MAIN MENU")
    seq.append(selected())
    check("...W / S, the arrows and the mouse choose", seq == [1, 0, 1, 0, 1], seq)
    key("Escape")
    check("Esc goes to the main menu: the camera pulls back", flow() == "FlyBack", flow())


def s_reveal1_done():
    if flow() != "Overview":
        return AGAIN
    t = texts()
    check("then the menu comes back with Continue first", entries()[:1] == ["CONTINUE"] and selected() == 0, entries())
    check("Continue says: The Offshore Platform · The helipad", "The Offshore Platform  ·  The helipad" in t, t)
    check("...and the whole menu with the game's title", entries() == ["CONTINUE", "NEW GAME", "SETTINGS", "QUIT"] and "GRIFINIK" in t,
          (entries(), t))
    check("the platform has its marker now", "offshore" in markers(), markers())
    check_nothing_unvisited("after the flight", ["facility", "offshore"])


def s_continue_m2():
    key("Enter")
    check("Continue starts the flight to the platform", flow() == "FlyIn" and purpose() == "Continue", (flow(), purpose()))


def s_m2_card():
    c = card()
    check("the card: THE OFFSHORE PLATFORM / The helipad / THE ASSIGNMENT",
          c == ["THE OFFSHORE PLATFORM", "The helipad", "THE ASSIGNMENT"], c)
    TL.menu_click_screen(world())


def offshore_director():
    return actor("OffshoreDirector")


def wait_offshore(extra=None):
    def fn():
        if not (level() == "L_Offshore" and offshore_director() is not None and player() is not None and
                offshore_director().get_editor_property("bReady")):
            return AGAIN
        if extra:
            return extra()
    fn.__name__ = "s_wait_offshore"
    return fn


def s_m2_started():
    d = offshore_director()
    check("Continue opens Mission 2 at its start: you fly in to the platform", d.get_editor_property("bLanding") and
          d.get_editor_property("Stage") == 0, (d.get_editor_property("bLanding"), d.get_editor_property("Stage")))
    mark("mission")
    state.pop("p_pressed", None)


def s_m2_pause():
    if since("mission") < 3.0:
        return AGAIN
    if not TL.is_pause_menu_open(world()):
        if since("p_pressed") > 0.8:
            TL.simulate_game_key(world(), "P")
            mark("p_pressed")
        return AGAIN
    check("Mission 2: P opens the pause menu", entries() == ["RESUME", "SETTINGS", "BACK TO THE MAP", "QUIT"], entries())
    if not click("BACK TO THE MAP"):
        return AGAIN
    click("BACK TO THE MAP")


def s_m2_back_on_map():
    if not (level() == "L_MainMenu" and flow() == "ReturnIntro"):
        return AGAIN
    d, _fov = cam_distance("offshore")
    check("Mission 2: Back to the map opens the map right above the platform", d < 7000, round(d))
    c = card()
    check("... with the card of where you are", c == ["THE OFFSHORE PLATFORM", "The helipad", "THE ASSIGNMENT"], c)


def s_m1_again():
    PL.mark_mission_complete(world(), "breakout")
    check("(test) Mission 1 marked complete once more", progress()["cp"] == "arrival", progress())


def s_skip_reveal():
    if since("reveal") < 1.2:
        return AGAIN
    check("(the flight is still on its way)", flow() == "Reveal", flow())
    key("Enter")
    key("Enter")            # (an impatient second press)
    check("Enter skips the flight: the map stays, and nothing is chosen", flow() == "Stay" and page() == "Map", (flow(), page()))
    mark("stay")


def s_skipped_stays():
    if since("stay") < 3.0:
        return AGAIN
    d, _fov = cam_distance("offshore")
    check("...three seconds later still: above the platform, its card, both choices",
          flow() == "Stay" and d < 7000 and card() == M2_CARD and entries() == ["CONTINUE", "MAIN MENU"], (flow(), round(d), card(), entries()))
    check("...the fog is gone and the dotted line is there too", fog("offshore") < 0.3 and TL.is_route_visible(world()), round(fog("offshore"), 3))
    check("a click on Main menu goes to the main menu", click("MAIN MENU") and flow() == "FlyBack", flow())


def s_stay_continue():
    if flow() != "Stay" or since("stay") < 2.0:
        if flow() == "Reveal" and since("reveal") > 1.2:
            key("Escape")
            mark("stay")
        return AGAIN
    key("Enter")
    check("Enter on Continue starts Mission 2 right from there", flow() == "FadeOut" and purpose() == "Continue", (flow(), purpose()))


def s_fake_m2_armory():
    PL.reach_checkpoint(world(), "offshore", "armory")
    check("(test) the progress is set to Mission 2's armory", progress()["cp"] == "armory", progress())


def s_continue_armory():
    t = texts()
    check("Continue says: The Offshore Platform · The armory", "The Offshore Platform  ·  The armory" in t, t)
    key("Enter")


def s_skip_armory_card():
    key("SpaceBar")


def s_m2_armory_ready():
    d = offshore_director()
    if d.get_editor_property("Stage") < 6:
        return AGAIN
    p = player().get_actor_location()
    check("Continue from the armory: you are at the armory door, it is open",
          dist2d(p, unreal.Vector(480, 60, 0)) < 250 and p.z < -500, p)


def s_fake_m2_complete():
    PL.mark_mission_complete(world(), "offshore")
    p = progress()
    check("(test) Mission 2 marked complete", p["done"] and p["loc"] == "city", p)


def s_reveal2_start():
    check("after Mission 2 the map shows the flight from the platform to the next place",
          str(TL.get_menu_reveal(world())) == "offshore>city", TL.get_menu_reveal(world()))
    check("...the city is still under the fog", fog("city") > 0.85 and "city" not in markers(),
          (round(fog("city"), 3), markers()))


CITY_CARD = ["THE ABANDONED CITY", "Flying out with your squad", "THE ASSIGNMENT"]
TBC_CARD = ["THE ABANDONED CITY", "You flew out with your new squad...", "TO BE CONTINUED"]
TEASER_SQUAD = ("Kade", "Mira", "Bronn", "Teo", "Ash", "Lukas")


def s_reveal2_card():
    c = card()
    if c[:1] != ["THE ABANDONED CITY"]:
        return AGAIN
    check("the card: THE ABANDONED CITY / Flying out with your squad / THE ASSIGNMENT (no 'To be continued' yet)",
          c == CITY_CARD, c)
    shot("11_city_card")
    key("Enter")


def s_dive():
    check("then the camera dives down into the city (it doesn't pull back to the menu)",
          flow() == "FlyIn" and purpose() == "Epilogue", (flow(), purpose()))
    check("...the card stays up", card() == CITY_CARD, card())


# ---- the teaser level

def teaser():
    return actor("CityTeaser")


def tprop(name):
    return teaser().get_editor_property(name)


def gtime():
    return float(GS.get_time_seconds(world()))


def teaser_t():
    return gtime() - float(tprop("T0"))


def teaser_squad():
    return [actor(f"Squad_{n}") for n in TEASER_SQUAD]


def slung(m):
    return [a for a in m.get_attached_actors() if a.get_actor_label().startswith(m.get_actor_label() + "_")]


def on_back(m):
    """Where the rifle sits: how far behind the soldier's middle, how high above it, and how long it is (cm)."""
    r = [a for a in slung(m) if a.get_actor_label().endswith("_Rifle")]
    if not r:
        return None
    d = r[0].get_actor_location() - m.get_actor_location()
    f = m.get_actor_forward_vector()
    box = r[0].static_mesh_component.get_editor_property("static_mesh").get_bounding_box()   # (a cube or the real rifle)
    return (round(-(d.x * f.x + d.y * f.y)), round(d.z), round(r[0].get_actor_scale3d().x * (box.max.x - box.min.x)))


def rifles_on_backs(ms):
    """True when every rifle is a rifle (half a metre to a metre long) across the soldier's back at shoulder height."""
    b = [on_back(m) for m in ms]
    return all(x is not None and 8 <= x[0] <= 60 and 10 <= x[1] <= 90 and 50 <= x[2] <= 100 for x in b), b


def comp(a, name):
    for c in a.get_components_by_class(unreal.SceneComponent):
        if c.get_name() == name:
            return c
    return None


def gun(a):
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        if c.get_name().startswith("Gun"):
            return c
    return None


def hidden(a):
    for n in ("hidden", "bHidden"):
        try:
            return bool(a.get_editor_property(n))
        except Exception:
            pass
    return False


def yaw_to(a, loc):
    here = a.get_actor_location()
    want = math.degrees(math.atan2(loc.y - here.y, loc.x - here.x))
    return abs((want - a.get_actor_rotation().yaw + 180.0) % 360.0 - 180.0)


def said(text):
    return any(text.lower() in x.lower() for x in state.get("subs", []))


def watch_teaser():
    """Every frame in the teaser: what the subtitles and the big text say."""
    if level() != "L_CityTeaser":
        return
    h = GS.get_player_controller(world(), 0).get_hud()
    sub = str(h.get_editor_property("SubtitleText"))
    subs = state.setdefault("subs", [])
    if sub and (not subs or subs[-1] != sub):
        subs.append(sub)
    big = str(h.get_editor_property("BigText"))
    if big:
        state.setdefault("bigs", set()).add(big)


def wait_teaser(extra=None):
    def fn():
        if not (level() == "L_CityTeaser" and teaser() is not None and player() is not None and tprop("bReady")):
            return AGAIN
        return extra() if extra else None
    fn.__name__ = "s_wait_teaser"
    return fn


def s_teaser_start():
    p = progress()
    check("the dive opens a short teaser at the edge of the abandoned city (its own small level)",
          level() == "L_CityTeaser", level())
    check("...the progress stays as it was (Mission 2 done, you are at the city)",
          p["done"] and p["mission"] == "offshore" and p["loc"] == "city", p)
    check("...you can look around but not walk", bool(player().get_editor_property("bFrozen")))
    heli = actor("Heli")
    sq = teaser_squad()
    check("the helicopter has landed (on the ground, rotors still turning)",
          heli is not None and heli.get_actor_location().z < 30 and float(heli.get_editor_property("RotorSpeed")) > 100,
          heli.get_actor_location() if heli else None)
    check("your squad of six is still inside it", all(m is not None for m in sq) and
          all(dist2d(m.get_actor_location(), heli.get_actor_location()) < 300 for m in sq),
          [round(dist2d(m.get_actor_location(), heli.get_actor_location())) for m in sq if m])
    check("...each with a rifle slung on the back", [len(slung(m)) for m in sq] == [2] * 6 and rifles_on_backs(sq)[0],
          ([len(slung(m)) for m in sq], rifles_on_backs(sq)[1]))


def s_teaser_out():
    if teaser_t() < 8.6:   # (Mira's line comes at about 7.9 s)
        return AGAIN
    h = actor("Heli").get_actor_location()
    sq = teaser_squad()
    ds = [round(dist2d(m.get_actor_location(), h)) for m in sq]
    check("Kade: 'Out, out!' - the squad jumps out and spreads out in front of you", said("Out, out") and
          all(d > 300 for d in ds), ds)
    far = [round((a.get_actor_location() - m.get_actor_location()).length()) for m in sq for a in slung(m)]
    check("...their rifles came along on their backs", far and max(far) < 130 and rifles_on_backs(sq)[0],
          (max(far) if far else far, rifles_on_backs(sq)[1]))
    check("Bronn and Mira: nobody has lived here for years, no birds", said("nobody's lived here") and said("No birds"))
    shot("12_teaser_squad_out")


def s_teaser_boom():
    if not tprop("bBoom") or gtime() - float(tprop("BoomAt")) < 1.0:
        return AGAIN
    d = teaser()
    fire = comp(d, "Fire1")
    check("far up the street something explodes: a fireball", fire is not None and fire.get_world_scale().x > 5.0,
          fire.get_world_scale().x if fire else None)
    fl = comp(d, "FireLight")
    check("...with a flash of orange light", float(fl.get_editor_property("intensity")) > 500000.0,
          round(float(fl.get_editor_property("intensity"))))
    blast = actor("Teaser_Blast").get_actor_location()
    yaws = [round(yaw_to(m, blast)) for m in teaser_squad()]
    check("...the squad turns toward it", all(y < 30 for y in yaws), yaws)
    check("...and a sound for it (S_Explosion; the test runs without sound)",
          unreal.load_asset("/Game/Breakout/Audio/S_Explosion") is not None)
    shot("13_teaser_explosion")


def s_teaser_smoke():
    if gtime() - float(tprop("BoomAt")) < 4.5:
        return AGAIN
    top = comp(teaser(), f"Smoke{9}")
    check("a column of smoke climbs into the sky", top.get_editor_property("relative_location").z > 2000 and top.get_world_scale().x > 5,
          (round(top.get_editor_property("relative_location").z), round(top.get_world_scale().x, 1)))
    check("'Far up the street a fireball rolls into the sky'", said("fireball rolls into the sky"))


def s_teaser_raise():
    sq = teaser_squad()
    if not all(int(m.get_editor_property("AnimSet")) == 1 for m in sq):
        return AGAIN
    check("Teo: 'That was no gas line.'", said("no gas line"))
    check("the squad raises their rifles: in their hands now, the slung ones are gone",
          all(gun(m).is_visible() for m in sq) and all(hidden(a) for m in sq for a in slung(m)))
    thr = actor("Teaser_Threat").get_actor_location()
    yaws = [round(yaw_to(m, thr)) for m in sq]
    check("...aiming at the same spot up the street, in the dust", all(y < 20 for y in yaws), yaws)


def s_teaser_eyes():
    if not tprop("bEyes"):
        return AGAIN
    check("Kade: 'Contact. Stay behind me, doc.'", said("Contact. Stay behind me, doc."))
    pcm = GS.get_player_camera_manager(world(), 0)
    cl, cr = pcm.get_camera_location(), pcm.get_camera_rotation()
    thr = actor("Teaser_Threat").get_actor_location()
    want = math.degrees(math.atan2(thr.y - cl.y, thr.x - cl.x))
    ang = abs((want - cr.yaw + 180.0) % 360.0 - 180.0)
    check("your view turns toward it by itself", ang < 12, round(ang, 1))
    d = comp(teaser(), "DustRoot")
    puff = comp(teaser(), "Dust0")
    check("a wall of dust has rolled down the street", puff.get_world_scale().x > 2.0 and
          d.get_world_location().x > 1500, round(puff.get_world_scale().x, 1))


def s_teaser_eyes_shot():
    check("for a moment two red points glow in the dust", comp(teaser(), "EyeL").is_visible())
    shot("14_teaser_contact")


def s_teaser_cut():
    if not tprop("bCut"):
        return AGAIN
    mark("cut")
    check("Ash: '...Movement. Twelve o'clock.'", said("Movement. Twelve o'clock"))
    t = teaser_t()
    check("then it cuts to black, about 20-30 seconds in", 20.0 < t < 30.0, round(t, 1))


def s_teaser_tbc():
    if "TO BE CONTINUED" not in state.get("bigs", set()):
        return AGAIN
    check("TO BE CONTINUED", True)
    shot("15_teaser_to_be_continued")


def s_teaser_back():
    if not (level() == "L_MainMenu" and flow() == "ReturnIntro"):
        return AGAIN
    d, _fov = cam_distance("city")
    check("then back to the map, right above the city", d < 7000, round(d))
    check("...with the card: THE ABANDONED CITY / You flew out with your new squad... / TO BE CONTINUED",
          card() == TBC_CARD, card())
    mark("tbc_map")


def s_teaser_back_shot():
    if since("tbc_map") < 1.5:   # (the map fades in from black first)
        return AGAIN
    shot("07_to_be_continued")


def s_after_teaser():
    t = texts()
    check("then the menu, Continue first", entries()[:1] == ["CONTINUE"] and selected() == 0, (entries(), selected()))
    check("Continue says: The Abandoned City · Flying out with your squad",
          "The Abandoned City  ·  Flying out with your squad" in t, t)
    check("the progress is the same as before the teaser", progress()["done"] and progress()["loc"] == "city", progress())
    check_nothing_unvisited("after the teaser", ["facility", "offshore", "city"])


def s_epilogue_start():
    key("Enter")
    check("Continue (the story so far is over) flies down to the city again", flow() == "FlyIn" and purpose() == "Epilogue",
          (flow(), purpose()))


def s_epilogue_hold():
    c = card()
    check("the card: THE ABANDONED CITY / Flying out with your squad / THE ASSIGNMENT", c == CITY_CARD, c)
    check("no second dotted line (the flight was shown when the map opened)", not TL.is_route_visible(world()))
    key("Enter")


def s_teaser_again():
    state["subs"] = []
    sq = teaser_squad()
    h = actor("Heli").get_actor_location()
    check("...and plays the teaser again from the start", not tprop("bBoom") and
          all(dist2d(m.get_actor_location(), h) < 300 for m in sq))
    mark("teaser2")
    state.pop("p_pressed", None)


def s_teaser_pause():
    if since("teaser2") < 3.0:
        return AGAIN
    if not TL.is_pause_menu_open(world()):
        if since("p_pressed") > 0.8:
            TL.simulate_game_key(world(), "P")
            mark("p_pressed")
        return AGAIN
    if not state.get("teaser_pause_seen"):
        state["teaser_pause_seen"] = True
        check("in the teaser too, P opens the pause menu", entries() == ["RESUME", "SETTINGS", "BACK TO THE MAP", "QUIT"],
              entries())
    if not click("BACK TO THE MAP"):
        return AGAIN
    click("BACK TO THE MAP")   # (it asks first: Go back to the map?)


def s_teaser_back2():
    if not (level() == "L_MainMenu" and flow() == "ReturnIntro"):
        return AGAIN
    check("Back to the map leaves the teaser: the card says TO BE CONTINUED", card() == TBC_CARD, card())
    check("...the progress is still the same", progress()["done"] and progress()["loc"] == "city", progress())


# ---------------------------------------------------------------------------
# Run 4 (go on): New Game when there is a save
# ---------------------------------------------------------------------------

def s_newgame_confirm():
    click("NEW GAME")
    q = texts()
    check("New Game asks first: Start over? Your progress will be lost.",
          page() == "Confirm" and "Start over?\nYour progress will be lost." in q and
          entries() == ["START OVER", "CANCEL"] and selected() == 1, (page(), q, entries()))
    key("Enter")
    check("Cancel (the default) goes back, the save is kept", page() == "Main" and progress()["done"], page())


def s_newgame_start_over():
    click("NEW GAME")
    click("START OVER")
    check("Start over starts the New Game flight", flow() == "FlyIn" and purpose() == "NewGame", (flow(), purpose()))


def s_newgame_hold2():
    c = card()
    check("the card says Night shift", c == ["THE FACILITY", "Night shift", "THE BREAKOUT"], c)
    key("Escape")


def s_newgame_changed_mind():
    if flow() != "Overview":
        return AGAIN
    check("Esc during a New Game flight keeps your save and your map",
          progress()["has"] and progress()["done"] and sorted(markers()) == ["city", "facility", "offshore"] and
          entries()[:1] == ["CONTINUE"],
          (progress(), markers(), entries()))
    mark("overview")


def s_newgame_for_real():
    if since("overview") < 1.0:
        return AGAIN
    click("NEW GAME")
    click("START OVER")


def s_newgame_skip():
    key("Enter")


def newgame_ready():
    p = progress()
    if p["cp"] != "night_shift":
        return AGAIN
    check("New Game for real: the old save is gone, the mission starts from the beginning",
          p["has"] and not p["done"] and p["cp"] == "night_shift", p)
    # put the graphics settings back as they were (Settings.sav itself is put back after the test)
    s0 = state["orig_settings"]
    SL.set_grifinik_settings(world(), s0["quality"], s0["vsync"], 1.0, False, 1.0)


def s_quit():
    ok = click("QUIT")
    check("Quit is clickable", ok)
    mark("quit")


def s_quit_done():
    if LES.is_in_play_in_editor() and since("quit") < 10:
        return AGAIN
    check("Quit ends the game", not LES.is_in_play_in_editor())


def s_check_shots():
    if since("last") < 2.0:
        return AGAIN
    for p in state["shots"]:
        check(f"screenshot saved: {os.path.basename(p)}", os.path.exists(p), p)


def s_mark_last():
    mark("last")


RUN1 = [
    (0.5, s_fresh_menu), (0.0, s_faded), (0.8, s_shot_first), (0.2, s_keys), (0.3, s_open_settings), (0.4, s_change_settings),
    (0.3, s_settings_applied), (0.6, s_shot_settings), (0.4, s_settings_back), (0.8, s_new_game_fresh),
    (0.0, s_mid_flight), (0.0, wait_flow("Hold", s_newgame_hold)), (0.0, s_newgame_fog),
    (0.0, wait_mission(with_controls("New Game", s_mission1))), (0.0, s_walk),
    (0.0, s_pause_open), (1.0, s_shot_pause), (0.6, s_pause_settings),
    (0.3, s_pause_resume), (1.0, s_pause_again), (0.0, s_back_on_map), (0.6, s_shot_return), (0.0, s_pulled_back),
    (0.0, s_label),
]
RUN2 = [(0.5, s_fake_girls_room)] + restart(2) + [
    (0.3, s_settings_kept), (0.5, s_continue_menu_room), (0.0, wait_flow("Hold", s_continue_hold_room)),
    (0.9, s_shot_card), (0.6, s_esc_back), (0.0, s_back_in_menu), (0.0, wait_flow("Hold")), (0.3, s_skip_card),
    (0.0, wait_mission(with_controls("Continue in Subject G's room", room_ready))),
]
RUN3 = [(0.5, s_fake_after_chase)] + restart(3) + [
    (0.5, s_continue_menu_lobby), (0.0, wait_flow("Hold")), (0.3, s_skip_space), (0.0, wait_mission(with_controls("Continue in the staff lobby", lobby_ready))),
]
RUN4 = [(0.5, s_fake_m1_complete)] + restart_reveal(4) + [
    (0.3, s_reveal1_start), (0.0, s_reveal1_route), (0.0, s_reveal1_card), (0.0, s_reveal1_cleared),
    (0.0, s_stay), (1.0, s_stay_shot), (0.0, s_stay_lasts), (0.0, s_reveal1_done),
    (0.5, s_continue_m2), (0.0, wait_flow("Hold", s_m2_card)), (0.0, wait_offshore(with_controls("Mission 2", s_m2_started))), (0.0, s_m2_pause),
    (0.0, s_m2_back_on_map), (0.0, wait_flow("Overview")), (0.5, s_m1_again)] + restart_reveal(4) + [
    (0.0, s_skip_reveal), (0.0, s_skipped_stays), (0.0, wait_flow("Overview")), (0.5, s_m1_again)] + restart_reveal(4) + [
    (0.0, s_stay_continue), (0.0, wait_offshore(with_controls("Continue on the map after Mission 1", s_m2_started))),
    (0.5, s_fake_m2_armory)] + restart(4) + [
    (0.5, s_continue_armory), (0.0, wait_flow("Hold")), (0.3, s_skip_armory_card), (0.0, wait_offshore(with_controls("Continue in Mission 2's armory", s_m2_armory_ready))),
    (0.5, s_fake_m2_complete)] + restart_reveal(4) + [
    (0.3, s_reveal2_start), (0.0, s_reveal2_card), (0.2, s_dive), (0.0, wait_teaser(s_teaser_start)),
    (0.0, s_teaser_out), (0.0, s_teaser_boom), (0.0, s_teaser_smoke), (0.0, s_teaser_raise), (0.0, s_teaser_eyes),
    (0.3, s_teaser_eyes_shot), (0.0, s_teaser_cut), (0.0, s_teaser_tbc), (0.0, s_teaser_back), (0.0, s_teaser_back_shot),
    (0.0, wait_flow("Overview", s_after_teaser)), (0.5, s_epilogue_start), (0.0, wait_flow("Hold", s_epilogue_hold)),
    (0.0, wait_teaser(with_controls("The teaser", s_teaser_again))), (0.0, s_teaser_pause), (0.0, s_teaser_back2), (0.0, wait_flow("Overview")),
    (0.3, s_newgame_confirm), (0.4, s_newgame_start_over),
    (0.0, wait_flow("Hold", s_newgame_hold2)), (0.0, s_newgame_changed_mind), (0.0, s_newgame_for_real),
    (0.0, wait_flow("Hold")), (0.3, s_newgame_skip), (0.0, wait_mission(with_controls("New Game after Start over", newgame_ready))),
]
RUN5 = restart(5) + [(0.5, s_quit), (0.0, s_quit_done), (0.0, s_mark_last), (0.0, s_check_shots)]
STEPS = RUN1 + RUN2 + RUN3 + RUN4 + RUN5


# ---------------------------------------------------------------------------
# Your own save files are put aside while the test runs
# ---------------------------------------------------------------------------

ASIDE = ("Progress.sav", "Settings.sav", "Breakout.sav")


def put_saves_aside():
    os.makedirs(SAVES, exist_ok=True)
    for name in ASIDE:
        p = os.path.join(SAVES, name)
        aside, none = p + ".before_menu_test", p + ".none_before_menu_test"
        if os.path.exists(aside) or os.path.exists(none):   # left over from a test that crashed: keep that one
            if os.path.exists(p):
                os.remove(p)
            continue
        if os.path.exists(p):
            os.replace(p, aside)
        else:
            open(none, "w").close()


def restore_saves():
    for name in ASIDE:
        p = os.path.join(SAVES, name)
        aside, none = p + ".before_menu_test", p + ".none_before_menu_test"
        try:
            if os.path.exists(aside):
                os.replace(aside, p)
            elif os.path.exists(none):
                if os.path.exists(p):
                    os.remove(p)
                os.remove(none)
        except Exception:
            unreal.log_warning(f"[MenuTest] could not put back {name}: " + traceback.format_exc().splitlines()[-1])


# ---------------------------------------------------------------------------
# The harness (same as test_breakout.py)
# ---------------------------------------------------------------------------

ctx = {"phase": "load", "t": 0.0, "i": 0, "handle": None, "started": time.time(), "step_started": None, "again": False}


def finish():
    ctx["phase"] = "done"
    watchman.report(check, least=0)
    try:
        if LES.is_in_play_in_editor():
            LES.editor_request_end_play()
    except Exception:
        pass
    restore_saves()
    passed = sum(1 for r in results if r[0] == "PASS")
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(f"PASSED {passed} / {len(results)}\n\n")
        for r in results:
            f.write(f"{r[0]}  {r[1]}  {r[2]}\n")
        f.write("\nSCREENSHOTS\n")
        for p in state["shots"]:
            f.write(p + "\n")
    unreal.log(f"[MenuTest] finished: {passed}/{len(results)} passed")
    if ctx["handle"] is not None:
        unreal.unregister_slate_post_tick_callback(ctx["handle"])
    unreal.SystemLibrary.quit_editor()


def tick(dt):
    if ctx["phase"] == "done":
        return
    try:
        now = time.time()
        if now - ctx["started"] > TIMEOUT:
            name = STEPS[ctx["i"]][1].__name__ if ctx["i"] < len(STEPS) else ""
            check("test finished in time", False, f"stuck at step {ctx['i']} ({name})")
            finish()
            return
        if ctx["phase"] == "load":
            ctx["phase"] = "loading"   # opening a level ticks the editor (and this function) again: open it once
            LES.load_level(MENU_MAP)
            ctx["phase"], ctx["t"] = "steps", now
            ctx["i"] = 0
            STEPS[:0] = [(1.0, s_start_pie), (1.0, s_wait_menu)]
            return
        if ctx["phase"] == "loading":
            return
        try:
            watch_teaser()
        except Exception:
            pass
        wait, fn = STEPS[ctx["i"]]
        if now - ctx["t"] >= (POLL if ctx["again"] else wait):
            if ctx["step_started"] is None:
                ctx["step_started"] = now
            try:
                r = fn()
            except Exception:
                check(fn.__name__, False, traceback.format_exc().splitlines()[-1])
                r = None
            ctx["t"] = now
            if r == AGAIN and now - ctx["step_started"] < STEP_TIMEOUT:
                ctx["again"] = True
                return
            if r == AGAIN:
                check(fn.__name__ + " (waited too long)", False, f"{STEP_TIMEOUT}s")
            ctx["again"], ctx["step_started"] = False, None
            ctx["i"] += 1
            if ctx["i"] >= len(STEPS):
                finish()
    except Exception:
        check("test harness", False, traceback.format_exc())
        finish()


put_saves_aside()
ctx["handle"] = unreal.register_slate_post_tick_callback(tick)
