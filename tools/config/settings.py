"""CLM 2.0 settings as items: one configuration that works on every platform (author's "Option 2", 2026-10-12).

    python tools/config/settings.py --ack "D:/Coding Projects/AgentCreationKit" --game "D:/Steam/steamapps/common/Fallout 4" items
    python tools/loot/generate.py ...           (loot mode reads the setting items)
    python tools/config/settings.py --ack ... --game ... conditions

PlayStation mods cannot run custom scripts, so 1.09's holotape (script fragments setting globals) did nothing there.
Settings are now weightless items: carrying one turns a setting on, dropping it turns it off. A player carrying none
gets the defaults: Costly crafting, Balanced (OP hidden), variants hidden, perk-style legendaries shown, spawning
legendaries hidden (2.1; "Show spawning legendaries" or "Show all legendaries" shows them),
Standard loot drop rate. Settings are crafted at the chemistry station (category "CLM Settings"); on PC and Xbox the
configuration holotape is a front end that gives and removes the same items. A one-time quest converts the old global
settings of existing saves into items (PC/Xbox).

items:      setting items, the "CLM Settings" chem station category and its recipes, the rebuilt holotape menus
            (A1ALMSettingsTerminalScript), the migration quest; old globals' defaults become -1 ("never configured").
conditions: every costly/FREE recipe's global checks become item checks, and holotape items hide while active.
"""
from __future__ import annotations

import argparse
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / 'tools' / 'loot'))
from generate import rate_welcome  # noqa: E402  (the drop-rate page describes loot mode's RATES)
MAIN = 'Custom Legendary Modifications Remade.esp'
TEMPLATE_MISC = '@miscmod_mod_RailwayRifle_Scope_ScopeShort_Recon'
MODEL = 'Props\\Holotape_Prop.nif'
CATEGORY = ('A1ALMKW_RecipeFilter_Settings', 'CLM Settings')
CONFIG_TERM, RATE_TERM = 'A1ALMTERM_Holotape_Config_RM', 'A1ALMTERM_Holotape_Config_LootRate'
TERM_SCRIPT, MIGRATE_SCRIPT, MIGRATE_QUEST = 'A1ALMSettingsTerminalScript', 'A1ALMSettingsMigrateScript', 'A1ALMQUST_SettingsMigrate'

