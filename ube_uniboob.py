# -*- coding: utf-8 -*-
"""UBE 2.0 outfit -> UniBoob (束胸) chest reshape.

UBE 2.0 outfits are already fitted to the normal UBE body, so there is no full
conversion to do.  To make the chest bridge across the cleavage like UBE's
UniBoob body, we need a correspondence between the normal UBE body and the
configured UniBoob reference.  UBE 2.0's own "3BA to UBE 2.0" conversion
reference is used as the common parameterisation:

    R         = "3BA to UBE 2.0" reference geometry
    R + S     = R with its reference slider applied
    Rtb_norm  = R + S projected onto the normal "UBE SE 2.0 Release Body"
                plus "Release Feet" and "Release Hands"
    Rtb_uni   = R + S projected onto the UniBoob reference (default
                "UBE 2.0 Uni_everything")

For every R vertex, ``Rtb_uni - Rtb_norm`` is the chest displacement from the
normal UBE body to the binder reference.  The field is restricted to the front
of the chest (the reference also carries unrelated belly/head differences) and
transferred to outfit vertices by inverse-distance kNN.  Only vertex positions
and bounding spheres are patched in place with ``ubecore/nif_patch.py``; skin
weights, partitions, shaders and HDT-SMP data remain untouched.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np

import nt_core as nt

UNIBOOB_REF_DEFAULT = "UBE 2.0 Uni_everything"
NORMAL_PARTS = ("UBE SE 2.0 Release Body", "UBE SE 2.0 Release Feet", "UBE SE 2.0 Release Hands")
NORMAL_LABEL = "UBE SE 2.0 Release Body + Release Feet + Release Hands"
CACHE_VERSION = 2
HELPER_SHAPE_RX = re.compile(r"(?i)^(?:virtual|collision|ignoreme)|^po\d+$")
_MEMO: dict = {}

# 0.5.2-style unified garment binder: use the full Uni_everything centre
# bridge and the full reference chest-slider growth on the garment.  At runtime
# the generated project exposes this as the Necoco UniBoob slider (default 0%,
# set it to 100% for the binder); Necoco UniBoob Smooth adds a forward-only centre
# smoothing offset.
UNIBOOB_FILL = 1.0
UNIBOOB_COMPRESS = 0.0
UNIBOOB_GROWTH = 1.0

# Runtime BodySlide sliders added to CBBE/3BA UniBoob garment projects.
# BodySlide reads `small`/`big` for multi-weight projects and `default` for
# single-weight projects.  The high-weight default is the primary default.
UNIBOOB_SLIDER_NAME = "Necoco UniBoob"
UNIBOOB_SMOOTH_SLIDER_NAME = "Necoco UniBoob Smooth"
UNIBOOB_SCALE_SLIDER_NAME = "Necoco UniBoob Scale"
UNIBOOB_SLIDER_DEFAULT = 0.0
UNIBOOB_SMOOTH_DEFAULT = 0.0
UNIBOOB_SCALE_DEFAULT = 0.0
UNIBOOB_SMOOTH_FILL = 1.0          # cm at 100%; forward-only centre smoothing
UNIBOOB_SCALE_GAIN = 1.5           # 100% slider = 1.5x chest expansion, around (0,0,92)
UNIBOOB_SCALE_PIVOT = (0.0, 0.0, 92.0)


def smoothstep(e0: float, e1: float, x):
    t = np.clip((np.asarray(x, dtype=np.float64) - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def chest_weight(points: np.ndarray) -> np.ndarray:
    """Smooth 0..1 weight for the front of the bust (UBE/Necoco model coordinates, +Y forward).

    Full weight covers the bust and upper chest, tapering to zero at the lower
    ribs, collarbone, armpit and back so no non-chest geometry is reshaped.
    """
    p = np.asarray(points, dtype=np.float64)
    if len(p) == 0:
        return np.zeros(0, dtype=np.float64)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    wx = 1.0 - smoothstep(10.0, 16.0, np.abs(x))
    wz = smoothstep(80.0, 85.0, z) * (1.0 - smoothstep(102.0, 107.0, z))
    wy = smoothstep(1.0, 4.0, y)          # +Y is the character's front
    return wx * wz * wy


def center_bridge_weight(points: np.ndarray) -> np.ndarray:
    """Smooth 0..1 weight for the garment's front centre strip."""
    p = np.asarray(points, dtype=np.float64)
    if len(p) == 0:
        return np.zeros(0, dtype=np.float64)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    wx = 1.0 - smoothstep(2.0, 5.0, np.abs(x))
    wz = smoothstep(84.0, 88.0, z) * (1.0 - smoothstep(101.0, 105.0, z))
    wy = smoothstep(1.0, 4.0, y)
    return wx * wz * wy


