"""2.3: flamer range legendaries (the owner's request, 2026-12-10).

    python tools/edits/gen_flamer_reach_23.py --ack "D:/Coding Projects/AgentCreationKit" --game "D:/Steam/steamapps/common/Fallout 4"

A flamer's reach is its projectile's Range (DNAM), not the weapon's MaxRange, so CLM's 54 range legendaries never
reached flamers. These five swap in their own copy of the vanilla Long flamer stream with a longer range, a longer
lifetime and a stretched spray model (tools/assets/flamer_reach.py), and win over every nozzle and barrel (tested
in game 2026-12-10). Any weapon (owner, 2026-12-10: "other people will want them"): on a gun the shots become this
flame stream. Guns only (not melee): tools/edits/weapon_types_23.py sets the target keywords, run it afterwards.

    Cookin'     1,536  (1.5x)                orange burn 2.5/s   balanced
    Grillin'    2,048  (2x)   +25% damage,   orange burn 5/s     OP
    Scorchin'   3,072  (3x)   +50% damage,   green burn 10/s     OP
    Meltin'     4,096  (4x)   +75% damage,   blue burn 20/s      OP
    Infernal   15,360  (15x)  +100% damage,  purple burn 40/s    OP

Works on the main plugin in the game's Data folder (FO4Edit must not have it open), in two steps like
gen_new_22.py: 1. tools/edits/flamer_reach_23.txt (apply_edits), 2. raw: ma_Flamer target keyword, OP flags.
Safe to re-run. Then run the loot / picker / concise / MCM / free-loose tools as after any new legendary.
"""
from __future__ import annotations

