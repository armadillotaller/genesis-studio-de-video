# Muestra estado resumido de Backend, Frontend y ComfyUI tras el arranque del launcher.
param(
    [string]$BackendUrl = "http://127.0.0.1:8000",
    [string]$FrontendUrl = "http://127.0.0.1:3000",
    [string]$ComfyUrl = "http://127.0.0.1:8188"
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

Write-Host ""
Write-Host "============================================"
Write-Host "  Estado de servicios Génesis"
Write-Host "============================================"
Write-Host ("  Backend   :8000  -> {0}   {1}" -f $(if ($backendOk) { "OK" } else { "OFF" }), $BackendUrl)
Write-Host ("  Frontend  :3000  -> {0}   {1}" -f $(if ($frontendOk) { "OK" } else { "OFF / arrancando" }), $FrontendUrl)
Write-Host ("  ComfyUI   :8188  -> {0}   {1}" -f $(if ($comfyOk) { "OK" } else { "OFF" }), $ComfyUrl)
Write-Host "============================================"
Write-Host ""

if ($comfyOk) {
    Write-Host "ComfyUI activo. Busca la ventana: ComfyUI · Genesis"
    Write-Host "Referencias visuales y Privado local usan ese motor."
}
else {
    Write-Host "ATENCION: ComfyUI NO responde en $ComfyUrl"
    Write-Host "- Referencias visuales y Privado local NO funcionaran."
    Write-Host "- Abre de nuevo Abrir-Genesis.bat o la ventana ComfyUI · Genesis."
    Write-Host "- Si acaba de arrancar, espera 1-2 minutos y recarga Génesis."
}
Write-Host ""
Write-Host "Pulsa una tecla para cerrar esta ventana del launcher..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

if ($backendOk) { exit 0 }
exit 1
