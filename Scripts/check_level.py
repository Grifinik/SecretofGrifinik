"""Looks at a level without Unreal: what hangs in the air, who stands in a wall, and who walks through one.

    python Scripts/check_level.py                 all levels (about five seconds)
    python Scripts/check_level.py offshore        breakout, offshore, teaser or city

Why: on 29 Dec 2026 Alex saw rifles that floated on people's backs and soldiers who ran into the hangar's wall. What moves
is measured in the game itself (watchman.py, in every play test). This here finds the same before anything is built: it
starts the level's own script in the pretend Unreal (ArtSource/Env/Tools/mock_dress.py), with the real size of every piece.

- floats: a thing that touches nothing (closer than NEAR), or only other things that touch nothing. Guns on a counter, in a
  rack or in a crate are things like all others. What you can't see holds nothing.
- has nothing under it: a gun or another small thing that only touches something at its side.
- stands in: a person, as wide as a body, in something solid; or nothing under their feet. The dead: from where they stand
  to where they come to lie, and with a pose of their own (DeadPose) also head, hands, knees and feet.
- walks through: the same along their ways (RouteA, RouteB, RouteC, ChasePath), and from where the squad stands when you go
  on from the save.
Meant to be so: "levels" in check_accepted.json, with the reason. check.py starts this for every commit.

For a level that is made from a list of pieces there is no need for the pretend Unreal: make Piece(...) of each of them and
give them to floating() (see city()).
"""

import base64
import contextlib
import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
import types
import zlib

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TOOLS, PROPS = os.path.join(ROOT, "ArtSource", "Env", "Tools"), os.path.join(ROOT, "ArtSource", "Env", "Props")
SHAPES = os.path.join(ROOT, "Scripts", "check_shapes.json")
NEAR = 3.0             # so far (cm) may a thing be from what it stands on or hangs on
PERSON = 22.0          # half as wide as somebody (a shoulder may brush a door post)
WIDE = {"SCP-682": 70.0}
FEET = 20.0            # lower than this is a step or a kerb, and nobody's floor may be further down
PEOPLE = re.compile(r"BP_(Soldier|Guard|Girl|Grifinik|SCP682)\b")
SMALL = re.compile(r"^(SM_|Item_|Look_|Gear_|Keycard)")
# what opens, breaks or moves away before somebody comes that way, and what they walk on
OPENS = re.compile(r"SmashWall|Door|Gate_|Trigger|Lift|Elevator|HideZone|Invisible|ChamberGlass|Shutter|Rubble_|NightSky|^Sea|_Glass$")
AIR = re.compile(r"Smoke|Sky|^SignPlate_")   # what may hang in the air and carries nothing (the sky is a ball round everything; the plates: the pretend Unreal doesn't know how big their text is)
# these have to walk, or nothing was checked
MUST = {"breakout": {(w, "RouteA") for w in ("Girl_SubjectG", "Grifinik", "Guard_Escort", "Soldier_1", "Soldier_2", "Soldier_3", "Soldier_4")}
        | {("Guard_Escort", "RouteB"), ("Guard_Escort", "RouteC"), ("SCP-682", "ChasePath")}
        | {(f"Soldier_Elevator_{i}", r) for i in (1, 2, 3) for r in ("RouteA", "RouteB")},
        "offshore": {(f"Squad_{n}", r) for n in ("Kade", "Mira", "Bronn", "Teo", "Ash", "Lukas") for r in ("RouteA", "RouteB")}
        | {("Escort_Front", "RouteB"), ("Escort_Back", "RouteB")},
        "teaser": {(f"Squad_{n}", "RouteA") for n in ("Kade", "Mira", "Bronn", "Teo", "Ash", "Lukas")}, "city": set()}


# ------------------------------------------------------------------------------------------------ boxes in space
def axes(roll, pitch, yaw):
    """Unreal's X, Y and Z of something that is turned like this (degrees)."""
    (sr, cr), (sp, cp), (sy, cy) = ((math.sin(a), math.cos(a)) for a in map(math.radians, (roll, pitch, yaw)))
    return ((cp * cy, cp * sy, sp), (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp),
            (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp))


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


