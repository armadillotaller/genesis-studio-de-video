# Arranca ComfyUI si :8188 no responde. Lanza python.exe directamente (más fiable que cmd /c .bat).
param(
    [string]$ComfyRoot = $(if ($env:GENESIS_COMFYUI_ROOT) { $env:GENESIS_COMFYUI_ROOT } else { "D:\ComfyUI_Portable" }),
    [string]$ComfyUrl = "http://127.0.0.1:8188",
    [int]$WaitSec = 120
)

$ErrorActionPreference = "Stop"

function Test-ComfyUi {
    param([string]$Url)
    try {
        $r = Invoke-WebRequest -Uri "$Url/system_stats" -UseBasicParsing -TimeoutSec 4
        return $r.StatusCode -eq 200
    } catch {
        return $false
    }
}

if (Test-ComfyUi -Url $ComfyUrl) {
    Write-Host "ComfyUI ya activo en $ComfyUrl"
    exit 0
}

$py = Join-Path $ComfyRoot "python_embeded\python.exe"
$main = Join-Path $ComfyRoot "ComfyUI\main.py"

if (-not (Test-Path -LiteralPath $py)) {
    Write-Host "ERROR: No se encuentra $py"
    exit 1
}
if (-not (Test-Path -LiteralPath $main)) {
    Write-Host "ERROR: No se encuentra $main"
    exit 1
}

$bestIdx = 0
$bestMb = 0
try {
    $rows = & nvidia-smi --query-gpu=index,memory.total --format=csv,noheader,nounits
    foreach ($row in @($rows)) {
        $parts = "$row".Split(",")
        if ($parts.Count -lt 2) { continue }
        $idx = [int]$parts[0].Trim()
        $mb = [int]$parts[1].Trim()
        if ($mb -gt $bestMb) {
            $bestMb = $mb
            $bestIdx = $idx
        }
    }
} catch {
    $bestMb = 0
}
$ramGb = 0
try {
    $ramGb = [int]((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
} catch {
    $ramGb = 0
}
$env:CUDA_DEVICE_ORDER = "PCI_BUS_ID"
$env:GENESIS_REACTOR_DISABLE_NSFW = "1"
if ($bestMb -ge 14000 -and $ramGb -ge 64) {
    Write-Host "ComfyUI: GPU $bestIdx · $bestMb MB · RAM $ramGb GB en cache"
    $comfyArgs = @("-s", $main, "--windows-standalone-build", "--cuda-device", "$bestIdx", "--reserve-vram", "0.6", "--cache-ram", "16")
} elseif ($bestMb -ge 14000) {
    Write-Host "ComfyUI: GPU $bestIdx · $bestMb MB · tarjeta grande, sin modo 8 GB"
    $comfyArgs = @("-s", $main, "--windows-standalone-build", "--cuda-device", "$bestIdx", "--reserve-vram", "0.6")
} elseif ($bestMb -gt 0) {
    Write-Host "ComfyUI: GPU $bestIdx · $bestMb MB · modo ajustado"
    $comfyArgs = @("-s", $main, "--windows-standalone-build", "--cuda-device", "$bestIdx", "--disable-dynamic-vram", "--lowvram", "--reserve-vram", "0.5")
} else {
    Write-Host "ComfyUI: no se leyó la gráfica — modo ajustado"
    $comfyArgs = @("-s", $main, "--windows-standalone-build", "--disable-dynamic-vram", "--lowvram", "--reserve-vram", "0.5")
}
Start-Process `
    -FilePath $py `
    -ArgumentList $comfyArgs `
    -WorkingDirectory $ComfyRoot `
    -WindowStyle Normal | Out-Null

$deadline = (Get-Date).AddSeconds($WaitSec)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 3
    if (Test-ComfyUi -Url $ComfyUrl) {
        Write-Host "ComfyUI OK en $ComfyUrl"
        exit 0
    }
}

Write-Host "ComfyUI no respondió en ${WaitSec}s — revisa la ventana ComfyUI."
exit 1
