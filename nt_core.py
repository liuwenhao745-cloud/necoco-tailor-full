# -*- coding: utf-8 -*-
"""Necoco Tailor core: output manifest, BodySlide build/collect, and body unification.

The CBBE/3BA -> Necoco conversion itself is driven by full_bridge/ubecore; the
UBE 2.0 -> Necoco slider transfer (former Necoco Tailor 0.1.0) is implemented
here (wrapped by ube_bridge). This module owns the output-mod manifest,
BodySlide group build/collection, MO2 priority handling, and (since 0.2.0)
automatic generation and collection of the unified UBE Necoco naked body.

Version 0.6.3 - 2027-01-02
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

from i18n import choose as _choose, normalize_lang


# 0.4.0: adds the CBBE/3BA -> Necoco UniBoob (束胸) reference conversion mode.
# 0.5.0: adds UBE 2.0 -> Necoco UniBoob chest reshape (ube_uniboob.py); the
#        normal UBE slider-transfer path stays byte-identical for the NIF.
# 0.5.1: CBBE UniBoob now blends only the front chest toward the UniBoob target
#        (back/belly/body stay on normal Necoco), and CBBE conversions detect a
#        previously built UBE/Necoco mesh and fall back to the clean project source.
# 0.5.2: +Y is the bust side.  UniBoob front-chest blending and slider overrides
#        now actually flatten/keep flat the front bust under large presets;
#        added BaseShapes are binder-shaped too and old UniBoob records are
#        treated as pending for reconversion.
# 0.5.3: the body reference stays exactly on the ordinary Necoco body; only the
#        garment gets a gentler centre bridge.
# 0.5.4: remove inward X bridging that made the two centre garment panels cross
#        and fold under extreme presets; keep only the forward Y centre bridge.
# 0.5.5: body geometry/OSD stay unchanged; the garment uses the full 0.5.2
#        UniBoob binder plus a forward-only centre smoothing bridge, and
#        covered BaseShape chest vertices are hidden at build time.
# 0.6.0: the generated garment project stores the normal fit as its base and
#        exposes runtime sliders "Necoco UniBoob" (0-100, default 100 =
#        full 5.2 binder) and "Necoco UniBoob Smooth" (0-100, default 60).
# 0.6.1: covered BaseShape chest vertices are no longer statically zapped and
#        the body is never reshaped or hidden by UniBoob; the body keeps its
#        original chest at every slider value.
# 0.6.2: the garment's binder base is the Necoco UniBoob slider (0 = ordinary fit,
#        100 = 5.2 binder); the outer bust follows the body's chest growth while the
#        front centre is lifted by it, so the binder stays flat and covers the bust;
#        the three garment sliders default to 0 (no preset values); and the UniBoob
#        body is never statically removed, so no body part goes missing (where the
#        body pokes through it stays visible).
# 0.6.3: high-heel footwear: when the full HiHeelz_CBBE foot does not fit the source
#        3BA feet, fit a partial heel height (20%-95%) so UBE feet and heeled shoes
#        stay aligned.  Re-convert old projects before rebuilding and collecting.
# The unified-body fingerprint keeps the 0.2.0 format tag so upgrading the tool
# does not invalidate an already prepared/built unified body.
VERSION = "0.6.3"
# Bumped whenever a UniBoob conversion changes what the generated project
# contains.  Older UniBoob records are then treated as pending so they are
# reconverted instead of silently keeping the old geometry/slider data.
UNIBOOB_VERSION = 8
TOOL_DIR = Path(__file__).resolve().parent
LOG = print
LANGUAGE = "zh"

GROUP_MAIN = "Necoco Full Conversions"
EXTRA_GROUPS = ["UBE", "UBE Female"]
NEW_PREFIX = "Necoco Auto - "
OSD_MAGIC = b"\x00DSO"
UNIFIED_BODY_PREFIX = "Necoco Unified Body"
UNIFIED_BODY_FOLDER = "Necoco Unified Body"
UNIFIED_BODY_FINGERPRINT_VERSION = "0.2.0"
UNIFIED_BODY_TARGETS = (
    {
        "key": "ube",
        "set_name": "Necoco Unified Body - UBE",
        "output_path": "Meshes\\!UBE\\Body",
        "output_file": "femalebody_tangent",
    },
    {
        "key": "standard",
        "set_name": "Necoco Unified Body - Standard",
        "output_path": "Meshes\\Actors\\Character\\Character Assets",
        "output_file": "FemaleBody",
    },
)


# --------------------------------------------------------------------------
# defaults / configuration
# --------------------------------------------------------------------------
DEFAULT_CONFIG = {
    "mo2_dir": r"D:\SkyrimSE\iniRePather-Skyrim",
    "profile": "JueLunV6.1 -VC",
    "mods_dir": "",
    "mo2_ini": "",
    "language": "zh",
    "output_mod": "Necoco Tailor Full Output",
    "group": "Necoco Full Conversions",
    "extra_groups": EXTRA_GROUPS,
    "body_mod": "Necoco Body for UBE 2.0 - Standalone Repack - Regular UBE Outfits, Gloves and Shoes Fit",
    "body_osp": "UBE SE 2.0 - Necoco Body.osp",
    "body_set": "UBE SE 2.0 - Necoco Body",
    "uniboob_ref": "UBE 2.0 Uni_everything",
    "unify_body": True,
    "convert_workers": 1,
    "body_fallback_mod": "UBE 2.0 1",
    "body_fallback_to_native": True,
    "body_group": "Necoco Unified Body",
    "build_output_mods": ["缓存文件-bodyslide"],
    "disable_conflicting_body_mods": True,
    "body_conflict_mods": ["CoS-Body-Package-Necoco-001"],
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


def set_language(lang: str):
    """Set the language used by user-facing core messages (zh / en)."""
    global LANGUAGE
    LANGUAGE = normalize_lang(lang)


def get_language() -> str:
    return LANGUAGE


def _L(zh: str, en: str) -> str:
    return _choose(LANGUAGE, zh, en)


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


BODY_PRIORITY_STATE_NAME = "body_unify_priority_state.json"


def _priority_state_path() -> Path:
    _, bdir = default_paths()
    return bdir / BODY_PRIORITY_STATE_NAME


def _load_priority_state() -> dict:
    p = _priority_state_path()
    if p.exists():
        try:
            d = json.loads(p.read_text(encoding="utf-8-sig"))
            if isinstance(d, dict):
                return d
        except Exception:
            pass
    return {}


def _save_priority_state(state: dict):
    p = _priority_state_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def _modlist_top_index(lines: list[str]) -> int:
    """Index of the first regular mod line (MO2 writes highest priority first)."""
    pos = 0
    while pos < len(lines) and (not lines[pos].strip() or lines[pos].lstrip().startswith("#")):
        pos += 1
    return pos


def _disable_mod_in_lines(lines: list[str], name: str) -> bool:
    target = "+" + name
    changed = False
    for i, ln in enumerate(lines):
        if ln.strip() == target:
            lines[i] = "-" + name
            changed = True
    return changed


def _enable_mod_in_lines(lines: list[str], name: str) -> bool:
    target = "-" + name
    for i, ln in enumerate(lines):
        if ln.strip() == target:
            lines[i] = "+" + name
            return True
    return False


def _backup_modlist(ml: Path, label: str) -> Path:
    _, bdir = default_paths()
    bdir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bp = bdir / f"modlist before {label} {stamp}.txt"
    n = 1
    while bp.exists():
        bp = bdir / f"modlist before {label} {stamp}-{n}.txt"
        n += 1
    shutil.copy2(ml, bp)
    return bp


def _body_conflict_names(cfg: dict) -> list[str]:
    if not cfg.get("unify_body", True) or not cfg.get("disable_conflicting_body_mods", True):
        return []
    return [str(x) for x in (cfg.get("body_conflict_mods") or []) if str(x).strip()]


def _modlist_priority_ready(cfg: dict) -> tuple[bool, str]:
    """Read-only check: output mod is the first regular mod and conflict packs are disabled."""
    out_name = cfg["output_mod"]
    ml = Path(cfg["mo2_dir"]) / "profiles" / cfg["profile"] / "modlist.txt"
    if not ml.exists():
        return False, _L(f"modlist 不存在: {ml}", f"modlist not found: {ml}")
    lines = ml.read_text(encoding="utf-8-sig").splitlines()
    top = _modlist_top_index(lines)
    first = next((ln.strip() for ln in lines[top:] if ln.strip() and not ln.lstrip().startswith("#")), "")
    if first != f"+{out_name}":
        return False, _L(
            f"输出模组 +{out_name} 尚未位于 modlist 顶部（当前首个模组: {first or '无'}）",
            f"output mod +{out_name} is not at the top of modlist (first mod: {first or 'none'})",
        )
    enabled_conflicts = []
    for name in _body_conflict_names(cfg):
        if any(ln.strip() == f"+{name}" for ln in lines):
            enabled_conflicts.append(name)
    if enabled_conflicts:
        return False, _L("冲突身体包仍启用: ", "conflicting body mods still enabled: ") + ", ".join(enabled_conflicts)
    return True, _L(
        f"+{out_name} 已在 modlist 顶部，冲突身体包已禁用",
        f"+{out_name} is at the top of modlist and conflicting body mods are disabled",
    )


def _restore_priority_lines(cfg: dict, lines: list[str]) -> list[str]:
    """Re-enable conflict body mods that this tool disabled for this output mod."""
    state = _load_priority_state()
    if state.get("output_mod") != cfg.get("output_mod"):
        return []
    ml = Path(cfg["mo2_dir"]) / "profiles" / cfg["profile"] / "modlist.txt"
    try:
        ml_norm = os.path.normcase(str(ml.resolve()))
        if state.get("modlist") and os.path.normcase(str(Path(state["modlist"]).resolve())) != ml_norm:
            return []
        if state.get("profile") and state["profile"] != cfg.get("profile"):
            return []
        if state.get("mo2_dir") and os.path.normcase(str(Path(state["mo2_dir"]).resolve())) != os.path.normcase(str(Path(cfg["mo2_dir"]).resolve())):
            return []
    except OSError:
        return []
    restored: list[str] = []
    for name in state.get("disabled") or []:
        if _enable_mod_in_lines(lines, name):
            restored.append(name)
    return restored


def try_enable_output_mod(cfg: dict) -> tuple[bool, str]:
    """Put the output mod at the top of the profile and disable conflicting body packs.

    MO2 writes modlist.txt from highest to lowest priority, so the output mod goes
    immediately after the header comments.  The output mod is moved even when it
    was already enabled lower down the list.  Conflict mods are only changed when
    unify_body + disable_conflicting_body_mods are enabled; the original modlist
    is backed up and the disabled names are recorded for rollback.
    """
    out_name = cfg["output_mod"]
    ml = Path(cfg["mo2_dir"]) / "profiles" / cfg["profile"] / "modlist.txt"
    if not ml.exists():
        return False, _L(f"modlist 不存在: {ml}", f"modlist not found: {ml}")
    if mo2_running():
        ready, why = _modlist_priority_ready(cfg)
        if ready:
            return True, why + _L("；MO2 运行中，不需要改动 modlist。", "; MO2 is running, no modlist change is needed.")
        conflicts = _body_conflict_names(cfg)
        extra = (_L("，并禁用冲突身体包 ", ", and disable conflicting body mods ") + " / ".join(conflicts)) if conflicts else ""
        return False, _L(
            "MO2 正在运行：请关闭 MO2 后在工具里点“启用输出并统一裸体”，"
            f"或在 MO2 里手动把 +{out_name} 放到最上方{extra}。",
            "MO2 is running: close MO2 and click 'Enable output & unify body' in this tool, "
            f"or manually move +{out_name} to the top in MO2{extra}.",
        )
    text = ml.read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    top = _modlist_top_index(lines)
    lines = [ln for ln in lines if ln.strip() not in (f"+{out_name}", f"-{out_name}")]
    top = min(top, len(lines))
    lines.insert(top, f"+{out_name}")
    conflict_names = _body_conflict_names(cfg)
    newly_disabled: list[str] = []
    for name in conflict_names:
        if _disable_mod_in_lines(lines, name):
            newly_disabled.append(name)
    new_text = "\n".join(lines) + "\n"
    old_norm = text.replace("\r\n", "\n").rstrip("\n")
    changed = new_text.rstrip("\n") != old_norm
    backup: Optional[Path] = None
    if changed:
        backup = _backup_modlist(ml, "body-unify")
        ml.write_text(new_text, encoding="utf-8-sig")
        state = _load_priority_state()
        if (state.get("output_mod") != out_name
                or (state.get("profile") and state.get("profile") != cfg.get("profile"))
                or (state.get("modlist") and os.path.normcase(str(Path(state["modlist"]).resolve())) != os.path.normcase(str(ml.resolve())))):
            state = {"output_mod": out_name, "disabled": []}
        disabled = list(state.get("disabled") or [])
        for name in newly_disabled:
            if name not in disabled:
                disabled.append(name)
        state.update({
            "output_mod": out_name,
            "mo2_dir": str(cfg["mo2_dir"]),
            "profile": cfg.get("profile", ""),
            "modlist": str(ml.resolve()),
            "disabled": disabled,
            "last_backup": str(backup),
            "updated": time.strftime("%Y-%m-%d %H:%M:%S"),
        })
        _save_priority_state(state)
        try:
            if manifest_path(output_mod_dir(cfg)).exists():
                mf = load_manifest(output_mod_dir(cfg))
                b = mf.get("body_unify") if isinstance(mf.get("body_unify"), dict) else {}
                b["priority"] = {
                    "output_mod": out_name,
                    "disabled": disabled,
                    "last_backup": str(backup),
                    "updated": state["updated"],
                }
                mf["body_unify"] = b
                mf["updated"] = state["updated"]
                write_manifest(output_mod_dir(cfg), mf)
        except Exception:
            pass
    disabled_now = [n for n in conflict_names if any(ln.strip() == f"-{n}" for ln in lines)]
    if changed:
        msg = _L(
            f"已在 modlist 顶部启用 +{out_name}（原 modlist 已备份：{backup.name}）",
            f"enabled +{out_name} at the top of modlist (original modlist backed up: {backup.name})",
        )
    else:
        msg = _L(f"+{out_name} 已在 modlist 顶部，无需改动", f"+{out_name} is already at the top of modlist; no change needed")
    if disabled_now:
        msg += _L("；冲突身体包已禁用: ", "; conflicting body mods disabled: ") + ", ".join(disabled_now)
    return True, msg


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


def _safe_child_path(root: Path, rel: str, label: str = "path") -> Path:
    """Resolve a relative OSP-provided path and keep it inside `root`."""
    text = str(rel or "").strip().replace("\\", "/")
    if not text:
        raise ValueError(f"{label} is empty")
    p = Path(text)
    if p.drive or p.is_absolute() or any(part == ".." for part in p.parts):
        raise ValueError(f"unsafe {label}: {rel!r}")
    root_abs = root.resolve()
    target = (root_abs / p).resolve()
    try:
        target.relative_to(root_abs)
    except ValueError:
        raise ValueError(f"{label} escapes the output folder: {rel!r}")
    return target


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
                 redo: bool = False, field_mode: str = "normal", log=log) -> dict:
    """Convert one SliderSet into a new full-Necoco project in the output mod.

    field_mode="uniboob" additionally reshapes the chest of a UBE 2.0 outfit
    against the UniBoob reference; the original UBE sliders stay in place and
    missing Necoco sliders are still transferred.  "normal" keeps the original
    slider-transfer-only behaviour (source NIF copied byte-for-byte).
    """
    t0 = time.time()
    mode = (field_mode or "normal").lower()
    if mode not in ("normal", "uniboob"):
        raise ValueError(f"unknown field mode: {field_mode!r}")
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
    bs_dir = out_mod_dir / "CalienteTools/BodySlide"
    shape_root = bs_dir / "ShapeData"
    shape_out = _safe_child_path(shape_root, item.folder, "DataFolder")
    nif_out = _safe_child_path(shape_out, item.source_file, "SourceFile")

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
    shape_meta: list[tuple[str, str]] = []
    for sh in set_el.findall("Shape"):
        sn = (sh.get("target") or sh.text or "").strip()
        if sn:
            shape_meta.append((sn, (sh.get("DataFolder") or "").strip()))
    shape_targets = [sn for sn, _df in shape_meta]
    work_shapes: list[tuple[str, np.ndarray]] = []
    for sn in shape_targets:
        if sn in nif_shapes:
            work_shapes.append((sn, nif_shapes[sn].astype(np.float64)))
        else:
            log("   " + _L(
                f"[warn] 源 NIF {src_nif.name} 中缺少形状 {sn!r}，跳过该形状的新增滑块",
                f"[warn] shape {sn!r} missing in {src_nif.name}; skipped for added sliders"))
    if not work_shapes:
        raise ValueError("no outfit shapes could be read from the source NIF")

    geometry_info = None
    if mode == "uniboob":
        # Shapes with an OSP DataFolder come from another BodySlide project (for
        # UBE outfits usually BaseShape = UBE release body); those are not part
        # of the copied outfit mesh.  Every real shape of this outfit is fair game.
        allowed = list(dict.fromkeys(sn for sn, df in shape_meta if not df))
        from ube_uniboob import reshape_nif
        geometry_info = reshape_nif(src_nif, nif_out, cfg, allowed, log=log)
        patched = nif_shape_verts(nif_out)
        refreshed: list[tuple[str, np.ndarray]] = []
        for sn, _sv in work_shapes:
            if sn in patched:
                refreshed.append((sn, patched[sn].astype(np.float64)))
            else:
                log("   " + _L(
                    f"[warn] 束胸后的 NIF 中缺少形状 {sn!r}",
                    f"[warn] shape {sn!r} missing in the reshaped NIF"))
        if refreshed:
            work_shapes = refreshed

    existing = {sl.get("name", "") for sl in set_el.findall("Slider")}
    target_to_add = [body.sliders[n] for n in body.names if n not in existing]
    if not target_to_add and mode != "uniboob":
        raise ValueError("this set already has every target Necoco slider")

    cutoff = float(cfg.get("match_cutoff", 6.0))
    k = int(cfg.get("knn_k", 8))
    osd_name = "NT_" + short_hash(item.key + "|" + item.set_name) + ".osd"
    osd_entries: list[tuple[str, np.ndarray, np.ndarray]] = []
    data_by_slider: dict[str, list[tuple[str, str]]] = {ts.name: [] for ts in target_to_add}
    shape_stats: list[dict] = []
    if target_to_add:
        for si, (sn, sv) in enumerate(work_shapes):
            ns = len(sv)
            if ns > 65535:
                log("   " + _L(
                    f"[warn] 形状 {sn!r} 有 {ns} 个顶点（超过 65535），OSD 无法保存其位移，已跳过",
                    f"[warn] shape {sn!r} has {ns} vertices (>65535); OSD cannot store its deltas - skipped"))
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
    else:
        # UBE UniBoob on a set that already has every Necoco slider: geometry only.
        for sn, sv in work_shapes:
            shape_stats.append({"shape": sn, "verts": len(sv), "moved": 0,
                                "note": "no missing Necoco sliders"})

    if not osd_entries and not (mode == "uniboob" and geometry_info):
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
    shape_out.mkdir(parents=True, exist_ok=True)
    (bs_dir / "SliderSets").mkdir(parents=True, exist_ok=True)
    nif_out.parent.mkdir(parents=True, exist_ok=True)
    if mode != "uniboob":
        # copy the source NIF (once, same filename); output mod overrides/merges with the original
        if not nif_out.exists() or nif_out.read_bytes() != src_nif.read_bytes():
            shutil.copy2(src_nif, nif_out)
    # uniboob already wrote the chest-reshaped NIF to nif_out
    osd_out = shape_out / osd_name
    osd_written = bool(osd_entries)
    if osd_written:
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
        "source": "UBE -> Necoco (UniBoob)" if mode == "uniboob" else "UBE -> Necoco",
        "mode": "ube",
        "conversion_mode": "uniboob" if mode == "uniboob" else "normal",
        "key": item.key,
        "mod": item.mod,
        "source_osp": item.osp_path,
        "source_set": item.set_name,
        "new_set": new_set,
        "new_osp": str(existing_osp.relative_to(out_mod_dir)),
        "new_osd": str(osd_out.relative_to(out_mod_dir)) if osd_written else None,
        "new_nif": str(nif_out.relative_to(out_mod_dir)),
        # standard aliases shared with CBBE/3BA records
        "set_name": new_set,
        "osp": str(existing_osp.relative_to(out_mod_dir)),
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
    if geometry_info:
        rec["reference"] = geometry_info.get("reference")
        rec["geometry"] = geometry_info
        rec["uniboob_version"] = UNIBOOB_VERSION
    mf["items"][item.key] = rec
    mf["updated"] = rec["time"]
    write_manifest(out_mod_dir, mf)
    if geometry_info:
        log(_L(
            f"   -> {new_set}: 束胸 {geometry_info['moved_vertices']} 个顶点"
            f"（最大位移 {geometry_info['max_shift']}），+{len(added_names)} 个滑块，"
            f"{len(osd_entries)} 条 OSD 记录，{rec['seconds']} s",
            f"   -> {new_set}: UniBoob reshaped {geometry_info['moved_vertices']} vertex/vertices "
            f"(max shift {geometry_info['max_shift']}), +{len(added_names)} sliders, "
            f"{len(osd_entries)} OSD entries, {rec['seconds']} s"))
    else:
        log(_L(
            f"   -> {new_set}: +{len(added_names)} 个滑块，{len(osd_entries)} 条 OSD 记录，"
            f"{len(work_shapes)} 个形状，{rec['seconds']} s",
            f"   -> {new_set}: +{len(added_names)} sliders, {len(osd_entries)} OSD entries, "
            f"{len(work_shapes)} shapes, {rec['seconds']} s"))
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
        # Build the unified body first in a full group build, so a very long
        # clothing rebuild or a timeout cannot leave the naked body unbuilt.
        for m in sorted(members, key=lambda n: (0 if n.startswith(UNIFIED_BODY_PREFIX) else 1, n.lower())):
            ET.SubElement(ge, "Member", {"name": m})
    ET.indent(root, space="    ")
    ET.ElementTree(root).write(gp, encoding="utf-8", xml_declaration=True)


def remove_group_member(out_mod_dir: Path, member: str) -> bool:
    """Remove `member` from every SliderGroups XML in the output mod."""
    gdir = out_mod_dir / "CalienteTools/BodySlide/SliderGroups"
    if not gdir.is_dir():
        return False
    changed_any = False
    for gp in sorted(gdir.glob("*.xml")):
        try:
            root = ET.parse(gp).getroot()
        except Exception:
            continue
        changed = False
        for g in root.findall("Group"):
            for m in list(g.findall("Member")):
                if m.get("name", "") == member:
                    g.remove(m)
                    changed = True
        if changed:
            ET.indent(root, space="    ")
            ET.ElementTree(root).write(gp, encoding="utf-8", xml_declaration=True)
            changed_any = True
    return changed_any


def write_exact_group(out_mod_dir: Path, group: str, members: Iterable[str]):
    """Write a SliderGroup file containing exactly `members`."""
    gp = out_mod_dir / "CalienteTools/BodySlide/SliderGroups" / (safe_name(group) + ".xml")
    gp.parent.mkdir(parents=True, exist_ok=True)
    root = ET.Element("SliderGroups")
    ge = ET.SubElement(root, "Group", {"name": group})
    for m in sorted({str(x) for x in members if str(x)},
                    key=lambda n: (0 if n.startswith(UNIFIED_BODY_PREFIX) else 1, n.lower())):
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


def _mesh_rel(output_path: str, output_file: str) -> str:
    p = _norm_path(output_path)
    if not p.lower().startswith("meshes\\"):
        p = "meshes\\" + p
    return p.rstrip("\\") + "\\" + output_file


def _path_under(root: Path, rel: str) -> Path:
    return root.joinpath(*[p for p in _norm_path(rel).split("\\") if p])


def unified_body_targets() -> list[dict]:
    """The two naked-body destinations that must contain the same UBE Necoco body."""
    out: list[dict] = []
    for t in UNIFIED_BODY_TARGETS:
        base_rel = _mesh_rel(t["output_path"], t["output_file"])
        out.append({
            **t,
            "base_rel": base_rel,
            "files": [base_rel + "_0.nif", base_rel + "_1.nif", base_rel + ".tri"],
        })
    return out


def _matches_unified_body_target(output_path: str, output_file: str, specs: Optional[list[dict]] = None) -> bool:
    try:
        base = _mesh_rel(output_path or "", output_file or "").lower()
    except Exception:
        return False
    targets = specs or unified_body_targets()
    return base in {t["base_rel"].lower() for t in targets}


def _unified_body_source_fingerprint(osp_path: Path, shape_dir: Path) -> str:
    h = hashlib.sha1()
    for tag in (UNIFIED_BODY_FINGERPRINT_VERSION, UNIFIED_BODY_FOLDER, "v1"):
        h.update(tag.encode("utf-8"))
    files = [osp_path] + sorted([p for p in shape_dir.rglob("*") if p.is_file()], key=lambda p: str(p).lower())
    for p in files:
        try:
            st = p.stat()
        except OSError:
            continue
        h.update(str(p.relative_to(shape_dir).as_posix() if p != osp_path else p.name).encode("utf-8"))
        h.update(str(st.st_size).encode("ascii"))
        h.update(str(st.st_mtime_ns).encode("ascii"))
    return h.hexdigest()


def ensure_unified_body_project(cfg: dict, mods: Optional[list[str]] = None, log=log) -> dict:
    """Generate the two BodySlide projects that build the unified UBE Necoco naked body.

    Both projects are copied from the configured Necoco body OSP, keep its full
    slider set / OSD data and are added to the conversion SliderGroup.  Old
    converted projects that wrote the global FemaleBody path are taken out of
    the group and marked as superseded so they cannot overwrite the unified body
    during a group build or collection pass.
    """
    if not cfg.get("unify_body", True):
        return {"ok": True, "skipped": True, "prepared": False,
                "message": _L("裸体统一已关闭（unify_body=false）。", "Body unification is disabled (unify_body=false)."),
                "projects": [], "target_files": []}
    out_dir = output_mod_dir(cfg)
    try:
        if mods is None:
            mods = active_mods(cfg)
        osp_path = find_body_project(cfg, mods)
        root = ET.parse(osp_path).getroot()
        base = root.find("SliderSet")
        if base is None:
            raise ValueError(f"no SliderSet in {osp_path}")
        src_folder = (base.findtext("DataFolder") or "").strip()
        src_nif_name = (base.findtext("SourceFile") or "").strip()
        src_shape_dir = osp_path.parent.parent / "ShapeData" / src_folder
        src_nif_path = src_shape_dir / src_nif_name
        if not src_nif_path.is_file():
            raise FileNotFoundError(f"Necoco body NIF not found: {src_nif_path}")
        shape_el = base.find("Shape")
        shape_name = ((shape_el.get("target") or shape_el.text or "").strip()
                      if shape_el is not None else "") or "BaseShape"
        try:
            target_shapes = _inspect_nif_shapes(src_nif_path)
            target_shape = next((s for s in target_shapes if s["name"].lower() == shape_name.lower()), None)
            expected_verts = int(target_shape["verts"]) if target_shape else 0
        except Exception as e:
            log(_L(f"[warn] 无法读取目标裸体顶点数（将跳过精确顶点校验）: {e}",
                   f"[warn] could not read target body vertex count (exact vertex check skipped): {e}"))
            expected_verts = 0
        specs = unified_body_targets()
        new_set_names = {s["set_name"] for s in specs}
        bs_dir = out_dir / "CalienteTools/BodySlide"
        shape_out_dir = bs_dir / "ShapeData" / UNIFIED_BODY_FOLDER
        ss_dir = bs_dir / "SliderSets"
        ss_dir.mkdir(parents=True, exist_ok=True)
        fingerprint = _unified_body_source_fingerprint(osp_path, src_shape_dir)
        mf = load_manifest(out_dir)
        prev = mf.get("body_unify") if isinstance(mf.get("body_unify"), dict) else {}
        source_files = [p for p in src_shape_dir.rglob("*") if p.is_file()]
        unchanged = (
            prev.get("fingerprint") == fingerprint
            and all((ss_dir / (safe_name(s["set_name"]) + ".osp")).is_file() for s in specs)
            and all((shape_out_dir / p.relative_to(src_shape_dir)).is_file() for p in source_files)
        )

        # Find old global-body projects/manifest items that must no longer win.
        old_item_keys: list[str] = []
        old_set_names: set[str] = set()
        for key, it in (mf.get("items") or {}).items():
            if not isinstance(it, dict):
                continue
            if _matches_unified_body_target(it.get("output_path") or "", it.get("output_file") or "", specs):
                old_item_keys.append(key)
                sn = (it.get("set_name") or it.get("new_set") or "").strip()
                if sn and sn not in new_set_names:
                    old_set_names.add(sn)
        for p in sorted(ss_dir.glob("*.osp")):
            stem_low = p.stem.lower()
            if p.stem in new_set_names or ("femalebody" not in stem_low and "unified body" not in stem_low):
                continue
            try:
                r = ET.parse(p).getroot()
                s = r.find("SliderSet")
                if s is None:
                    continue
                if _matches_unified_body_target(s.findtext("OutputPath") or "", s.findtext("OutputFile") or "", specs):
                    sn = (s.get("name") or "").strip()
                    if sn and sn not in new_set_names:
                        old_set_names.add(sn)
            except Exception:
                continue

        prepared = False
        if not unchanged:
            shape_out_dir.mkdir(parents=True, exist_ok=True)
            for p in source_files:
                rel = p.relative_to(src_shape_dir)
                dst = shape_out_dir / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                if not dst.exists() or dst.read_bytes() != p.read_bytes():
                    shutil.copy2(p, dst)
            for spec in specs:
                new_root = copy.deepcopy(root)
                set_el = new_root.find("SliderSet")
                if set_el is None:
                    raise ValueError("copied body OSP has no SliderSet")
                set_el.set("name", spec["set_name"])
                df = set_el.find("DataFolder")
                if df is None:
                    df = ET.SubElement(set_el, "DataFolder")
                df.text = UNIFIED_BODY_FOLDER
                op = set_el.find("OutputPath")
                if op is None:
                    op = ET.SubElement(set_el, "OutputPath")
                op.text = spec["output_path"]
                of = set_el.find("OutputFile")
                if of is None:
                    of = ET.SubElement(set_el, "OutputFile")
                of.text = spec["output_file"]
                of.set("GenWeights", "true")
                of.set("PreventMorphFile", "false")
                ET.indent(new_root, space="    ")
                ET.ElementTree(new_root).write(ss_dir / (safe_name(spec["set_name"]) + ".osp"),
                                               encoding="utf-8", xml_declaration=True)
            prepared = True
            prepared_epoch = time.time()
        else:
            try:
                prepared_epoch = float(prev.get("prepared_epoch") or time.time())
            except Exception:
                prepared_epoch = time.time()

        # Ensure group membership, then remove superseded body projects.
        for spec in specs:
            write_group(out_dir, spec["set_name"], cfg)
        body_group = cfg.get("body_group") or "Necoco Unified Body"
        write_exact_group(out_dir, body_group, [s["set_name"] for s in specs])
        for old_name in old_set_names:
            remove_group_member(out_dir, old_name)

        now = time.strftime("%Y-%m-%d %H:%M:%S")
        newly_marked = False
        for key in old_item_keys:
            it = mf["items"][key]
            if not it.get("superseded_by_unified_body"):
                newly_marked = True
            it["superseded_by_unified_body"] = True
            it["superseded_by"] = "unified_body"
            it.setdefault("superseded_at", now)

        # Move superseded global FemaleBody OSPs out of SliderSets so BodySlide's
        # "Batch Build All" / manual selection cannot rebuild the old body.
        archived_osps: list[str] = []
        for old_name in sorted(old_set_names):
            old_osp = ss_dir / (safe_name(old_name) + ".osp")
            if not old_osp.is_file():
                continue
            if not archived_osps:
                _, bdir = default_paths()
                bdir.mkdir(parents=True, exist_ok=True)
                arch_dir = bdir / ("superseded femalebody projects " + time.strftime("%Y%m%d-%H%M%S"))
                n = 1
                while arch_dir.exists():
                    arch_dir = bdir / ("superseded femalebody projects " + time.strftime("%Y%m%d-%H%M%S") + f"-{n}")
                    n += 1
                arch_dir.mkdir(parents=True, exist_ok=True)
            dest = arch_dir / old_osp.name
            try:
                shutil.move(str(old_osp), str(dest))
                archived_osps.append(str(dest))
            except OSError as e:
                log(_L(f"[warn] 无法移走旧全局 FemaleBody 项目 {old_osp.name}: {e}",
                       f"[warn] could not archive old global FemaleBody project {old_osp.name}: {e}"))
        if archived_osps:
            log(_L("统一裸体工程: 已封存旧的全局 FemaleBody 项目 -> ", "Unified body: archived old global FemaleBody projects -> ")
                + ", ".join(os.path.basename(p) for p in archived_osps))

        if unchanged:
            state = dict(prev)
        else:
            state = {}
            if isinstance(prev.get("priority"), dict):
                state["priority"] = prev["priority"]
            state.update({
                "status": "prepared",
                "files": {},
                "built_at": None,
                "built_epoch": None,
                "finalized_at": None,
                "fallback_used": False,
            })
        projects = [{
            "key": s["key"],
            "set_name": s["set_name"],
            "osp": str((bs_dir / "SliderSets" / (safe_name(s["set_name"]) + ".osp")).relative_to(out_dir)).replace("\\", "/"),
            "output_path": s["output_path"],
            "output_file": s["output_file"],
            "files": s["files"],
        } for s in specs]
        state.update({
            "enabled": True,
            "version": VERSION,
            "prepared_at": (prev.get("prepared_at") or now) if unchanged else now,
            "prepared_epoch": prepared_epoch,
            "fingerprint": fingerprint,
            "target_osp": str(osp_path),
            "target_set": (base.get("name") or "").strip(),
            "source_folder": src_folder,
            "source_nif": src_nif_name,
            "data_folder": UNIFIED_BODY_FOLDER,
            "shape_name": shape_name,
            "expected_verts": expected_verts,
            "projects": projects,
            "target_files": [rel for s in specs for rel in s["files"]],
            "superseded_items": sorted(old_set_names),
            "superseded_item_keys": sorted(set(old_item_keys)),
            "superseded_osp_backups": (list(prev.get("superseded_osp_backups") or []) + archived_osps),
        })
        mf["body_unify"] = state
        mf["updated"] = now
        write_manifest(out_dir, mf)
        if prepared:
            msg = _L(
                f"已自动生成统一裸体 BodySlide 项目（标准路径 + !UBE 路径，目标 {shape_name} / {len(specs)} 个项目，组 '{cfg.get('group', GROUP_MAIN)}'）。",
                f"Generated unified body BodySlide projects (standard path + !UBE path; target {shape_name}, {len(specs)} projects, group '{cfg.get('group', GROUP_MAIN)}').",
            )
            log(_L("统一裸体工程: ", "Unified body: ") + msg)
        else:
            msg = _L("统一裸体 BodySlide 项目已是最新。", "Unified body BodySlide projects are already up to date.")
            if newly_marked:
                log(_L("统一裸体工程: 已取代旧的全局 FemaleBody 转换项目。",
                       "Unified body: superseded the old global FemaleBody conversion project."))
        return {
            "ok": True,
            "skipped": False,
            "prepared": prepared,
            "projects": projects,
            "target_files": state["target_files"],
            "superseded_items": sorted(old_set_names),
            "message": msg,
            "state": state,
        }
    except Exception as e:
        log(_L(f"[warn] 统一裸体工程准备失败: {e}", f"[warn] failed to prepare unified body projects: {e}"))
        return {"ok": False, "skipped": False, "prepared": False,
                "message": _L(f"统一裸体项目准备失败: {e}", f"Failed to prepare unified body projects: {e}"),
                "error": str(e),
                "projects": [], "target_files": []}


def scan_converted(cfg: dict, body: BodyRef, mods: list[str]) -> tuple[list[OutfitItem], dict]:
    items = scan_outfits(cfg, body, mods)
    out_dir = output_mod_dir(cfg)
    mf = load_manifest(out_dir)
    done_keys = set(mf.get("items", {}))
    for it in items:
        if it.key in done_keys:
            it.status = "converted"
            it.note = _L("Necoco Tailor 已转换", "Converted by Necoco Tailor")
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


def run_bodyslide_build(cfg: dict, mods: list[str], timeout: int = 1800,
                        body_only: bool = False) -> tuple[bool, str]:
    """Run BodySlide's command-line group build into the output mod."""
    if body_only and not cfg.get("unify_body", True):
        return False, _L("裸体统一已关闭（unify_body=false），无法只构建统一裸体。",
                         "Body unification is disabled (unify_body=false); cannot build only the unified body.")
    group = ((cfg.get("body_group") or "Necoco Unified Body") if body_only
             else cfg.get("group", GROUP_MAIN))
    prep_note = ""
    if cfg.get("unify_body", True):
        prep = ensure_unified_body_project(cfg, mods)
        prep_note = prep.get("message") or ""
    if cfg.get("unify_body", True) and not os.path.isabs(str(cfg.get("output_mod") or "")):
        ready, why = _modlist_priority_ready(cfg)
        if not ready:
            return False, ((prep_note + "\n") if prep_note else "") + (
                _L("构建已停止：", "Build stopped: ") + why + _L("。\n", ".\n") +
                _L("请先关闭 MO2，在工具里点“启用输出并统一裸体”，再重启 MO2 并从 MO2 启动本工具后重试。\n"
                   "如果输出尚未置顶或 CoS 仍启用，构建出来的裸体仍会被旧身体覆盖。",
                   "Close MO2, click 'Enable output & unify body' in this tool, restart MO2 and launch this tool from MO2, then try again.\n"
                   "If the output is not at the top or CoS is still enabled, the old body will override the newly built one."))
    if not vfs_ready(cfg):
        return False, ((prep_note + "\n") if prep_note else "") + (
                       _L("当前工具不是从 MO2 启动的：看不到 MO2 虚拟文件系统，无法安全自动调用 BodySlide。\n"
                          "请在 MO2 里启动本工具（或把本工具加入 MO2 可执行程序），再点自动构建；"
                          f"也可以直接去 BodySlide 的 Batch Build 里构建组 '{group}'，然后回到本工具点“收集构建结果”。",
                          "This tool was not launched from MO2, so it cannot see MO2's virtual file system and cannot safely run BodySlide.\n"
                          "Launch this tool from MO2 (or add it to MO2's executables) and click Auto Build again; "
                          f"alternatively run Batch Build for group '{group}' in BodySlide, then click 'Collect BodySlide results' here."))
    exe = find_bodyslide(cfg, mods)
    if exe is None:
        return False, _L("找不到 BodySlide.exe（需在已启用的模组中安装 BodySlide and Outfit Studio）。",
                         "BodySlide.exe not found (install and enable BodySlide and Outfit Studio).")
    if cfg.get("unify_body", True):
        missing = [spec["set_name"] for spec in UNIFIED_BODY_TARGETS
                   if not (exe.parent / "SliderSets" / (safe_name(spec["set_name"]) + ".osp")).is_file()]
        if missing:
            return False, ((prep_note + "\n") if prep_note else "") + (
                _L("BodySlide 当前看不到输出模组里的统一裸体项目: ", "BodySlide cannot see these unified body projects in the output mod: ")
                + ", ".join(missing) + _L("。\n", ".\n") +
                _L("这通常是因为输出模组尚未启用/置顶，或 MO2 还没有重新加载输出模组。\n"
                   "请关闭 MO2，在工具里点“启用输出并统一裸体”，重启 MO2 并重新从 MO2 启动本工具后再构建。",
                   "This usually means the output mod is not enabled/at the top, or MO2 has not reloaded it yet.\n"
                   "Close MO2, click 'Enable output & unify body' in this tool, restart MO2 and launch this tool from MO2 again."))
    group_xml = exe.parent / "SliderGroups" / (safe_name(group) + ".xml")
    if not group_xml.is_file():
        return False, ((prep_note + "\n") if prep_note else "") + (
            _L(f"BodySlide 当前看不到 SliderGroup '{group}'。\n请确认输出模组已启用，并在重启 MO2 后重新从 MO2 启动本工具。",
               f"BodySlide cannot see SliderGroup '{group}'.\nMake sure the output mod is enabled, restart MO2 and launch this tool from MO2 again."))
    if cfg.get("unify_body", True):
        try:
            gr = ET.parse(group_xml).getroot()
            ge = next((g for g in gr.findall("Group") if g.get("name", "") == group), None)
            members = {m.get("name", "") for m in ge.findall("Member")} if ge is not None else set()
            missing_sets = [spec["set_name"] for spec in UNIFIED_BODY_TARGETS if spec["set_name"] not in members]
            if missing_sets:
                return False, ((prep_note + "\n") if prep_note else "") + (
                    _L(f"SliderGroup '{group}' 中没有统一裸体项目: ", f"SliderGroup '{group}' does not contain the unified body projects: ")
                    + ", ".join(missing_sets) + _L("。\n请重启 MO2 让输出模组的 SliderGroup 生效后再构建。",
                                                   ".\nRestart MO2 so the output mod's SliderGroup takes effect, then build again."))
        except Exception as e:
            return False, ((prep_note + "\n") if prep_note else "") + (
                _L(f"无法读取 BodySlide 中的 SliderGroup '{group}': {e}",
                   f"Could not read SliderGroup '{group}' in BodySlide: {e}"))
    target = output_mod_dir(cfg)
    target.mkdir(parents=True, exist_ok=True)
    # BodySlide 6.2's wx command-line parser needs the option and value in one
    # argument ("--groupbuild=Name"); separate arguments make it treat
    # "--groupbuild" as an outfit name.
    args = [str(exe), "--groupbuild=" + group,
            "--preset=-Zeroed Sliders-", "--targetdir=" + str(target),
            "--trimorphs", "--quiet"]
    log(_L("运行 BodySlide: ", "Running BodySlide: ") + " ".join(f'"{a}"' if " " in a else a for a in args[1:]))
    build_started = time.time()
    try:
        cp = subprocess.run(args, cwd=str(exe.parent), capture_output=True, text=True,
                            timeout=timeout, errors="replace")
    except subprocess.TimeoutExpired:
        return False, _L(f"BodySlide 构建超时（{timeout}s）。统一裸体项目排在组内最前面，可能已经先构建完成；"
                         "可回工具点“收集 BodySlide 构建结果”完成裸体校验/写入（若仍缺失，请改用“仅统一裸体”/build --body-only）。",
                         f"BodySlide build timed out ({timeout}s). The unified body projects are first in the group and may already be built; "
                         "click 'Collect BodySlide results' here to finalize them (if still missing, use 'Unified body only' / build --body-only).")
    log(f"BodySlide exit={cp.returncode}")
    tail = ((cp.stdout or "") + "\n" + (cp.stderr or "")).strip()[-1500:]
    if tail:
        log(tail)
    if cp.returncode != 0:
        return False, _L(f"BodySlide exit code {cp.returncode}。查看日志与 BodySlide Log_BS.txt。若统一裸体已先构建，可回工具点“收集 BodySlide 构建结果”。",
                         f"BodySlide exit code {cp.returncode}. Check the log and BodySlide Log_BS.txt. "
                         "If the unified body was built first, click 'Collect BodySlide results'.")
    if cfg.get("unify_body", True):
        missing_new: list[str] = []
        for spec in unified_body_targets():
            for rel in spec["files"]:
                p = _path_under(target, rel)
                try:
                    fresh = p.is_file() and p.stat().st_mtime >= build_started - 5.0
                except OSError:
                    fresh = False
                if not fresh:
                    missing_new.append(rel)
        if missing_new:
            return False, ((prep_note + "\n") if prep_note else "") + (
                _L("BodySlide 返回成功，但本次没有生成统一裸体文件:\n  ", "BodySlide exited successfully, but did not generate unified body files this run:\n  ")
                + "\n  ".join(missing_new) + "\n" +
                _L("这通常表示 BodySlide 实际没有处理统一裸体项目；请检查 BodySlide 的 Log_BS.txt 与组内容，然后重新构建/收集。",
                   "This usually means BodySlide did not process the unified body projects; check BodySlide Log_BS.txt and the group contents, then build/collect again."))
    built = list((target / "Meshes").rglob("*.tri")) if (target / "Meshes").is_dir() else []
    if not built:
        built = list(target.rglob("*.tri"))
    msg = _L(f"BodySlide 完成（组 '{group}'），在输出模组中找到 {len(built)} 个 TRI 文件。",
             f"BodySlide finished (group '{group}'); found {len(built)} TRI files in the output mod.")
    if prep_note:
        msg = prep_note + "\n" + msg
    return (len(built) > 0), msg


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _inspect_nif_shapes(path: Path) -> list[dict]:
    """Return [{name, verts, diffuse}] for a NIF (used to validate the unified body)."""
    _load_nif_backend()
    n = _NIF_CLASS(str(path))
    out: list[dict] = []
    try:
        for s in n.shapes:
            try:
                tex = dict(s.textures) if s.textures is not None else {}
            except Exception:
                tex = {}
            out.append({
                "name": str(s.name or ""),
                "verts": len(s.verts),
                "diffuse": str(tex.get("Diffuse", "") or ""),
            })
    finally:
        close = getattr(n, "close", None)
        if close is not None:
            try:
                close()
            except Exception:
                pass
    return out


