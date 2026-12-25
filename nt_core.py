# -*- coding: utf-8 -*-
"""Necoco Tailor core: scan UBE outfits, convert them into full Necoco projects.

Inspired by Desertravel's UBE Tailor (GPLv3).  Unlike UBE Tailor, this tool does
not convert CBBE/3BA to UBE: it starts from clothing that is already UBE and
gives it the full Necoco body slider set (including the community sliders and
the Necoco Match residuals) by transferring the Necoco body's slider deltas to
the outfit vertices (k-nearest neighbours / inverse-distance weighting).

Version 0.1.0 - 2026-12-24
"""
from __future__ import annotations

import copy
import hashlib
import importlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import types
import xml.etree.ElementTree as ET
from collections import OrderedDict
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Callable, Iterable, Optional

import numpy as np


VERSION = "0.1.0"
TOOL_DIR = Path(__file__).resolve().parent
LOG = print

GROUP_MAIN = "Necoco Auto Conversions"
EXTRA_GROUPS = ["UBE", "UBE Female"]
NEW_PREFIX = "Necoco Auto - "
OSD_MAGIC = b"\x00DSO"


# --------------------------------------------------------------------------
# defaults / configuration
# --------------------------------------------------------------------------
DEFAULT_CONFIG = {
    "mo2_dir": r"D:\SkyrimSE\iniRePather-Skyrim",
    "profile": "JueLunV6.1 -VC",
    "mods_dir": "",
    "mo2_ini": "",
    "output_mod": "Necoco Tailor Output",
    "group": GROUP_MAIN,
    "extra_groups": EXTRA_GROUPS,
    "body_mod": "Necoco Body for UBE 2.0 - Standalone Repack - Regular UBE Outfits, Gloves and Shoes Fit",
    "body_osp": "UBE SE 2.0 - Necoco Body.osp",
    "body_set": "UBE SE 2.0 - Necoco Body",
    "match_cutoff": 6.0,
    "knn_k": 8,
    "include_partial": True,
    "skip_hair": True,
    "enabled": True,
}


def set_logger(fn: Callable[[str], None]):
    global LOG
    LOG = fn


def log(msg: str = ""):
    try:
        LOG(msg)
    except Exception:
        print(msg)


def default_paths() -> tuple[Path, Path]:
    return TOOL_DIR / "settings.json", TOOL_DIR / "backups"


def load_config(path: Optional[str | Path] = None) -> dict:
    p = Path(path) if path else default_paths()[0]
    cfg = dict(DEFAULT_CONFIG)
    if p.exists():
        try:
            cfg.update(json.loads(p.read_text(encoding="utf-8-sig")))
        except Exception as e:
            log(f"[warn] settings.json invalid: {e}")
    if not cfg.get("mods_dir"):
        cfg["mods_dir"] = str(Path(cfg["mo2_dir"]) / "mods")
    return cfg


def save_config(cfg: dict, path: Optional[str | Path] = None) -> Path:
    p = Path(path) if path else default_paths()[0]
    data = {k: cfg[k] for k in DEFAULT_CONFIG if k in cfg}
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


# --------------------------------------------------------------------------
# MO2 environment
# --------------------------------------------------------------------------
def _ini_get(text: str, key: str) -> str:
    m = re.search(r"(?im)^\s*" + re.escape(key) + r"\s*=\s*(.*?)\s*$", text)
    if not m:
        return ""
    v = m.group(1).strip()
    m2 = re.match(r"@ByteArray\((.*)\)$", v)
    if m2:
        v = m2.group(1)
    return v.replace("\\\\", "\\")


def autodetect_mo2() -> tuple[str, str]:
    """Find the MO2 instance whose game path has ModOrganizer.exe next to it."""
    base = Path(os.environ.get("LOCALAPPDATA", "")) / "ModOrganizer"
    if base.is_dir():
        for ini in sorted(base.glob("*/ModOrganizer.ini")):
            try:
                text = ini.read_text(encoding="utf-8-sig", errors="replace")
                gp = _ini_get(text, "gamePath")
                prof = _ini_get(text, "selected_profile")
                if not gp:
                    continue
                root = Path(gp)
                if root.name.lower() == "stockgame":
                    root = root.parent
                if (root / "ModOrganizer.exe").is_file() and (root / "profiles").is_dir():
                    if prof and (root / "profiles" / prof).is_dir():
                        return str(root), prof
            except Exception:
                pass
    return "", ""


def ensure_config(cfg: dict) -> dict:
    if not Path(cfg.get("mo2_dir", "")).is_dir():
        root, prof = autodetect_mo2()
        if root:
            cfg["mo2_dir"], cfg["profile"] = root, prof
    if not cfg.get("mods_dir"):
        cfg["mods_dir"] = str(Path(cfg["mo2_dir"]) / "mods")
    return cfg


def list_profiles(mo2_dir: str | Path) -> list[str]:
    d = Path(mo2_dir) / "profiles"
    if not d.is_dir():
        return []
    return sorted([p.name for p in d.iterdir() if p.is_dir()], key=lambda s: s.lower())


def active_mods(cfg: dict) -> list[str]:
    """Active mod names from the profile's modlist.txt, in MO2 priority order."""
    ml = Path(cfg["mo2_dir"]) / "profiles" / cfg["profile"] / "modlist.txt"
    if not ml.exists():
        raise FileNotFoundError(f"modlist.txt not found: {ml}")
    out: list[str] = []
    for line in ml.read_text(encoding="utf-8-sig").splitlines():
        if line.startswith("+"):
            out.append(line[1:])
    return out


def mo2_running() -> bool:
    try:
        cp = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq ModOrganizer.exe", "/NH"],
            capture_output=True, text=True, timeout=10,
        )
        return "ModOrganizer.exe" in (cp.stdout or "")
    except Exception:
        return False


