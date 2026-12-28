"""Reads two facts out of a binary FBX file, without Unreal or Blender: how big its geometry is and the scale of its node.

import_env.py needs both: 76 of the level's meshes were written by Blender with a node scale of 100 although their
points are in centimetres already, so Unreal makes them 100 times too big. The other files have a node scale of 1.

    python Scripts/fbx_info.py ArtSource/Env/Props/*.fbx
"""

import array
import struct
import sys
import zlib


def _nodes(b, off, end, big):
    """Yields (name, first byte of its properties, number of properties, first byte of its children, its end)."""
    head, step = ("<QQQ", 24) if big else ("<III", 12)
    while off < end:
        stop, count, length = struct.unpack_from(head, b, off)
        if stop == 0:
            return
        n = b[off + step]
        at = off + step + 1
        yield b[at:at + n], at + n, count, at + n + length, stop
        off = stop


def _props(b, at, count):
    out = []
    for _ in range(count):
        kind, at = chr(b[at]), at + 1
        if kind in "SR":
            n = struct.unpack_from("<I", b, at)[0]
            out.append(b[at + 4:at + 4 + n])
            at += 4 + n
        elif kind in "YCIFDL":
            f = "<" + {"Y": "h", "C": "?", "I": "i", "F": "f", "D": "d", "L": "q"}[kind]
            out.append(struct.unpack_from(f, b, at)[0])
            at += struct.calcsize(f)
        else:
            _, packed, size = struct.unpack_from("<III", b, at)
            data = b[at + 12:at + 12 + size]
            at += 12 + size
            if kind in "df":
                a = array.array(kind)
                a.frombytes(zlib.decompress(data) if packed else data)
                out.append(a)
            else:
                out.append(None)
    return out


def read(path):
    """-> (node scale, [size x, y, z] of the raw geometry, sorted from small to large)"""
    with open(path, "rb") as f:
        b = f.read()
    if not b.startswith(b"Kaydara FBX Binary"):
        raise ValueError(f"{path} is not a binary FBX file (a Git LFS pointer? run: git lfs pull)")
    big = struct.unpack_from("<I", b, 23)[0] >= 7500
    scales, lo, hi = [], [1e30] * 3, [-1e30] * 3
    for name, _, _, kids, stop in _nodes(b, 27, len(b), big):
        if name != b"Objects":
            continue
        for kind, at, count, inner, last in _nodes(b, kids, stop, big):
            if kind == b"Model":
                scale = 1.0
                for n2, _, _, k2, s2 in _nodes(b, inner, last, big):
                    if n2 == b"Properties70":
                        for _, a3, c3, _, _ in _nodes(b, k2, s2, big):
                            p = _props(b, a3, c3)
                            if p[0] == b"Lcl Scaling":
                                scale = float(p[4])
                scales.append(scale)
            elif kind == b"Geometry":
                for n2, a2, c2, _, _ in _nodes(b, inner, last, big):
                    if n2 == b"Vertices":
                        v = _props(b, a2, c2)[0]
                        for i in range(3):
                            lo[i], hi[i] = min(lo[i], min(v[i::3])), max(hi[i], max(v[i::3]))
    if not scales or hi[0] < lo[0]:
        raise ValueError(f"{path}: no mesh found")
    if len(set(round(s, 4) for s in scales)) != 1:
        raise ValueError(f"{path}: its nodes have different scales {scales}")
    return scales[0], sorted(hi[i] - lo[i] for i in range(3))


if __name__ == "__main__":
    for f in sys.argv[1:]:
        s, size = read(f)
        print(f"{f}: node scale {s:g}, {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} cm")
