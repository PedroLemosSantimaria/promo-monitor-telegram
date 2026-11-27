@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Rode primeiro o iniciar.bat para instalar.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" run.py
echo.
echo O app foi fechado. Se apareceu algum erro acima, copie e envie.
pause
