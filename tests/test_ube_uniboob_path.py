# -*- coding: utf-8 -*-
"""Tests for the UBE 2.0 -> Necoco UniBoob (束胸) chest-reshape mode.

Run from the tool folder:
    python -s -E tests\\test_ube_uniboob_path.py

All real conversions use a fresh subprocess with an isolated UBE_TAILOR_HOME and
isolated output directory; the user's real output mod and modlist are untouched.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
TMP = HERE / "_ube_uniboob_test_tmp"

SOURCE_MOD = "[UBE] Cosplay Pack"
SET_NAME = "[UBE] [Caenarvon] Cosplay Sportdays Volleyball Shirt"
SOURCE_FOLDER = SET_NAME
SOURCE_FILE = SET_NAME + ".nif"
UNIBOOB_REF = "UBE 2.0 Uni_everything"
READY_SUFFIX = " - upper"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def worker_main(work: Path):
    import numpy as np
    import nt_core as nt
    import full_bridge as fb
    import ube_bridge as ub
    import necoco_full_tailor as cli

    home = work / "home"
    out = work / "out"
    home.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    fb.HOME = home
    fb._IMPORTED = False
    cfg = nt.ensure_config(nt.load_config())
    cfg2 = dict(cfg)
    cfg2["output_mod"] = str(out)
    cfg2["unify_body"] = False
    mods = nt.active_mods(cfg2)
    shape_index = nt.build_shape_index(cfg2, mods)

    def find_shirt(items):
        return next((x for x in items if x.set_name == SET_NAME), None)

    items, manifest = ub.scan(cfg2, field_mode="normal")
    shirt = find_shirt(items)
    if shirt is None:
        raise SystemExit("test UBE outfit not installed: " + SET_NAME)
    src_nif = nt.item_source_nif(shirt, shape_index)
    src_osp = Path(shirt.osp_path)
    if src_nif is None or not src_nif.is_file():
        raise SystemExit("source NIF for test outfit not found")
    src_folder = src_nif.parent
    src_root0 = ET.parse(src_osp).getroot()
    src_set0 = next(s for s in src_root0.findall("SliderSet") if (s.get("name") or "").strip() == SET_NAME)
    source_slider_names = [sl.get("name", "") for sl in src_set0.findall("Slider")]
    source_hashes = {
        "osp": sha256_file(src_osp),
        "nif": sha256_file(src_nif),
        "osd": {p.name: sha256_file(p) for p in sorted(src_folder.glob("*.osd"))},
    }

    # --- 1) normal UBE slider transfer (the existing path) -----------------
    made_n, failed_n = ub.convert_items(cfg2, [shirt], field_mode="normal")
    mf_n = nt.load_manifest(out)
    rec_n = mf_n["items"][shirt.key]
    normal_nif = out / rec_n["new_nif"]
    normal_nif_hash = sha256_file(normal_nif)

    # --- 2) after normal conversion, UniBoob source sees it as pending ----
    items2, full2 = ub.scan(cfg2, field_mode="uniboob")
    shirt2 = find_shirt(items2)
    state_after_normal = {
        "scan_status": shirt2.status,
        "cli_state": cli.ube_state_label(shirt2, full2, "uniboob"),
        "pending": any(x.key == shirt2.key for x in ub.pending_for_conversion(items2, full2, field_mode="uniboob")),
    }
    assert state_after_normal == {"scan_status": shirt2.status, "cli_state": "converted-normal", "pending": True}, state_after_normal

    # Without --redo: a normal record is upgraded automatically, same project name.
    made_u, failed_u = ub.convert_items(cfg2, [shirt2], field_mode="uniboob", redo=False)
    mf_u = nt.load_manifest(out)
    rec_u = mf_u["items"][shirt.key]
    uni_nif = out / rec_u["new_nif"]

    # --- 3) after UniBoob, both sources see it as converted ----------------
    items3, full3 = ub.scan(cfg2, field_mode="uniboob")
    shirt3 = find_shirt(items3)
    state_after_uni = {
        "scan_status": shirt3.status,
        "cli_state": cli.ube_state_label(shirt3, full3, "uniboob"),
        "pending": any(x.key == shirt3.key for x in ub.pending_for_conversion(items3, full3, field_mode="uniboob")),
        "pending_redo": any(x.key == shirt3.key for x in ub.pending_for_conversion(items3, full3, redo=True, field_mode="uniboob")),
    }
    assert state_after_uni == {"scan_status": "converted", "cli_state": "converted",
                               "pending": False, "pending_redo": True}, state_after_uni

    # --- 4) an item that already has all Necoco sliders (status ready) -----
    ready = next((x for x in items if x.status == "ready" and x.set_name.endswith(READY_SUFFIX)), None)
    rec_ready = None
    failed_ready = None
    ready_src_nif = None
    ready_src_osp = None
    if ready is not None:
        ready_src_nif = str(nt.item_source_nif(ready, shape_index))
        ready_src_osp = str(ready.osp_path)
        ready_pending = any(x.key == ready.key for x in ub.pending_for_conversion(items, manifest, field_mode="uniboob"))
        assert ready_pending, "a ready item must be pending for chest reshape in the UniBoob source"
        made_r, failed_r = ub.convert_items(cfg2, [ready], field_mode="uniboob")
        assert made_r == 1 and not failed_r, (made_r, failed_r)
        failed_ready = failed_r
        rec_ready = nt.load_manifest(out)["items"][ready.key]

    # --- 5) a non-chest item must fail cleanly and write no record ---------
    bad = next((x for x in items if x.set_name in ("M Charm Heels UBE", "M Charm Nail UBE")), None)
    bad_failed = None
    bad_key = bad.key if bad is not None else None
    if bad is not None:
        made_b, failed_b = ub.convert_items(cfg2, [bad], field_mode="uniboob")
        bad_failed = {"made": made_b, "failed": failed_b,
                      "in_manifest": bad.key in (nt.load_manifest(out).get("items") or {})}
        assert made_b == 0 and failed_b and not bad_failed["in_manifest"], bad_failed

    # Source files must not change.
    after_hashes = {
        "osp": sha256_file(src_osp),
        "nif": sha256_file(src_nif),
        "osd": {p.name: sha256_file(p) for p in sorted(src_folder.glob("*.osd"))},
    }
    assert after_hashes == source_hashes, "source UBE outfit files were modified"

    result = {
        "source_hashes": source_hashes,
        "normal": {"made": made_n, "failed": failed_n, "record": rec_n, "nif_hash": normal_nif_hash},
        "after_normal": state_after_normal,
        "uniboob": {"made": made_u, "failed": failed_u, "record": rec_u,
                    "nif": str(uni_nif), "nif_hash": sha256_file(uni_nif), "osp": str(out / rec_u["new_osp"]),
                    "osd": str(out / rec_u["new_osd"]) if rec_u.get("new_osd") else None},
        "after_uni": state_after_uni,
        "ready": {"record": rec_ready, "failed": failed_ready, "source_nif": ready_src_nif,
                  "source_osp": ready_src_osp, "source_set": ready.set_name if ready is not None else None,
                  "osp": str(out / rec_ready["new_osp"]) if rec_ready else None,
                  "nif": str(out / rec_ready["new_nif"]) if rec_ready else None},
        "bad": {"key": bad_key, "result": bad_failed},
        "source_nif": str(src_nif), "source_osp": str(src_osp),
        "source_folder": str(src_folder),
        "source_slider_names": source_slider_names,
    }
    (work / "ube_uniboob_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")


def test_pure_helpers():
    import numpy as np
    import nt_core as nt
    import full_bridge as fb
    import ube_bridge as ub
    import ube_uniboob as uu
    import necoco_full_tailor as cli
    import necoco_full_gui as gui

    assert nt.VERSION == "0.6.3"
    assert nt.DEFAULT_CONFIG.get("uniboob_ref") == UNIBOOB_REF

    # chest weight: full at the bust, zero well away from it; back and lower/upper body untouched
    # +Y is the character's front.  The bust is full weight; back, lower body,
    # upper body and the far flanks stay untouched.
    pts = np.array([[0.0, 6.0, 95.0], [0.0, 6.0, 60.0], [0.0, 6.0, 112.0],
                    [0.0, -6.0, 95.0], [25.0, 0.0, 95.0], [13.0, 6.0, 95.0], [0.0, 2.5, 95.0]])
    w = uu.chest_weight(pts)
    assert w[0] > 0.999, w
    assert all(abs(w[i]) < 1e-6 for i in (1, 2, 3, 4)), w
    assert 0.0 < w[5] < 1.0 and 0.0 < w[6] < 1.0, w

    # _displace: near the body it follows the field, far from it the gate suppresses extrapolation
    field_pts = np.array([[0.0, 0.0, 0.0], [0.5, 0.0, 0.0], [0.0, 0.5, 0.0], [0.0, 0.0, 0.5]])
    field = {"points": field_pts, "weighted": np.tile(np.array([0.0, -1.0, 0.0]), (4, 1))}
    near, _ = uu._displace(np.array([[0.1, -0.5, 0.1]]), field, k=4)
    far, _ = uu._displace(np.array([[50.0, -50.0, 50.0]]), field, k=4)
    assert near[0, 1] < -0.9 and float(np.linalg.norm(far)) < 1e-9, (near, far)

    # pending / conversion-mode helpers
    def item(key, status="ube-only"):
        return nt.OutfitItem(key=key, mod="M", osp_path="x.osp", set_name=key, folder="F", source_file="x.nif",
                             output_path="meshes\\x", output_file="x", status=status)

    a, b, c, d = item("a"), item("b"), item("c", "ready"), item("d")
    mf = {"items": {
        "a": {"source": "UBE -> Necoco", "new_set": "Necoco Auto - a"},
        "b": {"source": "UBE -> Necoco (UniBoob)", "conversion_mode": "uniboob", "reference": UNIBOOB_REF,
              "uniboob_version": nt.UNIBOOB_VERSION},
        "d": {"source": "UBE -> Necoco", "new_set": "Necoco Auto - d", "superseded_by_unified_body": True},
    }}
    normal = ub.pending_for_conversion([a, b, c, d], mf, field_mode="normal")
    assert [x.key for x in normal] == ["d"], [x.key for x in normal]
    uni = ub.pending_for_conversion([a, b, c, d], mf, field_mode="uniboob")
    assert [x.key for x in uni] == ["a", "c", "d"], [x.key for x in uni]
    uni_redo = ub.pending_for_conversion([a, b, c, d], mf, redo=True, field_mode="uniboob")
    assert [x.key for x in uni_redo] == ["a", "b", "c", "d"], [x.key for x in uni_redo]

    marked_n = [item("a"), item("b"), item("d")]
    ub._mark_converted(marked_n, mf, field_mode="normal")
    assert [x.status for x in marked_n] == ["converted", "converted", "ube-only"]
    marked_u = [item("a"), item("b"), item("d")]
    ub._mark_converted(marked_u, mf, field_mode="uniboob")
    assert [x.status for x in marked_u] == ["ube-only", "converted", "ube-only"]

    assert cli.ube_state_label(a, mf, "uniboob") == "converted-normal"
    assert cli.ube_state_label(b, mf, "uniboob") == "converted"
    assert cli.ube_state_label(a, mf, "normal") == "converted"
    assert fb.item_mode(mf["items"]["a"]) == "normal" and fb.item_mode(mf["items"]["b"]) == "uniboob"
    old_mf = {"items": {**mf["items"], "b": {"source": "UBE -> Necoco (UniBoob)", "conversion_mode": "uniboob"}}}
    assert fb.item_mode(old_mf["items"]["b"]) == "normal"
    assert "b" in [x.key for x in ub.pending_for_conversion([a, b, c, d], old_mf, field_mode="uniboob")]

    # GUI source labels / mode-aware state (no Tk needed)
    app = gui.App.__new__(gui.App)
    app.lang = "en"
    app.source = "ube_uniboob"
    app._t = lambda zh, en: en
    labels = app._source_labels()
    assert len(labels) == 4 and "UBE 2.0" in labels[3] and "UniBoob" in labels[3]
    assert app._source_from_label(labels[3]) == "ube_uniboob"
    assert app._source_from_label(labels[1]) == "ube"
    app.manifest = mf["items"]
    ready_item = SimpleNamespace(key="c", status="ready")
    normal_item = SimpleNamespace(key="a", status="ube-only")
    assert app._is_converted(normal_item) is False and app._is_pending(normal_item) is True
    assert app._is_converted(ready_item) is False and app._is_pending(ready_item) is True
    assert app._ube_status_text(normal_item) == "Converted (standard)"
    assert app._ube_status_text(ready_item) == "Complete (pending binder)"
    uni_item = SimpleNamespace(key="b", status="ube-only")
    assert app._is_converted(uni_item) is True and app._is_pending(uni_item) is False
    assert app._ube_status_text(uni_item) == "Converted (UniBoob)"
    app.source = "ube"
    assert app._is_pending(ready_item) is False
    assert app._is_converted(normal_item) is True
    print("UBE UniBoob pure helpers / modes: ok")


def _slider_sig(sl):
    return (tuple(sorted(sl.attrib.items())),
            tuple((d.tag, tuple(sorted(d.attrib.items())), d.text) for d in sl.findall("Data")))


def dip(verts):
    import numpy as np
    m = (np.abs(verts[:, 2] - 95.0) < 1.2)
    c = m & (np.abs(verts[:, 0]) < 1.5)
    s = m & (np.abs(verts[:, 0]) > 3.5) & (np.abs(verts[:, 0]) < 7.5)
    assert c.any() and s.any(), "no chest vertices in test slice"
    return float(verts[s, 1].max() - verts[c, 1].max())


def run_real_tests():
    import numpy as np
    import nt_core as nt
    cfg = nt.ensure_config(nt.load_config())
    mods_dir = Path(cfg.get("mods_dir") or (Path(cfg.get("mo2_dir", "")) / "mods"))
    src = mods_dir / SOURCE_MOD / "CalienteTools" / "BodySlide" / "ShapeData" / SOURCE_FOLDER / SOURCE_FILE
    if not src.is_file() or not Path(cfg.get("mo2_dir", "")).is_dir():
        print("real UBE UniBoob tests skipped (test outfit / MO2 environment not found)")
        return
    if TMP.exists():
        shutil.rmtree(TMP, ignore_errors=True)
    TMP.mkdir(parents=True, exist_ok=True)
    try:
        res = subprocess.run(
            [sys.executable, "-s", "-E", str(Path(__file__).resolve()), "--worker", str(TMP)],
            cwd=str(HERE), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900,
        )
        if res.returncode != 0:
            raise AssertionError(f"worker failed ({res.returncode}):\n{res.stdout[-3000:]}\n{res.stderr[-5000:]}")
        data = json.loads((TMP / "ube_uniboob_result.json").read_text(encoding="utf-8"))

        # normal UBE mode stays byte-for-byte geometry copy + manifest normal
        pn = data["normal"]
        assert pn["made"] == 1 and not pn["failed"], pn
        rn = pn["record"]
        assert rn["source"] == "UBE -> Necoco" and rn["conversion_mode"] == "normal", rn
        assert rn["mode"] == "ube" and rn["added_sliders"] > 0 and rn["osd_entries"] > 0
        assert pn["nif_hash"] == data["source_hashes"]["nif"], "normal mode must copy the source NIF unchanged"
        assert data["after_normal"]["cli_state"] == "converted-normal" and data["after_normal"]["pending"] is True

        # UBE UniBoob conversion upgraded the normal record without --redo
        pu = data["uniboob"]
        assert pu["made"] == 1 and not pu["failed"], pu
        rec = pu["record"]
        assert rec["source"] == "UBE -> Necoco (UniBoob)" and rec["conversion_mode"] == "uniboob"
        assert rec["reference"] == UNIBOOB_REF and rec["mode"] == "ube"
        assert rec.get("uniboob_version") == nt.UNIBOOB_VERSION
        assert rec["new_set"] == rn["new_set"] and rec["osp"] == rec["new_osp"]
        assert rec["new_osp"] == rn["new_osp"]  # same project name, in-place upgrade
        assert rec["added_sliders"] > 0 and rec["added_sliders"] == len(rec["added_names"])
        assert rec["added_names"] and not (set(rec["added_names"]) & set(data["source_slider_names"]))
        geom = rec.get("geometry") or {}
        assert geom.get("reference") == UNIBOOB_REF and geom.get("moved_vertices", 0) > 0
        assert any(x.get("name") == "8_shirt" and x.get("moved", 0) > 0 for x in geom.get("shapes") or [])
        assert any(x.get("name") == "8_shirt" for x in rec["shapes"])
        assert data["after_uni"]["pending"] is False and data["after_uni"]["pending_redo"] is True

        # source files never changed
        src_nif = Path(data["source_nif"])
        src_osp = Path(data["source_osp"])
        assert sha256_file(src_nif) == data["source_hashes"]["nif"]
        assert sha256_file(src_osp) == data["source_hashes"]["osp"]
        for p in sorted(src_nif.parent.glob("*.osd")):
            assert sha256_file(p) == data["source_hashes"]["osd"][p.name], p.name

        # geometry: chest moves forward, cleavage/“dip” flattens, rest does not move
        V0 = nt.nif_shape_verts(src_nif)
        out_nif = Path(pu["nif"])
        V1 = nt.nif_shape_verts(out_nif)
        assert list(V0) == list(V1)
        assert out_nif.stat().st_size == src_nif.stat().st_size, "NIF patcher should keep the original byte length"
        A, B = V0["8_shirt"], V1["8_shirt"]
        assert A.shape == B.shape
        d = B - A
        center = (np.abs(A[:, 0]) < 2.5) & (A[:, 2] > 88) & (A[:, 2] < 102) & (A[:, 1] > 1)
        side = (np.abs(A[:, 0]) > 3.5) & (np.abs(A[:, 0]) < 7.5) & (A[:, 2] > 88) & (A[:, 2] < 102) & (A[:, 1] > 1)
        assert center.sum() >= 50 and side.any()
        center_dy = float(d[center, 1].mean())
        side_dy = float(d[side, 1].mean())
        far = (A[:, 2] < 78) | (A[:, 2] > 108) | (np.abs(A[:, 0]) > 17) | (A[:, 1] < 1)
        far_max = float(np.linalg.norm(d[far], axis=1).max())
        dn, du = dip(A), dip(B)
        print(f"Volleyball Shirt: chest centre mean dy={center_dy:.3f}, side dy={side_dy:.3f}, "
              f"cleavage dip {dn:.3f} -> {du:.3f}, far max={far_max:.3f}")
        assert center_dy > 0.12, f"chest did not move forward enough: {center_dy:.3f}"
        assert abs(side_dy) < 0.18, f"side chest moved too much: {side_dy:.3f}"
        assert du < dn - 0.25 and du < -0.25, f"binder effect too weak: {dn:.3f} -> {du:.3f}"
        assert far_max < 0.06, f"non-chest geometry moved unexpectedly: {far_max:.3f}"
        for name in V0:
            if name == "8_shirt":
                continue
            assert V0[name].shape == V1[name].shape
            if name == "BaseShape":
                assert float(np.abs(V1[name] - V0[name]).max()) < 1e-6, "external BaseShape must stay untouched"

        # NIF invariants: skinning, UVs, normals, materials, topology untouched
        nt._load_nif_backend()
        NifFile = nt._NIF_CLASS
        a = NifFile(str(src_nif)); b = NifFile(str(out_nif))
        sa = {s.name: s for s in a.shapes}; sb = {s.name: s for s in b.shapes}
        assert list(sa) == list(sb)
        for name, x in sa.items():
            y = sb[name]
            assert list(x.tris) == list(y.tris) and list(x.uvs) == list(y.uvs)
            assert list(x.normals) == list(y.normals), f"normals changed in {name}"
            assert list(x.bone_names) == list(y.bone_names)
            assert x.bone_weights == y.bone_weights, f"weights changed in {name}"
            assert dict(x.textures) == dict(y.textures), f"textures changed in {name}"
        a.close(); b.close()
        assert data["source_nif"] and out_nif.is_file()

        # OSP: every original slider preserved, new sliders point at the new OSD
        src_root = ET.parse(src_osp).getroot()
        out_root = ET.parse(Path(pu["osp"])).getroot()
        src_set = next(s for s in src_root.findall("SliderSet") if (s.get("name") or "").strip() == SET_NAME)
        out_sets = [s for s in out_root.findall("SliderSet") if s.get("name") == rec["new_set"]]
        assert len(out_sets) == 1
        out_set = out_sets[0]
        out_names = [sl.get("name", "") for sl in out_set.findall("Slider")]
        assert len(out_names) == len(set(out_names)), "duplicate slider names in output OSP"
        src_sl = {sl.get("name", ""): sl for sl in src_set.findall("Slider")}
        out_sl = {sl.get("name", ""): sl for sl in out_set.findall("Slider")}
        assert set(src_sl) <= set(out_sl)
        for nm, sl in src_sl.items():
            assert _slider_sig(sl) == _slider_sig(out_sl[nm]), f"original slider changed: {nm}"
        added = set(rec["added_names"])
        assert len(out_sl) == len(src_sl) + len(added)
        osd_name = Path(rec["new_osd"]).name
        new_sl = [out_sl[n] for n in added]
        assert new_sl and all((d.text or "").startswith(osd_name + "\\") for sl in new_sl for d in sl.findall("Data"))
        osd_path = Path(pu["osd"])
        assert osd_path.is_file() and osd_path.stat().st_size > 0
        parsed = nt.read_osd(osd_path, max(int(x["verts"]) for x in rec["shapes"]))
        assert parsed, "new OSD could not be parsed"
        for sl in new_sl:
            for d in sl.findall("Data"):
                entry = (d.text or "").split("\\", 1)[-1]
                assert entry in parsed, f"OSD entry missing: {entry}"
        print("UBE UniBoob geometry / OSP / OSD / NIF invariants: ok")

        # ready item: geometry-only conversion, no missing sliders, no new OSD
        ready = data["ready"]
        if ready["record"]:
            rr = ready["record"]
            assert rr["added_sliders"] == 0 and rr["osd_entries"] == 0 and rr["new_osd"] is None, rr
            assert rr["conversion_mode"] == "uniboob" and rr["added_names"] == []
            assert (rr.get("geometry") or {}).get("moved_vertices", 0) > 0
            assert Path(ready["osp"]).is_file() and Path(ready["nif"]).is_file()
            rsrc_root = ET.parse(ready["source_osp"]).getroot()
            rout_root = ET.parse(ready["osp"]).getroot()
            rs = next(x for x in rsrc_root.findall("SliderSet") if x.get("name") == ready["source_set"])
            ro = next(x for x in rout_root.findall("SliderSet") if x.get("name") == rr["new_set"])
            assert len(rs.findall("Slider")) == len(ro.findall("Slider")) == rr["original_sliders"], "ready OSP slider count changed"
            assert _slider_names(rs) == _slider_names(ro)
            print("ready item geometry-only conversion: ok")
        else:
            print("ready item test skipped (known ready sample not installed)")

        bad = data["bad"]
        if bad["result"]:
            assert bad["result"]["made"] == 0 and bad["result"]["failed"] and not bad["result"]["in_manifest"], bad
            print("non-chest item fails cleanly: ok")
        print("real UBE UniBoob tests: ok")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)


def _slider_names(set_el):
    return [sl.get("name", "") for sl in set_el.findall("Slider")]


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        worker_main(Path(sys.argv[2]))
        return
    test_pure_helpers()
    try:
        run_real_tests()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print("all UBE UniBoob path tests passed")


if __name__ == "__main__":
    main()
