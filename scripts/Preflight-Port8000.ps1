# Cierra solo uvicorn server:app que escucha en 8000 (evita matar procesos arbitrarios).
$ErrorActionPreference = "SilentlyContinue"
# Consultar primero todos los listeners evita el error CIM que Windows emite
# cuando se filtra directamente por un puerto que todavía no existe.
$conns = @(
    Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
        Where-Object { $_.LocalPort -eq 8000 }
)
if (-not $conns) { exit 0 }
$pids = @($conns | Select-Object -ExpandProperty OwningProcess -Unique)
$unknown = $false
foreach ($procId in $pids) {
    $p = Get-CimInstance Win32_Process -Filter "ProcessId=$procId" -ErrorAction SilentlyContinue
    if (-not $p) { $unknown = $true; continue }
    $cl = [string]$p.CommandLine
    if ($cl -match "uvicorn" -and $cl -match "server:app") {
        Write-Host "[Génesis] Cerrando uvicorn previo en :8000 (PID $procId)"
        Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 2
    }
    else {
        Write-Host "[Génesis] ADVERTENCIA: Puerto 8000 en uso por PID $procId (no es uvicorn server:app de Génesis)."
        Write-Host $cl
        Write-Host "Cierra ese proceso manualmente o libera el puerto y vuelve a ejecutar Abrir-Génesis.bat."
        $unknown = $true
    }
}
if ($unknown) { exit 2 }
exit 0
