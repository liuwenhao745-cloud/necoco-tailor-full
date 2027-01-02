#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Necoco Tailor Full GUI - CBBE/3BA -> complete Necoco, one click (zh / en)."""
from __future__ import annotations

import os
import sys
import time
import traceback
import faulthandler
from pathlib import Path

# MO2 starts the GUI with pythonw.exe (no console).  Without a startup log an
# exception while the window is being built makes it flash and disappear with
# no trace at all.  Set this up BEFORE importing tkinter / numpy: a failure in
# those imports is one of the things that used to make the window vanish.
_STARTUP_LOG = None
_BOOT_FH = None
try:
    _stamp = time.strftime("%Y%m%d_%H%M%S")
    _log_candidates = [Path(__file__).resolve().parent / "logs"]
    if os.environ.get("LOCALAPPDATA"):
        _log_candidates.append(Path(os.environ["LOCALAPPDATA"]) / "Necoco Tailor Full" / "logs")
    if os.environ.get("TEMP"):
        _log_candidates.append(Path(os.environ["TEMP"]) / "Necoco Tailor Full logs")
    for _log_dir in _log_candidates:
        try:
            _log_dir.mkdir(parents=True, exist_ok=True)
            _test_log = _log_dir / ("gui_startup_" + _stamp + ".log")
            _BOOT_FH = open(_test_log, "a", encoding="utf-8", buffering=1)
            _STARTUP_LOG = _test_log
            _BOOT_FH.write("=== Necoco Tailor Full GUI startup ===\n")
            faulthandler.enable(_BOOT_FH)
            break
        except Exception:
            _BOOT_FH = None
            _STARTUP_LOG = None
except Exception:
    _BOOT_FH = None


def _boot_log(msg=""):
    if _BOOT_FH is not None:
        try:
            _BOOT_FH.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")
            _BOOT_FH.flush()
        except Exception:
            pass


def _boot_error(where="startup"):
    tb = traceback.format_exc()
    _boot_log(where + ":\n" + tb)
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(
            None,
            f"Necoco Tailor Full 启动失败 / startup failed:\n\n{tb[-1800:]}\n\n日志 / log: {_STARTUP_LOG}",
            "Necoco Tailor Full", 0x10)
    except Exception:
        pass
    return tb


_boot_log(f"python={sys.executable} | argv={sys.argv} | cwd={os.getcwd()}")
try:
    import queue
    import threading
    import tkinter as tk
    from tkinter import filedialog, messagebox, scrolledtext, ttk
    _boot_log("tkinter imported")
    import nt_core as nt
    _boot_log("nt_core imported")
    import full_bridge as fb
    import ube_bridge as ub
    _boot_log("imports ok")
    import i18n
except BaseException:
    _boot_error("module import failed")
    raise

# (Chinese, English) labels for item states.
STATUS_LABELS = {
    "pending": ("待转换", "Pending"),
    "built": ("已转换(UBE Tailor)", "Converted (UBE Tailor)"),
    "done": ("已转换", "Converted"),
    "converted": ("已转换", "Converted"),
    "oldrim": ("旧版LE网格", "Old LE mesh"),
    "missing": ("缺少网格", "Missing mesh"),
    "head": ("头部件", "Head part"),
}
CBBE_LABELS = {
    "mod": ("已有CBBE/3BA项目", "Existing CBBE/3BA project"),
    "made": ("已生成CBBE项目", "CBBE project generated"),
    "": ("需先生成CBBE项目", "Needs CBBE project"),
}
BODY_STATE_LABELS = {
    "built": ("已构建", "Built"),
    "fallback_native": ("回退原生UBE", "Native UBE fallback"),
    "prepared": ("待构建", "Prepared (not built)"),
}
UBE_STATUS_LABELS = {
    "ube-only": ("普通 UBE（待转换）", "Plain UBE (pending)"),
    "partial": ("部分 Necoco（待补全）", "Partial Necoco (pending)"),
    "ready": ("已有完整 Necoco 滑块", "Already has full Necoco sliders"),
    "converted": ("已转换", "Converted"),
}
UBE_KIND_LABELS = {
    "ube-only": ("普通 UBE", "Plain UBE"),
    "partial": ("部分 Necoco", "Partial Necoco"),
    "ready": ("已完整", "Complete"),
}


