"""2.3: gun legendaries only on guns, melee legendaries only on melee weapons (owner, 2026-12-10).

    python tools/edits/weapon_types_23.py --ack "D:/Coding Projects/AgentCreationKit" --game "D:/Steam/steamapps/common/Fallout 4"

Until 2.3 no CLM weapon legendary had Target OMOD Keywords (MNAM), so the workbench offered every one on every
weapon: projectile, ammo and range legendaries on a baseball bat, melee ones on a rifle. The owner's rule: gun
legendaries guns only, melee legendaries melee only, the rest (damage, criticals, effects on hit...) everywhere.

How a weapon is told apart: the workbench offers a mod if the weapon has any one of its MNAM keywords. Checked on
every Fallout 4 and DLC weapon with a legendary slot (2026-12-10):
- GUN_KEYWORDS: every gun has one (QuickkeyGun on most; the pipe guns, paintball guns and the Junk Jet get it
  only from their parts, but have WeaponTypeBallistic / WeaponTypePlasma / WeaponTypeJunkJet), no melee weapon has
  any; modded guns built like vanilla ones have them too;
- MELEE_KEYWORDS: every melee and unarmed weapon has one, no gun has any.
(Not covered, and never given legendaries: grenades, the Lucky Rabbit's Foot, RailwayRifle_Fake.)

Which legendary is which:
- gun: any property only guns have (RANGED_PROPERTIES: projectile, ammo, magazine, range, aim and recoil, reload,
  automatic, number of projectiles), or listed in GUN_ONLY (effects whose description is about shots, rounds,
  ammo, reloading or aiming);
- melee: listed in MELEE_ONLY (descriptions about melee, punches and power attacks);
- everything else: universal, no MNAM.
Only weapon mods (DATA form type WEAP) are sorted. Ten "Weapon_" legendaries are armour mods (form type ARMO: the
Concentratin' / Time Father's family, Highlighting, Titan's Wrath) and go on armour, so they are left alone.
Safe to re-run: MNAM is rewritten every time. New legendaries are sorted the same way when this is run again.
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

MAIN = 'Custom Legendary Modifications Remade.esp'
PREFIX = 'A1ALMOMOD_Legendary_Weapon_'
GUN_KEYWORDS = ['QuickkeyGun', 'WeaponTypeBallistic', 'WeaponTypePlasma', 'WeaponTypeLaser', 'WeaponTypeHeavyGun',
                'WeaponTypeJunkJet']
MELEE_KEYWORDS = ['WeaponTypeMelee1H', 'WeaponTypeMelee2H', 'WeaponTypeUnarmed']
# weapon OMOD property codes (xEdit's numbering): MinRange 2, MaxRange 3, AmmoCapacity 12, HasChargingReload 18,
# IsAutomatic 25, AimModel... 32-47, NumProjectiles 51, Ammo 61, ReloadSpeed 76, OverrideProjectile 80
RANGED_PROPERTIES = {2, 3, 12, 18, 25, *range(32, 48), 51, 61, 76, 80}
GUN_ONLY = {
    *(f'BioReactive_{v}' for v in ('Base_Explosive', 'Variant_Cryo', 'Variant_Fire', 'Variant_Nuclear',
                                   'Variant_Plasma', 'Variant_Pulse')),       # "your rounds explode"
    'CQC',                                                                  # three-round burst
    'Backstabbing', 'Backstabbing_Explosion',                               # "when your projectiles hit"
    'Pushing_Base_Basic', 'Pushing_Base_Explosively',                       # "(For ranged users)"
    'KeltasFactorium_QuickDraw', 'SynthFactorium_Flawed',                   # ammo
    'PointBlank', 'ShockingReloads', 'HealingBeam', 'GodCreator', 'Medics', 'VATSPenetrating', 'WidowMaking',
    'LongShot', 'Silenced',                                                 # +50% beyond 40 m; Pre-Suppressed
}
MELEE_ONLY = {
    'ChargedUp', 'Cleaving', 'DragonBlade', 'GrandSlam', 'OneManPunching',
    *(f'ExplosiveMelee_{v}' for v in ('Base_Explosive', 'Variant_Cryo', 'Variant_Fire', 'Variant_Gauss',
                                      'Variant_Nuclear', 'Variant_Plasma', 'Variant_Pulse')),
}


def properties(r) -> set[int]:
    d = r.get('DATA').data
    n = struct.unpack_from('<I', d, 4)[0]
    base = len(d) - 24 * n
    return {struct.unpack_from('<H', d, base + 24 * i + 8)[0] for i in range(n)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ack', required=True)
    ap.add_argument('--game', required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.ack)
    from ack.plugin import Plugin
    from ack.plugin.records import Subrecord

    data = Path(a.game) / 'Data'
    fo4 = Plugin.load(data / 'Fallout4.esm')
    kw = {r.edid: r.formid for r in fo4.records('KYWD')}
    mnam = {kind: Subrecord('MNAM', struct.pack(f'<{len(ks)}I', *(kw[k] for k in ks)))
            for kind, ks in (('gun', GUN_KEYWORDS), ('melee', MELEE_KEYWORDS))}

    p = Plugin.load(data / MAIN)
    assert p.masters[0] == 'Fallout4.esm'
    seen, count = set(), {'gun': 0, 'melee': 0, 'any': 0}
    for r in p.records('OMOD'):
        if not r.edid or not r.edid.startswith(PREFIX) or not p.is_own(r.formid):
            continue
        key = r.edid[len(PREFIX):]
        if r.get('DATA').data[10:14] != b'WEAP':            # an armour mod with a weapon name
            continue
        seen.add(key)
        gun = bool(properties(r) & RANGED_PROPERTIES) or key in GUN_ONLY
        melee = key in MELEE_ONLY
        assert not (gun and melee), key
        kind = 'gun' if gun else 'melee' if melee else 'any'
        subs = [s for s in r.subrecords if s.sig != 'MNAM']
        if kind != 'any':
            subs.insert(next(i for i, s in enumerate(subs) if s.sig == 'DATA') + 1, mnam[kind])
        r.subrecords[:] = subs
        r.mark_dirty()
        count[kind] += 1
    missing = (GUN_ONLY | MELEE_ONLY) - seen
    assert not missing, f'listed but not in the plugin: {sorted(missing)}'
    p.save(data / MAIN)
    print(f"weapon legendaries: {count['gun']} guns only, {count['melee']} melee only, {count['any']} any weapon")


if __name__ == '__main__':
    main()