# key -> (editor ID, item name, chem station recipe text)
ITEMS = {
    'free':     ('A1ALMSET_ModeFree', 'CLM Setting: Free crafting',
                 'Legendaries cost nothing to craft. Without it: they cost components (Costly). Replaces Loot mode.'),
    'loot':     ('A1ALMSET_ModeLoot', 'CLM Setting: Loot mode',
                 'Legendaries drop from the enemies you kill instead of being crafted. A dropped CLM holotape unlocks '
                 'its whole family; OP legendaries also need a Legendary Core. Replaces Free crafting.'),
    'op':       ('A1ALMSET_ShowOP', 'CLM Setting: Show OP legendaries',
                 'Also show the overpowered (OP) legendaries. Without it: balanced legendaries only.'),
    'variants': ('A1ALMSET_ShowVariants', 'CLM Setting: Show variants',
                 'Show every strength and variant of each legendary (Jumpy 10% to 300%...). Without it: the main ones.'),
    'noperk':   ('A1ALMSET_HidePerk', 'CLM Setting: Hide perk-style legendaries',
                 'Hide the legendaries that work like perks (Jumpy, Speedy, Nimble...). Without it: shown.'),
    'nospawn':  ('A1ALMSET_HideSpawn', 'CLM Setting: Hide spawning legendaries (no longer used)',
                 'No longer used since 2.2: "Show spawning legendaries" alone shows or hides them. You can drop this.'),
    'low':      ('A1ALMSET_DropLow', 'CLM Setting: Low drop rate',
                 'Loot mode: legendaries drop very rarely. With neither drop rate: Standard. Replaces Higher drop rate.'),
    'high':     ('A1ALMSET_DropHigh', 'CLM Setting: Higher drop rate',
                 'Loot mode: legendaries drop generously. With neither drop rate: Standard. Replaces Low drop rate.'),
    'picker':   ('A1ALMSET_PickerMode', 'CLM Setting: Picker mode',
                 'The workbench shows only the families you pick: make their "CLM Pick" items here, under the CLM '
                 'Armour, CLM Spawns and CLM Weapon categories. Without it: every family (tools/config/picker.py).'),
    # 2.1 concise view (tools/config/concise.py): appended, so the earlier keys keep their array positions
    'all':      ('A1ALMSET_ShowAll', 'CLM Setting: Show all legendaries',
                 'Show every legendary, as before 2.1, except the spawning ones ("Show spawning legendaries"). Without '
                 'it, the concise view: one legendary per group of similar '
                 'effects. To show just one group, make its "CLM Group" item (category CLM Groups).'),
    'loothidden': ('A1ALMSET_LootHidden', 'CLM Setting: Hidden legendaries drop too',
                   'Loot mode: the legendaries the concise view hides drop and unlock too. Without it (and without Show '
                   "all legendaries): only the concise view's legendaries."),
    # 2.1: spawning legendaries hidden by default (author's decision 2026-10-15)
    'spawn':    ('A1ALMSET_ShowSpawn', 'CLM Setting: Show spawning legendaries',
                 'Show every legendary that spawns creatures and people. Without it: none of them, whatever else is '
                 'carried (2.2: this one setting decides). They never drop in loot mode.'),
}
# mutually exclusive settings: crafting one takes the other back
EXCLUSIVE = {'free': 'loot', 'loot': 'free', 'low': 'high', 'high': 'low'}
RETIRED = {'nospawn'}    # 2.2: no recipe checks it any more; its chemistry station recipe never shows
NEEDS = {'low': 'loot', 'high': 'loot', 'loothidden': 'loot'}   # offered at the chemistry station only with this setting carried
OLD = {'A1ALMAFREE', 'A1ALMAPERK', 'A1ALMASPAWN', 'A1ALMAVAR', 'A1ALMABALANCED', 'A1ALMAWPN'}

# holotape: (item ID, text, action [(key, add?)], shown when [(key, carried?)] - any one true)
CONFIG_MENU = [
    (1, 'Crafting: Free - legendaries cost nothing', [('free', True), ('loot', False)], [('free', False)]),
    (2, 'Crafting: Costly - legendaries cost components (default)', [('free', False), ('loot', False)],
     [('free', True), ('loot', True)]),
    (3, 'Crafting: Loot mode - hunt for legendaries', [('loot', True), ('free', False)], [('loot', False)]),
    (4, 'Show OP legendaries', [('op', True)], [('op', False)]),
    (5, 'Hide OP legendaries - balanced only (default)', [('op', False)], [('op', True)]),
    (6, 'Show every variant', [('variants', True)], [('variants', False)]),
    (7, 'Hide variants - the main ones only (default)', [('variants', False)], [('variants', True)]),
    (8, 'Hide perk-style legendaries', [('noperk', True)], [('noperk', False)]),
    (9, 'Show perk-style legendaries (default)', [('noperk', False)], [('noperk', True)]),
    (10, 'Show spawning legendaries', [('spawn', True), ('nospawn', False)], [('spawn', False)]),
    (11, 'Hide spawning legendaries (default)', [('spawn', False)], [('spawn', True)]),
    (13, 'Picker mode - show only the families picked at a chemistry station', [('picker', True)], [('picker', False)]),
    (14, 'Picker mode off - show every family (default)', [('picker', False)], [('picker', True)]),
    (15, 'Show all legendaries (as before 2.1)', [('all', True)], [('all', False)]),
    (16, 'Concise view - one legendary per group of similar effects (default)', [('all', False)], [('all', True)]),
]
RATE_MENU = [
    (1, 'Drop rate: Low - very rare drops', [('low', True), ('high', False)], [('low', False)]),
    (2, 'Drop rate: Standard (default)', [('low', False), ('high', False)], [('low', True), ('high', True)]),
    (3, 'Drop rate: Higher - generous drops', [('high', True), ('low', False)], [('high', False)]),
    (4, 'Hidden legendaries drop too', [('loothidden', True)], [('loothidden', False)]),
    (5, "Only the concise view's legendaries drop (default)", [('loothidden', False)], [('loothidden', True)]),
]
SUBMENU_SHOWN = {(CONFIG_TERM, 12): [('loot', True)]}   # the drop-rate page: only in loot mode
CONFIG_WELCOME = ('CLM settings are weightless items in your Misc tab: carry one and it is on, drop it and it is off. '
                  'This holotape gives and takes them; you can also make them at any chemistry station (CLM Settings). '
                  'With none you get the defaults: costly crafting, balanced legendaries (no OP), the main variants, no '
                  'spawning legendaries, '
                  'and the concise view (one legendary per group of similar effects: "Show all legendaries" shows every '
                  'one, a "CLM Group" item from the chemistry station shows one group). The workbench updates when you '
                  'leave it and use it again.')
