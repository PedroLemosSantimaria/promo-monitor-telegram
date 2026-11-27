@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
title Promo Monitor

set "VPY=.venv\Scripts\python.exe"
set "VPYW=.venv\Scripts\pythonw.exe"

if exist "%VPY%" goto :deps

rem ---- procura o Python instalado ----
set "PY="
py -3 -c "import sys" >nul 2>&1 && set "PY=py -3"
if not defined PY (
    python -c "import sys; sys.exit(0 if sys.version_info>=(3,10) else 1)" >nul 2>&1 && set "PY=python"
)
if not defined PY (
    echo.
    echo [ERRO] Python nao encontrado.
    echo  1. Baixe o Python 3.12 em https://www.python.org/downloads/
    echo  2. Na instalacao MARQUE a opcao "Add python.exe to PATH"
    echo  3. Rode o iniciar.bat de novo
    echo  (Ou baixe o PromoMonitor.exe pronto na pagina de Releases do GitHub.)
    echo.
    pause
    exit /b 1
)
if exist ".venv" rmdir /s /q ".venv"
echo Criando ambiente Python...
%PY% -m venv .venv
if not exist "%VPY%" (
    echo [ERRO] Nao foi possivel criar o ambiente em "%cd%\.venv".
    pause
    exit /b 1
)

:deps
rem ---- (re)instala dependencias se o requirements.txt mudou ----
fc /b requirements.txt ".venv\requirements.installed" >nul 2>&1
if not errorlevel 1 goto :abrir
echo Instalando dependencias (pode levar 1-2 minutos)...
"%VPY%" -m pip install --upgrade pip
"%VPY%" -m pip install --only-binary=Pillow -r requirements.txt
if errorlevel 1 (
    echo [ERRO] Falha ao instalar as dependencias. Veja a mensagem acima.
    pause
    exit /b 1
)
copy /y requirements.txt ".venv\requirements.installed" >nul

:abrir
if not exist "%VPYW%" set "VPYW=%VPY%"
start "" "%VPYW%" run.py
exit /b 0
