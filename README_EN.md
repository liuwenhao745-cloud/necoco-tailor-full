# Necoco Tailor Full 0.3.0

**CBBE / CBBE 3BA / UBE 2.0 outfits → complete Necoco in one batch step.**

[中文](README.md) | **English**

Downloads: [GitHub Releases](https://github.com/liuwenhao745-cloud/necoco-tailor-full/releases)

**New in 0.3.0:** installed **UBE 2.0** outfits can now be converted to full 269-slider Necoco projects in the same GUI / CLI, using the kNN slider-transfer path from the previous Necoco Tailor 0.1.0.

This tool converts CBBE/3BA clothing to **UBE Necoco** BodySlide projects that overwrite the original mesh paths. It also **automatically generates, builds, validates and installs a unified UBE Necoco naked body** for both the standard and `!UBE` paths. Since 0.3.0 it can also complete existing **UBE 2.0** outfits with the missing Necoco sliders (slider transfer only; no geometry/weight rebuild).

> Built on an adapted copy of **Desertravel / UBE Tailor** (GPLv3) for conform, body/feet/hands, weights, anti-clip and slider transfer. Target body: the configured **Necoco body** (the default Standalone Repack 1.1.1 has 269 effective sliders). See `CREDITS.md` and `LICENSE`.
>
> The CBBE/3BA input uses the adapted UBE Tailor engine. The UBE 2.0 input uses the kNN slider transfer from the previous Necoco Tailor 0.1.0. Both write to the same output mod and `Necoco Full Conversions` group.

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
- **UBE 2.0 outfit input (0.3.0):** set **Input source** to `UBE 2.0 → Necoco` in the GUI (or use CLI `--source ube`). The tool fills the missing Necoco sliders on installed UBE BodySlide SliderSets by kNN transfer, writes `Necoco Auto - <name>` projects into the same output mod and `Necoco Full Conversions` group, and leaves the original outfit files read-only.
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

When converting **only UBE 2.0 outfits**, the CBBE 3BA reference files are not needed: the UBE path reads the target Necoco body and the source UBE SliderSet/ShapeData. If you also use the CBBE/3BA path, all references above are still required. UBE 2.0's own previews, SoS/TNG add-ons, collision objects and male add-ons are filtered out automatically.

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

> **0.3.0: UBE 2.0 outfits use the same pipeline.** Switch **Input source** at the top of the GUI to `UBE 2.0 → Necoco (slider transfer only)`, then scan, filter and convert. Restarting MO2, BodySlide Batch Build, Collect and the unified body workflow are identical. See the next section for details and limits.

## UBE 2.0 outfit conversion (new in 0.3.0)

Use this for already installed **UBE 2.0** outfits that have a BodySlide SliderSet. Nothing about the CBBE/3BA geometry converter is run: the missing sliders of the configured target Necoco body are transferred to each outfit shape by kNN over the body surface, written to a new OSP / OSD, and built to the original mesh path. Each converted project is named `Necoco Auto - <original name>` and is added to `Necoco Full Conversions`, `UBE` and `UBE Female`, together with the converted CBBE/3BA outfits and the unified body.

### GUI

1. Set **Input source** to **UBE 2.0 → Necoco (slider transfer only)** and click **① Scan UBE 2.0 outfits** (optionally use the filter first).
2. The list shows the UBE outfit SliderSet, source mod, original slider count, number of missing Necoco sliders, kind and conversion state. **Only show pending** hides already complete and converted items by default.
3. Filter by SliderSet name, mod name or output file name (for example `Doomsday`, `M Charm`, `Mysterious Mage`). Select all parts of an outfit and convert, or convert all pending items in the current filter.
4. The converted projects go into the same output mod. Continue exactly as for CBBE/3BA: restart MO2 → BodySlide group `Necoco Full Conversions` → tick Build Morphs → Batch Build → click **Collect BodySlide results** here (or launch the tool from MO2 and use **Auto Build**). Unified body and UBE-converted outfits are in the same group.

Conversion takes about 1–3 seconds per item (single-threaded). If the outfits were already built and you only need the unified body, tick **Unified body only** or run `build --body-only`.

To re-convert items after changing `match_cutoff`, untick **Only show pending** so converted items are visible, select the converted UBE items and click **Convert selected** (equivalent to CLI `--redo`). **Convert all pending in current filter** only processes items that are not converted yet.

### CLI

```powershell
.\python\python.exe -s -E necoco_full_tailor.py --lang en scan --source ube --filter "Doomsday"
.\python\python.exe -s -E necoco_full_tailor.py --lang en scan --source ube --status partial
.\python\python.exe -s -E necoco_full_tailor.py --lang en convert --source ube --filter "Doomsday" --limit 1
.\python\python.exe -s -E necoco_full_tailor.py --out-dir "D:\Temp\NT-UBE-test" convert --source ube --filter "M Charm" --limit 2
.\python\python.exe -s -E necoco_full_tailor.py convert --source ube --filter "Doomsday" --redo
```

- `--filter` matches the SliderSet name, mod name and output file name (case-insensitive).
- `--status` accepts `ube-only`, `partial`, `ready` and `converted`.
- `--redo` re-converts items already converted by this tool; they are skipped by default.
- `--all-cbbe` and `--kind` apply to CBBE/3BA input only; the UBE input ignores them.
- Without `--filter`, all pending UBE items are selected (about 2000 in the test environment; filter first or use `--limit`).

### How it works / notes

- Existing sliders/data in the source OSP are preserved. For each missing target slider, a k=8 nearest-neighbour inverse-distance interpolation over the Necoco body's per-vertex deltas is applied to the outfit shape vertices; vertices farther than `match_cutoff` (default 6) from the body receive no new slider. New data is written to a private OSD (`NT_<hash>.osd`), the source NIF is copied to the same `DataFolder`/`SourceFile` path in the output mod, and the new project is written as `Necoco Auto - <name>`. Original clothing mods remain read-only.
- Generated `Necoco Auto - ...` / `Necoco Unified Body ...` projects, UBE 2.0 Preview / SoS / TNG / collision / male or genital add-ons, unified-body target paths and hair/collision entries are filtered out of the UBE scan.
- Only the **body-reference** sliders are transferred: geometry, bone weights, anti-clip, SMP/heels fixes and ESP/ARMA redirects are not rebuilt, and Feet/Hand-specific references are not transferred. Shoes, gloves and accessories receive a partial fit; test a few outfits first and lower `match_cutoff` + `--redo` if needed.
- Sliders with zero movement are not written; shapes with more than 65535 vertices are skipped with a warning; shapes farther than the cutoff may receive only some sliders.
- If you used the standalone Necoco Tailor 0.1.0 before, disable its old `Necoco Tailor Output` and keep only this tool's `Necoco Tailor Full Output`; do not keep two output mods with same-named UBE conversions.
- For an outfit, build only the `Necoco Full Conversions` group in BodySlide; building the original `UBE` projects and another conversion output at the same time can overwrite the same mesh paths.

## Auto Build

- Launch the tool **from MO2** after the first setup/restart.
- **② Auto Build (launch from MO2)** builds group `Necoco Full Conversions` into the output mod and collects automatically.
- **Unified body only** (CLI: `build --body-only`) builds only the two unified body projects (group `Necoco Unified Body`), usually in a few seconds.
- The full group contains all converted outfits (CBBE/3BA and any UBE 2.0 conversions) and the unified body. The CBBE/3BA baseline is about 820 members and may take tens of minutes; the GUI asks for confirmation when the group is large and uses a 2-hour timeout. The unified body projects are placed first in the group and built first.
- Auto Build verifies that the output mod is at the top, conflicting body mods are disabled, BodySlide can see the unified body OSPs and their SliderGroup, and that fresh body files were written by this run.
- If the tool was not launched from MO2, the Auto Build button is disabled with instructions.

---

## Command line

Run from the tool folder in a normal terminal:

```powershell
.\python\python.exe -s -E necoco_full_tailor.py doctor
.\python\python.exe -s -E necoco_full_tailor.py --lang en doctor
.\python\python.exe -s -E necoco_full_tailor.py scan --filter "Phoenix"
.\python\python.exe -s -E necoco_full_tailor.py scan --source ube --filter "Doomsday"
.\python\python.exe -s -E necoco_full_tailor.py scan --source ube --status partial
.\python\python.exe -s -E necoco_full_tailor.py convert --filter "Phoenix_Dress" --limit 1
.\python\python.exe -s -E necoco_full_tailor.py convert --source ube --filter "Doomsday" --limit 1
.\python\python.exe -s -E necoco_full_tailor.py convert --source ube --filter "Doomsday" --redo
.\python\python.exe -s -E necoco_full_tailor.py build --body-only
.\python\python.exe -s -E necoco_full_tailor.py collect
.\python\python.exe -s -E necoco_full_tailor.py enable
.\python\python.exe -s -E necoco_full_tailor.py restore
```

To run the CLI from MO2, use **`Necoco Tailor Full CLI.bat`** with the same arguments.

- `convert` – convert outfits, prepare unified body projects, and auto-enable output/disable conflicts when MO2 is closed. `--out-dir <absolute folder>` is test-only and never edits modlist.
- `build` – build the full group and collect; `--body-only` builds only the unified body; `--timeout N` sets the timeout.
- `--source cbbe|ube` (`scan` / `convert`) – choose the input path. Default `cbbe` (CBBE/3BA → Necoco); `ube` uses UBE 2.0 → Necoco kNN slider transfer. `scan --status` filters states such as `pending` / `converted` / `ube-only` / `partial` / `ready` (UBE uses the last four).
- `--redo` (`convert --source ube`) – re-convert items already converted by this tool; ignored by the CBBE path.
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
| `match_cutoff` | `6.0` | UBE 2.0 → Necoco transfer: shape vertices farther than this from the body receive no new slider (BodySlide units) |
| `knn_k` | `8` | number of nearest neighbours used by the UBE 2.0 → Necoco slider transfer |
| `skip_hair` | `true` | skip hair, collision and similar helper SliderSets in the UBE 2.0 scan |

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
- The UBE 2.0 → Necoco path transfers body-reference sliders only: it does not rebuild geometry, weights, anti-clip, SMP/heels fixes or Feet/Hand-specific references. Footwear, gloves and accessories need testing and may need a lower `match_cutoff` plus `--redo`.
- The UBE 2.0 scan only handles installed BodySlide SliderSets with `SourceFile`/`ShapeData`; outfits that exist only inside a BSA are not handled. UBE 2.0 Preview / SoS / TNG / collision / male add-ons are filtered out.
- The UBE 2.0 path is the same kNN transfer as standalone Necoco Tailor 0.1.0; do not keep two active output mods containing same-named UBE conversions. Disable the old `Necoco Tailor Output` when using this tool.
- `CoS-Body-Package-Necoco-001` is disabled by default to prevent its 3BA BodyPack from overriding the body; CoS body/profile features may need it re-enabled.
- The default full build rebuilds the entire group (~820 items) and may take a long time; use **Unified body only** / `build --body-only` when outfits were already built.
- Auto Build requires launching the tool from MO2's virtual file system. The real MO2 VFS + in-game visual result were not part of automated tests.

## Tested with 0.3.0

- UBE 2.0 scan in the current environment: 2006 UBE-like SliderSets, 16 UBE helper/male add-ons filtered out, **1990 items** left (1759 plain UBE, 228 partial Necoco, 3 complete).
- Real conversions in temporary output directories: `M Charm UBE` → `Necoco Auto - M Charm UBE` (+67 sliders, 479 OSD entries, 17 shapes, about 1.2 s); `M Charm Bra UBE` (+73 sliders, 344 OSD entries, 6 shapes); `[Doomsday] Belt/Boots [UBE]` (+20 sliders each, 72/106 OSD entries). Original OSP unchanged; OSP/OSD/NIF validation passed.
- Independent BodySlide 6.2 group build of `Necoco Full Conversions` with `Necoco Auto - M Charm UBE` + both unified body projects succeeded (exit 0). `AE_M_Charm.tri` is 24,538,582 bytes and contains the new Necoco sliders; unified body TRI is 13,916,121 bytes with a 32,512-vertex BaseShape and validates.
- Collect from a trusted standalone build root wrote 3 outfit files and 6 unified body files; body status became `built`.
- Headless GUI test: UBE source switch, scan, filter, convert, re-convert of already converted items via **Convert selected**, manifest update, hiding converted items, English↔Chinese rebuild preserving the filter; CBBE/3BA regression converted `Phoenix_Dress` successfully.
- Upgrade check: the unified-body fingerprint computed for 0.3.0 equals the one already stored in the real 0.2.0 output manifest, so the existing built unified body is not reset.
- Real MO2 VFS Auto Build and in-game visual results remain untested by automated tests.

---

## Credits / license

- Conversion engine: **UBE Tailor** by Desertravel (GNU GPL v3 or later), adapted in `ubecore\`.
- [PyNifly](https://github.com/BadDogSkyrim/PyNifly) (GPLv3, bundled).
- Python, numpy, scipy and tkinter are bundled in the full package.
- This tool is released under **GNU GPL v3 or later**; see `LICENSE` / `CREDITS.md`.
- The UBE 2.0 → Necoco slider-transfer path is carried over from this project's earlier Necoco Tailor 0.1.0 (GPLv3; OSD format and kNN idea reference UBE Tailor) and is now integrated in `nt_core.py` / `ube_bridge.py`.
- UBE 2.0, CBBE 3BA, Necoco Body, BodySlide and clothing mods belong to their respective authors.
