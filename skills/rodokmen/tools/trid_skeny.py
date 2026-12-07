# -*- coding: utf-8 -*-
"""Třídí NOVÉ soubory v pracovni/ do podsložek podle svazku.

Staré soubory (přítomné při prvním spuštění) se NEPŘESUNOU – jejich cesty jsou
citované v data/research_log.md jako doklady čtení a přesunem by se rozbily.
Seznam zamčených souborů vede pracovni/.trideni_zamez.json (v .gitignore záložního repa).
Nerozpoznané soubory se nedomýšlí a zůstávají v pracovni/.

Pravidla (vše bez diakritiky, malá písmena):
  fs_... / familysearch            -> pracovni/fs/
  bk0633, bo1544 (sčítání)          -> pracovni/scitani-BK0633/ apod.
  mza1497_, zlin_4156_              -> pracovni/kniha-1497/ resp. kniha-4156/
  n1497_, o308_, d295_, o2299_      -> pracovni/kniha-1497/ ... (číslo musí být
                                      kniha ze data/svazky.json)

Spuštění: python -I -X utf8 tools/trid_skeny.py
(volitelně --zkus = jen vypsat, co by se přesunulo)
"""

import datetime
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRAC = ROOT / "pracovni"
ZAMEZ = PRAC / ".trideni_zamez.json"


def nacti_cisla_knih():
    """Čísla knih ze svazky.json (po 'kniha' i 'kniha M-20 2299')."""
    cisla = set()
    try:
        data = json.load(open(ROOT / "data" / "svazky.json", encoding="utf-8"))
        text = json.dumps(data, ensure_ascii=False).lower()
        for m in re.finditer(r"kniha\s+m-\d{1,2}\s+(\d{3,5})", text):
            cisla.add(int(m.group(1)))
        for m in re.finditer(r"kniha\s+(\d{3,5})", text):
            cisla.add(int(m.group(1)))
    except Exception as e:  # noqa: BLE001
        print(f"svazky.json se nepodařilo přečíst ({e}); soubory s číslem knihy zůstanou v pracovni/.")
    return cisla


def cil_pro(nazev, cisla_knih):
    """Cílová podsložka pro soubor, nebo None, pokud se svazek nerozezná."""
    n = nazev.lower()
    if n.startswith("fs_") or "familysearch" in n:
        return "fs"
    m = re.search(r"\b(bk|bo)(\d{4})(?!\d)", n)          # sčítací operáty
    if m:
        return f"scitani-{m.group(1).upper()}{m.group(2)}"
    m = re.search(r"(?:^|_)mza(\d{3,5})_", n)             # mza1497_s168
    if m and int(m.group(1)) in cisla_knih:
        return f"kniha-{m.group(1)}"
    m = re.search(r"(?:^|_)zlin_(\d{3,5})_", n)           # zlin_4156_s224
    if m:
        return f"kniha-{m.group(1)}"
    m = re.search(r"(?:^|_)([nozdp])(\d{3,4})_", n)       # n1497_, o308_, d295_, o2299_
    if m and int(m.group(2)) in cisla_knih:
        return f"kniha-{m.group(2)}"
    return None


def nacti_zamecene():
    if ZAMEZ.exists():
        return set(json.load(open(ZAMEZ, encoding="utf-8"))["zamcene"])
    stare = sorted(p.name for p in PRAC.iterdir() if p.is_file())
    json.dump({"verze": 1, "datum": datetime.date.today().isoformat(),
               "poznamka": "Soubory přítomné při prvním třídění se už nepřesouvají (citace v research_log.md).",
               "zamcene": stare},
              open(ZAMEZ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"První spuštění: zamčeno {len(stare)} stávajících souborů v pracovni/ (nebudou přesouvány).")
    return set(stare)


def spust(zkus=False):
    knihy = nacti_cisla_knih()
    zamecene = nacti_zamecene()
    presunuto, zustalo = 0, 0
    for p in sorted(PRAC.iterdir()):
        if not p.is_file() or p.name in zamecene or p.name.startswith("."):
            continue
        cil = cil_pro(p.name, knihy)
        if cil is None:
            zustalo += 1
            continue
        cil_slozka = PRAC / cil
        cil_soubor = cil_slozka / p.name
        if cil_soubor.exists():
            cil_soubor = cil_slozka / (p.stem + "-2" + p.suffix)
        print(f"{p.name}  ->  {cil}/{cil_soubor.name}")
        if not zkus:
            cil_slozka.mkdir(exist_ok=True)
            shutil.move(str(p), str(cil_soubor))
        presunuto += 1
    akce = "Přesunulo by se" if zkus else "Přesunuto"
    print(f"{akce} {presunuto} souborů; nerozpoznáno a ponecháno v pracovni/: {zustalo}.")


if __name__ == "__main__":
    spust(zkus="--zkus" in sys.argv)
