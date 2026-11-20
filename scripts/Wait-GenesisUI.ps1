# Espera a que el dev server de React responda en :3000 antes de abrir el navegador.
param(
    [string]$FrontendUrl = "http://127.0.0.1:3000",
    [int]$MaxAttempts = 60,
    [int]$DelaySec = 2
)

$ErrorActionPreference = "SilentlyContinue"

for ($i = 1; $i -le $MaxAttempts; $i++) {
    try {
        $r = Invoke-WebRequest -Uri $FrontendUrl -TimeoutSec 4 -UseBasicParsing
        if ($r.StatusCode -ge 200 -and $r.StatusCode -lt 500) {
            Write-Host "[Génesis] Frontend listo en $FrontendUrl ($i/$MaxAttempts)"
            exit 0
        }
    }
    catch {
        # sigue esperando
    }
    Write-Host "[Génesis] Esperando frontend en $FrontendUrl ... ($i/$MaxAttempts)"
    Start-Sleep -Seconds $DelaySec
}

Write-Host "[Génesis] ADVERTENCIA: Frontend no respondió a tiempo en $FrontendUrl"
Write-Host "  Revisa la ventana «Genesis UI :3000» (errores de npm)."
Write-Host "  Cuando veas «Compiled», abre manualmente: $FrontendUrl"
exit 1
