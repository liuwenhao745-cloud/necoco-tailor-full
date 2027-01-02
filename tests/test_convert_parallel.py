# -*- coding: utf-8 -*-
"""Tests for parallel conversion and re-converting already converted CBBE/3BA outfits.

Run from the tool folder:
    python -s -E tests\\test_convert_parallel.py

Real-environment checks run in fresh subprocesses with an isolated UBE_TAILOR_HOME and an
isolated output directory, so the user's real Necoco Tailor output is never touched.
"""
import filecmp
import json
import shutil
import subprocess
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
TMP = HERE / "_parallel_test_tmp"

CINDER_MOD = "[SSE] Cinder Phantom"
CINDER_REL = Path("CalienteTools") / "BodySlide" / "ShapeData" / "[Cinder Phantom]" / "[Cinder Phantom] Bodysuit.nif"
CINDER_BASE = r"Cinder Phantom\Bodysuit"
NOEL_MOD = "Hololive Shirogane Noel Outfit"
NOEL_REL = Path("CalienteTools") / "Bodyslide" / "ShapeData" / "Hololive Shirogane Noel Default [3BA]" / "upper.nif"
NOEL_BASE = r"SunJeongStuff\Hololive\Shirogane Noel\Default\upper"


def test_select_cbbe_items():
    import full_bridge as fb
    items = [{"base": "A\\one"}, {"base": "B\\two"}, {"base": "C\\three"}]
    manifest = {
        "a\\one": {"conversion_mode": "normal", "uniboob_version": 0},
        "b\\two": {"conversion_mode": "uniboob", "uniboob_version": 99},
    }
    got = [i["base"] for i in fb.select_cbbe_items(items, manifest, "normal", redo=False)]
    assert got == ["C\\three"], got
    got = [i["base"] for i in fb.select_cbbe_items(items, manifest, "uniboob", redo=False)]
    assert got == ["A\\one", "C\\three"], got
    got = [i["base"] for i in fb.select_cbbe_items(items, manifest, "normal", redo=True)]
    assert got == ["A\\one", "B\\two", "C\\three"], got
    got = [i["base"] for i in fb.select_cbbe_items(items, manifest, "uniboob", redo=True)]
    assert got == ["A\\one", "B\\two", "C\\three"], got
    print("select_cbbe_items: ok")


def test_pool_choice():
    if str(HERE / "ubecore") not in sys.path:
        sys.path.insert(0, str(HERE / "ubecore"))
    import tailor_core as tc
    inline = tc._pool(4, lambda *a: None, (), None)
    assert isinstance(inline, tc._InlinePool), type(inline)
    one = tc._pool(1, lambda *a: None, (), (lambda *a: None, ()))
    assert isinstance(one, tc._InlinePool), type(one)
    print("pool choice: ok")


def worker_main(work: Path, mode: str, workers: int):
    import full_bridge as fb
    import nt_core as nt
    cfg = nt.ensure_config(nt.load_config())
    mods_dir = Path(cfg.get("mods_dir") or (Path(cfg["mo2_dir"]) / "mods"))
    srcs = {CINDER_BASE: mods_dir / CINDER_MOD / CINDER_REL, NOEL_BASE: mods_dir / NOEL_MOD / NOEL_REL}
    fb.HOME = work / f"home_{mode}_{workers}"
    fb._IMPORTED = False
    cfg2 = dict(cfg)
    cfg2["output_mod"] = str(work / f"out_{mode}_{workers}")
    cfg2["unify_body"] = False
    fb.configure(cfg2)
    tc = fb.tc
    tc.prepare_sources = lambda bases, log=None: {b: (str(srcs[b]) if b in srcs else None) for b in bases}
    for b, p in srcs.items():
        tc.HAS_CBBE[b] = True
        tc.SINGLE[b] = False
        st = p.stat()
        tc.SOURCE_SIGS[b] = [str(p), int(st.st_mtime), st.st_size]
    bases = list(srcs)
    by_base = {b.lower(): {"cbbe": "mod"} for b in bases}
    made, failed, _mapping = fb.convert_bases(cfg2, bases, by_base, field_mode=mode, workers=workers)
    (work / f"result_{mode}_{workers}.json").write_text(
        json.dumps({"made": made, "failed": [list(f) for f in failed]}, ensure_ascii=False), encoding="utf-8")


def _compare_outputs(a: Path, b: Path) -> int:
    fa = sorted(p.relative_to(a) for p in (a / "CalienteTools").rglob("*") if p.is_file())
    fb_ = sorted(p.relative_to(b) for p in (b / "CalienteTools").rglob("*") if p.is_file())
    assert fa, f"no output under {a}"
    assert fa == fb_, (set(fa) ^ set(fb_))
    for rel in fa:
        assert filecmp.cmp(a / rel, b / rel, shallow=False), f"parallel output differs: {rel}"
    return len(fa)


def run_real_tests():
    import nt_core as nt
    cfg = nt.ensure_config(nt.load_config())
    mods_dir = Path(cfg.get("mods_dir") or (Path(cfg["mo2_dir"]) / "mods"))
    cinder = mods_dir / CINDER_MOD / CINDER_REL
    noel = mods_dir / NOEL_MOD / NOEL_REL
    if not (cinder.is_file() and noel.is_file()):
        print("real parallel tests skipped (test outfits / MO2 environment not found)")
        return
    if TMP.exists():
        shutil.rmtree(TMP, ignore_errors=True)
    TMP.mkdir(parents=True, exist_ok=True)
    try:
        for mode in ("normal", "uniboob"):
            for workers in (1, 2):
                print(f"worker: {mode} x{workers}", flush=True)
                res = subprocess.run(
                    [sys.executable, "-s", "-E", str(Path(__file__).resolve()), "--worker", mode, str(workers), str(TMP)],
                    cwd=str(HERE), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800,
                )
                if res.returncode != 0:
                    raise AssertionError(f"worker {mode} x{workers} failed ({res.returncode}):\n"
                                         f"{res.stdout[-2000:]}\n{res.stderr[-4000:]}")
            one = json.loads((TMP / f"result_{mode}_1.json").read_text(encoding="utf-8"))
            two = json.loads((TMP / f"result_{mode}_2.json").read_text(encoding="utf-8"))
            assert not one["failed"] and not two["failed"], (one, two)
            assert sorted(one["made"]) == sorted(two["made"]) and len(one["made"]) == 2, (one, two)
            n = _compare_outputs(TMP / f"out_{mode}_1", TMP / f"out_{mode}_2")
            print(f"{mode}: 1 process and 2 processes produced identical output ({n} files)")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        worker_main(Path(sys.argv[4]), sys.argv[2], int(sys.argv[3]))
        return
    test_select_cbbe_items()
    test_pool_choice()
    run_real_tests()
    print("all parallel conversion tests passed")


if __name__ == "__main__":
    main()
