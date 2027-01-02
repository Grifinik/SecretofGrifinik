"""Builds the effects and the placeholder sounds for Mission 1 "The Breakout".

Run it FIRST with Scripts/run_build.ps1 build_fx  (the Blueprints use what it makes).

What it makes:
  /Game/Breakout/FX/NS_ArmyAura    Niagara particle aura for Grifinik's army: small glowing motes that
                                   float up around a body. Its colour is the user parameter "AuraColor"
                                   (orange by default). The villain's army can use the same system with red:
                                   NiagaraComponent -> Set Color Parameter "AuraColor".
  /Game/Breakout/Audio/S_*         PLACEHOLDER sounds, generated from maths in this script (no recordings):
                                   muffled gunfire, gunshot, muffled alarm, revival glow, shadow, phone ring,
                                   elevator hum and ding, body thud, 682 roar, glass smash,
                                   the player's scared breathing and pounding heart, 682 sniffing.
                                   Replace them with real sounds later (keep the names, or change the paths
                                   at the top of build_gameplay.py).

This script does not delete anything. Running it again updates the aura and imports only the sounds
that are missing (set BREAKOUT_FX_REIMPORT=1 to re-import all of them).
"""

import json
import math
import os
import random
import struct
import sys
import wave

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bo_lib as L  # noqa: E402
from bo_lib import log, err  # noqa: E402

REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "build_fx_report.txt")
WAV_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "GeneratedSounds"))

AURA_NAME = "NS_ArmyAura"
AURA_ORANGE = {"r": 6.0, "g": 2.4, "b": 0.35, "a": 1.0}   # > 1 = glows (bloom)

RATE = 22050

# ---------------------------------------------------------------------------
# Niagara aura (built with Epic's NiagaraToolsets plugin, see the .uproject)
# ---------------------------------------------------------------------------

NIAGARA = "NiagaraToolsets.NiagaraToolset_System"


def ncall(tool, args):
    r = unreal.ToolsetRegistry.execute_tool(NIAGARA, tool, json.dumps(args))
    if r.error:
        raise RuntimeError(f"Niagara {tool}: {r.error}")
    return json.loads(r.value).get("returnValue") if r.value else None


def ref(path):
    return {"refPath": path}


def fval(v):
    return {"struct": ref("/Script/Niagara.NiagaraFloat"), "value": {"value": float(v)}}


def vval(x, y, z):
    return {"struct": ref("/Script/CoreUObject.Vector3f"), "value": {"x": float(x), "y": float(y), "z": float(z)}}


