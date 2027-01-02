"""The watchman: while a play test runs, he looks at everybody in the level five times a second, whatever the test itself does.

    import watchman          at the top of a test: from then on he looks by himself, as soon as the game runs
    watchman.report(check)   when it ends: he hands in his findings as checks of that test

Why: on 29 Dec 2026 Alex saw rifles that floated on people's backs and soldiers who ran into the hangar's wall, and every
test had passed: each one only looked at what it was made for. What stands still is checked without Unreal (check_level.py).

- in a wall: head, chest, a hand or a foot is behind something that never moves, seen from the middle of the body
- through a wall: between two looks somebody came out on the other side of one
- in the air, in the floor: no part of the body is near the ground, or the feet are below it
- a gun in the air: a gun somebody carries is not at their hand and not on their back

What he sees has to last (LASTS), so a brushed door post is no finding. Meant to be so: "watchman" in check_accepted.json.
He only knows people (a body with the mannequin's bones); monsters may break walls. The invisible block that belongs to
somebody (Worker_Mechanic_Block) is no wall for them, and people are neither walls nor ground for each other.
test_watchman.py tries him out.
"""

import json
import math
import os
import re
import time

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
LOOK = 0.2            # seconds of the game between two looks
LASTS = {"in a wall": 0.6, "in the air": 1.2, "in the floor": 0.6, "gun": 0.8, "through a wall": 0.0}
DEEP = 8.0            # cm a hand or foot may be in a wall
HIGH, LOW = 16.0, 9.0       # cm: the lowest joint of somebody who stands is about 2 cm over the ground
HAND, BACK = 14.0, 40.0     # cm from the hand, or from the spine, to the nearest spot of the gun
GUN = re.compile(r"rifle|pistol|sidearm|weapon|^sm_gun", re.I)
PARTS = ("head", "spine_03", "hand_l", "hand_r", "foot_l", "foot_r")
LOWEST = ("ball_l", "ball_r", "foot_l", "foot_r", "hand_l", "hand_r", "pelvis", "head")
SL, GS, V = unreal.SystemLibrary, unreal.GameplayStatics, unreal.Vector
STILL = [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1]                                                  # what never moves
GROUND = STILL + [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY2]                                         # (and lifts, doors)

people = {}           # the body's component -> what is known of this person
found = {}            # (who, what) -> (when, where, how long)
count = {"looks": 0, "ms": 0.0, "people": set(), "gun": 0.0, "back": 0.0, "errors": []}
ways = {}             # (who, what) -> from where to where somebody went through a wall
clock = {"next": 0.0, "list": 0.0, "world": None, "handle": None, "blocks": None, "all": []}


def prop(o, name, other=None):
    try:
        return o.get_editor_property(name)
    except Exception:  # noqa: BLE001      (not every Blueprint has it)
        return other


def label(a):
    try:
        return a.get_actor_label()
    except Exception:  # noqa: BLE001
        return a.get_name()


def hit(w, p, q, kinds, without):
    """(who was hit, where, whether it began inside) between two places, or None."""
    r = SL.line_trace_single_for_objects(w, p, q, kinds, False, without, unreal.DrawDebugTrace.NONE, True)
    r = r.to_tuple() if r else None
    return (r[9], r[4], r[1]) if r and r[0] else None


def ground(w, p, q, without):
    """hit() for what you can stand on: a trigger is no ground (the one on floor 2 of the school is as big as the floor)."""
    for _ in range(6):
        r = SL.line_trace_single_for_objects(w, p, q, GROUND, False, without, unreal.DrawDebugTrace.NONE, True)
        r = r.to_tuple() if r else None
        if not r or not r[0]:
            return None
        if not r[10] or r[10].get_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN) == unreal.CollisionResponseType.ECR_BLOCK:
            return r[9], r[4], r[1]
        without = [*without, r[9]]
    return None