def _validate_ube_body_nif(path: Path, shape_name: str = "BaseShape",
                           expected_verts: Optional[int] = None) -> tuple[bool, str, list[dict]]:
    try:
        shapes = _inspect_nif_shapes(path)
    except Exception as e:
        return False, _L(f"NIF 读取失败: {e}", f"NIF read failed: {e}"), []
    target = (shape_name or "BaseShape").lower()
    matches = [s for s in shapes if s["name"].lower() == target]
    if not matches:
        names = ", ".join(s["name"] for s in shapes[:6]) or _L("(无形状)", "(no shapes)")
        return False, _L(f"缺少 {shape_name} 形状（实际: {names}）", f"missing {shape_name} shape (actual: {names})"), shapes
    sh = matches[0]
    if sh["verts"] < 20000:
        return False, _L(f"{shape_name} 顶点数过少: {sh['verts']}", f"{shape_name} has too few vertices: {sh['verts']}"), shapes
    if expected_verts and int(expected_verts) > 0 and sh["verts"] != int(expected_verts):
        return False, _L(f"{shape_name} 顶点数与目标身体不符: {sh['verts']} != {int(expected_verts)}",
                         f"{shape_name} vertex count does not match target body: {sh['verts']} != {int(expected_verts)}"), shapes
    diffuse = sh["diffuse"].replace("/", "\\").lower()
    if "!ube" not in diffuse:
        return False, _L(f"贴图不是 UBE: {sh['diffuse']!r}", f"texture is not UBE: {sh['diffuse']!r}"), shapes
    return True, "ok", shapes


