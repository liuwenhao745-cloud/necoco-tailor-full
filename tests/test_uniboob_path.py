# -*- coding: utf-8 -*-
"""Tests for the CBBE/3BA -> Necoco UniBoob (束胸) reference mode.

Run from the tool folder:
    python -s -E tests\\test_uniboob_path.py

Real-environment checks run in fresh subprocesses with an isolated UBE_TAILOR_HOME and
an isolated output directory, so the user's real Necoco Tailor output is never touched.
"""
import json
import shutil
import subprocess
import sys
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
TMP = HERE / "_uniboob_test_tmp"

SOURCE_MOD = "[SSE] Cinder Phantom"
SOURCE_REL = Path("CalienteTools") / "BodySlide" / "ShapeData" / "[Cinder Phantom]" / "[Cinder Phantom] Bodysuit.nif"
BASE = r"Cinder Phantom\Bodysuit"
UNIBOOB_REF = "UBE 2.0 Uni_everything"


def front_dip(verts, z=95.0):
    """Cleavage dip on the front (+Y): side bust minus centre bust."""
    import numpy as np
    m = np.abs(verts[:, 2] - z) < 1.2
    c = m & (np.abs(verts[:, 0]) < 1.5)
    s = m & (np.abs(verts[:, 0]) > 3.5) & (np.abs(verts[:, 0]) < 8.5)
    assert c.any() and s.any(), "no chest vertices in test slice"
    return float(verts[s, 1].max() - verts[c, 1].max())


def _dip_or_nan(verts):
    try:
        return front_dip(verts)
    except AssertionError:
        return float("nan")


def configure_mode_output(work: Path, mode: str):
    """Point full_bridge at a worker's generated output so external body OSD rows resolve."""
    import full_bridge as fb
    import nt_core as nt
    cfg = nt.ensure_config(nt.load_config())
    fb.HOME = work / ("home_" + mode)
    fb._IMPORTED = False
    cfg2 = dict(cfg)
    cfg2["output_mod"] = str(work / ("out_" + mode))
    cfg2["unify_body"] = False
    fb.configure(cfg2)


def body_poke_count(body, garment, band=(84.0, 104.0), tol=0.5):
    """Body chest vertices that stand in front of the garment (approximate: nearest garment vertices in XZ)."""
    import numpy as np
    import nt_core as nt
    b = body[(body[:, 2] > band[0]) & (body[:, 2] < band[1])]
    if not len(b):
        return 0

    def xz(a):
        return np.stack([a[:, 0], np.zeros(len(a)), a[:, 2]], axis=1)

    _d, idx = nt.knn(xz(garment), xz(b), k=8)
    surf = garment[idx, 1].max(axis=1)
    return int(((b[:, 1] - surf) > tol).sum())


