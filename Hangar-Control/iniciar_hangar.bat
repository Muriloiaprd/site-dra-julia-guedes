@echo off
rem Liga o Hangar Control (se ja estiver ligado, nao faz nada) e abre no navegador.
set "DIR=%~dp0"
cd /d "%DIR%"
start "" "%DIR%.venv\Scripts\pythonw.exe" "%DIR%servir.py"
timeout /t 3 /nobreak >nul
start "" "http://127.0.0.1:5055/central/"
