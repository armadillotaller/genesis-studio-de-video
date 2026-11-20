@echo off
setlocal EnableExtensions EnableDelayedExpansion
rem Arranca ComfyUI si :8188 no responde. Sin variables PowerShell — fiable desde Abrir-Génesis.bat.

set "ROOT=D:\ComfyUI_Portable"
if defined GENESIS_COMFYUI_ROOT set "ROOT=%GENESIS_COMFYUI_ROOT%"
set "PY=%ROOT%\python_embeded\python.exe"
set "MAIN=%ROOT%\ComfyUI\main.py"
set "URL=http://127.0.0.1:8188/system_stats"

powershell -NoProfile -Command "try { (Invoke-WebRequest -Uri '%URL%' -UseBasicParsing -TimeoutSec 4).StatusCode; exit 0 } catch { exit 1 }" >nul 2>&1
if !errorlevel!==0 (
    echo ComfyUI ya activo en http://127.0.0.1:8188
    exit /b 0
)

if not exist "%PY%" (
    echo ERROR: No se encuentra %PY%
    exit /b 1
)
if not exist "%MAIN%" (
    echo ERROR: No se encuentra %MAIN%
    exit /b 1
)

set "BEST_IDX=0"
set "BEST_MB=0"
for /f "usebackq tokens=1,2 delims=," %%A in (`nvidia-smi --query-gpu=index^,memory.total --format=csv^,noheader^,nounits 2^>nul`) do (
    set /a "MB=%%B"
    if !MB! GTR !BEST_MB! (
        set /a "BEST_MB=!MB!"
        set "BEST_IDX=%%A"
    )
)
set "RAM_GB=0"
for /f %%R in ('powershell -NoProfile -Command "[int]((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB)"') do set "RAM_GB=%%R"
set "CUDA_DEVICE_ORDER=PCI_BUS_ID"
set "GENESIS_REACTOR_DISABLE_NSFW=1"
set "LAUNCH=small"
if !BEST_MB! GEQ 14000 set "LAUNCH=gpu"
if "!LAUNCH!"=="gpu" if !RAM_GB! GEQ 64 set "LAUNCH=ram"
if "!LAUNCH!"=="ram" (
    echo ComfyUI: GPU !BEST_IDX! · !BEST_MB! MB · RAM !RAM_GB! GB en cache
    start "ComfyUI · Génesis" /D "%ROOT%" "%PY%" -s "%MAIN%" --windows-standalone-build --cuda-device !BEST_IDX! --reserve-vram 0.6 --cache-ram 16
) else if "!LAUNCH!"=="gpu" (
    echo ComfyUI: GPU !BEST_IDX! · !BEST_MB! MB · tarjeta grande, sin modo 8 GB
    start "ComfyUI · Génesis" /D "%ROOT%" "%PY%" -s "%MAIN%" --windows-standalone-build --cuda-device !BEST_IDX! --reserve-vram 0.6
) else if !BEST_MB! GTR 0 (
    echo ComfyUI: GPU !BEST_IDX! · !BEST_MB! MB · modo ajustado
    start "ComfyUI · Génesis" /D "%ROOT%" "%PY%" -s "%MAIN%" --windows-standalone-build --cuda-device !BEST_IDX! --disable-dynamic-vram --lowvram --reserve-vram 0.5
) else (
    echo ComfyUI: no se leyo la grafica — modo ajustado
    start "ComfyUI · Génesis" /D "%ROOT%" "%PY%" -s "%MAIN%" --windows-standalone-build --disable-dynamic-vram --lowvram --reserve-vram 0.5
)

for /L %%i in (1,1,40) do (
    ping 127.0.0.1 -n 4 >nul
    powershell -NoProfile -Command "try { (Invoke-WebRequest -Uri '%URL%' -UseBasicParsing -TimeoutSec 4).StatusCode; exit 0 } catch { exit 1 }" >nul 2>&1
    if !errorlevel!==0 (
        echo ComfyUI OK en http://127.0.0.1:8188
        exit /b 0
    )
)

echo ComfyUI no respondio en 120s — revisa la ventana ComfyUI.
exit /b 1