ITEM_SIGS = {'ITXT', 'RNAM', 'ANAM', 'ITID', 'TNAM', 'UNAM', 'VNAM', 'CTDA', 'CIS1', 'CIS2', 'INAM', 'SNAM', 'BSIZ'}
FN_GET_ITEM_COUNT, FN_GET_GLOBAL_VALUE = 47, 74
OP_EQ, OP_GE, FLAG_OR = 0, 3 << 5, 1
RUN_SUBJECT, RUN_REFERENCE, PLAYER_REF = 0, 2, 0x14


def ctda(op_flags: int, value: float, function: int, param1: int, run_on: int = RUN_SUBJECT, ref: int = 0) -> bytes:
    return struct.pack('<B3sfH2sIIIIi', op_flags, b'\0\0\0', value, function, b'\0\0', param1, 0, run_on, ref, -1)


# F4SE menu (tools/config/mcm.py): each setting is also a global, so the menu needs no items in the inventory.
# A setting is on when its item is carried OR its global is 1; off when neither. Without the menu every global stays
# 0 and only the items count (Xbox, PlayStation). A1ALMMCM is 1 while the menu runs: the chemistry station then hides
# the settings and picks (the menu has them).
MCM_GLOBAL = 'A1ALMMCM'


def setting_global(key: str) -> str:
    return ITEMS[key][0].replace('A1ALMSET_', 'A1ALMSETG_')


def on_conds(item: int, glob: int) -> list[bytes]:
    """item carried OR global on (the engine groups ORs before ANDs)"""
    return [ctda(OP_GE | FLAG_OR, 1.0, FN_GET_ITEM_COUNT, item), ctda(OP_EQ, 1.0, FN_GET_GLOBAL_VALUE, glob)]


def off_conds(item: int, glob: int) -> list[bytes]:
    """item not carried AND global off"""
    return [ctda(OP_EQ, 0.0, FN_GET_ITEM_COUNT, item), ctda(OP_EQ, 0.0, FN_GET_GLOBAL_VALUE, glob)]


def build(ack: Path, spec_lines: list[str], extra: list[str] = ()) -> None:
    spec = HERE / 'settings.spec'
    spec.write_text('\n'.join(spec_lines) + '\n', encoding='utf8')
    subprocess.run([sys.executable, "-m", "ack", "xedit", "run", "build", MAIN, '--save', '--timeout', '600',
                        '--param', f'SPEC={spec}', *extra], cwd=ack, capture_output=True, text=True)
    run = sorted((ack / 'private' / 'runs').glob('*-build'))[-1]
    first = (run / 'result.txt').read_text(encoding='utf8').splitlines()[0]
    print(first)
    if ' 0 errors' not in first:
        raise SystemExit((run / 'result.txt').read_text(encoding='utf8'))


