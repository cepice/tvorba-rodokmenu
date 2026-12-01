param(
    [string]$ProjectPath = "",
    [switch]$NoLaunch
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.UTF8Encoding]::new()
$OutputEncoding = [Text.UTF8Encoding]::new()

$repo = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$skill = Join-Path $repo "skills\rodokmen"
$novy = Join-Path $skill "tools\novy_projekt.py"
$promptTemplate = Join-Path $repo "starter\START_PROMPT.md"

function Write-Title($text) {
    Write-Host ""
    Write-Host "============================================================" -ForegroundColor DarkYellow
    Write-Host "  $text" -ForegroundColor Yellow
    Write-Host "============================================================" -ForegroundColor DarkYellow
    Write-Host ""
}

function Find-Python {
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $cmd = Get-Command py -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    throw "Python 3 nebyl nalezen. Nainstaluj ho z python.org a spusť tento soubor znovu."
}

function Find-OpenCode {
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA "Programs\OpenCode Rune\opencode-cli.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\ai.opencode.desktop\resources\opencode-cli.exe"),
        (Get-Command opencode-cli -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -ErrorAction SilentlyContinue),
        (Get-Command opencode -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -ErrorAction SilentlyContinue)
    )
    foreach ($c in $candidates) {
        if ($c -and (Test-Path -LiteralPath $c)) { return $c }
    }
    return $null
}

Write-Title "TVORBA RODOKMENU – průvodce začátkem"

if (-not (Test-Path -LiteralPath $novy)) {
    throw "Chybí skill: $novy. Spusť tento soubor z rozbaleného repozitáře Tvorba Rodokmenu."
}

if (-not $ProjectPath) {
    $default = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "Rodokmen"
    Write-Host "Kam založit projekt?" -ForegroundColor Cyan
    Write-Host "  Enter = $default"
    $ProjectPath = Read-Host "Složka projektu"
    if ([string]::IsNullOrWhiteSpace($ProjectPath)) { $ProjectPath = $default }
}

$ProjectPath = [Environment]::ExpandEnvironmentVariables($ProjectPath.Trim().Trim('"'))
$ProjectPath = [IO.Path]::GetFullPath($ProjectPath)

$python = Find-Python

if (Test-Path -LiteralPath (Join-Path $ProjectPath "data\STAV.md")) {
    Write-Host "Používám existující projekt: $ProjectPath" -ForegroundColor Green
} else {
    Write-Host "Zakládám nový projekt: $ProjectPath" -ForegroundColor Green
    New-Item -ItemType Directory -Force -Path $ProjectPath | Out-Null
    & $python -I -X utf8 $novy $ProjectPath --hlidac
    if ($LASTEXITCODE -ne 0) { throw "Projekt se nepodařilo založit." }
}

$docs = Join-Path $ProjectPath "dokumenty"
$texts = Join-Path $docs "texty"
$fotky = Join-Path $docs "fotky"
$pdf = Join-Path $docs "pdf"
$jine = Join-Path $docs "jine"
$pracovni = Join-Path $ProjectPath "pracovni"
foreach ($d in @($docs, $texts, $fotky, $pdf, $jine, $pracovni)) {
    New-Item -ItemType Directory -Force -Path $d | Out-Null
}

$guidePath = Join-Path $docs "00_JAK_Nahrat.txt"
if (-not (Test-Path -LiteralPath $guidePath)) {
    $guide = @'
TVORBA RODOKMENU – CO SEM NAHRÁT

Do této složky můžeš vložit cokoli, co pomůže poznat rodinu:

- fotografie: rodinné fotky, náhrobky, partie, dokumenty vyfocené mobilem
- PDF: rodné, oddací a úmrtní listy, výpisy, kroniky, sčítání
- Word: dokumenty .docx, .doc, .rtf, .odt
- text: .txt, .md – vlastní vzpomínky, seznamy jmen, poznámky
- stromy: .ged, .gedcom, .ftb – export z MyHeritage nebo jiného programu
- ostatní: skeny, tabulky, e-maily, poznámky

Můžeš použít i podsložky texty/, fotky/, pdf/ a jine/.
Názvy souborů mohou zůstat jakékoli. Když víš, co soubor obsahuje, pojmenuj ho výstižně.

Co je GEDCOM?
Soubor .ged je standardní „soubor vztahů“ – obsahuje osoby, rodiče, děti a sňatky.
Není to náhrada matriky, ale dobrý start a kontrola vztahů.

Co bude následovat?
1. Program přečte všechny soubory.
2. Sestaví první rodinný strom a zapíše, co je doložené a co jen rodinná vzpomínka.
3. Vytvoří pracovni/vstupni_strom.ged a ukáže ti přehled osob a vztahů.
4. Zeptá se, jestli strom sedí.
5. Teprve po tvém schválení začne hledat v matrikách.
'@
    Set-Content -LiteralPath $guidePath -Value $guide -Encoding utf8
}