def centre_below_bust(points: np.ndarray, k: int = 24) -> np.ndarray:
    """Limit the binder's front centre to the outer bust's highest front point nearby.

    The UniBoob reference bridges the cleavage a little above the outer bust on a
    flatter body, which reads as a bulge on the garment.  Centre points above that
    level are pulled down to it; everything else is unchanged.
    """
    p = np.asarray(points, dtype=np.float64).copy()
    w = center_bridge_weight(p)
    side = np.nonzero((np.abs(p[:, 0]) >= 4.0) & (np.abs(p[:, 0]) <= 10.0)
                      & (p[:, 2] > 84.0) & (p[:, 2] < 104.0) & (p[:, 1] > 1.0))[0]
    centre = np.nonzero(w > 0)[0]
    if not len(side) or not len(centre):
        return p
    sp = np.stack([p[side, 0], np.zeros(len(side)), p[side, 2]], axis=1)
    cp = np.stack([p[centre, 0], np.zeros(len(centre)), p[centre, 2]], axis=1)
    _d, nn = nt.knn(sp, cp, k=min(k, len(side)))
    outer = p[side, 1][nn].max(axis=1)
    y = p[centre, 1]
    p[centre, 1] = y - w[centre] * np.maximum(0.0, y - outer)
    return p


def natural_target(normal: np.ndarray, binder: np.ndarray, weight: np.ndarray,
                   fill: float = UNIBOOB_FILL, compress: float = UNIBOOB_COMPRESS) -> np.ndarray:
    """Natural binder target from the normal target and the uniboob reference.

    ``fill`` blends only part of the reference's centre bridge; the front chest
    is then shifted back by ``compress`` world units along -Y with the same
    smooth weight.  At weight 0 both terms vanish exactly, so non-chest geometry
    is preserved.
    """
    normal = np.asarray(normal, dtype=np.float64)
    binder = np.asarray(binder, dtype=np.float64)
    if normal.shape != binder.shape:
        raise ValueError("normal and binder target shapes differ")
    w = np.asarray(weight, dtype=np.float64)
    if w.ndim != 1 or len(w) != len(normal):
        raise ValueError("chest weight and target arrays differ")
    out = normal + (binder - normal) * (float(fill) * w[:, None])
    out[:, 1] -= float(compress) * w
    return out


def _file_signature(files) -> np.ndarray:
    out = [str(CACHE_VERSION)]
    for f in files:
        st = os.stat(f)
        out.append(f"{os.path.normcase(os.path.abspath(str(f)))}|{st.st_mtime_ns}|{st.st_size}")
    return np.array(out)


def _project_target(uf, rs: np.ndarray, paths, label: str, log=nt.log) -> np.ndarray:
    if isinstance(paths, (str, os.PathLike)):
        paths = [paths]
    vs, fs, off = [], [], 0
    for path in paths:
        v, f = uf.mesh(path)
        if len(v) == 0:
            raise ValueError(nt._L(f"参考网格为空：{Path(path).name}", f"reference mesh is empty: {Path(path).name}"))
        vs.append(v)
        fs.append(f + off)
        off += len(v)
    v, f = np.vstack(vs), np.vstack(fs)
    if len(v) == 0:
        raise ValueError(nt._L(f"参考网格为空：{label}", f"reference mesh is empty: {label}"))
    tri, bary, dist = uf.project(rs, v, f)
    mean = float(dist.mean())
    log(f"[UBE UniBoob] {label} reference fit: mean {mean:.4f}")
    if mean > 0.5:
        raise ValueError(nt._L(
            f"参考 {label!r} 与 UBE 2.0 的 3BA 转换参考不匹配（平均距离 {mean:.2f}）。"
            "请确认 UBE 2.0 与 Conversion references 版本一致。",
            f"Reference {label!r} does not match UBE 2.0's 3BA conversion reference "
            f"(mean distance {mean:.2f}). Make sure UBE 2.0 and its Conversion references match."))
    return uf.interp(v, f, tri, bary)