def gather(w):
    """Everybody who is in the game now."""
    me, seen = GS.get_player_pawn(w, 0), {}
    for c in unreal.ObjectIterator(unreal.SkeletalMeshComponent):
        a = c.get_owner() if c.get_world() == w else None
        if a and a != me and prop(c, "skeletal_mesh_asset") and all(c.does_socket_exist(b) for b in PARTS + LOWEST[:2]):
            p = c.get_socket_location("pelvis")
            if not any(o == a and (q - p).length() < 5 for o, q in seen.values()):     # (the head is a mesh of its own, same bones)
                seen[c] = (a, p)
    for c in list(people):
        if c not in seen:
            del people[c]
    if clock["blocks"] is None:                                                        # (once for each level)
        clock["blocks"] = {label(b)[:-6]: b for b in GS.get_all_actors_of_class(w, unreal.StaticMeshActor) if label(b).endswith("_Block")}
    for c, (a, _p) in seen.items():
        many = sum(o == a for o, _q in seen.values()) > 1                              # (the fight in the street: one actor, 33 people)
        name = label(a)
        people.setdefault(c, {"who": a, "name": name + (f" {c.get_name()}" if many else ""), "last": None, "since": {}, "own": [b for b in (clock["blocks"].get(name),) if b]})


def guns(a, body):
    """The guns somebody carries: in the hand (parts of them) or slung (things tied to them)."""
    parts = list(a.get_components_by_class(unreal.StaticMeshComponent))
    for b in a.get_attached_actors():
        if not b.get_editor_property("hidden"):
            parts += b.get_components_by_class(unreal.StaticMeshComponent)
    for c in parts:
        m, holder = prop(c, "static_mesh"), c.get_attach_parent()
        if holder != body and holder in people:                                        # (somebody else's of the same actor)
            continue
        if m and c.is_visible() and GUN.search(m.get_name() + " " + c.get_name()) and not re.search("strap|sling$", m.get_name(), re.I):
            yield c, m


def away(c, m, spot):
    """How far a spot is from the nearest place of a mesh's box (cm)."""
    t, b = c.get_world_transform(), m.get_bounding_box()
    q = t.inverse_transform_location(spot)
    s = t.scale3d
    return math.sqrt(sum((max(lo - v, v - hi, 0.0) * abs(k)) ** 2 for v, lo, hi, k in
                         ((q.x, b.min.x, b.max.x, s.x), (q.y, b.min.y, b.max.y, s.y), (q.z, b.min.z, b.max.z, s.z))))


def look_at(w, c, p, t):
    """What is wrong with this person now: {what: where}."""
    a, out = p["who"], {}
    if a.get_editor_property("hidden") or not c.is_visible():
        p["last"] = None
        return out
    count["people"].add(p["name"])
    at = {b: c.get_socket_location(b) for b in set(PARTS + LOWEST + ("middle_02_r", "middle_01_l", "spine_05"))}
    mid, own = at["pelvis"], unreal.Array(unreal.Actor)                               # (people are no walls for each other)
    own.extend([a, *a.get_attached_actors(), *p["own"], *clock["all"]])
    gone = prop(a, "bSinking", False) or (prop(a, "CollectStage", 0) or 0) > 0        # (Grifinik takes them: they dissolve)
    # (they sit in the helicopter; its pilots are parts of the helicopter itself)
    tied = a.get_attach_parent_actor() is not None or "pilot" in c.get_name().lower()
    for b in PARTS:
        q = at[b]
        z = q.z + (12.0 if b.startswith("foot") else 0.0)
        got = hit(w, V(mid.x, mid.y, z), V(q.x, q.y, z), STILL, own)
        if got and not got[2] and math.dist((got[1].x, got[1].y), (q.x, q.y)) > DEEP:
            out[f"in a wall: {b} in {label(got[0])}"] = q
    for b in ("head", "spine_03"):
        for o in SL.sphere_overlap_actors(w, at[b], 6.0, STILL, None, own) or []:
            out[f"in a wall: {b} in {label(o)}"] = at[b]
    if p["last"] and not tied:
        then, before = p["last"]
        far = (at["spine_03"] - before).length()
        # (farther: the story put them somewhere else. Never more than 4 m: once the game stood still for 1.15 s while the elevator took them
        # to the deck below, and 900 cm/s for so long is enough for that)
        if 5.0 < far < min(900.0 * (t - then) + 10, 400.0):
            got = hit(w, before, at["spine_03"], STILL, own)
            if got and not got[2]:
                out[f"through a wall: {label(got[0])}"] = got[1]
                q = at["spine_03"]
                ways.setdefault((p["name"], f"through a wall: {label(got[0])}"), f", on the way from {before.x:.0f}, {before.y:.0f}, {before.z:.0f} to {q.x:.0f}, {q.y:.0f}, {q.z:.0f} in {t - then:.2f} s")
    p["last"] = (t, at["spine_03"])
    if not (gone or tied):
        low = min(at[b].z for b in LOWEST)
        got = ground(w, V(mid.x, mid.y, max(mid.z, low + 30.0)), V(mid.x, mid.y, low - 400.0), own)
        up = low - got[1].z if got else 999.0
        if up > HIGH:
            out["in the air"] = mid
        elif up < -LOW:
            out[f"in the floor of {label(got[0])}"] = mid
    for g, m in guns(a, c):
        slung = g.get_owner() != a
        d = min(away(g, m, at[b]) for b in (("spine_03", "spine_05") if slung else ("middle_02_r", "middle_01_l", "hand_r", "hand_l")))
        k = "back" if slung else "gun"
        count[k] = max(count[k], d if d < 400 else 0.0)
        if d > (BACK if slung else HAND):
            out[f"gun {m.get_name()} {'behind the back' if slung else 'out of the hand'}"] = g.get_world_location()
    return out


