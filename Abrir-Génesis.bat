@echo off
setlocal EnableExtensions
chcp 65001 >nul

rem Raíz = carpeta donde está este .bat (funciona aunque muevas el repo)
set "GENESIS_ROOT=%~dp0"
if "%GENESIS_ROOT:~-1%"=="\" set "GENESIS_ROOT=%GENESIS_ROOT:~0,-1%"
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

echo [1/5] Puerto 8000: comprobación previa...
powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPTS%\Preflight-Port8000.ps1"
if errorlevel 1 (
    echo.
    echo El puerto 8000 sigue ocupado por un proceso que no es uvicorn server:app de Génesis.
    echo Libera el puerto y vuelve a lanzar este archivo.
    pause
    exit /b 1
)

echo [2/5] ComfyUI local ^(:8188^) — arrancar o detectar activo...
powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPTS%\Start-ComfyUI.ps1"
if errorlevel 1 (
    echo.
    echo ComfyUI no arrancó. Génesis seguirá sin referencias visuales reales.
    echo Revisa D:\ComfyUI_Portable\run_nvidia_gpu.bat o la ventana ComfyUI.
)

echo [3/5] Iniciando backend en nueva ventana ^(cwd = backend^)...
start "Genesis API :8000" cmd /k call "%BACK%\Start-Genesis-API.cmd"

echo [4/5] Verificando OpenAPI ^(/api/generate/flux-image^)...
powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPTS%\Wait-FluxOpenApi.ps1" -RepoRoot "%GENESIS_ROOT%"
if errorlevel 1 (
    echo.
    echo Backend incorrecto arrancado: falta /api/generate/flux-image
    echo Comprueba que en :8000 no quede otro Python viejo.
    pause
    exit /b 1
)

echo [5/5] Frontend ^(cwd = frontend^) + navegador...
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
echo Listo. API http://127.0.0.1:8000  UI http://localhost:3000  ComfyUI http://127.0.0.1:8188
echo Acceso directo del escritorio: destino = "%GENESIS_ROOT%\Abrir-Génesis.bat"
echo.
echo Abriendo resumen de servicios (lee ComfyUI OK/OFF antes de cerrar)...
powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPTS%\Show-GenesisServicesStatus.ps1"
endlocal
exit /b 0
