@echo off
setlocal EnableExtensions
rem cwd SIEMPRE = carpeta frontend del repo (ruta absoluta; edita si mueves el proyecto).
cd /d "D:\ARMADILLO VIDEO STUDIO\genesis-studio-de-video\frontend"
if not exist "package.json" (
    echo ERROR: No se encuentra package.json en "%CD%"
    pause
    exit /b 1
)
echo Génesis UI - cwd: %CD%
call npm start
endlocal
