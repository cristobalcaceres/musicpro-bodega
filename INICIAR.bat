@echo off
title Iniciar Bodega Music Pro
echo Tus IP (dale la IPv4 a tu companero):
ipconfig | findstr /i "IPv4"
echo.
echo  1) Dos computadores (cada uno en el suyo)
echo  2) Mismo computador (plan B: MP Shop en 8000, Bodega en 8001)
:preguntar_modo
set MODO=
set /p MODO=Elige 1 o 2: 
if "%MODO%"=="2" goto mismo
if not "%MODO%"=="1" goto preguntar_modo
set PUERTO=8000
set PUERTO_REACT=5173
:preguntar_ip
set IPC=
set /p IPC=IP del computador de tu companero (MP Shop): 
if "%IPC%"=="" goto preguntar_ip
set SUCURSAL_URL=http://%IPC%:8000
goto seguir

:mismo
set PUERTO=8001
set PUERTO_REACT=5174
set SUCURSAL_URL=http://127.0.0.1:8000

:seguir
if exist "%~dp0backend\config_bd.bat" call "%~dp0backend\config_bd.bat"
set VITE_API_URL=http://127.0.0.1:%PUERTO%/api/v0
echo.
echo Backend Bodega : http://127.0.0.1:%PUERTO%
echo MP Shop        : %SUCURSAL_URL%
echo Frontend React : http://localhost:%PUERTO_REACT%
start "Bodega - backend Django" /d "%~dp0backend" cmd /k "call venv\Scripts\activate.bat && python manage.py runserver 0.0.0.0:%PUERTO%"
start "Bodega - frontend React" /d "%~dp0frontend" cmd /k "npm run dev -- --port %PUERTO_REACT% --strictPort"
timeout /t 6 /nobreak >nul
start "" http://localhost:%PUERTO_REACT%
echo.
echo Listo. Para detener: cierra las dos ventanas negras.
echo Usuario: operador / Operador123!
pause