def _validate_ube_body_tri(path: Path, require_necoco: bool = False,
                           min_size: int = 5_000_000) -> tuple[bool, str]:
    try:
        size = path.stat().st_size
    except OSError as e:
        return False, _L(f"TRI 读取失败: {e}", f"TRI read failed: {e}")
    if size < min_size:
        return False, _L(f"TRI 过小: {size} bytes", f"TRI too small: {size} bytes")
    if require_necoco:
        try:
            data = path.read_bytes()
        except OSError as e:
            return False, _L(f"TRI 读取失败: {e}", f"TRI read failed: {e}")
        if b"Necoco" not in data:
            return False, _L("TRI 不含 Necoco 滑块数据", "TRI does not contain Necoco slider data")
    return True, "ok"


def _trusted_output_roots(cfg: dict, out_dir: Path) -> list[tuple[Path, str]]:
    """BodySlide output locations only: output mod, configured output mods, overwrite."""
    roots: list[tuple[Path, str]] = []
    seen: set[str] = set()

    def add(p: Optional[Path], label: str):
        if p is None:
            return
        try:
            key = os.path.normcase(os.path.abspath(str(p)))
        except OSError:
            return
        if key in seen:
            return
        seen.add(key)
        roots.append((Path(p), label))

    add(out_dir, _L("输出模组", "Output mod"))
    mods_dir = Path(cfg["mods_dir"])
    names = cfg.get("build_output_mods")
    if names is None:
        names = ["缓存文件-bodyslide"]
    for name in names:
        name = str(name or "").strip()
        if name:
            add(mods_dir / name, name)
    add(Path(cfg["mo2_dir"]) / "overwrite", "overwrite")
    return roots


