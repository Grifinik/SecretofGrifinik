"""Looks for the mistakes that came back again and again while this game was built, before they are saved or uploaded.

    python Scripts/check.py                    everything except the models (about 15 seconds, needs only Python)
    python Scripts/check.py colors names       only these checks
    python Scripts/check.py --list             what is checked, and what went wrong before
    python Scripts/check_models.py Enemy       the models (needs Blender's Python, see that file)

It runs by itself: every `git commit` starts it (only the checks whose files changed; running this file once in a
clone installs that), and GitHub starts all of it after every upload (.github/workflows/checks.yml).

A finding stops the commit. Mend the mistake. Only when it is meant to be so: put it into Scripts/check_accepted.json with
a reason that somebody else can understand later. Never leave a check out to get a commit through.
"""

import ast
import concurrent.futures
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tokenize
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TEXT = (".py", ".ps1", ".sh", ".md", ".json", ".ini", ".cpp", ".h", ".cs", ".yml", ".txt", ".uproject")
os.environ["PYTHONUTF8"] = "1"   # (for the scripts started from here: Windows reads files in another alphabet)
CHECKS = {}   # name: (function, which changed files start it in the commit hook, what it looks for)


def check(name, paths, what):
    def put(f):
        CHECKS[name] = (f, re.compile(paths), what)
        return f
    return put


def git(*args):
    return subprocess.run(["git", "-C", ROOT, "-c", "core.quotepath=off", *args], capture_output=True, encoding="utf-8",
                          errors="replace", check=True).stdout


def tracked():
    """Every file that git knows, with the next commit's new ones: what is not in here exists only on this computer."""
    if not hasattr(tracked, "files"):
        tracked.files = {}
        for line in git("ls-files", "-s").splitlines():
            head, path = line.split("\t", 1)
            tracked.files[path] = head.split()[1]
    return tracked.files


LATER = set()   # in the commit hook: what was changed again after "git add". The commit gets the version from before


def data(path):
    if path in LATER:
        return subprocess.run(["git", "-C", ROOT, "show", ":" + path], capture_output=True, check=True).stdout
    try:
        with open(os.path.join(ROOT, path), "rb") as f:
            return f.read()
    except FileNotFoundError:   # (deleted, not committed yet)
        return None


def read(path):
    raw = data(path)   # (Windows may save a file in its own letters: the syntax check says so)
    return None if raw is None else raw.decode("utf-8-sig", "replace").replace("\r\n", "\n")


def accepted(name):
    return json.loads(read("Scripts/check_accepted.json")).get(name, {})


def line_of(text, at):
    return text.count("\n", 0, at) + 1


# ------------------------------------------------------------------------------------------------ colours
@check("colors", r"\.py$", "red and blue swapped: unreal.Color takes its plain numbers as blue, green, red. "
       "Happened to Mission 1's lights (12 Dec 2026) and to the orange glow of Grifinik's army, which came out light blue")
def colors():
    for path in tracked():
        if not path.endswith(".py"):
            continue
        text = read(path)
        if not text or "Color(" not in text:
            continue
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue   # (the check "syntax" says so)
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "Color" and n.args \
                    and isinstance(n.func.value, ast.Name) and n.func.value.id in ("unreal", "ue"):
                yield f"{path}:{n.lineno}: unreal.Color with plain numbers swaps red and blue. Write unreal.Color(r=.., g=.., b=.., a=..)"


# ------------------------------------------------------------------------------------------------ C++ names
# members of Unreal's own classes that our code may not use again for a parameter or a local variable
INHERITED = {"A": {"Tags", "Owner", "Role", "Instigator", "Children", "Layers", "InputComponent", "RootComponent"},
             "U": set()}
WIDGET = {"Slot", "Visibility", "Cursor", "Navigation", "RenderTransform", "WidgetTree", "ColorAndOpacity", "Padding"}
KEYWORDS = set("return else delete new case goto typename using typedef throw if while for switch do namespace class struct enum "
               "template public private protected friend operator sizeof co_return break continue".split())
