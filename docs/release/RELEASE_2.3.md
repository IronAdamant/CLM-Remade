# Releasing 2.3.0

Built, tested in game (2026-12-10) and packaged. These are the upload steps. Commands run from the repo folder
(`D:\Coding Projects\CLM-Remade`). Texts to paste are all in `docs/release/`.

## 1. The files (done)

The game folder was already clean (no debug recorder, no sprint test plugin), and

    python tools/release/package.py --version 2.3.0

built `dist/`:
- `CLM Remade 2.3.0.zip`: for Nexus (the installer: archives or loose files, optional F4SE menu).
- `PC/`: plugin and archives, for Bethesda.net PC.
- `Xbox/`: the plugin and `CLM Remade 2.3.0 Xbox.achlist` (196 files; the archives come from the Creation Kit).
- `PlayStation/`: the PlayStation plugin (the five flame legendaries left out: they need new art).

Run it again only if something changes.

## 2. Nexus

1. Files: upload `dist/CLM Remade 2.3.0.zip` as the main file, version **2.3.0**. Move 2.2.0 to old files.
2. Mod page: set the version to **2.3.0**.
3. Description: paste `nexus_description.html` into the editor (or `nexus_description.bbcode` in BBCode mode).
   It is made from `nexus_description.md` with `python tools/release/description.py`.
4. Changelog: add version 2.3.0 with the lines of `nexus_changelog.txt` (one line per entry).
5. Optional: reply to the Radiatin' (Cryo) report ("I thought I wasn't fighting the Flash") that it is fixed in
   2.3; enemies already sped up in a save stay fast until they die or their area resets.

## 3. Bethesda.net (Creation Kit)

Follow `BETHESDA_NET.md`: PC first, then Xbox, then PlayStation. First copy the three files of `dist/PC/` into
`Fallout 4\Data` (checked 2026-12-10: the archives there were 2.2's and 2.1's). The texts:

| Upload | Overview (180) | Description | Changelog |
|---|---|---|---|
| PC and Xbox | `bethesda_net_overview.txt` | `bethesda_net_description.txt` | `bethesda_net_changelog.txt` |
| PlayStation | `bethesda_net_playstation_overview.txt` | `bethesda_net_playstation_description.txt` | `bethesda_net_playstation_changelog.txt` |

All are under the site's limits (overviews 180 characters, descriptions and changelogs 1,988). Paste them on the
Bethesda.net site after uploading, not in the Creation Kit's upload dialog.

- Xbox: `python tools/release/xbox.py stage`, then in the CK **always Generate**: Import
  `dist/Xbox/CLM Remade 2.3.0 Xbox.achlist`. Its file list must then show exactly the import's **196** files (2.2
  had 145: 2.3 adds the flame models and gradients): if `Scripts\Form.pex` or `Scripts\ScriptObject.pex` appear
  (F4SE's loose copies of vanilla scripts), remove them before generating. Upload only after
  `python tools/release/xbox.py check` prints "Xbox archives OK". Then `python tools/release/xbox.py unstage`.
- PlayStation: `python tools/release/playstation.py --test-install`, upload the plugin only,
  then `python tools/release/playstation.py --test-restore`.
- Leave "Upload as Light Master" unticked.

## 4. Git (done)

The release is committed and pushed (plugin, scripts, assets, tools, docs).

## Not in 2.3

- The faster-sprint plugin (`debug/build_sprint_test.py`): still optional, not released.
- The enemy legendaries idea: probably 2.4.
