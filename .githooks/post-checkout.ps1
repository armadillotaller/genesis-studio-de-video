# Windows-friendly twin of post-checkout (for agents that invoke PowerShell).
# Args: previous HEAD, new HEAD, branch-flag (1 = branch checkout)

param(
    [string]$PreviousHead = "",
    [string]$NewHead = "",
    [string]$BranchFlag = "1"
)

if ($BranchFlag -ne "1") { exit 0 }

$Root = (git rev-parse --show-toplevel 2>$null)
if (-not $Root) { exit 0 }

$warned = $false
foreach ($rel in @("backend/act_engine_router.py", "backend/nude_catalog.py")) {
    $mark = (git -C $Root ls-files -v -- $rel 2>$null)
    if (-not $mark) { continue }
    $ch = $mark.Substring(0, 1)
    if ($ch -ne "S" -and $ch -ne "s") {
        Write-Host ""
        Write-Host "WARNING: $rel is NOT marked skip-worktree."
        Write-Host "  A branch switch can restore the OLD committed copy and wipe Fernando's upload."
        Write-Host "  Run: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Protect-FernandoBackendUploads.ps1"
        $warned = $true
    }
}

if ($warned) {
    Write-Host "See backend\PROTECTED-LOCAL-UPLOADS.txt"
    Write-Host ""
}
exit 0