import argparse
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAIN = 'Custom Legendary Modifications Remade.esp'
OM, CO = 'A1ALMOMOD_Legendary_', 'co_A1ALMOMOD_Legendary_'
TEMPLATE = 'Weapon_Napalming'                      # one property: OverrideProjectile SET
DAMAGE_TEMPLATE = OM + 'Weapon_Annihilating'       # has AttackDamage MUL+ADD
RANGE_TEMPLATE = 'mod_Flamer_HoseMuzzle_Standard'  # vanilla nozzle with MinRange/MaxRange, copied for a moment
STREAM = 'FlamerProjectileStreamLong'              # vanilla Long stream: range 1024, lifetime 0.7, speed 1000
BS = chr(92)
# Colours (after the first in-game test showed orange fire): the visible fire is the add-on particle system
# MPSFlamerSprayLong01 (index 213) and an add-on light (196), see tools/assets/flamer_reach.py. Each colour gets an
# ADDN copy of both at the indexes its spray model uses, a recoloured nozzle light and a recoloured projectile light
# (the vanilla ones with the hue turned like the flame gradient: 90, 190, 250 degrees).
# colour: (particle add-on index, light add-on index, nozzle light RGB, projectile light RGB)
COLOURS = {
    'Green': (1571, 1581, (5, 151, 0), (76, 254, 44)),
    'Blue': (1572, 1582, (0, 55, 151), (44, 146, 254)),
    'Purple': (1573, 1583, (96, 0, 151), (152, 44, 254)),
}
IMPACT_TEMPLATE = OM + 'Weapon_Assaultrons'         # has ImpactDataSet SET
ENCH_TEMPLATE = OM + 'Weapon_Burning'               # has Enchantments ADD
CRIT_TEMPLATE = OM + 'Weapon_Searing'               # has CritEffect
# Burning targets (owner, 2026-12-10: "burning NPC fire effects to match"). Two vanilla records on the Flamer:
# - its on-hit enchantment FlamerFXEnchFireHit -> FXFireHitVisuals -> hit shader FireHitFXS (3 s of flames on the body);
# - its critical effect CritFire ("Immolation") -> CritFireEffect, whose vanilla scripts (FXShaderOnDeath,
#   FXScatterImpactEffectsOnDeath) burn the body with CritFireFXS, end on FireHitFXS, scatter CritFireBurnSprayImpactSet
#   and light it with FXCritFireLight.
# Each colour gets copies of all of them (models and gradients: tools/assets/flamer_reach.py); the legendary adds the
# coloured enchantment, tries to remove the vanilla one (Enchantments REM) and sets the coloured critical effect.
# The REM does nothing: the ninth test's log (2026-12-10) shows FXFireHitVisuals on every flamer hit, so the
# Flamer's own enchantment cannot be taken off by a mod (its WornHasKeyword condition does not stop it either). The
# orange it plays is stopped by A1ALMMGEF_FlamerBurnColourScript (tools/edits/flamer_burn_stop_orange_23.py). The scripts are vanilla; step 2 points their properties at the copies.
# colour: (death-spray flame add-on index, hit shader edge RGB (vanilla 237,82,7), immolation light RGB (255,116,40))
BURN = {
    'Green': (1601, (47, 237, 7), (72, 255, 40)),
    'Blue': (1602, (7, 124, 237), (40, 143, 255)),
    'Purple': (1603, (120, 7, 237), (152, 40, 255)),
}
# Fifth in-game test (2026-12-10): enemies standing in the coloured burning patches still burned orange. The patches
# (A1ALMHAZD_FlamerFire_*) were coloured, but they hurt with the vanilla FlameThrowerFireHazardSpell, whose
# FireHazardEffect has its own orange shader FireHazardFXS (palette FireFlameBasic03Grad, particles Fire01FXSP.nif,
# edge 233,121,20). Each colour now has its own spell -> effect -> shader. colour: edge RGB
HAZARD_BURN = {'Green': (26, 233, 20), 'Blue': (20, 96, 233), 'Purple': (156, 20, 233)}
# Sixth test (2026-12-10): red glowing patches inside the coloured body flames = the scripts' ender shader
# CritFireCharFXS (palette CritCharGrad, red embers). Each colour gets its own char shader too.
VANILLA_BURN = {'CritFireCharFXS': 0x00145365, 'CritFireBurnSprayImpactSet': 0x00145367, 'CritFireFXS': 0x0014237D, 'FireHitFXS': 0x0014237E}
# Impacts (third in-game test: small orange fires where the coloured flames hit). colour: (impact jet add-on index,
# lingering fire add-on index, its light RGB (vanilla FXMPSFireMed 242,112,49), hazard light RGB (vanilla
# FXFireLight01 151,98,62)); hues turned like the flames. Add-on indexes as in tools/assets/flamer_reach.py.
IMPACTS = {
    'Green': (1591, 1596, (82, 242, 49), (70, 151, 62)),
    'Blue': (1592, 1597, (49, 147, 242), (62, 100, 151)),
    'Purple': (1593, 1598, (144, 49, 242), (113, 62, 151)),
}

# key: (name, range, damage bonus, colour)
TIERS = {
    'Cookin': ("Cookin'", 1536, 0.0, None),
    'Grillin': ("Grillin'", 2048, 0.25, None),
    'Scorchin': ("Scorchin'", 3072, 0.5, 'green'),
    'Meltin': ("Meltin'", 4096, 0.75, 'blue'),
    'Infernal': ('Infernal', 15360, 1.0, 'purple'),
}
OP = {'Grillin', 'Scorchin', 'Meltin', 'Infernal'}
# Each tier's burn, damage over time: (damage a second, seconds). Each hit renews it (Extend Duration On Recast), so
# it burns while the stream is on the target and for the duration after the last hit. Owner, 2026-12-10 (after
# testing on Deathclaws and Super Mutants): the coloured tiers need a damage-over-time boost as well, not just the
# weapon damage; then Grillin' 5 and Cookin' 2.5 "to make it stand out". Cookin' and Grillin' burn orange
# (A1ALMMGEF_FlamerBurn_Orange, the vanilla fire shader). The vanilla FXFireHitVisuals our burns are copied from
# applies only to targets wearing a flame lining (condition WornHasKeyword dn_HasLining_FlameResistance), so the
# copies drop its conditions.
BURN_DOT = {'Cookin': (2.5, 5), 'Grillin': (5, 5), 'Scorchin': (10, 5), 'Meltin': (20, 5), 'Infernal': (40, 5)}
ORANGE = ('Cookin', 'Grillin')


