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
_ACTIVE_CFG = None
UNIBOOB_REF_DEFAULT = "UBE 2.0 Uni_everything"
FIELD_MODES = ("normal", "uniboob")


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


def configure(cfg: dict, write_settings: bool = True):
    """Write UBE Tailor settings for our instance and import its modules.
    write_settings=False for pool processes: the parent already wrote the same file."""
    global _IMPORTED, env, tc, mp, ube_field, _target_osp, _ACTIVE_CFG
    _ACTIVE_CFG = cfg
    if _IMPORTED:
        return
    ini = find_mo2_ini(cfg["mo2_dir"], cfg.get("profile", ""),
                       mods_dir=cfg.get("mods_dir", ""),
                       explicit=cfg.get("mo2_ini", ""))
    HOME.mkdir(parents=True, exist_ok=True)
    out_dir = str(nt.output_mod_dir(cfg))
    if write_settings:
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
        self.local_osd = {}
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
    if _uniboob_sliders_active():
        cfg = _ACTIVE_CFG or nt.ensure_config(nt.load_config())
        _apply_uniboob_slider_data(body, cfg)
    refs = [body]
    for key, part, folder in env.UBE_PARTS[1:]:
        nif, osd, osp = env.ube_part(folder)
        if not (nif and osd and osp):
            raise RuntimeError(f"Necoco reference part not found: {folder}")
        refs.append(mp.Ref(key, part, nif, osd, osp))
    return refs


def _uniboob_sliders_active() -> bool:
    """True while the active field override is the front-chest UniBoob field."""
    ov = getattr(ube_field, "_FIELD_OVERRIDE", None)
    return isinstance(ov, dict) and bool(ov.get("uniboob_chest_only"))


def _slider_invert(el) -> bool:
    return str(el.get("invert", "false")).strip().lower() == "true"


def _iter_uniboob_osp_candidates(name: str, nif: str):
    seen = set()
    roots = []
    nif_path = Path(nif)
    try:
        roots.append((nif_path.parents[2], True))
    except (IndexError, OSError):
        pass
    for sub, recursive in (("RefTemplates", True), ("SliderSets", False)):
        for d in env.bodyslide_dirs(sub):
            roots.append((Path(d), recursive))
    for root, recursive in roots:
        if not root.is_dir():
            continue
        try:
            files = sorted(root.rglob("*.osp") if recursive else root.glob("*.osp"))
        except OSError:
            continue
        for p in files:
            key = os.path.normcase(os.path.abspath(str(p)))
            if key in seen:
                continue
            seen.add(key)
            yield p


def _find_uniboob_slider_set(name: str, nif: str):
    nif_path = Path(nif)
    osd_path = nif_path.with_suffix(".osd")
    if not osd_path.is_file():
        alt = nif_path.parent / (name + ".osd")
        if alt.is_file():
            osd_path = alt
    for p in _iter_uniboob_osp_candidates(name, nif):
        try:
            root = ET.parse(p).getroot()
        except (ET.ParseError, OSError):
            continue
        for ss in root.iter("SliderSet"):
            if ((ss.get("name") or "").strip() != name
                    and (ss.findtext("DataFolder") or "").strip() != name):
                continue
            targets = [(sh.text or "").strip() or (sh.get("target") or "").strip()
                       for sh in ss.findall("Shape")]
            shapes = nt.nif_shape_verts(nif_path)
            ref_shape = next((s for s in targets if s in shapes and len(shapes[s])), None)
            if ref_shape is None:
                ref_shape = next((s for s, v in shapes.items() if len(v)), None)
            if ref_shape is None:
                continue
            return p, ss, ref_shape, str(nif_path), osd_path
    return None, None, None, str(nif_path), osd_path


