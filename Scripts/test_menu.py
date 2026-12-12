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
     offshore platform, the fog clears there, the card names Mission 2's start; Continue opens Mission 2 (and its
     pause menu's Back to the map works); Continue from Mission 2's armory checkpoint; after the end of Mission 2
     the flight to the abandoned city, then Continue shows "You flew out with your new squad... / To be continued"
     and flies back to the menu (no mission opens).
  5. New Game with a save: "Start over?" (Cancel, then Esc during the dive keeps the save), then a real new game.
  6. Quit ends the game.
Everywhere it checks that places you have not been to have no marker, no name and stay under the fog.

Your own Progress.sav, Settings.sav and Breakout.sav are put aside first and brought back at the end.
Leave the PC alone while it runs (about 16 minutes): the game window takes the keyboard and the mouse, so a key
press or a click goes into the game and spoils the test.

Run:  .\\Scripts\\run_build.ps1 test_menu -WithRHI -TimeoutSec 1900
"""

import os
import re
import time
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, ".."))
REPORT = os.path.join(PROJECT, "Saved", "test_menu_report.txt")
SHOTS = os.path.join(PROJECT, "Saved", "Screenshots", "Menu")
SAVES = os.path.join(PROJECT, "Saved", "SaveGames")
MENU_MAP = "/Game/Menu/Maps/L_MainMenu"
WIDTH, HEIGHT = 1920, 1080
TIMEOUT = 1750         # seconds (real time) for the whole test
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
    check("the small 'graybox build' note is there", "graybox build" in t, t)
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
    check("Settings has all the options", entries() == ["Graphics quality", "Window mode", "Resolution", "VSync",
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
    vals = (value("Mouse sensitivity"), value("Invert mouse Y"), value("Master volume"))
    check("Settings in the pause menu show the saved settings", ok and vals == ("1.3", "On", "80%"), (page(), vals))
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


def s_reveal1_done():
    if flow() != "Overview":
        return AGAIN
    t = texts()
    check("then the menu comes back with Continue first", entries()[:1] == ["CONTINUE"] and selected() == 0, entries())
    check("Continue says: The Offshore Platform · The helipad", "The Offshore Platform  ·  The helipad" in t, t)
    check("the platform has its marker now", "offshore" in markers(), markers())
    check("the flight is shown only once (the save forgets it)", PL.get_pending_reveal(world()) is None,
          PL.get_pending_reveal(world()))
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


def s_reveal2_card():
    c = card()
    if c[:1] != ["THE ABANDONED CITY"]:
        return AGAIN
    check("the card: THE ABANDONED CITY / You flew out with your new squad... / TO BE CONTINUED",
          c == ["THE ABANDONED CITY", "You flew out with your new squad...", "TO BE CONTINUED"], c)
    shot("11_city_card")
    key("Enter")


def s_reveal2_done():
    if flow() != "Overview":
        return AGAIN
    t = texts()
    check("Continue says: The Abandoned City · Flying out with your squad",
          "The Abandoned City  ·  Flying out with your squad" in t, t)
    check_nothing_unvisited("after the second flight", ["facility", "offshore", "city"])


def s_epilogue_start():
    check("after the end, Continue is still there (and chosen)", entries()[:1] == ["CONTINUE"] and selected() == 0,
          (entries(), selected()))
    key("Enter")
    check("... and starts the epilogue flight", flow() == "FlyIn" and purpose() == "Epilogue", (flow(), purpose()))


def s_epilogue_hold():
    c = card()
    check("the card says THE ABANDONED CITY / You flew out with your new squad... / TO BE CONTINUED",
          c == ["THE ABANDONED CITY", "You flew out with your new squad...", "TO BE CONTINUED"], c)
    mark("hold")
    shot("07_to_be_continued")


def s_epilogue_no_route():
    if since("hold") < 2.0:
        return AGAIN
    check("no second dotted line (the flight was shown when the map opened)", not TL.is_route_visible(world()))


def s_epilogue_back():
    if flow() != "Overview":
        return AGAIN
    check("then it flies back to the menu by itself (no mission opens)", level() == "L_MainMenu" and
          TL.is_menu_panel_shown(world()) and entries()[:1] == ["CONTINUE"], (level(), entries()))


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
    (0.0, wait_mission(s_mission1)), (0.0, s_pause_open), (1.0, s_shot_pause), (0.6, s_pause_settings),
    (0.3, s_pause_resume), (1.0, s_pause_again), (0.0, s_back_on_map), (0.6, s_shot_return), (0.0, s_pulled_back),
    (0.0, s_label),
]
RUN2 = [(0.5, s_fake_girls_room)] + restart(2) + [
    (0.3, s_settings_kept), (0.5, s_continue_menu_room), (0.0, wait_flow("Hold", s_continue_hold_room)),
    (0.9, s_shot_card), (0.6, s_esc_back), (0.0, s_back_in_menu), (0.0, wait_flow("Hold")), (0.3, s_skip_card),
    (0.0, wait_mission(room_ready)),
]
RUN3 = [(0.5, s_fake_after_chase)] + restart(3) + [
    (0.5, s_continue_menu_lobby), (0.0, wait_flow("Hold")), (0.3, s_skip_space), (0.0, wait_mission(lobby_ready)),
]
RUN4 = [(0.5, s_fake_m1_complete)] + restart_reveal(4) + [
    (0.3, s_reveal1_start), (0.0, s_reveal1_route), (0.0, s_reveal1_card), (0.0, s_reveal1_cleared), (0.0, s_reveal1_done),
    (0.5, s_continue_m2), (0.0, wait_flow("Hold", s_m2_card)), (0.0, wait_offshore(s_m2_started)), (0.0, s_m2_pause),
    (0.0, s_m2_back_on_map), (0.0, wait_flow("Overview")), (0.5, s_fake_m2_armory)] + restart(4) + [
    (0.5, s_continue_armory), (0.0, wait_flow("Hold")), (0.3, s_skip_armory_card), (0.0, wait_offshore(s_m2_armory_ready)),
    (0.5, s_fake_m2_complete)] + restart_reveal(4) + [
    (0.3, s_reveal2_start), (0.0, s_reveal2_card), (0.0, s_reveal2_done),
    (0.5, s_epilogue_start), (0.0, wait_flow("Hold", s_epilogue_hold)), (0.0, s_epilogue_no_route),
    (0.0, s_epilogue_back), (0.3, s_newgame_confirm), (0.4, s_newgame_start_over),
    (0.0, wait_flow("Hold", s_newgame_hold2)), (0.0, s_newgame_changed_mind), (0.0, s_newgame_for_real),
    (0.0, wait_flow("Hold")), (0.3, s_newgame_skip), (0.0, wait_mission(newgame_ready)),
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
