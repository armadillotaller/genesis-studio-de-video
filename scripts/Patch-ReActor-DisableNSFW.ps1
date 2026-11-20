# Desactiva el filtro NSFW de ComfyUI-ReActor (devuelve 512x512 negro si bloquea).
# Génesis es estudio local privado: el filtro rompe el cambio de rostro en contenido adulto.
param(
    [string]$ComfyRoot = "D:\ComfyUI_Portable",
    [string]$ComfyBat = "D:\ComfyUI_Portable\run_nvidia_gpu.bat"
)

$ErrorActionPreference = "Stop"
$sfw = Join-Path $ComfyRoot "ComfyUI\custom_nodes\ComfyUI-ReActor\scripts\reactor_sfw.py"
$marker = "genesis: disable nsfw filter for local studio"

if (-not (Test-Path $sfw)) {
    Write-Host "ReActor no encontrado en $sfw - omite parche NSFW."
    exit 0
}

$text = Get-Content -Raw -Encoding UTF8 $sfw
if ($text -match [regex]::Escape($marker)) {
    Write-Host "ReActor NSFW: parche Genesis ya aplicado."
}
else {
    $needle = "def nsfw_image(img_data, model_path: str):"
    $insert = @"
def nsfw_image(img_data, model_path: str):
    # $marker
    if os.environ.get("GENESIS_REACTOR_DISABLE_NSFW", "1").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    ):
        return False
"@
    if ($text -notmatch [regex]::Escape($needle)) {
        Write-Error "No se pudo parchear reactor_sfw.py (firma inesperada)."
    }
    $text = $text.Replace($needle, $insert)
    Set-Content -Path $sfw -Value $text -Encoding UTF8 -NoNewline
    Write-Host "ReActor NSFW: parche aplicado en reactor_sfw.py"
}

if (Test-Path $ComfyBat) {
    $bat = Get-Content -Raw -Encoding ASCII $ComfyBat
    if ($bat -match "GENESIS_REACTOR_DISABLE_NSFW") {
        Write-Host "ReActor NSFW: run_nvidia_gpu.bat ya configurado."
    }
    elseif ($bat -match "windows-standalone-build") {
        $fixed = $bat -replace "(\bcd /d ""%~dp0""\r?\n)", "`$1set GENESIS_REACTOR_DISABLE_NSFW=1`r`n"
        if ($fixed -eq $bat) {
            $fixed = "set GENESIS_REACTOR_DISABLE_NSFW=1`r`n" + $bat
        }
        Set-Content -Path $ComfyBat -Value $fixed -Encoding ASCII
        Write-Host "ReActor NSFW: variable de entorno anadida a run_nvidia_gpu.bat"
    }
    else {
        Write-Host "ReActor NSFW: run_nvidia_gpu.bat tiene formato inesperado; no se modifica."
    }
}

Write-Host "Reinicia ComfyUI para que el parche surta efecto."