def build_aura():
    L.ensure_dir(L.FX_DIR)
    sysp = f"{L.FX_DIR}/{AURA_NAME}.{AURA_NAME}"
    color_t = {"classStructOrEnum": ref("/Script/CoreUObject.LinearColor")}
    if not L.EAL.does_asset_exist(f"{L.FX_DIR}/{AURA_NAME}"):
        ncall("CreateNiagaraSystem", {"AssetName": AURA_NAME, "AssetPath": L.FX_DIR, "TemplateSystem": None})
        log(f"created {AURA_NAME}")
    summary = ncall("GetSystemSummary", {"System": sysp})
    if not any(e["emitterName"] == "Motes" for e in summary["emitters"]):
        # "Hanging Particulates" template: dust motes in a box, drifting on curl noise
        ncall("AddEmitter", {"System": sysp, "EmitterName": "Motes",
                             "TemplateEmitter": "/Niagara/DefaultAssets/Templates/Emitters/HangingParticulates.HangingParticulates"})
    if not any(v["name"] == "User.AuraColor" for v in summary["userVariables"]):
        ncall("AddUserVariables", {"System": sysp, "VariablesToAdd": [{
            "name": "User.AuraColor", "type": color_t,
            "defaultValue": {"struct": ref("/Script/CoreUObject.LinearColor"), "value": AURA_ORANGE},
            "description": "Aura colour. Grifinik's army: orange. The villain's army: red."}]})

    def setin(script, module, inp, data):
        ncall("SetStackInputData", {"StackInputRef": {"System": sysp, "EmitterName": "Motes", "ScriptName": script,
                                                      "ModuleName": module, "InputNameStack": [inp]},
                                    "InputData": data})

    setin("ParticleSpawnScript", "InitializeParticle", "Color",
          {"struct": ref("/Script/NiagaraEditor.NiagaraExt_StackInputData_Linked"),
           "value": {"linkedVariable": {"name": "User.AuraColor", "type": color_t}}})
    setin("EmitterUpdateScript", "SpawnRate", "SpawnRate", fval(80))
    setin("ParticleSpawnScript", "InitializeParticle", "Lifetime Min", fval(0.9))
    setin("ParticleSpawnScript", "InitializeParticle", "Lifetime Max", fval(1.8))
    setin("ParticleSpawnScript", "InitializeParticle", "Uniform Sprite Size Min", fval(2.5))
    setin("ParticleSpawnScript", "InitializeParticle", "Uniform Sprite Size Max", fval(5.5))
    setin("ParticleSpawnScript", "ShapeLocation", "Box Size", vval(75, 75, 190))   # one person, centred on the actor
    setin("ParticleUpdateScript", "WindForce", "Wind Speed", vval(0, 0, 45))          # motes drift upward

    vals = ncall("GetEmitterInputValues", {"EmitterRef": {"System": sysp, "EmitterName": "Motes"}})
    linked = [i for m in vals for i in m["inputs"] if m["moduleName"] == "InitializeParticle" and i["name"] == "Color"]
    ok = linked and linked[0]["value"]["value"].get("linkedVariable", {}).get("name") == "User.AuraColor"
    if not ok:
        err(f"aura colour is not linked to User.AuraColor: {linked}")
    else:
        log("NS_ArmyAura: particle colour comes from the user parameter AuraColor")
    # a mote right before your eyes is only a big blur: nothing of the aura is drawn closer than 70 cm
    near = [r for r in unreal.ObjectIterator(unreal.NiagaraSpriteRendererProperties) if f".{AURA_NAME}:" in r.get_path_name()]
    for r in near:
        r.set_editor_property("enable_camera_distance_culling", True)
        r.set_editor_property("min_camera_distance", 70.0)
        r.set_editor_property("max_camera_distance", 100000.0)
    (log if near else err)(f"{AURA_NAME}: {len(near)} renderers draw nothing right before your eyes")
    L.EAL.save_asset(f"{L.FX_DIR}/{AURA_NAME}", only_if_is_dirty=False)

# ---------------------------------------------------------------------------
# Placeholder sounds (plain maths -> 16-bit mono WAV -> imported as SoundWave)
# ---------------------------------------------------------------------------


def silence(sec):
    return [0.0] * int(sec * RATE)


def lowpass(x, cutoff, passes=1):
    a = 1.0 - math.exp(-2.0 * math.pi * cutoff / RATE)
    for _ in range(passes):
        y, out = 0.0, []
        for v in x:
            y += a * (v - y)
            out.append(y)
        x = out
    return x


def highpass(x, cutoff):
    lp = lowpass(x, cutoff)
    return [a - b for a, b in zip(x, lp)]


def mix(dst, src, at, gain=1.0):
    i0 = int(at * RATE)
    if len(dst) < i0 + len(src):
        dst.extend([0.0] * (i0 + len(src) - len(dst)))
    for i, v in enumerate(src):
        dst[i0 + i] += v * gain
    return dst


def normalize(x, peak=0.9):
    m = max(1e-6, max(abs(v) for v in x))
    return [v * peak / m for v in x]


def fade(x, fin=0.01, fout=0.05):
    n, a, b = len(x), int(fin * RATE), int(fout * RATE)
    for i in range(min(a, n)):
        x[i] *= i / a
    for i in range(min(b, n)):
        x[n - 1 - i] *= i / b
    return x


def shot(rng, cutoff):
    n = int(0.55 * RATE)
    out = []
    for i in range(n):
        t = i / RATE
        noise = rng.uniform(-1, 1) * math.exp(-t / 0.045)
        thump = math.sin(2 * math.pi * 58 * t) * math.exp(-t / 0.11) * 0.9
        out.append(noise + thump)
    return lowpass(out, cutoff, 2)


