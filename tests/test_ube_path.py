# -*- coding: utf-8 -*-
"""Tests for the UBE 2.0 -> Necoco slider-transfer path.

Run from the tool folder:
    python -s -E tests\\test_ube_path.py
"""
import hashlib
import shutil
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
import nt_core as nt
import ube_bridge as ub

TMP = HERE / "_ube_test_tmp"


def _item(**kw):
    data = dict(
        key="k1",
        mod="Some Mod",
        osp_path=r"C:\fake\Test.osp",
        set_name="Test Dress",
        folder="Test Folder",
        source_file="Test.nif",
        output_path=r"meshes\Test",
        output_file="dress",
    )
    data.update(kw)
    return nt.OutfitItem(**data)


def test_exclusion_filter():
    cfg = {"skip_hair": True}
    good = [
        _item(set_name="M Charm UBE"),
        _item(set_name="[Doomsday] Top [UBE]"),
        _item(set_name="UBE 2.0 TES Arena Bikini"),
        _item(set_name="UBE Dawnguard - Body - Dawnguard 1"),
        _item(set_name="[COCO]Mage boots", output_path=r"meshes\!UBE\clothes\mg", output_file="boots"),
        _item(set_name="UBE BD - Feets - Archmage", output_path=r"meshes\!UBE\clothes\archmage\f", output_file="archmagebootsf"),
        _item(set_name="Chair Cosplay"),
        _item(set_name="Clash Dress"),
    ]
    for it in good:
        reason = ub.exclude_reason(it, cfg)
        assert reason == "", (it.set_name, reason)

    bad = [
        _item(set_name="UBE SE 2.0 Release Preview", mod="UBE 2.0", output_path=r"Meshes\!UBE\preview", output_file="preview"),
        _item(set_name="UBE SE 2.0 Release SoS Addon", mod="UBE 2.0 U.0.7 fix",
              output_path=r"Meshes\!UBE\SOS_Addon", output_file="ube_penis"),
        _item(set_name="UBE SE 2.0 Release Preview (Penis)", mod="UBE 2.0",
              output_path=r"Meshes\!UBE\male_preview", output_file="male_preview"),
        _item(set_name="UBE SE 2.0 Release SMP Object for 3BA configs - Player", mod="UBE 2.0",
              output_path=r"meshes\!UBE\armor\Mu3B", output_file="3BBBCollisionArmorP"),
        _item(set_name="SOS_Addon Outfit"),
        _item(set_name="3BBBCollisionArmorP"),
        _item(set_name="Some Outfit", output_path=r"meshes\!UBE\male_preview", output_file="ube_penis"),
        _item(set_name="Male Outfit"),
        _item(set_name="Hair Addon"),
        _item(set_name="Test Dress", output_path=r"Meshes\Actors\Character\Character Assets", output_file="FemaleBody"),
        _item(set_name="Test Dress", output_path=r"Meshes\!UBE\Body", output_file="femalebody_tangent"),
        _item(set_name="Test Dress", output_path=r"meshes\!UBE\feet", output_file="femalebody"),
        _item(set_name="Necoco Auto - Test Dress"),
        _item(set_name="Necoco Unified Body - UBE", output_path=r"Meshes\!UBE\Body", output_file="femalebody_tangent"),
    ]
    for it in bad:
        reason = ub.exclude_reason(it, cfg)
        assert reason, it.set_name

    # Generated projects inside the configured output mod are never re-scanned.
    out_dir = TMP / "out"
    inside = _item(osp_path=str(out_dir / "CalienteTools/BodySlide/SliderSets/X.osp"))
    assert ub.exclude_reason(inside, cfg, out_dir) == "in_output_mod"
    print("exclusion filter: ok")


