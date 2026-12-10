"""CLM's optional F4SE add-on: a Mod Configuration Menu (MCM) page that replaces the holotapes.

    python tools/config/mcm.py --ack "D:/Coding Projects/AgentCreationKit" --game "D:/Steam/steamapps/common/Fallout 4" \
        --mcm "D:/Mod Organiser 2 Mod Files/mods/Mod Configuration Menu/Scripts/Source/User"

Run after tools/config/settings.py (items, globals), tools/loot/generate.py and tools/config/picker.py. Builds
mcm/data (shipped as the optional "CLM - MCM" download, Nexus only; needs F4SE and MCM) and copies it into the
game's Data folder for testing:
    CLM - MCM.esp                       ESL; one start-game quest running A1ALMMCMScript
    Scripts/A1ALMMCMScript.pex          from mcm/source/A1ALMMCMScript.psc (generated)
    Scripts/A1ALMMCMLogScript.pex       from mcm/source/A1ALMMCMLogScript.psc (generated): the debug log
    MCM/Config/CLM/config.json          the menu: Settings, Picker, Concise view, the perk pages, Debug log
    MCM/Config/CLM/settings.ini         its defaults

    python tools/config/mcm.py --no-plugin --ack ... --game ... --mcm ...
does everything except the records: no FO4Edit build of CLM - MCM.esp, no edit of the main plugin and no copy into
the game's Data folder (the script sources, their .pex, config.json and settings.ini in mcm/ only). For when FO4Edit
is busy; a full run must follow before the add-on is tested, as new records are only made there.
Every setting and every pick is also a global in the main plugin (tools/config/settings.py: a recipe accepts the item
OR the global). The menu sets the globals, so F4SE players carry no setting or pick items: when it starts, and
on every save load, any such items the player carries (made earlier at a chemistry station, or given by
the holotape) become their globals. A1ALMMCM = 1 hides the chemistry station's settings and picks meanwhile. The
"Before removing this add-on" button turns everything back into items and A1ALMMCM to 0, so a save stays usable
without the add-on. The perk pages add and remove the 110 perks of the perk holotape (found from its fragments);
each perk's help line says what it does (its DESC, or PERK_HELP where that is empty, wrong or unhelpful).

Collapsing perk sections: MCM has no collapsible sections, only display conditions (groupControl / groupCondition):
a switcher shows or hides the controls of its group, and a page has 30 groups at most (a 32-bit mask; bit 0 means
"always", bit 31 "never"). Every perk is its own group (so a perk you have stays listed) and every section has a
"Show all" switcher (off by default) that is a group too; a perk shows when its section is open OR the perk is on.
That is why the holotape's "CLM Perks" list is split over several pages (PERK_PAGES): 30 groups each.

Debug log (the "Debug log" page, off by default): a second start-game quest, A1ALMMCM_Log, runs A1ALMMCMLogScript,
which writes a Papyrus user log (the only file a script can write: Documents/My Games/Fallout4/Logs/Script/User/
<name>.0.log, and only with [Papyrus] bEnableLogging=1 in the ini, which a script cannot set). Both scripts are
compiled without -release: the Debug script (OpenUserLog, TraceUser, MessageBox, Notification) is DebugOnly, and a
release build strips every call to it.

Holotapes: the main plugin gets A1ALMHOLOTAPES (1). At 0 the configuration holotape is not given after Vault 111
and neither holotape can be crafted. The add-on sets it to 0 when it starts (removing the holotapes if the player
has them); the menu's "Holotapes" option turns them back on. Without the add-on (Xbox, PlayStation) nothing changes.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
from settings import ITEMS, ctda, OP_EQ, MCM_GLOBAL, setting_global  # noqa: E402
from picker import CATEGORIES, load_families, selector, pick_global  # noqa: E402
import concise  # noqa: E402

MAIN = 'Custom Legendary Modifications Remade.esp'
ADDON = 'CLM - MCM.esp'
MOD = 'CLM'                       # MCM mod name = MCM/Config folder
QUEST, SCRIPT = 'A1ALMMCM_Quest', 'A1ALMMCMScript'
GLOBAL = 'A1ALMHOLOTAPES'
HOLOTAPES = ['A1ALMTAPE_Holotape_Config', 'A1ALMTAPE_Holotape_Perk']
HOLOTAPE_RECIPES = ['co_A1ALMTAPE_Holotape_Config', 'co_A1ALMTAPE_Holotape_Perk', 'co_A1ALMTAPE_Holotape_PerkFREE']
LOG_QUEST, LOG_SCRIPT = 'A1ALMMCM_Log', 'A1ALMMCMLogScript'
PERK_TERMS = {'A1ALMTERM_Holotape_Perk_Add_RM': 'CLM Perks', 'A1ALMTERM_Holotape_Perk_Cheat_RM': 'Cheat Perks'}
FRAGMENTS = REPO / 'source' / 'User' / 'Fragments' / 'Terminals'
OUT = REPO / 'mcm'
FN_GET_GLOBAL_VALUE = 74
KEYS = list(ITEMS)                # SettingItems[] / SettingGlobals[] order in the script


def perk_list(p) -> list[tuple[str, str, str, str]]:
    """(page, perk editor ID, name, description) in holotape order, from the perk terminals' menu items and fragment
    sources."""
    code = {}
    for f in FRAGMENTS.glob('*.psc'):
        for m in re.finditer(r'Function (Fragment_Terminal_\d+)\(.*?\)(.*?)EndFunction', f.read_text(encoding='utf8'), re.S):
            code[(f.stem.lower(), m.group(1).lower())] = m.group(2)
    out, seen = [], set()
    for term, page in PERK_TERMS.items():
        t = p.by_edid(term)
        script = re.search(rb'Fragments:Terminals:(\w+)', t.get('VMAD').data).group(1).decode().lower()
        for s in t.subrecords:
            if s.sig != 'ITID':
                continue
            body = code.get((script, f'fragment_terminal_{struct.unpack("<H", s.data)[0]:02d}'), '')
            m = re.search(r'AddPerk\((\w+)\)', body)
            if m and m.group(1) not in seen:
                seen.add(m.group(1))
                perk = p.by_edid(m.group(1))
                assert perk is not None, m.group(1)
                desc = perk.get('DESC')
                out.append((page, m.group(1), perk.get('FULL').zstring.removeprefix('CLM: '),
                            desc.zstring if desc is not None else ''))
    return out


def family(name: str) -> str:
    return re.split(r' [(\[]', name)[0]


# ---- what each perk does: its DESC, except where that is empty, wrong for the perk or unhelpful (checked against the
# perk's entry points, abilities and conditions in the main plugin). Keys: editor ID without PERK_PREFIX, or a regex.
PERK_PREFIX = 'A1ALMPERK_Legendary_Armor_'
BLASTS = {'Basic': 'an explosion', 'Base_Explosive': 'an explosion', 'Cryo': 'a cryo explosion',
          'Fire': 'a fire explosion', 'Gauss': 'a gauss explosion', 'Nuclear': 'a nuclear explosion',
          'Plasma': 'a plasma explosion', 'Pulse': 'a pulse explosion'}
PERK_HELP = {
    'AimStabilize_100P': 'Your aim through a scope is twice as steady (scope stability x2).',
    r'BoostedSpeed(\d+)P': lambda m: f'You move {m.group(1)}% faster.',
    r'BoostedJump(\d+)P': lambda m: f'You jump higher: the {m.group(1)}% strength of Jumpy.',
    'Time_Slow_Aim_20s': 'While you aim down sights, time slows to 15% speed around you, for 20 seconds.',
    r'Time_Freeze_Aim_(\d+)s': lambda m: 'While you aim down sights, time all but stops around you (1% speed), for '
                                         f'{m.group(1)} seconds.',
    r'Time_Freeze_Bash_(\d+)s': lambda m: 'When you power attack, time all but stops around you (1% speed), for '
                                          f'{m.group(1)} seconds.',
    'SteathBonuses100P': 'You are much harder to detect while sneaking (+100 to your sneak skill when enemies try to '
                         'detect you).',
    'SlowTimeFortifyMoveSpeed300P': 'While you sprint you move 300% faster and time slows to a crawl around you (1% '
                                    'speed). After you stop sprinting it can take a moment for time to return to normal.',
    'RangedAttackImmunity': 'Ranged attacks cannot hurt you, and whoever you hit flees from you in terror for 5 '
                            'seconds.',
    'MeleeAttackImmunity': 'Melee attacks cannot hurt you: no weapon damage from an attacker making a melee attack.',
    'Outgoing_LimbDamage_15P': 'You do 15% more limb damage.',
    'NegateWeapnxExplosionDamage30P': 'You take 30% less damage from weapons and explosions.',
    'NegateDamageWhileNotMoving80P': 'While you stand still, you take 80% less weapon damage.',
    'NegateExplosionDamageWhileNotMoving80P': 'While you stand still, you take 80% less damage from explosions.',
    r'ImpactLanding_(\w+)': lambda m: f'When you land from a height you cause {BLASTS[m.group(1)]} where you land, as '
                                      'power armour does. You take no fall damage.',
    'HarderBash100P': 'Your bashes do 100% more limb damage (x2).',
    'HarderBash250P': 'Your bashes do 250% more limb damage (x3.5).',
    'Combined_BloodyMessPerks': 'All four ranks of Bloody Mess in one: 30% more weapon damage, enemies you kill can '
                                'burst into a bloody mess, and nearby enemies may explode too.',
    'Bouncing_Condition_BlocknSprint': "An enemy's ranged attack always ricochets back at them while you block or "
                                       'sprint.',
    r'ExplodeOnContact_Melee_Target_(?:Variant_)?(\w+)': lambda m: f'Your melee hits cause {BLASTS[m.group(1)]} on the '
                                                                   'target. Risky: the blast can hurt you too.',
    'DimensionalPocket': 'Adds 5 billion to your carry weight: you are never over-encumbered.',
}

# ---- the perk pages: page -> sections -> families (family(): a perk's name without its bracket). A family that is
# not listed goes to "Other perks" on its holotape page's last page; a page holds 30 groups (see the docstring).
MAX_GROUPS = 30
PERK_PAGES = {
    'CLM Perks': [
        ('Perks: Protection', [
            ('Less damage', ['Explosive Resistant', 'Near Invincible Fortress', 'Unmoving Tank', 'Partial Immunity']),
            ('Immunity', ['Unfeeling', 'Spooky', 'Unbreakable Limbs', 'Unaffected', 'Biological Hazmat', 'Cat Tailed'])]),
        ('Perks: Retaliation', [
            ('Untouchable: when enemies hit you in melee', ['Untouchable']),
            ('Reflecting', ["Sadistic Brawler's", 'Bouncing', 'Jedi Reflexes', 'Jedi Reflexible Sprint',
                            'Bullet Escapist'])]),
        ('Perks: Melee', [
            ('Punching', ['Punching', 'Exploding Fists']),
            ('Strikes and bashing', ['Fiery Strikes', 'Harder Bashing', 'Greater Gunbashing', 'Freeze Time Bash']),
            ("Shavka's Explosive Striking", ["Shavka's Explosive Striking"])]),
        ('Perks: Guns, utility', [
            ('Aiming', ['Aim Stabilized', 'Dangerously Focusing', 'Slow Time Aim', 'Freeze Time Aim', 'Great Sight',
                        "Tracker's Sight"]),
            ('Damage and ammo', ['Refilling', 'Penetrating', "Hardly Achin'", "Lucky Hittin'", 'Combined Bloody Mess']),
            ('Utility', ['Chem Duration Boost', 'Silvertongued Businessman', 'Greater Lockpicking'])]),
        ('Perks: Movement, stealth', [
            ('Speed', ['Speedy', 'Flash']),
            ('Jumping', ['Jumpy']),
            ('Impact Landing', ['Impact Landing']),
            ('Stealth', ['Undetectable', 'Sneaky', 'Sneak Bonuses', 'Ghostly'])])],
    'Cheat Perks': [('Cheat Perks', [])],
}


def perk_help(edid: str, desc: str) -> tuple[str, bool]:
    """(what the perk does, True if PERK_HELP's text replaces the perk's own description)."""
    key = edid.removeprefix(PERK_PREFIX)
    for pattern, text in PERK_HELP.items():
        m = re.fullmatch(pattern, key)
        if m:
            return (text(m) if callable(text) else text), True
    text = ' '.join(desc.split())
    assert text, f'{edid} has no description: add one to PERK_HELP'
    return (text if text[-1] in '.!?)' else text + '.'), False


def perk_pages(perks) -> tuple[list[dict], int]:
    """The perk pages (collapsed sections that still list the perks you have) and the number of sections:
    section n's "Show all" switcher is bOpen<n>:Perks, perk i's switcher bPerk<i>:Perks as before."""
    pages, opened = [], 0
    for term_page, layout in PERK_PAGES.items():
        mine = [(i, name, edid, desc) for i, (pg, edid, name, desc) in enumerate(perks) if pg == term_page]
        placed = {fam for _, sections in layout for _, fams in sections for fam in fams}
        other = [x for x in mine if family(x[1]) not in placed]
        for n, (title, sections) in enumerate(layout):
            content = [{'text': "<font color='#AAAAAA'>Add or remove the perks of CLM's legendaries directly, without "
                                'wearing the armour (the perk holotape\'s options). Each section lists only the perks '
                                'you have; turn on its "Show all" to see the rest. Select a perk to read what it '
                                'does.</font>', 'type': 'text', 'html': True}]
            sections = [(t, [x for fam in fams for x in mine if family(x[1]) == fam]) for t, fams in sections]
            if other and n == len(layout) - 1:
                sections.append(('Other perks' if sections else title, other))
            sections = [(t, members) for t, members in sections if members]
            groups = len(sections) + sum(len(members) for _, members in sections)
            assert groups <= MAX_GROUPS, f'page "{title}" needs {groups} display groups, MCM has {MAX_GROUPS}: move a ' \
                                         'family to another page in PERK_PAGES'
            perk_group = len(sections)
            for section_group, (text, members) in enumerate(sections, 1):
                content.append({'text': text, 'type': 'section'})
                content.append(switch(f'Show all {len(members)}' if len(members) > 1 else 'Show it',
                                      f'bOpen{opened}:Perks', 'Off (default): this section lists only the perks you '
                                      'have. On: every perk of the section.') | {'groupControl': section_group})
                opened += 1
                for i, name, edid, desc in members:
                    perk_group += 1
                    content.append(switch(name, f'bPerk{i}:Perks', perk_help(edid, desc)[0])
                                   | {'groupControl': perk_group, 'groupCondition': [section_group, perk_group]})
            pages.append({'pageDisplayName': title, 'content': content})
    return pages, opened


def debug_page(log_id: int) -> dict:
    grey = lambda t: {'text': f"<font color='#AAAAAA'>{t}</font>", 'type': 'text', 'html': True}
    folder = 'Documents\\My Games\\Fallout4\\Logs\\Script\\User'
    return {'pageDisplayName': 'Debug log', 'content': [
        grey('For bug reports only. Off by default. Use it when you have a problem with CLM and want to send a report: '
             'turn it on, play until the problem happens, turn it off, and send the file. While it is on it writes a '
             'plain text file on your own PC; nothing is sent anywhere, and nothing is recorded while it is off.'),
        {'text': 'Debug log', 'type': 'section'},
        switch('Record a debug log', 'bLog:Debug', 'Off (default). On: CLM records what happens to a text file on your '
               'PC until you turn this off again, also after you close and restart the game. Remember to turn it off '
               'once you no longer need it.'),
        {'text': 'state: recording', 'type': 'hiddenSwitcher', 'id': 'bLogActive:Debug', 'groupControl': 1,
         'valueOptions': {'sourceType': 'ModSettingBool'}},
        {'text': 'state: could not start', 'type': 'hiddenSwitcher', 'id': 'bLogFailed:Debug', 'groupControl': 2,
         'valueOptions': {'sourceType': 'ModSettingBool'}},
        {'text': "<font color='#66CC66'>Recording now.</font> Remember to turn it off once you no longer need it.",
         'type': 'text', 'html': True, 'groupCondition': 1},
        {'text': "<font color='#FF6666'>The log could not start: the game's script logging is switched off.</font> See "
                 '"If it will not turn on" below.', 'type': 'text', 'html': True, 'groupCondition': 2},
        {'text': 'Which file? Can it be written?', 'type': 'button',
         'help': 'Shows the name of the file the log is written to, or checks that the game can write one (and says what '
                 'to do if it cannot).',
         'action': {'type': 'CallFunction', 'form': f'{ADDON}|{log_id:X}', 'function': 'LogStatus', 'params': []}},
        {'text': 'What it records', 'type': 'section'},
        {'text': 'Hits you deal and take (who, with what, power, sneak, bash or blocked, health before and after), '
                 'explosions and grenades that hit you, kills, magic effects put on you and on the enemies you fight, '
                 'your health, action points, rads, resistances, speed, jump height and carry weight when they change, '
                 'combat starting and ending, what you equip and which CLM legendaries your gear has, the CLM effects '
                 'and perks active on you, where you are (location, cell, and your position every few seconds while you '
                 'move).', 'type': 'text'},
        {'text': 'Every line is written to the file the moment it happens: there is no save step, so the log is kept '
                 'when the game ends, however it ends (quitting, a crash, or qqq in the console). Only the very last '
                 "moment before a crash can be missing: that is the game's file writing, not something a mod controls.",
         'type': 'text'},
        {'text': 'Where the file is', 'type': 'section'},
        {'text': f'{folder}\\Fallout 4 - CLM debug 0001.0.log', 'type': 'text'},
        {'text': 'A new numbered file each time you start the game with the log on (0001, 0002...): the highest number '
                 'is the newest, and old ones are kept until you delete them. Windows shows the date and time of each '
                 'file, and every line in it starts with the real date and time. It is a plain text file: the game '
                 'gives it the ending .log, and it opens in Notepad.', 'type': 'text'},
        {'text': 'If it will not turn on', 'type': 'section'},
        {'text': 'The game only writes script logs when its Papyrus logging is on, and a mod cannot switch that on. Add '
                 'these three lines to Fallout4Custom.ini in Documents\\My Games\\Fallout4 (with Mod Organizer 2: the '
                 'INI Editor in its Tools menu), restart the game, then turn the log on:', 'type': 'text'},
        {'text': '[Papyrus]', 'type': 'text'},
        {'text': 'bEnableLogging=1', 'type': 'text'},
        {'text': 'bEnableTrace=1', 'type': 'text'},
        {'text': 'When you are done', 'type': 'section'},
        {'text': 'Turn "Record a debug log" off again. It stays on, also in your next game sessions, until you do; the '
                 'log is small work for the game, but there is no reason to keep recording. You can then take the three '
                 'ini lines out again, and delete the log files you do not need.', 'type': 'text'},
    ]}


def switch(text, sid, help_):
    return {'text': text, 'type': 'switcher', 'id': sid, 'help': help_, 'valueOptions': {'sourceType': 'ModSettingBool'}}


def config_json(perks, picks, fams, quest_id: int, groups=(), log_id: int = 0) -> dict:
    settings = [
        {'text': "<font color='#AAAAAA'>CLM's settings live here instead of on the holotape and the chemistry station's "
                 '"CLM Setting" items: nothing to carry. (Items you already had become these settings.) Each option '
                 'says what you get with it off; with everything off you get the defaults.</font>', 'type': 'text', 'html': True},
        {'text': 'How you get legendaries', 'type': 'section'},
        {'text': 'Crafting mode', 'type': 'dropdown', 'id': 'iCrafting:Settings',
         'help': 'Costly (default): legendaries cost components. Free: they cost nothing. Loot mode: they drop from the '
                 'enemies you kill instead; a dropped CLM holotape unlocks its whole family, and OP legendaries also '
                 'need a Legendary Core.',
         'valueOptions': {'options': ['Costly', 'Free', 'Loot mode'], 'sourceType': 'ModSettingInt'}},
        {'text': 'Loot mode drop rate', 'type': 'dropdown', 'id': 'iDropRate:Settings',
         'help': 'How often loot mode drops legendaries. Standard (default): common 3%, uncommon 1%, rare 0.3%, OP 0.1% '
                 'per kill; starred legendary enemies roll ten times.',
         'valueOptions': {'options': ['Low', 'Standard', 'Higher'], 'sourceType': 'ModSettingInt'}},
        switch('Hidden legendaries drop too', 'bLootHidden:Settings', 'Loot mode: the legendaries the concise view hides '
               'drop and unlock too. Off (default): only the legendaries the concise view shows (all of them with Show all '
               'legendaries on).'),
        {'text': 'What the workbench shows', 'type': 'section'},
        switch('Show all legendaries', 'bShowAll:Settings', 'On: every legendary, as before 2.1, except the spawning '
               'ones (Show spawning legendaries). Off (default): the concise view, one legendary per group of similar '
               'effects; turn on single groups in the Concise view page.'),
        switch('Show OP legendaries', 'bShowOP:Settings', 'Also show the overpowered (OP) legendaries. Off (default): '
               'balanced legendaries only.'),
        switch('Show variants', 'bShowVariants:Settings', 'Show every strength and variant of each legendary (Jumpy 10% to '
               '300%...). Off (default): the main ones.'),
        switch('Hide perk-style legendaries', 'bHidePerk:Settings', 'Hide the legendaries that work like perks (Jumpy, '
               'Speedy, Nimble...). Off (default): shown.'),
        switch('Show spawning legendaries', 'bShowSpawn:Settings', 'On: every legendary that spawns creatures and '
               'people. Off (default): none of them, whatever else is on. They never drop in loot mode.'),
        switch('Picker mode', 'bPicker:Settings', 'Show only the families turned on in the Legendary Picker page. Off '
               '(default): every family.'),
        {'text': 'Holotapes', 'type': 'section'},
        switch('Holotapes', 'bHolotapes:Settings', 'This menu replaces the configuration and perk holotapes. Turn this on '
               'to get both holotapes (and their recipes) back anyway.'),
        {'text': 'Before removing this add-on', 'type': 'section'},
        {'text': 'Turn settings and picks back into items', 'type': 'button',
         'help': 'Use this before uninstalling CLM - MCM: your settings, picks and groups become "CLM Setting", "CLM '
                 'Pick" and "CLM Group" items again (as without F4SE), the chemistry station shows them again and the '
                 'holotapes come back. Changing any option here afterwards switches the menu back on.',
         'action': {'type': 'CallFunction', 'form': f'{ADDON}|{quest_id:X}', 'function': 'PrepareUninstall', 'params': []}},
    ]
    picker = [{'text': "<font color='#AAAAAA'>With Picker mode on (Settings page), the workbench shows only the families "
                       'turned on here. The other settings still apply on top (OP, variants, the concise view).</font>',
               'type': 'text', 'html': True}]
    for (kind, cat), names in CATEGORIES.items():
        picker.append({'text': f'CLM {cat}', 'type': 'section'})
        for n in names:
            i = picks.index((kind, n))
            f = fams[(kind, n)]
            label = n.removeprefix('Spawn: ')
            picker.append(switch(label, f'bPick{i}:Picks', f'Show the {len(f["rows"])} {n} legendaries '
                                 f'({"weapon" if kind == "weapon" else "armour"}) while Picker mode is on.'))
    view = [{'text': "<font color='#AAAAAA'>The concise view: the workbench shows one legendary per group of similar "
                     'effects. Turn a group on to show all of it, or turn on Show all legendaries (Settings page) for '
                     'everything. Nothing is removed: gear that has a hidden legendary keeps it.</font>',
             'type': 'text', 'html': True}]
    for kind in ('weapon', 'armor'):
        mine = [(i, g) for i, (k, g) in enumerate(groups) if k == kind]
        if mine:
            view.append({'text': 'Weapon groups' if kind == 'weapon' else 'Armour groups', 'type': 'section'})
            view += [switch(concise.label(kind, g).removeprefix('CLM Group: '), f'bPick{len(picks) + i}:Picks',
                            f'Show the whole "{g}" group. Off (default): only its main legendary.') for i, g in mine]
    pages = [{'pageDisplayName': 'Settings', 'content': settings},
             {'pageDisplayName': 'Legendary Picker', 'content': picker},
             {'pageDisplayName': 'Concise view', 'content': view}]
    pages += perk_pages(perks)[0]
    pages.append(debug_page(log_id))
    return {'modName': MOD, 'displayName': 'Custom Legendary Modifications', 'minMcmVersion': 2,
            'content': [{'text': 'Custom Legendary Modifications Remade', 'type': 'section'},
                        {'text': 'Settings: how you get legendaries (crafting mode, loot drops) and what the workbench '
                                 'shows (all or concise, OP, variants, Picker mode).', 'type': 'text'},
                        {'text': 'Legendary Picker: the families the workbench shows in Picker mode.', 'type': 'text'},
                        {'text': 'Concise view: show whole groups of similar legendaries.', 'type': 'text'},
                        {'text': 'Perks / Cheat Perks: add or remove the perks of the perk holotape.', 'type': 'text'},
                        {'text': 'Debug log: record what happens to a text file, for a bug report. Off by default.',
                         'type': 'text'}],
            'pages': pages}


def settings_ini(perks, picks, sections: int) -> str:
    lines = ['[Settings]', 'iCrafting=0', 'iDropRate=1', 'bShowOP=0', 'bShowVariants=0', 'bHidePerk=0',
             'bPicker=0', 'bHolotapes=0', 'bShowAll=0', 'bLootHidden=0', 'bShowSpawn=0', '', '[Picks]'] + [f'bPick{i}=0' for i in range(len(picks))] + \
        ['', '[Perks]'] + [f'bPerk{i}=0' for i in range(len(perks))] + [f'bOpen{i}=0' for i in range(sections)] + \
        ['', '[Debug]', 'bLog=0', 'bLogActive=0', 'bLogFailed=0', 'iLogSession=0']
    return '\n'.join(lines) + '\n'


def variant_groups(perks) -> dict[int, list[int]]:
    """Strengths of one perk on the perk pages: a family (name without its bracket) whose members' brackets are all
    numbers (Jumpy (50%) to (300%), Freeze Time Aim (3s) / (20s)); kinds (Untouchable (Fire) / (Shock)) are not.
    Group number -> indexes into perks. Owner's request 2026-12-04: picking one strength drops the others."""
    fams: dict[str, list[int]] = {}
    for i, (_, _, name, _) in enumerate(perks):
        fams.setdefault(family(name), []).append(i)
    out, n = {}, 0
    for fam, xs in sorted(fams.items()):
        brackets = [re.search(r'[(\[]([^)\]]*)[)\]]$', perks[i][2]) for i in xs]
        if len(xs) > 1 and all(b and re.fullmatch(r'\d+(?:%|s|x)?', b.group(1).strip()) for b in brackets):
            n += 1
            out[n] = xs
    return out