def terminal_script() -> str:
    keys = list(ITEMS)
    lines = [f'Scriptname {TERM_SCRIPT} extends Terminal',
             '{CLM settings holotape (PC/Xbox): gives and takes the setting items - the same items crafted at the',
             'chemistry station, which are what every recipe checks. Generated by tools/config/settings.py.}', '',
             'MiscObject[] Property Settings Auto Const Mandatory',
             '{In the order: ' + ', '.join(keys) + '}',
             'int Property Page = 0 Auto Const',
             '{0 = main configuration menu, 1 = loot drop rate menu}', '',
             'Event OnMenuItemRun(int auiMenuItemID, ObjectReference akTerminalRef)']
    for page, menu in ((0, CONFIG_MENU), (1, RATE_MENU)):
        lines.append(f'\t{"If" if page == 0 else "ElseIf"} Page == {page}')
        for i, (item, text, action, _) in enumerate(menu):
            lines.append(f'\t\t{"If" if i == 0 else "ElseIf"} auiMenuItemID == {item}')
            for key, on in action:
                lines.append(f'\t\t\tSetSetting({keys.index(key)}, {"true" if on else "false"})')
            lines.append(f'\t\t\tDebug.Notification("CLM: {text}")')
        lines.append('\t\tEndIf')
    lines += ['\tEndIf', 'EndEvent', '',
              'Function SetSetting(int aiIndex, bool abOn)',
              '\tActor player = Game.GetPlayer()',
              '\tint n = player.GetItemCount(Settings[aiIndex])',
              '\tIf abOn && n == 0',
              '\t\tplayer.AddItem(Settings[aiIndex], 1, true)',
              '\tElseIf !abOn && n > 0',
              '\t\tplayer.RemoveItem(Settings[aiIndex], n, true)',
              '\tEndIf',
              'EndFunction', '']
    return '\n'.join(lines)


def migrate_script() -> str:
    keys = list(ITEMS)
    return '\n'.join([
        f'Scriptname {MIGRATE_SCRIPT} extends Quest',
        '{CLM 2.0, PC/Xbox: converts the settings of a save made with an older CLM (globals set by the old holotape)',
        'into setting items, once. New games start with the globals at -1 ("never configured") and get nothing.}', '',
        'MiscObject[] Property Settings Auto Const Mandatory',
        '{In the order: ' + ', '.join(keys) + '}',
        'GlobalVariable Property A1ALMAFREE Auto Const Mandatory',
        'GlobalVariable Property A1ALMABALANCED Auto Const Mandatory',
        'GlobalVariable Property A1ALMAVAR Auto Const Mandatory',
        'GlobalVariable Property A1ALMAPERK Auto Const Mandatory',
        'GlobalVariable Property A1ALMASPAWN Auto Const Mandatory', '',
        'bool done', '',
        'Event OnInit()',
        '\tIf done',
        '\t\tReturn',
        '\tEndIf',
        '\tdone = true',
        '\tActor player = Game.GetPlayer()',
        '\tfloat mode = A1ALMAFREE.GetValue()',
        '\tIf mode < 0',
        '\t\tReturn  ; never configured: the defaults apply',
        '\tEndIf',
        f'\tIf mode == 1\n\t\tGive(player, {keys.index("free")})\n\tElseIf mode == 4\n\t\tGive(player, {keys.index("loot")})\n\tEndIf',
        f'\tIf A1ALMABALANCED.GetValue() == 1\n\t\tGive(player, {keys.index("op")})\n\tEndIf',
        f'\tIf A1ALMAVAR.GetValue() == 1\n\t\tGive(player, {keys.index("variants")})\n\tEndIf',
        f'\tIf A1ALMAPERK.GetValue() == 0\n\t\tGive(player, {keys.index("noperk")})\n\tEndIf',
        f'\tIf A1ALMASPAWN.GetValue() != 0\n'
        f'\t\tGive(player, {keys.index("spawn")})  ; 1.09 showed them; since 2.1 that takes a setting\n\tEndIf',
        '\tA1ALMAFREE.SetValue(-1)',
        'EndEvent', '',
        'Function Give(Actor akPlayer, int aiIndex)',
        '\tIf akPlayer.GetItemCount(Settings[aiIndex]) == 0',
        '\t\takPlayer.AddItem(Settings[aiIndex], 1, true)',
        '\tEndIf',
        'EndFunction', ''])