def snd_gunfire_muffled():
    rng = random.Random(1)
    x = silence(3.2)
    for t in (0.0, 0.14, 0.29, 0.95, 1.08, 1.85, 1.97, 2.1, 2.24):
        mix(x, shot(rng, 380), t, rng.uniform(0.6, 1.0))
    return fade(normalize(x, 0.8), 0.002, 0.3)


def snd_gunshot():
    rng = random.Random(2)
    x = silence(1.2)
    mix(x, shot(rng, 4500), 0.0, 1.0)
    mix(x, lowpass([rng.uniform(-1, 1) * math.exp(-i / RATE / 0.25) for i in range(int(1.0 * RATE))], 900), 0.02, 0.25)
    return fade(normalize(x, 0.95), 0.001, 0.2)


def snd_alarm_muffled():
    # 4 s two-tone wail; the frequency wobble integrates to whole cycles, so it loops without a click
    n = int(4.0 * RATE)
    out, ph = [], 0.0
    for i in range(n):
        t = i / RATE
        f = 750 + 170 * math.sin(2 * math.pi * t / 4.0)
        ph += 2 * math.pi * f / RATE
        s = math.sin(ph)
        out.append(max(-0.6, min(0.6, s * 1.4)))   # a little square-ish, like a siren horn
    return normalize(lowpass(out, 650, 2), 0.35)


def snd_glow():
    rng = random.Random(3)
    n = int(6.0 * RATE)
    out = []
    for i in range(n):
        t = i / RATE
        env = min(1.0, t / 2.5) * min(1.0, (6.0 - t) / 1.2)
        trem = 0.75 + 0.25 * math.sin(2 * math.pi * 5.5 * t)
        s = sum(math.sin(2 * math.pi * f * t * (1 + 0.04 * t)) / k for k, f in enumerate((220, 330, 440, 660), 1))
        out.append(s * env * trem)
    sparkle = [rng.uniform(-1, 1) if rng.random() < 0.002 else 0.0 for _ in range(n)]
    sparkle = highpass(lowpass(sparkle, 6000), 2500)
    return normalize([a + 3.0 * b for a, b in zip(out, sparkle)], 0.6)


def snd_shadow():
    rng = random.Random(4)
    n = int(4.5 * RATE)
    noise = lowpass([rng.uniform(-1, 1) for _ in range(n)], 120, 2)
    out = []
    for i in range(n):
        t = i / RATE
        env = min(1.0, t / 1.0) * min(1.0, (4.5 - t) / 1.5)
        out.append((noise[i] * 3.0 + 0.5 * math.sin(2 * math.pi * 42 * t)) * env)
    return normalize(out, 0.8)


def snd_phone_ring():
    # one 2.5 s ring cycle (loops): two short buzzes
    n = int(2.5 * RATE)
    out = []
    for i in range(n):
        t = i / RATE
        on = (t < 0.4) or (0.6 <= t < 1.0)
        s = (math.sin(2 * math.pi * 440 * t) + math.sin(2 * math.pi * 480 * t)) * (0.6 + 0.4 * math.sin(2 * math.pi * 20 * t))
        out.append(s if on else 0.0)
    return normalize(lowpass(out, 3000), 0.5)


def snd_elevator_hum():
    rng = random.Random(5)
    n = int(7.0 * RATE)
    noise = lowpass([rng.uniform(-1, 1) for _ in range(n)], 200, 2)
    out = []
    for i in range(n):
        t = i / RATE
        env = min(1.0, t / 0.8) * min(1.0, (7.0 - t) / 0.8)
        s = math.sin(2 * math.pi * 92 * t) + 0.5 * math.sin(2 * math.pi * 184 * t + 0.3 * math.sin(2 * math.pi * 0.7 * t))
        out.append((s + noise[i] * 4.0) * env)
    return normalize(out, 0.5)


