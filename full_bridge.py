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


def _ini_unwrap(v: str) -> str:
    """Decode a ModOrganizer.ini value (Qt @ByteArray, quotes, doubled slashes)."""
    v = (v or "").strip()
    m = re.match(r"@ByteArray\((.*)\)$", v)
    if m:
        v = m.group(1)
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        v = v[1:-1]
    return v.replace("\\\\", "\\")


def _read_mo2_ini_values(text: str) -> dict:
    keys = ("gamePath", "selected_profile", "base_directory", "mod_directory",
            "profiles_directory", "overwrite_directory")
    out = {}
    for key in keys:
        m = re.search(r"(?im)^\s*" + re.escape(key) + r"\s*=\s*(.*?)\s*$", text)
        out[key] = _ini_unwrap(m.group(1)) if m else ""
    return out


def _mo2_candidate_paths(mo2: Path, explicit: str = "") -> list[Path]:
    cands: list[Path] = []
    if explicit:
        cands.append(Path(explicit))
    # portable instances: ini next to ModOrganizer.exe (or in the picked folder)
    cands += [mo2 / "ModOrganizer.ini", mo2.parent / "ModOrganizer.ini"]
    # global instances: %LOCALAPPDATA%\ModOrganizer\<instance>\ModOrganizer.ini
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "ModOrganizer"
    if local.is_dir():
        cands += sorted(local.glob("*/ModOrganizer.ini"))
    out: list[Path] = []
    seen = set()
    for p in cands:
        try:
            key = os.path.normcase(os.path.abspath(str(p)))
            if key in seen or not p.is_file():
                continue
            seen.add(key)
            out.append(p)
        except OSError:
            continue
    return out


def _candidate_layout_from_ini(p: Path, text: str) -> dict:
    """Resolve a ModOrganizer.ini with the same semantics as env.layout().

    Crucially this uses base_directory / mod_directory / profiles_directory,
    not only the gamePath's parent, because gamePath may point to a completely
    separate game installation (including one not named "StockGame").
    """
    d = _read_mo2_ini_values(text)
    ini_dir = p.resolve().parent

    def pth(value: str, base: Path) -> Path:
        value = (value or "").strip().replace("%BASE_DIR%", str(base))
        if not value:
            return Path()
        q = Path(value)
        if not q.is_absolute():
            q = base / q
        return Path(os.path.normpath(str(q)))

    base = pth(d.get("base_directory", ""), ini_dir) if d.get("base_directory") else ini_dir
    mods = pth(d.get("mod_directory", ""), base) if d.get("mod_directory") else base / "mods"
    profiles = pth(d.get("profiles_directory", ""), base) if d.get("profiles_directory") else base / "profiles"
    game_raw = (d.get("gamePath", "") or "").replace("%BASE_DIR%", str(base))
    game = pth(game_raw, base) if game_raw else Path()
    return {
        "ini": p,
        "ini_dir": ini_dir,
        "base": base,
        "mods": mods,
        "profiles": profiles,
        "game": game,
        "selected_profile": d.get("selected_profile", ""),
    }


def _same_path(a: Path, b: Path) -> bool:
    if not a or not b:
        return False
    return os.path.normcase(os.path.normpath(str(a))) == os.path.normcase(os.path.normpath(str(b)))


def find_mo2_ini(mo2_dir: str, profile: str, mods_dir: str = "",
                 explicit: str = "") -> str:
    """Find the ModOrganizer.ini for the given MO2 instance/profile.

    Identification no longer depends on gamePath being inside the MO2 folder.
    It matches by (in order of preference):
      * explicit mods_dir / mo2_dir against base_directory, mod_directory or
        profiles_directory in the candidate ini;
      * portable ini location (next to the picked MO2 folder);
      * StockGame/game-folder layout as a last path-based fallback;
      * a unique candidate whose selected_profile matches (and exists).
    """
    mo2 = Path(mo2_dir)
    target_mods = Path(mods_dir) if mods_dir else mo2 / "mods"
    target_profiles = mo2 / "profiles"
    target_profile = profile or ""
    scored: list[tuple[int, str, Path]] = []
    fallbacks: list[Path] = []

    if explicit:
        ep = Path(explicit)
        if ep.is_file():
            return str(ep)

    for p in _mo2_candidate_paths(mo2, explicit):
        try:
            text = p.read_text(encoding="utf-8-sig", errors="replace")
            layout = _candidate_layout_from_ini(p, text)
        except Exception:
            continue
        base, mods, profiles, game = layout["base"], layout["mods"], layout["profiles"], layout["game"]
        want_profile = target_profile or layout["selected_profile"]
        # The conversion engine (env.layout) needs this profile's files too;
        # do not select an ini whose directory fields point somewhere unusable.
        if not want_profile or not (profiles / want_profile / "modlist.txt").is_file():
            continue
        score = 0
        # base_directory / mod_directory are the authoritative MO2 paths,
        # regardless of where gamePath points.
        if _same_path(mo2, base):
            score = max(score, 100)
        if _same_path(mo2, layout["ini_dir"]):
            score = max(score, 95)
        if _same_path(target_mods, mods):
            score = max(score, 90)
        if _same_path(profiles.parent, mo2) or _same_path(profiles, target_profiles):
            score = max(score, 85)
        # Backwards-compatible game folder fallback (StockGame parent / game dir).
        if game:
            if game.name.lower() == "stockgame":
                if _same_path(game.parent, mo2):
                    score = max(score, 80)
            elif _same_path(game, mo2) or _same_path(game.parent, mo2):
                score = max(score, 80)
        if score == 0:
            # Last resort for global instances that have no usable path fields:
            # remember a matching profile, but only use it if it is the unique
            # candidate after all path-based matching fails.
            if target_profile and layout["selected_profile"] == target_profile:
                fallbacks.append(layout["ini"])
            continue
        # Prefer the candidate whose selected profile is the one we're using.
        if target_profile and layout["selected_profile"] == target_profile:
            score += 20
        scored.append((score, str(p), layout["ini"]))

    if not scored and len(fallbacks) == 1:
        return str(fallbacks[0])
    if not scored and len(fallbacks) > 1:
        raise FileNotFoundError(
            f"无法唯一定位 {mo2_dir} 的 ModOrganizer.ini：有 {len(fallbacks)} 个候选的 selected_profile 都是 "
            f"{target_profile!r}，且没有 base_directory/mod_directory 可用于区分。"
            f"请为工具配置 mo2_ini 路径。"
        )
    if not scored:
        raise FileNotFoundError(
            f"无法定位 {mo2_dir} 的 ModOrganizer.ini（用于转换引擎）。"
            f"已检查：便携目录和 %LOCALAPPDATA%\\ModOrganizer\\*\\ModOrganizer.ini；"
            f"请确认 MO2 目录或 profile 是否正确，或为工具配置 mo2_ini 路径。"
        )
    scored.sort(key=lambda t: (-t[0], t[1].lower()))
    if len(scored) > 1 and scored[1][0] == scored[0][0]:
        nt.log(f"[warn] 多个 ModOrganizer.ini 匹配度相同，使用 {scored[0][1]}")
    return scored[0][1]


def configure(cfg: dict):
    """Write UBE Tailor settings for our instance and import its modules."""
    global _IMPORTED, env, tc, mp, ube_field, _target_osp
    if _IMPORTED:
        return
    ini = find_mo2_ini(cfg["mo2_dir"], cfg.get("profile", ""),
                       mods_dir=cfg.get("mods_dir", ""),
                       explicit=cfg.get("mo2_ini", ""))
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