class App:
    def __init__(self):
        self.root = tk.Tk()
        _boot_log("Tk root created")
        self.root.report_callback_exception = self._on_tk_error
        self.root.geometry("1380x860")
        self.root.minsize(1000, 660)
        try:
            self._icon = tk.PhotoImage(file=str(nt.TOOL_DIR / "tailor_icon_custom_32.png"))
            self.root.iconphoto(True, self._icon)
        except Exception:
            pass
        self.cfg = nt.ensure_config(nt.load_config())
        self.lang = i18n.normalize_lang(self.cfg.get("language", "zh"))
        nt.set_language(self.lang)
        self.source = "cbbe"           # "cbbe", "ube", "uniboob" or "ube_uniboob"
        self.items = []
        self.filtered = []
        self.manifest = {}
        self.scan_cache = {}
        self.scan_info = {}
        self.q = queue.Queue()
        self.busy = False
        self.task_cfg = None
        self.buttons = []
        self._log_history = []
        self._build_ui()
        _boot_log("UI built")
        nt.set_logger(lambda m: self.q.put(("log", str(m))))
        self.root.after(100, self._poll)
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self._log(self._t(f"Necoco Tailor Full {nt.VERSION} 已启动。", f"Necoco Tailor Full {nt.VERSION} started."))
        self._log(self._t("CBBE/3BA 服装走完整几何转换（可选 UniBoob 束胸参考）；UBE 2.0 服装可只补全缺失滑块，也可用 UniBoob 束胸重塑胸口。两条路径都无需插件/ESP重定向。",
                          "CBBE/3BA outfits use the full geometry converter (optionally with the UniBoob binder reference); UBE 2.0 outfits can transfer the missing Necoco sliders or reshape the chest with the UniBoob binder. Neither path needs a plugin/ESP redirect."))
        self._log(self._t("自动裸体统一已启用：转换/构建/收集会自动生成并校验标准路径 + !UBE 路径的 UBE Necoco 裸体。",
                          "Automatic body unification is enabled: convert/build/collect generates and validates the UBE Necoco body at the standard path and !UBE path."))
        self._log(self._t(f"MO2: {self.cfg['mo2_dir']} | profile: {self.cfg['profile']} | 输出组: {self.cfg['group']}",
                          f"MO2: {self.cfg['mo2_dir']} | profile: {self.cfg['profile']} | output group: {self.cfg['group']}"))
        self.root.after(250, self._auto_scan)
        _boot_log("App initialised")

    def _t(self, zh, en):
        return i18n.choose(self.lang, zh, en)

    # ------------------------------------------------------------------ source helpers
    def _source_labels(self):
        return [
            self._t("CBBE / 3BA → Necoco（完整几何转换）", "CBBE / 3BA → Necoco (full geometry conversion)"),
            self._t("UBE 2.0 → Necoco（仅传递滑块）", "UBE 2.0 → Necoco (slider transfer only)"),
            self._t("CBBE / 3BA → Necoco（UniBoob 束胸参考）", "CBBE / 3BA → Necoco (UniBoob binder reference)"),
            self._t("UBE 2.0 → Necoco（UniBoob 束胸）", "UBE 2.0 → Necoco (UniBoob binder)"),
        ]

    def _source_label(self, code=None):
        code = code or self.source
        return self._source_labels()[{"cbbe": 0, "ube": 1, "uniboob": 2, "ube_uniboob": 3}.get(code, 0)]

    def _source_from_label(self, label):
        labels = self._source_labels()
        try:
            return ("cbbe", "ube", "uniboob", "ube_uniboob")[labels.index(label)]
        except ValueError:
            return self.source

    def _is_ube_source(self):
        return self.source in ("ube", "ube_uniboob")

    def _scan_button_text(self):
        if self.source == "ube":
            return self._t("① 扫描 UBE 2.0 服装", "① Scan UBE 2.0 outfits")
        if self.source == "ube_uniboob":
            return self._t("① 扫描 UBE 2.0 服装（UniBoob）", "① Scan UBE 2.0 outfits (UniBoob)")
        if self.source == "uniboob":
            return self._t("① 扫描 CBBE/3BA 服装（UniBoob）", "① Scan CBBE/3BA outfits (UniBoob)")
        return self._t("① 扫描 CBBE/3BA 服装", "① Scan CBBE/3BA outfits")

    def _column_specs(self):
        if self._is_ube_source():
            return [
                ("base", self._t("UBE 服装 SliderSet", "UBE outfit SliderSet"), 390, "w"),
                ("plugin", self._t("来源模组", "Source mod"), 300, "w"),
                ("kind", self._t("原滑块", "Sliders"), 75, "center"),
                ("slots", self._t("缺 Necoco", "Necoco missing"), 100, "center"),
                ("cbbe", self._t("类别", "Kind"), 140, "center"),
                ("status", self._t("转换状态", "Conversion state"), 160, "center"),
            ]
        return [
            ("base", self._t("服装 / 部件 Base", "Outfit / part Base"), 430, "w"),
            ("plugin", self._t("来源插件", "Source plugin"), 260, "w"),
            ("kind", self._t("类型", "Type"), 80, "center"),
            ("slots", self._t("槽位", "Slots"), 120, "center"),
            ("cbbe", self._t("CBBE/3BA 项目", "CBBE/3BA project"), 180, "center"),
            ("status", self._t("状态", "Status"), 150, "center"),
        ]

    def _configure_tree(self):
        for c, title, w, anchor in self._column_specs():
            self.tree.heading(c, text=title)
            self.tree.column(c, width=w, anchor=anchor, stretch=(c in ("base", "plugin")))

    def _record_converted(self, it, manifest, source):
        if source in ("ube", "ube_uniboob"):
            rec = manifest.get(it.key)
            if not isinstance(rec, dict) or rec.get("superseded_by_unified_body"):
                return False
            return source != "ube_uniboob" or fb.item_mode(rec) == "uniboob"
        rec = manifest.get(it["base"].lower())
        if source == "uniboob":
            return isinstance(rec, dict) and fb.item_mode(rec) == "uniboob"
        return it["base"].lower() in self.manifest or bool(it.get("_ours"))

    def _is_converted(self, it):
        return self._record_converted(it, self.manifest, self.source)

    def _is_pending(self, it):
        if self.source == "ube":
            return it.status != "ready" and not self._is_converted(it)
        if self.source == "ube_uniboob":
            # Chest reshape is still needed even if every Necoco slider is
            # already present, so 'ready' is not skipped in this source.
            return not self._is_converted(it)
        if self.source == "uniboob":
            return not self._is_converted(it)
        return it["base"].lower() not in self.manifest

    def _ube_status_text(self, it):
        conv = self._is_converted(it)
        if conv:
            if self.source == "ube_uniboob":
                return self._t("已转换 (UniBoob)", "Converted (UniBoob)")
            return self._t(*UBE_STATUS_LABELS["converted"])
        if self.source == "ube_uniboob":
            rec = self.manifest.get(it.key)
            if isinstance(rec, dict) and not rec.get("superseded_by_unified_body"):
                return self._t("已转换 (普通)", "Converted (standard)")
            if it.status == "ready":
                return self._t("已有完整滑块（束胸待转换）", "Complete (pending binder)")
        return self._t(*UBE_STATUS_LABELS.get(it.status, (it.status, it.status)))

    def _ube_scan_info(self, cfg, items, manifest_items, source, body_status=""):
        mode = "uniboob" if source == "ube_uniboob" else "normal"
        body_state = self._t(*BODY_STATE_LABELS[body_status]) if body_status in BODY_STATE_LABELS else (
            body_status or self._t("未准备", "Not prepared"))
        conv = [bool(self._record_converted(i, manifest_items, source)) for i in items]
        n_conv = sum(conv)
        n_ready = sum(1 for i, c in zip(items, conv) if not c and i.status == "ready")
        n_partial = sum(1 for i, c in zip(items, conv)
                        if not c and getattr(i, "orig_status", i.status) == "partial")
        if mode == "uniboob":
            n_pending = len(items) - n_conv
            return self._t(
                f"待转换 {n_pending}（部分 Necoco {n_partial}、原已完整 {n_ready}） | 已转换(UniBoob) {n_conv} | "
                f"统一裸体: {body_state} | 输出: {Path(nt.output_mod_dir(cfg)).name}",
                f"Pending {n_pending} (partial Necoco {n_partial}, already complete {n_ready}) | "
                f"Converted (UniBoob) {n_conv} | Unified body: {body_state} | Output: {Path(nt.output_mod_dir(cfg)).name}",
            )
        n_pending = len(items) - n_conv - n_ready
        return self._t(
            f"待转换 {n_pending}（其中部分 Necoco {n_partial}） | 已完整 {n_ready} | 已转换 {n_conv} | "
            f"统一裸体: {body_state} | 输出: {Path(nt.output_mod_dir(cfg)).name}",
            f"Pending {n_pending} (partial Necoco {n_partial}) | Complete {n_ready} | Converted {n_conv} | "
            f"Unified body: {body_state} | Output: {Path(nt.output_mod_dir(cfg)).name}",
        )

    def _on_tk_error(self, exc, val, tb):
        text = "".join(traceback.format_exception(exc, val, tb))
        _boot_log("Tk callback error:\n" + text)
        try:
            messagebox.showerror("Necoco Tailor Full", self._t(f"发生错误：{val}\n\n{text[-1200:]}",
                                                               f"An error occurred: {val}\n\n{text[-1200:]}"))
        except Exception:
            pass

    def _build_ui(self):
        self.root.title(self._t(
            f"Necoco Tailor Full {nt.VERSION} — CBBE/3BA / UniBoob / UBE 2.0 → Necoco",
            f"Necoco Tailor Full {nt.VERSION} — CBBE/3BA / UniBoob / UBE 2.0 → Necoco",
        ))
        top = ttk.Frame(self.root, padding=(10, 8, 10, 4)); top.pack(fill="x")
        ttk.Label(top, text=self._t("MO2 目录:", "MO2 folder:")).grid(row=0, column=0, sticky="w")
        self.mo2_var = tk.StringVar(value=self.cfg.get("mo2_dir", ""))
        ttk.Entry(top, textvariable=self.mo2_var, width=66).grid(row=0, column=1, sticky="we", padx=4)
        ttk.Label(top, text="Profile:").grid(row=0, column=2, sticky="e", padx=(10, 2))
        self.profile_var = tk.StringVar(value=self.cfg.get("profile", ""))
        ttk.Entry(top, textvariable=self.profile_var, width=22).grid(row=0, column=3, sticky="w")
        ttk.Label(top, text=self._t("（改 MO2/profile 后需重启工具）", "(Restart the tool after changing MO2/profile)"),
                  foreground="#777").grid(row=0, column=4, sticky="w", padx=6)
        ttk.Label(top, text=self._t("语言:", "Language:")).grid(row=0, column=5, sticky="e", padx=(8, 2))
        self.lang_var = tk.StringVar(value=i18n.label_for(self.lang))
        self.lang_box = ttk.Combobox(top, textvariable=self.lang_var, values=[label for _code, label in i18n.SUPPORTED],
                                     width=9, state="readonly")
        self.lang_box.grid(row=0, column=6, sticky="w")
        self.lang_box.bind("<<ComboboxSelected>>", self._on_language_change)
        ttk.Label(top, text=self._t("输出模组:", "Output mod:")).grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.out_var = tk.StringVar(value=self.cfg.get("output_mod", "Necoco Tailor Full Output"))
        ttk.Entry(top, textvariable=self.out_var, width=38).grid(row=1, column=1, sticky="w", padx=4, pady=(6, 0))
        self.info_var = tk.StringVar(value=self._t("尚未扫描。", "Not scanned yet."))
        ttk.Label(top, textvariable=self.info_var, foreground="#444").grid(row=1, column=2, columnspan=5, sticky="w", pady=(6, 0))
        ttk.Label(top, text=self._t("转换来源:", "Input source:")).grid(row=2, column=0, sticky="w", pady=(6, 0))
        self.source_var = tk.StringVar(value=self._source_label())
        self.source_box = ttk.Combobox(top, textvariable=self.source_var, values=self._source_labels(),
                                       width=48, state="readonly")
        self.source_box.grid(row=2, column=1, sticky="w", padx=4, pady=(6, 0))
        self.source_box.bind("<<ComboboxSelected>>", self._on_source_change)
        ttk.Label(top, text=self._t(
            "CBBE/3BA：完整几何转换 · UniBoob：束胸参考 · UBE 2.0：补全滑块，可选 UniBoob 束胸",
            "CBBE/3BA: full geometry · UniBoob: binder reference · UBE 2.0: slider transfer, optionally with UniBoob binder"),
            foreground="#777").grid(row=2, column=2, columnspan=5, sticky="w", padx=6, pady=(6, 0))
        top.columnconfigure(1, weight=1)

        bar = ttk.Frame(self.root, padding=(10, 4, 10, 2)); bar.pack(fill="x")
        ttk.Label(bar, text=self._t("筛选:", "Filter:")).pack(side="left")
        self.filter_var = tk.StringVar()
        ent = ttk.Entry(bar, textvariable=self.filter_var, width=36); ent.pack(side="left", padx=4)
        ent.bind("<Return>", lambda e: self._apply_filter())
        ttk.Button(bar, text=self._t("应用", "Apply"), command=self._apply_filter).pack(side="left", padx=2)
        self.only_cbbe = tk.BooleanVar(value=True)
        # Default off: all scanned items are visible so the big convert button
        # can redo already-converted outfits too.  Users who only want pending
        # items can tick the filter or use "Select pending only".
        self.only_ube_pending = tk.BooleanVar(value=False)
        self.only_cbbe_chk = ttk.Checkbutton(
            bar, text=self._t("只看已有 CBBE/3BA BodySlide 项目", "Only show outfits with an existing CBBE/3BA BodySlide project"),
            variable=self.only_cbbe, command=self._apply_filter)
        self.only_ube_pending_chk = ttk.Checkbutton(
            bar, text=self._t("只看待转换（隐藏已完整 / 已转换）", "Only show pending (hide complete / converted)"),
            variable=self.only_ube_pending, command=self._apply_filter)
        self.btn_select_all = ttk.Button(bar, text=self._t("全选", "Select all"), command=self._select_all)
        self.btn_select_all.pack(side="left", padx=(10, 2))
        ttk.Button(bar, text=self._t("只选待处理", "Select pending only"), command=self._select_pending).pack(side="left", padx=2)
        ttk.Button(bar, text=self._t("清除", "Clear"), command=lambda: self.tree.selection_remove(self.tree.selection())).pack(side="left", padx=2)
        if self._is_ube_source():
            self.only_ube_pending_chk.pack(side="left", padx=(10, 2), before=self.btn_select_all)
        else:
            self.only_cbbe_chk.pack(side="left", padx=(10, 2), before=self.btn_select_all)
        self.workers_var = tk.StringVar(value=str(self.cfg.get("convert_workers") or 1))
        self.workers_box = ttk.Spinbox(bar, from_=1, to=8, width=4, textvariable=self.workers_var)
        self.workers_box.pack(side="right", padx=(2, 10))
        ttk.Label(bar, text=self._t("并行进程（仅 CBBE/3BA）:", "Parallel processes (CBBE/3BA only):")).pack(side="right", padx=(10, 2))
        self.count_var = tk.StringVar(value=""); ttk.Label(bar, textvariable=self.count_var, foreground="#555").pack(side="right")

        mid = ttk.Frame(self.root, padding=(10, 4, 10, 4)); mid.pack(fill="both", expand=True)
        cols = ("base", "plugin", "kind", "slots", "cbbe", "status")
        self.tree = ttk.Treeview(mid, columns=cols, show="headings", selectmode="extended")
        self._configure_tree()
        vsb = ttk.Scrollbar(mid, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(mid, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew"); vsb.grid(row=0, column=1, sticky="ns"); hsb.grid(row=1, column=0, sticky="ew")
        mid.rowconfigure(0, weight=1); mid.columnconfigure(0, weight=1)
        self.tree.bind("<Double-1>", lambda e: self._on_double())

        act = ttk.Frame(self.root, padding=(10, 4, 10, 4)); act.pack(fill="x")
        self.btn_scan = ttk.Button(act, text=self._scan_button_text(), command=self._scan)
        self.btn_scan.pack(side="left", padx=3)
        self.btn_all = ttk.Button(act, text=self._t("⚡ 全部转换（默认重转已有项目）", "⚡ Convert all (re-convert existing by default)"), command=lambda: self._convert(False))
        self.btn_all.pack(side="left", padx=3)
        self.btn_sel = ttk.Button(act, text=self._t("转换选中", "Convert selected"), command=lambda: self._convert(True)); self.btn_sel.pack(side="left", padx=3)
        self.btn_build = ttk.Button(act, text=self._t("② 自动构建 (需从 MO2 启动)", "② Auto Build (launch from MO2)"), command=self._build); self.btn_build.pack(side="left", padx=(16, 3))
        self.only_body = tk.BooleanVar(value=False)
        ttk.Checkbutton(act, text=self._t("仅统一裸体", "Unified body only"), variable=self.only_body).pack(side="left", padx=(0, 3))
        self.btn_collect = ttk.Button(act, text=self._t("收集 BodySlide 构建结果", "Collect BodySlide results"), command=self._collect); self.btn_collect.pack(side="left", padx=3)
        self.btn_enable = ttk.Button(act, text=self._t("启用输出并统一裸体", "Enable output & unify body"), command=self._enable); self.btn_enable.pack(side="left", padx=3)
        self.btn_remove = ttk.Button(act, text=self._t("移除输出模组", "Remove output mod"), command=self._remove); self.btn_remove.pack(side="left", padx=3)
        self.buttons = [self.btn_scan, self.btn_all, self.btn_sel, self.btn_build, self.btn_collect, self.btn_enable, self.btn_remove]

        prog = ttk.Frame(self.root, padding=(10, 0, 10, 4)); prog.pack(fill="x")
        self.progress = ttk.Progressbar(prog, mode="determinate"); self.progress.pack(fill="x")
        logf = ttk.LabelFrame(self.root, text=self._t("日志 / 下一步提示", "Log / Next steps"), padding=(8, 4, 8, 6)); logf.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.logbox = scrolledtext.ScrolledText(logf, height=12, font=("Consolas", 9), wrap="word"); self.logbox.pack(fill="both", expand=True)
        self.logbox.configure(state="disabled")
        self.lang_box.configure(state=("disabled" if self.busy else "readonly"))

    def _on_language_change(self, _event=None):
        new_lang = i18n.code_for_label(self.lang_var.get(), self.lang)
        if new_lang == self.lang:
            return
        if self.busy:
            self.lang_var.set(i18n.label_for(self.lang))
            messagebox.showinfo(self._t("语言", "Language"),
                                self._t("请等待当前任务完成后再切换语言。", "Please wait for the current task to finish before changing the language."))
            return
        old_filter = self.filter_var.get()
        old_only_cbbe = bool(self.only_cbbe.get())
        old_only_ube_pending = bool(self.only_ube_pending.get())
        old_only_body = bool(self.only_body.get())
        old_info = self.info_var.get()
        old_count = self.count_var.get()
        old_history = list(self._log_history)
        had_items = bool(self.items)
        self.lang = new_lang
        self.cfg["language"] = self.lang
        nt.set_language(self.lang)
        self._save_cfg()
        for child in self.root.winfo_children():
            child.destroy()
        self._build_ui()
        self.filter_var.set(old_filter)
        self.only_cbbe.set(old_only_cbbe)
        self.only_ube_pending.set(old_only_ube_pending)
        self.only_body.set(old_only_body)
        self.info_var.set(old_info)
        if had_items:
            self._apply_filter()
        else:
            self.count_var.set(old_count)
        self.logbox.configure(state="normal")
        for line in old_history:
            self.logbox.insert("end", line + "\n")
        self.logbox.see("end"); self.logbox.configure(state="disabled")
        self._log_history = old_history
        self._set_busy(False)
        self._log(self._t("界面语言已切换为中文。", "Interface language switched to English."))

    def _on_source_change(self, _event=None):
        if self.busy:
            self.source_var.set(self._source_label())
            return
        new = self._source_from_label(self.source_var.get())
        if new == self.source:
            return
        self.source = new
        self._configure_tree()
        self.btn_scan.configure(text=self._scan_button_text())
        if new in ("ube", "ube_uniboob"):
            self.only_cbbe_chk.pack_forget()
            self.only_ube_pending_chk.pack(side="left", padx=(10, 2), before=self.btn_select_all)
        else:
            self.only_ube_pending_chk.pack_forget()
            self.only_cbbe_chk.pack(side="left", padx=(10, 2), before=self.btn_select_all)
        cached = self.scan_cache.get(new)
        if cached is not None:
            self.items = cached
            try:
                self.manifest = nt.load_manifest(nt.output_mod_dir(self._ui_cfg())).get("items") or {}
            except Exception:
                self.manifest = {}
            self.info_var.set(self.scan_info.get(new, self._t("尚未扫描。", "Not scanned yet.")))
            self._apply_filter()
        else:
            self.items = []
            self.filtered = []
            self.tree.delete(*self.tree.get_children())
            self.info_var.set(self._t("尚未扫描。", "Not scanned yet."))
            self._scan()

    def _log(self, msg):
        line = f"[{time.strftime('%H:%M:%S')}] {msg}"
        self._log_history.append(line)
        if len(self._log_history) > 3000:
            self._log_history = self._log_history[-3000:]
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
        c["language"] = self.lang
        try:
            c["convert_workers"] = max(1, min(8, int(self.workers_var.get())))
        except (ValueError, tk.TclError):
            c["convert_workers"] = max(1, int(self.cfg.get("convert_workers") or 1))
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
        try:
            self.lang_box.configure(state=("disabled" if busy else "readonly"))
        except Exception:
            pass
        try:
            self.source_box.configure(state=("disabled" if busy else "readonly"))
        except Exception:
            pass
        try:
            self.workers_box.configure(state=("disabled" if busy else "normal"))
        except Exception:
            pass

    def _start(self, fn, kind):
        if self.busy: return
        self.task_cfg = dict(self._save_cfg())
        self._set_busy(True); self.progress.configure(value=0); self.count_var.set(self._t("处理中…", "Working…"))
        def runner():
            try:
                p = fn(); p["kind"] = kind
            except Exception as e:
                _boot_log(f"background {kind} error:\n" + traceback.format_exc())
                p = {"kind": kind, "error": str(e)}; self.q.put(("log", traceback.format_exc()))
            self.q.put(("done", p))
        threading.Thread(target=runner, daemon=True).start()

    def _done(self, p):
        self._set_busy(False); kind = p.get("kind"); err = p.get("error")
        if err:
            self._log(self._t("错误: ", "Error: ") + err); messagebox.showerror("Necoco Tailor Full", err); return
        if kind == "scan":
            src = p.get("source", self.source)
            self.items = p["items"]; self.manifest = p["manifest"]
            self.scan_cache[src] = self.items
            self.scan_info[src] = p["info"]
            self._apply_filter()
            self.info_var.set(p["info"]); self._log(self._t(f"扫描完成：显示 {len(self.filtered)} 项。", f"Scan complete: {len(self.filtered)} items shown."))
            if p.get("note"): self._log(p["note"])
        elif kind == "convert":
            ok, failed = p["ok"], p["failed"]
            if p.get("manifest") is not None:
                self.manifest = p["manifest"]
                self._apply_filter()
                if self._is_ube_source():
                    try:
                        cfg_now = self._ui_cfg()
                        full = nt.load_manifest(nt.output_mod_dir(cfg_now))
                        st = (full.get("body_unify") or {}).get("status", "")
                        self.scan_info[self.source] = self._ube_scan_info(
                            cfg_now, self.items, full.get("items") or {}, self.source, st)
                    except Exception:
                        pass
            self._log(self._t(f"转换完成：{ok} 成功，{len(failed)} 失败。", f"Conversion complete: {ok} succeeded, {len(failed)} failed.")
                         + (self._t(f" 失败示例: {failed[:3]}", f" Failed examples: {failed[:3]}") if failed else ""))
            self.info_var.set(self._t(f"转换完成：{ok} 成功，{len(failed)} 失败。", f"Conversion complete: {ok} succeeded, {len(failed)} failed."))
            if p.get("body_note"): self._log(p["body_note"])
            if p.get("enable_note"): self._log(p["enable_note"])
            enable_note = p.get("enable_note") or ""
            enable_failed = any(k in enable_note for k in ("MO2 正在运行", "MO2 is running", "失败", "Failed", "failed", "not found", "拒绝"))
            group = self._ui_cfg()["group"]
            if enable_failed:
                nxt = self._t(
                    "⚠ 输出模组尚未置顶/冲突身体包尚未禁用，必须先完成：\n"
                    "0) 关闭 MO2 -> 在工具里点“启用输出并统一裸体” -> 再重启 MO2\n"
                    f"1) 从 MO2 启动本工具后点“自动构建”（已构建过服装时勾选“仅统一裸体”）或 BodySlide 选组 '{group}' Batch Build\n"
                    "2) 自动构建后会收集；若手动构建，回工具点“收集 BodySlide 构建结果”\n\n"
                    "组内已自动加入统一裸体项目（标准 FemaleBody + !UBE femalebody_tangent）。",
                    "⚠ Output mod is not at the top / conflicting body mods are not disabled yet. Do this first:\n"
                    "0) Close MO2 -> click 'Enable output & unify body' in this tool -> restart MO2\n"
                    f"1) Launch this tool from MO2 and click 'Auto Build' (tick 'Unified body only' if outfits were already built), or select group '{group}' in BodySlide and Batch Build\n"
                    "2) Auto Build collects automatically; for manual Batch Build, click 'Collect BodySlide results' here.\n\n"
                    "The unified body projects (standard FemaleBody + !UBE femalebody_tangent) were added to the group automatically.",
                )
            else:
                nxt = self._t(
                    "下一步：\n"
                    "1) 重启 MO2（让新的输出模组进入虚拟文件系统）\n"
                    f"2) BodySlide 选组 '{group}' -> 勾 Build Morphs -> Batch Build\n"
                    "3) 回工具点“收集 BodySlide 构建结果”\n\n"
                    "组内已自动加入统一裸体项目（标准 FemaleBody + !UBE femalebody_tangent），构建后收集会把两套裸体文件写入输出模组并校验。\n"
                    "若要自动构建：重启 MO2 后从 MO2 启动本工具，再点“自动构建”；已构建过服装时勾选“仅统一裸体”。",
                    "Next steps:\n"
                    "1) Restart MO2 (so the new output mod enters the virtual file system)\n"
                    f"2) In BodySlide select group '{group}' -> tick Build Morphs -> Batch Build\n"
                    "3) Return here and click 'Collect BodySlide results'\n\n"
                    "The unified body projects (standard FemaleBody + !UBE femalebody_tangent) were added to the group; collection writes and validates both body paths.\n"
                    "To use Auto Build: restart MO2, launch this tool from MO2 and click 'Auto Build'; tick 'Unified body only' if outfits were already built.",
                )
            if ok:
                self._log(nxt)
                body_txt = ("\n" + p["body_note"]) if p.get("body_note") else ""
                enable_txt = ("\n" + enable_note) if enable_note else ""
                text = self._t(f"{ok} 项已转换为完整 Necoco 项目。", f"{ok} item(s) converted to complete Necoco projects.") + f"{body_txt}{enable_txt}\n\n" + nxt
                if enable_failed:
                    messagebox.showwarning(self._t("转换完成，但还需要启用输出", "Conversion complete, but output still needs enabling"), text)
                else:
                    messagebox.showinfo(self._t("转换完成", "Conversion complete"), text)
        elif kind == "build":
            self._log(p.get("msg", "")); messagebox.showinfo("BodySlide", p.get("msg", ""))
            if p.get("ok"): self._scan(silent=True)
        elif kind in ("collect", "enable", "remove"):
            self._log(p.get("msg", ""))
            title = self._t({"collect": "收集结果", "enable": "启用输出", "remove": "移除输出模组"}[kind],
                            {"collect": "Collect results", "enable": "Enable output", "remove": "Remove output mod"}[kind])
            messagebox.showinfo(title, p.get("msg", ""))
            if kind == "remove": self._scan(silent=True)

    def _auto_scan(self):
        try:
            if Path(self._ui_cfg()["mo2_dir"]).is_dir(): self._scan()
        except Exception:
            _boot_log("auto_scan error:\n" + traceback.format_exc())

    def _scan(self, silent=False):
        if self.busy: return
        self._save_cfg()
        source = self.source
        def work():
            cfg = dict(self.task_cfg)
            if source in ("ube", "ube_uniboob"):
                ube_mode = "uniboob" if source == "ube_uniboob" else "normal"
                items, manifest = ub.scan(cfg, field_mode=ube_mode)
                status = (manifest.get("body_unify") or {}).get("status", "")
                info = self._ube_scan_info(cfg, items, manifest.get("items") or {}, source, status)
                return {"source": source, "items": items, "manifest": manifest.get("items") or {}, "info": info}
            fb.configure(cfg)
            items = fb.scan_cbbe()
            manifest = fb.manifest_items(cfg)
            bu = nt.load_manifest(nt.output_mod_dir(cfg)).get("body_unify") or {}
            status = bu.get("status", "")
            body_state = self._t(*BODY_STATE_LABELS[status]) if status in BODY_STATE_LABELS else (status or self._t("未准备", "Not prepared"))
            mode = "uniboob" if source == "uniboob" else "normal"
            def _conv_in_mode(it):
                rec = manifest.get(it["base"].lower())
                return bool(rec) and (mode != "uniboob" or fb.item_mode(rec) == "uniboob")
            n_pending = sum(1 for i in items if not _conv_in_mode(i) and i.get('state') == 'pending')
            n_cbbe = sum(1 for i in items if i.get('cbbe') == 'mod')
            n_conv = sum(1 for i in items if _conv_in_mode(i))
            conv_label = self._t("已转换(UniBoob)", "Converted (UniBoob)") if source == "uniboob" else self._t("已转换", "Converted")
            info = self._t(
                f"待转换 {n_pending} | 已有 CBBE/3BA 项目 {n_cbbe} | {conv_label} {n_conv} | 统一裸体: {body_state} | 输出: {Path(nt.output_mod_dir(cfg)).name}",
                f"Pending {n_pending} | With CBBE/3BA projects {n_cbbe} | {conv_label} {n_conv} | Unified body: {body_state} | Output: {Path(nt.output_mod_dir(cfg)).name}",
            )
            return {"source": source, "items": items, "manifest": manifest, "info": info}
        self._start(work, "scan")

    def _apply_filter(self):
        q = self.filter_var.get().strip().lower()
        out = []
        for it in self.items:
            if self._is_ube_source():
                if self.only_ube_pending.get() and not self._is_pending(it):
                    continue
                if q and q not in it.set_name.lower() and q not in it.mod.lower() \
                        and q not in (it.output_file or "").lower():
                    continue
            else:
                if self.only_cbbe.get() and it.get("cbbe") != "mod": continue
                if q and q not in it["base"].lower() and q not in (it.get("plugin") or "").lower(): continue
            out.append(it)
        self.filtered = out
        self.tree.delete(*self.tree.get_children())
        for i, it in enumerate(self.filtered):
            if self._is_ube_source():
                conv = self._is_converted(it)
                st = "converted" if conv else it.status
                kind_code = getattr(it, "orig_status", it.status if it.status != "converted" else "ube-only")
                kind = self._t(*UBE_KIND_LABELS.get(kind_code, (kind_code, kind_code)))
                status = self._ube_status_text(it)
                self.tree.insert("", "end", iid=str(i), values=(
                    it.set_name, it.mod, it.n_sliders, it.missing, kind, status))
            else:
                rec = self.manifest.get(it["base"].lower())
                conv = self._is_converted(it) if self.source == "uniboob" else (rec is not None or bool(it.get("_ours")))
                state = it.get("state", "")
                if self.source == "uniboob":
                    if conv:
                        status = self._t("已转换 (UniBoob)", "Converted (UniBoob)")
                    elif rec is not None or it.get("_ours"):
                        status = self._t("已转换 (普通)", "Converted (standard)")
                    else:
                        status = self._t(*STATUS_LABELS.get(state, (state, state)))
                else:
                    status = self._t("已转换", "Converted") if conv else self._t(*STATUS_LABELS.get(state, (state, state)))
                cbbe = self._t(*CBBE_LABELS.get(it.get("cbbe", ""), (it.get("cbbe", ""), it.get("cbbe", ""))))
                self.tree.insert("", "end", iid=str(i), values=(it["base"], it.get("plugin", ""), it.get("kind", ""),
                                                                 ",".join(map(str, it.get("slots") or [])), cbbe, status))
        n_conv = sum(1 for it in self.items if self._is_converted(it))
        if self._is_ube_source():
            self.count_var.set(self._t(
                f"显示 {len(self.filtered)} / 共 {len(self.items)} | 已转换 {n_conv}",
                f"Showing {len(self.filtered)} / {len(self.items)} | Converted {n_conv}",
            ))
        else:
            self.count_var.set(self._t(
                f"显示 {len(self.filtered)} / 共 {len(self.items)} | 已转换 {n_conv}",
                f"Showing {len(self.filtered)} / {len(self.items)} | Converted {n_conv}",
            ))
        self._set_busy(self.busy)

    def _selected(self):
        return [self.filtered[int(x)] for x in self.tree.selection() if x.isdigit() and int(x) < len(self.filtered)]

    def _select_all(self): self.tree.selection_set(self.tree.get_children())
    def _select_pending(self):
        self.tree.selection_set([str(i) for i, it in enumerate(self.filtered) if self._is_pending(it)])

    def _on_double(self):
        s = self._selected()
        if s:
            it = s[0]
            if self._is_ube_source():
                status = self._ube_status_text(it)
                messagebox.showinfo(it.set_name, self._t(
                    f"SliderSet: {it.set_name}\n来源模组: {it.mod}\n原滑块: {it.n_sliders}\n缺 Necoco 滑块: {it.missing}\n"
                    f"状态: {status}\n输出: {it.output_path}\\{it.output_file}\nOSP: {it.osp_path}",
                    f"SliderSet: {it.set_name}\nSource mod: {it.mod}\nOriginal sliders: {it.n_sliders}\nMissing Necoco sliders: {it.missing}\n"
                    f"State: {status}\nOutput: {it.output_path}\\{it.output_file}\nOSP: {it.osp_path}",
                ))
            else:
                messagebox.showinfo(it["base"], self._t(
                    f"Base: {it['base']}\n来源: {it.get('plugin','')}\n类型: {it.get('kind')}\n槽位: {it.get('slots')}\n"
                    f"状态: {it.get('state')}\nCBBE/3BA: {it.get('cbbe','')}\nUBE项目: {it.get('set','')}",
                    f"Base: {it['base']}\nSource: {it.get('plugin','')}\nType: {it.get('kind')}\nSlots: {it.get('slots')}\n"
                    f"State: {it.get('state')}\nCBBE/3BA: {it.get('cbbe','')}\nUBE project: {it.get('set','')}",
                ))

    def _convert(self, selected_only):
        if self.busy: return
        if not self.items:
            messagebox.showinfo("Necoco Tailor Full", self._t("请先点“扫描服装”。", "Please click 'Scan outfits' first.")); return
        if selected_only:
            todo = self._selected()
            if self.source == "ube":
                todo = [it for it in todo if it.status != "ready"]
            else:
                todo = list(todo)
            if not todo:
                messagebox.showinfo("Necoco Tailor Full", self._t("请先选择可转换的服装。", "Please select outfits to convert first.")); return
        else:
            # Default redo: include already-converted items too.  For plain UBE
            # input, "ready" items have nothing to supplement and stay skipped.
            todo = list(self.filtered)
            if self.source == "ube":
                todo = [it for it in todo if it.status != "ready"]
            if not todo:
                messagebox.showinfo("Necoco Tailor Full", self._t("当前筛选下没有可转换项。", "There are no convertible items in the current filter.")); return
        if self.source == "ube":
            redo_sel = any(self._is_converted(it) for it in todo)
            confirm_text = self._t(
                f"将把 {len(todo)} 个 UBE 2.0 服装 SliderSet 补全为完整 Necoco 项目。\n"
                + ("选中的项目包含已转换项，将重新转换并覆盖其项目文件。\n" if redo_sel else "")
                + "滑块传递只新增缺失的 Necoco 滑块，不重做几何、权重或插件（顺序单线程，每项约 1–3 秒）。\n继续？",
                f"Complete {len(todo)} UBE 2.0 outfit SliderSet(s) with the missing Necoco sliders.\n"
                + ("Selected items include already converted projects; they will be re-converted and their project files overwritten.\n" if redo_sel else "")
                + "Slider transfer only adds the missing Necoco sliders; it does not rebuild geometry, weights or plugins (single-threaded, about 1–3 seconds per item).\nContinue?")
        elif self.source == "ube_uniboob":
            ref_name = self._ui_cfg().get("uniboob_ref") or fb.UNIBOOB_REF_DEFAULT
            redo_sel = any(self._is_converted(it) for it in todo)
            has_existing = any(self.manifest.get(it.key) for it in todo)
            confirm_text = self._t(
                f"将把 {len(todo)} 个 UBE 2.0 服装按 UniBoob 束胸参考（{ref_name}）转换。\n"
                "胸部会按束胸参考重塑成跨胸桥接；原有 UBE 滑块数据保留，并补全缺失的 Necoco 滑块。\n"
                "只重塑胸口附近、能贴合束胸参考的布料；鞋、手套、敞开胸口或没有胸部布料的项目会失败。\n"
                + ("已有转换记录（普通或 UniBoob）的同名项目会被覆盖。\n" if (redo_sel or has_existing) else "")
                + "顺序单线程，每项约 2–8 秒。建议先用 1–2 件覆盖胸口的上衣/连衣裙测试。\n继续？",
                f"Convert {len(todo)} UBE 2.0 outfit(s) with the UniBoob binder reference ({ref_name}).\n"
                "The chest is reshaped to bridge across the cleavage; the original UBE slider data is kept and missing Necoco sliders are added.\n"
                "Only chest fabric that fits the binder reference is reshaped; shoes, gloves, open-front and non-chest items will fail.\n"
                + ("Existing conversion records (standard or UniBoob) will be overwritten with the same project names.\n" if (redo_sel or has_existing) else "")
                + "Single-threaded, about 2–8 seconds per item. Test with 1–2 chest-covering tops/dresses first.\nContinue?")
        elif self.source == "uniboob":
            ref_name = self._ui_cfg().get("uniboob_ref") or fb.UNIBOOB_REF_DEFAULT
            redo_sel = any(self._is_converted(it) or it["base"].lower() in self.manifest for it in todo)
            confirm_text = self._t(
                f"将把 {len(todo)} 个 CBBE/3BA 服装按 UniBoob 束胸参考（{ref_name}）转换为 Necoco 项目。\n"
                "胸部会按束胸参考重塑成跨胸桥接；其余仍使用 Necoco 滑块、权重和抗穿模。\n"
                + ("选中的项目已有转换记录，将重新转换并覆盖同名项目文件。\n" if redo_sel else "")
                + "顺序单线程，每项约 5–15 秒。建议先用 1–2 件全包裹上衣测试。\n继续？",
                f"Convert {len(todo)} CBBE/3BA outfit(s) to Necoco projects with the UniBoob binder reference ({ref_name}).\n"
                "The chest is refitted to the binder reference (a bridge across the cleavage); Necoco sliders, weights and anti-clip are still used.\n"
                + ("Selected items have existing conversion records; they will be re-converted and their project files overwritten.\n" if redo_sel else "")
                + "Single-threaded, about 5–15 seconds per item. Test with 1–2 full-coverage tops first.\nContinue?")
        else:
            redo_sel = any(self._is_converted(it) for it in todo)
            confirm_text = self._t(
                f"将把 {len(todo)} 个服装/部件直接转换为完整 Necoco 项目。\n"
                + ("选中的项目已有转换记录，将重新转换并覆盖同名项目文件。\n" if redo_sel else "")
                + "这会在后台运行 UBE Tailor 转换引擎（按 convert_workers 设置的进程数运行，每项约 5–15 秒）。\n继续？",
                f"Convert {len(todo)} outfit(s)/part(s) directly to complete Necoco projects.\n"
                + ("Selected items have existing conversion records; they will be re-converted and their project files overwritten.\n" if redo_sel else "")
                + "The UBE Tailor conversion engine runs in the background (processes set by convert_workers, about 5–15 seconds per item).\nContinue?")
        if not messagebox.askokcancel(self._t("确认转换", "Confirm conversion"), confirm_text):
            return
        self._save_cfg()
        if self._is_ube_source():
            todo_copy = list(todo)
            ube_mode = "uniboob" if self.source == "ube_uniboob" else "normal"
            source_code = self.source
            def work_ube():
                cfg = dict(self.task_cfg)
                def progress(i, total, it, setname, err):
                    self.q.put(("progress", (i, total, self._t(f"转换 {i}/{total}: {it.set_name}",
                                                               f"Converting {i}/{total}: {it.set_name}"))))
                    if err: self.q.put(("log", f"   !! {it.set_name}: {err}"))
                made, failed = ub.convert_items(cfg, todo_copy, progress=progress, redo=redo_sel,
                                                field_mode=ube_mode)
                body_note = ""
                if cfg.get("unify_body", True):
                    try:
                        res = nt.ensure_unified_body_project(cfg, nt.active_mods(cfg))
                        body_note = res.get("message") or ""
                    except Exception as e:
                        body_note = self._t(f"统一裸体项目准备失败: {e}", f"Failed to prepare unified body projects: {e}")
                note = ""
                try:
                    ok, msg = nt.try_enable_output_mod(cfg); note = msg
                except Exception as e:
                    note = self._t(f"启用输出模组失败: {e}", f"Failed to enable output mod: {e}")
                self.q.put(("progress", (len(todo_copy), len(todo_copy), self._t("转换完成", "Conversion complete"))))
                manifest = nt.load_manifest(nt.output_mod_dir(cfg)).get("items") or {}
                return {"ok": made, "failed": failed, "enable_note": note, "body_note": body_note,
                        "manifest": manifest, "source": source_code}
            self._start(work_ube, "convert")
            return
        by_base = {it["base"].lower(): it for it in todo}
        bases = [it["base"] for it in todo]
        field_mode = "uniboob" if self.source == "uniboob" else "normal"
        def work():
            cfg = dict(self.task_cfg)
            def progress(i, total, base, setname, err, lines):
                self.q.put(("progress", (i - 1 if setname is None else i, total,
                                         self._t(f"转换 {i}/{total}: {base.split(chr(92))[-1]}",
                                                 f"Converting {i}/{total}: {base.split(chr(92))[-1]}"))))
                for l in (lines or [])[-3:]:
                    if l.startswith("   ") or l.startswith("=="): self.q.put(("log", "   " + l.strip()[:260]))
                if err: self.q.put(("log", f"   !! {base}: {err}"))
            made, failed, mapping = fb.convert_bases(cfg, bases, by_base, progress=progress, field_mode=field_mode,
                                                     workers=max(1, int(cfg.get("convert_workers") or 1)))
            body_note = ""
            if cfg.get("unify_body", True):
                try:
                    res = nt.ensure_unified_body_project(cfg, nt.active_mods(cfg))
                    body_note = res.get("message") or ""
                except Exception as e:
                    body_note = self._t(f"统一裸体项目准备失败: {e}", f"Failed to prepare unified body projects: {e}")
            note = ""
            try:
                ok, msg = nt.try_enable_output_mod(cfg); note = msg
            except Exception as e:
                note = self._t(f"启用输出模组失败: {e}", f"Failed to enable output mod: {e}")
            self.q.put(("progress", (len(bases), len(bases), self._t("转换完成", "Conversion complete"))))
            manifest = nt.load_manifest(nt.output_mod_dir(cfg)).get("items") or {}
            return {"ok": len(made), "failed": failed, "enable_note": note, "body_note": body_note,
                    "manifest": manifest, "source": "uniboob" if field_mode == "uniboob" else "cbbe"}
        self._start(work, "convert")

    def _build(self):
        cfg = self._ui_cfg()
        if not nt.vfs_ready(cfg):
            messagebox.showinfo(self._t("自动构建需要从 MO2 启动", "Auto Build must be launched from MO2"), self._t(
                "当前工具看不到 MO2 虚拟文件系统，不能直接安全地启动 BodySlide。\n\n"
                "请先关闭 MO2、在工具里启用输出模组，然后重新启动 MO2，并从 MO2 启动本工具后再点“自动构建”。\n\n"
                "或者直接：MO2 -> BodySlide -> 组 '" + cfg["group"] + "' -> 勾 Build Morphs -> Batch Build -> 回工具点收集。",
                "This tool cannot see MO2's virtual file system, so it cannot safely launch BodySlide.\n\n"
                "Close MO2, enable the output mod in this tool, restart MO2 and launch this tool from MO2, then click 'Auto Build'.\n\n"
                "Alternatively: MO2 -> BodySlide -> group '" + cfg["group"] + "' -> tick Build Morphs -> Batch Build -> click Collect here."))
            return
        only_body = bool(self.only_body.get())
        if not only_body:
            try:
                n_items = len((nt.load_manifest(nt.output_mod_dir(cfg)).get("items") or {}))
            except Exception:
                n_items = 0
            if n_items >= 100:
                if not messagebox.askokcancel(self._t("完整组构建（可能很久）", "Full group build (may take a long time)"), self._t(
                        f"将重建整个组 '{cfg['group']}'（约 {n_items + 2} 项，含全部服装和统一裸体）。\n"
                        "这可能需要几十分钟甚至更久。\n\n"
                        "如果服装已经构建过、现在只想统一裸体，请点“取消”，\n"
                        "勾选旁边的“仅统一裸体”后再点自动构建（只需几秒）。\n\n"
                        "仍要继续完整构建吗？",
                        f"Rebuild the entire group '{cfg['group']}' (about {n_items + 2} items, all outfits plus the unified body).\n"
                        "This may take tens of minutes or longer.\n\n"
                        "If outfits were already built and you only want to unify the body, click Cancel,\n"
                        "tick 'Unified body only' and click Auto Build again (takes only a few seconds).\n\n"
                        "Continue with the full build?")):
                    return
        def work():
            cfg2 = dict(self.task_cfg); mods = nt.active_mods(cfg2)
            ok, msg = nt.run_bodyslide_build(cfg2, mods, timeout=(600 if only_body else 7200), body_only=only_body)
            if ok:
                n, msgs = nt.collect_built_outputs(cfg2, mods); msg += "\n" + "\n".join(msgs)
            return {"ok": ok, "msg": msg}
        self._start(work, "build")

    def _collect(self):
        def work():
            cfg = dict(self.task_cfg); n, msgs = nt.collect_built_outputs(cfg, nt.active_mods(cfg))
            return {"msg": "\n".join(msgs)}
        self._start(work, "collect")

    def _enable(self):
        def work():
            cfg = dict(self.task_cfg)
            msgs = []
            if cfg.get("unify_body", True):
                res = nt.ensure_unified_body_project(cfg, nt.active_mods(cfg))
                msgs.append(res.get("message") or "")
            ok, msg = nt.try_enable_output_mod(cfg)
            msgs.append(msg)
            return {"msg": "\n".join(m for m in msgs if m)}
        self._start(work, "enable")

    def _remove(self):
        if not messagebox.askokcancel(self._t("移除输出模组", "Remove output mod"), self._t(
                "将移除 Necoco Tailor Full Output 并备份到工具 backups；原始模组不受影响。继续？",
                "Remove 'Necoco Tailor Full Output' and back it up to the tool's backups folder; original mods are untouched. Continue?")):
            return
        def work():
            ok, msg = nt.remove_output_mod(dict(self.task_cfg)); return {"msg": msg}
        self._start(work, "remove")

    def _close(self):
        if self.busy and not messagebox.askokcancel(self._t("退出", "Exit"),
                                                    self._t("后台任务仍在运行，确定退出？", "A background task is still running. Exit anyway?")):
            return
        try: self._save_cfg()
        except Exception: pass
        self.root.destroy()

    def run(self): self.root.mainloop()


if __name__ == "__main__":
    try:
        _boot_log("creating App")
        _app = App()
        _boot_log("App created; entering mainloop")
        _app.run()
        _boot_log("mainloop finished")
    except BaseException:
        _boot_error("handled startup error")
        raise
