# -*- coding: utf-8 -*-
"""Záloha surových skenů pracovni/ do samostatného soukromého repa.

pracovni/ bývá v hlavním repu v .gitignore (velké binární snímky nepatří do jeho
historie). Tento skript vede v pracovni/ samostatný vnořený git rep a posílá změny
na vzdálený rep, který si uživatel založí sám.

Návod a plánování: reference/zaloha.md

Příprava:
  1. Založte soukromý rep (GitHub, GitLab nebo jiný) – nejlépe s názvem projektu + "-skeny".
  2. Nastavte proměnnou prostředí s jeho adresou:
       Windows (PowerShell):  $env:RODOKMEN_SKENY_REMOTE = "https://gitlab.com/<účet>/<projekt>-skeny.git"
       macOS/Linux:           export RODOKMEN_SKENY_REMOTE="git@github.com:<účet>/<projekt>-skeny.git"
  3. Spusťte první nahrání.

Použití:
  python -I -X utf8 tools/zaloha_skeny.py --inicialni   # první nahrání (dávky po menších částech, push po každé)
  python -I -X utf8 tools/zaloha_skeny.py               # přidat nové/změněné soubory a pushnout
  python -I -X utf8 tools/zaloha_skeny.py --kontrola    # jen vypsat stav zálohy

Volitelné proměnné prostředí:
  RODOKMEN_SKENY_REMOTE_NAME   jméno remotu (výchozí origin)
  RODOKMEN_SKENY_DAVKA_MB      cílová velikost jedné dávky (výchozí 450)
  RODOKMEN_SKENY_MAX_SOUBOR_MB max. velikost souboru (výchozí 95; hostingy často blokují 100 MB)
  RODOKMEN_SKENY_ROTACE_GB    práh pro upozornění na rotaci (výchozí 8; GitLab Free má 10 GiB)

Soubory přes limit se přeskočí (zůstanou jen lokálně) a vypíšou se. Když rep přesáhne
práh rotace, založte nový projekt a starý nechte jako archiv.
"""

import datetime
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRAC = ROOT / "pracovni"
REMOTE = os.environ.get("RODOKMEN_SKENY_REMOTE", "").strip()
REMOTE_NAME = os.environ.get("RODOKMEN_SKENY_REMOTE_NAME", "origin").strip() or "origin"
DAVKA_MB = int(os.environ.get("RODOKMEN_SKENY_DAVKA_MB", "450"))
MAX_SOUBOR_MB = int(os.environ.get("RODOKMEN_SKENY_MAX_SOUBOR_MB", "95"))
ROTACE_GB = float(os.environ.get("RODOKMEN_SKENY_ROTACE_GB", "8"))

GITIGNORE = "Thumbs.db\ndesktop.ini\n*.tmp\n~$*\n*.crdownload\n*.part\n.trideni_zamez.json\n"
GITATTRIBUTES = "* -text\n"


def vypis(*args):
    print(*args, flush=True)


def git(*args, check=True, tichy=False):
    r = subprocess.run(["git", "-C", str(PRAC), *args], capture_output=True)
    out = r.stdout.decode("utf-8", "replace")
    err = r.stderr.decode("utf-8", "replace")
    if not tichy:
        for radek in out.strip().splitlines():
            vypis("git>", radek)
    if err.strip():
        for radek in err.strip().splitlines():
            vypis("git!>", radek)
    if check and r.returncode != 0:
        raise SystemExit(f"CHYBA: git {' '.join(args)} skončil chybou {r.returncode}")
    return out


def priprav_repo():
    """Vnořený rep v pracovni: init, nastavení, remote, .gitignore/.gitattributes."""
    if not REMOTE:
        raise SystemExit(
            "CHYBA: není nastavená adresa záložního repa.\n"
            "Založte soukromý rep a nastavte RODOKMEN_SKENY_REMOTE, např.:\n"
            "  $env:RODOKMEN_SKENY_REMOTE = \"https://gitlab.com/<účet>/<projekt>-skeny.git\"\n"
            "Podrobnosti: reference/zaloha.md")
    if not (PRAC / ".git").exists():
        git("init", "-b", "master", tichy=True)
        for klic, hodnota in [("core.longPaths", "true"),
                              ("http.postBuffer", "524288000"),
                              ("gc.auto", "0"),
                              ("user.name", "Rodokmen"),
                              ("user.email", "rodokmen@local")]:
            git("config", klic, hodnota, tichy=True)
        vypis("Vytvořen vnořený rep v pracovni.")
    if not (PRAC / ".gitignore").exists():
        with open(PRAC / ".gitignore", "w", encoding="utf-8", newline="\n") as f:
            f.write(GITIGNORE)
    if not (PRAC / ".gitattributes").exists():
        with open(PRAC / ".gitattributes", "w", encoding="utf-8", newline="\n") as f:
            f.write(GITATTRIBUTES)
    rc = subprocess.run(["git", "-C", str(PRAC), "remote", "get-url", REMOTE_NAME],
                        capture_output=True).returncode
    if rc != 0:
        git("remote", "add", REMOTE_NAME, REMOTE, tichy=True)


