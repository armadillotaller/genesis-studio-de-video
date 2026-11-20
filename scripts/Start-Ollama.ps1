# Arranca Ollama local si :11434 no responde. No descarga modelos automáticamente.
$ErrorActionPreference = "Stop"
$base = "http://127.0.0.1:11434"

function Test-Ollama {
    try {
        $null = Invoke-RestMethod "$base/api/tags" -TimeoutSec 3
        return $true
    }
    catch {
        return $false
    }
}

if (Test-Ollama) {
    Write-Host "[Génesis] Ollama ya activo en :11434."
    exit 0
}

$command = Get-Command ollama.exe -ErrorAction SilentlyContinue
$ollama = if ($command) { $command.Source } else {
    Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
}

if (-not (Test-Path $ollama)) {
    Write-Host "[Génesis] Ollama no está instalado; el asistente seguirá desactivado."
    Write-Host "Instálalo desde https://ollama.com/download"
    exit 0
}

$logDir = Join-Path $env:LOCALAPPDATA "GenesisStudio\logs"
New-Item -ItemType Directory -Force $logDir | Out-Null
$stdout = Join-Path $logDir "ollama-serve.log"
$stderr = Join-Path $logDir "ollama-serve-error.log"

Write-Host "[Génesis] Arrancando Ollama local..."
Start-Process -FilePath $ollama -ArgumentList "serve" -WindowStyle Minimized `
    -RedirectStandardOutput $stdout -RedirectStandardError $stderr

for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    if (Test-Ollama) {
        Write-Host "[Génesis] Ollama OK en :11434."
        exit 0
    }
}

Write-Host "[Génesis] Ollama no respondió en 30 segundos. Génesis continuará sin asistente."
Write-Host "Registro: $stderr"
exit 0
