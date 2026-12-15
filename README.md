# Tvorba Rodokmenu

**Rozšířený skill pro tvorbu rodokmenu z českých matrik a rodinného webu.**

Skill vede člověka od rodinných vzpomínek a dokumentů přes digitalizované matriky až po ověřený rodokmen a soukromý rodinný web. Obsahuje vějíř předků, rodinný strom „motýlek“, mapu, příběhy rodu, výřezy zápisů, přepisy a překlady.

> **Neoficiální rozšíření** – tento projekt není spojený s autorem původního skillu `sarsonj/rodokmen-skill` ani jím není spravovaný. Původní projekt najdete na [github.com/sarsonj/rodokmen-skill](https://github.com/sarsonj/rodokmen-skill).

**Aktuální verze: 1.3.0 (vydána 15. 12. 2026).**

## Rychlý start pro začátečníky

Dvakrát klikni na **`START-Tvorba-Rodokmenu.bat`**. Průvodce založí projekt, otevře složku `dokumenty`, nabídne sepsání vzpomínek a spustí OpenCode s připraveným zadáním.

Podrobný postup je v [`starter/NAVOD.md`](starter/NAVOD.md). Co lze nahrát: fotky, PDF, Word, text, GEDCOM a zálohy MyHeritage. První strom se uloží jako `pracovni/vstupni_strom.ged` a před hledáním v matrikách se na něj program zeptá na schválení.

## Původ a licence

Projekt vychází z open-source skillu **Rodokmen** od Jindřicha Šaršona:

- https://github.com/sarsonj/rodokmen-skill
- základ v0.11.1, průběžně synchronizováno s upstreamem (naposledy v0.12.3)
- licence MIT

Synchronizaci s původním repem řeší [`scripts/sync_upstream.py`](scripts/sync_upstream.py) – postup v [`docs/upstream.md`](docs/upstream.md).

Tento repozitář je nezávislé rozšíření. Původní autora a licenci zachováváme. Repozitář neobsahuje žádná skutečná rodinná data.

## Co přidává oproti původnímu skillu

- **OpenCode režim:** práce s `browse`, vision subagenty, jejich limity a ověřování čtení.
- **MZA a FamilySearch:** konkrétní techniky ostrého čtení snímků, zoomu, posouvání a kontroly data i čísla domu.
- **Veřejné biografie:** `data/bio.json` odděluje čisté texty pro web od výzkumných poznámek.
- **Statistiky:** `data/statistiky.json` doplňuje počty dětí a sourozenců, přesná data a poznámky.
- **Rodinný strom „motýlek“:** předci na východ, potomci na západ, sourozenci a příbuzní na sever.
- **Volba středu vějíře:** graf lze zobrazit podle libovolné osoby.
- **Prohlížeč zápisů:** zoom 100–300 %, posouvání tažením a klávesové ovládání.
- **Lepší karty osob:** sekce Narození / Manželství / Úmrtí, boční příbuzní, rodinný strom a vějíř.
- **Kontrola kvality:** validace statistik, audit vazeb, duplicit a Kekulého číslování.
- **Automatická ochrana žijících:** stačí `living=True` nebo poznámka obsahující „žijící“.
- **Statistiky dožití:** průměr, medián, muži/ženy a nejdelší i nejkratší život.
- **Čtení z prohlížeče:** nativní jp2 místo screenshotu a pravidla, kdy je čtení důkaz.
- **Záloha projektu a skenů:** samostatný rep pro velké skeny, dávkování, rotace a denní automatika.
- **Režim návrhů pro druhého agenta:** číslované návrhy se stavem, jistotou a rozpory; data se mění jen po schválení.

Cloudflare nasazení, zaheslování webu a detekce Cloudflare challenge jsou součástí původního skillu a zůstávají dostupné.

## Požadavky

- Python 3.9 nebo novější
- Node.js 22.23.4 nebo novější
- ImageMagick
- git
- Claude Code, OpenCode nebo jiný agent umístící schopnosti číst skill a spouštět nástroje
- pro MZA, SOA Praha, SOA Třeboň, ZA Opavu a další chráněné archivy vhodný prohlížeč

## Instalace

### Claude Code

```text
/plugin marketplace add cepice/tvorba-rodokmenu
/plugin install rodokmen@tvorba-rodokmenu
```

Pak restartujte Claude Code.

### Ručně

Stáhněte repozitář a zkopírujte složku `skills/rodokmen` do:

- macOS/Linux: `~/.claude/skills/`
- Windows: `C:\Users\<jméno>\.claude\skills\`

Výsledkem má být cesta `~/.claude/skills/rodokmen/SKILL.md`.

### OpenCode

Zkopírujte složku `skills/rodokmen` do adresáře skills vašeho OpenCode prostředí a restartujte relaci. Doporučený postup je v `skills/rodokmen/reference/opencode.md`.

## První spuštění

1. Otevřete agenta v domovské složce nebo prázdné projektové složce.
2. Napište: **Chci udělat rodokmen své rodiny.**
3. Připravte jména, roky, místa a rodinné dokumenty.
4. Skill založí projekt a začne vést rozhovor o rodině.
5. Příště otevírejte projekt přímo ve složce rodokmenu.

Ukázkový projekt s vymyšlenou rodinou vytvoříte přepínačem `--ukazka`.

## Struktura

- `skills/rodokmen/SKILL.md` – hlavní postup a pravidla
- `skills/rodokmen/reference/` – metodika, matriky, archivy, data, web, soukromí, OpenCode, MZA/FamilySearch a kvalita dat
- `skills/rodokmen/tools/` – nástroje pro archivy, data, výřezy, GEDCOM a export webu
- `skills/rodokmen/template/` – šablona nového projektu a Astro webu
- `tests/` – testy nástrojů a aktualizace projektu

## Důležité pravidla

- Skill nenahrazuje genealoga.
- AI může špatně přečíst jméno, datum nebo staré písmo.
- Údaj je doložený jen tehdy, když byl přečten přímo na snímku.
- Neisté čtení se označuje `(?)` a nejistá ztotožnění zůstávají otevřená.
- Žijící lidé nemají na veřejném webu přesná data.
- Archivy se nepouštějí hromadně a jejich blokace se neobcházejí.
- Nic se nezveřejňuje bez výslovného souhlasu uživatele.

## Nasazení webu

Výchozí je Cloudflare:

```bash
npm run nasadit-cloudflare
```

Web je chráněný přihlašovací otázkou. odpověď se neukládá v čitelné podobě ani v cookie; používá se její SHA-256 otisk. Cloudflare challenge proti botům zůstává zapnuté tam, kde je účet nakonfigurovaný.

## Bezpečnost a soukromí

Repozitář je určený jako obecný nástroj. Skutečné rodinné projekty držte v soukromých repozitářích. Před sdílením poznámek odstraňte jména, adresy a další osobní údaje.

## Licence

MIT. Původní autorská atribuce musí zůstat zachována.