def _reference_paths_for_sliders(cfg: dict):
    name = _uniboob_ref_name(cfg)
    nif = env.find_shapedata(name + ".nif", name)
    if not nif:
        raise RuntimeError(f"UniBoob 滑条参考未找到：{name}.nif")
    osd = str(Path(nif).with_suffix(".osd"))
    if not os.path.isfile(osd):
        alt = Path(nif).parent / (name + ".osd")
        if alt.is_file():
            osd = str(alt)
    return name, nif, osd


def _uniboob_slider_changes(body: "NecocoBodyRef", cfg: dict):
    """Garment-only chest slider deltas (the body's own OSD stays untouched).

    0.6.2: the outer bust follows the body's ordinary slider growth, and the front
    centre is lifted by the growth of the outer bust, so the binder centre stays flat
    and level with the bust instead of the body's cleavage. Without a usable outer-bust
    source the 0.5.2 binder-mapped growth is used for the centre, and other centre
    deltas are frozen.
    """
    from ube_uniboob import UNIBOOB_GROWTH, center_bridge_weight

    name, nif, osd = _reference_paths_for_sliders(cfg)
    ref_path = Path(nif)
    if not ref_path.is_file() or not Path(osd).is_file():
        nt.log(f"[UniBoob] 胸部滑条参考缺失（{name}），将冻结这些滑条在前胸的变形")
        osp, ref_set, ref_shape = None, None, None
    else:
        osp, ref_set, ref_shape, _nif, osd = _find_uniboob_slider_set(name, nif)
        if ref_set is None:
            nt.log(f"[UniBoob] 未找到 {name} 的滑条定义 (.osp)，将冻结前胸滑条变形")

    ref_sliders = {}
    ref_verts = None
    ref_osd = {}
    if ref_set is not None:
        for sl in ref_set.findall("Slider"):
            d = sl.find("Data")
            if d is None:
                continue
            text = (d.text or "").strip()
            if "\\" not in text:
                continue
            entry = text.rsplit("\\", 1)[1]
            ref_sliders[(sl.get("name") or "").strip()] = (entry, _slider_invert(sl))
        shapes = nt.nif_shape_verts(ref_path)
        ref_verts = np.asarray(shapes.get(ref_shape, []), dtype=np.float64)
        if len(ref_verts):
            wanted = {e for n, (e, _inv) in ref_sliders.items() if n in body.sliders}
            try:
                ref_osd = nt.read_osd(osd, len(ref_verts), wanted=wanted)
            except Exception as e:
                nt.log(f"[warn] UniBoob 参考滑条 OSD 无法读取（{Path(osd).name}）：{e}")
                ref_osd = {}
    if ref_verts is not None and len(ref_verts):
        dist, nearest = nt.knn(ref_verts, body.verts, k=8)
        weights = 1.0 / (dist ** 2 + 1e-4)
        weights /= weights.sum(axis=1, keepdims=True)
    else:
        nearest = weights = None
    # The front centre (cleavage) is lifted by the outer bust's growth, so the binder
    # centre keeps its flat shape but stays level with the bust; the outer bust follows
    # the body's own slider growth and is not pushed out of the garment.
    centre = center_bridge_weight(body.verts)[:, None]
    centre_idx = np.nonzero(centre[:, 0] > 0)[0]
    side_idx = np.nonzero((np.abs(body.verts[:, 0]) >= 5.0)
                          & (body.verts[:, 2] > 80.0) & (body.verts[:, 2] < 108.0))[0]
    if len(centre_idx) and len(side_idx):
        sd, sn = nt.knn(body.verts[side_idx], body.verts[centre_idx], k=8)
        sw = 1.0 / (sd ** 2 + 1e-4)
        sw /= sw.sum(axis=1, keepdims=True)
    else:
        sn = sw = None
    changes = {}
    shared = frozen = 0
    for sname, (attrs, dn) in body.sliders.items():
        old = body.osd.get(dn)
        if old is None:
            continue
        old = np.asarray(old, dtype=np.float64)
        info = ref_sliders.get(sname)
        entry = info[0] if info else None
        mapped = None
        if (info is not None and entry in ref_osd and nearest is not None
                and _slider_invert(attrs) == info[1]):
            rd = np.asarray(ref_osd[entry], dtype=np.float64)
            if len(rd) >= len(ref_verts):
                mapped = (rd[:len(ref_verts)][nearest] * weights[..., None]).sum(axis=1) * UNIBOOB_GROWTH
                shared += 1
        if sn is not None:
            side_growth = (old[side_idx][sn] * sw[..., None]).sum(axis=1)
            new = old.copy()
            new[centre_idx] = old[centre_idx] + (side_growth - old[centre_idx]) * centre[centre_idx]
            shared += 1
        elif mapped is not None:
            new = old + (mapped - old) * centre
        else:
            new = old * (1.0 - centre)
            frozen += 1
        if float(np.abs(new - old).max()) > 1e-6:
            changes[dn] = new
    return changes, shared, frozen


