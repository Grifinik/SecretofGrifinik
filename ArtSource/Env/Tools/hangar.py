"""The hangar of Mission 2: two armoured cars, gun racks, open rifle crates (instead of the parked helicopter), and what the people
who work there need.
Adds them to placement.json (group "Hangar") and the invisible blocks that make them solid. Run it again after placement.py:
it first takes its own old entries out. The atlas is Env_Hangar.blend (T_Env_Hangar_*)."""
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "..", "placement.json")
S = np.diag([1.0, -1, 1])                                            # Blender <-> Unreal: y the other way round
UP = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0.0]])                   # (Blender) a rifle upright: muzzle up, sights to the wall
LIE = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.0]])                 # (Blender) a rifle on its side


def matrix(roll, pitch, yaw):
    """Unreal's FRotator as columns X, Y, Z"""
    r, p, y = (math.radians(a) for a in (roll, pitch, yaw))
    sr, cr, sp, cp, sy, cy = math.sin(r), math.cos(r), math.sin(p), math.cos(p), math.sin(y), math.cos(y)
    return np.array([[cp * cy, cp * sy, sp], [sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp],
                     [-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp]]).T


def rotator(m):
    """The other way (FMatrix::Rotator)."""
    x, y, z = m.T
    pitch, yaw = math.atan2(x[2], math.hypot(x[0], x[1])), math.atan2(x[1], x[0])
    if math.hypot(x[0], x[1]) < 1e-6:
        yaw = 0.0
    side = matrix(0, math.degrees(pitch), math.degrees(yaw))[:, 1]
    r = [round(math.degrees(a), 3) + 0.0 for a in (math.atan2(z @ side, y @ side), pitch, yaw)]
    assert np.abs(matrix(*r) - m).max() < 1e-3, (r, m)
    return r


extras, solid = [], []


def put(m, x, y, z=0.0, yaw=0.0, at=(0, 0, 0), turn=np.eye(3), scale=(1, 1, 1)):
    """at, turn: place in the space of a bigger piece that stands at x, y with this yaw (Blender axes)"""
    w = matrix(0, 0, yaw)
    p = np.array([x, y, z]) + w @ (S @ np.array(at, float))
    extras.append({"m": m, "loc": [round(float(v), 2) for v in p], "rot": rotator(w @ (S @ turn @ S)),
                   "scale": list(scale), "group": "Hangar"})


def block(x, y, yaw, size, at=(0, 0)):
    p = np.array([x, y, size[2] / 2.0]) + matrix(0, 0, yaw) @ np.array([at[0], at[1], 0.0])
    solid.append({"loc": [round(float(v), 1) for v in p], "yaw": yaw, "size": list(size), "group": "Hangar"})


def car(x, y, yaw):
    put("ArmoredCar", x, y, 0, yaw)
    block(x, y, yaw, (640, 250, 215))


def rack(x, y, yaw, slots):
    put("GunRack", x, y, 0, yaw)
    for i in slots:
        put("SM_Rifle_Faction", x, y, 0, yaw, (-84 + 24 * i - 0.9, 1.0, 45.2), UP)
    block(x, y, yaw, (200, 46, 150))


def crate(x, y, yaw):
    put("RifleCrate", x, y, 0, yaw)
    for side in (-13, 9):
        put("SM_Rifle_Faction", x, y, 0, yaw, (-14, side, 30), LIE)
    block(x, y, yaw, (132, 62, 60))


def ammo(x, y, yaw):
    put("AmmoBox", x, y, 30, yaw, scale=(0.6, 0.9, 0.6))
    block(x, y, yaw, (60, 90, 60))


car(-350, 1550, -90)
car(150, 1550, -88.5)
rack(585, 2166, 180, (0, 1, 2, 4, 5, 6, 7))
rack(790, 2166, 180, (0, 1, 3, 4, 5, 7))
crate(-100, 1700, 90)
crate(345, 2135, 180)
ammo(-100, 1560, 8)
ammo(445, 2125, 90)

# for the people at work (WORKERS in build_offshore.py): the rifle before the armourer on the bench, the mechanic's tools
put("SM_Rifle_Faction", 1276, 1618, 95.7, -98, turn=LIE.T)           # (on its other side: as he was made over it)
put("SM_Toolbox", 356, 1662, 0, 78)

if __name__ == "__main__":
    with open(FILE, encoding="utf-8") as f:
        P = json.load(f)
    o = P["offshore"]
    for k, new in (("extras", extras), ("solid", solid)):
        o[k] = [e for e in o[k] if e.get("group") != "Hangar"] + new
    for e in o["extras"] + o["decals"]:      # the poster that would hang behind the first rack: a bit further right
        if (e.get("m") == "PosterFrame" or e.get("t") == "Poster_6") and e["loc"] == [605.0, 2190, 182]:
            e["loc"] = [935.0, 2190, 182]
    with open(FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(P, f, indent=0)
    print(len(extras), "pieces,", len(solid), "blocks")
    for e in extras:
        print(e["m"], e["loc"], e["rot"])