def snd_ding():
    n = int(1.6 * RATE)
    out = []
    for i in range(n):
        t = i / RATE
        out.append((math.sin(2 * math.pi * 880 * t) + 0.6 * math.sin(2 * math.pi * 1318.5 * t)) * math.exp(-t / 0.45))
    return fade(normalize(out, 0.5), 0.003, 0.1)


def snd_thud():
    rng = random.Random(6)
    n = int(0.6 * RATE)
    out = []
    for i in range(n):
        t = i / RATE
        out.append(math.sin(2 * math.pi * 65 * t) * math.exp(-t / 0.12) + rng.uniform(-1, 1) * math.exp(-t / 0.03) * 0.6)
    return fade(normalize(lowpass(out, 500, 2), 0.9), 0.001, 0.1)


def snd_roar():
    rng = random.Random(7)
    n = int(2.8 * RATE)
    out, ph = [], 0.0
    for i in range(n):
        t = i / RATE
        f = 85 - 30 * t / 2.8
        ph += 2 * math.pi * f / RATE
        saw = (ph / math.pi) % 2.0 - 1.0
        env = min(1.0, t / 0.3) * min(1.0, (2.8 - t) / 0.8)
        out.append((saw * 0.8 + rng.uniform(-1, 1)) * env * (0.7 + 0.3 * math.sin(2 * math.pi * 27 * t)))
    return normalize(lowpass(out, 700, 2), 0.95)


def snd_glass():
    rng = random.Random(8)
    x = silence(1.6)
    burst = [rng.uniform(-1, 1) * math.exp(-i / RATE / 0.08) for i in range(int(0.5 * RATE))]
    mix(x, highpass(burst, 1800), 0.0, 1.0)
    for _ in range(40):
        f, t0 = rng.uniform(2500, 6000), rng.uniform(0.05, 1.3)
        tink = [math.sin(2 * math.pi * f * i / RATE) * math.exp(-i / RATE / 0.03) for i in range(int(0.12 * RATE))]
        mix(x, tink, t0, rng.uniform(0.1, 0.35))
    return fade(normalize(x, 0.85), 0.001, 0.2)


def snd_breath_scared():
    # 3.2 s: two quick, shaky breaths in and out (filtered noise), the scared player's own breathing
    rng = random.Random(9)
    n = int(3.2 * RATE)
    noise = [rng.uniform(-1, 1) for _ in range(n)]
    hiss = highpass(lowpass(noise, 2200), 350)
    out = []
    for i in range(n):
        t = i / RATE
        env = 0.0
        for t0, dur, amp in ((0.05, 0.55, 0.8), (0.65, 0.75, 1.0), (1.6, 0.5, 0.75), (2.15, 0.8, 0.9)):
            if t0 <= t < t0 + dur:
                x = (t - t0) / dur
                env = max(env, amp * math.sin(math.pi * x) ** 1.5 * (0.85 + 0.15 * math.sin(2 * math.pi * 23 * t)))
        out.append(hiss[i] * env)
    return fade(normalize(out, 0.55), 0.01, 0.1)


def snd_sniff():
    # 2.2 s: three deep, wet sniffs of something very big
    rng = random.Random(10)
    x = silence(2.2)
    for t0 in (0.0, 0.45, 0.9):
        n = int(0.32 * RATE)
        burst = []
        for i in range(n):
            t = i / RATE
            env = math.sin(math.pi * t / 0.32) ** 2
            burst.append(rng.uniform(-1, 1) * env + 0.4 * math.sin(2 * math.pi * 70 * t) * env)
        mix(x, lowpass(burst, 900, 2), t0, 1.0)
    return fade(normalize(x, 0.8), 0.005, 0.2)


def snd_heartbeat():
    # 4.4 s: a fast, pounding heartbeat (lub-dub about 130 times a minute), felt more than heard
    x = silence(4.4)
    beat = 0.46
    t0 = 0.05
    while t0 < 4.2:
        for dt, amp, f in ((0.0, 1.0, 52.0), (0.16, 0.65, 64.0)):
            n = int(0.22 * RATE)
            thump = [math.sin(2 * math.pi * f * (i / RATE)) * math.exp(-(i / RATE) / 0.06) * amp for i in range(n)]
            mix(x, lowpass(thump, 260, 2), t0 + dt, 1.0)
        t0 += beat
    return fade(normalize(x, 0.95), 0.005, 0.3)