def try_enable_output_mod(cfg: dict) -> tuple[bool, str]:
    """Insert +<output mod> at the top of the selected profile's modlist."""
    out_name = cfg["output_mod"]
    ml = Path(cfg["mo2_dir"]) / "profiles" / cfg["profile"] / "modlist.txt"
    if not ml.exists():
        return False, f"modlist not found: {ml}"
    if mo2_running():
        return False, "MO2 正在运行：请关闭 MO2 后在工具里点“启用输出模组”，或在 MO2 里手动启用它并置顶。"
    text = ml.read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    if f"+{out_name}" in lines:
        return True, f"输出模组已在 modlist 中启用：+{out_name}"
    # remove any disabled copy, then insert after the header lines
    lines = [ln for ln in lines if ln not in (f"-{out_name}", f"+{out_name}")]
    pos = 0
    while pos < len(lines) and (lines[pos].startswith("#") or not lines[pos].strip()):
        pos += 1
    lines.insert(pos, f"+{out_name}")
    _, bdir = default_paths()
    bdir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ml, bdir / f"modlist before {out_name} {time.strftime('%Y%m%d-%H%M%S')}.txt")
    ml.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
    return True, f"已在 modlist 顶部启用 +{out_name}（已备份原 modlist）"


# --------------------------------------------------------------------------
# paths / names / OSD helpers
# --------------------------------------------------------------------------
def safe_name(s: str) -> str:
    return re.sub(r'[<>:"/\\|?*]', "_", s).strip(" .") or "set"


def short_hash(s: str, n: int = 8) -> str:
    return hashlib.sha1(s.encode("utf-8")).hexdigest()[:n]


def read_osd(path: str | Path, nverts: int, wanted: Optional[set[str]] = None) -> dict[str, np.ndarray]:
    """Read a BodySlide .osd into {entry_name: dense float32 (nverts,3)}.

    Only requested entries are densified when `wanted` is given (fast and
    memory-light for the big Necoco body OSD).
    """
    out: dict[str, np.ndarray] = {}
    with open(path, "rb") as f:
        magic = f.read(4)
        if magic not in (b"\x00DSO", b"OSD\x00"):
            raise ValueError(f"not an OSD file: {path}")
        _ver, count = struct.unpack("<II", f.read(8))
        for _ in range(count):
            nlen = f.read(1)[0]
            name = f.read(nlen).decode("utf-8", "replace")
            (nd,) = struct.unpack("<H", f.read(2))
            raw = f.read(14 * nd)
            if wanted is not None and name not in wanted:
                continue
            rec = np.frombuffer(raw, dtype=np.dtype([("i", "<u2"), ("d", "<f4", 3)]))
            d = np.zeros((nverts, 3), dtype=np.float32)
            if nd:
                d[rec["i"]] = rec["d"]
            out[name] = d
    return out


def write_osd(path: str | Path, entries: Iterable[tuple[str, np.ndarray, np.ndarray]]) -> int:
    """Write [(name, indices uint16, diffs float32 Nx3)] to a BodySlide .osd."""
    entries = list(entries)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        f.write(OSD_MAGIC + struct.pack("<II", 1, len(entries)))
        for name, idx, diff in entries:
            nb = name.encode("utf-8")
            if len(nb) > 255:
                raise ValueError("OSD entry name too long")
            idx = np.asarray(idx, dtype=np.uint16)
            diff = np.asarray(diff, dtype=np.float32)
            f.write(struct.pack("<B", len(nb)) + nb + struct.pack("<H", len(idx)))
            rec = np.zeros(len(idx), dtype=np.dtype([("i", "<u2"), ("d", "<f4", 3)]))
            rec["i"], rec["d"] = idx, diff
            f.write(rec.tobytes())
    return len(entries)


# --------------------------------------------------------------------------
# PyNifly / kNN
# --------------------------------------------------------------------------
def _find_pynifly() -> Optional[Path]:
    cands = [
        Path(os.environ.get("NECOCO_TAILOR_PYNIFLY", "")),
        TOOL_DIR / "pynifly",
        Path(r"D:\ttt\Ultimate UBE Conversion Tool 0.3.5-beta\pynifly"),
        Path(r"D:\DeepSeekWorkingZone\ubetailor-src\pynifly"),
    ]
    for p in cands:
        if p and (p / "io_scene_nifly" / "pyn" / "pynifly.py").exists():
            return p
    return None


_NIF_CLASS = None
_CKDTree = None


def _load_nif_backend():
    global _NIF_CLASS, _CKDTree
    if _NIF_CLASS is not None:
        return
    pyn = _find_pynifly()
    if pyn is None:
        raise ImportError("PyNifly not found. Put its io_scene_nifly folder in 'pynifly' next to this tool.")
    if str(pyn) not in sys.path:
        sys.path.insert(0, str(pyn))
    pkg = types.ModuleType("io_scene_nifly")
    pkg.__path__ = [os.path.join(str(pyn), "io_scene_nifly")]
    sys.modules.setdefault("io_scene_nifly", pkg)
    for sub in ("osd", "tri"):
        m = types.ModuleType("io_scene_nifly." + sub)
        m.__path__ = [os.path.join(pkg.__path__[0], sub)]
        sys.modules.setdefault("io_scene_nifly." + sub, m)
    from io_scene_nifly.pyn.pynifly import NifFile  # type: ignore
    _NIF_CLASS = NifFile
    try:
        import scipy
        sp = sys.modules.get("scipy.spatial")
        if sp is None:
            sp = types.ModuleType("scipy.spatial")
            sp.__path__ = [os.path.join(os.path.dirname(scipy.__file__), "spatial")]
            sys.modules["scipy.spatial"] = sp
        _CKDTree = importlib.import_module("scipy.spatial._ckdtree").cKDTree
    except Exception:
        _CKDTree = None


