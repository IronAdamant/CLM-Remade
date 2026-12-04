"""2.2: new legendaries from the post-2.1 shortlist (Xiroim's requests and the author's go-ahead, 2026-11-23).

    python tools/edits/gen_new_22.py --ack "D:/Coding Projects/AgentCreationKit" --game "D:/Steam/steamapps/common/Fallout 4"

Works on the main plugin in the game's Data folder (FO4Edit must not have it open), in two steps:
1. tools/edits/new_22.txt (apply_edits): copies of working records with their fields changed. Vanilla effects are
   copied into CLM (A1ALM...) and the copies used, as everywhere else in CLM.
2. Written directly: conditions, perk entry points, script properties, abilities, OP flags.
Safe to re-run (copies that exist are skipped, step 2 rewrites the same data). --raw-only skips step 1.

Scripted (PC and Xbox), in scripted(): Doom-Bringin', Archimedes Callin' (OP), Ghostin', Party Poppin', Fracturin',
  Killin' Spree, Outnumbered, Shockin' Reloads, Charged Up; Cloakin', Stinkin', Cold Shoulder, Pain-Fuelled,
  Snitchin', Better Part of Valour, Panic Button, Callin' in a Favour, Adaptin', Streakin', Snack-Powered (2).
  Records only: Part Pickin'.
One script per behaviour: the 2.1 scripts are unchanged, and each new behaviour is its own script (several are
copies of a 2.1 script with one job: OnBlock from OnMelee; OnHitNova / Restore / FromBehind / Blink from
OnHitArmour; KillStreak from OnKillArmour).
Blocking (scripted: PC and Xbox), A1ALMMGEF_OnBlockEffect:
  Barbed Wirin' / Razor-Plated (OP)   melee attackers bleed (the Untouchable family's missing element)
  Parryin' (12 variants)              Untouchable's effects, only on a melee hit you blocked (Xiroim)
                                      (Elements: A1ALMMGEF_OnBlockElementsEffect, one roll per element per block)
  Inspirin' Defence                   after a blocked melee hit: faster unarmed attacks and half damage for 15 s;
                                      no stagger while blocking (Xiroim)
Records only (every platform):
  Adrenaline Rushin' (Xiroim), Mercy Killin', Kindlin' / Venom Chasin' / Frostbitin', Bone Collectin', Lady Luck's,
  Slaggin', Long Shot'n, Point Blank, Junkie's Platin', Light-Fingered, Protectron's Glare
(Mesmerizin' became a script effect in round 4, A1ALMMGEF_MesmerizeEffect; Top Form was removed then.)

After the first 2.2 test round (2026-12): Matrix Dodgin' was removed; Charged Up, Snitchin', Party Poppin', Doom-Bringin',
Slaggin', Junkie's Platin' and Parryin' (Elements, Spook, Poison, Bleed) were rebuilt. Records that are no longer
used are deleted in step 2 (DELETED), so a re-run cannot bring them back.
Round 2 (2026-12-04, log review): Charged Up rebuilt as a hidden perk's Apply Combat Hit Spell; Party Poppin's burst
placed by its script; Parryin' (Poison) 50 over 5 s; Barbed Wirin' / Razor-Plated / Parryin' (Bleed) show blood.
Conditions of a timed effect are (best guess from testing) re-checked while it runs, so no enchantment here is
conditioned on its own effect: per-target flags are CLM actor values (A1ALMAV_...) that the scripts set and clear.

Entry point and condition function numbers are Fallout 4's own, read from FO4Edit's tables.
Then: tools/loot/families.py, plan.py, generate.py; tools/config/picker.py, concise.py, mcm.py; debug/build_recorder.py.
"""
from __future__ import annotations

import argparse
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAIN = 'Custom Legendary Modifications Remade.esp'
OM = 'A1ALMOMOD_Legendary_'
CO = 'co_A1ALMOMOD_Legendary_'
PROP = 'DATA\\Properties\\[{}]\\Value 1'
BALANCED_ARMOUR, OP_ARMOUR = 'Armor_BallisticProtection_50P', 'Armor_Brutal'
ENCH_TEMPLATE = 'A1ALMEnch_Constant_Effect_Custom_Effect_BallisticProtection_50P'
PERK_TEMPLATE = 'A1ALMPERK_Legendary_Hidden_Armor_SprintReduceAPCost_75P'
PERK_MGEF_TEMPLATE = 'A1ALMMGEF_Constant_Effect_Custom_Effect_Perk_SprintReduceAPCost_75P'
SCRIPT_MGEF_TEMPLATE = 'A1ALMMGEF_Constant_Effect_OnMeleeHits_Spook'    # constant, self, script
TARGET_MGEF_TEMPLATE = 'A1ALMMGEF_Target_Effect_Hostile_Poison'         # fire and forget, touch, has a duration
ABILITY_TEMPLATE = 'A1ALMSPEL_Ability_Armor_Momentum'                   # ability holding one scripted effect
TIMED_ABILITY_TEMPLATE = 'A1ALMSPEL_Ability_Armor_Momentum_Rush'        # ability with value effects
CONTACT_ENCH = 'A1ALMEnch_FaF_Contact_Target_Hostile_Push'               # weapon, on hit, 1 effect
WEAPON_ENCH = 'A1ALMEnch_Constant_Effect_Custom_Effect_Bloodlust'        # weapon, constant, 1 effect
PUSH_MGEF = 'A1ALMMGEF_Target_Effect_Hostile_PushActorAway'              # fire and forget, touch, script, instant
TIMED_TARGET_MGEF = 'A1ALMMGEF_Target_Effect_Hostile_Shrink'             # the same, with a duration
SELF_TIMED_MGEF = 'A1ALMMGEF_Cinematic_Camera'                           # fire and forget, self, script, timed
SELF_SPELL = 'A1ALMSPEL_Weapon_Cinematic'                                # fire and forget, self (2 effects)
UNTOUCHABLE_SPELL ='A1ALMSPELL_Hostile_Custom_Effect_Untouchable_Ingred_'
MG = 'A1ALMMGEF_Fortify_'
HEAL, UNRAD = MG + 'Effect_Health_Regen', MG + 'Effect_RestoreRads'
SPEED, JUMP, ANIM = MG + 'Effect_Movement_Speed_Mult', MG + 'Effect_Movement_Jump_Height_Mult', MG + 'Effect_AnimationMult'
DR, ER = MG + 'Resistance_Damage', MG + 'Resistance_Energy'

# Fallout4.esm form IDs
PLAYER_REF, POISON_RESIST, POISON_SHADER, XMARKER = 0x14, 0x2E4, 0x6F123, 0x3B
HEALTH, ACTION_POINTS, AGGRESSION, CONFIDENCE, PLAYER_FACTION = 0x2D4, 0x2D5, 0x2BC, 0x2BD, 0x1C21C
ACTOR_TYPES = [0x13794, 0x13795, 0x13798, 0x2CB73, 0x6D7B6, 0xEAFB7, 0xB2BF3, 0x2CB71, 0x10C3CE, 0x317AA]
# (NPC, Creature, Animal, Robot, SuperMutant, Ghoul, Turret, Mirelurk, Synth, Deathclaw)
MELEE_1H, MELEE_2H, HAND_TO_HAND, UNARMED = 0x4A0A4, 0x4A0A5, 0x226453, 0x5240E
ACTOR_TYPE_NPC, ADDICTION_COUNT = 0x13794, 0x1EB998
RECON_QUEST, RECON_TARGETS = 0xA07F3, 2     # ReconScopeQuest and its collection of marked targets (alias 2)
LIMBS = [0x36E, 0x36F, 0x370, 0x371, 0x36C, 0x36D]      # left/right arm, left/right leg, head, torso condition
BURNING = [0x1B88D0, 0x1B88D1, 0x084A4F, 0x06E51A, 0x1B3F72, 0x1478EA]     # incendiary, flame damage type, crit fire
POISONED = [0x0856FA, 0x06F12A, 0x1FE6A2, 0x1FE6B3, 0x0628E8]              # poison damage type, creature, legendary
CHILLED = [0x084A52, 0x06F128, 0x072DF5, 0x18C354, 0x18C356, 0x18C357, 0x1478EB, 0x249DB9]   # cryo cold, slow, freeze
# condition functions, operators, flags
GET_DISTANCE, GET_VALUE, GET_RANDOM, ANIM_TYPE, HAS_MGEF, VATS_MODE = 1, 14, 77, 108, 214, 224
IS_ESSENTIAL, HEALTH_PCT, HAS_KEYWORD, IS_BLOCKING, WORN_HAS_KEYWORD = 354, 430, 560, 569, 682
POWER_ATTACK = 673
EQ, NE, GT, GE, LT, LE = range(6)
OR = 1
# perk entry points (id, condition tabs) and functions
INCOMING_STAGGER, WEAPON_DAMAGE, INCOMING_DAMAGE = (33, 2), (35, 3), (36, 3)   # 35: owner, weapon, target
PICKPOCKET, INCOMING_EXPLOSION = (56, 3), (124, 1)
LIST_ON_DEATH, HIT_SPELL = (9, 2), (51, 3)      # 9: owner, target; 51: owner, weapon, target
SET, ADD, MUL, ADD_LIST, SELECT_SPELL = 1, 2, 3, 8, 10
# magic effect DATA flags
HOSTILE, RECOVER, DETRIMENTAL, NO_DURATION = 1 << 0, 1 << 1, 1 << 2, 1 << 9
# object modification properties (weapons), as FO4Edit numbers them; step 2 checks them against working legendaries
OMOD_PROPERTY = {'Speed': 0, 'AmmoCapacity': 12, 'AimModelMinConeDegrees': 33, 'AimModelMaxConeDegrees': 34,
                 'NumProjectiles': 51}
