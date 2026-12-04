# Releasing 2.2.0

Everything is built and tested; these are the steps left. Commands run from the repo folder
(`D:\Coding Projects\CLM-Remade`). Texts to paste are all in `docs/release/`.

## 1. Clean the game folder (5 minutes)

The testing tools changed the game's Data folder. Put it back to the release state first:

    python debug/build_recorder.py --game "D:/Steam/steamapps/common/Fallout 4" --remove
    python debug/build_sprint_test.py --game "D:/Steam/steamapps/common/Fallout 4" --remove

- The first puts the release builds of CLM's scripts back (the recorder installed debug builds over 37 of them;
  the Xbox step in 4 stops if it finds them) and removes `CLM - Debug Recorder.esp`.
- The second removes `CLM - Sprint Test.esp` (kept in `debug/` for 2.3).
- In Mod Organizer, untick both if they are still listed.
- Papyrus logging can stay on or go off (`python -m ack papyrus-log off`): it isn't part of the release.

## 2. Package (2 minutes)

    python tools/release/package.py --version 2.2.0

Builds `dist/`:
- `CLM Remade 2.2.0.zip`: for Nexus (the installer: archives or loose files, optional F4SE menu).
- `PC/`: plugin and archives, for Bethesda.net PC.
- `Xbox/`: the plugin (the Xbox archives come from the Creation Kit in step 4).
- `PlayStation/`: the PlayStation plugin (built again here, with all of today's fixes).

## 3. Nexus

1. Files: upload `dist/CLM Remade 2.2.0.zip` as the main file, version **2.2.0**. Move 2.1.0 to old files.
2. Mod page: set the version to **2.2.0**.
3. Description: paste `nexus_description.html` into the editor (or `nexus_description.bbcode` in BBCode mode).
   It is made from `nexus_description.md` with `python tools/release/description.py`.
4. Changelog: add version 2.2.0 with the lines of `nexus_changelog.txt` (one line per entry).
5. Optional: a post or reply to jtzeal's report, saying jump heights and the spawn drops are fixed in 2.2.

## 4. Bethesda.net (Creation Kit)

Follow `BETHESDA_NET.md`: PC first, then Xbox, then PlayStation. The texts:

| Upload | Overview (180) | Description | Changelog |
|---|---|---|---|
| PC and Xbox | `bethesda_net_overview.txt` | `bethesda_net_description.txt` | `bethesda_net_changelog.txt` |
| PlayStation | `bethesda_net_playstation_overview.txt` | `bethesda_net_playstation_description.txt` | `bethesda_net_playstation_changelog.txt` |

The overviews are under the site's 180-character limit; descriptions and changelogs under its 1,988. Paste them on the Bethesda.net site after uploading, not
in the Creation Kit's upload dialog: its text limits differ from the site's and are unreliable (author, 2026-12-04).

- Xbox: `python tools/release/xbox.py stage`, then in the CK **always Generate**: Import
  `dist/Xbox/CLM Remade <version> Xbox.achlist` (made by package.py; the same list is `work/CLM_xbox.achlist`).
  Its file list must then show exactly the import's 145 files: if `Scripts\Form.pex` or `Scripts\ScriptObject.pex`
  appear (F4SE's loose copies of vanilla scripts, picked up as dependencies), remove them before generating.
  Upload only after `python tools/release/xbox.py check` prints "Xbox archives OK".
  Then `python tools/release/xbox.py unstage`.
- PlayStation: `python tools/release/playstation.py --test-install`, upload the plugin only,
  then `python tools/release/playstation.py --test-restore`.
- Leave "Upload as Light Master" unticked.

## 5. Git

In `CHANGELOG.md`, change "2.2.0 (unreleased)" to the release date. Then commit the release (plugin, scripts,
tools, docs) and push to GitHub. Nothing from the 2.2 work is committed yet.

## Not in 2.2

- The faster-sprint plugin: for 2.3 (vault note "TBD for 2.3").
- The "Not Legendary" name CLM gives the base game's legendary slot (since 1.09): to look at after release.