def omod(key):
    return f'{OM}Weapon_FlamerReach_{key}'


def recipe(key):
    return f'{CO}Weapon_FlamerReach_{key}'


def proj(key):
    return f'A1ALMPROJ_FlamerReach_{key}'


def description(key, name, rng, dmg, colour):
    text = (f'Your weapon shoots a stream of fire that reaches {rng:,} units, {rng / 1024:g} times a flamer\'s '
            f'(1,024)')
    text += f', and deals {dmg:.0%} more damage' if dmg else ''
    dps, secs = BURN_DOT[key]
    text += (f'. Burns {colour}: ' if colour else '. Sets targets on fire: ') + \
        f'{dps:g} damage a second while the stream is on the target and for {secs} seconds after.'
    return text + ' On a flamer it overrides the nozzle and barrel range. (PC and Xbox.)'


def edits() -> list[str]:
    lines = [f'rec.copy | {RANGE_TEMPLATE} | A1ALMTMP_FlamerReachRange']
    for key, (name, rng, dmg, colour) in TIERS.items():
        o, c, p = omod(key), recipe(key), proj(key)
        lines += [
            f'rec.copy | {STREAM} | {p}',
            f'field.set | {p} | DNAM{BS}Range | {rng}',
            f'field.set | {p} | DNAM{BS}Lifetime | {round(0.7 * rng / 1024, 3)}',
            f'field.set | {p} | Model{BS}MODL | Effects{BS}CLM{BS}FlamerReach{key}01.nif',
            f'field.remove | {p} | Model{BS}MODT',
            f'rec.copy | {OM}{TEMPLATE} | {o}',
            f'text.set | {o} | FULL | CLM: {name}',
            f'text.set | {o} | DESC | {description(key, name, rng, dmg, colour)}',
            f'field.set | {o} | DATA{BS}Properties{BS}[0]{BS}Value 1 | @{p}',
            f'prop.add | {o} | MinRange | SET | {rng} | A1ALMTMP_FlamerReachRange',
            f'prop.add | {o} | MaxRange | SET | {rng} | A1ALMTMP_FlamerReachRange',
        ]
        if dmg:
            lines.append(f'prop.add | {o} | AttackDamage | MUL+ADD | {dmg} | {DAMAGE_TEMPLATE}')
        lines += [f'rec.copy | {CO}{TEMPLATE} | {c}', f'rec.copy | {CO}{TEMPLATE}FREE | {c}FREE',
                  f'field.set | {c} | CNAM | @{o}', f'field.set | {c}FREE | CNAM | @{o}']
    return (lines + ['rec.delete | A1ALMTMP_FlamerReachRange'] + colour_edits() + burn_edits() + char_edits()
            + hazard_burn_edits() + highlighting_edits() + orange_burn_edits() + dot_edits())


def colour_edits() -> list[str]:
    lines = []
    for colour, (fire_idx, light_idx, nozzle_rgb, proj_rgb) in COLOURS.items():
        fire, node = f'A1ALMADDN_FlamerFire_{colour}', f'A1ALMADDN_FlamerLight_{colour}'
        nozzle, flame = f'A1ALMLIGH_FlamerNozzle_{colour}', f'A1ALMLIGH_FlamerFlame_{colour}'
        lines += [f'rec.copy | MPSFlamerSprayLong01 | {fire}', f'field.set | {fire} | DATA | {fire_idx}',
                  f'field.set | {fire} | Model{BS}MODL | Effects{BS}CLM{BS}MPSFlamerSpray{colour}01.nif',
                  f'field.remove | {fire} | Model{BS}MODT',
                  f'rec.copy | LightTrapFlamethrowerNozzle | {nozzle}',
                  f'rec.copy | LightNodeTrapFlamethrowerNozzle | {node}', f'field.set | {node} | DATA | {light_idx}',
                  f'field.set | {node} | LNAM | @{nozzle}',
                  f'rec.copy | WeapLightFlamerFlame | {flame}']
        for light, rgb in ((nozzle, nozzle_rgb), (flame, proj_rgb)):
            lines += [f'field.set | {light} | DATA{BS}Color{BS}{c} | {v}' for c, v in zip(('Red', 'Green', 'Blue'), rgb)]
        lines += impact_edits(colour)
        for key, (_, _, _, c) in TIERS.items():
            if c == colour.lower():
                lines.append(f'field.set | {proj(key)} | DNAM{BS}Light | @{flame}')
                lines.append(f'prop.add | {omod(key)} | ImpactDataSet | SET | 431 | {IMPACT_TEMPLATE} | '
                             f'@A1ALMIPDS_Flamer_{colour}')
    for key, (name, rng, dmg, colour) in TIERS.items():
        lines.append(f'text.set | {omod(key)} | DESC | {description(key, name, rng, dmg, colour)}')
    return lines


