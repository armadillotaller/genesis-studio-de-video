# Arranca ComfyUI local si no está activo. No duplica proceso si ya responde o el puerto está en uso.
param(
    [string]$ComfyUrl = "http://127.0.0.1:8188",
    [string]$ComfyBat = "D:\ComfyUI_Portable\run_nvidia_gpu.bat",
    [int]$WaitTimeoutSec = 180,
    [int]$PollSec = 3
)

$ErrorActionPreference = "Continue"

function Test-ComfyUIReachable {
    param([string]$BaseUrl)
    try {
        $r = Invoke-WebRequest -Uri "$BaseUrl/system_stats" -TimeoutSec 3 -UseBasicParsing
        return ($r.StatusCode -eq 200)
    }
    catch {
        return $false
    }
}

function Test-ComfyUIPortListening {
    try {
        $conns = Get-NetTCPConnection -LocalPort 8188 -State Listen -ErrorAction Stop
        return ($null -ne $conns -and @($conns).Count -gt 0)
    }
    catch {
        return $false
    }
}

$base = $ComfyUrl.Trim().TrimEnd("/")

if (Test-ComfyUIReachable -BaseUrl $base) {
    Write-Host 'ComfyUI OK - ya activo en' $base
    exit 0
}

$started = $false
if (Test-ComfyUIPortListening) {
    Write-Host 'ComfyUI: puerto 8188 en uso - esperando respuesta...'
}
else {
    if (-not (Test-Path $ComfyBat)) {
        Write-Host 'ComfyUI OFF - no se encontro el launcher:' $ComfyBat
        Write-Host 'Instala ComfyUI portable o ajusta la ruta en scripts/Start-ComfyUI.ps1'
        exit 1
    }
    $comfyDir = Split-Path -Parent $ComfyBat
    Write-Host 'ComfyUI: arrancando en ventana separada (titulo: ComfyUI · Genesis)...'
    Write-Host 'Bat:' $ComfyBat
    Write-Host 'URL:' $base
    $launchCmd = "title ComfyUI · Genesis && call `"$ComfyBat`""
    Start-Process -FilePath "cmd.exe" -ArgumentList @("/k", $launchCmd) -WorkingDirectory $comfyDir -WindowStyle Normal | Out-Null
    $started = $true
    Start-Sleep -Seconds 5
}

$deadline = (Get-Date).AddSeconds($WaitTimeoutSec)
$attempt = 0
while ((Get-Date) -lt $deadline) {
    $attempt++
    if (Test-ComfyUIReachable -BaseUrl $base) {
        Write-Host 'ComfyUI OK - respondiendo en' $base
        exit 0
    }
    Write-Host ('ComfyUI: esperando respuesta... ({0})' -f $attempt)
    Start-Sleep -Seconds $PollSec
}

if ($started) {
    Write-Host ('ComfyUI OFF - sigue arrancando en segundo plano (timeout {0}s)' -f $WaitTimeoutSec)
    Write-Host 'El modo con referencias visuales requiere ComfyUI activo en' $base
}
else {
    Write-Host 'ComfyUI OFF - puerto 8188 ocupado pero /system_stats no responde'
}
exit 2