def project_preset_dips(osp_path, nif_path, preset_path, shape_names, overrides=None, keep_final=False):
    """BodySlide-style preset evaluation over the project's local and external OSD rows."""
    import numpy as np
    import xml.etree.ElementTree as ET
    import nt_core as nt
    import full_bridge as fb

    ss = ET.parse(osp_path).getroot().find("SliderSet")
    shapes = {k: np.asarray(v, dtype=np.float64) for k, v in nt.nif_shape_verts(nif_path).items() if len(v)}
    shape_folders = {sh.get("target"): (sh.get("DataFolder") or "").strip() for sh in ss.findall("Shape")}
    maxv = max(len(v) for v in shapes.values())
    local = nt.read_osd(Path(nif_path).with_suffix(".osd"), maxv)
    cache = {}

    def delta_for(target, is_local, fname, entry):
        n = len(shapes.get(target, []))
        if not n:
            return None
        if is_local:
            d = local.get(entry)
            return None if d is None else d[:n]
        key = (target, fname)
        if key not in cache:
            folder = shape_folders.get(target, "")
            p = Path(fb.mp.BS) / "ShapeData" / folder / fname
            if not p.is_file() and fb.env is not None:
                found = fb.env.find_shapedata(fname, folder)
                p = Path(found) if found else p
            cache[key] = nt.read_osd(p, n) if p.is_file() else {}
        d = cache[key].get(entry)
        return None if d is None else d[:n]

    values = {}
    if preset_path is not None:
        for x in ET.parse(preset_path).getroot().iter("SetSlider"):
            try:
                val = float(x.get("value"))
            except (TypeError, ValueError):
                continue
            if x.get("size") == "small" and x.get("name") in values:
                continue
            values[x.get("name")] = val
    for key, val in (overrides or {}).items():
        values[key] = float(val)
    mods = {n: np.zeros_like(shapes[n]) for n in shape_names if n in shapes}
    dead = {n: set() for n in mods}
    applied = missing = 0
    gen_weights = (ss.find("OutputFile").get("GenWeights", "true")
                   if ss.find("OutputFile") is not None else "true").lower() != "false"
    for sl in ss.findall("Slider"):
        name = sl.get("name", "")
        dflt = sl.get("big") if gen_weights else sl.get("default")
        if dflt is None:
            dflt = sl.get("big", sl.get("default", "0"))
        raw = values.get(name, float(dflt or 0))
        frac = raw / 100.0
        if sl.get("invert", "false").lower() == "true":
            frac = 1.0 - frac
        is_zap = sl.get("zap", "false").lower() == "true" and sl.get("uv", "false").lower() != "true"
        if frac == 0:
            continue
        if is_zap:
            for d in sl.findall("Data"):
                target = d.get("target", "")
                if target not in dead:
                    continue
                text = (d.text or "").strip()
                if "\\" not in text:
                    continue
                fname, entry = text.rsplit("\\", 1)
                delta = delta_for(target, d.get("local") == "true", fname, entry)
                if delta is not None:
                    dead[target].update(np.nonzero(np.abs(delta).max(1) > 1e-6)[0].tolist())
            continue
        used = False
        for d in sl.findall("Data"):
            target = d.get("target", "")
            if target not in mods:
                continue
            text = (d.text or "").strip()
            if "\\" not in text:
                continue
            fname, entry = text.rsplit("\\", 1)
            delta = delta_for(target, d.get("local") == "true", fname, entry)
            if delta is None:
                missing += 1
                continue
            mods[target] += delta * frac
            used = True
        applied += int(used)
    # BodySlide deletes zapped vertices at build time; metrics must use the same surface.
    for target, dead_idx in dead.items():
        if dead_idx:
            keep = np.ones(len(shapes[target]), dtype=bool)
            keep[list(dead_idx)] = False
            shapes[target] = shapes[target][keep]
            mods[target] = mods[target][keep]
    out = {"applied": applied, "missing": missing, "shapes": {}}
    if keep_final:
        out["final"] = {}
    for name, mod in mods.items():
        final = shapes[name] + mod
        if keep_final:
            out["final"][name] = final
        chest = (final[:, 2] > 84.0) & (final[:, 2] < 104.0)
        rec = {
            "base_dip": round(_dip_or_nan(shapes[name]), 3),
            "preset_dip": round(_dip_or_nan(final), 3),
        }
        if chest.any():
            rec["front_max"] = round(float(final[chest, 1].max()), 3)
            rec["width"] = round(float(final[chest, 0].max() - final[chest, 0].min()), 3)
        out["shapes"][name] = rec
    return out