def _load_field(cfg: dict, log=nt.log) -> dict:
    """Build/load the normal-UBE -> UniBoob chest displacement cache."""
    import full_bridge as fb

    fb.configure(cfg)
    env, uf = fb.env, fb.ube_field
    ref_name = str(cfg.get("uniboob_ref") or fb.UNIBOOB_REF_DEFAULT).strip() or fb.UNIBOOB_REF_DEFAULT
    rn, ro = env.conversion_ref()
    if not rn or not ro:
        raise RuntimeError(nt._L(
            "UBE 2.0 的 Conversion references（3BA to UBE 2.0）未安装。"
            "UBE 2.0 UniBoob 几何需要它作为普通 UBE 与 UniBoob 参考的共同参数化；"
            "请启用 UBE 2.0 的 Conversion references，或改用普通 UBE 2.0 来源。",
            "UBE 2.0's Conversion references ('3BA to UBE 2.0') are not installed. "
            "UBE 2.0 UniBoob geometry needs them as the common parameterisation between the normal "
            "UBE body and the UniBoob reference. Enable UBE 2.0's Conversion references or use the "
            "normal UBE 2.0 source."))
    normal_parts = []
    for folder in NORMAL_PARTS:
        path = env.find_shapedata(folder + ".nif", folder)
        if not path:
            raise RuntimeError(nt._L(
                f"找不到 UBE 2.0 普通身体参考 {folder!r}。请启用 UBE 2.0 后再试。",
                f"Normal UBE 2.0 body reference {folder!r} not found. Enable UBE 2.0 and try again."))
        normal_parts.append(path)
    target = env.find_shapedata(ref_name + ".nif", ref_name)
    if not target:
        raise RuntimeError(nt._L(
            f"UniBoob 参考未安装：{ref_name!r}。请启用 UBE 2.0 的 Conversion references"
            f"（至少包含 {ref_name}），或修改设置 uniboob_ref。",
            f"UniBoob reference not installed: {ref_name!r}. Enable UBE 2.0's Conversion references "
            f"(at least {ref_name}) or change uniboob_ref in settings.json."))

    sig = _file_signature([rn, ro] + normal_parts + [target])
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", ref_name).strip("_") or "uniboob"
    cache_dir = env.WORK
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, f"ube_uniboob_v{CACHE_VERSION}_{safe}.npz")
    key = (cache_path, tuple(str(x) for x in sig))
    if key in _MEMO:
        return _MEMO[key]

    rtb_norm = rtb_uni = None
    if os.path.isfile(cache_path):
        try:
            with np.load(cache_path, allow_pickle=False) as z:
                if (list(z["sig"]) == list(sig)
                        and str(z["reference"][0]) == ref_name
                        and z["Rtb_normal"].shape == z["Rtb_uniboob"].shape):
                    rtb_norm = np.array(z["Rtb_normal"], dtype=np.float64)
                    rtb_uni = np.array(z["Rtb_uniboob"], dtype=np.float64)
        except (OSError, ValueError, KeyError, IndexError):
            rtb_norm = rtb_uni = None

    if rtb_norm is None:
        r, _rf = uf.mesh(rn)
        if len(r) == 0:
            raise ValueError(nt._L("3BA to UBE 2.0 参考网格为空。", "The '3BA to UBE 2.0' reference mesh is empty."))
        sliders = uf.read_osd(ro, len(r))
        if not sliders:
            raise ValueError(nt._L(
                "3BA to UBE 2.0 参考 OSD 无法读取或没有滑块数据。",
                "The '3BA to UBE 2.0' reference OSD cannot be read or has no slider data."))
        rs = r + next(iter(sliders.values()))
        rtb_norm = _project_target(uf, rs, normal_parts, NORMAL_LABEL, log)
        rtb_uni = _project_target(uf, rs, target, ref_name, log)
        try:
            np.savez_compressed(
                cache_path,
                Rtb_normal=rtb_norm,
                Rtb_uniboob=rtb_uni,
                sig=sig,
                reference=np.array([ref_name]),
            )
        except OSError as e:
            log(f"[UBE UniBoob] warning: could not save field cache {cache_path}: {e}")

    if rtb_norm.shape != rtb_uni.shape:
        raise ValueError(nt._L(
            "UniBoob 参考场与普通 UBE 参考场的顶点数量不一致。",
            "The UniBoob field and normal UBE field have different vertex counts."))
    raw_delta = rtb_uni - rtb_norm
    if not np.isfinite(raw_delta).all():
        raise ValueError(nt._L("UniBoob 参考场包含无效数值。", "The UniBoob field contains non-finite values."))

    weight = chest_weight(rtb_norm)
    wsum = float(weight.sum())
    chest_mean = float((np.linalg.norm(raw_delta, axis=1) * weight).sum() / wsum) if wsum > 0 else 0.0
    center = ((np.abs(rtb_norm[:, 0]) < 3.0) & (rtb_norm[:, 2] > 88.0)
              & (rtb_norm[:, 2] < 102.0) & (rtb_norm[:, 1] > 1.0))
    center_dy = float(raw_delta[center, 1].mean()) if center.any() else 0.0
    if chest_mean < 0.05 or center_dy < 0.08:
        raise ValueError(nt._L(
            f"参考 {ref_name!r} 没有产生足够的束胸胸部变化"
            f"（胸口前移评分 {center_dy:.3f}、胸部平均位移 {chest_mean:.3f}）。"
            "请使用 UBE 2.0 的 UniBoob 参考（默认 UBE 2.0 Uni_everything）。",
            f"Reference {ref_name!r} does not reshape the chest enough "
            f"(centre forward score {center_dy:.3f}, mean chest shift {chest_mean:.3f}). "
            "Use UBE 2.0's UniBoob reference (default UBE 2.0 Uni_everything)."))

    target = natural_target(rtb_norm, rtb_uni, weight)
    delta = target - rtb_norm
    field = {
        "points": rtb_norm,
        "weighted": delta,
        "delta": delta,
        "reference": ref_name,
        "chest_mean": round(chest_mean, 4),
        "center_forward": round(center_dy, 4),
        "fill": UNIBOOB_FILL,
        "compress": UNIBOOB_COMPRESS,
    }
    _MEMO[key] = field
    return field


