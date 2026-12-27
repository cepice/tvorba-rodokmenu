# Aktualizace z původního skillu

Tento projekt vychází z [sarsonj/rodokmen-skill](https://github.com/sarsonj/rodokmen-skill) (MIT), ale má vlastní doplňky.
Aby se změny autora neztrácely, slouží `scripts/sync_upstream.py`.

## Jak to funguje

Pro každý soubor ve `skills/rodokmen/` a `tests/` se porovnávají **tři verze**:

| Verze | Odkud |
|---|---|
| základ | tag v `.upstream-base` (odkud jsme vyšli) |
| náš | aktuální soubor v tomto repu |
| nový | cílový tag upstreamu |

- **Bez vlastní úpravy** → převezme se nová verze upstreamu.
- **Vlastní úprava, upstream beze změny** → náš soubor zůstane.
- **Oba změnili** → po řádcích se sloučí přes `git merge-file`.
- **Konflikt** → náš soubor zůstane, nová verze se uloží do `.upstream/konflikty/<tag>/`.

Soubor `skills/rodokmen/VERZE` se nesynchronizuje – verze tohoto projektu je vlastní.

## Použití

```powershell
# jen ukázat, co by se stalo
python -I -X utf8 scripts/sync_upstream.py --zkus

# sloučit a prověřit (Python + JSON), bez ukládání
python -I -X utf8 scripts/sync_upstream.py

# sloučit, prověřit a uložit do gitu
python -I -X utf8 scripts/sync_upstream.py --commit

# sloučit, prověřit, uložit a nahrát na origin
python -I -X utf8 scripts/sync_upstream.py --commit --push

# konkrétní rozsah
python -I -X utf8 scripts/sync_upstream.py --zaklad v0.11.1 --cil v0.12.3
```

Na Windows stačí dvojklik na **`SYNC-Upstream.bat`** – udělá `--commit --push`.

## Ruční vyřešení konfliktu

1. Otevřete náš soubor a `.upstream/konflikty/<tag>/<cesta>` (nová verze).
2. Pokud existuje `.sloucene`, najdete tam návrh se značkami `<<<<<<<`.
3. Sloučte ručně a uložte.
4. Potvrďte základ:
   ```powershell
   python -I -X utf8 scripts/sync_upstream.py --vyreseno --cil <tag>
   ```

## Automatika

Denní nebo týdenní úloha ve Plánovači úloh může spustit `SYNC-Upstream.bat`.
Doporučuji raději týdenní kontrolu s ručním schválením pushnutí, protože sloučený kód
může být syntakticky v pořádku a přesto věcně rozbitý – po každé synchronizaci je dobré
projít testy a postavit ukázkový web.

## Bezpečnost

- Nikdy nesynchronizujte do veřejného repa, pokud projekt obsahuje rodinná data.
- Konflikt se nikdy automaticky nepřepíše.
- Před `--commit` se kontroluje syntaxe Pythonu a platnost JSON šablony.

## Automatická aktualizace (Windows)

1. **Týdenní synchronizace** – úloha Plánovače úloh „Rodokmen sync upstream“ jednou týdně spustí
   `scripts/sync_hidden.vbs` → `scripts/sync_and_install.cmd`:
   - stáhne nový upstream,
   - třícestně sloučí změny s našimi,
   - uloží a pushne na origin,
   - zkopíruje výsledný skill do nainstalované složky OpenCode (`scripts/install_skill.py`).
   Log: `%LOCALAPPDATA%\RodokmenSync\sync.log`.
   Při konfliktu skript skončí s chybou, nechá náš soubor a novou verzi uloží do `.upstream/konflikty/<tag>/`;
   vyřešte ručně a potvrďte `--vyreseno --cil <tag>`.

2. **Denní hlídač** – úloha „Rodokmen hlidac skillu“ kontroluje upstream proti uloženému základu
   a nainstalované verzi. Dokud se neshodují, každý den zapíše upozornění do
   `%USERPROFILE%\.local\share\opencode\files\docs\skill-update-available.txt`.
   (Starší verze hlídala jen „jednou viděno“ a po prvním upozornění mlčela.)

3. **Ruční instalace nebo jiná složka:**
   ```powershell
   python -I -X utf8 scripts/install_skill.py
   python -I -X utf8 scripts/install_skill.py "D:\jinam\rodokmen"
   ```

Automatika (Plánovač úloh) běží jen na tomto počítači; skripty v repu jsou obecné a přenosné.

Tagy upstreamu se ukládají do vlastního prostoru `refs/upstream-tags/` – naše vydání (v1.x) se s nimi nepletou.