def loopify(x, overlap):
    """Crossfade the last `overlap` seconds into the start, so the sound loops without a seam."""
    n = int(overlap * RATE)
    body, tail = x[:-n], x[-n:]
    for i in range(n):
        k = i / n
        body[i] = body[i] * k + tail[i] * (1.0 - k)
    return body


def snd_fire():
    # 9 s loop: a low roar that breathes, and wood and metal that crack
    rng = random.Random(21)
    n = int(10.0 * RATE)
    roar = lowpass([rng.uniform(-1, 1) for _ in range(n)], 260, 2)
    hiss = highpass(lowpass([rng.uniform(-1, 1) for _ in range(n)], 3500), 900)
    x = [r * (0.8 + 0.25 * math.sin(i / RATE * 3.1) + 0.15 * math.sin(i / RATE * 7.9 + 1)) * 2.2 + h * 0.05 for i, (r, h) in enumerate(zip(roar, hiss))]
    for _ in range(230):
        i0, a, d = rng.randrange(n - 900), rng.uniform(0.05, 0.5) ** 1.6 * 2, rng.uniform(0.0008, 0.004)
        for i in range(800):
            x[i0 + i] += a * rng.uniform(-1, 1) * math.exp(-i / RATE / d)
    return normalize(loopify(x, 1.0), 0.55)


def snd_click():
    # a small mechanical click (flashlight switch, empty gun)
    rng = random.Random(11)
    n = int(0.12 * RATE)
    out = [rng.uniform(-1, 1) * math.exp(-i / RATE / 0.004) + 0.5 * math.sin(2 * math.pi * 2400 * i / RATE) *
           math.exp(-i / RATE / 0.01) for i in range(n)]
    return fade(normalize(highpass(out, 900), 0.6), 0.0005, 0.03)


def snd_reload():
    # the magazine slides out, a new one clacks in, the slide racks
    rng = random.Random(12)
    x = silence(1.0)
    for t0, cut, gain in ((0.0, 1800, 0.6), (0.38, 2500, 1.0), (0.7, 3200, 0.9), (0.78, 2800, 0.7)):
        clack = [rng.uniform(-1, 1) * math.exp(-i / RATE / 0.012) for i in range(int(0.08 * RATE))]
        mix(x, highpass(lowpass(clack, cut), 300), t0, gain)
    return fade(normalize(x, 0.7), 0.001, 0.05)


def snd_rain():
    # 8 s loop: steady hiss plus single drops ticking on metal
    rng = random.Random(13)
    n = int(9.0 * RATE)
    hiss = highpass(lowpass([rng.uniform(-1, 1) for _ in range(n)], 5000), 400)
    drops = [0.0] * n
    for _ in range(900):
        i0 = rng.randrange(n - 400)
        f, a = rng.uniform(1500, 4500), rng.uniform(0.05, 0.25)
        for i in range(300):
            drops[i0 + i] += a * math.sin(2 * math.pi * f * i / RATE) * math.exp(-i / RATE / 0.004)
    return normalize(loopify([h * 0.5 + d for h, d in zip(hiss, drops)], 1.0), 0.45)


def snd_wind():
    # 10 s loop: low rushing noise with slow gusts
    rng = random.Random(14)
    n = int(11.0 * RATE)
    noise = lowpass([rng.uniform(-1, 1) for _ in range(n)], 420, 2)
    out = []
    for i in range(n):
        t = i / RATE
        g = 0.55 + 0.3 * math.sin(2 * math.pi * t / 5.5) + 0.15 * math.sin(2 * math.pi * t / 2.3 + 1.0)
        out.append(noise[i] * g)
    return normalize(loopify(out, 1.0), 0.5)


