# Instala nodos recomendados para Illustration Styles (solo si faltan).
param(
    [string]$ComfyRoot = "D:\ComfyUI_Portable\ComfyUI",
    [switch]$InstallControlNetAux,
    [switch]$InstallComfySketch
)

$nodes = Join-Path $ComfyRoot "custom_nodes"
if (-not (Test-Path $nodes)) {
    Write-Error "No existe custom_nodes en: $ComfyRoot"
    exit 1
}

function Install-Repo($Name, $Url) {
    $dest = Join-Path $nodes $Name
    if (Test-Path $dest) {
        Write-Host "[OK] Ya instalado: $Name"
        return
    }
    Write-Host "[CLONE] $Url -> $dest"
    git clone --depth 1 $Url $dest
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

# A) Easy-Use — fooocus_styles + easy stylesSelector (recomendado, FASE 1)
Install-Repo "ComfyUI-Easy-Use" "https://github.com/yolain/ComfyUI-Easy-Use.git"

if ($InstallControlNetAux) {
    # B) preprocessors lineart / canny (img2img futuro)
    Install-Repo "comfyui-controlnet-aux" "https://github.com/Fannovel16/comfyui-controlnet-aux.git"
}

if ($InstallComfySketch) {
    # C) sketch interactivo (MIT) — opcional, no es preset pack
    Install-Repo "comfyui-comfysketch" "https://github.com/Mexes1978/comfyui-comfysketch.git"
}

Write-Host ""
Write-Host "Reinicia ComfyUI. Estilos Fooocus: custom_nodes/ComfyUI-Easy-Use/resources/fooocus_styles.json"