def nif_shape_verts(path: str | Path) -> OrderedDict[str, np.ndarray]:
    _load_nif_backend()
    n = _NIF_CLASS(str(path))
    out: OrderedDict[str, np.ndarray] = OrderedDict()
    for s in n.shapes:
        out[str(s.name)] = np.asarray(s.verts, dtype=np.float64)
    return out


def knn(points: np.ndarray, queries: np.ndarray, k: int = 8) -> tuple[np.ndarray, np.ndarray]:
    _load_nif_backend()
    points = np.asarray(points, dtype=np.float64)
    queries = np.asarray(queries, dtype=np.float64)
    k = max(1, min(k, len(points)))
    if _CKDTree is not None and len(points) > k and len(queries):
        d, i = _CKDTree(points).query(queries, k=k, workers=-1)
        if k == 1:
            d, i = d[:, None], i[:, None]
        return d, i.astype(np.int64)
    # numpy fallback, chunked
    pn = (points ** 2).sum(1)
    D = np.empty((len(queries), k), dtype=np.float64)
    I = np.empty((len(queries), k), dtype=np.int64)
    for s in range(0, len(queries), 1024):
        q = queries[s:s + 1024]
        d2 = (q ** 2).sum(1)[:, None] + pn[None, :] - 2.0 * q @ points.T
        np.maximum(d2, 0, out=d2)
        idx = np.argpartition(d2, k - 1, axis=1)[:, :k] if k > 1 else d2.argmin(1)[:, None]
        dd = np.take_along_axis(d2, idx, 1)
        order = dd.argsort(1)
        I[s:s + 1024] = np.take_along_axis(idx, order, 1)
        D[s:s + 1024] = np.sqrt(np.take_along_axis(dd, order, 1))
    return D, I


# --------------------------------------------------------------------------
# target Necoco body
# --------------------------------------------------------------------------
@dataclass
class TargetSlider:
    name: str
    attrs: dict
    delta: np.ndarray  # (nbody,3) float32, zero if no data
    source: str = ""


class BodyRef:
    """The effective Necoco body: base sliders + Outfit Match Auto add-on."""

    def __init__(self, target_osp_path: str | Path, log=log):
        self.osp_path = Path(target_osp_path)
        self.log = log
        root = ET.parse(self.osp_path).getroot()
        base = root.find("SliderSet")
        addon = root.find("SliderSetAddOn")
        if base is None:
            raise ValueError(f"no SliderSet in {self.osp_path}")
        self.folder = (base.findtext("DataFolder") or "").strip()
        self.source_file = (base.findtext("SourceFile") or "").strip()
        self.shape_dir = self.osp_path.parent.parent / "ShapeData" / self.folder
        nif_path = self.shape_dir / self.source_file
        if not nif_path.exists():
            raise FileNotFoundError(f"Necoco body NIF not found: {nif_path}")
        shapes = nif_shape_verts(nif_path)
        # the body project has one body shape (BaseShape).  Use the OSP Shape target
        shape_el = base.find("Shape")
        self.shape_name = (shape_el.get("target") if shape_el is not None else "BaseShape") or "BaseShape"
        if self.shape_name not in shapes:
            self.shape_name = next(iter(shapes))
        self.verts = shapes[self.shape_name].astype(np.float32)
        self.n = len(self.verts)

        # which base sliders does the add-on hide (old Match residuals replaced by Auto)?
        hidden_inherited: set[str] = set()
        base_names = {sl.get("name", "") for sl in base.findall("Slider")}
        if addon is not None:
            base_hidden = {sl.get("name", ""): sl.get("hidden") == "true" for sl in base.findall("Slider")}
            for sl in addon.findall("Slider"):
                name = sl.get("name", "")
                # Old Necoco Match sliders are hidden by the add-on (base shows them);
                # the Auto sliders replace them.  Other hidden base sliders stay.
                if name in base_names and sl.get("hidden") == "true" and not base_hidden.get(name, False):
                    hidden_inherited.add(name)

        # collect effective sliders: base minus replaced hidden, plus add-on's own new sliders
        raw: list[tuple[ET.Element, bool]] = []
        for sl in base.findall("Slider"):
            if sl.get("name") in hidden_inherited:
                continue
            raw.append((sl, False))
        if addon is not None:
            for sl in addon.findall("Slider"):
                if sl.get("name") in base_names or sl.get("inherited") == "true":
                    continue
                raw.append((sl, True))

        # read referenced OSDs lazily, wanted entries only
        osd_cache: dict[Path, dict[str, np.ndarray]] = {}
        wanted_by_file: dict[Path, set[str]] = {}
        resolved: list[tuple[ET.Element, bool, Optional[Path], str]] = []
        for sl, from_addon in raw:
            data = sl.find("Data")
            fpath, ename = self._resolve_data(data)
            resolved.append((sl, from_addon, fpath, ename))
            if fpath is not None and ename:
                wanted_by_file.setdefault(fpath, set()).add(ename)
        for fpath, wanted in wanted_by_file.items():
            try:
                osd_cache[fpath] = read_osd(fpath, self.n, wanted=wanted)
            except Exception as e:
                self.log(f"[warn] target OSD unreadable {fpath.name}: {e}")
                osd_cache[fpath] = {}

        self.sliders: OrderedDict[str, TargetSlider] = OrderedDict()
        for sl, from_addon, fpath, ename in resolved:
            name = sl.get("name", "")
            attrs = dict(sl.attrib)
            if attrs.get("name"):
                attrs.pop("name", None)
            delta = None
            if fpath is not None and ename and fpath in osd_cache and ename in osd_cache[fpath]:
                delta = osd_cache[fpath][ename]
            if delta is None:
                if not from_addon:
                    # a slider without data on the reference shape cannot be transferred
                    continue
                delta = np.zeros((self.n, 3), dtype=np.float32)
            self.sliders[name] = TargetSlider(name=name, attrs=attrs, delta=delta,
                                               source=(fpath.name + "\\" + ename) if fpath else "")
        self.names = list(self.sliders)
        self.necoco_names = [n for n in self.names if "Necoco" in n or n == "TIANTIANQUAN"]
        self.auto_names = [n for n in self.names if n.endswith(" Auto")]
        self.delta_max = {
            n: float(np.abs(s.delta).max()) for n, s in self.sliders.items() if np.abs(s.delta).max() > 0
        }

    def _resolve_data(self, data: Optional[ET.Element]) -> tuple[Optional[Path], str]:
        if data is None or not (data.text or "").strip():
            return None, ""
        text = data.text.strip()
        if "\\" in text:
            fname, ename = text.rsplit("\\", 1)
        else:
            fname, ename = text, data.get("name", "")
        p = Path(fname)
        cands = []
        if p.is_absolute():
            cands.append(p)
        else:
            cands.append(self.shape_dir / fname)
            cands.append(self.shape_dir.parent / fname)
        for c in cands:
            if c.exists():
                return c, ename
        return None, ename


