# Actualiza el .bat del escritorio para que llame a Abrir-Génesis.bat del repo actual.
param(
    [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path,
    [string]$DesktopBatName = "Armadillo ai.bat"
)

$AbrirGenesis = Join-Path $RepoRoot "Abrir-Génesis.bat"
if (-not (Test-Path $AbrirGenesis)) {
    Write-Error "No existe: $AbrirGenesis"
    exit 1
}

$desk = [Environment]::GetFolderPath("Desktop")
$desktopBat = Join-Path $desk $DesktopBatName

$lines = @(
    "@echo off",
    "rem Lanzador escritorio -> Génesis Studio (genesis-studio-de-video)",
    "rem Generado por scripts/Actualizar-Lanzador-Escritorio.ps1",
    "call `"$AbrirGenesis`""
)

Set-Content -Path $desktopBat -Value $lines -Encoding UTF8
Write-Host "OK: $desktopBat"
Write-Host "   -> call $AbrirGenesis"

$icon = Join-Path $RepoRoot "frontend\public\branding\genesis-desktop.ico"
if (Test-Path $icon) {
    Write-Host ""
    Write-Host "Icono (opcional): clic derecho en el .bat o crea un .lnk -> Propiedades -> Cambiar icono:"
    Write-Host "  $icon"
}
