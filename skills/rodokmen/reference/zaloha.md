# Záloha projektu a surových skenů

Rodokmen je dlouhá práce a skeny se špatně nahrazují. Zálohujte dvě vrstvy zvlášť.

## 1. Textová data (hlavní rep)

Do hlavního repa patří data, výřezy, skripty, přepisy a web:

- `data/`, `vyrezy/`, `zdroje/`, `tools/`, `web/`
- `pracovni/` má být v `.gitignore` (velké binárky nepatří do historie)

Po větším kroku uložte změny:

```bash
git add -A && git commit -m "…"
```

## 2. Surové skeny (samostatný rep)

Skeny v `pracovni/` mohou mítGB a víc. Použijte nástroje:

- `tools/trid_skeny.py` – nové soubory roztřídí do `pracovni/<svazek>/`
- `tools/zaloha_skeny.py` – vede vnořený git rep v `pracovni/` a posílá dávky

Příprava:

1. Založte **soukromý** rep, nejlépe `<projekt>-skeny`.
2. Nastavte adresu:
   ```powershell
   $env:RODOKMEN_SKENY_REMOTE = "https://gitlab.com/<účet>/<projekt>-skeny.git"
   ```
   Pro trvalé nastavení použijte `setxRODOKMEN_SKENY_REMOTE "…"` nebo uživatelskou proměnnou v systému.
3. První nahrání:
   ```powershell
   python -I -X utf8 tools/zaloha_skeny.py --inicialni
   ```
4. Kontrola:
   ```powershell
   python -I -X utf8 tools/zaloha_skeny.py --kontrola
   ```

### Denní automatika (Windows)

Vytvořte `zaloha_skeny.cmd` v kořeni projektu:

```bat
@echo off
rem Denní záloha surových skenů pracovni/
cd /d "%~dp0"
if not exist "%LOCALAPPDATA%\RodokmenZaloha" mkdir "%LOCALAPPDATA%\RodokmenZaloha"
python -I -X utf8 tools\trid_skeny.py >> "%LOCALAPPDATA%\RodokmenZaloha\zaloha.log" 2>&1
python -I -X utf8 tools\zaloha_skeny.py >> "%LOCALAPPDATA%\RodokmenZaloha\zaloha.log" 2>&1
```

A naplánujte ji (např. každý den ve 21:15):

```powershell
schtasks /Create /SC DAILY /ST 21:15 /TN "Rodokmen zaloha skenu" /TR "\"%CD%\zaloha_skeny.cmd\""
```

Chcete-li úlohu spouštět bez okna, použijte obal `wscript` s `.vbs`:

```vbs
CreateObject("Wscript.Shell").Run "cmd /c ""C:\cesta\k\projektu\zaloha_skeny.cmd""", 0, False
```

## Pravidla, která se vyplácí dodržet

- **Staré soubory nepřesouvat.** Cesty v `research_log.md` jsou citace dokladů; po přesunu přestanou platit.
  Třídí se jen nové soubory a seznam zamčených souborů vede `pracovni/.trideni_zamez.json`.
- **Dávkovat pod limity hostingu.** Běžně 450 MB na dávku, maximálně 2 GB na jeden push.
- **Hlídat kvótu.** GitLab Free má 10 GiB na projekt; při překročení prahu (výchozí 8 GiB) založte nový
  rep a starý nechte jako archiv.
- **Soubory přes 100 MB** hosting často odmítne; skript je přeskočí a vypíše.
- **Nikdy nevkládejte skutečná rodinná data do veřejného repa.**

## Obnova

Když se lokální skeny ztratí:

```bash
git clone <adresa-zalohoveho-repa> skeny
```

a obsah zkopírujte zpět do `pracovni/`.
