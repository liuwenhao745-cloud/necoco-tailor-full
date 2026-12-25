# -*- coding: utf-8 -*-
"""Regression tests for full_bridge.find_mo2_ini.

Run from the tool folder:
    python -s -E tests\test_find_mo2_ini.py
"""
import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import full_bridge as fb


def write(p: Path, text: str):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8-sig")


def make_ini(path: Path, profile="P", game="", base="", mods="", profiles=""):
    lines = ["[General]", "gameName=Skyrim Special Edition"]
    if profile:
        lines.append(f"selected_profile=@ByteArray({profile})")
    if game:
        lines.append(f"gamePath=@ByteArray({game})")
    lines += ["", "[Settings]"]
    if base:
        lines.append(f"base_directory={base}")
    if mods:
        lines.append(f"mod_directory={mods}")
    if profiles:
        lines.append(f"profiles_directory={profiles}")
    write(path, "\n".join(lines) + "\n")


def main():
    old_local = os.environ.get("LOCALAPPDATA")
    root = HERE / "_mo2_test_tmp"
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True, exist_ok=True)
    try:
        local = root / "LocalAppData"
        os.environ["LOCALAPPDATA"] = str(local)

        def fresh_mo2(name):
            mo2 = root / name
            (mo2 / "mods").mkdir(parents=True, exist_ok=True)
            (mo2 / "profiles" / "P").mkdir(parents=True, exist_ok=True)
            write(mo2 / "profiles" / "P" / "modlist.txt", "# test\n")
            return mo2

        # A: gamePath is a completely separate game folder; base_directory identifies MO2.
        a = fresh_mo2("A")
        ia = local / "ModOrganizer" / "InstA" / "ModOrganizer.ini"
        make_ini(ia, game=str(root / "Steam Games" / "Skyrim Special Edition"), base=str(a))
        assert fb.find_mo2_ini(str(a), "P", mods_dir=str(a / "mods")) == str(ia)

        # B: gamePath elsewhere, base_directory absent, mod_directory + profiles_directory identify MO2.
        b = fresh_mo2("B")
        ib = local / "ModOrganizer" / "InstB" / "ModOrganizer.ini"
        make_ini(ib, game=str(root / "OtherGame"), mods=str(b / "mods"), profiles=str(b / "profiles"))
        assert fb.find_mo2_ini(str(b), "P") == str(ib)

        # C: portable ini next to MO2, gamePath elsewhere, no base_directory.
        c = fresh_mo2("C")
        ic = c / "ModOrganizer.ini"
        make_ini(ic, game=str(root / "OtherGame2"))
        assert fb.find_mo2_ini(str(c), "P") == str(ic)

        # D: traditional portable StockGame layout still works.
        d = fresh_mo2("D")
        id_ = d / "ModOrganizer.ini"
        make_ini(id_, game=str(d / "StockGame"))
        assert fb.find_mo2_ini(str(d), "P") == str(id_)

        # E: global ini with only profiles_directory and external gamePath.
        e = fresh_mo2("E")
        ie = local / "ModOrganizer" / "InstE" / "ModOrganizer.ini"
        make_ini(ie, profile="P", game=str(root / "Elsewhere"), profiles=str(e / "profiles"))
        assert fb.find_mo2_ini(str(e), "P") == str(ie)

        # F: unrelated instance must not win (different base_directory).
        f = fresh_mo2("F")
        other = root / "Unrelated"
        (other / "mods").mkdir(parents=True)
        (other / "profiles" / "P").mkdir(parents=True)
        write(other / "profiles" / "P" / "modlist.txt", "# x\n")
        iff = local / "ModOrganizer" / "InstF" / "ModOrganizer.ini"
        make_ini(iff, game=str(root / "Elsewhere"), base=str(other))
        try:
            got = fb.find_mo2_ini(str(f), "P")
            raise AssertionError("unrelated ini was chosen: " + got)
        except FileNotFoundError:
            pass

        # G: explicit mo2_ini always wins.
        assert fb.find_mo2_ini(str(f), "P", explicit=str(ic)) == str(ic)

        print("all find_mo2_ini tests passed")
    finally:
        if old_local is None:
            os.environ.pop("LOCALAPPDATA", None)
        else:
            os.environ["LOCALAPPDATA"] = old_local
        shutil.rmtree(root, ignore_errors=True)

    # Real environment smoke check (only if the configured MO2 exists).
    try:
        import nt_core as nt
        cfg = nt.ensure_config(nt.load_config())
        if Path(cfg["mo2_dir"]).is_dir():
            got = fb.find_mo2_ini(cfg["mo2_dir"], cfg.get("profile", ""), mods_dir=cfg.get("mods_dir", ""))
            lay = fb._candidate_layout_from_ini(Path(got), Path(got).read_text(encoding="utf-8-sig", errors="replace"))
            assert fb._same_path(lay["base"], Path(cfg["mo2_dir"])) or fb._same_path(lay["mods"], Path(cfg["mods_dir"]))
            print("real environment ini:", got)
    except Exception as e:
        print("real environment smoke skipped/failed:", repr(e))


if __name__ == "__main__":
    main()