def burn_edits() -> list[str]:
    """Coloured burning targets (see BURN). Step 2 swaps the impact set's list and the scripts' properties."""
    lines = []
    for colour, (spray_idx, edge, light_rgb) in BURN.items():
        hit, hit_mgef, ench = (f'A1ALMEFSH_FlamerBurn_{colour}', f'A1ALMMGEF_FlamerBurn_{colour}',
                               f'A1ALMEnch_FlamerBurn_{colour}')
        imm, light, spray = (f'A1ALMEFSH_FlamerImmolate_{colour}', f'A1ALMLIGH_FlamerImmolate_{colour}',
                             f'A1ALMADDN_FlamerImmolateSpray_{colour}')
        ipct, ipds = f'A1ALMIPCT_FlamerImmolate_{colour}', f'A1ALMIPDS_FlamerImmolate_{colour}'
        mgef, spel = f'A1ALMMGEF_FlamerImmolate_{colour}', f'A1ALMSPEL_FlamerImmolate_{colour}'
        grad = lambda stem: f'Effects{BS}Gradients{BS}CLM{BS}{stem}{colour}.dds'
        model = lambda m: f'Effects{BS}CLM{BS}{m}{colour}.nif'
        lines += [f'rec.copy | FireHitFXS | {hit}', f'field.set | {hit} | NAM8 | {grad("FireFlameBasic03Grad")}',
                  f'field.set | {hit} | Model{BS}MODL | {model("Fire02SmallFXSP")}', f'field.remove | {hit} | Model{BS}MODT']
        lines += [f'field.set | {hit} | DNAM{BS}Data{BS}Edge Effect - Color{BS}{c} | {v}'
                  for c, v in zip(('Red', 'Green', 'Blue'), edge)]
        lines += [f'rec.copy | FXFireHitVisuals | {hit_mgef}',
                  f'field.set | {hit_mgef} | Magic Effect Data{BS}DATA{BS}Hit Shader | @{hit}',
                  f'rec.copy | FlamerFXEnchFireHit | {ench}', f'field.set | {ench} | Effects{BS}[0]{BS}EFID | @{hit_mgef}',
                  f'rec.copy | CritFireFXS | {imm}', f'field.set | {imm} | NAM8 | {grad("CritCharGrad")}',
                  f'field.set | {imm} | Model{BS}MODL | {model("Fire01FXSP")}', f'field.remove | {imm} | Model{BS}MODT',
                  f'rec.copy | FXCritFireLight | {light}']
        lines += [f'field.set | {light} | DATA{BS}Color{BS}{c} | {v}' for c, v in zip(('Red', 'Green', 'Blue'), light_rgb)]
        lines += [f'rec.copy | MPSCritFireSprayTiny | {spray}', f'field.set | {spray} | DATA | {spray_idx}',
                  f'field.set | {spray} | Model{BS}MODL | {model("MPSCritFireSprayTiny")}',
                  f'field.remove | {spray} | Model{BS}MODT',
                  f'rec.copy | CritFireBurnSpray | {ipct}',
                  f'field.set | {ipct} | Model{BS}MODL | {model("ImpactCritFireBurnSplat")}',
                  f'field.remove | {ipct} | Model{BS}MODT',
                  f'rec.copy | CritFireBurnSprayImpactSet | {ipds}',
                  f'rec.copy | CritFireEffect | {mgef}', f'field.set | {mgef} | Magic Effect Data{BS}DATA{BS}Assoc. Item | @{light}',
                  f'rec.copy | CritFire | {spel}', f'field.set | {spel} | Effects{BS}[0]{BS}EFID | @{mgef}']
        for key, (_, _, _, c) in TIERS.items():
            if c == colour.lower():
                lines += [f'prop.add | {omod(key)} | Enchantments | ADD | 431 | {ENCH_TEMPLATE} | @{ench}',
                          f'prop.add | {omod(key)} | Enchantments | REM | 431 | {ENCH_TEMPLATE} | @FlamerFXEnchFireHit',
                          f'prop.add | {omod(key)} | CritEffect | SET | 431 | {CRIT_TEMPLATE} | @{spel}']
    return lines


