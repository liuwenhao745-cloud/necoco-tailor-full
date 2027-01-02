# -*- coding: utf-8 -*-
"""Regression tests for high-heel footwear conversion.

Run from the tool folder:
    python -s -E tests\\test_heel_fit.py

Checks the heel-height fit on the two reported outfits in an isolated output mod:
Caenarvon - Thraja - Thraja_heels (partial heel, 60%) and Coco_Cloths - Fairy_Queen
shoes1/shoes2 (full heel).  The user's real output is never modified.
"""
import shutil
import sys
from pathlib import Path

import numpy as np

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parents[1]
for entry in (str(HERE), str(HERE / "ubecore")):
    if entry not in sys.path:
        sys.path.insert(0, entry)
TMP = HERE / "_heel_fit_test_tmp"

DM_REL = Path("服装103-Dark Mage of Plegia - hdt SMP (CBBE 3BA) v1") / "CalienteTools" / "BodySlide" / "ShapeData" / "[Caenarvon] Plegian Dark Mage Highheels" / "[Caenarvon] Plegian Dark Mage Highheels.nif"
FQ_REL = Path("衣服模组[COCO] Fairy Queen") / "CalienteTools" / "BodySlide" / "ShapeData" / "CBBE SE - [COCO] Fairy Queen" / "CBBE SE - [COCO] FQ Shoes 01 [3BA].nif"


def configure_isolated():
    import nt_core as nt
    import full_bridge as fb

    if TMP.exists():
        shutil.rmtree(TMP)
    (TMP / "home").mkdir(parents=True)
    (TMP / "out").mkdir(parents=True)
    fb.HOME = TMP / "home"
    fb._IMPORTED = False
    cfg = nt.ensure_config(nt.load_config())
    cfg2 = dict(cfg)
    cfg2["output_mod"] = str(TMP / "out")
    cfg2["unify_body"] = False
    fb.configure(cfg2)
    fb.env.WORK = str(TMP / "work")
    Path(fb.env.WORK).mkdir(parents=True, exist_ok=True)
    return fb, nt, cfg2


def read_shape(path, name):
    from nifly_env import NifFile

    nf = NifFile(str(path))
    for s in nf.shapes:
        if s.name == name:
            return np.asarray(s.verts, dtype=np.float64)
    raise AssertionError(f"{name} not found in {path}")


def main():
    import full_bridge as fb
    from nifly_env import NifFile, knn

    fb, nt, cfg2 = configure_isolated()
    mods_dir = Path(cfg2.get("mods_dir") or (Path(cfg2["mo2_dir"]) / "mods"))
    dm_src = mods_dir / DM_REL
    fq_src = mods_dir / FQ_REL

    ref = fb.ube_field.load_cache()
    fb.ube_field.set_cache_override(ref)
    fb.tc._init(False)
    refs = fb.tc._G["refs"]
    feet = next(r for r in refs if r.key == "feet")
    heel_delta = feet.osd["FeetHiHeelz_CBBE"]
    mp = fb.mp

    # A flat foot is never turned into a heel just because a partial-height fit is now tried.
    vh, h, err = mp.fit_heel_pose(feet.verts, heel_delta, feet.verts.copy())
    assert vh is None and h == 0.0 and err is None, (h, err)
    print("PASS flat foot rejected")

    checks = []
    if dm_src.is_file():
        checks.append((r"Caenarvon\Thraja\Thraja_heels", dm_src, "3_heels", "partial"))
    else:
        print("SKIP Dark Mage sources not installed:", dm_src)
    if fq_src.is_file():
        checks.append((r"Coco_Cloths\Fairy_Queen\shoes1", fq_src, "shoes_1", "full"))
        checks.append((r"Coco_Cloths\Fairy_Queen\shoes2", fq_src, "shoes_2", "full"))
    else:
        print("SKIP Fairy Queen sources not installed:", fq_src)
    if not checks:
        return

    for base, src, shoe_shape, kind in checks:
        orig_feet = read_shape(src, "Feet")
        vh, h, err = mp.fit_heel_pose(feet.verts, heel_delta, orig_feet)
        assert vh is not None and err is not None, "heel pose was not detected"
        assert err < 0.5, err
        if kind == "partial":
            assert abs(h - 0.60) < 0.051, h
        else:
            assert h >= 0.90, h
        set_name = mp.make_project(base, str(src), ref, refs, fb.tc._G["resolver"],
                                   log=lambda _s: None, slots=None, single=False)
        osp = Path(mp.BS) / "SliderSets" / (set_name + ".osp")
        xml = osp.read_text(encoding="utf-8")
        assert '<Slider name="HiHeelz_CBBE"' not in xml, "heel pose was not baked into the project"
        gen_dir = Path(mp.BS) / "ShapeData" / mp.safe(set_name)
        gen_nif = gen_dir / (mp.safe(base.split("\\")[-1]) + ".nif")
        nf = NifFile(str(gen_nif))
        names = {s.name for s in nf.shapes}
        assert "Feet" in names and shoe_shape in names and "Feet_old3BA" in names, names
        gen_feet = read_shape(gen_nif, "Feet")
        zmin = float(gen_feet[:, 2].min())
        if kind == "partial":
            assert -5.2 < zmin < -4.2, zmin
        else:
            assert -9.0 < zmin < -7.8, zmin
        fit = float(knn(gen_feet, orig_feet)[0][:, 0].mean())
        assert fit < 0.5, fit
        print(f"PASS {base}: heel={round(h * 100)}% initial_fit={err:.3f} gen_fit={fit:.3f} feet_zmin={zmin:.3f}")
    print("all heel fit tests passed")


if __name__ == "__main__":
    try:
        main()
    finally:
        if TMP.exists():
            shutil.rmtree(TMP, ignore_errors=True)
