@echo off
setlocal
set "MODEL=D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-Q5_K_P.gguf"
set "MMPROJ=D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\mmproj-Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-f16.gguf"
if not exist "%MODEL%" (
  echo No se encuentra el GGUF principal:
  echo   %MODEL%
  pause
  exit /b 1
)
if not exist "%MMPROJ%" (
  echo No se encuentra el mmproj:
  echo   %MMPROJ%
  pause
  exit /b 1
)
where llama-server >nul 2>&1
if errorlevel 1 (
  echo llama-server no esta en el PATH. Compila llama.cpp y anade build\bin al PATH.
  pause
  exit /b 1
)
echo Iniciando llama-server en http://127.0.0.1:8080 ^(Ctrl+C para salir^)
echo backend/.env: NARRATIVE_PROMPT_ENGINE_MODE=llama_server
echo.
llama-server -m "%MODEL%" --mmproj "%MMPROJ%" --host 127.0.0.1 --port 8080 --ctx-size 8192
pause