def _apply_uniboob_slider_data(body: "NecocoBodyRef", cfg: dict):
    """Apply 0.5.2-style chest sliders to the garment only; the body stays original."""
    changes, shared, frozen = _uniboob_slider_changes(body, cfg)
    if not changes:
        nt.log("[UniBoob] 胸部滑条无需覆盖")
        return
    body.local_osd.update(changes)
    nt.log(f"[UniBoob] 服装胸部滑条：{shared} 个中线抬升（两侧跟随身体）、{frozen} 个冻结；{len(changes)} 条仅用于服装，身体保持原样")


def _uniboob_ref_name(cfg: dict) -> str:
    return str(cfg.get("uniboob_ref") or UNIBOOB_REF_DEFAULT).strip()


def _load_uniboob_ref(cfg: dict):
    """Load a field cache whose geometry target is UBE's UniBoob (束胸) reference.

    Only the garment gets the 0.5.2-style unified binder target on the front
    chest (+Y); back, belly, head and limbs stay on the normal Necoco target.
    The ordinary (non-binder) targets are kept in the same cache so the
    generated project can offer a runtime UniBoob slider.  The built-in
    BaseShape, its geometry and its ordinary OSD stay untouched; covered body
    vertices are hidden at build time instead of being reshaped.
    """
    name = _uniboob_ref_name(cfg)
    saved_parts = env.UBE_PARTS
    saved_cache = ube_field.CACHE
    env.UBE_PARTS = (("body", 32, name),)
    safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", name).strip("_") or "uniboob"
    ube_field.CACHE = os.path.join(env.WORK, f"field_cache_uniboob_{safe_name}.npz")
    try:
        try:
            uniboob = ube_field.load_cache()
        except Exception as e:
            raise RuntimeError(
                f"UniBoob 参考未安装或不可用：{name}。请启用 UBE 2.0 的 Conversion references"
                f"（至少包含 {name}），或修改设置 uniboob_ref。原始错误：{e}"
            ) from e
    finally:
        env.UBE_PARTS = saved_parts
        ube_field.CACHE = saved_cache
    normal = ube_field.load_cache()
    try:
        from ube_uniboob import chest_weight, natural_target
        rtb_n = np.asarray(normal["Rtb"], dtype=np.float64)
        rtb_u = np.asarray(uniboob["Rtb"], dtype=np.float64)
        t3_n = np.asarray(normal["T3tb"], dtype=np.float64)
        t3_u = np.asarray(uniboob["T3tb"], dtype=np.float64)
        if rtb_n.shape != rtb_u.shape or t3_n.shape != t3_u.shape:
            raise ValueError("UniBoob and normal field caches have incompatible shapes")
        w_r = chest_weight(rtb_n)
        w_t = chest_weight(t3_n)
        blended = dict(normal)
        blended["Rtb"] = natural_target(rtb_n, rtb_u, w_r)
        blended["T3tb"] = natural_target(t3_n, t3_u, w_t)
        blended["normal_Rtb"] = rtb_n
        blended["normal_T3tb"] = t3_n
        blended["uniboob_ref"] = name
        blended["uniboob_chest_only"] = True
        return blended
    except Exception as e:
        raise RuntimeError(f"无法建立仅胸口的 UniBoob 参考场：{e}") from e