def burn_ench(key, colour):
    return f'A1ALMEnch_FlamerBurn_{colour.capitalize() if colour else key}'


def dot_edits() -> list[str]:
    """Every tier's burn damage over time (BURN_DOT) and the descriptions that state it. Safe to re-run."""
    lines = []
    for key, (name, rng, dmg, colour) in TIERS.items():
        dps, secs = BURN_DOT[key]
        lines += [f'field.set | {burn_ench(key, colour)} | Effects{BS}[0]{BS}EFIT{BS}Magnitude | {dps}',
                  f'field.set | {burn_ench(key, colour)} | Effects{BS}[0]{BS}EFIT{BS}Duration | {secs}',
                  f'text.set | {omod(key)} | DESC | {description(key, name, rng, dmg, colour)}']
    return lines


def orange_burn_edits() -> list[str]:
    """Cookin' and Grillin's orange burn (see BURN_DOT). Run once (prop.add adds a property each run)."""
    mgef = 'A1ALMMGEF_FlamerBurn_Orange'
    lines = [f'rec.copy | FXFireHitVisuals | {mgef}']
    for key in ORANGE:
        ench = burn_ench(key, None)
        lines += [f'rec.copy | FlamerFXEnchFireHit | {ench}', f'field.set | {ench} | Effects{BS}[0]{BS}EFID | @{mgef}',
                  f'prop.add | {omod(key)} | Enchantments | ADD | 431 | {ENCH_TEMPLATE} | @{ench}']
    return lines


def char_edits() -> list[str]:
    """Coloured char shader for the immolation scripts (see VANILLA_BURN)."""
    return [line for colour in BURN for line in (
        f'rec.copy | CritFireCharFXS | A1ALMEFSH_FlamerChar_{colour}',
        f'field.set | A1ALMEFSH_FlamerChar_{colour} | NAM8 | Effects{BS}Gradients{BS}CLM{BS}CritCharGrad{colour}.dds')]


def hazard_burn_edits() -> list[str]:
    """Coloured burning for actors standing in the coloured burning patches (see HAZARD_BURN)."""
    lines = []
    for colour, edge in HAZARD_BURN.items():
        fxs, mgef = f'A1ALMEFSH_FlamerHazardBurn_{colour}', f'A1ALMMGEF_FlamerHazardBurn_{colour}'
        spel = f'A1ALMSPEL_FlamerHazardBurn_{colour}'
        lines += [f'rec.copy | FireHazardFXS | {fxs}',
                  f'field.set | {fxs} | NAM8 | Effects{BS}Gradients{BS}CLM{BS}FireFlameBasic03Grad{colour}.dds',
                  f'field.set | {fxs} | Model{BS}MODL | Effects{BS}CLM{BS}Fire01FXSP{colour}.nif',
                  f'field.remove | {fxs} | Model{BS}MODT']
        lines += [f'field.set | {fxs} | DNAM{BS}Data{BS}Edge Effect - Color{BS}{c} | {v}'
                  for c, v in zip(('Red', 'Green', 'Blue'), edge)]
        lines += [f'rec.copy | FireHazardEffect | {mgef}',
                  f'field.set | {mgef} | Magic Effect Data{BS}DATA{BS}Hit Shader | @{fxs}',
                  f'rec.copy | FlameThrowerFireHazardSpell | {spel}', f'field.set | {spel} | Effects{BS}[0]{BS}EFID | @{mgef}',
                  f'field.set | A1ALMHAZD_FlamerFire_{colour} | DNAM{BS}Effect | @{spel}']
    return lines


