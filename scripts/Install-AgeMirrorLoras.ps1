#Requires -Version 5.1
<#
.SYNOPSIS
  Instala Age Slider LoRA para Espejo de edad (descarga + ComfyUI + biblioteca Génesis).

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\Install-AgeMirrorLoras.ps1
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\Install-AgeMirrorLoras.ps1 -Force
#>
[CmdletBinding()]
param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $RepoRoot "backend"

$env:GENESIS_AGE_MIRROR_LORA_BOOTSTRAP = "1"
if ($Force) { $env:GENESIS_AGE_MIRROR_LORA_FORCE = "1" }

if (-not $env:GENESIS_COMFYUI_MODELS) {
    $defaultModels = "D:\ComfyUI_Portable\ComfyUI\models"
    if (Test-Path $defaultModels) {
        $env:GENESIS_COMFYUI_MODELS = $defaultModels
    }
}

Write-Host "=== Génesis · Instalar Age Slider LoRA (Espejo de edad) ===" -ForegroundColor Cyan
Write-Host "ComfyUI models: $($env:GENESIS_COMFYUI_MODELS)"

$forcePy = if ($Force) { "True" } else { "False" }

Push-Location $Backend
try {
    python -c "import json, age_mirror_lora_bootstrap as b; r=b.ensure_age_mirror_lora_installed(force=$forcePy); print(json.dumps(r, ensure_ascii=False, indent=2)); raise SystemExit(0 if r.get('ok') else 1)"
    if ($LASTEXITCODE -ne 0) { throw "Bootstrap falló (exit $LASTEXITCODE)" }
    Write-Host "`nListo. Reinicia el backend si estaba en marcha." -ForegroundColor Green
}
finally {
    Pop-Location
}