def find_body_project(cfg: dict, mods: list[str]) -> Path:
    """Locate the configured Necoco body OSP in the active mods (or output)."""
    mods_dir = Path(cfg["mods_dir"])
    candidates: list[Path] = []
    body_mod = cfg.get("body_mod", "")
    if body_mod:
        mod_dir = mods_dir / body_mod
        candidates += list(mod_dir.glob(f"CalienteTools/BodySlide/SliderSets/{cfg['body_osp']}"))
        candidates += list(mod_dir.glob(f"CalienteTools/Bodyslide/SliderSets/{cfg['body_osp']}"))
    if not candidates:
        for m in mods:
            d = mods_dir / m
            candidates += list(d.glob(f"CalienteTools/BodySlide/SliderSets/{cfg['body_osp']}"))
            candidates += list(d.glob(f"CalienteTools/Bodyslide/SliderSets/{cfg['body_osp']}"))
    for p in candidates:
        try:
            root = ET.parse(p).getroot()
            if root.find("SliderSet") is not None:
                return p
        except Exception:
            continue
    raise FileNotFoundError(f"Necoco body project '{cfg['body_osp']}' not found in active mods.")


# --------------------------------------------------------------------------
# scanning outfit sets
# --------------------------------------------------------------------------
@dataclass
class OutfitItem:
    key: str
    mod: str
    osp_path: str
    set_name: str
    folder: str
    source_file: str
    output_path: str
    output_file: str
    shapes: list[str] = field(default_factory=list)
    n_sliders: int = 0
    n_necoco: int = 0
    n_match: int = 0
    missing: int = 0
    missing_names: list[str] = field(default_factory=list)
    status: str = "pending"
    note: str = ""
    source_nif: str = ""

    @property
    def output_rel(self) -> str:
        p = self.output_path.replace("/", "\\").strip("\\")
        if p.lower().startswith("meshes\\"):
            return p
        return "meshes\\" + p


_SKIP_PATH = re.compile(r"(?i)^(?:meshes[\\/])?\\?!?ube[\\/](body|feet|hands)(?:[\\/]|$)")
_HAIR_RX = re.compile(r"(?i)(hair|collision|ks hairdos|brow|lash)")
_SHAPE_VIRTUAL_RX = re.compile(r"(?i)^(virtual|collision|ignoreme)")


def _norm_path(s: str) -> str:
    return (s or "").replace("/", "\\").strip().strip("\\")


def _is_ube_like(set_el: ET.Element) -> bool:
    for sl in set_el.findall("Slider"):
        n = sl.get("name", "")
        if "n|p" in n or "p|n" in n:
            return True
    for sh in set_el.findall("Shape"):
        if "ube" in (sh.get("DataFolder") or "").lower():
            return True
    ri = set_el.find("ReferenceInfo")
    if ri is not None and "ube" in ((ri.get("ProjectFile") or "") + " " + (ri.get("ProjectName") or "")).lower():
        return True
    return False


def build_shape_index(cfg: dict, mods: list[str]) -> dict[tuple[str, str], Path]:
    """(DataFolder.lower(), SourceFile.lower()) -> source NIF path (highest priority)."""
    idx: dict[tuple[str, str], Path] = {}
    mods_dir = Path(cfg["mods_dir"])
    for m in mods:
        mod_dir = mods_dir / m
        for base in ("CalienteTools/BodySlide/ShapeData", "CalienteTools/Bodyslide/ShapeData"):
            sd = mod_dir / base
            if not sd.is_dir():
                continue
            for folder in sd.iterdir():
                if not folder.is_dir():
                    continue
                key0 = folder.name.lower()
                for f in folder.iterdir():
                    if f.is_file() and f.suffix.lower() == ".nif":
                        idx.setdefault((key0, f.name.lower()), f)
    return idx