def _select_field(cfg: dict, field_mode: str = "normal"):
    mode = (field_mode or "normal").lower()
    if mode not in FIELD_MODES:
        raise ValueError(f"unknown field mode: {field_mode!r}")
    if mode == "uniboob":
        name = _uniboob_ref_name(cfg)
        nt.log(f"[UniBoob] 束胸参考: {name}")
        return _load_uniboob_ref(cfg)
    return ube_field.load_cache()


def item_mode(rec) -> str:
    """Conversion mode recorded in a manifest item (old records are 'normal')."""
    if isinstance(rec, dict):
        mode = rec.get("conversion_mode")
        if mode:
            if str(mode) == "uniboob" and int(rec.get("uniboob_version", 0) or 0) < nt.UNIBOOB_VERSION:
                return "normal"
            return str(mode)
    return "normal"


def reference_status() -> dict:
    """Describe the effective target quickly (bounded work; auto-built cache)."""
    cfg = nt.ensure_config(nt.load_config())
    configure(cfg)
    return {
        "out_mod": env.OUT_MOD,
        "work": env.WORK,
        "parts": [p[2] for p in env.UBE_PARTS],
        "target_osp": _target_osp,
        "uniboob_ref": _uniboob_ref_name(cfg),
    }


def _forced_clean_bases(cfg: dict, bases, mode: str = "normal") -> set:
    """Bases that must be converted from the original CBBE/3BA BodySlide source.

    CBBE UniBoob always uses the project's clean source (the chest blend is
    independent of any old built game mesh).  Normal conversions re-use the clean
    source for bases already recorded in this tool's manifest, so rebuilding and
    re-converting never feeds a previous Necoco/UBE output back into the CBBE path.
    """
    if (mode or "normal").lower() == "uniboob":
        return {str(b).lower() for b in bases}
    try:
        recs = nt.load_manifest(nt.output_mod_dir(cfg)).get("items") or {}
    except Exception:
        recs = {}
    return {str(b).lower() for b in bases if str(b).lower() in recs}


def _ensure_ube_body_ref_override(cfg: dict):
    """Give the UBE body reference in the output mod the genital partition merged into SBP_32_BODY.

    The UBE Necoco body keeps its vulva/anus triangles in the modder biped slot
    SBP_53_MOD_LEG_RIGHT; converted outfits keep the original CBBE/3BA armor slots (32, 34, ...), so
    the game hides partition 53 and the vulva vanishes when such an outfit is worn.  The reference is
    copied (nif with one partition 32 + its osd files) into the output mod's ShapeData, which has the
    highest priority, so every generated project picks it up without being regenerated.
    """
    name = "UBE SE 2.0 - Necoco Body"
    src = None
    for d in env.bodyslide_dirs("ShapeData"):
        cand = Path(d) / name
        if (cand / (name + ".nif")).is_file() and (cand / (name + ".osd")).is_file():
            src = cand
            break
    if src is None:
        return False
    import shutil
    dst = Path(mp.BS) / "ShapeData" / name
    if os.path.normcase(os.path.abspath(str(src))) == os.path.normcase(os.path.abspath(str(dst))):
        return True                                    # already our copy in the output mod
    dst.mkdir(parents=True, exist_ok=True)
    for f in src.iterdir():
        if f.is_file() and f.suffix.lower() != ".nif":
            shutil.copy2(f, dst / f.name)
    from nifly_env import NifFile
    nf = NifFile(str(src / (name + ".nif")))
    for s in nf.shapes:
        parts = list(s.partitions)
        if len(parts) > 1:
            primary = next((p for p in parts if p.id == 32), parts[0])
            s.set_partitions([primary], [0] * len(s.partition_tris))
    nf.filepath = str(dst / (name + ".nif"))
    nf.save()
    nt.log("[UniBoob] UBE 身体参考已复制到输出模组：阴部/肛门分区并入 SBP_32_BODY（原为 SBP_53_MOD_LEG_RIGHT）")
    return True


