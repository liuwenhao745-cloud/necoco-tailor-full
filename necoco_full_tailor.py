#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Necoco Tailor Full - CLI: CBBE/3BA clothing -> complete Necoco BodySlide projects.

This wraps an adapted copy of Desertravel's UBE Tailor conversion engine (GPLv3)
so the user does not have to run UBE Tailor, create a plugin or repoint ESPs.
"""
from __future__ import annotations

import argparse
import sys
import time
import traceback
from pathlib import Path

import nt_core as nt
import full_bridge as fb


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
    cfg = nt.ensure_config(cfg)
    return cfg


def state_label(it, manifest):
    if it["base"].lower() in manifest:
        return "converted"
    if it.get("_ours"):
        return "converted"
    return it.get("state", "")


def scan_items(cfg):
    items = fb.scan_cbbe()
    manifest = fb.manifest_items(cfg)
    return items, manifest


def show_items(items, manifest, limit=80):
    print(f"{'状态':<10} {'CBBE项目':<9} {'类型':<8} {'Base（服装/部件）':<52} {'槽位'}")
    print("-" * 120)
    for it in items[:limit]:
        print(f"{state_label(it, manifest):<10} {it.get('cbbe') or '-':<9} {it.get('kind',''):<8} "
              f"{it['base'][:52]:<52} {it.get('slots')}")
    if len(items) > limit:
        print(f"... 还有 {len(items) - limit} 项；用 --filter 缩小范围")


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(prog="necoco_full_tailor", description="Necoco Tailor Full - CBBE/3BA → Necoco 一步转换")
    ap.add_argument("--settings")
    ap.add_argument("--mo2")
    ap.add_argument("--profile")
    ap.add_argument("--out-dir", help="测试用：绝对输出目录，不修改 modlist")
    sub = ap.add_subparsers(dest="cmd", required=True)

    ps = sub.add_parser("scan")
    ps.add_argument("--filter")
    ps.add_argument("--all-cbbe", action="store_true", help="也包括没有 CBBE/3BA BodySlide 项目、需先生成 CBBE 项目的服装")
    ps.add_argument("--kind", help="clothing / jewelry / device / body")
    ps.add_argument("--show", type=int, default=80)

    pc = sub.add_parser("convert")
    pc.add_argument("--filter")
    pc.add_argument("--all", action="store_true")
    pc.add_argument("--limit", type=int)
    pc.add_argument("--all-cbbe", action="store_true", help="也转换需要 stage1（先生成 CBBE 项目）的服装")
    pc.add_argument("--kind")
    pc.add_argument("--no-enable", action="store_true")
    pc.add_argument("--build", action="store_true")

    pb = sub.add_parser("build")
    pb.add_argument("--timeout", type=int, default=3600)
    sub.add_parser("collect")
    sub.add_parser("enable")
    sub.add_parser("restore")
    sub.add_parser("doctor")
    args = ap.parse_args(argv)
    if args.cmd == "doctor":
        setup_log("doctor")
        cfg = cfg_from_args(args)
        print("Necoco Tailor Full 0.1.0")
        print("MO2:", cfg["mo2_dir"], "| profile:", cfg["profile"])
        fb.configure(cfg)
        print("UBE Tailor core:", getattr(fb.env, "VERSION", "?"), "| READY:", fb.env.READY)
        print("output:", fb.env.OUT_MOD, "| group:", fb.mp.GROUP)
        print("body refs:", [(r[0], r[2]) for r in fb.env.UBE_PARTS])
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
        return 0

    if args.cmd == "restore":
        setup_log("restore")
        cfg = cfg_from_args(args)
        ok, msg = nt.remove_output_mod(cfg)
        print(msg)
        return 0 if ok else 1

    lp = setup_log(args.cmd)
    print("Necoco Tailor Full 0.1.0 | log:", lp)
    try:
        cfg = cfg_from_args(args)
        if args.cmd == "enable":
            ok, msg = nt.try_enable_output_mod(cfg)
            print(msg)
            return 0
        if args.cmd == "collect":
            n, msgs = nt.collect_built_outputs(cfg, nt.active_mods(cfg))
            for m in msgs:
                print(m)
            return 0
        if args.cmd == "build":
            ok, msg = nt.run_bodyslide_build(cfg, nt.active_mods(cfg), timeout=args.timeout)
            print(msg)
            if ok:
                n, msgs = nt.collect_built_outputs(cfg, nt.active_mods(cfg))
                for m in msgs:
                    print(m)
            return 0 if ok else 1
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
            from collections import Counter
            print("states:", dict(Counter(state_label(i, manifest) for i in items)))
            print("total:", len(items))
            show_items(items, manifest, args.show)
            return 0
        if args.cmd == "convert":
            items, manifest = scan_items(cfg)
            items = [i for i in items if i.get("state") != "native"]
            if not args.all_cbbe:
                items = [i for i in items if i.get("cbbe") == "mod"]
            if args.kind:
                items = [i for i in items if i.get("kind") == args.kind]
            items = [i for i in items if i["base"].lower() not in manifest]
            if args.filter:
                q = args.filter.lower()
                items = [i for i in items if q in i["base"].lower() or q in (i.get("plugin") or "").lower()]
            if args.limit:
                items = items[:args.limit]
            if not items:
                print("没有待转换项。")
                return 0
            print(f"待转换: {len(items)} 项（顺序单线程；每套约 5–15 秒，含 stage1 的或无 CBBE 项目的可能更久）")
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

            made, failed, mapping = fb.convert_bases(cfg, bases, by_base, progress=progress)
            print(f"完成: {len(made)} 成功, {len(failed)} 失败, 用时 {round(time.time()-t0,1)}s")
            for x in failed[:20]:
                print("  FAILED:", x)
            if args.out_dir:
                print("测试输出目录:", nt.output_mod_dir(cfg))
            elif not args.no_enable:
                ok, msg = nt.try_enable_output_mod(cfg)
                print(msg)
            print("\n下一步：")
            print("  1) 重启 MO2，让输出模组出现在虚拟文件系统里")
            print(f"  2) BodySlide 选组 '{cfg.get('group')}' -> 勾 Build Morphs -> Batch Build")
            print("  3) 回工具运行 collect（或 GUI 收集构建结果）")
            if args.build:
                ok, msg = nt.run_bodyslide_build(cfg, mods)
                print(msg)
                if ok:
                    nt.collect_built_outputs(cfg, mods)
            return 0 if not failed else 1
        return 1
    except Exception as e:
        print("ERROR:", e)
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
