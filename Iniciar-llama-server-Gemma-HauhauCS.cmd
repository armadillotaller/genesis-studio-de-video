@echo off
setlocal EnableExtensions
rem Director (llama_server) — puerto 8080. Opcional: set LLAMA_SERVER_EXE=ruta\llama-server.exe
set "MODEL=D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-Q5_K_P.gguf"
set "MMPROJ=D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\mmproj-Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-f16.gguf"

if not exist "%MODEL%" (
  echo [ERROR] GGUF principal no encontrado:
  echo   %MODEL%
  pause
  exit /b 1
)
if not exist "%MMPROJ%" (
  echo [ERROR] mmproj no encontrado:
  echo   %MMPROJ%
  pause
  exit /b 1
)

set "LLAMA_EXE="
if defined LLAMA_SERVER_EXE if exist "%LLAMA_SERVER_EXE%" set "LLAMA_EXE=%LLAMA_SERVER_EXE%"
if not defined LLAMA_EXE (
  for %%P in (
    "D:\AI_TOOLS\llama.cpp\llama-server.exe"
    "D:\AI_TOOLS\llama.cpp\b9354-win-vulkan-x64\llama-server.exe"
    "D:\ARMADILLO VIDEO STUDIO\tools\llama.cpp\llama-server.exe"
    "D:\ARMADILLO VIDEO STUDIO\genesis-studio-de-video\tools\llama.cpp\llama-server.exe"
    "C:\Users\info\AppData\Local\Microsoft\WinGet\Packages\ggml.llamacpp_Microsoft.Winget.Source_8wekyb3d8bbwe\llama-server.exe"
    "D:\llama.cpp\build\bin\Release\llama-server.exe"
    "D:\llama.cpp\build\bin\llama-server.exe"
    "C:\llama.cpp\build\bin\Release\llama-server.exe"
  ) do if exist %%P set "LLAMA_EXE=%%~fP" & goto :found
)
where llama-server >nul 2>&1
if not errorlevel 1 if not defined LLAMA_EXE set "LLAMA_EXE=llama-server"

:found
if not defined LLAMA_EXE (
  echo [ERROR] llama-server.exe no encontrado en este equipo.
  echo.
  echo Instala/compila llama.cpp y define una de estas opciones:
  echo   1^) Anadir build\bin\Release al PATH
  echo   2^) set LLAMA_SERVER_EXE=D:\ruta\llama-server.exe
  echo   3^) Copiar llama-server.exe junto a este .cmd
  echo.
  echo Comando cuando exista el binario:
  echo   llama-server -m "%MODEL%" --mmproj "%MMPROJ%" --host 127.0.0.1 --port 8080 --ctx-size 8192
  echo.
  echo Alternativa sin llama-server: en backend/.env usar NARRATIVE_PROMPT_ENGINE_MODE=ollama
  echo   y tener Ollama en http://127.0.0.1:11434 ^(ollama serve^).
  pause
  exit /b 1
)

echo Iniciando llama-server en http://127.0.0.1:8080
echo Binario: %LLAMA_EXE%
echo backend/.env: NARRATIVE_PROMPT_ENGINE_MODE=llama_server
echo.
"%LLAMA_EXE%" -m "%MODEL%" --mmproj "%MMPROJ%" --host 127.0.0.1 --port 8080 --ctx-size 8192
pause