def snd_rotor():
    # 2 s loop: helicopter blades thumping 6 times a second over a turbine whine
    rng = random.Random(15)
    n = int(2.5 * RATE)
    noise = lowpass([rng.uniform(-1, 1) for _ in range(n)], 260, 2)
    out = []
    for i in range(n):
        t = i / RATE
        ph = (t * 6.0) % 1.0
        thump = math.exp(-ph / 0.07)
        whine = 0.12 * math.sin(2 * math.pi * 1250 * t) + 0.06 * math.sin(2 * math.pi * 2500 * t)
        out.append(noise[i] * (0.4 + 2.5 * thump) + whine)
    return normalize(loopify(out, 0.5), 0.6)


def snd_thunder():
    # 6 s: a crack, then a long low rumble rolling away
    rng = random.Random(16)
    n = int(6.0 * RATE)
    noise = [rng.uniform(-1, 1) for _ in range(n)]
    crack = highpass(lowpass(noise, 3000), 200)
    rumble = lowpass(noise, 90, 3)
    out = []
    for i in range(n):
        t = i / RATE
        out.append(crack[i] * math.exp(-t / 0.25) * 0.5 +
                   rumble[i] * 14.0 * min(1.0, t / 0.4) * math.exp(-t / 2.2) * (0.7 + 0.3 * math.sin(2 * math.pi * 1.3 * t)))
    return fade(normalize(out, 0.9), 0.005, 0.5)


def snd_sea():
    # 12 s loop: heavy waves rolling in against the platform's legs
    rng = random.Random(17)
    n = int(13.0 * RATE)
    noise = lowpass([rng.uniform(-1, 1) for _ in range(n)], 700, 2)
    out = []
    for i in range(n):
        t = i / RATE
        w = max(0.0, math.sin(2 * math.pi * t / 6.5)) ** 2
        out.append(noise[i] * (0.25 + 1.2 * w))
    return normalize(loopify(out, 1.0), 0.5)


def snd_target():
    # a pop-up target on the range clanging when a round hits it
    n = int(0.6 * RATE)
    out = [(math.sin(2 * math.pi * 820 * i / RATE) + 0.7 * math.sin(2 * math.pi * 1370 * i / RATE) +
            0.4 * math.sin(2 * math.pi * 2210 * i / RATE)) * math.exp(-i / RATE / 0.12) for i in range(n)]
    return fade(normalize(out, 0.6), 0.001, 0.1)


def snd_explosion():
    # 5.5 s: a big blast far away - a deep thump, crackling debris, then a long rolling rumble
    rng = random.Random(19)
    n = int(5.5 * RATE)
    noise = [rng.uniform(-1, 1) for _ in range(n)]
    low = lowpass(noise, 110, 3)
    mid = highpass(lowpass(noise, 1400, 2), 150)
    out = []
    crack = 0.0
    for i in range(n):
        t = i / RATE
        if i % 220 == 0:   # debris: random little cracks, fewer as it settles
            crack = 1.0 if rng.random() < 0.35 * math.exp(-t / 1.2) else crack * 0.3
        thump = math.sin(2 * math.pi * (52.0 - 20.0 * min(1.0, t / 0.6)) * t) * math.exp(-t / 0.4)
        out.append(thump * 0.9 + mid[i] * (0.5 * math.exp(-t / 0.35) + 0.35 * crack * math.exp(-t / 1.5)) +
                   low[i] * 14.0 * min(1.0, t / 0.12) * math.exp(-t / 1.7))
    return fade(normalize(out, 0.95), 0.003, 0.7)


def snd_slash():
    """A long sword goes through something thick: the air, the cut, and the blade rings on."""
    rng = random.Random(23)
    n = int(1.3 * RATE)
    noise = [rng.uniform(-1, 1) for _ in range(n)]
    air, wet = highpass(lowpass(noise, 5200, 2), 900), lowpass(noise, 700, 2)
    out = []
    for i in range(n):
        t = i / RATE
        whoosh = math.exp(-((t - 0.07) / 0.045) ** 2)
        cut = math.exp(-(t - 0.09) / 0.07) if t > 0.09 else 0.0
        ring = math.exp(-(t - 0.09) / 0.32) * min(1.0, (t - 0.09) / 0.004) if t > 0.09 else 0.0
        steel = sum(a * math.sin(2 * math.pi * f * t) for f, a in ((1870, 1.0), (2930, 0.7), (4410, 0.45), (6120, 0.25)))
        out.append(air[i] * whoosh * 1.5 + wet[i] * cut * 5.0 + math.sin(2 * math.pi * 74 * t) * cut * 0.6 + steel * ring * 0.13)
    return fade(normalize(out, 0.9), 0.004, 0.3)