$promptPath = Join-Path $pracovni "start_prompt.md"
if (Test-Path -LiteralPath $promptTemplate) {
    Copy-Item -LiteralPath $promptTemplate -Destination $promptPath -Force
} else {
    Set-Content -LiteralPath $promptPath -Value "Načti skill rodokmen, přečti dokumenty ve složce dokumenty, sestav první strom, ulož pracovni/vstupni_strom.ged a čekej na schválení." -Encoding utf8
}

if ($NoLaunch) {
    Write-Host "Připraveno bez spuštění OpenCode." -ForegroundColor Green
    Write-Host "Projekt: $ProjectPath"
    Write-Host "Dokumenty: $docs"
    Write-Host "Prompt: $promptPath"
    exit 0
}

Write-Host "Co můžeš nahrát:" -ForegroundColor Cyan
Write-Host "  • fotky – rodina, náhrobky, parte, vyfocené listiny"
Write-Host "  • PDF a Word – rodné, oddací, úmrtní listy, kroniky"
Write-Host "  • text – vlastní vzpomínky a seznamy jmen"
Write-Host "  • GEDCOM/FTB – export z MyHeritage nebo jiného programu"
Write-Host ""
Write-Host "Otevírám složku dokumenty:" -ForegroundColor Green
Write-Host "  $docs"
Start-Process explorer.exe -ArgumentList $docs

Write-Host ""
$write = Read-Host "Chceš sepsat vzpomínky přímo teď do poznámkového bloku? (A/N)"
if ($write -match '^[Aa]') {
    $mem = Join-Path $texts "vzpominky.txt"
    if (-not (Test-Path -LiteralPath $mem)) {
        $template = @'
VZPOMÍNKY NA RODINU

Napiš, co víš. Nemusí to být hezké věty. Stačí body.

Výchozí osoba:

Rodiče:

Prarodiče:

Pradědečci a prababičky:

Místa a domy:

Povolání:

Rodinné historky:

Co si chceš ověřit v matrikách:
'@
        Set-Content -LiteralPath $mem -Value $template -Encoding utf8
    }
    Start-Process notepad.exe -ArgumentList $mem -Wait
}

Write-Host ""
Read-Host "Až budou soubory ve složce dokumenty, stiskni Enter"

$files = @(Get-ChildItem -LiteralPath $docs -Recurse -File | Where-Object { $_.Name -ne "00_JAK_Nahrat.txt" })
if ($files.Count -eq 0) {
    Write-Host "Zatím tam nejsou žádné soubory." -ForegroundColor Yellow
    $pokracovat = Read-Host "Pokračovat i tak? (A/N)"
    if ($pokracovat -notmatch '^[Aa]') { exit 0 }
}

$cli = Find-OpenCode
if (-not $cli) {
    Write-Host ""
    Write-Host "OpenCode CLI nebyl nalezen." -ForegroundColor Yellow
    Write-Host "Otevři složku projektu v aplikaci OpenCode ručně:" -ForegroundColor Cyan
    Write-Host "  $ProjectPath"
    Write-Host "A napiš: Načti skill rodokmen a začni podle pracovni/start_prompt.md"
    Start-Process explorer.exe -ArgumentList $ProjectPath
    Read-Host "Stiskni Enter pro zavření"
    exit 0
}

Write-Host ""
Write-Host "Spouštím OpenCode v projektu..." -ForegroundColor Green
$prompt = Get-Content -LiteralPath $promptPath -Raw -Encoding utf8
Push-Location $ProjectPath
try {
    & $cli mini --prompt $prompt
} finally {
    Pop-Location
}