TYPE = r"(?:const\s+|static\s+|constexpr\s+|inline\s+|volatile\s+|mutable\s+)*[A-Za-z_][\w:]*(?:<[^;{}()]*>)?(?:\s*::\s*\w+)?(?:\s*const)?[\s*&]+(?:const\s+)?"


def clean_cpp(text):
    """Comments, strings and preprocessor lines become blanks (every character keeps its place)."""
    blank = lambda m: re.sub(r"[^\n]", " ", m.group(0))
    text = re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', blank, text, flags=re.S)
    return re.sub(r"^[ \t]*#(?:[^\n\\]|\\.|\\\n)*", blank, text, flags=re.M)


def closing(text, at):
    """The place of the bracket that closes the one at `at`."""
    pair = {"{": "}", "(": ")"}[text[at]]
    depth = 0
    for m in re.compile(re.escape(text[at]) + "|" + re.escape(pair)).finditer(text, at):
        depth += 1 if m.group(0) == text[at] else -1
        if not depth:
            return m.start()
    return len(text)


def split_commas(s):
    out, depth, cur = [], 0, ""
    for c in s:
        depth += (c in "(<{[") - (c in ")>}]")
        if c == "," and depth <= 0:
            out.append(cur)
            cur = ""
        else:
            cur += c
    return out + [cur] if cur.strip() else out


def declared(statement):
    """The names that one statement such as `const double A = 1.0, B = 2.0` makes."""
    statement = re.sub(r"\b(?:UPROPERTY|UMETA|GENERATED_BODY|UFUNCTION)\s*\((?:[^()]|\([^()]*\))*\)", " ", statement).strip()
    first, *more = split_commas(statement) or [""]
    m = re.match(r"(?:\w+\s*:\s*(?!:))?" + TYPE + r"([A-Za-z_]\w*)\s*(?:\[[^\]]*\]\s*)*(?:$|=|\{|\(|:(?!:))", first.strip())
    if not m or m.group(1) in KEYWORDS or re.match(r"(?:%s)\b" % "|".join(KEYWORDS), first.strip()):
        return []
    return [m.group(1)] + [x.group(1) for x in (re.match(r"[\s*&]*([A-Za-z_]\w*)\s*(?:\[[^\]]*\]\s*)*(?:$|=|\{)", y) for y in more) if x]


def parameters(s):
    out = []
    for p in split_commas(s):
        m = re.search(r"[\s*&>]([A-Za-z_]\w*)\s*(?:\[[^\]]*\])?\s*$", re.sub(r"=.*$", "", p, flags=re.S))
        if m and m.group(1) not in ("const", "override", "int", "double", "float", "bool"):
            out.append(m.group(1))
    return out