def look(w, t):
    if t >= clock["list"]:
        gather(w)
        clock["list"] = t + 1.0
    count["looks"] += 1
    # (once for a look and not once for each of the 74 people: that took so long that the game ran slower while he looked.
    #  The pilots' actor is the helicopter: that one you can stand in)
    clock["all"] = list({q["who"] for k, q in people.items() if "pilot" not in k.get_name().lower() and unreal.SystemLibrary.is_valid(q["who"])})
    for c, p in list(people.items()):
        try:
            now = look_at(w, c, p, t)
        except Exception as e:  # noqa: BLE001       (they left the game between two looks)
            if len(count["errors"]) < 5 and unreal.SystemLibrary.is_valid(p["who"]):
                count["errors"].append(f"{p['name']}: {e}")
            clock["list"] = 0.0
            continue
        p["since"] = {k: p["since"].get(k, t) for k in now}
        for k, since in p["since"].items():
            if t - since >= next(v for n, v in LASTS.items() if k.startswith(n)):
                first = found.get((p["name"], k), (t, now[k], 0.0))
                found[(p["name"], k)] = (first[0], first[1], max(first[2], t - since))


def tick(_dt):
    try:
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w != clock["world"]:                                                        # (another level: everybody is new)
            people.clear()
            clock.update(world=w, next=0.0, list=0.0, blocks=None)
        t = GS.get_time_seconds(w) if w else 0.0
        if w and t > 1.0 and t >= clock["next"] and not GS.is_game_paused(w):
            clock["next"] = t + LOOK
            began = time.perf_counter()
            look(w, t)
            count["ms"] += 1000.0 * (time.perf_counter() - began)
    except Exception as e:  # noqa: BLE001
        if len(count["errors"]) < 5:
            count["errors"].append(str(e))


def findings():
    """[(who, what, when, where, how long)] of what is not meant to be so, and how many findings are."""
    with open(os.path.join(HERE, "check_accepted.json"), encoding="utf-8") as f:
        known = json.load(f).get("watchman", {})
    out = [(who, what, t, at, long) for (who, what), (t, at, long) in found.items() if not any(f"{who}: {what}".startswith(k) for k in known)]
    return out, len(found) - len(out)


def report(check, least=1):
    """Hands in what he saw as four checks. least: so many people must have been there, or he was asleep."""
    if clock["handle"] is None:       # (he did already)
        return
    unreal.unregister_slate_post_tick_callback(clock["handle"])
    clock["handle"] = None
    bad, meant = findings()
    for name, kinds in (("nobody sticks in a wall", ("in a wall",)), ("nobody walks through a wall", ("through a wall",)),
                        ("everybody stands on the ground", ("in the air", "in the floor")), ("every gun is in a hand or on a back", ("gun",))):
        these = [f"{who} {what} at {at.x:.0f}, {at.y:.0f}, {at.z:.0f} ({t:.0f} s, for {long:.1f} s{ways.get((who, what), '')})" for who, what, t, at, long in bad if what.startswith(kinds)]
        check("watchman: " + name, not these, "; ".join(these[:12]) + (f" ... and {len(these) - 12} more" if len(these) > 12 else ""))
    check("watchman: he was awake", len(count["people"]) >= least and not count["errors"],
          f"{count['looks']} looks at {len(count['people'])} people ({count['ms'] / max(count['looks'], 1):.0f} ms each), guns at most {count['gun']:.0f} cm from a hand and {count['back']:.0f} from a back"
          + (f", {meant} findings are meant to be so" if meant else "") + "".join(f"; {e}" for e in count["errors"]))


clock["handle"] = unreal.register_slate_post_tick_callback(tick)
