# -*- coding: utf-8 -*-
"""Bridge between Necoco Tailor Full's UI/core and the adapted UBE Tailor conversion engine.

The copied UBE Tailor modules in ./ubecore are used under GPLv3 (see CREDITS.md).
We point their "UBE body/feet/hands" at the Necoco body, use the effective
269-slider Necoco body reference (Auto residuals included, old Match excluded),
and write converted meshes to the original mesh paths (no plugin needed).
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from collections import OrderedDict
from pathlib import Path

import numpy as np

import nt_core as nt

TOOL_DIR = nt.TOOL_DIR
UBECORE = TOOL_DIR / "ubecore"
HOME = TOOL_DIR / "ubecore_home"
_IMPORTED = False
env = None
tc = None
mp = None
ube_field = None
_target_osp = None


def find_mo2_ini(mo2_dir: str, profile: str) -> str:
    """Find the ModOrganizer.ini for the given MO2 instance/profile."""
    mo2 = Path(mo2_dir)
    cands = []
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "ModOrganizer"
    if local.is_dir():
        cands += list(local.glob("*/ModOrganizer.ini"))
    cands += [mo2 / "ModOrganizer.ini"]
    for p in cands:
        try:
            s = p.read_text(encoding="utf-8-sig", errors="replace")
            g = re.search(r"(?im)^\s*gamePath\s*=\s*(.*?)\s*$", s)
            prof = re.search(r"(?im)^\s*selected_profile\s*=\s*(.*?)\s*$", s)
            if not g:
                continue
            gp = g.group(1).strip()
            m = re.match(r"@ByteArray\((.*)\)$", gp)
            if m:
                gp = m.group(1)
            gp = gp.replace("\\\\", "\\")
            if not gp:
                continue
            root = Path(gp)
            if root.name.lower() == "stockgame":
                root = root.parent
            if root.resolve() == mo2.resolve():
                return str(p)
        except Exception:
            continue
    raise FileNotFoundError(f"无法定位 {mo2_dir} 的 ModOrganizer.ini（用于 UBE Tailor 转换引擎）。")


def configure(cfg: dict):
    """Write UBE Tailor settings for our instance and import its modules."""
    global _IMPORTED, env, tc, mp, ube_field, _target_osp
    if _IMPORTED:
        return
    ini = find_mo2_ini(cfg["mo2_dir"], cfg.get("profile", ""))
    HOME.mkdir(parents=True, exist_ok=True)
    out_dir = str(nt.output_mod_dir(cfg))
    (HOME / "settings.json").write_text(json.dumps({
        "ini": ini,
        "profile": cfg.get("profile", ""),
        "output_dir": out_dir,
        "welcome_seen": True,
        "requirements_seen": True,
    }, indent=1), encoding="utf-8")
    os.environ["UBE_TAILOR_HOME"] = str(HOME)
    if str(UBECORE) not in sys.path:
        sys.path.insert(0, str(UBECORE))
    import env as _env  # type: ignore
    env = _env
    if not env.READY:
        raise RuntimeError("UBE Tailor 核心未能读取当前 MO2/profile；请检查 MO2 路径与 profile。")
    # Point UBE Tailor's geometry/reference engine at the Necoco body/feet/hands.
    env.UBE_PARTS = (
        ("body", 32, "UBE SE 2.0 - Necoco Body"),
        ("feet", 37, "UBE SE 2.0 - Necoco Feet"),
        ("hands", 33, "UBE SE 2.0 - Necoco Hand"),
    )
    import tailor_core as _tc  # type: ignore
    import make_projects as _mp  # type: ignore
    import ube_field as _uf  # type: ignore
    tc, mp, ube_field = _tc, _mp, _uf
    # locate target OSP
    mods = nt.active_mods(cfg)
    _target_osp = str(nt.find_body_project(cfg, mods))
    # Replace slider-relevant reference loader (geometry/cache still uses env.UBE_PARTS).
    mp.load_refs = load_necoco_refs
    _IMPORTED = True


class NecocoBodyRef:
    """A drop-in for UBE Tailor's Ref, loaded from the effective 269-slider Necoco body."""

    def __init__(self, osp_path: str):
        from nifly_env import NifFile  # type: ignore
        root = ET.parse(osp_path).getroot()
        base = root.find("SliderSet")
        addon = root.find("SliderSetAddOn")
        if base is None:
            raise ValueError("Necoco body OSP has no SliderSet")
        self.key = "body"
        self.partition = 32
        self.folder = (base.findtext("DataFolder") or "").strip()
        self.nif = str(Path(osp_path).parent.parent / "ShapeData" / self.folder / (base.findtext("SourceFile") or "").strip())
        nf = NifFile(self.nif)
        s = next((x for x in nf.shapes if x.name == "BaseShape"), nf.shapes[0])
        self.shape = s.name
        self.verts = np.array(s.verts, dtype=np.float64)
        self.tris = np.array(s.tris, dtype=np.int64)
        n = len(self.verts)
        shape_dir = Path(osp_path).parent.parent / "ShapeData" / self.folder
        base_sliders = {sl.get("name", ""): sl for sl in base.findall("Slider")}
        hidden_over = set()
        if addon is not None:
            for sl in addon.findall("Slider"):
                nm = sl.get("name", "")
                if nm in base_sliders and sl.get("hidden") == "true" and base_sliders[nm].get("hidden") != "true":
                    hidden_over.add(nm)
        elems = [sl for nm, sl in base_sliders.items() if nm not in hidden_over]
        if addon is not None:
            for sl in addon.findall("Slider"):
                if sl.get("name", "") not in base_sliders and sl.get("inherited") != "true":
                    elems.append(sl)
        self.sliders = OrderedDict()
        self.osd = {}
        self.osd_files = {}
        osd_cache = {}
        wanted = {}
        raw = []
        for sl in elems:
            d = sl.find("Data")
            if d is None or not (d.text or "").strip():
                continue
            text = d.text.strip()
            if "\\" in text:
                fname, ename = text.rsplit("\\", 1)
            else:
                fname, ename = self.folder + ".osd", d.get("name", "")
            fp = shape_dir / fname
            raw.append((sl, d, ename, fname, fp))
            wanted.setdefault(fp, set()).add(ename)
        for fp, w in wanted.items():
            try:
                osd_cache[fp] = nt.read_osd(fp, n, wanted=w)
            except Exception as e:
                nt.log(f"[warn] target OSD unreadable {fp.name}: {e}")
                osd_cache[fp] = {}
        for sl, d, ename, fname, fp in raw:
            nm = sl.get("name", "")
            if ename not in osd_cache.get(fp, {}):
                continue
            attrs = dict(sl.attrib)
            attrs["name"] = nm
            # Use the original data name; it is unique among the effective sliders.
            dn = ename
            self.sliders[nm] = (attrs, dn)
            self.osd[dn] = osd_cache[fp][ename].astype(np.float64)
            self.osd_files[dn] = fname


