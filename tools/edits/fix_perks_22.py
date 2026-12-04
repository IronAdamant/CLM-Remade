"""CLM 2.2: perks that did not do what their names and descriptions say (owner's request, 2026-12-04).

    python tools/edits/fix_perks_22.py --ack "D:/Coding Projects/AgentCreationKit" --game "D:/Steam/steamapps/common/Fallout 4"

Found while writing the MCM perk descriptions; standalone = the perk holotape / MCM perk, hidden = the one a legendary
gives through its enchantment.

- Unfeeling (standalone) and Admantium's hidden perk: copies of Spooky's ranged immunity (attacker not melee
  attacking). Now: attacker melee attacking -> no weapon damage.
- Spooky (both): promised "your targets run from you in fear" but had no fear. Now: Apply Combat Hit Spell with
  A1ALMSPELL_Hostile_Custom_Effect_Spooky_Fear, a copy of Punching (Spook)'s fear spell.
- Hardly Achin' (standalone): outgoing limb damage x0.15 -> x1.15 ("15% more", as the weapon's Limb Breaker).
- Unmoving Tank (80%): x0.8 -> x0.2 ("80% less").
- Explosive Resistant (30%): two explosion entries, both only while standing still, one of them Set Value -> weapon
  and explosion damage x0.7, always.
- Jedi Reflexible Sprint (both): needed blocking AND sprinting -> blocking OR sprinting.
- Bullet Escapist (standalone): needed health of 30% or MORE -> sprinting only, as the legendary and its hidden perk.
- "X% less damage" perks written with Set Value: that sets the damage (or magnitude) itself, so 0.5 meant all but
  immune (vanilla: Nuka-World's DLC04_PerkSwarm sets incoming damage to 12). Now Multiply Value. Mountain Man's
  (armour) 0.3 -> 0.7 and Negate Damage (5%) 0.05 -> 0.95 with it. Full Invulnerability keeps its Set 0.01.
- Slow/Freeze Time perks (standalone): their ability spells, shared with the weapon legendaries, require the weapon's
  keyword (tools/edits/fix_weapon_perk_spread.py). Now they use copies without it (suffix _Perk).
Safe to re-run.
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'config'))
from settings import MAIN, build  # noqa: E402

A, H = 'A1ALMPERK_Legendary_Armor_', 'A1ALMPERK_Legendary_Hidden_Armor_'
FEAR_SRC, FEAR = 'A1ALMSPELL_Hostile_Custom_Effect_Punching_Spook', 'A1ALMSPELL_Hostile_Custom_Effect_Spooky_Fear'
TIME = {'Time_Slow_Aim_20s': 'A1ALMSPAB_Constant_Effect_Aim_SlowTime_20s',
        'Time_Freeze_Aim_3s': 'A1ALMSPAB_Custom_Effect_Aim_FreezeTime_3s',
        'Time_Freeze_Aim_20s': 'A1ALMSPAB_Custom_Effect_Aim_FreezeTime_20s',
        'Time_Freeze_Bash_3s': 'A1ALMSPAB_Custom_Effect_PowerAttack_FreezeTime_3s',
        'Time_Freeze_Bash_20s': 'A1ALMSPAB_Custom_Effect_PowerAttack_FreezeTime_20s'}
FN_IS_MELEE_ATTACKING, FN_IS_SPRINTING, FN_HEALTH_PCT, FN_WORN_HAS_KEYWORD = 795, 568, 430, 682
SET, MUL, SELECT_SPELL = 1, 3, 10
WEAPON_IN, EXPLOSION_IN, SPELL_MAG_IN, RAD_HEALTH, HIT_SPELL = 36, 124, 41, 106, 51
# Set Value -> Multiply Value: perk -> {old value: new value} (value kept when not listed)
TO_MULTIPLY = {
    A + 'Half_Immunity_to_Explosions': {}, 'A1ALMPERK_Legendary_Hidden_Armour_Half_Immunity_to_Explosions': {},
    A + 'NegateExplosionDamage90P': {}, H + 'NegateExplosionDamage90P': {},
    A + 'NegateDamageWhileNotMoving99P': {}, H + 'NegateDamageWhileNotMoving99P': {},
    H + 'NegateDamageWhileNotMoving30P': {0.3: 0.7}, H + 'NegateDamageWhileNotMoving30P_W': {},
    H + 'NegateDamage5P': {0.05: 0.95},
    A + 'Half_Immunity_to_Radiation': {}, 'A1ALMPERK_Legendary_Hidden_Armour_Half_Immunity_to_Radiation': {},
    H + 'Resistance_Acid': {}, H + 'Resistance_Electric': {}, H + 'Resistance_Explosion': {},
    H + 'Resistance_Poison': {}, H + 'Resistance_Radiation': {}, H + 'Resistance_All': {},
}
DESCS = {
    A + 'Bouncing_Condition_Sprint30P': 'While you sprint, 30% of the projectiles coming at you bounce off.',
    H + 'Bouncing_Condition_Sprint30P': 'While you sprint, 30% of the projectiles coming at you bounce off.',
    H + 'NegateDamageWhileNotMoving30P': 'You take 30% less weapon damage while standing still.',
    H + 'NegateDamageWhileNotMoving30P_W': 'You take 30% less weapon damage while standing still.',
    H + 'Resistance_Acid': 'You take 50% less acid damage.',
    H + 'Resistance_Electric': 'You take 50% less electrical damage.',
    H + 'Resistance_Explosion': 'You take 50% less damage from explosions.',
    H + 'Resistance_Poison': 'You take 50% less poison damage.',
    H + 'Resistance_Radiation': 'You take 50% less radiation.',
    H + 'Resistance_All': 'You take 25% less acid, electrical, explosion, poison and radiation damage.',
    A + 'Time_Freeze_Aim_3s': 'Time all but stops around you while you aim, for three seconds.',
    A + 'Time_Freeze_Aim_20s': 'Time all but stops around you while you aim, for twenty seconds.',
    A + 'Time_Freeze_Bash_3s': 'Time all but stops around you when you power attack, for three seconds.',
    A + 'Time_Freeze_Bash_20s': 'Time all but stops around you when you power attack, for twenty seconds.',
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ack', required=True)
    ap.add_argument('--game', required=True)
    a = ap.parse_args()
    ack, data = Path(a.ack), Path(a.game) / 'Data'
    sys.path.insert(0, str(ack))
    from ack.plugin import Plugin
    from ack.plugin.records import Subrecord

    p = Plugin.load(data / MAIN)
    spec = [f'file | {MAIN}']
    if p.by_edid(FEAR) is None:
        spec += [f'copy | @{FEAR_SRC} | {FEAR}', f'set | {FEAR} | FULL | CLM: Spooky']
    spec += [f'copy | @{s} | {s}_Perk' for s in TIME.values() if p.by_edid(s + '_Perk') is None]
    if len(spec) > 1:
        build(ack, spec)
        p = Plugin.load(data / MAIN)

    def rec(e):
        r = p.by_edid(e)
        assert r is not None, e
        return r

    def fid(e):
        return rec(e).formid

    def f32(x):
        return struct.pack('<f', x)

    def entries(r):
        """[(index of the entry's DATA, its (entry point, function, tabs))] of a perk's entry-point entries"""
        return [(i, tuple(s.data)) for i, s in enumerate(r.subrecords) if s.sig == 'DATA' and len(s.data) == 3]

    def ctdas(r):
        return [s for s in r.subrecords if s.sig == 'CTDA']

    def set_ctda(s, op=None, value=None, flags=None):
        d = bytearray(s.data)
        if op is not None or flags is not None:
            old_op, old_flags = d[0] >> 5, d[0] & 0x1F
            d[0] = ((old_op if op is None else op) << 5) | (old_flags if flags is None else flags)
        if value is not None:
            d[4:8] = f32(value)
        s.data = bytes(d)

    def fn_of(s):
        return struct.unpack_from('<H', s.data, 8)[0]

    def epfd_after(r, i):
        return next(s for s in r.subrecords[i:] if s.sig == 'EPFD')

    done = []
    # Unfeeling / Admantium: melee immunity
    for e in (A + 'MeleeAttackImmunity', H + 'MeleeAttackImmunity'):
        r = rec(e)
        [c] = [s for s in ctdas(r) if fn_of(s) == FN_IS_MELEE_ATTACKING]
        set_ctda(c, value=1.0)
        r.mark_dirty(); done.append(e)
    # Spooky: fear on hit
    for e in (A + 'RangedAttackImmunity', H + 'RangedAttackImmunity'):
        r = rec(e)
        if not any(ep[0] == HIT_SPELL for _, ep in entries(r)):
            r.subrecords.extend([Subrecord('PRKE', struct.pack('<BBB', 2, 0, 0)),
                             Subrecord('DATA', struct.pack('<BBB', HIT_SPELL, SELECT_SPELL, 3)),
                             Subrecord('EPFT', b'\x05'), Subrecord('EPFB', struct.pack('<H', 1)),
                                 Subrecord('EPFD', struct.pack('<I', fid(FEAR))), Subrecord('PRKF', b'')])
        r.mark_dirty(); done.append(e)
    # Hardly Achin'
    r = rec(A + 'Outgoing_LimbDamage_15P')
    epfd_after(r, entries(r)[0][0]).data = f32(1.15)
    r.mark_dirty(); done.append(r.edid)
    # Unmoving Tank (80%)
    for e in (A + 'NegateDamageWhileNotMoving80P', A + 'NegateExplosionDamageWhileNotMoving80P',
              H + 'NegateDamageWhileNotMoving80P'):
        r = rec(e)
        epfd_after(r, entries(r)[0][0]).data = f32(0.2)
        r.mark_dirty(); done.append(e)
    # Explosive Resistant (30%): weapon and explosion damage x0.7, no conditions
    r = rec(A + 'NegateWeapnxExplosionDamage30P')
    first = next(i for i, s in enumerate(r.subrecords) if s.sig == 'PRKE')
    new = []
    for n, (ep, tabs) in enumerate(((WEAPON_IN, 3), (EXPLOSION_IN, 1))):
        new += [Subrecord('PRKE', struct.pack('<BBB', 2, 0, 0)), Subrecord('DATA', struct.pack('<BBB', ep, MUL, tabs)),
                Subrecord('EPFT', b'\x01'), Subrecord('EPFB', struct.pack('<H', n)), Subrecord('EPFD', f32(0.7)),
                Subrecord('PRKF', b'')]
    r.subrecords[:] = r.subrecords[:first] + new
    r.mark_dirty(); done.append(r.edid)
    # Jedi Reflexible Sprint: sprinting OR blocking
    for e in (A + 'Bouncing_Condition_BlocknSprint', H + 'Bouncing_Condition_BlocknSprint'):
        r = rec(e)
        [c] = [s for s in ctdas(r) if fn_of(s) == FN_IS_SPRINTING]
        set_ctda(c, flags=(c.data[0] & 0x1F) | 1)
        r.mark_dirty(); done.append(e)
    # Bullet Escapist: sprinting only
    r = rec(A + 'Bouncing_Condition_Sprint30P')
    r.subrecords[:] = [s for s in r.subrecords if not (s.sig == 'CTDA' and fn_of(s) == FN_HEALTH_PCT)]
    r.mark_dirty(); done.append(r.edid)
    # Set Value -> Multiply Value
    for e, remap in TO_MULTIPLY.items():
        r = rec(e)
        for i, (ep, fn, tabs) in entries(r):
            if ep not in (WEAPON_IN, EXPLOSION_IN, SPELL_MAG_IN, RAD_HEALTH):
                continue
            v = epfd_after(r, i)
            value = struct.unpack('<f', v.data)[0]
            if fn == SET and 0.0 < value < 1.0:
                r.subrecords[i].data = struct.pack('<BBB', ep, MUL, tabs)
                for old, to in remap.items():
                    if abs(value - old) < 1e-6:
                        v.data = f32(to)
        assert all(not (fn == SET and ep in (WEAPON_IN, EXPLOSION_IN, SPELL_MAG_IN, RAD_HEALTH)
                        and 0 < struct.unpack('<f', epfd_after(r, i).data)[0] < 1) for i, (ep, fn, _) in entries(r)), e
        r.mark_dirty(); done.append(e)
    # Slow/Freeze Time perks: their own abilities, without the weapon keyword check
    for key, spell in TIME.items():
        copy = rec(spell + '_Perk')
        copy.subrecords[:] = [s for s in copy.subrecords if not (s.sig == 'CTDA' and fn_of(s) == FN_WORN_HAS_KEYWORD)]
        copy.mark_dirty()
        r = rec(A + key)
        [ab] = [s for s in r.subrecords if s.sig == 'DATA' and len(s.data) == 4]
        assert struct.unpack('<I', ab.data)[0] in (fid(spell), copy.formid), key
        ab.data = struct.pack('<I', copy.formid)
        r.mark_dirty(); done.append(r.edid)
    for e, text in DESCS.items():
        rec(e).set('DESC', text.encode('cp1252') + b'\0')
        rec(e).mark_dirty()
    p.save(data / MAIN)
    print(f'{len(set(done))} perks fixed, {len(DESCS)} descriptions rewritten')


if __name__ == '__main__':
    main()