def _unified_body_roots(cfg: dict, mods: Optional[list[str]], out_dir: Path) -> list[tuple[Path, str]]:
    return _trusted_output_roots(cfg, out_dir)


def _validate_unified_body_set(files: list[Path], shape_name: str, require_necoco: bool,
                               expected_verts: Optional[int] = None) -> tuple[bool, str]:
    if len(files) != 3 or not all(p.is_file() for p in files):
        return False, _L("缺少 _0.nif / _1.nif / .tri 中至少一个文件", "missing at least one of _0.nif / _1.nif / .tri")
    for tag, p in (("_0.nif", files[0]), ("_1.nif", files[1])):
        ok, reason, _shapes = _validate_ube_body_nif(p, shape_name, expected_verts=expected_verts)
        if not ok:
            return False, f"{tag}: {reason}"
    ok, reason = _validate_ube_body_tri(
        files[2], require_necoco=require_necoco,
        min_size=12_000_000 if require_necoco else 5_000_000,
    )
    if not ok:
        return False, f".tri: {reason}"
    return True, "ok"


def _native_unified_body_source(cfg: dict, expected_verts: Optional[int] = None) -> dict:
    fb_mod = (cfg.get("body_fallback_mod") or "").strip()
    if not fb_mod:
        return {"ok": False, "error": _L("未配置 body_fallback_mod", "body_fallback_mod is not configured")}
    d = Path(cfg["mods_dir"]) / fb_mod / "meshes" / "!UBE" / "Body"
    names = ["femalebody_tangent_0.nif", "femalebody_tangent_1.nif", "femalebody_tangent.tri"]
    files = [d / n for n in names]
    if not all(p.is_file() for p in files):
        return {"ok": False, "error": _L(f"原生 UBE 裸体不存在: {d}", f"native UBE body not found: {d}")}
    ok, reason = _validate_unified_body_set(files, "BaseShape", require_necoco=False,
                                            expected_verts=expected_verts)
    if not ok:
        return {"ok": False, "error": _L(f"原生 UBE 裸体验证失败: {reason}", f"native UBE body validation failed: {reason}")}
    return {"ok": True, "label": _L(f"原生 UBE 回退（{fb_mod}）", f"native UBE fallback ({fb_mod})"),
            "files": files, "kind": "native_fallback"}


