@echo off
chcp 65001 >nul
title Tvorba Rodokmenu
setlocal
set "HERE=%~dp0"
if exist "%ProgramFiles%\PowerShell\7\pwsh.exe" (
  "%ProgramFiles%\PowerShell\7\pwsh.exe" -NoProfile -ExecutionPolicy Bypass -File "%HERE%starter\start.ps1"
) else (
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%HERE%starter\start.ps1"
)
if errorlevel 1 pause
endlocal
