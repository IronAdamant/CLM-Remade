"""Make a longer flamer spray model from the vanilla long one.

The vanilla Long spray (FlameThrowerProjectileSprayLong01.nif) is the Medium one stretched along Y: the flame
ribbon (m_Flames), the heat-haze mesh (m_Refraction) and the light's animated position (MoverLight, in the
mSprayShort / mSprayLong sequences). This stretches all three by FACTOR along Y and keeps everything else.

Usage (needs AgentCreationKit on PYTHONPATH and the game installed):
    python tools/assets/flamer_xl.py --game "D:/Steam/steamapps/common/Fallout 4" --out data --factor 2
Writes Meshes/Effects/CLM/FlameThrowerProjectileSprayXL01.nif under --out.
"""
from __future__ import annotations

import argparse
import math
import struct
import tempfile
from pathlib import Path

from ack.archive import extract_general
from ack.nif import Nif
from ack.nif import scene

SRC = 'meshes\\effects\\flamethrowerprojectilesprayLong01.nif'
OUT = Path('Meshes/Effects/CLM/FlameThrowerProjectileSprayXL01.nif')


def stretch_shape(nif: Nif, i: int, k: float) -> None:
    """Multiply every vertex's Y by k in place (UVs, normals, colours kept) and refit the bounding sphere."""
    s = scene.shape(nif, i)
    b = bytearray(nif.block(i))
    full = s.has(scene.VA_FULLPREC)
    fmt = '<3f' if full else '<3e'
    pts = []
    for v in range(s.num_vertices):
        at = s.data_at + v * s.vertex_size
        x, y, z = struct.unpack_from(fmt, b, at)
        struct.pack_into(fmt, b, at, x, y * k, z)
        pts.append((x, y * k, z))
    lo, hi = scene.bounds(pts)
    c = tuple((lo[n] + hi[n]) / 2 for n in range(3))
    r = max(math.dist(p, c) for p in pts)
    struct.pack_into('<4f', b, s.av.end, *c, r)
    nif.replace_block(i, bytes(b))
    t = s.av.translation
    scene.set_translation(nif, i, (t[0], t[1] * k, t[2]))


def stretch_translation_keys(nif: Nif, i: int, k: float) -> None:
    """NiTransformData with no rotation keys and linear translation keys: multiply each key's Y by k."""
    b = bytearray(nif.block(i))
    nrot, ntrans, interp = struct.unpack_from('<3I', b, 0)
    assert nrot == 0 and interp == 1, (i, nrot, interp)
    for n in range(ntrans):
        at = 12 + n * 16 + 8          # key: time, x, y, z
        y, = struct.unpack_from('<f', b, at)
        struct.pack_into('<f', b, at, y * k)
    nif.replace_block(i, bytes(b))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--factor', type=float, default=2.0)
    ap.add_argument('--name', default=OUT.name, help='output file name (in Meshes/Effects/CLM)')
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        extract_general(Path(a.game) / 'Data' / 'Fallout4 - Meshes.ba2', [SRC], Path(tmp))
        src = next(Path(tmp).rglob('*.nif'))
        nif = Nif(src.read_bytes())
    k = a.factor
    for name in ('m_Flames:0', 'm_Refraction:0'):
        stretch_shape(nif, scene.find(nif, name), k)
    mover = scene.find(nif, 'MoverLight')
    t = scene.av(nif, mover).translation
    scene.set_translation(nif, mover, (t[0], t[1] * k, t[2]))
    for i in range(nif.num_blocks):
        if nif.type_of(i) == 'NiTransformData':
            stretch_translation_keys(nif, i, k)
    out = Path(a.out) / OUT.parent / a.name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(nif.to_bytes())
    print(out)


if __name__ == '__main__':
    main()