def script_source(perks, pick_items: list[tuple[str, int]], sections: int) -> str:
    k = KEYS.index
    groups = variant_groups(perks)
    variant_lookup = '\n'.join('\tIf ' + ' || '.join(f'aiPerk == {i}' for i in sorted(xs)) + f'\n\t\tReturn {g}\n\tEndIf'
                               for g, xs in sorted(groups.items()))
    lookup = '\n'.join(f'\t{"If" if i == 0 else "ElseIf"} aiIndex == {i}\n'
                       f'\t\tReturn Game.GetFormFromFile(0x{fid:06X}, "{plugin}")'
                       for i, (plugin, fid) in enumerate(pick_items))
    return f'''Scriptname {SCRIPT} extends Quest
{{CLM's MCM menu (optional F4SE add-on "CLM - MCM", needs F4SE and Mod Configuration Menu). Generated by
tools/config/mcm.py. Every CLM setting and pick is also a global: a recipe accepts the item or the global. The menu
sets the globals, and turns any setting / pick items the player carries into them, so nothing is carried.
PrepareUninstall turns everything back into items before the add-on is removed.}}

MiscObject[] Property SettingItems Auto Const Mandatory
{{In the order: {", ".join(KEYS)}}}
GlobalVariable[] Property SettingGlobals Auto Const Mandatory
{{Same order}}
GlobalVariable[] Property PickGlobals Auto Const Mandatory
{{In the order of the menu's bPick<n> settings; the pick items are found with PickItem}}
Perk[] Property Perks Auto Const Mandatory
{{In the order of the menu's bPerk<n> settings}}
Form[] Property Holotapes Auto Const Mandatory
{{Configuration holotape, perk holotape}}
GlobalVariable Property {GLOBAL} Auto Const Mandatory
{{1 = the holotapes are given and craftable, 0 = this menu replaces them}}
GlobalVariable Property {MCM_GLOBAL} Auto Const Mandatory
{{1 = this menu runs: the chemistry station hides the settings and picks}}

string Property ModName = "{MOD}" AutoReadOnly

bool initialised
; the player's changes in the menu: a Sync running meanwhile stops, so it never writes an old value back
int changes

Event OnInit()
	If initialised
		Return
	EndIf
	initialised = true
	{MCM_GLOBAL}.SetValue(1)
	SetHolotapes(false)
	Setup()
	Sync()
EndEvent

Event Actor.OnPlayerLoadGame(Actor akSender)
	Setup()
	Sync()
EndEvent

; Sync never runs while the menu is open: it takes a few seconds (hundreds of calls), and a change made meanwhile
; would be overwritten by the old value (it used to run whenever the pause menu opened)
Function Setup()
	RegisterForRemoteEvent(Game.GetPlayer(), "OnPlayerLoadGame")
	RegisterForExternalEvent("OnMCMSettingChange|" + ModName, "OnMCMSettingChange")
	UnregisterForExternalEvent("OnMCMMenuOpen|" + ModName)
	UnregisterForMenuOpenCloseEvent("PauseMenu")
	RegisterForMenuOpenCloseEvent("TerminalMenu")
	RegisterForMenuOpenCloseEvent("TerminalHolotapeMenu")
EndFunction

; the holotapes (when turned back on) change settings and perks too
Event OnMenuOpenCloseEvent(string asMenuName, bool abOpening)
	If !abOpening && {GLOBAL}.GetValue() != 0
		Sync()
	EndIf
EndEvent

; setting and pick items the player carries (made at a chemistry station before, or from the holotape) -> globals
Function Absorb()
	If {MCM_GLOBAL}.GetValue() != 1
		Return
	EndIf
	Actor player = Game.GetPlayer()
	int i = 0
	While i < SettingItems.Length
		int n = player.GetItemCount(SettingItems[i])
		If n > 0
			player.RemoveItem(SettingItems[i], n, true)
			SetSetting(i, true)
		EndIf
		i += 1
	EndWhile
	i = 0
	While i < PickGlobals.Length
		Form pick = PickItem(i)
		If pick
			int n = player.GetItemCount(pick)
			If n > 0
				player.RemoveItem(pick, n, true)
				PickGlobals[i].SetValue(1)
			EndIf
		EndIf
		i += 1
	EndWhile
EndFunction

; the menu shows the real state (globals and perks belong to the save; the menu's values are shared by all saves)
Function Sync()
	Absorb()
	int start = changes
	int crafting = 0
	If On({k("loot")})
		crafting = 2
	ElseIf On({k("free")})
		crafting = 1
	EndIf
	PutInt("iCrafting:Settings", crafting, start)
	int rate = 1
	If On({k("low")})
		rate = 0
	ElseIf On({k("high")})
		rate = 2
	EndIf
	PutInt("iDropRate:Settings", rate, start)
	Put("bShowOP:Settings", On({k("op")}), start)
	Put("bShowVariants:Settings", On({k("variants")}), start)
	Put("bHidePerk:Settings", On({k("noperk")}), start)
	Put("bPicker:Settings", On({k("picker")}), start)
	Put("bShowAll:Settings", On({k("all")}), start)
	Put("bLootHidden:Settings", On({k("loothidden")}), start)
	Put("bShowSpawn:Settings", On({k("spawn")}), start)
	Put("bHolotapes:Settings", {GLOBAL}.GetValue() != 0, start)
	int i = 0
	While i < PickGlobals.Length && changes == start
		Put("bPick" + i + ":Picks", PickGlobals[i].GetValue() == 1, start)
		i += 1
	EndWhile
	Actor player = Game.GetPlayer()
	i = 0
	While i < Perks.Length && changes == start
		Put("bPerk" + i + ":Perks", player.HasPerk(Perks[i]), start)
		i += 1
	EndWhile
	If changes == start
		MCM.RefreshMenu()
	EndIf
EndFunction

; writes a value unless the player changed something since the Sync began
Function Put(string asID, bool abOn, int aiStart)
	If changes == aiStart
		MCM.SetModSettingBool(ModName, asID, abOn)
	EndIf
EndFunction

Function PutInt(string asID, int aiValue, int aiStart)
	If changes == aiStart
		MCM.SetModSettingInt(ModName, asID, aiValue)
	EndIf
EndFunction

Function OnMCMSettingChange(string asModName, string asID)
	; not settings: the perk pages' "Show all" switches only change what the menu lists, and the debug log's switch
	; belongs to {LOG_SCRIPT}. Returning here also keeps them from stopping a running Sync.
	If asID == "bLog:Debug"
		Return
	EndIf
	int j = 0
	While j < {sections}
		If asID == "bOpen" + j + ":Perks"
			Return
		EndIf
		j += 1
	EndWhile
	changes += 1
	{MCM_GLOBAL}.SetValue(1)
	If asID == "iCrafting:Settings"
		int v = MCM.GetModSettingInt(ModName, asID)
		SetSetting({k("free")}, v == 1)
		SetSetting({k("loot")}, v == 2)
	ElseIf asID == "iDropRate:Settings"
		int v = MCM.GetModSettingInt(ModName, asID)
		SetSetting({k("low")}, v == 0)
		SetSetting({k("high")}, v == 2)
	ElseIf asID == "bShowOP:Settings"
		SetSetting({k("op")}, MCM.GetModSettingBool(ModName, asID))
	ElseIf asID == "bShowVariants:Settings"
		SetSetting({k("variants")}, MCM.GetModSettingBool(ModName, asID))
	ElseIf asID == "bHidePerk:Settings"
		SetSetting({k("noperk")}, MCM.GetModSettingBool(ModName, asID))
	ElseIf asID == "bPicker:Settings"
		SetSetting({k("picker")}, MCM.GetModSettingBool(ModName, asID))
	ElseIf asID == "bShowAll:Settings"
		SetSetting({k("all")}, MCM.GetModSettingBool(ModName, asID))
	ElseIf asID == "bLootHidden:Settings"
		SetSetting({k("loothidden")}, MCM.GetModSettingBool(ModName, asID))
	ElseIf asID == "bShowSpawn:Settings"
		SetSetting({k("spawn")}, MCM.GetModSettingBool(ModName, asID))
	ElseIf asID == "bHolotapes:Settings"
		SetHolotapes(MCM.GetModSettingBool(ModName, asID))
	Else
		int i = 0
		While i < PickGlobals.Length
			If asID == "bPick" + i + ":Picks"
				SetPick(i, MCM.GetModSettingBool(ModName, asID))
				Return
			EndIf
			i += 1
		EndWhile
		i = 0
		While i < Perks.Length
			If asID == "bPerk" + i + ":Perks"
				If MCM.GetModSettingBool(ModName, asID)
					Game.GetPlayer().AddPerk(Perks[i])
					DropOtherVariants(i)
				Else
					Game.GetPlayer().RemovePerk(Perks[i])
				EndIf
				Return
			EndIf
			i += 1
		EndWhile
	EndIf
EndFunction

; strengths of one perk (Jumpy 50% to 300%, Speedy, Refilling...): turning one on turns the others off
Function DropOtherVariants(int aiPerk)
	int variant = VariantGroup(aiPerk)
	If variant == 0
		Return
	EndIf
	Actor player = Game.GetPlayer()
	int j = 0
	While j < Perks.Length
		If j != aiPerk && VariantGroup(j) == variant
			If player.HasPerk(Perks[j])
				player.RemovePerk(Perks[j])
			EndIf
			MCM.SetModSettingBool(ModName, "bPerk" + j + ":Perks", false)
		EndIf
		j += 1
	EndWhile
	MCM.RefreshMenu()
EndFunction

; 0: no strengths to choose between; otherwise the perks with the same number are strengths of one perk
int Function VariantGroup(int aiPerk)
{variant_lookup}
	Return 0
EndFunction

bool Function On(int aiIndex)
	Return SettingGlobals[aiIndex].GetValue() == 1 || Game.GetPlayer().GetItemCount(SettingItems[aiIndex]) > 0
EndFunction

; a setting is its global from now on; any item of it goes (it would keep the setting on)
Function SetSetting(int aiIndex, bool abOn)
	SettingGlobals[aiIndex].SetValue(abOn as int)
	If abOn
		If aiIndex == {k("free")}
			SettingGlobals[{k("loot")}].SetValue(0)
		ElseIf aiIndex == {k("loot")}
			SettingGlobals[{k("free")}].SetValue(0)
		ElseIf aiIndex == {k("low")}
			SettingGlobals[{k("high")}].SetValue(0)
		ElseIf aiIndex == {k("high")}
			SettingGlobals[{k("low")}].SetValue(0)
		EndIf
	EndIf
	Actor player = Game.GetPlayer()
	int n = player.GetItemCount(SettingItems[aiIndex])
	If n > 0
		player.RemoveItem(SettingItems[aiIndex], n, true)
	EndIf
EndFunction

Function SetPick(int aiIndex, bool abOn)
	PickGlobals[aiIndex].SetValue(abOn as int)
	Form pick = PickItem(aiIndex)
	If pick
		int n = Game.GetPlayer().GetItemCount(pick)
		If n > 0
			Game.GetPlayer().RemoveItem(pick, n, true)
		EndIf
	EndIf
EndFunction

Function SetHolotapes(bool abOn)
	Actor player = Game.GetPlayer()
	{GLOBAL}.SetValue(abOn as int)
	int i = 0
	While i < Holotapes.Length
		int n = player.GetItemCount(Holotapes[i])
		If abOn && n == 0
			player.AddItem(Holotapes[i], 1, true)
		ElseIf !abOn && n > 0
			player.RemoveItem(Holotapes[i], n, true)
		EndIf
		i += 1
	EndWhile
EndFunction

; before the add-on is removed: everything back to items (the way CLM works without F4SE)
Function PrepareUninstall()
	{MCM_GLOBAL}.SetValue(0)
	SetHolotapes(true)
	MCM.SetModSettingBool(ModName, "bHolotapes:Settings", true)
	Actor player = Game.GetPlayer()
	int i = 0
	While i < SettingItems.Length
		If SettingGlobals[i].GetValue() == 1
			SettingGlobals[i].SetValue(0)
			If player.GetItemCount(SettingItems[i]) == 0
				player.AddItem(SettingItems[i], 1, true)
			EndIf
		EndIf
		i += 1
	EndWhile
	i = 0
	While i < PickGlobals.Length
		If PickGlobals[i].GetValue() == 1
			PickGlobals[i].SetValue(0)
			Form pick = PickItem(i)
			If pick && player.GetItemCount(pick) == 0
				player.AddItem(pick, 1, true)
			EndIf
		EndIf
		i += 1
	EndWhile
	MCM.RefreshMenu()
	Debug.Notification("CLM: settings and picks are items again; holotapes are back.")
	Debug.MessageBox("CLM: your settings and picks are items again (Misc), and the holotapes are back. You can now remove CLM - MCM.")
EndFunction

; pick item n
Form Function PickItem(int aiIndex)
{lookup}
	EndIf
	Return None
EndFunction
'''