def highlighting_edits() -> list[str]:
    """2.3: two armour legendaries were both "CLM: Highlighting"; the 1.09 one (it also adds the recon scope's
    marking) becomes Recon Highlighting (owner, 2026-12-10). Editor IDs stay."""
    return [f'text.set | {e} | FULL | CLM: Recon Highlighting' for e in (
        OM + 'Weapon_Highlighting', 'A1ALMEnch_Constant_Effect_Custom_Effect_Highlighting',
        'A1ALMMISC_LooseMod_Weapon_Highlighting')]


def impact_edits(colour: str) -> list[str]:
    """Coloured copies of the Flamer's impacts (tools/assets/flamer_reach.py has the models): impact set ->
    impacts (surface, actor) -> FlameJetImpact model (+ jet add-on) and, on surfaces, the lingering fire hazard
    (model + fire add-on with its light, and the hazard's own light). The set's impact list is swapped in step 2."""
    jet_idx, fire_idx, fire_rgb, hazard_rgb = IMPACTS[colour]
    jet, fire = f'A1ALMADDN_FlamerJet_{colour}', f'A1ALMADDN_FlamerHazardFire_{colour}'
    fire_light, hazard_light = f'A1ALMLIGH_FlamerHazardFire_{colour}', f'A1ALMLIGH_FlamerHazard_{colour}'
    hazard, ipds = f'A1ALMHAZD_FlamerFire_{colour}', f'A1ALMIPDS_Flamer_{colour}'
    model = lambda m: f'Effects{BS}CLM{BS}{m}{colour}.nif'
    lines = [f'rec.copy | MPSFlameJet | {jet}', f'field.set | {jet} | DATA | {jet_idx}',
             f'field.set | {jet} | Model{BS}MODL | {model("MPSFlameJet")}', f'field.remove | {jet} | Model{BS}MODT',
             f'rec.copy | FXMPSFireMed | {fire_light}',
             f'rec.copy | MPSFireMed01 | {fire}', f'field.set | {fire} | DATA | {fire_idx}',
             f'field.set | {fire} | Model{BS}MODL | {model("MPSFireMed")}', f'field.remove | {fire} | Model{BS}MODT',
             f'field.set | {fire} | LNAM | @{fire_light}',
             f'rec.copy | FXFireLight01 | {hazard_light}',
             f'rec.copy | FlameThrowerImpactFireHazardMed | {hazard}',
             f'field.set | {hazard} | Model{BS}MODL | {model("FXFireMedSmokey")}',
             f'field.remove | {hazard} | Model{BS}MODT', f'field.set | {hazard} | DNAM{BS}Light | @{hazard_light}']
    for light, rgb in ((fire_light, fire_rgb), (hazard_light, hazard_rgb)):
        lines += [f'field.set | {light} | DATA{BS}Color{BS}{c} | {v}' for c, v in zip(('Red', 'Green', 'Blue'), rgb)]
    for src, new in (('FlameThrowerImpact', f'A1ALMIPCT_Flamer_{colour}'),
                     ('FlameThrowerImpactActor', f'A1ALMIPCT_FlamerActor_{colour}')):
        lines += [f'rec.copy | {src} | {new}', f'field.set | {new} | Model{BS}MODL | {model("FlameJetImpact")}',
                  f'field.remove | {new} | Model{BS}MODT']
    lines += [f'field.set | A1ALMIPCT_Flamer_{colour} | NAM2 | @{hazard}',
              f'rec.copy | FlameThrowerImpactSet | {ipds}']
    return lines