def scan_outfits(cfg: dict, body: BodyRef, mods: list[str],
                 progress: Optional[Callable[[int, int, str], None]] = None) -> list[OutfitItem]:
    mods_dir = Path(cfg["mods_dir"])
    out_mod = (cfg.get("output_mod") or "").lower()
    target_names = set(body.names)
    seen_sets: set[str] = set()
    items: list[OutfitItem] = []
    # count files for progress
    osp_files: list[tuple[str, Path]] = []
    for m in mods:
        if m.lower() == out_mod:
            continue
        md = mods_dir / m
        for base in ("CalienteTools/BodySlide/SliderSets", "CalienteTools/Bodyslide/SliderSets"):
            sd = md / base
            if not sd.is_dir():
                continue
            for p in sorted(sd.glob("*.osp")):
                osp_files.append((m, p))
    total = len(osp_files)
    skipped = 0
    for idx, (m, p) in enumerate(osp_files, 1):
        if progress and (idx % 25 == 0 or idx == total):
            progress(idx, total, p.name)
        try:
            root = ET.parse(p).getroot()
        except Exception:
            skipped += 1
            continue
        for ss in root.findall("SliderSet"):
            name = (ss.get("name") or "").strip()
            if not name or name.startswith(NEW_PREFIX):
                continue
            if name in seen_sets:
                continue
            outpath = _norm_path(ss.findtext("OutputPath") or "")
            outfile = (ss.findtext("OutputFile") or "").strip()
            folder = (ss.findtext("DataFolder") or "").strip()
            srcfile = (ss.findtext("SourceFile") or "").strip()
            if not (outpath and outfile and folder and srcfile):
                continue
            lowout = outpath.lower()
            if lowout.startswith("meshes\\!ube\\body") or lowout.startswith("meshes\\!ube\\feet") or \
               lowout.startswith("meshes\\!ube\\hands") or outpath.lower() in ("!ube\\body", "!ube\\feet", "!ube\\hands"):
                continue
            if "femalebody_tangent" in outfile.lower() or "femalefeet_tangent" in outfile.lower() or \
               "femalehands_tangent" in outfile.lower():
                continue
            if folder.lower().startswith("ube se 2.0 - necoco") or "ref" in folder.lower() and "template" in str(p).lower():
                continue
            if "ref" == folder.lower()[:3] and "template" in str(p).lower():
                continue
            if "reftemplates" in str(p).lower():
                continue
            shapes_el = ss.findall("Shape")
            shapes = [(s.get("target") or s.text or "").strip() for s in shapes_el]
            shapes = [s for s in shapes if s]
            if not shapes:
                continue
            if not _is_ube_like(ss):
                continue
            if cfg.get("skip_hair", True) and _HAIR_RX.search(name + " " + p.name):
                continue
            # skip pure helper/virtual sets
            real_shapes = [s for s in shapes if not _SHAPE_VIRTUAL_RX.match(s)]
            if not real_shapes:
                continue
            all_names = [sl.get("name", "") for sl in ss.findall("Slider")]
            n_match = sum(1 for n in all_names if "Necoco Match" in n or n.endswith(" Auto"))
            n_necoco = sum(1 for n in all_names if ("Necoco" in n or n == "TIANTIANQUAN") and n not in target_names)
            existing = set(all_names)
            missing_names = [n for n in body.names if n not in existing]
            missing = len(missing_names)
            n_necoco_all = sum(1 for n in all_names if "Necoco" in n or n == "TIANTIANQUAN")
            if missing == 0:
                status = "ready"
            elif n_necoco_all == 0:
                status = "ube-only"
            else:
                status = "partial"
            item = OutfitItem(
                key=short_hash(f"{m}|{name}|{p}"),
                mod=m, osp_path=str(p), set_name=name, folder=folder, source_file=srcfile,
                output_path=outpath, output_file=outfile, shapes=shapes,
                n_sliders=len(all_names), n_necoco=n_necoco_all, n_match=n_match,
                missing=missing, missing_names=missing_names, status=status,
            )
            seen_sets.add(name)
            items.append(item)
    order = {m: i for i, m in enumerate(mods)}
    items.sort(key=lambda x: (order.get(x.mod, 9999), x.set_name.lower()))
    return items


def item_source_nif(item: OutfitItem, shape_index: dict[tuple[str, str], Path]) -> Optional[Path]:
    return shape_index.get((item.folder.lower(), item.source_file.lower()))


# --------------------------------------------------------------------------
# conversion
# --------------------------------------------------------------------------
def _target_slider_attrs(s: TargetSlider) -> dict:
    # BodySlide slider attributes; do not include data refs
    a = dict(s.attrs)
    a["name"] = s.name
    return a


def _append_slider_element(set_el: ET.Element, ts: TargetSlider, data_entries: list[tuple[str, str]]):
    attrs = _target_slider_attrs(ts)
    order = ["name", "invert", "small", "big", "hidden", "zap", "toggle", "uv", "noAutoConform"]
    extra = {k: v for k, v in attrs.items() if k not in order}
    sl = ET.SubElement(set_el, "Slider")
    for k in order:
        if k in attrs and attrs[k] is not None:
            sl.set(k, str(attrs[k]))
    for k in sorted(extra):
        if attrs[k] is not None:
            sl.set(k, str(attrs[k]))
    return sl