def test_pending_logic():
    pending = _item(key="a", set_name="A")
    done = _item(key="b", set_name="B")
    ready = _item(key="c", set_name="C")
    ready.status = "ready"
    old = _item(key="d", set_name="D")
    mf = {"items": {
        "b": {"source": "UBE -> Necoco", "new_set": "Necoco Auto - B"},
        "d": {"source": "CBBE/3BA -> Necoco", "set_name": "Old", "superseded_by_unified_body": True},
    }}
    got = ub.pending_for_conversion([pending, done, ready, old], mf)
    assert [x.key for x in got] == ["a", "d"]
    got_redo = ub.pending_for_conversion([pending, done, ready], mf, redo=True)
    assert [x.key for x in got_redo] == ["a", "b"]
    print("pending logic: ok")


def test_path_safety():
    root = TMP / "safe_root"
    p = nt._safe_child_path(root, "Folder/Sub", "DataFolder")
    assert str(p).lower().startswith(str(root.resolve()).lower())
    for bad in ("../escape", r"..\escape", r"C:\Windows\Temp", r"\\server\share\x", ""):
        try:
            nt._safe_child_path(root, bad, "DataFolder")
            raise AssertionError("unsafe path accepted: " + repr(bad))
        except ValueError:
            pass
    print("path safety: ok")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def real_environment(cfg):
    mods_dir = Path(cfg.get("mods_dir", ""))
    return mods_dir.is_dir() and Path(cfg.get("mo2_dir", "")).is_dir()


def test_fingerprint_compatibility(cfg):
    mods = nt.active_mods(cfg)
    osp = nt.find_body_project(cfg, mods)
    root = ET.parse(osp).getroot()
    base = root.find("SliderSet")
    folder = (base.findtext("DataFolder") or "").strip()
    shape_dir = osp.parent.parent / "ShapeData" / folder
    fp = nt._unified_body_source_fingerprint(osp, shape_dir)
    mf = nt.load_manifest(nt.output_mod_dir(cfg))
    stored = (mf.get("body_unify") or {}).get("fingerprint")
    if stored:
        assert fp == stored, "unified body fingerprint changed; existing built body would be reset"
        print("unified body fingerprint compatibility: ok")
    else:
        print("unified body fingerprint compatibility: skipped (no real manifest body_unify)")