def strip_burn_conditions(data: Path, ack: Path) -> None:
    """The burns copy FXFireHitVisuals, whose condition (WornHasKeyword dn_HasLining_FlameResistance) lets it apply
    only to targets wearing a flame lining: drop the copies' conditions (see BURN_DOT). FO4Edit's field.remove
    can't reach an MGEF's Conditions, so the CTDA subrecords go here. Safe to re-run."""
    sys.path.insert(0, str(ack))
    from ack.plugin import Plugin

    p = Plugin.load(data / MAIN)
    n = 0
    for colour in [*BURN, 'Orange']:
        r = p.by_edid(f'A1ALMMGEF_FlamerBurn_{colour}')
        before = len(r.subrecords)
        r.subrecords[:] = [x for x in r.subrecords if x.sig not in ('CTDA', 'CIS1', 'CIS2')]
        if len(r.subrecords) != before:
            n += before - len(r.subrecords)
            r.mark_dirty()
    p.save(data / MAIN)
    print(f'burn conditions removed: {n}')


def write_raw(data: Path, ack: Path) -> None:
    sys.path.insert(0, str(ack))
    sys.path.insert(0, str(HERE.parent / 'config'))
    from ack.plugin import Plugin
    from ack.plugin.records import Subrecord
    from settings import on_conds

    p = Plugin.load(data / MAIN)
    by_edid = {r.edid: r for r in p.records() if r.edid}
    want = {}
    for key in TIERS:
        o = by_edid[omod(key)]
        want[o.formid] = key in OP
    item, glob = by_edid['A1ALMSET_ShowOP'].formid, by_edid['A1ALMSETG_ShowOP'].formid
    n = 0
    for c in p.records('COBJ'):
        cn = c.get('CNAM')
        if not cn or c.edid.endswith('_Unlocked') or struct.unpack('<I', cn.data)[0] not in want:
            continue
        subs = [s for s in c.subrecords if not (s.sig == 'CTDA' and struct.unpack_from('<HxxI', s.data, 8) in (
            (47, item), (74, glob)))]
        if want[struct.unpack('<I', cn.data)[0]]:
            last = max(i for i, s in enumerate(subs) if s.sig == 'CTDA')
            subs[last + 1:last + 1] = [Subrecord('CTDA', d) for d in on_conds(item, glob)]
        c.subrecords[:] = subs
        c.mark_dirty()
        n += 1
    assert n == 2 * len(TIERS), n      # costly and FREE
    # coloured impact sets: the vanilla set's two impacts (generic surface, actor) swapped for the colour's copies
    for colour in COLOURS:
        ipds = by_edid[f'A1ALMIPDS_Flamer_{colour}']
        swap = {0x000D76F4: by_edid[f'A1ALMIPCT_Flamer_{colour}'].formid,          # FlameThrowerImpact
                0x001EC111: by_edid[f'A1ALMIPCT_FlamerActor_{colour}'].formid}     # FlameThrowerImpactActor
        subs, n_swapped = [], 0
        for sub in ipds.subrecords:
            if sub.sig == 'PNAM':
                mat, imp = struct.unpack('<II', sub.data)
                if imp in swap.values():
                    n_swapped += 1
                else:
                    assert imp in swap, (colour, hex(imp))
                    sub, n_swapped = Subrecord('PNAM', struct.pack('<II', mat, swap[imp])), n_swapped + 1
            subs.append(sub)
        assert n_swapped == 2, (colour, n_swapped)
        ipds.subrecords[:] = subs
        ipds.mark_dirty()
    # burning: every impact of the death-spray set becomes the colour's; the copied scripts' properties point at
    # the colour's shaders and impact set (object properties hold the form ID as is: Fallout4.esm is master 0)
    for colour in BURN:
        if f'A1ALMIPDS_FlamerImmolate_{colour}' not in by_edid:
            continue
        ipds, ipct = by_edid[f'A1ALMIPDS_FlamerImmolate_{colour}'], by_edid[f'A1ALMIPCT_FlamerImmolate_{colour}'].formid
        ipds.subrecords[:] = [Subrecord('PNAM', sub.data[:4] + struct.pack('<I', ipct)) if sub.sig == 'PNAM' else sub
                              for sub in ipds.subrecords]
        ipds.mark_dirty()
        mgef = by_edid[f'A1ALMMGEF_FlamerImmolate_{colour}']
        new = {'CritFireCharFXS': by_edid[f'A1ALMEFSH_FlamerChar_{colour}'].formid,
               'CritFireBurnSprayImpactSet': ipds.formid,
               'CritFireFXS': by_edid[f'A1ALMEFSH_FlamerImmolate_{colour}'].formid,
               'FireHitFXS': by_edid[f'A1ALMEFSH_FlamerBurn_{colour}'].formid}
        vmad = mgef.get('VMAD').data
        for name, old in VANILLA_BURN.items():
            vmad = vmad.replace(struct.pack('<I', old), struct.pack('<I', new[name]))
        for name, fid in new.items():
            assert struct.pack('<I', fid) in vmad and struct.pack('<I', VANILLA_BURN[name]) not in vmad, (colour, name)
        mgef.subrecords[:] = [Subrecord('VMAD', vmad) if sub.sig == 'VMAD' else sub for sub in mgef.subrecords]
        mgef.mark_dirty()
    p.save(data / MAIN)
    print(f'{len(TIERS)} flame legendaries (any weapon), {len(OP)} OP; {len(COLOURS)} coloured impact and burn sets')


