@echo off
title Instalando Bodega Music Pro
echo Base de datos:
echo   Enter = MySQL de WampServer (WampServer debe estar abierto, icono verde)
echo   2     = SQLite (solo si no hay MySQL)
set BD=
set /p BD=Opcion [Enter]: 
set CONF=%~dp0backend\config_bd.bat
if "%BD%"=="2" goto sqlite

set DB_ENGINE=mysql
set DB_HOST=127.0.0.1
set DB_PORT=3306
set DB_USER=root
set DB_PASSWORD=
set DB_NAME=bodega_musicpro
set /p DB_USER=Usuario MySQL [root]: 
set /p DB_PASSWORD=Clave MySQL (Enter si no tiene): 
set /p DB_PORT=Puerto MySQL [3306]: 
> "%CONF%" echo set DB_ENGINE=mysql
>>"%CONF%" echo set DB_HOST=%DB_HOST%
>>"%CONF%" echo set DB_PORT=%DB_PORT%
>>"%CONF%" echo set DB_USER=%DB_USER%
>>"%CONF%" echo set DB_PASSWORD=%DB_PASSWORD%
>>"%CONF%" echo set DB_NAME=%DB_NAME%
goto instalar

:sqlite
set DB_ENGINE=sqlite
> "%CONF%" echo set DB_ENGINE=sqlite

:instalar
echo === 1/3 Backend: entorno virtual y dependencias ===
cd /d "%~dp0backend"
if not exist venv python -m venv venv || goto error
call venv\Scripts\activate.bat || goto error
python -m pip install -r requirements.txt || goto error

echo === 2/3 Base de datos y datos de prueba ===
if "%DB_ENGINE%"=="mysql" python scripts\crear_bd_mysql.py || goto error
python manage.py migrate || goto error
python manage.py poblar_datos || goto error

echo === 3/3 Frontend React: npm install ===
cd /d "%~dp0frontend"
call npm install || goto error

echo ok> "%~dp0backend\instalado.ok"
if "%1"=="auto" exit /b 0
echo.
echo ===============================================
echo  INSTALACION LISTA. Ahora ejecuta INICIAR.bat o EMPEZAR.bat
echo ===============================================
pause
exit /b 0

:error
echo.
echo *** ERROR: revisa el mensaje de arriba (sacale foto) ***
pause
exit /b 1