def scan():
    configure(nt.ensure_config(nt.load_config()))
    return tc.scan()


def _worker_setup(cfg: dict, field_mode: str):
    """Run in each conversion process: same configuration and reference field as the parent."""
    configure(cfg, write_settings=False)
    ube_field.set_cache_override(_select_field(cfg, field_mode))


def convert(bases, on=None, log=None, field_mode="normal", workers=1):
    """Convert CBBE/3BA mesh bases to Necoco projects (workers > 1: parallel processes)."""
    cfg = nt.ensure_config(nt.load_config())
    configure(cfg)
    mode = (field_mode or "normal").lower()
    ref = _select_field(cfg, mode)
    _ensure_ube_body_ref_override(cfg)
    old_force = tc.FORCE_CLEAN_SOURCE
    tc.FORCE_CLEAN_SOURCE = _forced_clean_bases(cfg, bases, mode)
    ube_field.set_cache_override(ref)
    try:
        return tc.convert(bases, workers=max(1, int(workers or 1)), on=on,
                          setup=(_worker_setup, (cfg, mode)))
    finally:
        ube_field.set_cache_override(None)
        tc.FORCE_CLEAN_SOURCE = old_force


def _record_projects(cfg: dict, base_to_name: dict, items_by_base: dict | None = None,
                     field_mode: str = "normal") -> int:
    """Write manifest records for the freshly generated projects (for collect/build)."""
    out_dir = nt.output_mod_dir(cfg)
    mf = nt.load_manifest(out_dir)
    uniboob = (field_mode or "normal").lower() == "uniboob"
    source_label = "CBBE/3BA -> Necoco (UniBoob)" if uniboob else "CBBE/3BA -> Necoco"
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
            rec = {
                "version": 100,
                "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                "source": source_label,
                "conversion_mode": "uniboob" if uniboob else "normal",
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
            if uniboob:
                rec["reference"] = _uniboob_ref_name(cfg)
                rec["uniboob_version"] = nt.UNIBOOB_VERSION
            mf.setdefault("items", {})[base.lower()] = rec
            n += 1
        except Exception as e:
            nt.log(f"[warn] could not read generated project {set_name}: {e}")
    mf["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
    nt.write_manifest(out_dir, mf)
    return n


def select_cbbe_items(items, manifest: dict, mode: str = "normal", redo: bool = False) -> list:
    """CBBE/3BA items to convert in this mode. Items already converted in this mode are skipped unless redo."""
    if redo:
        return list(items)
    mode = (mode or "normal").lower()
    out = []
    for it in items:
        rec = manifest.get(it["base"].lower())
        done = rec is not None and (mode != "uniboob" or item_mode(rec) == "uniboob")
        if not done:
            out.append(it)
    return out


def convert_bases(cfg: dict, bases: list[str], items_by_base: dict | None = None, progress=None, log=None,
                  field_mode: str = "normal", workers: int = 1):
    """Convert mesh bases with callback and write the manifest. Returns (made, failed, mapping).
    workers > 1 converts in that many parallel processes."""
    configure(cfg)
    mode = (field_mode or "normal").lower()
    ref = _select_field(cfg, mode)
    _ensure_ube_body_ref_override(cfg)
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

    old_force = tc.FORCE_CLEAN_SOURCE
    tc.FORCE_CLEAN_SOURCE = _forced_clean_bases(cfg, bases, mode)
    ube_field.set_cache_override(ref)
    try:
        made, failed = tc.convert(bases, workers=max(1, int(workers or 1)), on=on,
                                  setup=(_worker_setup, (cfg, mode)))
    finally:
        ube_field.set_cache_override(None)
        tc.FORCE_CLEAN_SOURCE = old_force
    _record_projects(cfg, mapping, items_by_base, field_mode=mode)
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
