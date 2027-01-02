"""Looks at the finished city without Unreal: what of its 106,000 pieces hangs in the air, and what stands deep in a wall.

    python Scripts/check_dress.py            (about 12 seconds; part of check.py)

Why: in the first version of the city ceilings hung where a room had fallen in, and furniture stood in walls; in a city of this size
nobody finds that by walking. The sizes come from ArtSource/City/Meshes/meshes.json and from the props of ArtSource/Env.
- floats: a piece that touches nothing that leads down to the ground or to a wall (closer than NEAR).
- in a wall: a thing in a room or on a street that is deeper than DEEP in something solid.
Meant to be so: "dress" in check_accepted.json, with the reason.
"""
import collections
import contextlib
import glob
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from check_level import Piece  # noqa: E402

ART = os.path.join(HERE, "..", "ArtSource")
NEAR, DEEP, CELL = 5.0, 22.0, 400.0
GROWS = ("Grass", "GrassLow", "Grass2", "Weeds", "Litter", "Papers", "Drip", "Line")       # (a tuft of grass in a wall is no mistake)
THINGS = ("Rooms", "Street", "Cars", "Poles")


def props():
    """Size and kind of every prop of ArtSource/Env."""
    out = {}

    def walk(d):
        if isinstance(d, dict):
            if "name" in d and "size" in d:
                out.setdefault(d["name"], d)
                for v in d.get("variants", []):
                    if isinstance(v, dict):
                        out.setdefault(v["name"], d)
            for v in d.values():
                walk(v)
        elif isinstance(d, list):
            for v in d:
                walk(v)
    for f in glob.glob(os.path.join(ART, "Env", "Props", "*.json")):
        with open(f, encoding="utf-8") as fh:
            walk(json.load(fh))
    return out


def size_of(mesh, own, env):
    """Low and high corner seen from its pivot (cm), or None."""
    if not mesh.startswith("Env:"):
        return own[mesh]["size"] if mesh in own else None
    p = env.get(mesh[4:])
    if p is None:
        return None
    if not p.get("real"):
        return (-50, -50, -50), (50, 50, 50)
    (x0, y0, z0), (x1, y1, z1) = p["bounds"]
    return (x0, -y1, z0), (x1, -y0, z1)            # (Blender's y is Unreal's -y)


def look():
    with contextlib.redirect_stdout(io.StringIO()):
        import city_dress
        import city_plan
        city_plan.build()
        D = city_dress.make(city_plan)
    with open(os.path.join(ART, "City", "Meshes", "meshes.json"), encoding="utf-8") as f:
        own = json.load(f)
    env, lines = props(), []
    fixed = [Piece(b["name"], b["c"], (b["roll"], b["pitch"], b["yaw"]), [-v / 2 for v in b["s"]], [v / 2 for v in b["s"]]) for b in city_plan.boxes if b["name"] not in D["drop"]]
    walls = [(p, b["name"] in D["hide"], b["kind"]) for p, b in zip(fixed, (b for b in city_plan.boxes if b["name"] not in D["drop"]))]
    fixed += [Piece("Pavement", ((a + c) / 2, (b + d) / 2, 6), (0, 0, 0), (-(c - a) / 2, -(d - b) / 2, -6), ((c - a) / 2, (d - b) / 2, 6)) for a, b, c, d in D["solid"]]
    art, missing = [], set()
    for (mesh, _wall, group), rows in D["items"].items():
        s = size_of(mesh, own, env) if "/" not in mesh else None
        if s is None:
            missing.add(mesh)
            continue
        for r in rows:
            art.append((Piece(mesh, r[:3], (r[5], r[4], r[3]), [a * k for a, k in zip(s[0], r[6:9])], [a * k for a, k in zip(s[1], r[6:9])]), group))
    lines += [f"{m}: no size known, it can't be checked" for m in sorted(missing) if m != "Heli"]

    def cells(p, n=0.0):
        for i in range(int((p.low[0] - n) // CELL), int((p.high[0] + n) // CELL) + 1):
            for j in range(int((p.low[1] - n) // CELL), int((p.high[1] + n) // CELL) + 1):
                yield i, j
    every = fixed + [p for p, _ in art]
    held = [k < len(fixed) or p.low[2] < NEAR for k, p in enumerate(every)]
    waiting = collections.defaultdict(set)
    for k, ok in enumerate(held):
        if not ok:
            for c in cells(every[k]):
                waiting[c].add(k)
    work = [k for k, ok in enumerate(held) if ok]
    while work:                                    # from what is held to what touches it
        p = every[work.pop()]
        for c in cells(p, NEAR):
            for o in list(waiting.get(c, ())):
                q = every[o]
                if held[o]:
                    waiting[c].discard(o)
                elif all(q.low[i] - NEAR <= p.high[i] and q.high[i] + NEAR >= p.low[i] for i in range(3)) and (p.straight and q.straight or p.gap(q) <= NEAR):
                    held[o] = True
                    waiting[c].discard(o)
                    work.append(o)
    lines += [f"{p.name} floats at {p.pin[0]:.0f}, {p.pin[1]:.0f}, {p.pin[2]:.0f}" for p, ok in zip(every, held) if not ok]

    near = collections.defaultdict(list)
    for p, hidden, kind in walls:
        if not hidden and kind not in ("Street", "Ground") and p.straight and p.high[2] - p.low[2] > 60:
            for c in cells(p):
                near[c].append(p)
    for p, group in art:
        if group in THINGS and p.name not in GROWS:
            worst, what = 0.0, None
            for w in {id(q): q for c in cells(p) for q in near.get(c, ())}.values():
                deep = min(min(p.high[i], w.high[i]) - max(p.low[i], w.low[i]) for i in range(3))
                if deep > max(worst, DEEP) and p.gap(w) <= 0:
                    worst, what = deep, w
            if what:
                lines.append(f"{p.name} at {p.pin[0]:.0f}, {p.pin[1]:.0f}, {p.pin[2]:.0f} stands {worst:.0f} cm deep in {what.name}")
    return lines, len(every)


if __name__ == "__main__":
    found, count = look()
    for line in found:
        print("city: " + line)
    print(f"looked at {count} pieces, {len(found)} found")