# ---- the debug log's script. Actor values in the order of the script's Values[]: the first LOG_VOLATILE change all
# the time and are read on the slow beat only; Values[0] must be Health.
LOG_VALUES = ['Health', 'ActionPoints', 'Rads', 'DamageResist', 'EnergyResist', 'RadResistExposure', 'PoisonResist',
              'FireResist', 'FrostResist', 'ElectricResist', 'SpeedMult', 'JumpHeightMult', 'CarryWeight']
LOG_VOLATILE = 3
# 2.3: watched while the player's weapon is drawn; and the base game's orange fire looks, marked in the log
# (Fallout4.esm only: the add-on has no DLC masters, so FireHazardLightEffectNoFlames of Automatron is left out)
LOG_ACTOR_TYPES = ['ActorTypeHuman', 'ActorTypeNPC', 'ActorTypeGhoul', 'ActorTypeSuperMutant', 'ActorTypeAnimal',
                   'ActorTypeCreature', 'ActorTypeRobot', 'ActorTypeSynth']
LOG_FIRE_LOOKS = ['FXFireHitVisuals', 'FireHazardEffect', 'CritFireEffect', 'FireHazardLightEffect',
                  'DN121FireHazardEffect', 'DN121FireHazardEffectSmall',
                  'TrapOilFireHazardEffect']
