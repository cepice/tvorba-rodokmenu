# Externí AI návrhy – bezpečný režim

Když na projektu pracuje druhý model (Codex, ChatGPT, jiný agent), nemá měnit potvrzená data.
Jeho role je **výzkumný pomocník v režimu návrhů**: přinese kandidáty, člověk je schválí.

## Co smí a nesmí

**Smí:**
- číst data a nástroje,
- stahovat pracovní snímky do `pracovni/`,
- připravit a ověřit výřezy v `pracovni/`,
- zapisovat návrhy do `pracovni/navrhy.md` a deníku běhu.

**Nesmí bez výslovného schválení uživatele:**
- upravovat `data/osoby.py`, `zaznamy.json`, `svazky.json`, `prepisy.json`, `web.json` ani `research_log.md`,
- označovat osobu za doloženou, spojovat rodiny nebo mazat údaje,
- upravovat web, nasazovat, commitovat, pushovat nebo vytvářet veřejný issue,
- nahrávat rodinná data do veřejné služby.

## Pravidla pro běh

Před prací má agent projít `AGENTS.md` (nebo `CLAUDE.md`), `data/STAV.md`, konec `research_log.md`
a seznam už řešených návrhů.

- Pracovat na **jedné větvi a jednom archivu**.
- Nejdřív rejstřík nebo katalog, ne naslepo celé knihy.
- Malý ověřitelný krok, ne nekonečné autonomní hledání.
- Po blokaci, CAPTCHA, 403/429/503, TLS chybě nebo vyčerpání limitu **hned skončit**.
- Žádné paralelní agenty ani souběžné požadavky na archiv.
- Placené služby neprocházet hromadně a neobcházet jejich ochranu.
- Síť na archivy jen přes brzdu `tools/slusne.py`.

## Formát jednoho návrhu

Soubor `pracovni/navrhy.md` má u každého návrhu:

- **číslo a stav:** Nový / Potřebuje ověření / Přijato / Odmítnuto,
- **cíl** hledání a konkrétní kandidát,
- **zdroj:** archiv, kniha nebo svazek, snímek, strana a trvalý odkaz,
- **co bylo přečteno přímo** (přepis nebo věcný překlad),
- **podpory**, **rozpory** a **riziko záměny** s jinou osobou,
- **jistota:** vysoká / střední / nízká, nikdy stoprocentní,
- **navrhovaná změna** v rodokmenu,
- **co by návrh vyvrátilo** a **další bezpečný krok**,
- **cesta** k pracovnímu snímku nebo výřezu.

## Šablona AGENTS.md pro druhého agenta

```markdown
# Pravidla pro druhého agenta v projektu rodokmenu

Tento projekt obsahuje soukromé rodinné údaje. Pracuješ v režimu návrhů.
Sám neměníš potvrzená data ani nic nezveřejňuješ.

## Než začneš
1. Přečti AGENTS.md.
2. Přečti data/STAV.md – Aktuální stav, Rozpracováno a pravidla spolupráce.
3. Přečti konec data/research_log.md.
4. Před novým jménem prohledej osoby.py, zaznamy.json, svazky.json a research_log.md.
5. Přečti pracovni/navrhy.md – co už bylo přijato a odmítnuto.

## Rozsah
- Jedna větev, jeden archiv, jeden ověřitelný krok.
- Nejdřív rejstřík nebo katalog.
- Po blokaci nebo limitu hned skonči a napiš to.
- Žádní paralelní agenti.
- Síť na archivy jen přes tools/slusne.py.

## Kvalita
- doc jen při přímém čtení na snímku.
- Nejisté `(?)`, nečitelné `[…] `.
- U každého kandidáta napiš i rozpory.
- O žijících lidech nezapisuj přesná data ani adresy.

## Výstup
Návrhy piš do pracovni/navrhy.md ve formátu z reference/navrhy.md.
Na konci běhu napiš 2–3 doporučené další kroky a zastav se.
```

## Přijetí návrhu

Návrh se přijímá jen tehdy, když:

1. existuje ostrý originální snímek celého zápisu,
2. všechny údaje byly ověřeny hlavním modelem nebo člověkem,
3. jsou zapsané i rozpory a riziko záměny,
4. změna projde `tools/kontrola.py`,
5. ji schválí uživatel.

Odmítnutý návrh zůstává v seznamu s důvodem – ať se stejná stopa nehledá dvakrát.
