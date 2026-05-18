@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist "package.json" (
    echo ERROR: No se encuentra package.json en "%CD%"
    pause
    exit /b 1
)
set "REACT_APP_BACKEND_URL=http://127.0.0.1:8000"
set "BROWSER=none"
echo Génesis UI - cwd: %CD%
echo REACT_APP_BACKEND_URL=%REACT_APP_BACKEND_URL%
call npm start
endlocal
