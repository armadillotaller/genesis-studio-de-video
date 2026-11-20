# Muestra estado resumido de Backend, Frontend, ComfyUI y Ollama tras el arranque del launcher.
param(
    [string]$BackendUrl = "http://127.0.0.1:8000",
    [string]$FrontendUrl = "http://127.0.0.1:3000",
    [string]$ComfyUrl = "http://127.0.0.1:8188",
    [string]$OllamaUrl = "http://127.0.0.1:11434"
)

$ErrorActionPreference = "SilentlyContinue"

function Test-HttpOk {
    param([string]$Url, [int]$TimeoutSec = 3)
    try {
        $r = Invoke-WebRequest -Uri $Url -TimeoutSec $TimeoutSec -UseBasicParsing
        return ($r.StatusCode -ge 200 -and $r.StatusCode -lt 400)
    }
    catch {
        return $false
    }
}

$backendOk = Test-HttpOk -Url "$BackendUrl/docs"
$frontendOk = Test-HttpOk -Url $FrontendUrl
$comfyOk = Test-HttpOk -Url "$ComfyUrl/system_stats"
$ollamaOk = Test-HttpOk -Url "$OllamaUrl/api/tags"

Write-Host ""
Write-Host "============================================"
Write-Host "  Estado de servicios Génesis"
Write-Host "============================================"
Write-Host ("  Backend   :8000  -> {0}   {1}" -f $(if ($backendOk) { "OK" } else { "OFF" }), $BackendUrl)
Write-Host ("  Frontend  :3000  -> {0}   {1}" -f $(if ($frontendOk) { "OK" } else { "OFF / arrancando" }), $FrontendUrl)
Write-Host ("  ComfyUI   :8188  -> {0}   {1}" -f $(if ($comfyOk) { "OK" } else { "OFF" }), $ComfyUrl)
Write-Host ("  Ollama    :11434 -> {0}   {1}" -f $(if ($ollamaOk) { "OK" } else { "OFF" }), $OllamaUrl)
Write-Host "============================================"
Write-Host ""

if ($comfyOk) {
    Write-Host "ComfyUI activo. Busca la ventana: ComfyUI · Génesis"
    Write-Host "Referencias visuales, Escultor y Privado local usan ese motor."
}
else {
    Write-Host "ATENCIÓN: ComfyUI NO responde en $ComfyUrl"
    Write-Host "- Referencias visuales y Privado local NO funcionarán."
    Write-Host "- Abre de nuevo Abrir-Génesis.bat o la ventana ComfyUI · Génesis."
    Write-Host "- Si acaba de arrancar, espera 1-2 minutos y recarga Génesis."
}

if (-not $ollamaOk) {
    Write-Host ""
    Write-Host "Ollama apagado: asistente de prompts y Gemma Uncensored no estarán disponibles."
    Write-Host "Arranca Ollama en segundo plano o: ollama serve"
}

if (-not $frontendOk) {
    Write-Host ""
    Write-Host "Frontend aún no responde. Abre manualmente: $FrontendUrl"
    Write-Host "Ventana «Genesis UI :3000» — espera el mensaje «Compiled»."
}

if ($frontendOk -and -not $env:GENESIS_BROWSER_OPENED) {
    try {
        Start-Process $FrontendUrl | Out-Null
        $env:GENESIS_BROWSER_OPENED = "1"
    }
    catch {
        Write-Host "No se pudo abrir el navegador. Ve a $FrontendUrl"
    }
}

Write-Host ""
Write-Host "Pulsa una tecla para cerrar esta ventana del launcher..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

if ($backendOk) { exit 0 }
exit 1