OMOD_VALUE_TYPE, OMOD_FUNCTION = {'Int': 0, 'Float': 1}, {'SET': 0, 'MUL+ADD': 1, 'ADD': 2}

OP = {'Armor_PerkV_Untouchable_Bleed_Razor', 'Armor_Parrying_Pacify', 'Armor_Parrying_Paralyze',
      'Weapon_ArchimedesCalling'}
NEW = []
# records of earlier versions of this file that nothing uses any more: deleted in step 2 if they are there
DELETED = [OM + 'Armor_MatrixDodging', CO + 'Armor_MatrixDodging', CO + 'Armor_MatrixDodgingFREE',
           CO + 'Armor_MatrixDodging_Unlocked', 'A1ALMMISC_LooseMod_Armor_MatrixDodging',
           'A1ALMEnch_Constant_Effect_Custom_Effect_MatrixDodging', 'A1ALMPERK_Legendary_Hidden_Armor_MatrixDodging',
           'A1ALMMGEF_Constant_Effect_Custom_Effect_Perk_MatrixDodging',
           # Charged Up's first build (perk with "Apply Combat Hit Spell" and marker effects; the third build uses
           # the perk, enchantment and effect names again) and its second (on-hit enchantment, conditions on Target)
           'A1ALMMGEF_Marker_Charge_1', 'A1ALMMGEF_Marker_Charge_2',
           'A1ALMMGEF_Marker_Charge_3', 'A1ALMSPEL_Charge_Build', 'A1ALMSPEL_Charge_Release',
           'A1ALMEnch_FaF_Contact_Target_Hostile_ChargedUp',
           # Snitchin's first build (a copy of the Recon scope's spell, cast by script)
           'A1ALMMGEF_Snitch_Mark', 'A1ALMSPEL_Snitch_Mark',
           # Parryin' (Elements): three effects with a 50% roll each
           'A1ALMMGEF_Constant_Effect_OnBlock_Freeze_50P', 'A1ALMMGEF_Constant_Effect_OnBlock_Fire_50P',
           'A1ALMMGEF_Constant_Effect_OnBlock_Shock_50P',
           # Mesmerizin's first build (on-hit enchantment with the chance as a condition)
           'A1ALMEnch_FaF_Contact_Target_Hostile_Mesmerizing',
           # Top Form: removed before release (owner's call, 2026-12-04: hard to notice, not in 2.1)
           OM + 'Weapon_TopForm', CO + 'Weapon_TopForm', CO + 'Weapon_TopFormFREE', CO + 'Weapon_TopForm_Unlocked',
           'A1ALMMISC_LooseMod_Weapon_TopForm', 'A1ALMKW_WeaponPerk_Weapon_TopForm',
           'A1ALMPERK_Legendary_Hidden_Weapon_TopForm', 'A1ALMMGEF_Constant_Effect_Custom_Effect_Perk_TopForm',
           'A1ALMEnch_Constant_Effect_Custom_Effect_TopForm']
RAW = []          # (kind, edid, arg) for step 2
lines = ['# Generated by gen_new_22.py - edit that, not this file.']


# ---------------------------------------------------------------- step 1 builders
def legendary(new, template, recipes, name, desc):
    NEW.append(new)
    lines.extend([f'rec.copy | {OM}{template} | {OM}{new}', f'text.set | {OM}{new} | FULL | {name}',
                  f'text.set | {OM}{new} | DESC | {desc}', f'rec.copy | {CO}{recipes} | {CO}{new}',
                  f'rec.copy | {CO}{recipes}FREE | {CO}{new}FREE', f'field.set | {CO}{new} | CNAM | @{OM}{new}',
                  f'field.set | {CO}{new}FREE | CNAM | @{OM}{new}'])


def armour(key, name, desc, ench, template=BALANCED_ARMOUR, recipes=None):
    legendary(f'Armor_{key}', template, recipes or (OP_ARMOUR if f'Armor_{key}' in OP else template), name, desc)
    lines.append(f'field.set | {OM}Armor_{key} | {PROP.format(0)} | @{ench}')


def effects_of(edid, effects):
    for i, (mgef, mag, *rest) in enumerate(effects):
        lines.append(f'field.set | {edid} | Effects\\[0]\\EFID | @{mgef}' if i == 0 else f'effect.add | {edid} | 0 | @{mgef}')
        lines.append(f'effect.magnitude | {edid} | {i} | {mag}')
        lines.append(f'field.set | {edid} | Effects\\[{i}]\\EFIT\\Duration | {rest[0] if rest else 0}')


def enchantment(edid, name, effects, template=ENCH_TEMPLATE, conditions=None):
    """effects: [(magic effect, magnitude[, duration])]; conditions: per effect, written in step 2."""
    lines.extend([f'rec.copy | {template} | {edid}', f'text.set | {edid} | FULL | {name}'])
    effects_of(edid, effects)
    RAW.append(('effects', edid, (effects, conditions or [[] for _ in effects])))


def spell(edid, name, template, effects, conditions=None, drop=0):
    """drop: effects of the template beyond the first, removed before ours are set."""
    lines.extend([f'rec.copy | {template} | {edid}', f'text.set | {edid} | FULL | {name}'])
    # (step 2 writes the whole effect list, so the template's other effects need no removing here)
    effects_of(edid, effects)
    RAW.append(('effects', edid, (effects, conditions or [[] for _ in effects])))


def perk(key, name, side='Armor'):
    """A hidden perk and the magic effect that gives it; returns both."""
    p, m = f'A1ALMPERK_Legendary_Hidden_{side}_{key}', f'A1ALMMGEF_Constant_Effect_Custom_Effect_Perk_{key}'
    lines.extend([f'rec.copy | {PERK_TEMPLATE} | {p}', f'text.set | {p} | FULL | CLM Perk: {name}',
                  f'rec.copy | {PERK_MGEF_TEMPLATE} | {m}', f'text.set | {m} | FULL | CLM Perk: {name}',
                  f'field.set | {m} | Magic Effect Data\\DATA\\Perk to Apply | @{p}'])
    return p, m


def script_effect(edid, name, script, props, template=SCRIPT_MGEF_TEMPLATE):
    lines.extend([f'rec.copy | {template} | {edid}', f'text.set | {edid} | FULL | {name}'])
    RAW.append(('vmad', edid, (script, props)))


def target_effect(edid, name, archetype, av):
    """A fire-and-forget touch effect (with a duration) on another actor value, from the poison effect."""
    lines.extend([f'rec.copy | {TARGET_MGEF_TEMPLATE} | {edid}', f'text.set | {edid} | FULL | {name}',
                  f'field.set | {edid} | Magic Effect Data\\DATA\\Archetype | {archetype}',
                  f'field.set | {edid} | Magic Effect Data\\DATA\\Actor Value | @{av}'])
    RAW.append(('plain', edid, None))


def on_hit_weapon(key, name, desc, effects, conditions=None, template='Weapon_Chilling'):
    e = f'A1ALMEnch_FaF_Contact_Target_Hostile_{key}'
    enchantment(e, name, effects, template=CONTACT_ENCH, conditions=conditions)
    legendary(f'Weapon_{key}', template, template, name, desc)
    lines.append(f'field.set | {OM}Weapon_{key} | {PROP.format(0)} | @{e}')


def weapon_perk(key, name, desc, entries, props_in_step2=False):
    """Bloodlust's chain: keyword on the legendary, constant enchantment giving a hidden perk. entries: a function of
    the keyword returning [(entry point, function, value, {tab: conditions})]. props_in_step2: the legendary already
    exists as a copy of another (rec.copy skips it), so step 2 writes Bloodlust's two properties onto it."""
    kw, p = f'A1ALMKW_WeaponPerk_Weapon_{key}', f'A1ALMPERK_Legendary_Hidden_Weapon_{key}'
    m, e = f'A1ALMMGEF_Constant_Effect_Custom_Effect_Perk_{key}', f'A1ALMEnch_Constant_Effect_Custom_Effect_{key}'
    plain = name.replace('CLM: ', '')
    lines.extend([f'rec.copy | A1ALMKW_WeaponPerk_Weapon_Bloodlust | {kw}',
                  f'rec.copy | A1ALMPERK_Legendary_Hidden_Weapon_Bloodlust | {p}', f'text.set | {p} | FULL | CLM Perk: {plain}',
                  f'text.set | {p} | DESC | {desc}',
                  f'rec.copy | A1ALMMGEF_Constant_Effect_Custom_Effect_Perk_Bloodlust | {m}',
                  f'text.set | {m} | FULL | CLM Perk: {plain}',
                  f'field.set | {m} | Magic Effect Data\\DATA\\Perk to Apply | @{p}',
                  f'rec.copy | {WEAPON_ENCH} | {e}', f'text.set | {e} | FULL | {name}',
                  f'field.set | {e} | Effects\\[0]\\EFID | @{m}'])
    legendary(f'Weapon_{key}', 'Weapon_Bloodlust', 'Weapon_Bloodlust', name, desc)
    if props_in_step2:
        RAW.append(('omod_like', f'{OM}Weapon_{key}', (f'{OM}Weapon_Bloodlust', [kw, e])))
    else:
        lines.extend([f'field.set | {OM}Weapon_{key} | {PROP.format(0)} | @{kw}',
                      f'field.set | {OM}Weapon_{key} | {PROP.format(1)} | @{e}'])
    RAW.append(('entries', p, entries(kw)))


