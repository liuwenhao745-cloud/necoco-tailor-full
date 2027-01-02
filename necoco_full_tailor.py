#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Necoco Tailor Full - CLI: CBBE/3BA, UniBoob or UBE 2.0 clothing -> complete Necoco projects.

This wraps an adapted copy of Desertravel's UBE Tailor conversion engine (GPLv3)
for CBBE/3BA input, and keeps the former Necoco Tailor 0.1.0 kNN transfer for
outfits that are already UBE 2.0.  UBE 2.0 outfits can also use the UniBoob
(binder) chest reshape.  No plugin/ESP redirect is needed in either path.
Use `--lang en` anywhere on the command line (or set "language": "en" in
settings.json) for English output.
"""
from __future__ import annotations

import argparse
import sys
import time
import traceback
from pathlib import Path

import i18n
import nt_core as nt
import full_bridge as fb
import ube_bridge as ub

_CLI_LANG_OVERRIDE = None


def T(zh: str, en: str) -> str:
    return i18n.choose(nt.get_language(), zh, en)


def _extract_lang(argv):
    """Pull --lang / --lang=... from anywhere in argv; return (clean_argv, lang)."""
    clean = []
    lang = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--lang":
            if i + 1 < len(argv):
                lang = argv[i + 1]
                i += 2
                continue
            i += 1
            continue
        if a.startswith("--lang="):
            lang = a.split("=", 1)[1]
            i += 1
            continue
        clean.append(a)
        i += 1
    return clean, i18n.normalize_lang(lang) if lang is not None else None


def _arg_value(argv, name, default=""):
    for i, a in enumerate(argv):
        if a == name and i + 1 < len(argv):
            return argv[i + 1]
        if a.startswith(name + "="):
            return a.split("=", 1)[1]
    return default


def setup_log(name):
    d = nt.TOOL_DIR / "logs"
    d.mkdir(exist_ok=True)
    lp = d / f"{name}_{time.strftime('%Y%m%d_%H%M%S')}.log"

    def _log(msg=""):
        print(msg, flush=True)
        try:
            with open(lp, "a", encoding="utf-8") as f:
                f.write(str(msg) + "\n")
        except Exception:
            pass

    nt.set_logger(_log)
    return lp


def cfg_from_args(args):
    cfg = nt.ensure_config(nt.load_config(args.settings))
    if args.mo2:
        cfg["mo2_dir"] = args.mo2
        cfg["mods_dir"] = str(Path(args.mo2) / "mods")
    if args.profile:
        cfg["profile"] = args.profile
    if getattr(args, "out_dir", None):
        cfg["output_mod"] = str(Path(args.out_dir).resolve())
    if getattr(args, "no_unify_body", False):
        cfg["unify_body"] = False
    if getattr(args, "uniboob_ref", None):
        cfg["uniboob_ref"] = args.uniboob_ref.strip()
    if _CLI_LANG_OVERRIDE:
        cfg["language"] = _CLI_LANG_OVERRIDE
    cfg["language"] = i18n.normalize_lang(cfg.get("language", "zh"))
    nt.set_language(cfg["language"])
    cfg = nt.ensure_config(cfg)
    return cfg


def state_label(it, manifest, mode="normal"):
    rec = manifest.get(it["base"].lower())
    if rec is not None:
        if mode != "uniboob" or fb.item_mode(rec) == "uniboob":
            return "converted"
        return "converted-normal"
    if it.get("_ours") and mode != "uniboob":
        return "converted"
    return it.get("state", "")


def scan_items(cfg):
    items = fb.scan_cbbe()
    manifest = fb.manifest_items(cfg)
    return items, manifest


def show_items(items, manifest, limit=80, mode="normal"):
    if T("zh", "en") == "zh":
        print(f"{'状态':<10} {'CBBE项目':<9} {'类型':<8} {'Base（服装/部件）':<52} {'槽位'}")
    else:
        print(f"{'State':<10} {'CBBE':<9} {'Kind':<8} {'Base (outfit/part)':<52} {'Slots'}")
    print("-" * 120)
    for it in items[:limit]:
        print(f"{state_label(it, manifest, mode):<10} {it.get('cbbe') or '-':<9} {it.get('kind',''):<8} "
              f"{it['base'][:52]:<52} {it.get('slots')}")
    if len(items) > limit:
        print(T(f"... 还有 {len(items) - limit} 项；用 --filter 缩小范围",
                f"... {len(items) - limit} more item(s); use --filter to narrow the list"))


def ube_state_label(it, manifest, mode: str = "normal") -> str:
    rec = (manifest.get("items") or {}).get(it.key)
    if isinstance(rec, dict) and not rec.get("superseded_by_unified_body"):
        if mode != "uniboob" or fb.item_mode(rec) == "uniboob":
            return "converted"
        return "converted-normal"
    return it.status


def show_ube_items(items, manifest, limit=80, mode: str = "normal"):
    if T("zh", "en") == "zh":
        print(f"{'状态':<16} {'原滑块':>6} {'缺':>4} {'来源模组':<38} {'UBE 服装 SliderSet'}")
    else:
        print(f"{'State':<16} {'Sliders':>7} {'Miss':>4} {'Source mod':<38} {'UBE outfit SliderSet'}")
    print("-" * 125)
    for it in items[:limit]:
        print(f"{ube_state_label(it, manifest, mode):<16} {it.n_sliders:>7} {it.missing:>4} "
              f"{it.mod[:38]:<38} {it.set_name[:70]}")
    if len(items) > limit:
        print(T(f"... 还有 {len(items) - limit} 项；用 --filter 缩小范围",
                f"... {len(items) - limit} more item(s); use --filter to narrow the list"))


def collect_exit_code(cfg, msgs):
    if any("[error]" in (m or "") for m in msgs):
        return 1
    if cfg.get("unify_body", True):
        try:
            st = (nt.load_manifest(nt.output_mod_dir(cfg)).get("body_unify") or {}).get("status")
        except Exception:
            st = None
        if st not in ("built", "fallback_native"):
            return 1
    return 0


def main(argv=None):
    global _CLI_LANG_OVERRIDE
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    clean_argv, lang_override = _extract_lang(raw_argv)
    _CLI_LANG_OVERRIDE = lang_override
    settings_arg = _arg_value(clean_argv, "--settings")
    cfg_for_help = nt.load_config(settings_arg or None)
    help_lang = lang_override or i18n.normalize_lang(cfg_for_help.get("language", "zh"))
    nt.set_language(help_lang)

    ap = argparse.ArgumentParser(
        prog="necoco_full_tailor",
        description=T("Necoco Tailor Full - CBBE/3BA、UniBoob 或 UBE 2.0 服装 → 完整 Necoco（支持 --lang zh|en）",
                      "Necoco Tailor Full - CBBE/3BA, UniBoob or UBE 2.0 outfits → complete Necoco (supports --lang zh|en)"),
    )
    ap.add_argument("--settings", help=T("自定义 settings.json 路径", "custom settings.json path"))
    ap.add_argument("--mo2", help=T("MO2 根目录", "MO2 root folder"))
    ap.add_argument("--profile", help=T("MO2 profile", "MO2 profile"))
    ap.add_argument("--out-dir", help=T("测试用：绝对输出目录，不修改 modlist", "test only: absolute output folder; does not edit modlist"))
    ap.add_argument("--no-unify-body", action="store_true", help=T("关闭自动统一裸体到 UBE Necoco", "disable automatic UBE Necoco body unification"))
    ap.add_argument("--uniboob-ref", metavar="SLIDERSET",
                    help=T("UniBoob 模式使用的参考 ShapeData 名（默认 UBE 2.0 Uni_everything）",
                           "UniBoob mode reference ShapeData name (default UBE 2.0 Uni_everything)"))
    ap.add_argument("--lang", metavar="zh|en", help=T("界面/输出语言（可在命令任意位置指定）", "interface/output language (may be placed anywhere on the command line)"))
    sub = ap.add_subparsers(dest="cmd", required=True)

    ps = sub.add_parser("scan", help=T("扫描可转换服装", "scan convertible outfits"))
    ps.add_argument("--filter", help=T("按名称/插件筛选", "filter by name/plugin"))
    ps.add_argument("--source", choices=("cbbe", "ube", "uniboob", "ube-uniboob"), default="cbbe",
                    help=T("扫描来源：cbbe（CBBE/3BA → Necoco）、uniboob（CBBE/3BA 束胸 UniBoob 参考）、ube（UBE 2.0 → Necoco 滑块传递）或 ube-uniboob（UBE 2.0 束胸 UniBoob）",
                           "input source: cbbe (CBBE/3BA → Necoco), uniboob (CBBE/3BA → Necoco with the UniBoob reference), ube (UBE 2.0 → Necoco slider transfer) or ube-uniboob (UBE 2.0 → Necoco UniBoob binder)"))
    ps.add_argument("--status", help=T("按状态筛选（如 pending / converted；UBE：ube-only / partial / ready / converted）",
                                       "filter by state (e.g. pending / converted; UBE: ube-only / partial / ready / converted)"))
    ps.add_argument("--all-cbbe", action="store_true", help=T("也包括没有 CBBE/3BA BodySlide 项目、需先生成 CBBE 项目的服装",
                                                               "also include outfits without a CBBE/3BA BodySlide project (needs CBBE project generation)"))
    ps.add_argument("--kind", help="clothing / jewelry / device / body")
    ps.add_argument("--show", type=int, default=80, help=T("最多显示条数", "maximum rows to show"))

    pc = sub.add_parser("convert", help=T("转换选中/筛选服装", "convert selected/filtered outfits"))
    pc.add_argument("--filter", help=T("按名称/插件筛选", "filter by name/plugin"))
    pc.add_argument("--all", action="store_true", help=T("转换全部", "convert all"))
    pc.add_argument("--limit", type=int, help=T("最多转换数量", "maximum number of items"))
    pc.add_argument("--source", choices=("cbbe", "ube", "uniboob", "ube-uniboob"), default="cbbe",
                    help=T("转换来源：cbbe（CBBE/3BA → Necoco）、uniboob（CBBE/3BA 束胸 UniBoob 参考）、ube（UBE 2.0 → Necoco 滑块传递）或 ube-uniboob（UBE 2.0 束胸 UniBoob）",
                           "input source: cbbe (CBBE/3BA → Necoco), uniboob (CBBE/3BA → Necoco with the UniBoob reference), ube (UBE 2.0 → Necoco slider transfer) or ube-uniboob (UBE 2.0 → Necoco UniBoob binder)"))
    redo_grp = pc.add_mutually_exclusive_group()
    redo_grp.add_argument("--redo", action="store_true",
                          help=T("重新转换已转换项（当前默认开启，保留为兼容参数）",
                                 "re-convert already converted items (now the default; kept for compatibility)"))
    redo_grp.add_argument("--no-redo", action="store_true",
                          help=T("只转换尚未转换的项，跳过已转换项",
                                 "only convert items not converted yet (skip already converted ones)"))
    pc.add_argument("--workers", type=int, help=T("并行转换的进程数（默认读取 settings 的 convert_workers，未设置为 1）",
                                                  "number of parallel conversion processes (default: convert_workers in settings, else 1)"))
    pc.add_argument("--all-cbbe", action="store_true", help=T("也转换需要 stage1（先生成 CBBE 项目）的服装",
                                                               "also convert outfits requiring stage1 (CBBE project generation)"))
    pc.add_argument("--kind", help="clothing / jewelry / device / body")
    pc.add_argument("--no-enable", action="store_true", help=T("不自动启用输出模组", "do not auto-enable the output mod"))
    pc.add_argument("--build", action="store_true", help=T("转换后自动构建（需已就绪的 MO2 VFS）", "build after conversion (requires ready MO2 VFS)"))

    pb = sub.add_parser("build", help=T("BodySlide 自动构建", "BodySlide auto build"))
    pb.add_argument("--timeout", type=int, default=3600, help=T("BodySlide 超时秒数", "BodySlide timeout in seconds"))
    pb.add_argument("--body-only", action="store_true", help=T("只构建统一裸体项目（快速，不重建全部服装）",
                                                               "build only the unified body projects (fast; does not rebuild all outfits)"))
    sub.add_parser("collect", help=T("收集 BodySlide 构建结果", "collect BodySlide build results"))
    sub.add_parser("enable", help=T("置顶输出并禁用冲突身体包", "move output to top and disable conflicting body mods"))
    sub.add_parser("restore", help=T("移除输出模组并备份", "remove and back up the output mod"))
    sub.add_parser("doctor", help=T("环境与状态检查", "environment/status check"))
    args = ap.parse_args(clean_argv)

    if args.cmd == "doctor":
        setup_log("doctor")
        cfg = cfg_from_args(args)
        print(f"Necoco Tailor Full {nt.VERSION}")
        print("MO2:", cfg["mo2_dir"], "| profile:", cfg["profile"])
        print(T("语言:", "Language:"), cfg.get("language"),
              "| " + T("统一裸体:", "unify body:"), cfg.get("unify_body"),
              "| " + T("回退模组:", "fallback mod:"), cfg.get("body_fallback_mod"),
              "| " + T("冲突模组:", "conflict mods:"), cfg.get("body_conflict_mods") or [])
        fb.configure(cfg)
        print("UBE Tailor core:", getattr(fb.env, "VERSION", "?"), "| READY:", fb.env.READY)
        print("output:", fb.env.OUT_MOD, "| group:", fb.mp.GROUP)
        print("body refs:", [(r[0], r[2]) for r in fb.env.UBE_PARTS])
        print("UniBoob reference:", cfg.get("uniboob_ref") or fb.UNIBOOB_REF_DEFAULT,
              "| UBE 2.0 common reference: 3BA to UBE 2.0")
        refs = fb.load_necoco_refs()
        for r in refs:
            print(" Ref:", r.key, r.shape, len(r.verts), "verts", len(r.sliders), "sliders")
        try:
            ref = fb.ube_field.load_cache()
            print("field cache:", ref["Rtb"].shape, "| ok")
        except Exception as e:
            print("field cache ERROR:", e)
        print("BodySlide:", nt.find_bodyslide(cfg, nt.active_mods(cfg)))
        print("VFS active:", nt.vfs_ready(cfg))
        print("manifest items:", len(fb.manifest_items(cfg)))
        try:
            bu = nt.load_manifest(nt.output_mod_dir(cfg)).get("body_unify") or {}
            if bu:
                print("unified body:", bu.get("status"), "| prepared:", bu.get("prepared_at"),
                      "| fallback used:", bool(bu.get("fallback_used")),
                      "| projects:", [p.get("set_name") for p in bu.get("projects") or []])
                print("unified targets:", bu.get("target_files") or [])
            else:
                print(T("统一裸体: 尚未准备", "unified body: not prepared yet"))
        except Exception as e:
            print("unified body state ERROR:", e)
        return 0

    if args.cmd == "restore":
        setup_log("restore")
        cfg = cfg_from_args(args)
        ok, msg = nt.remove_output_mod(cfg)
        print(msg)
        return 0 if ok else 1

    lp = setup_log(args.cmd)
    print(f"Necoco Tailor Full {nt.VERSION} | " + T("日志:", "log:") + f" {lp}")
    try:
        cfg = cfg_from_args(args)
        if args.cmd == "enable":
            if cfg.get("unify_body", True):
                res = nt.ensure_unified_body_project(cfg, nt.active_mods(cfg))
                print(res.get("message") or "")
            ok, msg = nt.try_enable_output_mod(cfg)
            print(msg)
            return 0 if ok else 1
        if args.cmd == "collect":
            n, msgs = nt.collect_built_outputs(cfg, nt.active_mods(cfg))
            for m in msgs:
                if m:
                    print(m)
            return collect_exit_code(cfg, msgs)
        if args.cmd == "build":
            if not args.body_only:
                print(T(f"提示：完整组 '{cfg.get('group')}' 含全部已转换服装；如果服装已构建过、只需统一裸体，请改用 build --body-only。",
                        f"Note: the full group '{cfg.get('group')}' contains all converted outfits; if outfits were already built and you only need to unify the body, use 'build --body-only'."))
            ok, msg = nt.run_bodyslide_build(cfg, nt.active_mods(cfg), timeout=args.timeout,
                                              body_only=args.body_only)
            print(msg)
            if ok:
                n, msgs = nt.collect_built_outputs(cfg, nt.active_mods(cfg))
                for m in msgs:
                    if m:
                        print(m)
                return collect_exit_code(cfg, msgs)
            return 1
        source = getattr(args, "source", "cbbe")
        mode = "uniboob" if source == "uniboob" else "normal"
        is_ube_source = source in ("ube", "ube-uniboob")
        ube_mode = "uniboob" if source == "ube-uniboob" else "normal"
        if is_ube_source and args.cmd == "scan":
            items, manifest = ub.scan(cfg, field_mode=ube_mode)
            if getattr(args, "status", None):
                items = [i for i in items if ube_state_label(i, manifest, ube_mode) == args.status]
            if args.filter:
                q = args.filter.lower()
                items = [i for i in items if q in i.set_name.lower() or q in i.mod.lower()
                         or q in (i.output_file or "").lower()]
            from collections import Counter
            print(T("状态: ", "states: "), dict(Counter(ube_state_label(i, manifest, ube_mode) for i in items)))
            print(T("总数: ", "total: "), len(items))
            show_ube_items(items, manifest, args.show, mode=ube_mode)
            return 0
        if is_ube_source and args.cmd == "convert":
            use_redo = not bool(getattr(args, "no_redo", False))
            mods = nt.active_mods(cfg)
            items, manifest = ub.scan(cfg, field_mode=ube_mode)
            pending = ub.pending_for_conversion(items, manifest, redo=use_redo,
                                                field_mode=ube_mode)
            if args.filter:
                q = args.filter.lower()
                pending = [i for i in pending if q in i.set_name.lower() or q in i.mod.lower()
                           or q in (i.output_file or "").lower()]
            if args.limit:
                pending = pending[:args.limit]
            if not pending:
                print(T("没有可转换的 UBE 服装项。", "No UBE outfits to convert."))
                return 0
            if ube_mode == "uniboob":
                ref_name = cfg.get("uniboob_ref") or fb.UNIBOOB_REF_DEFAULT
                print(T(
                    f"将转换: {len(pending)} 个 UBE SliderSet（UniBoob 束胸几何 + kNN 滑块传递，参考 {ref_name}；"
                    "保留原有 UBE 滑块，并补全缺失的 Necoco 滑块；约 2–8 秒/项。"
                    "鞋、手套、敞开胸口或没有胸部布料的项目会失败，请只选覆盖胸口的上衣/连衣裙）",
                    f"To convert: {len(pending)} UBE SliderSet(s) (UniBoob chest geometry + kNN slider transfer, "
                    f"reference {ref_name}; keeps the original UBE sliders and adds missing Necoco sliders; "
                    "about 2–8 s each. Shoes, gloves, open-front and non-chest items will fail - select only "
                    "chest-covering tops/dresses)"))
            else:
                print(T(f"将转换: {len(pending)} 个 UBE SliderSet（kNN 滑块传递，约 1–3 秒/项；只补全缺失的 Necoco 滑块，不重做几何/权重）",
                        f"To convert: {len(pending)} UBE SliderSet(s) (kNN slider transfer, about 1–3 s each; adds missing Necoco sliders only, no geometry/weight rebuild)"))
            t0 = time.time()

            def ube_progress(i, total, it, setname, err):
                print(f"[{i}/{total}] {it.set_name}")
                if err:
                    print("   !! " + err)

            made, failed = ub.convert_items(cfg, pending, progress=ube_progress,
                                            redo=use_redo, field_mode=ube_mode)
            print(T(f"完成: {made} 成功, {len(failed)} 失败, 用时 {round(time.time()-t0,1)}s",
                    f"Done: {made} succeeded, {len(failed)} failed, {round(time.time()-t0,1)}s"))
            for x in failed[:20]:
                print("  FAILED:", x)
            if cfg.get("unify_body", True):
                res = nt.ensure_unified_body_project(cfg, mods)
                print(res.get("message") or "")
            if args.out_dir:
                print(T("测试输出目录: ", "Test output folder: ") + str(nt.output_mod_dir(cfg)))
            elif not args.no_enable:
                ok, msg = nt.try_enable_output_mod(cfg)
                print(msg)
            try:
                mods = nt.active_mods(cfg)
            except Exception:
                pass
            print(T("\n下一步：", "\nNext steps:"))
            print(T("  1) 重启 MO2，让输出模组出现在虚拟文件系统里",
                    "  1) Restart MO2 so the output mod appears in the virtual file system"))
            print(T(f"  2) BodySlide 选组 '{cfg.get('group')}' -> 勾 Build Morphs -> Batch Build（组内已含统一裸体项目和转换后的 UBE 服装）",
                    f"  2) In BodySlide select group '{cfg.get('group')}' -> tick Build Morphs -> Batch Build (converted UBE outfits and the unified body projects are in the group)"))
            print(T("  3) 回工具运行 collect（或 GUI 收集构建结果）；会自动写入标准路径 + !UBE 路径",
                    "  3) Run collect here (or click Collect in the GUI); it writes the standard path + !UBE path automatically"))
            build_ok = True
            if args.build:
                ok, msg = nt.run_bodyslide_build(cfg, mods)
                print(msg)
                build_ok = ok
                if ok:
                    n, msgs = nt.collect_built_outputs(cfg, mods)
                    for m in msgs:
                        if m:
                            print(m)
                    build_ok = collect_exit_code(cfg, msgs) == 0
            return 0 if not failed and build_ok else 1
        fb.configure(cfg)
        mods = nt.active_mods(cfg)
        if args.cmd == "scan":
            items, manifest = scan_items(cfg)
            if not args.all_cbbe:
                items = [i for i in items if i.get("cbbe") == "mod"]
            if args.kind:
                items = [i for i in items if i.get("kind") == args.kind]
            if args.filter:
                q = args.filter.lower()
                items = [i for i in items if q in i["base"].lower() or q in (i.get("plugin") or "").lower()]
            if args.status:
                items = [i for i in items if state_label(i, manifest) == args.status or i.get("state") == args.status]
            from collections import Counter
            print("states:", dict(Counter(state_label(i, manifest, mode) for i in items)))
            print("total:", len(items))
            show_items(items, manifest, args.show, mode=mode)
            return 0
        if args.cmd == "convert":
            use_redo = not bool(getattr(args, "no_redo", False))
            items, manifest = scan_items(cfg)
            items = [i for i in items if i.get("state") != "native"]
            if not args.all_cbbe:
                items = [i for i in items if i.get("cbbe") == "mod"]
            if args.kind:
                items = [i for i in items if i.get("kind") == args.kind]
            items = fb.select_cbbe_items(items, manifest, mode, redo=use_redo)
            if args.filter:
                q = args.filter.lower()
                items = [i for i in items if q in i["base"].lower() or q in (i.get("plugin") or "").lower()]
            if args.limit:
                items = items[:args.limit]
            if not items:
                print(T("没有可转换项。", "No items to convert."))
                return 0
            workers = max(1, int(getattr(args, "workers", None) or cfg.get("convert_workers") or 1))
            if mode == "uniboob":
                print(T(f"UniBoob 模式：使用束胸参考 {cfg.get('uniboob_ref') or fb.UNIBOOB_REF_DEFAULT}（仅 CBBE/3BA）",
                        f"UniBoob mode: using the binder reference {cfg.get('uniboob_ref') or fb.UNIBOOB_REF_DEFAULT} (CBBE/3BA only)"))
            print(T(f"将转换: {len(items)} 项（{workers} 个进程并行；每套约 5–15 秒，含 stage1 的或无 CBBE 项目的可能更久）",
                    f"To convert: {len(items)} item(s) ({workers} parallel process(es); about 5–15 seconds each; stage1 or missing CBBE projects may take longer)"))
            by_base = {i["base"].lower(): i for i in items}
            bases = [i["base"] for i in items]
            t0 = time.time()

            def progress(i, total, base, setname, err, lines):
                print(f"[{i}/{total}] {base}")
                for l in (lines or [])[-4:]:
                    if l.startswith("   ") or l.startswith("=="):
                        print("   " + l.strip()[:240])
                if err:
                    print("   !! " + err)

            made, failed, mapping = fb.convert_bases(cfg, bases, by_base, progress=progress, field_mode=mode,
                                                     workers=workers)
            print(T(f"完成: {len(made)} 成功, {len(failed)} 失败, 用时 {round(time.time()-t0,1)}s",
                    f"Done: {len(made)} succeeded, {len(failed)} failed, {round(time.time()-t0,1)}s"))
            for x in failed[:20]:
                print("  FAILED:", x)
            if cfg.get("unify_body", True):
                res = nt.ensure_unified_body_project(cfg, mods)
                print(res.get("message") or "")
            if args.out_dir:
                print(T("测试输出目录: ", "Test output folder: ") + str(nt.output_mod_dir(cfg)))
            elif not args.no_enable:
                ok, msg = nt.try_enable_output_mod(cfg)
                print(msg)
            try:
                mods = nt.active_mods(cfg)
            except Exception:
                pass
            print(T("\n下一步：", "\nNext steps:"))
            print(T("  1) 重启 MO2，让输出模组出现在虚拟文件系统里",
                    "  1) Restart MO2 so the output mod appears in the virtual file system"))
            print(T(f"  2) BodySlide 选组 '{cfg.get('group')}' -> 勾 Build Morphs -> Batch Build（组内已含统一裸体项目）",
                    f"  2) In BodySlide select group '{cfg.get('group')}' -> tick Build Morphs -> Batch Build (the unified body projects are already in the group)"))
            print(T("  3) 回工具运行 collect（或 GUI 收集构建结果）；会自动写入标准路径 + !UBE 路径",
                    "  3) Run collect here (or click Collect in the GUI); it writes the standard path + !UBE path automatically"))
            build_ok = True
            if args.build:
                ok, msg = nt.run_bodyslide_build(cfg, mods)
                print(msg)
                build_ok = ok
                if ok:
                    n, msgs = nt.collect_built_outputs(cfg, mods)
                    for m in msgs:
                        if m:
                            print(m)
                    build_ok = collect_exit_code(cfg, msgs) == 0
            return 0 if not failed and build_ok else 1
        return 1
    except Exception as e:
        print(T("错误: ", "ERROR: ") + str(e))
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