def convert_item(item: OutfitItem, body: BodyRef, cfg: dict,
                 out_mod_dir: Path, shape_index: dict[tuple[str, str], Path],
                 redo: bool = False, log=log) -> dict:
    """Convert one SliderSet into a new full-Necoco project in the output mod."""
    t0 = time.time()
    group = cfg.get("group", GROUP_MAIN)
    base_folder = safe_name(NEW_PREFIX + item.set_name)
    # keep folder names reasonably short for Windows paths
    if len(base_folder) > 100:
        base_folder = base_folder[:90] + "_" + short_hash(item.set_name)
    new_set = NEW_PREFIX + item.set_name
    # make unique if duplicate set name in output
    existing_osp = out_mod_dir / "CalienteTools/BodySlide/SliderSets" / (base_folder + ".osp")
    if existing_osp.exists() and not redo:
        raise RuntimeError(f"output project already exists: {existing_osp} (use redo=True to replace)")
    src_nif = item_source_nif(item, shape_index)
    if src_nif is None:
        raise FileNotFoundError(f"source NIF not found: {item.folder}\\{item.source_file}")

    osp_root = ET.parse(item.osp_path).getroot()
    src_set = None
    for ss in osp_root.findall("SliderSet"):
        if (ss.get("name") or "").strip() == item.set_name:
            src_set = ss
            break
    if src_set is None:
        raise ValueError(f"SliderSet {item.set_name!r} not found in {item.osp_path}")
    new_root = ET.Element("SliderSetInfo", {"version": osp_root.get("version", "1")})
    set_el = copy.deepcopy(src_set)
    set_el.set("name", new_set)
    # keep DataFolder/SourceFile/OutputPath/OutputFile exactly: existing slider data paths
    # (relative to DataFolder) stay valid; the output mod merges its ShapeData folder with
    # the original mod in MO2.  A copied NIF and a new unique OSD are added there.
    new_root.append(set_el)

    # read outfit shape vertices
    nif_shapes = nif_shape_verts(src_nif)
    shape_targets = [(s.get("target") or s.text or "").strip() for s in set_el.findall("Shape")]
    shape_targets = [s for s in shape_targets if s]
    work_shapes: list[tuple[str, np.ndarray]] = []
    for sn in shape_targets:
        if sn in nif_shapes:
            work_shapes.append((sn, nif_shapes[sn].astype(np.float64)))
        else:
            log(f"   [warn] shape {sn!r} missing in {src_nif.name}; skipped for added sliders")
    if not work_shapes:
        raise ValueError("no outfit shapes could be read from the source NIF")

    existing = {sl.get("name", "") for sl in set_el.findall("Slider")}
    target_to_add = [body.sliders[n] for n in body.names if n not in existing]
    if not target_to_add:
        raise ValueError("this set already has every target Necoco slider")

    cutoff = float(cfg.get("match_cutoff", 6.0))
    k = int(cfg.get("knn_k", 8))
    osd_name = "NT_" + short_hash(item.key + "|" + item.set_name) + ".osd"
    osd_entries: list[tuple[str, np.ndarray, np.ndarray]] = []
    data_by_slider: dict[str, list[tuple[str, str]]] = {ts.name: [] for ts in target_to_add}
    shape_stats: list[dict] = []
    for si, (sn, sv) in enumerate(work_shapes):
        ns = len(sv)
        if ns > 65535:
            log(f"   [warn] shape {sn!r} has {ns} vertices (>65535); OSD cannot store its deltas - skipped")
            continue
        exact = (sn == body.shape_name and ns == body.n)
        if exact:
            dist = np.zeros(ns, dtype=np.float64)
            I = None
            w = None
        else:
            d, I = knn(body.verts, sv, k=k)
            d0 = d[:, 0]
            dist = d0
            w = 1.0 / (d ** 2 + 1e-4)
            w /= w.sum(1, keepdims=True)
        near = np.ones(ns, dtype=bool) if exact else (dist <= cutoff)
        if not near.any():
            shape_stats.append({"shape": sn, "verts": ns, "moved": 0, "note": "far from body (>cutoff)"})
            continue
        moved_count = 0
        for ti, ts in enumerate(target_to_add):
            if exact:
                diff = ts.delta.astype(np.float64)
            else:
                # weighted average of the body's per-vertex deltas
                dw = ts.delta[I].astype(np.float64)  # (ns,k,3)
                diff = (dw * w[..., None]).sum(1)
                diff[~near] = 0.0
            mag = np.abs(diff).max(1)
            keep = np.nonzero((mag > 1e-4) & near)[0]
            if len(keep) == 0:
                continue
            entry_name = f"NT{si:02d}_{ti:03d}"
            idx = keep.astype(np.uint16)
            vals = diff[keep].astype(np.float32)
            osd_entries.append((entry_name, idx, vals))
            data_by_slider[ts.name].append((entry_name, sn))
            moved_count += len(keep)
        shape_stats.append({"shape": sn, "verts": ns, "moved": moved_count, "exact": exact})

    if not osd_entries:
        raise ValueError("no target slider has any effect on this outfit (all shapes far from the body)")

    # append new sliders to the copied SliderSet
    added_names: list[str] = []
    for ts in target_to_add:
        entries = data_by_slider.get(ts.name) or []
        if not entries:
            continue
        sl = _append_slider_element(set_el, ts, entries)
        for entry_name, target in entries:
            d = ET.SubElement(sl, "Data", {
                "name": entry_name,
                "target": target,
                "local": "true",
            })
            d.text = osd_name + "\\" + entry_name
        added_names.append(ts.name)

    # write output project files
    bs_dir = out_mod_dir / "CalienteTools/BodySlide"
    shape_out = bs_dir / "ShapeData" / item.folder
    shape_out.mkdir(parents=True, exist_ok=True)
    (bs_dir / "SliderSets").mkdir(parents=True, exist_ok=True)
    # copy the source NIF (once, same filename); output mod overrides/merges with the original
    nif_out = shape_out / item.source_file
    if not nif_out.exists() or nif_out.read_bytes() != src_nif.read_bytes():
        shutil.copy2(src_nif, nif_out)
    osd_out = shape_out / osd_name
    write_osd(osd_out, osd_entries)
    ET.indent(new_root, space="    ")
    tree = ET.ElementTree(new_root)
    tree.write(existing_osp, encoding="utf-8", xml_declaration=True)
    # ElementTree writes a lowercase encoding declaration? it writes standard; fine.

    # group membership
    write_group(out_mod_dir, new_set, cfg)

    # record manifest
    mf = load_manifest(out_mod_dir)
    rec = {
        "version": VERSION,
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "key": item.key,
        "mod": item.mod,
        "source_osp": item.osp_path,
        "source_set": item.set_name,
        "new_set": new_set,
        "new_osp": str(existing_osp.relative_to(out_mod_dir)),
        "new_osd": str(osd_out.relative_to(out_mod_dir)),
        "new_nif": str(nif_out.relative_to(out_mod_dir)),
        "data_folder": item.folder,
        "source_nif": str(src_nif),
        "output_path": item.output_path,
        "output_file": item.output_file,
        "original_sliders": item.n_sliders,
        "added_sliders": len(added_names),
        "added_names": added_names,
        "target_sliders": len(body.names),
        "shapes": [{"name": s["shape"], "verts": s["verts"], "moved": s["moved"]} for s in shape_stats],
        "osd_entries": len(osd_entries),
        "seconds": round(time.time() - t0, 2),
    }
    mf["items"][item.key] = rec
    mf["updated"] = rec["time"]
    write_manifest(out_mod_dir, mf)
    log(f"   -> {new_set}: +{len(added_names)} sliders, {len(osd_entries)} OSD entries, "
        f"{len(work_shapes)} shapes, {rec['seconds']} s")
    return rec