def melee_props(**kw):
    """A1ALMMGEF_OnMeleeEffect's properties (A1ALMMGEF_OnBlockEffect, its blocked-hits-only copy, takes the same
    and a timed ability)."""
    props = [('WeaponTypeHandtoHand', 'form', HAND_TO_HAND), ('WeaponTypeUnarmed', 'form', UNARMED),
             ('WeaponTypeMelee1H', 'form', MELEE_1H), ('WeaponTypeMelee2H', 'form', MELEE_2H),
             ('ChanceToCast', 'float', kw.get('chance', 1.0)), ('Cooldown', 'float', kw.get('cooldown', 0.0))]
    if 'spell' in kw:
        props.append(('SpellToCast', 'form', kw['spell']))
    if 'ability' in kw:
        props += [('SelfAbility', 'form', kw['ability']), ('AbilitySeconds', 'float', kw['seconds'])]
    return props


# ---------------------------------------------------------------- the legendaries
def blocking():
    # ---- Barbed Wirin' / Razor-Plated: the Untouchable family's bleed
    # their bleed shows: a copy of the bleed effect with a copy of the base game's heavy blood shader (round 2; the
    # weapon bleed legendaries keep the plain effect)
    bleed_fx, bleed = 'A1ALMEFSH_Bleed', 'A1ALMMGEF_Target_Effect_Hostile_Bleed_Visible'
    lines.extend([f'rec.copy | BloodSplatterHeavy | {bleed_fx}',
                  f'rec.copy | A1ALMMGEF_Target_Effect_Hostile_Bleed | {bleed}', f'text.set | {bleed} | FULL | CLM: Bleeding'])
    RAW.append(('shader', bleed, bleed_fx))
    for key, name, desc, mag, razor in (
            ('Bleed', "CLM: Barbed Wirin'", 'Hit me with that and you will bleed for it: melee attackers bleed for 15 '
             'damage over 5 seconds. (PC and Xbox.)', 3, ''),
            ('Bleed_Razor', 'CLM: Razor-Plated', 'Melee attackers are cut to ribbons: they bleed for 125 damage over 5 '
             'seconds. (PC and Xbox.)', 25, '_Razor')):
        sp = UNTOUCHABLE_SPELL + 'Bleed' + razor
        spell(sp, name, UNTOUCHABLE_SPELL + 'Fire', [(bleed, mag, 5)])
        m = f'A1ALMMGEF_Constant_Effect_OnMeleeHits_{key}'
        script_effect(m, name, 'A1ALMMGEF_OnMeleeEffect', melee_props(spell=sp))
        e = f'A1ALMEnch_Constant_Effect_Untouchable_{key}'
        enchantment(e, name, [(m, 0)], template='A1ALMEnch_Constant_Effect_Untouchable_Fire')
        armour(f'PerkV_Untouchable_{key}', name, desc, e, template='Armor_PerkV_Untouchable_Fire',
               recipes='Armor_PerkV_Untouchable_Paralyze' if razor else 'Armor_PerkV_Untouchable_Fire')

    # ---- Parryin': Untouchable's effects, only on a melee hit the wearer blocked (Xiroim)
    # Parryin's own spells (the Untouchable ones stay as they are): poison at half strength, and the fear that
    # Terrifyin' uses (no area, 10 seconds; Untouchable's has an area of 40 and did nothing on a parry)
    # (round 2: 250 over 5 s was still too strong; now Stinkin's 10 a second)
    spell('A1ALMSPEL_Parry_Poison', "CLM: Parryin' (Poison)", UNTOUCHABLE_SPELL + 'Poison',
          [('A1ALMMGEF_Target_Effect_Hostile_Poison', 10, 5)])
    spell('A1ALMSPEL_Parry_Spook', "CLM: Parryin' (Spook)", UNTOUCHABLE_SPELL + 'Fire',
          [('A1ALMMGEF_Target_Effect_Demoralize', 9999, 10)])
    parry = {  # variant: Untouchable legendary (recipes), its spell (or Parryin's own), what happens to the attacker
        'Fire': ('Fire', 'Fire', 'bursts into flames'), 'Freeze': ('Freeze', 'CryoFreeze', 'is frozen solid'),
        'Shock': ('Electrified', 'Electrical', 'is shocked'),
        'Poison': ('Poison', 'A1ALMSPEL_Parry_Poison', 'is poisoned for 50 damage over 5 seconds'),
        'Rad': ('Rad', 'Rad', 'is irradiated'), 'Bleed': ('Fire', 'Bleed', 'bleeds for 15 damage over 5 seconds'),
        'Disarm': ('Disarm', 'Disarm', 'drops their weapon'), 'Knockdown': ('Knockdown', 'Knockdown', 'is knocked down'),
        'Frenzy': ('Frenzy', 'Frenzy', 'turns on everyone around them'),
        'Spook': ('Spook', 'A1ALMSPEL_Parry_Spook', 'flees in terror for 10 seconds'),
        'Pacify': ('Pacify', 'Pacify', 'loses the will to fight'), 'Paralyze': ('Paralyze', 'Paralyze', 'is paralyzed'),
    }
    for v, (untouchable, sp, what) in parry.items():
        name = f"CLM: Parryin' ({'Paralyzed' if v == 'Paralyze' else v})"
        m = f'A1ALMMGEF_Constant_Effect_OnBlock_{v}'
        script_effect(m, name, 'A1ALMMGEF_OnBlockEffect',
                      melee_props(spell=sp if sp.startswith('A1ALM') else UNTOUCHABLE_SPELL + sp))
        e = f'A1ALMEnch_Constant_Effect_Parrying_{v}'
        enchantment(e, name, [(m, 0)], template='A1ALMEnch_Constant_Effect_Untouchable_Fire')
        t = f'Armor_PerkV_Untouchable_{untouchable}'
        armour(f'Parrying_{v}', name, f'Block a melee hit and your attacker {what}. (PC and Xbox.)', e, template=t, recipes=t)
    # one effect and one script instance: three effects each rolled on every hit event of a block (test round 1)
    name, m = "CLM: Parryin' (Elements)", 'A1ALMMGEF_Constant_Effect_OnBlock_Elements'
    script_effect(m, name, 'A1ALMMGEF_OnBlockElementsEffect', melee_props()[:4] + [
        ('Spells', 'objects', [UNTOUCHABLE_SPELL + sp for sp in ('CryoFreeze', 'Fire', 'Electrical')]),
        ('ChanceEach', 'float', 0.5), ('Lockout', 'float', 0.5)])
    e = 'A1ALMEnch_Constant_Effect_Parrying_Elements'
    enchantment(e, name, [(m, 0)], template='A1ALMEnch_Constant_Effect_Untouchable_Fire')
    armour('Parrying_Elements', name, 'Block a melee hit and your attacker has a 50% chance each to be frozen, set on '
           'fire and shocked. (PC and Xbox.)', e, template='Armor_PerkV_Untouchable_Elements',
           recipes='Armor_PerkV_Untouchable_Elements')

    # ---- Inspirin' Defence (Xiroim)
    name = "CLM: Inspirin' Defence"
    desc = ('After you block a melee hit, your unarmed attacks are 50% faster and you take 50% less damage from '
            'weapons and explosions for 15 seconds; blocking again restarts the 15 seconds. While you block, you '
            'cannot be staggered. Counts once, however many pieces have it. (The 15-second boost is PC and Xbox only.)')
    p2, m2 = perk('InspiringDefence_Guard', "Inspirin' Defence (guard)")
    RAW.append(('entries', p2, [(INCOMING_DAMAGE, MUL, 0.5, {}), (INCOMING_EXPLOSION, MUL, 0.5, {})]))
    buff = 'A1ALMSPEL_Ability_Armor_InspiringDefence_Buff'
    spell(buff, name + ' (boost)', TIMED_ABILITY_TEMPLATE, [(ANIM, 0.5), (m2, 0)],
          conditions=[[(ANIM_TYPE, EQ, 0.0, 0)], []], drop=1)         # 0 = hand to hand: fists and knuckles
    s, a = 'A1ALMMGEF_Constant_Effect_Armor_InspiringDefence', 'A1ALMSPEL_Ability_Armor_InspiringDefence'
    script_effect(s, name, 'A1ALMMGEF_OnBlockEffect', melee_props(ability=buff, seconds=15.0))
    lines.extend([f'rec.copy | {ABILITY_TEMPLATE} | {a}', f'text.set | {a} | FULL | {name}'])
    p, m = perk('InspiringDefence', "Inspirin' Defence")
    lines.append(f'text.set | {p} | DESC | {desc}')
    RAW.append(('ability', p, (a, s, [(INCOMING_STAGGER, MUL, 0.0, {0: [(IS_BLOCKING, EQ, 1.0, 0)]})])))
    e = 'A1ALMEnch_Constant_Effect_Custom_Effect_InspiringDefence'
    enchantment(e, name, [(m, 0)])
    armour('InspiringDefence', name, desc, e)


