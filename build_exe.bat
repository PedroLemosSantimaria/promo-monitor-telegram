@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
title Gerando PromoMonitor.exe

rem ---- escolhe o Python: prefere versoes estaveis (3.13/3.12), senao a padrao ----
set "PY="
for %%V in (3.13 3.12 3.14 3.11) do (
    if not defined PY py -%%V -c "import sys" >nul 2>&1 && set "PY=py -%%V"
)
if not defined PY py -3 -c "import sys" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys" >nul 2>&1 && set "PY=python"
if not defined PY (
    echo [ERRO] Python nao encontrado. Instale em https://www.python.org/downloads/
    goto :falhou
)
echo Usando:
%PY% --version

rem ---- ambiente de build sempre limpo (evita restos de tentativas anteriores) ----
if exist .venv-build rmdir /s /q .venv-build
%PY% -m venv .venv-build || goto :falhou
set "BPY=.venv-build\Scripts\python.exe"

"%BPY%" -m pip install --upgrade pip || goto :falhou
"%BPY%" -m pip install --only-binary=Pillow -r requirements.txt "pyinstaller>=6.22" || goto :falhou
"%BPY%" build.py || goto :falhou

echo.
echo ===========================================
echo  Pronto! Arquivo gerado: %cd%\dist\PromoMonitor.exe
echo ===========================================
explorer dist
pause
exit /b 0

:falhou
echo.
echo [ERRO] A geracao do .exe falhou. Veja a mensagem acima.
pause
exit /b 1