LOG_SOURCE = r'''Scriptname @SCRIPT@ extends Quest
{CLM's debug log (optional F4SE add-on "CLM - MCM"), switched on in the menu's Debug log page; off by default.
Generated by tools/config/mcm.py. For bug reports: while it is on it writes what happens to the player and the
enemies he fights to a Papyrus user log, the only file a script can write:
    Documents\My Games\Fallout4\Logs\Script\User\Fallout 4 - CLM debug <session>.0.log
- the game writes user logs only with [Papyrus] bEnableLogging=1 (Fallout4Custom.ini); a script cannot turn that
  on, so StartLog reports it (OpenUserLog / TraceUser return false) and the menu says what to add;
- the name: the game adds ".0.log" (and keeps four files per name, .0 to .3, renaming them each time a name is
  opened in a new game session). A script cannot read the real date or time, so each game session gets a number
  instead (iLogSession, kept in MCM's ini for all saves): every file is opened once and never renamed or
  deleted. The game stamps every line with the real date and time;
- nothing is buffered here: every Line is handed to the game as it happens. No event is sent to scripts when the
  game quits, so there is nothing to "save" at the end and no last line can be written then.
Compiled without -release (the Debug script is DebugOnly: a release build strips every call to it).
Hit, magic effect and radiation events are single registrations (renewed after each event), so of several in the
same moment some can be missed. Hits on other actors only come from actors that are watched, @SLOTS@ at a time: the
player's combat targets, whoever hit the player and (2.3) living actors in front of the player while his weapon is
drawn (range targets are never in combat), from the first hit the player lands on them. Every magic effect put on a watched actor is written with its editor ID
and its caster; the base game's orange fire looks are marked (2.3, coloured flamer legendaries).}

ActorValue[] Property Values Auto Const Mandatory
{In the order: @VALUES@}
MagicEffect[] Property Effects Auto Const Mandatory
{Every magic effect of the main plugin}
Perk[] Property Perks Auto Const Mandatory
{The perks of the perk pages}
Keyword[] Property ActorTypes Auto Const
{Actors found near the player by these keywords are watched while the player's weapon is drawn (2.3)}
MagicEffect[] Property FireLooks Auto Const
{The base game's magic effects that put orange flames on their target (2.3)}
GlobalVariable Property @MCM_GLOBAL@ Auto Const Mandatory
{A record of the main plugin: its load order index tells CLM's records from the others}

string Property ModName = "@MOD@" AutoReadOnly
string Property Folder = "Documents\\My Games\\Fallout4\\Logs\\Script\\User\\" AutoReadOnly
float Property Interval = 2.0 AutoReadOnly
float Property WatchRadius = 4096.0 AutoReadOnly
float Property WatchAngle = 40.0 AutoReadOnly
{Seconds between checks of the player's values, combat state and gear; position and the volatile values every third}

bool started
bool active
string logName
int clmIndex
Keyword legendaryKeyword
string[] valueNames
float[] last
Actor[] targets
float[] targetHealth
Actor[] seen
int nextSeen
int nextSlot
int tick
int gearDue
bool radDue
bool inCombat
Cell lastCell
float lastX
float lastY
float lastZ

Event OnInit()
	; a start-game-enabled quest runs OnInit twice (as it is created and as it starts)
	If started
		Return
	EndIf
	started = true
	Setup()
EndEvent

Event Actor.OnPlayerLoadGame(Actor akSender)
	Setup()
EndEvent

; on every game load: the switch is MCM's (one for all saves), the registrations are this save's
Function Setup()
	RegisterForRemoteEvent(Game.GetPlayer(), "OnPlayerLoadGame")
	RegisterForExternalEvent("OnMCMSettingChange|" + ModName, "OnMCMSettingChange")
	active = false
	If MCM.GetModSettingBool(ModName, "bLog:Debug")
		StartLog(false)
	Else
		Unregister()
		ShowState(false, false)
	EndIf
EndFunction

Function OnMCMSettingChange(string asModName, string asID)
	If asID == "bLog:Debug"
		If !MCM.GetModSettingBool(ModName, asID)
			StopLog()
		ElseIf !active
			StartLog(true)
		EndIf
	EndIf
EndFunction

; the two lines of the menu that say "recording now" / "could not start"
Function ShowState(bool abActive, bool abFailed)
	MCM.SetModSettingBool(ModName, "bLogActive:Debug", abActive)
	MCM.SetModSettingBool(ModName, "bLogFailed:Debug", abFailed)
	MCM.RefreshMenu()
EndFunction

Function StartLog(bool abFromMenu)
	If !OpenLog()
		MCM.SetModSettingBool(ModName, "bLog:Debug", false)
		Unregister()
		ShowState(false, true)
		If abFromMenu
			Debug.MessageBox(HowToEnable())
		Else
			Debug.Notification("CLM: the debug log could not start (the game's script logging is off). It is switched off.")
		EndIf
		Return
	EndIf
	Actor player = Game.GetPlayer()
	clmIndex = Math.RightShift(@MCM_GLOBAL@.GetFormID(), 24)
	legendaryKeyword = Game.GetFormFromFile(0x001CF26C, "Fallout4.esm") as Keyword  ; EncTypeLegendary
	valueNames = new string[@NVALUES@]
@VALUENAMES@
	last = new float[@NVALUES@]
	targets = new Actor[@SLOTS@]
	targetHealth = new float[@SLOTS@]
	seen = new Actor[@SEEN@]
	nextSlot = 0
	tick = 0
	gearDue = 0
	radDue = false
	inCombat = false
	active = true
	ShowState(true, false)
	If abFromMenu
		Line("=== CLM debug log ON (switched on in the menu) ===")
	Else
		Line("=== CLM debug log ON (game loaded with the log switched on) ===")
	EndIf
	Line("game " + Debug.GetVersionNumber() + ", F4SE " + F4SE.GetVersion() + "." + F4SE.GetVersionMinor() + "." + F4SE.GetVersionBeta() + ", MCM version code " + MCM.GetVersionCode() + ", difficulty " + Game.GetDifficulty() + ", player level " + player.GetLevel() + ", game time " + Utility.GetCurrentGameTime() + " days")
	Register()
	Snapshot(player)
	StartTimer(Interval)
	Debug.Notification("CLM debug log is ON: recording to a text file. Turn it off in the Mod Config menu when you no longer need it.")
EndFunction

Function StopLog()
	If active
		Line("=== CLM debug log OFF (switched off in the menu) ===")
	EndIf
	active = false
	Unregister()
	ShowState(false, false)
EndFunction

Function Register()
	Actor player = Game.GetPlayer()
	RegisterForRemoteEvent(player, "OnKill")
	RegisterForRemoteEvent(player, "OnItemEquipped")
	RegisterForRemoteEvent(player, "OnItemUnequipped")
	RegisterForRemoteEvent(player, "OnLocationChange")
	RegisterForRemoteEvent(player, "OnPlayerFallLongDistance")
	UnregisterForAllHitEvents()
	UnregisterForAllMagicEffectApplyEvents()
	UnregisterForAllRadiationDamageEvents()
	RegisterForHitEvent(player)
	RegisterForMagicEffectApplyEvent(player)
	RegisterForRadiationDamageEvent(player)
EndFunction

; off: no events, no timer, no actors kept
Function Unregister()
	Actor player = Game.GetPlayer()
	CancelTimer()
	UnregisterForRemoteEvent(player, "OnKill")
	UnregisterForRemoteEvent(player, "OnItemEquipped")
	UnregisterForRemoteEvent(player, "OnItemUnequipped")
	UnregisterForRemoteEvent(player, "OnLocationChange")
	UnregisterForRemoteEvent(player, "OnPlayerFallLongDistance")
	UnregisterForAllHitEvents()
	UnregisterForAllMagicEffectApplyEvents()
	UnregisterForAllRadiationDamageEvents()
	targets = None
	targetHealth = None
	seen = None
	lastCell = None
EndFunction

; ---- the file

string Function LogFile(int aiSession, bool abPlain)
	string n = aiSession
	If aiSession < 10
		n = "000" + aiSession
	ElseIf aiSession < 100
		n = "00" + aiSession
	ElseIf aiSession < 1000
		n = "0" + aiSession
	EndIf
	If abPlain
		Return "CLM_debug_" + n
	EndIf
	Return "Fallout 4 - CLM debug " + n
EndFunction

; true when a log is open and written to. A line can only be written to a log that this game session opened: that
; is how a new game session is told from a game loaded in the same one (which continues its file).
bool Function OpenLog()
	int n = MCM.GetModSettingInt(ModName, "iLogSession:Debug")
	If n > 0
		If Debug.TraceUser(LogFile(n, false), "--- same game session: the log continues ---")
			logName = LogFile(n, false)
			Return true
		ElseIf Debug.TraceUser(LogFile(n, true), "--- same game session: the log continues ---")
			logName = LogFile(n, true)
			Return true
		EndIf
	EndIf
	n += 1
	logName = LogFile(n, false)
	Debug.OpenUserLog(logName)
	If !Debug.TraceUser(logName, "Custom Legendary Modifications Remade: debug log, game session " + n)
		; in case the game refuses a name with spaces
		logName = LogFile(n, true)
		Debug.OpenUserLog(logName)
		If !Debug.TraceUser(logName, "Custom Legendary Modifications Remade: debug log, game session " + n)
			logName = ""
			Return false
		EndIf
	EndIf
	MCM.SetModSettingInt(ModName, "iLogSession:Debug", n)
	Return true
EndFunction

string Function HowToEnable()
	Return "CLM: the debug log could not start, because the game's script logging is switched off.\n\nAdd these lines to Fallout4Custom.ini in Documents\\My Games\\Fallout4 (Mod Organizer 2: Tools, INI Editor), restart the game and turn the log on again:\n\n[Papyrus]\nbEnableLogging=1\nbEnableTrace=1"
EndFunction

; the menu's button
Function LogStatus()
	If active
		Debug.MessageBox("CLM: the debug log is ON and is being written to\n\n" + Folder + logName + ".0.log\n\nRemember to turn it off when you no longer need it.")
	ElseIf OpenLog()
		Line("(file checked from the menu: the debug log is OFF, nothing is being recorded)")
		Debug.MessageBox("CLM: the debug log is OFF, nothing is being recorded.\n\nThe game can write it. Turned on now, it would be written to\n\n" + Folder + logName + ".0.log")
	Else
		Debug.MessageBox(HowToEnable())
	EndIf
EndFunction

Function Line(string asText)
	Debug.TraceUser(logName, asText)
EndFunction

; ---- names

bool Function IsCLM(Form akForm)
	Return Math.RightShift(akForm.GetFormID(), 24) == clmIndex
EndFunction

string Function FormName(Form akForm)
	If !akForm
		Return "none"
	EndIf
	string s = "\"" + akForm.GetName() + "\" " + akForm
	If IsCLM(akForm)
		s += " (CLM)"
	EndIf
	Return s
EndFunction

string Function RefName(ObjectReference akRef)
	If !akRef
		Return "nobody"
	ElseIf akRef == Game.GetPlayer()
		Return "PLAYER"
	EndIf
	string s = "\"" + akRef.GetDisplayName() + "\" " + akRef
	Actor a = akRef as Actor
	If a
		s += " level " + a.GetLevel()
		If legendaryKeyword && a.HasKeyword(legendaryKeyword)
			s += " LEGENDARY"
		EndIf
	EndIf
	Return s
EndFunction

string Function Kind(Form akSource)
	If akSource as Weapon
		Return "weapon "
	ElseIf akSource as Explosion
		Return "EXPLOSION "
	ElseIf akSource as Spell
		Return "spell "
	ElseIf akSource as Enchantment
		Return "enchantment "
	ElseIf akSource as Potion
		Return "chem or food "
	EndIf
	Return ""
EndFunction

string Function Health(Actor akActor)
	Return (akActor.GetValue(Values[0]) as int) + " (" + ((akActor.GetValuePercentage(Values[0]) * 100.0) as int) + "%)"
EndFunction

; ---- the actors whose hits and magic effects are recorded besides the player's

int Function Slot(Actor akActor)
	int i = 0
	While akActor && targets && i < targets.Length
		If targets[i] == akActor
			Return i
		EndIf
		i += 1
	EndWhile
	Return -1
EndFunction

Function Track(Actor akActor)
	If !active || !akActor || akActor == Game.GetPlayer() || akActor.IsDead() || Slot(akActor) >= 0
		Return
	EndIf
	int slot = 0
	While slot < targets.Length && targets[slot]
		slot += 1
	EndWhile
	If slot == targets.Length
		slot = nextSlot
		nextSlot = (nextSlot + 1) % targets.Length
		Untrack(slot)
	EndIf
	targets[slot] = akActor
	targetHealth[slot] = akActor.GetValue(Values[0])
	RegisterForHitEvent(akActor)
	RegisterForMagicEffectApplyEvent(akActor)
	ListenForFire(akActor)
	Line("WATCHING " + RefName(akActor) + " | health " + Health(akActor) + ", damage resistance " + (akActor.GetValue(Values[3]) as int) + ", energy resistance " + (akActor.GetValue(Values[4]) as int))
EndFunction

; 2.3: living actors in front of the player get a hit and a magic effect registration (not a slot): the first hit
; the player lands on one makes it watched, so the actors that are fought are the ones followed
Function WatchAhead(Actor akPlayer)
	int k = 0
	While active && seen && ActorTypes && k < ActorTypes.Length
		ObjectReference[] near = akPlayer.FindAllReferencesWithKeyword(ActorTypes[k], WatchRadius)
		int i = 0
		While near && i < near.Length
			Actor a = near[i] as Actor
			If a && a != akPlayer && !a.IsDead() && seen.Find(a) < 0 && Math.Abs(akPlayer.GetHeadingAngle(a)) < WatchAngle
				seen[nextSeen] = a
				nextSeen = (nextSeen + 1) % seen.Length
				RegisterForHitEvent(a)
				RegisterForMagicEffectApplyEvent(a)
				ListenForFire(a)
			EndIf
			i += 1
		EndWhile
		k += 1
	EndWhile
EndFunction

; 2.3: one registration per base-game fire look besides the general one: registrations are used up one event at a
; time, so an orange fire landing in the same moment as another effect would otherwise go unheard
Function ListenForFire(ObjectReference akRef)
	int i = 0
	While FireLooks && i < FireLooks.Length
		RegisterForMagicEffectApplyEvent(akRef, None, FireLooks[i])
		i += 1
	EndWhile
EndFunction

Function Untrack(int aiSlot)
	If aiSlot >= 0 && targets[aiSlot]
		UnregisterForAllHitEvents(targets[aiSlot])
		UnregisterForAllMagicEffectApplyEvents(targets[aiSlot])
		targets[aiSlot] = None
	EndIf
EndFunction

; ---- events

Event OnHit(ObjectReference akTarget, ObjectReference akAggressor, Form akSource, Projectile akProjectile, bool abPowerAttack, bool abSneakAttack, bool abBashAttack, bool abHitBlocked, string asMaterialName)
	If !active
		Return
	EndIf
	Actor player = Game.GetPlayer()
	string how = " with " + Kind(akSource) + FormName(akSource)
	If akProjectile
		how += ", projectile " + FormName(akProjectile)
	EndIf
	If abPowerAttack
		how += ", POWER ATTACK"
	EndIf
	If abSneakAttack
		how += ", SNEAK ATTACK"
	EndIf
	If abBashAttack
		how += ", BASH"
	EndIf
	If abHitBlocked
		how += ", BLOCKED"
	EndIf
	If akTarget == player
		float hp = player.GetValue(Values[0])
		Line("HIT TAKEN from " + RefName(akAggressor) + how + " | player health " + (last[0] as int) + " -> " + Health(player))
		last[0] = hp
		RegisterForHitEvent(player)
		Track(akAggressor as Actor)
		Return
	EndIf
	Actor victim = akTarget as Actor
	int slot = Slot(victim)
	If slot < 0 && victim && akAggressor == player && !victim.IsDead()
		Track(victim)
		slot = Slot(victim)
	EndIf
	If slot < 0
		Return
	EndIf
	string who = "HIT DEALT to "
	If akAggressor != player
		who = "HIT by " + RefName(akAggressor) + " on "
	EndIf
	string text = who + RefName(victim) + how + " | target health " + (targetHealth[slot] as int) + " -> " + Health(victim) + ", damage resistance " + (victim.GetValue(Values[3]) as int) + ", energy resistance " + (victim.GetValue(Values[4]) as int)
	targetHealth[slot] = victim.GetValue(Values[0])
	If victim.IsDead()
		Line(text + ", DEAD")
		Untrack(slot)
	Else
		Line(text)
		RegisterForHitEvent(victim)
	EndIf
EndEvent

Event OnMagicEffectApply(ObjectReference akTarget, ObjectReference akCaster, MagicEffect akEffect)
	If !active
		Return
	EndIf
	string look = ""
	If FireLooks && FireLooks.Find(akEffect) >= 0
		look = " | BASE GAME ORANGE FIRE"
	EndIf
	Line("EFFECT on " + RefName(akTarget) + ": " + FormName(akEffect) + " from " + RefName(akCaster) + look)
	If akTarget == Game.GetPlayer()
		RegisterForMagicEffectApplyEvent(akTarget)
	ElseIf akTarget as Actor && !(akTarget as Actor).IsDead() && (Slot(akTarget as Actor) >= 0 || (seen && seen.Find(akTarget as Actor) >= 0))
		; which registration this came from is not told: renew both (one already in place is not doubled)
		RegisterForMagicEffectApplyEvent(akTarget)
		If look != ""
			RegisterForMagicEffectApplyEvent(akTarget, None, akEffect)
		EndIf
	EndIf
EndEvent

; radiation comes many times a second: one line, then again from the next check on
Event OnRadiationDamage(ObjectReference akTarget, bool abIngested)
	If !active
		Return
	EndIf
	string how = "RADIATION damage"
	If abIngested
		how = "RADIATION damage (eaten or drunk)"
	EndIf
	Line(how + " | rads " + (Game.GetPlayer().GetValue(Values[2]) as int))
	radDue = true
EndEvent

Event Actor.OnKill(Actor akSender, Actor akVictim)
	If active
		Line("KILL " + RefName(akVictim))
		Untrack(Slot(akVictim))
	EndIf
EndEvent

Event Actor.OnItemEquipped(Actor akSender, Form akBaseObject, ObjectReference akReference)
	If active
		Line("EQUIPPED or used " + FormName(akBaseObject))
		gearDue = 2
	EndIf
EndEvent

Event Actor.OnItemUnequipped(Actor akSender, Form akBaseObject, ObjectReference akReference)
	If active
		Line("UNEQUIPPED " + FormName(akBaseObject))
		gearDue = 2
	EndIf
EndEvent

Event Actor.OnLocationChange(Actor akSender, Location akOldLoc, Location akNewLoc)
	If active
		Line("LOCATION " + FormName(akOldLoc) + " -> " + FormName(akNewLoc))
	EndIf
EndEvent

Event Actor.OnPlayerFallLongDistance(Actor akSender, float afDamage)
	If active
		Line("FALL damage " + afDamage + " | player health " + Health(akSender))
	EndIf
EndEvent

; ---- the timer: what has no event

Event OnTimer(int aiTimerID)
	If !active
		Return
	EndIf
	Actor player = Game.GetPlayer()
	tick += 1
	bool slow = tick % 3 == 0
	bool fighting = player.IsInCombat()
	If fighting != inCombat
		inCombat = fighting
		If fighting
			Line("COMBAT started")
		Else
			Line("COMBAT ended")
		EndIf
	EndIf
	If fighting
		Track(player.GetCombatTarget())
		Actor[] foes = player.GetAllCombatTargets()
		int i = 0
		While foes && i < foes.Length && i < targets.Length
			Track(foes[i])
			i += 1
		EndWhile
	EndIf
	If player.IsWeaponDrawn()
		WatchAhead(player)
	EndIf
	; actors that died or are gone are not kept
	int slot = 0
	While active && slot < targets.Length
		If targets[slot] && (targets[slot].IsDead() || !targets[slot].Is3DLoaded())
			Untrack(slot)
		EndIf
		slot += 1
	EndWhile
	CheckValues(player, slow)
	If slow
		Where(player)
	EndIf
	If radDue
		radDue = false
		RegisterForRadiationDamageEvent(player)
	EndIf
	If gearDue > 0
		gearDue -= 1
		If gearDue == 0
			Gear(player)
			ActiveEffects(player)
		EndIf
	EndIf
	If active
		StartTimer(Interval)
	EndIf
EndEvent

Function CheckValues(Actor akPlayer, bool abAll)
	int i = 0
	While active && i < Values.Length
		If abAll || i >= @VOLATILE@
			float v = akPlayer.GetValue(Values[i])
			float change = v - last[i]
			If change >= 0.5 || change <= -0.5
				Line("VALUE " + valueNames[i] + " " + last[i] + " -> " + v)
				last[i] = v
			EndIf
		EndIf
		i += 1
	EndWhile
EndFunction

Function Where(Actor akPlayer)
	Cell here = akPlayer.GetParentCell()
	If here != lastCell
		lastCell = here
		string kind = ", outdoors"
		If here && here.IsInterior()
			kind = ", indoors"
		EndIf
		Line("CELL " + FormName(here) + kind + " | location " + FormName(akPlayer.GetCurrentLocation()))
	EndIf
	float x = akPlayer.GetPositionX()
	float y = akPlayer.GetPositionY()
	float z = akPlayer.GetPositionZ()
	If (x - lastX) * (x - lastX) + (y - lastY) * (y - lastY) + (z - lastZ) * (z - lastZ) >= 40000.0
		lastX = x
		lastY = y
		lastZ = z
		string how = ""
		If akPlayer.IsSprinting()
			how += ", sprinting"
		EndIf
		If akPlayer.IsSneaking()
			how += ", sneaking"
		EndIf
		If akPlayer.IsWeaponDrawn()
			how += ", weapon drawn"
		EndIf
		If akPlayer.IsInPowerArmor()
			how += ", in power armour"
		EndIf
		Line("POSITION " + (x as int) + ", " + (y as int) + ", " + (z as int) + how)
	EndIf
EndFunction

; ---- the full state: when the log starts, and the gear and effects again after equipment changes

Function Snapshot(Actor akPlayer)
	int i = 0
	While i < Values.Length
		last[i] = akPlayer.GetValue(Values[i])
		Line("VALUE " + valueNames[i] + " = " + last[i])
		i += 1
	EndWhile
	lastCell = None
	lastX = -1000000.0
	Where(akPlayer)
	Gear(akPlayer)
	ActiveEffects(akPlayer)
	int n = 0
	i = 0
	While active && i < Perks.Length
		If Perks[i] && akPlayer.HasPerk(Perks[i])
			Line("  has perk " + FormName(Perks[i]))
			n += 1
		EndIf
		i += 1
	EndWhile
	Line("PERKS of the perk pages: " + n + " of " + Perks.Length)
EndFunction

; what the player wears, and the CLM modifications (legendaries) on each piece
Function Gear(Actor akPlayer)
	Line("GEAR:")
	int slot = 0
	While active && slot < 44
		Actor:WornItem worn = akPlayer.GetWornItem(slot)
		If worn && worn.item && ((worn.item as Armor) || (worn.item as Weapon))
			string text = "  slot " + (slot + 30) + ": " + FormName(worn.item)
			ObjectMod[] mods = akPlayer.GetWornItemMods(slot)
			int i = 0
			int clm = 0
			While mods && i < mods.Length
				If mods[i] && IsCLM(mods[i])
					text += " | " + FormName(mods[i])
					clm += 1
				EndIf
				i += 1
			EndWhile
			If mods
				text += " | " + mods.Length + " modifications, " + clm + " from CLM"
			EndIf
			Line(text)
		EndIf
		slot += 1
	EndWhile
	Line("  weapon in hand: " + FormName(akPlayer.GetEquippedWeapon()))
EndFunction

Function ActiveEffects(Actor akPlayer)
	int n = 0
	int i = 0
	While active && i < Effects.Length
		If Effects[i] && akPlayer.HasMagicEffect(Effects[i])
			Line("  active " + FormName(Effects[i]))
			n += 1
		EndIf
		i += 1
	EndWhile
	Line("CLM EFFECTS active on the player: " + n + " of " + Effects.Length)
EndFunction
'''
LOG_SLOTS = 8
LOG_SEEN = 32       # 2.3: actors in front of the player registered for hits and magic effects (no slot)


