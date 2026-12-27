#!/usr/bin/env python3
r"""Zkopíruje aktuální skill z tohot repa do nainstalované složky OpenCode.

Zdroj: skills/rodokmen/ v tomto repu.
Cíl:   %USERPROFILE%\.config\opencode\skills\rodokmen (Windows)
       ~/.config/opencode/skills/rodokmen (macOS/Linux)
Volitelně jiný cíl: python -I -X utf8 scripts/install_skill.py <cíl>

Co dělá:
- zkopíruje všechny soubory (SKILL.md, reference, template, tools, VERZE),
- odstraní soubory, které v repu už nejsou (vyjma neznámých složek jako .git),
- vypíše verzi.

Spouští ho i scripts/sync_and_install.cmd po synchronizaci s upstreamem.
"""
import filecmp
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "skills" / "rodokmen"
DOMOV = Path.home()
VYCHOZI = DOMOV / ".config" / "opencode" / "skills" / "rodokmen"
SKIP = {"__pycache__", "node_modules"}


def soubory(root):
    out = set()
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for f in files:
            out.add((Path(base) / f).relative_to(root))
    return out


def main():
    dst = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else VYCHOZI
    dst = dst.resolve()
    if not SRC.is_dir():
        sys.exit(f"CHYBA: chybí zdroj {SRC}")
    src_files = soubory(SRC)
    dst.mkdir(parents=True, exist_ok=True)
    zkopirovano = zmeneno = 0
    for rel in sorted(src_files):
        s = SRC / rel
        d = dst / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        if d.exists() and filecmp.cmp(s, d, shallow=False):
            continue
        shutil.copy2(s, d)
        zmeneno += 1
        zkopirovano += 1
    smazano = 0
    if dst.exists():
        for rel in sorted(soubory(dst)):
            if rel not in src_files:
                (dst / rel).unlink()
                smazano += 1
        # nepatří do instalace ani když je zdroj má lokálně (npm install)
        for skip_dir in SKIP:
            for p in dst.rglob(skip_dir):
                if p.is_dir():
                    shutil.rmtree(p, ignore_errors=True)
        # uklid prázdných složek
        for base, dirs, files in os.walk(dst, topdown=False):
            p = Path(base)
            if p != dst and not any(p.iterdir()):
                p.rmdir()
    verze = (dst / "VERZE").read_text(encoding="utf-8").strip() if (dst / "VERZE").exists() else "?"
    print(f"Nainstalovaný skill: {dst}")
    print(f"Verze: {verze}; zkopírováno/změněno {zkopirovano} souborů, smazáno {smazano}, beze změny {len(src_files) - zkopirovano}.")


if __name__ == "__main__":
    main()
