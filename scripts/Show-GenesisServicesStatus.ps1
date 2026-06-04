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
Write-Host "  Estado de servicios Genesis"
Write-Host "============================================"
Write-Host ("  Backend  :8000  -> {0}" -f $(if ($backendOk) { "OK" } else { "OFF" }))
Write-Host ("  Frontend :3000  -> {0}" -f $(if ($frontendOk) { "OK" } else { "OFF / arrancando" }))
Write-Host ("  ComfyUI  :8188  -> {0}" -f $(if ($comfyOk) { "OK" } else { "OFF" }))
Write-Host "============================================"
Write-Host ""

if (-not $comfyOk) {
    Write-Host "Nota: el modo Desde referencias requiere ComfyUI activo."
    Write-Host "Si acaba de arrancar, espera unos segundos y vuelve a intentarlo."
    Write-Host ""
}

if ($backendOk) { exit 0 }
exit 1