def log_source() -> str:
    names = '\n'.join(f'\tvalueNames[{i}] = "{v}"' for i, v in enumerate(LOG_VALUES))
    assert LOG_VALUES[0] == 'Health' and LOG_VALUES[3:5] == ['DamageResist', 'EnergyResist'] and LOG_VALUES[2] == 'Rads'
    text = LOG_SOURCE
    for key, value in (('SCRIPT', LOG_SCRIPT), ('MOD', MOD), ('MCM_GLOBAL', MCM_GLOBAL), ('VALUES', ', '.join(LOG_VALUES)),
                       ('NVALUES', len(LOG_VALUES)), ('VALUENAMES', names), ('VOLATILE', LOG_VOLATILE),
                       ('SLOTS', LOG_SLOTS), ('SEEN', LOG_SEEN)):
        text = text.replace(f'@{key}@', str(value))
    assert '@' not in text, re.findall(r'@\w+@', text)
    return text


CONFIG_INIT = '''Scriptname A1ALMQuestConfigInit extends ReferenceAlias
{{CLM (2017, recovered 2026): gives the player the configuration holotape once MQ102 stage 6 is done (out of Vault 111), at once on a save already past it, then clears the alias.
2.0: not when A1ALMHOLOTAPES is 0 (the optional MCM menu replaces the holotape). Read with GetFormFromFile, so the
alias needs no new property. Generated by tools/config/mcm.py.}}

Form Property A1ALMTAPE_Holotape_Config Auto
Quest Property MQ102 Auto Const

Event OnInit()
	If MQ102.IsStageDone(6)
		Give()
	Else
		RegisterForRemoteEvent(MQ102, "OnStageSet")
	EndIf
EndEvent

Event Quest.OnStageSet(Quest akSender, int auiStageID, int auiItemID)
	If akSender == MQ102 && auiStageID == 6
		UnregisterForRemoteEvent(MQ102, "OnStageSet")
		Give()
	EndIf
EndEvent

Function Give()
	GlobalVariable holotapes = Game.GetFormFromFile(0x{fid:06X}, "{main}") as GlobalVariable
	If !holotapes || holotapes.GetValue() != 0
		Game.GetPlayer().AddItem(A1ALMTAPE_Holotape_Config)
	EndIf
	Clear()
EndFunction
'''


