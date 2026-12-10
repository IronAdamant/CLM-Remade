"""2.3: Radiatin' (Cryo) / (Elements) made enemies faster than normal once they left the aura (player report, 2026-12-10).

    python tools/edits/fix_aura_slow_23.py --ack "D:/Coding Projects/AgentCreationKit" --game "D:/Steam/steamapps/common/Fallout 4"

A1ALMMGEF_Aura_Slow (Value Modifier on SpeedMult, cast by the aura about once a second) lacked the Recover flag, so
the engine never undid each one-second slow when it ran out: every cast left a permanent change on the enemy's
SpeedMult and they piled up (in game: enemies outside the aura outran their normal speed, more so the longer they had
been in it). Every other SpeedMult effect has Recover, vanilla's MirelurkQueenSpitSlow (the base game's slow) included.
Sets the flag; nothing else changes. Safe to re-run.
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

MAIN = 'Custom Legendary Modifications Remade.esp'
RECOVER = 0x2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ack', required=True)
    ap.add_argument('--game', required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.ack)
    from ack.plugin import Plugin

    path = Path(a.game) / 'Data' / MAIN
    p = Plugin.load(path)
    r = p.by_edid('A1ALMMGEF_Aura_Slow')
    data = bytearray(r.get('DATA').data)
    flags = struct.unpack_from('<I', data, 0)[0]
    if flags & RECOVER:
        print('A1ALMMGEF_Aura_Slow already has Recover')
        return
    struct.pack_into('<I', data, 0, flags | RECOVER)
    r.set('DATA', bytes(data))
    r.mark_dirty()
    p.save(path)
    print(f'A1ALMMGEF_Aura_Slow flags {flags:#x} -> {flags | RECOVER:#x} (Recover)')


if __name__ == '__main__':
    main()
