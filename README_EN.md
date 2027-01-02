# Necoco Tailor Full 0.6.3

**CBBE / CBBE 3BA (including the UniBoob binder reference) / UBE 2.0 (including UniBoob binder) outfits → complete Necoco in one batch step.**

[中文](README.md) | **English**

Downloads: [GitHub Releases](https://github.com/liuwenhao745-cloud/necoco-tailor-full/releases)

**New in 0.3.0:** installed **UBE 2.0** outfits can now be converted to full 269-slider Necoco projects in the same GUI / CLI, using the kNN slider-transfer path from the previous Necoco Tailor 0.1.0.

**New in 0.4.0:** **UniBoob (binder) reference mode** — CBBE/3BA tops, shirts, bodysuits and dresses that originally wrap the whole chest can be refitted against the UBE UniBoob reference so the fabric bridges across the breasts like a binder. The output is still a Necoco project with the Necoco sliders, weights and anti-clip.

**New in 0.5.0:** **UBE 2.0 input also supports the UniBoob binder** — the fourth source `UBE 2.0 → Necoco (UniBoob binder)` reshapes chest-covering UBE 2.0 tops and dresses against `UBE 2.0 Uni_everything`, keeps all original UBE slider data intact, and continues to add the missing Necoco sliders.

**Fixed in 0.6.3:**

- **High-heel footwear alignment:** the old heel check tried only a flat foot and `HiHeelz_CBBE` at 100%. Dark Mage's `Thraja_heels` actually needs about **60%** heel: the mean foot-to-source-3BA-feet error is **3.752** flat and **2.371** at 100%, so the old condition (`<1.5` and under half the flat error) rejected both. The generated UBE feet stayed flat while the shoe kept its raised shape, so in game the foot did not enter the shoe and the shoe looked like scattered pieces. The converter now still tests the full 100% heel first, then fits a partial height from **20%–95%** in 5% steps when needed. `Thraja_heels` chooses **60%** (error **0.148**, foot sole height matching the source 3BA foot); Fairy Queen `shoes1`/`shoes2` choose **100%** (error about **0.353**).
- **Existing results still need re-conversion, rebuild and collect:** this changes project generation only; already-created 0.6.2 heel projects are not rewritten automatically. Re-convert the outfits with 0.6.3 (all conversions redo by default), rebuild in BodySlide and use **Collect BodySlide results**. The fitted heel height is baked into the UBE `Feet` shape, so generated projects no longer keep the `HiHeelz_CBBE` slider that could put the foot back into a flat pose.
- The conversion method in `ubecore/make_projects.py` is bumped from 5 to 6; the log now reports the heel height used, e.g. `HEELS (feet fit 0.148, heel 60%)`.
- New `tests/test_heel_fit.py`: verifies that a flat foot is not misclassified as heeled, Dark Mage `Thraja_heels` chooses 60%, Fairy Queen `shoes1`/`shoes2` choose 100%, and their isolated outputs align the `Feet` shape with the source 3BA feet without generating a `HiHeelz_CBBE` slider.

**Fixed in 0.6.2:**

- **Body stays complete:** CBBE/3BA UniBoob projects no longer statically remove any UBE body part (in the current Cinder test the ordinary conversion hides 25309 `BaseShape` vertices; UniBoob hides 0), so body parts never go missing. The body geometry, body sliders and nude body are unchanged. Where a large body pokes through the binder it stays visible; enlarge the garment with `Necoco UniBoob Scale` to cover it. Foot and hand hiding keeps the ordinary behaviour.
- **Fixed: missing lower body / body after ordinary conversions.** The ordinary conversion's body-hide check only looked at the main 3BA body and missed the `3BA_Vagina` and `3BA_Anus` pieces that plug its holes, so the UBE body's genital area was statically hidden (1337 vertices). Outfits that leave that area uncovered (Fairy Queen top, Dark Mage bodysuit) showed a missing lower body in game. The check now uses the complete body (both pieces included) and the threshold was raised from 1.2 to 1.5; these two outfits now hide no body vertices. Outfits converted in ordinary mode before this fix must be re-converted, rebuilt in BodySlide and collected.
- **The binder centre no longer bulges:** with `Necoco UniBoob` at 100 the front centre no longer stands above the outer bust. Before this fix, on a flat or Big body the centre sat about 0.8 above the sides (forward protrusion about 1.1); now centre and sides are level (forward protrusion about 0.3). With the `UBE_YOIL` preset the centre sits about 0.6 below the sides, with no dip.
- **All three garment sliders default to 0 (ordinary fit):** `Necoco UniBoob`, `Necoco UniBoob Smooth` and `Necoco UniBoob Scale` all default to 0. For the binder look, set `Necoco UniBoob` to 100 in BodySlide; adjust `Smooth` and `Scale` as needed. The earlier 100/60/10 defaults are no longer used.
- `Necoco UniBoob Scale`: 0–100; it scales around the chest centre (0, 0, 92) in all three axes for manual chest coverage. `Necoco UniBoob Smooth` and `Scale` both add forward centre volume, so keep them at 0 or low when a flat binder is wanted. All three sliders only affect garment shapes, never the body.
- **Parallel conversion:** `convert --workers N` on the command line, or the `convert_workers` setting (default 1). Output from parallel runs is byte-identical to sequential runs (tested in both normal and UniBoob modes). Each process loads the reference data, so memory use grows with the process count; start with 2.
- **All conversions redo by default:** GUI **All conversion** and every CLI `convert` source now re-convert already-converted items and overwrite their same-named projects, equivalent to always passing `--redo`; `--redo` remains accepted for compatibility. To skip already-converted items, use CLI `--no-redo`, or tick **Only show pending** / use **Select pending only** in the GUI. `ready` items in the plain UBE source are still skipped.
- Version 0.6.2 with `UNIBOOB_VERSION = 8`. Older UniBoob records (`uniboob_version < 8`) are pending and must be reconverted. Projects generated before this release with the same version 8 are not flagged automatically, but conversions now redo them by default (no `--redo` needed; use `--no-redo` or the GUI pending filter to skip).

**Fixed in 0.6.1:**

- **The body chest stays complete.** BodySlide no longer hides, tucks or moves any built-in `BaseShape` chest vertices. The 0.6.0 extra hiding of body chest vertices has been removed completely; body geometry and its existing body sliders stay untouched. Poke-through of the original body through the binder is no longer handled automatically (the user accepted this trade-off).
- **New `Necoco UniBoob Scale` garment slider.** 0–100, default **0**. It only scales the front chest garment around the chest centre: 0 keeps the current 5.2 garment size; 100 gives the maximum enlargement (about +150% scale delta) so you can enlarge the chest clothing manually to improve coverage. Values above 100 can be typed in BodySlide for more.
- Both existing sliders remain: `Necoco UniBoob` (0–100, default 100; 0 = ordinary fit base, 100 = full 5.2 binder) and `Necoco UniBoob Smooth` (0–100, default 60; forward-only Y centre smoothing, no inward movement).
- All three sliders affect garment shapes only, never the body. Old UniBoob records (`uniboob_version < 7`) are treated as pending for re-conversion.

**New in 0.6.0 (historical; its extra hiding of covered BaseShape chest vertices was removed in 0.6.1):**

- **Body as in 0.5.3: the original UBE Necoco body.** The built-in `BaseShape` keeps the same 32,512-vertex geometry as ordinary conversion, still references the ordinary `UBE SE 2.0 - Necoco Body.osd`, writes no custom UniBoob body OSD and leaves body sliders/naked body untouched. Only `BaseShape` chest vertices hidden under the garment are additionally removed at BodySlide build time.
- **Garment as in 0.5.2: the full binder shape.** CBBE/3BA UniBoob clothing uses the full 0.5.2 `UBE 2.0 Uni_everything` reference field and binder slider mapping.
- **Two adjustable runtime BodySlide garment sliders** (on `CBBE / 3BA → Necoco (UniBoob)` projects):
  - **`Necoco UniBoob`**: 0–100, default **100**. Base geometry 0 = ordinary CBBE/3BA → Necoco fit, 100 = full 5.2 binder; under large presets the garment keeps the 5.2 binder slider response. Garment shapes only; `BaseShape` is untouched.
  - **`Necoco UniBoob Smooth`**: 0–100, default **60**. 0 = original 5.2 centre, 100 = strongest forward-only (Y) centre smoothing (about 1 cm); no inward (X) movement and no body change.
  - Both sliders are stored in the garment's local OSD only. When a BodySlide preset does not list them, the defaults (100 / 60) apply automatically; search `Necoco UniBoob` in BodySlide's slider list to adjust them.
- These sliders are added to CBBE/3BA UniBoob projects; the `UBE 2.0 → Necoco (UniBoob)` input mode keeps its previous behaviour.
- Old UniBoob records (`uniboob_version < 6`) are treated as pending for re-conversion.

**Fixed in 0.5.5 (historical):**

- **The body stays unchanged.** The built-in `BaseShape` keeps its 32,512-vertex geometry exactly as in normal conversion and still references the ordinary `UBE SE 2.0 - Necoco Body.osd`; no custom UniBoob body OSD is written and body sliders are not changed.
- **The garment returns to the 0.5.2 binder shape.** CBBE UniBoob clothing again uses the full 0.5.2 `UBE 2.0 Uni_everything` reference field and binder slider mapping instead of the 0.5.3/0.5.4 "original-body garment with a local Y bridge" approach.
- **Smoother chest centre.** On top of the 5.2 mapping, the garment-local OSD adds a forward-only (Y) centre bridge; no inward (X) movement is applied, so the left/right cloth panels no longer cross under large presets and the centre is smoother.
- **No skin poking through large presets.** Because the body stays original while the garment is a tighter 5.2 binder, BodySlide builds hide the `BaseShape` chest vertices covered by the garment. Only invisible covered vertices are deleted; body geometry/OSD, exposed upper chest/neck/arms and the naked body are unchanged. This prevents both skin poke-through and the former cloth/skin crossing at the centre.
- Re-checked with the real `UBE Burger_Necoco` preset and actual textures; old UniBoob records (`uniboob_version < 5`) are treated as pending for re-conversion.

**Fixed in 0.5.4 (historical):**

- **Fixed crossed/folded fabric at the centre of the chest.** 0.5.3 added inward X movement at the garment centre under large presets, causing the left/right panels to overlap and fold. 0.5.4 removes inward movement entirely and keeps only the smooth forward (Y) centre bridge; the panels meet without crossing. The body stays completely unchanged.
- Reproduced and checked the real `UBE Burger_Necoco` preset from the actual built mesh; the new version no longer shows the inward-driven crossing/folding under that preset.
- Old UniBoob records (`uniboob_version < 4`) are treated as pending for re-conversion.

**Fixed in 0.5.3 (historical; its inward centre bridging was removed in 0.5.4):**

- **The body inside the outfit is completely unchanged.** The 0.5.2 changes to the built-in `BaseShape` geometry and slider data are reverted. `BaseShape` is identical to an ordinary Necoco conversion and still references the normal `UBE SE 2.0 - Necoco Body.osd`; no custom UniBoob body OSD is written. The character's naked body and the body inside the outfit are never reshaped by UniBoob.
- **Only clothing changes.** CBBE UniBoob uses a gentler front-centre bridge on garment geometry (without squashing the side envelope or pushing the centre into one protruding mass). In the garment-local OSD only, the chest sides keep the original body's normal growth (so the outfit still covers the body), while the centre gets extra forward/inward bridging. Large-breast presets therefore keep a smoother garment centre without changing the body's bust.
- **Old records need re-conversion.** UniBoob records from 0.5.2 and earlier (`uniboob_version < 3`) are treated as pending for re-conversion.
- The build simulator now handles zapped-vertex deletion exactly like BodySlide and was validated against the user's real 0.5.2 built NIF (same shape vertex counts and positions).

**Fixed in 0.5.2 (historical; its BaseShape changes were reverted in 0.5.3):**

- **Wrong chest axis fixed.** The character's front is **+Y**, but 0.5.1 treated Y<1 as the "front chest", so the UniBoob field acted on the back and the actual front bust was not reshaped. That is why large-bust bodies showed no visible difference. 0.5.2 applies the front-chest field on **+Y**; back, belly, head and limbs stay on the normal Necoco target.
- **Large-breast presets no longer undo the binder.** CBBE UniBoob now rewrites chest slider data for both the garment and the built-in `BaseShape`: sliders shared with `UBE 2.0 Uni_everything` use the binder reference's own slider OSD; Necoco-only chest sliders are frozen on the front chest; non-chest areas keep the ordinary Necoco data. Under `UBE_YOIL` and `Big`, the garment and `BaseShape` track the binder reference instead of reopening a normal deep cleavage.
- 0.5.2 made the built-in `BaseShape` binder-shaped; this is reverted in 0.5.3.
- **Old UniBoob records are treated as pending.** New records carry `uniboob_version = 2`; UniBoob records from 0.5.1 and earlier lack it and are shown as needing re-conversion instead of silently keeping the old output.

**Fixed in 0.5.1 (historical; its "front chest" axis was corrected in 0.5.2):**

- **No double conversion of built outfits.** CBBE UniBoob conversions always prefer the clean `ShapeData` source NIF of the original CBBE/3BA BodySlide project; normal CBBE conversions also use the clean source when re-converting bases recorded in this tool's manifest; and if the current game mesh is already a UBE/Necoco conversion (a UBE-textured `BaseShape`), the tool falls back to the clean source instead of converting the old output a second time. This fixes “after rebuilding/re-converting, the body is completely wrong and the back is sunken”.
- 0.5.1's "front-chest only" blend used the wrong Y sign and therefore mostly changed the back; its front-bust metrics were invalid. This is corrected in 0.5.2.

This tool converts CBBE/3BA clothing to **UBE Necoco** BodySlide projects that overwrite the original mesh paths. It also **automatically generates, builds, validates and installs a unified UBE Necoco naked body** for both the standard and `!UBE` paths. Since 0.3.0 it can also complete existing **UBE 2.0** outfits with the missing Necoco sliders; since 0.5.0 UBE 2.0 outfits can additionally receive the UniBoob chest reshape.

> Built on an adapted copy of **Desertravel / UBE Tailor** (GPLv3) for conform, body/feet/hands, weights, anti-clip and slider transfer. Target body: the configured **Necoco body** (the default Standalone Repack 1.1.1 has 269 effective sliders). See `CREDITS.md` and `LICENSE`.
>
> The CBBE/3BA input uses the adapted UBE Tailor engine. The normal UBE 2.0 input uses the kNN slider transfer from the previous Necoco Tailor 0.1.0; the UBE 2.0 UniBoob mode only reshapes the chest fabric in place (positions and bounding spheres), leaving weights, UVs, materials, SMP/HDT data and the original UBE slider OSD intact. All paths write to the same output mod and `Necoco Full Conversions` group.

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
- **UniBoob binder reference (0.4.0):** set **Input source** to `CBBE / 3BA → Necoco (UniBoob binder reference)` (CLI `--source uniboob`). The geometry stage is fitted against UBE 2.0's UniBoob reference (default `UBE 2.0 Uni_everything`) to turn a full-coverage top into a cross-chest binder shape; the output still uses the Necoco body target, 269 sliders, weights, anti-clip and original mesh path.
- **UBE 2.0 UniBoob binder (0.5.0):** set **Input source** to `UBE 2.0 → Necoco (UniBoob binder)` (CLI `--source ube-uniboob`). Only chest-covering fabric is reshaped against the UniBoob reference; the original UBE slider OSD is kept, missing Necoco sliders are added, and the project stays a `Necoco Auto - <name>` project on the original mesh path.
- Supersedes old global `FemaleBody` conversion projects: they are marked `superseded_by_unified_body`, removed from groups, and their OSPs are archived under the tool's `backups\superseded femalebody projects ...\` folder.
- Moves `Necoco Tailor Full Output` to the top of `modlist.txt`, disables conflicting 3BA body packs (default `CoS-Body-Package-Necoco-001`), backs up modlist, and records rollback state.
- Collects validated BodySlide output and rejects wrong bodies (3BA/CBBE, old 31,239-vertex `0Kaidan`, etc.) by shape, UBE texture, exact vertex count and TRI checks.
- If the unified body has not been built yet, collection falls back to the native UBE body from `UBE 2.0 1` (202-slider TRI, identical geometry/UV) and upgrades automatically after a successful build.

Result: naked body and converted outfits use the same UBE Necoco `BaseShape` and UBE skin at the standard path and the actual UBE race path.

> **Lower-body appearance:** native UBE has no separate exposed `3BA_Vagina` / `3BA_Anus` overlay. Both naked and clothed states show UBE's native smooth/covered lower body. The tool does not fake 3BA detail; add a UBE-compatible lower-body addon separately if desired.

---

## Requirements

- **UBE 2.0** + its 3BA-to-UBE conversion references;
- For **UniBoob modes** (CBBE/3BA and UBE 2.0), the Conversion references must also include `UBE 2.0 Uni_everything` (default; other installed UBE UniBoob references can be selected with `uniboob_ref` / `--uniboob-ref` but were not tested in this round);
- For **UBE 2.0 UniBoob mode**, UBE 2.0's own `UBE SE 2.0 Release Body / Release Feet / Release Hands` and the `3BA to UBE 2.0` reference are used as the common parameterisation of the normal UBE side;
- CBBE 3BA reference files;
- Necoco body/feet/hands (default: Necoco Standalone Repack 1.1.1);
- BodySlide and Outfit Studio 6.2+;
- Mod Organizer 2 with a configured profile.

Only female CBBE/3BA outfits with existing BodySlide projects are supported in the tested path. Male/LE/FO4 are not supported.

When converting **only UBE 2.0 outfits** (both normal and UBE UniBoob modes), the CBBE 3BA reference files are not needed: the normal path reads the target Necoco body and the source UBE SliderSet/ShapeData; the UBE UniBoob path builds its chest field from UBE 2.0's Release body parts and the `3BA to UBE 2.0` / UniBoob conversion references. If you also use the CBBE/3BA path, all references above are still required. UBE 2.0's own previews, SoS/TNG add-ons, collision objects and male add-ons are filtered out automatically.

---

## Quick start (GUI)

1. Extract the full package outside the game folder (for example `D:\Modding\Necoco Tailor Full`). The full package includes Python, PyNifly and all dependencies.
2. Double-click **`Necoco Tailor Full.bat`**.
3. Choose **English** in the **Language / 语言** selector if desired.
4. Click **① Scan CBBE/3BA outfits**.
5. Select outfits and click **Convert selected**, or **⚡ Convert all (re-convert existing by default)** (every convertible item in the current filter, including already-converted ones, is re-converted and overwrites same-named projects).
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

> **0.4.0: UniBoob binder reference.** Choose the third **Input source** entry `CBBE / 3BA → Necoco (UniBoob binder reference)`, scan and convert only the full-coverage tops you want to turn into a binder version (test 1–2 first). Items converted in the normal mode show as converted (standard) and can be selected and re-converted in UniBoob mode; then rebuild in BodySlide and collect exactly as usual.

> **0.5.0: UBE 2.0 input can use the UniBoob binder too.** Choose the fourth **Input source** entry `UBE 2.0 → Necoco (UniBoob binder)`, scan and select only chest-covering tops/dresses (shoes, gloves, open-front and non-chest items fail with a reason). Items previously converted in the normal UBE mode are included automatically and their same-named projects are overwritten; items already converted in UBE UniBoob mode can be selected for re-conversion. See the dedicated section below.

## UniBoob binder-reference conversion (new in 0.4.0)

Use this for CBBE/3BA tops, shirts, bodysuits and dresses that originally **cover the whole chest**, when you want a **binder / UniBoob** version (the cloth spans across the cleavage instead of hugging the gap between the breasts). The ordinary mode keeps fitting the outfit to the Necoco bust; UniBoob mode gently bridges only the **front chest region (+Y)** toward the centre while the output stays a Necoco project in the same output mod, under the same `Necoco Auto - <name>` project name and original mesh path, with Necoco sliders, bone weights and anti-clip. **Since 0.5.3, the built-in `BaseShape` and the character's naked body stay exactly on the ordinary Necoco body; only the garment changes.** Its geometry and OSD reference the normal `UBE SE 2.0 - Necoco Body.osd`; back, belly, head, limbs and `BaseShape` are not reshaped. Other outfits and the UBE 2.0 → Necoco transfer path are unaffected.

> **Large-breast presets (0.6.2):** the built-in body stays complete and is never hidden or moved; it still responds through `UBE SE 2.0 - Necoco Body.osd`. All three runtime sliders default to 0 (ordinary fit): setting `Necoco UniBoob` to 100 makes the outer bust follow body growth while the lifted front centre keeps the flat 5.2 binder appearance; `Necoco UniBoob Smooth` and `Scale` add centre coverage as needed (keep them 0 or low for a flat binder). All three sliders only affect garment shapes, never the body.

> **Rebuild/re-convert protection (0.5.1):** CBBE UniBoob mode always converts from the original mod's clean BodySlide `ShapeData` source NIF (its chest blend does not depend on an old built game mesh); normal CBBE mode also switches to the clean source for bases already converted in this tool's manifest and automatically detects a UBE-textured `BaseShape` in the winning game mesh. So even after a previous build, or when BodySlide wrote built output into the outfit mod folder, converting again will not fit the old converted result a second time.

### GUI

1. Set **Input source** to **`CBBE / 3BA → Necoco (UniBoob binder reference)`** and click **① Scan CBBE/3BA outfits (UniBoob)**.
2. Filter and select the tops to convert (start with 1–2 full-coverage tops; low-cut, open-front, strap and bikini tops are not good candidates).
3. Click **Convert selected**, or **Convert all (re-convert existing by default)** to re-convert every convertible item in the current filter (already-converted items included; same-named projects are overwritten). Items previously converted in normal mode appear as **Converted (standard)**; items already in UniBoob mode appear as **Converted (UniBoob)**.
4. Continue as usual: restart MO2 → BodySlide group `Necoco Full Conversions` → Batch Build → **Collect BodySlide results** in the tool (or launch from MO2 and use Auto Build). Normal and UniBoob conversions share the same project name and mesh path, so the newest conversion replaces the old project; rebuild it in BodySlide to see the new geometry.

### CLI

```powershell
.\python\python.exe -s -E necoco_full_tailor.py scan --source uniboob --filter "Bodysuit"
.\python\python.exe -s -E necoco_full_tailor.py convert --source uniboob --filter "Cinder Phantom\\Bodysuit" --limit 1
.\python\python.exe -s -E necoco_full_tailor.py convert --source uniboob --filter "Bodysuit" --redo
.\python\python.exe -s -E necoco_full_tailor.py --uniboob-ref "UBE 2.0 Uni_everything" convert --source uniboob --filter "Bodysuit" --limit 1
```

- `--source uniboob` scans the same CBBE/3BA outfits as `--source cbbe`. Conversions redo already-converted items by default (including current UniBoob items; same-named projects are overwritten). Add `--no-redo` to restore the old skip behaviour. UniBoob records from 0.5.1 and earlier lack `uniboob_version = 2` and are treated as pending too.
- `--uniboob-ref <ShapeData name>` (or `uniboob_ref` in `settings.json`) selects the UBE 2.0 UniBoob reference; default **`UBE 2.0 Uni_everything`**. In this install that reference has the chest bridge; `UBE SE 2.0 Uni_All` has the same chest surface as the regular UBE Release Body and is not the default binder reference here.
- Manifest records use `conversion_mode = uniboob`, `reference = UBE 2.0 Uni_everything`, `uniboob_version = 2` and `source = CBBE/3BA -> Necoco (UniBoob)`; normal records remain `CBBE/3BA -> Necoco`.
- This section's CBBE/3BA UniBoob mode only applies to CBBE/3BA → Necoco. For UBE 2.0 outfits use the 0.5.0 source `UBE 2.0 → Necoco (UniBoob binder)` (`--source ube-uniboob`), described below.
- Outfits without a CBBE/3BA BodySlide project require stage1; the GUI hides them by default and CLI `--all-cbbe` can include them, but UniBoob + stage1 was not tested this round. This mode does not change topology, UVs or materials and is not a replacement for manual Outfit Studio sculpting for extreme deep-V or armored chests.

## UBE 2.0 outfit conversion (new in 0.3.0)

Use this for already installed **UBE 2.0** outfits that have a BodySlide SliderSet. Nothing about the CBBE/3BA geometry converter is run: the missing sliders of the configured target Necoco body are transferred to each outfit shape by kNN over the body surface, written to a new OSP / OSD, and built to the original mesh path. Each converted project is named `Necoco Auto - <original name>` and is added to `Necoco Full Conversions`, `UBE` and `UBE Female`, together with the converted CBBE/3BA outfits and the unified body.

### GUI

1. Set **Input source** to **UBE 2.0 → Necoco (slider transfer only)** and click **① Scan UBE 2.0 outfits** (optionally use the filter first).
2. The list shows the UBE outfit SliderSet, source mod, original slider count, number of missing Necoco sliders, kind and conversion state. **Only show pending** is now off by default, so converted items are visible; tick it to show only pending work.
3. Filter by SliderSet name, mod name or output file name (for example `Doomsday`, `M Charm`, `Mysterious Mage`). Select all parts of an outfit and convert, or use **Convert all (re-convert existing by default)** for every convertible item in the current filter (ready items with all sliders are excluded).
4. The converted projects go into the same output mod. Continue exactly as for CBBE/3BA: restart MO2 → BodySlide group `Necoco Full Conversions` → tick Build Morphs → Batch Build → click **Collect BodySlide results** here (or launch the tool from MO2 and use **Auto Build**). Unified body and UBE-converted outfits are in the same group.

Conversion takes about 1–3 seconds per item (single-threaded). If the outfits were already built and you only need the unified body, tick **Unified body only** or run `build --body-only`.

To re-convert items after changing `match_cutoff`, converted items are visible and re-converted by default; both **Convert all** and **Convert selected** re-convert already-converted items (equivalent to CLI `--redo`). To skip them, tick **Only show pending** or use **Select pending only**; `ready` UBE items are still skipped.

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
- Every `convert` now re-converts items already converted by this tool by default (equivalent to `--redo`; same-named projects are overwritten). Use `--no-redo` to skip already-converted items. `--redo` remains accepted for compatibility.
- `--all-cbbe` and `--kind` apply to CBBE/3BA input only; the UBE input ignores them.
- Without `--filter`, all convertible UBE items are selected (already-converted items included; `ready` items excluded; about 2000 in the test environment, so filter first or use `--limit`).

### How it works / notes

- Existing sliders/data in the source OSP are preserved. For each missing target slider, a k=8 nearest-neighbour inverse-distance interpolation over the Necoco body's per-vertex deltas is applied to the outfit shape vertices; vertices farther than `match_cutoff` (default 6) from the body receive no new slider. New data is written to a private OSD (`NT_<hash>.osd`), the source NIF is copied to the same `DataFolder`/`SourceFile` path in the output mod, and the new project is written as `Necoco Auto - <name>`. Original clothing mods remain read-only.
- Generated `Necoco Auto - ...` / `Necoco Unified Body ...` projects, UBE 2.0 Preview / SoS / TNG / collision / male or genital add-ons, unified-body target paths and hair/collision entries are filtered out of the UBE scan.
- Only the **body-reference** sliders are transferred: geometry, bone weights, anti-clip, SMP/heels fixes and ESP/ARMA redirects are not rebuilt, and Feet/Hand-specific references are not transferred. Shoes, gloves and accessories receive a partial fit; test a few outfits first and lower `match_cutoff` + `--redo` if needed.
- Sliders with zero movement are not written; shapes with more than 65535 vertices are skipped with a warning; shapes farther than the cutoff may receive only some sliders.
- If you used the standalone Necoco Tailor 0.1.0 before, disable its old `Necoco Tailor Output` and keep only this tool's `Necoco Tailor Full Output`; do not keep two output mods with same-named UBE conversions.
- For an outfit, build only the `Necoco Full Conversions` group in BodySlide; building the original `UBE` projects and another conversion output at the same time can overwrite the same mesh paths.

## UBE 2.0 → Necoco (UniBoob binder, new in 0.5.0)

Use this for **already installed UBE 2.0** tops, shirts, bodysuits and dresses that **cover the chest**. Unlike the CBBE/3BA UniBoob mode, a UBE 2.0 outfit is already fitted to the normal UBE body, so this mode does not rebuild the whole garment:

- UBE 2.0's `3BA to UBE 2.0` reference is used as a common parameterisation between the normal `UBE SE 2.0 Release Body + Feet + Hands` and the UniBoob reference (default `UBE 2.0 Uni_everything`);
- the front chest fabric receives a smooth binder displacement (k=8 inverse-distance kNN; smooth chest weighting; fabric 5–8 units or more away from the body is not moved);
- only vertex positions and bounding spheres are patched in place with the bundled SSE NIF patcher, **preserving the original UBE slider OSD, bone weights, UVs, normals, materials, partitions and HDT-SMP data**;
- missing Necoco sliders are still added with the existing kNN transfer; a set that already has every Necoco slider (`ready`) only receives the chest reshape and keeps its original OSP sliders (no new OSD);
- the output is still `Necoco Auto - <name>`, in the same output mod, on the same mesh path and in the same `Necoco Full Conversions` group / unified-body workflow.

### GUI

1. Set **Input source** to **`UBE 2.0 → Necoco (UniBoob binder)`** and click **① Scan UBE 2.0 outfits (UniBoob)**.
2. Filter and select chest-covering tops/dresses (test 1–2 first; shoes, gloves, accessories, open-front items and other non-chest pieces will fail with a reason).
3. Click **Convert selected**, or **Convert all (re-convert existing by default)** to convert every convertible item in the current filter. Items previously converted in normal UBE mode show as **Converted (standard)**; items already converted in UBE UniBoob mode show as **Converted (UniBoob)** and are re-converted, overwriting same-named projects; items that already have all Necoco sliders show as **Complete (pending binder)**.
4. Continue as usual: restart MO2 → BodySlide group `Necoco Full Conversions` → Batch Build → **Collect BodySlide results** here (or launch from MO2 and use Auto Build). Normal and UniBoob versions share the same project name and mesh path, so rebuild in BodySlide to see the new geometry.

### CLI

```powershell
.\python\python.exe -s -E necoco_full_tailor.py scan --source ube-uniboob --filter "Volleyball Shirt"
.\python\python.exe -s -E necoco_full_tailor.py convert --source ube-uniboob --filter "Volleyball Shirt" --limit 1
.\python\python.exe -s -E necoco_full_tailor.py convert --source ube-uniboob --filter "Volleyball Shirt" --redo
.\python\python.exe -s -E necoco_full_tailor.py --uniboob-ref "UBE 2.0 Uni_everything" convert --source ube-uniboob --filter "Volleyball Shirt" --limit 1
```

- `--source ube-uniboob` scans the same UBE outfits as `--source ube`. Every `convert` redoes already-converted items by default (including UBE UniBoob items; same-named projects are overwritten). Use `--no-redo` to skip already-converted items. Items already converted in normal UBE mode automatically switch and overwrite the same-named project. The `converted-normal` state appears in UniBoob scans for items converted in normal mode.
- `--uniboob-ref <ShapeData name>` / `uniboob_ref` works as in CBBE UniBoob mode. If the chosen reference does not push the chest forward enough, conversion fails with a clear error and asks for the default reference. In this install `UBE SE 2.0 Uni_All` has the same chest as the normal UBE body and cannot serve as the binder reference.
- Manifest records use `conversion_mode = uniboob`, `reference`, and `geometry` (reshaped shapes, vertices moved, max shift, chest score); `source = UBE -> Necoco (UniBoob)` and `mode = ube`. Normal UBE records now also carry `conversion_mode = normal` (old records default to normal).

### How it works / limits

- Only the **front chest** is reshaped; back, belly, head, legs and limbs are untouched. Loose capes or fronts farther than 5–8 units from the body are not pulled onto the chest.
- The displacement comes from the `UBE SE 2.0 Release Body/Feet/Hands` → `UBE 2.0 Uni_everything` chest correspondence. Topology, bone weights, UVs, normals, materials, partitions and HDT-SMP data are not changed (only vertex positions and bounding spheres).
- The character's naked body is not modified. Open/deep-V necklines still reveal the normal body; use it on chest-covering tops. To make the naked body itself a UniBoob body, install/use a UniBoob body separately.
- Only shapes that the OSP takes from this outfit are reshaped. External-reference shapes with an OSP `DataFolder` (usually `BaseShape`) stay untouched; helper shapes whose names start with `Virtual`, `Collision`, `IgnoreMe` or match `poN` are skipped.
- Items with no chest fabric, open fronts or chest fabric too far from the body fail cleanly with a reason and no half-written manifest record. Use the normal UBE source for shoes, gloves and accessories.
- UBE 2.0 and its Conversion references must be enabled. The UBE UniBoob geometry uses the installed normal UBE Release body parts and UBE conversion references; it does not need the CBBE 3BA reference file.
- This mode shares project names and mesh paths with the normal UBE mode; switching modes overwrites the project and requires a rebuild + collect.
- Not tested this round: a real BodySlide build of a UBE UniBoob project and in-game screenshots/feel. NIF/OSP/OSD/manifest structure, geometry metrics and regressions were tested.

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
.\python\python.exe -s -E necoco_full_tailor.py scan --source ube-uniboob --filter "Volleyball Shirt"
.\python\python.exe -s -E necoco_full_tailor.py convert --source ube-uniboob --filter "Volleyball Shirt" --limit 1
.\python\python.exe -s -E necoco_full_tailor.py convert --source ube-uniboob --filter "Volleyball Shirt" --redo
.\python\python.exe -s -E necoco_full_tailor.py scan --source uniboob --filter "Bodysuit"
.\python\python.exe -s -E necoco_full_tailor.py convert --source uniboob --filter "Bodysuit" --limit 1
.\python\python.exe -s -E necoco_full_tailor.py convert --source uniboob --filter "Bodysuit" --redo
.\python\python.exe -s -E necoco_full_tailor.py build --body-only
.\python\python.exe -s -E necoco_full_tailor.py collect
.\python\python.exe -s -E necoco_full_tailor.py enable
.\python\python.exe -s -E necoco_full_tailor.py restore
```

To run the CLI from MO2, use **`Necoco Tailor Full CLI.bat`** with the same arguments.

- `convert` – convert outfits, prepare unified body projects, and auto-enable output/disable conflicts when MO2 is closed. `--out-dir <absolute folder>` is test-only and never edits modlist.
- `build` – build the full group and collect; `--body-only` builds only the unified body; `--timeout N` sets the timeout.
- `--source cbbe|ube|uniboob|ube-uniboob` (`scan` / `convert`) – choose the input path. Default `cbbe` (CBBE/3BA → Necoco, full geometry conversion); `uniboob` uses the UBE 2.0 UniBoob reference (CBBE/3BA binder version); `ube` uses UBE 2.0 → Necoco kNN slider transfer; `ube-uniboob` performs the UBE 2.0 UniBoob chest reshape plus slider transfer. `scan --status` filters states such as `pending` / `converted` / `ube-only` / `partial` / `ready`; in both UniBoob sources items converted normally show as `converted-normal`, UniBoob-converted items as `converted`; `ready` UBE items remain convertible in `ube-uniboob` (chest reshape only).
- All `convert` sources now re-convert items already converted by this tool and overwrite their project files by default (equivalent to always passing `--redo`). `--redo` remains accepted for compatibility; use `--no-redo` to convert only items that are not converted yet. GUI **Convert all** includes already-converted items by default; tick **Only show pending** or use **Select pending only** to limit it to unconverted items; `ready` items in the plain UBE source are still skipped.
- `--workers N` (`convert`) – number of parallel conversion processes; if omitted, the `convert_workers` setting is used, and if that is also unset, 1 (sequential).
- `--uniboob-ref <ShapeData name>` (global) – override `uniboob_ref` for this run; affects both UniBoob modes.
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
| `uniboob_ref` | `UBE 2.0 Uni_everything` | UBE 2.0 UniBoob reference ShapeData folder shared by the CBBE/3BA and UBE 2.0 UniBoob modes; must be provided by enabled Conversion references |
| `unify_body` | `true` | generate/build/collect unified UBE Necoco naked body |
| `body_fallback_mod` | `UBE 2.0 1` | native UBE fallback source |
| `body_fallback_to_native` | `true` | allow fallback when body projects are not built |
| `body_group` | `Necoco Unified Body` | body-only group |
| `build_output_mods` | `["缓存文件-bodyslide"]` | BodySlide output mods scanned for collection (plus output mod and `overwrite`) |
| `disable_conflicting_body_mods` | `true` | disable conflicting body packs when moving output to top |
| `body_conflict_mods` | `["CoS-Body-Package-Necoco-001"]` | conflicting 3BA body packs to disable |
| `match_cutoff` | `6.0` | UBE 2.0 → Necoco transfer: shape vertices farther than this from the body receive no new slider (BodySlide units) |
| `knn_k` | `8` | number of nearest neighbours used by the UBE 2.0 → Necoco slider transfer; the UBE UniBoob chest field uses the same k |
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
- The normal UBE 2.0 → Necoco path transfers body-reference sliders only: it does not rebuild geometry, weights, anti-clip, SMP/heels fixes or Feet/Hand-specific references. Footwear, gloves and accessories need testing and may need a lower `match_cutoff` plus `--redo`.
- The UBE 2.0 UniBoob mode adds only a **front-chest** reshape on top of the normal UBE path (roughly z 80–107, |x|≤16, front side): it does not change the naked body, rebuild the whole garment, or change topology/UVs/normals/bone weights/materials/SMP. Shoes, gloves, open-front items or chest fabric too far from the body fail; in-game visuals and a real BodySlide build have not been tested.
- The UBE 2.0 scan only handles installed BodySlide SliderSets with `SourceFile`/`ShapeData`; outfits that exist only inside a BSA are not handled. UBE 2.0 Preview / SoS / TNG / collision / male add-ons are filtered out.
- The UBE 2.0 path is the same kNN transfer as standalone Necoco Tailor 0.1.0; do not keep two active output mods containing same-named UBE conversions. Disable the old `Necoco Tailor Output` when using this tool.
- CBBE/3BA UniBoob mode fits the clothing geometry to the UBE UniBoob reference; it does not change topology/UVs/materials and is not a substitute for manual Outfit Studio sculpting on extreme deep-V or armored chests. UniBoob + stage1 (outfits without an existing CBBE/3BA BodySlide project) was not tested this round. UBE 2.0 → UniBoob is implemented and tested in 0.5.0 (see above).
- `CoS-Body-Package-Necoco-001` is disabled by default to prevent its 3BA BodyPack from overriding the body; CoS body/profile features may need it re-enabled.
- The default full build rebuilds the entire group (~820 items) and may take a long time; use **Unified body only** / `build --body-only` when outfits were already built.
- Auto Build requires launching the tool from MO2's virtual file system. The real MO2 VFS + in-game visual result were not part of automated tests.

## Tested with 0.6.3

> Metric note: the cleavage dip is measured on the **front (+Y)** chest section as side-bust foremost Y minus centre-bust foremost Y. A positive value means the centre is recessed (a cleavage); smaller or negative values mean a binder bridge. **0.5.1 and earlier tests mistakenly treated -Y (the back) as the front, so historical numbers below such as 1.060 → 0.076 and 0.041 → -0.406 are kept only as history and use the wrong metric; the corrected results are in the 0.6.2 section.**

### 0.6.3 current tests: high-heel alignment for Dark Mage and Fairy Queen

- **All seven automated tests pass:** `test_body_hide.py`, `test_uniboob_path.py`, `test_ube_uniboob_path.py`, `test_ube_path.py`, `test_find_mo2_ini.py`, `test_convert_parallel.py` and the new `test_heel_fit.py`. Existing chest, lower-body, slider, path and parallel-conversion behaviour is unchanged.
- **Heel detection:** in an isolated output, `test_heel_fit.py` rejects the flat-foot control; `Caenarvon\Thraja\Thraja_heels` chooses **60%** (initial error **0.148**, generated `Feet` error **0.148**, `Feet` minimum **-4.915** versus about **-4.889** for the source 3BA feet); `Coco_Cloths\Fairy_Queen\shoes1` and `shoes2` both choose **100%** (error **0.353**, `Feet` minimum **-8.345**). None of the three projects contains a `HiHeelz_CBBE` slider any more.
- **No false positives on flat feet:** a flat-foot input reports no heel fit; in a scan of 37 shoe-like projects with a clean source `Feet` shape, continuous-height fitting finds half-heel projects missed by the old logic while the flat `Cinder Phantom - Shoes` stays flat.
- **Visual check:** offline top and side renders of the isolated ShapeData NIFs show the foot sitting inside the `Thraja_heels` heel with straps and heel wrap matching the original, and Fairy Queen in its raised heel pose. This is an offline mesh render, not a new in-game screenshot.
- **Limits:** the user's actual output mod was not rewritten and no real BodySlide build was run in this round; re-convert the outfits with 0.6.3, rebuild and collect before checking in game. The absolute error limit remains **1.5**, so a few extreme boots whose source feet differ more may still need individual review.

### 0.6.2 current tests: lifted binder centre, outer bust follows the body, body and lower body complete

- **All six automated tests pass:** `test_uniboob_path.py`, `test_ube_uniboob_path.py`, `test_ube_path.py`, `test_find_mo2_ini.py`, `test_body_hide.py` and `test_convert_parallel.py`. Default-redo was additionally checked by source inspection, a temporary GUI selection test and the parallel conversion test.
- **Body complete:** all 32,512 `BaseShape` vertices keep **max diff 0.000000** from ordinary conversion and move **0.000000** under the default sliders. Static hide counts on Cinder: normal **25309** / UniBoob **0** (UniBoob hides no body parts; feet and hands keep the ordinary rule). The old 3BA, 3BA_Vagina and 3BA_Anus shapes move 0.000.
- **Three runtime garment sliders default to 0 / 0 / 0 (ordinary fit):** `Necoco UniBoob` 0%→100% changes the Cinder front dip **0.973 → 0.176**; `Smooth 100%` gives **-0.513**; `Scale 0→100` keeps the whole-outfit X width at **51.12** while chest foremost Y goes **8.324 → 20.925**. `Scale` is a three-axis scale around (0, 0, 92); the widest part of the outfit is not at the chest band, so whole-outfit X width does not show chest widening.
- **Real preset garment dip:** `UBE_YOIL` normal **3.022** / UniBoob defaults 0/0/0 **1.696** / binder setting 100/60/10 **0.413** / UniBoob 100 only **1.101**; `Big` normal **2.590** / defaults **1.392** / 100/60/10 **-0.220** / UniBoob 100 only **0.365**. Body chest poke-through vertices at defaults: `UBE_YOIL` **49**, `Big` **0**; at 100/60/10: **89 / 1**. These are poke-through, not missing body.
- **Missing lower-body/body fix:** the ordinary hide check now compares against the complete 3BA body (including `3BA_Vagina` and `3BA_Anus`), with threshold 1.5. The Fairy Queen `clothtop1` regression test keeps `BaseShape` at 32,512 vertices with **0** hidden. Generated UBE body references/projects also merge vulva and anus triangles into `SBP_32_BODY` so standard armor slots do not hide them.
- **Parallel conversion:** `test_convert_parallel.py` ran normal and uniboob modes with 1 and 2 processes; outputs were byte-identical (11 files each).
- **Default forced redo:** every CLI `convert` source now behaves as `--redo`; `--no-redo` skips already-converted items. GUI **Convert all** and **Convert selected** also re-convert converted items; `ready` items in the plain UBE source are still skipped.
- **Limits:** no real BodySlide build or in-game screenshots were run this round; poke-through counts are approximate; old projects must be re-converted and rebuilt to receive the fixes.

#### 0.6.1 update (historical; its initial defaults and garment fit were replaced in 0.6.2)

- **The body is never modified by UniBoob.** In the CBBE test all 32,512 `BaseShape` vertices keep **max diff 0.000000** from normal and move **0.000000** under the default sliders. Static hidden-vertex counts are identical to normal mode (Cinder: normal 26926 / UniBoob 26926); there is no extra hiding or tucking.
- **Three runtime garment sliders:** `Necoco UniBoob` (default 100), `Necoco UniBoob Smooth` (default 60) and `Necoco UniBoob Scale` (default 0).
  - Cinder base dip with Smooth 0: UniBoob 0% **0.973**, 100% **0.176**; default Smooth 60% **-0.302**; Smooth 100% **-0.513**.
  - `Necoco UniBoob Scale` 0→100: garment chest foremost Y **8.825 → 21.163**; verified to scale the front chest garment only.
  - Under real presets the garment dip is **0.721** (`UBE_YOIL`) and **0.048** (`Big`), the same 5.2 binder garment as 0.6.0.
- **Candy Galaxy real test:** 0.6.0 hid 9481 BaseShape vertices; 0.6.1 keeps only the ordinary conversion's 1372 static zaps and no extra chest hiding. Under `UBE_YOIL` with default `Scale 0` the body chest is fully present (poke-through is allowed); setting `Necoco UniBoob Scale` to 100 visibly enlarges the chest garment to cover the body chest.
- All four tests pass: `test_uniboob_path.py` (now also asserts the third slider's default, garment-only targets and scaling effect, and that default sliders do not move BaseShape), `test_ube_uniboob_path.py`, `test_ube_path.py` and `test_find_mo2_ini.py`.

#### 0.6.0 (historical; extra hiding of covered BaseShape chest vertices was removed in 0.6.1)

- The generated project's `BaseShape` keeps all 32,512 vertices at **max diff 0.000000** from normal mode; BaseShape OSP external OSD references are identical to normal and contain no custom UniBoob body OSD.
- The generated Cinder Phantom UniBoob project contains `Necoco UniBoob` (default 100) and `Necoco UniBoob Smooth` (default 60), both writing only to garment local OSD entries.
- Cinder `Milltina_body`: with Smooth 0, the base front dip is **0.973 → 0.176** at UniBoob 0% / 100%; the default Smooth 60 gives **-0.302**, and Smooth 100% gives **-0.513**. With real presets: `UBE_YOIL` **0.721**, `Big` **0.048**. The 228 centre garment vertices move forward +1.109 on average; non-chest max shift 0.002.
- Real Noel `upper` with defaults `Necoco UniBoob 100 / Smooth 60` and `UBE Burger_Necoco`: the white binder is continuous across the chest; test presets changing UniBoob to 0 or Smooth to 100 change the garment geometry. BaseShape geometry/OSD stay unchanged; normal hides 1512 and UniBoob hides 8480 BaseShape vertices, with the extra hide only under the garment.
- `test_uniboob_path.py` verifies the two sliders' defaults, OSD targets, 0%/100% and smoothness effects, and unchanged BaseShape geometry/OSD references. `test_ube_uniboob_path.py`, `test_ube_path.py` and `test_find_mo2_ini.py` all pass.

#### 0.5.5 fix: unchanged body, 5.2 binder garment, smoother centre

- **Body unchanged:** all 32,512 `BaseShape` vertices in normal vs UniBoob test projects have max diff **0.000000**; the BaseShape OSP external OSD references are identical to normal and contain no custom UniBoob body OSD.
- **Garment back on the full 5.2 binder:** Cinder Phantom garment base dip **0.973 → 0.176**, the 228 centre vertices move forward +0.514 on average, non-chest max shift 0.002; `UBE_YOIL` **3.022 → 0.876**, `Big` **2.590 → 0.354** (0.5.4: 1.483 / 0.989). The 5.2 garment binder is retained and its centre is smoother.
- **No poke-through under large presets:** real Noel `upper` + `UBE Burger_Necoco`: normal hides 1512 `BaseShape` vertices, UniBoob hides **8480** (6968 extra, only in the garment-covered area). BaseShape geometry/OSD, exposed upper chest/neck/arms stay unchanged.
- Verified with the real 0.5.4 build, real `cloth_d.dds` texture and `UBE Burger_Necoco` preset: 0.5.4 had a crossed white-cloth seam at the centre; the 0.5.5 candidate is continuous across the chest, with no chest skin poking through and no 0.5.3 inward fold.
- `test_uniboob_path.py`, `test_ube_uniboob_path.py`, `test_ube_path.py` and `test_find_mo2_ini.py` all pass.

#### 0.5.4 fix: remove inward centre movement and eliminate crossed/folded cloth

- Confirmed on the user's real 0.5.3 built `upper_1.nif` with `UBE Burger_Necoco`: inward X convergence pressed the two garment panels together and produced a crossed/folded centre.
- 0.5.4 sets the garment-local X bridge to 0 and keeps only forward (Y) bridging; garment base geometry also uses no X compression. The same `UBE Burger_Necoco` preset now meets at the centre without crossing.
- Zap-correct metrics: Cinder Phantom garment `UBE_YOIL` 3.022 → **1.483**, `Big` 2.590 → **0.989**; the built-in `BaseShape` remains identical to normal mode (32,512 vertices, max diff 0.000, same OSD references).
- `test_uniboob_path.py`, `test_ube_uniboob_path.py`, `test_ube_path.py` and `test_find_mo2_ini.py` all pass.

#### 0.5.3 fix: body completely unchanged, only garment centre bridged (its X convergence was removed in 0.5.4)

- The 0.5.2 built-in `BaseShape` modifications are reverted. In generated `normal` vs `uniboob` projects, all 32,512 `BaseShape` vertices have **max diff 0.000**; the set of BaseShape OSP external OSD references is identical to normal (ordinary Necoco OSD, no custom UniBoob OSD).
- Garment base geometry only gets a gentle centre bridge (40% of the reference center, no compression): Cinder Phantom `Milltina_body` front dip 0.973 → 0.685; Noel `upperclothHiPoly` 0.11 → -0.25; non-chest vertices barely move.
- Garment-local OSD keeps the original body's normal chest-side growth and adds forward/inward bridging only at the centre. Cinder garment: `UBE_YOIL` **3.022 → 1.355**, `Big` **2.590 → 0.502**. Noel `upperclothHiPoly`: `UBE_YOIL` **2.94 → 1.22**, `Big` **1.77 → 0.07**. The built-in `BaseShape` has the same values as normal mode under both presets (original body).
- The preset simulator now deletes zapped vertices like BodySlide. Simulating the real 0.5.2 project + `UBE_YOIL` and comparing with the user's real built `upper_1.nif` gave identical shape vertex counts, garment max vertex error <0.0003 and BaseShape mean error 0.000.
- `test_uniboob_path.py`, `test_ube_uniboob_path.py`, `test_ube_path.py` and `test_find_mo2_ini.py` all pass. The CBBE test asserts the unchanged BaseShape, identical BaseShape OSD references, and the garment effect under real `UBE_YOIL` / `Big` presets.

### 0.5.2 fix (historical; its BaseShape changes were reverted in 0.5.3)

- Root cause: `ube_uniboob.chest_weight` used `1 - smoothstep(1,4,y)` to pick the chest, but the character's front is +Y. The blend therefore landed on the back (Y<1) and the front bust was not reshaped. In addition, garment slider data was still the ordinary Necoco data, so large-breast presets reopened the bust, and `BaseShape` was not updated to the binder target.
- Fix: `chest_weight` now selects +Y. The CBBE UniBoob reference field blends toward the binder target only on the front chest. CBBE UniBoob conversion also builds binder-preserving slider data for the garment and the built-in `BaseShape`: shared sliders map `UBE 2.0 Uni_everything`'s own OSD, Necoco-only chest sliders are frozen on the front chest, and non-chest areas keep the ordinary data. The built-in `BaseShape` is binder-shaped only on the front chest and references a custom `Necoco UniBoob Body <hash>.osd`. The UBE 2.0 UniBoob field received the same +Y direction fix.
- Cinder Phantom Bodysuit (isolated temporary output; real `UBE_YOIL` / `Big` preset XML applied per slider to the generated OSP/OSD using BodySlide's formula):
  - Base geometry: garment front dip **0.973 → 0.176**; front-centre 228 vertices move forward +0.518 on average; non-chest max shift 0.002. Built-in `BaseShape`: **0.897 → 0.089**, non-chest max shift <0.02, still 32,512 vertices.
  - `UBE_YOIL`: garment **3.022 → 1.367**, `BaseShape` **2.987 → 1.182** (the binder reference itself gives about 1.23).
  - `Big`: garment **2.590 → 0.657**, `BaseShape` **2.397 → 0.544** (the binder reference itself gives about 0.50).
- All 9 Noel parts re-converted in an isolated temporary output with 0.5.2: **9 succeeded, 0 failed, about 47 s**; `upper`, `upper slutty01` and `upper slutty02` retain the 32,512-vertex `BaseShape` and old hidden `3BA` bodies. For `upper`, `upperclothHiPoly`'s front dip under `UBE_YOIL` goes **2.94 → 0.49** and under `Big` **1.77 → -0.32**; `BaseShape` uses the same binder field.
- UBE 2.0 input: Volleyball Shirt `8_shirt` front-centre mean shift +0.420, side +0.064; z≈95 front dip **0.071 → -0.968**; far-from-chest max shift 0.001. NIF invariants, geometry-only `ready` project and the clean failure for non-chest items all pass.
- Automated: `test_uniboob_path.py` (new real `UBE_YOIL`/`Big` preset simulation and old-record-pending assertions), `test_ube_uniboob_path.py`, `test_ube_path.py` and `test_find_mo2_ini.py` all pass.
- **What you need to do:** re-convert UniBoob projects made with 0.5.1 or earlier (GUI shows them as pending/standard-converted; CLI can use `--redo`), then Batch Build and collect again. The isolated 0.5.2 Noel tests pass; a real BodySlide build and in-game screenshots were not automatically verified in this round.

### 0.5.1 fix (historical; its front-chest/BaseShape values used the wrong Y axis and are superseded by 0.5.2)

- Root cause 1 (body/back completely wrong): the CBBE source preparation preferred the game's current built mesh. If an outfit had already been converted and built before (a generated project's `BaseShape` with a `!UBE` texture), converting it again used that old converted mesh as the CBBE source and fitted it a second time, deforming the body. Reproducing with the bad `hololive Shirogane Noel - upper` build showed a `BaseShape` with only 31,048 vertices and abnormal bounds; converting from the clean CBBE `ShapeData` source produced the normal 32,512-vertex Necoco `BaseShape` plus the hidden old `3BA` body.
- Fix 1: CBBE UniBoob conversions (`full_bridge`) force all converted bases to use the clean CBBE/3BA BodySlide `ShapeData` source; normal CBBE conversions force the clean source for bases already recorded in the manifest. `tailor_core.prepare_sources` additionally detects whether the winning game mesh is already a UBE/Necoco conversion (a UBE-textured `BaseShape`) and falls back to the clean source; `_projects_map` ignores generated projects whose names/folders start with `Necoco Auto -` or `Necoco Unified Body`. Retesting with the actually contaminated Noel upper generated 8 shapes (`3BA`, `3BA_Vagina`, `3BA_Anus` and the 32,512-vertex `BaseShape`) instead of the bad 31,048-vertex `BaseShape`.
- All 9 Noel parts re-converted successfully into a temporary output with 0.5.1; `upper`, `upper slutty01` and `upper slutty02` regained the 32,512-vertex `BaseShape` with y[-12.4, 8.2] and their old hidden `3BA` bodies.
- Root cause 2 (back/body dragged): the CBBE UniBoob mode used to fit the whole outfit to the full-body `UBE 2.0 Uni_everything` reference, moving the back and belly away from the normal Necoco target.
- Fix 2: the CBBE UniBoob field now blends the normal Necoco target toward the UniBoob target only in the **front chest**; everywhere else stays on the normal Necoco fit. Clean-source comparison (Noel upper): `BaseShape` and old hidden `3BA` body unchanged; shoulder armor, breastplate and top back regions moved by about 0 (before the fix `upperclothHiPoly`'s back moved outward by 0.175 on average and up to 1.106); only front-chest fabric moves forward.
- Regression: the Cinder Phantom Bodysuit CBBE UniBoob test still passes: bust centre (92 vertices) moves forward 0.394 on average, cleavage dip 1.060 -> 0.076; maximum non-chest shift drops to 0.001, old `3BA` / `3BA_Vagina` / `3BA_Anus` shapes move 0.000. A new self-ingestion test (using our own converted output as a simulated built game mesh and checking that the clean CBBE source is chosen) passes.
- Automated tests: `tests/test_uniboob_path.py` (including the new source-guard and front-chest-only assertions), `tests/test_ube_path.py`, `tests/test_ube_uniboob_path.py` and `tests/test_find_mo2_ini.py` all pass.
- **Outfits converted/built with 0.5.0 that show a broken body must be re-converted with 0.5.1 and rebuilt**: for example `convert --source uniboob --filter "Shirogane Noel" --redo` (or select the converted Noel items in the GUI and click **Convert selected**), then rebuild in BodySlide with `-Zeroed Sliders-` or your normal build workflow and collect.

### 0.5.0 UBE 2.0 UniBoob binder

- New fourth source `UBE 2.0 → Necoco (UniBoob binder)` (CLI `--source ube-uniboob`). Isolated reference field: normal UBE Release body parts + `3BA to UBE 2.0` fit mean 0.0127; `UBE 2.0 Uni_everything` fit mean 0.0895; weighted chest mean shift 0.1367; bust centre (|x|<3, z 88–102) moves forward by 0.339 on average.
- Real sample in isolated temporary output (real output/modlist untouched): `[UBE] [Caenarvon] Cosplay Sportdays Volleyball Shirt` (204 source sliders, 67 missing Necoco sliders). Normal UBE conversion wrote `UBE -> Necoco` with the source NIF hash unchanged; a subsequent UniBoob conversion without `--redo` upgraded the same `Necoco Auto - …` project: +67 sliders, 123 OSD entries, about 1.9 s; source OSP/NIF/OSD hashes all unchanged.
- Geometry (`8_shirt`, 2,296 vertices): 544 vertices moved by more than 0.05; max shift 0.807; bust centre (79 vertices) mean forward shift **0.320**, side chest 0.087; the z≈95 cleavage dip went from **0.041** to **-0.406** (from slightly recessed to a forward binder bridge); far-from-chest vertices moved at most 0.031 (<0.05). The external `BaseShape` reference was untouched.
- NIF invariants: triangles, UVs, normals, bone names, bone weights and texture references are identical between source and output; byte length is unchanged (only positions and bounding spheres are patched). All 204 original OSP sliders and their Data references are preserved; added sliders reference the new OSD, which parses correctly.
- Ready item (`Candy_Galaxy_dress - upper`, 270 sliders, 0 missing): geometry-only conversion moved 1,842 vertices across 2 shapes (max shift 0.669) with `added_sliders=0`, `osd_entries=0`, `new_osd=None`; original slider list unchanged.
- Non-chest items (M Charm shoes/nails) fail cleanly with a reason and write no manifest record. Normal `--source ube` regression passes (M Charm UBE +67 sliders, etc.).
- CLI end-to-end (isolated output): `--source ube-uniboob --filter "Volleyball Shirt" --limit 1` -> 1 succeeded, 0 failed; manifest `conversion_mode=uniboob`, `geometry.moved_vertices=544`. `scan --source ube-uniboob` shows normal-converted items as `converted-normal`. GUI four-source labels/mapping smoke test passes.
- Automated tests: new `tests/test_ube_uniboob_path.py` passes; `tests/test_ube_path.py`, `tests/test_uniboob_path.py` and `tests/test_find_mo2_ini.py` regressions pass.
- Not tested: real BodySlide build of a UBE UniBoob project, in-game screenshots/feel, or replacing the naked body itself with a UniBoob body.

### 0.4.0 UniBoob reference mode

- Isolated reference-field build: default `UBE 2.0 Uni_everything` reference+slider → target surface mean 0.0895, p99 0.7801 (threshold mean ≤ 0.5 passes). Against the normal Necoco target, the bust centre (|x|<2.5, z 88–102) moves forward by 0.397 on average (T3 bust centre 0.362), confirming the cross-chest bridge in the target surface.
- Real outfit conversion in isolated temporary outputs (the real output mod was not modified): clean CBBE/3BA BodySlide source for `Cinder Phantom\Bodysuit`, normal vs UniBoob mode. Project `Necoco Auto - Cinder Phantom - Bodysuit` was generated in both; the added Necoco `BaseShape` (32,512 vertices) is identical between the modes.
- Garment shape `Milltina_body` (8,735 vertices): bust-centre 92 vertices move forward by 0.395 on average; the z≈95 cleavage dip (front Y at centre minus front Y at the sides) drops from **1.060** (normal) to **0.076** (UniBoob), i.e. from a clear recessed cleavage to an almost flat binder front. Non-bust regions change much less. These are NIF geometry measurements, not in-game screenshots.
- `convert_bases` plumbing/manifest: `made=1`, no failures; record `conversion_mode=uniboob`, `reference=UBE 2.0 Uni_everything`, `source=CBBE/3BA -> Necoco (UniBoob)`, output path `meshes\Cinder Phantom` / `Bodysuit`, OSP exists; source mod untouched.
- New `tests/test_uniboob_path.py` passes; existing `tests/test_find_mo2_ini.py` and `tests/test_ube_path.py` still pass (UBE path: 1982 items scanned, M Charm UBE converted with +67 sliders, etc.). CLI `scan --source uniboob --filter "Cinder Phantom"` recognizes 9 Cinder items; `--help` lists the three sources.
- Not tested: real BodySlide build output of a UniBoob project, in-game screenshots/feel, UniBoob + stage1 outfits. (Direct UBE 2.0 → UniBoob is implemented and tested in 0.5.0; see the previous section.)

### 0.3.0 UBE 2.0 outfit conversion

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
- The UBE 2.0 UniBoob chest reshape is implemented in this project's `ube_uniboob.py` (GPLv3) and reuses UBE Tailor's `nif_patch.py` to patch Skyrim SE NIF vertex positions and bounding spheres in place, leaving every other block byte-identical.
- UBE 2.0, CBBE 3BA, Necoco Body, BodySlide and clothing mods belong to their respective authors.