def scan(path, text, top, members, bodies, bases, static):
    """Fills: static = {(class, function)} without an object of their own, top[name] = [(path, line, what)] for everything that the whole module sees, members[class], bases[class] and
    bodies = [(path, line, class or None, function, parameters, the text of the body)]."""
    code = clean_cpp(text)

    def walk(a, b, klass):
        i = start = a
        while i < b:
            c = code[i]
            if c == "(":
                i = closing(code, i) + 1
                if re.search(r"\b(?:UPROPERTY|UFUNCTION|UCLASS|USTRUCT|UENUM|GENERATED_BODY|IMPLEMENT_\w+|DEFINE_LOG_CATEGORY\w*|"
                             r"DECLARE_\w+)\s*\($", code[start:code.find("(", start) + 1]):
                    start = i
                continue
            if c == ";":
                s = code[start:i]
                if klass and (m := re.search(r"\bstatic\b[^()]*?(\w+)\s*\(", s)):
                    static.add((klass, m.group(1)))
                if "(" not in re.sub(r"=.*", "", s, flags=re.S) or "=" in s.split("(")[0]:
                    for n in declared(re.sub(r"^\s*(?:public|private|protected)\s*:", "", s)):
                        if klass:
                            members.setdefault(klass, set()).add(n)
                        elif not re.search(r"\bextern\b", s):
                            top.setdefault(n, []).append((path, line_of(code, start + len(s) - len(s.lstrip())), "value"))
                start = i + 1
            elif c == "{":
                head, end = code[start:i], closing(code, i)
                head = re.sub(r"^\s*(?:(?:public|private|protected)\s*:\s*)+", "", head)
                m = re.search(r"\b(class|struct|namespace|enum)\b(?:\s+class)?\s*(?:[A-Z_]+_API\s+)?(\w*)([^()]*)$", head)
                if m and "(" not in head.split(m.group(1))[-1]:
                    kind, name = m.group(1), m.group(2)
                    if kind == "namespace":
                        if not name:
                            walk(i + 1, end, None)
                    elif kind in ("class", "struct"):
                        if not klass and path.endswith(".cpp"):
                            top.setdefault(name, []).append((path, line_of(code, i), "type"))
                        bases[name] = re.findall(r"(?:public|protected|private)\s+(\w+)", m.group(3))
                        walk(i + 1, end, name)
                elif "(" in head and "=" not in head.split("(")[0]:
                    o = head.index("(")
                    f = re.search(r"(?:(\w+)\s*::\s*)?(~?\w+)\s*$", head[:o])
                    if f:
                        args = head[o + 1:closing(head, o)]
                        own = f.group(1) or klass
                        if not own:
                            kinds = tuple(re.sub(r"\s*\b\w+\s*$", "", re.sub(r"=.*$", "", p, flags=re.S).strip()) for p in split_commas(args))
                            top.setdefault(f.group(2), []).append((path, line_of(code, i), f"function({', '.join(kinds)})"))
                        if klass and re.search(r"\bstatic\b", head[:o]):
                            static.add((klass, f.group(2)))
                        bodies.append((path, line_of(code, i), own, f.group(2), parameters(args), code[i + 1:end]))
                elif "=" in head or re.search(r"\w\s*$", head):   # a value with { }: read on to its ;
                    i = end + 1
                    continue
                i = start = end + 1
                continue
            i += 1

    walk(0, len(code), None)


@check("names", r"^Source/.*\.(?:cpp|h)$", "two C++ names that clash: on the PC Unreal compiles all .cpp files as one, and a local "
       "variable must not have the name of a member. Stopped the build on the PC several times (Gap, Strip, 1 Jan 2027)")
def names():
    top, members, bodies, bases, static = {}, {}, [], {}, set()
    for path in tracked():
        if path.startswith("Source/") and path.endswith((".cpp", ".h")):
            text = read(path)
            if text:
                scan(path, text, top, members, bodies, bases, static)
    for n, where in sorted(top.items()):
        for i, (p, l, kind) in enumerate(where):
            for p2, l2, kind2 in where[i + 1:]:
                if p != p2 and not (kind != kind2 and kind.startswith("function") and kind2.startswith("function")):
                    yield f"{p2}:{l2}: the name {n} exists already in {p}:{l}. All .cpp files are compiled as one: give it a name of its own"

    def inherited(k):
        out, todo = {}, [k]
        while todo:
            c = todo.pop()
            out.update({n: c for n in members.get(c, ())})
            for b in bases.get(c, []):
                todo.append(b)
                if b not in bases:
                    out.update({n: b for n in (WIDGET if "Widget" in b else INHERITED.get(b[:1], ()))})
        return out

    for path, line, own, function, args, body in bodies:
        mine = inherited(own) if own and (own, function) not in static else {}
        here = [(n, line) for n in args]
        for m in re.finditer(r"(?:^|[;{}(])\s*(" + TYPE + r")([A-Za-z_]\w*)\s*(?==[^=]|;|\{|:[^:])", body):
            if m.group(2) not in KEYWORDS and m.group(1).split()[0].rstrip("*&") not in KEYWORDS:
                here.append((m.group(2), line + body.count("\n", 0, m.start(2))))
        for n, l in here:
            if n in mine:
                yield f"{path}:{l}: {n} is also a member of {mine[n]}. Unreal's compiler refuses that: use another name here"
            for p2, l2, kind in top.get(n, []):
                if kind == "value":
                    yield f"{path}:{l}: {n} is also a constant in {p2}:{l2}. Unreal's compiler refuses that: give the constant a name of its own"