def apply(ack: Path, path: Path) -> None:
    r = subprocess.run([sys.executable, '-m', 'ack', 'xedit', 'run', 'apply_edits', MAIN, '--save', '--timeout', '900',
                        '--param', f'EDITS={path}'], cwd=ack, capture_output=True, text=True)
    result = (sorted((ack / 'private' / 'runs').glob('*-apply_edits'))[-1] / 'result.txt').read_text(encoding='utf8')
    print(result.splitlines()[0])
    if ' 0 errors' not in result.splitlines()[0]:
        raise SystemExit('\n'.join(l for l in result.splitlines() if l.startswith('ERROR')) + r.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ack', required=True)
    ap.add_argument('--game', required=True)
    ap.add_argument('--raw-only', action='store_true')
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--char-only', action='store_true', help='only the char shaders (safe to re-run)')
    ap.add_argument('--orange-burn', action='store_true',
                    help='only the orange burn of Cookin\' and Grillin\', the burns\' conditions removed, then --dot-only; run it once')
    ap.add_argument('--dot-only', action='store_true', help='only the burns\' damage over time and the descriptions (safe to re-run)')
    ap.add_argument('--hazard-only', action='store_true', help='only the burning-patch spells (safe to re-run)')
    ap.add_argument('--burning-only', action='store_true',
                    help='only the burning records and properties, and the Highlighting rename; run it once')
    ap.add_argument('--colours-only', action='store_true', help='only the colour and impact records, impact properties and descriptions (the rest already applied); '
                         'its prop.add lines add a property each run, so run it once')
    a = ap.parse_args()
    ack, data = Path(a.ack), Path(a.game) / 'Data'
    path = HERE / 'flamer_reach_23.txt'
    lines = (colour_edits() if a.colours_only else burn_edits() + highlighting_edits() if a.burning_only
             else orange_burn_edits() + dot_edits() if a.orange_burn else dot_edits() if a.dot_only else hazard_burn_edits() if a.hazard_only else char_edits() if a.char_only else edits())
    path.write_text('\n'.join(lines) + '\n', encoding='utf8')
    print(f'{len(lines)} edits')
    if a.list:
        return
    if not a.raw_only:
        apply(ack, path)
    if not a.list and not a.colours_only and not a.hazard_only and not a.char_only:
        strip_burn_conditions(data, ack)
    if not (a.colours_only or a.dot_only or a.orange_burn) and not a.list:
        write_raw(data, ack)


if __name__ == '__main__':
    main()
