# Credits and third-party parts

**Necoco Tailor Full 0.3.0** — CBBE/CBBE 3BA / UBE 2.0 → UBE Necoco outfit converter,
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

The overwhelming majority of the conversion code (CBBE/3BA conform field, UBE part addition,
bone weights, anti-clip, heels, SMP safety net, zaps, scanning) is Unchanged UBE Tailor work.
All of it is licensed GPLv3; this tool is distributed under the same license.

## UBE 2.0 → Necoco path (previous Necoco Tailor 0.1.0 code)

The optional input source `UBE 2.0 → Necoco` uses the kNN slider-transfer implementation from
this project's earlier standalone **Necoco Tailor 0.1.0** (same project/author, GPLv3). It keeps
the original UBE outfit sliders and adds only the missing target-body sliders; it does not run
the UBE Tailor geometry conform or the other engine steps. The OSD format and the kNN idea were
inspired by UBE Tailor (Desertravel, GPLv3), as described in that tool's documentation. The
code now lives in `nt_core.py` (scan/transfer) and `ube_bridge.py` (integration/filtering).

## Included third-party parts

| Part | Author | License | Where |
|---|---|---|---|
| PyNifly 30.2.0 (`pynifly\io_scene_nifly`) | BadDogSkyrim | GPL-3.0 | https://github.com/BadDogSkyrim/PyNifly |
| nifly (in PyNifly's NiflyDLL) | ousnius | GPL-3.0 | https://github.com/ousnius/nifly |
| Python 3.12 (`python\`) | Python Software Foundation | PSF License (`python\LICENSE.txt`) | https://www.python.org |
| numpy | NumPy Developers | BSD-3-Clause | https://numpy.org |
| scipy | SciPy Developers | BSD-3-Clause | https://scipy.org |

## Needed, NOT included

- **UBE 2.0** and its optional **Conversion references** ("3BA to UBE 2.0") — https://www.nexusmods.com/skyrimspecialedition/mods/92989
- **CBBE 3BA (3BBB)** — https://www.nexusmods.com/skyrimspecialedition/mods/30174
- **Necoco Body for UBE 2.0 — Standalone Repack (Regular UBE Outfits..., 1.1.1)**
- **BodySlide and Outfit Studio** — https://www.nexusmods.com/skyrimspecialedition/mods/201
- optional **RaceMenu**, **OBody NG** — for in-game body presets.
- Clothing mods are read only and remain the property of their authors.

Thanks to Desertravel and all the authors of UBE 2.0, CBBE 3BA, Necoco and BodySlide.
