# -*- coding: utf-8 -*-
"""Regression test: normal conversions must not hide the UBE body's genital ('etc') area.

The 3BA body ships its vulva/anus as separate '3BA_Vagina' / '3BA_Anus' shapes that plug holes in
the main 3BA body.  The body hide check used to look only at the main body, so the UBE body's own
genitals were zapped and vanished in game under outfits that leave that area visible.

Run from the tool folder:
    python -s -E tests\\test_body_hide.py
"""
import json
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
TMP = HERE / "_body_hide_test_tmp"

BASE = r"coco_cloths\fairy_queen\clothtop1"
SRC_NAME = "CBBE SE - [COCO] FQ Cloth Top 01 [3BA].nif"


def find_source(cfg):
    mods = Path(cfg.get("mods_dir") or (Path(cfg["mo2_dir"]) / "mods"))
    for dirpath, _dirs, files in os.walk(mods):
        if "ShapeData" in dirpath and SRC_NAME in files and "Fairy Queen" in dirpath and "Snow" not in dirpath:
            return Path(dirpath) / SRC_NAME
    return None


def worker_main(work: Path):
    import numpy as np
    import nt_core as nt
    import full_bridge as fb
    cfg = nt.ensure_config(nt.load_config())
    src = find_source(cfg)
    if src is None:
        (work / "hide_result.json").write_text(json.dumps({"skipped": "source not found"}))
        return
    fb.HOME = work / "home"
    fb._IMPORTED = False
    cfg2 = dict(cfg)
    cfg2["output_mod"] = str(work / "out")
    cfg2["unify_body"] = False
    fb.configure(cfg2)
    tc = fb.tc
    tc.prepare_sources = lambda bases, log=None: {b: (str(src) if b == BASE else None) for b in bases}
    tc.HAS_CBBE[BASE] = True
    tc.SINGLE[BASE] = False
    st = src.stat()
    tc.SOURCE_SIGS[BASE] = [str(src), int(st.st_mtime), st.st_size]
    made, failed, _mapping = fb.convert_bases(cfg2, [BASE], {BASE.lower(): {"cbbe": "mod"}}, field_mode="normal")
    result = {"made": made, "failed": [list(f) for f in failed]}
    if made:
        osp = work / "out" / "CalienteTools" / "BodySlide" / "SliderSets" / (made[0] + ".osp")
        ss = ET.parse(osp).getroot().find("SliderSet")
        nif = work / "out" / "CalienteTools" / "BodySlide" / "ShapeData" / ss.findtext("DataFolder") / ss.findtext("SourceFile")
        verts = nt.nif_shape_verts(nif)
        loc = nt.read_osd(nif.with_suffix(".osd"), max(len(v) for v in verts.values()))
        hidden = 0
        for k, d in loc.items():
            if k.startswith("BaseShape") and k.endswith("UBEAuto_HideBody"):
                hidden = int((np.abs(d).max(1) > 1e-6).sum())
        result["base_verts"] = len(verts.get("BaseShape", []))
        result["base_hidden"] = hidden
        result["has_etc"] = "3BA_Vagina" in verts and "3BA_Anus" in verts
    (work / "hide_result.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")


def run_real_test():
    import nt_core as nt
    cfg = nt.ensure_config(nt.load_config())
    if find_source(cfg) is None or not Path(cfg.get("mo2_dir", "")).is_dir():
        print("body hide test skipped (Fairy Queen source / MO2 environment not found)")
        return
    if TMP.exists():
        shutil.rmtree(TMP, ignore_errors=True)
    TMP.mkdir(parents=True, exist_ok=True)
    try:
        res = subprocess.run(
            [sys.executable, "-s", "-E", str(Path(__file__).resolve()), "--worker", str(TMP)],
            cwd=str(HERE), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800,
        )
        if res.returncode != 0:
            raise AssertionError(f"worker failed ({res.returncode}):\n{res.stdout[-2000:]}\n{res.stderr[-4000:]}")
        r = json.loads((TMP / "hide_result.json").read_text(encoding="utf-8"))
        if r.get("skipped"):
            print("body hide test skipped:", r["skipped"])
            return
        assert not r["failed"], r
        assert r["base_verts"] > 30000, r
        print(f"Fairy Queen clothtop1: BaseShape {r['base_verts']} verts, hidden {r['base_hidden']}")
        assert r["base_hidden"] == 0, f"UBE body vertices were hidden again: {r}"
    finally:
        shutil.rmtree(TMP, ignore_errors=True)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        worker_main(Path(sys.argv[2]))
        return
    run_real_test()
    print("all body hide tests passed")


if __name__ == "__main__":
    main()