def cmd_items(ack: Path, game: Path) -> None:
    data = game / 'Data'
    for name, text in ((TERM_SCRIPT, terminal_script()), (MIGRATE_SCRIPT, migrate_script())):
        (REPO / 'source' / 'User' / f'{name}.psc').write_text(text, encoding='utf8')
    subprocess.run([sys.executable, str(REPO / 'tools' / 'papyrus' / 'compile.py'), '--game', str(game),
                    TERM_SCRIPT, MIGRATE_SCRIPT], check=True)
    for name in (TERM_SCRIPT, MIGRATE_SCRIPT):   # loose copies for testing (the release packs them into the archive)
        (data / 'Scripts' / f'{name}.pex').write_bytes((REPO / 'data' / 'SCRIPTS' / f'{name}.pex').read_bytes())

    item_list = ','.join('@' + v[0] for v in ITEMS.values())
    s = [f'file | {MAIN}', f'new | KYWD | {CATEGORY[0]}', f'set | {CATEGORY[0]} | FULL | {CATEGORY[1]}']
    for key, (edid, name, _) in ITEMS.items():
        s += [f'copy | {TEMPLATE_MISC} | {edid}', f'set | {edid} | FULL | {name}', f'remove | {edid} | KWDA',
              f'set | {edid} | Model\\MODL | {MODEL}', f'remove | {edid} | Model\\MODT',
              f'remove | {edid} | KSIZ', f'set | {edid} | DATA\\Weight | 0', f'set | {edid} | DATA\\Value | 0',
              f'new | COBJ | co_{edid}']
        if key in EXCLUSIVE:
            s.append(f'new | COBJ | co_{edid}_Switch')
    s += [f'copy | @A1ALMTERM_Holotape_Config_Free_RM | {RATE_TERM}',
          f'set | {RATE_TERM} | FULL | (CLM) Terminal - Loot drop rate',
          f'set | {RATE_TERM} | NAM0 | CLM Terminal - Loot drop rate', f'set | {RATE_TERM} | WNAM | {rate_welcome()}']
    for term, menu, page in ((CONFIG_TERM, CONFIG_MENU, 0), (RATE_TERM, RATE_MENU, 1)):
        s += [f'remove | {term} | VMAD', f'menuclear | {term}']
        s += [f'menu | {term} | {item} | {text} | - | -' for item, text, _, _ in menu]
        s += [f'script | {term} | {TERM_SCRIPT}',
              f'prop | {term} | {TERM_SCRIPT} | Settings | Array of Object | {item_list}',
              f'prop | {term} | {TERM_SCRIPT} | Page | Int32 | {page}']
    s += [f'set | {CONFIG_TERM} | WNAM | {CONFIG_WELCOME}',
          f'menu | {CONFIG_TERM} | 12 | Loot mode - drop settings | @{RATE_TERM} | -',
          f'new | QUST | {MIGRATE_QUEST}', f'set | {MIGRATE_QUEST} | FULL | CLM Settings Migration',
          f'set | {MIGRATE_QUEST} | DNAM\\Flags | 1', f'script | {MIGRATE_QUEST} | {MIGRATE_SCRIPT}',
          f'prop | {MIGRATE_QUEST} | {MIGRATE_SCRIPT} | Settings | Array of Object | {item_list}']
    for g in ('A1ALMAFREE', 'A1ALMABALANCED', 'A1ALMAVAR', 'A1ALMAPERK', 'A1ALMASPAWN'):
        s.append(f'prop | {MIGRATE_QUEST} | {MIGRATE_SCRIPT} | {g} | Object | @{g}')
    build(ack, s)

    sys.path.insert(0, str(ack))
    from ack.plugin import Plugin
    from ack.plugin.records import Subrecord
    p = Plugin.load(data / MAIN)
    fo = Plugin.load(game / 'Data' / 'Fallout4.esm')
    chem = fo.by_edid('WorkbenchChemlab').formid
    fid = lambda e: p.by_edid(e).formid
    kw = p.by_edid(CATEGORY[0])
    kw.subrecords[:] = [kw.subrecords[0], Subrecord('CNAM', bytes.fromhex('ffffff00')),
                        Subrecord('TNAM', struct.pack('<I', 9)), kw.get('FULL')]
    kw.mark_dirty()
    for key, (edid, name, text) in ITEMS.items():
        item = fid(edid)
        variants = [('', None)] + ([('_Switch', EXCLUSIVE[key])] if key in EXCLUSIVE else [])
        for suffix, other in variants:
            r = p.by_edid(f'co_{edid}{suffix}')
            conds = [Subrecord('CTDA', ctda(OP_EQ, 0.0, FN_GET_ITEM_COUNT, item))]      # not already carried
            comps = []
            if other:   # switching: shown while carrying the other one, which the recipe takes back
                o = fid(ITEMS[other][0])
                conds.append(Subrecord('CTDA', ctda(OP_GE, 1.0, FN_GET_ITEM_COUNT, o)))
                comps = [Subrecord('FVPA', struct.pack('<II', o, 1))]
            elif key in EXCLUSIVE:
                conds.append(Subrecord('CTDA', ctda(OP_EQ, 0.0, FN_GET_ITEM_COUNT, fid(ITEMS[EXCLUSIVE[key]][0]))))
            if key in RETIRED:    # carried and not carried at once: never shown
                conds.append(Subrecord('CTDA', ctda(OP_GE, 1.0, FN_GET_ITEM_COUNT, item)))
            if key in NEEDS:
                conds.append(Subrecord('CTDA', ctda(OP_GE, 1.0, FN_GET_ITEM_COUNT, fid(ITEMS[NEEDS[key]][0]))))
            if p.by_edid(MCM_GLOBAL) is not None:     # hidden while the F4SE menu runs
                conds.append(Subrecord('CTDA', ctda(OP_EQ, 0.0, FN_GET_GLOBAL_VALUE, fid(MCM_GLOBAL))))
            r.subrecords[:] = [r.subrecords[0], *comps, Subrecord('DESC', text.encode('cp1252') + b'\0'), *conds,
                               Subrecord('CNAM', struct.pack('<I', item)), Subrecord('BNAM', struct.pack('<I', chem)),
                               Subrecord('FNAM', struct.pack('<I', kw.formid)), Subrecord('INTV', struct.pack('<HH', 1, 0))]
            r.mark_dirty()
    for g in p.records('GLOB'):           # old settings: -1 = never configured (new games convert nothing)
        if g.edid in OLD:
            g.set('FLTV', struct.pack('<f', -1.0))
    p.save(data / MAIN)
    print('setting items, chem station recipes, holotape menus and migration quest built')