# ------------------------------------------------------------------------------------------------ files
@check("syntax", r"\.(?:py|json|uproject)$", "a script or a list that can't even be read")
def syntax():
    for path in tracked():
        if not path.endswith((".py", ".json", ".uproject")) or (raw := data(path)) is None:   # (as bytes, to find what isn't UTF-8)
            continue
        if path.endswith(".py"):
            try:
                raw.decode(tokenize.detect_encoding(io.BytesIO(raw).readline)[0])   # (compile lets wrong letters in a comment pass, a start doesn't)
                compile(raw, path, "exec", dont_inherit=True)
            except SyntaxError as e:
                yield f"{path}:{e.lineno or 1}: {e.msg}"
            except UnicodeDecodeError as e:
                yield f"{path}:{raw.count(10, 0, e.start) + 1}: isn't saved as UTF-8, Python won't start it"
        elif not raw.startswith(b"version https://git-lfs"):
            try:
                json.loads(raw)
            except ValueError as e:
                yield f"{path}: {e}"


@check("leftovers", r".", "throwaway files, and paths that exist on one computer only. The level's checking script pointed into a "
       "scratch folder that was gone, and _peek_heli.py stayed here for ten days although it said 'delete before committing'")
def leftovers():
    known = accepted("leftovers")
    for path in tracked():
        name = path.rsplit("/", 1)[-1]
        if path in known:
            continue
        if re.search(r"\.(?:blend\d|orig|rej|bak|tmp|pyc|log)$", name) or re.match(r"Scripts/_|.*/(?:tmp|scratch)_", path):
            yield f"{path}: looks like a throwaway file. Take it out again: git rm --cached \"{path}\""
        elif path.endswith(TEXT) and (text := read(path)):
            m = re.search(r"/tmp/claude-|/home/(?:user|claude)/|/root/|[A-Za-z]:[\\/]+Users[\\/]+\w+", text)
            if m and path != "Scripts/check.py":
                yield f"{path}:{line_of(text, m.start())}: {m.group(0)}... exists on one computer only. Work it out from __file__, or take it as an argument"


@check("lfs", r".", "big files that went into git itself and not into Git LFS, or the other way round")
def lfs():
    known = accepted("lfs")
    files = tracked()
    rules = [line.split()[0] for line in (read(".gitattributes") or "").splitlines() if "filter=lfs" in line]
    ends = tuple(r[1:] for r in rules if r.startswith("*."))
    sizes = {}
    p = subprocess.run(["git", "-C", ROOT, "cat-file", "--batch-check=%(objectname) %(objectsize)"], input="\n".join(files.values()),
                       capture_output=True, text=True, check=True)
    for line in p.stdout.splitlines():
        oid, size = line.split()
        sizes[oid] = int(size) if size.isdigit() else 0   # ("missing": a clone without all files)
    for path, oid in files.items():
        if path in known:
            continue
        if path.lower().endswith(ends):
            if sizes[oid] > 400:
                yield f"{path}: is not in Git LFS ({sizes[oid] // 1024} KB in git itself). Run: git lfs install, then git add --renormalize \"{path}\""
        elif sizes[oid] > 3_000_000:
            yield f"{path}: {sizes[oid] / 1e6:.1f} MB in git itself. Add its ending to .gitattributes (Git LFS) first"


@check("imports", r"^ArtSource/|^Scripts/(?:import_|check_imports|fbx_info|bo_lib)", "files that an import into Unreal needs and nobody uploaded. "
       "Characters came into the game without a face because one picture was missing")
def imports():
    import concurrent.futures
    todo = sorted(p for p in tracked() if re.fullmatch(r"Scripts/import_\w+\.py", p))
    with concurrent.futures.ThreadPoolExecutor() as pool:
        runs = list(pool.map(lambda p: subprocess.run([sys.executable, os.path.join(ROOT, "Scripts", "check_imports.py"), p], capture_output=True,
                                                      encoding="utf-8", errors="replace"), todo))
    lower = {p.lower(): p for p in tracked()}
    for path, run in zip(todo, runs):
        try:
            out = json.loads(run.stdout.splitlines()[-1])
        except (IndexError, ValueError):
            yield f"{path}: could not be tried: {run.stderr.strip()[-600:]}"
            continue
        for e in out["broken"]:
            yield f"{path}: {e}"
        for f in out["files"]:
            if f in tracked():
                continue
            if f.lower() in lower:
                yield f"{path}: asks for {f}, but the file is called {lower[f.lower()]} (big and small letters differ)"
            elif os.path.isfile(os.path.join(ROOT, f)):
                yield f"{path}: needs {f}, which exists only on this computer. Add it: git add \"{f}\""
            else:
                yield f"{path}: needs {f}, which does not exist"


