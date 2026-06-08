#Requires -Version 5.1
<#
.SYNOPSIS
  Activador controlado: biblioteca Génesis -> runtime ComfyUI (dry-run por defecto).

.DESCRIPTION
  Wrapper operativo sobre link-private-local-assets-to-comfyui.ps1.
  Lee la shortlist mínima (1 checkpoint + 7 LoRAs) y nunca mueve/borra originales.

.PARAMETER DryRun
  Simulación (por defecto).

.PARAMETER Apply
  Crea enlaces reales.

.PARAMETER UseHardLink
  Usa hardlinks para archivos pequeños o todo si se fuerza.
#>
[CmdletBinding()]
param(
    [switch]$DryRun,
    [switch]$Apply,
    [switch]$UseHardLink
)

$LinkScript = Join-Path $PSScriptRoot "link-private-local-assets-to-comfyui.ps1"
if (-not (Test-Path $LinkScript)) {
    throw "No se encontró: $LinkScript"
}

$params = @{}
if ($Apply) { $params["Apply"] = $true } else { $params["DryRun"] = $true }
if ($UseHardLink) { $params["UseHardLink"] = $true }

Write-Host "=== activate-private-local-assets (delegando en link script) ===" -ForegroundColor Cyan
& $LinkScript @params