def _displace(points: np.ndarray, field: dict, k: int = 8):
    pts = field["points"]
    k = max(1, min(int(k), len(pts)))
    d, i = nt.knn(pts, points, k=k)
    w = 1.0 / (d ** 2 + 1e-4)
    w /= w.sum(1, keepdims=True)
    out = (field["weighted"][i] * w[..., None]).sum(1)
    # Do not extrapolate a chest field onto loose capes far from the body.
    out *= (1.0 - smoothstep(5.0, 8.0, d[:, 0]))[:, None]
    return out, d[:, 0]


def reshape_nif(src_nif: str | Path, dst_nif: str | Path, cfg: dict,
                allowed_names, log=nt.log) -> dict:
    """Patch the chest of the allowed shapes in ``src_nif`` and write ``dst_nif``."""
    src = Path(src_nif)
    dst = Path(dst_nif)
    try:
        if src.resolve() == dst.resolve():
            raise ValueError(nt._L(
                "UniBoob 转换拒绝覆盖源 NIF 本身；源服装必须保持只读。",
                "UniBoob conversion refuses to overwrite the source NIF; source outfits stay read-only."))
    except OSError:
        pass
    field = _load_field(cfg, log)
    from nif_patch import SseNif  # ubecore was added to sys.path by full_bridge.configure

    nif = SseNif(str(src))
    by_name = {s["name"]: s for s in nif.shapes}
    k = int(cfg.get("knn_k", 8))
    stats: list[dict] = []
    total_moved = 0
    max_shift = 0.0
    changed = False
    seen: set[str] = set()
    for name in allowed_names:
        name = (name or "").strip()
        if not name or name in seen or HELPER_SHAPE_RX.match(name):
            continue
        seen.add(name)
        shape = by_name.get(name)
        if shape is None or shape["nverts"] <= 0:
            continue
        pos = nif.positions(shape).astype(np.float64)
        if shape["skinned"]:
            query = pos
        else:
            query = nif.to_global(shape, pos)
        disp, _d0 = _displace(query, field, k=k)
        if len(disp) == 0:
            continue
        shift = np.linalg.norm(disp, axis=1)
        mx = float(shift.max())
        moved = int((shift > 0.05).sum())
        if mx > 1e-4:
            local_disp = disp if shape["skinned"] else nif.to_local_delta(shape, disp)
            nif.set_positions(shape, pos + local_disp)
            changed = True
        if mx > 0.005:
            stats.append({"name": name, "verts": int(len(pos)), "moved": moved, "max_shift": round(mx, 3)})
            total_moved += moved
            max_shift = max(max_shift, mx)

    if not changed or max_shift < 0.05 or total_moved == 0:
        raise ValueError(nt._L(
            "没有找到可束胸的胸部布料：该服装胸口离束胸参考过远、敞开或没有胸部布料"
            "（鞋、手套、饰品等请使用普通 UBE 2.0 来源）。",
            "No binder-able chest fabric was found: the outfit is open at the chest, has no chest "
            "coverage, or sits too far from the body (shoes, gloves and accessories should use the "
            "normal UBE 2.0 source)."))

    dst.parent.mkdir(parents=True, exist_ok=True)
    nif.save(str(dst))
    stats.sort(key=lambda x: (-x["moved"], x["name"].lower()))
    info = {
        "reference": field["reference"],
        "source_body": NORMAL_LABEL,
        "method": "UBE reference common-parameterisation chest field (chest-only)",
        "shapes": stats,
        "moved_vertices": int(total_moved),
        "max_shift": round(float(max_shift), 3),
        "chest_mean": field["chest_mean"],
        "center_forward": field["center_forward"],
    }
    log(nt._L(
        f"   [UniBoob] 胸部重塑: {len(stats)} 个形状，{total_moved} 个顶点，最大位移 {max_shift:.3f}",
        f"   [UniBoob] chest reshape: {len(stats)} shape(s), {total_moved} vertex/vertices, "
        f"max shift {max_shift:.3f}"))
    return info
