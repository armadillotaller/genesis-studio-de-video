@echo off
setlocal EnableExtensions
chcp 65001 >nul

rem Raíz fija del repo (edita si cambias de carpeta o unidad)
set "GENESIS_ROOT=D:\ARMADILLO VIDEO STUDIO\genesis-studio-de-video"
set "BACK=%GENESIS_ROOT%\backend"
set "FRONT=%GENESIS_ROOT%\frontend"
set "SCRIPTS=%GENESIS_ROOT%\scripts"

echo.
echo ============================================
echo   Génesis - Lanzador oficial
echo   Repo: %GENESIS_ROOT%
echo ============================================
echo.

if not exist "%BACK%\Start-Genesis-API.cmd" (
    echo ERROR: Falta "%BACK%\Start-Genesis-API.cmd"
    pause
    exit /b 1
)
if not exist "%FRONT%\Start-Genesis-UI.cmd" (
    echo ERROR: Falta "%FRONT%\Start-Genesis-UI.cmd"
    pause
    exit /b 1
)
if not exist "%SCRIPTS%\Preflight-Port8000.ps1" (
    echo ERROR: Falta "%SCRIPTS%\Preflight-Port8000.ps1"
    pause
    exit /b 1
)
if not exist "%SCRIPTS%\Wait-FluxOpenApi.ps1" (
    echo ERROR: Falta "%SCRIPTS%\Wait-FluxOpenApi.ps1"
    pause
    exit /b 1
)

echo [1/4] Puerto 8000: comprobación previa...
powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPTS%\Preflight-Port8000.ps1"
if errorlevel 1 (
    echo.
    echo El puerto 8000 sigue ocupado por un proceso que no es uvicorn server:app de Génesis.
    echo Libera el puerto y vuelve a lanzar este archivo.
    pause
    exit /b 1
)

echo [2/4] Iniciando backend en nueva ventana ^(cwd = backend^)...
start "Genesis API :8000" cmd /k call "%BACK%\Start-Genesis-API.cmd"

echo [3/4] Verificando OpenAPI ^(/api/generate/flux-image^)...
powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPTS%\Wait-FluxOpenApi.ps1" -RepoRoot "%GENESIS_ROOT%"
if errorlevel 1 (
    echo.
    echo Backend incorrecto arrancado: falta /api/generate/flux-image
    echo Comprueba que esta ventana apunte al repo actual y que en :8000 no quede otro Python viejo.
    pause
    exit /b 1
)

echo [4/4] Frontend ^(cwd = frontend^) + navegador...
if not exist "%FRONT%\node_modules\" (
    echo Instalando dependencias del frontend...
    pushd "%FRONT%"
    call npm install
    if errorlevel 1 (
        echo npm install falló.
        popd
        pause
        exit /b 1
    )
    popd
)

start "Genesis UI :3000" cmd /k call "%FRONT%\Start-Genesis-UI.cmd"

timeout /t 20 /nobreak >nul
start "" "http://localhost:3000"

echo.
echo Listo. API en http://127.0.0.1:8000  UI en http://localhost:3000
echo Acceso directo del escritorio: destino = "%GENESIS_ROOT%\Abrir-Génesis.bat" ^(o "%~f0" si el .bat sigue en el repo^)
timeout /t 6 /nobreak >nul
endlocal
exit /b 0