class Piece:
    """A thing in the level as a box: its name, its place, its turn (roll, pitch, yaw), its size from its own middle
    (low and high corner, cm). seen: you can see it. solid: nobody gets through it."""

    def __init__(self, name, at, turn, low, high, seen=True, solid=True, mesh="", scale=(1, 1, 1)):
        self.name, self.seen, self.solid, self.pin, self.mesh, self.scale = name, seen, solid, at, mesh, scale
        self.half = tuple(abs(h - l) / 2 for l, h in zip(low, high))
        self.ax = axes(*turn)
        mid = tuple((l + h) / 2 for l, h in zip(low, high))
        self.at = tuple(at[i] + sum(mid[k] * self.ax[k][i] for k in range(3)) for i in range(3))
        out = tuple(sum(self.half[k] * abs(self.ax[k][i]) for k in range(3)) for i in range(3))
        self.low, self.high = tuple(a - o for a, o in zip(self.at, out)), tuple(a + o for a, o in zip(self.at, out))
        self.straight = all(max(abs(v) for v in a) > 0.99999 for a in self.ax)

    def reach(self, a):
        return sum(h * abs(dot(x, a)) for h, x in zip(self.half, self.ax))

    def gap(self, o):
        """How far apart two boxes are (cm; below 0: they are in each other)."""
        if self.straight and o.straight:
            return max(max(a - d, c - b) for a, b, c, d in zip(self.low, self.high, o.low, o.high))
        d, best = tuple(b - a for a, b in zip(self.at, o.at)), -1e9
        for a in self.ax + o.ax + tuple((u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]) for u in self.ax for v in o.ax):
            n = math.sqrt(dot(a, a))
            if n > 1e-6:
                best = max(best, (abs(dot(d, a)) - self.reach(a) - o.reach(a)) / n)
        return best

    def near(self, x, y):
        """How far this spot of the floor plan is from the (upright) box; 0 inside."""
        dx, dy, out = x - self.at[0], y - self.at[1], []
        for k in (0, 1):
            a = self.ax[k]
            n = math.hypot(a[0], a[1])
            if n < 0.9:      # (lies or leans: take the room it fills)
                return math.hypot(max(self.low[0] - x, x - self.high[0], 0), max(self.low[1] - y, y - self.high[1], 0))
            out.append(max(abs(dx * a[0] + dy * a[1]) / n - self.half[k], 0))
        return math.hypot(*out)