def _find_built_unified_body_candidate(cfg: dict, mods: Optional[list[str]], out_dir: Path,
                                        target: dict, state: dict, log=log) -> dict:
    """Find the newest complete, validated BodySlide output for one body target."""
    shape_name = str(state.get("shape_name") or "BaseShape")
    try:
        expected_verts = int(state.get("expected_verts") or 0) or None
    except Exception:
        expected_verts = None
    try:
        prepared_epoch = float(state.get("prepared_epoch") or 0.0)
    except Exception:
        prepared_epoch = 0.0
    # Files older than the generated projects cannot be from this build.
    threshold = prepared_epoch - 10.0 if prepared_epoch else 0.0
    found: list[dict] = []
    rejected: list[str] = []
    for root, label in _unified_body_roots(cfg, mods, out_dir):
        paths = [_path_under(root, rel) for rel in target["files"]]
        if not all(p.is_file() for p in paths):
            continue
        try:
            mtime = max(p.stat().st_mtime for p in paths)
        except OSError:
            continue
        if mtime < threshold:
            continue
        ok, reason = _validate_unified_body_set(paths, shape_name, require_necoco=True,
                                                expected_verts=expected_verts)
        if not ok:
            rejected.append(f"{label}: {reason}")
            continue
        found.append({
            "ok": True,
            "root": root,
            "label": label,
            "files": paths,
            "mtime": mtime,
            "kind": "built",
        })
    if found:
        return max(found, key=lambda c: c["mtime"])
    if rejected:
        log(_L("[warn] 已忽略不符合 UBE Necoco 校验的裸体候选: ", "[warn] ignored body candidates that failed UBE Necoco validation: ")
            + "; ".join(rejected[:3]))
    return {"ok": False, "error": _L("没有找到新构建的统一裸体文件", "no newly built unified body files were found")}


