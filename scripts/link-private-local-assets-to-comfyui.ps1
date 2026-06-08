#Requires -Version 5.1
<#
.SYNOPSIS
  Enlaza assets privado_local de la biblioteca Génesis hacia ComfyUI (dry-run por defecto).

.PARAMETER DryRun
  Solo muestra el plan (por defecto si no se pasa -Apply).

.PARAMETER Apply
  Crea enlaces reales. Requiere permisos para symlinks o usar -UseHardLink.

.PARAMETER UseHardLink
  Usa hardlink en lugar de symlink (no duplica bytes; mismo volumen obligatorio).

.PARAMETER Shortlist
  Ruta al JSON de shortlist. Por defecto: backend/model_catalog/private_local_activation_shortlist.json
#>
[CmdletBinding()]
param(
    [switch]$DryRun,
    [switch]$Apply,
    [switch]$UseHardLink,
    [string]$Shortlist = ""
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
if (-not $Shortlist) {
    $Shortlist = Join-Path $RepoRoot "backend\model_catalog\private_local_activation_shortlist.json"
}
$ReportDir = Join-Path $RepoRoot "backend\model_catalog"
$ReportPath = Join-Path $ReportDir "genesis_private_local_link_dryrun_report.json"

if (-not $Apply) { $DryRun = $true }

if (-not (Test-Path $Shortlist)) {
    throw "Shortlist no encontrada: $Shortlist"
}

$plan = Get-Content -Raw -Path $Shortlist | ConvertFrom-Json
$actions = @()

function Get-LinkMode {
    param([double]$SizeMb)
    if ($UseHardLink) { return "hardlink" }
    if ($SizeMb -lt 50) { return "hardlink_or_symlink" }
    return "symlink"
}

function Test-Admin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    $p = New-Object Security.Principal.WindowsPrincipal($id)
    return $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Add-Action {
    param($Item, [string]$Role)
    $src = $Item.source_path -replace "/", "\"
    $dst = $Item.dest_path -replace "/", "\"
    $existsSrc = Test-Path -LiteralPath $src
    $existsDst = Test-Path -LiteralPath $dst
    $mode = Get-LinkMode -SizeMb ([double]$Item.size_mb)
    $entry = [ordered]@{
        role = $Role
        filename = $Item.filename
        source = $src
        destination = $dst
        size_mb = $Item.size_mb
        family = $Item.family
        source_exists = $existsSrc
        destination_exists = $existsDst
        link_mode = $mode
        action = if (-not $existsSrc) { "SKIP_SOURCE_MISSING" }
                 elseif ($existsDst) { "SKIP_DEST_EXISTS" }
                 elseif ($DryRun) { "PLAN_LINK" }
                 else { "CREATE_LINK" }
        recommend = $Item.recommend
        reason = $Item.reason
    }
    $script:actions += [pscustomobject]$entry
}

Add-Action -Item $plan.checkpoint -Role "checkpoint"
foreach ($l in $plan.loras) { Add-Action -Item $l -Role "lora" }

$toApply = $actions | Where-Object { $_.action -eq "CREATE_LINK" -or $_.action -eq "PLAN_LINK" }
$skip = $actions | Where-Object { $_.action -like "SKIP_*" }
$totalMb = ($toApply | Measure-Object -Property size_mb -Sum).Sum

Write-Host ""
Write-Host "=== Génesis · Puente biblioteca -> ComfyUI ===" -ForegroundColor Cyan
Write-Host "Modo: $(if ($DryRun) { 'DRY-RUN (sin cambios)' } else { 'APPLY (creará enlaces)' })"
Write-Host "Shortlist: $Shortlist"
Write-Host "Admin: $(Test-Admin)"
Write-Host ""

foreach ($a in $actions) {
    $color = switch ($a.action) {
        "PLAN_LINK" { "Yellow" }
        "CREATE_LINK" { "Green" }
        default { "DarkGray" }
    }
    Write-Host "[$($a.action)] $($a.role) :: $($a.filename)" -ForegroundColor $color
    Write-Host "  origen : $($a.source)"
    Write-Host "  destino: $($a.destination)"
    Write-Host "  tamano : $($a.size_mb) MB | modo: $($a.link_mode)"
    if ($a.reason) { Write-Host "  motivo : $($a.reason)" }
    Write-Host ""
}

if (-not $DryRun) {
    foreach ($a in ($actions | Where-Object { $_.action -eq "CREATE_LINK" })) {
        $parent = Split-Path -Parent $a.destination
        if (-not (Test-Path $parent)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
        if ($UseHardLink -or ($a.link_mode -eq "hardlink_or_symlink" -and $a.size_mb -lt 50)) {
            New-Item -ItemType HardLink -Path $a.destination -Target $a.source | Out-Null
        } else {
            New-Item -ItemType SymbolicLink -Path $a.destination -Target $a.source | Out-Null
        }
        $a.action = "LINK_CREATED"
    }
}

$report = [ordered]@{
    generated_at = (Get-Date).ToUniversalTime().ToString("o")
    mode = if ($DryRun) { "dry_run" } else { "apply" }
    shortlist = $Shortlist
    totals = @{
        planned_or_created = @($toApply).Count
        skipped = @($skip).Count
        approx_size_mb = [math]::Round($totalMb, 1)
        approx_size_gb = [math]::Round($totalMb / 1024, 2)
    }
    requires_admin_for_symlink = -not (Test-Admin)
    requires_comfyui_restart = $true
    risks = @(
        "Symlinks en Windows pueden requerir Developer Mode o PowerShell elevado.",
        "Hardlinks exigen mismo volumen NTFS (D: origen y D: destino OK).",
        "Si destino ya existe, no se sobrescribe.",
        "ComfyUI debe reiniciarse para refrescar listas de checkpoints/loras."
    )
    apply_command = "powershell -ExecutionPolicy Bypass -File `"$PSCommandPath`" -Apply"
    apply_command_hardlink = "powershell -ExecutionPolicy Bypass -File `"$PSCommandPath`" -Apply -UseHardLink"
    actions = $actions
}
$report | ConvertTo-Json -Depth 6 | Set-Content -Path $ReportPath -Encoding UTF8
Write-Host "Reporte: $ReportPath" -ForegroundColor Cyan
Write-Host "Planificados: $($toApply.Count) | Omitidos: $($skip.Count) | ~$([math]::Round($totalMb/1024,2)) GB" -ForegroundColor Cyan

if ($DryRun) {
    Write-Host ""
    Write-Host "Para aplicar después (humano):" -ForegroundColor Yellow
    Write-Host "  $($report.apply_command)"
    Write-Host "  $($report.apply_command_hardlink)"
}