def write_group(out_mod_dir: Path, member: str, cfg: dict):
    """Add `member` to our group and the preset groups (UBE, UBE Female)."""
    group = cfg.get("group", GROUP_MAIN)
    extras = list(cfg.get("extra_groups") or EXTRA_GROUPS)
    groups = [group] + [g for g in extras if g != group]
    gp = out_mod_dir / "CalienteTools/BodySlide/SliderGroups" / (safe_name(group) + ".xml")
    gp.parent.mkdir(parents=True, exist_ok=True)
    existing: dict[str, set[str]] = {}
    if gp.exists():
        try:
            r = ET.parse(gp).getroot()
            for g in r.findall("Group"):
                existing[g.get("name", "")] = {m.get("name", "") for m in g.findall("Member")}
        except Exception:
            existing = {}
    root = ET.Element("SliderGroups")
    for g in groups:
        ge = ET.SubElement(root, "Group", {"name": g})
        members = set(existing.get(g, set()))
        members.add(member)
        for m in sorted(members, key=str.lower):
            ET.SubElement(ge, "Member", {"name": m})
    ET.indent(root, space="    ")
    ET.ElementTree(root).write(gp, encoding="utf-8", xml_declaration=True)


def manifest_path(out_mod_dir: Path) -> Path:
    return out_mod_dir / "necoco_tailor_manifest.json"


def load_manifest(out_mod_dir: Path) -> dict:
    p = manifest_path(out_mod_dir)
    if p.exists():
        try:
            d = json.loads(p.read_text(encoding="utf-8-sig"))
            if isinstance(d, dict) and "items" in d:
                return d
        except Exception:
            pass
    return {"version": VERSION, "items": {}, "created": time.strftime("%Y-%m-%d %H:%M:%S")}


def write_manifest(out_mod_dir: Path, mf: dict):
    out_mod_dir.mkdir(parents=True, exist_ok=True)
    manifest_path(out_mod_dir).write_text(json.dumps(mf, ensure_ascii=False, indent=2), encoding="utf-8")


def output_mod_dir(cfg: dict) -> Path:
    return Path(cfg["mods_dir"]) / cfg["output_mod"]


def scan_converted(cfg: dict, body: BodyRef, mods: list[str]) -> tuple[list[OutfitItem], dict]:
    items = scan_outfits(cfg, body, mods)
    out_dir = output_mod_dir(cfg)
    mf = load_manifest(out_dir)
    done_keys = set(mf.get("items", {}))
    for it in items:
        if it.key in done_keys:
            it.status = "converted"
            it.note = "Necoco Tailor 已转换"
    return items, mf


# --------------------------------------------------------------------------
# BodySlide build helpers (optional; only when running inside MO2 VFS)
# --------------------------------------------------------------------------
def find_bodyslide(cfg: dict, mods: list[str]) -> Optional[Path]:
    # Inside MO2's VFS, BodySlide is normally started through the virtual
    # StockGame\Data path.  Its "executable directory" then is the merged
    # virtual CalienteTools\BodySlide (that is how it sees every mod's OSPs).
    # Spawning the physical mod exe path would make it look only at the
    # BodySlide mod's own, nearly empty, folder - so prefer the virtual path.
    vpath = Path(cfg["mo2_dir"]) / "StockGame/Data/CalienteTools/BodySlide/BodySlide.exe"
    if vpath.exists():
        return vpath
    mods_dir = Path(cfg["mods_dir"])
    cands: list[Path] = []
    for m in mods:
        d = mods_dir / m
        cands += list(d.glob("CalienteTools/BodySlide/BodySlide.exe"))
        cands += list(d.glob("CalienteTools/BodySlide/BodySlide x64.exe"))
    if not cands:
        return None
    # prefer the standard GUI exe (the one MO2 is configured to run)
    cands.sort(key=lambda p: (p.name.lower() != "bodyslide.exe", len(str(p))))
    return cands[0]


def vfs_ready(cfg: dict) -> bool:
    """True when the tool process can see the mods through MO2's virtual data folder."""
    data = Path(cfg["mo2_dir"]) / "StockGame/Data/CalienteTools/BodySlide/SliderSets"
    if not data.is_dir():
        return False
    # the target Necoco body OSP only exists in the mods, not in the physical StockGame data
    return (data / cfg["body_osp"]).exists()


