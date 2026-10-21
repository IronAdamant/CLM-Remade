# Legendary lookup tables

Every legendary in the base game, the DLC and CLM, for looking one up without opening FO4Edit. Exported on
2026-10-21 from CLM 2.1.

- `vanilla.csv` - Fallout4.esm and the DLC (136): the random legendaries, plus the unique items' legendaries
  (`mod_Custom_*`), power armour ones, and a few test/unused records (`_DONOTUSE`, `Template_`, `VRWorkshops_`).
- `vanilla_data.txt` - each vanilla record's decoded DATA (properties: which enchantment, damage, etc.).
- `clm.csv` - CLM's 684 (the 682 in `tools/loot/legendaries.csv` plus the two `NotALegendary` placeholders).
  CLM's full effect chains (enchantments, magic effects, perk entry points) are in `docs/CATALOG.md`.

A row is an OMOD whose editor ID or attach point mentions Legendary. Creation Club content is left out.

Vanilla does not change; `clm.csv` does whenever legendaries are added or renamed. To rebuild, run the read-only
`tools/xedit/list_legendaries.pas` from AgentCreationKit and turn its `legendaries.tsv` into these files:

    python -m ack xedit run "D:/Coding Projects/CLM-Remade/tools/xedit/list_legendaries.pas" "Custom Legendary Modifications Remade.esp"
