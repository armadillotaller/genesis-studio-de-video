#Requires -Version 5.1
<#
.SYNOPSIS
  Descarga el checkpoint FLUX uncensored al disco (archivo local, por si lo retiran del Hub).

  No cambia el motor activo. La foto sin referencias sigue usando Hugging Face Inference
  hasta que pongas GENESIS_FLUX_MODE=local (necesita VRAM alta; Quadro RTX 4000 8 GB
  irá con offload a CPU y será muy lento mientras ComfyUI también use la GPU).

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\Install-FluxLocal.ps1
#>
[CmdletBinding()]
param(
    [string]$RepoId = "",
    [string]$DestDir = "",
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $RepoRoot "backend"
$EnvFile = Join-Path $Backend ".env"

if (-not $RepoId) { $RepoId = "shauray/FLUX-UNCENSORED-merged" }
if (-not $DestDir) { $DestDir = Join-Path $Backend "data\flux-local" }

Write-Host "=== Génesis · archivo local FLUX ===" -ForegroundColor Cyan
Write-Host "Repo: $RepoId"
Write-Host "Destino: $DestDir"
Write-Host "Esto puede ocupar ~12 GB y tardar un rato. El motor en vivo no cambia."

New-Item -ItemType Directory -Force -Path $DestDir | Out-Null

Push-Location $Backend
try {
    if ($RepoId) { $env:GENESIS_FLUX_DEFAULT_MODEL = $RepoId }
    if ($DestDir) { $env:GENESIS_FLUX_LOCAL_DIR = $DestDir }
    python flux_local_bootstrap.py
    if ($LASTEXITCODE -ne 0) { throw "Descarga FLUX falló (exit $LASTEXITCODE)" }
    Write-Host "`nArchivo local listo. Para usarlo más adelante:" -ForegroundColor Green
    Write-Host "  GENESIS_FLUX_LOCAL_MODEL=$DestDir"
    Write-Host "  GENESIS_FLUX_MODE=local   (solo cuando quieras dejar de usar la API)"
}
finally {
    Pop-Location
}
