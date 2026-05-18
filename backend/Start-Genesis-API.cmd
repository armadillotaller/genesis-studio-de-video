@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist "server.py" (
    echo ERROR: No se encuentra server.py en "%CD%"
    pause
    exit /b 1
)
set "MONGO_URL="
echo Génesis API - cwd: %CD%
python -m uvicorn server:app --reload --host 127.0.0.1 --port 8000
endlocal
