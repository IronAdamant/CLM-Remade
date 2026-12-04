"""Turn list_legendaries.pas's legendaries.tsv into docs/legendaries/clm.csv (CLM's rows; see docs/legendaries/README.md).

    python tools/xedit/legendaries_to_csv.py "<AgentCreationKit>/private/runs/<run>-list_legendaries/legendaries.tsv"

Rows sorted by form ID, text trimmed. The attach point is written without its display name: CLM 1.09 gave the
vanilla ap_Legendary keyword the name "Not Legendary" (an override kept since 2017), which newer xEdit builds show
as ap_Legendary "Not Legendary" [KYWD:001E32C8]; vanilla.csv has it without, so both tables match.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MAIN = 'Custom Legendary Modifications Remade.esp'
FIELDS = ['plugin', 'formid', 'edid', 'name', 'kind', 'description', 'attach_point']


def main():
    tsv = Path(sys.argv[1])
    with open(tsv, encoding='utf8', newline='') as f:
        rows = [r for r in csv.DictReader(f, delimiter='\t') if r['file'] == MAIN]
    out = [{'plugin': r['file'], 'formid': r['formid'], 'edid': r['edid'], 'name': r['name'],
            'kind': r['form_type'].lower(), 'description': r['description'],
            'attach_point': r['attach_point'].replace(' "Not Legendary"', '')} for r in rows]
    out = [{k: v.strip() for k, v in r.items()} for r in sorted(out, key=lambda r: r['formid'])]
    path = REPO / 'docs' / 'legendaries' / 'clm.csv'
    with open(path, 'w', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(out)
    print(f'{path}: {len(out)} legendaries')


if __name__ == '__main__':
    main()
