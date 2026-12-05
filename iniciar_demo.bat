@echo off
rem SART - arranque de la demo E5 con datos reales.
rem Doble clic en este archivo. Deja abiertas tres ventanas: "SART API", "SART Web" y "SART Corrida".
rem La demo corre sobre la copia sart_ensayo, recreada desde sart_real en cada arranque: bajar umbrales y
rem emitir alertas en vivo no toca la base real. El correo llega a Mailpit (http://localhost:8025).
rem NO correr "sart.demo preparar" ni "catalogo cargar --prueba": el .env apunta a sart_real.

cd /d "%~dp0"
title SART - arranque

echo [1/6] Cerrando las ventanas de una demo anterior (si quedaron abiertas)...
taskkill /FI "WINDOWTITLE eq SART API*" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq SART Web*" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq SART Corrida*" /T /F >nul 2>&1
rem npm le cambia el titulo a la ventana de la web: tambien se cierra lo que escucha en los puertos 8000 y 5173
for /f "tokens=5" %%p in ('netstat -ano ^| findstr /C:":8000 " /C:":5173 " ^| findstr "LISTENING ESCUCHANDO"') do taskkill /PID %%p /T /F >nul 2>&1

echo [2/6] Levantando la base de datos y Mailpit...
docker compose up -d db correo-prueba
if errorlevel 1 (
  echo.
  echo No se pudo levantar Docker. Abre Docker Desktop, espera que diga "running" y vuelve a intentar.
  pause
  exit /b 1
)

echo [3/6] Esperando que PostgreSQL responda...
set intentos=0
:esperar
docker compose exec -T db pg_isready >nul 2>&1
if not errorlevel 1 goto lista
set /a intentos+=1
if %intentos% geq 30 (
  echo La base no respondio en 60 s. Revisa Docker Desktop.
  pause
  exit /b 1
)
timeout /t 2 /nobreak >nul
goto esperar
:lista
echo     Base lista.

echo.
echo [4/6] Datos del dia: conviene descargarlos el mismo dia de la demo (necesita internet, unos 3 minutos).
set descargar=
rem Con un argumento (S o N) no pregunta: iniciar_demo.bat N
if /i "%~1"=="S" set descargar=--descargar
if /i "%~1"=="S" goto preparar
if /i "%~1"=="N" goto preparar
choice /C SN /M "Descargar los datos de hoy"
if errorlevel 2 goto preparar
set descargar=--descargar
:preparar
echo [5/6] Preparando la copia de ensayo...
set "archivo_fecha=%TEMP%\sart_fecha_demo.txt"
if exist "%archivo_fecha%" del "%archivo_fecha%"
pushd backend
.venv\Scripts\python ..\herramientas\preparar_demo.py %descargar% --guardar-fecha "%archivo_fecha%"
if errorlevel 1 (
  popd
  echo.
  echo No se pudo preparar la copia de ensayo. Revisa el mensaje de arriba.
  pause
  exit /b 1
)
rem La API y la corrida usan la copia: DATABASE_URL del .env con sart_ensayo en vez de sart_real
for /f "usebackq delims=" %%u in (`.venv\Scripts\python -c "from sart.configuracion import obtener_configuracion as o; print(o().database_url.removesuffix('sart_real') + 'sart_ensayo')"`) do set "DATABASE_URL=%%u"
popd
set "SART_FECHA_DEMO="
set /p SART_FECHA_DEMO=<"%archivo_fecha%"
if defined SART_FECHA_DEMO echo     Dia simulado para la web y la corrida: %SART_FECHA_DEMO% (lo avisa /salud).

echo [6/6] Abriendo la API (puerto 8000), la web (puerto 5173) y la ventana de la corrida...
start "SART API" /d "%~dp0backend" cmd /k .venv\Scripts\python -m uvicorn sart.api.app:app --port 8000
start "SART Web" /d "%~dp0web" cmd /k npm run dev
start "SART Corrida" /d "%~dp0backend" cmd /k "doskey corrida=.venv\Scripts\python -m sart.tareas semanal $* & echo Corrida del lunes sobre la copia de ensayo. En la demo, escribe: corrida"

timeout /t 8 /nobreak >nul
start "" http://127.0.0.1:8000/salud
start "" http://localhost:8025
start "" http://localhost:5173

echo.
echo Listo. Revisa que /salud diga "estado":"ok".
echo Flujo: el administrador baja el umbral del centro por debajo del valor "con margen" que muestra la web,
echo en la ventana "SART Corrida" se escribe: corrida   y el correo llega a Mailpit.
echo Si la web abrio en otro puerto (5174...), cierra la otra copia y vuelve a abrir este archivo.
if "%~1"=="" pause
