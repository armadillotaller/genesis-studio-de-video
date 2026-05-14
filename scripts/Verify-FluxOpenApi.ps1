# Comprueba que el backend expone POST /api/generate/flux-image en OpenAPI.
param([string]$BaseUrl = "http://127.0.0.1:8000")
$ErrorActionPreference = "Stop"
try {
    $j = Invoke-RestMethod -Uri "$BaseUrl/openapi.json" -TimeoutSec 15
    $names = @($j.paths.PSObject.Properties | ForEach-Object { $_.Name })
    if ($names -contains "/api/generate/flux-image") {
        Write-Host "[Génesis] OK: OpenAPI incluye /api/generate/flux-image"
        exit 0
    }
    Write-Host "[Génesis] ERROR: Backend incorrecto: falta /api/generate/flux-image en OpenAPI."
    Write-Host "Rutas generate encontradas:"
    $names | Where-Object { $_ -like "*generate*" } | ForEach-Object { Write-Host "  $_" }
    exit 1
}
catch {
    Write-Host "[Génesis] ERROR: No se pudo leer OpenAPI ($BaseUrl): $_"
    exit 2
}
