# Marks Fernando's live backend uploads so git checkout/switch will not
# silently restore the older committed copies of these two files.
# Safe to re-run. Does not change file bytes.

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path (Join-Path $Root ".git"))) {
    Write-Error "Not a git repo root: $Root"
    exit 1
}

$Files = @(
    "backend/act_engine_router.py",
    "backend/nude_catalog.py"
)

# SHA256 of Fernando's last uploads (Europe/Madrid 2026-12-07 14:04:03).
# Used only as a warning if live drifts back to the old committed tree.
$ExpectedUpload = @{
    "backend/act_engine_router.py" = "B199F8A32EEF273A6D66AF507371AF9085EA9B2AA6B90F52190EA6438FCC7647"
    "backend/nude_catalog.py"      = "144239C6EDBE283EF1FABD3B63400357B1E489D86520D9DBFEC1793ABECB2F6C"
}

function Install-PostCheckoutWarn {
    $src = Join-Path $Root ".githooks\post-checkout"
    if (-not (Test-Path $src)) {
        Write-Host "No .githooks/post-checkout present; skip hook install."
        return
    }

    $gitHooks = Join-Path $Root ".git\hooks"
    $dest = Join-Path $gitHooks "post-checkout"
    Copy-Item -Force $src $dest
    Write-Host "Installed warn hook -> .git/hooks/post-checkout"

    $hooksPath = (git config --get core.hooksPath 2>$null)
    if (-not $hooksPath) {
        # Prefer repo-managed hooks when nothing else owns the path.
        git config core.hooksPath .githooks
        Write-Host "Enabled core.hooksPath=.githooks"
        return
    }

    Write-Host "core.hooksPath already set: $hooksPath"
    # Cursor agent-hooks dispatcher only runs hook names that exist in its
    # folder, then chains to .cursor-original-hooks-path (usually .git/hooks).
    if ($hooksPath -match "agent-hooks") {
        $dispatcher = Join-Path $hooksPath ".dispatcher"
        $post = Join-Path $hooksPath "post-checkout"
        if ((Test-Path $dispatcher) -and -not (Test-Path $post)) {
            Copy-Item -Force $dispatcher $post
            Write-Host "Registered post-checkout in Cursor agent-hooks dispatcher."
        }
        $origFile = Join-Path $hooksPath ".cursor-original-hooks-path"
        if (Test-Path $origFile) {
            $orig = (Get-Content -Raw $origFile).Trim()
            if ($orig -and (Test-Path $orig)) {
                Write-Host "Dispatcher will chain warn via: $orig/post-checkout"
            }
        }
    }
}

Push-Location $Root
try {
    Write-Host "Protecting local upload copies (skip-worktree)..."
    git update-index --skip-worktree -- @Files
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Install-PostCheckoutWarn

    foreach ($rel in $Files) {
        $path = Join-Path $Root ($rel -replace "/", [IO.Path]::DirectorySeparatorChar)
        if (-not (Test-Path $path)) {
            Write-Host "MISSING: $rel"
            continue
        }
        $hash = (Get-FileHash -Algorithm SHA256 -Path $path).Hash
        $flag = (git ls-files -v -- $rel)
        $ok = $hash -eq $ExpectedUpload[$rel]
        $state = if ($ok) { "matches Fernando upload" } else { "WARNING: does NOT match last known upload SHA256" }
        Write-Host ("  {0}  {1}  {2}" -f $flag, $hash.Substring(0, 12), $state)
    }

    Write-Host ""
    Write-Host "Done. Branch switches should keep these working-tree bytes."
    Write-Host "To clear protection later: git update-index --no-skip-worktree -- $($Files -join ' ')"
}
finally {
    Pop-Location
}