def cmd_conditions(ack: Path, game: Path) -> None:
    sys.path.insert(0, str(ack))
    from ack.plugin import Plugin
    from ack.plugin.records import Subrecord
    data = game / 'Data'
    main = Plugin.load(data / MAIN)
    old = {main.by_edid(g).formid & 0xFFFFFF: g for g in OLD}
    for name in [MAIN]:
        p = main if name == MAIN else Plugin.load(data / name)
        idx = len(p.masters) if p is main else p.masters.index(MAIN)
        item = lambda key: (idx << 24) | (main.by_edid(ITEMS[key][0]).formid & 0xFFFFFF)
        changed = 0
        for c in p.records('COBJ'):
            if not p.is_own(c.formid):
                continue
            subs = c.subrecords
            conds = [s for s in subs if s.sig == 'CTDA']
            settings, keep = {}, []
            for s in conds:
                fn, value, p1 = struct.unpack_from('<H', s.data, 8)[0], struct.unpack_from('<f', s.data, 4)[0], \
                    struct.unpack_from('<I', s.data, 12)[0]
                if fn == FN_GET_GLOBAL_VALUE and (p1 >> 24) == idx and (p1 & 0xFFFFFF) in old:
                    settings[old[p1 & 0xFFFFFF]] = value
                else:
                    keep.append(s)
            if 'A1ALMAFREE' not in settings or settings['A1ALMAFREE'] == 4:
                continue        # not a costly/FREE recipe (loot recipes: tools/loot/generate.py)
            new = []
            if settings['A1ALMAFREE'] == 1:
                new += [ctda(OP_GE, 1, FN_GET_ITEM_COUNT, item('free')), ctda(OP_EQ, 0, FN_GET_ITEM_COUNT, item('loot'))]
            else:
                new += [ctda(OP_EQ, 0, FN_GET_ITEM_COUNT, item('free')), ctda(OP_EQ, 0, FN_GET_ITEM_COUNT, item('loot'))]
            if settings.get('A1ALMABALANCED') == 1:
                new.append(ctda(OP_GE, 1, FN_GET_ITEM_COUNT, item('op')))
            if settings.get('A1ALMAVAR') == 1:
                new.append(ctda(OP_GE, 1, FN_GET_ITEM_COUNT, item('variants')))
            if settings.get('A1ALMAPERK') == 1:
                new.append(ctda(OP_EQ, 0, FN_GET_ITEM_COUNT, item('noperk')))
            # A1ALMASPAWN (1.09 "hide spawns") is not carried over: since 2.2 "Show spawning legendaries" alone decides
            at = next(i for i, s in enumerate(subs) if s.sig == 'CTDA')
            rest = [s for s in subs if s.sig != 'CTDA']
            at = sum(1 for s in subs[:at] if s.sig != 'CTDA')
            c.subrecords[:] = rest[:at] + [Subrecord('CTDA', d) for d in new] + keep + rest[at:]
            c.mark_dirty()
            changed += 1
        if p is main:   # holotape menu items: shown only when they would change something
            for term, menu in ((CONFIG_TERM, CONFIG_MENU), (RATE_TERM, RATE_MENU)):
                t = p.by_edid(term)
                subs = t.subrecords
                starts = [i for i, s in enumerate(subs) if s.sig == 'ITXT']
                end = starts[-1]          # the last item ends at the first subrecord that is not part of an item
                while end < len(subs) and subs[end].sig in ITEM_SIGS:
                    end += 1
                starts.append(end)
                for k in range(len(starts) - 1, 0, -1):
                    a, b = starts[k - 1], starts[k]
                    ids = [struct.unpack('<H', s.data)[0] for s in subs[a:b] if s.sig == 'ITID']
                    spec = next((m for m in menu if ids and m[0] == ids[0]), None)
                    shown = spec[3] if spec else SUBMENU_SHOWN.get((term, ids[0] if ids else None))
                    if not shown:
                        continue
                    conds = [Subrecord('CTDA', ctda((OP_GE if carried else OP_EQ) | (FLAG_OR if j < len(shown) - 1 else 0),
                                                    1.0 if carried else 0.0, FN_GET_ITEM_COUNT,
                                                    item(key), RUN_REFERENCE, PLAYER_REF))
                             for j, (key, carried) in enumerate(shown)]
                    body = [s for s in subs[a:b] if s.sig not in ('CTDA', 'CIS1', 'CIS2')]
                    assert body[0].sig == 'ITXT' and all(s.sig in ITEM_SIGS for s in body), [s.sig for s in body]
                    subs[a:b] = body + conds
                t.mark_dirty()
        p.save(data / name)
        print(f'{name}: {changed} recipes now check setting items')