def records_only():
    # ---- Adrenaline Rushin' (Xiroim)
    low = [(HEALTH_PCT, LT, 0.4, 0)]
    e = 'A1ALMEnch_Constant_Effect_Custom_Effect_AdrenalineRushing'
    # JUMP is a bonus on top of normal (JumpHeightMult starts at 0): 0.5 = 50% higher (was 1.5 until 2026-12-04)
    enchantment(e, "CLM: Adrenaline Rushin'", [(HEAL, 2), (HEAL, 2), (UNRAD, 2), (UNRAD, 2), (SPEED, 20), (JUMP, 0.5)],
                conditions=[[], low, [], low, low, low])
    armour('AdrenalineRushing', "CLM: Adrenaline Rushin'",
           'You heal 2 health and lose 2 rads every second. Below 40% health that becomes 4 each, you run 20% faster '
           'and you jump 50% higher.', e)

    # ---- weapons whose perk changes the damage (tabs: 0 wielder, 1 weapon, 2 target)
    def mercy(kw):
        return [(WEAPON_DAMAGE, MUL, 1.5, {0: [(WORN_HAS_KEYWORD, EQ, 1.0, kw)],
                                           2: [(HEALTH_PCT, LT, 0.4, 0), (HEALTH_PCT, GE, 0.1, 0)]}),
                (WEAPON_DAMAGE, MUL, 10.0, {0: [(WORN_HAS_KEYWORD, EQ, 1.0, kw)],
                                            2: [(HEALTH_PCT, LT, 0.1, 0), (IS_ESSENTIAL, EQ, 0.0, 0)]})]
    weapon_perk('MercyKilling', "CLM: Mercy Killin'", '+50% damage to targets below 40% health. Below 10% they just '
                'drop: ten times the damage (not against essential characters).', mercy)

    def afflicted(own, vanilla):
        def entries(kw):
            mgefs = own + vanilla
            conds = [(HAS_MGEF, EQ, 1.0, x, OR if i < len(mgefs) - 1 else 0) for i, x in enumerate(mgefs)]
            return [(WEAPON_DAMAGE, MUL, 1.5, {0: [(WORN_HAS_KEYWORD, EQ, 1.0, kw)], 2: conds})]
        return entries
    T = 'A1ALMMGEF_Target_Effect_Hostile_'
    weapon_perk('Kindling', "CLM: Kindlin'", '+50% damage to targets that are on fire.',
                afflicted([T + 'Fire', T + 'Fire_TargetActor', 'A1ALMMGEF_Aura_Fire'], BURNING))
    weapon_perk('VenomChasing', "CLM: Venom Chasin'", '+50% damage to targets that are poisoned.',
                afflicted([T + 'Poison'], POISONED))
    weapon_perk('Frostbiting', "CLM: Frostbitin'", '+50% damage to targets that are chilled or frozen.',
                afflicted([T + 'Cold', 'A1ALMMGEF_Aura_Slow'], CHILLED))

    weapon_perk('BoneCollecting', "CLM: Bone Collectin'", '+20% damage for each crippled limb on your target, each on '
                'top of the last: three times the damage against a target with everything crippled.',
                lambda kw: [(WEAPON_DAMAGE, MUL, 1.2, {0: [(WORN_HAS_KEYWORD, EQ, 1.0, kw)],
                                                       2: [(GET_VALUE, LE, 0.0, limb)]}) for limb in LIMBS])

    def luck(kw):       # two independent coins: nothing or double, then half of the doubles become triples
        worn = (WORN_HAS_KEYWORD, EQ, 1.0, kw)
        return [(WEAPON_DAMAGE, MUL, 0.0, {0: [worn, (GET_RANDOM, LT, 50.0, 0)]}),
                (WEAPON_DAMAGE, MUL, 2.0, {0: [worn]}),
                (WEAPON_DAMAGE, MUL, 1.5, {0: [worn, (GET_RANDOM, LT, 50.0, 0)]})]
    weapon_perk('LadyLucks', "CLM: Lady Luck's", 'Every hit is a gamble: half of them do no damage at all, the other '
                'half deal double or triple.', luck)

    far = [(GET_DISTANCE, GT, 2800.0, PLAYER_REF)]
    near = [(GET_DISTANCE, LT, 350.0, PLAYER_REF)]
    guns = [(HAS_KEYWORD, EQ, 0.0, k) for k in (MELEE_1H, MELEE_2H, HAND_TO_HAND, UNARMED)]
    weapon_perk('LongShot', "CLM: Long Shot'n", '+50% damage to targets more than 40 metres away.',
                lambda kw: [(WEAPON_DAMAGE, MUL, 1.5, {0: [(WORN_HAS_KEYWORD, EQ, 1.0, kw)], 2: far})])
    weapon_perk('PointBlank', 'CLM: Point Blank', '+50% damage to targets within 5 metres. Guns only.',
                lambda kw: [(WEAPON_DAMAGE, MUL, 1.5, {0: [(WORN_HAS_KEYWORD, EQ, 1.0, kw)], 1: guns, 2: near})])

    # ---- Slaggin': the target's resistances drop for everyone
    # Value Modifier with Recover, as Disheartenin' (Peak Value Modifier does nothing in a hit effect: 2.1 testing);
    # the glow is the poison effect's shader with CLM's purple palette and without its (green) particles
    glow = 'A1ALMEFSH_Slag'
    lines.extend([f'rec.copy | PoisonDamageFXS | {glow}',
                  f'text.set | {glow} | NAM8 | Effects\\Gradients\\CLM\\CritLaserPurpleGrad.dds'] + [
                  f'field.set | {glow} | DNAM\\Data\\Edge Effect - Color\\{c} | {v}'
                  for c, v in (('Red', 140), ('Green', 40), ('Blue', 200))])
    RAW.append(('no_model', glow, None))
    slag = []
    for av in ('DamageResist', 'EnergyResist', 'FireResist', 'FrostResist', 'PoisonResist'):
        m = f'A1ALMMGEF_Target_Effect_Hostile_Slag_{av}'
        target_effect(m, f"CLM: Hostile Effect [Slagged: {av}]", 'Value Modifier', av)
        RAW.append(('slag', m, glow))
        slag.append((m, 50, 8))
    on_hit_weapon('Slagging', "CLM: Slaggin'", 'Hits slag the target for 8 seconds: 50 less damage, energy, fire, cryo '
                  'and poison resistance, for you and everyone fighting beside you. Slagged targets glow purple.', slag)

    # ---- Mesmerizin': a calmed human (Fallout 4 has no Mesmetron to copy; this is CLM's own). The 1-in-10 roll is a
    # hidden perk's (Apply Combat Hit Spell), made once per hit, as the base game rolls its chance effects. The first
    # build rolled it as a condition of the enchantment's effect, which is checked again while the effect lasts, so
    # the calm went off and on at random instead of lasting 10 seconds (2026-12 review). The legendary started as an
    # on-hit legendary (a copy of Chilling): step 2 gives it Bloodlust's keyword and enchantment properties.
    calm = 'A1ALMMGEF_Target_Effect_Mesmerize'
    # round 3: a Calm effect (a copy of Demoralize) never took hold in testing (its script never even started), so
    # round 4 makes it a plain script effect, like the other timed target effects: the script keeps the target out of
    # the fight for the 10 s, and a pink glow (Slaggin's shader, pink) marks it. Scripted, so PC and Xbox only.
    lines.extend([f'rec.copy | {TIMED_TARGET_MGEF} | {calm}', f'text.set | {calm} | FULL | CLM: Mesmerized',
                  f'field.set | {calm} | Magic Effect Data\\DATA\\Archetype | Script',      # the copy is kept
                  f'field.set | {calm} | Magic Effect Data\\DATA\\Actor Value | 00000000',
                  f'text.set | {calm} | DNAM | Mesmerised: stands dazed and will not fight.'])
    pink = 'A1ALMEFSH_Mesmerize'
    lines.extend([f'rec.copy | PoisonDamageFXS | {pink}',
                  f'text.set | {pink} | NAM8 | Effects\\Gradients\\CLM\\CritLaserPinkGrad.dds'] + [
                  f'field.set | {pink} | DNAM\\Data\\Edge Effect - Color\\{c} | {v}'
                  for c, v in (('Red', 255), ('Green', 80), ('Blue', 200))])
    RAW.append(('no_model', pink, None))
    RAW.append(('shader', calm, pink))
    RAW.append(('vmad', calm, ('A1ALMMGEF_MesmerizeEffect', [('Aggression', 'form', AGGRESSION),
                                                              ('Interval', 'float', 0.5)])))
    mez = 'A1ALMSPEL_Mesmerize'
    spell(mez, "CLM: Mesmerizin'", 'A1ALMSPELL_Hostile_Custom_Effect_Punching_Spook', [(calm, 9999, 10)])
    desc = ('One hit in ten mesmerises a human target: they stop fighting, glow pink and stand dazed for 10 seconds, '
            'even if you keep hitting them. (PC and Xbox.)')
    weapon_perk('Mesmerizing', "CLM: Mesmerizin'", desc,
                lambda kw: [(HIT_SPELL, SELECT_SPELL, mez, {0: [(WORN_HAS_KEYWORD, EQ, 1.0, kw), (GET_RANDOM, LT, 10.0, 0)],
                                                           2: [(HAS_KEYWORD, EQ, 1.0, ACTOR_TYPE_NPC),
                                                               (HAS_MGEF, EQ, 0.0, calm)]})],
                props_in_step2=True)

    # ---- Spooky: in testing (round 4), enemies ran from the wearer even before being attacked, so the text now
    # leads with that (owner's call); the ranged immunity is unchanged (tools/edits/fix_perks_22.py)
    spooky = 'Enemies run from you in fear, even before you attack them. Ranged attacks cannot hurt you.'
    lines.extend([f'text.set | {r} | DESC | {spooky}' for r in (
        'A1ALMOMOD_Legendary_Armor_Damage_Immune_Ranged', 'A1ALMPERK_Legendary_Armor_RangedAttackImmunity',
        'A1ALMPERK_Legendary_Hidden_Armor_RangedAttackImmunity')])

    # ---- armour
    e = 'A1ALMEnch_Constant_Effect_Custom_Effect_JunkiesPlating'
    # exclusive tiers, as the base game's own tiered enchantments (not five stacked +10s of one effect)
    tiers = [(av, 10 * k) for k in range(1, 6) for av in (DR, ER)]
    enchantment(e, "CLM: Junkie's Platin'", tiers,
                conditions=[[(GET_VALUE, EQ if k < 5 else GE, float(k), ADDICTION_COUNT)] for k in range(1, 6)
                            for _ in (DR, ER)])
    armour('JunkiesPlating', "CLM: Junkie's Platin'", '+10 damage and energy resistance for every chem addiction whose '
           "withdrawal you are suffering, up to +50 with five (counted as the base game's Junkie's does: not while a "
           'dose of that chem is still working).', e)

    p, m = perk('LightFingered', 'Light-Fingered')
    RAW.append(('entries', p, [(PICKPOCKET, ADD, 25.0, {})]))
    e = 'A1ALMEnch_Constant_Effect_Custom_Effect_LightFingered'
    enchantment(e, 'CLM: Light-Fingered', [(m, 0)])
    armour('LightFingered', 'CLM: Light-Fingered', '+25% chance to pick a pocket, on top of the Pickpocket perk. '
           'Counts once, however many pieces have it.', e)

    # ---- Protectron's Glare: five beams for one cell (the laser and its critical effect stay the weapon's own)
    legendary('Weapon_ProtectronsGlare', 'Weapon_Scattering_Base_RedLaser', 'Weapon_Scattering_Base_RedLaser',
              "CLM: Protectron's Glare", 'Fires a tight spread of five laser beams for one energy cell. Half the fire '
              'rate and a smaller magazine.')
    S = OM + 'Weapon_'      # (a legendary that has such a property, property, value type, function, value)
    RAW.append(('omod_props', S + 'ProtectronsGlare', [
        (S + 'Scattering_Base_RedLaser', 'NumProjectiles', 'Int', 'ADD', 4),
        (S + 'SuperShotgunning', 'Speed', 'Float', 'MUL+ADD', -0.5),
        (S + 'ShockgunSurgeons', 'AmmoCapacity', 'Float', 'MUL+ADD', -0.33),
        (S + 'ShotgunSurgeons_Alpha_RedLaser', 'AimModelMinConeDegrees', 'Float', 'MUL+ADD', 0.25),
        (S + 'ShotgunSurgeons_Alpha_RedLaser', 'AimModelMaxConeDegrees', 'Float', 'MUL+ADD', 0.25)]))


