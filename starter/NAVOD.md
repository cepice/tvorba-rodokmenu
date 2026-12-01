# Jak začít – Tvorba Rodokmenu

Tento návod je pro člověka, který genealogii nikdy nedělal a nechce nic programovat.

## 1. Spuštění

Dvakrát klikni na:

**`START-Tvorba-Rodokmenu.bat`**

Průvodce:

1. zkontroluje Python,
2. založí projekt ve složce `Dokumenty\Rodokmen`,
3. otevře složku `dokumenty`,
4. nabídne sepsání vzpomínek do poznámkového bloku,
5. počká, až tam nahraješ soubory,
6. spustí OpenCode s připraveným zadáním.

## 2. Co můžeš nahrát

Do složky `dokumenty` můžeš vložit:

- **fotografie** – rodinné fotky, náhrobky, parte, vyfocené listiny,
- **PDF** – rodné, oddací a úmrtní listy, výpisy, kroniky, sčítání,
- **Word** – `.docx`, `.doc`, `.rtf`, `.odt`,
- **text** – `.txt`, `.md`, vlastní vzpomínky a seznamy,
- **GEDCOM** – `.ged` nebo `.gedcom`,
- **MyHeritage** – zálohu `.ftb`,
- **jiné** – skeny, tabulky, e-maily.

Podložky `texty`, `fotky`, `pdf` a `jine` jsou jen pro pořádek. Názvy souborů mohou být jakékoli.

## 3. Co je GEDCOM

GEDCOM je standardní **soubor vztahů**. Přípona je `.ged`.

Obsahuje:

- osoby,
- rodiče a děti,
- manželství,
- někdy i místa, data a zdroje.

Není to náhrada matriky. Je to startovní strom, se kterým se dá dál pracovat.

Průvodce vytvoří:

**`pracovni\vstupni_strom.ged`**

## 4. Schválení stromu

Než se začne hledat v matrikách, program ukáže:

- kolik osob a rodin strom obsahuje,
- kdo je výchozí osoba,
- které vztahy jsou nejisté,
- co se z dokumentů nepodařilo přečíst.

Pak se zeptá:

**„Sedí tento strom a vztahy? Můžu podle něj začít hledat v matrikách?“**

Teprve po odpovědi **ano** začne hledání.

## 5. Co se děje potom

1. Zkontrolují se data.
2. Začne hledání v matrikách.
3. U každého nálezu se uloží výřez, přepis a překlad.
4. Každé hledání se zapíše do deníku.
5. Průběžně se aktualizuje stav projektu.
6. Když je potřeba něco rozhodnout, program se zeptá.

## 6. Když něco chybí

Když dokument chybí nebo je nečitelný, průvodce to řekne. Můžeš:

- nahrát lepší fotografii,
- dopsat vzpomínku,
- doplnit jméno, rok nebo místo,
- nechat údaj označený jako nejistý.

## 7. Kde jsou výsledky

- `data/` – osoby, zápisy, přepisy a deník,
- `pracovni/vstupni_strom.ged` – první soubor vztahů,
- `vyrezy/` – výřezy zápisů pro web,
- `web/` – rodinný web,
- `data/STAV.md` – co je hotové a co zbývá.

## 8. Bezpečnost

- Žijící lidé mají na webu jen jméno a rok.
- Osobní data se nezveřejňují bez souhlasu.
- Archivy se nepouštějí hromadně.
- Nic se neplatí, pokud to sám nespustíš.