def cmd_globals(ack: Path, game: Path) -> None:
    """A global per setting and per pick (main plugin), A1ALMMCM; costly/FREE recipes' setting checks become
    item-OR-global; chemistry station settings and picks hide while A1ALMMCM is 1. Then re-run tools/loot/generate.py
    and tools/config/picker.py (they write their own conditions with on_conds/off_conds). Safe to re-run."""
    sys.path.insert(0, str(ack))
    from ack.plugin import Plugin
    from ack.plugin.records import Subrecord
    from picker import load_families, pick_global
    data = game / 'Data'
    fams = load_families()
    globs = [MCM_GLOBAL] + [setting_global(k) for k in ITEMS] + [pick_global(*k) for k in sorted(fams)]
    build(ack, [f'file | {MAIN}'] + [f'new | GLOB | {g}' for g in globs])

    main_p = Plugin.load(data / MAIN)
    for g in globs:
        r = main_p.by_edid(g)
        if r.get('FLTV') is None:   # new: 0 (an existing one keeps its value)
            r.subrecords[:] = [r.subrecords[0], Subrecord('FNAM', b'f'), Subrecord('FLTV', struct.pack('<f', 0.0))]
            r.mark_dirty()
    for name in [MAIN]:
        p = main_p if name == MAIN else Plugin.load(data / name)
        idx = len(p.masters) if p is main_p else p.masters.index(MAIN)
        see = lambda edid: (idx << 24) | (main_p.by_edid(edid).formid & 0xFFFFFF)
        key_of = {see(ITEMS[k][0]): k for k in ITEMS if k != 'picker'}   # the picker writes its own
        mcm = see(MCM_GLOBAL)
        changed = 0
        for c in p.records('COBJ'):
            if not p.is_own(c.formid) or c.edid.endswith('_Unlocked'):
                continue
            subs = list(c.subrecords)
            if c.edid.startswith(('co_A1ALMSET', 'co_A1ALMPICK')):     # chemistry station: hide with the menu
                hide = ctda(OP_EQ, 0.0, FN_GET_GLOBAL_VALUE, mcm)
                if not any(s.sig == 'CTDA' and s.data == hide for s in subs):
                    at = next(i for i, s in enumerate(subs) if s.sig == 'CNAM')
                    subs.insert(at, Subrecord('CTDA', hide))
                    c.subrecords[:] = subs
                    c.mark_dirty()
                    changed += 1
                continue
            i, dirty = 0, False
            while i < len(subs):
                s = subs[i]
                prev_or = i > 0 and subs[i - 1].sig == 'CTDA' and subs[i - 1].data[0] & FLAG_OR
                if s.sig == 'CTDA' and struct.unpack_from('<H', s.data, 8)[0] == FN_GET_ITEM_COUNT \
                        and not s.data[0] & FLAG_OR and not prev_or:
                    k = key_of.get(struct.unpack_from('<I', s.data, 12)[0])
                    if k is not None:
                        glob = see(setting_global(k))
                        has_glob = i + 1 < len(subs) and subs[i + 1].sig == 'CTDA' and \
                            struct.unpack_from('<I', subs[i + 1].data, 12)[0] == glob
                        if not has_glob:
                            new = on_conds if s.data[0] >> 5 == OP_GE >> 5 else off_conds
                            subs[i:i + 1] = [Subrecord('CTDA', d) for d in new(struct.unpack_from('<I', s.data, 12)[0], glob)]
                            dirty = True
                            i += 1
                i += 1
            if dirty:
                c.subrecords[:] = subs
                c.mark_dirty()
                changed += 1
        p.save(data / name)
        print(f'{name}: {changed} recipes updated')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ack', required=True)
    ap.add_argument('--game', required=True)
    ap.add_argument('step', choices=['items', 'conditions', 'globals'])
    a = ap.parse_args()
    {'items': cmd_items, 'conditions': cmd_conditions, 'globals': cmd_globals}[a.step](Path(a.ack), Path(a.game))


if __name__ == '__main__':
    main()