def run_bodyslide_build(cfg: dict, mods: list[str], timeout: int = 1800) -> tuple[bool, str]:
    """Run BodySlide's command-line group build into the output mod."""
    if not vfs_ready(cfg):
        return False, ("当前工具不是从 MO2 启动的：看不到 MO2 虚拟文件系统，无法安全自动调用 BodySlide。\n"
                       "请在 MO2 里启动本工具（或把本工具加入 MO2 可执行程序），再点自动构建；"
                       "也可以直接去 BodySlide 的 Batch Build 里构建组 "
                       f"'{cfg.get('group', GROUP_MAIN)}'，然后回到本工具点“收集构建结果”。")
    exe = find_bodyslide(cfg, mods)
    if exe is None:
        return False, "找不到 BodySlide.exe（需在已启用的模组中安装 BodySlide and Outfit Studio）。"
    target = output_mod_dir(cfg)
    target.mkdir(parents=True, exist_ok=True)
    # BodySlide 6.2's wx command-line parser needs the option and value in one
    # argument ("--groupbuild=Name"); separate arguments make it treat
    # "--groupbuild" as an outfit name.
    args = [str(exe), "--groupbuild=" + cfg.get("group", GROUP_MAIN),
            "--preset=-Zeroed Sliders-", "--targetdir=" + str(target),
            "--trimorphs", "--quiet"]
    log("运行 BodySlide: " + " ".join(f'"{a}"' if " " in a else a for a in args[1:]))
    try:
        cp = subprocess.run(args, cwd=str(exe.parent), capture_output=True, text=True,
                            timeout=timeout, errors="replace")
    except subprocess.TimeoutExpired:
        return False, f"BodySlide 构建超时（{timeout}s）。"
    log(f"BodySlide exit={cp.returncode}")
    tail = ((cp.stdout or "") + "\n" + (cp.stderr or "")).strip()[-1500:]
    if tail:
        log(tail)
    if cp.returncode != 0:
        return False, f"BodySlide exit code {cp.returncode}。查看日志与 BodySlide Log_BS.txt。"
    built = list((target / "Meshes").rglob("*.tri")) if (target / "Meshes").is_dir() else []
    if not built:
        built = list(target.rglob("*.tri"))
    return (len(built) > 0), f"BodySlide 完成，在输出模组中找到 {len(built)} 个 TRI 文件。"


def collect_built_outputs(cfg: dict, mods: Optional[list[str]] = None) -> tuple[int, list[str]]:
    """Copy outputs that BodySlide wrote to another mod (e.g. 缓存文件-bodyslide/overwrite)
    into the output mod, so the output mod (at top priority) wins."""
    out_dir = output_mod_dir(cfg)
    mf = load_manifest(out_dir)
    if not mf.get("items"):
        return 0, ["没有转换清单，先转换。"]
    mods_dir = Path(cfg["mods_dir"])
    roots = [mods_dir / cfg["output_mod"], mods_dir / "缓存文件-bodyslide",
             Path(cfg["mo2_dir"]) / "overwrite", mods_dir]
    # BodySlide writes to the custom overwrite mod configured in MO2; include
    # all active mods as a fallback (some setups send output to the source mod).
    try:
        roots += [mods_dir / m for m in (mods or active_mods(cfg))]
    except Exception:
        pass
    copied = 0
    messages: list[str] = []
    for it in mf["items"].values():
        rel = _norm_path(it["output_path"])
        if rel.lower().startswith("meshes\\"):
            rel_inner = rel[len("meshes\\"):]
        else:
            rel_inner = rel
        base_rel = Path(rel_inner) / it["output_file"]
        targets = [str(base_rel) + "_0.nif", str(base_rel) + "_1.nif", str(base_rel) + ".tri"]
        for tr in targets:
            tp = out_dir / "Meshes" / tr
            src = None
            # look in the known BodySlide output mods / overwrite first
            for root in roots:
                for pref in ("Meshes", "meshes"):
                    cand = root / pref / tr
                    if cand.exists() and cand.resolve() != tp.resolve():
                        src = cand
                        break
                if src:
                    break
            if src is None:
                continue
            if not tp.exists() or tp.stat().st_mtime < src.stat().st_mtime:
                tp.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, tp)
                copied += 1
    if copied:
        messages.append(f"已把 {copied} 个构建文件复制到输出模组（置顶生效）。")
    else:
        messages.append("没有找到比输出模组更新的构建文件。请确认已在 BodySlide 中 Batch Build 组 "
                        f"'{cfg.get('group', GROUP_MAIN)}'。")
    return copied, messages


def remove_output_mod(cfg: dict, keep_backup: bool = True) -> tuple[bool, str]:
    """Disable + remove the output mod (converted projects)."""
    out_dir = output_mod_dir(cfg)
    ml = Path(cfg["mo2_dir"]) / "profiles" / cfg["profile"] / "modlist.txt"
    name = cfg["output_mod"]
    if mo2_running():
        return False, "MO2 正在运行；关闭 MO2 后再删除/禁用输出模组。"
    if ml.exists():
        _, bdir = default_paths()
        bdir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ml, bdir / f"modlist before removing {name} {time.strftime('%Y%m%d-%H%M%S')}.txt")
        lines = [ln for ln in ml.read_text(encoding="utf-8-sig").splitlines() if ln not in (f"+{name}", f"-{name}")]
        ml.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
    if out_dir.exists():
        if keep_backup:
            bdir = Path(cfg["mo2_dir"]).parent.parent / "backups" / "Necoco Tailor"
            # use tool backups folder instead of a drive-root guess
            _, bdir = default_paths()
            bdir.mkdir(parents=True, exist_ok=True)
            dest = bdir / f"{name} before removal {time.strftime('%Y%m%d-%H%M%S')}"
            shutil.move(str(out_dir), str(dest))
        else:
            shutil.rmtree(out_dir, ignore_errors=True)
    return True, f"已移除输出模组 {name}（备份保留）。"