def load_necoco_refs():
    """mp.load_refs replacement: Necoco body + Necoco feet/hands."""
    body = NecocoBodyRef(_target_osp)
    refs = [body]
    for key, part, folder in env.UBE_PARTS[1:]:
        nif, osd, osp = env.ube_part(folder)
        if not (nif and osd and osp):
            raise RuntimeError(f"Necoco reference part not found: {folder}")
        refs.append(mp.Ref(key, part, nif, osd, osp))
    return refs


def reference_status() -> dict:
    """Describe the effective target quickly (bounded work; auto-built cache)."""
    configure(nt.ensure_config(nt.load_config()))
    return {
        "out_mod": env.OUT_MOD,
        "work": env.WORK,
        "parts": [p[2] for p in env.UBE_PARTS],
        "target_osp": _target_osp,
    }


def scan():
    configure(nt.ensure_config(nt.load_config()))
    return tc.scan()


def convert(bases, on=None, log=None):
    """Convert CBBE/3BA mesh bases to Necoco projects (sequential in-process)."""
    configure(nt.ensure_config(nt.load_config()))
    return tc.convert(bases, workers=1, on=on)


def _record_projects(cfg: dict, base_to_name: dict, items_by_base: dict | None = None) -> int:
    """Write manifest records for the freshly generated projects (for collect/build)."""
    out_dir = nt.output_mod_dir(cfg)
    mf = nt.load_manifest(out_dir)
    n = 0
    for base, set_name in base_to_name.items():
        if not set_name:
            continue
        osp = os.path.join(mp.BS, "SliderSets", mp.safe(set_name) + ".osp")
        if not os.path.isfile(osp):
            continue
        try:
            root = ET.parse(osp).getroot()
            s = root.find("SliderSet")
            outpath = (s.findtext("OutputPath") or "").strip()
            outfile = (s.findtext("OutputFile") or "").strip()
            shapes = [x.get("target") for x in s.findall("Shape")]
            it = (items_by_base or {}).get(base.lower(), {})
            mf.setdefault("items", {})[base.lower()] = {
                "version": 100,
                "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                "source": "CBBE/3BA -> Necoco",
                "base": base,
                "set_name": set_name,
                "osp": osp,
                "output_path": outpath,
                "output_file": outfile,
                "slots": it.get("slots"),
                "plugin": it.get("plugin", ""),
                "shapes": len(shapes),
                "cbbe": it.get("cbbe", ""),
            }
            n += 1
        except Exception as e:
            nt.log(f"[warn] could not read generated project {set_name}: {e}")
    mf["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
    nt.write_manifest(out_dir, mf)
    return n


def convert_bases(cfg: dict, bases: list[str], items_by_base: dict | None = None, progress=None, log=None):
    """Convert mesh bases with callback and write the manifest. Returns (made, failed, mapping)."""
    configure(cfg)
    mapping: dict[str, str] = {}
    errors: list[tuple[str, str]] = []
    n = len(bases)

    def on(i, total, base, setname, err, lines):
        if setname:
            mapping[base] = setname
        if err:
            errors.append((base, err))
        if progress:
            progress(i, total, base, setname, err, lines)
        elif log:
            for l in (lines or []):
                log(l)

    made, failed = tc.convert(bases, workers=1, on=on)
    _record_projects(cfg, mapping, items_by_base)
    return made, failed, mapping


def scan_cbbe(bases=None):
    """Filtered scan result for the GUI: pending plus converted-by-us records."""
    configure(nt.ensure_config(nt.load_config()))
    items = tc.scan()
    db = tc.load_db()
    out = []
    for it in items:
        if it.get("state") == "native":
            continue
        # only ours/known states; include pending and any built/done projects
        rec = db.get(it["set"])
        it["_ours"] = bool(rec and rec.get("method") == mp.METHOD)
        out.append(it)
    return out


def manifest_items(cfg: dict) -> dict:
    """Manifest items keyed by base.lower()."""
    return nt.load_manifest(nt.output_mod_dir(cfg)).get("items", {})


def is_converted(base: str, manifest: dict) -> bool:
    return base.lower() in manifest