def load_plugin(Plugin, path: Path):
    """The plugin, read only; tried again for a while if another tool is writing it at that moment."""
    for attempt in range(10):
        try:
            return Plugin.load(path)
        except Exception as e:  # noqa: BLE001 - a half-written file can fail anywhere in the parser
            error = e
            time.sleep(2)
    raise SystemExit(f'cannot read {path}: {error}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ack', required=True)
    ap.add_argument('--game', required=True)
    ap.add_argument('--mcm', required=True, type=Path, help="MCM's Scripts/Source/User folder (MCM.psc)")
    ap.add_argument('--no-plugin', action='store_true',
                    help='no FO4Edit: only the script sources, their .pex, config.json and settings.ini in mcm/ (no '
                         'records in CLM - MCM.esp or the main plugin, nothing copied into the game)')
    a = ap.parse_args()
    ack, game = Path(a.ack), Path(a.game)
    data = game / 'Data'
    sys.path.insert(0, str(ack))
    from ack.plugin import Plugin
    from ack.plugin.records import Subrecord

    p = load_plugin(Plugin, data / MAIN)
    perks = perk_list(p)
    fams = load_families()
    picks = sorted(fams)
    groups = concise.groups()      # after the picks: bPick<len(picks) + i> are the concise view's groups
    effects = sorted(r.edid for r in p.records('MGEF') if p.is_own(r.formid))
    print(f'{len(perks)} perks, {len(picks)} picks, {len(groups)} groups, {len(effects)} magic effects')

    if not a.no_plugin:
        # 1. records: the holotape switch in the main plugin, the add-on's quests (the menu's and the debug log's)
        obj = lambda edids: ','.join('@' + e for e in edids)
        s = ['# Generated by tools/config/mcm.py', f'file | {MAIN}', f'new | GLOB | {GLOBAL}',
             f'file | {ADDON}', 'master | Fallout4.esm', f'master | {MAIN}',
             f'new | QUST | {QUEST}', f'set | {QUEST} | FULL | CLM Mod Configuration Menu',
             f'set | {QUEST} | DNAM\\Flags | 1', f'script | {QUEST} | {SCRIPT}',
             f'propremove | {QUEST} | {SCRIPT} | Settings',
             f'prop | {QUEST} | {SCRIPT} | SettingItems | Array of Object | {obj(ITEMS[k][0] for k in KEYS)}',
             f'prop | {QUEST} | {SCRIPT} | SettingGlobals | Array of Object | {obj(setting_global(k) for k in KEYS)}',
             f'prop | {QUEST} | {SCRIPT} | PickGlobals | Array of Object | '
             f'{obj([pick_global(*f) for f in picks] + [concise.glob(*g) for g in groups])}',
             f'prop | {QUEST} | {SCRIPT} | Perks | Array of Object | {obj(e for _, e, _, _ in perks)}',
             f'prop | {QUEST} | {SCRIPT} | Holotapes | Array of Object | {obj(HOLOTAPES)}',
             f'prop | {QUEST} | {SCRIPT} | {GLOBAL} | Object | @{GLOBAL}',
             f'prop | {QUEST} | {SCRIPT} | {MCM_GLOBAL} | Object | @{MCM_GLOBAL}',
             f'new | QUST | {LOG_QUEST}', f'set | {LOG_QUEST} | FULL | CLM Debug Log',
             f'set | {LOG_QUEST} | DNAM\\Flags | 1', f'script | {LOG_QUEST} | {LOG_SCRIPT}',
             f'prop | {LOG_QUEST} | {LOG_SCRIPT} | Values | Array of Object | {obj(LOG_VALUES)}',
             f'prop | {LOG_QUEST} | {LOG_SCRIPT} | Effects | Array of Object | {obj(effects)}',
             f'prop | {LOG_QUEST} | {LOG_SCRIPT} | Perks | Array of Object | {obj(e for _, e, _, _ in perks)}',
             f'prop | {LOG_QUEST} | {LOG_SCRIPT} | ActorTypes | Array of Object | {obj(LOG_ACTOR_TYPES)}',
             f'prop | {LOG_QUEST} | {LOG_SCRIPT} | FireLooks | Array of Object | {obj(LOG_FIRE_LOOKS)}',
             f'prop | {LOG_QUEST} | {LOG_SCRIPT} | {MCM_GLOBAL} | Object | @{MCM_GLOBAL}']
        spec = HERE / 'mcm.spec'
        spec.write_text('\n'.join(s) + '\n', encoding='utf8')
        cmd = [sys.executable, '-m', 'ack', 'xedit', 'run', 'build', MAIN, '--save', '--timeout', '600', '--param', f'SPEC={spec}']
        if (data / ADDON).exists():
            cmd += ['--also-load', ADDON]
        subprocess.run(cmd, cwd=ack, capture_output=True, text=True)
        result = (sorted((ack / 'private' / 'runs').glob('*-build'))[-1] / 'result.txt').read_text(encoding='utf8')
        print(result.splitlines()[0])
        if ' 0 errors' not in result.splitlines()[0]:
            raise SystemExit('\n'.join(l for l in result.splitlines() if 'ERR' in l))
        spec.unlink()

        # 2. raw (main plugin): the switch is 1; holotape recipes need it; a label typo on the perk holotape
        p = Plugin.load(data / MAIN)
        glob = p.by_edid(GLOBAL)
        if glob.get('FLTV') is None:
            glob.subrecords[:] = [glob.subrecords[0], Subrecord('FNAM', b'f'), Subrecord('FLTV', struct.pack('<f', 1.0))]
            glob.mark_dirty()
        cond = ctda(OP_EQ, 1.0, FN_GET_GLOBAL_VALUE, glob.formid)
        for e in HOLOTAPE_RECIPES:
            r = p.by_edid(e)
            if any(x.sig == 'CTDA' and x.data == cond for x in r.subrecords):
                continue
            at = next(i for i, x in enumerate(r.subrecords) if x.sig == 'CNAM')
            r.subrecords.insert(at, Subrecord('CTDA', cond))
            r.mark_dirty()
        for x in p.by_edid('A1ALMTERM_Holotape_Perk_Add_RM').subrecords:
            if x.sig == 'ITXT' and x.data.startswith(b'Add Perk -J'):
                x.data = x.data.replace(b'Add Perk -J', b'Add Perk - J')
                p.by_edid('A1ALMTERM_Holotape_Perk_Add_RM').mark_dirty()
        p.save(data / MAIN)

    # 3. scripts (pick items are found by plugin and local ID). Without -release ("--debug"): see the docstring
    pick_items = [(MAIN, p.by_edid(selector(*f)).formid & 0xFFFFFF) for f in picks] + \
        [(MAIN, p.by_edid(concise.item(*g)).formid & 0xFFFFFF) for g in groups]
    comp = REPO / 'tools' / 'papyrus' / 'compile.py'
    if not a.no_plugin:   # the main mod's own script: it reads the switch made above
        (REPO / 'source' / 'User' / 'A1ALMQuestConfigInit.psc').write_text(
            CONFIG_INIT.format(fid=p.by_edid(GLOBAL).formid & 0xFFFFFF, main=MAIN), encoding='utf8')
        subprocess.run([sys.executable, str(comp), '--game', str(game), 'A1ALMQuestConfigInit'], check=True)
        shutil.copy(REPO / 'data' / 'SCRIPTS' / 'A1ALMQuestConfigInit.pex', data / 'Scripts' / 'A1ALMQuestConfigInit.pex')
    menu_pages, sections = perk_pages(perks)
    (OUT / 'source').mkdir(parents=True, exist_ok=True)
    (OUT / 'source' / f'{SCRIPT}.psc').write_text(script_source(perks, pick_items, sections), encoding='utf8')
    (OUT / 'source' / f'{LOG_SCRIPT}.psc').write_text(log_source(), encoding='utf8')
    subprocess.run([sys.executable, str(comp), '--game', str(game), '--debug', '--f4se', str(OUT / 'source'),
                    '--mcm', str(a.mcm), SCRIPT, LOG_SCRIPT], check=True)

    # 4. the add-on's files: menu, plugin, script - into mcm/data and the game's Data folder
    addon = Plugin.load(OUT / 'data' / ADDON if a.no_plugin else data / ADDON)
    quest_id = addon.by_edid(QUEST).formid & 0xFFF
    log_quest = addon.by_edid(LOG_QUEST)
    if log_quest is not None:
        log_id = log_quest.formid & 0xFFF
    else:   # --no-plugin before the quest exists: the ID FO4Edit gives the next new record of the plugin
        log_id = struct.unpack('<I', addon.header.get('HEDR').data[8:12])[0] & 0xFFF
        print(f'{LOG_QUEST} is not in {ADDON} yet: the menu\'s button assumes it becomes {log_id:X}; a full run '
              '(without --no-plugin) makes the quest and writes its real ID')
    cfg = OUT / 'data' / 'MCM' / 'Config' / MOD
    cfg.mkdir(parents=True, exist_ok=True)
    (cfg / 'config.json').write_text(json.dumps(config_json(perks, picks, fams, quest_id, groups, log_id), indent=2,
                                                ensure_ascii=False), encoding='utf8')
    (cfg / 'settings.ini').write_text(settings_ini(perks, picks + groups, sections), encoding='utf8')
    own = sum(1 for _, edid, _, desc in perks if perk_help(edid, desc)[1])
    print(f'perk descriptions: {len(perks) - own} from the perks, {own} from PERK_HELP')
    if a.no_plugin:
        print(f'--no-plugin: scripts and menu with {len(perks)} perks, {len(picks)} picks and {len(groups)} groups '
              f'written to mcm/ only; {ADDON} and {data} are unchanged')
        return
    shutil.copy(data / ADDON, OUT / 'data' / ADDON)
    for f in (OUT / 'data').rglob('*'):
        if f.is_file() and f.name != ADDON:
            dest = data / f.relative_to(OUT / 'data')
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(f, dest)
    print(f'{ADDON}: menu with {len(perks)} perks, {len(picks)} picks and {len(groups)} groups written to mcm/data and {data}')


if __name__ == '__main__':
    main()