def floating(pieces):
    """[(piece, what is nearest to it, how far that is)] for every thing that nothing holds."""
    P = sorted((p for p in pieces if p.seen), key=lambda p: p.low[0])
    up = list(range(len(P)))

    def top(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    for i, p in enumerate(P):
        x1, y0, y1, z0, z1 = p.high[0] + NEAR, p.low[1] - NEAR, p.high[1] + NEAR, p.low[2] - NEAR, p.high[2] + NEAR
        for k in range(i + 1, len(P)):
            o = P[k]
            if o.low[0] > x1:
                break
            if o.low[1] <= y1 and o.high[1] >= y0 and o.low[2] <= z1 and o.high[2] >= z0 and top(i) != top(k) and p.gap(o) <= NEAR:
                up[top(i)] = top(k)
    groups = {}
    for i, p in enumerate(P):
        groups.setdefault(top(i), []).append(p)
    rest = sorted(groups.values(), key=len)
    level = rest.pop() if rest else []           # (the biggest heap is the building itself)
    out = []
    for g in rest:
        for p in g:
            o = min(level, key=lambda o: max(o.low[i] - p.high[i] if o.low[i] > p.high[i] else p.low[i] - o.high[i] for i in range(3)))
            d, n = min(((p.gap(q), q.name) for q in level if all(q.low[i] - 400 < p.high[i] and q.high[i] + 400 > p.low[i] for i in range(3))),
                       default=(p.gap(o), o.name))
            out.append((p, n, d))
    return out


CELL = 2.0            # cm, the little cubes of check_shapes.json


def shapes():
    """The real shape of guns and of what they stand in (a gun in the box of a rack may still hang in the air in there):
    name -> the little cubes that have something in them, in Unreal's axes."""
    if not hasattr(shapes, "all"):
        shapes.all = {}
        for n, d in known()["shapes"].items():
            raw, (nx, ny, nz) = zlib.decompress(base64.b64decode(d["cells"])), d["n"]
            shapes.all[n] = {(i + d["low"][0], k + d["low"][1], m + d["low"][2]) for i in range(nx) for k in range(ny) for m in range(nz)
                             if raw[(at := (i * ny + k) * nz + m) >> 3] >> (at & 7) & 1}
    return shapes.all


def sinks_in(p, q, down):
    """How much of p (cubes) would be in q if it were this much lower."""
    a, b = shapes()[p.mesh], shapes()[q.mesh]
    n = 0
    for c in a:
        v = [(c[i] + 0.5) * CELL * p.scale[i] for i in range(3)]
        d = [p.pin[j] + sum(v[i] * p.ax[i][j] for i in range(3)) - q.pin[j] for j in range(3)]
        d[2] -= down
        n += tuple(int(dot(d, q.ax[i]) / q.scale[i] // CELL) for i in range(3)) in b
    return n


def not_lying(pieces):
    """Guns and small things (SM_..., what you can pick up) that nothing carries: (thing, why)."""
    P, out = [p for p in pieces if p.seen], []
    for p in (p for p in P if SMALL.search(p.name)):
        under = [q for q in P if q is not p and q.low[2] < p.low[2] + 1 and q.high[2] > p.low[2] - NEAR and q.near(p.at[0], p.at[1]) <= 1]
        inside = [q for q in under if q.high[2] > p.low[2] + 4]      # (in a rack, a crate, a cupboard: there the box says nothing)
        if len(inside) < len(under):
            continue
        if any(q.solid and q.name in {i.name for i in inside} and abs(q.high[2] - p.low[2]) < 1 and q.near(p.at[0], p.at[1]) <= 1 for q in pieces):
            continue                                                 # (a bench with a board behind it: it lies on the gray box's top)
        blind = [q for q in inside if p.mesh not in shapes() or q.mesh not in shapes()]
        if not inside:
            out.append((p, "has nothing under it"))
        elif blind:
            out.append((p, f"is inside {blind[0].name}, and nobody knows its real shape: run Scripts/check_level.py --shapes {blind[0].mesh or blind[0].name} {p.mesh or p.name}"))
        elif not any(max(sinks_in(p, q, d) for d in (1, 2, NEAR + 0.5)) > sinks_in(p, q, 0) + 8 for q in inside):
            out.append((p, f"hangs in the air inside {inside[0].name}"))
    return out


# ------------------------------------------------------------------------------------------------ the levels
def known():
    if not hasattr(known, "all"):
        with open(SHAPES, encoding="utf-8") as f:
            known.all = json.load(f)
    return known.all


def sizes():
    """name of a mesh -> its low and high corner in Unreal's axes (cm; what is fitted to a gray box: as part of a 100 cm
    cube). Measured in the model itself (check_shapes.json); a newer model: what its props list says."""
    out = {}
    for n in sorted(os.listdir(PROPS)):
        if not n.endswith(".json"):
            continue
        with open(os.path.join(PROPS, n), encoding="utf-8") as f:
            d = json.load(f)
        for p in d:
            b = p.get("bounds")
            if b and not p.get("real"):
                b = [[v / s * 100.0 for v, s in zip(c, p["size"])] for c in b]
            if b:                                   # (written down in Blender's axes: there Y is the other way round)
                b = [[b[0][0], -b[1][1], b[0][2]], [b[1][0], -b[0][1], b[1][2]]]
            for v in [p["name"]] + [v["name"] if isinstance(v, dict) else re.sub(r"SM_Env_|\.fbx", "", v) for v in p.get("variants", [])]:
                out.setdefault(v, b)
    with open(os.path.join(ROOT, "ArtSource", "Items", "props.json"), encoding="utf-8") as f:
        out.update({p["name"]: [p["min"], p["max"]] for p in json.load(f)["props"]})
    with open(os.path.join(ROOT, "ArtSource", "City", "Meshes", "meshes.json"), encoding="utf-8") as f:
        out.update({f"SM_City_{n}": p["size"] for n, p in json.load(f).items()})
    for n, (file, low, high) in known()["sizes"].items():
        if not out.get(n) or file == fingerprint(model(n)):
            out[n] = [low, high]
    return out


def build(level):
    """Runs the level's own script in the pretend Unreal: (its actors, the items on tables, what it printed)."""
    src = {"breakout": ("breakout", "level"), "offshore": ("offshore", "level"), "teaser": ("offshore", "teaser")}[level]
    path = os.path.join(TOOLS, "mock_dress.py")
    with open(path, encoding="utf-8") as f:
        code = f.read()
    first, last = code.split("exec(\"src=open", 1)
    g, items, said = {"__file__": path, "__name__": "__main__"}, [], io.StringIO()
    argv, sys.argv = sys.argv, [path, src[0], os.devnull, src[1]]
    try:
        with contextlib.redirect_stdout(said):
            exec(compile(first, path, "exec"), g)
            Comp, old = g["Comp"], g["Actor"].get_components_by_class

            def parts(a, c):
                kind = getattr(c, "_n", "c").split(".")[-1]
                name = {"StaticMeshComponent": "ItemMesh"}.get(kind) if "BP_Pickup" in a.cls else None
                if kind == "PointLightComponent" and a.cls.endswith(("Heli.generated_class()", "Teaser.generated_class()")):
                    return [a.comp("CabinLight"), a.comp("FireLight")]
                return [a.comp(name)] if name else old(a, c)
            g["Actor"].get_components_by_class = parts
            Comp.get_name = lambda c: c._n
            Comp.set_collision_profile_name = lambda c, n: c._p.__setitem__("profile", str(n))
            g["Actor"].attach_to_component = lambda a, to, bone="", *_: a._p.__setitem__("InHand", bool(bone))      # (on a bone: in somebody's hand)
            g["env_art"].item_look = lambda c, m, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0: items.append((c.own, m, loc, rot, scale)) or True
            exec(compile("exec(\"src=open" + last, path, "exec"), g)
    finally:
        sys.argv = argv
    return g["ACT"], items, said.getvalue()


def pieces(level):
    """Everything in the level as Piece, and the people."""
    acts, items, said = build(level)
    if "level built:" not in said:
        raise RuntimeError(f"the level's script does not run through: {said.strip()[-500:]}")
    size, out, people, blind = sizes(), [], [], set()
    key = "city" if level == "teaser" else level
    with open(os.path.join(ROOT, "ArtSource", "Env", "placement.json"), encoding="utf-8") as f:
        art = json.load(f)[key]
    for a in acts:
        xyz = (a.loc.x, a.loc.y, a.loc.z) if hasattr(a.loc, "x") and isinstance(a.loc.x, float) else None
        if xyz is None:
            continue
        if a._p.get("InHand") is True:
            continue
        if a.lab.startswith("Worker_") and "SkeletalMesh" in a.cls:      # (a body without a Blueprint: its place is at its feet)
            people.append(a)
        elif "StaticMeshActor" in a.cls:
            m = a.static_mesh_component.mesh
            m = re.sub(r"^(asset:)?(.*/)?(SM_Env_)?|\..*$", "", m._n) if hasattr(m, "_n") else ""
            s = (a.sc.x, a.sc.y, a.sc.z)
            low, high = size.get(m) or [[-50.0] * 3, [50.0] * 3]
            if m in size and not size[m]:
                blind.add(m)
            turn = (a.rot.roll, a.rot.pitch, a.rot.yaw)
            hit = a.static_mesh_component._p.get("profile", "BlockAll")
            gone = "Blocker" in a.fold or "Invisible" in a.lab or a.lab.endswith("_Block")
            # (the gray box stops people, whatever it wears)
            out.append(Piece(a.lab, xyz, turn, [v * k for v, k in zip(low, s)], [v * k for v, k in zip(high, s)],
                             seen=not gone and not AIR.search(a.lab) and a.lab not in set_of(art, "hide") and a.lab not in art["actor_decals"], solid=False))
            out.append(Piece(a.lab, xyz, turn, [-50.0 * k for k in s], [50.0 * k for k in s], seen=False, solid=not gone and hit in ("BlockAll", "BlockAllDynamic")))
        elif PEOPLE.search(a.cls):
            people.append(a)
        elif a._p.get("SquadHeliSpots") and a._p.get("Squad"):   # (going on from the save: everybody stands here, and goes on from the second place of their way)
            for m, spot in zip(a._p["Squad"], a._p["SquadHeliSpots"]):
                people.append(types.SimpleNamespace(lab=f"{m.lab} (going on from the save)", loc=spot, rot=m.rot, sc=m.sc, _p={"RouteB": [spot, *m._p["RouteB"][1:]]}))
        elif "BP_Keycard" in a.cls:
            out.append(Piece(a.lab, xyz, (0, 0, a.rot.yaw), (-4, -3, -1), (4, 3, 1), solid=False))
        elif "Heli" in a.cls:                                  # (its cabin's floor carries who sits in it)
            out.append(Piece(a.lab, xyz, (0, 0, a.rot.yaw), (-230, -110, 0), (230, 110, 55), seen=False, solid=False))
    for e in art["extras"]:
        if not size.get(e["m"]):
            blind.add(e["m"])
            continue
        low, high = size[e["m"]]
        out.append(Piece(f"{e['m']} ({e['group']}) at {', '.join(str(round(v)) for v in e['loc'])}", e["loc"], e["rot"],
                         [v * k for v, k in zip(low, e["scale"])], [v * k for v, k in zip(high, e["scale"])], solid=False, mesh=e["m"], scale=e["scale"]))
    for b in art.get("solid", []):
        out.append(Piece("furniture at " + ", ".join(str(round(v)) for v in b["loc"]), b["loc"], (0, 0, b["yaw"]),
                         [-v / 2 for v in b["size"]], [v / 2 for v in b["size"]], seen=False))
    for a, m, loc, rot, k in items:
        low, high = size[m]
        t = axes(0, 0, a.rot.yaw)
        at = [v + sum(loc[i] * t[i][j] for i in range(3)) for j, v in enumerate((a.loc.x, a.loc.y, a.loc.z))]
        out.append(Piece(a.lab, at, (rot[0], rot[1], a.rot.yaw + rot[2]), [v * k for v in low], [v * k for v in high], solid=False, mesh=m))
    if blind:
        raise RuntimeError(f"nobody knows how big these models are: {sorted(blind)}. In the cloud: Scripts/check_level.py --sizes (its first lines say how)")
    return out, people


def set_of(art, k):
    if not isinstance(art[k], set):
        art[k] = set(art[k])
    return art[k]


def ways(level, out, people):
    """Lines for everybody who stands in something or walks through it."""
    solid = [p for p in out if p.solid and not OPENS.search(p.name)]
    grid = {}
    for p in solid:
        for i in range(int((p.low[0] - 80) // 200), int((p.high[0] + 80) // 200) + 1):
            for k in range(int((p.low[1] - 80) // 200), int((p.high[1] + 80) // 200) + 1):
                grid.setdefault((i, k), []).append(p)

    def hits(x, y, floor, r):
        return [p for p in grid.get((int(x // 200), int(y // 200)), ()) if p.low[2] < floor + 160 and p.high[2] > floor + FEET and p.near(x, y) < r]

    helis = [p for p in out if p.name == "Heli"]

    def ground(x, y, floor):
        return any(h.near(x, y) <= 0 for h in helis) or any(p.high[2] < floor + FEET + 1 and p.high[2] > floor - FEET and p.near(x, y) <= 0 for p in grid.get((int(x // 200), int(y // 200)), ()))
    found, walked = {}, set()
    with open(os.path.join(ROOT, "ArtSource", "Anims", "dead_anims.json"), encoding="utf-8") as f:
        lies = {k: v["lies"] for k, v in json.load(f)["anims"].items()}
    for a in people:
        who, r, x, y = a.lab, WIDE.get(a.lab, PERSON), a.loc.x, a.loc.y
        half = 60.0 if who in WIDE else 0.0 if who.startswith("Worker_") else 50.0 * a.sc.z
        floor = a.loc.z - half
        if a._p.get("bStartDead") is True:                     # the dead fall over: their chest comes to lie DeathOffset away
            d, t = a._p["DeathOffset"], axes(0, 0, a.rot.yaw)
            n = max(1, int(math.hypot(d.x, d.y) // 10))
            for i in range(n + 1):
                px, py = (v + (d.x * t[0][k] + d.y * t[1][k]) * i / n for k, v in enumerate((x, y)))
                for p in hits(px, py, floor, 5.0):
                    found.setdefault((f"{who} lies through {p.name}", ""), (px, py))
            pose = getattr(a._p.get("DeadPose"), "_n", "").split("/")[-1]
            for b, (left, ahead, up) in lies[pose].items() if pose else ():      # (the body looks along its own y, the actor along x)
                px, py = (v + (d.x + ahead) * t[0][k] + (d.y - left) * t[1][k] for k, v in enumerate((x, y)))
                for p in hits(px, py, floor, 7.0):
                    found.setdefault((f"{who} lies with {b} in {p.name}", ""), (px, py))
        elif not a._p.get("bSlumped") and who not in WIDE:     # (he sits at the wall; SCP-682 waits in its glass chamber)
            for p in hits(x, y, floor, r * 0.8):
                found.setdefault((f"{who} stands in {p.name}", ""), (x, y))
            if not ground(x, y, floor):
                found.setdefault((f"{who} has no floor under the feet", ""), (x, y))
        for k in ("RouteA", "RouteB", "RouteC", "ChasePath") if who not in WIDE else ("ChasePath",):
            way = a._p.get(k)
            if not isinstance(way, (list, tuple)) or not way or not hasattr(way[0], "x"):
                continue
            walked.add((who, k))
            for p, q in zip(way, way[1:]):      # (from one way to the next they are moved, not walked)
                n = max(1, int(math.dist((p.x, p.y), (q.x, q.y)) // 15))
                for i in range(n + 1):
                    f = i / n
                    px, py = p.x + (q.x - p.x) * f, p.y + (q.y - p.y) * f
                    for o in hits(px, py, p.z + (q.z - p.z) * f - half, r):
                        found.setdefault((f"{who} walks through {o.name}", k), (px, py))
    for (what, k), (x, y) in sorted(found.items()):
        yield f"{what} at {x:.0f}, {y:.0f}" + (f" ({k})" if k else "")
    for who, k in sorted(MUST[level] - walked):
        yield f"{who} has no {k} any more (renamed on purpose? then MUST in Scripts/check_level.py too)"


def measure(names, shape):
    """Writes the sizes of these models (none given: of all that changed) into check_shapes.json, with --shapes their shapes too.
    It needs Blender as a Python module (check_models.py says how to get it) and the real files:
        git lfs pull --include "ArtSource/Env/Props/SM_*.fbx,ArtSource/Items/SM_*.fbx"
        /opt/bpyenv/bin/python Scripts/check_level.py --sizes
        /opt/bpyenv/bin/python Scripts/check_level.py --shapes GunRack RifleCrate"""
    import bpy
    import numpy as np
    all_ = known()
    files = {re.sub(r"^SM_Env_|\.fbx$", "", f): os.path.join(d, f) for d in (os.path.join(ROOT, "ArtSource", "Items"), PROPS)
             for f in sorted(os.listdir(d)) if f.startswith("SM_") and f.endswith(".fbx")}
    for gone in set(all_["sizes"]) - set(files):
        del all_["sizes"][gone]
    for n in names or [n for n in files if all_["sizes"].get(n, [""])[0] != fingerprint(files[n])]:
        with contextlib.redirect_stdout(io.StringIO()):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.fbx(filepath=files[n])
        bits = []
        for ob in (o for o in bpy.data.objects if o.type == "MESH"):
            ob.data.calc_loop_triangles()
            m = np.array(ob.matrix_world)
            v = np.array([x.co[:] for x in ob.data.vertices]) @ m[:3, :3].T + m[:3, 3]
            bits.append(v[np.array([t.vertices[:] for t in ob.data.loop_triangles])])
        scale = next(o.matrix_world.to_scale()[0] for o in bpy.data.objects if o.type == "MESH")
        t = np.concatenate(bits) * (1, -1, 1)
        if files[n].startswith(PROPS) and (scale < 0.5 or np.ptp(t.reshape(-1, 3), 0).max() < 12):
            t = t * 100.0                                        # (written in metres, or as part of a cube of 1)
        low, high = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
        all_["sizes"][n] = [fingerprint(files[n]), *([round(float(v), 1) for v in c] for c in (low, high))]
        if not shape:
            continue
        cells = set()
        for a, b, c in t:                                         # a dense net of points on every triangle
            k = int(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / (CELL / 2)) + 1
            u, w = (x.ravel() / k for x in np.meshgrid(range(k + 1), range(k + 1)))
            u, w = u[u + w <= 1.0001], w[u + w <= 1.0001]
            cells.update(map(tuple, np.floor((a + np.outer(u, b - a) + np.outer(w, c - a)) / CELL).astype(int).tolist()))
        lo = [min(c[i] for c in cells) for i in range(3)]
        nx, ny, nz = (max(c[i] for c in cells) - lo[i] + 1 for i in range(3))
        raw = bytearray((nx * ny * nz + 7) // 8)
        for c in cells:
            at = ((c[0] - lo[0]) * ny + c[1] - lo[1]) * nz + c[2] - lo[2]
            raw[at >> 3] |= 1 << (at & 7)
        all_["shapes"][n] = {"file": fingerprint(files[n]), "low": lo, "n": [nx, ny, nz], "cells": base64.b64encode(zlib.compress(bytes(raw), 9)).decode()}
        print(f"{n}: {len(cells)} cubes of {CELL:g} cm")
    with open(SHAPES, "w", encoding="utf-8", newline="\n") as f:
        part = [f' "{k}": {{\n' + ",\n".join(f'  "{n}": {json.dumps(v)}' for n, v in sorted(all_[k].items())) + "\n }" for k in ("sizes", "shapes")]
        f.write("{\n" + ",\n".join(part) + "\n}\n")
    print(f"{len(all_['sizes'])} sizes, {len(all_['shapes'])} shapes")
    return 0


def model(name):
    path = os.path.join(PROPS, f"SM_Env_{name}.fbx")
    return path if os.path.exists(path) else os.path.join(ROOT, "ArtSource", "Items", name + ".fbx")


def fingerprint(path):
    with open(path, "rb") as f:
        raw = f.read()
    return raw.split(b"sha256:")[1][:12].decode() if raw.startswith(b"version https://git-lfs") else hashlib.sha256(raw).hexdigest()[:12]


def city():
    sys.path.insert(0, os.path.join(ROOT, "Scripts"))
    with contextlib.redirect_stdout(io.StringIO()):
        import city_plan
        city_plan.build()
    return [Piece(b["name"], b["c"], (b["roll"], b["pitch"], b["yaw"]), [-v / 2 for v in b["s"]], [v / 2 for v in b["s"]]) for b in city_plan.boxes]


def look(level):
    out, people = (city(), []) if level == "city" else pieces(level)
    lines = [f"{p.name} floats at {p.at[0]:.0f}, {p.at[1]:.0f}, {p.at[2]:.0f}: nearest is {n}, {d:.0f} cm away" for p, n, d in floating(out)]
    lines += [f"{p.name} at {p.at[0]:.0f}, {p.at[1]:.0f}, {p.low[2]:.0f} {why}" for p, why in not_lying(out)]
    lines += ways(level, out, people)
    return lines, sum(p.seen for p in out), len(people)


def main():
    if "--shapes" in sys.argv or "--sizes" in sys.argv:
        return measure([a for a in sys.argv[1:] if not a.startswith("-")], "--shapes" in sys.argv)
    levels = sys.argv[1:] or ("breakout", "offshore", "teaser", "city")
    if len(levels) > 1:      # (each in a Python of its own: the level's script leaves its things behind)
        runs = [subprocess.Popen([sys.executable, os.path.abspath(__file__), v]) for v in levels]
        return max([r.wait() for r in runs])
    lines, n, who = look(levels[0])
    print("".join(f"{levels[0]}: {line}\n" for line in lines) + f"looked at {levels[0]}: {n} things, {who} people, {len(lines)} found\n", end="", flush=True)      # (in one piece: four of them write at the same time)
    return 1 if lines else 0


if __name__ == "__main__":
    raise SystemExit(main())
