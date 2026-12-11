$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Invoke-Native {
    param([string]$Exe, [string[]]$Args)
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $Exe @Args
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prev
    }
    if ($code -ne 0) {
        throw "Command failed (exit $code): $Exe $($Args -join ' ')"
    }
}

Write-Output "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] Starting Manual/Backup Website Update..."

# 0. Pull latest main first to avoid push conflicts with Muse / GitHub Actions
Invoke-Native "git" @("pull", "--rebase", "origin", "main")

# 1. Run Python daily update
Invoke-Native "python" @("scripts/daily_update.py")

# 2. Git Commit & Push to GitHub Pages (only allowed output paths)
Invoke-Native "git" @("add", "data/raw/calendar_cache.json", "outputs/", "docs/")
$status = & git diff --cached --name-only
if ($status) {
    $commitMsg = "Manual Local Dashboard Update [$(Get-Date -Format 'yyyy-MM-dd HH:mm')]"
    Invoke-Native "git" @("commit", "-m", $commitMsg)
    Invoke-Native "git" @("push", "origin", "main")
} else {
    Write-Output "No changes to commit for daily update."
}

Write-Output "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] Update Completed!"