def scripted_ability(key, name, desc, script, props, entries=()):
    """Script effect in an ability given by a hidden perk (counts once however many pieces); returns the enchantment."""
    s, a = f'A1ALMMGEF_Constant_Effect_Armor_{key}', f'A1ALMSPEL_Ability_Armor_{key}'
    script_effect(s, name, script, props)
    lines.extend([f'rec.copy | {ABILITY_TEMPLATE} | {a}', f'text.set | {a} | FULL | {name}'])
    p, m = perk(key, name.replace('CLM: ', ''))
    lines.append(f'text.set | {p} | DESC | {desc}')
    RAW.append(('ability', p, (a, s, list(entries))))
    e = f'A1ALMEnch_Constant_Effect_Custom_Effect_{key}'
    enchantment(e, name, [(m, 0)])
    return e


def scripted_armour(key, name, desc, script, props):
    armour(key, name, desc, scripted_ability(key, name, desc, script, props))


def ability(edid, name, effects, conditions=None):
    spell(edid, name, TIMED_ABILITY_TEMPLATE, effects, conditions, drop=1)


def marker(edid, name, template):
    """A magic effect that does nothing, for conditions and scripts to look for."""
    lines.extend([f'rec.copy | {template} | {edid}', f'text.set | {edid} | FULL | {name}', f'field.remove | {edid} | . | VMAD'])


def wielder_script(key, name, desc, script, props, op=False):
    """A scripted constant effect on whoever holds the weapon (Cinematic Excellence's chain)."""
    k = f'A1ALMMGEF_Constant_Effect_Weapon_{key}'
    script_effect(k, name, script, props)
    e = f'A1ALMEnch_Constant_Effect_Custom_Effect_{key}'
    enchantment(e, name, [(k, 0)], template='A1ALMEnch_Constant_Effect_Custom_Effect_CinematicExcellence')
    legendary(f'Weapon_{key}', 'Weapon_CinematicExcellence', 'Weapon_Decimating' if op else 'Weapon_CinematicExcellence',
              name, desc)
    lines.append(f'field.set | {OM}Weapon_{key} | {PROP.format(0)} | @{e}')


def hit_props(health=True, **kw):
    """Properties of A1ALMMGEF_OnHitArmourEffect and of the single-purpose on-hit scripts made from it."""
    return [('Health', 'form', HEALTH)] * health + [(n, 'objects' if n == 'ActorTypes' else 'bool' if isinstance(v, bool) else
                                            'float' if isinstance(v, float) else 'form', v) for n, v in kw.items()]