def zmenene_soubory():
    """Seznam (cesta, velikost) nových, změněných a smazaných souborů."""
    cesty = set()
    for prepinace in (["--others", "--exclude-standard"], ["--modified"], ["--deleted"]):
        out = git("ls-files", "-z", *prepinace, tichy=True)
        for tok in out.split("\x00"):
            if tok:
                cesty.add(tok)
    vysledek = []
    for cesta in sorted(cesty):
        soubor = PRAC / cesta
        try:
            velikost = soubor.stat().st_size
        except OSError:
            velikost = 0  # smazaný soubor
        vysledek.append((cesta, velikost))
    return vysledek


def nahraj_davku(davka, zprava, cislo, celkem):
    """Přidá dávku přes soubor pathspec (obejde limity příkazové řádky i češtinu)."""
    spec = PRAC / ".git" / "zaloha_davka.txt"
    data = b"\x00".join(c[0].encode("utf-8") for c in davka)
    spec.write_bytes(data)
    spec_rel = ".git/zaloha_davka.txt"
    git("add", f"--pathspec-from-file={spec_rel}", "--pathspec-file-nul", "--", tichy=True)
    mb = sum(s for _, s in davka if s) / 1024 / 1024
    git("commit", "-m", f"{zprava}: dávka {cislo}/{celkem} ({mb:.0f} MB, {len(davka)} souborů)", tichy=True)
    git("push", REMOTE_NAME, "master")
    vypis(f"Nahráno: dávka {cislo}/{celkem} ({mb:.0f} MB)")


def rozdel_na_davky(polozky, limit_mb):
    limit = limit_mb * 1024 * 1024
    davky, davka, suma = [], [], 0
    for cesta, velikost in polozky:
        if davka and suma + velikost > limit:
            davky.append(davka)
            davka, suma = [], 0
        davka.append((cesta, velikost))
        suma += velikost
    if davka:
        davky.append(davka)
    return davky


def velikost_repa_kb():
    out = git("count-objects", "-v", tichy=True)
    udaje = dict(r.split(": ") for r in out.strip().splitlines() if ": " in r)
    # s gc.auto=0 leží objekty volně; skutečná velikost je size + size-pack
    return int(udaje.get("size", "0")) + int(udaje.get("size-pack", "0"))


def spust(inicialni=False, kontrola=False):
    if kontrola:
        if not (PRAC / ".git").exists():
            raise SystemExit("CHYBA: záloha ještě není založená (spusťte --inicialni).")
        pocet = len(git("ls-files", "-z", tichy=True).split("\x00")) - 1
        gb = velikost_repa_kb() / 1024 / 1024
        vypis(f"Rep: {PRAC}")
        vypis(f"Souborů v záloze: {pocet}")
        vypis(f"Velikost repa: {gb:.2f} GB")
        if gb > ROTACE_GB:
            vypis(f"VAROVÁNÍ: rep přes {ROTACE_GB} GB – čas na rotaci (nový projekt, starý nechat jako archiv).")
        vypis("Poslední zálohy:")
        vypis(git("log", "--oneline", "-5"))
        return

    if not PRAC.exists():
        raise SystemExit("CHYBA: složka pracovni neexistuje.")
    priprav_repo()

    polozky = zmenene_soubory()
    preskor = [(c, s) for c, s in polozky if s > MAX_SOUBOR_MB * 1024 * 1024]
    if preskor:
        vypis(f"PŘESKAKUJI soubory přes {MAX_SOUBOR_MB} MB (hosting je odmítne):")
        for c, s in preskor:
            vypis(f"  {s / 1024 / 1024:.0f} MB  {c}")
    polozky = [(c, s) for c, s in polozky if s <= MAX_SOUBOR_MB * 1024 * 1024]
    if not polozky:
        vypis("Nic nového k záloze.")
        return

    celkem_mb = sum(s for _, s in polozky) / 1024 / 1024
    dnes = datetime.date.today()
    zprava = f"Záloha skenů {dnes.day}. {dnes.month}. {dnes.year} ({celkem_mb:.0f} MB)"
    limit = DAVKA_MB if (inicialni or celkem_mb > 1500) else 2000
    davky = rozdel_na_davky(polozky, limit)
    vypis(f"Zálohuji {len(polozky)} souborů ({celkem_mb:.0f} MB) v {len(davky)} dávkách.")
    for i, davka in enumerate(davky, 1):
        nahraj_davku(davka, zprava, i, len(davky))

    gb = velikost_repa_kb() / 1024 / 1024
    vypis(f"Hotovo. Velikost záložního repa: {gb:.2f} GB.")
    if gb > ROTACE_GB:
        vypis(f"VAROVÁNÍ: přes {ROTACE_GB} GB – založte nový projekt a tenhle nechte jako archiv.")


if __name__ == "__main__":
    spust(inicialni="--inicialni" in sys.argv, kontrola="--kontrola" in sys.argv)
