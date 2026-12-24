#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Necoco Tailor Full GUI - CBBE/3BA -> complete Necoco, one click."""
from __future__ import annotations

import os
import queue
import threading
import time
import traceback
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

import nt_core as nt
import full_bridge as fb

STATUS_CN = {"pending": "待转换", "built": "已转换(UBE Tailor)", "done": "已转换", "converted": "已转换",
             "oldrim": "旧版LE网格", "missing": "缺少网格", "head": "头部件"}
CBBE_CN = {"mod": "已有CBBE/3BA项目", "made": "已生成CBBE项目", "": "需先生成CBBE项目"}


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(f"Necoco Tailor Full {nt.VERSION} — CBBE/3BA → Necoco 一步转换")
        self.root.geometry("1300x840")
        self.root.minsize(1000, 660)
        try:
            self._icon = tk.PhotoImage(file=str(nt.TOOL_DIR / "tailor_icon_custom_32.png"))
            self.root.iconphoto(True, self._icon)
        except Exception:
            pass
        self.cfg = nt.ensure_config(nt.load_config())
        self.items = []
        self.filtered = []
        self.manifest = {}
        self.q = queue.Queue()
        self.busy = False
        self.buttons = []
        self._build_ui()
        nt.set_logger(lambda m: self.q.put(("log", str(m))))
        self.root.after(100, self._poll)
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self._log(f"Necoco Tailor Full {nt.VERSION} 已启动。")
        self._log("CBBE/3BA 服装 → 完整 Necoco 一步转换（内置适配的 UBE Tailor 转换引擎，无需插件/ESP重定向）。")
        self._log(f"MO2: {self.cfg['mo2_dir']} | profile: {self.cfg['profile']} | 输出组: {self.cfg['group']}")
        self.root.after(250, self._auto_scan)

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=(10, 8, 10, 4)); top.pack(fill="x")
        ttk.Label(top, text="MO2 目录:").grid(row=0, column=0, sticky="w")
        self.mo2_var = tk.StringVar(value=self.cfg.get("mo2_dir", ""))
        ttk.Entry(top, textvariable=self.mo2_var, width=70).grid(row=0, column=1, sticky="we", padx=4)
        ttk.Label(top, text="Profile:").grid(row=0, column=2, sticky="e", padx=(10, 2))
        self.profile_var = tk.StringVar(value=self.cfg.get("profile", ""))
        ttk.Entry(top, textvariable=self.profile_var, width=24).grid(row=0, column=3, sticky="w")
        ttk.Label(top, text="（改 MO2/profile 后需重启工具）", foreground="#777").grid(row=0, column=4, sticky="w", padx=6)
        ttk.Label(top, text="输出模组:").grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.out_var = tk.StringVar(value=self.cfg.get("output_mod", "Necoco Tailor Full Output"))
        ttk.Entry(top, textvariable=self.out_var, width=38).grid(row=1, column=1, sticky="w", padx=4, pady=(6, 0))
        self.info_var = tk.StringVar(value="尚未扫描。")
        ttk.Label(top, textvariable=self.info_var, foreground="#444").grid(row=1, column=2, columnspan=3, sticky="w", pady=(6, 0))
        top.columnconfigure(1, weight=1)

        bar = ttk.Frame(self.root, padding=(10, 4, 10, 2)); bar.pack(fill="x")
        ttk.Label(bar, text="筛选:").pack(side="left")
        self.filter_var = tk.StringVar()
        ent = ttk.Entry(bar, textvariable=self.filter_var, width=36); ent.pack(side="left", padx=4)
        ent.bind("<Return>", lambda e: self._apply_filter())
        ttk.Button(bar, text="应用", command=self._apply_filter).pack(side="left", padx=2)
        self.only_cbbe = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="只看已有 CBBE/3BA BodySlide 项目", variable=self.only_cbbe,
                        command=self._apply_filter).pack(side="left", padx=(10, 2))
        ttk.Button(bar, text="全选", command=self._select_all).pack(side="left", padx=(10, 2))
        ttk.Button(bar, text="只选待处理", command=self._select_pending).pack(side="left", padx=2)
        ttk.Button(bar, text="清除", command=lambda: self.tree.selection_remove(self.tree.selection())).pack(side="left", padx=2)
        self.count_var = tk.StringVar(value=""); ttk.Label(bar, textvariable=self.count_var, foreground="#555").pack(side="right")

        mid = ttk.Frame(self.root, padding=(10, 4, 10, 4)); mid.pack(fill="both", expand=True)
        cols = ("base", "plugin", "kind", "slots", "cbbe", "status")
        self.tree = ttk.Treeview(mid, columns=cols, show="headings", selectmode="extended")
        for c, title, w, anchor in [("base", "服装 / 部件 Base", 430, "w"), ("plugin", "来源插件", 260, "w"),
                                     ("kind", "类型", 80, "center"), ("slots", "槽位", 120, "center"),
                                     ("cbbe", "CBBE/3BA 项目", 170, "center"), ("status", "状态", 130, "center")]:
            self.tree.heading(c, text=title); self.tree.column(c, width=w, anchor=anchor, stretch=(c in ("base", "plugin")))
        vsb = ttk.Scrollbar(mid, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(mid, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew"); vsb.grid(row=0, column=1, sticky="ns"); hsb.grid(row=1, column=0, sticky="ew")
        mid.rowconfigure(0, weight=1); mid.columnconfigure(0, weight=1)
        self.tree.bind("<Double-1>", lambda e: self._on_double())

        act = ttk.Frame(self.root, padding=(10, 4, 10, 4)); act.pack(fill="x")
        self.btn_scan = ttk.Button(act, text="① 扫描 CBBE/3BA 服装", command=self._scan)
        self.btn_scan.pack(side="left", padx=3)
        self.btn_all = ttk.Button(act, text="⚡ 一键转换筛选下全部待处理", command=lambda: self._convert(False))
        self.btn_all.pack(side="left", padx=3)
        self.btn_sel = ttk.Button(act, text="转换选中", command=lambda: self._convert(True)); self.btn_sel.pack(side="left", padx=3)
        self.btn_build = ttk.Button(act, text="② 自动构建 (需从 MO2 启动)", command=self._build); self.btn_build.pack(side="left", padx=(16, 3))
        self.btn_collect = ttk.Button(act, text="收集 BodySlide 构建结果", command=self._collect); self.btn_collect.pack(side="left", padx=3)
        self.btn_enable = ttk.Button(act, text="启用输出模组", command=self._enable); self.btn_enable.pack(side="left", padx=3)
        self.btn_remove = ttk.Button(act, text="移除输出模组", command=self._remove); self.btn_remove.pack(side="left", padx=3)
        self.buttons = [self.btn_scan, self.btn_all, self.btn_sel, self.btn_build, self.btn_collect, self.btn_enable, self.btn_remove]

        prog = ttk.Frame(self.root, padding=(10, 0, 10, 4)); prog.pack(fill="x")
        self.progress = ttk.Progressbar(prog, mode="determinate"); self.progress.pack(fill="x")
        logf = ttk.LabelFrame(self.root, text="日志 / 下一步提示", padding=(8, 4, 8, 6)); logf.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.logbox = scrolledtext.ScrolledText(logf, height=12, font=("Consolas", 9), wrap="word"); self.logbox.pack(fill="both", expand=True)
        self.logbox.configure(state="disabled")

    def _log(self, msg):
        line = f"[{time.strftime('%H:%M:%S')}] {msg}"
        self.logbox.configure(state="normal"); self.logbox.insert("end", line + "\n"); self.logbox.see("end"); self.logbox.configure(state="disabled")

    def _poll(self):
        try:
            while True:
                kind, payload = self.q.get_nowait()
                if kind == "log": self._log(payload)
                elif kind == "progress":
                    cur, total, text = payload; self.progress.configure(maximum=max(1, total), value=cur); self.count_var.set(text)
                elif kind == "done": self._done(payload)
        except queue.Empty:
            pass
        self.root.after(100, self._poll)

    def _ui_cfg(self):
        c = nt.ensure_config(dict(self.cfg))
        if self.mo2_var.get().strip():
            c["mo2_dir"] = self.mo2_var.get().strip(); c["mods_dir"] = str(Path(c["mo2_dir"]) / "mods")
        c["profile"] = self.profile_var.get().strip() or c.get("profile", "")
        c["output_mod"] = self.out_var.get().strip() or c.get("output_mod", "Necoco Tailor Full Output")
        return c

    def _save_cfg(self):
        c = self._ui_cfg(); c["mods_dir"] = str(Path(c["mo2_dir"]) / "mods"); self.cfg = c
        nt.save_config(c); return c

    def _set_busy(self, busy):
        self.busy = busy
        for b in self.buttons:
            if b is self.btn_build:
                b.configure(state=("normal" if not busy and nt.vfs_ready(self._ui_cfg()) else "disabled"))
            else:
                b.configure(state="disabled" if busy else "normal")

    def _start(self, fn, kind):
        if self.busy: return
        self._save_cfg(); self._set_busy(True); self.progress.configure(value=0); self.count_var.set("处理中…")
        def runner():
            try:
                p = fn(); p["kind"] = kind
            except Exception as e:
                p = {"kind": kind, "error": str(e)}; self.q.put(("log", traceback.format_exc()))
            self.q.put(("done", p))
        threading.Thread(target=runner, daemon=True).start()

    def _done(self, p):
        self._set_busy(False); kind = p.get("kind"); err = p.get("error")
        if err:
            self._log("错误: " + err); messagebox.showerror("Necoco Tailor Full", err); return
        if kind == "scan":
            self.items = p["items"]; self.manifest = p["manifest"]; self._apply_filter()
            self.info_var.set(p["info"]); self._log(f"扫描完成：显示 {len(self.filtered)} 项。")
            if p.get("note"): self._log(p["note"])
        elif kind == "convert":
            ok, failed = p["ok"], p["failed"]
            self._log(f"转换完成：{ok} 成功，{len(failed)} 失败。" + (f" 失败示例: {failed[:3]}" if failed else ""))
            self.info_var.set(f"转换完成：{ok} 成功，{len(failed)} 失败。")
            if p.get("enable_note"): self._log(p["enable_note"])
            nxt = ("下一步：\n"
                   "1) 重启 MO2（让新的输出模组进入虚拟文件系统）\n"
                   "2) BodySlide 选组 '" + self._ui_cfg()["group"] + "' -> 勾 Build Morphs -> Batch Build\n"
                   "3) 回工具点“收集 BodySlide 构建结果”\n\n"
                   "若要自动构建：重启 MO2 后从 MO2 启动本工具，再点“自动构建”。\n"
                   "BodySlide 只需构建 Necoco Full Conversions 组；这些项目直接覆盖原服装的 mesh 路径，不需要插件。")
            if ok:
                self._log(nxt); messagebox.showinfo("转换完成", f"{ok} 项已转换为完整 Necoco 项目。\n\n" + nxt)
        elif kind == "build":
            self._log(p.get("msg", "")); messagebox.showinfo("BodySlide", p.get("msg", ""))
            if p.get("ok"): self._scan(silent=True)
        elif kind in ("collect", "enable", "remove"):
            self._log(p.get("msg", "")); messagebox.showinfo(kind, p.get("msg", ""))
            if kind == "remove": self._scan(silent=True)

    def _auto_scan(self):
        try:
            if Path(self._ui_cfg()["mo2_dir"]).is_dir(): self._scan()
        except Exception: pass

    def _scan(self, silent=False):
        if self.busy: return
        self._save_cfg()
        def work():
            cfg = self._ui_cfg()
            fb.configure(cfg)
            items = fb.scan_cbbe()
            manifest = fb.manifest_items(cfg)
            info = (f"待转换 {sum(1 for i in items if i['base'].lower() not in manifest and i.get('state')=='pending')} | "
                    f"已有 CBBE/3BA 项目 {sum(1 for i in items if i.get('cbbe')=='mod')} | "
                    f"已转换 {sum(1 for i in items if i['base'].lower() in manifest)} | 输出: {Path(nt.output_mod_dir(cfg)).name}")
            return {"items": items, "manifest": manifest, "info": info}
        self._start(work, "scan")

    def _apply_filter(self):
        q = self.filter_var.get().strip().lower()
        out = []
        for it in self.items:
            if self.only_cbbe.get() and it.get("cbbe") != "mod": continue
            if q and q not in it["base"].lower() and q not in (it.get("plugin") or "").lower(): continue
            out.append(it)
        self.filtered = out
        self.tree.delete(*self.tree.get_children())
        for i, it in enumerate(self.filtered):
            conv = it["base"].lower() in self.manifest or it.get("_ours")
            status = "已转换" if conv else STATUS_CN.get(it.get("state", ""), it.get("state", ""))
            self.tree.insert("", "end", iid=str(i), values=(it["base"], it.get("plugin", ""), it.get("kind", ""),
                                                             ",".join(map(str, it.get("slots") or [])),
                                                             CBBE_CN.get(it.get("cbbe", ""), it.get("cbbe", "")), status))
        self.count_var.set(f"显示 {len(self.filtered)} / 共 {len(self.items)} | 已转换 {len(self.manifest)}")
        self._set_busy(self.busy)

    def _selected(self):
        return [self.filtered[int(x)] for x in self.tree.selection() if x.isdigit() and int(x) < len(self.filtered)]

    def _select_all(self): self.tree.selection_set(self.tree.get_children())
    def _select_pending(self): self.tree.selection_set([str(i) for i, it in enumerate(self.filtered) if it["base"].lower() not in self.manifest])

    def _on_double(self):
        s = self._selected()
        if s:
            it = s[0]
            messagebox.showinfo(it["base"], f"Base: {it['base']}\n来源: {it.get('plugin','')}\n类型: {it.get('kind')}\n槽位: {it.get('slots')}\n"
                                            f"状态: {it.get('state')}\nCBBE/3BA: {it.get('cbbe','')}\nUBE项目: {it.get('set','')}")

    def _convert(self, selected_only):
        if self.busy: return
        if not self.items:
            messagebox.showinfo("Necoco Tailor Full", "请先点“扫描 CBBE/3BA 服装”。"); return
        if selected_only:
            todo = [it for it in self._selected() if it["base"].lower() not in self.manifest]
            if not todo:
                messagebox.showinfo("Necoco Tailor Full", "请先选择待转换的服装。"); return
        else:
            todo = [it for it in self.filtered if it["base"].lower() not in self.manifest]
            if not todo:
                messagebox.showinfo("Necoco Tailor Full", "当前筛选下没有待转换项。"); return
        if not messagebox.askokcancel("确认转换", f"将把 {len(todo)} 个服装/部件直接转换为完整 Necoco 项目。\n"
                                                   "这会在后台运行 UBE Tailor 转换引擎（顺序单线程，每项约 5–15 秒）。\n继续？"):
            return
        self._save_cfg()
        by_base = {it["base"].lower(): it for it in todo}
        bases = [it["base"] for it in todo]
        def work():
            cfg = self._ui_cfg()
            def progress(i, total, base, setname, err, lines):
                self.q.put(("progress", (i - 1 if setname is None else i, total, f"转换 {i}/{total}: {base.split(chr(92))[-1]}")))
                for l in (lines or [])[-3:]:
                    if l.startswith("   ") or l.startswith("=="): self.q.put(("log", "   " + l.strip()[:260]))
                if err: self.q.put(("log", f"   !! {base}: {err}"))
            made, failed, mapping = fb.convert_bases(cfg, bases, by_base, progress=progress)
            note = ""
            try:
                ok, msg = nt.try_enable_output_mod(cfg); note = msg
            except Exception as e:
                note = f"启用输出模组失败: {e}"
            self.q.put(("progress", (len(bases), len(bases), "转换完成")))
            return {"ok": len(made), "failed": failed, "enable_note": note}
        self._start(work, "convert")

    def _build(self):
        cfg = self._ui_cfg()
        if not nt.vfs_ready(cfg):
            messagebox.showinfo("自动构建需要从 MO2 启动",
                "当前工具看不到 MO2 虚拟文件系统，不能直接安全地启动 BodySlide。\n\n"
                "请先关闭 MO2、在工具里启用输出模组，然后重新启动 MO2，并从 MO2 启动本工具后再点“自动构建”。\n\n"
                "或者直接：MO2 -> BodySlide -> 组 '" + cfg["group"] + "' -> 勾 Build Morphs -> Batch Build -> 回工具点收集。")
            return
        def work():
            cfg2 = self._ui_cfg(); mods = nt.active_mods(cfg2)
            ok, msg = nt.run_bodyslide_build(cfg2, mods)
            if ok:
                n, msgs = nt.collect_built_outputs(cfg2, mods); msg += "\n" + "\n".join(msgs)
            return {"ok": ok, "msg": msg}
        self._start(work, "build")

    def _collect(self):
        def work():
            cfg = self._ui_cfg(); n, msgs = nt.collect_built_outputs(cfg, nt.active_mods(cfg))
            return {"msg": "\n".join(msgs)}
        self._start(work, "collect")

    def _enable(self):
        def work():
            ok, msg = nt.try_enable_output_mod(self._ui_cfg()); return {"msg": msg}
        self._start(work, "enable")

    def _remove(self):
        if not messagebox.askokcancel("移除输出模组", "将移除 Necoco Tailor Full Output 并备份到工具 backups；原始模组不受影响。继续？"): return
        def work():
            ok, msg = nt.remove_output_mod(self._ui_cfg()); return {"msg": msg}
        self._start(work, "remove")

    def _close(self):
        if self.busy and not messagebox.askokcancel("退出", "后台任务仍在运行，确定退出？"): return
        try: self._save_cfg()
        except Exception: pass
        self.root.destroy()

    def run(self): self.root.mainloop()


if __name__ == "__main__":
    App().run()
