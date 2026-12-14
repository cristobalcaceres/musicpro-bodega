@echo off
title Bodega Music Pro
if exist "%~dp0backend\instalado.ok" goto iniciar
echo Primera vez en este PC: se instalara todo (5 a 10 minutos).
call "%~dp0INSTALAR.bat" auto
if errorlevel 1 exit /b 1
:iniciar
call "%~dp0INICIAR.bat"