def test_real_scan_and_convert(cfg):
    if not real_environment(cfg):
        print("real scan/convert: skipped (MO2 environment not found)")
        return
    items, manifest = ub.scan(cfg)
    assert len(items) > 0, "no UBE items found"
    for it in items:
        assert ub.exclude_reason(it, cfg, nt.output_mod_dir(cfg)) == ""
        low = ((it.output_path or "") + "\\" + (it.output_file or "")).lower()
        assert "femalebody_tangent" not in low and not low.endswith("femalebody")
    print("real UBE scan:", len(items), "items")

    candidates = ["M Charm UBE", "UBE 2.0 TES Arena Bikini", "[Doomsday] Top [UBE]"]
    chosen = None
    for name in candidates:
        chosen = next((x for x in items if x.set_name == name and x.status != "converted"), None)
        if chosen:
            break
    if chosen is None:
        print("real convert: skipped (none of the known sample outfits are installed)")
        return
    shutil.rmtree(TMP, ignore_errors=True)
    out_dir = TMP / "out"
    cfg2 = dict(cfg)
    cfg2["output_mod"] = str(out_dir)
    mods = nt.active_mods(cfg2)
    shape_index = nt.build_shape_index(cfg2, mods)
    src_nif = nt.item_source_nif(chosen, shape_index)
    assert src_nif is not None and src_nif.is_file(), "source NIF not found"
    src_osp_hash = sha(Path(chosen.osp_path))
    src_nif_hash = sha(src_nif)

    orig_root = ET.parse(chosen.osp_path).getroot()
    orig_set = next(s for s in orig_root.findall("SliderSet") if (s.get("name") or "").strip() == chosen.set_name)
    orig_names = [sl.get("name", "") for sl in orig_set.findall("Slider")]
    target_names = set(nt.BodyRef(nt.find_body_project(cfg2, mods)).names)

    made, failed = ub.convert_items(cfg2, [chosen])
    assert made == 1 and not failed, (made, failed)
    mf = nt.load_manifest(out_dir)
    rec = mf["items"][chosen.key]
    assert rec.get("source") == "UBE -> Necoco"
    assert rec["new_set"] == nt.NEW_PREFIX + chosen.set_name
    assert rec.get("set_name") == rec["new_set"] and rec.get("osp") == rec["new_osp"]
    added = rec["added_names"]
    assert len(added) == rec["added_sliders"] > 0
    assert rec["osd_entries"] > 0
    assert all(n in target_names for n in added)
    assert not (set(added) & set(orig_names))
    assert sha(Path(chosen.osp_path)) == src_osp_hash, "source OSP was modified"

    osp_out = out_dir / rec["new_osp"]
    root = ET.parse(osp_out).getroot()
    s = root.find("SliderSet")
    assert s is not None and s.get("name") == rec["new_set"]
    new_names = [sl.get("name", "") for sl in s.findall("Slider")]
    assert len(new_names) == len(set(new_names))
    assert len(new_names) == len(orig_names) + len(added)
    assert set(added).issubset(new_names)
    osd_name = Path(rec["new_osd"]).name
    added_sliders = [sl for sl in s.findall("Slider") if sl.get("name") in set(added)]
    assert added_sliders and all(
        (d.text or "").startswith(osd_name + "\\") for sl in added_sliders for d in sl.findall("Data"))
    osd_out = out_dir / rec["new_osd"]
    assert osd_out.is_file() and osd_out.stat().st_size > 0
    maxv = max(int(s["verts"]) for s in rec["shapes"])
    parsed = nt.read_osd(osd_out, maxv)
    assert parsed, "OSD could not be parsed"
    nif_out = out_dir / rec["new_nif"]
    assert nif_out.is_file() and sha(nif_out) == src_nif_hash
    print("real convert:", chosen.set_name, "->", rec["new_set"],
          f"(+{len(added)} sliders, {rec['osd_entries']} OSD entries, {rec['seconds']} s)")

    # Same output mod + unified body pipeline as CBBE conversions.
    prep = nt.ensure_unified_body_project(cfg2, mods)
    assert prep.get("ok") and prep.get("prepared"), prep
    mf = nt.load_manifest(out_dir)
    rec = mf["items"][chosen.key]
    assert not rec.get("superseded_by_unified_body"), "UBE record wrongly superseded"
    bu = mf["body_unify"]
    assert bu["status"] == "prepared"
    group_file = out_dir / "CalienteTools/BodySlide/SliderGroups" / (nt.safe_name(cfg2["group"]) + ".xml")
    gr = ET.parse(group_file).getroot()
    g = next(x for x in gr.findall("Group") if x.get("name") == cfg2["group"])
    members = [m.get("name") for m in g.findall("Member")]
    assert rec["new_set"] in members
    assert "Necoco Unified Body - UBE" in members and "Necoco Unified Body - Standard" in members
    body_group = out_dir / "CalienteTools/BodySlide/SliderGroups" / (nt.safe_name(cfg2.get("body_group", "Necoco Unified Body")) + ".xml")
    br = ET.parse(body_group).getroot()
    bg = br.find("Group")
    body_members = [m.get("name") for m in bg.findall("Member")]
    assert set(body_members) == {"Necoco Unified Body - UBE", "Necoco Unified Body - Standard"} and len(body_members) == 2
    print("unified body + group integration: ok")


def main():
    if TMP.exists():
        shutil.rmtree(TMP, ignore_errors=True)
    test_exclusion_filter()
    test_pending_logic()
    test_path_safety()
    cfg = nt.ensure_config(nt.load_config())
    if real_environment(cfg):
        test_fingerprint_compatibility(cfg)
        try:
            test_real_scan_and_convert(cfg)
        finally:
            shutil.rmtree(TMP, ignore_errors=True)
    else:
        print("real tests skipped (no configured MO2 environment)")
    print("all UBE path tests passed")


if __name__ == "__main__":
    main()