def scripted():
    PC = ' (PC and Xbox.)'
    # ---- shared pieces
    ghost = 'A1ALMMGEF_Ghost_Chameleon'                       # CLM's Stealth Boy field, as a timed effect
    lines.extend([f'rec.copy | A1ALMMGEF_Constant_Effect_Custom_Effect_Chameleon_StealthBoy50P | {ghost}',
                  f'text.set | {ghost} | FULL | CLM: Stealth Field (timed)',
                  f'field.set | {ghost} | Magic Effect Data\\DATA\\Casting Type | Fire and Forget'])
    for secs in (2, 3):
        spell(f'A1ALMSPEL_Ghost_{secs}s', 'CLM: Stealth Field', SELF_SPELL, [(ghost, 0, secs)], drop=1)
    tiers = []                                                # +10% ... +50% damage, as abilities
    for k in range(1, 6):
        p, m = perk(f'DamageTier_{k}', f'Damage +{k}0%', side='Weapon')
        RAW.append(('entries', p, [(WEAPON_DAMAGE, MUL, 1.0 + 0.1 * k, {})]))
        ability(f'A1ALMSPEL_Ability_DamageTier_{k}', f'CLM: Damage +{k}0%', [(m, 0)])
        tiers.append(f'A1ALMSPEL_Ability_DamageTier_{k}')
    tier1_effect = 'A1ALMMGEF_Constant_Effect_Custom_Effect_Perk_DamageTier_1'
    small, big, party = 'A1ALMEXP_Fracture', 'A1ALMEXP_Archimedes', 'A1ALMEXP_PartyPopper'
    for x, dmg, inner, outer, force in ((small, 50, 100, 220, 100), (big, 400, 350, 700, 500)):
        lines.extend([f'rec.copy | A1ALMEXP_BioReactive_Base_MissileExplosion | {x}', f'field.set | {x} | DATA\\Damage | {dmg}',
                      f'field.set | {x} | DATA\\Inner Radius | {inner}', f'field.set | {x} | DATA\\Outer Radius | {outer}',
                      f'field.set | {x} | DATA\\Force | {force}'])
    # Party Poppin': the burst is a sky burst, so a rocket carries it up, as the base game's mortar does when it is
    # destroyed (an explosion on the ground that launches the firework projectile)
    rocket, launch = 'A1ALMPROJ_PartyPopper', 'A1ALMEXP_PartyPopper_Launch'
    lines.extend([f'rec.copy | DLC05FireworkExplosionPeonyBlue | {party}', f'field.set | {party} | DATA\\Damage | 0',
                  f'rec.copy | DLC05FireworkProjectilePeonyBlue | {rocket}',
                  f'field.set | {rocket} | DNAM\\Explosion | @{party}',
                  f'field.set | {rocket} | DNAM\\Explosion - Alt. Trigger - Timer | 1.2',
                  f'rec.copy | DLC05FireworkExplosionPeonyBlueDestruction | {launch}'])
    # round 2: the rocket went up but never burst, so the script also sets the burst off 1200 units above the body
    # 1.2 s later (where the rocket is by then: speed 1000); the launch now throws the body (force, no damage).
    # Round 3: the force did not move the body, so the script also gives it an upward impulse (Lift)
    RAW.append(('expl', party, {}))
    RAW.append(('expl', launch, {'projectile': rocket, 'spread': 20.0, 'force': 250.0}))
    doom_flash = 'A1ALMEXP_DoomStrike'                         # a harmless spark where Doom lands
    lines.append(f'rec.copy | ElectricalExplosionSmall | {doom_flash}')
    RAW.append(('expl', doom_flash, {}))
    for flag, what in (('A1ALMAV_Doomed', "1 while a Doom-Bringin' strike is waiting to land on this actor"),
                       ('A1ALMAV_Popped', "not 0 once Party Poppin' has set off its firework at this body"),
                       ('A1ALMAV_Fractured', "the limbs Fracturin' last saw crippled on this actor, one bit each")):
        lines.extend([f'rec.copy | AddictionCount | {flag}', f'text.set | {flag} | DESC | CLM flag for scripts: {what}.'])
        RAW.append(('flag', flag, None))

    # ---- weapons: effects on the target
    def strike(key, name, desc, script, props, seconds, template='Weapon_Chilling', chance=None, once=True):
        """once: only on a target that does not have the effect yet. Not for an effect with a timer or a delay: the
        condition turns false as soon as the effect is on, and that seems to end it (test round 1), so those pass
        once=False and their scripts keep count themselves."""
        m = f'A1ALMMGEF_Target_Effect_Hostile_{key}'
        script_effect(m, name, script, props, template=TIMED_TARGET_MGEF)
        conds = [(GET_RANDOM, LT, chance, 0)] if chance else [(HAS_MGEF, EQ, 0.0, m)] if once else []
        on_hit_weapon(key, name, desc, [(m, 0, seconds)], conditions=[conds], template=template)
        return m

    strike('DoomBringing', "CLM: Doom-Bringin'", 'Hits mark the target with Doom: 1.5 seconds later it lands for 60 extra '
           'damage, with a flash. A doomed target cannot be doomed again until it lands.' + PC,
           'A1ALMMGEF_DelayedStrikeEffect',
           [('Health', 'form', HEALTH), ('Delay', 'float', 1.5), ('Damage', 'float', 60.0), ('Blast', 'form', doom_flash),
            ('BusyFlag', 'form', 'A1ALMAV_Doomed')], 4, once=False)
    cd, cds = 'A1ALMMGEF_Marker_Archimedes', 'A1ALMSPEL_Archimedes_Cooldown'
    marker(cd, 'CLM: Archimedes recharging', SELF_TIMED_MGEF)
    spell(cds, 'CLM: Archimedes recharging', SELF_SPELL, [(cd, 0, 60)], drop=1)
    strike('ArchimedesCalling', "CLM: Archimedes Callin'", 'Your hit paints the target. Three seconds later the sky '
           'answers: 400 damage to everything around it. Once a minute. Outdoors only.' + PC,
           'A1ALMMGEF_DelayedStrikeEffect',
           [('Health', 'form', HEALTH), ('Delay', 'float', 3.0), ('Blast', 'form', big), ('CooldownEffect', 'form', cd),
            ('CooldownSpell', 'form', cds)], 5, template='Weapon_Decimating', once=False)
    strike('Ghosting', "CLM: Ghostin'", 'One hit in ten cloaks you like a Stealth Boy for 2 seconds.' + PC,
           'A1ALMMGEF_CastOnCasterEffect', [('SpellToCast', 'form', 'A1ALMSPEL_Ghost_2s')], 0, chance=10.0)
    strike('PartyPopping', "CLM: Party Poppin'", 'Whatever you kill goes out with a firework: a rocket goes up from '
           'the body and bursts overhead.' + PC, 'A1ALMMGEF_ExplodeOnDeathEffect',
           [('Blast', 'form', launch), ('DoneFlag', 'form', 'A1ALMAV_Popped'), ('Burst', 'form', party),
            ('Marker', 'form', XMARKER), ('BurstHeight', 'float', 1200.0), ('BurstDelay', 'float', 1.2),
            ('Lift', 'float', 1500.0), ('LiftDelay', 'float', 0.2)], 5, once=False)
    strike('Fracturing', "CLM: Fracturin'", 'When you cripple a limb it bursts: 50 damage to everyone within 3 metres '
           'of your target.' + PC, 'A1ALMMGEF_FractureEffect',
           [('Limbs', 'objects', LIMBS), ('Blast', 'form', small), ('Crippled', 'form', 'A1ALMAV_Fractured')], 1,
           once=False)

    # ---- weapons: effects on the wielder
    wielder_script('KillingSpree', "CLM: Killin' Spree", 'Each kill within 15 seconds of the last adds +10% damage, up '
                   'to +50%. Stop killing and it fades.' + PC, 'A1ALMMGEF_KillStreakEffect',
                   [('StreakAbilities', 'objects', tiers), ('StreakSeconds', 'float', 15.0)])
    wielder_script('Outnumbered', 'CLM: Outnumbered', '+10% damage for every enemy within 15 metres of you in combat, '
                   'up to +50%.' + PC, 'A1ALMMGEF_CrowdEffect',
                   [('Tiers', 'objects', tiers), ('ActorTypes', 'objects', ACTOR_TYPES), ('Radius', 'float', 1050.0)])
    stun = 'A1ALMSPEL_ReloadNova_Stun'
    spell(stun, "CLM: Shockin' Reloads", UNTOUCHABLE_SPELL + 'Paralyze', [('A1ALMMGEF_Target_Effect_Hostile_Paralyze', 0, 2)])
    wielder_script('ShockingReloads', "CLM: Shockin' Reloads", 'Reloading lets off a shock wave: enemies within 4 '
                   'metres are stunned for 2 seconds. Once every 10 seconds.' + PC, 'A1ALMMGEF_ReloadNovaEffect',
                   [('NovaSpell', 'form', stun), ('ActorTypes', 'objects', ACTOR_TYPES), ('Radius', 'float', 280.0),
                    ('Cooldown', 'float', 10.0)])

    # ---- Charged Up: light melee hits build charge, a power attack spends it. Bloodlust's chain (keyword, constant
    # enchantment, hidden perk); the perk's two Apply Combat Hit Spell entries, conditioned on the wielder's power
    # attack, cast one of two instant script effects on whoever was hit; each charge is an ability giving a perk with
    # the power-attack bonus (as the damage tiers above, which work in Killin' Spree). Round 2 (2026-12-04): the
    # second build had an on-hit enchantment whose conditions ran on "Target", which a hit does not have: nothing ran.
    name, kw = 'CLM: Charged Up', 'A1ALMKW_WeaponPerk_Weapon_ChargedUp'
    charges = []
    for k in (1, 2, 3):
        p, m = perk(f'ChargedUp_{k}', f'Charge {k}', side='Weapon')
        lines.append(f'text.set | {p} | DESC | Charged Up, {k} of 3: +{40 * k}% damage on your next power attack.')
        RAW.append(('entries', p, [(WEAPON_DAMAGE, MUL, 1.0 + 0.4 * k,
                                    {0: [(WORN_HAS_KEYWORD, EQ, 1.0, kw), (POWER_ATTACK, EQ, 1.0, 0)]})]))
        ability(f'A1ALMSPEL_Ability_Charge_{k}', f'CLM: Charge {k}', [(m, 0)])
        charges.append(f'A1ALMSPEL_Ability_Charge_{k}')
    hit = {}
    for kind, release in (('Build', False), ('Release', True)):
        m = f'A1ALMMGEF_Target_Effect_Charge_{kind}'
        script_effect(m, name, 'A1ALMMGEF_ChargeEffect', [('Tiers', 'objects', charges), ('Release', 'bool', release)]
                      + ([('Flash', 'form', doom_flash)] if release else []), template=PUSH_MGEF)
        hit[kind] = f'A1ALMSPEL_ChargedUp_{kind}'
        spell(hit[kind], name, 'A1ALMSPELL_Hostile_Custom_Effect_Punching_Spook', [(m, 0, 0)])

    def charge_entries(kw):
        worn = (WORN_HAS_KEYWORD, EQ, 1.0, kw)
        return [(HIT_SPELL, SELECT_SPELL, hit['Build'], {0: [worn, (POWER_ATTACK, EQ, 0.0, 0)]}),
                (HIT_SPELL, SELECT_SPELL, hit['Release'], {0: [worn, (POWER_ATTACK, EQ, 1.0, 0)]})]
    weapon_perk('ChargedUp', name, 'For melee weapons. Light hits store charge, up to 3; your next power attack '
                'spends it for +40% damage per charge, with an electric flash.' + PC, charge_entries)

    # ---- armour: reactions to being hit
    scripted_armour('Cloaking', "CLM: Cloakin'", 'Get hit in melee and you vanish: a Stealth Boy field for 3 seconds, '
                    'once every 30 seconds. Counts once, however many pieces have it.' + PC, 'A1ALMMGEF_OnMeleeEffect',
                    melee_props(spell='A1ALMSPEL_Ghost_3s', cooldown=30.0) + [('IsSelfCast', 'bool', True)])
    stink = 'A1ALMSPEL_Stinking_Poison'
    spell(stink, "CLM: Stinkin'", UNTOUCHABLE_SPELL + 'Poison', [('A1ALMMGEF_Target_Effect_Hostile_Poison', 10, 6)])
    scripted_armour('Stinking', "CLM: Stinkin'", 'When something hits you there is a 25% chance you let off a toxic '
                    'cloud: every enemy within 5 metres takes 60 poison damage over 6 seconds. Once every 30 seconds.' + PC,
                    'A1ALMMGEF_OnHitNovaEffect',
                    hit_props(NovaSpell=stink, Radius=350.0, ActorTypes=ACTOR_TYPES,
                              ChanceToCast=0.25, Cooldown=30.0))
    scripted_armour('ColdShoulder', 'CLM: Cold Shoulder', 'When you are hit below half health, a frost nova freezes '
                    'every enemy within 5 metres. Once every 45 seconds.' + PC, 'A1ALMMGEF_OnHitNovaEffect',
                    hit_props(NovaSpell=UNTOUCHABLE_SPELL + 'CryoFreeze', Radius=350.0, ActorTypes=ACTOR_TYPES,
                              LowHealthPercentage=0.5, Cooldown=45.0))
    scripted_armour('PainFuelled', 'CLM: Pain-Fuelled', 'Every hit you take gives you 10 Action Points, at most once a '
                    'second.' + PC, 'A1ALMMGEF_OnHitRestoreEffect',
                    hit_props(health=False, Value=ACTION_POINTS, Amount=10.0, Cooldown=1.0))
    # the Recon scope's mark is nothing but membership of its quest's collection of targets (ReconScopeScript)
    scripted_armour('Snitching', "CLM: Snitchin'", 'Anyone who hurts you is marked for 15 seconds, as a Recon scope '
                    'marks them. Counts once, however many pieces have it.' + PC, 'A1ALMMGEF_OnHitMarkEffect',
                    [('Targets', 'alias', (RECON_QUEST, RECON_TARGETS)), ('Seconds', 'float', 15.0)])
    guard = 'A1ALMSPEL_Ability_Valour_Guard'
    ability(guard, 'CLM: Better Part of Valour', [('A1ALMMGEF_Constant_Effect_Custom_Effect_Perk_InspiringDefence_Guard', 0)])
    scripted_armour('BetterPartOfValour', 'CLM: Better Part of Valour', 'Below 30% health, a hit from behind or from '
                    'the side steels you: 50% less damage from weapons and explosions for 6 seconds.' + PC,
                    'A1ALMMGEF_OnHitFromBehindEffect',
                    hit_props(LowHealthPercentage=0.3, SelfAbility=guard, AbilitySeconds=6.0, Cooldown=6.0))
    scripted_armour('PanicButton', 'CLM: Panic Button', 'Hit at 20% health or less, you blink 10 metres away from your '
                    'attacker and vanish for 2 seconds. Outdoors only; once every 2 minutes.' + PC,
                    'A1ALMMGEF_OnHitBlinkEffect',
                    hit_props(Distance=700.0, SelfSpell='A1ALMSPEL_Ghost_2s', LowHealthPercentage=0.2, Cooldown=120.0))
    troops, call, favour = 'A1ALMLVLN_Favour_Minutemen', 'A1ALMMGEF_Favour_Allies', 'A1ALMSPEL_Favour_Call'
    lines.append(f'rec.copy | LCharMinutemen | {troops}')
    script_effect(call, "CLM: Callin' in a Favour", 'A1ALMMGEF_SummonAlliesEffect',
                  [('Ally', 'form', troops), ('AllyFaction', 'form', PLAYER_FACTION), ('Aggression', 'form', AGGRESSION),
                   ('Confidence', 'form', CONFIDENCE), ('Count', 'int', 2)], template=SELF_TIMED_MGEF)
    spell(favour, "CLM: Callin' in a Favour", SELF_SPELL, [(call, 0, 60)], drop=1)
    scripted_armour('CallingInAFavour', "CLM: Callin' in a Favour", 'Drop below 25% health and help arrives: two '
                    'Minutemen fight beside you for 60 seconds. Once every 5 minutes.' + PC, 'A1ALMMGEF_OnHitArmourEffect',
                    hit_props(SelfSpell=favour, LowHealthPercentage=0.25, Cooldown=300.0))

    # ---- armour: Adaptin', Streakin', Snack-Powered
    adapt = []
    for key, mgef in (('Energy', ER), ('Rad', MG + 'Resistance_Radiation_Exposure'), ('Fire', MG + 'Resistance_Fire'),
                      ('Cryo', MG + 'Resistance_Cryo'), ('Ballistic', DR)):
        ability(f'A1ALMSPEL_Ability_Adapt_{key}', f"CLM: Adaptin' ({key})", [(mgef, 100)])
        adapt.append(f'A1ALMSPEL_Ability_Adapt_{key}')
    scripted_armour('Adapting', "CLM: Adaptin'", 'After a hit you gain +100 resistance to that kind of damage for 10 '
                    'seconds: energy (lasers and plasma), radiation (gamma guns), fire (flamers), cryo, or ballistic '
                    'for everything else. One kind at a time.' + PC, 'A1ALMMGEF_AdaptEffect',
                    [('Types', 'objects', [0x092A84, 0x092A85, 0x225762, 0x225760, 0x22575F]),       # laser plasma gamma flamer cryolator
                     ('Abilities', 'objects', [adapt[0], adapt[0], adapt[1], adapt[2], adapt[3], adapt[4]]),
                     ('Seconds', 'float', 10.0)])
    streak = []
    for k in range(1, 6):
        ability(f'A1ALMSPEL_Ability_Streak_{k}', f"CLM: Streakin' ({k})", [(DR, 10 * k), (ER, 10 * k), (HEAL, k)])
        streak.append(f'A1ALMSPEL_Ability_Streak_{k}')
    scripted_armour('Streaking', "CLM: Streakin'", 'Each kill within 20 seconds of the last gives +10 damage and energy '
                    'resistance and 1 health a second, up to five kills. Stop killing and it fades.' + PC,
                    'A1ALMMGEF_KillStreakEffect',
                    [('StreakAbilities', 'objects', streak), ('StreakSeconds', 'float', 20.0)])
    rush, fed = 'A1ALMSPEL_Ability_SnackPowered_Nuka', 'A1ALMSPEL_Ability_SnackPowered_Food'
    ability(rush, 'CLM: Sugar rush', [(SPEED, 15), (tier1_effect, 0)])
    ability(fed, 'CLM: Well fed', [(DR, 25)])
    scripted_armour('SnackPowered_Nuka', 'CLM: Snack-Powered (Nuka)', 'Every Nuka-Cola gives you a 30-second sugar '
                    'rush: 15% faster and +10% damage.' + PC, 'A1ALMMGEF_OnConsumeEffect',
                    [('ItemKeyword', 'form', 0x249F30), ('SelfAbility', 'form', rush), ('AbilitySeconds', 'float', 30.0)])
    scripted_armour('SnackPowered_Food', 'CLM: Snack-Powered (Food)', 'Every meal gives you +25 damage resistance for '
                    '5 minutes.' + PC, 'A1ALMMGEF_OnConsumeEffect',
                    [('ItemKeyword', 'form', 0x055ECC), ('SelfAbility', 'form', fed), ('AbilitySeconds', 'float', 300.0)])

    # ---- Part Pickin' (records only): robots and synths drop extra components
    parts = 'A1ALMLVLI_PartPicking'        # not A1ALMLL_: tools/loot/generate.py prunes that prefix
    lines.append(f'rec.copy | A1ALMLL_Drop_Catalyst_Low | {parts}')
    RAW.append(('lvli', parts, [(0x06907B, 1), (0x069087, 1), (0x069086, 1)]))      # circuitry, fibre optics, nuclear material
    p, m = perk('PartPicking', "Part Pickin'")
    RAW.append(('entries', p, [(LIST_ON_DEATH, ADD_LIST, ('lvli', parts),
                                {1: [(HAS_KEYWORD, EQ, 1.0, 0x02CB73, OR), (HAS_KEYWORD, EQ, 1.0, 0x10C3CE)]})]))
    e = 'A1ALMEnch_Constant_Effect_Custom_Effect_PartPicking'
    enchantment(e, "CLM: Part Pickin'", [(m, 0)])
    armour('PartPicking', "CLM: Part Pickin'", 'Robots and synths you destroy carry extra circuitry, fibre optics and '
           'nuclear material. Counts once, however many pieces have it.', e)


