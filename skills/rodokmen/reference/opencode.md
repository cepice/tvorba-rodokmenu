# OpenCode – rozšířený pracovní režim

Tento návod je volitelný. Použij ho, když skill běží v OpenCode nebo v jiném prostředí bez vestavěného Claude prohlížeče.

## Čtení obrázků
- Pokud hlavní model nevidí obrázky, ulož snímek do projektu a předej ho subagentovi, který má vision.
- Před zápisem jako `doc` ověř datum, jméno, místo a číslo domu. Jméno a den narození jsou nejčastější chyby.
- Na známém dokumentu nejdřív proveď kalibraci: porovnej přepis modelu s originálem a zjisti, jaké typy údajů zaměňuje.
- Výsledek pomocníka je pouze návrh. Hlavní relace odpovídá za zápis do dat.

## Prohlížeč
- V OpenCode použij nástroj `browse` a reálný prohlížeč uživatele.
- Karty předávej výslovně; neber cizí karty bez žádosti.
- Při listování archivu dodržuj pomalejší lidské tempo. Na jeden archiv používej jen jeden prohlížeč a jednu paralelní úlohu.
- Po 403, 429, 503 nebo CAPTCHA hledání zastav. Neobcházej blokaci jiným nástrojem.

## Subagenti
- Na čtení obrázků používej nejvýš jednoho pomocníka naráz, pokud prostředí nelze paralelismus zvládnout.
- Rate limit nebo TypeError není důkaz o chybě dat.
- Pomocník píše pouze do `pracovni/pom_<vetev>/`, nikdy do `data/`.

## Ověření výřezu
- Před výměnou starého výřezu ho zálohuj.
- Nový snímek musí ukazovat správný zápis, ne jen stejné jméno.
- Ověř hlavičku, rok, stranu a okrajové poznámky.
