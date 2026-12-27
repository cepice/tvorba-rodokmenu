#!/usr/bin/env python3
"""Synchronizuje Tvorba Rodokmenu s původním repem sarsonj/rodokmen-skill.

Porovnává tři verze každého souboru (třícestné sloučení jako novy_projekt.py):
  základ  = tag, ze kterého náš repo vznikl (.upstream-base)
  náš     = aktuální soubor v tomto repu
  nový    = cílový tag upstreamu
Bez vlastních úprav převezme novou verzi, vlastní úpravu bez změny upstreamu nechá,
obojí sloučí po řádcích přes git merge-file. Konflikt nikdy nepřepíše: náš soubor zůstane
a nová verze se uloží do .upstream/konflikty/<tag>/ ke kontrole.

Použití:
  python -I -X utf8 scripts/sync_upstream.py --zkus        # jen ukázat, co by se stalo
  python -I -X utf8 scripts/sync_upstream.py               # sloučit a prověřit
  python -I -X utf8 scripts/sync_upstream.py --commit      # + uložit změny do gitu
  python -I -X utf8 scripts/sync_upstream.py --commit --push  # + nahrát na origin
  python -I -X utf8 scripts/sync_upstream.py --cil v0.12.3 --zaklad v0.11.1
  python -I -X utf8 scripts/sync_upstream.py --vyreseno   # po ručním vyřešení: základ = cíl

Po čistém sloučení se aktualizuje .upstream-base na cílový tag.
Volitelné: RODOKMEN_UPSTREAM = adresa upstream repa (výchozí GitHub Šaršon).
"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM = os.environ.get("RODOKMEN_UPSTREAM", "https://github.com/sarsonj/rodokmen-skill.git")
REMOTE = "upstream"
BASE_FILE = ROOT / ".upstream-base"
KONFLIKTY = ROOT / ".upstream" / "konflikty"
SCOPES = ("skills/rodokmen", "tests")
VYLOUCENE = {"skills/rodokmen/VERZE"}   # naše číslování je vlastní

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")


def git(*args, check=True, vstup=None):
    r = subprocess.run(["git", "-C", str(ROOT), *args], input=vstup, capture_output=True)
    if check and r.returncode != 0:
        raise SystemExit(f"CHYBA: git {' '.join(args)}:\n{r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout


TAG_REF = "refs/upstream-tags"   # tagy upstreamu v našem repu (nepletou se s našimi v1.x)
TAGY_UPSTREAM = []


def priprav_remote():
    if subprocess.run(["git", "-C", str(ROOT), "remote", "get-url", REMOTE],
                      capture_output=True).returncode != 0:
        git("remote", "add", REMOTE, UPSTREAM)
        print(f"Přidán remote {REMOTE}: {UPSTREAM}")
    print("Stahuji seznam tagů upstreamu…")
    # Jen skutečné tagy z upstream repa – ne naše vlastní v1.x, které mají stejný základ jména.
    out = git("ls-remote", "--tags", REMOTE).decode("utf-8", "replace")
    tagy = set()
    for line in out.splitlines():
        if "\trefs/tags/" not in line:
            continue
        ref = line.split("\t", 1)[1]
        if ref.endswith("^{}"):
            continue
        nazev = ref[len("refs/tags/"):]
        if nazev.startswith("v"):
            tagy.add(nazev)
    if not tagy:
        raise SystemExit("CHYBA: upstream nemá žádné tagy.")
    global TAGY_UPSTREAM
    TAGY_UPSTREAM = sorted(tagy, key=verze)


def nacti_tagy(tagy):
    """Stáhne vybrané tagy upstreamu pod vlastní jmenný prostor refs/upstream-tags/."""
    refs = [f"+refs/tags/{t}:{TAG_REF}/{t}" for t in tagy]
    git("fetch", "--force", REMOTE, *refs)


def verze(tag):
    m = tag.strip().lstrip("v").split("-")[0].split(".")
    try:
        return tuple(int(x) for x in m)
    except ValueError:
        return (0,)


def nejnovejsi_tag():
    return TAGY_UPSTREAM[-1] if TAGY_UPSTREAM else None


def existuje(tag):
    return tag in TAGY_UPSTREAM


def soubory(tag, scope):
    out = git("ls-tree", "-r", "--name-only", f"{TAG_REF}/{tag}", "--", scope)
    return {p for p in out.decode("utf-8", "replace").splitlines() if p}


def obsah(tag, path):
    ref = f"{TAG_REF}/{tag}"
    r = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", f"{ref}:{path}"], capture_output=True)
    if r.returncode != 0:
        return None
    return git("show", f"{ref}:{path}")


def lf(data):
    return data if data is None or b"\0" in data else data.replace(b"\r\n", b"\n")


ZKUS = False   # --zkus: nic nezapisovat do pracovního stromu


def zapis(path, data, vzor=None):
    """Zapíše bytes, konce řádků podle vzoru (stávající soubor) nebo LF."""
    if ZKUS:
        return
    if data is None:
        if path.exists():
            path.unlink()
        return
    if vzor is not None and b"\r\n" in vzor and b"\0" not in data:
        data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def sloucit(nase, zaklad, nova):
    """Třícestné sloučení po řádcích přes git merge-file. Vrací (výsledek, bez konfliktu)."""
    d = tempfile.mkdtemp(prefix="upstream_")
    try:
        cesty = [os.path.join(d, n) for n in ("nase", "zaklad", "nova")]
        for p, data in zip(cesty, (nase, zaklad, nova)):
            with open(p, "wb") as f:
                f.write(lf(data))
        r = subprocess.run(["git", "merge-file", "-p", "-L", "nase", "-L", "upstream-zaklad",
                            "-L", "upstream-nove", *cesty], capture_output=True)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    if not 0 <= r.returncode <= 127:
        return None, False
    return r.stdout, r.returncode == 0


def zkontroluj():
    """Rychlá kontrola po sloučení: syntaxe Pythonu a platnost JSON šablony."""
    chyby = []
    for p in sorted((ROOT / "skills" / "rodokmen" / "tools").glob("*.py")) + sorted((ROOT / "scripts").glob("*.py")):
        r = subprocess.run([sys.executable, "-I", "-m", "py_compile", str(p)], capture_output=True)
        if r.returncode != 0:
            chyby.append(f"{p.relative_to(ROOT)}: {r.stderr.decode('utf-8', 'replace').strip()[-300:]}")
    for p in sorted((ROOT / "skills" / "rodokmen" / "template" / "data").glob("*.json")):
        try:
            json.loads(p.read_text(encoding="utf-8-sig"))
        except ValueError as e:
            chyby.append(f"{p.relative_to(ROOT)}: neplatný JSON – {e}")
    if chyby:
        raise SystemExit("CHYBA po sloučení:\n  " + "\n  ".join(chyby))
    print("Kontrola prošla: Python i JSON jsou v pořádku.")


def main():
    global ZKUS
    zkus = ZKUS = "--zkus" in sys.argv
    commit = "--commit" in sys.argv
    push = "--push" in sys.argv
    vyreseno = "--vyreseno" in sys.argv
    zaklad = sys.argv[sys.argv.index("--zaklad") + 1] if "--zaklad" in sys.argv else None
    cil = sys.argv[sys.argv.index("--cil") + 1] if "--cil" in sys.argv else None

    if commit and not zkus and git("diff", "--cached", "--name-only", "-z"):
        raise SystemExit("CHYBA: Před --commit nejprve vyřešte připravené změny v indexu.")
    priprav_remote()
    cil = cil or nejnovejsi_tag()
    if zaklad is None:
        if not BASE_FILE.exists():
            raise SystemExit(f"CHYBA: chybí {BASE_FILE.name}. Zadejte základ: --zaklad v0.11.1")
        zaklad = BASE_FILE.read_text(encoding="utf-8").strip()
    for tag in (zaklad, cil):
        if not existuje(tag):
            raise SystemExit(f"CHYBA: tag {tag} v upstreamu neexistuje.")
    nacti_tagy([zaklad, cil])

    if vyreseno:
        BASE_FILE.write_text(cil + "\n", encoding="utf-8")
        print(f"Základ uložen: {cil}. Soubory zůstaly beze změny.")
        return

    if verze(cil) <= verze(zaklad):
        print(f"Aktuálně: základ {zaklad}, nejnovější {cil} – není co stahovat.")
        return

    vysl = {k: [] for k in ("prevzato", "novy", "smazano", "slouceno", "ponechano", "konflikt")}
    for scope in SCOPES:
        vse = soubory(zaklad, scope) | soubory(cil, scope)
        for rel in sorted(vse):
            if rel in VYLOUCENE:
                continue
            path = ROOT / rel
            nase = path.read_bytes() if path.is_file() else None
            zak = obsah(zaklad, rel)
            nov = obsah(cil, rel)
            if nov == zak:
                continue                                  # upstream soubor nezměnil
            if nase == zak:                               # bez vlastní úpravy
                zapis(path, nov, nase)
                (vysl["smazano"] if nov is None else vysl["prevzato"]).append(rel)
            elif nase is None:
                if zak is None:                           # nový jen upstream
                    zapis(path, nov)
                    vysl["novy"].append(rel)
                else:                                     # smazali jsme, upstream změnil
                    vysl["konflikt"].append(rel + " (smazáno u nás)")
                    zapis(KONFLIKTY / cil / rel, nov)
            elif nov is None:                             # upstream smazal
                if nase == zak:
                    zapis(path, None)
                    vysl["smazano"].append(rel)
                else:
                    vysl["konflikt"].append(rel + " (smazáno upstreamem)")
            elif nase == nov:
                vysl["ponechano"].append(rel)
            else:
                if b"\0" in (nase or b"") or b"\0" in (zak or b"") or b"\0" in (nov or b""):
                    vysl["konflikt"].append(rel + " (binární soubor)")
                    zapis(KONFLIKTY / cil / rel, nov)
                    continue
                sloucene, ok = sloucit(nase, zak, nov)
                if ok:
                    zapis(path, sloucene, nase)
                    vysl["slouceno"].append(rel)
                else:
                    vysl["konflikt"].append(rel)
                    if sloucene is not None:
                        zapis(KONFLIKTY / cil / (rel + ".sloucene"), sloucene)
                    zapis(KONFLIKTY / cil / rel, nov)

    print()
    for k, popis in (("prevzato", "Převzato z upstreamu"), ("novy", "Nové soubory z upstreamu"),
                     ("smazano", "Smazáno podle upstreamu"), ("slouceno", "Sloučeno"),
                     ("ponechano", "Ponecháno (naše verze, upstream stejný)")):
        if vysl[k]:
            print(f"{popis}: {len(vysl[k])}")
            for f in vysl[k][:12]:
                print("  " + f)
            if len(vysl[k]) > 12:
                print(f"  … a {len(vysl[k]) - 12} dalších")
    if vysl["konflikt"]:
        print(f"\nKONFLIKTY: {len(vysl['konflikt'])} – náš soubor zůstal, nová verze je v .upstream/konflikty/{cil}/")
        for f in vysl["konflikt"][:15]:
            print("  " + f)
        print("\nVyřešte ručně (porovnejte .upstream/konflikty/… se souborem), pak spusťte:")
        print(f"  python -I -X utf8 scripts/sync_upstream.py --vyreseno --cil {cil}")
        sys.exit(1)   # nerozřešeno: základ se neposune, další běh zopakuje stejné sloučení

    if zkus:
        print(f"\nZkouška hotová, nic se nezapsalo do .upstream-base (bylo by: {cil}).")
        return
    zkontroluj()
    BASE_FILE.write_text(cil + "\n", encoding="utf-8")
    print(f"\nZáklad uložen: {cil}.")
    if commit:
        paths = [BASE_FILE.name]
        for key in ("prevzato", "novy", "smazano", "slouceno"):
            paths.extend(vysl[key])
        # Do not stage unrelated files or interpret filenames as git patterns.
        spec = b"".join(p.encode("utf-8") + b"\0" for p in paths)
        git("--literal-pathspecs", "add", "-A", "--pathspec-from-file=-",
            "--pathspec-file-nul", vstup=spec)
        if push:
            git("commit", "-m", f"Synchronizace s upstreamem {cil}")
            git("push", "origin", "main")
            print("Uloženo a nahráno na origin.")
        else:
            r = subprocess.run(["git", "-C", str(ROOT), "diff", "--cached", "--quiet"])
            if r.returncode == 0:
                print("Nic k uložení.")
            else:
                git("commit", "-m", f"Synchronizace s upstreamem {cil}")
                print("Uloženo do gitu (--push nahrál by ho na origin).")
    else:
        print("Změny jsou v pracovním stromu; uloží je --commit (a --push je nahraje).")


if __name__ == "__main__":
    main()