def _body_shadow_warnings(cfg: dict, target_files: list[str]) -> list[str]:
    """Warn about files that would still override the output mod in MO2."""
    warnings: list[str] = []
    ov = Path(cfg["mo2_dir"]) / "overwrite"
    ov_hits = [rel for rel in target_files if _path_under(ov, rel).is_file()]
    if ov_hits:
        warnings.append(_L("[warn] overwrite 中存在同名裸体文件，会覆盖输出模组: ", "[warn] overwrite contains body files with the same paths that will override the output mod: ")
                        + ", ".join(ov_hits))
    ml = Path(cfg["mo2_dir"]) / "profiles" / cfg["profile"] / "modlist.txt"
    if not ml.exists():
        return warnings
    try:
        lines = ml.read_text(encoding="utf-8-sig").splitlines()
        out_line = f"+{cfg['output_mod']}"
        out_idx = next((i for i, ln in enumerate(lines) if ln.strip() == out_line), None)
        if out_idx is None:
            warnings.append(_L(f"[warn] modlist 中未启用 +{cfg['output_mod']}，统一裸体可能不会生效。",
                               f"[warn] +{cfg['output_mod']} is not enabled in modlist; the unified body may not take effect."))
            return warnings
        mods_dir = Path(cfg["mods_dir"])
        for ln in lines[:out_idx]:
            s = ln.strip()
            if not s.startswith("+"):
                continue
            name = s[1:]
            root = mods_dir / name
            hits = [rel for rel in target_files if _path_under(root, rel).is_file()]
            if hits:
                warnings.append(_L(f"[warn] 更高优先级模组 {name} 仍提供裸体文件: {', '.join(hits)}",
                                   f"[warn] higher-priority mod {name} still provides body files: {', '.join(hits)}"))
    except Exception:
        pass
    return warnings


