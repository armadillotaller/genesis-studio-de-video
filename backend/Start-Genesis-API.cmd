@echo off
setlocal EnableExtensions
rem cwd SIEMPRE = carpeta backend del repo (ruta absoluta; edita si mueves el proyecto).
cd /d "D:\ARMADILLO VIDEO STUDIO\genesis-studio-de-video\backend"
if not exist "server.py" (
    echo ERROR: No se encuentra server.py en "%CD%"
    pause
    exit /b 1
)
set "MONGO_URL="
echo Génesis API - cwd: %CD%
python -m uvicorn server:app --reload --host 127.0.0.1 --port 8000
endlocal