def edits() -> list[str]:
    blocking()
    records_only()
    scripted()
    return lines


# ---------------------------------------------------------------- step 2
def write_raw(data: Path, ack: Path) -> None:
    sys.path.insert(0, str(ack))
    sys.path.insert(0, str(HERE.parent / 'config'))
    from ack.plugin import Plugin
    from ack.plugin.records import Subrecord
    from settings import on_conds

    p = Plugin.load(data / MAIN)
    by_edid = {r.edid: r for r in p.records() if r.edid}

    def rec(e):
        assert e in by_edid, f'missing record {e}'
        return by_edid[e]
    fid = lambda e: e if isinstance(e, int) else rec(e).formid

    def ctda(fn, op, value, param=0, flags=0, run_on=0, ref=0) -> Subrecord:
        return Subrecord('CTDA', struct.pack('<B3sfH2sIIIIi', (op << 5) | flags, b'\0\0\0', value, fn, b'\0\0',
                                             fid(param), 0, run_on, ref, -1))

    def set_conditions(r, per_effect):
        out, n = [], -1
        for s in r.subrecords:
            if s.sig == 'CTDA':
                continue
            out.append(s)
            n += s.sig == 'EFID'
            if s.sig == 'EFIT':
                out += [ctda(*c) for c in per_effect[n]]
        assert n + 1 == len(per_effect), (r.edid, n + 1, len(per_effect))
        r.subrecords[:] = out

    def entry_subs(ents):
        subs = []
        for n, ((ep, tabs), fn, value, conds) in enumerate(ents):
            subs += [Subrecord('PRKE', struct.pack('<BBB', 2, 0, 50)), Subrecord('DATA', struct.pack('<BBB', ep, fn, tabs))]
            for tab, cs in sorted(conds.items()):
                assert tab < tabs, (ep, tab)
                subs += [Subrecord('PRKC', bytes([tab]))] + [ctda(*c) for c in cs]
            if isinstance(value, float):
                kind, data = b'\x01', struct.pack('<f', value)
            elif isinstance(value, tuple):                       # ('lvli', leveled list)
                kind, data = b'\x03', struct.pack('<I', fid(value[1]))
            else:                                                # a spell
                kind, data = b'\x05', struct.pack('<I', fid(value))
            subs += [Subrecord('EPFT', kind), Subrecord('EPFB', struct.pack('<H', n)), Subrecord('EPFD', data),
                     Subrecord('PRKF', b'')]
        return subs

    def set_entries(r, subs):
        old = r.subrecords
        first = next((i for i, s in enumerate(old) if s.sig == 'PRKE'), len(old))
        r.subrecords[:] = old[:first] + subs

    def wstr(s):
        return struct.pack('<H', len(s)) + s.encode('ascii')

    def vmad(script, props):
        out = struct.pack('<hhH', 6, 2, 1) + wstr(script) + b'\0' + struct.pack('<H', len(props))
        for name, kind, value in props:
            out += wstr(name)
            if kind == 'form':
                out += b'\x01\x01' + struct.pack('<HhI', 0, -1, fid(value))
            elif kind == 'alias':                    # (quest, alias ID)
                out += b'\x01\x01' + struct.pack('<HhI', 0, value[1], fid(value[0]))
            elif kind == 'objects':
                out += b'\x0b\x01' + struct.pack('<I', len(value)) + b''.join(struct.pack('<HhI', 0, -1, fid(v)) for v in value)
            elif kind == 'int':
                out += b'\x03\x01' + struct.pack('<i', value)
            elif kind == 'float':
                out += b'\x04\x01' + struct.pack('<f', value)
            elif kind == 'bool':
                out += b'\x05\x01' + struct.pack('<B', 1 if value else 0)
            else:
                raise ValueError(kind)
        return out

    for kind, edid, arg in RAW:
        r = rec(edid)
        if kind == 'effects':            # the whole effect list, so a re-run cannot add effects twice
            effects, conds = arg
            assert len(effects) == len(conds), edid
            first = next(i for i, s in enumerate(r.subrecords) if s.sig == 'EFID')
            subs = r.subrecords[:first]
            for (mgef, mag, *rest), cs in zip(effects, conds):
                subs += [Subrecord('EFID', struct.pack('<I', fid(mgef))),
                         Subrecord('EFIT', struct.pack('<fII', float(mag), 0, int(rest[0]) if rest else 0))]
                subs += [ctda(*c) for c in cs]
            r.subrecords[:] = subs
        elif kind == 'entries':
            set_entries(r, entry_subs(arg))
        elif kind == 'vmad':
            r.set('VMAD', vmad(*arg))
            vm = next(s for s in r.subrecords if s.sig == 'VMAD')       # VMAD comes right after EDID
            r.subrecords.remove(vm)
            r.subrecords.insert(1, vm)
        elif kind == 'ability':          # perk gives an ability holding one scripted effect, plus entry points
            ability, script_mgef = rec(arg[0]), fid(arg[1])
            subs = ability.subrecords
            first = next(i for i, s in enumerate(subs) if s.sig == 'EFID')
            ability.subrecords[:] = subs[:first] + [Subrecord('EFID', struct.pack('<I', script_mgef)),
                                                    Subrecord('EFIT', struct.pack('<fII', 0.0, 0, 0))]
            ability.mark_dirty()
            set_entries(r, [Subrecord('PRKE', struct.pack('<BBB', 1, 0, 0)),
                            Subrecord('DATA', struct.pack('<I', ability.formid)), Subrecord('PRKF', b'')]
                        + entry_subs(arg[2] if len(arg) > 2 else []))
        elif kind == 'lvli':                     # each item once, half the time (level 1; use all)
            r.subrecords[:] = [r.subrecords[0], Subrecord('OBND', bytes(12)), Subrecord('LVLD', bytes([50])),
                               Subrecord('LVLM', b'\0'), Subrecord('LVLF', bytes([4])),
                               Subrecord('LLCT', bytes([len(arg)]))] + [
                Subrecord('LVLO', struct.pack('<HHIHBB', 1, 0, f, c, 0, 0)) for f, c in arg]
        elif kind == 'plain':                    # no poison keyword, resistance, shader or immunity condition
            d = bytearray(r.get('DATA').data)
            if struct.unpack_from('<I', d, 16)[0] == POISON_RESIST:
                assert struct.unpack_from('<I', d, 32)[0] == POISON_SHADER, edid
                struct.pack_into('<I', d, 16, 0)     # resist value
                struct.pack_into('<I', d, 32, 0)     # hit shader
                r.set('DATA', bytes(d))
            r.subrecords[:] = [s for s in r.subrecords if s.sig not in ('CTDA', 'KSIZ', 'KWDA')]
        elif kind == 'slag':                     # Value Modifier with Recover (Disheartenin's shape) and the hit
            d = bytearray(r.get('DATA').data)    # shader; the actor value is set in step 1 after the archetype
            assert struct.unpack_from('<I', d, 68)[0], edid
            struct.pack_into('<I', d, 0, struct.unpack_from('<I', d, 0)[0] | RECOVER | DETRIMENTAL)
            struct.pack_into('<I', d, 32, fid(arg))
            struct.pack_into('<I', d, 64, 0)
            r.set('DATA', bytes(d))
        elif kind == 'shader':                   # a hit shader on an effect
            d = bytearray(r.get('DATA').data)
            struct.pack_into('<I', d, 32, fid(arg))
            r.set('DATA', bytes(d))
        elif kind == 'no_model':
            r.subrecords[:] = [s for s in r.subrecords if s.sig not in ('MODL', 'MODT')]
        elif kind == 'flag':                     # an actor value of CLM's own: 0 unless a script sets it
            assert struct.unpack('<f', r.get('NAM0').data)[0] == 0.0, edid
        elif kind == 'expl':                     # harmless: no damage, knock-down or enchantment; push only if asked
            d = bytearray(r.get('DATA').data)
            struct.pack_into('<ff', d, 24, arg.get('force', 0.0), 0.0)                   # force, damage
            struct.pack_into('<I', d, 48, struct.unpack_from('<I', d, 48)[0] & ~0xC)      # knock down: always, by formula
            if 'projectile' in arg:
                struct.pack_into('<I', d, 20, fid(arg['projectile']))
                assert struct.unpack_from('<I', d, 80)[0] == 1, edid                     # spawn count
                struct.pack_into('<f', d, 76, arg['spread'])
            r.set('DATA', bytes(d))
            r.subrecords[:] = [s for s in r.subrecords if s.sig != 'EITM']
        elif kind == 'omod_props':               # the whole property list, so a re-run cannot add properties twice
            d = r.get('DATA').data
            n = struct.unpack_from('<I', d, 4)[0]
            head = bytearray(d[:len(d) - 24 * n])
            assert struct.unpack_from('<I', head, 0)[0] == 0 and head[10:14] == b'WEAP', edid     # no includes
            props = b''
            for source, pid, vtype, fn, value in arg:
                sd = rec(source).get('DATA').data
                sn = struct.unpack_from('<I', sd, 4)[0]
                found = [sd[len(sd) - 24 * (sn - i):][:24] for i in range(sn)]
                found = [q for q in found if (struct.unpack_from('<H', q, 8)[0], q[0], q[4]) == (
                    OMOD_PROPERTY[pid], OMOD_VALUE_TYPE[vtype], OMOD_FUNCTION[fn])]
                assert found, (edid, source, pid)        # the codes are real: a legendary that works has them
                props += found[0][:12] + (struct.pack('<i', value) if vtype == 'Int' else struct.pack('<f', value)) + bytes(8)
            struct.pack_into('<I', head, 4, len(arg))
            r.set('DATA', bytes(head) + props)
        elif kind == 'omod_like':                # the template's whole property list; each value (a form) is
            template, values = arg               # replaced by ours of the same record type
            d, sd = r.get('DATA').data, rec(template).get('DATA').data
            n, sn = struct.unpack_from('<I', d, 4)[0], struct.unpack_from('<I', sd, 4)[0]
            head = bytearray(d[:len(d) - 24 * n])
            assert struct.unpack_from('<I', head, 0)[0] == 0 and head[10:14] == b'WEAP', edid     # no includes
            src = sd[len(sd) - 24 * sn:]
            by_sig = {rec(v).sig: v for v in values}
            mine = [by_sig[p.by_formid(struct.unpack_from('<I', src, 24 * i + 12)[0]).sig] for i in range(sn)]
            assert sorted(mine) == sorted(values), (edid, template)
            props = b''.join(src[24 * i:24 * i + 12] + struct.pack('<I', fid(v)) + src[24 * i + 16:24 * i + 24]
                             for i, v in enumerate(mine))
            struct.pack_into('<I', head, 4, sn)
            r.set('DATA', bytes(head) + props)
        else:
            raise ValueError(kind)
        r.mark_dirty()

    # OP flag on or off, whatever the template had
    item, glob = fid('A1ALMSET_ShowOP'), fid('A1ALMSETG_ShowOP')
    want = {fid(OM + n): n in OP for n in NEW}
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
    # records nothing uses any more
    gone = {by_edid[e].formid: e for e in DELETED if e in by_edid}

    def prune(group):
        n = 0
        for c in list(group.children):
            if hasattr(c, 'children'):
                n += prune(c)
            elif c.formid in gone:
                group.children.remove(c)
                n += 1
        return n
    removed = sum(prune(g) for g in p.groups)
    assert removed == len(gone)
    if removed:
        hedr = bytearray(p.header.get('HEDR').data)                 # version, number of records, next object ID
        struct.pack_into('<i', hedr, 4, struct.unpack_from('<i', hedr, 4)[0] - removed)
        p.header.set('HEDR', bytes(hedr))
    left = {}
    for r in p.records():
        blob = r.data()
        for f, e in gone.items():
            if struct.pack('<I', f) in blob:
                left.setdefault(e, []).append(f'{r.sig} {r.edid}')
    print(f'{removed} unused records deleted')
    for e, users in left.items():
        print(f'  STILL REFERENCED: {e} by {len(users)}: ' + ', '.join(users[:12]))
    p.save(data / MAIN)
    print(f'{len(NEW)} legendaries: {len(OP & set(NEW))} OP, {len(set(NEW) - OP)} balanced')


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
    ap.add_argument('--raw-only', action='store_true', help='step 2 only (step 1 already applied)')
    ap.add_argument('--list', action='store_true', help='write new_22.txt and stop')
    a = ap.parse_args()
    ack, data = Path(a.ack), Path(a.game) / 'Data'
    path = HERE / 'new_22.txt'
    path.write_text('\n'.join(edits()) + '\n', encoding='utf8')
    print(f'{len(lines) - 1} edits, {len(NEW)} legendaries')
    if a.list:
        return
    if not a.raw_only:
        apply(ack, path)
    write_raw(data, ack)


if __name__ == '__main__':
    main()
