@echo off
chcp 65001 >nul
title Tvorba Rodokmenu - synchronizace s upstreamem
rem Stahne zmeny z puvodniho repa sarsonj/rodokmen-skill, slije je s nasimi upravami,
rem po kontrole je ulozi a nahraje na origin.
rem Chces-li jen lokalni commit bez pushnuti, smaz "--push" z posledniho radku.
cd /d "%~dp0.."
if exist "%ProgramFiles%\PowerShell\7\pwsh.exe" (
  "%ProgramFiles%\PowerShell\7\pwsh.exe" -NoProfile -Command "& { python -I -X utf8 scripts/sync_upstream.py --commit --push; Read-Host 'Stiskni Enter pro zavreni' }"
) else (
  powershell.exe -NoProfile -Command "& { python -I -X utf8 scripts/sync_upstream.py --commit --push; Read-Host 'Stiskni Enter pro zavreni' }"
)