def worker_main(work: Path, mode: str):
    import numpy as np
    import nt_core as nt
    import full_bridge as fb

    home = work / ("home_" + mode)
    out = work / ("out_" + mode)
    home.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    fb.HOME = home
    fb._IMPORTED = False
    cfg = nt.ensure_config(nt.load_config())
    cfg2 = dict(cfg)
    cfg2["output_mod"] = str(out)
    cfg2["unify_body"] = False
    fb.configure(cfg2)
    mods_dir = Path(cfg2.get("mods_dir") or (Path(cfg2["mo2_dir"]) / "mods"))
    clean_src = mods_dir / SOURCE_MOD / SOURCE_REL
    if not clean_src.is_file():
        raise FileNotFoundError(f"test source not installed: {clean_src}")

    if mode == "guard":
        meta = json.loads((work / "normal_meta.json").read_text(encoding="utf-8"))
        contaminated = Path(meta["nif"])
        tc = fb.tc
        detected_converted = bool(tc._already_converted(str(contaminated)))
        detected_clean = bool(tc._already_converted(str(clean_src)))
        base = r"Guard Test\Guard Suit"
        rel = r"Guard Test\Guard Suit_1.nif"
        orig_sig, orig_cb = tc.source_sig, tc.cbbe_sources
        try:
            # Simulate the game's built mesh being one of our converted outputs,
            # while the outfit still has its original CBBE/3BA BodySlide project.
            tc.source_sig = lambda resolver, b: (
                "loose", str(contaminated), rel, [str(contaminated), 0, 0])
            tc.cbbe_sources = lambda: {base.lower(): str(clean_src)}
            srcs = tc.prepare_sources([base])
        finally:
            tc.source_sig, tc.cbbe_sources = orig_sig, orig_cb
        copied = Path(srcs[base]) if srcs.get(base) else None
        result = {
            "detected_converted": detected_converted,
            "detected_clean": detected_clean,
            "contaminated": str(contaminated),
            "clean": str(clean_src),
            "copied": str(copied) if copied else None,
            "copied_shapes": sorted(nt.nif_shape_verts(copied)) if copied and copied.is_file() else [],
            "clean_shapes": sorted(nt.nif_shape_verts(clean_src)),
            "contaminated_shapes": sorted(nt.nif_shape_verts(contaminated)),
        }
        (work / "guard_result.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        return

    if mode == "plumb":
        tc = fb.tc
        tc.prepare_sources = lambda bases, log=None: {b: (str(clean_src) if b == BASE else None) for b in bases}
        tc.HAS_CBBE[BASE] = True
        tc.SINGLE[BASE] = False
        st = clean_src.stat()
        tc.SOURCE_SIGS[BASE] = [str(clean_src), int(st.st_mtime), st.st_size]
        made, failed, mapping = fb.convert_bases(
            cfg2, [BASE], {BASE.lower(): {"cbbe": "mod"}}, field_mode="uniboob"
        )
        mf = nt.load_manifest(out)
        rec = (mf.get("items") or {}).get(BASE.lower())
        result = {
            "made": made,
            "failed": failed,
            "mapping": mapping,
            "record": rec,
            "osp_exists": bool(rec and Path(rec.get("osp", "")).is_file()),
        }
        (work / "plumb_result.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        return

    if mode == "normal":
        ref = fb.ube_field.load_cache()
    elif mode == "uniboob":
        ref = fb._load_uniboob_ref(cfg2)
    else:
        raise SystemExit(f"unknown worker mode: {mode}")
    fb.ube_field.set_cache_override(ref)
    try:
        fb.tc._init(False)
        set_name = fb.mp.make_project(
            BASE, str(clean_src), ref, fb.tc._G["refs"], fb.tc._G["resolver"],
            log=lambda s: None, slots=None, single=False,
        )
    finally:
        fb.ube_field.set_cache_override(None)
    gen = Path(fb.mp.BS) / "ShapeData" / fb.mp.safe(set_name) / (fb.mp.safe(BASE.split("\\")[-1]) + ".nif")
    from nifly_env import NifFile

    nf = NifFile(str(gen))
    names = []
    shape_verts = {}
    for s in nf.shapes:
        names.append(s.name)
        shape_verts[s.name] = np.array(s.verts, dtype=np.float64)
    raw_verts = {n: shape_verts[n].copy() for n in names}
    osp = Path(fb.mp.BS) / "SliderSets" / (set_name + ".osp")
    ss = ET.parse(osp).getroot().find("SliderSet")
    local = nt.read_osd(Path(gen).with_suffix(".osd"), max(len(v) for v in shape_verts.values()))
    gen_weights = (ss.find("OutputFile").get("GenWeights", "true")
                   if ss.find("OutputFile") is not None else "true").lower() != "false"
    import ube_uniboob as uu
    custom_names = {uu.UNIBOOB_SLIDER_NAME, uu.UNIBOOB_SMOOTH_SLIDER_NAME, uu.UNIBOOB_SCALE_SLIDER_NAME}
    binder_values = {uu.UNIBOOB_SLIDER_NAME: 100.0, uu.UNIBOOB_SMOOTH_SLIDER_NAME: 60.0,
                     uu.UNIBOOB_SCALE_SLIDER_NAME: 10.0}

    def apply_custom(values):
        sv = {n: raw_verts[n].copy() for n in names}
        meta = {}
        for sl in ss.findall("Slider"):
            nm = sl.get("name", "")
            if nm not in custom_names:
                continue
            raw_default = sl.get("big") if gen_weights else sl.get("default")
            if raw_default is None:
                raw_default = sl.get("big", sl.get("default", "0"))
            default_value = float(raw_default or 0)
            value = default_value if values is None else values[nm]
            frac = value / 100.0
            if sl.get("invert", "false").lower() == "true":
                frac = 1.0 - frac
            meta[nm] = {"default": default_value, "targets": [], "invert": sl.get("invert", "false")}
            for d in sl.findall("Data"):
                target = d.get("target", "")
                if target not in sv or d.get("local") != "true":
                    continue
                text = (d.text or "").strip()
                if "\\" not in text:
                    continue
                entry = text.rsplit("\\", 1)[1]
                delta = local.get(entry)
                if delta is None:
                    continue
                sv[target] += delta[:len(sv[target])].astype(np.float64) * frac
                meta[nm]["targets"].append(target)
        return sv, meta

    default_verts, custom_meta = apply_custom(None)
    binder_verts, _ = apply_custom(binder_values)
    verts = [default_verts[n] for n in names]
    binder = [binder_verts[n] for n in names]
    np.savez_compressed(work / f"shapes_{mode}_raw.npz", names=np.array(names),
                        **{f"v{i}": raw_verts[n] for i, n in enumerate(names)})
    np.savez_compressed(work / f"shapes_{mode}.npz", names=np.array(names), **{f"v{i}": v for i, v in enumerate(verts)})
    np.savez_compressed(work / f"shapes_{mode}_binder.npz", names=np.array(names),
                        **{f"v{i}": v for i, v in enumerate(binder)})
    presets = {}
    body_osd_refs = []
    body_zap = {}
    if mode in ("normal", "uniboob"):
        for sl in ss.findall("Slider"):
            if sl.get("name", "") in custom_names:
                continue
            for d in sl.findall("Data"):
                if d.get("target") != "BaseShape":
                    continue
                text = (d.text or "").strip()
                if "\\" in text:
                    body_osd_refs.append(text.rsplit("\\", 1)[0])
        mods_dir = Path(cfg2.get("mods_dir") or (Path(cfg2["mo2_dir"]) / "mods"))
        for pname, rel in (
            ("UBE_YOIL", Path("!UBE_Yoil Preset") / "CalienteTools" / "Bodyslide" / "SliderPresets" / "UBE_YOIL.xml"),
            ("Big", Path("UBE 2.0") / "CalienteTools" / "Bodyslide" / "SliderPresets" / "Big.xml"),
        ):
            preset_path = mods_dir / rel
            if preset_path.is_file():
                presets[pname] = project_preset_dips(osp, gen, preset_path, ("Milltina_body",))
                presets[pname]["path"] = str(preset_path)
        try:
            loc = nt.read_osd(Path(gen).with_suffix(".osd"), max(len(v) for v in verts))
            for entry, delta in loc.items():
                if entry.startswith("BaseShape") and entry.endswith("UBEAuto_HideBody"):
                    body_zap[entry] = int((np.abs(delta).max(1) > 1e-6).sum())
        except Exception as e:
            body_zap["error"] = str(e)
    (work / f"{mode}_meta.json").write_text(
        json.dumps({"set_name": set_name, "nif": str(gen), "osp": str(osp), "presets": presets,
                    "base_shape_osd_refs": sorted(set(body_osd_refs)),
                    "base_shape_zap": body_zap, "custom_sliders": custom_meta},
                   ensure_ascii=False), encoding="utf-8"
    )


def test_mode_helpers():
    import nt_core as nt
    import full_bridge as fb
    assert nt.VERSION == "0.6.3"
    assert nt.DEFAULT_CONFIG.get("uniboob_ref") == UNIBOOB_REF
    import ube_uniboob as uu_defaults
    assert uu_defaults.UNIBOOB_SLIDER_DEFAULT == 0.0
    assert uu_defaults.UNIBOOB_SMOOTH_DEFAULT == 0.0
    assert uu_defaults.UNIBOOB_SCALE_DEFAULT == 0.0
    assert fb.item_mode({"conversion_mode": "uniboob"}) == "normal"  # old 0.5.1 record: needs reconversion
    assert fb.item_mode({"conversion_mode": "uniboob", "uniboob_version": nt.UNIBOOB_VERSION}) == "uniboob"
    assert fb.item_mode({"source": "CBBE/3BA -> Necoco"}) == "normal"
    assert fb.item_mode(None) == "normal"

    import necoco_full_tailor as cli
    item = {"base": "Test Outfit", "state": "pending", "cbbe": "mod"}
    normal_rec = {"base": "Test Outfit", "conversion_mode": "normal", "source": "CBBE/3BA -> Necoco"}
    uni_rec = {"base": "Test Outfit", "conversion_mode": "uniboob", "reference": UNIBOOB_REF,
               "uniboob_version": nt.UNIBOOB_VERSION}
    mf = {"test outfit": normal_rec}
    assert cli.state_label(item, mf, "normal") == "converted"
    assert cli.state_label(item, mf, "uniboob") == "converted-normal"
    mf["test outfit"] = uni_rec
    assert cli.state_label(item, mf, "uniboob") == "converted"

    import necoco_full_gui as gui
    app = gui.App.__new__(gui.App)
    app.lang = "en"
    app.source = "cbbe"
    app._t = lambda zh, en: en
    app.manifest = {"test outfit": normal_rec}
    labels = app._source_labels()
    assert len(labels) == 4 and "UniBoob" in labels[2] and "UniBoob" in labels[3]
    app.source = "uniboob"
    assert app._source_from_label(labels[2]) == "uniboob"
    assert app._source_from_label(labels[0]) == "cbbe"
    assert app._source_from_label(labels[1]) == "ube"
    assert app._source_from_label(labels[3]) == "ube_uniboob"
    assert app._is_converted(item) is False and app._is_pending(item) is True
    app.manifest = {"test outfit": uni_rec}
    assert app._is_converted(item) is True and app._is_pending(item) is False
    app.source = "cbbe"
    assert app._is_converted(item) is True
    print("mode helpers / labels: ok")


def dip(verts):
    """Front (+Y) cleavage dip; positive means the centre bust is recessed."""
    return front_dip(verts)


def run_real_tests():
    import numpy as np
    import nt_core as nt
    cfg = nt.ensure_config(nt.load_config())
    mods_dir = Path(cfg.get("mods_dir") or (Path(cfg["mo2_dir"]) / "mods"))
    clean_src = mods_dir / SOURCE_MOD / SOURCE_REL
    if not clean_src.is_file() or not Path(cfg.get("mo2_dir", "")).is_dir():
        print("real UniBoob tests skipped (test outfit / MO2 environment not found)")
        return
    if TMP.exists():
        shutil.rmtree(TMP, ignore_errors=True)
    TMP.mkdir(parents=True, exist_ok=True)
    try:
        for mode in ("normal", "uniboob", "plumb", "guard"):
            print("worker:", mode, flush=True)
            res = subprocess.run(
                [sys.executable, "-s", "-E", str(Path(__file__).resolve()), "--worker", mode, str(TMP)],
                cwd=str(HERE), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600,
            )
            if res.returncode != 0:
                raise AssertionError(f"worker {mode} failed ({res.returncode}):\n{res.stdout[-2000:]}\n{res.stderr[-4000:]}")

        a = np.load(TMP / "shapes_normal.npz", allow_pickle=False)
        b = np.load(TMP / "shapes_uniboob_binder.npz", allow_pickle=False)
        ar = np.load(TMP / "shapes_normal_raw.npz", allow_pickle=False)
        br = np.load(TMP / "shapes_uniboob_raw.npz", allow_pickle=False)
        na = [str(x) for x in a["names"]]
        nb = [str(x) for x in b["names"]]
        assert na == nb, (na, nb)
        chosen = None
        base_shape = None
        body_retract = None
        far_mask = lambda A: (A[:, 2] < 78.0) | (A[:, 2] > 108.0) | (A[:, 1] < 1.0)
        for i, name in enumerate(na):
            A, B = a[f"v{i}"], b[f"v{i}"]
            assert A.shape == B.shape, (name, A.shape, B.shape)
            d = B - A
            m = (np.abs(A[:, 0]) < 2.5) & (A[:, 2] > 88) & (A[:, 2] < 102) & (A[:, 1] > 1.0)
            if name == "BaseShape":
                Ar, Br = ar[f"v{i}"], br[f"v{i}"]
                assert Ar.shape == Br.shape
                base_shape = (Ar, Br)
                assert float(np.abs(Br - Ar).max()) < 1e-6, \
                    f"UniBoob must keep the base BaseShape geometry unchanged (max diff {np.abs(Br - Ar).max():.4f})"
                body_retract = float(np.linalg.norm(B - Ar, axis=1).max())
                print(f"  BaseShape geometry unchanged; default sliders move body by up to {body_retract:.6f}")
                continue
            elif name not in ("3BA", "3BA_Vagina", "3BA_Anus") and m.sum() >= 20 and d[m, 1].mean() > 0.08:
                chosen = chosen or (name, A, B, float(d[m, 1].mean()), int(m.sum()))
            print(f"  {name}: verts={len(A)} chest_center={int(m.sum())} mean|d|={np.linalg.norm(d, axis=1).mean():.3f}"
                  + (f" mean_dy={d[m,1].mean():.3f}" if m.any() else ""))
        assert chosen is not None, "UniBoob mode did not move any outfit chest vertices forward"
        assert base_shape is not None, "the added BaseShape is missing"
        assert body_retract is not None and body_retract < 1e-6, \
            f"UniBoob must never hide or move the body chest: {body_retract}"
        name, A, B, mean_dy, n_center = chosen
        far = far_mask(A)
        far_max = float(np.linalg.norm((B - A)[far], axis=1).max()) if far.any() else 0.0
        print(f"  non-chest max shift on {name}: {far_max:.3f}")
        assert far_max < 0.05, f"UniBoob changed non-chest geometry on {name}: {far_max:.3f}"
        dn, du = dip(A), dip(B)
        print(f"chosen outfit shape {name}: centre forward shift {mean_dy:.3f} ({n_center} verts); cleavage dip normal {dn:.3f} -> uniboob {du:.3f}")
        assert dn > 0.75, f"normal baseline cleavage dip unexpectedly small: {dn:.3f}"
        assert du < dn - 0.20, f"UniBoob did not soften the cleavage: {dn:.3f} -> {du:.3f}"
        assert du < 0.85, f"UniBoob cleavage dip still too deep: {du:.3f}"
        print(f"added BaseShape geometry unchanged: max diff {float(np.abs(base_shape[1] - base_shape[0]).max()):.6f}")

        mn = json.loads((TMP / "normal_meta.json").read_text(encoding="utf-8"))
        mu = json.loads((TMP / "uniboob_meta.json").read_text(encoding="utf-8"))
        assert not any("uniboob" in s.lower() for s in mn.get("base_shape_osd_refs", [])), \
            mn.get("base_shape_osd_refs")
        assert not any("uniboob" in s.lower() for s in mu.get("base_shape_osd_refs", [])), \
            mu.get("base_shape_osd_refs")
        assert set(mu.get("base_shape_osd_refs", [])) <= set(mn.get("base_shape_osd_refs", [])), \
            (mn.get("base_shape_osd_refs"), mu.get("base_shape_osd_refs"))
        zn = sum(mn.get("base_shape_zap", {}).values())
        zu = sum(mu.get("base_shape_zap", {}).values())
        print(f"BaseShape hidden vertices: normal {zn}, uniboob {zu}")
        # 0.6.2: the body is never statically removed under UniBoob (no body parts go
        # missing); where the body pokes through the binder it stays visible and the
        # user can enlarge the garment with the chest Scale slider.
        assert zn > 0 and zu == 0, (zn, zu)
        import ube_uniboob as uu
        binder = {uu.UNIBOOB_SLIDER_NAME: 100, uu.UNIBOOB_SMOOTH_SLIDER_NAME: 60, uu.UNIBOOB_SCALE_SLIDER_NAME: 10}
        cn, cu = mn.get("custom_sliders", {}), mu.get("custom_sliders", {})
        assert not cn, cn
        for sname, sdefault in ((uu.UNIBOOB_SLIDER_NAME, uu.UNIBOOB_SLIDER_DEFAULT),
                                (uu.UNIBOOB_SMOOTH_SLIDER_NAME, uu.UNIBOOB_SMOOTH_DEFAULT),
                                (uu.UNIBOOB_SCALE_SLIDER_NAME, uu.UNIBOOB_SCALE_DEFAULT)):
            assert sname in cu, (sname, cu)
            assert abs(cu[sname]["default"] - sdefault) < 1e-6, (sname, cu[sname])
            assert "Milltina_body" in cu[sname]["targets"], (sname, cu[sname])
            assert cu[sname]["invert"] == "false", (sname, cu[sname])
        for sname in (uu.UNIBOOB_SLIDER_NAME, uu.UNIBOOB_SMOOTH_SLIDER_NAME, uu.UNIBOOB_SCALE_SLIDER_NAME):
            assert "BaseShape" not in cu[sname]["targets"], cu[sname]
        print("runtime sliders:", {k: (v["default"], len(v["targets"])) for k, v in cu.items()})
        osp_u = Path(mu["osp"])
        base_auto = project_preset_dips(osp_u, Path(mu["nif"]), None, ("Milltina_body",),
                                        overrides={uu.UNIBOOB_SLIDER_NAME: 0,
                                                   uu.UNIBOOB_SMOOTH_SLIDER_NAME: 0})["shapes"]["Milltina_body"]["preset_dip"]
        base_full = project_preset_dips(osp_u, Path(mu["nif"]), None, ("Milltina_body",),
                                        overrides={uu.UNIBOOB_SLIDER_NAME: 100,
                                                   uu.UNIBOOB_SMOOTH_SLIDER_NAME: 0})["shapes"]["Milltina_body"]["preset_dip"]
        base_smooth = project_preset_dips(osp_u, Path(mu["nif"]), None, ("Milltina_body",),
                                          overrides={uu.UNIBOOB_SLIDER_NAME: 100,
                                                     uu.UNIBOOB_SMOOTH_SLIDER_NAME: 100})["shapes"]["Milltina_body"]["preset_dip"]
        print(f"runtime slider dips: UniBoob 0% {base_auto:.3f}, 100% {base_full:.3f}, Smooth 100% {base_smooth:.3f}")
        assert base_full < base_auto - 0.10, (base_auto, base_full)
        assert base_smooth < base_full - 0.02, (base_full, base_smooth)
        scale0 = project_preset_dips(osp_u, Path(mu["nif"]), None, ("Milltina_body",),
                                     overrides={uu.UNIBOOB_SCALE_SLIDER_NAME: 0})["shapes"]["Milltina_body"]
        scale100 = project_preset_dips(osp_u, Path(mu["nif"]), None, ("Milltina_body",),
                                       overrides={uu.UNIBOOB_SCALE_SLIDER_NAME: 100})["shapes"]["Milltina_body"]
        print(f"runtime chest scale: width {scale0.get('width')} -> {scale100.get('width')}, "
              f"front {scale0.get('front_max')} -> {scale100.get('front_max')}")
        assert scale100["front_max"] > scale0["front_max"] + 0.1, (scale0, scale100)
        configure_mode_output(TMP, "uniboob")
        for pname in ("UBE_YOIL", "Big"):
            if pname not in mn.get("presets", {}) or pname not in mu.get("presets", {}):
                continue
            pn, pu = mn["presets"][pname], mu["presets"][pname]
            assert pn["missing"] == 0 and pu["missing"] == 0, (pname, pn, pu)
            sn = pn["shapes"]["Milltina_body"]
            su = pu["shapes"]["Milltina_body"]
            sb = project_preset_dips(osp_u, Path(mu["nif"]), Path(pu["path"]), ("Milltina_body",),
                                     overrides=binder)["shapes"]["Milltina_body"]
            print(f"  preset {pname} Milltina_body: front dip normal {sn['preset_dip']:.3f}, "
                  f"uniboob defaults {su['preset_dip']:.3f}, binder 100/60/10 {sb['preset_dip']:.3f}")
            assert sn["preset_dip"] > 1.5, f"{pname} did not enlarge the normal body: {sn['preset_dip']:.3f}"
            assert su["preset_dip"] < sn["preset_dip"] - 0.7, \
                f"{pname} with default sliders lost the cleavage flattening: {sn['preset_dip']:.3f} -> {su['preset_dip']:.3f}"
            assert sb["preset_dip"] < sn["preset_dip"] - 0.7, \
                f"{pname} erased the binder on the garment: {sn['preset_dip']:.3f} -> {sb['preset_dip']:.3f}"
            assert sb["preset_dip"] < 1.6, f"{pname} left too much cleavage in the binder: {sb['preset_dip']:.3f}"
            sbo = project_preset_dips(osp_u, Path(mu["nif"]), Path(pu["path"]), ("Milltina_body",),
                                      overrides={uu.UNIBOOB_SLIDER_NAME: 100})["shapes"]["Milltina_body"]
            print(f"  preset {pname} binder 100 only: front dip {sbo['preset_dip']:.3f}")
            assert sbo["preset_dip"] > -0.3, f"{pname} binder centre bulges above the outer bust: {sbo['preset_dip']:.3f}"
            for label, ov in (("defaults", None), ("binder 100/60/10", binder)):
                fin = project_preset_dips(osp_u, Path(mu["nif"]), Path(pu["path"]),
                                          ("BaseShape", "Milltina_body"), overrides=ov, keep_final=True)["final"]
                pokes = body_poke_count(fin["BaseShape"], fin["Milltina_body"])
                print(f"  preset {pname} {label}: body chest vertices poking through: {pokes}")
                assert pokes < (200 if pname == "UBE_YOIL" else 30), \
                    f"{pname} {label}: body chest pokes through too much: {pokes}"

        plumb = json.loads((TMP / "plumb_result.json").read_text(encoding="utf-8"))
        assert plumb["made"] == ["Necoco Auto - Cinder Phantom - Bodysuit"] and not plumb["failed"], plumb
        rec = plumb["record"]
        assert rec and rec.get("conversion_mode") == "uniboob" and rec.get("reference") == UNIBOOB_REF
        assert rec.get("uniboob_version") == nt.UNIBOOB_VERSION
        assert "UniBoob" in (rec.get("source") or "") and plumb["osp_exists"], rec
        assert rec.get("output_path", "").lower() == r"meshes\cinder phantom" and rec.get("output_file") == "Bodysuit"
        print("real mode plumbing + manifest: ok")

        guard = json.loads((TMP / "guard_result.json").read_text(encoding="utf-8"))
        assert guard["detected_converted"] is True, "converted BaseShape was not recognised"
        assert guard["detected_clean"] is False, "clean CBBE source was mistaken for a conversion"
        assert guard["copied_shapes"] == guard["clean_shapes"], guard
        assert "BaseShape" not in guard["copied_shapes"] and "BaseShape" in guard["contaminated_shapes"]
        print("CBBE source self-ingestion guard: ok")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        worker_main(Path(sys.argv[3]), sys.argv[2])
        return
    test_mode_helpers()
    try:
        run_real_tests()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print("all UniBoob path tests passed")


if __name__ == "__main__":
    main()