# ------------------------------------------------------------------------------------------------ levels
@check("furniture", r"^Scripts/(?:build_(?:breakout|offshore)|bo_lib|env_art)|^ArtSource/Env/", "furniture that turns back into gray boxes, "
       "because the numbers in the labels moved and placement.json no longer finds them (315 pieces on 23 Dec, 75 on 29 Dec 2026)")
def furniture():
    import tempfile
    tool = os.path.join(ROOT, "ArtSource", "Env", "Tools", "mock_dress.py")
    known = set(accepted("furniture"))
    with tempfile.TemporaryDirectory() as d:
        runs = {m: subprocess.Popen([sys.executable, tool, m, os.path.join(d, m + ".json")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    encoding="utf-8", errors="replace") for m in ("breakout", "offshore")}
        outs = {m: p.communicate()[0] for m, p in runs.items()}
    for m, out in outs.items():
        where = f"Scripts/build_{m}.py"
        if runs[m].returncode or "level built:" not in out:
            yield f"{where}: does not run through: {out.strip()[-500:]}"
            continue
        for line in out.splitlines():
            got = re.search(r"labels of placement\.json are not in the level.*?: (\[.*\])", line)
            if got:
                gone = [x for x in ast.literal_eval(got.group(1)) if x not in known]
                count = int(re.search(r"(\d+) labels", line).group(1))
                if gone or count > len(known):
                    yield (f"{where}: {count} labels of ArtSource/Env/placement.json are no longer in the level, so these pieces lose their models: "
                           f"{gone[:8]}. New things belong at the end of the list, or run the tools in ArtSource/Env/Tools again")
            elif re.match(r"\s*(?:ERR|error:)", line):   # (what the level script itself complains about: ways, hiding spots, rooms)
                yield f"{where}: {line.strip()[:300]}"


@check("ways", r"^Scripts/(?:build_breakout|bo_lib)|^ArtSource/Env/Tools/mock", "something that stands in a doorway or in the way of the story in Mission 1. "
       "A cabinet stood in the doorway of SCP-682's chase from 23 to 29 Dec 2026, until somebody played it")
def ways():
    run = subprocess.run([sys.executable, os.path.join(ROOT, "ArtSource", "Env", "Tools", "mock_ways.py")], capture_output=True, encoding="utf-8",
                         errors="replace")
    if "ways checked" not in run.stdout:
        yield f"Scripts/build_breakout.py: does not run through: {(run.stdout + run.stderr).strip()[-500:]}"
    for line in run.stdout.splitlines():
        if line.startswith("IN THE WAY: "):
            yield f"Scripts/build_breakout.py: {line[12:]}"
        elif line.startswith("BROKEN: "):
            yield f"Scripts/build_breakout.py: {line[8:]}"


@check("city", r"^Scripts/city_plan\.py$|^Docs/Mission3/", "a way through Mission 3's city where the player gets stuck")
def city():
    run = subprocess.run([sys.executable, os.path.join(ROOT, "Scripts", "city_plan.py")], capture_output=True, encoding="utf-8", errors="replace")
    if run.returncode:
        bad = [line.strip() for line in run.stdout.splitlines() if "MISTAKE" in line or "in the way at" in line or "at height" in line]
        for line in bad[:10] or [(run.stdout[-300:] + run.stderr[-500:]).strip()]:
            yield f"Scripts/city_plan.py: {line}"


@check("fight", r"^Scripts/(?:city_plan|street_fight)|^Docs/Mission3/", "somebody of the fight you see from the school's window who stands in a wall, can't "
       "be seen, or shoots through his own people (29 such places in its first plan, 1 Jan 2027)")
def fight():
    run = subprocess.run([sys.executable, os.path.join(ROOT, "Scripts", "street_fight.py")], capture_output=True, encoding="utf-8", errors="replace")
    if run.returncode or "all is well" not in run.stdout:
        for line in [v for v in run.stdout.splitlines() if v.startswith("WRONG")][:12] or [(run.stdout[-300:] + run.stderr[-500:]).strip()]:
            yield f"Scripts/street_fight.py: {line}"


@check("levels", r"^Scripts/(?:build_(?:breakout|offshore|city)|bo_lib|env_art|city_plan|check_level|check_shapes)|^ArtSource/(?:Env|Items)/|^Docs/Mission3/|"
       r"^ArtSource/.*\.json$", "things and guns that hang in the air, people who stand in a wall or walk through one. Alex saw rifles that floated on backs and "
       "soldiers who ran into the hangar's wall (29 Dec 2026)")
def levels():
    known = accepted("levels")
    run = subprocess.run([sys.executable, os.path.join(ROOT, "Scripts", "check_level.py")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         encoding="utf-8", errors="replace")
    if len(re.findall(r"(?m)^looked at \w+: [1-9]", run.stdout)) < 4:
        yield f"Scripts/check_level.py: does not run through: {run.stdout.strip()[-700:]}"
    for line in run.stdout.splitlines():
        if re.match(r"(?:breakout|offshore|teaser|city): ", line) and not any(line.startswith(k) for k in known):
            yield line


@check("dress", r"^Scripts/(?:city_(?:plan|dress)|check_dress|build_city)|^ArtSource/(?:Env|City)/.*\.json$|^Docs/Mission3/", "pieces of the city that hang in "
       "the air or stand in a wall: ceilings over a fallen room, furniture half in the next house (113,000 pieces, 1 Jan 2027)")
def dress():
    known = accepted("dress")
    run = subprocess.run([sys.executable, os.path.join(ROOT, "Scripts", "check_dress.py")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         encoding="utf-8", errors="replace")
    if not re.search(r"(?m)^looked at [1-9]\d{4,} pieces", run.stdout):
        yield f"Scripts/check_dress.py: does not run through: {run.stdout.strip()[-700:]}"
    for line in run.stdout.splitlines():
        if line.startswith("city: ") and not any(line.startswith("city: " + k) for k in known):
            yield line


@check("models", r"^ArtSource/(?:.*(?:SKM_|/A_)[^/]*\.fbx|Anims/[^/]*\.json)$|^Scripts/check_models\.json$", "a changed model or pose that nobody looked at while "
       "it moves: clothes through clothes, holes at the armpits, legs through legs, an arm through the own chest. The most frequent mistake of all")
def models():
    """Only on a commit: a changed model must have been measured, and measured after the change (check_models.py keeps its fingerprint)."""
    seen = json.loads(read("Scripts/check_models.json") or "{}")
    files, known = tracked(), accepted("models")
    for path in files:
        if path in known or not re.search(CHECKS["models"][1], path) or not re.search(r"/v2/SKM_\w+_v2\.fbx$|^ArtSource/[^/]+/SKM_(?:SCP682|TentacleMonster)\.fbx$|/A_\w+\.fbx$", path):
            continue
        name = path.split("/")[1]
        blob = subprocess.run(["git", "-C", ROOT, "cat-file", "-p", files[path]], capture_output=True, text=True, errors="replace").stdout if name else ""
        m = re.search(r"oid sha256:(\w{12})", blob)
        if m and seen.get(name, {}).get("files", {}).get(path.split("/", 2)[2]) != m.group(1):
            yield f"{path}: changed, but nobody measured it while it moves. Run Scripts/check_models.py {name} (in the cloud; its first lines say how) and commit check_models.json too"
    for path in files:
        if not re.match(r"ArtSource/Anims/[^/]*\.json$", path):
            continue
        changed, new, people = [], [], set()
        for anim, a in json.loads(read(path) or "{}").get("anims", {}).items():
            # (the same fingerprint as anim_print() in check_models.py)
            now = hashlib.sha256(json.dumps([a["rot"], a["pelvis_cm"]], sort_keys=True).encode()).hexdigest()[:12]
            who = {name: r["files"]["Anims/" + anim] for name, r in seen.items() if "Anims/" + anim in r["files"]}
            old = [name for name, was in who.items() if was != now]
            people.update(old)
            (changed if old else [] if who else new).append(anim)
        for some, what, todo in ((changed, "changed", f"Run Scripts/check_models.py {' '.join(sorted(people))}"),
                                 (new, "new", "Write who plays it into PLAYS in Scripts/check_models.py, run that script for them")):
            if some:
                yield (f"{path}: {', '.join(some[:4])}{f' and {len(some) - 4} more' if len(some) > 4 else ''}: {what}, but nobody measured whether hands or arms go "
                       f"through the own body in it. {todo} (in the cloud; its first lines say how) and commit check_models.json too")


# ------------------------------------------------------------------------------------------------ running
def install():
    """Every `git commit` in this clone starts the checks from now on. (Not with core.hooksPath: Git LFS has its own hooks.)"""
    if os.environ.get("CI"):
        return
    try:
        hooks = os.path.join(ROOT, git("rev-parse", "--git-path", "hooks").strip())
        if not os.path.abspath(hooks).startswith(os.path.abspath(os.path.join(ROOT, git("rev-parse", "--git-common-dir").strip()))):
            print("(the commit hook is not installed: this computer keeps its git hooks somewhere else)")
            return
        os.makedirs(hooks, exist_ok=True)
        for name in ("pre-commit", "pre-merge-commit"):
            source, target = os.path.join(ROOT, "Scripts", "git_hook.sh"), os.path.join(hooks, name)
            if os.path.exists(target):
                with open(target, encoding="utf-8", errors="replace") as f:
                    old = f.read()
                if old == read("Scripts/git_hook.sh") and os.access(target, os.X_OK):
                    continue
                if "check.py" not in old:
                    print(f"(there is another {name} hook already, left as it is: {target})")
                    continue
            shutil.copyfile(source, target)
            os.chmod(target, os.stat(target).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            print(f"(installed: git now runs these checks before every commit, {name})")
    except (OSError, subprocess.CalledProcessError) as e:
        print(f"(the commit hook could not be installed: {e})")


def main(args):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if "--list" in args:
        for name, (_f, _paths, what) in CHECKS.items():
            print(f"{name:10} {what}")
        return 0
    only = [a for a in args if not a.startswith("-")]
    unknown = [a for a in only if a not in CHECKS]
    if unknown:
        print(f"no such check: {', '.join(unknown)}. There are: {', '.join(CHECKS)}")
        return 2
    todo = only or list(CHECKS)
    if "--hook" in args:
        changed = git("diff", "--cached", "--name-only").splitlines()
        LATER.update(git("diff", "--name-only").splitlines())
        if both := sorted(LATER & set(changed)):
            print(f"(changed again after git add: {', '.join(both[:5])}{' ...' if len(both) > 5 else ''}. The commit gets the older version, and that one is "
                  "checked here. Only furniture, ways, imports, city and levels start the scripts as they are now)")
        todo = [n for n in CHECKS if any(CHECKS[n][1].search(p) for p in changed) or any(p.startswith("Scripts/check") for p in changed)]
    else:
        install()
    def one(name):
        t = time.time()
        return list(dict.fromkeys(CHECKS[name][0]())), time.time() - t
    bad = 0
    tracked()
    with concurrent.futures.ThreadPoolExecutor(4) as pool:       # (side by side: most of them wait for a script they started)
        for name, (found, sec) in zip(todo, pool.map(one, todo)):
            bad += len(found)
            print(f"{'ok  ' if not found else 'STOP'} {name:10} {sec:4.1f} s" + (f"   {len(found)} found" if found else ""), flush=True)
            for line in found[:25]:
                print("       " + line)
            if len(found) > 25:
                print(f"       ... and {len(found) - 25} more")
            if found:
                print(f"     Why: {CHECKS[name][2]}.")
    if bad:
        print(f"\n{bad} problem(s). Mend them. Only if something is meant to be so, write it with its reason into Scripts/check_accepted.json.")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
