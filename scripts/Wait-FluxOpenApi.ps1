# Reintenta hasta que OpenAPI exponga POST /api/generate/flux-image.
param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [string]$BaseUrl = "http://127.0.0.1:8000",
    [int]$MaxAttempts = 40,
    [int]$DelaySec = 2
)
$ErrorActionPreference = "Continue"
$verify = Join-Path $RepoRoot "scripts\Verify-FluxOpenApi.ps1"
if (-not (Test-Path $verify)) {
    Write-Host "[Génesis] ERROR: No existe $verify"
    exit 9
}
for ($i = 1; $i -le $MaxAttempts; $i++) {
    & $verify -BaseUrl $BaseUrl
    if ($LASTEXITCODE -eq 0) { exit 0 }
    Write-Host "[Génesis] Esperando backend correcto en $BaseUrl ... ($i/$MaxAttempts)"
    Start-Sleep -Seconds $DelaySec
}
& $verify -BaseUrl $BaseUrl
exit $LASTEXITCODE
