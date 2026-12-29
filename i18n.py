# -*- coding: utf-8 -*-
"""Small bilingual helpers shared by the GUI, CLI and core messages."""
from __future__ import annotations

SUPPORTED = (("zh", "中文"), ("en", "English"))
LANG_LABELS = dict(SUPPORTED)
LABEL_TO_CODE = {label: code for code, label in SUPPORTED}


def normalize_lang(value, default: str = "zh") -> str:
    """Return a supported language code ('zh' or 'en')."""
    s = str(value or "").strip().lower().replace("_", "-")
    if s.startswith("en"):
        return "en"
    if s.startswith("zh") or s in ("cn", "chinese"):
        return "zh"
    return default


def label_for(lang) -> str:
    return LANG_LABELS[normalize_lang(lang)]


def code_for_label(label, default: str = "zh") -> str:
    text = str(label or "").strip()
    if text in LABEL_TO_CODE:
        return LABEL_TO_CODE[text]
    return normalize_lang(text, default)


def choose(lang, zh: str, en: str) -> str:
    """Pick the Chinese or English text for `lang`."""
    return en if normalize_lang(lang) == "en" else zh
