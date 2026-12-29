# Necoco Tailor Full 0.2.0

**CBBE / CBBE 3BA outfits → complete Necoco in one batch step.**

[中文](README.md) | **English**

Downloads: [GitHub Releases](https://github.com/liuwenhao745-cloud/necoco-tailor-full/releases)

This tool converts CBBE/3BA clothing to **UBE Necoco** BodySlide projects that overwrite the original mesh paths. It also **automatically generates, builds, validates and installs a unified UBE Necoco naked body** for both the standard and `!UBE` paths.

> Built on an adapted copy of **Desertravel / UBE Tailor** (GPLv3) for conform, body/feet/hands, weights, anti-clip and slider transfer. Target body: the configured **Necoco body** (the default Standalone Repack 1.1.1 has 269 effective sliders). See `CREDITS.md` and `LICENSE`.

---

## Language / 语言

- **GUI**: use the **Language / 语言** selector at the top right to switch between **中文** and **English** immediately. The choice is saved to `language` in `settings.json`.
- **CLI**: pass `--lang en` or `--lang zh` anywhere on the command line. Without it, the CLI uses `language` from `settings.json`.
- Old log lines already printed before a GUI language switch keep their original language; new messages use the newly selected language.
- Some low-level messages emitted by the bundled conversion engine are unchanged; the tool's own GUI, CLI and main workflow messages are bilingual.

---

## What it does

- Converts outfits that have **CBBE/3BA BodySlide projects** (OSP + ShapeData) into complete Necoco projects.
- Keeps the outfit's original `meshes\...` path, so no new ESP or ARMA redirect is needed.
- Adds the Necoco `BaseShape` and zaps old body shapes (`3BA`, `3BA_Vagina`, `3BA_Anus`, …).
- Adds the unified body projects:
  - `Necoco Unified Body - UBE` → `Meshes\!UBE\Body\femalebody_tangent`
  - `Necoco Unified Body - Standard` → `Meshes\Actors\Character\Character Assets\FemaleBody`
- Both body projects are copied from the configured target body OSP (269 sliders in the default target) and added to `Necoco Full Conversions`, `UBE`, `UBE Female`, and the dedicated `Necoco Unified Body` group.
- Supersedes old global `FemaleBody` conversion projects: they are marked `superseded_by_unified_body`, removed from groups, and their OSPs are archived under the tool's `backups\superseded femalebody projects ...\` folder.
- Moves `Necoco Tailor Full Output` to the top of `modlist.txt`, disables conflicting 3BA body packs (default `CoS-Body-Package-Necoco-001`), backs up modlist, and records rollback state.
- Collects validated BodySlide output and rejects wrong bodies (3BA/CBBE, old 31,239-vertex `0Kaidan`, etc.) by shape, UBE texture, exact vertex count and TRI checks.
- If the unified body has not been built yet, collection falls back to the native UBE body from `UBE 2.0 1` (202-slider TRI, identical geometry/UV) and upgrades automatically after a successful build.

Result: naked body and converted outfits use the same UBE Necoco `BaseShape` and UBE skin at the standard path and the actual UBE race path.

> **Lower-body appearance:** native UBE has no separate exposed `3BA_Vagina` / `3BA_Anus` overlay. Both naked and clothed states show UBE's native smooth/covered lower body. The tool does not fake 3BA detail; add a UBE-compatible lower-body addon separately if desired.

---

## Requirements

- **UBE 2.0** + its 3BA-to-UBE conversion references;
- CBBE 3BA reference files;
- Necoco body/feet/hands (default: Necoco Standalone Repack 1.1.1);
- BodySlide and Outfit Studio 6.2+;
- Mod Organizer 2 with a configured profile.

Only female CBBE/3BA outfits with existing BodySlide projects are supported in the tested path. Male/LE/FO4 are not supported.

---

## Quick start (GUI)

1. Extract the full package outside the game folder (for example `D:\Modding\Necoco Tailor Full`). The full package includes Python, PyNifly and all dependencies.
2. Double-click **`Necoco Tailor Full.bat`**.
3. Choose **English** in the **Language / 语言** selector if desired.
4. Click **① Scan CBBE/3BA outfits**.
5. Select outfits and click **Convert selected** or **⚡ Convert all pending in current filter**.
6. If MO2 is closed, conversion automatically:
   - generates the unified body projects;
   - moves `Necoco Tailor Full Output` to the top of `modlist.txt`;
   - disables `CoS-Body-Package-Necoco-001`;
   - backs up the original modlist.
   If MO2 is running, the tool cannot safely edit modlist: close MO2, click **Enable output & unify body**, then restart MO2.
7. Restart MO2. Open BodySlide and either:
   - use group **`Necoco Full Conversions`** (all converted outfits + unified body), or
   - use group **`Necoco Unified Body`** to rebuild only the unified body.
   Select the `-Zeroed Sliders-` preset (for OBody) or another Necoco preset, tick **Build Morphs**, and click **Batch Build**.
8. Back in the tool click **Collect BodySlide results**. For fastest results when outfits were already built, tick **Unified body only** and use **Auto Build** instead of rebuilding the whole group.
9. Start the game. If you use OBody, refresh/reapply the body preset.

### Auto Build

- Launch the tool **from MO2** after the first setup/restart.
- **② Auto Build (launch from MO2)** builds group `Necoco Full Conversions` into the output mod and collects automatically.
- **Unified body only** (CLI: `build --body-only`) builds only the two unified body projects (group `Necoco Unified Body`), usually in a few seconds.
- The full group currently has about 820 members and may take tens of minutes; the GUI asks for confirmation when the group is large and uses a 2-hour timeout. The unified body projects are placed first in the group and built first.
- Auto Build verifies that the output mod is at the top, conflicting body mods are disabled, BodySlide can see the unified body OSPs and their SliderGroup, and that fresh body files were written by this run.
- If the tool was not launched from MO2, the Auto Build button is disabled with instructions.

---

## Command line

Run from the tool folder in a normal terminal:

```powershell
.\python\python.exe -s -E necoco_full_tailor.py doctor
.\python\python.exe -s -E necoco_full_tailor.py --lang en doctor
.\python\python.exe -s -E necoco_full_tailor.py scan --filter "Phoenix"
.\python\python.exe -s -E necoco_full_tailor.py convert --filter "Phoenix_Dress" --limit 1
.\python\python.exe -s -E necoco_full_tailor.py build --body-only
.\python\python.exe -s -E necoco_full_tailor.py collect
.\python\python.exe -s -E necoco_full_tailor.py enable
.\python\python.exe -s -E necoco_full_tailor.py restore
```

To run the CLI from MO2, use **`Necoco Tailor Full CLI.bat`** with the same arguments.

- `convert` – convert outfits, prepare unified body projects, and auto-enable output/disable conflicts when MO2 is closed. `--out-dir <absolute folder>` is test-only and never edits modlist.
- `build` – build the full group and collect; `--body-only` builds only the unified body; `--timeout N` sets the timeout.
- `collect` – collect BodySlide results and finalize/validate the unified body (fallback to native UBE if needed).
- `enable` – prepare unified body projects, move output to the top, disable conflicting body mods (requires MO2 closed).
- `restore` – remove and back up the output mod; re-enables previously disabled body mods for the same MO2/profile.
- `doctor` – show environment, body references, BodySlide/VFS and unified-body state.
- `--no-unify-body` – disable automatic body unification for this run.
- `--lang zh|en` – output language; may be placed anywhere on the command line.

---

## Configuration (`settings.json`)

| Key | Default | Meaning |
|---|---|---|
| `mo2_dir` | `D:\SkyrimSE\iniRePather-Skyrim` | MO2 root folder |
| `profile` | `JueLunV6.1 -VC` | MO2 profile name |
| `mods_dir` / `mo2_ini` | derived / auto-detected | custom mods folder or ModOrganizer.ini |
| `language` | `zh` | GUI/CLI language: `zh` or `en` |
| `output_mod` | `Necoco Tailor Full Output` | output mod |
| `group` | `Necoco Full Conversions` | main BodySlide group |
| `extra_groups` | `["UBE", "UBE Female"]` | extra groups for the same projects |
| `body_mod` / `body_osp` / `body_set` | Necoco Repack 1.1.1 | target Necoco body |
| `unify_body` | `true` | generate/build/collect unified UBE Necoco naked body |
| `body_fallback_mod` | `UBE 2.0 1` | native UBE fallback source |
| `body_fallback_to_native` | `true` | allow fallback when body projects are not built |
| `body_group` | `Necoco Unified Body` | body-only group |
| `build_output_mods` | `["缓存文件-bodyslide"]` | BodySlide output mods scanned for collection (plus output mod and `overwrite`) |
| `disable_conflicting_body_mods` | `true` | disable conflicting body packs when moving output to top |
| `body_conflict_mods` | `["CoS-Body-Package-Necoco-001"]` | conflicting 3BA body packs to disable |

Changing MO2/profile requires restarting the tool. The GUI writes its configuration back to `settings.json`.

---

## Backups and rollback

- Original clothing mods are **read-only** and never modified.
- Output mod is `Necoco Tailor Full Output`; **Remove output mod** / `restore` first backs it up to the tool's `backups\` folder.
- `modlist.txt` is backed up before changes as `backups\modlist before body-unify ...txt` (or `modlist before removing ...txt`).
- Priority/conflict rollback state is stored in `backups\body_unify_priority_state.json`, including MO2 path, profile and modlist path. Rollback only affects the same profile.
- Previous output body files are backed up under `backups\body before unify ...\`.
- Old global `FemaleBody` OSPs are archived under `backups\superseded femalebody projects ...\`.
- If BodySlide writes to `缓存文件-bodyslide` / `overwrite`, those build files may remain after removing the output mod; restore/delete them as needed.
- To keep CoS 3BA body features: re-enable `CoS-Body-Package-Necoco-001` in MO2, or set `body_conflict_mods` to `[]` / `disable_conflicting_body_mods` to `false`. The output mod still overrides same-path body files.

---

## Limitations

- Only outfits with existing CBBE/3BA BodySlide projects are tested; stage1 (vanilla → CBBE) is not verified in this round.
- Conversion quality depends on the UBE Tailor geometry conform; test a few outfits first.
- HDT-SMP physics, SMP safety net, high heels and old 3BA BODYTRI handling follow UBE Tailor and may need manual fixes for extreme mods.
- Native UBE does not provide 3BA-style exposed lower-body geometry; unification makes naked/clothed states consistent at UBE's native appearance.
- `CoS-Body-Package-Necoco-001` is disabled by default to prevent its 3BA BodyPack from overriding the body; CoS body/profile features may need it re-enabled.
- The default full build rebuilds the entire group (~820 items) and may take a long time; use **Unified body only** / `build --body-only` when outfits were already built.
- Auto Build requires launching the tool from MO2's virtual file system. The real MO2 VFS + in-game visual result were not part of automated tests.

---

## Credits / license

- Conversion engine: **UBE Tailor** by Desertravel (GNU GPL v3 or later), adapted in `ubecore\`.
- [PyNifly](https://github.com/BadDogSkyrim/PyNifly) (GPLv3, bundled).
- Python, numpy, scipy and tkinter are bundled in the full package.
- This tool is released under **GNU GPL v3 or later**; see `LICENSE` / `CREDITS.md`.
- UBE 2.0, CBBE 3BA, Necoco Body, BodySlide and clothing mods belong to their respective authors.
