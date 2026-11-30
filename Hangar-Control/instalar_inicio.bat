@echo off
rem Cria o atalho que liga o Hangar Control ao entrar no Windows.
rem Rode com dois cliques (pelo Explorer), nao de dentro do app Claude.
set "DIR=%~dp0"
set "DIR=%DIR:~0,-1%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup')+'\Hangar Control.lnk');$s.TargetPath='%DIR%\.venv\Scripts\pythonw.exe';$s.Arguments='servir.py';$s.WorkingDirectory='%DIR%';$s.IconLocation='%DIR%\hangar\static\icons\hangar.ico';$s.Description='Liga o Hangar Control (central dos projetos)';$s.Save()"
start "" "%DIR%\.venv\Scripts\pythonw.exe" "%DIR%\servir.py"