def collect_unified_body(cfg: dict, mods: Optional[list[str]] = None,
                         manifest: Optional[dict] = None, log=log) -> tuple[int, list[str], dict]:
    """Finalize the unified naked body into both output paths.

    Prefers the freshly built BodySlide projects; if they have not been built,
    falls back to the configured native UBE body (same geometry/UV, 202-slider
    TRI).  Invalid candidates (e.g. 3BA/CBBE bodies) are rejected.
    """
    if not cfg.get("unify_body", True):
        return 0, [], {"enabled": False, "status": "disabled"}
    out_dir = output_mod_dir(cfg)
    if mods is None:
        try:
            mods = active_mods(cfg)
        except Exception:
            mods = []
    if manifest is None:
        res = ensure_unified_body_project(cfg, mods)
        if not res.get("ok"):
            return 0, [res.get("message") or _L("统一裸体项目准备失败。", "Failed to prepare unified body projects.")], {"status": "error"}
        manifest = load_manifest(out_dir)
    mf = manifest
    state = dict(mf.get("body_unify") or {})
    if not state.get("target_files"):
        messages = [_L("统一裸体状态缺失，无法收集。", "Unified body state is missing; cannot collect.")]
        return 0, messages, state
    if not state.get("prepared_epoch"):
        res = ensure_unified_body_project(cfg, mods)
        if not res.get("ok"):
            return 0, [res.get("message") or _L("统一裸体项目准备失败。", "Failed to prepare unified body projects.")], state
        mf = load_manifest(out_dir)
        state = dict(mf.get("body_unify") or {})
    targets = unified_body_targets()
    shape_name = str(state.get("shape_name") or "BaseShape")
    try:
        expected_verts = int(state.get("expected_verts") or 0) or None
    except Exception:
        expected_verts = None

    built_by_key: dict[str, dict] = {}
    for target in targets:
        cand = _find_built_unified_body_candidate(cfg, mods, out_dir, target, state, log=log)
        built_by_key[target["key"]] = cand
    best_built = max((c for c in built_by_key.values() if c.get("ok")),
                     key=lambda c: c["mtime"], default=None)
    native = {"ok": False}
    selected: dict[str, dict] = {}
    if best_built:
        for target in targets:
            own = built_by_key.get(target["key"]) or {}
            if own.get("ok"):
                selected[target["key"]] = {
                    "kind": "built",
                    "origin": ("body_slide_direct"
                               if os.path.normcase(str(own.get("root", ""))) == os.path.normcase(str(out_dir))
                               else "body_slide"),
                    "files": own["files"],
                    "label": own["label"],
                }
            else:
                selected[target["key"]] = {
                    "kind": "built",
                    "origin": f"body_slide_from_{best_built.get('label', 'other_target')}",
                    "files": best_built["files"],
                    "label": best_built["label"],
                }
    else:
        if cfg.get("body_fallback_to_native", True):
            native = _native_unified_body_source(cfg, expected_verts=expected_verts)
        if native.get("ok"):
            for target in targets:
                selected[target["key"]] = {
                    "kind": "native_fallback",
                    "origin": "native_fallback",
                    "files": native["files"],
                    "label": native["label"],
                }

    messages: list[str] = []
    copied = 0
    files_state: dict[str, dict] = {}
    if not selected:
        reason = native.get("error") or _L("没有可用的构建结果", "no usable build result")
        messages.append(_L(f"[error] 统一裸体写入失败：{reason}。请先运行自动构建，或检查 body_fallback_mod。",
                           f"[error] failed to write unified body: {reason}. Run Auto Build first, or check body_fallback_mod."))
        state.update({
            "status": "missing",
            "finalized_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "message": messages[-1],
        })
        mf["body_unify"] = state
        mf["updated"] = state["finalized_at"]
        write_manifest(out_dir, mf)
        return 0, messages, state

    backup_root: Optional[Path] = None
    any_built = any(v["kind"] == "built" for v in selected.values())
    for target in targets:
        sel = selected[target["key"]]
        for rel, src in zip(target["files"], sel["files"]):
            dst = _path_under(out_dir, rel)
            dst.parent.mkdir(parents=True, exist_ok=True)
            same_path = False
            try:
                same_path = dst.exists() and dst.resolve() == src.resolve()
            except OSError:
                same_path = False
            same_content = False
            if dst.exists() and not same_path:
                try:
                    same_content = (dst.stat().st_size == src.stat().st_size and
                                    _sha256_file(dst) == _sha256_file(src))
                except OSError:
                    same_content = False
            if not same_path and not same_content:
                if dst.exists():
                    if backup_root is None:
                        _, bdir = default_paths()
                        backup_root = bdir / ("body before unify " + time.strftime("%Y%m%d-%H%M%S"))
                        n = 1
                        while backup_root.exists():
                            backup_root = bdir / ("body before unify " + time.strftime("%Y%m%d-%H%M%S") + f"-{n}")
                            n += 1
                        log(_L(f"统一裸体: 覆盖前备份输出模组旧文件 -> {backup_root}",
                               f"Unified body: backing up old output files before overwrite -> {backup_root}"))
                    bp = _path_under(backup_root, rel)
                    bp.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(dst, bp)
                shutil.copy2(src, dst)
                copied += 1
            origin = sel["origin"]
            if sel["kind"] == "built" and same_path and origin != "body_slide_direct":
                origin = "body_slide_direct"
            if sel["kind"] == "built" and same_path:
                origin = "body_slide_direct"
            files_state[rel] = {
                "origin": origin,
                "built": sel["kind"] == "built",
                "source": str(src),
                "source_label": sel["label"],
                "size": dst.stat().st_size,
                "mtime": dst.stat().st_mtime,
                "sha256": _sha256_file(dst),
            }

    # Verify the final files in the output mod.
    final_ok = True
    final_reasons: list[str] = []
    for target in targets:
        files = [_path_under(out_dir, rel) for rel in target["files"]]
        require_necoco = selected[target["key"]]["kind"] == "built"
        ok, reason = _validate_unified_body_set(files, shape_name, require_necoco=require_necoco,
                                                expected_verts=expected_verts)
        if not ok:
            final_ok = False
            final_reasons.append(f"{target['key']}: {reason}")
    if not final_ok:
        msg = _L("[error] 统一裸体写入后校验失败: ", "[error] unified body validation failed after writing: ") + "; ".join(final_reasons)
        messages.append(msg)
        state.update({
            "status": "verification_failed",
            "files": files_state,
            "finalized_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "message": msg,
        })
    else:
        now = time.strftime("%Y-%m-%d %H:%M:%S")
        now_epoch = time.time()
        state.update({
            "status": "built" if any_built else "fallback_native",
            "files": files_state,
            "finalized_at": now,
            "finalized_epoch": now_epoch,
            "built_at": now if any_built else None,
            "built_epoch": now_epoch if any_built else None,
            "fallback_used": not any_built,
            "source": "body_slide" if any_built else "native_fallback",
            "fallback_mod": None if any_built else cfg.get("body_fallback_mod"),
        })
        if any_built:
            messages.append(_L("统一裸体已就绪：BodySlide 构建的 UBE Necoco 裸体已写入标准路径和 !UBE 路径（"
                               + str(len(state["target_files"])) + " 个文件）。",
                               "Unified body is ready: the BodySlide-built UBE Necoco body was written to the standard path and the !UBE path ("
                               + str(len(state["target_files"])) + " files)."))
        else:
            messages.append(_L("[回退] 未找到新构建的统一裸体，已使用原生 UBE 裸体（202 滑块 TRI，几何/UV 与 Necoco 相同）。"
                               "请运行自动构建或重新 Batch Build 以生成完整 Necoco 滑块版。",
                               "[fallback] No newly built unified body was found; using the native UBE body (202-slider TRI, same geometry/UV as Necoco). "
                               "Run Auto Build or Batch Build again to generate the full Necoco slider version."))
        if copied:
            messages.append(_L(f"已写入 {copied} 个统一裸体文件到输出模组。",
                               f"Wrote {copied} unified body files to the output mod."))
        else:
            messages.append(_L("统一裸体文件已是输出模组中的最新版本。",
                               "The unified body files in the output mod are already up to date."))
    warnings = _body_shadow_warnings(cfg, state.get("target_files") or [])
    messages.extend(warnings)
    mf["body_unify"] = state
    mf["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_manifest(out_dir, mf)
    return copied, messages, state


def collect_built_outputs(cfg: dict, mods: Optional[list[str]] = None) -> tuple[int, list[str]]:
    """Copy outputs that BodySlide wrote to another mod (e.g. 缓存文件-bodyslide/overwrite)
    into the output mod, so the output mod (at top priority) wins."""
    out_dir = output_mod_dir(cfg)
    if mods is None:
        try:
            mods = active_mods(cfg)
        except Exception:
            mods = []
    messages: list[str] = []
    unify = bool(cfg.get("unify_body", True))
    if unify:
        prep = ensure_unified_body_project(cfg, mods)
        if not prep.get("ok"):
            messages.append(prep.get("message") or _L("统一裸体项目准备失败。", "Failed to prepare unified body projects."))
        elif prep.get("prepared"):
            messages.append(prep.get("message") or "")
    mf = load_manifest(out_dir)
    items = mf.get("items") or {}
    if not items and not unify:
        return 0, [_L("没有转换清单，先转换。", "No conversion manifest found; convert outfits first.")]
    # Only legitimate BodySlide output locations are searched.  Never scan
    # active clothing mods: they contain original CBBE/3BA source meshes at the
    # same paths, which must not be copied into the output as "built" files.
    roots = [p for p, _label in _trusted_output_roots(cfg, out_dir)]
    copied = 0
    for it in items.values():
        if it.get("superseded_by_unified_body"):
            continue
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
        messages.append(_L(f"已把 {copied} 个构建文件复制到输出模组（置顶生效）。",
                           f"Copied {copied} built files to the output mod (active at top priority)."))
    elif items:
        messages.append(_L("没有找到比输出模组更新的构建文件。请确认已在 BodySlide 中 Batch Build 组 "
                           f"'{cfg.get('group', GROUP_MAIN)}'。",
                           "No build files newer than the output mod were found. Make sure you ran Batch Build for group "
                           f"'{cfg.get('group', GROUP_MAIN)}' in BodySlide."))
    if unify:
        body_n, body_msgs, _state = collect_unified_body(cfg, mods, mf)
        copied += body_n
        messages.extend(body_msgs)
    return copied, messages


def remove_output_mod(cfg: dict, keep_backup: bool = True) -> tuple[bool, str]:
    """Disable + remove the output mod (converted projects)."""
    out_dir = output_mod_dir(cfg)
    ml = Path(cfg["mo2_dir"]) / "profiles" / cfg["profile"] / "modlist.txt"
    name = cfg["output_mod"]
    safe_out = safe_name(name)
    restored: list[str] = []
    if mo2_running():
        return False, _L("MO2 正在运行；关闭 MO2 后再删除/禁用输出模组。",
                         "MO2 is running; close MO2 before removing/disabling the output mod.")
    if ml.exists():
        text = ml.read_text(encoding="utf-8-sig")
        lines = [ln for ln in text.splitlines() if ln.strip() not in (f"+{name}", f"-{name}")]
        restored = _restore_priority_lines(cfg, lines)
        new_text = "\n".join(lines) + "\n"
        if new_text.rstrip("\n") != text.replace("\r\n", "\n").rstrip("\n"):
            _, bdir = default_paths()
            bdir.mkdir(parents=True, exist_ok=True)
            bp = bdir / f"modlist before removing {safe_out} {time.strftime('%Y%m%d-%H%M%S')}.txt"
            n = 1
            while bp.exists():
                bp = bdir / f"modlist before removing {safe_out} {time.strftime('%Y%m%d-%H%M%S')}-{n}.txt"
                n += 1
            shutil.copy2(ml, bp)
            ml.write_text(new_text, encoding="utf-8-sig")
        state = _load_priority_state()
        if state.get("output_mod") == name:
            state["disabled"] = []
            state["restored_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            state["restored"] = restored
            _save_priority_state(state)
    if out_dir.exists():
        if keep_backup:
            bdir = Path(cfg["mo2_dir"]).parent.parent / "backups" / "Necoco Tailor"
            # use tool backups folder instead of a drive-root guess
            _, bdir = default_paths()
            bdir.mkdir(parents=True, exist_ok=True)
            dest = bdir / f"{safe_out} before removal {time.strftime('%Y%m%d-%H%M%S')}"
            shutil.move(str(out_dir), str(dest))
        else:
            shutil.rmtree(out_dir, ignore_errors=True)
    msg = _L(f"已移除输出模组 {name}（备份保留）。", f"Removed output mod {name} (backup kept).")
    if restored:
        msg += _L(" 已恢复先前禁用的身体包: ", " Re-enabled previously disabled body mods: ") + ", ".join(restored)
    return True, msg
