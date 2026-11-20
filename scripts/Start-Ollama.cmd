@echo off
setlocal
rem Ollama para Génesis. La 5060 Ti (16 GB) calcula; la Quadro se queda con la pantalla.
rem Lo que no cabe en la 16 GB pasa a los 96 GB de RAM. Un solo modelo, y se suelta al minuto
rem para que ComfyUI recupere la tarjeta de 16 GB. Las imagenes van siempre en esa tarjeta.

set "CUDA_DEVICE_ORDER=PCI_BUS_ID"
set "CUDA_VISIBLE_DEVICES=1"
set "OLLAMA_MODELS=D:\AI_MODELS\ollama"
set "OLLAMA_HOST=127.0.0.1:11434"
set "OLLAMA_MAX_LOADED_MODELS=1"
set "OLLAMA_NUM_PARALLEL=1"
set "OLLAMA_KEEP_ALIVE=1m"
set "OLLAMA_FLASH_ATTENTION=1"
set "OLLAMA_KV_CACHE_TYPE=q8_0"
set "OLLAMA_CONTEXT_LENGTH=16384"
set "OLLAMA_GPU_OVERHEAD=1073741824"

powershell -NoProfile -Command "try { (Invoke-WebRequest -Uri 'http://127.0.0.1:11434/api/tags' -UseBasicParsing -TimeoutSec 3).StatusCode; exit 0 } catch { exit 1 }" >nul 2>&1
if %errorlevel%==0 (
    echo Ollama ya activo en http://127.0.0.1:11434
    exit /b 0
)

set "APP=%LOCALAPPDATA%\Programs\Ollama\ollama app.exe"
if not exist "%APP%" (
    echo ERROR: No se encuentra %APP%
    exit /b 1
)

start "Ollama" /D "%LOCALAPPDATA%\Programs\Ollama" "%APP%"
echo Ollama arrancando en http://127.0.0.1:11434
exit /b 0
