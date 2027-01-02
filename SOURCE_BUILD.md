# Building / running from source

This archive contains the source code of Necoco Tailor Full 0.6.3 (plain Python),
without the bundled Python runtime or PyNifly binaries. It supports CBBE/3BA outfits
(adapted UBE Tailor engine), the CBBE/3BA UniBoob (binder) reference mode and UBE 2.0
outfits (kNN slider transfer, optionally with the UniBoob chest reshape).

To run from this source tree:

1. Use Python 3.12 (64-bit) with `numpy`, `scipy` and `tkinter`.
   `python -m pip install numpy scipy`
2. Download PyNifly 30.2.0 from https://github.com/BadDogSkyrim/PyNifly/releases
   and put its `io_scene_nifly` folder in a folder named `pynifly` next to these files
   (so `pynifly/io_scene_nifly/...` exists), exactly as in the full package.
3. Run `python -s -E necoco_full_gui.py` (or `necoco_full_tailor.py` for CLI).
   Use the GUI **Language / 语言** selector (or CLI `--lang en` / `--lang zh`)
   to switch interface/output language; settings persist in `settings.json`.
   Use the GUI **Input source** selector (or CLI `--source ube`) for UBE 2.0 outfits,
   `--source uniboob` for the CBBE/3BA UniBoob mode, and `--source ube-uniboob` for the
   UBE 2.0 UniBoob mode. Both UniBoob modes default to reference `UBE 2.0 Uni_everything`.

The full player package also bundles an unmodified Python 3.12 runtime and PyNifly;
see CREDITS.md for all third-party components and their source links.
`ubecore/` is the adapted UBE Tailor 0.11.2-beta engine (GPLv3); its upstream is
https://github.com/Desertravel/UBE-Tailor and the modifications are described in CREDITS.md.