SOUNDS = {   # name: (generator, looping)
    "S_Gunfire_Muffled": (snd_gunfire_muffled, False),
    "S_Gunshot": (snd_gunshot, False),
    "S_Alarm_Muffled": (snd_alarm_muffled, True),
    "S_Glow": (snd_glow, False),
    "S_Shadow": (snd_shadow, False),
    "S_Phone_Ring": (snd_phone_ring, True),
    "S_Elevator_Hum": (snd_elevator_hum, False),
    "S_Elevator_Ding": (snd_ding, False),
    "S_Thud": (snd_thud, False),
    "S_Roar": (snd_roar, False),
    "S_Glass": (snd_glass, False),
    "S_Breath_Scared": (snd_breath_scared, False),
    "S_Sniff": (snd_sniff, False),
    "S_Heartbeat": (snd_heartbeat, False),
    # Mission 2 (the offshore platform)
    "S_Click": (snd_click, False),
    "S_Reload": (snd_reload, False),
    "S_Rain": (snd_rain, True),
    "S_Wind": (snd_wind, True),
    "S_Rotor": (snd_rotor, True),
    "S_Thunder": (snd_thunder, False),
    "S_Sea": (snd_sea, True),
    "S_Target": (snd_target, False),
    # the cliffhanger in the abandoned city
    "S_Explosion": (snd_explosion, False),
    # Grifinik's soldier in the school
    "S_Slash": (snd_slash, False),
    # the burning cars in the abandoned city
    "S_Fire": (snd_fire, True),
}


def write_wav(path, samples):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1.0, min(1.0, v)) * 32000)) for v in samples))


def build_sounds():
    """Imports the sounds that are missing. Set BREAKOUT_FX_REIMPORT=1 to re-import all of them
    (this overwrites a real sound that was imported over a placeholder with the same name)."""
    os.makedirs(WAV_DIR, exist_ok=True)
    L.ensure_dir(L.AUDIO_DIR)
    reimport = os.environ.get("BREAKOUT_FX_REIMPORT") == "1"
    tasks = []
    for name, (gen, _loop) in SOUNDS.items():
        if not reimport and L.EAL.does_asset_exist(f"{L.AUDIO_DIR}/{name}"):
            continue
        path = os.path.join(WAV_DIR, name + ".wav")
        write_wav(path, gen())
        t = unreal.AssetImportTask()
        for k, v in (("filename", path), ("destination_path", L.AUDIO_DIR), ("destination_name", name),
                     ("replace_existing", True), ("automated", True), ("save", True)):
            t.set_editor_property(k, v)
        tasks.append(t)
    if tasks:
        L.asset_tools().import_asset_tasks(tasks)
    for name, (_gen, loop) in SOUNDS.items():
        s = unreal.load_asset(f"{L.AUDIO_DIR}/{name}.{name}")
        if not isinstance(s, unreal.SoundWave):
            err(f"sound {name} was not imported")
            continue
        s.set_editor_property("looping", loop)
        L.EAL.save_asset(f"{L.AUDIO_DIR}/{name}", only_if_is_dirty=False)
    log(f"imported {len(tasks)} placeholder sounds into {L.AUDIO_DIR} ({len(SOUNDS)} in all)")


def main():
    try:
        build_sounds()
    except Exception:
        import traceback
        err("sounds: " + traceback.format_exc())
    try:
        build_aura()
    except Exception:
        import traceback
        err("aura: " + traceback.format_exc())
    L.report(REPORT)


main()
