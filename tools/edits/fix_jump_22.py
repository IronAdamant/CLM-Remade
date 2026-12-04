"""CLM 2.2: jump height legendaries jumped far higher than they say (player report on Nexus, 2026-12-04).

    python tools/edits/fix_jump_22.py --ack "D:/Coding Projects/AgentCreationKit" --game "D:/Steam/steamapps/common/Fallout 4"

JumpHeightMult is a bonus on top of normal jumping: it starts at 0 on the player (the debug recorder logs 0.0), so
+0.5 means 50% higher. CLM's effects were written as if it were the whole multiplier (1.5 for "+50%"), so every one of
them gave a full +100% more than it says: Jumpy (50%) jumped two and a half times as high, and the reporter cleared
a house in Sanctuary. Every effect on the jump actor value now holds the bonus itself (the table below).

The generators that made some of these now write the same values (gen_req1_simple.py, gen_new_22.py,
fix_testing5_21.py). Speed is not touched: SpeedMult starts at 100, so +100 really is +100%. Safe to re-run.
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

MAIN = 'Custom Legendary Modifications Remade.esp'
JUMP_AV = 0x00249E95          # Fallout4.esm JumpHeightMult
STEPS = (10, 25, 50, 100, 150, 200, 250, 300)
TARGET = {
    **{f'A1ALMEnch_Fortify_Effect_JumpHeightMult_{n}': n / 100 for n in STEPS},
    **{f'A1ALMEnch_Fortify_Effect_CombinedSpeedJumpMult_{n}': n / 100 for n in STEPS},
    **{f'A1ALMSPAB_Fortify_Effect_JumpHeightMult_{n}': n / 100 for n in STEPS[2:]},     # the perks' abilities
    'A1ALMEnch_Constant_Effect_Custom_Effect_AdrenalineRushing': 0.5,                   # "50% higher"
    'A1ALMSPEL_Armor_Jumpers_Boost': 3.0, 'A1ALMSPEL_Ability_Armor_Jumpers_Boost': 3.0,  # "four times higher"
    'A1ALMEnch_Constant_Effect_Custom_Effect_OnePunchMans': 9.0,                         # "ten times higher"
    'A1ALMEnch_Constant_Effect_Custom_Effect_GodFathers': 1.0,                           # twice as high, as before
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ack', required=True)
    ap.add_argument('--game', required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.ack)
    from ack.plugin import Plugin

    data = Path(a.game) / 'Data'
    p = Plugin.load(data / MAIN)
    jump = {r.formid for r in p.records('MGEF') if struct.unpack_from('<I', r.get('DATA').data, 68)[0] == JUMP_AV}
    seen, changed = set(), 0
    for r in p.records():
        if r.sig not in ('ENCH', 'SPEL'):
            continue
        subs = r.subrecords
        for i, s in enumerate(subs):
            if s.sig != 'EFID' or struct.unpack('<I', s.data)[0] not in jump:
                continue
            if r.edid not in TARGET:
                raise SystemExit(f'{r.edid} has a jump effect with no target value: add it to TARGET')
            seen.add(r.edid)
            efit = bytearray(subs[i + 1].data)
            if abs(struct.unpack_from('<f', efit, 0)[0] - TARGET[r.edid]) > 1e-6:
                struct.pack_into('<f', efit, 0, TARGET[r.edid])
                subs[i + 1].data = bytes(efit)
                r.mark_dirty()
                changed += 1
    missing = set(TARGET) - seen
    if missing:
        raise SystemExit(f'not found with a jump effect: {sorted(missing)}')
    p.save(data / MAIN)
    print(f'{len(seen)} records with jump effects, {changed} magnitudes changed')


if __name__ == '__main__':
    main()
