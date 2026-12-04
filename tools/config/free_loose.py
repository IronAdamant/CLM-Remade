"""CLM 2.2: no loose mods while Free crafting is on (PC/Xbox; PlayStation has no scripts).

    python tools/config/free_loose.py --ack "D:/Coding Projects/AgentCreationKit" --game "D:/Steam/steamapps/common/Fallout 4"

The workbench hands back a legendary's loose mod whenever the legendary is swapped off; with Free crafting that made
free loose mods to sell. Builds the form list A1ALMFLST_LooseMods (every CLM OMOD's loose mod, rebuilt on each run,
so run it after the legendaries change) and the start-game-enabled quest A1ALMQUST_FreeLooseMods, whose script
(source/User/A1ALMFreeLooseModsScript.psc) removes such a loose mod as soon as it reaches the player while Free
crafting is on. Safe to re-run.
"""
from __future__ import annotations

import argparse
import shutil
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
from settings import ITEMS, MAIN, build, setting_global  # noqa: E402

FLST, QUEST, SCRIPT = 'A1ALMFLST_LooseMods', 'A1ALMQUST_FreeLooseMods', 'A1ALMFreeLooseModsScript'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ack', required=True)
    ap.add_argument('--game', required=True)
    a = ap.parse_args()
    ack, game = Path(a.ack), Path(a.game)
    data = game / 'Data'

    subprocess.run([sys.executable, str(REPO / 'tools' / 'papyrus' / 'compile.py'), '--game', str(game), SCRIPT],
                   check=True)
    shutil.copy(REPO / 'data' / 'SCRIPTS' / f'{SCRIPT}.pex', data / 'Scripts' / f'{SCRIPT}.pex')

    sys.path.insert(0, str(ack))
    from ack.plugin import Plugin
    from ack.plugin.records import Subrecord
    s = [f'file | {MAIN}']
    p = Plugin.load(data / MAIN)
    if p.by_edid(FLST) is None:
        s.append(f'new | FLST | {FLST}')
    if p.by_edid(QUEST) is None:
        s += [f'new | QUST | {QUEST}', f'set | {QUEST} | FULL | CLM Free Crafting Loose Mods',
              f'set | {QUEST} | DNAM\\Flags | 1', f'script | {QUEST} | {SCRIPT}']
    s += [f'prop | {QUEST} | {SCRIPT} | LooseMods | Object | @{FLST}',
          f'prop | {QUEST} | {SCRIPT} | FreeItem | Object | @{ITEMS["free"][0]}',
          f'prop | {QUEST} | {SCRIPT} | FreeGlobal | Object | @{setting_global("free")}']
    build(ack, s)

    p = Plugin.load(data / MAIN)
    loose = []
    for o in p.records('OMOD'):
        l = o.get('LNAM')
        if l is not None and p.is_own(o.formid):
            f = struct.unpack('<I', l.data[:4])[0]
            if f not in loose:
                loose.append(f)
    fl = p.by_edid(FLST)
    fl.subrecords[:] = [fl.subrecords[0]] + [Subrecord('LNAM', struct.pack('<I', f)) for f in loose]
    fl.mark_dirty()
    p.save(data / MAIN)
    print(f'{FLST}: {len(loose)} loose mods; {QUEST} runs {SCRIPT}')


if __name__ == '__main__':
    main()
