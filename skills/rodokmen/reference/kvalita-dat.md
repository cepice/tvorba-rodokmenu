# Kvalita dat a veřejný web

## Oddělení vrstev
- `osoby.py` obsahuje výzkumná data, rozpory a pracovní poznámky.
- `bio.json` obsahuje volitelné čisté veřejné životopisy.
- `statistiky.json` obsahuje doplňující počty a přesná data pro výpočty.
- `zaznamy.json`, `prepisy.json` a `svazky.json` drží dokladovou vrstvu.

## Žijící osoby
- Označ je `living=True` nebo poznámkou obsahující „žijící“.
- Na veřejném webu zobrazuj jen jméno a rok narození.
- Přesná data nesmějí vstupovat do statistik.

## Před zápisem jako doc
1. Přečti originál v plném rozlišení.
2. Ověř jméno, datum, místo a číslo domu.
3. Zkontroluj okrajové poznámky.
4. Porovnej údaj s rodinnými daty a ostatními zápisy.
5. Nejisté místo označ `(?)`; nerozhodnutý rozpor zapiš do `ISSUES`.

## Po změně dat
- Spusť `tools/kontrola.py`.
- Zkontroluj duplicity a Kekulého vazby.
- Po změně webu spusť `npm run data && npm run build`.
- Před zveřejněním projdi soukromí a schválení citlivých témat.
