"""Used by check.py: runs one import script against a pretend Unreal and says which files it asks for.

    python Scripts/check_imports.py Scripts/import_characters.py      -> one line of JSON: {"files": [...], "broken": [...]}

Nothing is imported and nothing is written. So the list of needed files is always the one of the real script.
"""

import builtins
import json
import os
import sys
import traceback

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SCRIPT = os.path.join(ROOT, *sys.argv[1].split("/"))
ASKED, BROKEN = set(), []

with open(os.path.join(ROOT, "ArtSource", "Env", "Tools", "mock.py"), encoding="utf-8") as _f:
    exec(compile(_f.read().split("which,out=sys.argv[1:3]")[0], "mock.py", "exec"))   # Any_, U (the pretend module) ...


class Yes(type):
    """Classes that everything belongs to: each `isinstance(asset, unreal.StaticMesh)` is true."""
    def __instancecheck__(cls, o):
        return o is not None


for _n in ("Texture2D", "SkeletalMesh", "StaticMesh", "AnimSequence", "Material", "MaterialInstanceConstant", "Skeleton", "PhysicsAsset",
           "Blueprint", "SoundWave", "MaterialFunction"):
    setattr(U, _n, Yes(_n, (), {"__getattr__": lambda s, k: Any_(k)}))
Any_._b = lambda s, *a: s
for _k in "add radd sub rsub mul rmul truediv rtruediv neg floordiv mod pow rpow pos matmul and or invert".split():
    setattr(Any_, f"__{_k}__", Any_._b)
Any_.__format__ = lambda s, f: "0"
Any_.__abs__ = Any_.__round__ = lambda s, *a: 0.0
Any_.__index__ = lambda s: 0
Any_.__contains__ = lambda s, x: True
Any_.__hash__ = lambda s: id(s)
Any_.__eq__ = lambda s, o: s is o


class Task(Any_):
    def set_editor_property(self, k, v):
        if k == "filename":
            ASKED.add(str(v))
        self._p[k] = v

    def get_editor_property(self, k):
        return [f"{self._p.get('destination_path')}/{self._p.get('destination_name')}"] if k == "imported_object_paths" else Any_(k)


U.AssetImportTask = lambda: Task("task")
U.log = U.log_warning = lambda m: None


def log_error(m):
    """Its complaints about the pretend meshes mean nothing. But a wrong name in the script is a real mistake."""
    m = str(m)
    if "NameError" in m or "UnboundLocalError" in m or "ImportError" in m or "ModuleNotFoundError" in m:
        BROKEN.append(next(x for x in reversed(m.splitlines()) if "Error" in x).strip()[:300])


U.log_error = log_error
_isfile, _open = os.path.isfile, builtins.open


def isfile(p):
    if "ArtSource" in str(p):
        ASKED.add(str(p))
        return True
    return _isfile(p)


os.path.isfile = isfile
os.makedirs = lambda *a, **k: None
builtins.open = lambda p, mode="r", *a, **k: _open(os.devnull if set(mode) & set("wax") else p, mode, *a, **k)
sys.path.insert(0, os.path.join(ROOT, "Scripts"))
import fbx_info  # noqa: E402

fbx_info.read = lambda p, *a: (ASKED.add(str(p)), (Any_("node"), [100.0, 100.0, 100.0]))[1]
os.environ["BREAKOUT_PHASE"] = "all"
sys.argv = [SCRIPT]
_out = sys.stdout
sys.stdout = _open(os.devnull, "w")
try:
    with _open(SCRIPT, encoding="utf-8") as _f:
        exec(compile(_f.read(), SCRIPT, "exec"), {"__name__": "__main__", "__file__": SCRIPT})
except SystemExit:
    pass
except BaseException:
    BROKEN.append("does not run through: " + traceback.format_exc().strip()[-500:])
sys.stdout = _out
FILES = sorted({os.path.relpath(p, ROOT).replace("\\", "/") for p in ASKED})
if not FILES and not BROKEN:
    BROKEN.append("asks for no file at all (was the pretend Unreal not good enough?)")
print(json.dumps({"files": FILES, "broken": BROKEN}))
