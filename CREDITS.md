# Credits and third-party parts

**Necoco Tailor Full 0.6.3** — CBBE/CBBE 3BA / UniBoob / UBE 2.0 (normal or UniBoob) → UBE Necoco outfit converter,
with automatic unified UBE Necoco naked body.  
GNU General Public License v3 or later (`LICENSE`).

## UBE Tailor (adapted engine)

**UBE Tailor** — Copyright (C) 2026 Desertravel — GNU GPL v3 or later.  
https://github.com/Desertravel/UBE-Tailor

The folder `ubecore\` is a copy of the female UBE Tailor source (version 0.11.2-beta, from
`Ultimate UBE Conversion Tool 0.3.5-beta\female`) modified for this tool:

- target parts changed to **Necoco Body / Feet / Hands** (`env.UBE_PARTS` set at runtime to
  `UBE SE 2.0 - Necoco Body`, `UBE SE 2.0 - Necoco Feet`, `UBE SE 2.0 - Necoco Hand`);
- the slider reference is the **effective 269-slider Necoco body** (4 `Necoco Match … Auto`
  residuals instead of the old Match sliders);
- generated projects are named `Necoco Auto - …`, grouped under `Necoco Full Conversions` and
  write to the **original mesh paths** (`meshes\<original dir>`) instead of `meshes\!UBE\…`,
  so no plugin/ARMA repoint is required;
- the spawn worker pool is replaced by a sequential in-process worker so conversion also works
  in restricted environments;
- body reference data files for Auto sliders are carried via the shape's `osd_files` map.
- optional UniBoob geometry mode uses the installed UBE 2.0 `UBE 2.0 Uni_everything` conversion
  reference as a separate field target while keeping the Necoco slider/weight/anti-clip pass;
  the reference loader also accepts reference NIF/OSD pairs that live under `RefTemplates`.
- 0.6.3 high-heel footwear fit: the full-height `HiHeelz_CBBE` foot is tried first, then partial
  heel heights (20%–95% in 5% steps) are fitted to the source 3BA feet when the full heel does
  not fit. This keeps UBE feet and partially heeled shoes aligned (Dark Mage `Thraja_heels`,
  Fairy Queen `shoes1`/`shoes2`).

The overwhelming majority of the conversion code (CBBE/3BA conform field, UBE part addition,
bone weights, anti-clip, SMP safety net, zaps, scanning) is adapted UBE Tailor work; the 0.6.3
partial-heel fit builds on its original full-height heel detection.
All of it is licensed GPLv3; this tool is distributed under the same license.

## UBE 2.0 → Necoco path (previous Necoco Tailor 0.1.0 code)

The optional input source `UBE 2.0 → Necoco` uses the kNN slider-transfer implementation from
this project's earlier standalone **Necoco Tailor 0.1.0** (same project/author, GPLv3). It keeps
the original UBE outfit sliders and adds only the missing target-body sliders; it does not run
the UBE Tailor geometry conform or the other engine steps. The OSD format and the kNN idea were
inspired by UBE Tailor (Desertravel, GPLv3), as described in that tool's documentation. The
code now lives in `nt_core.py` (scan/transfer) and `ube_bridge.py` (integration/filtering).

The optional `UBE 2.0 → Necoco (UniBoob)` mode (0.5.0) is implemented in this project's
`ube_uniboob.py` (GPLv3). It uses UBE 2.0's `3BA to UBE 2.0` conversion reference to parameterise
the normal `UBE SE 2.0 Release Body + Feet + Hands` against the UniBoob reference (default
`UBE 2.0 Uni_everything`), builds a front-chest displacement field and patches outfit vertex
positions and bounding spheres in place with the adapted engine's `nif_patch.py` (GPLv3);
skin weights, UVs, normals, materials, partitions and HDT/SMP data stay unchanged.

The CBBE/3BA UniBoob mode (0.6.2) uses the 5.2 `UBE 2.0 Uni_everything` binder target as the
garment's binder base (`Necoco UniBoob` = 100), while outer-bust slider growth follows the
original body and the front centre is lifted by the outer-bust growth to keep the binder
centre flat. The built-in `BaseShape`, its geometry and its ordinary `UBE SE 2.0 - Necoco
Body.osd` slider data stay unchanged; UniBoob never hides, retracts or reshapes the body.
Ordinary conversion's static body-hide check covers the complete 3BA body (including
`3BA_Vagina` and `3BA_Anus`), and generated/body-reference UBE shapes merge the vulva and
anus triangles into SBP_32_BODY so standard outfit slots do not hide them.

Generated CBBE/3BA UniBoob projects add three garment-only local-OSD BodySlide sliders:
`Necoco UniBoob` (0–100, default 0; 100 = the full 5.2 binder), `Necoco UniBoob Smooth`
(0–100, default 0; forward-only Y centre smoothing, no X convergence) and `Necoco UniBoob
Scale` (0–100, default 0; scales the chest garment around (0, 0, 92), for manual coverage).
All three default to the ordinary fit; BodySlide's `small`/`big` (multi-weight) and `default`
(single-weight) slider attributes carry the defaults. All `convert` sources and the GUI
"Convert all" button redo already-converted items by default (`--redo` is retained for
compatibility; `--no-redo` skips already-converted items). Older UniBoob manifest records
(`uniboob_version < 8`) are treated as pending.
`full_bridge.py` additionally forces CBBE UniBoob conversions (and normal re-conversions of
manifest-recorded bases) to use the clean CBBE/3BA BodySlide `ShapeData` source. The adapted
`tailor_core.py` detects previously built UBE/Necoco conversion meshes (UBE-textured
`BaseShape`) and also falls back to the original `ShapeData` source instead of converting the
already converted mesh a second time.

## Included third-party parts

| Part | Author | License | Where |
|---|---|---|---|
| PyNifly 30.2.0 (`pynifly\io_scene_nifly`) | BadDogSkyrim | GPL-3.0 | https://github.com/BadDogSkyrim/PyNifly |
| nifly (in PyNifly's NiflyDLL) | ousnius | GPL-3.0 | https://github.com/ousnius/nifly |
| Python 3.12 (`python\`) | Python Software Foundation | PSF License (`python\LICENSE.txt`) | https://www.python.org |
| numpy | NumPy Developers | BSD-3-Clause | https://numpy.org |
| scipy | SciPy Developers | BSD-3-Clause | https://scipy.org |

## Needed, NOT included

- **UBE 2.0** and its optional **Conversion references** ("3BA to UBE 2.0", and "UBE 2.0 Uni_everything" for UniBoob mode) — https://www.nexusmods.com/skyrimspecialedition/mods/92989
- **CBBE 3BA (3BBB)** — https://www.nexusmods.com/skyrimspecialedition/mods/30174
- **Necoco Body for UBE 2.0 — Standalone Repack (Regular UBE Outfits..., 1.1.1)**
- **BodySlide and Outfit Studio** — https://www.nexusmods.com/skyrimspecialedition/mods/201
- optional **RaceMenu**, **OBody NG** — for in-game body presets.
- Clothing mods are read only and remain the property of their authors.

Thanks to Desertravel and all the authors of UBE 2.0, CBBE 3BA, Necoco and BodySlide.
