@echo off
rem Sobe o Commit Jr. Scraper (janela minimizada) e abre no navegador.
rem Pra desligar, feche a janela "Commit Jr. Scraper" na barra de tarefas.
cd /d "%~dp0"
set DISABLE_TELEMETRY=1
start "Commit Jr. Scraper" /min mazyos-scraper.exe -web -addr :8080 -c 4 -data-folder webdata
timeout /t 3 /nobreak >nul
start "" http://localhost:8080
